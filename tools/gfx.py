"""Graphics-text generator: extract images from the cart, typeset English into them, re-import.

  extract  STEMSPEC.. --out work/gfx/src     every image as an indexed PNG plus a JSON sidecar
  render   gfx/<group>.tsv --out gfx/out/<g> English indexed PNGs from a translation TSV
  verify   gfx/<group>.tsv --out gfx/out/<g>  rectcover.py on every image (clear rects cover the Japanese)
  check    PNG..                              dry-run import: member sizes and side-effect warnings
  import   (library) apply(cart_or_image, pngs) -> {archive: {member: unpacked bytes}} for the build
           (the member bytes go through nfp.rebuild / marker.install; .warnings lists side effects)
TSV columns and the workflow: work/gfx/README.md.

STEMSPEC is ARCHIVE.EXT:STEMGLOB, as in docs/re/graphics.md ("NFP2D.KPC:MSEL_B01",
"NFP3D.3DG:MSEL_3D[12]0[1-6]", "NFP2D.YCE:*"). ARCHIVE.EXT means ARCHIVE.NFP members ending .EXT.
Image files are named ARCHIVE.EXT.STEM[.INDEX].png (INDEX = cell or texture number; KPC has none).

Pixel values in every PNG are the real palette indices of the image:
  KPC   whole background; 4bpp pixel = bank*16 + nibble (the tile's own bank), 8bpp = index.
  YCE   one cell composed from its sprite parts; 16 colours, index 0 transparent.
  NCE   same, palette from the matching .NCL.
  3DG   one texture; format 1 (A3I5) and 6 (A5I3) store the raw texel byte (alpha<<5|idx or
        alpha<<3|idx) with the alpha in the PNG tRNS chunk; formats 2, 3, 4 store the index.
        Format 5 (compressed 4x4) and 7 (direct colour) are not handled (listed by extract).
Import re-encodes only what changed and reports side effects (shared tiles or texels) as warnings.
"""
import argparse
import fnmatch
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
from ndspy import lz10, rom as ndsrom
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nfp  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
EXTS = ("KPC", "YCE", "NCE", "3DG")
SHAPES = (((8, 8), (16, 16), (32, 32), (64, 64)),
          ((16, 8), (32, 8), (32, 16), (64, 32)),
          ((8, 16), (8, 32), (16, 32), (32, 64)))
NAME = re.compile(r"^(?P<arch>\w+)\.(?P<ext>KPC|YCE|NCE|3DG)\.(?P<stem>[^.]+?)(?:\.(?P<idx>\d+))?\.png$")


class GfxError(ValueError):
    pass


# --------------------------------------------------------------------------- LZ10

def lz10_compress(data):
    """Optimal-parse LZ10 (displacement >= 2, so it is also safe for VRAM-direct decompression)."""
    data = bytes(data)
    n = len(data)
    head, prev = {}, [-1] * n
    best = [(0, 0)] * n
    for i in range(n):
        if i + 3 <= n:
            key = data[i:i + 3]
            j = head.get(key, -1)
            limit = min(18, n - i)
            tries, bl, bd = 0, 0, 0
            while j >= 0 and i - j <= 4096 and tries < 200:
                if i - j >= 2:
                    k = 3
                    while k < limit and data[j + k] == data[i + k]:
                        k += 1
                    if k > bl:
                        bl, bd = k, i - j
                        if k == limit:
                            break
                tries += 1
                j = prev[j]
            best[i] = (bl, bd)
            prev[i] = head.get(key, -1)
            head[key] = i
    inf = 1 << 60
    cost = [inf] * (n + 1)
    step = [None] * (n + 1)
    cost[0] = 0
    for i in range(n):
        c = cost[i]
        if c + 9 < cost[i + 1]:
            cost[i + 1], step[i + 1] = c + 9, (1, 0)
        bl, bd = best[i]
        for ln in range(3, bl + 1):
            if c + 17 < cost[i + ln]:
                cost[i + ln], step[i + ln] = c + 17, (ln, bd)
    ops, i = [], n
    while i > 0:
        ln, bd = step[i]
        ops.append((ln, bd))
        i -= ln
    ops.reverse()
    out = bytearray(struct.pack("<I", n << 8 | 0x10))
    pos = 0
    for g in range(0, len(ops), 8):
        group = ops[g:g + 8]
        flags = 0
        body = bytearray()
        for b, (ln, bd) in enumerate(group):
            if ln == 1:
                body.append(data[pos])
            else:
                flags |= 0x80 >> b
                body += bytes((((ln - 3) << 4) | ((bd - 1) >> 8), (bd - 1) & 255))
            pos += ln
        out.append(flags)
        out += body
    return bytes(out)


def pack_part(raw, compressed):
    return lz10_compress(raw) if compressed else bytes(raw)


# --------------------------------------------------------------------------- cart

class Cart:
    """Read-only view of a cartridge image: archives by name, members unpacked on demand."""

    def __init__(self, src=None):
        if isinstance(src, Cart):
            self.__dict__ = src.__dict__
            return
        if src is None:
            src = ROOT / "rom/hayate.nds"
        if hasattr(src, "getFileByName"):
            self.rom = src
        else:
            data = Path(src).read_bytes() if isinstance(src, (str, Path)) else bytes(src)
            self.rom = ndsrom.NintendoDSRom(data)
        self._members = {}

    def members(self, archive):
        if archive not in self._members:
            self._members[archive] = {m.name: m for m in nfp.members(self.rom.getFileByName(archive))}
        return self._members[archive]

    def get(self, archive, name):
        return self.members(archive)[name].unpack()

    def match(self, spec):
        """'NFP2D.KPC:MSEL_B0*' -> [(archive, ext, stem)] in archive order."""
        head, _, glob = spec.partition(":")
        arch, _, ext = head.rpartition(".")
        if ext not in EXTS or not arch:
            raise GfxError(f"bad stem spec {spec!r}: want ARCHIVE.EXT:GLOB with EXT in {EXTS}")
        archive = arch + ".NFP"
        found = []
        for name in self.members(archive):
            stem, _, e = name.rpartition(".")
            if e == ext and fnmatch.fnmatchcase(stem, glob or "*"):
                found.append((arch, ext, stem))
        if not found:
            raise GfxError(f"nothing matches {spec!r}")
        return found


