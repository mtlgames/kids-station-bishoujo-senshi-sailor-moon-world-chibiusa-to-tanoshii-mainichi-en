# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `DATA/HMKKNJ.DAT` on the disc | the game's own font | the game's | read from the player's disc; the patch holds only differences | dialogue: digits, most letters | moved to the last three rows, pushed left (`tools/engine.py`) |
| `tools/font/glyphs.txt` | drawn for this project in the style of the above | MIT, same as repo | yes | dialogue: punctuation, `d f h k t y` | - |
| `fonts/Fredoka-VF.ttf` | https://github.com/google/fonts `ofl/fredoka` (variable, 2026-12-22) | OFL 1.1, `fonts/OFL-Fredoka.txt` | yes: only its drawn letters are in the patch | redrawn pictures (`tools/gfx.py`, font `round`) | - |
| `fonts/CaveatBrush-Regular.ttf` | https://github.com/google/fonts `ofl/caveatbrush` (2026-12-22) | OFL 1.1, `fonts/OFL-CaveatBrush.txt` | yes: only its drawn letters are in the patch | brush writing in redrawn pictures (font `brush`) | - |
