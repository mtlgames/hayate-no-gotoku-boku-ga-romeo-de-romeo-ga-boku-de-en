"""Phase 8 targeted emulator tours, stress-save tours, and runtime drawlog.

    python -X utf8 tools/qa_tour.py [--jobs 2]

Runs (resumably, skipping outputs newer than build/hayate_en.nds):
1. Stress saves (work/saves/stress_full.dsv with Pathos=99999 + all unlocks; stress_zero.dsv with Pathos=0 + none),
   created by the game's own encrypted save routine, then cold-boot loaded and toured through every menu screen
   (NO_RAM_CHEAT=1). Sheets written to work/qa/tour/stress_*.png (and matching JP twins where applicable).
2. Targeted multi-frame cold-boot tours on BOTH English (build/hayate_en.nds) and Japanese (rom/hayate.nds) for
   EN|JP visual-QA pairs in work/qa/tour/ & work/qa/tour_jp/:
   - tour_boot        (copyright TIT_BG01, narrator intro, opening dialogue)
   - tour_title       (RTIT title intro + settled title screen + RTIT_3D001)
   - tour_cheap_title (CTIT two-line cards + choices)
   - tour_credits_1..4 (full credits roll STFR_CE001-STFR_CE017)
   - tour_quiz        (BUTLER/quiz tiger title TG_TBG_C01/TG_WCE_A01, question list, results)
   - tour_mahjong     (mahjong puzzle MNG9_BG01-6, MNG9_CE02)
   - tour_password    (password screen, falling glyphs, wrong password rejection PSW_BG002, unlock, unlock_voice)
   - tour_options     (options + System Voice cycling all 8 characters incl. Voice + reset)
   - tour_paid_warn   (paid choice + toll + warning, outfit_warn, locked voice, monologue)
   - tour_boss_plate  (NAGI00061 advanced to TERL "Boss" nameplate + Voice of Heaven)
   - tour_chapters_1..2 (multi-page dialogue progressions at --zoom 2 across main routes)
3. Runtime drawlog (tools/debug/drawlog_nds.lua --debugger) into work/qa/drawlog/ + jp_left.py --log check +
   verification of ARM9:92F6C-92F7C (下右左上) password comparison data.
"""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

EMU = Path(SCRIPTS) / "emu.py"
SHEET = Path(SCRIPTS) / "sheet.py"
EN_ROM = ROOT / "build/hayate_en.nds"
JP_ROM = ROOT / "rom/hayate.nds"
RAW = ROOT / "work/qa/extra_runs"
OUT_EN = ROOT / "work/qa/tour"
OUT_JP = ROOT / "work/qa/tour_jp"
SAVES = ROOT / "work/saves"
DRAWLOG = ROOT / "work/qa/drawlog"


def run_emu(rom_path, out_dir, sav, frames, extra_args):
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(EMU), str(rom_path),
           "--out", str(out_dir), "--sav", str(sav), "--frames", str(frames), "--smoke", *extra_args]
    for attempt in range(3):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return
        if r.returncode not in (-1, 0xFFFFFFFF) and attempt == 2:
            raise RuntimeError(f"emu failed in {out_dir} (rc={r.returncode}):\n{r.stderr[-300:]}\n{r.stdout[-300:]}")
    raise RuntimeError(f"emu failed after 3 attempts in {out_dir}")


def make_sheet(files, out_png, crop=None, zoom=None, div=None, cols=2):
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(SHEET), *[str(f) for f in files],
           "--cols", str(cols), "--max", str(max(4, len(files))), "--changed", "0", "--out", str(out_png)]
    if crop:
        cmd += ["--crop", crop]
    if zoom:
        cmd += ["--zoom", str(zoom)]
    if div:
        cmd += ["--div", str(div)]
    subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


