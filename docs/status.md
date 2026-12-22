# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 1 recon done 2026-12-22). Last build: none yet.
- **Done:**
  - Phase 0: repo, hooks, emulator, disc tools.
  - Phase 1: formats in `docs/re/` (index: `docs/re/README.md`), proven by `python -X utf8 tools/recon/check.py`. All 45
    event scripts disassemble (`tools/evscript.py`), images decode and re-encode (`tools/dve.py`), the graphics-text
    survey is `docs/re/graphics.tsv` (273 rows; every image on the disc was looked at, by two readers). No earlier
    patch was found.
- **Next:** Phase 2, warp to any event. Leads: scripts are numbered (0-7, 201-237) and loaded to 0x801E7FF8; the
  interpreter's state is at 0x800177D8 (script pointer first, script base at +0x10); variable banks start at
  0x8003E5C0 (0x200 bytes a bank, 11-14); `EVENT.BIN` starts with an unused-looking path `\DATA\EVE_%03x.eve`, so there
  may be a loader for single scripts. Find the code that picks the next event number and set it from Lua. Not played
  past the button lesson yet: `work/qa/r1/s013000.sstate` is in event 201 (rebuild it with `tools/routes/boot.txt`,
  start, start, then circle every 200 frames).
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
