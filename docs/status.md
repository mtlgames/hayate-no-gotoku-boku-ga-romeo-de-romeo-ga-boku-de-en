# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build. Phases 0–4 passed. Last on-disk build is the phase 0 stub (2026-12-14).
- **Done:** `python -X utf8 -m pytest -q tests/test_extract.py` passed against the original. 106 local JSON banks contain 32,915 candidates and 19,276 data operands. Regenerate missing banks with `python -X utf8 tools/extract.py`. See [extraction](re/text.md#local-extraction), [ROM layout](re/rom.md) and [debug notes](re/debug.md) for limits and 184 cold-boot states.
- **Next:** Measure live font advances and box limits, verify which candidates display, and check the 197 graphics candidates. The identity test covers stored members only; edited members still need relocation and recompression tests. D1–D8 stand.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
