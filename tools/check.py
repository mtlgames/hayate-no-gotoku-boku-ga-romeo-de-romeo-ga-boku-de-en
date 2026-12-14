"""check.py: the one-command check (pre-commit hook, release chain). Exit 1 on any failure.

Runs every test under tests/, then tools/phase7_check.py --no-shots: the ROM hash guard, strict lint and the box gate
over a clean extraction with the tracked English (text/en, not the ignored script/ JSON), a fresh build and its
read-back, write-log and range checks, graphics coverage and the leftover-Japanese scan. Needs rom/hayate.nds
(see README); box shots (work/qa) are only required by the phase 7 check itself."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    print("$", " ".join(args), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT).returncode


def main():
    failed = []
    if (ROOT / "tests").is_dir():
        rc = run(["-m", "pytest", "-q", "tests"])
        if rc not in (0, 5):  # 5: no tests collected
            failed.append("pytest")
    if run(["tools/phase7_check.py", "--no-shots"]):
        failed.append("phase7_check.py --no-shots")
    if failed:
        sys.exit("check failed: " + ", ".join(failed))
    print("check ok")


if __name__ == "__main__":
    main()
