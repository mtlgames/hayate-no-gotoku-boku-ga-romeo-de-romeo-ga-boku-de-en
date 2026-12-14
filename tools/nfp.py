"""Read Hayate's NFP2 archives. Offsets and packed lengths include alignment."""
from dataclasses import dataclass
import struct
from zlib import crc32

from ndspy import lz10

ENTRY = struct.Struct("<16sII")


def transform(data, seed):
    """Symmetric stream transform, ARM9 0205B37C, starting on a word boundary."""
    out = bytearray()
    for (word,) in struct.iter_unpack("<I", data + bytes(-len(data) % 4)):
        seed = (seed * 0x5D588B656C078965 + 0x269EC3) & 0xFFFFFFFFFFFFFFFF
        out.extend((word ^ (seed >> 32)).to_bytes(4, "little"))
    return bytes(out[:len(data)])


@dataclass(frozen=True)
class Member:
    name: str
    offset: int
    flags: int
    size: int
    raw: bytes | memoryview

    def record(self):
        return ENTRY.pack(self.name.encode("ascii"), self.offset, self.size << 2 | self.flags)

    def crypt(self, data):
        return transform(data, crc32(self.record())) if self.flags & 2 else data

    def unpack(self):
        data = self.crypt(bytes(self.raw))
        if self.flags & 1:
            if data[:4] != struct.pack("<I", self.size << 8 | 0x10):
                raise ValueError(f"{self.name}: bad LZ10 header")
            data = lz10.decompress(data)
        if len(data) != self.size:
            raise ValueError(f"{self.name}: bad length")
        return data


def members(archive):
    if archive[:6] != b"NFP2.0":
        raise ValueError("expected NFP2.0")
    count, table, start, seed = struct.unpack_from("<IIIQ", archive, 0x34)
    directory = transform(bytes(archive[table:table + count * ENTRY.size]), seed)
    records = list(ENTRY.iter_unpack(directory))
    if records[0][1] != start:
        raise ValueError("bad first member")
    for i, (label, offset, value) in enumerate(records):
        end = records[i + 1][1] if i + 1 < count else len(archive)
        name = label.rstrip(b"\0").decode("ascii")
        if not offset < end <= len(archive) or offset % 16 or end % 16:
            raise ValueError(f"bad extent for {name}")
        raw = archive[offset:end]
        if isinstance(raw, bytearray):
            raw = bytes(raw)
        yield Member(name, offset, value & 3, value >> 2, raw)


def lz10_compress(data):
    """LZ10 with an optimal parse over the longest matches (ndspy's greedy one overruns a few original slots).
    Match distance 2-4096, as in the original members, so it is also safe for VRAM-direct decompression."""
    data = bytes(data)
    n = len(data)
    found = [(0, 0)] * n                                # longest match (length, distance) at each position
    for i in range(n):
        low, start, length = max(0, i - 4096), -1, 3
        while length <= min(18, n - i):
            j = data.rfind(data[i:i + length], low, i - 2 + length)
            if j < 0:
                break
            start, length = j, length + 1
        if start >= 0:
            found[i] = (length - 1, i - start)
    cost = [0] * (n + 1)                                # bits from here to the end
    take = [1] * n
    for i in range(n - 1, -1, -1):
        best, step = 9 + cost[i + 1], 1
        for length in range(3, found[i][0] + 1):
            if 17 + cost[i + length] < best:
                best, step = 17 + cost[i + length], length
        cost[i], take[i] = best, step
    out = bytearray(struct.pack("<I", n << 8 | 0x10))
    i = 0
    while i < n:
        flags = len(out)
        out.append(0)
        for bit in range(8):
            if i >= n:
                break
            if take[i] == 1:
                out.append(data[i])
            else:
                distance = found[i][1] - 1
                out[flags] |= 0x80 >> bit
                out += bytes(((take[i] - 3) << 4 | distance >> 8, distance & 0xFF))
            i += take[i]
    return bytes(out)


def rebuild(archive, changes):
    """Preserve existing streams where possible. Re-key after final allocation.

    A member's key includes its offset, so a member that moves is re-encrypted and a release patch would carry the
    game's own data: a changed stream is padded up to where the next member originally started, which keeps what
    follows in place, or brings it back after an earlier member outgrew its slot."""
    count, table, start, seed = struct.unpack_from("<IIIQ", archive, 0x34)
    out = bytearray(archive[:start])
    directory = bytearray()
    seen = set()
    for item in members(archive):
        size = item.size
        if item.name in changes:
            seen.add(item.name)
            payload = changes[item.name]
            size = len(payload)
            if size % 16 and not item.flags & 1:
                raise ValueError("unaligned raw member")
            stream = lz10.compress(payload) if item.flags & 1 else payload
            if item.flags & 1 and len(stream) > len(item.raw):
                stream = min(stream, lz10_compress(payload), key=len)
            stream += bytes(-len(stream) % 16)
            if item.flags & 1:      # an uncompressed member's size is its stored length: it cannot take padding
                stream += bytes(max(0, item.offset + len(item.raw) - len(out) - len(stream)))
        else:
            stream = item.crypt(bytes(item.raw))
        new = Member(item.name, len(out), item.flags, size, b"")
        directory.extend(new.record())
        out.extend(new.crypt(stream))
    if seen != changes.keys():
        raise ValueError("unknown member")
    out[table:table + count*ENTRY.size] = transform(directory, seed)
    return bytes(out)
