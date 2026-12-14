"""tools/phase6_check.py tracked_text: the phase 6 check judges the tracked English, not the ignored script/ JSON.

A deleted text/en row (a missing translation) and a changed but valid translation (text the story reviewers never
saw) must both fail it.
"""
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / 'tools'))
import phase6_check  # noqa: E402

needs = pytest.mark.skipif(not (ROOT / 'rom/hayate.nds').exists() or not (ROOT / 'work/qa/story/manifest.tsv').exists(),
                           reason='original ROM or story manifest not present')


def edited(tmp_path, bank, key, new):
    """A copy of text/en with row `key` of bank replaced by `new` (None deletes it)."""
    text = tmp_path / 'en'
    shutil.copytree(ROOT / 'text/en', text)
    path = text / f'{bank}.tsv'
    lines = path.read_text(encoding='utf8').splitlines(keepends=True)
    hit = [n for n, line in enumerate(lines) if line.split('\t', 1)[0] == key]
    assert hit, key
    if new is None:
        del lines[hit[0]]
    else:
        lines[hit[0]] = f'{key}\t{new}\n'
    path.write_text(''.join(lines), encoding='utf8', newline='\n')
    return text


@needs
def test_deleted_row_fails(tmp_path):
    bad = phase6_check.tracked_text(edited(tmp_path, 'PROLOGUE', 'PROLOGUE:126', None))
    assert any('PROLOGUE:126' in p and 'no English' in p for p in bad), bad
    assert any('differs from the reviewed text' in p for p in bad), bad


@needs
def test_changed_valid_row_fails(tmp_path):
    bad = phase6_check.tracked_text(edited(tmp_path, 'PROLOGUE', 'PROLOGUE:126', 'Okay.'))
    assert not any(p.startswith('lint') for p in bad), bad
    assert any('differs from the reviewed text' in p for p in bad), bad