def make_stress_saves():
    SAVES.mkdir(parents=True, exist_ok=True)
    blank = SAVES / "cold.dsv"
    blank.write_bytes(b"")
    rom_mtime = EN_ROM.stat().st_mtime_ns
    for kind in ("full", "zero"):
        dst = SAVES / f"stress_{kind}.dsv"
        if dst.exists() and dst.stat().st_size >= 8192 and dst.stat().st_mtime_ns >= rom_mtime:
            print(f"  stress_{kind}.dsv (cached)", flush=True)
            continue
        seed = SAVES / f"seed_stress_{kind}"
        run_emu(EN_ROM, seed, blank, 1380, [
            "--script", "tools/debug/warp.lua", "--script", "tools/debug/make_stress_save.lua",
            "--var", "SCENE='save_slot'", "--var", f"STRESS='{kind}'",
        ])
        shutil.copyfile(seed / (EN_ROM.stem + ".dsv"), dst)
        if dst.stat().st_size < 8192:
            raise RuntimeError(f"stress_{kind}.dsv was not written")
        # Prove cold-boot load with NO_RAM_CHEAT=1
        chk = RAW / f"stress_{kind}_load_check"
        run_emu(EN_ROM, chk, dst, 1450, [
            "--script", "tools/debug/warp.lua",
            "--var", "SCENE='load_game'", "--var", "NO_RAM_CHEAT=1",
            "--var", "SCENE_FLAG=0x238D090", "--var", "SCENE_VAL=0x0D",
        ])
        if "SCENE_OK load_game" not in (chk / "log.txt").read_text(encoding="utf-8", errors="replace"):
            raise RuntimeError(f"stress_{kind}.dsv failed cold-boot load_game verification")
        print(f"  stress_{kind}.dsv created & cold-boot load verified", flush=True)


def run_stress_tours(jobs):
    rom_mtime = EN_ROM.stat().st_mtime_ns
    # First run a single chained load from stress_full.dsv (load_slot -> Intermission -> Costumes -> Nagi Costumes)
    # so Intermission and Costumes display the real loaded 99999 pathos!
    chain_out = RAW / "stress_full_chain"
    chain_done = chain_out / "final.png"
    if not (chain_done.exists() and chain_done.stat().st_mtime_ns >= rom_mtime):
        # mode=9 (load) with no warp inputs; route opens File 01 (720) -> Load and Start -> Intermission (1020)
        # -> down, down, a -> Costumes (dress, 1360) -> right, a -> Nagi Costumes (outfit_price, 1600).
        run_emu(EN_ROM, chain_out, SAVES / "stress_full.dsv", 1680, [
            "--script", "tools/debug/warp.lua", "--var", "SCENE='load'", "--var", "NO_RAM_CHEAT=1",
            "--route-str", "640 -;5 a;100 -;5 a;260 -;5 down;45 -;5 down;45 -;5 a;220 -;5 right;50 -;5 a;220 -",
            "--shots", "720,1020,1360,1600",
        ])

    cases = [
        # (sheet_id, save_kind, [(label, scene, frames, route_str, jp_state)])
        ("stress_full_01", "full", [
            ("load_slot", None, 0, str(chain_out / "f000720.png"), "load_slot"),
            ("intermission", None, 0, str(chain_out / "f001020.png"), "intermission"),
            ("gallery", "gallery", 630, None, "gallery"),
            ("extras", "extras", 630, None, "extras"),
        ]),
        ("stress_full_02", "full", [
            ("cg_list", "cg_list", 700, None, "cg_list"),
            ("voice_list", "voice_list", 720, None, "voice_list"),
            ("voice_entry", "voice_entry", 900, None, "voice_entry"),
            ("costume_list", "costume_list", 720, None, "costume_list"),
        ]),
        ("stress_full_03", "full", [
            ("costume_entry", "costume_entry", 900, None, "costume_entry"),
            ("dress", None, 0, str(chain_out / "f001360.png"), "dress"),
            ("outfit_price", None, 0, str(chain_out / "f001600.png"), "outfit_price"),
            ("wardrobe", "wardrobe", 630, None, "wardrobe"),
        ]),
        ("stress_zero_01", "zero", [
            ("load_slot", "load_slot", 760, None, "load_slot"),
            ("gallery", "gallery", 630, None, "gallery"),
            ("locked", "locked", 900, None, "voice_entry"),
            ("outfit_warn", "outfit_warn", 1100, "850 -;5 t130,125;140 -;5 t130,125;100 -", "outfit_price"),
        ]),
    ]

    def run_one(item):
        sheet_id, kind, label, scene, frames, route, _ = item
        if scene is None:
            return Path(route)
        out = RAW / f"{sheet_id}_{label}"
        shot = out / "final.png"
        if shot.exists() and shot.stat().st_mtime_ns >= rom_mtime:
            return shot
        extra = ["--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var", "NO_RAM_CHEAT=1"]
        if route:
            extra += ["--route-str", route]
        run_emu(EN_ROM, out, SAVES / f"stress_{kind}.dsv", frames, extra)
        return shot

    work = [(sid, k, lb, sc, fr, rt, jp_st) for sid, k, items in cases for lb, sc, fr, rt, jp_st in items]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run_one, work))

    jp_states = ROOT / "work/qa/states_jp"
    for sid, _, items in cases:
        files = [Path(rt) if sc is None else (RAW / f"{sid}_{lb}" / "final.png") for lb, sc, _, rt, _ in items]
        jp_files = [jp_states / f"{jp_st}.png" for *_, jp_st in items]
        make_sheet(files[:2], OUT_EN / f"{sid}a.png", zoom=2, cols=2)
        make_sheet(files[2:], OUT_EN / f"{sid}b.png", zoom=2, cols=2)
        make_sheet(jp_files[:2], OUT_JP / f"{sid}a.png", zoom=2, cols=2)
        make_sheet(jp_files[2:], OUT_JP / f"{sid}b.png", zoom=2, cols=2)
        print(f"  built {sid}a/b.png (EN+JP)", flush=True)

    # Also build 4x zoomed crop of the Whack a Hamster sequel poster (EN+JP)
    make_sheet([ROOT / "work/states/hamster.png"], OUT_EN / "tour_hamster_poster.png",
               crop="192,192,64,96", zoom=4, cols=1)
    make_sheet([jp_states / "hamster.png"], OUT_JP / "tour_hamster_poster.png",
               crop="192,192,64,96", zoom=4, cols=1)
    print("  built tour_hamster_poster.png (EN+JP)", flush=True)


