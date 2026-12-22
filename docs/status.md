# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (phase 2 debug tool done 2026-12-22). Last build: none yet.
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
- **Next:** Phase 3, identity build: `build.py` that rebuilds the disc with `tools/mkpsxiso/` from `work/disc` and gives
  the same bytes as the dump, as a test. The rebuild must keep the voice and movie sectors as they are.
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
