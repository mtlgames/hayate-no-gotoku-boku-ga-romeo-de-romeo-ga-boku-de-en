"""Read-only map of Hayate SPC code. Offsets returned here are FILE offsets."""
from dataclasses import dataclass
from bisect import bisect_right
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


def second_line_call(data, script, pos):
    """Offset of the MesHit/MesMon call taking the literal at pos as its only text, checked against the one layout
    the scripts use: literal, `28 00`, `29 argc`, `80 ref`, `2a 00`, `31 0f argc*4` (the stack drop)."""
    tail = pos + len(script.strings[pos]) + 4 + 8
    argc = data[tail+1]
    if (data[tail-2:tail] != b"\x28\x00" or script.calls.get(tail) not in ("MesHit", "MesMon")
            or data[tail+2:tail+5] != bytes(3) or data[tail+5] != 0x80 or data[tail+10:tail+12] != b"\x2a\x00"
            or data[tail+12:tail+18] != bytes((0x31, 0x0F, argc * 4, 0, 0, 0))):
        raise ValueError(f"literal at {pos:#x}: not the only text of a MesHit/MesMon call")
    return tail


def rewrite(data, changes):
    """Replace by original opcode offset, keeping three different pointer bases.

    A change may be (first line, second line): the second line becomes a new literal pushed right after the first,
    and its MesHit/MesMon call takes one more argument (argc and the stack drop after the call grow by one)."""
    script = parse(data)
    if not changes.keys() <= script.strings.keys():
        raise ValueError("not a literal")
    data = bytearray(data)
    for pos, payload in changes.items():
        if isinstance(payload, tuple):
            tail = second_line_call(data, script, pos)
            data[tail+1] += 1
            data[tail+14] += 4
    out = bytearray()
    stops, shifts = [], [0]
    cursor = 0
    for pos, old in script.strings.items():
        payload = changes.get(pos, old)
        payload, extra = payload if isinstance(payload, tuple) else (payload, None)
        if b"\0" in payload or extra and b"\0" in extra:
            raise ValueError("embedded NUL")
        out.extend(data[cursor:pos])
        start = len(out)
        out.extend(struct.pack("<BH", 16, len(payload)+1))
        out.extend(payload + b"\0")
        end = pos + len(old) + 4
        stops.append(end)
        shifts.append(len(out) - end)
        out.extend(data[end:end+2])
        out.extend(struct.pack("<I", start-19))
        cursor = end+6
        if extra is not None:
            tail = cursor + 2
            out.extend(data[cursor:tail])                       # 28 00 after the first line
            cursor = tail
            second = len(out)
            out.extend(struct.pack("<BH", 16, len(extra)+1) + extra + b"\0")
            out.extend(data[end:end+2] + struct.pack("<I", second-19) + b"\x28\x00")
            stops.append(tail)                                  # the call and all after it move past the new line
            shifts.append(len(out) - tail)

    def move(pos):
        return pos + shifts[bisect_right(stops, pos)]

    func = 16 + u32(data, 12)
    end = data.rindex(b"\x8f", 22, func)+1
    out.extend(data[cursor:end])
    out.extend(bytes((22-len(out)) % 4))
    delta = len(out)-func
    out.extend(data[func:u32(data, 4)+8])
    struct.pack_into("<I", out, 4, len(out)-8)
    struct.pack_into("<I", out, 12, func+delta-16)
    for field, dest in script.branches.items():
        struct.pack_into("<I", out, move(field), move(dest)-22)
    pos = func+8
    while pos < u32(data, 4)+3:
        pos = data.index(0, pos)+1
        while (ref := u32(data, pos)):
            struct.pack_into("<I", out, pos+delta, move(ref+16)-16)
            pos += 4
        pos += 4
    out.extend(bytes(-len(out) % 16))
    return bytes(out)
