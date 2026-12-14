"""Redraws the series logo (Hayate no Gotoku! + subtitle) in English for the title group (and title_alt copies).

The logo exists as four composited copies (TITLE_0, RTIT_BG004, RTIT_BG005 = 4bpp KPC screens, RTIT_3D001 = alpha
texture). This helper does not use TSV rows: it removes the Japanese wordmark, the small English tagline and the
Japanese subtitle, draws the English lettering ("Hayate the Combat Butler!" / "I'm Romeo and Romeo Is Me") once as an
RGBA layer, then writes indexed PNGs with the normal names so `gfx.apply` imports them:

    python -X utf8 tools/gfx_title.py                 # reads work/gfx/src (extracted if missing), writes gfx/out/title

Deterministic: fonts under fonts/, no randomness; OpenCV (cv2) is used for dilation and inpainting (scenery copy).
Everything keeps each 8x8 tile inside its own palette bank: lettering colours are the nearest of the bank's 15 colours.
The silhouettes, flourish, bars and TM mark of the original art are kept.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

try:
    import cv2
except ImportError:                                           # pragma: no cover
    cv2 = None

SS = 4
FONT = ROOT / "fonts" / "MPLUSRounded1c-Bold-Latin.ttf"
W, H = 256, 192
SRC_KPC = ["NFP2D.KPC.TITLE_0", "NFP2D.KPC.RTIT_BG004", "NFP2D.KPC.RTIT_BG005"]
SRC_TEX = "NFP3D.3DG.RTIT_3D001.0"
REF = "NFP2D.KPC.RTIT_BG004"                    # the logo on plain black: its non-black pixels are the footprint

# ---------------------------------------------------------------------------- the lettering (256x192 frame)
SHEAR = 0.20
WORD_LINES = [  # text, font size, left x, baseline y, horizontal squeeze
    ("Hayate the", 38, 34, 64, 0.64),
    ("Combat Butler!", 29, 62, 94, 0.72),
]
SUB_LINES = [  # words (text, fill rgb), size, left x, baseline y
    ([("I'm ", (255, 246, 0)), ("Romeo ", (246, 148, 172)), ("and", (255, 246, 0))], 20, 84, 137),
    ([("Romeo ", (246, 148, 172)), ("Is ", (255, 246, 0)), ("Me", (148, 197, 238))], 20, 44, 157),
]
BODY = [(73, 119), (82, 115), (87, 121), (88, 132), (84, 141), (76, 146), (46, 146), (47, 133), (73, 131)]
PINK_TOP, PINK_BOT = np.array([246, 105, 150.0]), np.array([230, 0, 90.0])
WHITE, BLUE = (238, 238, 230), (8, 82, 164)
BLACK = (24, 8, 8)


def _font(size):
    return ImageFont.truetype(str(FONT), size * SS)


def _disk(r):
    k = int(round(r * SS)) * 2 + 1
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def _dilate(mask, r):
    return cv2.dilate(mask, _disk(r)) if r > 0 else mask


def _text_mask(lines, shear):
    """Uint8 mask at SS x of lines (text, size, x, baseline, xscale): squeezed, sheared about their own baseline.
    x is where the ink of the unsheared baseline starts."""
    out = np.zeros((H * SS, W * SS), np.uint8)
    for text, size, x, base, xs in lines:
        strip = Image.new("L", (W * SS * 2, H * SS), 0)
        ImageDraw.Draw(strip).text((0, base * SS), text, font=_font(size), fill=255, anchor="ls")
        bbox = strip.getbbox()
        strip = strip.crop((bbox[0], 0, bbox[2], H * SS))
        strip = strip.resize((max(1, round(strip.width * xs)), strip.height), Image.LANCZOS)
        im = Image.new("L", (W * SS, H * SS), 0)
        im.paste(strip, (round(x * SS), 0))
        if shear:
            im = im.transform(im.size, Image.AFFINE, (1, shear, -shear * base * SS, 0, 1, 0), Image.BICUBIC)
        out = np.maximum(out, np.array(im))
    return out


def _over(canvas, mask, rgb, alpha=1.0):
    """canvas: float (h,w,4) premultiplied RGBA; paint mask (uint8 0-255) with rgb (3,) or (h,w,3)."""
    a = (mask.astype(float) / 255.0 * alpha)[..., None]
    col = np.asarray(rgb, float)
    pre = np.concatenate([np.broadcast_to(col, canvas.shape[:2] + (3,)) * a, a], 2)
    canvas[...] = pre + canvas * (1 - a)


def logo_rgba(affine=None):
    """Float RGBA (H, W, 4), straight alpha, of the English logo in the 256x192 frame.
    affine = (scale, tx, ty) places a copy that is drawn bigger/shifted (the launch card)."""
    if cv2 is None:
        raise SystemExit("gfx_title needs opencv-python (cv2)")
    big = np.zeros((H * SS, W * SS, 4))
    # wordmark: blue ring, white ring, pink fill with a vertical gradient and a gloss line
    t = _text_mask(WORD_LINES, SHEAR)
    t = _dilate((t > 127).astype(np.uint8) * 255, 0.7)                 # chunkier strokes
    ring_b, ring_w = _dilate(t, 3.0), _dilate(t, 1.5)
    _over(big, ring_b, BLUE)
    _over(big, ring_w, WHITE)
    ys = np.arange(H * SS)[:, None, None]
    ys0 = min(l[3] - l[1] * 0.75 for l in WORD_LINES) * SS
    ys1 = max(l[3] for l in WORD_LINES) * SS
    f = np.clip((ys - ys0) / (ys1 - ys0), 0, 1)
    grad = PINK_TOP * (1 - f) + PINK_BOT * f
    _over(big, t, np.broadcast_to(grad, (H * SS, W * SS, 3)))
    # the silhouettes' bodies, which the Japanese subtitle blocks used to hide
    body = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(body).polygon([(x * SS, y * SS) for x, y in BODY], fill=255)
    _over(big, np.array(body), BLACK)
    # subtitle: black outline, white keyline, flat fills per word
    words = []
    for parts, size, x, base in SUB_LINES:
        cx = x
        for text, rgb in parts:
            words.append((text, size, cx, base, rgb))
            cx += _font(size).getlength(text) / SS
    full = np.zeros((H * SS, W * SS), np.uint8)
    masks = []
    for text, size, cx, base, rgb in words:
        im = Image.new("L", (W * SS, H * SS), 0)
        ImageDraw.Draw(im).text((cx * SS, base * SS), text, font=_font(size), fill=255, anchor="ls")
        m = (np.array(im) > 127).astype(np.uint8) * 255
        masks.append((m, rgb))
        full |= m
    _over(big, _dilate(full, 2.5), BLACK)
    _over(big, _dilate(full, 1.0), (255, 255, 255))
    for m, rgb in masks:
        _over(big, m, rgb)
    if affine:
        s, tx, ty = affine
        big = cv2.warpAffine(big.astype(np.float32), np.array([[s, 0, tx * SS], [0, s, ty * SS]], np.float32),
                             (W * SS, H * SS), flags=cv2.INTER_LINEAR).astype(float)
    # box downsample (premultiplied), back to straight alpha
    small = big.reshape(H, SS, W, SS, 4).mean((1, 3))
    a = small[..., 3:4]
    rgb = np.where(a > 0, small[..., :3] / np.maximum(a, 1e-6), 0)
    return np.concatenate([rgb, a], 2)


# ---------------------------------------------------------------------------- the Japanese to remove
def _family(rgb):
    """Logo colours of the wordmark (pinks, blues, white) as a boolean mask over an (h,w,3) uint8 image."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    pink = (r > g + 25) & (b > g) & (r >= 60)           # gold/orange (b < g) is the flourish: kept
    blue = (b > r + 20) & (b >= 40)
    white = (r > 200) & (g > 200) & (b > 200)
    return pink | blue | white


