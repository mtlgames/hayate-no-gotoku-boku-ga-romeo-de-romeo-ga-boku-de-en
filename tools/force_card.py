"""QA only: a temporary copy of the build whose quiz intro always picks the bamboo card (TG_TBG_C01).

    python -X utf8 tools/force_card.py [--out work/qa/force_c.nds]

The game picks the clock card (B) or the bamboo card (C) with rand() & 1 (ARM9 02065320), and a warp state carries
a fixed seed, so tours kept showing one of them. Warp on this copy (savestates hold the ARM9 in RAM, so a state made
on the normal build would undo the patch). Never shipped.
"""
import argparse
import struct
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
AT, AND_R0_1, MOV_R0_1 = 0x65320, 0xE2000001, 0xE3A00001


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "work/qa/force_c.nds"))
    a = ap.parse_args()
    rom = ndspy.rom.NintendoDSRom.fromFile(ROOT / "build/hayate_en.nds")
    arm9 = bytearray(rom.arm9)
    if struct.unpack_from("<I", arm9, AT)[0] != AND_R0_1:
        raise SystemExit(f"ARM9 +{AT:X} is not the card pick (and r0, r0, #1)")
    struct.pack_into("<I", arm9, AT, MOV_R0_1)
    rom.arm9 = bytes(arm9)
    rom.saveToFile(a.out)
    print(a.out)


if __name__ == "__main__":
    main()
