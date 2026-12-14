# Synopsis

Hayate no Gotoku! Boku ga Romeo de Romeo ga Boku de ("I'm Romeo and Romeo is me"), NDS visual novel. Compiled from a full read of the extracted script (2026-12-14). Each `## chapter` lists its banks under `scripts:` in story order for `tools/batches.py chapters`.

### Premise (every route)

Hakuo Academy (白皇学院) holds its Grand Performance Festival (大演舞会): each class stages a play, drawn by lottery at an assembly run by student council president Hinagiku; roles are cast by whoever catches her bouquet. A legend says the two leads of the festival play always end up together. The player is the "voice" whispering choices into Hayate's head, so Hayate keeps saying things he doesn't mean ("my mouth moved on its own"). Wrong choices end on a joke game-over card (`ending:` lines, "... End"), then snap back ("はっ…!") and retry. The real cause is the Hakuo statue (白皇の像), a romance-loving statue spirit that pushes the co-stars into love-comedy situations; each route reveals it near the end. After the prologue the player picks a heroine: Nagi (Cinderella), Ayumu (Romeo and Juliet), Hinagiku (Snow White), Isumi (The Little Match Girl), Maria (The Little Mermaid) or Saku (Princess Kaguya). Every route ends with the play and an unresolved romance.

### Cast (portrait codes in the batch speaker column)

- Hayate Ayasaki (HAYA): male, Nagi's butler, 僕, polite です/ます, straight man, huge debt (150 million yen), terrible luck, girlish face. Calls Nagi お嬢さま (Milady), others by surname + -san (Nishizawa-san, Segawa-san...), Hinagiku-san, Maria-san, Isumi-san. Miki, Risa and Izumi call him ハヤ太君 (Hayata-kun); Wataru and Saku call him 借金執事 (Debt Butler).
- Nagi Sanzenin (NAGI): female, his young mistress, otaku, gamer, manga artist, hikikomori. 私, blunt (だ, だぞ, のだ), tsundere ("Idiot!"), jealous. "Don't call me tiny!"
- Maria (MARI): female maid, polite, teasing, "forever 17". Calls him Hayate-kun.
- Hinagiku Katsura (HINA): female, student council president, kendo, wooden sword Masamune, fear of heights. 私, わ/ね. Calls him Hayate-kun. Friends call her Hina.
- Ayumu Nishizawa (AYUM): female, "ordinary girl", 私, かな/よね. Calls him Hayate-kun, Nagi "Sanzenin-chan"; Nagi calls her Hamster.
- Isumi Saginomiya (ISUM): female, exorcist, always lost, soft keigo with ellipses, calls him Hayate-sama.
- Saku Aizawa (SAKU; full name Sakuya): female, Kansai dialect, ウチ, comedy-obsessed, calls him Debt Butler.
- Izumi Segawa (SEGA), Miki Hanabishi (MIKI), Risa Asakaze (RISA): the student council trio. Izumi cheerful ("Nihaha", 〜だよ〜); Miki sharp, a bit bossy; Risa masculine (だ/たまえ), mischievous, tsundere-obsessed.
- Yukiji Katsura (YUKI): teacher, Hinagiku's sister, broke and lazy.
- Wataru Tachibana (WATA): boy, 俺, likes Isumi; Saki (SAKI) his maid, calls him 若 (Young Master).
- Klaus (CLAU): Sanzenin head butler. Tama (TAMA): Nagi's tiger, says "nyaa" to others but Hayate hears him talk (rough, 俺). Shiranui (SIRA): kitten.
- Shiori Makimura (SHIO): teacher and robot maker, slow drawl; Maria route.
- Hakuoh (HAKU portrait): the Hakuo statue spirit, 俺っち, calls Hayate モヤシ (beansprout).
- Akubi (AKUB): giant silent ghost, Isumi route. TERA/TERB/TERC/TERD: thugs, TERL their leader (Nagi route). KNIG: knight statue, Dragon: amusement-park dragon (Hinagiku route). Himuro (HIMU), Sister Sonia (SIST): mahjong opponents (ADD3000). ROBO: robot.

