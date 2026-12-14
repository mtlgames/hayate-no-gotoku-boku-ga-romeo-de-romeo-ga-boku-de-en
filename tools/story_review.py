"""Story-pass reviews of chapter parts through the review agent (docs/decisions.md D8: codex), in parallel.

    python -X utf8 tools/story_review.py [PART ..] [--jobs 3] [--agent codex] [--redo] [--no-polish]

Parts come from tools/story_split.py (work/qa/story/parts/*.txt; no PART = all). Prompt = docs/story-reviewer-brief.md
+ the part + glossary + style reference + synopsis. Report -> work/qa/story/reports/<part>.md, then
`qa_gate.py verdict REPORT work/qa/story/verdicts/<part>.tsv --polish docs/polish.md` records it. Skips parts whose
report exists unless --redo (a part whose text changed after its report gets a fresh review: the report is removed
when its part file is newer). Prints one line per part.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "work/qa/story/parts"
REPORTS = ROOT / "work/qa/story/reports"
VERDICTS = ROOT / "work/qa/story/verdicts"
NO_POLISH = False  # --no-polish: re-reviews after a fix don't file their Minors again


def review(part, agent, redo):
    report = REPORTS / f"{part.stem}.md"
    if report.exists() and report.stat().st_size and (redo or part.stat().st_mtime > report.stat().st_mtime):
        report.unlink()
    if not (report.exists() and report.stat().st_size):
        prompt = "\n\n".join([
            (ROOT / "docs/story-reviewer-brief.md").read_text(encoding="utf8"),
            f"# Chapter part {part.stem} (inline; it is the whole input, read all of it)\n\n"
            + part.read_text(encoding="utf8"),
            "# glossary.md\n\n" + (ROOT / "glossary.md").read_text(encoding="utf8"),
            "# docs/style-reference.md\n\n" + (ROOT / "docs/style-reference.md").read_text(encoding="utf8"),
            "# docs/synopsis.md\n\n" + (ROOT / "docs/synopsis.md").read_text(encoding="utf8"),
        ])
        for _ in range(2):
            r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), agent,
                                "--out", str(report)], input=prompt.encode("utf8"), cwd=ROOT, capture_output=True)
            if r.returncode == 0 and report.exists() and report.stat().st_size:
                break
        else:
            return part.stem, "FAILED (review agent)"
    polish = [] if NO_POLISH else ["--polish", str(ROOT / "docs/polish.md")]
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/qa_gate.py"), "verdict", str(report),
                        str(VERDICTS / f"{part.stem}.tsv")] + polish,
                       cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    out = (r.stdout + r.stderr).strip().splitlines()
    return part.stem, (out[-1] if out else "") + ("" if r.returncode == 0 else f" (verdict exit {r.returncode})")


def main(argv):
    global NO_POLISH
    NO_POLISH = "--no-polish" in argv
    jobs, agent, redo = 3, "codex", "--redo" in argv
    if "--jobs" in argv:
        jobs = int(argv[argv.index("--jobs") + 1])
    if "--agent" in argv:
        agent = argv[argv.index("--agent") + 1]
    names = [a for a in argv if not a.startswith("--") and not a.isdigit() and a != agent]
    parts = [PARTS / f"{n}.txt" for n in names] if names else sorted(PARTS.glob("*.txt"))
    REPORTS.mkdir(parents=True, exist_ok=True)
    VERDICTS.mkdir(parents=True, exist_ok=True)
    failed = 0
    with ThreadPoolExecutor(jobs) as pool:
        for stem, line in pool.map(lambda p: review(p, agent, redo), parts):
            print(f"{stem}\t{line}", flush=True)
            failed += "FAILED" in line or "exit" in line
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
