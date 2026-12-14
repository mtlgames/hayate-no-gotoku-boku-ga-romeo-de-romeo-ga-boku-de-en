"""mng_misc: the tilted PAROOBJ08 banners (title logo "Hayate the Combat Butler!") that gfx.py cannot letter.

PAROOBJ08 cells 1-4 are cell 0 rotated (-11, 11, -23, 23 degrees; found by matching the opaque masks, IoU >= 0.97).
This script erases the brush logo in all five cells and draws the English two-liner supersampled and rotated by the same
angle. Needs the originals: `python -X utf8 tools/gfx.py extract NFP2D.YCE:PAROOBJ08 --out work/gfx/src`.
Run after `gfx.py render gfx/mng_misc.tsv --out gfx/out/mng_misc` (it overwrites the five PAROOBJ08 PNGs; idempotent).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "gfx", "src", "NFP2D.YCE.PAROOBJ08.%d.png")
OUT = os.path.join(ROOT, "gfx", "out", "mng_misc", "NFP2D.YCE.PAROOBJ08.%d.png")
FONT = os.path.join(ROOT, "fonts", "LiberationSans-Bold.ttf")
RECT = (17, 4, 79, 23)         # face area of cell 0 that holds the logo (clear of the rivets)
LINES = ("Hayate the", "Combat Butler!")
SS = 8                           # supersampling
ANGLES = {0: 0.0, 1: -11.0, 2: 11.0, 3: -23.0, 4: 23.0}
INK, FACE = 1, 15


def text_layer(w, h):
    """Both lines centred in RECT of a w x h cell, black on transparent, at SS times the size."""
    layer = Image.new("L", (w * SS, h * SS), 0)
    rx, ry, rw, rh = RECT
    size = 10
    font = ImageFont.truetype(FONT, size * SS)
    lh = rh / 2.0
    for i, line in enumerate(LINES):
        tw = font.getlength(line)
        tmp = Image.new("L", (int(tw) + 8, int(size * SS * 1.6)), 0)
        ImageDraw.Draw(tmp).text((4, 0), line, font=font, fill=255)
        bb = tmp.getbbox()
        tmp = tmp.crop(bb)
        # squeeze horizontally to fit the face (0.9) and make sure it fits the width
        sx = min(0.92, (rw - 2) * SS / tmp.width)
        tmp = tmp.resize((max(1, int(tmp.width * sx)), tmp.height), Image.LANCZOS)
        cx = (rx + rw / 2.0) * SS
        cy = (ry + lh * (i + 0.5)) * SS
        layer.paste(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)), tmp)
    return layer


def centroid(m):
    ys, xs = np.nonzero(m)
    return xs.mean(), ys.mean()


def make(k):
    im = Image.open(SRC % k)
    arr = np.array(im)
    h0, w0 = np.array(Image.open(SRC % 0)).shape
    ang = ANGLES[k]
    base = Image.fromarray(((np.array(Image.open(SRC % 0)) != 0) * 255).astype(np.uint8))
    rect_mask = Image.new("L", (w0, h0), 0)
    ImageDraw.Draw(rect_mask).rectangle([RECT[0], RECT[1], RECT[0] + RECT[2] - 1, RECT[1] + RECT[3] - 1], fill=255)
    layer = text_layer(w0, h0)
    H, W = arr.shape
    if ang == 0.0:
        dx = dy = 0
        rect_r = np.array(rect_mask) > 0
        r1 = base
        big = layer
        origin8 = (0, 0)
        ox0 = oy0 = 0
    else:
        r1 = base.rotate(ang, resample=Image.NEAREST, expand=True)
        rm = np.array(r1) > 0
        mk = arr != 0
        cx0, cy0 = centroid(rm)
        cx1, cy1 = centroid(mk)
        dx, dy = int(round(cx1 - cx0)), int(round(cy1 - cy0))
        rect_r = np.array(rect_mask.rotate(ang, resample=Image.NEAREST, expand=True)) > 0
        big = layer.rotate(ang, resample=Image.BICUBIC, expand=True)
        ox0, oy0 = dx, dy
    # erase the logo: dark pixels in the (dilated) rotated rectangle become face white
    Hr, Wr = rect_r.shape
    er = np.zeros((H, W), bool)
    ys, xs = np.nonzero(rect_r)
    for yy, xx in zip(ys + oy0, xs + ox0):
        if 0 <= yy < H and 0 <= xx < W:
            er[yy, xx] = True
    d = er.copy()
    d[1:] |= er[:-1]
    d[:-1] |= er[1:]
    d[:, 1:] |= er[:, :-1]
    d[:, :-1] |= er[:, 1:]
    dark = (arr != 0) & (arr <= 11)
    if ang == 0.0:
        arr[er] = FACE
    else:
        arr[d & dark] = FACE
    # place the text: centre of the 8x layer lands on the centre of the rotated 1x frame
    if ang == 0.0:
        ox8, oy8 = 0, 0
    else:
        w8, h8 = big.size
        ox8 = int(round((Wr / 2.0 + dx) * SS - w8 / 2.0))
        oy8 = int(round((Hr / 2.0 + dy) * SS - h8 / 2.0))
    canvas = np.zeros((H * SS, W * SS), np.float32)
    bw, bh = big.size
    xa, ya = max(0, ox8), max(0, oy8)
    xb, yb = min(W * SS, ox8 + bw), min(H * SS, oy8 + bh)
    b = np.array(big, np.float32) / 255.0
    canvas[ya:yb, xa:xb] = b[ya - oy8:yb - oy8, xa - ox8:xb - ox8]
    cov = canvas.reshape(H, SS, W, SS).mean(axis=(1, 3))
    m = (cov >= 0.45) & (arr != 0)
    arr[m] = INK
    out = Image.fromarray(arr, "P")
    out.putpalette(im.getpalette())
    info = {}
    if "transparency" in im.info:
        info["transparency"] = im.info["transparency"]
    os.makedirs(os.path.dirname(OUT % k), exist_ok=True)
    out.save(OUT % k, **info)
    return int((np.array(Image.open(SRC % k)) != arr).sum())


BURSTS = {"NFP3D.3DG.MNG2_3D01.0": (6, 21, 111, 71), "NFP3D.3DG.MNG4_3D01.0": (0, 16, 128, 107)}


def burst(name, bbox, K=17):
    """The tap/shout bursts: gfx.py clears the text bbox to white (index 3); text pixels of the original that lay outside
    the burst become transparent again (inside = closing of the white burst, or inside both its row and column extents),
    so the burst keeps its spiky outline. Lettering (anything not white) is kept."""
    src = os.path.join(ROOT, "work", "gfx", "src", name + ".png")
    out = os.path.join(ROOT, "gfx", "out", "mng_misc", name + ".png")
    orig = np.array(Image.open(src))
    new_im = Image.open(out)
    new = np.array(new_im)
    T = (orig == 1) | (orig == 2)
    W = orig == 3
    x0, y0, bw, bh = bbox
    from PIL import ImageFilter
    pad = K
    cl = Image.fromarray(np.pad(W, pad).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(K)).filter(ImageFilter.MinFilter(K))
    CL = (np.array(cl) > 0)[pad:-pad, pad:-pad]
    rowlo, rowhi, collo, colhi = (np.full(128, 999), np.full(128, -1), np.full(128, 999), np.full(128, -1))
    for i in range(128):
        w = np.nonzero(W[i])[0]
        if len(w):
            rowlo[i], rowhi[i] = w.min(), w.max()
        w = np.nonzero(W[:, i])[0]
        if len(w):
            collo[i], colhi[i] = w.min(), w.max()
    n = 0
    for y in range(y0, y0 + bh):
        for x in range(x0, x0 + bw):
            if new[y, x] != 3:
                continue
            if T[y, x]:
                inside = CL[y, x] or (rowlo[y] <= x <= rowhi[y] and collo[x] <= y <= colhi[x])
            else:
                inside = orig[y, x] == 3
            if not inside:
                new[y, x] = 0
                n += 1
    res = Image.fromarray(new, "P")
    res.putpalette(new_im.getpalette())
    info = {"transparency": new_im.info["transparency"]} if "transparency" in new_im.info else {}
    res.save(out, **info)
    return n


def main():
    for name, bbox in BURSTS.items():
        print(name, burst(name, bbox), "pixels made transparent")
    for k in range(5):
        print(OUT % k, make(k), "pixels changed")


if __name__ == "__main__":
    sys.exit(main())
