"""Phase 6 (Translate) done-when, as one command.

    python -X utf8 tools/phase6_check.py

Exit 0 only when:
1. the tracked English (text/en/*.tsv) over a clean extraction of the ROM, in scratch space: every row is a real entry,
   `batches.py lint` passes (every entry that needs English has it, within its limits, glossary terms kept), and the
   story-pass chapter parts regenerated from it are byte for byte the parts in work/qa/story/manifest.tsv;
2. the story pass is current: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` exits 0
   (every chapter part has an ok/fixed verdict newer than its last change);
3. every redrawn graphics group in gfx/groups.tsv has gfx/<group>.tsv, and every image its stems cover (each KPC screen,
   YCE/NCE cell, 3DG texture) has gfx/out/<group>/<image>.png or a gfx/coverage.tsv row saying why not
   (notext, or kept under a ruling); see tools/gfx_coverage.py;
4. all those PNGs import together (`gfx.apply`) with no error and no warning.
"""
import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
TEXT = ROOT / "text/en"
STORY = ROOT / "work/qa/story"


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


def manifest_parts(path):
    """story manifest: part name -> sha1 of the file the reviewers judged."""
    rows = [line.split("\t") for line in path.read_text(encoding="utf8").splitlines() if line.strip()]
    return {Path(r[1]).name: r[2] for r in rows}


def tracked_text(text=TEXT, manifest=STORY / "manifest.tsv"):
    """The tracked English over a clean extraction, in scratch space: every row lands on a real entry, `batches.py lint`
    passes (every entry that needs English has it, every rule holds), and the chapter parts made from it are exactly
    the parts the story manifest recorded (same names, same bytes). Returns the problems."""
    import annotate
    import batches
    import extract
    import story_split
    from ndspy import rom
    bad = []
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        script = tmp / "script"
        cart = rom.NintendoDSRom.fromFile(str(ROOT / "rom/hayate.nds"))
        with contextlib.redirect_stdout(io.StringIO()):
            extract.dump(cart, script, "en")
        annotate.SCRIPT, annotate.TEXT = script, text
        with contextlib.redirect_stdout(io.StringIO()):
            annotate.annotate()
        ids = {p.stem: {e["id"] for e in json.loads(p.read_text(encoding="utf8"))["entries"]} for p in script.glob("*.json")}
        for tsv in sorted(text.glob("*.tsv")):
            stray = [k for k in annotate.tracked(tsv.stem) if k not in ids.get(tsv.stem, ())]
            bad += [f"{tsv.name}: {k}: no such entry in a clean extraction" for k in stray]
        batches.SCRIPT = script
        batches._KEY.clear(), batches._BOX.clear(), batches._EN.clear()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = batches.check_all(batches.index(), batches.glossary(), True)
        if rc:
            bad += ["lint: " + line for line in out.getvalue().splitlines()[:20]]
        with contextlib.redirect_stdout(io.StringIO()):
            batches.chapters(ROOT / "docs/synopsis.md", tmp / "chapters")
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = story_split.main(["--src", str(tmp / "chapters"), "--out", str(tmp / "parts"), "--script", str(script)])
        if rc:
            bad.append("story_split: " + err.getvalue().strip())
        want = manifest_parts(manifest)
        have = {p.name: hashlib.sha1(p.read_bytes()).hexdigest() for p in (tmp / "parts").glob("*.txt")}
        bad += [f"story part {n}: reviewed, but not made from the tracked English" for n in sorted(set(want) - set(have))]
        bad += [f"story part {n}: made from the tracked English, never reviewed" for n in sorted(set(have) - set(want))]
        bad += [f"story part {n}: differs from the reviewed text" for n in sorted(set(want) & set(have)) if want[n] != have[n]]
    return bad


def main():
    bad = tracked_text()
    print(f"[{'FAIL' if bad else 'ok'}] tracked English: clean extraction + text/en, lint and story parts"
          + (f": {len(bad)} problems" if bad else " match the reviewed parts"))
    for line in bad[:20]:
        print("  " + line)
    ok = not bad
    ok &= run("story pass", [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "check",
                             "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    ok &= graphics()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
