# Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de (NDS) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`). `python tools/skill.py` prints the skill folder; commands below use it as `"$(python tools/skill.py)"`. Read the skill before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py` -> build/hayate_en.nds (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py` (tests + `tools/phase7_check.py --no-shots`: strict lint and box gate on a clean extraction, fresh build and its ROM checks, ~2 min, needs the ROM; the pre-commit hook runs this; `git config core.hooksPath tools/hooks` once per clone)
- Smoke:    `python -X utf8 build.py && python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- States:   `python -X utf8 tools/debug_check.py` (scene_states.py regen, game save, viewer on original). Add `--rom build/hayate_en.nds` after changes. See [debug notes](docs/re/debug.md).
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hayate_en.nds --out work/qa/warp --sav work/saves/cold.dsv --script tools/debug/warp.lua --var "SCENE='HINA0013'" --frames 680 --sheet` (use the frames from `tools/debug/scenes.tsv`, never ask the user to play to a scene)
- Viewer:   `python -X utf8 tools/view_text.py --rom build/hayate_en.nds DEMO:DA NAGI00082:49FB` (see `--list` for ids)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/hayate.nds` (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: DeSmuME QA fork in `tools/desmume/` (release qa-3, https://github.com/mtlgames/desmume/releases/download/qa-3/desmume-qa-09e6f3ec-win64.zip; gitignored; settings in `tools/emu-config/`). Also `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0) via `fetch_emu.py`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews without subagents: `scripts/review_agent.py` with agent `codex`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Boot: the game opens on a narrator text box ("天の声") at ~frame 900; A advances it, Start does nothing there (selfcheck uses `--mash-key a`).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
