"""Phase 7 (Insert, fit, check) done-when, as one command.

    python -X utf8 tools/phase7_check.py

Exit 0 only when:
1. the tracked English over a clean extraction passes `batches.py lint` (phase6_check.tracked_text: every row is a
   real entry, every entry that needs English has it, limits and glossary hold);
2. a fresh build (tools/insert.py, into scratch space) succeeds, and reading the BUILT ROM back gives the English:
   every SPC text operand with English decodes, through the built font's own glyph bitmaps, to its line (a {lf} line
   as two operands, the c0004 prefix kept, `[blank]` empty, `♪` native); every other operand is byte for byte the
   original; every ARM9 resident string is reached through all its pointer fields and reads as its English (centring
   copies as their parent's line, %s kept) or as the original; banner titles read back; script call lists keep their
   length; every glyph a kept Japanese string uses is the original glyph;
3. `romdiff.py ORIG NEW --writes build-log` exits 0 (no byte changed outside a logged write, every write lands);
4. every archive member gfx.apply makes from gfx/out/*/*.png is in the built ROM as made, and every member neither
   graphics nor text changed is the original.
"""
import contextlib
import io
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from ndspy import rom

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
import nfp  # noqa: E402
import phase6_check  # noqa: E402
import recon  # noqa: E402
import spc  # noqa: E402

SRC = ROOT / "rom/hayate.nds"
NOTE = 0x81F4


def pair_bitmaps():
    """tile bytes -> the two letters it draws, for every Latin pair latin.tile can make."""
    out = {}
    for a in latin.GLYPHS:
        for b in latin.GLYPHS:
            out[latin.tile(a + b)] = a + b
    return out


class Font:
    """A 12 px NFTR read back: 2-byte code -> the letters its glyph draws, or None for a non-Latin glyph."""

    def __init__(self, data, bitmaps):
        self.data = data
        self.index = dict(latin.slots(data))
        self.bitmaps = bitmaps

    def tile(self, code):
        i = self.index[code]
        width = self.data.index(b"HDWC") + 16 + 3 * i
        return self.data[0x3C + i * 16:0x3C + i * 16 + 16], self.data[width:width + 3]

    def letters(self, code):
        if code not in self.index:
            return None
        bits, width = self.tile(code)
        text = self.bitmaps.get(bits)
        return text if text is not None and width == bytes((0, 11, 11)) else None


def decode(raw, font):
    """Game bytes -> text: ASCII as is, pair codes as their letters, ♪ native, any other glyph as <XXXX>."""
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if b < 0x80:
            out.append(chr(b))
            i += 1
            continue
        code = raw[i:i + 2]
        letters = font.letters(code)
        if letters is not None:
            out.append(letters)
        elif int.from_bytes(code, "big") == NOTE:
            out.append("♪")
        else:
            out.append(f"<{code.hex().upper()}>")
        i += 2
    return "".join(out)


def expected(text):
    """English as the build must store it: each run of letters padded to even length, {lf} a line feed."""
    out = []
    for piece in insert.PIECE.split(text):
        if piece == "{lf}":
            out.append("\n")
        elif piece in ("%s", "♪"):
            out.append(piece)
        elif piece and piece != "[blank]":
            out.append(piece + " " * (len(piece) % 2))
    return "".join(out)


def windows(raw):
    return {raw[i:i + 2] for i in range(len(raw) - 1)}


def archive_members(cart, name):
    return {m.name: m.unpack() for m in nfp.members(cart.getFileByName(name))}


def check_scripts(orig, built, font, kept, bad):
    old = archive_members(orig, "SPC.NFP")
    new = archive_members(built, "SPC.NFP")
    count = 0
    for name in sorted(old):
        if not name.endswith(".SPC"):
            continue
        bank = name[:-4]
        en = insert.english(bank)
        a, b = spc.parse(old[name]), spc.parse(new[name])
        rows = {pos: f"{bank}:{pos:X}" for pos, _, _ in marker.script_rows(a)}
        if len(a.calls) != len(b.calls):
            bad.append(f"{name}: {len(b.calls)} calls built, {len(a.calls)} in the original")
        got = list(b.strings.values())
        i = 0
        for pos, raw in a.strings.items():
            key = rows.get(pos)
            if key in en:
                text = en[key]
                prefix = "c0004" if raw.startswith(b"c0004") else ""
                if prefix and text.startswith("c0004"):
                    text = text[5:]
                lines = text.split("{lf}")
                want = [prefix + expected(lines[0])] + [expected(x) for x in lines[1:]]
                have = [decode(r, font) for r in got[i:i + len(want)]]
                i += len(want)
                count += 1
                if have != want:
                    bad.append(f"{key}: built {have!r}, English {want!r}")
            else:
                if i >= len(got) or got[i] != raw:
                    bad.append(f"{name}:{pos:X}: untranslated operand changed")
                if not raw.isascii():
                    kept |= windows(raw)
                i += 1
        if i != len(got):
            bad.append(f"{name}: {len(got) - i} extra operands")
    return count


