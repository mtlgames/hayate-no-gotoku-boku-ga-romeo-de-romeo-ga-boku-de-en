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


# ---- review fault injections (phase 7 review, 2026-12-14) ----
import json  # noqa: E402
import struct  # noqa: E402

import pytest  # noqa: E402
from ndspy import rom  # noqa: E402

import boxes  # noqa: E402
import insert  # noqa: E402
import nfp  # noqa: E402
import spc  # noqa: E402
import textcheck  # noqa: E402

ROM = p.SRC
needs_rom = pytest.mark.skipif(not ROM.exists(), reason="original ROM not present")


@pytest.fixture(scope="module")
def original():
    data = ROM.read_bytes()
    return data, rom.NintendoDSRom(data)


@needs_rom
def test_stray_write_fails_the_range_check_even_when_logged(original):
    data, cart = original
    img = insert.Image(data)
    img.put(0x09DC00, bytes([data[0x09DC00] ^ 0xFF]), "stray ARM7 write")    # ARM7 starts here
    log = [(0x09DC00, data[0x09DC00:0x09DC01], bytes(img.data[0x09DC00:0x09DC01]), "log")]
    assert p.romdiff.check(data, bytes(img.data), [], log)[0] == []            # the log alone accepts it
    errs = p.range_problems(data, bytes(img.data), p.allowed_ranges(data, cart))
    assert errs and "0x09DC00" in errs[0]
    assert p.range_problems(data, data, p.allowed_ranges(data, cart)) == []


@needs_rom
def test_graphics_gate_fails_with_no_images(original, tmp_path, monkeypatch):
    _, cart = original
    monkeypatch.setattr(insert, "GFX", tmp_path)
    bad = []
    p.check_graphics(cart, cart, [], bad)
    assert "graphics: the build imported no images" in bad
    assert any(b.startswith("coverage:") and "no output" in b for b in bad)


def _calls(name, pos):
    cart = rom.NintendoDSRom.fromFile(str(ROM))
    data = next(m.unpack() for m in nfp.members(cart.getFileByName("SPC.NFP")) if m.name == name)
    a = spc.parse(data)
    new = bytearray(spc.rewrite(data, {pos: (b"AB", b"CD")}))
    b = spc.parse(bytes(new))
    i = list(a.strings).index(pos)
    at = list(b.strings)
    return data, a, new, at[i], at[i + 1]


@needs_rom
@pytest.mark.parametrize("pos", [0xBE, 0x1301])         # ADD0000:BE MesHit, ADD0000:1301 MesMon
def test_two_line_call_read_back(pos):
    data, a, new, p1, p2 = _calls("ADD0000.SPC", pos)
    b = spc.parse(bytes(new))
    assert p.two_line_problem(data, a, pos, bytes(new), b, p1, p2) is None
    tail = p2 + len(b.strings[p2]) + 12
    new[tail + 1], new[tail + 14] = 2, 8                 # back to two arguments and an 8-byte drop, both lines kept
    bad = spc.parse(bytes(new))
    assert bad.strings == b.strings                       # the flat operand list cannot see it
    assert p.two_line_problem(data, a, pos, bytes(new), bad, p1, p2)


def _script(tmp_path, unlock):
    rows = [{"id": "ARM9:8BAC4", "group": "category", "jp": "追加シナリオ", "en": "Bonus Scenarios"},
            {"id": "ARM9:8BB2C", "group": "bonus", "jp": "白皇雀士伝説ユキジ", "en": "Yukiji, Hakuo Mahjong Legend"},
            {"id": "ARM9:8BD10", "group": "unlock", "jp": "%s{lf}%s{lf}を追加しました！", "en": unlock}]
    (tmp_path / "ARM9.json").write_text(json.dumps({"entries": rows}), encoding="utf8")
    return tmp_path


def test_box_gate_counts_the_widest_substitution(tmp_path):
    box_rows = boxes.read_tsv(textcheck.BOXES, 3)
    good = textcheck.box_rows(_script(tmp_path, "%s{lf}%s{lf}added!"))
    assert dict((r[0], r[3]) for r in good)["ARM9:8BD10"] == r"Bonus Scenarios \nYukiji, Hakuo Mahjong Legend\nadded!"
    assert not [b for b in boxes.problems(good, box_rows) if "no shot" not in b]
    bad = textcheck.box_rows(_script(tmp_path, "%s{lf}%s unlocked!{lf}added!"))
    assert any(b.startswith("unlock:") and "ARM9:8BD10 (38)" in b for b in boxes.problems(bad, box_rows))


