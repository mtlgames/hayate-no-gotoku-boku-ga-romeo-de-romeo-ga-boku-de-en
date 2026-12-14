"""Graphics coverage: every surveyed image has an English output or a recorded disposition.

The survey groups (gfx/groups.tsv, column 2: stem specs such as NFP2D.YCE:SV_CE00[25]) expand to images: one per
KPC screen, one per YCE/NCE cell, one per 3DG texture (including textures the codec cannot decode). Each image must
either have gfx/out/<group>/<image>.png (TSV render or a tools/gfx_<group>.py helper) or a row in gfx/coverage.tsv:

    image <tab> disposition <tab> note
    NFP2D.YCE.SV_CE002.10   notext   digit 3

with disposition `notext` (no Japanese: icons, digits, frames, already English) or `kept` (Japanese left on purpose,
under a ruling in docs/decisions.md that the note names). A listed image must not also have an output, every output
must be a surveyed image of its group, and every row must name a surveyed image.

    python -X utf8 tools/gfx_coverage.py            # report; exit 1 on any problem
    python -X utf8 tools/gfx_coverage.py --todo     # print the images that have neither, as TSV rows to fill in
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

DISPOSITIONS = ("notext", "kept")


def read_groups(path=ROOT / "gfx/groups.tsv"):
    """{group: [stem specs]} from gfx/groups.tsv (header and # lines skipped)."""
    groups = {}
    for line in Path(path).read_text(encoding="utf8").splitlines()[1:]:
        if line.strip() and not line.startswith("#"):
            cols = line.split("\t")
            groups[cols[0]] = cols[1].split()
    return groups


def surveyed(cart, groups):
    """{group: set of image names without .png} for every image the group's specs cover."""
    out = {}
    for g, specs in groups.items():
        names = set()
        for spec in specs:
            for arch, ext, stem in cart.match(spec):
                d = cart.get(arch + ".NFP", f"{stem}.{ext}")
                if ext == "3DG":
                    names |= {gfx.image_name(arch, ext, stem, i)[:-4] for i in range(len(gfx.Tex(d).textures))}
                else:
                    names |= {gfx.image_name(arch, ext, stem, im.index)[:-4] for im in gfx.decode(ext, d, cart, stem)}
        out[g] = names
    return out


def outputs(groups, root=ROOT / "gfx/out"):
    return {g: {p.stem for p in (Path(root) / g).glob("*.png")} for g in groups}


def read_manifest(path=ROOT / "gfx/coverage.tsv"):
    """{image: (disposition, note)}; raises ValueError on a malformed or repeated row."""
    rows = {}
    if not Path(path).exists():
        return rows
    for n, line in enumerate(Path(path).read_text(encoding="utf8").splitlines(), 1):
        if not line.strip() or line.startswith("#") or line.startswith("image\t"):
            continue
        cols = line.split("\t")
        if len(cols) != 3 or cols[1] not in DISPOSITIONS or not cols[2].strip():
            raise ValueError(f"coverage.tsv line {n}: want image<TAB>notext|kept<TAB>note, got {line!r}")
        if cols[0] in rows:
            raise ValueError(f"coverage.tsv line {n}: {cols[0]} listed twice")
        rows[cols[0]] = (cols[1], cols[2])
    return rows


def problems(expected, outs, manifest):
    """expected/outs: {group: set of image names}; manifest: {image: (disposition, note)}. Returns [str]."""
    bad = []
    every = set().union(*expected.values()) if expected else set()
    for g in sorted(expected):
        for name in sorted(expected[g]):
            have, listed = name in outs.get(g, set()), name in manifest
            if not have and not listed:
                bad.append(f"{g}: {name}: no output in gfx/out/{g}/ and no gfx/coverage.tsv row")
            if have and listed:
                bad.append(f"{g}: {name}: has an output but gfx/coverage.tsv says {manifest[name][0]}")
        for name in sorted(outs.get(g, set()) - expected[g]):
            bad.append(f"{g}: gfx/out/{g}/{name}.png is not a surveyed image of the group")
    for name in sorted(set(manifest) - every):
        bad.append(f"gfx/coverage.tsv: {name} is not a surveyed image")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--todo", action="store_true", help="print the uncovered images as coverage.tsv rows")
    args = ap.parse_args(argv)
    groups = read_groups()
    expected = surveyed(gfx.Cart(None), groups)
    outs, manifest = outputs(groups), read_manifest()
    if args.todo:
        for g in sorted(expected):
            for name in sorted(expected[g] - outs[g] - set(manifest)):
                print(f"{name}\t\t{g}")
        return 0
    bad = problems(expected, outs, manifest)
    for b in bad:
        print(b)
    n = sum(len(v) for v in expected.values())
    k = sum(1 for d, _ in manifest.values() if d == "kept")
    print(f"{n} surveyed images: {sum(len(v) for v in outs.values())} redrawn, {len(manifest) - k} without text, "
          f"{k} kept; {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
