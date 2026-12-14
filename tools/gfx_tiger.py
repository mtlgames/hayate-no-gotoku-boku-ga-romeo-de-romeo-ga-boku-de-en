"""Tiger group generator: python -X utf8 tools/gfx_tiger.py [--out gfx/out/tiger]

Renders gfx/tiger.tsv with tools/gfx.py, with one patch: on 4bpp KPC a "white" paper (nibble 15) becomes each tile
bank's own whitest nibble (TG_EBG_B01 has tiles whose bank has black at 15), and rows with `aa` set (the intro card
TG_TBG_B01) are antialiased, `turn` also reading top to bottom (its title strip). Then draws what the TSV cannot:
the title cells of TG_WCE_A01, the sticker pattern TG_BBG_A02, the finale TG_EBG_C01 and the title characters
TG_TBG_C01 3-9. Reads the ROM only; writes only the output folder.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx  # noqa: E402

ROOT = gfx.ROOT
CUR = {}


def whitest_nibbles(rgb):
    out = []
    for b in range(16):
        pal = rgb[b * 16:b * 16 + 16]
        if len(pal) < 16:
            out.append(15)
            continue
        s = [sum(c) for c in pal]
        best = max(s[1:])
        out.append(s.index(best, 1))
    return out


def banked(value, banks, sl):
    if banks is None:
        return value
    if value == 15:
        wn = np.array(whitest_nibbles(CUR["img"].rgb), np.uint8)
        return wn[banks[sl] >> 4] | banks[sl]
    return (value & 15) | banks[sl]


_render_row = gfx.render_row


def aa_row(img, row):
    """A row with `aa` set: antialiased lettering centred in `box` on a transparent A5I3 texture (pixel = alpha << 3 |
    colour; `ink` is the colour number). `flat` = as written (the thresholded gfx.py lettering is blocky at these
    sizes); `turn` = turned to read top to bottom."""
    from PIL import Image, ImageDraw
    S = 8
    font = gfx.load_font(row["font"], int(row["size"]) * S)
    text = row["text"].replace("\\n", "\n")
    measure = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, r, b = (round(v) for v in measure.multiline_textbbox((0, 0), text, font=font, align="center"))
    flat = Image.new("L", (r - l, b - t), 0)
    ImageDraw.Draw(flat).multiline_text((-l, -t), text, font=font, fill=255, align="center")
    line = flat.resize((round(flat.width * float(row["xscale"] or 1)), flat.height), Image.LANCZOS)
    if row["aa"] == "turn":
        line = line.transpose(Image.ROTATE_270)
    bx, by, bw, bh = map(int, row["box"].split(","))
    if line.width > bw * S or line.height > bh * S:
        raise ValueError(f"{row['text']!r}: {line.width // S}x{line.height // S} does not fit {bw}x{bh}")
    h, w = img.arr.shape
    big = Image.new("L", (w * S, h * S), 0)
    big.paste(line, (bx * S + (bw * S - line.width) // 2, by * S + (bh * S - line.height) // 2))
    alpha = np.rint(np.array(big.resize((w, h), Image.BOX)) / 255 * 31).astype(int)
    return np.where(alpha > 0, (alpha << 3) | int(row["ink"]), 0).astype(img.arr.dtype)


def render_row(img, row, loader=None):
    CUR["img"] = img
    if row.get("aa"):
        return aa_row(img, row)
    return _render_row(img, row, loader)


gfx.banked = banked
gfx.render_row = render_row


def load(cart, arch, ext, stem, idx=None):
    d = cart.get(arch + ".NFP", f"{stem}.{ext}")
    return next(i for i in gfx.decode(ext, d, cart, stem) if i.index == idx)


def save(img, out, arch, ext, stem, idx=None):
    gfx.save_png(img.image(), Path(out) / gfx.image_name(arch, ext, stem, idx))


# --------------------------------------------------------------------------- 4bpp KPC painting

def pixel_banks(img):
    return (np.array(img.meta["tile_banks"], np.uint8) * 16).repeat(8, 0).repeat(8, 1)


def to_nibbles(img, rgb, banks):
    """Nearest legal colour (nibbles 1-15 of each tile's own bank) for an (h, w, 3) picture."""
    pal = np.array(img.rgb, int)
    cand = (banks.astype(int))[:, :, None] + np.arange(1, 16)
    dist = ((pal[cand] - rgb[:, :, None, :]) ** 2).sum(3)
    return np.take_along_axis(cand, dist.argmin(2)[:, :, None], 2)[:, :, 0].astype(np.uint8)


def fill_from_nearest(rgb, mask):
    """Replace masked pixels by the nearest unmasked colour (grown one ring at a time)."""
    rgb = rgb.copy()
    todo = mask.copy()
    while todo.any():
        known = ~todo
        grown = np.zeros_like(todo)
        acc = np.zeros(rgb.shape, int)
        cnt = np.zeros(todo.shape, int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if not dy and not dx:
                    continue
                k = np.roll(np.roll(known, dy, 0), dx, 1)
                c = np.roll(np.roll(rgb, dy, 0), dx, 1)
                use = k & todo
                acc += np.where(use[:, :, None], c, 0)
                cnt += use
        new = todo & (cnt > 0)
        if not new.any():
            break
        rgb[new] = acc[new] // cnt[new][:, None]
        todo &= ~new
    return rgb


def black_text(img, arr, banks, lines, size, xs, right, top, pitch, cls="header", thr=0.5):
    """Black lettering right-aligned at x=right, first line's top at y=top, one line per `pitch` rows."""
    H, W = arr.shape
    for n, text in enumerate(lines):
        cov, base, cap = gfx.text_cov(text, cls, size, xs)
        solid = cov >= thr
        h, w = solid.shape
        x0, y0 = right - w, top + n * pitch + (pitch - h) // 2
        sl = (slice(y0, y0 + h), slice(x0, x0 + w))
        black = to_nibbles(img, np.zeros((h, w, 3), int), banks[sl])
        arr[sl] = np.where(solid, black, arr[sl])


def finale(cart, out):
    img = load(cart, "NFP2D", "KPC", "TG_EBG_C01")
    arr = img.arr.copy()
    banks = pixel_banks(img)
    rgb = np.array(img.rgb, int)[arr]
    sat = rgb.max(2) - rgb.min(2)
    lum = rgb.sum(2) // 3
    cand = (sat < 28) & (lum < 228)
    mask = (sat < 28) & (lum < 110)
    for _ in range(3):                      # the grey anti-aliased rim of the brush strokes, nothing else
        g = mask.copy()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                g |= np.roll(np.roll(mask, dy, 0), dx, 1)
        mask = g & cand
    grown = mask.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grown |= np.roll(np.roll(mask, dy, 0), dx, 1)
    grown[0, :] = grown[-1, :] = False
    grown[:, 0] = grown[:, -1] = False
    clean = fill_from_nearest(rgb, grown)
    new = to_nibbles(img, clean, banks)
    new = np.where(grown, new, arr)
    black_text(img, new, banks, ["Butler", "Tiger's", "Den"], 36, 0.9, 250, 6, 46)
    # seal: a framed END where the 完 stamp was
    sl = (slice(152, 188), slice(212, 252))
    black = to_nibbles(img, np.zeros((36, 40, 3), int), banks[sl])
    frame = np.zeros((36, 40), bool)
    frame[:3, :] = frame[-3:, :] = True
    frame[:, :3] = frame[:, -3:] = True
    new[sl] = np.where(frame, black, new[sl])
    cov, base, cap = gfx.text_cov("END", "header", 13, 0.85)
    solid = cov >= 0.5
    h, w = solid.shape
    s2 = (slice(152 + (36 - h) // 2, 152 + (36 - h) // 2 + h), slice(212 + (40 - w) // 2, 212 + (40 - w) // 2 + w))
    new[s2] = np.where(solid, to_nibbles(img, np.zeros((h, w, 3), int), banks[s2]), new[s2])
    img.arr = new
    save(img, out, "NFP2D", "KPC", "TG_EBG_C01")


def stickers(cart, out):
    """TG_BBG_A02 is a 128x128 pattern repeated 2x2 holding two tiger stickers each with the tilted title on a band."""
    from PIL import Image, ImageDraw
    img = load(cart, "NFP2D", "KPC", "TG_BBG_A02")
    arr = img.arr.copy()
    banks = pixel_banks(img)
    R = 72
    sub = arr[:R, :R]
    rgb = np.array(img.rgb, int)[sub]
    # A dark plate with white lettering laid over the old tilted title (the old art was in front of the tiger too).
    S = 8
    ang = np.radians(24.1)
    cx, cy = 32.0, 39.5                      # plate centre (kept inside dark-capable tile banks)
    length, thick = 64.0, 19.0
    ux, uy = np.cos(ang), -np.sin(ang)       # along the band, rising to the right
    vx, vy = np.sin(ang), np.cos(ang)        # across it
    corners = [(cx + sx * ux * length / 2 + sy * vx * thick / 2, cy + sx * uy * length / 2 + sy * vy * thick / 2)
               for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    plate = Image.new("L", (R * S, R * S), 0)
    ImageDraw.Draw(plate).polygon([(x * S, y * S) for x, y in corners], fill=255)
    border = Image.new("L", (R * S, R * S), 0)
    ImageDraw.Draw(border).polygon([(x * S, y * S) for x, y in corners], outline=255, width=int(1.2 * S))
    font1 = gfx.load_font("header", int(7.0 * S))
    font2 = gfx.load_font("header", int(8.0 * S))
    txt = Image.new("L", (int(length * S), int(thick * S)), 0)
    drw = ImageDraw.Draw(txt)
    drw.text((txt.width // 2, int(thick * S * 0.27)), "BUTLER", font=font1, fill=255, anchor="mm")
    drw.text((txt.width // 2, int(thick * S * 0.72)), "TIGER'S DEN", font=font2, fill=255, anchor="mm")
    txt = txt.rotate(np.degrees(ang), resample=Image.BICUBIC, expand=True)
    letters = Image.new("L", (R * S, R * S), 0)
    letters.paste(txt, (int(cx * S - txt.width / 2), int(cy * S - txt.height / 2)))

    def cover(im):
        return np.array(im.resize((R, R), Image.BOX)) / 255.0
    plate_m, border_m, letter_m = cover(plate) >= 0.5, cover(border) >= 0.45, cover(letters) >= 0.5
    pic = rgb.copy()
    pic[plate_m] = (20, 12, 14)
    pic[(border_m & plate_m) | letter_m] = (250, 250, 250)
    # tiles of the pure-pink bank have no dark or white nibble and held no old lettering: leave them alone
    pal = np.array(img.rgb, int)
    has_dark = np.array([pal[b * 16 + 1:b * 16 + 16].sum(1).min() < 150 for b in range(16)])
    usable = has_dark[banks[:R, :R] >> 4]
    changed = (plate_m | letter_m) & usable
    new_sub = np.where(changed, to_nibbles(img, pic, banks[:R, :R]), sub)
    for oy_, ox_ in ((0, 0), (64, 64), (128, 0), (0, 128), (128, 128), (192, 64), (64, 192), (192, 192)):
        h, w_ = min(R, 256 - oy_), min(R, 256 - ox_)
        arr[oy_:oy_ + h, ox_:ox_ + w_] = new_sub[:h, :w_]
    img.arr = arr
    save(img, out, "NFP2D", "KPC", "TG_BBG_A02")


FONT3x5 = {
    "B": ("110", "101", "110", "101", "110"), "U": ("101", "101", "101", "101", "111"),
    "L": ("100", "100", "100", "100", "111"),
    "T": ("111", "010", "010", "010", "010"), "I": ("1", "1", "1", "1", "1"),
    "G": ("111", "100", "101", "101", "111"), "E": ("111", "100", "110", "100", "111"),
    "R": ("110", "101", "110", "101", "101"), "'": ("1", "1", "0", "0", "0"),
    "S": ("111", "100", "111", "001", "111"), "D": ("110", "101", "101", "101", "110"),
    "N": ("10001", "11001", "10101", "10011", "10001"),
}
# The banner tiles run left to right at these cell x positions; the game reveals them from the left, one per frame.
# The red line reads BUTLER TIGER'S DEN (the Japanese tiles hold 執事とらのあな, glossary "Butler Tiger's Den"): it is
# laid out once across the whole banner, letters kept off the columns no tile covers, and each tile takes its slice.
TITLE_X = [-34, -30, -21, -13, -4, 4, 12, 21, 31]
TITLE = "BUTLER TIGER'S DEN"
# start column and word spaces searched so the uncovered columns fall between letters (none splits a letter, DEN's
# letters stay closer than the word gap): 1 and (4, 2) leave two one-column slides, before L and before N
TITLE_START, TITLE_SPACES = 1, (4, 2)
RED, SHADOW = 14, 5


def title_strip():
    """(x0, strip): the lettered banner as tile values, one column per cell x from x0; and which tile owns each column."""
    x0, x1 = TITLE_X[0], TITLE_X[-1] + 8
    owner = np.full(x1 - x0, -1)
    for t in reversed(range(len(TITLE_X))):          # an overlap goes to the left tile
        owner[TITLE_X[t] - x0:TITLE_X[t] - x0 + 8] = t
    ink = np.zeros((8, x1 - x0), bool)
    cur = TITLE_START
    spaces = iter(TITLE_SPACES)
    for ch in TITLE:
        if ch == " ":
            cur += next(spaces)
            continue
        rows = FONT3x5[ch]
        rows = rows[:3] + (rows[2],) + rows[3:]      # 3x6: a little taller
        cols = [c for c in range(len(rows[0])) if any(r[c] == "1" for r in rows)]
        while any(owner[cur + c] < 0 for c in cols):  # no tile there: slide right
            cur += 1
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    ink[r, cur + c] = True
        cur += len(rows[0]) + 1
    if cur - 1 > x1 - x0:
        raise ValueError(f"title {TITLE!r} needs {cur - 1} px, the banner has {x1 - x0}")
    sh = np.zeros_like(ink)
    sh[1:, 1:] = ink[:-1, :-1]
    strip = np.zeros(ink.shape, np.uint8)
    strip[sh & ~ink] = SHADOW
    strip[ink] = RED
    strip[:, owner < 0] = 0
    return x0, strip, owner


def title_cells(cart, out):
    n = 0
    x0, strip, owner = title_strip()
    for idx in range(10, 41):
        img = load(cart, "NFP2D", "YCE", "TG_WCE_A01", idx)
        ox, oy = img.meta["origin"]
        arr = img.arr.copy()
        for x, y, w, h, _ in img.meta["parts"]:
            if y != 0 or w != 8 or h != 8 or x not in TITLE_X:
                continue
            ix, iy = x - ox, y - oy
            cols = slice(x - x0, x - x0 + 8)
            tile = strip[:, cols].copy()
            tile[:, owner[cols] != TITLE_X.index(x)] = 0
            arr[iy:iy + 8, ix:ix + 8] = tile
        img.arr = arr
        save(img, out, "NFP2D", "YCE", "TG_WCE_A01", idx)
        n += 1
    return n


# The bamboo intro card (TG_TBG_C01) is seven textures on seven quads of the bottom screen, all at scale 1; these
# are their screen rectangles (x, y, w, h), located by matching the original textures on the original card. The
# Japanese reads in right-to-left columns, so the English is typeset as one picture and each letter goes to a quad
# that holds it whole.
CARD_QUADS = {3: (132, -22, 128, 128), 4: (139, 58, 128, 128), 5: (106, 45, 64, 64), 6: (96, 95, 64, 64),
              7: (66, 25, 64, 64), 8: (-11, -61, 128, 256), 9: (-8, 73, 128, 128)}
CARD_LINES = (("BUTLER", 62), ("TIGER'S", 106), ("DEN", 152))   # text, baseline row on screen
CARD_SIZE, CARD_TRACK, CARD_EDGE = 46, 3, 2                     # font size, px between letters, white rim in px


def card_letters(font):
    """[(ink coverage 0-1, rim mask)] per letter, each a full 256x192 picture."""
    ss = gfx.SS
    out = []
    for text, base in CARD_LINES:
        adv = [font.getlength(c) / ss + CARD_TRACK for c in text]
        x = (256 - (sum(adv) - CARD_TRACK)) / 2
        for ch, step in zip(text, adv):
            im = Image.new("L", (256 * ss, 192 * ss), 0)
            ImageDraw.Draw(im).text((round(x * ss), base * ss), ch, font=font, fill=255, anchor="ls")
            cov = np.array(im.resize((256, 192), Image.BOX)) / 255.0
            rim = cov >= 0.5
            for _ in range(CARD_EDGE):
                grown = rim.copy()
                grown[1:] |= rim[:-1]
                grown[:-1] |= rim[1:]
                grown[:, 1:] |= rim[:, :-1]
                grown[:, :-1] |= rim[:, 1:]
                rim = grown
            out.append((cov, rim))
            x += step
    return out


def card_quad(mask):
    """The texture whose quad holds every pixel of the mask."""
    ys, xs = np.nonzero(mask)
    for idx, (x, y, w, h) in CARD_QUADS.items():
        if x <= xs.min() and xs.max() < x + w and y <= ys.min() and ys.max() < y + h:
            return idx
    raise gfx.GfxError(f"no title-card quad holds the letter at x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")


def title_chars(cart, out):
    letters = [(cov, rim, card_quad(rim)) for cov, rim in card_letters(gfx.load_font("header", CARD_SIZE * gfx.SS))]
    for idx, (qx, qy, w, h) in CARD_QUADS.items():
        img = load(cart, "NFP3D", "3DG", "TG_TBG_C01", idx)
        pal = np.array([img.rgb[248 + i] for i in range(8)], int)      # A5I3: alpha << 3 | colour
        screen = np.zeros((192 + 512, 256 + 512), np.uint8)
        view = screen[256:448, 256:512]
        for cov, rim, owner in letters:
            if owner != idx:
                continue
            grey = np.where(cov >= 0.5, 255 * (1 - cov) * 0.5, 255 * (1 - cov))[:, :, None]
            colour = ((pal[None, None] - grey[:, :, None]) ** 2).sum(3).argmin(2)
            view[rim] = (31 << 3) | colour[rim]
        img.arr = screen[256 + qy:256 + qy + h, 256 + qx:256 + qx + w].copy()
        save(img, out, "NFP3D", "3DG", "TG_TBG_C01", idx)
    return len(CARD_QUADS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "gfx/out/tiger"))
    ap.add_argument("--rom", default=str(ROOT / "rom/hayate.nds"))
    ap.add_argument("--tsv", default=str(ROOT / "gfx/tiger.tsv"))
    a = ap.parse_args()
    cart = gfx.Cart(a.rom)
    done = gfx.render(cart, a.tsv, a.out)
    print(len(done), "images from the TSV")
    finale(cart, a.out)
    print(title_cells(cart, a.out), "title cells")
    print(title_chars(cart, a.out), "title-card textures")
    stickers(cart, a.out)


if __name__ == "__main__":
    main()
