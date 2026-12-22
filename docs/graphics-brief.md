# Graphics brief - Sailor Moon World: Chibiusa to Tanoshii Mainichi (PS1)

You redraw Japanese lettering in pictures (buttons, plates, notices) in English for a fan patch of a Sailor Moon game for
small children. Work only on the groups named in your dispatch, one at a time in the order given.
Do all the work yourself; do not dispatch subagents. Read files over ~4 KB in parts (Read with offset/limit), and send
long command output to a file under `work/tmp/`, then Read that. Use your own file names there (prefix = your group).

## Read first
1. `tools/gfx.py`, its docstring: the generator. You write tables, it draws.
2. The pilot: `gfx/menu.tsv` and `gfx/styles.tsv`. See it with
   `python -X utf8 tools/gfx.py sheet work/tmp/<you>_menu.png menu`.
3. `glossary.md` (names, "Buttons drawn as pictures", "Stories") and, for word games and counters, `docs/wordgames.md`.
4. Your rows in `docs/re/graphics.tsv` (id, size, Japanese, note).

## Write only
`gfx/<group>.tsv`, `gfx/styles/<group>.tsv` for styles you need beyond `gfx/styles.tsv` (style names start with your group's
name), and files in `work/tmp/`. Not `tools/`, the glossary, `gfx/keep.tsv`, other groups' files, the build; no emulator, no
commits. Write the tables with your file-write tool, whole; no empty cells ("-" for none), 7 tabs-separated columns.

## How
1. Look at the originals: `python -X utf8 tools/images.py sheet work/tmp/<you>_jp.png NAME.. --zoom 4 --width 1400`, then Read
   the PNG. The displayed picture may be scaled down; the label's position and the known size give you pixel coordinates.
   Measure exactly where the lettering and its outline lie with a small Python script (tools/images.py `original(name)`
   gives an RGBA picture) instead of guessing.
2. Clear exactly the old lettering. Best first: on a plain plate `rows:` or `cols:` over the ink's bounding box plus 2 px, so
   that both ends of the rectangle lie on the paper, never on a frame; `mask:` with the letter's colours when the box touches
   a frame or lies over a picture; `flat:` on one colour; `empty:` on transparent pictures. `paste:` brings back a button icon
   or an empty plate from another original.
3. One style, one size for each class of label (all answer buttons of a game, all plates of a set). Take colours from the
   original (fill, outline, gradient). Text as large as the Japanese allows: its cap height near that of the kana. Full words:
   the generator condenses to 62%; below that use two lines or a smaller size for the whole class.
   Break lines with `\n` in the text cell; you place the breaks.
4. Many rows of the same kind: generate your table with a script in `work/tmp/`, written with your file-write tool.

## Check every picture
`python -X utf8 tools/gfx.py sheet work/tmp/<you>.png <group> --zoom 3` puts Japanese and English side by side: Read it. Every letter
readable, nothing left of the Japanese, no smear or box where it was, frame untouched, text centred as the original was.
Fix and look again until each one is clean.

## Report (your final message)
Per group: pictures done, not done and why; wording you chose that is not in the glossary (`JP -> EN`); what in the
generator held you back.
