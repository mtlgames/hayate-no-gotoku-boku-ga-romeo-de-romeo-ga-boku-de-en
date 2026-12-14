"""Run full text coverage over every displayed string in build/strings.tsv through the game's own MesHit.

    python -X utf8 tools/qa_cover.py [--rom build/hayate_en.nds] [--chunk 2000] [--jobs 2] [--limit N]

Splits build/strings.tsv into chunks, runs tools/debug/cover_view.lua (--debugger) on each chunk
(resumable: skips chunks whose log.txt already holds every id in the chunk and is newer than the ROM),
copies build/strings.tsv into work/qa/cover/strings.tsv, and verifies with textcover.py.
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
import view_text  # noqa: E402

OUT = ROOT / "work/qa/cover"
BUILD = ROOT / "build"


def load_queue(built_rom, limit=0):
    strings_tsv = BUILD / "strings.tsv"
    if not strings_tsv.exists():
        raise SystemExit("Run tools/qa_export.py first to generate build/strings.tsv")
    want = {}
    for line in strings_tsv.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            k, num = line.split("\t")[:2]
            want[k] = num
    rows = []
    for num, (key, data) in enumerate(view_text.catalog(built_rom), 1):
        if key in want:
            assert f"{num:X}" == want[key], (key, num, want[key])
            rows.append((key, f"{num:X}", data.hex()))
            if limit and len(rows) >= limit:
                break
    return rows


def chunk_done(cdir, rows, rom_mtime):
    log = cdir / "log.txt"
    if not log.exists() or log.stat().st_mtime_ns < rom_mtime:
        return False
    text = log.read_text(encoding="utf-8", errors="replace")
    if f"COVER_DONE {len(rows)}" not in text:
        return False
    seen = {ln.split()[1] for ln in text.splitlines() if ln.startswith("TEXT ")}
    return all(tag in seen for _, tag, _ in rows)


def run_chunk(args):
    idx, rows, built_rom, rom_mtime = args
    cdir = OUT / f"chunk_{idx:02d}"
    cdir.mkdir(parents=True, exist_ok=True)
    if chunk_done(cdir, rows, rom_mtime):
        return idx, len(rows), "cached"
    (cdir / "queue.tsv").write_text(
        "".join(f"{k}\t{t}\t{hx}\n" for k, t, hx in rows),
        encoding="ascii", newline="\n",
    )
    blank = cdir / "cold.dsv"
    blank.write_bytes(b"")
    frames = 1200 + 25 * len(rows)
    cmd = [
        sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(built_rom),
        "--sav", str(blank), "--out", str(cdir), "--frames", str(frames),
        "--script", "tools/debug/cover_view.lua", "--debugger", "--timeout", str(max(300, frames // 30)),
    ]
    for attempt in range(3):
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0 and chunk_done(cdir, rows, rom_mtime):
            return idx, len(rows), "ok"
        if r.returncode not in (-1, 0xFFFFFFFF) and attempt == 2:
            raise RuntimeError(f"chunk_{idx:02d} failed (rc={r.returncode}): {r.stderr[-300:]}\n{r.stdout[-300:]}")
    if not chunk_done(cdir, rows, rom_mtime):
        raise RuntimeError(f"chunk_{idx:02d} did not finish all {len(rows)} rows (check {cdir / 'log.txt'})")
    return idx, len(rows), "ok"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, default=BUILD / "hayate_en.nds")
    ap.add_argument("--chunk", type=int, default=2000)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="benchmark with first N strings only")
    a = ap.parse_args()
    rows = load_queue(a.rom, a.limit)
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(BUILD / "strings.tsv", OUT / "strings.tsv")
    rom_mtime = a.rom.stat().st_mtime_ns
    chunks = [(i, rows[k:k + a.chunk], a.rom, rom_mtime) for i, k in enumerate(range(0, len(rows), a.chunk), 1)]
    print(f"qa_cover: {len(rows)} strings across {len(chunks)} chunks (jobs={a.jobs})", flush=True)
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for idx, n, status in pool.map(run_chunk, chunks):
            print(f"  chunk_{idx:02d}: {n} strings ({status})", flush=True)
    if not a.limit:
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "textcover.py"),
                        str(OUT), str(BUILD / "strings.tsv")], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
