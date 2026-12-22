# Event scripts

Verified: `python -X utf8 tools/evscript.py check` decodes all 45 scripts to their end with every jump on an instruction
start, and scripts 0 and 201 end exactly at the sizes of `EVE_000.EVE` (0x980) and `EVE_201.EVE` (0x1E84).
Interpreter: EXE 0x80016E94; commands: EVENT.BIN, table of 94 handlers at RAM 0x80072E78.

Scripts: 0 main menu, 1 story select, 2 talk, 3 the talk's answers, 4 sticker album, 5 mini-game album, 6 other games
and the kana chart, 7 goodbye (time is up), 201 button lesson, 202-225 everyday stories, 226-237 Sailor battles.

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

Debug strings show the bank names: `f[...]` is bank 14 (`f[100]` = the stage step), `p[...]` a parameter bank.
