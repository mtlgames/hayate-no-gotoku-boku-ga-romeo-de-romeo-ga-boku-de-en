"""Work through docs/polish.md (the reviewers' Minor findings).

    python -X utf8 tools/polish.py split [N]   # unticked items -> work/polish/wK.txt, by batch (no file shared)
    python -X utf8 tools/polish.py tick        # tick every item that has a verdict in work/polish/wK.result.txt

Each worklist line is `P<line>\\t<batches>\\t<finding>`. A result line is `P<line>\\tapplied|kept\\t<note>`.
"""
import glob
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/polish.md"
WORK = ROOT / "work/polish"


def batch_index():
    """{bank: [(offset, batch)]} from the batch files."""
    index = {}
    for f in sorted(glob.glob(str(ROOT / "work/tl/b*.out.tsv"))):
        batch = Path(f).name.split(".")[0]
        for row in Path(f).read_text(encoding="utf-8").split("\n"):
            m = re.match(r"([A-Z0-9_]+):([0-9A-F]+)\t", row)
            if m:
                index.setdefault(m[1], []).append((int(m[2], 16), batch))
    return {k: sorted(v) for k, v in index.items()}


def batches_of(line, index):
    """Batches holding the ids a finding names (a bare offset keeps the previous bank)."""
    found, bank = set(), None
    head = line.split(" - ")[0]
    for m in re.finditer(r"(?:\b([A-Z][A-Z0-9_]+):)?\b([0-9A-F]{2,6})\b", head):
        bank = m[1] or bank
        rows = index.get(bank)
        if rows:
            at = int(m[2], 16)
            found.add(next((b for o, b in rows if o >= at), rows[-1][1]))
    return sorted(found)


def split(n):
    index = batch_index()
    items = [(i, l) for i, l in enumerate(DOC.read_text(encoding="utf-8").split("\n"), 1) if l.startswith("- [ ]")]
    rows = sorted((batches_of(l[6:], index) or ["b999"], i, l[6:]) for i, l in items)
    WORK.mkdir(parents=True, exist_ok=True)
    parts, size, last = [[]], len(rows) / n, None
    for batches, i, text in rows:
        if len(parts) < n and len(parts[-1]) >= size and batches[0] != last:
            parts.append([])
        parts[-1].append(f"P{i}\t{','.join(batches)}\t{text}")
        last = batches[-1]
    for k, part in enumerate(parts, 1):
        (WORK / f"w{k}.txt").write_text("\n".join(part) + "\n", encoding="utf-8")
        used = sorted({b for r in part for b in r.split("\t")[1].split(",")})
        print(f"w{k}: {len(part)} items, {used[0]}..{used[-1]}")


def tick():
    done = {}
    for f in sorted(WORK.glob("w*.result.txt")):
        for row in f.read_text(encoding="utf-8").split("\n"):
            m = re.match(r"P(\d+)\t(applied|kept)\b\t?(.*)", row)
            if m:
                done[int(m[1])] = (m[2], m[3].strip())
    lines = DOC.read_text(encoding="utf-8").split("\n")
    for i, (verdict, note) in done.items():
        if lines[i - 1].startswith("- [ ]"):
            tail = "" if verdict == "applied" else f" (kept: {note})"
            lines[i - 1] = "- [x]" + lines[i - 1][5:] + tail
    DOC.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    left = sum(l.startswith("- [ ]") for l in lines)
    print(f"{len(done)} verdicts; {left} unticked")


if __name__ == "__main__":
    if sys.argv[1:2] == ["split"]:
        split(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    elif sys.argv[1:2] == ["tick"]:
        tick()
    else:
        sys.exit(__doc__)
