"""phase7_check read-back: decoding built bytes through glyph bitmaps, and the stored form of English."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import latin  # noqa: E402
import phase7_check as p  # noqa: E402


class FakeFont:
    def __init__(self, table):
        self.table = table

    def letters(self, code):
        return self.table.get(code)


def test_expected_pads_each_run_and_keeps_codes():
    assert p.expected("Hi!{lf}%s won♪") == "Hi! \n%s won♪"
    assert p.expected("%s wins♪") == "%s wins ♪"
    assert p.expected("[blank]") == ""
    assert p.expected("ab") == "ab"


def test_decode_pairs_ascii_note_and_native():
    font = FakeFont({b"\x88\x9f": "Hi", b"\x88\xa0": "! "})
    raw = b"c0004" + b"\x88\x9f\x88\xa0" + b"\n%s" + b"\x81\xf4" + b"\x82\xa0"
    assert p.decode(raw, font) == "c0004Hi! \n%s♪<82A0>"


def test_pair_bitmaps_invert_tile():
    maps = p.pair_bitmaps()
    assert maps[latin.tile("A…")] == "A…"
    assert maps[latin.tile(" z")] == " z"
