# Redrawing graphics text with tools/gfx.py

One group = one TSV `gfx/<group>.tsv` and its images `gfx/out/<group>/`. Groups share no source file (`groups.tsv`),
so any number can run in parallel. Never edit `tools/gfx.py`, `build.py`, `tools/marker*.py`, the fonts or `glossary.md`;
ask for a helper (new paper mode, font class) in your report instead. Unpacked ROM members are read straight from
`rom/hayate.nds`; no `work/unpack` needed.

## Do one group (all from the repo root, `python -X utf8`)

1. `python -X utf8 tools/gfx.py extract "NFP2D.KPC:MSEL_B01" "NFP2D.YCE:MSEL_C01" --out work/gfx/src` (specs from the
   `specs` column of `gfx/groups.tsv`; globs and `[1-6]` classes work). Writes `ARCHIVE.EXT.STEM[.INDEX].png`
   (indexed, real palette) plus a `.json` sidecar (size, bpp, format, per-tile banks, sprite parts). Read the PNGs
   (zoom with `$SKILL/scripts/sheet.py --zoom 3`) and read the Japanese. Names, terms: `glossary.md`; ask for new terms.
2. Find each text's rectangle: print `rowwise` runs of non-paper pixels, or dump indices; the clear rect must cover the
   whole Japanese (dakuten, tails, outline, glow). `tools/gfx.py verify` checks this.
3. Write `gfx/<group>.tsv` (tab separated, `#` lines ignored, first non-comment line = header, extra columns allowed).
4. `python -X utf8 tools/gfx.py render gfx/<group>.tsv --out gfx/out/<group>`; an error means the text does not fit
   or spills outside the clear rects (the message says by how much).
5. `python -X utf8 tools/gfx.py verify gfx/<group>.tsv --out gfx/out/<group>` (rectcover per image; exit 0 needed;
   "joins art" lines are only warnings: a frame or bullet touches the rect, look once).
6. Look at every image: `python -X utf8 $SKILL/scripts/sheet.py EN.png --compare JP.png --zoom 3 --out work/gfx/scratch/x.png`.
7. Dry-run the import: `python -X utf8 tools/gfx.py check gfx/out/<group>/*.png` (prints member sizes and warnings;
   a warning about a shared tile/texel means another image changed as a side effect: report it).

TSV columns (all text in English, `\n` = line break):

| column | meaning |
|---|---|
| `group` `stem` `index` | `NFP2D.KPC` + `MSEL_B01` + empty (KPC); `NFP2D.YCE` + `MSEL_C01` + cell number; `NFP3D.3DG` + stem + texture number |
| `clear` | clear rects `x,y,w,h` joined by `;` (image pixels). Text is typeset inside the first rect unless `box` is set |
| `paper` | what the cleared pixels become: an index; `transparent` (3DG/YCE, the commonest transparent texel); `left right up down` (repeat the line next to the rect); `row:Y` (copy row Y across; for vertical gradient bands); `col:X`; `src:NFP2D.KPC:OTHER` (nearest colour from another image of the same size). One value, or one per rect joined by `;` |
| `text` `font` `size` | English; font class (below) or a file name in `fonts/`; empty size = largest that fits the rect |
| `ink` `outline` `shadow` | colour of fill / 1 px outline (`owidth` = width) / drop shadow. A number, or `#rrggbb` = nearest legal palette entry (3DG palettes differ per texture, so use `#` there). 4bpp KPC colours are NIBBLES 0-15: each tile uses its own bank, the same nibble gives that bank's colour |
| `align` | `l` `c` `r`, optionally followed by `t` `m` `b` (default `cm`; `m` centres the capital height, so baselines agree between rows) |
| `xscale` | horizontal squeeze (0.8 = condensed); `track` extra letter pixels; `dx` `dy` nudge; `thr` ink threshold (0.5; lower = bolder); `box` = typeset area `x,y,w,h` if not the first rect |
| alpha textures (3DG format 1/6) | `soft=1` (default) adds a half-alpha outer ring; `blur` (px) + `alpha` (0-1) draw a soft silhouette in `ink` instead of lettering: use for the black shadow textures |

Alpha textures: the PNG pixel is the raw texel (format 1 = alpha<<5 | colour 0-31, format 6 = alpha<<3 | colour 0-7);
`ink`/`outline` are the colour part, alpha is added by the tool. A transparent texel is any value with alpha 0.

