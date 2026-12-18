# Hayate the Combat Butler! I'm Romeo and Romeo Is Me: English translation

Unofficial English fan translation of **Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de** (Nintendo DS, Konami,
2007): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Screenshots

<p>
  <img src="docs/screenshots/01-dialogue.png" alt="Dialogue" width="49%">
  <img src="docs/screenshots/02-title-menu.png" alt="Title menu" width="49%">
  <img src="docs/screenshots/03-minigame.png" alt="Minigame" width="49%">
  <img src="docs/screenshots/04-options.png" alt="Options" width="49%">
</p>

## Translation status

| Part | Status |
|---|---|
| Dialogue and choices (all routes, bonus scenarios) | Translated |
| Menus, butler quiz, mini-games, system messages | Translated |
| Title screens, buttons, signs and other text in graphics | Translated (a few decorative scribbles and far signs left as drawn) |
| Ending credits | Translated |
| Voice acting and songs | Left in Japanese |

Tested in DeSmuME (headless QA build), not on real hardware. Known issues: see [Issues](../../issues).

## Base ROM

Game code `YH5J`, 67,108,864 bytes, CRC32 `52B51F3E`, MD5 `92457eec51a6de53fe45d69506112017`,
SHA-1 `4289f15565fd5d28a016773ff9e29c610f666412`. The build refuses any other dump.

## What's here

| Path | What it is |
|---|---|
| `text/en/` | The English script. Translation fixes go here. |
| `gfx/` | Redrawn graphics and their text tables. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+, the packages the build imports (`pip install ndspy pillow pytest`) and your own dump of the
Japanese game.

```sh
git clone https://github.com/mtlgames/hayate-no-gotoku-boku-ga-romeo-de-romeo-ga-boku-de-en
cd hayate-no-gotoku-boku-ga-romeo-de-romeo-ga-boku-de-en
# copy your dump to rom/hayate.nds
python -X utf8 build.py          # -> build/hayate_en.nds
python -X utf8 tools/check.py    # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese game and its text are the property of Konami and the
original rights holders. *Hayate the Combat Butler!* is by Kenjiro Hata (Shogakukan). This project is not affiliated
with any of them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
