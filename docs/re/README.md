# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom.md](rom.md) | Prior work, header, FAT, space, NFP transform and LZ10 | Original layout verified, ETC and SPC relocated in marker build |
| [marker.md](marker.md) | Latin renderer, insertion, width gate and translation inventory | Verified on marker cold boots |
| [text.md](text.md) | SPC instructions, relocation, ARM9 pools, font trace and scene entry points | Verified structure, provisional runtime roles |
| [graphics.md](graphics.md) | Mapped backgrounds, sprite cells, 3D textures and original tour | Static survey complete, runtime variants need warps |
| [debug.md](debug.md) | Cold boots, linked script jumps, game-written save and message viewer | Original DeSmuME tests, retest after insertion |

Run `python -X utf8 tools/recon.py --check` from the repository root. Use `--dump` to write the unpacked assets under `work/`, then `python -X utf8 tools/survey.py` to recreate the contact sheets. The checks cover the original dump. They do not prove repacking, translation coverage or in-game fit.
