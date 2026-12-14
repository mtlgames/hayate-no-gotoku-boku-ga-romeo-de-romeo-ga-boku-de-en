# Skill gotchas

- `references/platform-nds.md` — NFP2.0 can have 24-byte directory records encoded with a header seed. Changing the member offset also changes its payload seed, even when the payload itself is unchanged.
- `references/graphics.md` — Hayate ECNY sprite offsets use 32-byte units. A 64-byte stride from another game's reader breaks multi-part sprites.
- `references/platform-nds.md` — ndspy 4.2.0 needs color.prepareLUTs() and packed color words for texture rendering. Shared palette offsets can yield empty palettes, so read their TEX0 offsets directly.
- `references/pipeline.md` — CP932 accepts FBFC and FBE8 but re-encodes their characters as EEE0 and EECC. Preserve exact byte keys in the source table.
