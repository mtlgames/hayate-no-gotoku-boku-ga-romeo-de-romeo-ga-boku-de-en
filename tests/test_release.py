"""The release patch gate and the archive packing that keeps the patch free of the game's own data."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import nfp  # noqa: E402
import patchaudit  # noqa: E402


def test_padding_blocks_do_not_count_as_carried(tmp_path):
    built = tmp_path / "rom.nds"
    built.write_bytes(b"\xff" * 512 + b"\xff" * 511 + b"A" + b"B" * 512)
    assert patchaudit.without_padding([512, 512, 512], built, 512) == [0, 512, 512]


def test_lz10_round_trips_and_never_uses_distance_one():
    from ndspy import lz10

    data = bytes(64) + b"abcabcabcabd" * 20 + bytes(range(256))
    packed = nfp.lz10_compress(data)
    assert lz10.decompress(packed) == data
    out, p = 0, 4
    while out < len(data):
        flags = packed[p]
        p += 1
        for bit in range(8):
            if out >= len(data):
                break
            if flags & (0x80 >> bit):
                assert ((packed[p] & 15) << 8 | packed[p + 1]) + 1 >= 2
                out, p = out + (packed[p] >> 4) + 3, p + 2
            else:
                out, p = out + 1, p + 1
