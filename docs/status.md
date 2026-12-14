# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, in progress. Phases 0–5 passed. On disk is the marker build (2026-12-14), SHA-1 `622d0a9ac1241053df4a7209275919d9c97aefdb`.
- **Done:** `tools/annotate.py` tags every script entry (group, max letters, lines, two-line box `dup`, speaker from the portrait code) and exports/imports the tracked English in `text/en/*.tsv` (script/*.json is gitignored). `tools/batches.py` adapted: `{lf}` = second line, `[blank]` = empty line of a two-line box, `…` one letter, `♪` two, honorifics kept. 108 batches in `work/tl/` (300 lines each, `split --size 4000`). Glossary, `docs/synopsis.md` (chapters with `scripts:`), `docs/style-reference.md`, `docs/translator-brief.md`, `docs/reviewer-brief.md`. `tools/review_batches.py` runs codex reviews per batch.
- **Workflow per batch:** translator agent -> `batches.py check bNNN` -> `tools/review_batches.py bNNN` (codex) -> fix Critical/Important (translator agent, report in `work/review/bNNN.md`, Minors to `work/review/bNNN.minor.txt`) -> `batches.py merge bNNN` -> `annotate.py export` -> commit `text/en`.
- **Graphics:** a graphics agent is building `tools/gfx.py` (extract/render/import for KPC, YCE, 3DG) with the main-menu pilot (`gfx/msel.tsv`), `tests/test_gfx.py`, `work/gfx/README.md` and `work/gfx/groups.tsv` (the split of the remaining rows of `docs/re/graphics.md`).
- **Phase 7 engine work found in phase 6:** a one-line MesHit/MesMon whose English has `{lf}` needs a second string operand inserted (call `29 <argc+1>` goes 02→03 and the following `31 0f 08`→`0c`); `[blank]` encodes as an empty line; `…` needs a 5-px Latin glyph (dots at columns 0, 2, 4); `♪` stays native SJIS 81F4 (break the pair stream there); drop a leading `c0004` from English and re-add the prefix. Watch pair capacity (3,878 pairs) and AYUM0050 size (94,320 bytes) and ARM9 resident bytes.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
