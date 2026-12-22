# Event scripts

Verified: `python -X utf8 tools/evscript.py check` decodes all 45 scripts to their end with every jump on an instruction
start, and scripts 0 and 201 end exactly at the sizes of `EVE_000.EVE` (0x980) and `EVE_201.EVE` (0x1E84).
Interpreter: EXE 0x80016E94; commands: EVENT.BIN, table of 94 handlers at RAM 0x80072E78.

Scripts: 0 main menu, 1 story select, 2 talk, 3 kana chart (choice of team, then the chart), 4 sticker album, 5 mini-game
album, 6 other games (menu for 2, 3, 5 and the dance movie), 7 goodbye (time is up), 201 button lesson, 202-225 everyday stories, 226-237 Sailor battles.

After the last reachable instruction an entry holds stale bytes of an older build: stop at the end `reach()` finds.

## Opcodes below 80

| Op | Arguments | Meaning |
|---|---|---|
| 00 | - | end |
| 01, 05 | expression, u16 | go to the offset when the expression is **false** |
| 02 | - | yield a frame |
| 03 | expression | return, after evaluating |
| 04 | - | return |
| 06 | u16 | goto |
| 07 | u16 | gosub |
| 08 | - | drop the return address |
| 11-14 | expression (index), byte, expression | set variable bank 11-14: 2F `=`, 1C `+=`, 1D `-=`, 1E `++`, 1F `--` (the last two take no value) |

**Every u16 above is an offset from the script's start: these are the only pointers to fix when text changes length.**
No other argument is a script offset (all word arguments of commands were listed and are ids, sizes or times).

## Expressions

Tokens until 00: `10 lo hi` number; `11`-`14` variable, followed by an index expression with its own 00; `24` ( `25` );
`20 21 22 23 30` + - * / %; `29`-`2E` comparisons (29 ==, 2E !=); `26 27 28` xor, and, or; a byte ≥ 80 runs that command
and uses its result.

## Commands (80-DD)

Argument layouts are the `ARGS` table and `extra()` in `tools/evscript.py`, read from each handler (`tools/recon/handlers.py`,
`argflow.py`). Those that matter for the translation:

| Op | Arguments | Meaning |
|---|---|---|
| 85 | byte, packed text | text line (`text.md`) |
| B0 | u16, byte, u16 | voice line; almost always right before its 85 |
| 90 | u16 | wait |
| 96 | MINI entry, -1, BGM name, volume, -1 | set up the scene; first command of an event |
| A3, BF, C9, CA | slot, sub-code, more by sub-code | move and animate sprites |
| 93, C6 | string, expression | debug print, never shown |
| 91 | byte, byte | read the pad: 20 circle, 40 cross, 80 square, 10 triangle |
| A6 | expression | yes/no question; the script then tests variable 0 of bank 14 |
| CC, B8, CD | expression; -; - | load a script into the spare buffer; still loading?; enter it |
| B7 | expression | load a MINI entry in advance |
| D5 | expression | movie: 0-5 = `MK_00`-`MK_05`, 6 = `DC_00` |
| D1 | n, byte | draw a question (0x8006AB04): `f[1]` = one of 0 to n-1, `f[2]`-`f[4]` = three answers, `f[1]` among them (second byte 1: not in `f[2]`). The number is the last draw (0x80076418) + 1 to n-1, mod n: never the same question twice running, and never number 0 as the first draw after a boot |
| CB | - | "well done" animation of a mini-game |
| 9C | expression | save to the memory card |
| 98 | - | is the play time over? |
| 9E | byte | back to the title |

In expressions, `A1 n` is the difficulty of subject n (0 numbers, 1 words, 2 shapes, 3 colours, 4 manners, 5 games): 0 easy,
1 normal, 2 hard, from the six skills of the save (`debug.md`). Events 202-225 read it into bank 12 [C9] at their start;
it decides which questions they ask and how many answers they show. The battles 226-237 set [C9] themselves.

Debug strings show the bank names: `f[...]` is bank 14 (`f[100]` = the stage step), `p[...]` a parameter bank. Bank 11
is saved: its variables are in `debug.md`.

## When a battle comes

Verified in play (playtests of 2026-12-23: 227, 230 and 231 came up by themselves once a skill was held low): command `DC`
(EVENT.BIN 0x8007219C) at the end of a story's third event reads the save's six skills (`debug.md`, "Save"), not the story.
Skill -20 or lower: battle 226 + skill number; else 20 or higher: 232 + skill number; else none. Each event moves its own skill (up 5
without a mistake, down with them), so a new save sees no battle for several stories. The chapters of `docs/synopsis.md` pair
battles with stories only for reading.
