"""addscn: post-pass for SSEL_BG001 (4bpp KPC).

Three tiles in the white title area originally used bank 9 (whose lightest colour is gray [230,230,230],
leaving faint gray 8x8 squares behind "Hayate the / Combat Butler!"). Remap every tile inside the white
title area (y < 160) whose bank lacks pure white into bank 0 (which has pure white [255,255,255] and
pure black [0,0,0]). Run after `gfx.py render gfx/addscn.tsv --out gfx/out/addscn` (idempotent).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "gfx/out/addscn/NFP2D.KPC.SSEL_BG001.png"


def main():
    im = Image.open(OUT)
    arr = np.array(im)
    pal = np.array(im.getpalette(), np.int32).reshape(-1, 3)
    b0 = pal[:16]
    white0 = int(np.argmax(b0[1:].sum(-1)) + 1)
    black0 = int(np.argmin(b0[1:].sum(-1)) + 1)
    for ty in range(0, 20):                 # y = 0..159 (above the bottom bar)
        for tx in range(arr.shape[1] // 8):
            tile = arr[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
            b = int(tile[0, 0] >> 4)
            if pal[b * 16 + 1:(b + 1) * 16].sum(-1).max() < 760:
                rgb = pal[tile]
                dark = rgb.sum(-1) < 380
                arr[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = np.where(dark, black0, white0).astype(arr.dtype)
    res = Image.fromarray(arr, "P")
    res.putpalette(im.getpalette())
    info = {"transparency": im.info["transparency"]} if "transparency" in im.info else {}
    res.save(OUT, **info)
    print(f"{OUT} ok")


if __name__ == "__main__":
    sys.exit(main())
