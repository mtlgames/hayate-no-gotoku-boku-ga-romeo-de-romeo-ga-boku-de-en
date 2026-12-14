"""Render mapped KPCs, sprite cells and 3DG textures from recon.py --dump."""
import io
from pathlib import Path
import struct

import ndspy.color
from ndspy import _common
from ndspy import lz10, texture
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path("work/survey")
SHAPES = (((8, 8), (16, 16), (32, 32), (64, 64)),
          ((16, 8), (32, 8), (32, 16), (64, 32)),
          ((8, 16), (8, 32), (16, 32), (32, 64)))


def word(d, at):
    return struct.unpack_from("<I", d, at)[0]


def tiles(data, four=True):
    a = np.frombuffer(data, np.uint8)
    if four:
        a = np.stack((a & 15, a >> 4), axis=1)
    return a.reshape(-1, 8, 8)


def color(index, pal):
    rgb = np.frombuffer(pal, "<u2")[:, None] >> np.array([0, 5, 10])
    rgb = ((rgb & 31) * 255 // 31).astype(np.uint8)
    return Image.fromarray(rgb[index])


def kpc_parts(d):
    for at, flag in [(16, 10), (92, 11), (128, 9)]:
        length, off = struct.unpack_from("<II", d, at)
        raw = d[off:off + length]
        yield lz10.decompress(raw) if d[flag] else raw


def background(d):
    w, h = struct.unpack_from("<HH", d, 12)
    screen, chars, pal = kpc_parts(d)
    four = d[29] == 0
    tile = tiles(chars, four)
    entries = np.frombuffer(screen, "<u2").reshape(h, w)
    pixels = tile[entries & 1023]
    for flag, axis in [(1024, 2), (2048, 1)]:
        mask = entries & flag != 0
        pixels[mask] = np.flip(pixels[mask], axis=axis)
    if four:
        pixels += ((entries >> 12) * 16).astype(np.uint8)[:, :, None, None]
    return color(pixels.transpose(0, 2, 1, 3).reshape(h * 8, w * 8), pal)


def sprite(d, off, count, chars, pal):
    parts = []
    for i in range(count):
        x, y, shape, size, start = struct.unpack_from("<hh8xBB2xI", d, off + 20 * i)
        w, h = SHAPES[shape][size]
        idx = tiles(chars[start * 32:start * 32 + w * h // 2])
        idx = idx.reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
        parts.append((x, y, w, h, idx))
    if not parts:
        return Image.new("RGB", (8, 8))
    left = min(p[0] for p in parts)
    top = min(p[1] for p in parts)
    canvas = Image.new("RGB", (max(x+w for x, y, w, h, a in parts) - left,
                               max(y+h for x, y, w, h, a in parts) - top), "#777777")
    for x, y, w, h, idx in reversed(parts):
        canvas.paste(color(idx, pal), (x-left, y-top), Image.fromarray(idx != 0))
    return canvas


def images(path, d):
    if path.suffix == ".KPC":
        yield background(d)
    elif path.suffix == ".BMP":
        yield Image.open(io.BytesIO(d)).convert("RGB")
    elif path.suffix == ".3DG":
        block = d[d.index(b"TEX0"):]
        tex = texture._readTEX0(block)
        # Several palettes can alias one offset. ndspy assigns those zero colours.
        headers = _common.loadInfoBlock(block, word(block, 0x34), 4)
        for (_, image), (_, pal), header in zip(tex["textures"], tex["palettes"], headers, strict=True):
            start = word(block, 0x38) + struct.unpack_from("<H", header[3])[0] * 8
            pal.colors = [v for v, in struct.iter_unpack("<H", block[start:])]
            yield image.renderAsImage(pal).convert("RGB")
    elif path.suffix == ".YCE":
        for i in range(word(d, 28)):
            at = 24 + word(d, 32 + i * 4)
            count, start, size, p = struct.unpack_from("<4I", d, at + 8)
            yield sprite(d, at + 28, count, d[at+start:at+start+size], d[at+p:at+p+32])
    elif path.suffix == ".NCE":
        p = d.index(b"CHAR")
        chars = d[p+16:p+word(d, p+4)]
        palette = {"BTR_VSNA": "BTR_VS", "BTR_GUSA": "BTR_DOKI"}.get(path.stem, path.stem)
        pal = (path.parent / (palette + ".NCL")).read_bytes()[32:64]
        at = 28
        for i in range(word(d, 24)):
            count = word(d, at)
            yield sprite(d, at + 4, count, chars, pal)
            at += 4 + count * 20


def sheets(group, paths, index):
    font = ImageFont.load_default(size=13)
    page = x = y = bottom = 0
    for path in paths:
        for i, im in enumerate(images(path, path.read_bytes())):
            label = path.stem + (f".{i}" if path.suffix in (".YCE", ".NCE", ".3DG") else "")
            width = max(im.width, int(font.getlength(label)) + 4)
            if x + width > 1550:
                x, y = 0, bottom
            if not page or y + im.height + 20 > 1550:
                if page:
                    sheet.crop((0, 0, 1550, bottom)).save(OUT / f"{group}-{page}.png")
                page += 1
                sheet = Image.new("RGB", (1550, 1550), "#202020")
                x = y = bottom = 0
            sheet.paste(im, (x, y + 18))
            ImageDraw.Draw(sheet).text((x, y), label, font=font, fill="white")
            index.write(f"{group}-{page}\t{path.parent.name}/{path.name}\t{i}\t{x}\t{y+18}\t{im.width}\t{im.height}\n")
            x += width + 2
            bottom = max(bottom, y + im.height + 20)
    if page:
        sheet.crop((0, 0, 1550, bottom)).save(OUT / f"{group}-{page}.png")


def main():
    ndspy.color.prepareLUTs()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "index.tsv").open("w", encoding="utf8") as index:
        index.write("sheet\tmember\tcell\tx\ty\tw\th\n")
        for folder in sorted(Path("work/unpack").glob("*.NFP")):
            for ext in ("KPC", "BMP", "YCE", "NCE", "3DG"):
                paths = sorted(folder.glob("*." + ext))
                if paths:
                    print(folder.stem, ext, len(paths), flush=True)
                    sheets(folder.stem + "-" + ext, paths, index)


if __name__ == "__main__":
    main()
