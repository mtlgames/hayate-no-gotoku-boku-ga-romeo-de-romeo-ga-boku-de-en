"""Post-fix for gfx/out/tutorial: LOAD_B0x text tiles in banks 5 and 6 keep white at nibble 14 (nibble 15 is black there),
while banks 0-4 keep white at 15. gfx.py renders nibble 15 everywhere; this moves 15 -> 14 in those tiles.
Run after `gfx.py render gfx/tutorial.tsv --out gfx/out/tutorial` (idempotent)."""
import glob
import json
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fix(png, sidecar):
    banks = json.load(open(sidecar))["tile_banks"]
    im = Image.open(png)
    pal = im.getpalette()
    px = im.load()
    n = 0
    white = {}
    for b in range(len(pal) // 48):
        reds = [pal[(b * 16 + k) * 3] for k in range(16)]
        white[b] = max(range(16), key=lambda k: (reds[k], k))
    for y in range(im.height):
        for x in range(im.width):
            v = px[x, y]
            b = banks[y // 8][x // 8]
            if v == b * 16 + 15 and white[b] != 15:
                px[x, y] = b * 16 + white[b]
                n += 1
    im.save(png)
    return n


def main():
    out = os.path.join(ROOT, "gfx", "out", "tutorial")
    src = os.path.join(ROOT, "work", "gfx", "src")
    for png in sorted(glob.glob(os.path.join(out, "*.png"))):
        side = os.path.join(src, os.path.basename(png)[:-4] + ".json")
        print(os.path.basename(png), fix(png, side), "pixels moved")


if __name__ == "__main__":
    sys.exit(main())
