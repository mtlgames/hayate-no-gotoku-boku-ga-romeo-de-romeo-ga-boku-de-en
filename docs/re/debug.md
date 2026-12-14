# Cold-boot debug tools

## Reproduce

Run `python -X utf8 tools/debug_check.py` from the repo root. It verifies rom.sha1, makes an in-game save, runs the skill's `scene_states.py regen` over [scenes.tsv](../../tools/debug/scenes.tsv) and checks the viewer. The wrapper supplies a private battery file to each emu.py process. Every scene starts from reset. Nothing depends on existing user saves or states. Use `--jobs 2` on a busy desktop. Use `--rom build/hayate_en.nds` to regenerate after a build. Do not run two copies against the same files.

- The three TSV fields are the scene name, a hex RAM byte comparison and the frame count. Outputs are `work/states/<scene>.dst`, a matching PNG, and `work/states/_run/<scene>/log.txt`. A failed row is a failure even if a state from an earlier run still exists.
- For a single warp, use the AGENTS.md command with the row's frame count. For `load_slot`, `delete_prompt` and `load_game`, pass `--sav work/saves/intermission.dsv`. For the rest use `--sav work/saves/cold.dsv`. The wrapper regenerates both. The game writes the slot from intermission via Save, File 01. The next A reaches the overwrite prompt. A separate boot loads File 01, returns to intermission and starts NAGI0001. No edited save or external fixture is involved.
- Uppercase story names are SPC stems. `ZDEBUG` opens the heroine selector. `choices` and `retro` open both selection styles. `BUTLER` enters the tiger quiz. `arcade1` through `arcade5` select the five modes behind the minigame board. `bad_<stem>[_N]` selects the Nth ScrEnd preceding the requested GameOver, default 1. `bad` is the separate developer example in ZMINIGAME. The other endings use scene names such as `nagi_end`, `isum_normal` and `add2_end4`.
- Use `--script tools/debug/trace.lua` alongside the warp to trace mode changes. Set `--var BASE=0x238D114 --var COUNT=4 --var INTERVAL=30` for the child task, `--var DUMP=600` for a RAM dump or `--var HOOK=0x2037420 --debugger` for MesHit arguments.

## Verified on the original

Addresses are ARM9 bus addresses in hex. The dispatch routine at 0202ECDC switches on the halfword at task +28 (0238D090). After INIT, the first time this is 1 and the mode at 0209C914 is 3, the next frame selects the demo. At that boundary warp.lua can select a different mode. Mode 4 uses the stem in 0209C8A8. The normal loader starts that script, then the dispatcher waits at state 0D with the mode changed to 5. Menus have different wait states. The child callback is at 0238D120 and the child's step at 0238D114. Modes 20–24 decimal share a handler and keep the selected mode at 0238D144.

0222BFB8 holds the loaded SPC filename. 020A4BFC points to the VM at 0222BF6C. Its first word points to the current script descriptor, whose +28 points to its linked CODE. VM +8 is the byte offset of the executing operation. A nested BUTLER question uses different code from its parent. During a dialogue wait, CODE + offset starts with 80 and the resolved MesHit address 02037420. The script gate checks the full parent filename and the active handler in addition to the TSV flag.

To enter a minigame or ending, the warp finds a linked handler by occurrence, writes opcode 11 after the first MesHit's 80, 2A and 31 instructions, then presses A until control transfers. The destination is relative to the start of CODE. This keeps initialization and the selected event's argument setup. It does not replay earlier choices, character movements or scene art. In particular, the Nagi ending can retain the opening stage backdrop. Review the full transitions in phase 8. The card error warp supplies a failure result in the running card task. Gallery and bonus warps set unlock bits in RAM.

## Message viewer

`python -X utf8 tools/view_text.py --list` prints an id, a numeric coverage id in hex and the bytes. SPC ids use the original stem and literal opcode offset, e.g. `DEMO:DA`. ARM9 ids use the original target offset, e.g. `ARM9:8B12C`. Supply several ids on one command line to show them in order, or repeat an id. Use `--hold 300` for longer strings. The catalog includes resource operands for inspection. It is not a translation inventory.

The viewer runs with the interpreter. It hooks MesHit, redirects the first text argument to unused later DEMO code and points the second at the terminator. It loops to the argument sequence following MesInfo. Each page must produce a game read at the buffer and a `pageNNNNN.png` in `work/qa/view/` (the check uses `work/qa/viewer/`). The queue maps the `TEXT` log numbers back to ids. Rebuilds must preserve SPC literal order and ARM9 pointer fields for this lookup to stay valid. Check menu formats, substitutions, line fit, native speaker art and choices in their real contexts. The viewer does not simulate them.

The state gate covers listed entry points and checks for nonblank frames. It does not judge the artwork, test every decision, exhaust every quiz outcome or prove text coverage.
