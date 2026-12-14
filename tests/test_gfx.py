"""Round-trip tests for tools/gfx.py: extract then import without edits is byte-identical; edited pilot images survive."""
from pathlib import Path
import random
import sys

import numpy as np
import pytest
from ndspy import lz10
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / 'tools'))
import gfx  # noqa: E402

ROM = ROOT / 'rom/hayate.nds'
needs_rom = pytest.mark.skipif(not ROM.exists(), reason='original ROM not present')


@pytest.fixture(scope='module')
def cart():
    return gfx.Cart(ROM)


def test_lz10_roundtrip_and_size():
    rnd = random.Random(1)
    cases = [b'', b'a', b'ab' * 7, bytes(5000), bytes(rnd.randrange(4) for _ in range(9000)),
             bytes(rnd.randrange(256) for _ in range(3000)), b'abcabcabcabc' * 400]
    for data in cases:
        packed = gfx.lz10_compress(data)
        assert lz10.decompress(packed) == data
        assert len(packed) <= len(lz10.compress(data)) + 4


@needs_rom
def test_kpc_layout_is_canonical(cart):
    """Re-laying the stored parts of every NFP2D background reproduces the file byte for byte."""
    names = [n for n in cart.members('NFP2D.NFP') if n.endswith('.KPC')]
    assert len(names) > 100
    for name in names:
        d = cart.get('NFP2D.NFP', name)
        k = gfx.Kpc(d)
        assert k.layout(k.stored) == d, name


@needs_rom
def test_kpc_noedit_identical_and_recompress(cart):
    d = cart.get('NFP2D.NFP', 'MSEL_B01.KPC')
    img = gfx.decode('KPC', d, cart, 'MSEL_B01')[0]
    assert gfx.encode('KPC', d, {None: img.arr}, cart, 'MSEL_B01') == (d, [])
    k = gfx.Kpc(d)
    again = k.layout([gfx.pack_part(r, f) for r, f in zip(k.raw, k.flags)])
    k2 = gfx.Kpc(again)
    assert k2.raw == k.raw                      # same decompressed parts after our recompression
    assert len(again) <= len(d) + 64


@needs_rom
def test_yce_noedit_identical(cart):
    d = cart.get('NFP2D.NFP', 'MSEL_C01.YCE')
    imgs = gfx.decode('YCE', d, cart, 'MSEL_C01')
    assert len(imgs) == 6
    assert gfx.encode('YCE', d, {i.index: i.arr for i in imgs}, cart, 'MSEL_C01') == (d, [])


@needs_rom
def test_nce_decodes(cart):
    d = cart.get('NFP2D.NFP', 'BTR_DOKI.NCE')
    imgs = gfx.decode('NCE', d, cart, 'BTR_DOKI')
    assert imgs
    assert gfx.encode('NCE', d, {i.index: i.arr for i in imgs}, cart, 'BTR_DOKI') == (d, [])


@needs_rom
@pytest.mark.parametrize('stem', ['MSEL_3D101', 'MSEL_3D301', 'PSW_3D001'])
def test_3dg_noedit_identical(cart, stem):
    d = cart.get('NFP3D.NFP', stem + '.3DG')
    imgs = gfx.decode('3DG', d, cart, stem)
    assert imgs
    assert gfx.encode('3DG', d, {i.index: i.arr for i in imgs}, cart, stem) == (d, [])


@needs_rom
def test_extract_names_and_sidecars(cart, tmp_path):
    written, skipped = gfx.extract(cart, ['NFP2D.KPC:MSEL_B01', 'NFP2D.YCE:MSEL_C01', 'NFP3D.3DG:MSEL_3D10[12]'], tmp_path)
    assert set(written) >= {'NFP2D.KPC.MSEL_B01.png', 'NFP2D.YCE.MSEL_C01.5.png', 'NFP3D.3DG.MSEL_3D102.0.png'}
    assert not skipped
    im = Image.open(tmp_path / 'NFP2D.YCE.MSEL_C01.0.png')
    assert im.mode == 'P'
    assert (tmp_path / 'NFP2D.KPC.MSEL_B01.json').exists()
    # unedited PNGs import to nothing
    result = gfx.apply(cart, sorted(tmp_path.glob('*.png')))
    assert dict(result) == {} and not result.warnings


