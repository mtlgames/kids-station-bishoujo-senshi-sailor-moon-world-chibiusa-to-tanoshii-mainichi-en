# The word games in English (decision D11)

The voices stay Japanese and name the words, so what is on screen has to fit them.

## Event 209, take a letter away: Japanese words in romaji
Every kana tile becomes its romaji, so taking the tile away still works, and the pictures and voices stay true.

| Word | Tiles | Take away | Answer | Wrong buttons |
|---|---|---|---|---|
| boushi (hat) | bo-u-shi | bo | ushi (cow) | example only |
| ningyou (doll) | ni-n-g-yo-u | u | ningyo (mermaid) | ngyou, nigyou |
| suika (watermelon) | su-i-ka | su | ika (squid) | sui, suka |
| suzume (sparrow) | su-zu-me | me | suzu (bell) | sume, zume |
| tsumiki (blocks) | tsu-mi-ki | mi | tsuki (moon) | kimi, mitsu |
| kuruma (car) | ku-ru-ma | ru | kuma (bear) | ruma, kuru |

Lines: `Take "bo" out of "boushi" (hat)...` / `"Ushi"! That's a cow!`; もじ (letter) -> "sound". Meanings in brackets
the first time a word comes up in a line that has room.

## Event 233, shiritori: Japanese words in romaji
The plates show the word and its last sound; the pictures show what it means. In the lines the meaning follows in
brackets: `Suzume (sparrow).` `The next word starts with "me".` Never translate the word alone: "Sparrow" starts with S.

asagao (morning glory), wani (crocodile), onigiri (rice ball), niwatori (chicken), risu (squirrel), suika (watermelon),
kasutanetto (castanets), tokei (clock), ika (squid), inu (dog), nuigurumi (stuffed toy), miruku (milk), kuma (bear),
kuruma (car), manbou (sunfish), ushi (cow), shingou (traffic light), suzume (sparrow), megane (glasses), neko (cat),
korokke (croquette), kasutera (sponge cake), keshigomu (eraser), mushimegane (magnifying glass), rakuda (camel).

## Event 221, riddles: English spelling
Same pictures; the tiles spell the English word, some with two letters. The tiles are assigned to places in the script,
so the build changes those (`tools/wordtiles.py`); no picture is added.

| Picture | Tiles | Missing | Riddle |
|---|---|---|---|
| car (example) | C-A-R | R | - |
| fish | F-I-SH | SH | it swims in the water |
| cherry | CH-E-R-R-Y | R (the first) | a tiny round fruit |
| pencil | P-EN-C-IL | P | you write with it |
| morning glory, a vine | V-I-N-E | I | a plant that blooms in summer and climbs up poles: a vine |
| apple | A-PP-LE | A | a bright red fruit you peel |

The answer lines are the button letters: な SH, ら R, え P, さ I, り A. もじ -> "letters".
せいかいは さかな だったんだ -> The answer was "fish"!

### Script patches for the tiles (phase 7, `tools/wordtiles.py` to write)
Which tile stands where is the part number in `BC 10 <part> 00 00`, inside the instruction at each offset of the original
script 221 (`python -X utf8 tools/evscript.py list` on that script). Patch the original bytes, before the text goes in.
Tile pictures by part (hex; the picture is MINI/221.<decimal>): 08 C, 09 A, 0a R, 0b F, 0c I, 0d SH, 0e CH, 0f E, 10 Y,
11 P, 12 EN, 13 IL, 14 V, 15 N, 16 PP, 17 LE, 18 empty; buttons 1a SH, 1b R, 1c P, 1d I, 1e A.

| Offset | 0a50 | 0a85 | 0aba | 0aef | 0bec | 0c21 | 0d1e | 0d88 | 0e1b | 0e50 | 0e85 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Old | 0b | 08 | 0e | 0f | 0f | 12 | 0b | 16 | 17 | 0f | 18 |
| New | 0e | 0f | 0a | 0a | 12 | 08 | 0c | 0f | 09 | 16 | 17 |

## Kana chart (script 003)
The kana are the subject and stay, on screen and in the lines, with romaji: `Let's see how to write "あ" (a).` A word line
like あいすくりーむの あー becomes `"あ" (a) as in aisukuriimu!` with the meaning when it is not plain from the sound:
`"い" (i) as in inu (dog)!`
