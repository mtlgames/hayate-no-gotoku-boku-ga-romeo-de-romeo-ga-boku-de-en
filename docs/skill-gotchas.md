# Skill gotchas

- `references/platform-nds.md` — NFP2.0 can have 24-byte directory records encoded with a header seed. Changing the member offset also changes its payload seed, even when the payload itself is unchanged.
- `references/graphics.md` — Hayate ECNY sprite offsets use 32-byte units. A 64-byte stride from another game's reader breaks multi-part sprites.
- `references/platform-nds.md` — ndspy 4.2.0 needs color.prepareLUTs() and packed color words for texture rendering. Shared palette offsets can yield empty palettes, so read their TEX0 offsets directly.
- `references/pipeline.md` — CP932 accepts FBFC and FBE8 but re-encodes their characters as EEE0 and EECC. Preserve exact byte keys in the source table.
- `references/emulator-qa.md` — The DeSmuME fork rounds memory.writedword down to a four-byte boundary. Write unaligned SPC branch operands a byte at a time.
- `references/emulator-qa.md` — DeSmuME uses a shared Battery directory without --sav. Supply a zero-byte .dsv to get a private fresh cart per run, especially for parallel save and load tests.
- `references/emulator-qa.md` — KEYS is the DeSmuME driver's key map. A --var named KEYS breaks input. L.press queues behind any existing route and L.shot needs the .png extension.
- `references/emulator-qa.md` — Concurrent DeSmuME QA runs can exit 4294967295 without final.png, including before the Lua log opens. Retry that process exit with a fresh boot and keep both the state and smoke checks.
- `references/platform-nds.md` — Hayate adds spacing to NFTR advance. An advance of 11 gives a 12-pixel pitch in dialogue and 14 in GameOver. At 12 the last pair clips beside a portrait.
- `references/pipeline.md` — A 105,616-byte SPC in Hayate silently falls back to intermission. A nonblank smoke frame alone passes this failure. Check the first ID on the largest bank.
- references/translation.md §Story pass: a chapter of a visual novel runs to 400 KB; split it into ~1,300-entry parts at script boundaries (tools/story_split.py) so one reviewer can read it, and rewrite only changed parts so their mtimes keep earlier verdicts valid.
- scripts/qa_gate.py: read_verdicts keeps a verdict file's first-seen mtime by content, so after a first `init` (which stamps every part "changed now") re-running `verdict` on an unchanged report does not make it current; write a new verdict file instead.
- assets/batches.py merge: refuses to replace existing English without --overwrite; review and story fixes need it.
- Claude Code Edit/Write strip a trailing space in a TSV cell; batches.py check demands the JP row's trailing space in the English, so translators needed a scratch script for those rows.
- scripts/review_agent.py (codex): ~1 in 10 batch reports used "##"/"###" level headings, so a fixed "#### Critical" parser counted nothing; parse heading level loosely.
