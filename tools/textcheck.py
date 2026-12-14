"""Strict text lint over a clean extraction, with no story-pass or local script/ dependency.

    clean_script(tmp)        extract the verified dump into tmp/script and import the tracked English (text/en)
    lint(script)             problems: stray text/en rows, `batches.py lint` (strict), the box gate
    box_rows(script)         the English as drawn, one row per string for boxes.py: each %s as the widest value
                             the game puts there, price/toll digits as five full-width nines, every odd run of
                             letters padded with the space the pair encoding adds, ♪ two cells, [blank] empty

Phase 6 adds its story comparison on top (phase6_check.tracked_text); phase 7 and tools/check.py use lint().
"""
import contextlib
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import boxes  # noqa: E402
TEXT = ROOT / "text/en"
BOXES = ROOT / "docs/boxes.tsv"
DIGITS = "９９９９９"                           # the game draws up to five full-width digits (marker export)
PIECE = re.compile(r"(%s|\{lf\}|♪|\[blank\])")
# what the game substitutes for each %s, in order: a group whose widest English goes there, or literal digits
SUBST = {"ARM9:8BD10": ("category", "bonus"), "ARM9:8A92C": (DIGITS,)}
PREFIX = {"price": DIGITS}                     # groups drawn after a number the game prints first
UNBOXED = {"data", "banner"}                   # not drawn in a game box (DS menu titles: insert.py checks bytes)


def clean_script(tmp):
    """Clean extraction of rom/hayate.nds into tmp/script with text/en imported; returns the folder."""
    import annotate
    import extract
    from ndspy import rom
    script = Path(tmp) / "script"
    cart = rom.NintendoDSRom.fromFile(str(ROOT / "rom/hayate.nds"))
    with contextlib.redirect_stdout(io.StringIO()):
        extract.dump(cart, script, "en")
    annotate.SCRIPT, annotate.TEXT = script, TEXT
    with contextlib.redirect_stdout(io.StringIO()):
        annotate.annotate()
    return script


def entries(script):
    out = {}
    for p in sorted(Path(script).glob("*.json")):
        for e in json.loads(p.read_text(encoding="utf8"))["entries"]:
            out[e["id"]] = e
    return out


def shown(text):
    """One stored line as the box draws it: c0004 dropped, each run of letters padded to even, ♪ two cells."""
    if text.startswith("c0004"):
        text = text[5:]
    out = []
    for piece in PIECE.split(text):
        if piece == "♪":
            out.append("♪ ")
        elif piece == "%s":
            out.append(piece)
        elif piece and piece != "[blank]":
            out.append(piece + " " * (len(piece) % 2))
    return "".join(out)


def native_shown(text):
    """One native Shift-JIS line sized for boxes.cells(): 2-byte CP932 glyphs whose Unicode width is ambiguous
    (like '…', '×', '△') get a trailing space so boxes.cells() counts their actual 2-cell (12 px) width."""
    if text.startswith("c0004"):
        text = text[5:]
    out = []
    for piece in PIECE.split(text):
        if piece == "%s":
            out.append(piece)
        elif piece and piece != "[blank]":
            for ch in piece:
                if len(ch.encode("cp932")) == 2 and unicodedata.east_asian_width(ch) not in "WF":
                    out.append(ch + " ")
                else:
                    out.append(ch)
    return "".join(out)


def box_rows(script):
    """[(id, group, jp, en)] as drawn (including retained native rows), newlines as \\n; raises ValueError on an
    unknown %s or an omitted displayed group."""
    every = entries(script)
    widest_jp, widest_en = {}, {}
    for e in every.values():
        g = e.get("group")
        if g in UNBOXED:
            continue
        for line in e["jp"].split("{lf}"):
            val = native_shown(line)
            if boxes.cells(val) > boxes.cells(widest_jp.get(g, "")):
                widest_jp[g] = val
        drawn = [shown(x) for x in e["en"].split("{lf}")] if e.get("en") else [native_shown(x) for x in e["jp"].split("{lf}")]
        for val in drawn:
            if boxes.cells(val) > boxes.cells(widest_en.get(g, "")):
                widest_en[g] = val
    rows = []
    for key, e in every.items():
        en, group = e.get("en"), e.get("group")
        if group in UNBOXED:
            continue
        jp_lines = [native_shown(x) for x in e["jp"].split("{lf}")]
        en_lines = [shown(x) for x in en.split("{lf}")] if en else list(jp_lines)
        src_text = en if en else e["jp"]
        fields = SUBST.get(key, ())
        if src_text.count("%s") != len(fields) and src_text.count("%s"):
            raise ValueError(f"{key}: %s with no known substitution (add it to textcheck.SUBST)")
        for field in fields:
            jp_value = field if field == DIGITS else widest_jp[field]
            en_value = field if field == DIGITS else widest_en[field]
            en_lines = _fill(en_lines, en_value)
            jp_lines = _fill(jp_lines, jp_value)
        if group in PREFIX:
            jp_lines = [PREFIX[group] + x for x in jp_lines]
            en_lines = [PREFIX[group] + x for x in en_lines]
        rows.append((key, group, r"\n".join(jp_lines), r"\n".join(en_lines)))
    displayed = {e["group"] for e in every.values() if e.get("group") not in UNBOXED}
    covered = {r[1] for r in rows}
    if displayed - covered:
        raise ValueError(f"displayed groups omitted from box gate: {sorted(displayed - covered)}")
    return rows


def _fill(lines, value):
    """Replace the first remaining %s across the lines with value."""
    out, done = [], False
    for line in lines:
        if not done and "%s" in line:
            line, done = line.replace("%s", value, 1), True
        out.append(line)
    return out


def box_problems(script, shots=True):
    rows = box_rows(script)
    spec = boxes.read_tsv(BOXES, 3)
    bad = boxes.problems(rows, spec, root=str(ROOT))
    covered = {r[1] for r in rows}
    missing = sorted({r[0] for r in spec} - covered)
    if missing:
        bad.append(f"box groups never reached the gate: {', '.join(missing)}")
    if not shots:
        bad = [b for b in bad if "no shot file" not in b]
    return ["box gate: " + b for b in bad]


def lint(script, shots=True):
    """Every text/en row names a real entry, strict batches.py lint passes, every drawn line fits its box."""
    import annotate
    import batches
    bad = []
    ids = {p.stem: {e["id"] for e in json.loads(p.read_text(encoding="utf8"))["entries"]}
           for p in Path(script).glob("*.json")}
    for tsv in sorted(TEXT.glob("*.tsv")):
        stray = [k for k in annotate.tracked(tsv.stem) if k not in ids.get(tsv.stem, ())]
        bad += [f"{tsv.name}: {k}: no such entry in a clean extraction" for k in stray]
    if not any(TEXT.glob("*.tsv")):
        bad.append("text/en: no tracked English")
    batches.SCRIPT = Path(script)
    batches._KEY.clear(), batches._BOX.clear(), batches._EN.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = batches.check_all(batches.index(), batches.glossary(), True)
    if rc:
        bad += ["lint: " + line for line in out.getvalue().splitlines()[:20]]
    try:
        bad += box_problems(script, shots)
    except ValueError as ex:
        bad.append(f"box gate: {ex}")
    return bad
