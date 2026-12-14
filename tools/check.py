"""check.py: the one-command check (pre-commit hook, release chain). Exit 1 on any failure.

Runs every test under tests/ and, once script/ exists, batches.py check (translation lint)."""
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
    if (ROOT / "tools/batches.py").exists() and (ROOT / "script").is_dir():
        if run(["tools/batches.py", "check"]):
            failed.append("batches.py check")
    if failed:
        sys.exit("check failed: " + ", ".join(failed))
    print("check ok")


if __name__ == "__main__":
    main()
