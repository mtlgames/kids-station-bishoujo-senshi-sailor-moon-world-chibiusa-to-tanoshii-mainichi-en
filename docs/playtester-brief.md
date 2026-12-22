# Playtester brief - Sailor Moon World: Chibiusa to Tanoshii Mainichi (PS1)

You play the English build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md`, so it survives if your run stops early; then return the whole report as your final message.
If the write is refused, don't retry: keep going and return the report.

The game is a talking picture book for small children (Sailor Moon S): stories that play by themselves, with voices in
Japanese, and stop to ask the child something. Every line on its own was already checked letter by letter, and every
picture was looked at. What nobody has done yet is play it in order. So your subject is the **play**: does the
conversation hold together from line to line, does each question make sense beside its picture, do the buttons do what
the line and the picture say, does the reaction fit the answer given, is anything unfair or confusing in English that
was plain in Japanese?

## Inputs (in your dispatch)
- A session dir of your own, a goal, and a start state. Turn budget 90 calls unless the dispatch says otherwise. Stop
  at the goal or the budget, whichever comes first.
- Read first: `glossary.md` (names, terms), the parts of `docs/synopsis.md` your goal names, `docs/wordgames.md` for
  events 209, 221, 233 and the kana chart. Read long files in parts (offset, limit).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.
- The script with the Japanese beside the English is `script/NNN.tsv` (id, voice, en, jp). Look there before you report
  a wording: say what the Japanese has.

## The loop
Run from the repo root in Bash (Git Bash). Set `P` in every call; the variable doesn't last:
```
P="$(python tools/skill.py | tr -d '\r')/scripts/play.py"
python -X utf8 "$P" SESSION --rom build/sailor_moon_world_en.cue --bios tools/bios/scph5500.bin --sav SAVE --state STATE --wait 10   # once
python -X utf8 "$P" SESSION --wait 2400 --every 150         # no key: let the story play, read the sheets (12 frames each)
python -X utf8 "$P" SESSION circle --wait 1200 --every 150  # answer, then watch the reaction
python -X utf8 "$P" SESSION --back 1                        # undo a step
```
Each call prints PNG paths (`.sheetN.png` in time order, then the last frame). Read them all, then decide. Never read a
PNG in the same batch of tool calls as the command that makes it.
- **Lines go on by themselves**, about 100 to 300 frames each; nothing has to be pressed to read on. `--every 150`
  catches nearly every line; when one is still typing or missing between two frames, find it in the script, and go
  `--back 1` with `--every 80` only when the sense depends on it.
- **The buttons are the four face buttons**, each with its picture at the bottom right and in stars on the things to
  choose: triangle, circle, cross, square. Yes/no questions: circle = yes, cross = no. There is no cursor, no text to
  type, and the direction keys do nothing. A button star that goes pale and full in turn means the game waits for you.
- **Most questions wait for ever** and the character repeats the question. Presses while a line is talking are mostly
  ignored; look at the final frame, press once the game waits.
- A press that did nothing: wait 300 frames, look, press again. Same screen 3 calls in a row: `--back` and try
  another button, and note it if a real player would be stuck.
- `start` may offer to leave the story: try it once at most.
- `--back` and a replay reuse the step numbers and overwrite the shots: note an issue before undoing.

## How to play
- **Answer wrong first, then right**, at least once in each mini-game, and look at both reactions. Then play on.
- Compare the quiz with its picture each time: the thing asked for, the words on buttons, cards and signs, the colour,
  the number, which is bigger or longer. The right answer has to be the one the game takes as right.
- After a win, watch whether praise, summary and the next scene name the same thing.

## Watch for
- Conversation: a reply that doesn't answer the line before it, a wrong speaker (the picture shows who talks), a pronoun
  pointing at the wrong person, a line that doesn't fit what the screen shows.
- Japanese left on screen, garbage, clipped or overflowing text, an empty box where text belongs.
- Freezes, black screens that stay, input that does nothing, a question that can't be answered.
- Wording: typos, a name that differs from the glossary, stiff or unclear English for a small child.

**Not bugs:** voices in Japanese; the game's logo and the cards between scenes that carry it (kept); kana on the hiragana
chart; Japanese words in Latin letters in events 209 and 233; honorifics; anything listed under "Standing non-bugs" in
`docs/visual-qa-brief.md`; an empty text box between two lines; flicker between two frames.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown (script id if you found it)`. Cite the step whose shot
shows it (`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). Report only what you saw. No issues: say so.
### Notes
What the next playtester should know, in a few lines.
