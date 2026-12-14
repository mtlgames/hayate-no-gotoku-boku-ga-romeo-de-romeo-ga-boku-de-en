"""Renders gfx/saves.tsv: gfx.py render plus a paper mode `fill` for 4bpp KPC windows with a smooth gradient.

`fill` interpolates the colour linearly between the rows above/below and the columns left/right of the clear rect,
then picks the nearest colour each tile's own bank allows (gfx's `up`/`down` copy a nibble, which shows as a
bar wherever the neighbouring tile uses another bank). `rgb:R,G,B` paints a flat colour the same way.
Used by gfx/saves.tsv, gfx/addscn.tsv and gfx/password.tsv (other TSVs render with plain `gfx.py render`).

    python -X utf8 tools/gfx_saves.py gfx/saves.tsv --out gfx/out/saves
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

_orig = gfx.clear_rect


def clear_rect(arr, rect, paper, banks, img=None, loader=None):
    if not (paper == "fill" or paper.startswith("rgb:")) or banks is None:
        return _orig(arr, rect, paper, banks, img, loader)
    x, y, w, h = rect
    src = img.arr                                   # untouched original
    pal = np.array(img.rgb, float)
    sl = (slice(y, y + h), slice(x, x + w))
    if paper.startswith("rgb:"):                    # a flat colour: the nearest colour each tile's bank offers
        want = np.broadcast_to(np.array([float(v) for v in paper[4:].split(",")]), (h, w, 3))
    else:
        top, bot = pal[src[y - 1, x:x + w]], pal[src[y + h, x:x + w]]
        lef, rig = pal[src[y:y + h, x - 1]], pal[src[y:y + h, x + w]]
        ty = ((np.arange(h) + 1) / (h + 1))[:, None, None]
        tx = ((np.arange(w) + 1) / (w + 1))[None, :, None]
        vert = top[None] * (1 - ty) + bot[None] * ty
        hor = lef[:, None] * (1 - tx) + rig[:, None] * tx
        want = (vert + hor) / 2
    cand = banks[sl].astype(int)[:, :, None] + np.arange(16)
    dist = ((pal[cand] - want[:, :, None, :]) ** 2).sum(3)
    arr[sl] = np.take_along_axis(cand, dist.argmin(2)[:, :, None], 2)[:, :, 0].astype(np.uint8)


gfx.clear_rect = clear_rect

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("tsv")
    ap.add_argument("--out", required=True)
    ap.add_argument("--rom", default=None)
    a = ap.parse_args()
    cart = gfx.Cart(a.rom) if a.rom else gfx.Cart()
    print(len(gfx.render(cart, a.tsv, a.out)), "images ->", a.out)
