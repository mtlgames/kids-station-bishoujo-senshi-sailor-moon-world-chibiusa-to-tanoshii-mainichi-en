# Text: codes, box, font

All dialogue is inside the event scripts, inline after command 85 (`scripts.md`): no pointer table, only the scripts'
jump targets move when a line changes length. 3,520 text commands, 316 of them empty (they clear the box), 2,729 distinct, kana only (no kanji), horizontal.
List them: `python -X utf8 tools/evscript.py text`.

## Extracted files - verified: `tests/test_text.py`

`tools/gametext.py` writes `script/NNN.tsv` (3,203 lines, 2,701 distinct with the save title) and `script/system.tsv`. Cell codes are
in its docstring. The code 15 that ends a spoken line is not shown; encoding puts it back. Not listed: 316 empty texts
and `225:1237`, a voiced pause with an empty box. The voice column is command B0's first two arguments, filled when B0
comes right before the line: the same voice id is the same recording (39 are used more than once), so give those lines
the same English. It does not tell who speaks: ids are grouped by length, not by character.

Every line re-encodes to its own bytes, all scripts rebuild identically with their jumps rewritten, and grown scripts
keep their commands and jump targets. Not proven yet: a grown script running in the game (phase 5's marker build).

**Room:** jump targets are 16-bit, so a script holds 64 KB. Only script 003 (kana chart, 815 lines) comes near: it has
38 bytes a line on average, about 18 letters while each letter costs two bytes. The next tightest has 261.

**Other Japanese in the programs** (`tools/recon/cstrings.py`): the save title is the only text shown. The rest is listed
in `nontext.tsv`: debug strings passed to printf (0x8002D88C, verified by their references), the library's 8x8 debug font,
and machine code that decodes by chance. The scripts' debug prints (command 93) are never shown either.

**Save title:** EXE 0x80015434 formats it with `%s` into a card header field of 64 bytes. Its slot takes 47 bytes and
00; a longer one must be moved and the `lui`/`addiu` pair at 0x80015434 changed.

## Packed codes - verified: lines read off the screen decode exactly (`tools/recon/check.py`, SEEN)

`0x8001771C` unpacks a line into Shift-JIS at 0x800177F0:

| Byte | Meaning |
|---|---|
| 00 | end |
| 01-3F | copied as is, except 13 |
| 13 xx | copies xx raw |
| 40-7F, A0-DF | index (byte - 0x40) into the 160-entry table of 2-byte characters at 0x80017990 (EXE file 0x8190) |
| 80-9F, E0-FF | copied with the byte after it: plain Shift-JIS |

So an ASCII letter (41-7A) needs `13 xx` today: two bytes a letter. The unpacked line is limited to 256 bytes.

## Codes after unpacking - verified in code (0x800648D0 types a line, 0x80012148 draws it)

| Code | Meaning | Used in the script |
|---|---|---|
| 01-08 | switch palette | no |
| 0C | clear the box, back to line 1 | no |
| 0D | next line | yes |
| 0F, 10, 11, 12 | button icons circle, cross, square, triangle, 12 px (font cells 0x71-0x74) | 11: 123, 12: 122, 0F: 79, 10: 20 |
| 15 | line done, wait for the button or the voice | 2,843 lines end with it |

`85 01` (2,844) = spoken line, `85 00` (676) = line that stays up: menu help, or empty.

## Box

Typed one character at a time into three line buffers of 40 bytes (0x800759E8, +0x28 each); **two are drawn**, at x = 70,
y = 185 and 205, inside a box about 188 px wide. Full-width characters advance 12 px, single-byte ones 6 px. So a line holds
15 full-width or about **31 half-width characters**, and never more than 39 bytes. The longest original line is 15
characters, and no original text has more than two lines. Exact limits are measured in phase 5.

## Font - verified: `DATA/HMKKNJ.DAT` is a 256x256 8bpp DVE image

12x12 cells, 21 to a row, in the drawing code's own order: symbols from Shift-JIS 8140, button icons, half-width digits,
full-width digits, Latin, hiragana, katakana. The last two rows are a **6 px Latin alphabet the game already draws**:
A-Z a-z then `, . ' - ! ?`. In 0x80012148 a single byte maps to a 6 px glyph:

| Characters | Glyph (6 px units, 42 to a row) |
|---|---|
| 0-9 | byte + 0xBA |
| A-Z | byte + 0x2B3 |
| a-z | byte + 0x2AD (g p q y sit 1 px lower) |
| , . ' - ! ? | 0x328-0x32D |
| anything else, space included | nothing drawn, 6 px advance |

English therefore needs no new text engine: ASCII works at fixed 6 px. Missing glyphs (`"`, `:`, `~`, `&`, `(`, `)`)
would need font cells and a small code patch. VWF is a phase-5 decision.