def run_paired_tours(jobs):
    blank = SAVES / "cold.dsv"
    blank.write_bytes(b"")
    rom_mtime = EN_ROM.stat().st_mtime_ns

    # Each entry: (name, frames, extra_args, [(sheet_id, shot_names, crop, zoom, div)])
    specs = [
        ("tour_boot", 1700,
         ["--route-str", "950 -;5 a;200 -;5 a;200 -;5 a;300 -", "--shots", "200,900,1150,1550"],
         [("tour_boot_01", ["f000200.png", "f000900.png"], None, 2, None),
          ("tour_boot_02", ["f001150.png", "f001550.png"], None, 2, None)]),
        ("tour_title", 850,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='title'", "--shots", "480,560,630,800"],
         [("tour_title_01", ["f000480.png", "f000630.png"], None, 2, None),
          ("tour_title_02", ["f000560.png", "f000800.png"], None, 2, None)]),
        ("tour_cheap_title", 850,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='cheap_title'",
          "--route-str", "650 -;5 down;120 -", "--shots", "540,620,720,820"],
         [("tour_cheap_title_01", ["f000540.png", "f000620.png"], None, 2, None),
          ("tour_cheap_title_02", ["f000720.png", "f000820.png"], None, 2, None)]),
        ("tour_credits", 5100,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='credits'",
          "--shots", "650,950,1250,1550,1850,2150,2450,2750,3050,3350,3650,3950,4250,4550,4850,5050"],
         [("tour_credits_01", ["f000650.png", "f000950.png"], None, 2, None),
          ("tour_credits_02", ["f001250.png", "f001550.png"], None, 2, None),
          ("tour_credits_03", ["f001850.png", "f002150.png"], None, 2, None),
          ("tour_credits_04", ["f002450.png", "f002750.png"], None, 2, None),
          ("tour_credits_05", ["f003050.png", "f003350.png"], None, 2, None),
          ("tour_credits_06", ["f003650.png", "f003950.png"], None, 2, None),
          ("tour_credits_07", ["f004250.png", "f004550.png"], None, 2, None),
          ("tour_credits_08", ["f004850.png", "f005050.png"], None, 2, None)]),
        ("tour_quiz", 3700,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='quiz'", "--shots", "1050,1500,2200,3650"],
         [("tour_quiz_01", ["f001050.png", "f001500.png"], None, 2, None),
          ("tour_quiz_02", ["f002200.png", "f003650.png"], None, 2, None)]),
        ("tour_mahjong", 1400,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='mahjong'",
          "--route-str", "700 -;5 a;200 -;5 right;100 -;5 a;200 -", "--shots", "630,850,1050,1350"],
         [("tour_mahjong_01", ["f000630.png", "f000850.png"], None, 2, None),
          ("tour_mahjong_02", ["f001050.png", "f001350.png"], None, 2, None)]),
        ("tour_options_voices", 1600,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='options'",
          "--route-str", "620 -;5 down;35 -;5 down;35 -;5 down;35 -;5 right;60 -;5 right;60 -;5 right;60 -;5 right;60 -;5 right;60 -;5 right;60 -;5 right;60 -;5 right;60 -",
          "--shots", "810,940,1070,1200,1330,1460,1520,1580"],
         [("tour_options_01", ["f000810.png", "f000940.png"], None, 2, None),
          ("tour_options_02", ["f001070.png", "f001200.png"], None, 2, None),
          ("tour_options_03", ["f001330.png", "f001460.png"], None, 2, None),
          ("tour_options_04", ["f001520.png", "f001580.png"], None, 2, None)]),
        ("tour_password_err", 1200,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='password'",
          "--route-str", "650 -;5 t40,140;35 -;5 t40,140;35 -;5 t200,155;150 -",
          "--shots", "620,760,960,1150"],
         [("tour_password_01", ["f000620.png", "f000760.png"], None, 2, None),
          ("tour_password_02", ["f000960.png", "f001150.png"], None, 2, None)]),
        ("tour_unlock", 850,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='unlock'", "--shots", "820"],
         []),
        ("tour_unlock_voice", 850,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='unlock_voice'", "--shots", "820"],
         []),
        ("tour_paid", 1320,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='paid'",
          "--route-str", "735 -;5 a;400 -;5 down;80 -;5 a;70 -", "--shots", "1200,1250"],
         []),
        ("tour_monologue", 920,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='monologue'", "--shots", "900"],
         []),
        ("tour_bad_hina3", 1550,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='bad_HINA0003'", "--shots", "1500"],
         []),
        ("tour_bad_saku30", 1550,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='bad_SAKU0030'", "--shots", "1500"],
         []),
        ("tour_bad_saku50", 1550,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='bad_SAKU0050'", "--shots", "1500"],
         []),
        ("tour_bad_saku50_2", 1550,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='bad_SAKU0050_2'", "--shots", "1500"],
         []),
        ("tour_boss", 2200,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='NAGI00061'",
          "--route-str", "680 -;" + "4 y;8 -;" * 95 + "120 -",
          "--shots", "1400,1650,1900,2150"],
         [("tour_boss", ["f001400.png", "f001650.png", "f001900.png", "f002150.png"], "0,192,256,192", 2, None)]),
        ("tour_ch_prologue", 1800,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='PROLOGUE'",
          "--route-str", "700 -;5 a;180 -;5 a;180 -;5 a;180 -;5 a;180 -",
          "--shots", "680,920,1150,1400"],
         [("tour_ch_prologue", ["f000680.png", "f000920.png", "f001150.png", "f001400.png"], "0,192,256,192", 2, None)]),
        ("tour_ch_nagi", 1800,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='NAGI0001'",
          "--route-str", "700 -;5 a;180 -;5 a;180 -;5 a;180 -;5 a;180 -",
          "--shots", "680,920,1150,1400"],
         [("tour_ch_nagi", ["f000680.png", "f000920.png", "f001150.png", "f001400.png"], "0,192,256,192", 2, None)]),
        ("tour_ch_hina", 1800,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='HINA0001'",
          "--route-str", "700 -;5 a;180 -;5 a;180 -;5 a;180 -;5 a;180 -",
          "--shots", "680,920,1150,1400"],
         [("tour_ch_hina", ["f000680.png", "f000920.png", "f001150.png", "f001400.png"], "0,192,256,192", 2, None)]),
        ("tour_ch_ayum", 1800,
         ["--script", "tools/debug/warp.lua", "--var", "SCENE='AYUM0010'",
          "--route-str", "700 -;5 a;180 -;5 a;180 -;5 a;180 -;5 a;180 -",
          "--shots", "680,920,1150,1400"],
         [("tour_ch_ayum", ["f000680.png", "f000920.png", "f001150.png", "f001400.png"], "0,192,256,192", 2, None)]),
    ]

    def run_side(task):
        side, rom_path, name, frames, extra_args = task
        out = RAW / f"{side}_{name}"
        marker_file = out / "final.png"
        if marker_file.exists() and (side == "jp" or marker_file.stat().st_mtime_ns >= rom_mtime):
            return
        run_emu(rom_path, out, blank, frames, extra_args)

    tasks = [(side, rom_path, name, frames, extra)
             for name, frames, extra, _ in specs
             for side, rom_path in (("en", EN_ROM), ("jp", JP_ROM))]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run_side, tasks))

    for name, _, _, sheets in specs:
        for sid, shots, crop, zoom, div in sheets:
            for side, dst in (("en", OUT_EN), ("jp", OUT_JP)):
                make_sheet([RAW / f"{side}_{name}" / s for s in shots], dst / f"{sid}.png",
                           crop=crop, zoom=zoom, div=div, cols=2)
            print(f"  built {sid}.png (EN+JP)", flush=True)

    # Combine unlock, unlock_voice, paid (1200, 1250), monologue into zoomed EN+JP sheets
    for side, dst in (("en", OUT_EN), ("jp", OUT_JP)):
        make_sheet([RAW / f"{side}_tour_unlock" / "f000820.png",
                    RAW / f"{side}_tour_unlock_voice" / "f000820.png"],
                   dst / "tour_unlock.png", zoom=2, cols=2)
        make_sheet([RAW / f"{side}_tour_paid" / "f001200.png",
                    RAW / f"{side}_tour_paid" / "f001250.png"],
                   dst / "tour_paid.png", zoom=2, cols=2)
        make_sheet([RAW / f"{side}_tour_monologue" / "f000900.png"],
                   dst / "tour_monologue.png", crop="0,192,256,192", zoom=2, cols=1)
        make_sheet([
            RAW / f"{side}_tour_bad_hina3" / "f001500.png",
            RAW / f"{side}_tour_bad_saku30" / "f001500.png",
            RAW / f"{side}_tour_bad_saku50" / "f001500.png",
            RAW / f"{side}_tour_bad_saku50_2" / "f001500.png",
        ], dst / "tour_bad_settled.png", crop="0,192,256,192", zoom=2, cols=2)
    print("  built tour_unlock/paid/monologue/bad_settled.png (EN+JP)", flush=True)


