# Bugs

Playtest findings and their outcome. Ticked = fixed or ruled.

## Agent playtests, 2026-12-14 (build from commit 0c15ed9; prologue/menus, all six routes, bonus and quiz)

Fixed:

- [x] Title "Press Start": dark squares, a pale tile and a green blob around the logo. `tools/gfx_title.py` quantised each tile to its old palette bank; it now picks the best bank per tile.
- [x] Quiz intro card (`TG_TBG_B01`) still Japanese. Never surveyed; added to `gfx/groups.tsv` and redrawn. Episode number corrected to 8810.
- [x] Password screen OK/Back/restart buttons and direction glyphs Japanese (found by the unsurveyed-image sweep that followed). Added to the survey and redrawn.
- [x] Credits, options values, locked gallery thumbnails, quiz end card: small captions with dropped strokes ("Hayale", "Planhing"). `tools/gfx.py` now renders captions with 1-bit hinting.
- [x] Costume unlock hints did not read as hints ("If I press the A Button?").
- [x] Wording: zapping system, vampire ad-lib, "today~.", comma before "…so", "Hoi!", NAGI0005 tense and full stop.
- [x] Punctuation-only lines (`…？`, `……`) drew full-width and spaced: 604 lines given Latin forms (`tools/punct_en.py`).

Ruled, no change:

- [x] Locked choice prices "１００Ｐｔｓ．" are full-width: the game prints the digits full-width and the suffix matches them (`script/keep_jp.txt`).
- [x] "Voice" plate cut off above the paper-plane prompt: the original cuts 天の声 the same way (compared on the original ROM).
- [x] Cursor "stuck" on a locked choice: down works once the menu has settled; the playtester pressed before it did (re-checked, the cursor reaches the open option).
- [x] Japanese faintly behind the delete-save popup: the blurred ghost art `SV_BG002`, kept by D11.
- [x] "-san" on Paris in the play: honorifics are kept (D1); the Japanese says パリスさん.
- [x] System Voice value "Voice": matches the in-game name plate (D10).
- [x] "Milady" for Nagi in MARI0041: the Japanese says お嬢さま there.
- [x] MARI0010 "Nothing but \"Princess\" is the same" and "Wh-no": reworded.
- [x] Clear-data prompt asks twice: so does the original.
- [x] Tutorial heading and "Now you try!" reach the screen edge: inside the image, not clipped.

## Found after the playtests, 2026-12-15

- [x] The quiz's second intro card (bamboo, `TG_TBG_C01`) read "ED BUT / N ER'S LER": the English pieces sat on the
  Japanese right-to-left quads, white on white. The game picks this card or the clock card at random, and every tour
  had drawn the clock card. `tools/gfx_tiger.py` `title_chars` now lays out BUTLER / TIGER'S / DEN across the quads;
  checked in game with `tools/force_card.py`.
- [x] Speaker plate あくりょう read "Giant Ghost"; now "Evil Spirit" (glossary).
- [x] Credits "Production Support" heading sat 16 px left of the lines under it.
- [x] Story re-review: the maid's slip in `ADD0000` now reads "a guy like me to…?" (the tell is the male pronoun 僕;
  "your butler" gave the job away), and Hayate no longer says why Hinagiku called before she does (`BUTLERQS1`).
- [x] Story re-review, no change: `PROLOGUE1:6D15` (１００％) and the Mecha-Fish cries in `MARI0080` look empty to the
  reviewer but show their original full-width text in game (`script/keep_jp.txt`).
