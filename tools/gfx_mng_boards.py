"""mng_boards: the handwritten title tags on tilted tape in MNGS_BG01 (gfx.py cannot letter along a slope).

For each tag: find the tape (largest connected run of the tile bank's white nibble inside the tag area, closed over the
pen strokes), its axis angle and centre; erase the strokes to the tile's white; draw the English supersampled, rotated
to the tape axis, in the tile's darkest nibble (4bpp KPC: every tile has its own bank, so white/black are picked per tile).
Needs the originals: `python -X utf8 tools/gfx.py extract NFP2D.KPC:MNGS_BG01 --out work/gfx/src`.
Run after `gfx.py render gfx/mng_boards.tsv --out gfx/out/mng_boards` (idempotent; works on the rendered PNG).
"""
import json
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEM = "NFP2D.KPC.MNGS_BG01"
SRC = os.path.join(ROOT, "work", "gfx", "src", STEM)
OUT = os.path.join(ROOT, "gfx", "out", "mng_boards", STEM + ".png")
FONT = os.path.join(ROOT, "fonts", "MPLUSRounded1c-Bold-Latin.ttf")
SS = 8
# (area x, y, w, h, English). Area = the whole tag; the tape is found inside it.
TAGS = [
    (10, 15, 68, 51, "The Touch"),
    (52, 83, 68, 52, "Force"),
]


def bank_tables(pal):
    white, black = {}, {}
    for b in range(len(pal) // 48):
        r = [pal[(b * 16 + k) * 3] for k in range(16)]
        mx = max(r[1:])
        white[b] = max(k for k in range(1, 16) if r[k] == mx)
        mn = min(r[1:])
        black[b] = min(k for k in range(1, 16) if r[k] == mn)
    return white, black


def largest_component(m):
    H, W = m.shape
    seen = np.zeros_like(m)
    best = []
    for y in range(H):
        for x in range(W):
            if m[y, x] and not seen[y, x]:
                comp = []
                dq = deque([(y, x)])
                seen[y, x] = True
                while dq:
                    cy, cx = dq.popleft()
                    comp.append((cy, cx))
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            dq.append((ny, nx))
                if len(comp) > len(best):
                    best = comp
    out = np.zeros_like(m)
    for y, x in best:
        out[y, x] = True
    return out


def do_tag(orig, banks_px, arr, white, black, area, text):
    ax, ay, aw, ah = area
    sub = orig[ay:ay + ah, ax:ax + aw]
    bk = banks_px[ay:ay + ah, ax:ax + aw]
    wh = np.vectorize(lambda b: white[b])(bk)
    m = (sub & 15) == wh
    m[:2] = m[-2:] = False
    m[:, :2] = m[:, -2:] = False
    comp = largest_component(m)
    K = 9
    pad = K
    cl = Image.fromarray(np.pad(comp, pad).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(K)).filter(ImageFilter.MinFilter(K))
    hull = (np.array(cl) > 0)[pad:-pad, pad:-pad] | comp
    ys, xs = np.nonzero(hull)
    cx, cy = xs.mean(), ys.mean()
    cov = np.cov(np.vstack([xs - cx, ys - cy]))
    th = 0.5 * np.arctan2(2 * cov[0, 1], cov[0, 0] - cov[1, 1])       # major axis, image coordinates (y down)
    u = np.array([np.cos(th), np.sin(th)])
    v = np.array([-np.sin(th), np.cos(th)])
    pu = (xs - cx) * u[0] + (ys - cy) * u[1]
    pv = (xs - cx) * v[0] + (ys - cy) * v[1]
    length = pu.max() - pu.min()
    thick = pv.max() - pv.min()
    # erase old strokes inside the tape
    for y, x in zip(ys, xs):
        b = bk[y, x]
        arr[ay + y, ax + x] = b * 16 + white[b]
    # lettering: unrotated layer, fit to 80% of the length and 45% of the thickness
    size = 40
    while size > 6:
        font = ImageFont.truetype(FONT, size * SS)
        bb = font.getbbox(text)
        tw, tht = (bb[2] - bb[0]) / SS, (bb[3] - bb[1]) / SS
        if tw <= length * 0.78 and tht <= thick * 0.5:
            break
        size -= 1
    layer = Image.new("L", (int(length * SS) + 8, int(thick * SS) + 8), 0)
    d = ImageDraw.Draw(layer)
    bb = font.getbbox(text)
    d.text(((layer.width - (bb[2] - bb[0])) / 2 - bb[0], (layer.height - (bb[3] - bb[1])) / 2 - bb[1]), text, font=font, fill=255)
    ang = -np.degrees(th)                      # PIL rotates counter-clockwise
    rot = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
    H, W = arr.shape
    big = np.zeros((H * SS, W * SS), np.float32)
    ox = int(round((ax + cx + 0.5) * SS - rot.width / 2))
    oy = int(round((ay + cy + 0.5) * SS - rot.height / 2))
    r = np.array(rot, np.float32) / 255.0
    xa, ya = max(0, ox), max(0, oy)
    xb, yb = min(W * SS, ox + rot.width), min(H * SS, oy + rot.height)
    big[ya:yb, xa:xb] = r[ya - oy:yb - oy, xa - ox:xb - ox]
    covg = big.reshape(H, SS, W, SS).mean(axis=(1, 3))
    hull_full = np.zeros((H, W), bool)
    hull_full[ay:ay + ah, ax:ax + aw] = hull
    ink = (covg >= 0.45) & hull_full
    tb = np.vectorize(lambda b: black[b])(banks_px)
    arr[ink] = (banks_px[ink] * 16 + tb[ink]).astype(arr.dtype)
    return float(np.degrees(th)), float(length), float(thick), size


def main():
    meta = json.load(open(SRC + ".json"))
    orig_im = Image.open(SRC + ".png")
    orig = np.array(orig_im)
    pal = orig_im.getpalette()
    white, black = bank_tables(pal)
    banks_px = np.array(meta["tile_banks"], np.uint8).repeat(8, 0).repeat(8, 1)
    out_im = Image.open(OUT)
    arr = np.array(out_im)
    for area_text in TAGS:
        *area, text = area_text
        print(text, do_tag(orig, banks_px, arr, white, black, tuple(area), text))
    res = Image.fromarray(arr, "P")
    res.putpalette(out_im.getpalette())
    info = {"transparency": out_im.info["transparency"]} if "transparency" in out_im.info else {}
    res.save(OUT, **info)


if __name__ == "__main__":
    sys.exit(main())
