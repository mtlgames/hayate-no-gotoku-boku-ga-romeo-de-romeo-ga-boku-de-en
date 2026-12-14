# Translator brief - Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de (NDS, 2009)

You translate part of the Japanese script of this Hayate the Combat Butler visual novel into English for a fan patch. It is a slapstick school romcom: butler Hayate is cast opposite a heroine in the school play, and the player is a "voice" steering his choices, so he keeps blurting things and breaking the fourth wall.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit, about 100 lines per Read); a whole read of a big file comes back as a stub.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match this voice.
2. `glossary.md` - rulings, style rules and binding names; `build/terms_<batch>.txt` lists the rows this batch uses.
3. `docs/synopsis.md` - read the Premise, Cast and the chapter your batch's banks belong to (bank = the part of the id before the colon). Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>group<TAB>limit<TAB>Japanese`, one row per screen line, in story order.
- speaker: who is talking (portrait owner); `narrator` = no portrait (narration or an off-screen voice); `choice` / `quiz` = the player's options; `ending` = bad-ending card; `voice`, `costume` ... = menu labels.
- limit `30x2` = up to two lines of 30 letters, separated by `{lf}`; `30x1` = exactly one line of 30. Letters include spaces and punctuation; `…` counts 1, `♪` counts 2.
- **Two-line boxes:** two consecutive rows marked `dialogue 1/2` and `dialogue 2/2` (or `narrator 1/2` ...), each limit `30x1`: line one and line two of one box. Translate them as ONE utterance spread over the two rows; each row max 30. If the English fits on one line, put it in the first row and write `[blank]` as the second row's English.
- **One-line boxes** (`30x2`): one row; if the English needs two lines, write `first line{lf}second line`.
- Rows for `choice` (34x1), `quiz`, menu groups are one line, no `{lf}`.
- `c0004` at the start of a JP line is a color code: leave it out of the English (the build keeps it).
- `%s` is a name or number the game fills in: copy it, nothing glued after it.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Printable ASCII plus `…` and `♪` only: straight quotes, no em dashes (use `--` sparingly; it costs two letters), no full-width characters.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints 0 problems.
Dry-run a line with `python -X utf8 tools/batches.py fit "text{lf}more" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke still lands (no translator notes). This is comedy: punchy, natural English beats literal.
- 30 letters is tight. Prefer short words and contractions ("I'm", "can't"); drop filler, not meaning. Never abbreviate names or terms.
- Keep the speaker audible (voice table in docs/style-reference.md). A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Honorifics kept (Hayate-kun, Maria-san, Hayate-sama, Sanzenin-chan); Western name order; お嬢さま = Milady.
- Punctuation: 「」 -> "...", ……… -> …, ！？ -> !?, ～ -> ~ only for sing-song speech, full-width digits -> ASCII.
- Bad-ending cards: "<Punny Title> End".
- When a line can't fit without losing meaning, keep the meaning as best you can within the limit and report `LONG: id`.

- In a two-line box the glossary and honorific checks look at the whole box: a name may sit on either row, wherever the English reads best.
- Lessons from reviews: ellipsis-only and cut-off lines still carry the speaker's voice; Japanese wordplay must be swapped for an English joke that lands, not explained; keep politeness shifts (Hayate polite, Nagi blunt) visible.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this, at most 15 lines)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
