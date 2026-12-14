# Hayate the Combat Butler! I'm Romeo and Romeo Is Me: English patch v{VERSION}

Unofficial English fan translation of *Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de* (Nintendo DS, Konami,
2007). This zip holds a patch only. You need your own dump of the Japanese game; no pre-patched ROMs.

## Apply the patch

1. Check your dump: `{BASE}` (game code YH5J).
2. Apply `hayate_EN_v{VERSION}.xdelta` with [xdelta3](https://github.com/jmacd/xdelta-gpl/releases) or any xdelta
   patcher (Delta Patcher, or a web patcher such as https://kotcrab.github.io/xdelta-wasm/):

   ```sh
   xdelta3 -d -s "your-dump.nds" hayate_EN_v{VERSION}.xdelta hayate_en.nds
   ```

3. The patched ROM is `{PATCHED}`.

Start the patched game with a cold boot. Savestates made on the Japanese ROM (or an older patch) carry the old text
and graphics in memory; use an in-game save instead.

## What is translated

Story dialogue and choices for every route, the bonus scenarios and butler quiz, menus and system messages, the
text drawn in graphics (title screens, buttons, signs, cards, the ending credits). Honorifics are kept and names are
written given name first. Voice acting and songs are unchanged, in Japanese.

Tested in DeSmuME (headless QA build). Not tested on real hardware.

## Known issues

- A few decorative scribbles, far-background signs and mahjong tile faces are left as drawn.
- Found a bug? Report it on the project page, with a savestate if you can.

## Credits

Game: (c) Konami. Original work: Kenjiro Hata, *Hayate the Combat Butler!* (Weekly Shonen Sunday, Shogakukan). This
project is not affiliated with or endorsed by any of them.

Fonts in the redrawn graphics: M PLUS Rounded 1c (Copyright 2016 The Rounded M+ Project Authors) and Liberation Sans
(Copyright 2010 Google Corporation, 2012 Red Hat), both under the SIL Open Font License 1.1.

The translation was made with extensive AI assistance (Claude by Anthropic, reviewed with OpenAI Codex).
Corrections are very welcome.