def word(d, at):
    return struct.unpack_from("<I", d, at)[0]


def palette_rgb(pal, count=256):
    """RGB555 bytes -> flat list of 256 (r, g, b); missing entries black."""
    v = np.frombuffer(bytes(pal[:len(pal) // 2 * 2]), "<u2")
    rgb = np.stack((v & 31, (v >> 5) & 31, (v >> 10) & 31), 1).astype(int) * 255 // 31
    out = [tuple(int(c) for c in row) for row in rgb[:count]]
    return out + [(0, 0, 0)] * (256 - len(out))


def indexed(arr, rgb, alpha=None):
    im = Image.fromarray(np.ascontiguousarray(arr, np.uint8), "P")
    im.putpalette([c for px in rgb for c in px])
    if alpha is not None:
        im.info["transparency"] = bytes(alpha)
    return im


def save_png(im, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tr = im.info.get("transparency")
    if isinstance(tr, (bytes, bytearray)):
        im.save(path, transparency=bytes(tr))
    elif isinstance(tr, int):
        im.save(path, transparency=tr)
    else:
        im.save(path)


def load_indexed(path_or_img):
    im = Image.open(path_or_img) if isinstance(path_or_img, (str, Path)) else path_or_img
    if im.mode != "P":
        raise GfxError(f"{path_or_img}: must be an indexed (mode P) PNG, got {im.mode}")
    return np.array(im, np.uint8)


class Img:
    def __init__(self, index, arr, rgb, alpha, meta):
        self.index, self.arr, self.rgb, self.alpha, self.meta = index, arr, rgb, alpha, meta

    def image(self):
        return indexed(self.arr, self.rgb, self.alpha)


# --------------------------------------------------------------------------- KPC (2CPK)

class Kpc:
    PARTS = ((16, 10), (92, 11), (128, 9))      # (length/offset field, LZ10 flag byte): screen, chars, palette

    def __init__(self, d):
        if d[:4] != b"2CPK":
            raise GfxError("not a 2CPK file")
        self.d = bytes(d)
        self.w, self.h = struct.unpack_from("<HH", d, 12)
        self.four = d[29] == 0
        self.stored, self.raw, self.flags = [], [], []
        for at, flag in self.PARTS:
            length, off = struct.unpack_from("<II", d, at)
            s = self.d[off:off + length]
            self.stored.append(s)
            self.flags.append(bool(d[flag]))
            self.raw.append(lz10.decompress(s) if d[flag] else s)
        self.screen = np.frombuffer(self.raw[0], "<u2").reshape(self.h, self.w)
        self.chars = self.char_array(self.raw[1])

    def char_array(self, raw):
        a = np.frombuffer(raw, np.uint8)
        if self.four:
            a = np.stack((a & 15, a >> 4), 1)
        return a.reshape(-1, 8, 8)

    def char_bytes(self, chars):
        if self.four:
            flat = chars.reshape(-1, 2)
            return (flat[:, 0] | flat[:, 1] << 4).astype(np.uint8).tobytes()
        return chars.astype(np.uint8).tobytes()

    @staticmethod
    def flip(tile, bits):
        if bits & 1:
            tile = tile[..., :, ::-1]
        if bits & 2:
            tile = tile[..., ::-1, :]
        return tile

    def tiles(self):
        """(h, w, 8, 8) pixels as drawn (flips applied, bank added for 4bpp)."""
        e = self.screen
        px = self.chars[e & 1023].copy()
        for bit, axis in ((1024, 2), (2048, 1)):
            m = (e & bit) != 0
            px[m] = np.flip(px[m], axis=axis)
        if self.four:
            px += ((e >> 12) * 16).astype(np.uint8)[:, :, None, None]
        return px

    def image(self):
        px = self.tiles().transpose(0, 2, 1, 3).reshape(self.h * 8, self.w * 8)
        return px

    def layout(self, stored):
        out = bytearray(self.d[:0xC0])
        order = sorted(range(3), key=lambda i: struct.unpack_from("<I", self.d, self.PARTS[i][0] + 4)[0])
        for i in order:
            out += bytes(-len(out) % 32)
            struct.pack_into("<II", out, self.PARTS[i][0], len(stored[i]), len(out))
            out += stored[i]
        return bytes(out)


def kpc_decode(d, cart, stem):
    k = Kpc(d)
    px = k.image()
    meta = dict(kind="kpc", width=k.w * 8, height=k.h * 8, bpp=4 if k.four else 8,
                tile_banks=(k.screen >> 12).tolist() if k.four else None,
                chars=int(len(k.chars)), screen_lz10=k.flags[0], chars_lz10=k.flags[1])
    return [Img(None, px, palette_rgb(k.raw[2]), None, meta)]


def kpc_encode(d, edits, cart, stem):
    k = Kpc(d)
    if set(edits) != {None}:
        raise GfxError("KPC has one image, no index")
    new = edits[None]
    if new.shape != (k.h * 8, k.w * 8):
        raise GfxError(f"size {new.shape[::-1]} != original {(k.w * 8, k.h * 8)}")
    old_t = k.tiles()
    new_t = new.reshape(k.h, 8, k.w, 8).transpose(0, 2, 1, 3)
    changed = (old_t != new_t).any(axis=(2, 3))
    if not changed.any():
        return d, []
    screen = k.screen.copy()
    chars = k.chars.copy()
    count = len(chars)
    if k.four:
        new_banks = new_t[:, :, 0, 0] >> 4
        bad = changed & ((new_t >> 4) != new_banks[:, :, None, None]).any(axis=(2, 3))
        if bad.any():
            where = [(int(x) * 8, int(y) * 8) for y, x in np.argwhere(bad)[:8]]
            raise GfxError(f"pixels mix palette banks inside a tile at origins (x,y) {where}"
                           f" ({int(bad.sum())} tiles)")
        new_t = new_t & 15
    used = set(np.unique(screen[~changed] & 1023).tolist())
    was_used = set(np.unique(screen & 1023).tolist())
    free = [c for c in range(count) if c not in used]
    table = {}

    def register(c):
        for bits in range(4):
            table.setdefault(Kpc.flip(chars[c], bits).tobytes(), (c, bits))

    for c in sorted(used):
        register(c)
    placed = 0
    for y, x in np.argwhere(changed):
        tile = np.ascontiguousarray(new_t[y, x])
        hit = table.get(tile.tobytes())
        if hit is None:
            if not free:
                raise GfxError(f"needs more tiles than the original {count} "
                               f"({int(changed.sum())} changed cells; simplify or reuse artwork)")
            c = free.pop(0)
            chars[c] = tile
            register(c)
            used.add(c)
            hit = (c, 0)
            placed += 1
        c, bits = hit
        e = (int(new_banks[y, x]) << 12) if k.four else (int(screen[y, x]) & 0xF000)
        screen[y, x] = e | (bits << 10) | c
    for c in was_used - used:
        chars[c] = 0
    stored = list(k.stored)
    raw_screen = screen.astype("<u2").tobytes()
    raw_chars = k.char_bytes(chars)
    if raw_screen != k.raw[0]:
        stored[0] = pack_part(raw_screen, k.flags[0])
    if raw_chars != k.raw[1]:
        stored[1] = pack_part(raw_chars, k.flags[1])
    return k.layout(stored), []


# --------------------------------------------------------------------------- sprite cells (YCE, NCE)

class Part:
    def __init__(self, rec, x, y, w, h, start):
        self.rec, self.x, self.y, self.w, self.h, self.start = rec, x, y, w, h, start


class Cell:
    def __init__(self, parts, chars_at, chars_len, pal):
        self.parts, self.chars_at, self.chars_len, self.pal = parts, chars_at, chars_len, pal
        if parts:
            self.left = min(p.x for p in parts)
            self.top = min(p.y for p in parts)
            self.w = max(p.x + p.w for p in parts) - self.left
            self.h = max(p.y + p.h for p in parts) - self.top
        else:
            self.left = self.top = 0
            self.w = self.h = 8

    def part_pixels(self, data, p):
        at = self.chars_at + p.start * 32
        n = p.w * p.h // 2
        if p.start * 32 + n > self.chars_len:
            raise GfxError("sprite part runs past its tile block")
        a = np.frombuffer(bytes(data[at:at + n]), np.uint8)
        a = np.stack((a & 15, a >> 4), 1).reshape(-1, 8, 8)
        return a.reshape(p.h // 8, p.w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(p.h, p.w)

    def render(self, data):
        """canvas indices (0 = transparent) and the owner part of every pixel (-1 = none)."""
        canvas = np.zeros((self.h, self.w), np.uint8)
        cover = np.full((self.h, self.w), -1, int)
        opaque_owner = np.full((self.h, self.w), -1, int)
        for n in reversed(range(len(self.parts))):      # part 0 is drawn last, on top
            p = self.parts[n]
            px = self.part_pixels(data, p)
            sl = (slice(p.y - self.top, p.y - self.top + p.h), slice(p.x - self.left, p.x - self.left + p.w))
            opaque = px != 0
            canvas[sl][opaque] = px[opaque]
            cover[sl] = n
            opaque_owner[sl][opaque] = n
        # a pixel belongs to the topmost part with an opaque texel there, else to the topmost part covering it
        return canvas, np.where(opaque_owner >= 0, opaque_owner, cover)


def read_parts(d, off, count):
    parts = []
    for i in range(count):
        rec = off + 20 * i
        x, y, shape, size, start = struct.unpack_from("<hh8xBB2xI", d, rec)
        w, h = SHAPES[shape][size]
        parts.append(Part(rec, x, y, w, h, start))
    return parts


def yce_cells(d):
    if d[:4] != b"ECNY":
        raise GfxError("not an ECNY file")
    cells = []
    for i in range(word(d, 28)):
        at = 24 + word(d, 32 + i * 4)
        count, start, size, p = struct.unpack_from("<4I", d, at + 8)
        cells.append(Cell(read_parts(d, at + 28, count), at + start, size, bytes(d[at + p:at + p + 32])))
    return cells


def nce_cells(d, cart, stem):
    p = d.index(b"CHAR")
    chars_at, chars_len = p + 16, word(d, p + 4) - 16
    palette = {"BTR_VSNA": "BTR_VS", "BTR_GUSA": "BTR_DOKI"}.get(stem, stem)
    pal = cart.get("NFP2D.NFP", palette + ".NCL")[32:64]
    cells, at = [], 28
    for i in range(word(d, 24)):
        count = word(d, at)
        cells.append(Cell(read_parts(d, at + 4, count), chars_at, chars_len, pal))
        at += 4 + count * 20
    return cells


def cells_of(ext, d, cart, stem):
    return yce_cells(d) if ext == "YCE" else nce_cells(d, cart, stem)


def sprite_decode(ext, d, cart, stem):
    out = []
    for i, c in enumerate(cells_of(ext, d, cart, stem)):
        canvas, _ = c.render(d)
        flags = [p.rec for p in c.parts if d[p.rec + 6:p.rec + 8] != b"\0\0"]
        meta = dict(kind=ext.lower(), width=c.w, height=c.h, bpp=4, origin=[c.left, c.top],
                    parts=[[p.x, p.y, p.w, p.h, p.start] for p in c.parts],
                    unverified_part_flags=len(flags))
        out.append(Img(i, canvas, palette_rgb(c.pal, 16), [0] + [255] * 255, meta))
    return out


def sprite_encode(ext, d, edits, cart, stem):
    data = bytearray(d)
    warnings = []
    before = [(c, c.render(d)[0]) for c in cells_of(ext, d, cart, stem)]
    cells = [c for c, _ in before]
    for idx, new in sorted(edits.items()):
        if not 0 <= idx < len(cells):
            raise GfxError(f"{stem}: no cell {idx}")
        cell = cells[idx]
        canvas, owner = cell.render(data)
        if new.shape != canvas.shape:
            raise GfxError(f"{stem}.{idx}: size {new.shape[::-1]} != original {canvas.shape[::-1]}")
        if (new > 15).any():
            raise GfxError(f"{stem}.{idx}: index above 15 in a 16-colour cell")
        diff = new != canvas
        if not diff.any():
            continue
        if (diff & (owner < 0)).any():
            raise GfxError(f"{stem}.{idx}: edited pixels lie outside every sprite part")
        # Write each differing pixel into the part that shows it; a pixel made transparent can uncover a lower
        # part, so repeat until the cell renders as edited (at most once per layer).
        for _ in range(len(cell.parts) + 1):
            for n, p in enumerate(cell.parts):
                mine = diff & (owner == n)
                if not mine.any():
                    continue
                sl = (slice(p.y - cell.top, p.y - cell.top + p.h), slice(p.x - cell.left, p.x - cell.left + p.w))
                px = cell.part_pixels(data, p).copy()
                sel = mine[sl]
                px[sel] = new[sl][sel]
                tiles = px.reshape(p.h // 8, 8, p.w // 8, 8).transpose(0, 2, 1, 3).reshape(-1, 8, 8)
                flat = tiles.reshape(-1, 2)
                at = cell.chars_at + p.start * 32
                data[at:at + p.w * p.h // 2] = (flat[:, 0] | flat[:, 1] << 4).astype(np.uint8).tobytes()
            canvas, owner = cell.render(data)
            diff = (new != canvas) & (owner >= 0)
            if not diff.any():
                break
    data = bytes(data)
    for i, (c, old) in enumerate(before):
        if i in edits:
            continue
        if not np.array_equal(c.render(data)[0], old):
            warnings.append(f"{stem}.{i}: cell not edited but its pixels changed (shares tiles with an edited cell)")
    for i in edits:
        got = cells[i].render(data)[0]
        if not np.array_equal(got, edits[i]):
            warnings.append(f"{stem}.{i}: result differs from the edited image (overlapping parts or later cell won)")
    return data, warnings


# --------------------------------------------------------------------------- 3DG (BMD0 + TEX0)

BPP = {1: 8, 2: 2, 3: 4, 4: 8, 6: 8}
COLORS = {1: 32, 2: 4, 3: 16, 4: 256, 6: 8}


class Tex:
    def __init__(self, d):
        from ndspy import _common
        self.t0 = d.index(b"TEX0")
        b = self.t0
        self.data_at = b + word(d, b + 0x14)
        tex_info = struct.unpack_from("<H", d, b + 0x0E)[0]
        self.pal_at = b + word(d, b + 0x38)
        self.textures = []
        block = bytes(d[b:])
        heads = _common.loadInfoBlock(block, tex_info, 8)
        pheads = _common.loadInfoBlock(block, word(block, 0x34), 4)
        for n, ((name, _, _, h), (_, _, _, ph)) in enumerate(zip(heads, pheads)):
            off, params, _ = struct.unpack("<HHI", h)
            w, ht, fmt = 8 << (params >> 4 & 7), 8 << (params >> 7 & 7), params >> 10 & 7
            pal_off = struct.unpack("<H", ph[:2])[0] * 8
            self.textures.append(dict(name=name, at=self.data_at + off * 8, w=w, h=ht, fmt=fmt,
                                      c0t=bool(params >> 13 & 1), pal_at=self.pal_at + pal_off))
        self.end = len(d)


def tex_unpack(t, d):
    n = t["w"] * t["h"] * BPP[t["fmt"]] // 8
    a = np.frombuffer(bytes(d[t["at"]:t["at"] + n]), np.uint8)
    if t["fmt"] == 2:
        a = np.stack([(a >> s) & 3 for s in (0, 2, 4, 6)], 1)
    elif t["fmt"] == 3:
        a = np.stack((a & 15, a >> 4), 1)
    return a.reshape(t["h"], t["w"])


def tex_pack(t, arr):
    a = arr.reshape(-1)
    if t["fmt"] == 2:
        a = a.reshape(-1, 4)
        a = a[:, 0] | a[:, 1] << 2 | a[:, 2] << 4 | a[:, 3] << 6
    elif t["fmt"] == 3:
        a = a.reshape(-1, 2)
        a = a[:, 0] | a[:, 1] << 4
    return a.astype(np.uint8).tobytes()


def tex_decode(d, cart, stem):
    tx = Tex(d)
    out = []
    for i, t in enumerate(tx.textures):
        if t["fmt"] not in BPP:
            continue
        arr = tex_unpack(t, d)
        want = COLORS[t["fmt"]]
        pal = palette_rgb(bytes(d[t["pal_at"]:t["pal_at"] + want * 2]), want)
        fmt = t["fmt"]
        if fmt == 1:
            rgb = [pal[v & 31] for v in range(256)]
            alpha = [round((v >> 5) * 255 / 7) for v in range(256)]
        elif fmt == 6:
            rgb = [pal[v & 7] for v in range(256)]
            alpha = [round((v >> 3) * 255 / 31) for v in range(256)]
        else:
            rgb = pal
            alpha = [0 if (t["c0t"] and v == 0) else 255 for v in range(256)]
        meta = dict(kind="3dg", width=t["w"], height=t["h"], format=fmt, color0_transparent=t["c0t"],
                    texture_name=t["name"], palette_colors=want)
        out.append(Img(i, arr, rgb, alpha, meta))
    return out


def tex_encode(d, edits, cart, stem):
    tx = Tex(d)
    data = bytearray(d)
    before = {i: tex_unpack(t, d) for i, t in enumerate(tx.textures) if t["fmt"] in BPP}
    for idx, new in edits.items():
        t = tx.textures[idx]
        if t["fmt"] not in BPP:
            raise GfxError(f"{stem}.{idx}: texture format {t['fmt']} not supported")
        if new.shape != (t["h"], t["w"]):
            raise GfxError(f"{stem}.{idx}: size {new.shape[::-1]} != original {(t['w'], t['h'])}")
        if t["fmt"] in (2, 3) and (new >= COLORS[t["fmt"]]).any():
            raise GfxError(f"{stem}.{idx}: index above {COLORS[t['fmt']] - 1} for a format {t['fmt']} texture")
        packed = tex_pack(t, new)
        data[t["at"]:t["at"] + len(packed)] = packed
    data = bytes(data)
    warnings = []
    for i, old in before.items():
        if i not in edits and not np.array_equal(tex_unpack(tx.textures[i], data), old):
            warnings.append(f"{stem}.{i}: texture not edited but its texels changed (shares data with an edited texture)")
    return data, warnings


# --------------------------------------------------------------------------- dispatch

def decode(ext, d, cart, stem):
    if ext == "KPC":
        return kpc_decode(d, cart, stem)
    if ext in ("YCE", "NCE"):
        return sprite_decode(ext, d, cart, stem)
    return tex_decode(d, cart, stem)


def encode(ext, d, edits, cart, stem):
    if ext == "KPC":
        return kpc_encode(d, edits, cart, stem)
    if ext in ("YCE", "NCE"):
        return sprite_encode(ext, d, edits, cart, stem)
    return tex_encode(d, edits, cart, stem)


def image_name(arch, ext, stem, index):
    return f"{arch}.{ext}.{stem}" + ("" if index is None else f".{index}") + ".png"


def extract(cart, specs, out):
    out = Path(out)
    written, skipped = [], []
    for spec in specs:
        for arch, ext, stem in cart.match(spec):
            d = cart.get(arch + ".NFP", f"{stem}.{ext}")
            imgs = decode(ext, d, cart, stem)
            if ext == "3DG":
                have = {i.index for i in imgs}
                for i, t in enumerate(Tex(d).textures):
                    if i not in have:
                        skipped.append(f"{arch}.{ext}:{stem}#{i} format {t['fmt']} {t['w']}x{t['h']}")
            for im in imgs:
                name = image_name(arch, ext, stem, im.index)
                save_png(im.image(), out / name)
                side = dict(id=f"{arch}.{ext}:{stem}" + ("" if im.index is None else f"#{im.index}"),
                            archive=arch + ".NFP", member=f"{stem}.{ext}", index=im.index, **im.meta)
                (out / name).with_suffix(".json").write_text(json.dumps(side), encoding="utf-8")
                written.append(name)
    return written, skipped


def parse_name(path):
    m = NAME.match(Path(path).name)
    if not m:
        raise GfxError(f"{path}: not named ARCHIVE.EXT.STEM[.INDEX].png")
    return m["arch"], m["ext"], m["stem"], None if m["idx"] is None else int(m["idx"])


class Applied(dict):
    warnings = ()


def apply(cart, edited_pngs):
    """Re-encode edited indexed PNGs into the original formats.

    cart: a Cart, an ndspy rom, a path or the bytes of the cart image.
    edited_pngs: paths (named ARCHIVE.EXT.STEM[.INDEX].png) or {name: PIL image}.
    Returns {archive.NFP: {member: unpacked bytes}}; only members that changed are included.
    .warnings lists side effects (shared tiles/texels) and results that differ from the edit."""
    cart = Cart(cart)
    items = edited_pngs.items() if isinstance(edited_pngs, dict) else ((p, p) for p in edited_pngs)
    grouped = {}
    for name, src in items:
        arch, ext, stem, idx = parse_name(name)
        grouped.setdefault((arch, ext, stem), {})[idx] = load_indexed(src)
    result, warnings = Applied(), []
    for (arch, ext, stem), edits in sorted(grouped.items()):
        d = cart.get(arch + ".NFP", f"{stem}.{ext}")
        new, warn = encode(ext, d, edits, cart, stem)
        warnings += warn
        if new != d:
            result.setdefault(arch + ".NFP", {})[f"{stem}.{ext}"] = new
    result.warnings = warnings
    return result


# --------------------------------------------------------------------------- typesetting

# Font classes: one font, size range and fill per label class. Files live in fonts/ (see docs/fonts.md).
FONT_CLASSES = {
    "button": dict(file="MPLUSRounded1c-Bold-Latin.ttf"),        # menu commands, buttons, plates
    "header": dict(file="MPLUSRounded1c-Bold-Latin.ttf"),        # screen titles, headings
    "caption": dict(file="LiberationSans-Bold.ttf"),        # small notes and captions (about 8-11 px)
}
SS = 4                                                       # supersampling of the glyph render


def load_font(cls, size):
    spec = FONT_CLASSES.get(cls)
    path = FONTS / (spec["file"] if spec else cls)
    if not path.exists():
        raise GfxError(f"font class {cls!r}: {path} missing")
    return ImageFont.truetype(str(path), size)


def text_cov(text, cls, size, xscale=1.0, track=0, hint=False):
    """Soft coverage (float 0-1, cropped to the ink) of the text at final pixel size.

    Also returns the baseline row (relative to the crop) and the capital height, for baseline alignment.
    Glyphs are rendered SS times larger, then box-filtered; callers threshold, so no antialiasing remains.
    hint: render at the final size with the font's own 1-bit hinting instead (small captions keep their strokes)."""
    ss = 1 if hint else SS
    font = load_font(cls, size * ss)
    lines = text.split("\\n")
    asc, desc = font.getmetrics()
    lh = asc + desc
    width = int(max(font.getlength(s) + track * ss * len(s) for s in lines)) + 4 * ss
    im = Image.new("L", (width, lh * len(lines) + 2 * ss), 0)
    dr = ImageDraw.Draw(im)
    if hint:
        dr.fontmode = "1"
    for n, s in enumerate(lines):
        x, y = 2 * ss, ss + n * lh + asc
        if track:
            for ch in s:
                dr.text((x, y), ch, font=font, fill=255, anchor="ls")
                x += font.getlength(ch) + track * ss
        else:
            dr.text((x, y), s, font=font, fill=255, anchor="ls")
    a = np.array(im)
    ys, xs = np.nonzero(a > 8)
    if not len(ys):
        raise GfxError(f"empty text {text!r}")
    top, bot = ys.min() // ss * ss, (ys.max() // ss + 1) * ss
    left, right = xs.min() // ss * ss, (xs.max() // ss + 1) * ss
    a = a[top:bot, left:right]
    nw = max(1, round((right - left) / ss * xscale))
    small = Image.fromarray(a).resize((nw, (bot - top) // ss), Image.BOX)
    base = (ss + (len(lines) - 1) * lh + asc - top) / ss
    cap = -font.getbbox("H", anchor="ls")[1] / ss
    return np.asarray(small, float) / 255.0, base, cap


def fit_text(text, cls, bw, bh, size, xscale, track, thr):
    """(coverage, baseline, cap height) at the given size, or at the largest size whose ink fits bw x bh."""
    if size:
        return text_cov(text, cls, size, xscale, track)
    best = None
    for sz in range(5, 90):
        got = text_cov(text, cls, sz, xscale, track)
        ys, xs = np.nonzero(got[0] >= thr)
        if len(ys) and xs.max() - xs.min() + 1 <= bw and ys.max() - ys.min() + 1 <= bh:
            best = got
        elif best is not None:
            break
    if best is None:
        raise GfxError(f"{text!r} does not fit {bw}x{bh}")
    return best


def parse_rects(s):
    rects = []
    for part in s.split(";"):
        part = part.strip()
        if part:
            x, y, w, h = (int(v) for v in part.split(","))
            rects.append((x, y, w, h))
    return rects


def from_other(img, other, sl, banks):
    """Pixels of another image at the same place, re-expressed as the nearest legal colour of img."""
    src = np.array(other.rgb)[other.arr[sl]].astype(int)                       # (h, w, 3)
    pal = np.array(img.rgb).astype(int)
    if banks is not None:
        cand = (banks[sl].astype(int))[:, :, None] + np.arange(16)             # (h, w, 16) palette indices
    else:
        cand = np.broadcast_to(np.arange(256), src.shape[:2] + (256,))
    dist = ((pal[cand] - src[:, :, None, :]) ** 2).sum(3)
    return np.take_along_axis(cand, dist.argmin(2)[:, :, None], 2)[:, :, 0].astype(np.uint8)


def clear_rect(arr, rect, paper, banks, img=None, loader=None):
    x, y, w, h = rect
    H, W = arr.shape
    if x < 0 or y < 0 or x + w > W or y + h > H:
        raise GfxError(f"rect {rect} outside the {W}x{H} image")
    sl = (slice(y, y + h), slice(x, x + w))
    if re.fullmatch(r"\d+", paper):
        arr[sl] = banked(int(paper), banks, sl)
        return
    kind, _, n = paper.partition(":")
    if kind == "rgb" and re.fullmatch(r"\d+,\d+,\d+", n):     # nearest colour, in each pixel's own bank
        pal = np.array(img.rgb).astype(int)
        dist = ((pal - [int(v) for v in n.split(",")]) ** 2).sum(1)
        if banks is None:
            arr[sl] = dist.argmin()
        else:
            cand = banks[sl].astype(int)[:, :, None] + np.arange(16)
            arr[sl] = np.take_along_axis(cand, dist[cand].argmin(2)[:, :, None], 2)[:, :, 0]
        return
    if kind == "src" and loader is not None and img.meta["kind"] == "kpc":
        other = loader(n)
        if other.arr.shape != arr.shape:
            raise GfxError(f"paper {paper!r}: image sizes differ")
        arr[sl] = from_other(img, other, sl, banks)
        return
    if kind == "left" and x >= 1:
        block = arr[y:y + h, x - 1:x]
    elif kind == "right" and x + w < arr.shape[1]:
        block = arr[y:y + h, x + w:x + w + 1]
    elif kind == "up" and y >= 1:
        block = arr[y - 1:y, x:x + w]
    elif kind == "down" and y + h < arr.shape[0]:
        block = arr[y + h:y + h + 1, x:x + w]
    elif kind == "row" and n.isdigit():
        block = arr[int(n):int(n) + 1, x:x + w]
    elif kind == "col" and n.isdigit():
        block = arr[y:y + h, int(n):int(n) + 1]
    else:
        raise GfxError(f"paper {paper!r}: want an index, left, right, up, down, row:Y or col:X (inside the image)")
    block = np.broadcast_to(block, (h, w)).copy()
    arr[sl] = (block & 15) | banks[sl] if banks is not None else block


def transparent_value(img):
    """The commonest fully transparent value of an image with transparency (3DG textures, sprite cells)."""
    tr = img.alpha
    if tr is None:
        raise GfxError("paper 'transparent' needs an image with transparency")
    vals = img.arr[np.array([tr[v] == 0 for v in range(256)])[img.arr]]
    return int(np.bincount(vals).argmax()) if len(vals) else 0


def colour(spec, img):
    """A TSV colour: a palette index, or #rrggbb = the nearest legal palette entry of this image."""
    spec = spec.strip()
    if not spec.startswith("#"):
        return int(spec)
    meta = img.meta
    if meta["kind"] == "kpc" and meta["bpp"] == 4:
        raise GfxError("4bpp KPC colours are nibbles (0-15) in each tile's own bank; give a number")
    if meta["kind"] == "3dg" and meta["format"] == 1:
        base, count = 224, 32
    elif meta["kind"] == "3dg" and meta["format"] == 6:
        base, count = 248, 8
    elif meta["kind"] == "3dg":
        base, count = 0, meta["palette_colors"]
    elif meta["kind"] == "kpc":
        base, count = 0, 256
    else:
        base, count = 0, 16
    want = np.array([int(spec[i:i + 2], 16) for i in (1, 3, 5)])
    skip0 = meta["kind"] in ("yce", "nce") or meta.get("color0_transparent")
    cands = range(1 if skip0 else 0, count)
    return min(cands, key=lambda i: int(((np.array(img.rgb[base + i]) - want) ** 2).sum()))


def banked(value, banks, sl):
    """A TSV colour for a 4bpp KPC is a nibble in each tile's own bank; elsewhere it is the index."""
    if banks is None:
        return value
    return (value & 15) | banks[sl]


def render_row(img, row, loader=None):
    arr = img.arr.copy()
    meta = img.meta
    banks = None
    if meta["kind"] == "kpc" and meta["bpp"] == 4:
        banks = (np.array(meta["tile_banks"], np.uint8) * 16).repeat(8, 0).repeat(8, 1)
    rects = parse_rects(row["clear"])
    if not rects:
        raise GfxError("row has no clear rect")
    papers = [p.strip() for p in row["paper"].split(";")]
    if len(papers) == 1:
        papers *= len(rects)
    if len(papers) != len(rects):
        raise GfxError("paper needs one value, or one per clear rect separated by ;")
    for r, paper in zip(rects, papers):
        if paper == "transparent":
            paper = str(transparent_value(img))
        clear_rect(arr, r, paper, banks, img, loader)
    alpha_fmt = meta["kind"] == "3dg" and meta["format"] in (1, 6)
    box = parse_rects(row.get("box", "")) or rects[:1]
    bx, by, bw, bh = box[0]
    text = row["text"]
    if text.strip() in ("", "-"):
        return arr
    cls = row.get("font") or "button"
    size = int(row["size"]) if row.get("size") else None
    xs = float(row["xscale"]) if row.get("xscale") else 1.0
    thr = float(row["thr"]) if row.get("thr") else 0.5
    track = int(row.get("track") or 0)
    ink = colour(row["ink"], img)
    outline = row.get("outline", "").strip()
    shadow = row.get("shadow", "").strip()
    outline_c = colour(outline, img) if outline else None
    shadow_c = colour(shadow, img) if shadow else None
    blur = float(row.get("blur") or 0)           # alpha formats only: a soft silhouette (drop shadow textures)
    if blur and not alpha_fmt:
        raise GfxError("blur needs an alpha texture (3DG format 1 or 6)")
    ow = int(row.get("owidth") or 1) if (outline or blur) else 0
    sh = 1 if shadow else 0
    soft = alpha_fmt and not blur and (row.get("soft") or "1") != "0"
    gl = 1 if soft else 0
    inset = ow + gl + (int(np.ceil(2 * blur)) if blur else 0)
    iw, ih = bw - 2 * inset - sh, bh - 2 * inset - sh
    got = None
    if cls == "caption" and size:  # hinted and unsqueezed whenever that fits: thresholded small strokes drop out
        hinted = text_cov(text, cls, size, 1.0, track, hint=True)
        ys, xs_ = np.nonzero(hinted[0] >= thr)
        if len(ys) and xs_.max() - xs_.min() + 1 <= iw and ys.max() - ys.min() + 1 <= ih:
            got = hinted
    cov, base, cap = got or fit_text(text, cls, iw, ih, size, xs, track, thr)
    ys, xs_ = np.nonzero(cov >= thr)
    if not len(ys):
        raise GfxError(f"{text!r}: nothing left at threshold {thr}")
    base -= ys.min()
    solid = cov[ys.min():ys.max() + 1, xs_.min():xs_.max() + 1] >= thr
    mh, mw = solid.shape
    if mw > iw or mh > ih:
        raise GfxError(f"{text!r}: ink {mw}x{mh} does not fit {iw}x{ih} (box {bw}x{bh} minus outline)")
    align = (row.get("align") or "c").strip().lower()
    h_al, v_al = align[0], (align[1] if len(align) > 1 else "m")
    ox = bx + inset + {"l": 0, "c": (iw - mw) // 2, "r": iw - mw}[h_al]
    if v_al == "m":
        oy = by + inset + (ih - round(cap)) // 2 + round(cap) - round(base)
        oy = min(max(oy, by + inset), by + inset + ih - mh)
    else:
        oy = by + inset + {"t": 0, "b": ih - mh}[v_al]
    ox += int(row.get("dx") or 0)
    oy += int(row.get("dy") or 0)
    H, W = arr.shape
    pad = 6
    big = np.zeros((H + 2 * pad, W + 2 * pad), bool)
    ink_m = np.zeros_like(big)
    ink_m[oy + pad:oy + pad + mh, ox + pad:ox + pad + mw] = solid

    def grow(m):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        g[1:, 1:] |= m[:-1, :-1]
        g[:-1, :-1] |= m[1:, 1:]
        g[1:, :-1] |= m[:-1, 1:]
        g[:-1, 1:] |= m[1:, :-1]
        return g
    body = ink_m.copy()
    for _ in range(ow):
        body = grow(body)
    if blur:
        cov_b = np.array(Image.fromarray(body.astype(np.uint8) * 255).filter(ImageFilter.GaussianBlur(blur)))
        amax, shift = (7, 5) if meta["format"] == 1 else (31, 3)
        top_alpha = float(row.get("alpha") or 1)      # fraction of the full alpha the silhouette reaches
        lv = np.rint(cov_b / 255.0 * amax * top_alpha).astype(int)[pad:pad + arr.shape[0], pad:pad + arr.shape[1]]
        union = np.zeros(arr.shape, bool)
        for x, y, w, h in rects:
            union[y:y + h, x:x + w] = True
        paint = lv >= 1
        if cov_b.astype(bool)[:pad].any() or (paint & ~union).any():
            raise GfxError(f"{text!r}: shadow spills outside the clear rects")
        arr[paint] = (lv[paint] << shift) | ink
        return arr
    out_m = body & ~ink_m
    sh_m = np.zeros_like(big)
    if sh:
        sh_m[1:, 1:] = body[:-1, :-1]
        sh_m &= ~body
    soft_m = np.zeros_like(big)
    if soft:
        soft_m = grow(body | sh_m) & ~(body | sh_m)

    def crop(m):
        return m[pad:pad + H, pad:pad + W]
    union = np.zeros((H, W), bool)
    for x, y, w, h in rects:
        union[y:y + h, x:x + w] = True
    layers = [crop(m) for m in (soft_m, sh_m, out_m, ink_m)]
    for full, m in zip((soft_m, sh_m, out_m, ink_m), layers):
        if full.sum() != m.sum():
            raise GfxError(f"{text!r}: lettering leaves the image")
        if (m & ~union).any():
            raise GfxError(f"{text!r}: lettering spills outside the clear rects ({int((m & ~union).sum())} px)")
    top = outline_c if outline else ink

    def put(mask, colour, alpha=1.0):
        if alpha_fmt:
            if meta["format"] == 1:
                val = (max(1, round(alpha * 7)) << 5) | colour
            else:
                val = (max(1, round(alpha * 31)) << 3) | colour
        elif banks is not None:
            val = (colour & 15) | banks[mask]
        else:
            val = colour
        arr[mask] = val
    if soft:
        put(layers[0], top, 3 / 7)
    if shadow:
        put(layers[1], shadow_c)
    if outline:
        put(layers[2], outline_c)
    put(layers[3], ink)
    return arr


def read_tsv(path):
    rows = []
    lines = [l.rstrip("\r\n") for l in Path(path).read_text(encoding="utf-8").splitlines()]
    lines = [l for l in lines if l.strip() and not l.startswith("#")]
    head = lines[0].split("\t")
    for n, l in enumerate(lines[1:], 2):
        cells = l.split("\t")
        cells += [""] * (len(head) - len(cells))
        rows.append(dict(zip(head, cells)))
    return rows


def render(cart, tsv, out):
    out = Path(out)
    rows = read_tsv(tsv)
    images, done = {}, []

    def loader(spec):
        """'NFP2D.KPC:MSEL_BG001[:index]' -> the untouched original image."""
        group, stem, *rest = spec.split(":")
        arch, _, ext = group.rpartition(".")
        idx = int(rest[0]) if rest else None
        d = cart.get(arch + ".NFP", f"{stem}.{ext}")
        return next(i for i in decode(ext, d, cart, stem) if i.index == idx)
    for row in rows:
        arch_ext, stem = row["group"], row["stem"]
        idx = int(row["index"]) if row.get("index", "").strip() != "" else None
        arch, _, ext = arch_ext.rpartition(".")
        key = (arch, ext, stem, idx)
        if key not in images:
            d = cart.get(arch + ".NFP", f"{stem}.{ext}")
            found = [i for i in decode(ext, d, cart, stem) if i.index == idx]
            if not found:
                raise GfxError(f"{arch_ext}:{stem} index {idx}: no such image")
            images[key] = found[0]
        im = images[key]
        try:
            im.arr = render_row(im, row, loader)
        except GfxError as e:
            raise GfxError(f"{arch_ext}:{stem}#{idx}: {e}") from None
    for (arch, ext, stem, idx), im in images.items():
        name = image_name(arch, ext, stem, idx)
        save_png(im.image(), out / name)
        done.append(name)
    return done


def verify(cart, tsv, out, src="work/gfx/src"):
    """Run the skill's rectcover.py on every image of a TSV: originals under src, English under out.
    Exit status 1 if a clear rect misses part of the Japanese or pixels changed outside the rects."""
    import subprocess
    skill = subprocess.run([sys.executable, str(ROOT / "tools/skill.py")], capture_output=True, text=True,
                           check=True).stdout.strip()
    per = {}
    for row in read_tsv(tsv):
        idx = int(row["index"]) if row.get("index", "").strip() != "" else None
        key = (row["group"], row["stem"], idx)
        per.setdefault(key, []).extend(row["clear"].split(";"))
    bad = 0
    for (group, stem, idx), rects in per.items():
        arch, _, ext = group.rpartition(".")
        extract(cart, [f"{group}:{stem}"], src)
        name = image_name(arch, ext, stem, idx)
        cmd = [sys.executable, "-X", "utf8", str(Path(skill) / "scripts/rectcover.py"), str(Path(src) / name),
               *[r.strip() for r in rects if r.strip()], "--new", str(Path(out) / name)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        print(f"{name}: rectcover exit {res.returncode}")
        for line in res.stdout.splitlines():
            if "ok" not in line.split(":")[-1][:4]:
                print("   ", line)
        bad += res.returncode != 0
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "rom/hayate.nds"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract", help="write images as indexed PNG + JSON sidecar")
    e.add_argument("specs", nargs="+", metavar="STEMSPEC")
    e.add_argument("--out", default="work/gfx/src")
    r = sub.add_parser("render", help="typeset a translation TSV into English indexed PNGs")
    r.add_argument("tsv")
    r.add_argument("--out", required=True)
    v = sub.add_parser("verify", help="rectcover.py every image of a TSV against its rendered PNG")
    v.add_argument("tsv")
    v.add_argument("--out", required=True)
    c = sub.add_parser("check", help="import PNGs against the ROM and print warnings and member sizes")
    c.add_argument("pngs", nargs="+")
    a = ap.parse_args()
    cart = Cart(a.rom)
    try:
        if a.cmd == "extract":
            written, skipped = extract(cart, a.specs, a.out)
            print(f"{len(written)} images -> {a.out}")
            for s in skipped:
                print("skipped (unsupported format):", s)
        elif a.cmd == "render":
            done = render(cart, a.tsv, a.out)
            print(f"{len(done)} images -> {a.out}")
        elif a.cmd == "verify":
            sys.exit(1 if verify(cart, a.tsv, a.out) else 0)
        else:
            res = apply(cart, a.pngs)
            for arch, mem in res.items():
                for name, data in mem.items():
                    print(arch, name, len(data), "bytes")
            for w in res.warnings:
                print("warning:", w)
    except GfxError as ex:
        sys.exit(f"gfx: {ex}")


if __name__ == "__main__":
    main()
