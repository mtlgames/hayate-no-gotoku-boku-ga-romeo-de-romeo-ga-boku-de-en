"""Phase 7 (Insert, fit, check) done-when, as one command. tools/check.py runs it too (with --no-shots).

    python -X utf8 tools/phase7_check.py [--no-shots]

Exit 0 only when:
0. rom/hayate.nds matches rom.sha1 (check_rom, as build.py does);
1. lint over a clean extraction with the tracked English (textcheck.lint): every text/en row is a real entry, strict
   `batches.py lint`, and the box gate (boxes.py over docs/boxes.tsv) on the English as drawn, each %s as the widest
   value the game substitutes, digits and pair padding included (--no-shots: box shots not required);
2. a fresh build (tools/insert.py, into scratch space) succeeds, and reading the BUILT ROM back gives the English:
   every SPC text operand with English decodes, through the built font's glyph bitmaps, to its line (a {lf} line as
   two operands, the c0004 prefix kept, `[blank]` empty, `♪` native); every two-line call was a one-line MesHit/MesMon
   with argc 2 in the original and is, in the build, literal, literal, the same call with argc 3 and a 12-byte stack
   drop; every other operand is byte for byte the original; every ARM9 resident string reads as its English through
   all its pointer fields or as the original; banner titles read back; every glyph kept Japanese uses is unchanged;
3. `romdiff` with the build's write log (every write lands on the bytes it expects, no overlap, no unlogged change),
   and separately a range-only comparison with ranges derived from the verified original and the translation, not
   from the log: header used size and CRC, banner titles and CRC, the FAT slots of the archives the build may
   rebuild, the ARM9 spans of translated strings and their pointer fields, and the original's FF padding;
4. graphics: the build's PNG inputs are exactly the coverage survey's outputs (tools/gfx_coverage.py over insert.GFX,
   every surveyed image redrawn or listed in gfx/coverage.tsv, at least one image), every member gfx.apply makes is
   in the build as made, every rebuilt archive keeps its member list, and every member neither graphics nor text
   changed (SPC.NFP/SCRINI.SET included) is the original;
5. leftover Japanese: tools/jp_left.py (the skill's, copied; --sjis --kanji-runs --min 2) over the unpacked built ARM9 and SPC scripts, with the
   codes whose built glyph draws Latin letters masked in step: once from every built pointer target (--slots
   --dbcs) and once over the whole text region in both byte phases. Every run found must be listed in
   docs/re/jp_kept.tsv with its reason, and every listed run must still be found;
6. no ARM9 word points into a vacated Japanese string except at a resident string start (a missed reader).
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import check_rom  # noqa: E402
import gfx  # noqa: E402
import gfx_coverage as cov  # noqa: E402
import insert  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
import nfp  # noqa: E402
import recon  # noqa: E402
import romdiff  # noqa: E402
import spc  # noqa: E402
import textcheck  # noqa: E402

SRC = ROOT / "rom/hayate.nds"
KEPT = ROOT / "docs/re/jp_kept.tsv"
NOTE = 0x81F4
TEXT_LO, TEXT_HI = 0x8A880, 0x94A40          # ARM9 resident text region (recon.arm_strings), end past 94A28's NUL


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


def two_line_problem(old, a, pos, new, b, p1, p2):
    """None if the original call is a one-line MesHit/MesMon with argc 2 and the built one takes the literals at p1
    and p2 (adjacent, in that order) with argc 3 and a 12-byte drop, the same call and reference; else the reason."""
    try:
        t0 = spc.second_line_call(old, a, pos)
    except ValueError as ex:
        return f"original: {ex}"
    if old[t0 + 1] != 2 or old[t0 + 14] != 8:
        return f"original call has argc {old[t0 + 1]}, drop {old[t0 + 14]}: not a one-line call"
    if p2 != p1 + len(b.strings[p1]) + 12 or new[p2 - 2:p2] != b"\x28\x00":
        return "built second literal does not follow the first"
    t1 = p2 + len(b.strings[p2]) + 12
    if b.calls.get(t1) != a.calls[t0]:
        return f"built call after the second literal is {b.calls.get(t1)}, original {a.calls[t0]}"
    if new[t1 - 2:t1] != b"\x28\x00" or new[t1:t1 + 2] != b"\x29\x03":
        return f"built call takes {new[t1 + 1]} arguments, want 3"
    if new[t1 + 2:t1 + 5] != bytes(3) or new[t1 + 5:t1 + 6] != b"\x80" or new[t1 + 10:t1 + 12] != b"\x2a\x00":
        return "built call layout differs"
    if new[t1 + 6:t1 + 10] != old[t0 + 6:t0 + 10]:
        return "built call reference differs from the original"
    if new[t1 + 12:t1 + 18] != bytes((0x31, 0x0F, 12, 0, 0, 0)):
        return f"built stack drop is {new[t1 + 14]}, want 12"
    return None


def check_scripts(orig, built, font, kept, bad, operands, keep_jp=None):
    """operands: filled with {bank: {built literal offset: original key}} for the leftover scan."""
    if keep_jp is None:
        keep_jp, _ = batches.read_keep_jp(batches.KEEP_JP)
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
        if len(a.calls) != len(b.calls) or sorted(a.calls.values()) != sorted(b.calls.values()):
            bad.append(f"{name}: built call list differs from the original")
        got = list(b.strings.values())
        at = list(b.strings)
        where = operands.setdefault(bank, {})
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
                for p in at[i:i + len(want)]:
                    where[p] = key
                if len(want) == 2 and i + 1 < len(at):
                    why = two_line_problem(old[name], a, pos, new[name], b, at[i], at[i + 1])
                    if why:
                        bad.append(f"{key}: two-line call: {why}")
                i += len(want)
                count += 1
                if have != want:
                    bad.append(f"{key}: built {have!r}, English {want!r}")
            else:
                if key is not None and key not in keep_jp:
                    bad.append(f"{key}: displayed script row has no English and is not in script/keep_jp.txt")
                if i >= len(got) or got[i] != raw:
                    bad.append(f"{name}:{pos:X}: untranslated operand changed")
                if i < len(at):
                    where[at[i]] = f"{bank}:{pos:X}"
                if not raw.isascii():
                    kept |= windows(raw)
                i += 1
        if i != len(got):
            bad.append(f"{name}: {len(got) - i} extra operands")
    return count


def arm9_texts(arm):
    """{resident pos: English} the build must store in ARM9 (centring copies from their parent's line)."""
    en = insert.english("ARM9")
    residents = list(recon.arm_strings(arm))
    texts = {p: en[f"ARM9:{p:X}"] for _, p, _ in residents if f"ARM9:{p:X}" in en}
    for pos, (parent, line) in marker.METRICS.items():
        if parent in texts:
            texts[pos] = texts[parent].split("{lf}")[line]
    return residents, texts


def check_arm9(orig, built, font, kept, bad, keep_jp=None):
    if keep_jp is None:
        keep_jp, _ = batches.read_keep_jp(batches.KEEP_JP)
    arm, new = bytes(orig.arm9), bytes(built.arm9)
    residents, texts = arm9_texts(arm)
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
            if marker.resident_group(field, pos) is not None and f"ARM9:{pos:X}" not in keep_jp:
                bad.append(f"ARM9:{pos:X}: displayed resident string has no English and is not in script/keep_jp.txt")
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


# ---- 3. independent range comparison ----

def rebuildable(groups=None):
    """Archives the build may rebuild: the text archives and every archive a graphics survey group names."""
    groups = cov.read_groups() if groups is None else groups
    return {"SPC.NFP", "ETC.NFP"} | {spec.split(".")[0] + ".NFP" for specs in groups.values() for spec in specs}


def allowed_ranges(orig_bytes, cart):
    """[(lo, hi)] half-open, from the verified original and the translation only (never from a write log)."""
    out = [(0x80, 0x84), (0x15E, 0x160)]                       # used size, header CRC
    banner = struct.unpack_from("<I", orig_bytes, 0x68)[0]
    out += [(banner + 2, banner + 4), (banner + 0x240, banner + 0x840)]
    fat = struct.unpack_from("<I", orig_bytes, 0x48)[0]
    for name in sorted(rebuildable()):
        out.append((fat + 8 * cart.filenames.idOf(name), fat + 8 * cart.filenames.idOf(name) + 8))
    arm = bytes(cart.arm9)
    residents, texts = arm9_texts(arm)
    raws = {p: r for _, p, r in residents}
    for pos in texts:
        out.append((0x4000 + pos, 0x4000 + ((pos + len(raws[pos]) + 4) & ~3)))
    for field, pos, _ in residents:
        if pos in texts:
            out.append((0x4000 + field, 0x4000 + field + 4))
    used = struct.unpack_from("<I", orig_bytes, 0x80)[0]
    if any(b != 0xFF for b in orig_bytes[used:]):
        raise ValueError(f"original: bytes after the used size {used:X} are not all FF")
    out.append((used, len(orig_bytes)))
    return out


def range_problems(orig_bytes, new_bytes, ranges):
    if len(new_bytes) != len(orig_bytes):
        return [f"built image is {len(new_bytes)} bytes, the original {len(orig_bytes)}"]
    errs, _ = romdiff.check(orig_bytes, new_bytes, [range(lo, hi) for lo, hi in ranges], [])
    return errs


# ---- 4. graphics ----

def check_graphics(orig, built, pngs, bad):
    groups = cov.read_groups()
    outs = cov.outputs(groups, insert.GFX)
    try:
        manifest = cov.read_manifest()
    except ValueError as ex:
        bad.append(f"coverage: {ex}")
        manifest = {}
    bad += [f"coverage: {p}" for p in cov.problems(cov.surveyed(gfx.Cart(orig), groups), outs, manifest)]
    want = {insert.GFX / g / f"{n}.png" for g in outs for n in outs[g]}
    used = {Path(p) for p in pngs}
    if not used:
        bad.append("graphics: the build imported no images")
    if used != want:
        bad.append(f"graphics: build inputs differ from the coverage outputs ({len(used ^ want)} files)")
    made = gfx.apply(gfx.Cart(orig), sorted(used))
    if made.warnings:
        bad.append(f"graphics: {len(made.warnings)} warnings, first: {made.warnings[0]}")
    made = {k: dict(v) for k, v in made.items()}
    text_banks = {f"{b}.SPC" for b in (p.stem for p in insert.TEXT.glob("*.tsv")) if insert.english(b)}
    text = {"ETC.NFP": {marker.FONT}, "SPC.NFP": text_banks}
    members = 0
    for arch in sorted(made):
        new = archive_members(built, arch)
        for member, data in made[arch].items():
            members += 1
            if new.get(member) != data:
                bad.append(f"graphics: {arch}/{member} in the built ROM is not what gfx.apply made")
    for arch in sorted(rebuildable()):
        old_list = [m.name for m in nfp.members(orig.getFileByName(arch))]
        new_list = [m.name for m in nfp.members(built.getFileByName(arch))]
        if old_list != new_list:
            bad.append(f"{arch}: member list differs from the original")
        if orig.getFileByName(arch) == built.getFileByName(arch):
            continue
        old, new = archive_members(orig, arch), archive_members(built, arch)
        skip = set(made.get(arch, {})) | text.get(arch, set())
        for member in old:
            if member not in skip and new.get(member) != old[member]:
                bad.append(f"{arch}/{member}: changed by neither graphics nor text")
    return members


# ---- 5. leftover Japanese ----

def mask(data, starts, font):
    """Copy of data with, in every string reached from starts (to its NUL, 2 bytes per lead >= 0x80), each code whose
    built glyph draws Latin letters replaced by two spaces."""
    out = bytearray(data)
    for s in starts:
        i = s
        while i < len(data) and data[i]:
            if data[i] >= 0x80:
                if font.letters(bytes(data[i:i + 2])) is not None:
                    out[i:i + 2] = b"  "
                i += 2
            else:
                i += 1
    return bytes(out)


RUN = re.compile(r"^0x([0-9A-F]+)\s+(\d+)B  (.*?)(?:  <- .*)?$", re.M)


def jp_runs(path, tmp, ranges=None, slots=None):
    """[(offset, length, text)] jp_left.py reports in path."""
    cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/jp_left.py"), str(path), "--sjis",
           "--kanji-runs", "--min", "2", "--limit", "0"]
    if slots:
        f = Path(tmp) / (Path(path).name + ".slots")
        f.write_text("".join(f"{t:X} {t:X}\n" for t in slots), encoding="ascii")
        cmd += ["--slots", str(f), "--dbcs"]
    for lo, hi in ranges or []:
        cmd += ["--range", f"{lo:X}-{hi - 1:X}"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf8")
    if r.returncode not in (0, 1):
        raise RuntimeError(f"jp_left.py failed: {r.stderr.strip()[-300:]}")
    return [(int(m[1], 16), int(m[2]), m[3]) for m in RUN.finditer(r.stdout)]


def arm9_targets(arm):
    """Every aligned word in the built ARM9 that points at a byte of the text region (the strings the game reads)."""
    out = set()
    for (w,) in struct.iter_unpack("<I", arm[:len(arm) & ~3]):
        t = w - 0x2000000
        if TEXT_LO <= t < min(TEXT_HI, len(arm)) and arm[t]:
            out.add(t)
    return sorted(out)


def leftover(built, font, operands, tmp):
    """{key: text} for every Japanese run in the built ARM9 and SPC scripts (keys as in docs/re/jp_kept.tsv)."""
    found = {}
    arm = bytes(built.arm9)
    starts = arm9_targets(arm)
    path = Path(tmp) / "arm9.masked"
    path.write_bytes(mask(arm, starts, font))
    for s, n, text in (jp_runs(path, tmp, [(TEXT_LO, TEXT_HI)], starts) + jp_runs(path, tmp, [(TEXT_LO, TEXT_HI)])):
        found[f"ARM9:{s:X}"] = text
    blob, base, lengths = bytearray(), {}, {}
    for name, data in sorted(archive_members(built, "SPC.NFP").items()):
        if name.endswith(".SPC"):
            base[name[:-4]] = len(blob)
            script = spc.parse(data)
            lengths[name[:-4]] = {p: len(raw) for p, raw in script.strings.items()}
            blob += mask(data, [p + 3 for p in script.strings], font) + bytes(16)
    slots = [base[bank] + p + 3 for bank, ops in operands.items() for p in ops]
    path = Path(tmp) / "spc.masked"
    path.write_bytes(bytes(blob))
    banks = sorted(base.items(), key=lambda kv: kv[1])
    for s, n, text in jp_runs(path, tmp, None, slots) + jp_runs(path, tmp):
        bank, at = max((b for b in banks if b[1] <= s), key=lambda kv: kv[1])
        off = s - at
        lit = [p for p in operands.get(bank, {}) if p + 3 <= off < p + 3 + lengths[bank][p]]
        found[operands[bank][lit[0]] if lit else f"{bank}@{off:X}"] = text
    return found


def read_kept(path=KEPT):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            if line.strip() and not line.startswith("#"):
                key, reason = line.split("\t", 1)
                if not reason.strip():
                    raise ValueError(f"{path.name}: {key}: no reason")
                rows[key] = reason
    return rows


# ---- 6. readers of vacated ARM9 strings ----

# Original ARM9 words whose value happens to fall inside a translated string but that are not pointers (checked by
# hand; the check fails if one no longer holds these bytes).
NOT_POINTERS = {
    0x198B4: (bytes.fromhex("01210902"), "Thumb movs r1,#1; lsls r1,r1,#8"),
    0x199F0: (bytes.fromhex("02210902"), "Thumb movs r1,#2; lsls r1,r1,#8"),
    0x96D30: (bytes.fromhex("03210902"), "Thumb movs r1,#3; lsls r1,r1,#8"),
    0x96D38: (bytes.fromhex("01210902"), "Thumb movs r1,#1; lsls r1,r1,#8"),
    0x84A70: (bytes.fromhex("21f00802"), "row of a halfword table NN F0 xx 02 (neighbours 0202F020, 020EF022)"),
}


def vacated_readers(arm):
    """Aligned words in the original ARM9 pointing into a translated string's span anywhere but a resident start."""
    residents, texts = arm9_texts(arm)
    raws = {p: r for _, p, r in residents}
    spans = sorted((p, (p + len(raws[p]) + 4) & ~3) for p in texts)
    starts = [s for s, _ in spans]
    import bisect
    fields = {f for f, _, _ in residents}
    bad = [f"NOT_POINTERS {at:X}: ARM9 holds {arm[at:at + 4].hex()}, not {raw.hex()} ({why})"
           for at, (raw, why) in NOT_POINTERS.items() if arm[at:at + 4] != raw]
    for i, (w,) in enumerate(struct.iter_unpack("<I", arm[:len(arm) & ~3])):
        t = w - 0x2000000
        k = bisect.bisect_right(starts, t) - 1
        if k >= 0 and t < spans[k][1] and not (4 * i in fields and t in raws) and 4 * i not in NOT_POINTERS:
            bad.append(f"ARM9 word at {4 * i:X} points to {t:X}, inside vacated ARM9:{spans[k][0]:X}")
    return bad


def report(label, bad, note=""):
    print(f"[{'FAIL' if bad else 'ok'}] {label}" + (f": {len(bad)} problems" if bad else note))
    for line in bad[:20]:
        print("  " + line)
    return not bad


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    check_rom.check()
    ok = True
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        ok &= report("lint: strict batches.py lint and box gate over a clean extraction",
                     textcheck.lint(textcheck.clean_script(tmp), shots="--no-shots" not in argv))
        out, writes = tmp / "en.nds", tmp / "writes.txt"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                r = insert.build(SRC, out, writes, tmp / "map.tsv")
        except Exception as ex:  # any build failure fails the phase
            print(f"[FAIL] build: {type(ex).__name__}: {ex}")
            return 1
        print(f"[ok] build: {r['strings']} strings, {r['pairs']} pairs, {r['scripts']} scripts, "
              f"{r['images']} images, largest script {r['largest'][0]} {r['largest'][1]} bytes")
        o_bytes, n_bytes = SRC.read_bytes(), out.read_bytes()
        orig = rom.NintendoDSRom(o_bytes)
        built = rom.NintendoDSRom(n_bytes)
        font = Font(archive_members(built, "ETC.NFP")[marker.FONT], pair_bitmaps())
        bad, kept, operands = [], set(), {}
        n_spc = check_scripts(orig, built, font, kept, bad, operands)
        n_arm = check_arm9(orig, built, font, kept, bad)
        check_banner(SRC, out, bad)
        check_font(orig, built, kept, bad)
        ok &= report(f"read-back: {n_spc} script lines and {n_arm} ARM9 strings decode to their English, two-line "
                     "calls take 3 arguments; untranslated text and its glyphs unchanged", bad)

        log = romdiff.load_writes(str(writes))
        errs, n = romdiff.check(o_bytes, n_bytes, [], log)
        ok &= report("romdiff --writes", errs, f": {len(log)} writes, {n} changed bytes, each logged")
        try:
            ranges = allowed_ranges(o_bytes, orig)
            errs = range_problems(o_bytes, n_bytes, ranges)
        except ValueError as ex:
            ranges, errs = [], [str(ex)]
        ok &= report("romdiff ranges (from the original and the translation, not the log)", errs,
                     f": {len(ranges)} ranges, nothing changed outside them")

        gbad = []
        n = check_graphics(orig, built, r["pngs"], gbad)
        ok &= report("graphics: coverage over the build inputs, members as gfx.apply made them, member lists kept, "
                     "others original", gbad, f": {len(r['pngs'])} images, {n} members")

        found = leftover(built, font, operands, tmp)
        try:
            known = read_kept()
            jbad = [f"{k}: {t!r} not in docs/re/jp_kept.tsv" for k, t in sorted(found.items()) if k not in known]
            jbad += [f"{k}: listed in docs/re/jp_kept.tsv but no longer found" for k in sorted(set(known) - set(found))]
        except ValueError as ex:
            jbad = [str(ex)]
        ok &= report("leftover Japanese (jp_left.py, built ARM9 + SPC, Latin glyphs masked)", jbad,
                     f": {len(found)} runs, each kept with a reason")
        ok &= report("vacated ARM9 strings have no other readers", vacated_readers(bytes(orig.arm9)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
