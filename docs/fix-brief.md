# Review-fix brief

You apply an independent reviewer's findings to translated batches. Read `docs/translator-brief.md` first (format, 30-letter lines, `{lf}`, `[blank]`, voices) and `glossary.md`. Files over ~4 KB: Read in parts (offset/limit). Do all work yourself; no subagents.

For each batch named in your dispatch:
1. Read `work/review/<batch>.md` (the review) and the matching rows of `work/tl/<batch>.out.tsv` (Grep the ids; read `work/tl/<batch>.tsv` for the Japanese and neighbours).
2. Every **Critical** and **Important** finding: fix the English in `work/tl/<batch>.out.tsv` with your file-edit tool (keep every row and the id order; edit inside the English column). If you judge a finding wrong after reading the Japanese, keep the line and note `REJECTED: id - why`. A finding naming two ids (a two-line box, `id/id2` or `id1/id2`) changes both rows. A review id may be written without the bank prefix; match it to the batch row.
3. Every **Minor** finding: do not change the line; append one line per finding to `work/review/<batch>.minor.txt` as `- [ ] <full id> - <note, with the suggested EN>`.
4. Apply `glossary.md` §Decisions from earlier batches to this batch: Grep its JP forms in `work/tl/<batch>.tsv` and make the English match (e.g. 天の声 = Voice of Heaven).
5. Run `python -X utf8 tools/batches.py check <batch>` until it prints `<batch>: OK`.

Report (only this, at most 10 lines): per batch `fixed N, rejected M, minors K`, then any `REJECTED:` lines.
