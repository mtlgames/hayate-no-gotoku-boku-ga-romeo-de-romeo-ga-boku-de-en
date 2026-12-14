"""Build a playable English width probe from the original, without editing local banks."""
from pathlib import Path
import struct

from ndspy import rom, _common

import latin
import nfp
import recon
import spc

ROOT = Path(__file__).resolve().parents[1]
FONT = 'M2_12FNT.NFT'
TORTURE = ''.join(map(chr, range(32, 127))) + '  A'
WIDTHS = dict(dialogue=30, narrator=30, monologue=30, quiz=30,
              choice=34, retro=24, ending=28, voice=32, costume=24, hint=24,
              name=18, warning=24, locked=10, help=28,
              outfit=24, bonus=32, unlock=32, turn=10, price=20, toll=18,
              purchase=24, category=32)


def script_rows(script):
    args = []
    face = False
    for pos in sorted(script.calls | script.strings):
        if pos in script.strings:
            args.append((pos, script.strings[pos]))
            continue
        call = script.calls[pos]
        if call in ('MesFace', 'MesInfo'):
            face = bool(args and args[0][1].startswith(b'F_'))
        elif call == 'MesName':
            face = False
        for offset, raw in args:
            if raw.isascii() or call == 'Printf':
                continue
            group = {'MesHit': 'dialogue' if face else 'narrator', 'MesMon': 'monologue',
                     'ShitsujiToraSet': 'quiz', 'AddSelect': 'choice',
                     'AddSelectNon': 'choice', 'GameOver': 'ending'}[call]
            if raw.startswith(b'c0004'):
                group = 'retro'
            yield offset, raw, group
        args.clear()


# The second copy feeds the centring routine. Keep these tied to their printed lines.
METRICS = {0x8a914: (0x8a900, 0), 0x8ba5c: (0x8ba48, 0),
           0x8b238: (0x8b200, 0), 0x8b254: (0x8b200, 1),
           0x8bcd0: (0x8bc94, 0), 0x8bcf0: (0x8bc94, 1), 0x8bd28: (0x8bd10, 2),
           0x94a10: (0x949f0, 0), 0x94a1c: (0x949f0, 1), 0x94a28: (0x949f0, 2)}


def resident_group(field, pos):
    if pos == 0x8a880 or 0x92f64 <= pos <= 0x934f4 or pos in METRICS:
        return None
    if 0x870e8 <= field <= 0x8745c or 0x87c70 <= field <= 0x87df0:
        return 'costume' if field % 16 in (0, 8) else 'hint'
    if 0x87468 <= field <= 0x88ad8:
        return 'voice'
    if 0x86c58 <= field <= 0x86c70:
        return 'name'
    if pos in (0x8bac4, 0x8bb18):
        return 'category'
    if 0x8bab8 <= pos <= 0x8bb40:
        return 'bonus'
    return {0x8a900: 'warning', 0x8a92c: 'toll', 0x8b12c: 'locked',
            0x8b200: 'help', 0x8ba48: 'purchase', 0x8ba70: 'outfit',
            0x8ba8c: 'price', 0x8bc94: 'unlock', 0x8bd10: 'unlock',
            0x949f0: 'turn'}[pos]


def relocate(arm, originals, edits):
    """Reuse only freed, NUL-padded spans, never interleaved code or tables."""
    spans = []
    fields = {}
    for field, pos, raw in sorted(originals, key=lambda row: row[1]):
        if pos not in edits:
            continue
        fields[pos] = field
        end = (pos+len(raw)+4) & ~3
        assert not any(arm[pos+len(raw):end])
        if spans and spans[-1][1] == pos:
            spans[-1][1] = end
        else:
            spans.append([pos, end])
    for pos, payload in sorted(edits.items(), key=lambda row: -len(row[1])):
        size = (len(payload)+4) & ~3
        span = min((s for s in spans if s[1]-s[0] >= size),
                   key=lambda s: s[1]-s[0], default=None)
        if span is None:
            raise ValueError(f'no room for ARM9:{pos:X}')
        at = span[0]
        struct.pack_into('<I', arm, fields[pos], 0x2000000+at)
        arm[at:at+size] = payload.ljust(size, b'\0')
        span[0] += size


def install(image, cart, name, members):
    old = cart.getFileByName(name)
    packed = nfp.rebuild(old, members)
    for item in nfp.members(packed):
        if item.name in members and item.unpack() != members[item.name]:
            raise ValueError(f'failed re-read {item.name}')
    fat = spc.u32(image, 0x48)+8*cart.filenames.idOf(name)
    start = (spc.u32(image, 0x80)+511) & ~511
    end = start+len(packed)
    if end > len(image) or image[start:end] != b'\xff'*len(packed):
        raise ValueError("no space in cart padding")
    image[start:end] = packed
    struct.pack_into('<II', image, fat, start, end)
    struct.pack_into('<I', image, 0x80, end)


