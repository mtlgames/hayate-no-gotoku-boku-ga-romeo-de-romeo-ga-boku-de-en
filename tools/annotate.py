"""Tag script/*.json entries for translation, and keep the English in tracked text/en/*.tsv.

    python -X utf8 tools/annotate.py            group, max, lines, dup, speaker on every entry; import text/en
    python -X utf8 tools/annotate.py export     write text/en/<bank>.tsv (id, en) from script/*.json
    python -X utf8 tools/annotate.py dump OUT   one compact line per box, story order, for synopsis readers

Fields written (batches.py reads them):
  group    measured box group (docs/boxes.tsv)
  max      letters per line (marker.WIDTHS; voice/price/toll as the marker build measured)
  lines    lines this entry may show. A one-line MesHit/MesMon may become two (build inserts a second operand).
  dup      first entry id of a two-line box, so both lines stay in one batch
  speaker  face code owner (MesInfo/MesFace) for dialogue, else narrator/choice/...
"""
import json
import sys
from pathlib import Path

from ndspy import rom

import check_rom
import marker
import nfp
import recon
import spc

ROOT = check_rom.ROOT
SCRIPT = ROOT / 'script'
TEXT = ROOT / 'text/en'
SPEAKERS = dict(
    HAYA='Hayate', NAGI='Nagi', AYUM='Ayumu', HINA='Hinagiku', MARI='Maria', MIKI='Miki', ISUM='Isumi',
    SEGA='Izumi', RISA='Risa', SAKU='Saku', SHIO='Shiori', YUKI='Yukiji', WATA='Wataru', TAMA='Tama',
    SIRA='Shiranui', HAKU='Statue', SAKI='Saki', AKUB='Giant ghost', TERA='Thug A', TERB='Thug B', TERC='Thug C',
    TERD='Thug D', TERL='Thug leader', KNIG='Knight', ROBO='Robot', HIMU='Himuro', CLAU='Klaus',
    SIST='Sister Sonia', DRAG='Dragon')
TWO_LINE = {'MesHit', 'MesMon'}


def speaker(face):
    if not face.startswith('F_'):
        return 'narrator' if not face else face.lower()
    return SPEAKERS.get(face[2:6], face[2:6])


def spc_tags(script):
    """offset -> (group, lines, dup offset or None, speaker)."""
    tags = {}
    face = ''
    args = []
    rows = {pos: group for pos, _, group in marker.script_rows(script)}
    for pos in sorted(script.calls | script.strings):
        if pos in script.strings:
            args.append(pos)
            continue
        call = script.calls[pos]
        if call in ('MesFace', 'MesInfo'):
            face = script.strings[args[0]].decode('cp932') if args else ''
        elif call == 'MesName':
            face = ''
        texts = [a for a in args if a in rows]
        for a in texts:
            group = rows[a]
            who = speaker(face) if group in ('dialogue', 'monologue') else group
            lines = 2 if call in TWO_LINE and len(texts) == 1 else 1
            tags[a] = (group, lines, texts[0] if len(texts) > 1 and call in TWO_LINE else None, who)
        args.clear()
    return tags


def resident_tags(entry):
    pos = int(entry['id'].split(':')[1], 16)
    field = entry['slots'][0]
    group = marker.resident_group(field, pos)
    if not group:
        return None
    size = marker.WIDTHS[group]
    if pos == 0x8ba8c:
        size = 10
    elif pos == 0x8a92c:
        size = 8
    lines = entry['jp'].count('{lf}') + 1
    return group, size, lines


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def save(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')


def tracked(name):
    path = TEXT / f'{name}.tsv'
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding='utf8').splitlines()[1:]:
        key, en = line.split('\t', 1)
        out[key] = en
    return out


def annotate():
    cart = rom.NintendoDSRom.fromFile(str(ROOT / 'rom/hayate.nds'))
    scripts = {m.name[:-4]: spc.parse(m.unpack()) for m in nfp.members(cart.getFileByName('SPC.NFP'))
               if m.name.endswith('.SPC')}
    imported = 0
    for path in sorted(SCRIPT.glob('*.json')):
        name = path.stem
        doc = load(path)
        tags = spc_tags(scripts[name]) if name in scripts else {}
        english = tracked(name)
        for e in doc['entries']:
            pos = int(e['id'].split(':')[1], 16)
            for k in ('group', 'lines', 'dup', 'speaker'):
                e.pop(k, None)
            if name in scripts:
                if pos not in tags:
                    e.update(group='data', max=0, lines=1, speaker='')
                    continue
                group, lines, dup, who = tags[pos]
                e.update(group=group, max=marker.WIDTHS[group], lines=lines, speaker=who)
                if dup is not None:
                    e['dup'] = f'{name}:{dup:X}'
            elif name == 'ARM9':
                tag = resident_tags(e)
                if tag is None:
                    e.update(group='data', max=0, lines=1, speaker='')
                    continue
                e.update(group=tag[0], max=tag[1], lines=tag[2], speaker=tag[0])
            elif name == 'BANNER':
                e.update(group='banner', max=0, lines=3, speaker='banner')
            if not e.get('en') and english.get(e['id']):
                e['en'] = english[e['id']]
                imported += 1
        save(path, doc)
    print(f'annotated {len(list(SCRIPT.glob("*.json")))} banks, imported {imported} English lines')


def export():
    TEXT.mkdir(parents=True, exist_ok=True)
    total = 0
    for path in sorted(SCRIPT.glob('*.json')):
        rows = [(e['id'], e['en']) for e in load(path)['entries'] if e.get('en')]
        out = TEXT / f'{path.stem}.tsv'
        if not rows:
            out.unlink(missing_ok=True)
            continue
        for key, en in rows:
            if '\t' in en or '\n' in en:
                raise ValueError(f'{key}: tab or raw newline in English')
        out.write_text('id\ten\n' + ''.join(f'{k}\t{v}\n' for k, v in rows), encoding='utf8', newline='\n')
        total += len(rows)
    print(f'exported {total} English lines to {TEXT.relative_to(ROOT)}')


def dump(out):
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted(SCRIPT.glob('*.json')):
        lines = []
        last = None
        for e in load(path)['entries']:
            if e.get('group', 'data') == 'data':
                continue
            if e.get('dup') and e['dup'] == last:
                lines[-1] += e['jp']
                continue
            last = e['id']
            lines.append(f"{e['speaker']}: {e['jp']}")
        (out / f'{path.stem}.txt').write_text('\n'.join(lines) + '\n', encoding='utf8')


if __name__ == '__main__':
    check_rom.check()
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'annotate'
    {'annotate': annotate, 'export': export}.get(cmd, lambda: dump(Path(sys.argv[2])))()
