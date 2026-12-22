"""The game's text: disc -> script/*.tsv -> disc. Codes: docs/re/text.md, format of the files: docs/re/scripts.md.

    python -X utf8 tools/gametext.py dump     write script/NNN.tsv (one per event script) and script/system.tsv;
                                              English already in them is kept, and a lost row with English is an error
    python -X utf8 tools/gametext.py stats    lines, repeats and voices per file

Cells: `\\n` is a line break; [circle] [cross] [square] [triangle] are the button icons; [XX] any other byte. The code 15
that ends every spoken line (wait for the button) is not shown: encoding puts it back where the original has it.
Empty lines (they clear the box) are not listed. The columns are id, voice, en, jp: jp is last and never empty, so
an editor that trims trailing tabs can't drop a column.
"""
import argparse
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import archive
import engine
import evscript
import wordtiles

ROOT = Path(__file__).resolve().parents[1]
TREE = evscript.TREE
SCRIPT = ROOT / "script"
FIELDS = ["id", "voice", "en", "jp"]
EXE, EVP = "SLPS_033.17", "DATA/EVE_M.EVP"
SINGLES = {0: "DATA/EVE_000.EVE", 201: "DATA/EVE_201.EVE"}  # copies of these scripts outside the archive
TITLE_AT, TITLE_SIZE = 0xC4C, 48  # save title in the EXE: Shift-JIS, 00-terminated, the next string follows
WAIT = 0x15
NAMED = {0x0F: "[circle]", 0x10: "[cross]", 0x11: "[square]", 0x12: "[triangle]", 0x0D: "\\n"}
CODES = {name: code for code, name in NAMED.items()}
PIECE = re.compile(r"\\n|\[[^\]]*\]|.", re.S)
UNPACKED = 255  # bytes the game's line buffer takes before it runs into the return stack
ROWS, ROW_BYTES = 2, 39  # lines the box shows, bytes a typed line takes before it runs into the next


class Bad(ValueError):
    pass


def plain(c):
    """Bytes below 80 a cell shows as themselves; the rest of them need [XX]."""
    return 0x20 <= c < 0x7F and chr(c) not in "[]\\"


def decode(raw, chars):
    """Packed text without its 00 -> cell. Forms encode() would not choose come out as [XX], so nothing is lost."""
    out, i = "", 0
    while i < len(raw):
        c, i = raw[i], i + 1
        if c == 0x13:
            code, i = raw[i:i + 1], i + 1
            out += chr(code[0]) if code and 0x40 <= code[0] and plain(code[0]) else f"[13{code.hex()}]"
        elif c in NAMED:
            out += NAMED[c]
        elif c < 0x40:
            out += chr(c) if plain(c) else f"[{c:02x}]"
        else:
            packed = c < 0x80 or 0xA0 <= c < 0xE0
            code, i = (chars[c - 0x40], i) if packed else (raw[i - 1:i + 1], i + 1)
            stored = raw[i - 1:i] if packed else raw[i - 2:i]
            try:
                char = code.decode("cp932")
            except UnicodeDecodeError:
                char = ""
            if len(char) == 1 and pack(char, chars) == stored:
                out += char
            else:
                out += f"[{stored.hex()}]"
    return out


def pack(char, chars):
    """One character as the packed text stores it."""
    code = char.encode("cp932")
    if len(code) == 2:
        return bytes([chars.index(code) + 0x40]) if code in chars else code
    if not plain(code[0]):
        raise UnicodeEncodeError("cp932", char, 0, 1, "no such character in the game")
    return code if code[0] < 0x40 else b"\x13" + code


def encode(cell, chars):
    """Cell -> packed text without its 00."""
    out, size = b"", 1  # 1: the wait code
    for piece in PIECE.findall(cell):
        size += len(piece.encode("cp932", "replace")) if len(piece) == 1 else 1
        if piece in CODES:
            out += bytes([CODES[piece]])
        elif len(piece) > 1:
            try:
                code = bytes.fromhex(piece[1:-1])
            except ValueError:
                raise Bad(f"unknown code {piece} in {cell!r}") from None
            if not code or 0 in code:
                raise Bad(f"{piece} would end the text early in {cell!r}")
            out += code
        else:
            try:
                out += pack(piece, chars)
            except UnicodeEncodeError:
                raise Bad(f"{piece!r} is not a character of the game, in {cell!r}") from None
    if size > UNPACKED:
        raise Bad(f"{size} bytes unpacked, the buffer takes {UNPACKED}: {cell!r}")
    return out