def test_box_rows_pad_runs_and_count_the_note():
    assert textcheck.shown("Hi!") == "Hi! "
    assert textcheck.shown("c0004Yes") == "Yes "
    assert textcheck.shown("La♪") == "La♪ "
    assert textcheck.shown("[blank]") == ""


def test_mask_hides_latin_codes_in_step_only():
    font = FakeFont({b"\x88\x9f": "Hi"})
    data = b"\x00\x88\x9f\x82\xa0\x00\x88\x9f\x00"
    assert p.mask(data, [1], font) == b"\x00  \x82\xa0\x00\x88\x9f\x00"


@needs_rom
def test_vacated_reader_is_caught(original):
    _, cart = original
    arm = bytearray(cart.arm9)
    assert p.vacated_readers(bytes(arm)) == []
    _, texts = p.arm9_texts(bytes(arm))
    pos = min(texts)
    struct.pack_into("<I", arm, 0x100, 0x2000000 + pos + 2)      # a reader two bytes into a translated string
    assert any(f"points to {pos + 2:X}" in b for b in p.vacated_readers(bytes(arm)))


# ---- phase 7 review round 2 regression tests ----
import shutil  # noqa: E402

import batches  # noqa: E402
import jp_left  # noqa: E402


def test_blank_rules_in_batches(tmp_path, monkeypatch):
    entries = [
        {"id": "ADD0000:101C", "group": "choice", "jp": "おそうじ", "en": "[blank]", "max": 34, "lines": 1},
        {"id": "D:1", "group": "dialogue", "jp": "あ", "en": "Hello there.", "max": 30, "lines": 1, "dup": "D:1"},
        {"id": "D:2", "group": "dialogue", "jp": "い", "en": "[blank]", "max": 30, "lines": 1, "dup": "D:1"},
        {"id": "D:3", "group": "dialogue", "jp": "う", "en": "[blank]", "max": 30, "lines": 1, "dup": "D:3"},
        {"id": "D:4", "group": "dialogue", "jp": "え", "en": "[blank]", "max": 30, "lines": 1, "dup": "D:3"},
        {"id": "S:1", "group": "dialogue", "jp": "お", "en": "[blank]{lf}Hello there.", "max": 30, "lines": 2},
        {"id": "S:2", "group": "dialogue", "jp": "か", "en": "[blank]", "max": 30, "lines": 2},
        {"id": "S:3", "group": "dialogue", "jp": "き", "en": "[blank]{lf}[blank]", "max": 30, "lines": 2},
        {"id": "S:4", "group": "dialogue", "jp": "く", "en": "Hi [blank]", "max": 30, "lines": 1},
    ]
    (tmp_path / "T.json").write_text(json.dumps({"entries": entries}), encoding="utf8")
    monkeypatch.setattr(batches, "SCRIPT", tmp_path)
    batches._KEY.clear(), batches._BOX.clear(), batches._EN.clear()
    by_id = batches.index()
    assert any("[blank]" in m for m in batches.problems(by_id["ADD0000:101C"], "[blank]", []))
    assert batches.problems(by_id["D:2"], "[blank]", []) == []
    assert any("[blank]" in m for m in batches.problems(by_id["D:3"], "[blank]", []))
    assert any("[blank]" in m for m in batches.problems(by_id["D:4"], "[blank]", []))
    assert batches.problems(by_id["S:1"], "[blank]{lf}Hello there.", []) == []
    assert any("[blank]" in m for m in batches.problems(by_id["S:2"], "[blank]", []))
    assert any("[blank]" in m for m in batches.problems(by_id["S:3"], "[blank]", []))
    assert any("entire line" in m for m in batches.problems(by_id["S:4"], "Hi [blank]", []))


@needs_rom
def test_blank_choice_rejected_by_builder(tmp_path, monkeypatch):
    en_dir = tmp_path / "en"
    shutil.copytree(insert.TEXT, en_dir)
    path = en_dir / "ADD0000.tsv"
    lines = path.read_text(encoding="utf8").splitlines(keepends=True)
    hit = [i for i, ln in enumerate(lines) if ln.startswith("ADD0000:101C\t")]
    assert hit
    lines[hit[0]] = "ADD0000:101C\t[blank]\n"
    path.write_text("".join(lines), encoding="utf8", newline="\n")
    monkeypatch.setattr(insert, "TEXT", en_dir)
    with pytest.raises(insert.BuildError, match=r"ADD0000:101C.*\[blank\]"):
        insert.build(ROM, tmp_path / "out.nds")


