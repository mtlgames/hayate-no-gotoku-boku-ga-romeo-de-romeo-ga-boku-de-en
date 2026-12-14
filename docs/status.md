# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup passed). Last build: build.py stub copy of the dump (2026-12-14).
- **Done:** Phase 0: repo wired (`tools/check.py`, pre-commit hook, `rom.sha1` for `rom/hayate.nds`, sha1 4289f15565fd5d28a016773ff9e29c610f666412), DeSmuME QA fork qa-3 + armips + xdelta3 in `tools/`, `emu.py --selfcheck --mash-key a` ok on the original, doctor all PASS (phase 0 check is `python -X utf8 tools/doctor_check.py`, a shell-independent wrapper), guard canary blocked in session. `build.py` is a stub that copies the dump (phase 3 makes it unpack/repack). Decisions D1-D8 recorded.
- **Next:** Phase 1 recon: NitroFS file list (ndspy), text containers and encoding (Shift-JIS?), pointer formats, compression, font, graphics-text survey into `docs/re/`.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
