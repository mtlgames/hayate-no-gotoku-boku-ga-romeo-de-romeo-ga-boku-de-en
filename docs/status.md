# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate. Phases 0–5 passed. On disk is the marker build (2026-12-14), SHA-1 `622d0a9ac1241053df4a7209275919d9c97aefdb`.
- **Done:** `python -X utf8 tools/marker_check.py` passed 24 cold boots, printable ASCII and pixel proofs for 22 groups. See [marker notes](re/marker.md), [box budgets](boxes.tsv) and [debug notes](re/debug.md). Four tests passed.
- **Next:** Use the [original banks](re/text.md#local-extraction) with the marker classifications for 32,888 in-game strings plus six banner titles. Build the batch and review workflow, translate and redraw the [graphics inventory](re/graphics.md). D1–D8 stand. The marker TSV has expanded format tokens. Preserve the originals from the JSON banks. Monitor AYUM0050 and ARM9 byte totals separately from line fit.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