## Prologue and attract demo
scripts: DEMO.json PROLOGUE.json PROLOGUE1.json TOEND.json

- DEMO: attract-mode tutorial; Hayate and Nagi explain the game: you whisper thoughts into Hayate's head, a wrong choice gives an instant bad end.
- PROLOGUE: Hayate tries to get Nagi to school, with Maria. A choice gag (なんとなく) gives なんとなくバッドエンド, then resets. Hinagiku announces the Grand Performance Festival (大演舞会, a play). Isumi is lost on the way to the hall.
- PROLOGUE1: Isumi introduced (lost-prone exorcist). The class debates the play. Hinagiku tells the legend of the Hakuoh statue (白皇の像); Izumi, Miki and Risa spread the rumor that festival co-stars always become a couple. Ayumu and Saku get gag intros. Bad end: Hayate names Klaus as his co-star ("Heroine is Klaus!"). Then Hayate picks whose route to follow.
- TOEND: choice and quiz options only; 執事とらのあな開始 (start of the "Butler Tora no Ana" quiz mini-game).

## Nagi route: Cinderella
scripts: NAGI0001.json NAGI0002.json NAGI0003.json NAGI00031.json NAGI0004.json NAGI00041.json NAGI00042.json NAGI0005.json NAGI00051.json NAGI0006.json NAGI00061.json NAGI0007.json NAGI0008.json NAGI00081.json NAGI00082.json

