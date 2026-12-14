"""tools/gfx_coverage.py: a surveyed image with neither an output nor a coverage row fails the phase 6 check."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / 'tools'))
import gfx  # noqa: E402
import gfx_coverage as cov  # noqa: E402

ROM = ROOT / 'rom/hayate.nds'
needs_rom = pytest.mark.skipif(not ROM.exists(), reason='original ROM not present')


def test_problems_synthetic():
    expected = {'g': {'A.KPC.X', 'A.YCE.Y.0', 'A.YCE.Y.1'}}
    outs = {'g': {'A.KPC.X', 'A.YCE.Y.0'}}
    manifest = {'A.YCE.Y.1': ('notext', 'star')}
    assert cov.problems(expected, outs, manifest) == []
    assert any('A.YCE.Y.1' in p for p in cov.problems(expected, outs, {}))           # neither output nor row
    assert any('A.KPC.X' in p for p in cov.problems(expected, {'g': {'A.YCE.Y.0'}}, manifest))
    both = cov.problems(expected, {'g': expected['g']}, manifest)                    # output and row: stale row
    assert any('has an output' in p for p in both)
    stray = cov.problems(expected, {'g': outs['g'] | {'A.KPC.Z'}}, manifest)
    assert any('not a surveyed image of the group' in p for p in stray)
    unknown = cov.problems(expected, outs, {**manifest, 'B.KPC.Q': ('kept', 'x')})
    assert any('B.KPC.Q' in p for p in unknown)


def test_manifest_rows_are_well_formed():
    rows = cov.read_manifest()
    assert rows, 'gfx/coverage.tsv is missing or empty'
    assert all(d in cov.DISPOSITIONS and note for d, note in rows.values())


@pytest.fixture(scope='module')
def real():
    groups = cov.read_groups()
    return groups, cov.surveyed(gfx.Cart(ROM), groups), cov.outputs(groups), cov.read_manifest()


@needs_rom
def test_repo_is_covered(real):
    groups, expected, outs, manifest = real
    assert cov.problems(expected, outs, manifest) == []


@needs_rom
@pytest.mark.parametrize('group,image', [
    ('title_alt', 'NFP2D.KPC.BACKBG2'),                 # helper output (tools/gfx_title.py --alt)
    ('password', 'NFP2D.KPC.PSW_BG001'),                # helper output (tools/gfx_password.py)
    ('password', 'NFP3D.3DG.PSW_3DC03.2'),
    ('credits', 'NFP2D.YCE.STFR_CE003.0'),              # TSV render
])
def test_removing_one_image_fails(real, group, image):
    groups, expected, outs, manifest = real
    assert image in outs[group]
    cut = {**outs, group: outs[group] - {image}}
    bad = cov.problems(expected, cut, manifest)
    assert len(bad) == 1 and image in bad[0]


@needs_rom
def test_every_populated_group_fails_without_any_one_image(real):
    groups, expected, outs, manifest = real
    for g, names in outs.items():
        for name in sorted(names)[:1] + sorted(names)[-1:]:
            cut = {**outs, g: names - {name}}
            assert cov.problems(expected, cut, manifest), f'{g}: removing {name} went unnoticed'