def sample(tag, length):
    return (tag+' The quick brown fox jumps over WoW')[:length-2]+'W!'


def build(source, output, folder):
    image = bytearray(source.read_bytes())
    cart = rom.NintendoDSRom(image)
    arm = bytearray(cart.arm9)
    residents = list(recon.arm_strings(bytes(arm)))
    reserved = {b[i:i+2] for _, _, b in residents for i in range(len(b)-1)}
    font = next(m.unpack() for m in nfp.members(cart.getFileByName('ETC.NFP')) if m.name == FONT)
    pairs = latin.Pairs(font, reserved)
    rows = []
    changes = {}
    for m in nfp.members(cart.getFileByName('SPC.NFP')):
        if not m.name.endswith('.SPC'):
            continue
        data = m.unpack()
        script = spc.parse(data)
        edits = {}
        for pos, raw, group in script_rows(script):
            key = f'{m.name[:-4]}:{pos:X}'
            size = WIDTHS[group]
            # A full 105616-byte AYUM0050 silently returns to intermission.
            # Keep this stress bank inside the original high-water mark.
            if m.name == 'AYUM0050.SPC' and pos > 0x300:
                size = min(size, 16)
            text = sample(f'[{len(rows):04X}]', size)
            prefix = b'c0004' if raw.startswith(b'c0004') else b''
            edits[pos] = prefix+pairs.encode(text)
            rows.append((key, group, raw[len(prefix):].decode('cp932'), text))
        new = spc.rewrite(data, edits)
        if len(new) > 94320:
            raise ValueError(f'{m.name}: exceeds tested script size')
        check = spc.parse(new)
        assert list(check.strings.values()) == [edits.get(p, v) for p, v in script.strings.items()]
        assert list(check.calls.values()) == list(script.calls.values())
        changes[m.name] = new
    texts = {}
    for field, pos, raw in sorted(residents, key=lambda row: row[1]):
        group = resident_group(field, pos)
        if not group:
            continue
        jp = raw.decode('cp932')
        tag = f'[{len(rows):04X}]'
        size = WIDTHS[group]
        if group == 'voice' and not 0x87b20 <= field < 0x87b38:
            size = 12
        text = sample(tag, size)
        if pos == 0x8ba8c:
            text = sample(tag, 10)
        elif pos == 0x8bd10:
            text = '%s\n%s\n'+text
        elif pos == 0x8a92c:
            text = '%s'+sample(tag, 8)
        elif '\n' in jp:
            text = '\n'.join(text if line else '' for line in jp.split('\n'))
        texts[pos] = text
        rows.append((f'ARM9:{pos:X}', group, jp, text))
    for pos, (parent, line) in METRICS.items():
        texts[pos] = texts[parent].split('\n')[line]
    edits = {pos: b'\n'.join(b'%s'.join(pairs.encode(run) for run in line.split('%s'))
                            for line in text.split('\n')) for pos, text in texts.items()}
    relocate(arm, residents, edits)
    image[0x4000:0x4000+len(arm)] = arm
    banner = spc.u32(image, 0x68)
    for offset in range(0x240, 0x840, 256):
        at = banner + offset
        title = f'[B{offset:X}] Hayate\nMarker test'
        image[at:at+256] = title.encode('utf-16le').ljust(256, b'\0')
    struct.pack_into('<H', image, banner+2, _common.crc16(image[banner+32:banner+0x840]))
    folder.mkdir(parents=True, exist_ok=True)
    with (folder/'text.tsv').open('w', encoding='utf8', newline='\n') as out:
        print('#id\tgroup\tjp\ten', file=out)
        for key, group, jp, en in rows:
            if group == 'toll':
                jp, en = (s.replace('%s', '９９９９９') for s in (jp, en))
            elif group == 'price':
                jp, en = ('９９９９９'+s for s in (jp, en))
            elif key == 'ARM9:8BD10':
                jp = jp % ('追加シナリオ', 'ハーマイオニーのごとく')
                en = en % (texts[0x8bac4], texts[0x8bb40])
            row = (key, group, jp, en)
            print(*(s.replace('\n', r'\n') for s in row), sep='\t', file=out)
    with (folder/'queue.tsv').open('w', encoding='ascii') as out:
        for i in range(0, len(TORTURE), 30):
            print('ASCII', f'{i:X}', pairs.encode(TORTURE[i:i+30]).hex(), file=out)
    install(image, cart, 'ETC.NFP', {FONT: bytes(pairs.font)})
    install(image, cart, 'SPC.NFP', changes)
    struct.pack_into('<H', image, 0x15e, _common.crc16(image[:0x15e]))
    output.write_bytes(image)
    print(f'{len(rows)} markers, {len(pairs.table)} pairs, largest SPC {max(map(len, changes.values()))}')
