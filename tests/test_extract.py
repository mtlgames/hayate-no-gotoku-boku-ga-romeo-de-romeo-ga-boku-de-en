"""Verify serialized banks against original storage, independently of the dump loop."""
import json
from pathlib import Path
import re
import struct
import sys

from ndspy import rom

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import extract
import nfp
from tbl import Table


def test_extract(tmp_path):
    extract.check_rom.check()
    cart = rom.NintendoDSRom.fromFile(str(extract.ROOT / 'rom/hayate.nds'))
    extract.dump(cart, tmp_path, 'en')
    table = Table.load(extract.ROOT / 'tbl/jp.tbl')

    def load(name):
        doc = json.loads((tmp_path / (name + '.json')).read_text(encoding='utf8'))
        rows = doc['entries'] + doc['data']
        by_pos = {int(r['id'].removeprefix(name + ':'), 16): r for r in rows}
        assert len(rows) == len(by_pos)
        return by_pos

    # Independently locate literals via opcode, length, terminator and back-reference.
    total = size = jp = 0
    kana = re.compile(rb'(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){3,}')
    for m in nfp.members(cart.getFileByName('SPC.NFP')):
        if not m.name.endswith('.SPC'):
            continue
        rows = load(m.name[:-4])
        data = m.unpack()
        covered = bytearray(len(data))
        for match in re.finditer(b'\x10', data):
            pos = match.start()
            length = int.from_bytes(data[pos+1:pos+3], 'little')
            start = pos + 3
            end = start + length
            if data[end-1:end+1] != b'\0\x22' or int.from_bytes(data[end+2:end+6], 'little') != pos - 19:
                continue
            row = rows.pop(pos)
            assert row['slots'] == [end + 2]
            raw = data[start:end]
            assert table.encode(row['jp'] + '{end}') == raw, row['id']
            assert (row['status'] == 'data') == raw.isascii()
            assert not any(covered[start:end])
            covered[start:end] = b'\1' * length
            total += 1
            size += length
            jp += not raw.isascii()
        assert not rows
        assert all(all(covered[x.start():x.end()]) for x in kana.finditer(data)), m.name
    assert (total, size, jp) == (51374, 826638, 32106)

    arm = bytes(cart.arm9)
    rows = load('ARM9')
    assert len(rows) == 811
    assert sum(r['status'] == 'data' for r in rows.values()) == 8
    covered = bytearray(len(arm))
    for pos, row in rows.items():
        slot, = row['slots']
        assert struct.unpack_from('<I', arm, slot)[0] == 0x02000000 + pos
        end = arm.index(0, pos) + 1
        assert table.encode(row['jp'] + '{end}') == arm[pos:end], row['id']
        assert not any(covered[pos:end])
        covered[pos:end] = b'\1' * (end - pos)
    assert sum(covered) == 14998
    assert all(all(covered[x.start():x.end()]) for x in kana.finditer(arm))
    # Sweep every byte alignment, including matches on trail bytes and NULs.
    interior = set()
    for match in re.finditer(rb'(?=(..[\x08\x09]\x02))', arm, re.S):
        pos = int.from_bytes(match[1], 'little') - 0x02000000
        if pos < len(covered) and covered[pos]:
            if pos in rows:
                assert match.start() in rows[pos]['slots']
            else:
                interior.add((match.start(), pos))
    assert interior == {
        (0x198B4, 0x92101), (0x199F0, 0x92102), (0x6C74A, 0x8E597),
        (0x837D6, 0x8F022), (0x84A70, 0x8F021), (0x96D30, 0x92103),
        (0x96D38, 0x92101), (0x98CA2, 0x92101),
    }

    titles = load('BANNER')
    assert set(titles) == set(range(0x240, 0x840, 256))
    for pos, row in titles.items():
        raw = row['jp'].replace('{lf}', '\n').encode('utf-16le')
        assert len(raw) <= 254
        assert raw.ljust(256, b'\0') == cart.iconBanner[pos:pos+256]