def run_drawlog(jobs):
    blank = SAVES / "cold.dsv"
    blank.write_bytes(b"")
    rom_mtime = EN_ROM.stat().st_mtime_ns
    runs = [
        ("boot", 1100, ["--route", "tools/routes/boot.txt"]),
        ("password", 1000, ["--script", "tools/debug/warp.lua", "--var", "SCENE='password'",
                            "--route-str", "650 -;5 up;20 -;5 down;20 -;5 left;20 -;5 right;20 -;5 a;80 -"]),
        ("paid", 1300, ["--script", "tools/debug/warp.lua", "--var", "SCENE='paid'",
                        "--route-str", "735 -;5 a;400 -;5 down;80 -;5 a;70 -"]),
        ("unlock", 850, ["--script", "tools/debug/warp.lua", "--var", "SCENE='unlock'"]),
        ("unlock_voice", 850, ["--script", "tools/debug/warp.lua", "--var", "SCENE='unlock_voice'"]),
        ("voice_entry", 920, ["--script", "tools/debug/warp.lua", "--var", "SCENE='voice_entry'"]),
        ("outfit_price", 740, ["--script", "tools/debug/warp.lua", "--var", "SCENE='outfit_price'"]),
        ("dance_input", 1000, ["--script", "tools/debug/warp.lua", "--var", "SCENE='dance_input'"]),
        ("bad", 1600, ["--script", "tools/debug/warp.lua", "--var", "SCENE='bad'"]),
        ("choices", 720, ["--script", "tools/debug/warp.lua", "--var", "SCENE='choices'"]),
    ]

    def run_one(item):
        name, frames, extra = item
        out = DRAWLOG / name
        log = out / "log.txt"
        if log.exists() and log.stat().st_mtime_ns >= rom_mtime and "TEXT " in log.read_text(encoding="utf-8", errors="replace"):
            return name
        run_emu(EN_ROM, out, blank, frames, [*extra, "--script", "tools/debug/drawlog_nds.lua", "--debugger"])
        return name

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for name in pool.map(run_one, runs):
            print(f"  drawlog {name} ok", flush=True)

    # Check PASS_READ hits
    pw_log = (DRAWLOG / "password" / "log.txt").read_text(encoding="utf-8", errors="replace")
    pass_reads = [ln for ln in pw_log.splitlines() if ln.startswith("PASS_READ ")]
    print(f"  password ARM9:92F64-92F84 reads: {len(pass_reads)} ({pass_reads[:3]})", flush=True)

    # Run jp_left.py --log against build/en.tbl
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/jp_left.py"),
                        "--log", str(DRAWLOG), "--tbl", str(ROOT / "build/en.tbl")],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip())
    if r.returncode != 0:
        raise RuntimeError(f"jp_left.py --log failed (rc={r.returncode}): {r.stderr.strip()}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only", choices=["stress", "paired", "drawlog", "all"], default="all")
    a = ap.parse_args()
    if a.only in ("stress", "all"):
        print("== Stress saves & menu tours ==", flush=True)
        make_stress_saves()
        run_stress_tours(a.jobs)
    if a.only in ("paired", "all"):
        print("== Paired EN|JP multi-frame tours ==", flush=True)
        run_paired_tours(a.jobs)
    if a.only in ("drawlog", "all"):
        print("== Runtime drawlog & jp_left --log ==", flush=True)
        run_drawlog(a.jobs)


if __name__ == "__main__":
    main()
