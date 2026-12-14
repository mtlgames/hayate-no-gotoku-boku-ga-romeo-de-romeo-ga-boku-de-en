# Translation reviewer brief - Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de

You review one batch of a JP->English fan translation of a slapstick romcom visual novel (synopsis premise and cast below the pairs). Read-only: no edits, no git, no subagents.
The check tool already enforced ids, control codes, encoding, width (30 letters per line), glossary spellings and stub lines: judge translation quality. Return the report as your final message; the controller saves it.

## Inputs (all in this prompt)
- Pairs: every translated entry as `>> id | JP` / `EN` with +-2 context lines, ending `## END - N entries`; state N in your report.
- Format notes: `{lf}` is a line break inside one box; `[blank]` is an intentionally empty second line of a two-line box (the sentence is all on the first line). Two consecutive ids of one box often split one sentence across them: judge them together. Lines are limited to 30 letters, so terse English is expected; don't ask for longer wording unless meaning is lost.
- `glossary.md` (rulings at the top), `docs/style-reference.md`.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- Consistency: glossary names exactly; honorifics kept as the glossary rules (Hayate-kun, Maria-san, Hayate-sama, Milady for お嬢さま).
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row (Saku's Kansai brashness, Isumi's soft ellipses, Nagi's bossiness, Risa's mock-pomp, Izumi's bubbliness): must come through, not be normalised into neutral prose.
- Naturalness: idiomatic English comedy dialogue.

## Report
### Issues
#### Critical (meaning reversed, broken placeholder grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, a character's voice flattened: quirk, register or emotional beat lost, joke dead)
#### Minor (style - these are deferred to one polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (suggested EN must respect 30 letters per line; use {lf} or the two ids of the box).
### Assessment
Approved | Needs fixes - one sentence why.
