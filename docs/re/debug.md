# Debug tool and the game state behind it

Everything here is **verified** by use: `python -X utf8 tools/debug/check.py` reaches every scene, loads every edited
save and types every line with these addresses. Lines marked guess are not.

| Tool (`tools/debug/`) | Use |
|---|---|
| `warp.lua` + `scenes.lua` | from a cold boot to a scene (command in `AGENTS.md`); `--var STAY=1` to go on from there |
| `scenes.tsv` | proof byte and frame budget of each scene; written by `scene_table.py` after a change in `scenes.lua` |
| `viewer.py` + `viewer.lua` | any line (`202:048d`, script:offset) typed by the game in its own box, compared with the decoder |
| `save.py` | show or build a memory card with any progress; `cases` writes the stress saves |
| `check.py [CUE]` | all of it on one image; states and proof shots land in `work/states` |
| `boxes.lua` | with `warp.lua` on the marker disc: a shot of every line once it is typed; run by `tools/boxcheck.py shots` |
| `tour.lua` | with `warp.lua`: plays a scene by itself; run by `tools/tour.py` |
| `play_time.lua` | sets the play time on the parents' screen, for the stress shots |

`tools/tour.py` plays the scenes by itself (`tour.lua` after `warp.lua`): random keys, a shot of every new line and sprite.
Its seed sets three things, because a run of one kind sees only part of an event: the keys, the difficulty (`SKILL`, held in
the save's six skills) and the state of the random generator (`RAND`: the game only uses the BIOS's `rand()`, state at 0x80009010, and never
seeds it, so runs that take as long draw the same).

**On a changed build:** marks name an instruction ("2nd A6", "1st pad read"), not an offset, so they survive edits to
the text. They don't survive added or removed instructions of that kind. The code addresses in `warp.lua`
(`MOVIE_CALLS`) belong to `OPENING.BIN`: check them if that file is ever patched.
What an event draws at random (order of questions, colours, fortunes) follows loading times, so it differs between
builds: a scene behind a mini-game goes round the buttons, takes `any` of the marks or holds the deciding variable
(`hold`). A draw used in the same frame is over before `hold` can act: `poke` changes the loaded script instead (`blue_202`).
Bank 12 [CE] is the player's choice in 232 and 234; bank 14 [1] the colour asked for and [2]-[4] the doors in 235.

## Overlays

Both load at 0x80063E68; the first word tells which: `\MOV` opening, `\DAT` event. `$gp` = 0x8003E098.

### Opening

State byte 0x8003E180:

| State | Screen | Sub-state |
|---|---|---|
| 00 | Kids Station movie | |
| 10 | health notice | 0x80068321, 0x80068322 |
| 11 | memory-card notice, check, load, notice on the saving mark | 0x80068324 (0-8, FF) |
| 20 | opening movie: `OP_00` and `OP_01` **in turns** (byte 0x80068320). Cross skips it; circle and start don't | |
| 40 | title | 0x80068328 (11: waits for a button) |
| 50 | leaving for the event overlay | |
| 60 | back from it | |
| 80 | parents' screen; opened by a face button of the **second** controller at the title | |

Movies are played by 0x8006773C; its three calls (0x8006449C, 0x8006451C, 0x80064540) can be zeroed to skip them.

### Memory-card messages

0x8003E1C8 (word) = `M_CRD.CHM` entry to show, 0x8003E1C4 = the one last loaded. Writing the first shows any message,
but only once the check is over: during it the game writes its own number every frame, and the bytes then agree with
yours while the screen doesn't.
Seen: 0B checking, 0C no card, 0D broken card, 0F full, 10 loading, 12 and 13 the same when saving, 15 goes on without
saving, 1F could not load, 23 loaded. Card state 0x8003E1B8, result 0x8003E1BC. Code: EXE 0x800150B8-0x80016AA0
(load loop 0x80015FE4, save loop 0x80016434).

### Event

- Interpreter: position 0x800177D8, running 0x800177DC, wait 0x800177DE, return stack pointer 0x800177E4, script base
  0x800177E8.
- **Two script buffers of 64 KB** (pointers 0x800751A0, 0x800751B4). `CC` loads a script into the one not in use, `CD`
  enters it. The viewer loads scripts with `CC` and never enters them. The warp writes `CC n`, wait for `B8`, `CD` into
  the free tail of the current buffer (offset F000) and points the interpreter there, so the game does its own change
  of scene.
- Command 96 runs in steps: byte 0x80075185, 0 when finished. Title card on screen: 0A-0C (stories, with rock, scissors,
  paper), 21 (battles). 0x80076468 = `MINI.CHM` entry loaded: the proof byte. Script 7 has no 96 and leaves FF.
- Stories show one of `MINI/171`-`178` at random; battles have their own (`189`-`199`).
- Script 6 crashes when entered without variable 89 set: the main menu normally loads its images in advance (`B7`).

## Variables

Address = 0x8003E5C0 + (bank - 0x11) * 0x200 + index * 2. Bank 11 holds the progress; hex indices:

| Index | Meaning |
|---|---|
| 02-25 | event 202-237 played: unlocks its mini-game |
| 59 | reward for all 24 stories given |
| 63 | 0 story, 1 mini-game album: the event starts as its mini-game only |
| 64 | place chosen in the story select, 0-7 (two on each of its four screens) |
| 65-84 | the 32 stickers, 4 for each place |
| 85 | back from an event: story select gives the sticker and saves |
| 86, 8A, 8C, 8D | introduction heard: main menu, mini-game album, story select, sticker album |
| 87, 88 | other games: introduction heard (which half is which: **guess**) |
| 89 | who loaded the menu's images |
| 8E | number of the event - 202 |
| 91, 92 | group and place in the mini-game album |
| 98 | number of the battle (226-237), else 0 |

## Save

Card file `BISLPS-03317`, one block: header and three icon frames, then 0x100 bytes at 0x200. In RAM the block is where
0x8003E1D0 points.

| Offset | What |
|---|---|
| 00, FC | u32 checksum, twice: sum of the bytes 1F-F8 |
| 04 | play time: 0 no limit, 1-4 = 30, 60, 90, 120 minutes |
| 05-0A, 0B-10 | right answers and tries in six subjects (numbers, words, shapes, colours, manners, games), 0-99 |
| 12-1D | six s16 skills, -50 to 50: the difficulty word of the parents' screen |
| 1E | button lesson seen: the game starts at the main menu instead of event 201 |
| 1F-44, 45-C6, C7-F8 | variables 00-25, 46-C7, C8-F9 of bank 11, a byte each |

The game checks the checksum and these ranges, not the header, so `save.py` builds cards with a blank icon. The file's
title in the header is Japanese (EXE file offset 0xC4C): only the console's card manager shows it.