def english(cell):
    """English cell -> packed text without its 00: engine.ASCII_CODE, then one byte a letter (asm/text.asm). Kana and
    symbols of the font may stand between the letters. The game draws two lines of at most 39 bytes each."""
    out, rows = bytes([engine.ASCII_CODE]), [0]
    for piece in PIECE.findall(cell):
        if piece == "\\n":
            code = bytes([CODES[piece]])
            rows.append(0)
        elif piece in CODES:
            code = bytes([CODES[piece]])
        elif len(piece) > 1:
            raise Bad(f"unknown code {piece} in {cell!r}")
        elif piece in engine.glyphs() and piece not in "[]\\":
            code = piece.encode("ascii")
        elif engine.in_font(piece):
            code = piece.encode("cp932")
        else:
            raise Bad(f"{piece!r} is not in the font, in {cell!r}")
        out += code
        rows[-1] += len(code) if piece != "\\n" else 0
    if len(rows) > ROWS:
        raise Bad(f"{len(rows)} lines, the box shows {ROWS}: {cell!r}")
    if max(rows) > ROW_BYTES:
        raise Bad(f"{max(rows)} bytes in a line, the buffer takes {ROW_BYTES}: {cell!r}")
    return out


def to_cell(raw, chars):
    """Stored text (with its 00) -> (cell, whether the line ended with the wait code)."""
    body = raw[:-1]
    waits = body.endswith(bytes([WAIT]))
    return decode(body[:-1] if waits else body, chars), waits


def from_cell(cell, waits, chars):
    return encode(cell, chars) + (bytes([WAIT]) if waits else b"") + b"\0"


def lines(data, chars):
    """(offset, voice, stored text) of every text command of a script, empty ones too."""
    script, voice = evscript.Script(data, chars), ""
    for at, op, args in script.sweep():
        if op == 0x85:
            yield at, voice, args[1][1]
        voice = f"{args[0]:x}:{args[1]:x}" if op == 0xB0 else ""


def rebuild(data, new, chars):
    """The script with the stored texts {offset: bytes} in place of its own and every jump target moved along.

    Ends at the last reachable instruction: the stale bytes behind it are not carried over."""
    script, out, moved, fixes = evscript.Script(data, chars), bytearray(), {}, []
    left = dict(new)
    for at, op, args in script.sweep():
        moved[at] = len(out)
        fixes += [(len(out) + where - at, to) for where, to in script.jumps]
        script.jumps.clear()
        if op == 0x85 and at in left:
            out += data[at:at + 2] + left.pop(at)
        else:
            out += data[at:script.pos]
    moved[script.pos] = len(out)
    if left:
        raise Bad(f"no text command at {', '.join(f'{at:04x}' for at in sorted(left))}")
    if len(out) > 0x10000:
        raise Bad(f"{len(out):#x} bytes: jump targets are 16-bit")
    for where, to in fixes:
        struct.pack_into("<H", out, where, moved[to])
    return bytes(out)


def title(exe):
    raw = exe[TITLE_AT:TITLE_AT + TITLE_SIZE]
    return raw[:raw.index(0)].decode("cp932")


def title_bytes(text):
    """The console's card screen draws the title, not the game: letters go in full-width, as in the Japanese one."""
    raw = "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text).encode("cp932")
    if len(raw) >= TITLE_SIZE:
        raise Bad(f"save title: {len(raw)} bytes, the slot takes {TITLE_SIZE - 1} (23 letters): {text!r}")
    return raw.ljust(TITLE_SIZE, b"\0")


def extract():
    """The rows of every script/ file, without English: {stem: [row]}."""
    chars, out = evscript.char_table(), {}
    for slot, data in archive.Archive((TREE / EVP).read_bytes()).items():
        rows = []
        for at, voice, raw in lines(data, chars):
            cell = to_cell(raw, chars)[0]
            if cell:
                rows.append({"id": f"{slot:03d}:{at:04x}", "voice": voice, "en": "", "jp": cell})
        out[f"{slot:03d}"] = rows
    out["system"] = [{"id": "exe:save_title", "voice": "", "en": "", "jp": title((TREE / EXE).read_bytes())}]
    return out


