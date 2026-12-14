"""Independent per-batch reviews through the review agent (docs/decisions.md D8: codex), in parallel.

    python -X utf8 tools/review_batches.py b001 b002 .. [--jobs 4] [--agent codex] [--redo]

For each batch: batches.py pairs -> work/review/<b>.pairs.txt, prompt = docs/reviewer-brief.md + pairs + glossary +
style reference + synopsis premise/cast, run $SKILL/scripts/review_agent.py, report -> work/review/<b>.md.
Skips batches whose report exists unless --redo. Prints one line per batch: assessment and issue counts.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/review"


def premise():
    text = (ROOT / "docs/synopsis.md").read_text(encoding="utf8")
    start = text.index("### Premise")
    end = text.index("\n## ", start)
    return text[start:end]


def counts(report):
    out = {}
    for level in ("Critical", "Important", "Minor"):
        m = re.search(rf"#### {level}[^\n]*\n(.*?)(?=\n####|\n###|\Z)", report, re.S)
        body = m.group(1) if m else ""
        out[level] = sum(1 for line in body.splitlines() if re.match(r"\s*[-*]?\s*`?[A-Z0-9_]+:[0-9A-F]+", line))
    m = re.search(r"### Assessment\s*\n+\s*(\S[^\n]*)", report)
    return out, (m.group(1)[:60] if m else "no assessment")


def review(batch, agent, redo):
    report = OUT / f"{batch}.md"
    if report.exists() and not redo:
        return batch, report.read_text(encoding="utf8")
    pairs = OUT / f"{batch}.pairs.txt"
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "pairs", batch, "--out", str(pairs)],
                   cwd=ROOT, check=True, capture_output=True)
    prompt = "\n\n".join([
        (ROOT / "docs/reviewer-brief.md").read_text(encoding="utf8"),
        f"# Pairs for {batch}\n\n" + pairs.read_text(encoding="utf8"),
        "# glossary.md\n\n" + (ROOT / "glossary.md").read_text(encoding="utf8"),
        "# docs/style-reference.md\n\n" + (ROOT / "docs/style-reference.md").read_text(encoding="utf8"),
        "# Synopsis (premise and cast)\n\n" + premise(),
    ])
    for attempt in range(2):
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), agent,
                            "--out", str(report)], input=prompt.encode("utf8"), cwd=ROOT, capture_output=True)
        if r.returncode == 0 and report.exists():
            return batch, report.read_text(encoding="utf8")
    return batch, ""


def main(argv):
    jobs, agent, redo = 4, "codex", "--redo" in argv
    if "--jobs" in argv:
        jobs = int(argv[argv.index("--jobs") + 1])
    if "--agent" in argv:
        agent = argv[argv.index("--agent") + 1]
    batches = [a for a in argv if re.fullmatch(r"b\d{3}", a)]
    OUT.mkdir(parents=True, exist_ok=True)
    failed = 0
    with ThreadPoolExecutor(jobs) as pool:
        for batch, text in pool.map(lambda b: review(b, agent, redo), batches):
            if not text:
                print(f"{batch}\tFAILED")
                failed += 1
                continue
            c, verdict = counts(text)
            print(f"{batch}\tC{c['Critical']} I{c['Important']} M{c['Minor']}\t{verdict}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
