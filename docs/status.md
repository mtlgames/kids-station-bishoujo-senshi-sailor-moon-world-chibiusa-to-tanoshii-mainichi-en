# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (phase 4 extract done 2026-12-22). Last build: none with changes yet;
  `build.py` inserts the English of `script/`, and without any it gives the dump's SHA-1.
- **Done:**
  - Phase 0: repo, hooks, emulator, disc tools.
  - Phase 1: formats in `docs/re/` (index: `docs/re/README.md`), proven by `python -X utf8 tools/recon/check.py`. All 45
    event scripts disassemble (`tools/evscript.py`), images decode and re-encode (`tools/dve.py`), the graphics-text
    survey is `docs/re/graphics.tsv` (273 rows; every image on the disc was looked at, by two readers). No earlier
    patch was found.
  - Phase 2: debug tool in `tools/debug/` (notes: `docs/re/debug.md`), proven by `python -X utf8 tools/debug/check.py`
    (3.5 minutes): 183 scenes from a cold boot, each with a state and a proof shot in `work/states`; 4 stress saves loaded
    through the game's menus; all 3,204 dialogue lines typed by the game exactly as `tools/evscript.py` decodes them.
    Scenes: every opening screen, movie and card message, every menu, each event's first line, mini-game, title card and
    most questions. Not scenes yet: the later parts of the stories, the second and later questions of a mini-game, the
    talk pictures, the pages behind a kana or a sticker. Add them to `tools/debug/scenes.lua` when phase 8 needs them;
    `--var STAY=1` goes on from any scene meanwhile.
  - Phase 3: `build.py` + `tools/archive.py` + `tools/disc.py`, proven by `python -X utf8 build.py --identity` (4 s; also
    in `tests/test_build.py`): all archives taken apart and repacked, the disc rebuilt, SHA-1 equal to the dump. Files may
    grow: they move to the filler at the end of the disc and nothing else shifts (`docs/re/disc.md`). The full debug
    check passes on a disc with every archive grown and moved (`tools/recon/moved.py`). That run also showed 6 mini-game
    scenes that passed only by luck of the draw; they are fixed in `tools/debug/scenes.lua`.
  - Phase 4: `tools/gametext.py` + `script/*.tsv` (3,203 lines and the save title), proven by
    `python -X utf8 -m pytest -q tests/test_text.py` (10 s): every line and whole script goes back byte for byte, longer
    text moves the jumps, copies (`EVE_000.EVE`, `EVE_201.EVE`) follow, and all other Japanese in the programs is listed
    as not text in `docs/re/nontext.tsv`. Only on paper so far: no grown script has run in the game.
- **Next:** Phase 5: marker build (every line `[id] marker text`, checked with `tools/debug/viewer.py` and
  `tools/debug/check.py` on that disc), the font decision, then the measured box limits (`docs/boxes.tsv`, `boxes.py`).
- **For phase 5:** the game draws single-byte ASCII at 6 px already (`docs/re/text.md`), about 31 characters on each of 2
  lines. Letters cost two bytes in the packed text: patch the unpacker so they cost one, because script 003 has room for
  only about 18 letters a line otherwise. `"`, `:`, `~`, `(`, `)` have no half-width glyph. `script/` has no speaker or
  box column yet; `[` and `]` are code brackets in a cell, so a marker needs another form of `[id]`.
- **For phase 6:** three word games and the counters need an English redesign (`docs/re/graphics.md`, last section).
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; unattended runs only prove headless input.
  - Karaoke captions in `DC_00.STR` and the cast captions in `OP_01.STR` are part of the video: English there means
    re-encoded game footage in the patch (a large file). Default until you say otherwise: subtitles drawn at run time
    if phase 5 shows it can be done, else left as they are and named in the README.
  - README placeholders stay until phase 9.
