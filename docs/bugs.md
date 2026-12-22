# Bugs

What playtesters and players reported, each fixed or ruled. Newest round last.

## Agent playtest of the release candidate, 2026-12-23 (disc sha1 b23a11fe..)

Eleven playtesters (`docs/playtester-brief.md`; two more in the second round below) played the first start, every story, every battle and the menus (what
they left out is under "Menus of a finished save"); sessions with shots and savestates in `work/play/`. No freeze, no leftover Japanese and no overflow was found.

### First start and hiragana chart
- [x] (fixed) 003 - the chart's columns were called "rows" - now "lines".
- [x] (fixed) 003:aa7a, b6ef - "eat a meal" beside a bowl of rice - "eat rice".
- [x] (fixed) notice on the saving mark (`OP/12.0`) - "Yes" under an order that asks nothing - "OK".
- [x] (fixed) dance movie, fourth caption - "knows she would find him" - "will".
- [x] (ruled) 201:0e07 "This is the fourth button" before any is marked, and an empty mini-game album without a hint - the same in
  Japanese.

### Story 1
- [x] (fixed) 204:1181, 004:16d2 - the small sunflower is called droopy but stands upright - "isn't doing very well".

### Story 2
- [x] (fixed) 206:050d - reads as if Chibiusa had already spoken up.
- [x] (fixed) 206:0bc0, 0be5, 0c09 - "She" names nobody on the three toilet cards - "This one is ...".
- [x] (fixed) 206:11fe, 12a4 - the repeated question lost "first", so every card was a true answer.
- [x] (fixed) 206:0f0f - "choose one" with a single card.

### Story 3
- [x] (fixed) 208:2d4b, 2d77, 2da2, 2df9 - "now" and "this time" promise another try that never comes - "next time".
- [x] (fixed) 209:0715 - the rule said the sound turns into a word.
- [x] (fixed) 210:1125, 1151 - past tense about birds still to be counted.
- [x] (fixed) 230:04ff - "You saved us!" before anything happened - "We're saved!".
- [x] (ruled) 210:0316 - plural when the game draws a single pigeon - the number is drawn at random; "some" is gone, "pigeons and
  sparrows" names the kinds.

### Story 4
- [x] (fixed) 212:0622, 0647, 066c - the cards' lines sounded like statements about the greeting on the board.
- [x] (ruled) 212 - thin line at the bottom left edge after a wrong answer - the same on the original disc, as is the
  silence after "Hahaha..." in battle 231.

### Story 5
- [x] (fixed) 214 and battle 229 - the "go" light is sky blue while the text says green - the lamp is green now (D16).
- [x] (fixed) 214:02ed - "That's a crosswalk" with none on the picture.
- [x] (fixed) 216:0b65, 18df - "count them" pointed at the people, not the seats.
- [x] (ruled) 216:11bf, 11f0 - "we'll wait" with only Ami on the picture - Usagi, who can't move, waits too; the voice says "we".
- [x] (fixed) 227:075f-07e2 - each card was read as if it were the answer - "This card says ...".
- [x] (fixed) 227:07fb, 0b04, 0f07, 0f2f, 0f5e - "greeting" for "I'm sorry" and "Thank you" - "the right words".

### Story 6
- [x] (fixed) 217:04ca, 04e9 - "the truth is... nobody was here" repeated what she had just said - "the truth is, with nobody
  here, I was lonely."
- [x] (fixed) 233:32b8, and the same in 235:208d and 237:12a6 - "got away" while the enemy still stands there and the game asks
  whether to let her go - "is getting away".
- [x] (fixed) 219:1f33 - "eat together nicely" - "share them and eat together".
- [x] (ruled) battle 233 asked for new save data - only after the warp of the debug tool, which starts without the card; every story
  played from the menu saved.

### Story 7
- [x] (fixed) 221:11d2, 1209, 1629, 165d - "which letters" when one tile is right, and "fit with [triangle]" - "Which one fits?".
- [x] (fixed) 232:604c - a yes/no choice under a line that asks nothing - "Ready for another round?".
- [x] (fixed) 232:1aaf - "Eudial has more" of what - "more flames".
- [x] (ruled) 232:3ab4 - "should I dodge?" beside Luna's portrait - Sailor Mars speaks it (voice 30:2, hers in the lines around it); the
  portrait is the original's.

### Story 8
- [x] (fixed) 234:0ca8 - "the animal with [triangle]" sounded like an animal that has that shape - "Which animal is it?".
- [x] (fixed) 234:1173 - "you two" from Sailor Moon, who is one of the two - "Good grief... Oh, all right."
- [x] (ruled) battles 234 and 235 found no save data and 234 did not finish saving - they were entered through the debug tool's
  states. From a normal start a blank card gets a valid new save, and stories 6 and 8 wrote theirs (`tools/debug/save.py show`).

### Battles 228, 229, 236 and 237
- [x] (fixed) 236:0965 - the "go" lamp on the crossing card is sky blue while the line says green - tinted like the others (D16).
- [x] (fixed) 229:0732, 0753 - the card was read as if it were the answer - "This one is red."
- [x] (fixed) 228:07fc - "That's right!" did not answer "Thank you" - "Yep, that was me!"
- [x] (ruled) every battle gave the "Pretty Flowers" sticker - they were entered by a warp, which sets no story; the cards of
  the eight stories played from the menu each hold stickers of their own story only.

### Menus of a finished save
- [x] (fixed) 002:21e6 - "When you play them all, you can chat with Luna!" as the answer to "yes, I have" - "If you've played them
  all, ...".
- Seen by the tester: the chats with Chibiusa, Mercury, Jupiter and Luna, all 36 pictures of the mini-game album and two of its games,
  all 32 stickers and four of their talks. The chats with Sailor Moon, Mars, Venus and Tuxedo Mask and
  the other 28 sticker talks went to two more testers (next section).

## Second round, 2026-12-23 (disc sha1 842a7e2d.., with the fixes above)

Two more testers opened what the first had left out: the chats with Sailor Moon, Mars, Venus and Tuxedo Mask (and Chibiusa's again),
every question answered yes and no, and the talks of the other 28 stickers. No freeze and no overflow.

- [x] (fixed) sticker `MINI/102.0` - the three crayons were still labelled in Japanese; the survey had missed the picture - "Blue",
  "Red", "Yellow". All other stills of the archive were then looked at once more: nothing else.
- [x] (fixed) 004:16d2, 16f6 - Chibiusa says of her own flower "You planted" - "I moved the sunflower ..., remember?"
- [x] (fixed) 004:3722, 3c12 - the label was cut between the two names, as if Luna spoke to Usagi - "Usagi-chan, who bought some
  fruit, / and Chibiusa-chan are on this sticker."
- [x] (fixed) 002:2dae - praise for another skill than the one asked about - "you know what day it is?"
- [x] (fixed) 002:2696 - "learn it" pointed at the dance - "learn the song".
- [x] (fixed) 002:2357 - "And I thought they weren't!" - "But".
- [x] (ruled) 002:3535, 3555 - Sailor Moon named twice in one sentence - the Japanese does so too, and it suits Tuxedo Mask.
- [x] (fixed) card `MINI/236.21` of battle 229, found by the review of the tour's sheets - the lamp behind "Green" was restored in
  the wrong place, ragged and half dark; it is also green now, like the lamp of the battle.
- [x] (fixed) 004:1ac6 - Makoto says of the day in her own room "You played with blocks" - "We played ..., remember?" (all other
  "you" of the sticker talks were checked against who speaks).
- [x] (fixed) 003:a025, a7c3 - "I wonder ..." ended in a question mark.
