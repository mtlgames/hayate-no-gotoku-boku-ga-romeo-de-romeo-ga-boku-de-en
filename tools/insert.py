"""Build the English ROM from the verified original: text/en/*.tsv and the redrawn graphics in gfx/out/.

    python -X utf8 build.py        (calls build() below)

What it writes:
- SPC.NFP: every script text operand with English (marker.script_rows), pair-encoded. A one-line MesHit/MesMon
  whose English has {lf} gets a second operand (spc.rewrite); `[blank]` is an empty line; a c0004 prefix is kept.
- ARM9: resident strings with English, relocated into the space the Japanese strings vacate (relocate()); the
  centring copies in marker.METRICS are regenerated from their translated parent line. {lf} is the stored LF.
- ETC.NFP: the 12 px NFTR with the pairs this English uses (latin.Pairs), `…` a one-letter glyph, `♪` native.
- every archive gfx.apply returns for gfx/out/*/*.png (fails on any warning).
- the six banner titles (UTF-16LE) and their CRC; the header CRC.
Changed archives go into the cart's FF padding; their FAT entries and the used size move with them.
Every write is logged (OFFSET ORIG NEW BY) for `romdiff.py --writes`; build/text_map.tsv lists each id's bytes.
"""
import re
import struct
from pathlib import Path

from ndspy import _common, rom

import gfx
import latin
import marker
import nfp
import recon
import spc

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "text/en"
GFX = ROOT / "gfx/out"
SPC_LIMIT = 98304          # AYUM0050 padded to 104,448 still opened, 105,616 failed (tools/spc_limit_probe.py)
NOTE = b"\x81\xf4"         # ♪ stays the font's own glyph
PIECE = re.compile(r"(%s|\{lf\}|♪|\[blank\])")


class BuildError(ValueError):
    pass


class Image:
    """The cart image with a write log; ORIG is the clean original, never the work buffer."""

    def __init__(self, orig):
        self.orig = bytes(orig)
        self.data = bytearray(orig)
        self.log = []

    def put(self, off, new, by):
        new = bytes(new)
        old = self.orig[off:off + len(new)].ljust(len(new), b"\xff")
        if old == new:
            return
        self.log.append(f"{off:X} {old.hex()} {new.hex()} {by}")
        if off + len(new) > len(self.data):
            raise BuildError(f"{by}: write past the end of the image")
        self.data[off:off + len(new)] = new


def english(bank):
    path = TEXT / f"{bank}.tsv"
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf8").splitlines()[1:]:
        key, en = line.split("\t", 1)
        out[key] = en
    return out


def encode(text, pairs):
    """English to game bytes: runs of letters as pairs (an odd run padded with a space), %s and LF raw, ♪ native."""
    for line in text.split("{lf}"):
        if "[blank]" in line and line != "[blank]":
            raise BuildError(f"[blank] must be the entire line: {text!r}")
    out = bytearray()
    for piece in PIECE.split(text):
        if piece == "%s":
            out += b"%s"
        elif piece == "{lf}":
            out += b"\n"
        elif piece == "♪":
            out += NOTE
        elif piece and piece != "[blank]":
            out += pairs.encode(piece)
    return bytes(out)


def _visible(text):
    return bool(re.sub(r"\[blank\]|\{lf\}", "", text).strip(" \u3000"))


def _two_line_companions(script):
    """operand offset -> list of operand offsets sharing a two-operand MesHit/MesMon call."""
    rows = {pos for pos, _, _ in marker.script_rows(script)}
    companions, args = {}, []
    for pos in sorted(script.calls | script.strings):
        if pos in script.strings:
            args.append(pos)
            continue
        call = script.calls[pos]
        texts = [a for a in args if a in rows]
        if call in ("MesHit", "MesMon") and len(texts) >= 2:
            for a in texts:
                companions[a] = texts
        args.clear()
    return companions


def windows(raw):
    return {raw[i:i + 2] for i in range(len(raw) - 1)}


