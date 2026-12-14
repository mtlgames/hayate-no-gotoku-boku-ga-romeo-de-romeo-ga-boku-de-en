# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool. Phases 0 and 1 passed. Last build is the phase 0 stub copy of the original (2026-12-14).
- **Done:** `python -X utf8 tools/recon.py --check` passed. See [RE index](re/README.md). All 11 NFP archives unpack, 104 SPCs parse, and the survey flags 197 graphics files including uncertain marks and variants. Codex reviewed the reconstructed sheets. Original DeSmuME proof runs are in `work/qa/{recon,glyph,literal,tour,later}`. The table is in `tbl/jp.tbl`. D1–D8 stand.
- **Next:** Build cold-boot warps and the string viewer. Start with the DEMO load at 0202F108 and the function table in [text.md](re/text.md). Include non-script screens, games, endings and credits. `work/states/{narrator,tour,later}.dst` are local observations only. Generate fresh states and shots with the phase 2 check. Revisit the static survey at marker time. Phase 3 still needs a byte-identical repack.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
