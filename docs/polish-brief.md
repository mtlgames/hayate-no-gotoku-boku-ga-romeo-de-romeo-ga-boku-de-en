# Polish brief

You resolve reviewers' Minor findings in the translated batches. Read `docs/translator-brief.md` (format, 30-letter
lines, `{lf}`, `[blank]`, voices) and `glossary.md` first. Files over ~4 KB: Read in parts (offset/limit). Do all
work yourself; no subagents.

Your dispatch names a worklist `work/polish/wK.txt`: `P<line>\t<batches>\t<finding>` (the finding starts with the row
id or id range, then the problem and often a suggested EN).

For each item, in order:
1. Find the row: `work/tl/<batch>.out.tsv` holds the English, `work/tl/<batch>.tsv` the Japanese (Grep the id, `-C 2`
   for context). If the listed batch does not have it, Grep `work/tl/` for the id.
2. Decide against the Japanese. Fix it when the finding is right: use the suggestion or write better. Keep the line
   when the finding is wrong, only a matter of taste with no gain, already fixed, or the fix would not fit 30 letters
   or would break a running gag used elsewhere. Check the line as it is now: earlier fix rounds changed many rows.
3. Edit only the English column of `work/tl/<batch>.out.tsv` with your file-edit tool (keep every row, id order and
   tab; a two-line box changes both rows). Rows that are not in any batch: verdict `kept` with note `not in batch`.
4. After each batch, run `python -X utf8 tools/batches.py check <batch>` until it prints `<batch>: OK`.

Rules that settle common findings: a box with a doubled ellipsis (`……`) is one `…` in English; full-width digits
become ASCII digits; names and terms follow `glossary.md`; no abbreviations.

Write `work/polish/wK.result.txt` with the Write tool, one line per worklist item and nothing else:
`P<line>\tapplied` or `P<line>\tkept\t<reason, at most 8 words>` (real tabs). Write it in pieces if you like (rewrite
the whole file each time), so a reset loses little.

Report (at most 6 lines): items, applied, kept, batches touched, anything you could not resolve.
