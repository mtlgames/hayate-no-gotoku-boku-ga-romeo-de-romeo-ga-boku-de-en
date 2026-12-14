"""Give punctuation-only lines their Latin form (glossary: one ellipsis), instead of the native full-width glyphs.

    python -X utf8 tools/punct_en.py        # appends to text/en/*.tsv and drops their script/keep_jp.txt rows
    python -X utf8 tools/annotate.py        # imports them into script/
    python -X utf8 tools/annotate.py export # puts text/en back in script order

Idempotent: an id that already has English is left alone.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATIN = str.maketrans("！？（）", "!?()")


def latin(jp):
    """English form of a line made only of ellipses and ！？（）, else None."""
    if not re.fullmatch("[…！？（）]+", jp):
        return None
    return re.sub("…+", "…", jp).translate(LATIN)


def main():
    keep_path = ROOT / "script/keep_jp.txt"
    keep = keep_path.read_text(encoding="utf-8").split("\n")
    ids = {l.split("\t")[0] for l in keep if "punctuation-only" in l}
    done = set()
    for path in sorted((ROOT / "script").glob("*.json")):
        rows = [(e["id"], latin(e["jp"])) for e in json.loads(path.read_text(encoding="utf-8"))["entries"]
                if e["id"] in ids and not e.get("en")]
        rows = [(k, v) for k, v in rows if v]
        if not rows:
            continue
        out = ROOT / "text/en" / f"{path.stem}.tsv"
        old = out.read_text(encoding="utf-8") if out.exists() else "id\ten\n"
        out.write_text(old + "".join(f"{k}\t{v}\n" for k, v in rows), encoding="utf-8", newline="\n")
        done |= {k for k, _ in rows}
    keep_path.write_text("\n".join(l for l in keep if l.split("\t")[0] not in done), encoding="utf-8", newline="\n")
    print(f"{len(done)} punctuation-only lines given Latin forms")


if __name__ == "__main__":
    main()
