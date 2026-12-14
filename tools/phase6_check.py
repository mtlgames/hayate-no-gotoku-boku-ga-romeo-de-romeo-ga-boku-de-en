"""Phase 6 (Translate) done-when, as one command.

    python -X utf8 tools/phase6_check.py

Exit 0 only when:
1. `tools/batches.py check` exits 0 (every entry translated and within its limits, glossary terms kept);
2. the story pass is current: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` exits 0
   (every chapter part has an ok/fixed verdict newer than its last change);
3. every graphics group in gfx/groups.tsv has gfx/<group>.tsv and English PNGs in gfx/out/<group>/
   (a group kept in Japanese is listed in docs/decisions.md as "kept Japanese: <group>");
4. all those PNGs import together (`gfx.apply`) with no error and no warning.
"""
import subprocess
import sys
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))


def run(label, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    print(f"[{'ok' if r.returncode == 0 else 'FAIL'}] {label}: " + " | ".join(tail))
    return r.returncode == 0


def graphics():
    import gfx
    decisions = (ROOT / "docs/decisions.md").read_text(encoding="utf8")
    groups = [line.split("\t")[0] for line in (ROOT / "gfx/groups.tsv").read_text(encoding="utf8").splitlines()[1:]
              if line.strip() and not line.startswith("#")]
    missing, pngs = [], []
    for g in groups:
        if f"kept Japanese: {g}" in decisions:
            continue
        out = sorted((ROOT / "gfx/out" / g).glob("*.png"))
        if not (ROOT / "gfx" / f"{g}.tsv").exists() or not out:
            missing.append(g)
        pngs += out
    if missing:
        print(f"[FAIL] graphics: groups not redrawn: {' '.join(missing)}")
        return False
    try:
        res = gfx.apply(gfx.Cart(None), pngs)
    except gfx.GfxError as ex:
        print(f"[FAIL] graphics import: {ex}")
        return False
    if res.warnings:
        print(f"[FAIL] graphics import: {len(res.warnings)} warnings, first: {res.warnings[0]}")
        return False
    print(f"[ok] graphics: {len(groups)} groups, {len(pngs)} images import cleanly")
    return True


def main():
    ok = run("batches.py check", [sys.executable, "-X", "utf8", "tools/batches.py", "check"])
    ok &= run("story pass", [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
                             "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    ok &= graphics()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
