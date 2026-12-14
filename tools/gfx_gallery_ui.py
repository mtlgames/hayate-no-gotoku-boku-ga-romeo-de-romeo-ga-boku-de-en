"""Post-pass for gallery_ui: texture inpainting of GALV_BG001.

GALV_BG001 is a 256x256 tiling background (period lattice (128,0), (64,64), (0,128)) with "ギャラリー" under each of
its 8 icons, drawn over a noisy purple texture. The TSV renders the English with paper index 0 (a sentinel that does
not occur in the art); this pass replaces every sentinel pixel inside the clear rects with the texture found DX,DY
away in the ORIGINAL image (wrapping), so the lettering sits on real texture and all 8 copies stay identical.

    python tools/gfx_gallery_ui.py fill SRC.png OUT.png DX,DY X,Y,W,H[;X,Y,W,H...]
"""
import sys

import numpy as np
from PIL import Image


def fill(src, out, dx, dy, rects):
    a = np.array(Image.open(src), np.uint8)
    o = Image.open(out)
    oa = np.array(o, np.uint8)
    n = 0
    for x, y, w, h in rects:
        for j in range(y, y + h):
            for i in range(x, x + w):
                if oa[j, i] == 0:
                    oa[j, i] = a[(j + dy) % a.shape[0], (i + dx) % a.shape[1]]
                    n += 1
    res = Image.fromarray(oa, "P")
    res.putpalette(o.getpalette())
    res.save(out)
    return n


if __name__ == "__main__":
    if len(sys.argv) != 6 or sys.argv[1] != "fill":
        sys.exit(__doc__)
    dx, dy = (int(v) for v in sys.argv[4].split(","))
    rs = [tuple(int(v) for v in r.split(",")) for r in sys.argv[5].split(";")]
    print(fill(sys.argv[2], sys.argv[3], dx, dy, rs), "pixels filled")
