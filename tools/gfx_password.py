"""Password screen glyph rain in Latin letters: PSW_BG001 (backdrop, 32x24 cells of green katakana) and the
30 falling glyph textures PSW_3DC01-06 #0-4 (8x8, A5I3). No TSV rows: every 7x7 glyph cell keeps its border,
its own two brightness levels (palette nibbles, so the screen's palette banks and fades are untouched) and its
dark texture; only the katakana shape is replaced by a 5x7 Latin letter or digit.

    python -X utf8 tools/gfx_password.py        # reads work/gfx/src (extracted if missing), writes gfx/out/password

Run it after `gfx.py render gfx/password.tsv` (it writes other files of the same folder). Deterministic.
The password comparison data in ARM9 is not touched.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

BG = "NFP2D.KPC.PSW_BG001"
TEX = [f"NFP3D.3DG.PSW_3DC0{i}.{j}" for i in range(1, 7) for j in range(5)]

# classic 5x7 dot-matrix glyphs, rows top to bottom, '#' = lit
FONT = {
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
}
for k, v in FONT.items():
    assert len(v) == 7 and all(len(r) == 5 for r in v), k
CHARS = sorted(FONT)


def glyph(n):
    """5x7 bool bitmap of the n-th character (n wraps)."""
    return np.array([[c == "#" for c in row] for row in FONT[CHARS[n % len(CHARS)]]])


def pick(i):
    """A fixed, well-mixed character number for cell i (no repeating runs along rows or columns)."""
    return int.from_bytes(hashlib.sha1(f"psw{i}".encode()).digest()[:4], "little")


def relabel(cell, key, n):
    """cell: (h>=7, 7) array of palette values ordered by `key` (brightness). Returns the cell with a Latin glyph
    (rows 0-6, columns 1-5) drawn in its bright level over its dark level (at most 60 % of the bright one);
    pixels already darker than the dark level keep their texture."""
    k = key(cell)
    if k.max() - k.min() < 2:                       # empty or flat cell: nothing to replace
        return cell
    flat, kf = cell.ravel(), k.ravel()
    order = np.argsort(kf, kind="stable")
    hi = flat[order[int(len(order) * 0.9)]]
    khi = kf[order[int(len(order) * 0.9)]]
    j = order[int(len(order) * 0.3)]
    if kf[j] > 0.6 * khi:
        dark = [i for i in order if kf[i] <= 0.6 * khi]
        j = dark[-1] if dark else order[0]
    lo, klo = flat[j], kf[j]
    out = np.where(k <= klo, cell, lo)
    g = np.zeros(cell.shape, bool)
    g[:7, 1:6] = glyph(n)
    out[g] = hi
    return out


def build_bg(src, out):
    im = Image.open(src / f"{BG}.png")
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)
    green = pal[:, 1].astype(int)
    key = lambda c: green[c]                                                      # noqa: E731
    res = arr.copy()
    h, w = arr.shape
    for ty in range(h // 8):
        for tx in range(w // 8):
            y, x = ty * 8 + 1, tx * 8 + 1                                         # row 0 / col 0: cell border
            res[y:y + 7, x:x + 7] = relabel(arr[y:y + 7, x:x + 7], key, pick(ty * 32 + tx))
    # a nibble keeps its bank: relabel only copies values from the same 8x8 tile
    gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal]), out / f"{BG}.png")
    return res


def build_tex(src, out):
    for n, name in enumerate(TEX):
        im = Image.open(src / f"{name}.png")
        arr = np.array(im, np.uint8)
        pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)
        green = pal[:8, 1].astype(int)                                            # palettes are not ordered
        key = lambda c, g=green: g[c & 7]                                         # noqa: E731
        res = arr.copy()
        res[:, :7] = relabel(arr[:, :7], key, pick(1000 + n))                         # col 7: cell border
        tr = im.info.get("transparency")
        gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal], tr if isinstance(tr, (bytes, bytearray)) else None),
                     out / f"{name}.png")


def ensure_src(src, names):
    missing = [n for n in names if not (src / f"{n}.png").exists()]
    if missing:
        specs = sorted({"{}.{}:{}".format(*n.split(".")[:3]) for n in missing})
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/gfx.py"), "extract", *specs, "--out", str(src)],
                       check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=str(ROOT / "work/gfx/src"))
    ap.add_argument("--out", default=str(ROOT / "gfx/out/password"))
    args = ap.parse_args(argv)
    src, out = Path(args.src), Path(args.out)
    ensure_src(src, [BG] + TEX)
    out.mkdir(parents=True, exist_ok=True)
    build_bg(src, out)
    build_tex(src, out)
    print("wrote", out)


if __name__ == "__main__":
    main()