def footprint_mask(ref_rgb, ref_bg):
    """(word, sub) boolean masks (256x192 frame) of the Japanese lettering, from the logo on plain black."""
    f = np.any(np.abs(ref_rgb.astype(int) - np.array(ref_bg)) > 8, 2)
    yy, xx = np.mgrid[0:H, 0:W]
    word_area = (xx >= 8) & (xx < 238) & (yy >= 30) & (yy < 116)
    flourish = (xx >= 178) & (yy >= 46) & (yy < 74)                            # the gold flourish: kept as is
    word = f & word_area & _family(ref_rgb) & ~flourish
    tag = f & (xx >= 8) & (xx < 125) & (yy >= 78) & (yy < 92)                  # small English tagline
    curl = f & (xx >= 70) & (xx < 118) & (yy >= 58) & (yy < 84)               # gold curl tucked under the wordmark
    word |= tag | curl
    sub = f & (((xx >= 74) & (xx < 180) & (yy >= 118) & (yy < 142)) |
               ((xx >= 36) & (xx < 150) & (yy >= 134) & (yy < 164)))
    sub |= f & (xx >= 130) & (xx < 246) & (yy >= 108) & (yy < 120) & ~word      # stray edges of the old band
    sub &= ~((xx >= 136) & (xx < 150) & (yy >= 147) & (yy < 158))              # keep the TM mark
    k = np.ones((3, 3), np.uint8)
    word = cv2.dilate(word.astype(np.uint8), k).astype(bool)
    sub = cv2.dilate(sub.astype(np.uint8), k).astype(bool)
    return word, sub


