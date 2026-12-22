# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (phase 3 identity build done 2026-12-22). Last build: none with changes yet; `build.py` without
  edits gives the dump's SHA-1.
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
- **Next:** Phase 4, extract: all dialogue of `DATA/EVE_M.EVP` (3,204 lines) and the EXE's save title to `script/` as TSV, with
  a roundtrip test (`encode(decode())` gives the original bytes, whole scripts reassemble identically with their jump
  offsets) and a coverage test. `EVE_000.EVE` and `EVE_201.EVE` repeat scripts 0 and 201: build them from the same text.
  Changed files go into `changes()` in `build.py`.
- **Good news for phase 5:** the game draws single-byte ASCII at 6 px already (`docs/re/text.md`), about 31 characters
  on each of 2 lines. Open: letters cost two bytes in the packed text, and `"`, `:`, `~`, `(`, `)` have no half-width glyph.
- **For phase 6:** three word games and the counters need an English redesign (`docs/re/graphics.md`, last section).
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; unattended runs only prove headless input.
  - Karaoke captions in `DC_00.STR` and the cast captions in `OP_01.STR` are part of the video: English there means
    re-encoded game footage in the patch (a large file). Default until you say otherwise: subtitles drawn at run time
    if phase 5 shows it can be done, else left as they are and named in the README.
  - README placeholders stay until phase 9.
