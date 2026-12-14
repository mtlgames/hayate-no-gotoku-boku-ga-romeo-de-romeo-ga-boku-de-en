# Visual-QA reviewer brief - Hayate the Combat Butler: I'm Romeo and Romeo Is Me (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare against the original Japanese twin (right side of an EN|JP pair). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom carefully into every Yes/No prompt, selection box, menu row, name plate, credits card, and dialogue box.

## Judge
An `issue` is any of:
- Japanese still visible where English belongs (dialogue, choices, menus, name plates, banners, credits, tutorials, minigame UI, signs that were in scope);
- text overflowing a box, clipped by a frame, portrait, scrollbar, or screen edge;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble, a bad-ending caption;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout defects: a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view (gallery CG/voice/costume, extras, shop) with no opened entry on the sheet when that sheet is meant to show the detail view;
- a name or term that differs from `glossary.md` (note D10: the narrator's narrow nameplate and options voice cell read "Voice", while dialogue uses "Voice of Heaven"; thugs' boss plate reads "Boss").

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a scene still loading or carrying the opening stage backdrop after a debug warp (e.g., `nagi_end` backdrop when warped directly);
- anything identical in the original's sheet;
- kept-as-drawn items per decision D11: event CG orange sound-effect scribbles (`event_art`), mahjong tile faces (`B_COMM_06` / tile pips), tiny unreadable classroom notices (`B_SCHO_05`), tiny 10 px shop awnings/banners (`B_COMM_00`), blurred faded ghost panels behind dialogs (`OPT_BG002`, `SV_BG002`), and tiny 3-glyph tape tags on minigame posters;
- retained native punctuation/numbers (`…`, `？？？`, `？？？？？`, `Ｐｔｓ.`, `ＲＩＧＨＴ/ＬＥＦＴ/ＴＵＲＮ`, `ＧＯＯＤ！`, `ＢＯＯ！！`) and developer-only `BUTLER` status if identical in the original;
- lowercase `"pathos"` on the Load, Intermission, and Costumes HUD (original English artwork untouched from the Japanese ROM);
- `"Event CG"` on Gallery category tabs/headers (narrow UI tab for `イベントＣＧ`; the `"computer graphics"` glossary rule applies to dialogue prose `ＣＧ`);
- fixed 3-line `%s` unlock templates (`%s / %s / added!`) and two-line dialogue boxes whose second line is 6+ characters (`"fiction."`, `"Milady…!!"`, `"really…!!"`);
- an odd-length centred row in the pair-encoded 12 px font sitting ~3–6 px left of geometric centre (caused by the single trailing space padding an odd-length pair; even-length rows centre within 1 px);
- tiny distant poster lettering on the full-screen `hamster` tile (`ui_07`), which is inspected at 4× zoom in `tour_hamster_poster`;
- the game's copyright/broadcast marks (`©` / publisher logos) that are unchanged in the original.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
