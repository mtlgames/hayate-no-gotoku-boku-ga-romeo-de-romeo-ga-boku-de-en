"""BADEND post-process (group badend): run after `gfx.py render gfx/badend.tsv --out gfx/out/badend`.

The renderer draws hard black letters with a white outline. The original title has a soft white glow (about 0.66x per
pixel) and its tails run down to y=61 where they touch the glow of "[BAD END]". This script
  1. removes the remaining Japanese title pixels in rows 55..66 (title cores found as connected components of the
     original that start above y=55; pixels nearer to a [BAD END] core than to a title core keep their original value),
  2. adds the glow round the new lettering (inside the cleared rects only).
Usage: python -X utf8 tools/gfx_badend.py   (reads work/gfx/src/BG.KPC.BADEND.png, rewrites gfx/out/badend/BG.KPC.BADEND.png)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "work/gfx/src/BG.KPC.BADEND.png"
OUT = ROOT / "gfx/out/badend/BG.KPC.BADEND.png"
RECTS = [(16, 11, 220, 44), (236, 12, 7, 43)]       # the clear rects of gfx/badend.tsv
CORE = 110
REACH = 8


def components(mask):
    h, w = mask.shape
    lab = np.zeros(mask.shape, int)
    n = 0
    for y in range(h):
        for x in range(w):
            if mask[y, x] and not lab[y, x]:
                n += 1
                lab[y, x] = n
                st = [(y, x)]
                while st:
                    cy, cx = st.pop()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                                lab[ny, nx] = n
                                st.append((ny, nx))
    return lab, n


def dist_to(mask, reach=REACH):
    """Euclidean distance (capped at reach+1) from every pixel to the nearest True pixel of mask."""
    h, w = mask.shape
    best = np.full((h, w), reach + 1.0)
    for dy in range(-reach, reach + 1):
        for dx in range(-reach, reach + 1):
            d = (dx * dx + dy * dy) ** 0.5
            if d > reach:
                continue
            sh = np.zeros_like(mask)
            ys, yd = (slice(max(dy, 0), h + min(dy, 0)), slice(max(-dy, 0), h + min(-dy, 0)))
            xs, xd = (slice(max(dx, 0), w + min(dx, 0)), slice(max(-dx, 0), w + min(-dx, 0)))
            sh[yd, xd] = mask[ys, xs]
            best = np.where(sh & (d < best), d, best)
    return best


def main():
    orig_im = Image.open(ORIG)
    orig = np.array(orig_im).astype(int)
    im = Image.open(OUT)
    new = np.array(im).astype(int)
    pal = im.getpalette()

    # 1. title tails below the rects
    cores = orig > CORE
    lab, n = components(cores)
    title_ids = [i for i in range(1, n + 1) if np.nonzero(lab == i)[0].min() <= 54]
    title = np.isin(lab, title_ids) & (np.arange(orig.shape[0])[:, None] >= 0)
    bad = cores & ~title
    d_t, d_b = dist_to(title), dist_to(bad)
    bg = orig[70, 15]                                          # slab level
    ys, xs = np.mgrid[0:orig.shape[0], 0:orig.shape[1]]
    zone = (ys >= 55) & (ys <= 66) & (xs >= 90) & (xs <= 246)
    clear = zone & (d_t <= REACH) & (d_t < d_b)
    new[zone] = orig[zone]                                     # the tsv's third rect (90,55,157,12) was only a cover for rectcover
    new[clear] = bg
    right = clear & (xs >= 236)                                # the slab's right edge ramp: copy it from clean row 14
    new[right] = orig[14, :][xs[right]]

    # 2. glow around the English lettering inside the rects
    union = np.zeros(new.shape, bool)
    for x, y, w, h in RECTS:
        union[y:y + h, x:x + w] = True
    shape = union & ((new == 255) | ((new == 1) & (xs < 236)))      # letters only (the edge ramp ends in 1 too)
    d = dist_to(shape, 7)
    base = np.array(Image.open(OUT)).astype(int)
    for _ in range(1):
        f = 0.86 * (0.62 ** (d - 1))
        glow = new + (255 - new) * f
        paint = union & ~shape & (d <= 7) & (glow > new)
        new[paint] = np.rint(glow[paint]).astype(int)
    out = Image.fromarray(new.astype(np.uint8), "P")
    out.putpalette(pal)
    out.save(OUT)
    print("title comps", title_ids, "cleared tail px", int(clear.sum()), "glow px", int(paint.sum()))


if __name__ == "__main__":
    sys.exit(main())
