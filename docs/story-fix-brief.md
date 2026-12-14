# Story-fix brief

You apply story-pass findings (a reviewer read a whole chapter part in story order) to the translated batches. Read
`docs/translator-brief.md` first (format, 30-letter lines, `{lf}`, `[blank]`, voices) and `glossary.md`. Files over
~4 KB: Read in parts (offset/limit). Do all work yourself; no subagents.

For each part named in your dispatch:
1. Read `work/qa/story/reports/<part>.md`. Only its **Critical** and **Important** findings are yours (Minors are
   already filed in `docs/polish.md`; leave them).
2. For each finding, find the row: `grep -l "^<ID>	" work/tl/b*.tsv` gives the batch (the id is `BANK:HEX`; a finding
   may give a range or omit the bank: match it). Read the row and its neighbours in `work/tl/<batch>.tsv` (Japanese)
   and `work/tl/<batch>.out.tsv` (English); the part file `work/qa/story/parts/<part>.txt` shows the story context.
3. Fix the English in `work/tl/<batch>.out.tsv` with your file-edit tool (keep every row and the id order; edit inside
   the English column; a two-line box changes both rows). If you judge a finding wrong after reading the Japanese and
   context, keep the line and note `REJECTED: id - why`. If the id is in no batch file (rows without kana such as
   `………` or digits stay native), note `NOT IN BATCH: id - wanted EN`.
4. Run `python -X utf8 tools/batches.py check <batch>` for every batch you touched until it prints `<batch>: OK`.

Report (only this, at most 12 lines): per part `fixed N, rejected M`, the batches you touched, then any `REJECTED:`
and `NOT IN BATCH:` lines.
