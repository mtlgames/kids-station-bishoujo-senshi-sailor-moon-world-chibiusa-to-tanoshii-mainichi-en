# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check (phase 6 translation done 2026-12-22). `build.py` inserts the English of `script/` with
  the English engine; the pictures are drawn but not in the build yet.
- **Done:**
  - Phase 0: repo, hooks, emulator, disc tools.
  - Phase 1: formats in `docs/re/` (index: `docs/re/README.md`), proven by `python -X utf8 tools/recon/check.py`. All 45
    event scripts disassemble (`tools/evscript.py`), images decode and re-encode (`tools/dve.py`), the graphics-text
    survey is `docs/re/graphics.tsv` (273 rows; every image on the disc was looked at, by two readers). No earlier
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
    every English line's pixels. Captions over the movies at run time are proven (`docs/re/disc.md`, decision D10), not
    built yet.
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
- **Next:** Phase 7:
  1. Pictures into the build: `gfx.english()` (picture name -> DVE bytes, copies included) through `changes()` in `build.py`.
     A picture may be larger than the original's bytes: archives can grow, but check the game's load buffers.
  2. `tools/wordtiles.py`: the tile order of the riddles in event 221 (offsets and values in `docs/wordgames.md`). Until then
     the tiles there spell nonsense.
  3. Captions of the movies, written and reviewed in `gfx/movies/captions.tsv` (D10, D14), to be drawn: 1-bit text put into
     the strips by frame number; room for code and text still to be found. The cast captions need the Japanese below them
     covered or the frame's own background (OP_00 has the same footage without captions).
  4. The one-command check: `romdiff`-style proof that only the intended files changed, and `tools/check.py` green.
- **To look at in the emulator (phase 8):** the shiritori plates (MINI/229: the gold last sound is laid over the word at the
  game's own offset); CON-GRA-TUL-ATI-ONS (K_PAK/11-15) as they fly in; the split sticker lines of script
  004; the call in `MK_01` (Moon Cosmic Power: loud music, heard only by a speech model); who speaks `004:1cf6` (voice `7b:b`; the English fits either speaker).
- **Open bugs:** none.
- **Waiting on the user:** (not blocking)
  - Check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; unattended runs only prove headless input.
  - Captions in the movies (karaoke in `DC_00.STR`, cast in `OP_01.STR`) will be drawn at run time, without re-encoded
    footage in the patch (D10). Say so if you want them left alone.
  - The karaoke captions say what each part of the song is about, in our own words, instead of translating the lyrics of a
    commercial song (D14). The other choice is to leave the Japanese karaoke as it is.
  - README placeholders stay until phase 9.
