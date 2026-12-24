# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: done 2026-12-23, version 1.0 built and verified in `release/`, not published. `build.py` makes the
  whole English disc: text, engine, pictures, riddle tiles, movie captions.
- **Done:**
  - Phase 0: repo, hooks, emulator, disc tools.
  - Phase 1: formats in `docs/re/` (index: `docs/re/README.md`), proven by `python -X utf8 tools/recon/check.py`. All 45
    event scripts disassemble (`tools/evscript.py`), images decode and re-encode (`tools/dve.py`), the graphics-text
    survey is `docs/re/graphics.tsv` (274 rows; every image on the disc was looked at by two readers). No earlier
    patch was found.
  - Phase 2: debug tool in `tools/debug/` (notes: `docs/re/debug.md`), proven by `python -X utf8 tools/debug/check.py`
    (3.5 minutes): 184 scenes from a cold boot, each with a state and a proof shot in `work/states`; 4 stress saves loaded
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
    every English line's pixels.
  - Phase 6: all 3,204 lines in English (`script/`, `glossary.md`, `docs/style-reference.md`) and every row of the graphics
    survey redrawn from the tables in `gfx/` or kept on purpose (`gfx/keep.tsv`, D13), and the captions and voices of all
    10 movies in English or kept (`gfx/movies/captions.tsv`, D14), proven by `python -X utf8 tools/translated.py`. Every
    batch, every story chapter and the captions were read by the review agent on the text as it ships
    (`tools/review.py`; reports in `work/qa/review`, `work/qa/story`); findings are fixed, waived Minors are in
    `docs/polish.md`, none open. The reviewers read text only: before changing what a line names, look at the pictures
    the script loads beside it (`202:0ce9` had lost its traffic light that way; scene `blue_202` shows it). After any text change the check fails until `tools/translated.py stale` is empty again: run
    `tools/review.py batch` and `story` (only what changed is read again), then each with `verdicts`. Change a line with
    `python -X utf8 tools/batches.py fix FILE` (id, tab, English; it also changes the line's repeats), a picture in its
    table, then `python -X utf8 tools/gfx.py sheet OUT.png NAME`.
  - Phase 7: everything goes in through `changes()` in `build.py`: `tools/pictures.py` (258 pictures; it refuses an entry
    too big for the game's load buffer), `tools/tints.py` (green go lights, D16), `tools/wordtiles.py` (the riddles of event 221 spell English), `tools/captions.py` +
    `asm/movie.asm` (captions with fades over the movies, D15; `docs/re/disc.md`). Proven by `python -X utf8 tools/check.py`
    (18 s): lints and tests; `tests/test_changes.py` takes every changed file apart and compares the built disc with the
    dump. In the emulator: smoke; all 184 scenes, 4 saves and 3,204 lines of `tools/debug/check.py build/sailor_moon_world_en.cue`
    (which also proves that nothing writes over the captions in memory); every caption of every
    movie seen in shots (`sh tools/routes/movie_shots.sh`).
  - Phase 8: proven by `python -X utf8 tools/qa.py` (25 s), repeated on the release disc with sha1 `103ea9a8..`: every menu,
    event and game played by itself, 192 scenes and stress-save menus, every line drawn letter for letter as the font has
    it, all lettered pictures (those that the pixel search can't find: `docs/re/pictures_seen.tsv`), all 21 captions, 196
    sheets passed by the review agent.
  - Phase 9: 13 agent playtesters went through the first start, all eight stories, all twelve battles, the menus, the
    chats with all eight characters and all 32 sticker talks; every report is fixed or ruled in `docs/bugs.md`. Proven by
    `python -X utf8 tools/release.py --version 1.0 --force`: build, tests, smoke, no Japanese left, the phase 8 gate, patch
    made, applied again and compared, audited for original data, zipped with `docs/patch/README.md`.
- **Published:** v1.0 on 2026-12-24 (public repo, GitHub release), after a short play session by the user with no reports.
- **Next:** nothing is open. Player reports: GitHub issues, see AGENTS.md. `build/`, `work/` and the emulator are deleted
  after publishing (`tools/clean.py`): rebuild and fetch them first (AGENTS.md, Commands and Paths). Any new disc needs phase 8 again (about an hour):
  `sh tools/routes/everything.sh 5` (300 MB an emulator, fewer if memory is short; it skips finished runs),
  `tools/tour.py pictures --missing`, `tools/qa.py sheets`, the review command it prints, the gate. So collect fixes before
  building. The patch (`xdelta3 -9 -B` with the
  size of the disc) is 1.2 MB: the clean frames of `OP_01` are taken from the player's own disc; with a smaller `-B` they
  would end up in the patch.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - The "go" traffic lights are tinted green to match the English (D16); the original draws them sky blue. Delete the rows
    of `gfx/tints/tints.tsv` if you want the original colour.
  - Not tested on a real console.
  - Check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; unattended runs only prove headless input.
  - Captions in the movies (karaoke in `DC_00.STR`, cast in `OP_01.STR`) are drawn at run time, without footage in the
    patch (D10, D15). Say so if you want them left alone.
  - The karaoke captions say what each part of the song is about, in our own words, instead of translating the lyrics of a
    commercial song (D14). The other choice is to leave the Japanese karaoke as it is.
