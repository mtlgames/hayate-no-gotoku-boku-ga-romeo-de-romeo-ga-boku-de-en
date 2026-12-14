# Graphics text survey

**Verified static inventory.** The original has 858 image files. The mapped survey covers 2,233 images across 361 KPC maps, 1,416 YCE cells, five NCE cells, two BMPs and 449 3DG textures. Run `python -X utf8 tools/recon.py --dump` and `python -X utf8 tools/survey.py` from the root with ndspy, NumPy and Pillow. The labelled sheets and `work/survey/index.tsv` give the archive, file, zero-based cell, x, y, width and height. The sheets are local QA data. Codex reviewed all groups through `review_agent.py`. The original reviews are in `work/review-{bg,ui,sprite,extra}.txt`. The tables below include the uncertain cases.

**How to read the tables.** Group `BG.KPC` means `BG.NFP/<stem>.KPC`. A bracket range matches one digit, * matches every suffix. Apply a row to all its variants, including disabled and dimmed artwork. KPC is a background, YCE and NCE are sprite cells, 3DG is a texture. Cell numbers follow the rendered order. A question mark marks **guesses** about tiny or ambiguous marks. The exact layer, runtime use and scene assignment are guesses until confirmed in the emulator. No exemption from D5 is assumed for unused art, alternate logos or gallery thumbnails.

## Startup, menus, history and choices

| Group | Stems | Screen and elements |
|---|---|---|
| `NFP2D.KPC` | `TIT_BG01` | Boot copyright holders and broadcast credits. |
| `NFP2D.KPC` | `CARDERROR CARDERROR2` | Card read and write errors with reinsertion instructions. |
| `NFP2D.KPC` | `TITLE_0 RTIT_BG00[45]` | Title wordmark and game subtitle, separate and composited copies. |
| `NFP3D.3DG` | `RTIT_3D001` | Title and subtitle texture 0. |
| `NFP2D.KPC` | `CTIT_BG00[124]` | Alternate title, miniature logos, hurry and watch-demo choices. |
| `NFP2D.KPC` | `WHF_BG0[123]` | Event demo, DS header, logo, subtitle, launch date and on-sale cards. |
| `NFP2D.KPC` | `BACKBG2 BACKBG3 BACKINTS` | Repeated series logo, history emblem and bottom-right logo. |
| `NFP2D.KPC` | `MSEL_B01 MSEL_BG00[12]` | Contents header and six options from new game through resume last save. |
| `NFP2D.YCE` | `MSEL_C01` | Six corresponding menu strips 0–5. |
| `NFP3D.3DG` | `MSEL_3D[12]0[1-6]` | Blue and orange menu labels, texture 0 in each. |
| `NFP3D.3DG` | `MSEL_3D[34]0[1-6]` | Bilingual menu variants, texture 2 in each. Check English captions against actual commands. |
| `NFP2D.YCE` | `MESNAME MESNAME1 MESNAME2` | Dialogue speaker strips 0–61, both directions, swapped identities and blue, red and gray versions. |
| `NFP2D.YCE` | `MESNAME_A MESNAME1_A MESNAME2_A` | Extra speakers 0–29 in each color, including the group, relatives, students and unidentified speakers. |
| `NFP2D.YCE` | `EFOBJ_CE09` | Choice heading せんたくし, cell 0. |
| `NFP2D.YCE` | `EFOBJ_CE06 EFOBJ_CE08` | Question and progressive ellipsis bubbles 0 and 1–3. Punctuation check. |
| `NFP2D.KPC` | `EFWIP_BG01` | Transition wait notice. |

## Options, saves and extra scenarios