Coverage: every image a group's stems cover (KPC screen, YCE/NCE cell, 3DG texture) needs `gfx/out/<group>/<image>.png`
(TSV render or a `tools/gfx_<group>.py` helper) or a row in `gfx/coverage.tsv` (`notext`, or `kept` naming the ruling).
`python -X utf8 tools/gfx_coverage.py --todo` lists the images that have neither; the phase 6 check fails on any.

## Font classes (tools/gfx.py `FONT_CLASSES`, files in fonts/, listed in docs/fonts.md)

- `button`: M PLUS Rounded 1c Bold (OFL), menu commands, buttons, plates; pilot used size 15, xscale 0.8, white ink and a
  1 px coloured outline: it reads like the original outlined lettering and survives the squeeze.
- `header`: same file; screen titles ("Menu" at size 15, one nibble of the header blue, no outline).
- `caption`: Liberation Sans Bold; for 8-11 px notes. Not exercised yet: judge it on the real art and ask for another if
  it clogs.
Glyphs are rendered 4x and thresholded, so there is no antialiasing. Use the same size/xscale for one label class (all
six commands share 15 / 0.8); shorten the translation or squeeze rather than shrinking one label.

## Pitfalls found in the pilot

- **KPC (4bpp) text tiles use banks 3 and 8** in B01 and the paper tiles bank 1; nibble 15 is white in all, 13 is
  near-white, 1 is the outline blue. Never write an index outside the tile's bank (import raises).
- **Import may not add tiles**: it dedupes (flips included) and reuses freed characters; "needs more tiles" means the
  new art is busier than the original, simplify. Palette untouched; a KPC shrinks when English is simpler.
- **YCE strips have vertical colour bands** behind the text: use `row:Y` of a clean row, not a flat index. Cells share
  tiles only when the file says so; import warns if an unedited cell changed.
- **3DG palettes differ per texture** (white is index 27 in one, 28 in the next): always use `#rrggbb`.
- **Which art is live?** On a cold boot the menu shows `MSEL_3D3xx/3D4xx` (group `msel2`: texture 2 label, texture 3
  blurred shadow), not the pilot's 3D1xx/3D2xx; B01's text lies under those polygons. Confirm every group in the
  emulator (below) before calling a row done; the pilot rows are the proven pattern, not proof of visibility.
- Format 5 (compressed 4x4) 3DG textures cannot be redrawn (5 in the ROM: `S_EVT000_01`#0-1, `S_EVT001_01`#0,
  `S_EVT001_02`#0, `MINI_END01`#0); format 7 does not occur.
- A part of an art may be overlaid on top of the image you edited (menu polygons, sprites at runtime). A blank pilot
  in a screenshot is not a failure of the tool: warp to the right state and selection first.
- Text spilling outside `clear` raises, so rects must include room for the outline (and glow/shadow).
- `rectcover` "joins art" is normal where a frame, bullet or portrait touches the rect.

## In-game proof (agents do not run this; the main thread does)

```
python -X utf8 work/gfx/mkrom.py work/gfx/test.nds gfx/out/msel gfx/out/msel2   # gfx.apply once, marker.install per archive
python -X utf8 $SKILL/scripts/emu.py build/test.nds --out work/gfx/qa --sav work/saves/cold.dsv --script tools/debug/warp.lua --var "SCENE='contents'" --frames 700 --sheet
```
Cold save shows the first command selected; `work/saves/slot01.dsv` (copy it first) shows all six with the last selected.
The pilot proof (header "Menu" and "New Game" with its shadow) is in `work/gfx/qa_msel4/final.png`.

## Library (build integration)

`gfx.apply(cart, pngs)` -> `{ "NFP2D.NFP": {"MSEL_B01.KPC": bytes, ...}, "NFP3D.NFP": {...} }` with `.warnings`; only
changed members are returned, unpacked. Pass every group's PNGs in ONE call (a member edited by two calls loses the
first). Feed each archive dict to `marker.install(image, cart, archive, members)` (it rebuilds with `nfp.rebuild`).
`gfx.lz10_compress` is smaller than ndspy's and VRAM-safe; `nfp.rebuild` still uses `ndspy.lz10` for members that are
LZ10 at archive level (YCE/3DG flags 3), so those grow a little.
