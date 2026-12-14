"""Password buttons: python -X utf8 tools/gfx_password_ui.py [--out gfx/out/password]

Renders gfx/password_ui.tsv. The textures are A5I3 (pixel = alpha << 3 | colour) in one green, so only the alpha is
drawn: the Japanese is flattened to the button's body alpha and the English is antialiased from there up to 31.
Arrows are polygons. Writes only the files named by the TSV; the rest of gfx/out/password is tools/gfx_password.py's.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

ROOT = gfx.ROOT
S = 8
ARROWS = {"↑": 0, "←": 90, "↓": 180, "→": 270}


def erode(mask, r):
    out = mask.copy()
    for _ in range(r):
        p = np.pad(out, 1)
        out = p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return out


def arrow(size, angle):
    """An up arrow of `size` px, turned `angle` degrees anticlockwise, at S times scale."""
    n = size * S
    im = Image.new("L", (n, n), 0)
    pts = [(.5, 0), (1, .5), (.66, .5), (.66, 1), (.34, 1), (.34, .5), (0, .5)]
    ImageDraw.Draw(im).polygon([(x * (n - 1), y * (n - 1)) for x, y in pts], fill=255)
    return im.rotate(angle)


def lettering(text, font, size, xscale):
    f = gfx.load_font(font, size * S)
    box = f.getbbox(text)
    im = Image.new("L", (box[2] - box[0], box[3] - box[1]), 0)
    ImageDraw.Draw(im).text((-box[0], -box[1]), text, font=f, fill=255)
    return im.resize((round(im.width * xscale), im.height), Image.LANCZOS)


def coverage(glyph, shape, cx, cy):
    """Glyph (at S times scale) centred on (cx, cy) of a shape-sized image, as 0..1 per pixel."""
    w, h = shape[1], shape[0]
    big = Image.new("L", (w * S, h * S), 0)
    # snap to whole pixels so that straight strokes stay crisp
    x = round(cx - glyph.width / S / 2) * S
    y = round(cy - glyph.height / S / 2) * S
    big.paste(glyph, (x, y))
    return np.array(big.resize((w, h), Image.BOX), float) / 255


def centre(a, body, area):
    """Centre of the original lettering (alpha above the body level) inside `area`."""
    ys, xs = np.nonzero((a > body + 1) & area)
    return (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2


def draw(img, row):
    a = img.arr.astype(int) >> 3
    body = int(row["paper"])
    x, y, w, h = map(int, row["clear"].split(","))
    area = np.zeros(a.shape, bool)
    area[y:y + h, x:x + w] = True
    small = a.shape == (16, 16)
    if not small and a.shape != (32, 256):
        area &= erode(a >= body - 1, 3)
    text = row["text"]
    size = int(row["size"])
    if text in ARROWS:
        cx, cy = (8, 8.5) if small else centre(a, body, area)
        glyph = arrow(size, ARROWS[text])
    else:
        cx, cy = {"PSW_3DA02": (31, 40), "PSW_3DA03": (32.5, 41), "PSW_3DA04": (128, 16.5)}[row["stem"]]
        glyph = lettering(text, row["font"], size, float(row["xscale"]))
    cov = coverage(glyph, a.shape, cx, cy)
    if (cov[~area] > 0.05).any():
        raise ValueError(f"{row['stem']}: {text!r} spills outside the clear area")
    new = a.copy()
    new[area] = body
    new[area] = np.rint(body + np.clip(cov[area] * 1.15, 0, 1) * (31 - body))
    out = img.arr.copy()
    changed = area & (new != a)
    out[changed] = (new[changed] << 3).astype(out.dtype)     # colour 0, the only one these textures use
    img.arr = out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "gfx/out/password"))
    ap.add_argument("--rom", default=str(ROOT / "rom/hayate.nds"))
    ap.add_argument("--tsv", default=str(ROOT / "gfx/password_ui.tsv"))
    a = ap.parse_args()
    cart = gfx.Cart(a.rom)
    lines = [l for l in Path(a.tsv).read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    n = 0
    for row in csv.DictReader(lines, delimiter="\t"):
        idx = int(row["index"])
        arch = row["group"].split(".")[0]
        d = cart.get(arch + ".NFP", row["stem"] + ".3DG")
        img = next(i for i in gfx.decode("3DG", d, cart, row["stem"]) if i.index == idx)
        draw(img, row)
        gfx.save_png(img.image(), Path(a.out) / gfx.image_name(arch, "3DG", row["stem"], idx))
        n += 1
    print(n, "images")


if __name__ == "__main__":
    main()
