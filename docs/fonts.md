# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `DATA/HMKKNJ.DAT` on the disc | the game's own font | the game's | read from the player's disc; the patch holds only differences | dialogue: digits, most letters | moved to the last three rows, pushed left (`tools/engine.py`) |
| `tools/font/glyphs.txt` | drawn for this project in the style of the above | MIT, same as repo | yes | dialogue: punctuation, `d f h k t y` | - |
