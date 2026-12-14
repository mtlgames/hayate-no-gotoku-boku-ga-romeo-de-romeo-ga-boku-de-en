"""Read-only map of Hayate SPC code. Offsets returned here are FILE offsets."""
from dataclasses import dataclass
import struct


ARG_BYTES = {
    op: size for size, ops in enumerate((
        (),
        (0x28, 0x2A, 0x54, 0x58, 0x59, 0x5A, 0x5B, 0x5C, 0x5D, 0x79),
        (0x20, 0x30, 0x50, 0x52, 0x72, 0x73, 0x78),
        (),
        (0x11, 0x29, 0x32, 0x3A, 0x80, 0x81),
        (0x12, 0x21, 0x22, 0x31, 0x33, 0x37, 0x39),
    )) for op in ops
}


def u32(d, pos):
    return struct.unpack_from("<I", d, pos)[0]


@dataclass
class Script:
    strings: dict[int, bytes]   # offset of opcode 10
    calls: dict[int, str]       # offset of opcode 29
    branches: dict[int, int]    # offset of target word -> destination opcode


def parse(d):
    if d[:4] != b"SCRP" or d[8:12] != b"CODE" or d[16:18] != b"\0\x04":
        raise ValueError("bad SPC header")
    end = 16 + u32(d, 12)
    pos = 22
    strings, calls, branches = {}, {}, {}
    starts = set()
    while pos < end:
        starts.add(pos)
        op = d[pos]
        if op == 0x8F:
            if end - pos > 4 or any(d[pos+1:end]):
                raise ValueError("unexpected bytes after 8F")
            break
        if op == 0x10:
            size = struct.unpack_from("<H", d, pos+1)[0]
            stop = pos + 3 + size
            if not size or d[stop-1:stop+1] != b"\0\x22" or u32(d, stop+2) != pos - 19:
                raise ValueError(f"bad literal at {pos:#x}")
            strings[pos] = d[pos+3:stop-1]
            pos = stop
            continue
        if op == 0x15:
            count = d[pos+2]
            for field in range(pos+7, pos+7+8*count, 8):
                branches[field] = 22 + u32(d, field)
            pos += 3 + 8 * count
            continue
        if op in (0x11, 0x12):
            field = pos + (1 if op == 0x11 else 2)
            branches[field] = 22 + u32(d, field)
        if op not in ARG_BYTES:
            raise ValueError(f"unknown opcode {op:02X} at {pos:#x}")
        pos += 1 + ARG_BYTES[op]
    else:
        raise ValueError("missing 8F")
    if not starts.issuperset(branches.values()):
        raise ValueError("branch outside instruction boundaries")

    pos = end + 8
    term = pos + u32(d, end+4)
    if d[end:end+4] != b"FUNC" or term != u32(d, 4) + 4 or d[term:term+4] != b"TERM":
        raise ValueError("bad FUNC section")
    while pos < term - 1:
        stop = d.index(0, pos, term)
        name = d[pos:stop].decode("ascii")
        pos = stop + 1
        while (dest := u32(d, pos)):
            at = dest + 16
            if at not in starts or d[at] != 0x29 or at in calls:
                raise ValueError(f"bad FUNC reference at {pos:#x}")
            calls[at] = name
            pos += 4
        pos += 4
    if pos != term - 1 or d[pos]:
        raise ValueError("missing FUNC sentinel")
    return Script(strings, calls, branches)
