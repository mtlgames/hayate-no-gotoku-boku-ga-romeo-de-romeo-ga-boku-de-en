"""Phase 6 (Translate) done-when, as one command.

    python -X utf8 tools/phase6_check.py

Exit 0 only when:
1. `tools/batches.py check` exits 0 (every entry translated and within its limits, glossary terms kept);
2. the story pass is current: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` exits 0
   (every chapter part has an ok/fixed verdict newer than its last change);
3. every redrawn graphics group in gfx/groups.tsv has gfx/<group>.tsv, and every image its stems cover (each KPC screen,
   YCE/NCE cell, 3DG texture) has gfx/out/<group>/<image>.png or a gfx/coverage.tsv row saying why not
   (notext, or kept under a ruling); see tools/gfx_coverage.py;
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
    import gfx_coverage as cov
    groups = cov.read_groups()
    outs = cov.outputs(groups)
    no_tsv = [g for g in groups if outs[g] and not (ROOT / "gfx" / f"{g}.tsv").exists()]   # all-kept groups need none
    if no_tsv:
        print(f"[FAIL] graphics: redrawn groups without gfx/<group>.tsv: {' '.join(no_tsv)}")
        return False
    cart = gfx.Cart(None)
    try:
        manifest = cov.read_manifest()
    except ValueError as ex:
        print(f"[FAIL] graphics coverage: {ex}")
        return False
    bad = cov.problems(cov.surveyed(cart, groups), outs, manifest)
    if bad:
        print(f"[FAIL] graphics coverage: {len(bad)} problems, first: {bad[0]}")
        return False
    print(f"[ok] graphics coverage: every surveyed image redrawn or listed in gfx/coverage.tsv ({len(manifest)} rows)")
    pngs = sorted(p for g in groups for p in (ROOT / "gfx/out" / g).glob("*.png"))
    try:
        res = gfx.apply(cart, pngs)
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