# ---------------------------------------------------------------------------- KPC copies
def load_kpc(name, src):
    im = Image.open(src / f"{name}.png")
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)
    import json
    meta = json.loads((src / f"{name}.json").read_text())
    banks = (np.array(meta["tile_banks"], np.uint8) * 16).reshape(H // 8, W // 8).repeat(8, 0).repeat(8, 1)
    return im, arr, pal, banks


def quantise_to_banks(rgb, banks, pal):
    """Nearest colour (never nibble 0 if it is the magenta transparent entry) in each pixel's own bank."""
    cand = banks.astype(int)[:, :, None] + np.arange(16)
    cols = pal[cand].astype(float)                                              # (h,w,16,3)
    dist = (((cols - rgb[:, :, None, :]) ** 2) * np.array([3.0, 5.0, 2.0])).sum(3)    # luma-ish weights
    magenta = (cols == [255, 0, 255]).all(3)
    dist[magenta] = 1e12
    return np.take_along_axis(cand, dist.argmin(2)[:, :, None], 2)[:, :, 0].astype(np.uint8)


SHIFTS = [(0, -48), (0, 24), (-56, 0), (56, 0), (0, -24), (0, 48), (-28, -28), (28, 28), (-80, 0), (80, 0),
          (0, -72), (0, 72)]


TILE_SHIFTS = [(0, -6), (0, 3), (-7, 0), (7, 0), (0, -3), (0, 6), (-10, 0), (10, 0), (0, -9), (0, 9), (-3, 0), (3, 0),
               (-14, 0), (14, 0), (-5, -5), (5, 5), (-5, 5), (5, -5), (0, -12), (0, 12)]


def scenery_fill(rgb, mask):
    """Foliage under the removed logo: copy green, unmasked pixels from fixed offsets (keeps the leaf texture;
    Telea inpainting smears the sky colour in). Whatever is still open falls back to OpenCV inpainting."""
    k = mask.astype(bool)
    out = rgb.astype(float).copy()
    open_ = k.copy()
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    leaf = (g > r + 10) & (g > b + 20) & ~k
    yy, xx = np.mgrid[0:H, 0:W]
    for dx, dy in SHIFTS:
        sy, sx = yy + dy, xx + dx
        ok = (sy >= 0) & (sy < H) & (sx >= 0) & (sx < W)
        src_ok = np.zeros_like(open_)
        src_ok[ok] = leaf[sy[ok], sx[ok]]
        take = open_ & src_ok
        out[take] = rgb[sy[take], sx[take]]
        open_ &= ~take
    if open_.any():
        bgr = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_RGB2BGR)
        inp = cv2.cvtColor(cv2.inpaint(bgr, open_.astype(np.uint8), 4, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
        out[open_] = inp[open_]
    return out


def build_kpc(name, src, out, masks, logo, flat_bg):
    im, arr, pal, banks = load_kpc(name, src)
    word, sub = masks
    mask = word | sub
    rgb = pal[arr].astype(float)
    if flat_bg is not None:
        rgb[mask] = flat_bg
    else:
        rgb = scenery_fill(pal[arr], word)                       # leaves behind the wordmark
        k = cv2.dilate(sub.astype(np.uint8), np.ones((3, 3), np.uint8))   # sky and trunks behind the subtitle
        bgr = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR)
        inp = cv2.cvtColor(cv2.inpaint(bgr, k, 3, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
        rgb[k.astype(bool)] = inp[k.astype(bool)]
        mask |= k.astype(bool)
    a = logo[..., 3:4]
    comp = rgb * (1 - a) + logo[..., :3] * a
    touched = mask | (a[..., 0] > 0.02)
    new = quantise_to_banks(comp, banks, pal)
    res = arr.copy()
    res[touched] = new[touched]
    if flat_bg is None:
        # The scenery copy has almost no spare tiles (703 chars, import cannot add any). Where the Japanese is
        # removed and no lettering lands, reuse a whole untouched foliage tile of the same bank from a fixed
        # offset: the importer dedupes it into an existing char instead of spending a new one.
        tl = lambda m: m.reshape(H // 8, 8, W // 8, 8).any((1, 3))                      # noqa: E731
        t_mask, t_ink = tl(mask), tl(a[..., 0] > 0.02)
        tb = banks[::8, ::8] >> 4
        leaf = (lambda c: (c[..., 1].astype(int) > c[..., 0] + 10) & (c[..., 1].astype(int) > c[..., 2] + 20))(pal[arr])
        t_leaf = leaf.reshape(H // 8, 8, W // 8, 8).mean((1, 3))
        for ty, tx in np.argwhere(tl(word) & ~tl(sub) & ~t_ink):
            for dx, dy in TILE_SHIFTS:
                sy, sx = ty + dy, tx + dx
                if (0 <= sy < H // 8 and 0 <= sx < W // 8 and not t_mask[sy, sx] and not t_ink[sy, sx]
                        and tb[sy, sx] == tb[ty, tx] and t_leaf[sy, sx] >= 0.9):
                    res[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8] = arr[sy * 8:sy * 8 + 8, sx * 8:sx * 8 + 8]
                    break
    gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal]), out / f"{name}.png")
    return res


# ---------------------------------------------------------------------------- the 3DG texture copy
def build_tex(name, src, out, masks, logo):
    im = Image.open(src / f"{name}.png")
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)
    word, sub = masks
    dy = 32                                                                     # texture y = frame y - 32
    mask = np.zeros(arr.shape, bool)
    wide = cv2.dilate((word | sub).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)   # soft alpha fringe
    mask[:, :] = wide[dy:dy + arr.shape[0], :]
    lg = logo[dy:dy + arr.shape[0]]
    clear_val = np.bincount(arr[(arr >> 5) == 0]).argmax() if ((arr >> 5) == 0).any() else 0
    res = arr.copy()
    res[mask] = clear_val
    base = 224
    cols = pal[base:base + 32].astype(float)
    dist = ((lg[..., None, :3] - cols[None, None]) ** 2).sum(3)
    cidx = dist.argmin(2)
    alpha = np.rint(lg[..., 3] * 7).astype(int)
    on = alpha > 0
    res[on] = ((alpha << 5) | cidx)[on].astype(np.uint8)
    tr = im.info.get("transparency")                                            # per-index alpha of the PNG
    gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal], tr if isinstance(tr, (bytes, bytearray)) else None),
                 out / f"{name}.png")
    return res


