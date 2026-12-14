"""Split story-pass chapter files into reviewer-sized parts at script boundaries.

    python -X utf8 tools/story_split.py [--src work/qa/story/chapters] [--out work/qa/story/parts] [--max 1300]

Each chapter file from `batches.py chapters` is a list of `>> ID | speaker | JP` + `   EN` pairs. A part holds whole
scripts (the ID before ':') and at most --max entries unless one script alone is longer. Parts are named
`<chapter>_pNN.txt`; a chapter that fits stays one part (`_p01`). Only changed parts are rewritten; stale ones are
removed.
Exits 1 if any entry that needs English (batches.py's rule, by id: not group data, Japanese in the JP) has an empty
English line (a batch not merged yet). --script names the script folder those ids are read from.
"""
import argparse
import sys
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parent.parent


def eligible(script):
    """Ids whose JP needs English: the batch tool's rule, so data operands and centring copies are not counted."""
    batches.SCRIPT = script
    batches._KEY.clear()
    return {k for k, e in batches.index().items()
            if e.get('group') != 'data' and batches.JAPANESE.search(batches.TOKEN.sub('', e.get('jp') or ''))}


def entries(text):
    """Yield (script, block) for each entry; block keeps its lines."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('>> '):
            block = [line]
            i += 1
            while i < len(lines) and not lines[i].startswith('>> ') and not lines[i].startswith('## END'):
                block.append(lines[i])
                i += 1
            script = line[3:].split(':', 1)[0].strip()
            yield script, block
        else:
            i += 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='work/qa/story/chapters')
    ap.add_argument('--out', default='work/qa/story/parts')
    ap.add_argument('--max', type=int, default=1300)
    ap.add_argument('--script', default='script')
    a = ap.parse_args(argv)
    src, out = ROOT / a.src, ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    need = eligible(ROOT / a.script)
    keep = set()
    empty = []
    for chap in sorted(src.glob('*.txt')):
        scripts = []
        for script, block in entries(chap.read_text(encoding='utf-8')):
            key = block[0][3:].split('|', 1)[0].strip()
            if (len(block) < 2 or not block[1].strip()) and key in need:
                empty.append(key)
            if not scripts or scripts[-1][0] != script:
                scripts.append((script, []))
            scripts[-1][1].append(block)
        parts, cur = [], []
        for script, blocks in scripts:
            if cur and sum(len(b) for _, b in cur) + len(blocks) > a.max:
                parts.append(cur)
                cur = []
            cur.append((script, blocks))
        if cur:
            parts.append(cur)
        for n, part in enumerate(parts, 1):
            names = [s for s, _ in part]
            count = sum(len(b) for _, b in part)
            head = (f'## {chap.stem} part {n}/{len(parts)}: scripts {names[0]}..{names[-1]}, {count} entries\n'
                    f'## Story order within the chapter; branches and choices may follow each other.\n')
            body = '\n'.join('\n'.join(blk) for _, bl in part for blk in bl)
            text = head + body + f'\n## END - {count} entries\n'
            path = out / f'{chap.stem}_p{n:02d}.txt'
            keep.add(path.name)
            if not path.exists() or path.read_text(encoding='utf-8') != text:
                path.write_text(text, encoding='utf-8')  # unchanged parts keep their mtime (story_review.py)
        print(f'{chap.stem}: {len(parts)} parts')
    for old in out.glob('*.txt'):
        if old.name not in keep:
            old.unlink()
    if empty:
        print(f'{len(empty)} entries without English: {empty[:8]}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
