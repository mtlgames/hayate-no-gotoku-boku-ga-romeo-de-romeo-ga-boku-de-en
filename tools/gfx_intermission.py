"""Post-pass for 4bpp KPC renders whose lettering spans tiles of several palette banks.

gfx.py writes one nibble per colour, added to each tile's own bank. When the art's banks order their colours
differently (e.g. bank 3 has paper at nibble 8, bank 7 at nibble 7) the same nibble is the wrong colour in the
other banks. This pass takes the render made with the design bank's nibbles and, for every pixel inside the
clear rects that lies in a tile of another bank, picks the nibble of that bank whose RGB is nearest to the
design colour.

    python tools/gfx_intermission.py fix SRC.png OUT.png DESIGN_BANK X,Y,W,H[;X,Y,W,H]
        (SRC = the extract in work/gfx/src, OUT = the render in gfx/out/<group>, rects = the TSV clear rects)

Shared by the intermission, costume and gallery_ui groups. Needs no change to gfx.py.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def fix(src, out, design, rects):
    src, out = Path(src), Path(out)
    meta = json.loads(src.with_suffix(".json").read_text(encoding="utf-8"))
    banks = np.array(meta["tile_banks"], np.uint8)
    o = Image.open(out)
    pal = np.array(o.getpalette(), np.int32).reshape(-1, 3)
    oa = np.array(o, np.uint8)
    tb = banks.repeat(8, 0).repeat(8, 1)
    inside = np.zeros(oa.shape, bool)
    for x, y, w, h in rects:
        inside[y:y + h, x:x + w] = True
    changed = inside & (tb != design)
    n = 0
    for y, x in np.argwhere(changed):
        b = int(tb[y, x])
        want = pal[design * 16 + (int(oa[y, x]) & 15)]
        best = min(range(16), key=lambda i: int(((pal[b * 16 + i] - want) ** 2).sum()))
        oa[y, x] = b * 16 + best
        n += 1
    res = Image.fromarray(oa, "P")
    res.putpalette(o.getpalette())
    res.save(out)
    return n


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "fix":
        sys.exit(__doc__)
    rs = [tuple(int(v) for v in r.split(",")) for r in sys.argv[5].split(";")]
    print(fix(sys.argv[2], sys.argv[3], int(sys.argv[4]), rs), "pixels remapped")
