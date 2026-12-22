# Graphics-text survey

`graphics.tsv` has one row per lettered image: id, size, group, Japanese, identical copies (redraw all of them). It is
written by `python -X utf8 tools/recon/survey.py write` from `tools/recon/survey_rows.txt`: add a missed image there,
never in the TSV.

**How complete it is.** Every still on the disc is a DVE image (all 1,607 parts of `MINI.CHM` and every entry of the
other archives start with the magic), and all 1,668 were decoded and looked at on contact sheets. The font is the only
other thing that draws characters. So a Japanese element on screen is a dialogue line, a row in the TSV, or a movie.
The sheets were also read by a second reviewer (`tools/recon/survey_review.sh`). Both missed the
crayons on sticker `MINI/102.0`, which a playtester found in phase 9; a third look at every other still of `MINI.CHM` then found nothing more. Most of
the screens can now be reached with the warp (`debug.md`); phase 8 checks each row on screen.

## Movies (STR, 320x240)

| File | Length | Lettering | Speech |
|---|---|---|---|
| `KIDS_PS` | 22 s | Kids Station logo with キッズ・ステーション | jingle |
| `OP_00` | 102 s | title logo, about 22-26 s in | song |
| `OP_01` | 102 s | the same logo, plus **cast captions** (role and actor, with furigana) in 8 places | song |
| `DC_00` | 172 s | stage show: event title, song title, **karaoke captions** in a red bar through the song | song |
| `MK_00`-`MK_05` | 12-14 s each | none | transformation calls |

Every movie has rows in `gfx/movies/captions.tsv`: frames, place, Japanese and English of each caption and voice line, or
why it is kept. `python -X utf8 tools/movies.py check` proves none is missing; phase 7 draws them (D10). The frame numbers
come from `tools/recon/movie_frames.py` (karaoke) and from subtracting `OP_00` from `OP_01` (cast: the same footage without
captions). The calls in `MK_02`-`MK_05` were heard by taking away the music the four movies share.

`OP_00` plays at boot, then `OP_01` and `OP_00` in turns while nobody leaves the title. `DC_00` is the おまけ of the
other-games menu, second page. Scenes for all of them: `opening_movie_1`, `opening_movie_2`, `dance_movie`, `transform_0`-`5`.

## Kept as they are

- `MINI/79` parts with 6 thumbnails each: shrunken screenshots whose text is a few illegible pixels.
- `MINI/80.*` "NEW", the "TOYS" mat in event 224, clock faces, digits: already Latin.
- `MINI/255`: placeholder art no event loads (listed under `unused`).

## The English pictures
`gfx/<group>.tsv` says how each picture is cleared and lettered, `gfx/keep.tsv` which stay Japanese and why; `tools/gfx.py`
draws them (`english()` gives the build name -> DVE bytes, identical copies included) and `gfx.py check` proves that no
survey row is left over and that size, depth and palette are the original's.

Five tables are written by scripts, so change those and not the table (each runs from the repo root): `gfx/gen/gb_story.py`
(story), `gb_counters.py` (counters), `ga_gen.py` (memcard, notice), `gc_gen.py` (wordgame) and their styles. The other
tables are edited by hand.

## Needed a redesign, not only new lettering (decided: `docs/wordgames.md`, D11)

- **Event 209** (`MINI/209`): take one kana tile away and the rest is a new word (example ぼうし - ぼ = うし; then
  にんぎょう - う, すいか - す, すずめ - め, つみき - み, くるま - る). Up to three buttons show the possible answers. Needs
  English words that lose a letter the same way, with the same pictures or others from the kana cards (`MINI/20`-`70`).
- **Event 221** (`MINI/221`): riddles whose answer has one kana missing (example くるま; then さかな, さくらんぼ, えんぴつ,
  あさがお, りんご); the player picks the missing kana.
- **Event 233** (`MINI/229`): shiritori battle, each word starting with the last kana of the one before; the dialogue
  names the kana. English needs a chain of last letter → first letter from the same pictures.
- **Kana chart** (script 003, `MINI/76`, `MINI/77`, cards 20-70): teaches hiragana with voice and a picture a sound.
  Default: keep the kana, since it is the subject, and translate the words around it.
- **Counters** (わ, ば, こ, つ) in packs `MINI/210`, `211`, `227` and `234`: the Japanese counting words have no English form; redraw as the noun or
  leave the digit alone.
- **おめでとう** is five single-letter images (`K_PAK/11`-`15`) that move one by one: needs a five-image English layout.
- **Rock-paper-scissors** eyecatch (`MINI/170`): ぐー, ちょき, ぱー → Rock, Scissors, Paper.
- Voices stay Japanese, so the English of these games must still make sense with the spoken word.
