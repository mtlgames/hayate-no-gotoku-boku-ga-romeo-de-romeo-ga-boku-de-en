# Graphics brief - Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de (NDS)

You redraw Japanese text drawn as graphics (menus, name plates, dialogs, credits, signs) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the drawing yourself; do not dispatch subagents. Unattended run: decide with sensible defaults, nobody answers questions.
Files over ~4 KB: Read in parts (offset/limit); a whole-file Read returns a stub.

## Read first
1. `docs/gfx-howto.md` - the whole workflow with `tools/gfx.py` (extract, render, verify), TSV columns, font classes, pitfalls.
2. `gfx/groups.tsv` - your group's specs (`gfx.py extract` arguments), label class and image count; `docs/re/graphics.md` for what each screen is.
3. The pilot: `gfx/msel.tsv`, `gfx/msel2.tsv` and `gfx/out/msel*/`. Copy its approach; don't invent another one.
4. `glossary.md` (names and terms exactly; speaker plates use the glossary's English names, given name only as in dialogue) and `docs/fonts.md` (only fonts under `fonts/`).
5. `$SKILL/references/graphics.md` §Edit and re-import, §Lettering, §When the text is a texture (`$SKILL` = output of `python tools/skill.py`).

## You may write only
- `gfx/<group>.tsv`, `gfx/out/<group>/`, and `tools/gfx_<group>.py` if the shared generator can't do something. Don't edit `tools/gfx.py`, `build.py`, `tools/marker*.py`, `tools/batches.py`, `glossary.md`, `fonts/` or another group's files; don't run the build or commit. Scratch files go in `work/gfx/<group>/`.

## Style
- Per label class, the pilot's font, size and fill. Full words: condense (`xscale`) or use the narrow font before abbreviating; if it still won't fit, report the shortest wording you'd accept.
- Match the original's colour, outline or glow and position; inpaint over artwork, don't clear it to a flat colour.
- Keep the series logo artwork only where it is the Japanese title logo with no official English version; otherwise translate (Hayate the Combat Butler).
- An image with no Japanese text (numbers, art only) needs no row; list it in your report as "no text".

## Check every image, offline
- `python -X utf8 $SKILL/scripts/sheet.py EN.png --compare JP.png --zoom 3 --out work/gfx/<group>/cmp.png` and read it: every letter readable, nothing left of the Japanese.
- `python -X utf8 tools/gfx.py verify gfx/<group>.tsv` (rectcover per image) exits 0.
- Re-import sanity: `python -X utf8 -c "import sys; sys.path.append('tools'); import gfx; print(gfx.__doc__[:0])"` is not needed; instead run `python -X utf8 -m pytest -q tests/test_gfx.py` once at the end (must still pass).

## Report (your final message, at most 20 lines)
Per group: rows done, images with no text, rows not done and why, new terms (`JP<TAB>EN`), shared-code changes you need.
