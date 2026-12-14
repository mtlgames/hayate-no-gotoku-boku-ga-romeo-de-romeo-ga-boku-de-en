"""Build readable Visual-QA contact sheets (EN and matching JP twins) from cold-boot states via $SKILL/scripts/sheet.py.

    python -X utf8 tools/qa_sheets.py

Reads work/states/<scene>.png (English) and work/qa/states_jp/<scene>.png (original Japanese) for every scene in
tools/debug/scenes.tsv, writing:
- work/qa/tour/ui_NN.png      (menu/UI/minigame/graphics full 256x384 frames, --div 1, 2x2)
- work/qa/tour/dlg_NN.png     (story dialogue scenes, bottom screen 0,192,256,192 cropped at --zoom 2, 2x2)
- work/qa/tour/end_NN.png     (bad & route endings, bottom screen 0,192,256,192 cropped at --zoom 2, 2x2)
and exact same-named JP twins in work/qa/tour_jp/.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

SHEET = Path(SCRIPTS) / "sheet.py"
SCENES_TSV = ROOT / "tools/debug/scenes.tsv"
EN_DIR = ROOT / "work/states"
JP_DIR = ROOT / "work/qa/states_jp"
OUT_EN = ROOT / "work/qa/tour"
OUT_JP = ROOT / "work/qa/tour_jp"

UI_LINKED = {
    "ZDEBUG", "history", "choices", "map", "clean", "retro", "meter", "dance",
    "elevator", "pudding", "sumo", "mahjong", "hamster", "shoot", "bad", "karaoke",
}
STORY_PREFIXES = ("DEMO", "PROLOGUE", "ADD", "AYUM", "HINA", "ISUM", "MARI", "NAGI", "SAKU", "BUTLER", "TOEND", "ZMINIGAME")


def read_scenes():
    out = []
    for line in SCENES_TSV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line.split("\t")[0])
    return out


def classify(scenes):
    ui, dlg, end = [], [], []
    for s in scenes:
        if s.startswith("bad_") or s.endswith("_end") or s.startswith(("add0_end", "add1_end", "add2_end", "add3_end")) or s in ("isum_normal", "ayum_continue"):
            end.append(s)
        elif s in UI_LINKED or s[0].islower():
            ui.append(s)
        elif s.startswith(STORY_PREFIXES):
            dlg.append(s)
        else:
            ui.append(s)
    return ui, dlg, end


def make_group(prefix, names, crop, zoom, div, per_sheet=4):
    OUT_EN.mkdir(parents=True, exist_ok=True)
    OUT_JP.mkdir(parents=True, exist_ok=True)
    made = 0
    for idx, k in enumerate(range(0, len(names), per_sheet), 1):
        chunk = names[k:k + per_sheet]
        for src_dir, dst_dir in ((EN_DIR, OUT_EN), (JP_DIR, OUT_JP)):
            files = [str(src_dir / f"{n}.png") for n in chunk]
            missing = [f for f in files if not Path(f).is_file()]
            if missing:
                raise FileNotFoundError(f"Missing state shot: {missing[0]}")
            out = dst_dir / f"{prefix}_{idx:02d}.png"
            cmd = [sys.executable, "-X", "utf8", str(SHEET), *files,
                   "--cols", "2", "--max", str(per_sheet), "--changed", "0", "--out", str(out)]
            if crop:
                cmd += ["--crop", crop]
            if zoom:
                cmd += ["--zoom", str(zoom)]
            if div:
                cmd += ["--div", str(div)]
            subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        made += 1
    return made


BG_SCENES = ["AYUM0071", "AYUM0070", "AYUM0090", "HINA0006", "AYUM0010", "ADD3000", "bad", "credits"]


def main():
    scenes = read_scenes()
    ui, dlg, end = classify(scenes)
    print(f"scenes={len(scenes)}: ui={len(ui)}, dlg={len(dlg)}, end={len(end)}")
    # Remove old ui_*.png and bg_*.png so sheet counts stay exact
    for d in (OUT_EN, OUT_JP):
        for pat in ("ui_*.png", "bg_*.png"):
            for old in d.glob(pat):
                old.unlink()
    n_ui = make_group("ui", ui, crop=None, zoom=2, div=None, per_sheet=2)
    n_dlg = make_group("dlg", dlg, crop="0,192,256,192", zoom=2, div=None, per_sheet=4)
    n_end = make_group("end", end, crop="0,192,256,192", zoom=2, div=None, per_sheet=4)
    n_bg = make_group("bg", BG_SCENES, crop=None, zoom=2, div=None, per_sheet=2)
    print(f"built {n_ui + n_dlg + n_end + n_bg} EN+JP sheet pairs ({n_ui} ui, {n_dlg} dlg, {n_end} end, {n_bg} bg) in work/qa/tour/")


if __name__ == "__main__":
    main()
