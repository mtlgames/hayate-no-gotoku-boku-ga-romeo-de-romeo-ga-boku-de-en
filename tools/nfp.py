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


def rebuild(archive, changes):
    """Preserve existing streams where possible. Re-key after final allocation."""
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
            stream += bytes(-len(stream) % 16)
        else:
            stream = item.crypt(bytes(item.raw))
        new = Member(item.name, len(out), item.flags, size, b"")
        directory.extend(new.record())
        out.extend(new.crypt(stream))
    if seen != changes.keys():
        raise ValueError("unknown member")
    out[table:table + count*ENTRY.size] = transform(directory, seed)
    return bytes(out)
