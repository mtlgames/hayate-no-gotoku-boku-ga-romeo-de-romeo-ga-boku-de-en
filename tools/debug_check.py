"""Cold-boot scene library, game-written save and multi-page message viewer."""
import argparse
from collections import Counter
from pathlib import Path
import shutil
import subprocess
import sys

from ndspy import rom

import check_rom
from skill import SCRIPTS
from view_text import ORIGINAL, ROOT, scripts, view

sys.path.append(SCRIPTS)
import scene_states

SCENES = ROOT / "tools/debug/scenes.tsv"
WARP = ROOT / "tools/debug/warp.lua"
SAVES = ROOT / "work/saves"


def check_list():
    names = {r[0] for r in scene_states.read_scenes(SCENES)}
    required = {"DEMO", "BUTLER", "history", "choices", "ZDEBUG", "credits", "save_slot",
                "load_game", "cg_entry", "voice_entry", "costume_entry", "extra_entry"}
    losses = Counter()
    for name, script in scripts(rom.NintendoDSRom.fromFile(str(ORIGINAL))).items():
        if name.startswith(("PROLOGUE", "ADD", "AYUM", "HINA", "ISUM", "MARI", "NAGI", "SAKU")):
            required.add(name)
        if name != "ZMINIGAME":
            losses[name] = list(script.calls.values()).count("GameOver")
    for name, count in losses.items():
        if sum(s.split("_")[1] == name for s in names if s.startswith("bad_")) != count:
            raise ValueError(f"Missing or duplicate GameOver warp for {name}")
    if required - names:
        raise ValueError(f"Missing scenes: {sorted(required - names)}")


def generate(path, scenes, out, jobs):
    # DeSmuME otherwise shares its Battery folder across workers and GUI runs.
    # An empty file selects a fresh cartridge. Each run gets its own copy.
    SAVES.mkdir(parents=True, exist_ok=True)
    blank = SAVES / "cold.dsv"
    blank.write_bytes(b"")
    seed = SAVES / "intermission"
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(path),
                    "--sav", str(blank), "--out", str(seed), "--script", str(WARP),
                    "--var", "SCENE='save_slot'", "--frames", "1380", "--smoke"], check=True)
    slot = SAVES / "intermission.dsv"
    shutil.copyfile(seed / (path.stem + ".dsv"), slot)
    if slot.stat().st_size < 8192:
        raise RuntimeError("No game save written")

    rows = scene_states.read_scenes(scenes)
    names = {row[0] for row in rows}
    if not rows or len(names) != len(rows):
        raise ValueError("Empty or duplicate scene list")
    run = scene_states.emu_run

    def isolated(rom, folder, *args):
        sav = slot if Path(folder).name in {"load_slot", "delete_prompt", "load_game"} else blank
        for attempt in range(3):
            rc, log = run(rom, folder, *args, "--sav", str(sav))
            if rc not in (-1, 0xFFFFFFFF) or attempt == 2:
                return rc, log
            print(f"DeSmuME exited -1 in {folder}, retrying cold boot", flush=True)

    scene_states.emu_run = isolated
    try:
        result = scene_states.main(["regen", str(scenes), "--rom", str(path),
                                    "--warp", str(WARP), "--out", str(out), "--jobs", str(jobs)])
    finally:
        scene_states.emu_run = run
    if result:
        raise SystemExit(result)
    for name in names:
        for ext in ("dst", "png"):
            if not (out / f"{name}.{ext}").stat().st_size:
                raise RuntimeError(f"Missing proof for {name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, default=ORIGINAL)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--scenes", type=Path, default=SCENES)
    ap.add_argument("--out", type=Path, default=ROOT / "work/states")
    args = ap.parse_args()
    check_rom.check()
    check_list()
    generate(args.rom.resolve(), args.scenes, args.out, args.jobs)
    view(args.rom, ROOT / "work/qa/viewer", ["NAGI00082:49FB", "DEMO:102", "ARM9:8B12C"], 180)
    print("Viewer OK: 3 pages")


if __name__ == "__main__":
    main()
