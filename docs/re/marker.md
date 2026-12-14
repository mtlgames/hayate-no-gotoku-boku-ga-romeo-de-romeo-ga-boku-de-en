# English marker build

Run `python -X utf8 tools/marker_check.py` from the root. It builds from the verified original, cold-boots 24 times and checks rendered pixels before calling the skill's `boxes.py`. Evidence is local in `work/qa/marker/`. The marker build is for development only.

## Inventory for phase 6

Use `script_rows`, `resident_group` and `METRICS` in `tools/marker.py` with the original banks. The local `text.tsv` lists stable source IDs and measured groups. Each bracketed four-digit hex number is its zero-based data row, excluding the comment header. Use the original banks for source spelling, line breaks, control prefixes and format tokens.

* 32,104 SPC text operands. Keep the 19,268 ASCII and empty operands plus two WATEREFF Printf diagnostics unchanged. Keep the 15 c0004 prefixes outside the pair encoder. Each MesHit or MesMon string is one row. Preserve the number of arguments and translate consecutive rows together. Face classification tracks the preceding MesInfo, MesFace or MesName in file order. Branches may enter with another face. Both limits are 30.
* 784 ARM9 texts. Ten additional pointers measure copies of lines for centring. Regenerate them from the translated parent, including the suffix after the two %s lines at 8BD10. Keep the full-width spacing token at 8A880 and the eight password buttons and eight comparison sequences intact. The nine individual kanji at 8C094–8C0B4 belong to the voice list. The 25 labels referenced from 87C70–87DF0 are additional costume gallery entries.
* Six DS banner slots are external to the game renderer. The build writes distinct UTF-16LE test titles and refreshes the version 1 banner CRC. Use the original 254-byte limit and test the eventual titles in a launcher. These slots have no in-game box.
* The speaker plates, tutorial cards and other baked text remain in the [graphics survey](graphics.md). The width gate checks one or more examples of every in-game group. It does not play every branch or judge graphics.

## Measured renderer

The command reader at 0203D65C skips ordinary ASCII and handles C, S, T and lowercase variants specially. The marker uses two printable ASCII letters per double-byte Shift-JIS code. The existing 12-pixel NFTR draws them. `latin.Pairs` has 3,878 positions in contiguous CMAP blocks after reserving pairs encountered in ARM9 strings. The test build uses 337. Rebuild the map and both text pools together. Do not mix untranslated Japanese prose with reassigned glyphs. Numeric substitutions retain native full-width digits. Restore controls and %s as raw bytes. Pad an odd final half with a space only at a line end.

The [box table](../boxes.tsv) gives tested safe budgets in Latin letters, including spaces. The 11×11 tile has one blank column between two five-pixel letters. Width and advance both read 11. The 0203DA7C path measures the pair and adds one. The pitch on screen is 12 pixels per pair except for 14 on the black GameOver screen. The 30-letter portrait proof starts at x61 and the final pair at x229. With advance 12 the last pair started at x243 and clipped. A 30-letter retro choice collided with the cursor. The 24-letter test starts at x58. The unlock dialog clips at 34 and passes at 32. The dialogue cursor stays below both lines. The torture queue draws all printable ASCII and double spaces across four viewer pages. No 8-pixel font patch was needed for the measured routes.

## Storage and limits

The SPC rewriter relocates literals, branch and switch destinations, FUNC references and section lengths. CODE excluding its six-byte preamble aligns to four bytes. Rebuilt NFP directories use new CRC seeds for changed offsets and standard LZ10. The marker appends ETC and SPC in FF padding on 512-byte boundaries and updates the FAT, used size and header CRC. ARM9 relocation uses only vacated text and its zero alignment padding. It does not expand resident memory.

Most script IDs fill the line to its measured limit. AYUM0050 returned to intermission at 105,616 bytes. It displays its opening marker at 92,400 bytes with 16-letter probes after offset 300 hex. The build uses the original maximum of 94,320 bytes as a conservative guard. The precise runtime cutoff is unknown. If English exceeds this, investigate the VM heap or split the bank before shortening dialogue. Most gallery voice probes use 12 letters for resident space, with the visible first page at 32. Check aggregate ARM9 space separately from line width. The gallery formats rows through a 64-byte stack buffer at 0204B520 and clothing labels through a 32-byte buffer at 0205D6B8.

To rerun selected probes on an existing build use `python -X utf8 tools/marker_check.py quiz:3650 retro:710`. No-argument execution is the gate. The quiz warp enters TOEND and advances the child script to the shuffled list. The paid and monologue warps jump from the first message. The unlock probes advance the password task to its success handler with result 0 or 10. These are RAM-only shortcuts. The retail input paths still need final QA.
