# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build. Phases 0–2 passed. Last build is the phase 0 stub copy of the original (2026-12-14).
- **Done:** `python -X utf8 tools/debug_check.py` exited 0 on the original. All 184 cold boots produced a state and proof PNG in `work/states/`, including the six main endings, 27 story GameOver sites, alternate exits, games, menus and credits. The game wrote and reloaded File 01. Three viewer pages passed in `work/qa/viewer/`. See [debug notes](re/debug.md) for usage and limits. Warps skip earlier transitions and can retain earlier art. These checks do not prove translated text fit, every branch or graphics coverage.
- **Next:** Build a byte-identical unpack/repack test. Start with [ROM layout](re/rom.md), `tools/nfp.py`, `tools/recon.py` and the skill's identity instructions. All 11 archives unpack and 104 SPCs parse. Preserve the original CP932 byte pairs in [text.md](re/text.md). Revisit the 197 graphics candidates at marker time. D1–D8 stand.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/` not checked by hand (unattended run; headless input works). Not blocking.
