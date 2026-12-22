# Visual-QA reviewer brief - Kids Station: Sailor Moon World (PS1)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents. `tools/sheets.py` makes the sheets,
`tools/skill.py` prints `$SKILL`; the gate is `tools/qa.py`.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- `glossary.md`: names and terms.

## Judge
The game teaches small children letters, numbers, colours and manners with Chibiusa and the Sailor Guardians. All text
was hiragana; it is now English in the same places. Voices stay Japanese. Kinds of sheets, by the start of the id:
- `lines_NNN`: the text box of event script NNN at 2x, one tile a line, its id above it. At most two rows of text.
- `pictures_NNN`: a whole frame at 2x whose lettered pictures were redrawn (part numbers above it); right of it, small, the
  same frame with the original Japanese pictures, for comparison.
- `scenes`: the proof shot of a scene at 2x, and right of it, small, the same scene on the original disc. The two were taken at
  slightly different moments and the game draws questions and colours at random, so faces, poses, blinking marks, the text
  line and which question is asked may differ: judge the English frame.
- `stress`: the sticker album and the story menu after loading an edited save (everything done, nothing done, limits).
- `movies`: a frame of a movie with its English caption.

An `issue` is any of:
- Japanese (kana or kanji) still visible in the large English frame, except the cases listed below;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: a word on its button, sign, card or plate;
- garbage, wrong or missing glyphs, a strike or stray pixels across letters, remains of the Japanese beside the English;
- lettering that can't be read against its background, or a sprite covering a letter where the original is clear;
- a word split between two rows; an empty text box where text belongs;
- a picture's word that contradicts the picture or the question on the screen (a banana called "Apple");
- a misspelling, or a name that differs from the glossary.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report. Name the tile (its label)
and what is wrong with it.

Standing non-bugs, `ok`:
- the game's logo (美少女戦士セーラームーンワールド ちびうさとたのしいまいにち) on the title and on title cards: kept on purpose;
- the hiragana chart and its letter cards (scenes `kana_*`, script 003, talk picture with kana tiles): the kana are the lesson;
- word games that show Japanese words in Latin letters (scripts 209 and 233: "Megane", "Suika", "Boushi"), with the meaning in
  the lines: the Japanese voices say these words; two Kids Station logos with キッズ・ステーション;
- on the word-chain plates (script 233, pictures 229.x) the last sound stands a little apart ("onigi ri"): it pops up in gold
  when chosen, through a window the game keeps in one place, so short words ("i ka") stand right of the middle;
- in the `scenes` sheets an empty text box: the moment between two lines (every line is checked letter by letter elsewhere);
- rough edges on the two small front cards of the story menu: the game shrinks the large cards itself, in Japanese too;
- the two rows on the greeting cards of event 212 ("Morning Greeting") stand low: while the player chooses, a star with the
  button lies over the card's top left corner, and higher rows had their first letter under it;
- the short pale lines above and below the times on the parents' Play Time panel: part of the original panel;
- in the movie `DC_00` the ground behind a caption looks stretched: that hides the Japanese lettering of the footage;
- "CON GRA TUL ATI ONS" flying in, turned and in five pieces: one word, as the original's five flying letters;
- a counting word that became a bare number ("7" for "7つ"), and plates of the word games in Latin letters ("su", "ika");
- the wrong answers of a game (it is a quiz: "Is this blue?" beside a red flower may be the question);
- text still typing out, a picture mid-fade, mid-flight or half behind another, a loading screen, a dark frame of a fade;
- a line with free space on its second row, or an uneven break between two rows of whole words;
- small illegible words on thumbnails, book covers and signs of the original art;
- anything that looks the same in the small original frame.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where`.
