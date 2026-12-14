# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract. Phases 0–3 passed. Last on-disk build is the phase 0 stub (2026-12-14).
- **Done:** `python -X utf8 -m pytest -q tests/test_identity.py` passed. The test compares the entire 64 MiB no-edit layout span by span and by SHA-1, rebuilding the FAT and all 11 NFP directories (1,716 entries). It retains stored payloads and padding by reference. It does not test recompression or relocation of edited members. See [ROM layout](re/rom.md) and [debug notes](re/debug.md) for earlier findings and 184 cold-boot states.
- **Next:** Extract text and prove byte roundtrips and range coverage. Start with `tools/recon.py`, `tools/spc.py` and [text.md](re/text.md). Preserve original CP932 byte pairs. Revisit the 197 graphics candidates at marker time. D1–D8 stand.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