# ---------------------------------------------------------------------------- title_alt copies (8bpp screens)
WHF = "NFP2D.KPC.WHF_BG01"
WHF_AFFINE = (1.07, -9.0, 7.5)                  # the launch card draws the same logo 7 % bigger (fitted on the pink)
BACKINTS = "NFP2D.KPC.BACKINTS"
BI_BOX = (150, 160, 106, 32)                    # x, y, w, h around the small blue logo
BI_LINES = [("Hayate the", 11, 160, 177, 0.78), ("Combat Butler!", 10, 168, 187, 0.78)]
BI_FILL, BI_OUT = (24, 72, 232), (255, 132, 56)


def warp_mask(m, affine):
    s, tx, ty = affine
    w = cv2.warpAffine(m.astype(np.uint8), np.array([[s, 0, tx], [0, s, ty]], np.float32), (W, H),
                       flags=cv2.INTER_NEAREST)
    return cv2.dilate(w, np.ones((3, 3), np.uint8)).astype(bool)


def quantise_free(rgb, pal, sel):
    """Nearest palette entry (8bpp images: any of the 256) for the selected pixels."""
    px = rgb[sel]
    d = (((px[:, None, :] - pal[None].astype(float)) ** 2) * np.array([3.0, 5.0, 2.0])).sum(2)
    out = np.zeros(sel.shape, np.uint8)
    out[sel] = d.argmin(1)
    return out


