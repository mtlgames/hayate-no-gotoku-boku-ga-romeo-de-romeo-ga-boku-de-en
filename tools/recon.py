"""Reproduce the phase 1 inventory from the verified original, without savestates."""
import argparse
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path
import re
import struct

from ndspy import lz10, rom

import check_rom
import nfp
import spc

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/re"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def arm_strings(arm):
    """Aligned absolute references in the game's data pools, including format strings."""
    for p, (addr,) in enumerate(struct.iter_unpack("<I", arm)):
        pos = addr - 0x02000000
        if pos % 4 or not 0x8A880 <= pos <= 0x94A28:
            continue
        raw = arm[pos:arm.index(0, pos)]
        if not raw.isascii() and re.fullmatch(rb"(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[\n -~])+", raw):
            raw.decode("cp932")
            yield 4*p, pos, bytes(raw)


def codes(strings):
    result = {b"\0": "{end}", b"\n": "{lf}", b" ": r"\s"}
    for raw in strings:
        i = 0
        while i < len(raw):
            unit = raw[i:i+(1 if raw[i] < 128 else 2)]
            result.setdefault(unit, unit.decode("cp932"))
            i += len(unit)
    return result


def table(strings):
    mapping = codes(strings)
    require(len(set(mapping.values())) == len(mapping), "ambiguous source codes")
    return "".join(f"{k.hex().upper()}={v}\n" for k, v in sorted(mapping.items()))


def check_graphics(art):
    """Match each documented group to actual files and check all source cells."""
    text = (DOCS / "graphics.md").read_text(encoding="utf8")
    found = set()
    for line in text.splitlines():
        if not line.startswith("| `"):
            continue
        group, stems, screen = [x.strip() for x in line.strip("|").split("|")]
        archive, ext = group.strip("`").split(".")
        require(len(screen) > 8, line)
        for pattern in stems.strip("`").split():
            matches = {key for key in art if key[0] == archive and key[2] == ext
                       and fnmatchcase(key[1], pattern)}
            require(matches, "missing graphic " + pattern)
            require(not matches & found, "duplicate graphic " + pattern)
            found.update(matches)
    counts = Counter()
    for key, cells in art.items():
        counts[key[2]] += cells
    require(counts == {"KPC": 361, "YCE": 1416, "NCE": 5, "BMP": 2, "3DG": 449}, counts)
    # Reviewed minimums include uncertain signs and variants. Later tours may add more.
    minimum = {"NFP3D.3DG": 62, "NFP2D.KPC": 58, "NFP2D.YCE": 49, "BG.KPC": 11,
               "FACE.3DG": 6, "EV.KPC": 5, "NFP2D.NCE": 2, "SUBCHR.KPC": 2, "CHR.KPC": 2}
    flagged = Counter(f"{k}.{e}" for k, _, e in found)
    require(not (Counter(minimum) - flagged), "incomplete survey: " + str(flagged))
    print(f"Graphics: {len(art)} files, {sum(counts.values())} cells, {len(found)} flagged files")
    return found


def scan(dump):
    check_rom.check()
    data = (ROOT / "rom/hayate.nds").read_bytes()
    require(data[:6] == b"HAYATE" and data[12:16] == b"YH5J", "header")
    used = spc.u32(data, 128)
    require(used == 0x20C9650 and data[used:] == b"\xff" * 0x1F369B0, "padding")
    cart = rom.NintendoDSRom(data)
    arm = bytes(cart.arm9)
    refs = list(arm_strings(arm))
    strings = [raw for _, _, raw in refs]
    print(f"ARM9: {len(refs)} references to {len(set(i for _, i, _ in refs))} locations")
    require(len(refs) == 811 and len(set(i for _, i, _ in refs)) == 811, "ARM9 pool")
    stats = Counter()
    art = {}
    for i, archive in enumerate(cart.files):
        folder = cart.filenames.filenameOf(i)
        if dump:
            out = ROOT / "work/unpack" / folder
            out.mkdir(exist_ok=True, parents=True)
        for member in nfp.members(archive):
            d = member.unpack()
            if dump:
                (out / member.name).write_bytes(d)
            name, ext = member.name.rsplit(".", 1)
            stats[ext] += 1
            if ext == "SPC":
                script = spc.parse(d)
                values = script.strings.values()
                strings.extend(values)
                stats["literal"] += len(values)
                stats["jp"] += sum(not s.isascii() for s in values)
                stats["calls"] += len(script.calls)
                stats["branches"] += len(script.branches)
                if name == "DEMO":
                    require(script.strings[0xDA].decode("cp932") == "このゲームは、いわずと知れた"
                            and script.calls[0x126] == "MesHit", "opening box")
                    require(lz10.decompress(lz10.compress(d)) == d, "LZ10 roundtrip")
                    require(member.crypt(member.crypt(member.raw)) == member.raw, "NFP transform")
            elif ext == "KPC":
                from survey import background
                bg = background(d)
                require(bg.width and bg.height, name)
                art[folder[:-4], name, ext] = 1
            elif ext in ("3DG", "BMP", "YCE", "NCE"):
                if ext == "3DG":
                    from ndspy import texture
                    count = len(texture._readTEX0(d[d.index(b"TEX0"):])["textures"])
                elif ext == "BMP":
                    count = 1
                else:
                    count = spc.u32(d, 28 if ext == "YCE" else 24)
                art[folder[:-4], name, ext] = count
            elif ext == "NFT" and name == "M2_12FNT":
                require(d[44:48] == b"PLGC" and d[52:56] == b"\x0b\x0b\x10\0", "font")
    total = sum(v for k, v in stats.items() if k.isupper())
    require(len(cart.files) == 11 and total == 1716, "archive inventory")
    print(f"{len(cart.files)} archives, {total} members")
    for key, expected in (("SPC", 104), ("literal", 51374), ("jp", 32106),
                          ("calls", 59093), ("branches", 2516)):
        require(stats[key] == expected, (key, stats[key]))
        print(key, stats[key])
    return strings, art


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", action="store_true", help="write work/unpack for survey.py")
    parser.add_argument("--check", action="store_true", help="also check notes and table")
    args = parser.parse_args()
    strings, art = scan(args.dump)
    if args.check:
        require((ROOT / "tbl/jp.tbl").read_text(encoding="utf8") == table(strings), "jp.tbl drift")
        for path, markers in [("rom.md", ("20C9650", "0205B37C", "0x50")),
                              ("text.md", ("CP932", "0x16", "0x10", "020310C4", "ISUM0061"))]:
            notes = (DOCS / path).read_text(encoding="utf8")
            require(all(s in notes for s in markers), path)
        check_graphics(art)
        print("recon ok")


if __name__ == "__main__":
    main()