def scripts(cart):
    """[(member name, data, script, {pos: (key, raw)})] for every SPC file, text operands only."""
    out = []
    for m in nfp.members(cart.getFileByName("SPC.NFP")):
        if m.name.endswith(".SPC"):
            data = m.unpack()
            script = spc.parse(data)
            rows = {pos: (f"{m.name[:-4]}:{pos:X}", raw) for pos, raw, _ in marker.script_rows(script)}
            out.append((m.name, data, script, rows))
    return out


def relocate(img, arm, residents, edits, by="ARM9 text"):
    """Move edited resident strings into the space all edited originals free (their bytes up to the next word),
    best fit, longest first; repoint every field naming the string. Writes go through img at 0x4000 + offset."""
    fields = {}
    for field, pos, _ in residents:
        fields.setdefault(pos, []).append(field)
    spans = []
    for pos in sorted(edits):
        raw = next(r for _, p, r in residents if p == pos)
        end = (pos + len(raw) + 4) & ~3
        if any(arm[pos + len(raw):end]):
            raise BuildError(f"ARM9:{pos:X}: padding after the string is not zero")
        if spans and spans[-1][1] == pos:
            spans[-1][1] = end
        else:
            spans.append([pos, end])
    free = [list(s) for s in spans]
    placed, at_of = {}, {}
    for pos, payload in sorted(edits.items(), key=lambda row: (-len(row[1]), row[0])):
        if payload in at_of:                 # the same English stored once (read-only rodata)
            placed[pos] = at_of[payload]
            continue
        size = (len(payload) + 4) & ~3
        span = min((s for s in free if s[1] - s[0] >= size), key=lambda s: s[1] - s[0], default=None)
        if span is None:
            need = sum((len(p) + 4) & ~3 for p in set(edits.values()))
            have = sum(e - s for s, e in spans)
            raise BuildError(f"ARM9: no room for ARM9:{pos:X} ({size} bytes); English needs {need}, freed {have}")
        placed[pos] = at_of[payload] = span[0]
        span[0] += size
    new = bytearray(arm)
    for s, e in spans:
        new[s:e] = bytes(e - s)
    for pos, at in placed.items():
        payload = edits[pos]
        new[at:at + len(payload)] = payload
        for field in fields[pos]:
            struct.pack_into("<I", new, field, 0x2000000 + at)
    for s, e in spans:
        img.put(0x4000 + s, new[s:e], by)
    for pos in placed:
        for field in fields[pos]:
            img.put(0x4000 + field, new[field:field + 4], by + " pointer")
    return new, placed


def install(img, cart, name, members, used):
    """Append the rebuilt archive in the FF padding after `used`; move its FAT entry. Returns the new used end."""
    old = cart.getFileByName(name)
    packed = nfp.rebuild(old, members)
    got = {m.name: m for m in nfp.members(packed)}
    for member, data in members.items():
        if got[member].unpack() != data:
            raise BuildError(f"{name}: {member} does not read back")
    fat = struct.unpack_from("<I", img.orig, 0x48)[0] + 8 * cart.filenames.idOf(name)
    start = (used + 511) & ~511
    end = start + len(packed)
    if end > len(img.data) or img.data[start:end] != b"\xff" * len(packed):
        raise BuildError(f"{name}: no room in the cart padding ({len(packed)} bytes at {start:X})")
    img.put(start, packed, f"{name} rebuilt")
    img.put(fat, struct.pack("<II", start, end), f"{name} FAT")
    return end