| Group | Stems | Screen and elements |
|---|---|---|
| `NFP2D.KPC` | `OPT_BG00[12]` | Options, speed, scrolling, costume, voice and reset settings. Check faded copy in 002. |
| `NFP2D.YCE` | `OPT_CE001` | Headings and controls 0–12, disabled 14–18, system voice characters 19–35. |
| `NFP2D.YCE` | `OPT_CE002` | Reset, confirmation, progress, failure, completion and yes/no 0–8. |
| `NFP2D.KPC` | `SV_BG00[234]` | Faint slot lettering in 002 and both saving / power warnings. |
| `NFP2D.YCE` | `SV_CE001` | Confirmations 0–12, yes/no, delete, overwrite, save, load, errors, exit and clear data. |
| `NFP2D.YCE` | `SV_CE002` | File, date and progress 0–3 and 5, rate and slot actions 17–23, time, missing/corrupt data and writing notices 28–32. |
| `NFP2D.YCE` | `SV_CE005` | Save names, bonus and Hayate 0–7 and 12. Check stars 8–11 for status meaning. |
| `NFP2D.KPC` | `SSEL_BG00[12] SADD_BG001` | Handwritten additional scenario title, selection header and add instructions. |
| `NFP2D.YCE` | `SADD_CE001` | Connect and enter password commands in both states 4–7. |
| `NFP2D.KPC` | `COM_BG00[123]` | Communication header, reception, search, cancel, failure and return. |
| `NFP2D.YCE` | `COM_CE001` | Blue button joke, cells 3–4. |
| `NFP2D.KPC` | `PSW_BG00[12]` | Password backdrop pattern (?) and green katakana rejection. |
| `NFP3D.3DG` | `PSW_3D00[1-8]` | Password prompt, confirm, back, restart joke and four directions, texture 0. See ARM9 comparison strings. |
| `NFP3D.3DG` | `PSW_3DC0[1-6]` | Tiny green falling glyphs 0–4 in each, check at scale. |

## Gallery, intermissions, endings and credits

| Group | Stems | Screen and elements |
|---|---|---|
| `NFP2D.KPC` | `GALM_BG00[12] GALV_BG00[12]` | Gallery headers, repeating emblems, event CG, voice and costume categories. |
| `NFP2D.YCE` | `GALM_CE001 GALV_CE001` | Gallery and minigame categories 0–7, second set 0–5, character names and other 6–23, unknown labels 36–37. |
| `NFP3D.3DG` | `GALM_3D002 S_EVT000_01 S_EVT001_01` | Miniature series logo and event thumbnails, check small title copies in texture 0. |
| `NFP3D.3DG` | `S_E_ETC_07 S_E_ISUM_0[17] S_E_SAKU_0[36]` | Check matching gallery thumbnails for the event effects listed below. |
| `NFP2D.KPC` | `COS_BG001 VOICE_BG001` | Costume target header, voice cost, balance, unlock and cancel. |
| `NFP2D.YCE` | `COS_CE004` | Outfit character selectors 0–5 and 16. |
| `NFP2D.KPC` | `SCE_BG01` | Intermission header and unlocked choice rate. |
| `NFP2D.YCE` | `SCE_CE01 SCE_CEL` | Advance, games or tiger section, outfits, save, load. Cells 0–4 and 0–9 including disabled state. |
| `NFP3D.3DG` | `SCE_3D[01]0[1-5] SCE_3D202` | Intermission controls, orange, blue and disabled game button, texture 2. |
| `BG.KPC` | `BADEND` | Handwritten series title above BAD END. The lower caption is script text. |
| `NFP2D.YCE` | `STFR_CE00[1-3]` | Credits 001 source work, author and publication, 002–003 cast and narrator. |
| `NFP2D.YCE` | `STFR_CE00[5-9]` | Planning and scenario, programming and scripting, art, sound, product and promotion. 004 is already STAFF. |
| `NFP2D.YCE` | `STFR_CE01[0-7]` | Debug, cooperation, production, special thanks, directors, producers, copyright and final おわり. |
| `NFP2D.KPC` | `TG_BBG_A02 TG_EBG_B01 TG_EBG_C01` | Tiger logo pattern, vertical serial and episode end card, calligraphic finale and seal. |
| `NFP2D.YCE` | `TG_WCE_A01` | Animated tiger title under NEXT SCENE, including partial strokes around 10–39. |
| `NFP3D.3DG` | `TG_TBG_C01 TG_EBG_B02` | Title characters 3–9, results texture 0 with gained and total Pathos. |

## Games, tutorials and effects

| Group | Stems | Screen and elements |
|---|---|---|
| `NFP2D.KPC` | `LOAD_B0[2-6]` | Shared tutorial headers and footers, touch enemies, falling objects, rectangles and cloud instructions. |
| `NFP2D.YCE` | `LOAD_C02 BTR_CURS` | Check mascot placards (?) 0–10 and cursor frames 16–23, 26–27. |
| `NFP2D.YCE` | `BTR_DOKI BTR_GUSA TG_BCE_A06` | Heartbeat and impact, first cell and animated heartbeat 0–3. |
| `NFP2D.NCE` | `BTR_DOKI BTR_GUSA` | Matching heartbeat and impact source sprites, cell 0. |
| `NFP2D.YCE` | `MNG0_CE02` | Cleaning tutorial 0, rub off the dirt. |
| `NFP3D.3DG` | `MNG2_3D01 MNG4_3D01` | Handwritten tap and shout commands, texture 0. |
| `NFP2D.KPC` | `MNG7_BG0[12]` | Arcade cabinet marquee and small sequel posters. |
| `NFP2D.YCE` | `MNG8_CE01` | Correct and incorrect circle/cross feedback in both states 4–7. |
| `NFP2D.KPC` | `MNG9_BG0[1-6]` | Six mahjong puzzles, round, seat, points, turn and discard question. |
| `NFP2D.YCE` | `MNG9_CE02` | Six mahjong hands 0–5, winds, suit numbers and honor tiles. Preserve gameplay distinctions. |
| `NFP2D.KPC` | `MNGS_BG01` | Selection board handwritten titles, pictograms and return. |
| `NFP2D.YCE` | `PAROOBJ08 QUARTH01` | Rotating handwritten banners 0–4 and tiny pink telephone markings (?) 0–1. |

