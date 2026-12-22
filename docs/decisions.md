# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 came from the owner's standing answers for unattended runs (harness prompt, 2026-12-22).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Skill default (not asked): full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. Never run `gh release create` or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-22 | Existing saves / memory cards / savestates | user supplies, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-22 | Review agent for independent reviews | `agent[:model[:effort]]` | `claude:claude-opus-5-6:high` through the skill's `review_agent.py` (harness setting; wins over anything else here). The first phase 6 round ran on `antigravity:gemini-4-neon-high`, the harness's setting then. |
| D9 | 2026-12-22 | Dialogue font (made unattended, D6) | the game's fixed 6 px alphabet; the same, proportional; a third text line | Proportional, 2 lines of 180 px: about 35 letters a line instead of 31 and better to read. No third line: the 45 px box would be crammed, and two lines hold twice the letters of the longest Japanese text. |
| D10 | 2026-12-22 | Captions inside the movies `DC_00` (karaoke) and `OP_01` (cast) (made unattended, D6) | re-encode the footage; draw at run time; leave Japanese | Draw at run time, proven in phase 5: no game footage in the patch. The karaoke is painted over in its plain red bar. |
| D11 | 2026-12-22 | Word games built on kana (made unattended, D6) | leave Japanese; romaji; English spelling | The voices name the Japanese words. "Take a letter away" (209) and shiritori (233) show romaji, with the meaning in brackets in the lines; the riddles (221) spell the English word with letter tiles. The hiragana chart keeps its kana (they are the lesson) with romaji in the lines. Details: `docs/wordgames.md`. |
| D12 | 2026-12-22 | Lettering of redrawn pictures (made unattended, D6) | trace the kana style by hand; a free round font | Fredoka (round, bold, with outline and gradient taken from each original) and Caveat Brush for brush writing; both OFL. All pictures come from tables in `gfx/` through `tools/gfx.py`. |
| D13 | 2026-12-22 | Pictures that stay Japanese (`gfx/keep.tsv`) | - | The game logo and the eyecatch cards that only carry it (D5: no official English logo); the hiragana chart tiles (D11); two placeholder pictures no event loads. |
| D14 | 2026-12-22 | Words of the movies (`gfx/movies/captions.tsv`; made unattended, D6) | translate the lyrics line by line; describe each part of the song; leave Japanese | The karaoke bar of `DC_00` says in our own words what each part of the song is about, one caption a part. The lyrics of a commercial song are neither copied nor translated in the repo or the patch. The song under the two openings has no captions in the original and gets none. Event title, song title and cast are translated in full; the transformation calls of `MK_00`-`MK_05` get subtitles (skill default for voiced movies). `KIDS_PS` stays: its logo already reads KIDS STATION. |
| D15 | 2026-12-22 | How the movie captions are drawn (D10 in detail; made unattended, D6) | the dialogue font, drawn letter by letter; ready-made pictures in the lettering of the redrawn pictures | Pictures: Fredoka in white with a dark edge as in the original captions, with fades. The clean frames under the cast captions of `OP_01` come from `OP_00` on the same disc; the patch refers to them and holds no footage. In `DC_00` the rows beside the text are drawn over it, so a few pixels of the stage floor behind the song title are made up. |
| D16 | 2026-12-23 | The "go" traffic light is drawn sky blue and called blue (あお); the English says green (made unattended, D6) | call it blue in English; leave the mismatch; tint the lamp | Tint the lit lamps (`gfx/tints/tints.tsv`): event 214 and battle 236 teach crossing the road and battle 229 asks for the colour, so word and picture must agree, and a child abroad learns that green means go. The blue lamp in the lesson on blue (202) stays. |
