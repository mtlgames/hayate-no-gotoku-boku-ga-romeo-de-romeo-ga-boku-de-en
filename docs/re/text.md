# Script, resident text and fonts

Unless otherwise stated offsets are hexadecimal from the start of the **unpacked file**. ARM9 offsets add 02000000 for RAM or 4000 for the ROM. All binary words are little-endian. Evidence comes from `python -X utf8 tools/recon.py --check`, ARM9 disassembly and original DeSmuME runs. The check parses every script and validates the pointer relationships below.

## SPC.NFP

**Verified range.** Every one of the 104 *.SPC files has the same structure. CODE payloads total 2,902,460 bytes. The largest member is AYUM0050.SPC at 94,320 bytes. `tools/spc.py` returns the file offsets of each literal opcode and function argument and the positions and destinations of branch words. SCRINI.SET instead starts SINI/SFUN and names Hakukou and WaterEff, then NVAR and SVAR. Keep it as configuration.

| Offset | Meaning |
|---|---|
| 00, 04 | SCRP and u32 length from 08 through the end of TERM. Member length rounds up to 16. |
| 08, 0C | CODE and u32 payload length C. |
| 10, 12 | 00 04, then a u32 value. Its meaning is unconfirmed. |
| 16 | First instruction, ending with 8F and zero to three zero bytes before FUNC. |
| 10+C, 14+C | FUNC and payload length F. |
| 18+C | Repeated NUL-terminated ASCII function name, then a list of u32 references ending with zero. One final zero byte terminates the section. |
| 18+C+F | TERM. Retain all subsequent alignment bytes. |

**Verified encoding.** 51,374 inline literals, including 32,106 non-ASCII occurrences (27,693 unique byte sequences). These are candidates, not a count of dialogue lines. Empty strings, file stems, resource IDs and script names are common, and the remaining ASCII-only operands all use letters, digits, underscore, period or hyphen. Keep references intact. The screen reads horizontally. Use Windows Shift-JIS (CP932), NUL-terminated. `tbl/jp.tbl` gives the observed source byte pairs and single bytes, plus `00={end}` and `0A={lf}`. The table records original byte spellings. It is not a list of all characters the font can draw.

- A literal at P is opcode 10, a u16 length L **including NUL**, then L bytes from P+3. All 51,374 are followed by opcode 22, one byte and u32 **P − 0x13**. Thus the latter word points at the text relative to 0x16. For the first narrator line P=DA, L=1D, data at DD, word C7. The second P=102. They read 「このゲームは、いわずと知れた」「執事格闘アクションもの。」 on the original boot screen.
- 22 00 is followed by 28 00 in 51,347 cases. 22 01 has 25 cases with 28 01 and two with 78 80 in ADD2000 and ADD3000. Never consume a fixed trailer past 22.
- Branch words in 11, 12 and 15 are relative to **0x16**. All 1,530, 248 and 738 destinations respectively land on instruction boundaries. FUNC references instead use **0x10** as base. All 59,093 name references (98 different functions) point to opcode 29. E.g. DEMO's MesHit at 126 has reference 116. A change of literal length must relocate all three reference types and both lengths C and SCRP. No relocation has been applied yet.
- Preserve the two noncanonical pairs FBFC and FBE8 in ISUM0061.SPC at opcode 5C0E. Python's normal CP932 encoder changes them to EEE0 and EECC. This is the sole literal where a naive CP932 roundtrip changes bytes.
- Keep ASCII prefix `c0004` intact in the 15 menu strings (e.g. HINA0011 at 2EA4). **Guess** that it sets a color, one command letter and four digits. No other such prefix appears. Keep four embedded ASCII spaces and WATEREFF's `OBJロード` line feed. ASCII %s substitutions and LF also occur in ARM9. Do not add new control letters until tested.

**Operand byte counts verified by the complete linear walk** in `spc.parse`. Opcodes here are hex, counts decimal. Instruction semantics other than the observed references are provisional.

| Bytes after opcode | Opcodes or layout |
|---|---|
| 0 | 8F stop |
| 1 | 28 2A 54 58 59 5A 5B 5C 5D 79 |
| 2 | 20 30 50 52 72 73 78 |
| 4 | 11 29 32 3A 80 81 |
| 5 | 12 21 22 31 33 37 39 |
| 2 + L | 10, length and string as above |
| 2 + 8×N | 15, one byte then count N, then N pairs of u32 case and u32 destination |

11 uses a single target word. 12 uses a byte then the target word. 29 takes a u32. Typical calls have 29, then 80 or 81 with a zero word, then 2A. Distinguish script operations from printed control sequences.

## Runtime proof and warp leads

**Verified by RAM and watches.** At idle frame 930 DEMO.SPC was at 0225AB64. The active copy starts at 0222C008 with the bytes from file offset 0x16. The structure beginning at 0222BFB8 has the filename, archive, length 1FF8 and code pointer at +28. Text copies also occur at 020ABA4B and 020BF880. Use `watch.lua` with `--debugger --var WATCH_MODE=[[read]] --var WATCH_LO=0x222C0CD --var WATCH_HI=0x222C0E9 --frames 500`. At frame 334, 020316E8 and 020316EC read the length, then 0201870C, 0203D954, 0203D964 and 02014920 read the literal starting at 0222C0CF. Frame 47 includes earlier loader reads. The source and active copy have different bases.