def telea(rgb, mask, radius=5):
    bgr = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2BGR)
    inp = cv2.cvtColor(cv2.inpaint(bgr, mask.astype(np.uint8), radius, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)
    out = rgb.astype(float).copy()
    out[mask] = inp[mask]
    return out


def build_whf(path_in, path_out, masks, logo, src_png):
    """Logo from the untouched original; the header band (rows 0-27) comes from the TSV render in path_in."""
    im = Image.open(src_png)
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)[:256]
    if Path(path_in).exists():
        arr[:28] = np.array(Image.open(path_in), np.uint8)[:28]
    mask = warp_mask(masks[0] | masks[1], WHF_AFFINE)
    rgb = telea(pal[arr], mask)
    logo2 = logo_rgba(WHF_AFFINE)
    a = logo2[..., 3:4]
    comp = rgb * (1 - a) + logo2[..., :3] * a
    touched = mask | (a[..., 0] > 0.02)
    res = arr.copy()
    res[touched] = quantise_free(comp, pal, touched)[touched]
    gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal]), path_out)


def build_backints(src, out):
    """The small blue logo (bottom right): Japanese wordmark out, English wordmark in (blue, orange outline)."""
    im = Image.open(src / f"{BACKINTS}.png")
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)[:256]
    rgb = pal[arr].astype(int)
    x, y, w, h = BI_BOX
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ink = ((b > r + 60) & (b > 120)) | ((r > 200) & (r - b > 70) & (g < 200))
    box = np.zeros(arr.shape, bool)
    box[y:y + h, x:x + w] = True
    mask = cv2.dilate((ink & box).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & box
    filled = telea(rgb, mask, 6)
    t = _text_mask(BI_LINES, 0.2)
    solid = _dilate(t, 0.2)
    ring = _dilate(t, 1.2)
    big = np.zeros((H * SS, W * SS, 4))
    _over(big, ring, BI_OUT)
    _over(big, solid, BI_FILL)
    small = big.reshape(H, SS, W, SS, 4).mean((1, 3))
    a = small[..., 3:4]
    lrgb = np.where(a > 0, small[..., :3] / np.maximum(a, 1e-6), 0)
    comp = filled * (1 - a) + lrgb * a
    touched = mask | (a[..., 0] > 0.02)
    res = arr.copy()
    res[touched] = quantise_free(comp, pal, touched)[touched]
    gfx.save_png(gfx.indexed(res, [tuple(c) for c in pal]), out / f"{BACKINTS}.png")


BACKBG2 = "NFP2D.KPC.BACKBG2"
BB_TILE = 64                                    # the screen repeats one 64x64 block (8x8 chars) 4x4 times
BB_ANGLE = 30                                   # the Japanese logo rises at ~45 degrees; 30 keeps 11 px Latin legible
BB_CENTRE = (31, 30)                            # centre of the Japanese logo plate inside the block
BB_LINES = [("Hayate the", 13, 0, -2, 0.80), ("Combat Butler!", 11, 0, 10, 0.75)]  # text, size, dx, baseline dy, xs
BB_BG = [2, 4, 5, 7, 9, 10, 12, 13]             # the lavender cloud colours (the logo uses 1 3 6 8 11 14 15)
BB_FILL, BB_RING, BB_OUT = (230, 123, 222), (213, 189, 213), (164, 115, 230)


def build_backbg2(src, out):
    """History screen backdrop: one 64x64 block with the Japanese series logo, tiled 4x4. Remove the logo
    (inpainted on the torus, so the repeat stays seamless), draw the English wordmark on the same diagonal in the
    logo's own pink, keyline and purple outline, fold it back onto the torus and repeat the block."""
    im = Image.open(src / f"{BACKBG2}.png")
    arr = np.array(im, np.uint8)
    pal = np.array(im.getpalette(), np.uint8).reshape(-1, 3)[:16]
    T = BB_TILE
    blk = arr[:T, :T]
    assert all((arr[y:y + T, x:x + T] == blk).all() for y in range(0, arr.shape[0], T) for x in range(0, W, T))
    rgb = pal[blk].astype(int)
    logo = (rgb[..., 0] - rgb[..., 1]) >= 20
    logo = cv2.dilate(np.tile(logo, (3, 3)).astype(np.uint8), np.ones((3, 3), np.uint8))[T:2 * T, T:2 * T] > 0
    tiled = telea(np.tile(rgb, (3, 3, 1)), np.tile(logo, (3, 3)), 4)[T:2 * T, T:2 * T]
    # lettering at SS x on a 3T canvas, centred on the middle block, rotated, then folded mod T
    n = 3 * T * SS
    lay = []
    for text, size, dx, dy, xs in BB_LINES:
        f = _font(size)
        strip = Image.new("L", (n, n), 0)
        ImageDraw.Draw(strip).text((n // 2, n // 2 + dy * SS), text, font=f, fill=255, anchor="ms")
        bbox = strip.getbbox()
        part = strip.crop(bbox)
        part = part.resize((max(1, round(part.width * xs)), part.height), Image.LANCZOS)
        im2 = Image.new("L", (n, n), 0)
        im2.paste(part, (n // 2 + dx * SS - part.width // 2, bbox[1]))
        lay.append(np.array(im2))
    t = np.maximum.reduce(lay)
    t = (t > 127).astype(np.uint8) * 255
    t = _dilate(t, 0.3)
    big = np.zeros((n, n, 4))
    _over(big, _dilate(t, 2.2), BB_OUT)
    _over(big, _dilate(t, 1.1), BB_RING)
    _over(big, t, BB_FILL)
    cx, cy = (T + BB_CENTRE[0]) * SS, (T + BB_CENTRE[1]) * SS
    m = cv2.getRotationMatrix2D((n / 2, n / 2), BB_ANGLE, 1.0)
    m[:, 2] += (cx - n / 2, cy - n / 2)
    big = cv2.warpAffine(big.astype(np.float32), m, (n, n), flags=cv2.INTER_LINEAR).astype(float)
    small = big.reshape(3 * T, SS, 3 * T, SS, 4).mean((1, 3))
    fold = np.zeros((T, T, 4))
    for by in range(3):
        for bx in range(3):
            piece = small[by * T:(by + 1) * T, bx * T:(bx + 1) * T]
            fold = piece + fold * (1 - piece[..., 3:4])
    a = fold[..., 3:4]
    lrgb = np.where(a > 0, fold[..., :3] / np.maximum(a, 1e-6), 0)
    ink = a[..., 0] > 0.35
    sel = logo | ink
    res = blk.copy()
    bgpal = np.full(pal.shape, 1e4)
    bgpal[BB_BG] = pal[BB_BG]
    res[logo] = quantise_free(tiled, bgpal, logo)[logo]                       # cloud: lavender colours only
    ink_rgb = np.where(a > 0.35, lrgb, tiled)
    lp = pal.astype(float)
    lp[0] = 1e4                                                               # never the transparent entry
    res[ink] = quantise_free(ink_rgb, lp, ink)[ink]
    assert sel.any()
    full = np.tile(res, (arr.shape[0] // T, W // T))
    gfx.save_png(gfx.indexed(full, [tuple(c) for c in np.array(im.getpalette(), np.uint8).reshape(-1, 3)]),
                 out / f"{BACKBG2}.png")
    return full


def ensure_src(src, names):
    missing = [n for n in names if not (src / f"{n}.png").exists()]
    if missing:
        specs = []
        for n in missing:
            grp, ext, stem = n.split(".")[:3]
            specs.append(f"{grp}.{ext}:{stem}")
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/gfx.py"), "extract", *specs, "--out", str(src)],
                       check=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "work/gfx/src"))
    ap.add_argument("--out", default=str(ROOT / "gfx/out/title"))
    ap.add_argument("--alt", action="store_true",
                    help="title_alt: redraw the logo of WHF_BG01, BACKINTS and BACKBG2 in gfx/out/title_alt "
                         "(render the TSV first)")
    ap.add_argument("--alt-out", default=str(ROOT / "gfx/out/title_alt"))
    args = ap.parse_args(argv)
    src, out = Path(args.src), Path(args.out)
    ensure_src(src, SRC_KPC + [SRC_TEX, WHF, BACKINTS, BACKBG2])
    _, ref_arr, ref_pal, _ = load_kpc(REF, src)
    ref_rgb = ref_pal[ref_arr]
    masks = footprint_mask(ref_rgb, (0, 0, 0))
    logo = logo_rgba()
    if args.alt:
        alt = Path(args.alt_out)
        alt.mkdir(parents=True, exist_ok=True)
        card = alt / f"{WHF}.png"
        build_whf(card, card, masks, logo, src / f"{WHF}.png")
        build_backints(src, alt)
        build_backbg2(src, alt)
        print("wrote", alt)
        return
    out.mkdir(parents=True, exist_ok=True)
    for n in SRC_KPC:
        flat = {"NFP2D.KPC.TITLE_0": (0, 156, 98), "NFP2D.KPC.RTIT_BG004": (0, 0, 0)}.get(n)
        build_kpc(n, src, out, masks, logo, flat)
    build_tex(SRC_TEX, src, out, masks, logo)
    print("wrote", out)


if __name__ == "__main__":
    main()
