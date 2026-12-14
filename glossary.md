# Glossary - Hayate the Combat Butler: I'm Romeo and Romeo Is Me

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file. `tools/batches.py check` enforces the tables: when a JP form appears, one of the EN forms must appear; Avoid spellings fail.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Hayate-kun, Maria-san, Hayate-sama, Sanzenin-chan). Name order: Western (Hayate Ayasaki).
- Romanisation source: official English (Viz Media's Hayate the Combat Butler) where it exists, else Hepburn without macrons.
- Credits: English.
- Register / flavour: light Japanese flavour (honorifics, お嬢さま as "Milady"); comedy first. Sound effects in plain words ("Splash!").
- Abbreviations: none. Full names and terms; if a line won't fit, rephrase, don't abbreviate.

## Style rules
- Width: every line is at most 30 letters (the limit column says e.g. 30x2 = two lines of 30, joined by {lf}; 30x1 = one line). Spaces and punctuation count. Two-line boxes are two consecutive ids sharing the box: spread the sentence over both; an empty line is [blank].
- Punctuation map: 「」 -> "...", 『』 -> title case without quotes (or "..." for quoted speech), … / …… / ……… -> … (the single ellipsis character, one letter wide; never "..."), ！？ -> !?, ～ -> ~ (only for drawn-out, sing-song speech), ♪ stays ♪ (counts two letters), full-width digits -> ASCII digits, 　(full-width space) -> one space or nothing.
- Lines that are only ellipses ("………") -> "…". Only "…え？" -> "…Huh?".
- Bad-ending cards (speaker "ending", text ending in エンド): "<Title> End" in title case, a punchy pun ("Honesty Isn't Always the Best Policy End").
- Hayate breaks the fourth wall often ("my mouth moved on its own", "the choices"): keep it.
- Voices:
  - Hayate: polite, earnest, quick straight-man retorts ("Wait, what?!"). Uses "Milady" for Nagi.
  - Nagi: blunt, bossy, childish pride, otaku ("Hmph!", "Idiot!", "Don't call me tiny!").
  - Maria: gentle, polite, teasing ("Oh my~").
  - Hinagiku: firm, sensible, flustered when teased.
  - Ayumu: cheerful, self-deprecating ordinary girl, ends with "...right?" / "I think".
  - Isumi: soft, slow, polite, ellipses, deadpan "Just kidding."
  - Saku: Kansai comedian: brash, fast, slangy ("Whaddaya mean?", "C'mon!", "ya"), calls Hayate "Debt Butler". No phonetic Southern drawl.
  - Izumi: bubbly, giggly ("Nihaha!"); Miki: sharp, smug; Risa: mock-pompous, masculine ("I say!", "indeed").
  - Tama: rough, macho; to others only "Nyaa".
  - Shiori: dreamy and slow ("Um~ that's right~").
  - Wataru: brash boy. Klaus: stiff old butler.
- Single-kanji names are not in the tables (歩, 泉, 咲 also mean walk, spring, bloom). 歩 -> Ayumu, 泉 -> Izumi, 咲 / 咲夜 -> Saku / Sakuya, 桂 -> Katsura when they are names.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 綾崎ハヤテ | Hayate Ayasaki | | male butler | |
| ハヤテ | Hayate | | | Hayato |
| 綾崎 | Ayasaki | | | |
| 三千院ナギ | Nagi Sanzenin | | | |
| ナギ | Nagi | | | |
| 三千院 | Sanzenin | | family name and household | Sanzen'in |
| マリア | Maria | | | |
| 桂ヒナギク | Hinagiku Katsura | | | |
| ヒナギク | Hinagiku | | | |
| ヒナ | Hina | | nickname | |
| 西沢 | Nishizawa | | Ayumu's surname | |
| 鷺ノ宮伊澄 | Isumi Saginomiya | | | |
| 伊澄 | Isumi | | | |
| 鷺ノ宮 | Saginomiya | | | |
| 愛沢咲夜 | Sakuya Aizawa | | goes by Saku | |
| 瀬川泉 | Izumi Segawa | | | |
| 瀬川 | Segawa | | | |
| 花菱美希 | Miki Hanabishi | | | |
| 美希 | Miki | | | |
| 花菱 | Hanabishi | | | |
| 朝風理沙 | Risa Asakaze | | | |
| 理沙 | Risa | | | |
| 朝風 | Asakaze | | | |
| 雪路 | Yukiji | | | |
| ワタル | Wataru | | | |
| サキ | Saki | | Wataru's maid | |
| クラウス | Klaus | | | Claus |
| タマ | Tama | | tiger | |
| シラヌイ | Shiranui | | kitten | |
| 一樹 | Kazuki | | Ayumu's brother | |
| 牧村 | Makimura | | Shiori Makimura | |
| 志織 | Shiori | | | Shion |
| ハヤ太君 | Hayata-kun | | nickname from Izumi, Miki, Risa | |
| 綾崎ハーマイオニー | Hermione Ayasaki | | Hayate as a maid | |
| ハーマイオニー | Hermione | | | |
| 借金執事 | Debt Butler | | Wataru's and Saku's name for Hayate | |
| お嬢さま / お嬢様 | Milady | | Hayate addressing Nagi | |
| ハムスター | Hamster | | Nagi's name for Ayumu | |
| ちびエイト | Chibi-Eight | | robot | |
| でかエイト | Deka-Eight | | robot | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 白皇学院 | Hakuo Academy | | | Hakuoh Academy |
| 白皇 | Hakuo | | | Hakuoh |
| 旧校舎 | old school building | | | |
| 生徒会室 | Student Council Room / council room | | | |
| 講堂 | auditorium | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 大演舞会 | Grand Stage Festival / festival | | the school's play festival | |
| 白皇の像 | Hakuo statue | | the romance-loving statue | |
| 生徒会長 | Student Council President / president | | | |
| 生徒会 | Student Council / council | | | |
| 執事とらのあな | Butler Tiger's Den | | quiz mini-game | |
| パトス | Pathos | | points currency | |
| シンデレラ | Cinderella | | | |
| ロミオとジュリエット | Romeo and Juliet | | | |
| ロミオ | Romeo | | | |
| ジュリエット | Juliet | | | |
| 白雪姫 | Snow White | | | |
| マッチ売りの少女 | The Little Match Girl / Match Girl | | | |
| 人魚姫 | The Little Mermaid / Mermaid | | | |
| かぐや姫 | Princess Kaguya / Kaguya | | | |
| 正宗 | Masamune | | Hinagiku's wooden sword | |
| 黒歴史 | dark history / dark past | | Maria's embarrassing past | |
| 三種の神器 | Three Sacred Treasures | | | |
| 御札 | talisman | | | |

## Decisions from earlier batches
- (none yet)
