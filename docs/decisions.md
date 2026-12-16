# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

All rulings below came from the owner's standing answers for unattended harness runs (2026-12-14).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-14 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer. |
| D2 | 2026-12-14 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist (Viz Media's Hayate the Combat Butler), else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-14 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-14 | Abbreviations | engine work first (default), abbreviate | Engine work first (skill default); abbreviate only as a flagged last resort. |
| D5 | 2026-12-14 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-14 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint without asking. |
| D7 | 2026-12-14 | Existing saves or savestates | user's saves, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-14 | Review agent for independent reviews | this agent, codex, opencode | codex (set by the harness, wins over any other setting). |
| D9 | 2026-12-14 | Story pass rounds (agent default, unattended) | re-review until clean; bounded rounds | Two rounds: every chapter part reviewed by codex, Critical/Important fixed, fixed parts reviewed again; findings of the second review are fixed and the part is marked `fixed` (qa_gate) without a third review, since codex reviews always surface new stylistic Importants. |
| D10 | 2026-12-14 | Name plates too narrow for full terms (agent default) | abbreviate, shorter word | 天の声 plate reads "Voice" (36 px plate); dialogue keeps "Voice of Heaven". |
| D11 | 2026-12-14 | Graphics with no legible text or unreadable tiny handwriting (agent default) | redraw guesses, keep | Kept as drawn. kept Japanese: event_art (orange symbols, stroke fragments and scribbles only). Also kept inside otherwise redrawn groups: bg_signs B_COMM_00 "Big Sale" banner (10 px on a gradient) and shop awnings, mng_boards tape tags 2 and 5 and the 3-glyph poster tagline, format-5 textures S_EVT000_01 #0-1, S_EVT001_01 #0, S_EVT001_02 #0, MINI_END01 #0 (encoder cannot write them). Also kept: OPT_BG002 and SV_BG002 (blurred faded ghosts of the options panel and save slots behind dialogs, nothing legible), B_COMM_06 mahjong tile faces (game symbols, as in the mahjong group), B_SCHO_05 classroom notices (a few px high). The per-image list, with every image that has no text, is `gfx/coverage.tsv` (checked by `tools/gfx_coverage.py`). Not covered by D11: the password glyph rain (PSW_BG001, PSW_3DC01-06) and the history backdrop logo (BACKBG2), both redrawn in English after the phase 6 review. Revisit in phase 8 if a zoomed shot shows them as readable Japanese. |
| D12 | 2026-12-15 | Release patch audit failed at 28.9 MB carried (agent default) | raise `--max-carry`, pack archives in place, trim the ROM | Pack archives so unchanged members keep their offsets (`tools/nfp.py`: an NFP member's key includes its offset, so a moved one is re-encrypted game data), and audit with `tools/patchaudit.py`, which drops only all-0xFF blocks (about 27 MB of blank cartridge padding). Limit stays 16 MB; the patch now carries 2.2 MB, of which under 10 KB is unchanged members that could not stay put. |
| D13 | 2026-12-17 | Publish v1.0? | publish on private repo, make repo public, don't publish | Publish the GitHub release `v1.0` (asset `hayate_EN_v1.0.zip`) and keep the repository private, per the owner's instruction. |
