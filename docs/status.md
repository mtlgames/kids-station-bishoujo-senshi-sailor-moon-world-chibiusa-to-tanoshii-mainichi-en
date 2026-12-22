# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (phase 5 engine and marker build done 2026-12-22). Last build: `build/marker.cue` only;
  `build.py` inserts the English of `script/` with the English engine, and without any it gives the dump's SHA-1.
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
    as not text in `docs/re/nontext.tsv`.
  - Phase 5: the English engine (`docs/re/text.md`, "English engine"): one byte a letter, proportional font with full
    ASCII, two letters typed a tick. The marker disc (`tools/marker.py`, every line its id and filler to the last pixel,
    script 003 grown to 64 KB) passes `python -X utf8 tools/debug/check.py build/marker.cue`: all scenes, saves and 3,204
    lines. Every kind of box is measured with a shot in `docs/boxes.tsv`; `python -X utf8 tools/boxcheck.py` checks them and
    every English line's pixels. Captions over the movies at run time are proven (`docs/re/disc.md`, decision D10), not
    built yet.
- **Next:** Phase 6: fit the skill's `assets/batches.py` into `tools/batches.py` (limit: 2 lines of `engine.LINE_PX` pixels by
  `engine.width`, 39 bytes; `gametext.english` refuses what the game can't draw), glossary with the official names, briefs,
  then batches. `script/` has no speaker column: the portraits and voice ids don't tell; give translators whole scenes.
- **For phase 6:** three word games and the counters need an English redesign (`docs/re/graphics.md`, last section). Script
  003 has room for about 34 letters a line on average. The save title takes 23 letters (written full-width). The movie
  captions need their routine: 1-bit text drawn into the strips by frame number, room for code and text still to be found.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; unattended runs only prove headless input.
  - Captions in the movies (karaoke in `DC_00.STR`, cast in `OP_01.STR`) will be drawn at run time, without re-encoded
    footage in the patch (D10). Say so if you want them left alone.
  - README placeholders stay until phase 9.
