"""Dump local translation banks from the verified source. Never overwrite edits."""
import argparse
import json
from pathlib import Path
import re

from ndspy import rom

import check_rom
import nfp
import recon
import spc
from tbl import Table

ROOT = check_rom.ROOT


def banks(cart, lang):
    if not re.fullmatch('[a-z]{2}', lang) or lang in ('jp', 'id'):
        raise ValueError('expected a two-letter target language code')
    table = Table.load(ROOT / 'tbl/jp.tbl')

    def bank(name, literals):
        # Keep non-display operands available for coverage but outside batch input.
        doc = {'entries': [], 'data': []}
        for pos, slot, raw, reason in literals:
            text, used = table.decode(raw, length=len(raw))
            if used != len(raw):
                raise ValueError(f'{name}:{pos:X}: incomplete decode')
            row = {'id': f'{name}:{pos:X}', 'slots': [slot], 'jp': text}
            if reason:
                doc['data'].append(dict(row, status='data', notes=reason))
            else:
                note = 'Keep c0004 prefix' if raw.startswith(b'c0004') else ''
                doc['entries'].append(dict(row, **{lang: ''}, box='spc' if name != 'ARM9' else 'resident',
                                           max=0, status='todo', notes=note))
        return doc

    for member in nfp.members(cart.getFileByName('SPC.NFP')):
        if member.name.endswith('.SPC'):
            name = member.name[:-4]
            script = spc.parse(member.unpack())
            yield name, bank(name, (
                (pos, pos + len(raw) + 6, raw, 'ASCII operand' if raw.isascii() else '')
                for pos, raw in script.strings.items()))

    yield 'ARM9', bank('ARM9', (
        (pos, field, raw, 'Input sequence' if 0x93224 <= pos <= 0x934F4 else '')
        for field, pos, raw in sorted(recon.arm_strings(bytes(cart.arm9)), key=lambda s: s[1])))

    titles = []
    for pos in range(0x240, 0x840, 256):
        text = cart.iconBanner[pos:pos+256].decode('utf-16le').rstrip('\0')
        titles.append({'id': f'BANNER:{pos:X}', 'slots': [], 'jp': text.replace('\n', '{lf}'),
                       lang: '', 'box': 'banner', 'max': 254, 'status': 'todo',
                       'notes': 'UTF-16LE bytes excluding terminator'})
    yield 'BANNER', {'entries': titles, 'data': []}


def dump(cart, folder, lang):
    folder.mkdir(parents=True, exist_ok=True)
    for name, doc in banks(cart, lang):
        path = folder / (name + '.json')
        if path.exists():
            print('keeping', path)
            continue
        with path.open('x', encoding='utf8', newline='\n') as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write('\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', default='en')
    parser.add_argument('--out', type=Path, default=ROOT / 'script')
    args = parser.parse_args()
    check_rom.check()
    dump(rom.NintendoDSRom.fromFile(str(ROOT / 'rom/hayate.nds')), args.out, args.lang)
