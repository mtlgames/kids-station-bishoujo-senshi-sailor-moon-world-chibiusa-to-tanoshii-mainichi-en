# Translator brief - Sailor Moon World: Chibiusa to Tanoshii Mainichi (PS1, 2001)

You translate part of the Japanese script of a Sailor Moon game for small children into English for a fan patch: cozy
little stories with mini-games that teach colors, counting and manners. Chibiusa is the heroine.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut. Send the output of
shell commands to a file under `work/tmp/` if it is long, then Read that.

## Read first
1. `glossary.md` - rulings, style rules, all names, terms, button names. Binding.
2. `docs/style-reference.md` - character voices and example pairs. Match this voice.
3. `docs/synopsis.md` - what happens in each script and how to tell who speaks (the script does not say).
4. `docs/wordgames.md` - only for lines of 003, 209, 221 and 233: how those games work in English.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese` - speaker and form are empty. The id is `script:offset`; lines are in
script order, which is nearly play order: use neighbours for context. A script's branches follow each other (right answer,
then wrong answer; one line per color, number or animal). A line that occurs twice in a script is listed once.
`　` is a space between words; the text is all kana.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`.
**The game does not wrap lines.** You place the break yourself as `\n` (backslash, n), once at most: a box is two lines
of 180 pixels, about 35 letters each, never more than 39. Break where a reader would pause, lines of similar length;
a text of 30 letters or less needs no break.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit 'text\nmore'` (prints pixels per line).

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing.
- Said aloud by a parent it should sound like a good English picture book or cartoon dub, never like a word-for-word gloss.
- Keep the speaker audible (style reference). A line any speaker could have said is a mistake where the Japanese isn't neutral.
- Names, terms, buttons and greetings exactly as in the glossary; full words, no abbreviations. If a line can't fit without
  losing meaning, keep the meaning and report it as `LONG: id`.
- Copy every `[triangle] [square] [circle] [cross]`; each stands for the button's picture. Several of them need words between
  them: "[triangle], [square] or [circle]".
- Sentences split over two lines of the script (`...みると` / `いいことが あるかもね`) must read on in English.
- Rows of the same sentence with another color, number or animal: the same English with that word changed.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