- NAGI0001: Hayate picks Nagi. The class picks Cinderella after a Tonton-zumo (paper sumo) contest. Hayate sets a toppled statue upright; it weeps. Maria: "luck decides everything tomorrow".
- NAGI0002: Lottery (Cinderella) and bouquet toss; Hayate casts Nagi as Cinderella, Izumi casts Hayate as the Prince. 取る/撮る/採る pun branches (take / photograph / pick). A quiz soothes Nagi.
- NAGI0003: Rehearsal: Isumi and Izumi stepsisters, Wataru the witch, Hinagiku stepmother and director. Nagi wants Cinderella to descend from the sky; her "hard mode" ad-libs exhaust everyone.
- NAGI00031: Nagi plays a game where a debt-ridden butler is controlled by choices; Hayate's body moves "on its own". Reset ending.
- NAGI0004: Nagi skips rehearsal; massage choices lead to bad ends.
- NAGI00041: Rehearsal at the mansion; Hayate oddly bold, kisses Nagi's forehead; she punches him; bad end and reset.
- NAGI00042: Hayate holds her waist, hugs and lifts her, out of character. Nagi suspects the rumor is real.
- NAGI0005: Nagi practices at a mirror, then "secret training" in the park with Hayate; kiss-scene choice, near-kiss.
- NAGI00051: Nearly kissed in the park, Nagi panics and storms off.
- NAGI0006: Hayate admits he may love Nagi. Hinagiku explains the statue turns plays into romances. Old school building rehearsal (ghost scare); Saki joins; accidental groping.
- NAGI00061: Nagi jealous. Thugs (TERA/TERB/TERC/TERD, leader TERL; the men who once attacked Saku's ship) plot to disrupt the festival.
- NAGI0007: Festival eve; near-kiss; they save the kiss for the real show.
- NAGI0008: Festival part 1; flirting; Nagi wrecks the set with a broom in character; dance battle for dresses.
- NAGI00081: Thugs kidnap Nagi to the clock tower; Hayate rescues her at the mic cue; fight branches; ending where he can't use the Sanzenin Secret Art (三千院奥義, "not a high enough level").
- NAGI00082: The Prince proposes, Nagi accepts. Joke "sister ending" (Hayate as older brother, duel), then a normal ending where everything resets and Hayate forgets; Nagi: "Hayate, you idiooot!" The statue's story is told in other routes.

Notes: wrong branches are serialized one after another, each ends on an `ending:` card and snaps back with "はっ…！". Nagi's manga 世紀末伝説マジカル☆デストロイ. Risa obsessed with tsundere. Nagi's catchphrase ちっちゃいゆーな ("Don't call me tiny!"). Maria "forever 17" (ピチピチ17歳).

## Ayumu route: Romeo and Juliet
scripts: AYUM0010.json AYUM0020.json AYUM0030.json AYUM0040.json AYUM0050.json AYUM0060.json AYUM0070.json AYUM0071.json AYUM0080.json AYUM0090.json AYUM0100.json

- AYUM0010: Nagi and Hayate tease Ayumu as a "hamster". The class (Miki, Risa, Izumi, Hayate) can't pick a play; a paper-airplane breath-blowing minigame decides; Risa wins (6370 km) and picks Romeo and Juliet "because it sounds good".
- AYUM0020: Assembly run by Hinagiku; lottery and bouquet toss. Risa makes Izumi Juliet, Miki makes Hayate Romeo. Nagi sulks. Ayumu's meta-complaint: "I'm the heroine!"
- AYUM0030: Rehearsal day 1; Izumi's nonsense "catch the falling Juliet" drill (choices right/left/up/down/a pit...). Ends with a "save break".
- AYUM0040: Ayumu ambushes Hayate and Nagi after school and blurts a bowling invite to settle a "contest".
- AYUM0050: Bowling with Nagi and Ayumu ("ordinary" Ayumu vs moe-gap Nagi). A wrong "get out" gives the joke 西沢さん唯一のバッドエンド ("Ayumu's one and only Bad Ending"). Ayumu teaches Nagi two-handed bowling; charades (西 + 沢). Nagi calls her 歩 (Ayumu) for the first time.
- AYUM0060: Ayumu visits Hakuo, gets a flyer from Miki and Risa, learns Hayate is Romeo and Izumi Juliet, blurts "I want to be your Juliet"; Izumi hands her the role. "To be continued" gag.
- AYUM0070: Practice with Risa in the park (tongue twisters: 火気空脚 for 柿食う客, 黄巻紙). Ayumu invites Hayate to shop for her brother Kazuki's birthday. Hayate's wish: a 3LDK or 150 million yen (his debt).
- AYUM0071: Swimsuit-shop comedy with a pushy clerk; a soccer ball for Kazuki; they hold hands and call it a "date". Hayate hides it from Nagi, uneasy why.
- AYUM0080: Practice with Miki: digit-memory brain training (Brain Age parody). Night rehearsal in the park, dancing close ("a bit longer like this").
- AYUM0090: Ayumu's father saw her with Hayate and forbids it. "Take me away, like Romeo and Juliet!" Resident Evil parody: the father's company's "security zombies"; Hayate shoots them with her pistol. Herb tea in the park.
- AYUM0100: Festival day. Slapstick "assassination" gags on Hayate (banana peel, tofu, basin, potted plant, hair dryer...). In the kiss scene Ayumu presses a red button she thinks is "OK" and drops the curtain; dream-out bad ending (Izumi is the real Juliet); "Continue?"; the replay ends with a mutual fake death and applause. Father and zombies suddenly friendly; Hayate felt "strange voices in his head". Ayumu keeps the Juliet secret from Nagi; "in another story". Route ending.

Characters: Ayumu (西沢歩) 私, soft feminine (かな, よね, もん); calls Hayate ハヤテ君, Nagi 三千院ちゃん ("Sanzenin-chan"); Nagi calls her ハムスター (Hamster). Brother Kazuki (一樹, unseen). Risa calls her 歩君. Izumi calls her 歩ちゃん. Hinagiku calls her 歩.
Terms: Montague, Capulet, Friar Laurence (ロレンス), Benvolio (ベンボウリオ), Paris, the Nurse (ばあや). ボンダイブルー = Bondi Blue. Hayate's debt 150,000,000 yen.

## Isumi route: The Little Match Girl
scripts: ISUM0010.json ISUM0011.json ISUM0020.json ISUM0021.json ISUM0030.json ISUM0031.json ISUM0032.json ISUM0040.json ISUM0050.json ISUM0060.json ISUM0061.json

- ISUM0010: Isumi wanders into Hayate's class by mistake. Karuta proverb contest (quiz, wrong picks loop) to choose a play: Hayate's class proposes Little Red Riding Hood (Hayate cast as Red, teased); Isumi's class proposes The Little Match Girl. Hayate and Nagi escort lost Isumi home.
- ISUM0011: Assembly; Match Girl wins the lottery. Bouquet toss (Triangle Jump / teleport / B-dash jump); Hayate casts Isumi as the lead; a quiz line persuades her.
- ISUM0020: Rehearsal, Wataru and Saki watch. Hayate helps Isumi into her costume (obi, white juban, skirt).
- ISUM0021: Isumi slips away; Hayate investigates (footprints, kaleidoscope, spirits...) and finds her exorcising ghosts in the old school building (旧校舎). A strange statue (Hakuoh portrait) says "Love" and vanishes.
- ISUM0030: Choices make Hayate compliment Isumi; bad ending 度が過ぎると地獄を見るエンド. Good route: he follows her to exorcise.
- ISUM0031: The statue's influence drives Hayate's choices (hand, shoulder, hug). Isumi asks him to keep it from Nagi; they agree to meet at night for exorcism lessons.
- ISUM0032: Night lessons; Hayate's silly methods (TV-shopping gadget 霊能ーサンキュー!, summoning circle, the nine kuji seals) rejected; a talisman (御札) works on a plant ghost. "Ghost Sweeper Hayate".
- ISUM0040: Body swap (Hayate in Isumi's body and vice versa), hidden from Nagi. Bad ending 冗談もほどほどにエンド. Isumi explains the statue caused the swap. In this bank the speaker label follows the BODY: "Isumi" lines are Hayate's mind (僕, Hayate's voice), "Hayate" lines are Isumi's mind.
- ISUM0050: Bodies restored. Training with the Three Sacred Treasures at a sacred mountain waterfall; Hayate fails "carp climbs the waterfall"; a tender scene.
- ISUM0060: Festival day; a giant ghost (Akubi portrait, lines only "…" / "ポリポリ") gathers in the old building. Bad ending 投げやりエンド (Hayate plays the Match Girl). Good route: Hayate fights it while Isumi does a chaotic magical-girl act on stage (garbled incantation is deliberate).
- ISUM0061: They pacify the ghost; the audience thinks it was a 3D projection (Maria's cover story). The statue is gone; Isumi asks Nagi "Do you still like Hayate?" Route ending.

Characters: Isumi (鷺ノ宮伊澄) 私, soft keigo, many ellipses, calls Hayate ハヤテさま (Hayate-sama), casual with Nagi; no sense of direction; deadpan "冗談です" (just kidding). Hinagiku calls her 鷺ノ宮さん. Wataru calls Hayate 借金執事 (debt butler); Saki calls Wataru 若 (Young Master). Saku speaks Kansai dialect. Tama: Nagi's tiger.
Terms: 八葉六式・撃破滅却 (Isumi's attack), 三種の神器 Three Sacred Treasures (Yata no Kagami, Yasakani no Magatama, Ame no Murakumo no Tsurugi), マッチョ売りの少女 "Macho Seller Girl" gag, "Please buy a match" catchphrase. Statue (Hakuoh) loves romance and engineers love-comedy situations.
## Hinagiku route: Snow White
scripts: HINA0001.json HINA0002.json HINA0003.json HINA0004.json HINA0005.json HINA0006.json HINA0008.json HINA0009.json HINA0011.json HINA0012.json HINA0013.json

- HINA0001: Hakuo classroom argues over the play; Hayate loses a butt-sumo (尻相撲) bout to Hinagiku. At the assembly the lottery picks Snow White (白雪姫); roles by bouquet toss, Hayate catches it, and the player's choices steer his mouth (first "my mouth moved on its own" gags). Ends with Hayate promising to watch rehearsals.
- HINA0002: After-school rehearsal; Hayate stands in for the absent prince (an organizing-committee member, 実行委員) as a practice partner only. Choices hijack his lines. Maria says not to tell Nagi.
- HINA0003: Nagi grills Hayate at breakfast; "tell the truth" = bad ending 人間…正直が一番とは限らないエンド. The prince had an accident, so Hayate becomes the lead. Hinagiku goes to a council job; distress call from an elevator.
- HINA0004: Hayate climbs into the stuck elevator through the hatch and cheers Hinagiku up (bad ending 頭を冷やして健康エンド). Tells Miki he liked seeing her girlish side. "4 days until the performance."
- HINA0005: Looping "go to the Student Council Room" gag; finds her trying on her costume in the auditorium (講堂) and dances with her. Bad ending デートで空回りエンド. A parody choice 着替えを手伝う (x3, deliberate gag) triggers a quiz.
- HINA0006: Zapping system: viewpoint switches to Hinagiku. She visits the mansion, finds Hayate playing a fighting game, joins in; Maria dresses her in a maid outfit.
- HINA0008: Hinagiku as a maid learns garden trimming; bad ending ぶりっこは死語エンド. She grabs his arm and begs him not to go, and is scared by the feeling.
- HINA0009: Back to Hayate. He walks in on her changing (bad ending 着替えるのは妄想だけエンド). Maria suspects the Grand Stage Festival rumor is real.
- HINA0011: Hinagiku phones: urgent errand, may skip the show or resign as president. "I'll go alone" = ひとりぼっちの大演舞会エンド. They enter a mysterious tower with RPG traps (boulders, slime). c0004 lines are RPG command menus (たたかう/まほう/にげる = FIGHT/MAGIC/RUN).
- HINA0012: Tower items (key, medicinal herb, torch). A knight statue (KNIG, says "Hello!") is bribed with Hayate's whole 12 yen. Dragon boss spits volleyballs, has a vinyl tail. The "dog" is a puppy. Hinagiku freezes from fear of heights; princess carry down.
- HINA0013: The play. Hinagiku stands up before the kiss and the show ends. Vampire-coffin gag. They recall the rumor 共演したふたりは結ばれる ("the two who co-star will end up together"). She won't say what "that feeling" was.

Twists: the "acting weird" comes from the festival rumor, recalled only in HINA0013. The errand is a puppy in a tower that is revealed in HINA0013 to be an amusement attraction (opening delayed because of them). Don't give away "puppy"/"attraction" earlier. Her feelings stay unnamed.
Puns: 「ほったいもいじるな」 (mondegreen for "What time is it now?"), 自分の胸に聞いてみなさい (ask your own heart / chest), 千本ノック, 五月病 ("May blues"; Maria: "it's autumn"), Sengoku time-slip schoolgirl (InuYasha parody). Bad-ending titles are game-over card puns.
## Maria route: The Little Mermaid
scripts: MARI0010.json MARI0020.json MARI0030.json MARI0031.json MARI0040.json MARI0041.json MARI0042.json MARI0050.json MARI0060.json MARI0070.json MARI0071.json MARI0072.json MARI0080.json MARI0081.json MARI0090.json

- MARI0010: Maria phones for AA batteries. Class play undecided; rock-paper-scissors; Miki proposes 白百合姫 ("Princess White Lily", a yuri pun on 親指姫 Thumbelina). Nagi refuses to take part.
- MARI0020: Lottery gives The Little Mermaid (人魚姫). Hinagiku becomes heroine; Izumi names Hayate the prince. Maria goes quiet about her own stage experience.
- MARI0030: Hinagiku overloaded with four jobs; Yukiji clones herself begging for money. Maria finds the pendant Hayate left and takes it to school.
- MARI0031: Away from the cursed "bad-luck" pendant Hayate's luck rises and Maria's falls (ice cream, paint, crows, hose). She arrives soaked; he lends his jacket.
- MARI0040: Hinagiku collapses from overwork (hospital) and tells Hayate to take care of the stage. Maria arrives in a school uniform with Nagi's lunch.
- MARI0041: Half-joke to cast Maria; everyone cheers; she accepts, hoping to overwrite her "dark history" (黒歴史). Quiz.
- MARI0042: Maria word-perfect. Night dance practice in the courtyard; a "mysterious sound" makes both bold (recurring). 4 days left.
- MARI0050: Hayate slips out of the prince's lines into his own feelings; joke endings; "teacher and students" remark irritates Maria about her age.
- MARI0060: Maria flushed and coughing; Hina Matsuri doll curse mix-up; she collapses.
- MARI0070: 39.6 fever, just a cold. Nagi won't go to school unless Hayate beats her at rock-paper-scissors; Klaus appears from nowhere. Both stay home.
- MARI0071: Split chores; Nagi trims hedges into a "green detective", orders games; Hayate feeds Maria porridge.
- MARI0072: Hayate does all chores (Tama's room, chandelier); Maria sleep-talks; mysterious sound again; Nagi interrupts.
- MARI0080: New homeroom teacher Shiori Makimura (portrait code SHIO), maker of exploding robots, directs; Maria's trauma: four years ago Shiori directed her swimsuit play "Battle Swimmer". Mecha-fish run wild and treat Maria as their mother. A prop potion puts Maria to sleep.
- MARI0081: Hayate hunts the antidote in a mechanical maze and fights the giant robot Deka-Eight (でかエイト; lines tagged narrator); joke endings; wakes Maria. Stage explodes. Maria admits her history with Shiori.
- MARI0090: Festival: happy ending for mermaid and prince; Maria ad-libs about the "little princess" (Nagi). The Hakuoh statue comes to life and admits causing the lovey-dovey feelings. Maria asks whom Hayate likes; he stammers; the statue closes with "The End" (完).

Characters: Maria 私, always polite, "forever 17", hates being treated as old; Shiori calls her マリぽん (Mari-pon). Klaus: head butler, disapproves of Hayate. Tama: tiger; to others "nyaa", Hayate hears him talk (オレ, rough), loves Maria. Shiori Makimura (牧村志織): soft slow drawl (〜ね〜, 〜だよ〜); robots Chibi-Eight (ちびエイト), Deka-Eight (でかエイト, gruff, 俺, ぬう), Mecha-Fish, Discipline-kun No. 1 (しつけ君1号). Hakuoh statue (白皇の像): male, 俺っち, wisecracking, crush on Maria, calls Hayate モヤシ ("beansprout").
Terms: パトス Pathos (the game's points; also a joke in MARI0081). Ending cards ノー・リターン・エンド, 飲んだら乗るなエンド are parodies.
## Saku route: Princess Kaguya
scripts: SAKU0010.json SAKU0011.json SAKU0020.json SAKU0030.json SAKU0040.json SAKU0050.json SAKU0070.json SAKU0080.json SAKU0090.json

- SAKU0010: Saku turns up at Hakuo for the festival and quizzes Hayate with riddles (options include "Hermione Ayasaki", Cooking/Shocking/Marking), then goes to find Isumi.
- SAKU0011: The class picks the play with an acchi-muite-hoi tournament; Hayate beats Risa, Miki, Izumi and Nagi with absurd-direction choices (tomorrow, the day after...). He picks Sleeping Beauty; everyone finds it dull.
- SAKU0020: Lottery gives Princess Kaguya (かぐや姫). Wataru wins the bouquet and casts Isumi; Miki casts Hayate as the old bamboo cutter. Saku invites herself along and topples a bronze statue into a puddle; it glows, and from then on Hayate gets doused with water at each scene end (つめたっ!). A quiz block of short phrases.
- SAKU0030: Isumi must exorcise the old building, so Saku becomes the heroine. "Can't picture you in a kimono" gives 再起不能エンド ("Unrecoverable End"). Memory dance game at Nagi's; Hayate walks in on Saku in the bath and turns flirty ("the rumor"). Saku agrees to play Kaguya.
- SAKU0040: 9-line stub: practice day 2, soaked again, "to be continued".
- SAKU0050: Practice at the Saginomiya house. Proposal ad-lib gives 一番近い恒星でも4.2光年エンド (Proxima Centauri joke). Saku eats a shrine dango and grows rabbit ears (100-year curse); つっこみはTPOをわきまえてエンド. Isumi has the statue lift the curse with a deluge.
- SAKU0070: Hayate has a 40 C fever; Saku nurses him in a doctor outfit; near-kiss; Nagi and Maria return. Two days to the festival.
- SAKU0080: The set is built; arcade with Saku (whack-a-mole with hamsters).
- SAKU0090: Performance: a switched script turns the play into a manzai act (tsukkomi minigame, Kaguya item-fetch: party glasses, tamatebako, Kusanagi; an Akiba moe bit). A grim King in the audience who never laughed laughs at "夜も安心". Near-confession, then soaked again. Isumi: the statue "likes romance more than comedy"; the voice stops. Route ending.

Characters: Saku (愛沢咲夜, Sakuya Aizawa; called Saku/咲 by Nagi, 咲夜 by Isumi): Kansai dialect, ウチ, calls Hayate 自分 and 借金執事 (Debt Butler); loves comedy, Nagi's comedy partner. Risa calls herself "Black". Anything flirty from Hayate toward Saku is the statue's influence.
Puns: 銅像/どーぞー (statue / "go ahead"), 像/ゾウ (statue / elephant), オチ (punchline / fall), 取り持つ/トリモチ, 萌え/藻慧/萎え, ごまんといる. Quiz 仲間はずれ (odd one out) answer 綾崎ハーマイオニー "the only girl".

## Bonus scenarios
scripts: ADD0000.json ADD1000.json ADD2000.json ADD3000.json

- ADD0000: "Raise a maid for 3 days". The player is a nameless college student; the maid "Hermione Ayasaki" (綾崎ハーマイオニー) is Hayate in a maid role. Choices shift her personality (Weak, Tsundere, Haughty/Takabisha, Cool, Genki, Clumsy/Dojikko). Ending reveal: she is really a boy ("I can go back to being a normal boy!").
- ADD1000: Parody: Hayate is a poor man and Tama his talking white tiger "cat". Tama picks up the kitten Shiranui, works part-time, reads Hayate's diary. Nagi (Shiranui's owner) collects Shiranui in a Rolls-Royce.
- ADD2000: Ace Attorney parody. Hayate tried for attempted kidnapping of Nagi; Izumi defends, Miki judges, Risa prosecutes. Choices 異議あり!/異議なし! ("Objection!" / "No objection!"). Tama testifies against him; Maria's video testimony censored (マ○ア = "M*ria"); Nagi makes it worse. Ends with the Sanzenin family paying and Hayate becoming a maid.
- ADD3000: Mahjong dream. Yukiji plays Himuro and Sister Sonia, Hayate watching; she busts twice (ハコ), wins with a suuankou (四暗刻); it was a dream.

## Butler quiz ("Butler Tora no Ana")
scripts: BUTLERQS0.json BUTLERAS0.json BUTLERQS1.json BUTLERAS1.json BUTLERQS2.json BUTLERAS2.json BUTLERQS3.json BUTLERAS3.json BUTLERQS4.json BUTLERAS4.json BUTLERQS5.json BUTLERAS5.json

- 執事とらのあな mini-game: Nagi (and others) ask Hayate tricky leading questions; the player picks Hayate's reply with the stylus. QS banks hold the questions, AS banks the answers and reactions; a wrong answer chills her ("失望したよ").

## System, menus and developer scripts
scripts: ARM9.json BANNER.json BUTLER.json CHEAPTITLE.json WATEREFF.json SAMPLE.json TEST_FACE.json BUSTTEST.json ZEFFECT.json ZMINIGAME.json ZMINIMAP.json

- ARM9: gallery voice labels, costume and outfit names, Pathos (パトス, the points currency) warnings, history/skip help, bonus scenario titles, unlock messages. BANNER: DS menu titles. The rest are developer test scripts, translated plainly.