def build(source, output, writes=None, text_map=None):
    img = Image(Path(source).read_bytes())
    cart = rom.NintendoDSRom(bytes(img.data))
    arm = bytes(cart.arm9)
    if img.orig[0x4000:0x4000 + len(arm)] != arm:
        raise BuildError("ARM9 is not stored plain at 0x4000")
    residents = list(recon.arm_strings(arm))   # several fields may name one string: relocate repoints them all
    banks = scripts(cart)
    arm_en = english("ARM9")

    # Codes that must keep their Japanese glyph: every resident string (translated ones too: a second copy may
    # stay), and every script operand with no English.
    reserved = set()
    for _, _, raw in residents:
        reserved |= windows(raw)
    known = set()
    for name, _, script, rows in banks:
        en = english(name[:-4])
        known |= {k for k, _ in rows.values()}
        stray = set(en) - {k for k, _ in rows.values()}
        if stray:
            raise BuildError(f"text/en/{name[:-4]}.tsv: ids that are not script text: {sorted(stray)[:8]}")
        for pos, (key, raw) in rows.items():
            if key not in en:
                reserved |= windows(raw)
        for pos, raw in script.strings.items():
            if pos not in rows and not raw.isascii():
                reserved |= windows(raw)
    font = next(m.unpack() for m in nfp.members(cart.getFileByName("ETC.NFP")) if m.name == marker.FONT)
    pairs = latin.Pairs(font, reserved)
    mapped = []

    # SPC scripts
    changes = {}
    for name, data, script, rows in banks:
        en = english(name[:-4])
        companions = _two_line_companions(script)
        edits = {}
        for pos, (key, raw) in rows.items():
            if key not in en:
                continue
            text = en[key]
            prefix = b"c0004" if raw.startswith(b"c0004") else b""
            if prefix and text.startswith("c0004"):
                text = text[5:]
            if "%s" in text:
                raise BuildError(f"{key}: %s in script text")
            lines = text.split("{lf}")
            if len(lines) > 2:
                raise BuildError(f"{key}: more than two lines")
            if any("[blank]" in line and line != "[blank]" for line in lines):
                raise BuildError(f"{key}: [blank] must be the entire line")
            if len(lines) == 1:
                if lines[0] == "[blank]":
                    peers = [p for p in companions.get(pos, ()) if p != pos]
                    def peer_visible(p):
                        pkey, praw = rows[p]
                        if pkey in en:
                            ptxt = en[pkey]
                            if praw.startswith(b"c0004") and ptxt.startswith("c0004"):
                                ptxt = ptxt[5:]
                            return _visible(ptxt)
                        return bool(praw.strip())
                    if not peers or not any(peer_visible(p) for p in peers):
                        raise BuildError(f"{key}: [blank] requires a two-line box with a visible companion")
                elif not _visible(lines[0]):
                    raise BuildError(f"{key}: empty rendered text")
            elif not any(line != "[blank]" and _visible(line) for line in lines):
                raise BuildError(f"{key}: empty rendered text")
            first = prefix + encode(lines[0], pairs)
            if len(lines) == 2:
                edits[pos] = (first, encode(lines[1], pairs))
                spc.second_line_call(data, script, pos)
            else:
                edits[pos] = first
            mapped.append((key, edits[pos]))
        if not edits:
            continue
        new = spc.rewrite(data, edits)
        if len(new) > SPC_LIMIT and len(new) > len(data):
            raise BuildError(f"{name}: {len(new)} bytes, past the tested {SPC_LIMIT}")
        check = spc.parse(new)
        want = []
        for p, v in script.strings.items():
            e = edits.get(p, v)
            want += list(e) if isinstance(e, tuple) else [e]
        if list(check.strings.values()) != want or list(check.calls.values()) != list(script.calls.values()):
            raise BuildError(f"{name}: rewritten script does not read back")
        changes[name] = new

    # ARM9 resident text
    by_pos = {p: raw for _, p, raw in residents}
    stray = set(arm_en) - {f"ARM9:{p:X}" for p in by_pos}
    if stray:
        raise BuildError(f"text/en/ARM9.tsv: ids that are not resident strings: {sorted(stray)[:8]}")
    texts = {p: arm_en[f"ARM9:{p:X}"] for p in by_pos if f"ARM9:{p:X}" in arm_en}
    for pos, (parent, line) in marker.METRICS.items():
        if f"ARM9:{pos:X}" in arm_en:
            raise BuildError(f"ARM9:{pos:X} is a centring copy: translate ARM9:{parent:X}")
        if parent in texts:
            texts[pos] = texts[parent].split("{lf}")[line]
    edits = {}
    for pos, text in texts.items():
        jp = by_pos[pos]
        if text.count("%s") != jp.count(b"%s"):
            raise BuildError(f"ARM9:{pos:X}: %s count differs from the Japanese")
        if pos not in marker.METRICS:
            jp_lf = jp.count(b"\n")
            if jp_lf and (text.count("{lf}") != jp_lf or text.endswith("{lf}") != jp.endswith(b"\n")):
                raise BuildError(f"ARM9:{pos:X}: line breaks differ from the Japanese")
            raw_lines = text.split("{lf}")
            if any("[blank]" in line and line != "[blank]" for line in raw_lines):
                raise BuildError(f"ARM9:{pos:X}: [blank] must be the entire line")
            if any(line == "[blank]" for line in raw_lines) and (len(raw_lines) < 2 or not _visible(text)):
                raise BuildError(f"ARM9:{pos:X}: [blank] requires a two-line box with a visible companion")
            if not _visible(text):
                raise BuildError(f"ARM9:{pos:X}: empty rendered text")
        edits[pos] = encode(text, pairs)
        mapped.append((f"ARM9:{pos:X}", edits[pos]))
    arm_new, _ = relocate(img, bytearray(arm), residents, edits)

    # banner
    banner = struct.unpack_from("<I", img.data, 0x68)[0]
    titles = english("BANNER")
    for off in range(0x240, 0x840, 256):
        title = titles.get(f"BANNER:{off:X}")
        if title is None:
            continue
        if not _visible(title):
            raise BuildError(f"BANNER:{off:X}: empty banner title")
        raw = title.replace("{lf}", "\n").encode("utf-16le")
        if len(raw) > 254:
            raise BuildError(f"BANNER:{off:X}: {len(raw)} bytes, the slot holds 254")
        img.put(banner + off, raw.ljust(256, b"\0"), f"banner {off:X}")

    # graphics, font, scripts into the archives
    pngs = sorted(GFX.glob("*/*.png"))
    archives = gfx.apply(gfx.Cart(cart), pngs)
    if archives.warnings:
        raise BuildError(f"graphics: {len(archives.warnings)} warnings, first: {archives.warnings[0]}")
    archives = {k: dict(v) for k, v in archives.items()}
    for arch, members in (("ETC.NFP", {marker.FONT: bytes(pairs.font)}), ("SPC.NFP", changes)):
        both = archives.setdefault(arch, {}).keys() & members.keys()
        if both:
            raise BuildError(f"{arch}: {sorted(both)} changed by graphics and text")
        archives[arch].update(members)
    used = struct.unpack_from("<I", img.orig, 0x80)[0]
    for arch in sorted(archives):
        used = install(img, cart, arch, archives[arch], used)
    img.put(0x80, struct.pack("<I", used), "header used size")

    img.put(banner + 2, struct.pack("<H", _common.crc16(img.data[banner + 32:banner + 0x840])), "banner CRC")
    img.put(0x15E, struct.pack("<H", _common.crc16(img.data[:0x15E])), "header CRC")
    Path(output).write_bytes(img.data)
    if writes:
        Path(writes).write_text("".join(line + "\n" for line in img.log), encoding="ascii", newline="\n")
    if text_map:
        Path(text_map).write_text("id\tbytes\n" + "".join(
            f"{k}\t{(b'|'.join(v) if isinstance(v, tuple) else v).hex()}\n" for k, v in mapped),
            encoding="ascii", newline="\n")
    sizes = {n: len(d) for n, d in changes.items()}
    big = max(sizes, key=sizes.get)
    return dict(strings=len(mapped), pairs=len(pairs.table), scripts=len(changes), largest=(big, sizes[big]),
                images=len(pngs), pngs=pngs, archives=sorted(archives), arm9=arm_new)