@needs_rom
def test_deleted_non_kana_translation_fails_lint_and_readback(original, tmp_path, monkeypatch):
    _, cart = original
    en_dir = tmp_path / "en"
    shutil.copytree(insert.TEXT, en_dir)
    path = en_dir / "AYUM0010.tsv"
    lines = [ln for ln in path.read_text(encoding="utf8").splitlines(keepends=True)
             if not ln.startswith("AYUM0010:405D\t")]
    path.write_text("".join(lines), encoding="utf8", newline="\n")
    monkeypatch.setattr(textcheck, "TEXT", en_dir)
    monkeypatch.setattr(insert, "TEXT", en_dir)
    bad = textcheck.lint(textcheck.clean_script(tmp_path), shots=False)
    assert any("AYUM0010:405D" in m and "no English" in m for m in bad), bad
    rb_bad = []
    p.check_scripts(cart, cart, FakeFont({}), set(), rb_bad, {})
    assert any("AYUM0010:405D" in m and "keep_jp.txt" in m for m in rb_bad), rb_bad


def test_retained_entries_reach_box_gate_with_native_widths_and_digits(tmp_path):
    rows = [
        {"id": "ARM9:8A92C", "group": "toll", "jp": "%sＰｔｓ．", "en": ""},
        {"id": "ARM9:8BA8C", "group": "price", "jp": "Ｐｔｓ.", "en": ""},
        {"id": "ARM9:8B12C", "group": "locked", "jp": "？？？？？", "en": ""},
        {"id": "ARM9:949F0", "group": "turn", "jp": "ＲＩＧＨＴ{lf}ＬＥＦＴ{lf}ＴＵＲＮ", "en": ""},
        {"id": "MARI0010:2C1C", "group": "dialogue", "jp": "…" * 14, "en": ""},
    ]
    (tmp_path / "ARM9.json").write_text(json.dumps({"entries": rows}), encoding="utf8")
    spec = boxes.read_tsv(textcheck.BOXES, 3)
    got = textcheck.box_rows(tmp_path)
    by_id = {r[0]: r for r in got}
    assert boxes.longest(by_id["ARM9:8A92C"][3]) == 18
    assert boxes.longest(by_id["ARM9:8BA8C"][3]) == 17
    assert boxes.longest(by_id["ARM9:8B12C"][3]) == 10
    assert boxes.longest(by_id["ARM9:949F0"][3]) == 10
    assert boxes.longest(by_id["MARI0010:2C1C"][3]) == 28
    assert not [b for b in boxes.problems(got, spec) if "no shot" not in b]
    tight = [[r[0], r[1], "1" if r[0] in ("toll", "price", "locked", "turn") else r[2], *r[3:]] for r in spec]
    errs = [b for b in boxes.problems(got, tight) if "no shot" not in b]
    for grp in ("toll", "price", "locked", "turn"):
        assert any(e.startswith(f"{grp}:") for e in errs), errs
    assert boxes.cells(textcheck.native_shown("…" * 16)) == 32


def test_arm9_requires_stored_line_breaks():
    entry = {"id": "ARM9:8B200", "group": "help", "jp": "会話の履歴表示　　Ｘボタン{lf}会話のスキップ　　Ｙボタン{lf}",
             "en": "", "max": 28, "lines": 3}
    assert batches.problems(entry, "Message log:   X Button{lf}Skip text:     Y Button{lf}", []) == []
    bad = batches.problems(entry, "Message log:   X Button{lf}Skip text:     Y Button", [])
    assert any("line breaks" in m for m in bad), bad


def test_jp_left_raw_sjis_covers_both_byte_phases():
    raw = bytes.fromhex("89 93 FA 96 7B")       # 89 93 masks 93 FA 96 7B (日本) in single-phase scan
    runs = sorted(set(jp_left.scan_sjis_phase(raw, jp_left.sjis_char, 0, len(raw), 2, 0))
                  | set(jp_left.scan_sjis_phase(raw, jp_left.sjis_char, 0, len(raw), 2, 1)))
    assert runs == [(1, 5)]
    assert raw[1:5].decode("shift_jis") == "日本"