@needs_rom
def test_pilot_reimports_and_reextracts(cart):
    """The committed English menu images re-encode, and decoding the result gives back the same pixels."""
    pngs = sorted((ROOT / 'gfx/out/msel').glob('*.png'))
    assert len(pngs) == 21
    result = gfx.apply(cart, pngs)
    assert not result.warnings, result.warnings
    assert set(result) == {'NFP2D.NFP', 'NFP3D.NFP'}
    for png in pngs:
        arch, ext, stem, idx = gfx.parse_name(png)
        d = result[arch + '.NFP'].get(f'{stem}.{ext}')
        assert d is not None, png.name
        got = [i for i in gfx.decode(ext, d, cart, stem) if i.index == idx][0]
        assert np.array_equal(got.arr, np.array(Image.open(png))), png.name
        if ext == 'KPC':
            orig = gfx.Kpc(cart.get(arch + '.NFP', f'{stem}.{ext}'))
            new = gfx.Kpc(d)
            assert len(new.chars) == len(orig.chars)           # never more characters than the original
            assert np.array_equal(new.screen >> 12, orig.screen >> 12)   # every tile keeps its palette bank
            assert new.raw[2] == orig.raw[2]                   # palette untouched


def test_font_classes_load_and_fit():
    for cls in gfx.FONT_CLASSES:
        cov, base, cap = gfx.fit_text('Abc Gallery', cls, 60, 12, None, 1.0, 0, 0.5)
        assert (cov >= 0.5).any() and cap > 0


@needs_rom
def test_msel2_proof_rows_reimport(cart):
    pngs = sorted((ROOT / 'gfx/out/msel2').glob('*.png'))
    assert pngs
    result = gfx.apply(cart, pngs)
    assert not result.warnings, result.warnings
    for png in pngs:
        _, _, stem, idx = gfx.parse_name(png)
        d = result['NFP3D.NFP'][stem + '.3DG']
        got = [i for i in gfx.decode('3DG', d, cart, stem) if i.index == idx][0]
        assert np.array_equal(got.arr, np.array(Image.open(png)))


def test_clear_rect_rgb_paper_stays_in_tile_bank():
    pal = [(0, 0, 0)] * 32
    pal[1], pal[17], pal[18] = (250, 250, 250), (200, 200, 200), (228, 236, 250)
    img = type('I', (), {'rgb': pal})()
    arr = np.zeros((8, 16), np.uint8)
    banks = np.zeros((8, 16), np.uint8)
    banks[:, 8:] = 16
    gfx.clear_rect(arr, (0, 0, 16, 8), 'rgb:230,238,255', banks, img)
    assert (arr[:, :8] == 1).all() and (arr[:, 8:] == 18).all()


@needs_rom
def test_bamboo_card_reads_as_english_across_its_quads(cart, tmp_path):
    """The random intro card: seven textures on fixed quads must compose BUTLER / TIGER'S / DEN as committed."""
    import gfx_tiger

    gfx_tiger.title_chars(cart, tmp_path)          # raises if a letter fits no quad
    names = sorted(p.name for p in tmp_path.iterdir())
    assert len(names) == 7
    for name in names:
        committed = Image.open(gfx.ROOT / 'gfx/out/tiger' / name)
        assert np.array_equal(np.array(Image.open(tmp_path / name)), np.array(committed)), name


@needs_rom
def test_kpc_rejects_wrong_bank(cart):
    d = cart.get('NFP2D.NFP', 'MSEL_B01.KPC')
    arr = gfx.decode('KPC', d, cart, 'MSEL_B01')[0].arr.copy()
    arr[30, 30] = (arr[30, 30] + 16) % 160
    with pytest.raises(gfx.GfxError):
        gfx.encode('KPC', d, {None: arr}, cart, 'MSEL_B01')
