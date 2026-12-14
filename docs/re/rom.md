# Cartridge, archives and compression

## Prior work

The [GBAtemp request index](https://gbatemp.net/threads/official-translation-requests-topic.207815/) lists this title. Searches by the romanized and Chinese titles turned up no usable earlier patch or script dump for this game. That is a search result, not proof none exists. The [Gurren Lagann graphics thread](https://gbatemp.net/threads/decoding-tengen-toppa-gurren-lagann-images.354139/) led to [GurrenTranslation](https://github.com/Illidanz/GurrenTranslation), useful for KPC, YCE, SPC and the 24-byte directory layout. [Sangokushi Taisen DS](https://github.com/kimjh-eclipse/sangokushi-taisen-ds-kr/blob/main/tools/nfp.py) has a different 16-byte directory. Neither reader handles these encoded directory entries as given. No third-party patch or game code is required. The offsets below come from this dump.

## Map

**Verified** by reading the original header, FAT and ARM9 module parameters. Hexadecimal offsets, end exclusive. SHA-1 `4289f15565fd5d28a016773ff9e29c610f666412`, 64 MiB, `HAYATE` / `YH5J`, maker A4, revision 0, capacity 09, stored header CRC16 1238. ARM9 at 004000, length 099BD8, maps to 02000000 and enters at 02000800. ARM7 at 09DC00, length 0269A4, maps and enters at 02380000. No overlays. FNT 0C4600, FAT 0C4800, banner 0C4A00. The banner has six UTF-16LE title slots, 256 bytes each starting at +240. All have Japanese titles, with different punctuation in the first. Include these in localization and update the banner checksum.

| NitroFS file | ROM interval | Entries | Contents |
|---|---|---:|---|
| BG.NFP | 0C5400–230010 | 45 | Locations, bad end |
| CHR.NFP | 230200–35BCF0 | 112 | Character art |
| ETC.NFP | 35BE00–38D2A0 | 6 | Four fonts, palette, sprite |
| EV.NFP | 38D400–592870 | 64 | Event CGs |
| FACE.NFP | 592A00–5E4920 | 102 | Face textures |
| NFP2D.NFP | 5E4A00–733740 | 286 | Screens and sprites |
| NFP3D.NFP | 733800–7E41D0 | 224 | Models and textures |
| SOUND.NFP | 7E4200–CDA250 | 165 | SBNK, SSEQ, SWAR, SWAV |
| SPC.NFP | CDA400–DFE040 | 105 | 104 scripts and SCRINI.SET |
| SUBCHR.NFP | DFE200–E445F0 | 29 | Supporting characters |
| VOICE.NFP | E44600–20C9650 | 578 | SWAV |

**Free-space candidates.** Header +80 and the last FAT end both give 0x20C9650. All 0x1F369B0 bytes through 0x4000000 are FF, checked by `recon.py`. This is 32,729,520 bytes of candidate cart padding. Prefer enlarging archives via the FAT, retaining alignment and updating used size and checksums. No padding is proven safe to overwrite in place. Verify address references and test a poisoned copy on the relevant routes first. No ROM or RAM injection site is approved by this survey.

**Verified ARM9 layout.** The footer points to module parameters at ARM9+0xB68. Compressed end is zero. Resident bytes stop at 020966C0, BSS ends at 020A7200. Autoload list [02099BC0,02099BD8) describes 34A0 bytes for 01FF8000 and 60 bytes plus C40 BSS for 027E0000. Keep the autoload sources and destination ranges intact. For future hooks reserve memory explicitly through the arena and module parameters.

## NFP2.0 (c)NOBORI

**Verified** by `tools/nfp.py` on 1,716 entries and comparison of all 11 decoded directories with the frame-930 dump in `work/qa/recon/ram_000930.bin`. Find `NFP2.0` in main RAM and read the pointer at +4C of each in-memory header. SPC's table was at 02399754. A write watch there fired in the transform at frame 12. The disk header is 0x50 bytes. All integers below are little-endian.

- +34 u32 count, +38 u32 table offset (0x50), +3C u32 first payload, +40 u64 directory seed. Retain the whole header including +48 flags.
- Transform exactly count × 24 bytes at the table. A record is `<16sII` with NUL-padded ASCII filename, absolute offset **within the archive**, and `(unpacked_size << 2) | flags`. Payloads are aligned to 16. Stored extent runs to the next offset or EOF. The directory can have alignment bytes after it.
- ARM9 02017A78 calls 0205B304. The stream at 0205B37C updates `s = (s * 0x5D588B656C078965 + 0x269EC3) mod 2^64` **before** XORing each successive little-endian word with the high 32 bits. Same operation both ways.
- 1,054 flag-0 members are raw. Bit 1 enables the same transform, seeded with CRC32 of the **decoded 24-byte record** (02018074, routine 0205B2A8). 02018084 initializes the stream, 020180B4 applies it. SCRINI.SET alone uses flags 2. The other 661 encoded members use flags 3, with bit 0 meaning standard LZ10 after transformation. The three-byte little-endian output length after 10 agrees with the unpacked size. The first DEMO bytes after XOR are `10 80 23 00`.
- Relocation changes the CRC seed even for unchanged files. Preserve original record bytes and payloads including padding for identity. For a changed member, compress if flagged, allocate, finalize the record, then transform with its new CRC. Re-encode the directory separately. `ndspy.lz10` roundtrips real DEMO bytes in the phase check. Compression need not reproduce the retail bitstream, so keep originals for unchanged data. Internal KPC LZ10 streams are a separate layer described in [graphics.md](graphics.md).

**Reproduction.** Run `python -X utf8 tools/recon.py --dump` to populate `work/unpack/<archive>/<filename>`. `--check` needs only the original ROM, checked-in data and Python dependencies. Tested with ndspy 4.2.0, NumPy 2.5.4 and Pillow 13.0.0. To reproduce the RAM dump run the skill's `scripts/emu.py rom/hayate.nds --out work/qa/recon --frames 930 --shots 250,500,900 --script <skill>/scripts/lua/probes/ramdump.lua --var RAM_EVERY=930 --state-out work/states/narrator.dst`. For watches substitute `watch.lua` and use `--debugger --var WATCH_LO=0x2399754 --var WATCH_HI=0x239975F`.