**Verified static addresses, warp still untested.** The boot path at 0202F108 loads the DEMO stem at 02089458 through literal 0202F7B8, sets R1 to R4+64 and calls 02035EA0 at 0202F110. Try redirecting R0 there for a cold-boot warp and check actual display and loaded name. INIT and PROLOGUE are at 02089450 and 02089468. ZDEBUG, ZMINIMAP, ZMINIGAME, ZEFFECT, BUSTTEST, SAMPLE and TEST_FACE exist, but names alone do not establish a working debug menu.

ARM9 has (name address, routine address) pairs at [0208A2F4,0208A69C). Useful entries are ScrSta 02038840, ScrEnd 020388D8, MesName 02037500, MesWinLoc 0203749C, MesHit 02037420, MesInfo 02037528, AddSelectNon 02037778, Select 02037794 and ScriptFileSet 0203783C. These are candidates for the phase 2 viewer. Use the nameplate sprite survey for the speaker, not the literal preceding a message.

## ARM9 pools

**Verified by aligned absolute 32-bit references.** `recon.arm_strings` returns (pointer field offset, target offset, bytes before NUL). There are 811 distinct referenced addresses. These are sparse envelopes, not contiguous replacement areas. The code and resource tables between strings are live.

| ARM9 interval, end exclusive | Count | Contents |
|---|---:|---|
| 8A880–8AA93 | 11 | Full-width space, points warnings, %s format, names and unknown label |
| 8B12C–8BD39 | 22 | History and skip help, outfits, bonus scenario titles, gallery unlock messages and duplicate lines |
| 8C094–9281B | 758 | Character and costume labels, individual kanji, voice lines, system and unused voice labels. References from 870E8 through 88AD8 interleave with other data. |
| 92F64–93509 | 16 | Direction and button glyphs, password sequences |
| 949F0–94A31 | 4 | Full-width RIGHT, LEFT and TURN, combined and separate |

Example pointer ARM9+5F718 holds 0208BD10, the two-%s unlock message. Preserve both %s and both line feeds. **Guess** that the eight long input sequences are comparison data. Do not translate those as prose or break password input. Resolve display versus logic with marker tests. The scanner excludes unaligned, computed and pure ASCII addresses. It does not rule out text generated by code. Also handle the [DS banner](rom.md).

## Local extraction

`python -X utf8 tools/extract.py` writes missing `script/*.json` banks only. These local files contain source text; keep translations separately by stable ID when sharing changes. Use `--out` for a fresh comparison or `--lang` for another target field. `entries` feeds translation batches; `data` holds 19,268 ASCII SPC operands (including 1,062 empty strings) and eight suspected password sequences. Review those classifications at marker time. `max: 0` means unmeasured. The banner limit is bytes before the UTF-16LE NUL. `{lf}` stands for a line feed. Keep `c0004` intact.

IDs use hexadecimal viewer offsets (SPC opcode, ARM9 target, or banner slot). `slots` holds decimal pointer field offsets in the same file, empty for fixed titles. The SPC word is at P + 6 + payload bytes excluding NUL. Do not use it as an absolute pointer.

**Verified** by `tests/test_extract.py` on a fresh dump: independent literal framing covers 826,638 bytes with terminators, ARM9 covers 14,998 non-overlapping bytes with terminators, and six full title slots cover 1,536 bytes including padding. All re-encode from JSON, including FBFC/FBE8. No three-kana runs outside these spans in SPC or ARM9. The unaligned ARM9 scan found eight apparent interior addresses: Thumb `21xx 0209` sequences at 198B4, 199F0, 96D30, 96D38 and 98CA2, crossed ARM instructions at 6C74A, and mirrored numeric table patterns at 837D6 and 84A70. None are relocation slots.

The separate four-kana and cast-name sweep of unpacked files found repeated or sequential binary patterns in graphics and sound, no further clear text bank. This coverage cannot rule out short unreferenced labels, generated strings, ASCII-only UI or lettering in pictures. Recheck in live screens.

## Font

**Verified.** ETC.NFP/M2_12FNT.NFT is a Nitro RTFN. The glyph block PLGC is at 2C, cells from 3C are 11×11 at 1 bpp, 16 bytes per glyph, default advance 12. HDWC at 1B2CC has width data. PAMC mapping blocks start at 20458. For range type 0 use first glyph plus character minus range start. Type 1 uses a u16 lookup per code. Read CP932 pairs as a big-endian character number before mapping.

The loaded RTFN starts at 02266100. The first kana range maps 829F to glyph D1, so 82B1 (こ) uses E3 at 02266F6C. In a debugger cold boot with `watch.lua`, read range 02266140–022813CB, frame 373 hits this exact address at PC 020310C4. Nearby PCs 02031134 and 020311BC read more glyph bytes. The final 。 starts at 0226615C on frame 422. `work/qa/glyph/log.txt` records the trace. The earlier frame 17 and 268 copy loops are not draw proof.

**Unconfirmed uses.** M2_8FNT.NFT is also resident (PLGC at 022883AC), with 7×7 cells. _M2_12FNT.NFT and M2_12UTF.NFT are separate alternatives. Do not infer the main font from those filenames. The speaker names are baked sprites. Measure live advances, width limits and the 8-pixel path before deciding how to insert English.
