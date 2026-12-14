"""mahjong: post-pass for the six MNG9_BG0x scrolls (4bpp KPC, every tile has its own palette bank).

gfx.py letters with placeholder nibbles (paper 15, ink 1); in some banks nibble 15 / 1 are not white / black and the scroll
face is a cream gradient. This maps, inside the three clear rects, paper -> the bank nibble closest to the original face
colour of that tile and ink -> the bank's darkest nibble, then draws the vertical roller label ("Status", rotated 90 degrees
clockwise) which gfx.py cannot do. Needs the originals: `python -X utf8 tools/gfx.py extract "NFP2D.KPC:MNG9_BG0[1-6]" --out work/gfx/src`.
Run after `gfx.py render gfx/mahjong.tsv --out gfx/out/mahjong` (idempotent).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "gfx", "src", "NFP2D.KPC.MNG9_BG0%d")
OUT = os.path.join(ROOT, "gfx", "out", "mahjong", "NFP2D.KPC.MNG9_BG0%d.png")
FONT = os.path.join(ROOT, "fonts", "MPLUSRounded1c-Bold-Latin.ttf")
RECTS = [(24, 28, 228, 16), (60, 58, 136, 18), (3, 28, 12, 48)]
LABEL = (3, 28, 12, 48)
LABEL_TEXT = "Status"
SS = 8


def main():
    for k in range(1, 7):
        im = Image.open(SRC % k + ".png")
        orig = np.array(im)
        pal = np.array(im.getpalette(), np.int32).reshape(-1, 3)
        banks = json.load(open(SRC % k + ".json"))["tile_banks"]
        out_im = Image.open(OUT % k)
        out = np.array(out_im)
        black = {}
        # the ink colour of the original lettering: its commonest dark colour inside the text rects
        dark = []
        for (x, y, w, h) in RECTS[:2]:
            rgb = pal[orig[y:y + h, x:x + w]].reshape(-1, 3)
            dark.append(rgb[rgb.sum(-1) < 200])
        dark = np.concatenate(dark)
        vals, cnt = np.unique(dark, axis=0, return_counts=True)
        target = vals[cnt.argmax()] if len(vals) else np.zeros(3, np.int32)
        # Pick a dark+parchment fallback bank for tiles in the text rects whose original bank lacks true dark ink.
        good_banks = [
            bb for bb in range(16)
            if pal[bb * 16:(bb + 1) * 16].any()
            and pal[bb * 16 + 1:(bb + 1) * 16].sum(-1).min() < 40
            and pal[bb * 16 + 1:(bb + 1) * 16].sum(-1).max() > 680
        ]
        fallback_b = max(good_banks, key=lambda bb: pal[bb * 16 + 1:(bb + 1) * 16].sum(-1).max()) if good_banks else None
        for r_idx, (x, y, w, h) in enumerate(RECTS):
            for ty in range(y // 8, (y + h - 1) // 8 + 1):
                for tx in range(x // 8, (x + w - 1) // 8 + 1):
                    orig_b = banks[ty][tx]
                    b = orig_b
                    cols = pal[b * 16:(b + 1) * 16]
                    switched = False
                    if r_idx < 2 and fallback_b is not None and cols[1:].sum(-1).min() >= 60:
                        b = fallback_b
                        cols = pal[b * 16:(b + 1) * 16]
                        switched = True
                    x0, x1 = max(x, tx * 8), min(x + w, tx * 8 + 8)
                    y0, y1 = max(y, ty * 8), min(y + h, ty * 8 + 8)
                    blk = orig[y0:y1, x0:x1]
                    rgb = pal[blk]
                    light = rgb.sum(-1) > 650
                    if light.any():
                        vals, cnt = np.unique(rgb[light], axis=0, return_counts=True)
                        bg = vals[cnt.argmax()]
                    else:
                        bg = pal[blk].reshape(-1, 3).max(0)
                    d = [((cols[n] - bg) ** 2).sum() for n in range(16)]
                    paper_n = max(range(1, 16), key=lambda n: (-d[n], n))
                    di = [((cols[n] - target) ** 2).sum() for n in range(16)]
                    ink_n = min(range(1, 16), key=lambda n: (di[n], n))
                    black[(ty, tx)] = ink_n
                    if switched:
                        # Remap the whole 8x8 tile to the new bank (4bpp KPC requires uniform bank per tile).
                        tile_orig = orig[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                        tile_rgb = pal[tile_orig]
                        tile_sub = out[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]
                        for yy in range(8):
                            for xx in range(8):
                                if not (y0 <= ty * 8 + yy < y1 and x0 <= tx * 8 + xx < x1):
                                    px_rgb = tile_rgb[yy, xx]
                                    best_n = min(range(1, 16), key=lambda n: ((cols[n] - px_rgb) ** 2).sum())
                                    tile_sub[yy, xx] = b * 16 + best_n
                    sub = out[y0:y1, x0:x1]
                    placeholder = sub == orig_b * 16 + 15
                    sub[sub == orig_b * 16 + 1] = b * 16 + ink_n
                    # paper row by row: keeps the vertical gradient of the face
                    for r in range(y1 - y0):
                        lr = rgb[r][light[r]] if light[r].any() else None
                        if lr is not None:
                            vals, cnt = np.unique(lr, axis=0, return_counts=True)
                            bg_r = vals[cnt.argmax()]
                            dr = [((cols[n] - bg_r) ** 2).sum() for n in range(16)]
                            pn = max(range(1, 16), key=lambda n: (-dr[n], n))
                        else:
                            pn = paper_n
                        sub[r][placeholder[r]] = b * 16 + pn
        # vertical label, reading downwards
        x, y, w, h = LABEL
        size = 14
        while size > 5:
            font = ImageFont.truetype(FONT, size * SS)
            bb = font.getbbox(LABEL_TEXT)
            if (bb[2] - bb[0]) / SS <= h - 4 and (bb[3] - bb[1]) / SS <= w - 3:
                break
            size -= 1
        layer = Image.new("L", (h * SS, w * SS), 0)
        ImageDraw.Draw(layer).text(((h * SS - (bb[2] - bb[0])) / 2 - bb[0], (w * SS - (bb[3] - bb[1])) / 2 - bb[1]), LABEL_TEXT, font=font, fill=255)
        rot = layer.rotate(-90, expand=True)                      # clockwise: reads top to bottom
        cov = np.array(rot, np.float32).reshape(h, SS, w, SS).mean(axis=(1, 3)) / 255.0
        for yy in range(h):
            for xx in range(w):
                if cov[yy, xx] >= 0.5:
                    ty, tx = (y + yy) // 8, (x + xx) // 8
                    out[y + yy, x + xx] = banks[ty][tx] * 16 + black[(ty, tx)]
        res = Image.fromarray(out, "P")
        res.putpalette(out_im.getpalette())
        info = {"transparency": out_im.info["transparency"]} if "transparency" in out_im.info else {}
        res.save(OUT % k, **info)
        print(OUT % k, "ok", "label size", size)


if __name__ == "__main__":
    sys.exit(main())
