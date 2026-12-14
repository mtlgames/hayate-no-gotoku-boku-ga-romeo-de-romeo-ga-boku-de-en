"""Verify centering of every choice and centred box with $SKILL/scripts/inkbox.py.

    python -X utf8 tools/inkbox_check.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

INKBOX = Path(SCRIPTS) / "inkbox.py"

# Each case: (label, shot_path_rel, [rects], extra_args)
# Tolerances match pair-encoded English (an odd-length line has one 6 px trailing space, shifting ink up to 3-4 px,
# matching or improving on the original Japanese margin differences).
CASES = [
    ("dance_input", "work/states/dance_input.png",
     ["83,256,96,24", "83,288,96,24", "83,320,96,24"], ["--ink", "0,0,0", "--diff", "80", "--tol", "3"]),
    ("locked", "work/qa/extra_runs/stress_zero_01_locked/final.png",
     ["31,274,192,20"], ["--ink", "0,0,0", "--diff", "80", "--tol", "2"]),
    ("unlock", "work/qa/extra_runs/en_tour_unlock/f000820.png",
     ["28,254,200,20", "28,274,200,20", "28,294,200,20"], ["--ink", "0,0,0", "--diff", "80", "--tol", "4"]),
    ("unlock_voice", "work/qa/extra_runs/en_tour_unlock_voice/f000820.png",
     ["28,266,200,20", "28,286,200,20"], ["--ink", "0,0,0", "--diff", "80", "--tol", "4"]),
    ("paid_warn", "work/qa/extra_runs/en_tour_paid/f001250.png",
     ["24,288,208,24"], ["--ink", "0,0,0", "--diff", "80", "--tol", "2"]),
    ("outfit_warn", "work/qa/extra_runs/stress_zero_01_outfit_warn/final.png",
     ["52,306,166,22"], ["--ink", "0,0,0", "--diff", "80", "--tol", "4"]),
    ("choices", "work/states/choices.png",
     ["24,254,208,20"], ["--ink", "0,0,0", "--diff", "100", "--tol", "4"]),
    # Quiz shuffles its options each run; odd-length pair-encoded lines carry one 6 px trailing space.
    ("quiz", "work/qa/extra_runs/en_tour_quiz/f003650.png",
     ["14,264,220,18", "14,284,220,18", "14,304,220,18", "14,324,220,18", "14,344,220,18"],
     ["--ink", "0,0,0", "--diff", "80", "--tol", "6"]),
]


def main():
    failed = 0
    for label, rel, rects, extra in CASES:
        shot = ROOT / rel
        if not shot.is_file():
            print(f"[FAIL] {label}: missing shot {rel}")
            failed += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", str(INKBOX), str(shot), *rects, *extra],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            print(f"[FAIL] {label} (rc={r.returncode}):")
            print(r.stdout.strip())
            failed += 1
        else:
            summary = "; ".join(ln.strip() for ln in r.stdout.splitlines() if ln.strip())
            print(f"[ok] {label}: {summary}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
