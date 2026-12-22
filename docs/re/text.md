# Text: codes, box, font

All dialogue is inside the event scripts, inline after command 85 (`scripts.md`): no pointer table, only the scripts'
jump targets move when a line changes length. 3,520 text commands, 316 of them empty (they clear the box), 2,729 distinct, kana only (no kanji), horizontal.
List them: `python -X utf8 tools/evscript.py text`.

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