def read(path):
    """Rows of one script file. Plain tabs, no quoting."""
    head, *body = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    if head.split("\t") != FIELDS:
        raise Bad(f"{path.name}: columns {head.split(chr(9))}, expected {FIELDS}")
    rows = []
    for number, line in enumerate(body, 2):
        cells = line.split("\t")
        if len(cells) != len(FIELDS):
            raise Bad(f"{path.name}:{number}: {len(cells)} columns, expected {len(FIELDS)}")
        rows.append(dict(zip(FIELDS, cells)))
    return rows


def write(path, rows):
    text = "".join("\t".join(row[f] for f in FIELDS) + "\n" for row in [dict(zip(FIELDS, FIELDS)), *rows])
    path.write_text(text, encoding="utf-8", newline="\n")


def dump(folder=SCRIPT):
    folder.mkdir(exist_ok=True)
    fresh = {stem: rows for stem, rows in extract().items() if rows}
    english = {}
    for path in folder.glob("*.tsv"):
        english |= {row["id"]: row["en"] for row in read(path) if row["en"]}
    lost = english.keys() - {row["id"] for rows in fresh.values() for row in rows}
    if lost:
        raise Bad(f"English for lines that no longer exist: {' '.join(sorted(lost)[:10])}")
    for stem, rows in fresh.items():
        for row in rows:
            row["en"] = english.get(row["id"], "")
        write(folder / f"{stem}.tsv", rows)
    return fresh


def changes(folder=SCRIPT, field="en"):
    """The files on the disc that the English changes: path -> bytes. Nothing translated, nothing changed.
    field="jp" puts the Japanese back through the same path (a test), without the English engine."""
    chars, new, exe = evscript.char_table(), {}, None
    for path in sorted(folder.glob("*.tsv")):
        for row in read(path):
            if not row[field]:
                continue
            where, at = row["id"].split(":")
            if where == "exe":
                exe = bytearray((TREE / EXE).read_bytes())
                exe[TITLE_AT:TITLE_AT + TITLE_SIZE] = title_bytes(row[field])
            else:
                new.setdefault(int(where), {})[int(at, 16)] = row[field]
    out, pack_ = {}, archive.Archive((TREE / EVP).read_bytes())
    for slot, cells in new.items():
        data = pack_[slot]
        waits = {at: to_cell(raw, chars)[1] for at, _, raw in lines(data, chars)}
        stray = cells.keys() - waits.keys()
        if stray:
            raise Bad(f"script {slot}: no text command at {', '.join(f'{at:04x}' for at in sorted(stray))}")
        texts = {}
        for at, cell in cells.items():
            try:
                raw = encode(cell, chars) if field == "jp" else english(cell)
                texts[at] = raw + (bytes([WAIT]) if waits[at] else b"") + b"\0"
            except Bad as e:
                raise Bad(f"{slot:03d}:{at:04x}: {e}") from e
        body = rebuild(wordtiles.patch(slot, data) if field == "en" else data, texts, chars)
        if body != data[:len(body)]:
            pack_[slot] = body
            if slot in SINGLES:
                out[SINGLES[slot]] = body
    if new:
        out[EVP] = pack_.dump()
        if field == "en":
            programs = engine.patch(bytes(exe or (TREE / EXE).read_bytes()), (TREE / engine.EVENT).read_bytes())
            exe, out[engine.EVENT], out[engine.FONT] = programs[EXE], programs[engine.EVENT], engine.font()
    if exe:
        out[EXE] = bytes(exe)
    return {path: blob for path, blob in out.items() if blob != (TREE / path).read_bytes()}


def stats():
    every, total = Counter(), 0
    for path in sorted(SCRIPT.glob("*.tsv")):
        rows = read(path)
        total += len(rows)
        every.update(row["jp"] for row in rows)
        print(f"{path.stem}: {len(rows)} lines, {sum(bool(r['en']) for r in rows)} in English, "
              f"{sum(bool(r['voice']) for r in rows)} voiced")
    print(f"{total} lines, {len(every)} distinct")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["dump", "stats"])
    if ap.parse_args().cmd == "dump":
        print(f"{sum(map(len, dump().values()))} lines -> {SCRIPT.relative_to(ROOT)}")
    else:
        stats()


if __name__ == "__main__":
    try:
        main()
    except Bad as e:
        sys.exit(f"gametext: {e}")