## Backgrounds, event art and portraits

| Group | Stems | Screen and elements |
|---|---|---|
| `BG.KPC` | `B_CHUR_01 B_FAMI_00` | Location placeholders for church dungeon and family restaurant. |
| `BG.KPC` | `B_COMM_00 B_COMM_01 B_COMM_01A B_COMM_06` | Shopping street signs, awnings and banners, day/night vending labels (?), bottom-edge mahjong tiles. |
| `BG.KPC` | `B_NISH_00 B_SCHO_04 B_SCHO_05` | Book spines (?), stage plaque (?), classroom calligraphy, notices and chalk marks. |
| `BG.KPC` | `B_TACH_00` | Rental prices, video sign, shelf labels, cases and counter poster. |
| `EV.KPC` | `E_ISUM_01 E_ISUM_07 E_SAKU_03 E_SAKU_06 E_ETC_07` | Check street signs, talismans, handwritten orange effects, cropped red marks and question marks. |
| `NFP2D.KPC` | `E_ETC_01A E_ETC_01B` | Check red strokes on both parts of event illustration. |
| `CHR.KPC` | `C_HINA_050[12]` | Tiny nurse badges (?) in both poses. |
| `SUBCHR.KPC` | `C_RIIN_0001 C_SIST_0001` | Placeholder silhouette names and costume notes. |
| `FACE.3DG` | `F_RIIN_0[01] F_SHIO_0[13] F_SIRA_01 F_SIST_01` | Placeholder portraits with name and expression in texture 0. |

## Proof and limits

**Verified original tour.** In `work/qa/` the cold boot `recon/final.png` at 930 and `work/states/narrator.dst` show the blue narrator plate. `tour` with `--frames 3400 --mash 24 --mash-key a --shot-every 200` shows the copyright at 200, narrator around 400 and character plates around 1400. From `work/states/tour.dst` use `--frames 4300 --mash 15 --mash-key a --shot-every 300` for `later`. At 900 the bad-end caption comes from DEMO opcode 0x19BE, at 2100 the retro title is also found in DEMO at 0x88A, at 2700 the game title is visible and at 3600 the cleaning prompt matches MNG0_CE02. `work/states/later.dst` is the cleaning screen. Other rows have static sheet evidence only. Phase 2 supplies the warp states, phase 5 the marker comparison and phase 8 the final in-game proof. No separate chapter-number or area-name card set was apparent. Check dynamically composed text and alternate paths again on those tours.

**Static sweep.** Run the skill's `scripts/tiles.py sweep rom/hayate.nds work/unpack --fmt gba4,gba8 --bank 20000 --cols 64 --out work/sweep`. Its 3,993 raw sheets include encrypted data, audio and alternate interpretations. The 499 skipped rows are 498 all-FF banks and the 48-byte SCRINI.SET in 8bpp. Review used the first 14 raw executable/header sheets and the reconstructed graphics above for the archives, not thousands of noise sheets. The BMP pair are monochrome masks. No Japanese was flagged on the remaining mapped files. NCE colors are illustrative, and texture transparency, blending and layer order need runtime checks. Confirm the live copy by altering a test build before editing variants.

**Formats verified by rendering.** 2CPK stores map, character and palette byte lengths and offsets at 0x10, 0x5C and 0x80 respectively. LZ10 flags are bytes 10, 11 and 9 decimal. Width and height at 0x0C are tile counts. Byte 0x1D selects 4 or 8 bpp. Screen words use 10 tile bits, two flips and four palette bits. ECNY has a cell count at 0x1C and offsets relative to 0x18. Its 20-byte sprite records carry signed x/y, shape, size and a **32-byte** tile index. NCOB uses CELL and CHAR. D3KT wraps a BMD0 and TEX0, sometimes with several palettes sharing the same offset. See `tools/survey.py` for layouts.