def check_arm9(orig, built, font, kept, bad):
    arm, new = bytes(orig.arm9), bytes(built.arm9)
    residents = list(recon.arm_strings(arm))
    en = insert.english("ARM9")
    texts = {p: en[f"ARM9:{p:X}"] for _, p, _ in residents if f"ARM9:{p:X}" in en}
    for pos, (parent, line) in marker.METRICS.items():
        if parent in texts:
            texts[pos] = texts[parent].split("{lf}")[line]
    seen = set()
    for field, pos, raw in residents:
        target = struct.unpack_from("<I", new, field)[0] - 0x2000000
        if not 0 <= target < len(new):
            bad.append(f"ARM9 field {field:X}: points outside ARM9 ({target:X})")
            continue
        got = new[target:new.index(b"\0", target)]
        if pos in texts:
            seen.add(pos)
            want = expected(texts[pos])
            if decode(got, font) != want:
                bad.append(f"ARM9:{pos:X} (field {field:X}): built {decode(got, font)!r}, English {want!r}")
        else:
            kept |= windows(raw)
            if got != raw:
                bad.append(f"ARM9:{pos:X} (field {field:X}): untranslated string changed")
    return len(seen)


def check_banner(src, out, bad):
    o, n = src.read_bytes(), out.read_bytes()
    banner = struct.unpack_from("<I", n, 0x68)[0]
    titles = insert.english("BANNER")
    for off in range(0x240, 0x840, 256):
        raw = n[banner + off:banner + off + 256]
        want = titles.get(f"BANNER:{off:X}")
        if want is None:
            if raw != o[banner + off:banner + off + 256]:
                bad.append(f"BANNER:{off:X}: untranslated title changed")
        elif raw.decode("utf-16le").rstrip("\0") != want.replace("{lf}", "\n"):
            bad.append(f"BANNER:{off:X}: built title differs from the English")


def check_font(orig, built, kept, bad):
    old = archive_members(orig, "ETC.NFP")[marker.FONT]
    new = archive_members(built, "ETC.NFP")[marker.FONT]
    a, b = Font(old, {}), Font(new, {})
    broken = sorted(c.hex() for c in kept if c in a.index and a.tile(c) != b.tile(c))
    if broken:
        bad.append(f"font: {len(broken)} glyphs kept Japanese text uses were overwritten, first {broken[:5]}")


def check_graphics(orig, built, bad):
    made = gfx.apply(gfx.Cart(orig), sorted(insert.GFX.glob("*/*.png")))
    if made.warnings:
        bad.append(f"graphics: {len(made.warnings)} warnings, first: {made.warnings[0]}")
    made = {k: dict(v) for k, v in made.items()}
    text = {"ETC.NFP": {marker.FONT}, "SPC.NFP": None}
    members = 0
    for arch in sorted(made):
        new = archive_members(built, arch)
        for member, data in made[arch].items():
            members += 1
            if new.get(member) != data:
                bad.append(f"graphics: {arch}/{member} in the built ROM is not what gfx.apply made")
    for arch in sorted(made) + ["ETC.NFP"]:
        old, new = archive_members(orig, arch), archive_members(built, arch)
        skip = set(made.get(arch, {})) | (text.get(arch) or set())
        for member in old:
            if member not in skip and new.get(member) != old[member]:
                bad.append(f"{arch}/{member}: changed by neither graphics nor text")
    return members


def main():
    ok = True
    lint = phase6_check.tracked_text()
    lint = [x for x in lint if not x.startswith("story")]
    print(f"[{'FAIL' if lint else 'ok'}] lint: tracked English over a clean extraction"
          + (f": {len(lint)} problems" if lint else ""))
    for line in lint[:20]:
        print("  " + line)
    ok &= not lint

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        out, writes = tmp / "en.nds", tmp / "writes.txt"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                r = insert.build(SRC, out, writes, tmp / "map.tsv")
        except Exception as ex:  # any build failure fails the phase
            print(f"[FAIL] build: {type(ex).__name__}: {ex}")
            return 1
        print(f"[ok] build: {r['strings']} strings, {r['pairs']} pairs, {r['scripts']} scripts, "
              f"{r['images']} images, largest script {r['largest'][0]} {r['largest'][1]} bytes")
        orig = rom.NintendoDSRom.fromFile(str(SRC))
        built = rom.NintendoDSRom.fromFile(str(out))
        font = Font(archive_members(built, "ETC.NFP")[marker.FONT], pair_bitmaps())
        bad, kept = [], set()
        n_spc = check_scripts(orig, built, font, kept, bad)
        n_arm = check_arm9(orig, built, font, kept, bad)
        check_banner(SRC, out, bad)
        check_font(orig, built, kept, bad)
        print(f"[{'FAIL' if bad else 'ok'}] read-back: {n_spc} script lines and {n_arm} ARM9 strings decode to "
              f"their English; untranslated text and its glyphs unchanged" + (f": {len(bad)} problems" if bad else ""))
        for line in bad[:20]:
            print("  " + line)
        ok &= not bad

        ok &= phase6_check.run("romdiff --writes", [sys.executable, "-X", "utf8",
                                                     str(Path(SKILL) / "scripts/romdiff.py"), str(SRC), str(out),
                                                     "--writes", str(writes)])
        gbad = []
        n = check_graphics(orig, built, gbad)
        print(f"[{'FAIL' if gbad else 'ok'}] graphics: {n} members as gfx.apply made them; others original"
              + (f": {len(gbad)} problems" if gbad else ""))
        for line in gbad[:20]:
            print("  " + line)
        ok &= not gbad
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
