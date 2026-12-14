# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| [tools/latin.py](../tools/latin.py) | Original 5×9 bitmaps drawn for this project | MIT, same as repo | yes | Dialogue, choices and resident text | Two letters per 11×11 cell. See [measurements](re/marker.md). |
| [fonts/MPLUSRounded1c-Bold-Latin.ttf](../fonts/MPLUSRounded1c-Bold-Latin.ttf) | M PLUS Rounded 1c Bold 1.060, https://github.com/google/fonts/tree/97b86ff6f36da243cc5de16185f9e82eebec2970/ofl/mplusrounded1c (commit 97b86ff); upstream https://github.com/coz-m/MPLUS_FONTS. Copyright 2016 The Rounded M+ Project Authors | SIL OFL 1.1 ([fonts/OFL-MPLUSRounded1c.txt](../fonts/OFL-MPLUSRounded1c.txt)) | yes | Redrawn graphics text (`tools/gfx.py` classes `button` and `header`): menu commands, buttons, headings | Subset to Basic Latin, Latin-1, quotes, ellipsis, arrows, star and note (`pyftsubset`, kern kept); no outlines changed. Rendered 4x and thresholded, never antialiased |
| [fonts/LiberationSans-Bold.ttf](../fonts/LiberationSans-Bold.ttf) | Liberation Sans Bold 2.1.5, https://github.com/liberationfonts/liberation-fonts (release 2.1.5 tarball). Copyright Digitized data 2010 Google Corporation, 2012 Red Hat | SIL OFL 1.1 ([fonts/OFL-Liberation.txt](../fonts/OFL-Liberation.txt)) | yes | Redrawn graphics text (`tools/gfx.py` class `caption`): small notes and captions of about 8-11 px | Unmodified |
