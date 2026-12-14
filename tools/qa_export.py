"""Export QA tables from the built ROM and tracked English:
- build/text.tsv     (id, group, jp, en for boxes.py --widest and qa_gate.py --export)
- build/strings.tsv  (id, hex catalog number for textcover.py and qa_gate.py --strings)
- build/en.tbl       (Thingy table of the built 12 px NFTR for jp_left.py --log)

    python -X utf8 tools/qa_export.py [--rom build/hayate_en.nds]
"""
import argparse
import sys
import tempfile
from pathlib import Path

from ndspy import rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
import nfp  # noqa: E402
import phase7_check as p7  # noqa: E402
import textcheck  # noqa: E402
import view_text  # noqa: E402

BUILD = ROOT / "build"


def export_all(built_rom=BUILD / "hayate_en.nds"):
    check_rom.check()
    BUILD.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        script = textcheck.clean_script(d)
        rows = textcheck.box_rows(script)
        displayed_ids = {r[0] for r in rows}

    # 1. build/text.tsv
    (BUILD / "text.tsv").write_text(
        "#id\tgroup\tjp\ten\n" + "".join(f"{i}\t{g}\t{jp}\t{en}\n" for i, g, jp, en in rows),
        encoding="utf-8", newline="\n",
    )

    # 2. build/strings.tsv (displayed script + ARM9 strings only, matching view_text.catalog numbers)
    cat = [(i, key) for i, (key, _) in enumerate(view_text.catalog(built_rom), 1) if key in displayed_ids]
    missing = displayed_ids - {k for _, k in cat}
    if missing:
        raise RuntimeError(f"Displayed ids missing from view_text.catalog: {sorted(missing)[:10]}")
    (BUILD / "strings.tsv").write_text(
        "#id\taddr\n" + "".join(f"{key}\t{num:X}\n" for num, key in cat),
        encoding="utf-8", newline="\n",
    )

    # 3. build/en.tbl (maps every built NFTR 2-byte code: Latin pairs -> ASCII letters, native -> CP932 char)
    cart = rom.NintendoDSRom.fromFile(str(built_rom))
    font_data = next(m.unpack() for m in nfp.members(cart.getFileByName("ETC.NFP")) if m.name == marker.FONT)
    font = p7.Font(font_data, p7.pair_bitmaps())
    tbl_lines = ["# Built 12 px NFTR mapping for jp_left.py --log", "00={end}", "0A={lf}"]
    for b in range(0x20, 0x7F):
        tbl_lines.append(f"{b:02X}={chr(b)}")
    seen_codes = set()
    for code, _ in latin.slots(font_data):
        seen_codes.add(code)
        hx = code.hex().upper()
        letters = font.letters(code)
        if letters is not None:
            tbl_lines.append(f"{hx}={letters}")
        else:
            try:
                ch = code.decode("cp932")
            except UnicodeDecodeError:
                continue
            if len(ch) == 1 and ch not in ("\r", "\n"):
                tbl_lines.append(f"{hx}={ch}")
    # Also include native CP932 2-byte punctuation/digits/full-width Latin (0x8140..0x879F) not in latin.slots,
    # so jp_left.py steps 2 bytes over retained native symbols (Ｐｔｓ．, ×＠△＊ＡＮ, ＧＯＯＤ！) instead of reading out of phase.
    for hi in range(0x81, 0x88):
        for lo in range(0x40, 0xFD):
            if lo == 0x7F:
                continue
            code = bytes((hi, lo))
            if code in seen_codes:
                continue
            try:
                ch = code.decode("cp932")
            except UnicodeDecodeError:
                continue
            if len(ch) == 1 and ch not in ("\r", "\n"):
                tbl_lines.append(f"{code.hex().upper()}={ch}")
    (BUILD / "en.tbl").write_text("\n".join(tbl_lines) + "\n", encoding="utf-8", newline="\n")
    print(f"qa_export: {len(rows)} text rows, {len(cat)} coverage strings, {len(tbl_lines)} tbl entries -> build/")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, default=BUILD / "hayate_en.nds")
    a = ap.parse_args()
    export_all(a.rom)


if __name__ == "__main__":
    main()
