# Disc, archives, memory

SLPS-03317, Bandai 2001, one MODE2/2352 track. No earlier patch in any language turned up in a web search
(2026-12-22). `python -X utf8 tools/unpack.py` unpacks the disc to `work/disc/tree`.

## Files

| File | What | Text |
|---|---|---|
| `SLPS_033.17` | EXE, loads 0x80010000, 0x2E800 bytes, entry 0x80017AD0: script interpreter, font drawing, libraries | character table; save title at file 0xC4C (`キッズステーション　ちびうさとたのしいまいにち`, Shift-JIS) |
| `EVENT.BIN` | overlay at 0x80063E68: the event commands | none on screen |
| `OPENING.BIN` | overlay: logos, notices, title, parents' screen | none on screen (all images) |
| `DATA/EVE_M.EVP` | 45 event scripts | **all dialogue** (`scripts.md`, `text.md`) |
| `DATA/EVE_000.EVE`, `EVE_201.EVE` | single copies of scripts 0 and 201, cut to size | same as in the EVP |
| `DATA/MINI.CHM` | 231 entries of images: menus (0-19), kana cards (20-70), albums (75-119), faces (120-164), eyecatches (170-200), one pack per event (201-254) | lettering |
| `DATA/OP.CHM`, `DATA/K_PAK.CHM`, `M_CRD.CHM`, `KEIKOKU.DVE` | title and parents' screen; common buttons; memory-card messages; health notice | lettering |
| `DATA/HMKKNJ.DAT` | the font, a DVE image | glyphs |
| `DATA/XA_PAK.XA` + `XA_H.XAH`, `DATA/S_VOICE.XA`, `BGM/*` | voice, sound | speech |
| `MOVIE/*.STR` | 10 movies (`graphics.md`) | lettering in 4 |
| `ZZZ3M.DMY` | 27 MB of filler at the end of the disc | - |

## Archives (CHM, EVP) - verified: every entry decodes

u32 pairs (offset, size), offsets from the archive start; the first offset is also the table's size. An empty slot has
size 0. `MINI.CHM` and `EVE_M.EVP` have 256 slots and pad entries to 0x800 with **stale bytes from earlier builds**, not
zeros, so an entry's stored size is not its real size. Most MINI entries hold a second table of the same form: one DVE
image per part. A part is named `MINI/209.12` (entry.part).

Command 96's first argument is the event's MINI entry: event N uses entry N for 201-225, but 226→237, 227→232, 228→235,
229→236, 230→233, 231→234, 232→227, 233→229, 234→230, 235→231, 236→228, 237→226; 0→0, 1→1, 2→10, 3→75, 4→80, 5→79, 6→19.

Entries lie back to back in slot order; an empty slot's offset is 0 or the first entry's. `tools/archive.py` packs all 5
archives and the 123 nested ones back byte-identical (`tests/test_build.py`).

Files are looked up by name (`CdSearchFile`, file names in the EXE and overlays), so they may move and grow - **verified**:
`tools/recon/moved.py` builds a disc with every script and every MINI entry a sector longer and all archives, the font
and the health notice moved to the end of the disc; every scene, save and line of `tools/debug/check.py` passes on it.
The voice file's index `XA_H.XAH` holds (offset, size) pairs.

## Movies: drawing over them - verified

A movie is shown in 24-bit colour, decoded into strips 16 px wide and 240 high (0x2D00 bytes, 48 a row, R-G-B). The
player is in `EVENT.BIN` (`DC_00`, `MK_*`) and, a second copy, in `OPENING.BIN` (`KIDS_PS`, `OP_*`). `asm/movie.asm` takes
over four calls in each:

| Call | EVENT | OPENING | What the patch does there |
|---|---|---|---|
| `CdSearchFile` 0x800241BC, a1 = file name | 80065E50 | 8006775C | finds the movie's captions by the address of its name |
| `StGetNext` 0x80024F2C, a1 = &header | 80066570 | 80067EB0 | notes the frame number (header + 8, counted from 1) |
| `DecDCTin` 0x8002E314 | 80066038 | 80067968 | that frame's strips come next (the next frame is read while it decodes) |
| `LoadImage` 0x8002A914, a0 = rectangle (x / 24 = strip), a1 = pixels | 800664A8 | 80067DE8 | hides the Japanese, draws the English into the strip |

`tools/captions.py` letters the captions, turns them into 4-bit pictures and adds code and data to the end of both
overlays: each is loaded whole, by its file's size, at 0x80063E68. The dance movie still runs at 4 vsyncs a frame.
Hiding: the karaoke bar and the two titles of `DC_00` are filled from the clean rows beside the text. `OP_01.STR` is
`OP_00.STR` byte for byte, sound included, except in the frames with cast captions (and frame 360), so `tools/movies.py`
copies those frames from there. Proof: `tests/test_captions.py` runs the routine and compares its pixels;
`sh tools/routes/movie_shots.sh` shows every movie in the emulator.

## Load buffers - from the code (allocations before each load)

| File | Buffer | Now |
|---|---|---|
| `OP.CHM`, whole | 0x37000 (0x800652B4) | 0x36E7C: **nearly full** |
| `M_CRD.CHM`, whole | 0x4E000 (0x8001587C and two more) | smaller than the original |
| `K_PAK.CHM`, whole | 0x8000 (0x800672FC) | smaller |
| `KEIKOKU.DVE` | 0x4000 (0x800651A0) | smaller |
| one entry of `MINI.CHM` | 0x64000 (0x80064364) | largest 0x5A000 |
| a face, entries 120-164 | 0x7800 (0x80069E30, 0x800703F0) | smaller |

`tools/pictures.py` refuses a build that goes over one of them.

## Rebuilding the disc

`mkpsxiso` rebuilds the unpacked disc byte-identical, voice and movie sectors included (`build.py --identity`).
`tools/disc.py` writes a disc with changed files: one that outgrows its old sectors moves to the filler at the end, every
other file keeps its sectors (`tests/test_build.py` compares the images sector by sector). Voice and movie files must
keep their size.

## Memory

- 0x800177F0, 0x100 bytes: the unpacked text of the current line. The script's return stack follows at 0x800178F0, so
  **an unpacked line must stay under 256 bytes** (verified in code: 0x8001771C, 0x80016F90).
- 0x801E7FF8: one of two script buffers (`debug.md`). The largest script is 0xC000 bytes (3). The warp and the viewer
  use offsets up to F000 and more in them without harm, and jump targets are 16-bit: a script may grow to 64 KB
  (that `CC` loads one that long: **guess** until a grown script runs).
- 0x800765A0-0x800A0000, behind the event overlay (behind the opening overlay from 0x800683CC): free. The heap starts at
  0x8015A000 (0x800113B8), and nothing writes here: `tools/debug/check.py` finds the captions put there unchanged in the
  state of every scene. The patch uses it up to about 0x80083000. What stands from 0x800A0000 on is not known.
- EXE zero runs: file 0x27448 (1056 bytes), 0x27DED (4203 bytes), 0x2E945 (1723 bytes, up to the end). **Guess**: they may be live
  tables; fill with a trap and tour before use.
- Disc space: `ZZZ3M.DMY` is 13,500 sectors of zeros and shrinks by the size of every file that moves there. Even
  `MINI.CHM` (9,245 sectors) fits with all the other archives.
