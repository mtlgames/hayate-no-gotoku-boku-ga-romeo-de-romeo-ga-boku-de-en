"""Phase 8 (QA in the emulator) done-when, as one command.

    python -X utf8 tools/phase8_check.py

Exit 0 only when:
1. rom/hayate.nds matches rom.sha1 (check_rom) and build/hayate_en.nds exists;
2. smoke passes on build/hayate_en.nds (emu.py --route tools/routes/boot.txt --smoke);
3. visual-QA gate exits 0 (qa_gate.py check work/qa/manifest.tsv work/qa/verdicts) over all zoomed EN|JP sheets
   (all 184 cold-boot scenes, multi-frame graphics/credits/title/quiz/mahjong/options/password/boss/poster tours,
   dialogue progressions, and both stress-save menu tours);
4. stress saves (work/saves/stress_full.dsv, work/saves/stress_zero.dsv) exist (>= 8 KB) and all 8 stress menu sheets
   are present in work/qa/manifest.tsv;
5. choice and centred boxes pass inkbox.py (tools/inkbox_check.py);
6. textcover.py exits 0 over work/qa/cover against build/strings.tsv (all 32,888 displayed strings shown);
7. runtime leftover-Japanese scan (tools/jp_left.py --log --tbl build/en.tbl) exits 0 on both work/qa/drawlog and
   work/qa/cover (0 drawn strings with Japanese).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
from skill import SCRIPTS  # noqa: E402

BUILT = ROOT / "build/hayate_en.nds"
STRESS_SAVES = ("work/saves/stress_full.dsv", "work/saves/stress_zero.dsv")
STRESS_SHEETS = (
    "stress_full_01a", "stress_full_01b", "stress_full_02a", "stress_full_02b",
    "stress_full_03a", "stress_full_03b", "stress_zero_01a", "stress_zero_01b",
)


def run(label, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    tail = [ln.strip() for ln in (r.stdout + "\n" + r.stderr).splitlines() if ln.strip()][-3:]
    ok = r.returncode == 0
    print(f"[{'ok' if ok else 'FAIL'}] {label}: " + " | ".join(tail))
    if not ok:
        for ln in (r.stdout + "\n" + r.stderr).splitlines()[:25]:
            if ln.strip():
                print("  " + ln)
    return ok


def check_stress():
    bad = []
    for rel in STRESS_SAVES:
        p = ROOT / rel
        if not p.is_file() or p.stat().st_size < 8192:
            bad.append(f"missing or empty stress save: {rel}")
    manifest = ROOT / "work/qa/manifest.tsv"
    ids = {ln.split("\t")[0] for ln in manifest.read_text(encoding="utf-8").splitlines() if "\t" in ln} if manifest.exists() else set()
    missing = [s for s in STRESS_SHEETS if s not in ids]
    if missing:
        bad.append(f"stress sheets missing from manifest: {', '.join(missing)}")
    ok = not bad
    print(f"[{'ok' if ok else 'FAIL'}] stress saves & manifest coverage: " + ("; ".join(bad) if bad else f"{len(STRESS_SAVES)} saves, {len(STRESS_SHEETS)} sheets"))
    return ok


def main():
    check_rom.check()
    if not BUILT.is_file():
        print(f"[FAIL] built ROM missing: {BUILT}")
        return 1
    ok = True
    ok &= run("smoke", [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(BUILT),
                        "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"])
    ok &= run("visual-QA gate", [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "qa_gate.py"),
                                 "check", "work/qa/manifest.tsv", "work/qa/verdicts"])
    ok &= check_stress()
    ok &= run("inkbox centering", [sys.executable, "-X", "utf8", str(ROOT / "tools/inkbox_check.py")])
    ok &= run("text coverage", [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "textcover.py"),
                                "work/qa/cover", "build/strings.tsv"])
    ok &= run("runtime jp_left (drawlog)", [sys.executable, "-X", "utf8", str(ROOT / "tools/jp_left.py"),
                                            "--log", "work/qa/drawlog", "--tbl", "build/en.tbl"])
    ok &= run("runtime jp_left (full 32,888 cover)", [sys.executable, "-X", "utf8", str(ROOT / "tools/jp_left.py"),
                                                      "--log", "work/qa/cover", "--tbl", "build/en.tbl"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
