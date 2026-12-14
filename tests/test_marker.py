"""Exercise relocation with changing lengths and verify the packed letter cells."""
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import latin
import marker
import nfp
import spc


def test_letters():
    assert set(latin.GLYPHS) == set(map(chr, range(32, 127))) | {'…'}
    for c, glyph in latin.GLYPHS.items():
        assert len(glyph) == 9 and max(glyph) < 32
        assert any(glyph) == (c != ' ')
        value = int.from_bytes(latin.tile(c + 'W'), 'big')
        for row, left in enumerate(glyph):
            word = (value >> (18+11*(8-row))) & 2047
            assert word >> 6 == left
            assert word & 63 == latin.GLYPHS['W'][row]


def test_bank_relocation():
    with (marker.ROOT/'rom/hayate.nds').open('rb') as f:
        f.seek(0xcda400)
        archive = f.read(0xdfe040-0xcda400)
    changes = {}
    total = 0
    for m in nfp.members(archive):
        src = m.unpack()
        if not m.name.endswith('.SPC'):
            continue
        script = spc.parse(src)
        assert spc.rewrite(src, {}) == src
        edits = {p: b'Probe ' * (p % 5+1) for p, _, _ in marker.script_rows(script)}
        total += len(edits)
        out = spc.rewrite(src, edits)
        new = spc.parse(out)
        assert len(new.branches) == len(script.branches)
        assert list(new.calls.values()) == list(script.calls.values())
        for (field, dest), (nf, nd) in zip(script.branches.items(), new.branches.items()):
            assert src[dest] == out[nd]
            assert spc.u32(src, field) == dest - 22
            assert spc.u32(out, nf) == nd - 22
        # Shrinking and growing back must recover even the alternate CP932 spellings.
        undo = dict(zip(new.strings, script.strings.values(), strict=True))
        assert spc.rewrite(out, undo) == src
        if m.name == 'DEMO.SPC':
            changes[m.name] = out
    assert total == 32104
    assert nfp.rebuild(archive, {}) == archive
    rebuilt = nfp.rebuild(archive, changes)
    for a, b in zip(nfp.members(archive), nfp.members(rebuilt), strict=True):
        assert a.name == b.name
        assert b.unpack() == changes.get(a.name, a.unpack())
