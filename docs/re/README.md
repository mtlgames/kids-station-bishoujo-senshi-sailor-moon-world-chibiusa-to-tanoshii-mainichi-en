# Reverse-engineering notes

One file per subsystem. Every finding is marked with how far it is proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely. Promote it to verified before code depends on it.

Addresses are for the dump in `rom.sha1`. EXE file offset = RAM address - 0x8000F800; EVENT.BIN file offset = RAM
address - 0x80063E68. `python -X utf8 tools/recon/check.py` proves the verified formats on the disc (phase-1 check).

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | files, archives, load addresses, free space, movies and drawing over them, voice | verified, free RAM partly guessed |
| [text.md](text.md) | character codes, control codes, text box, font, the English engine and its limits; the extracted files, room per script, Japanese that is not text (rows in nontext.tsv) | verified |
| [scripts.md](scripts.md) | event-script opcodes, expressions, commands, jump targets | verified |
| [debug.md](debug.md) | debug tool, screens and their states, variables, save layout | verified |
| [images.md](images.md) | DVE image format | verified |
| [graphics.md](graphics.md) | graphics-text survey (rows in graphics.tsv), movies, what needs redesign | verified |
