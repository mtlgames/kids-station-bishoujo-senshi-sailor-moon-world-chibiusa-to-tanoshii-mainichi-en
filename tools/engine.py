"""The English text engine: font sheet, letter widths and the patched programs.Notes: docs/re/text.md, code: asm/text.asm.

    python -X utf8 tools/engine.py sheet OUT.png     the font as built, 3x
    python -X utf8 tools/engine.py width "TEXT"      pixels a line takes in the text box

ASCII 20-7E goes into the last three rows of the game's font image, one 6x12 cell each, pushed to the left. Letters
come from the game's own 6 px alphabet; tools/font/glyphs.txt holds the ones drawn for this translation.
"""
import argparse
import re
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import dve

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
FONT, EXE, EVENT = "DATA/HMKKNJ.DAT", "SLPS_033.17", "EVENT.BIN"
CELL_W, CELL_H, PER_ROW = 6, 12, 42
FIRST_CELL = 18 * PER_ROW           # cell of the space
LETTERS = [chr(c) for c in range(0x20, 0x7F)]
LOW = "gpqy"                        # the original code draws these 1 px lower than their cells
SPACE = 3                           # a space adds this to the 1 px gap behind every letter
WIDE = 12                           # full-width characters and button icons
LINE_PX = 180                       # what a line may take in the text box
ASCII_CODE = 0x14                 # from here to its end a packed line is plain ASCII; unused in the original scripts
FULL = [(0x8140, 0x6D), (0x824F, 10), (0x8260, 26), (0x8281, 26), (0x829F, 0x53), (0x8340, 0x57)]
INK = {".": 0, "+": 8, "#": 15}
# What asm/text.asm may change: program -> (RAM address of its first byte, [ranges])
CODES = {EXE: (0x8000F800, [(0x8001771C, 0x800177D8), (0x80012268, 0x800122DC), (0x800123B0, 0x80012414),
                            (0x800124C4, 0x800124CC)]),
         EVENT: (0x80063E68, [(0x800648F4, 0x800648F8), (0x80064A78, 0x80064AF4)])}


class Bad(ValueError):
    pass


def original_cell(char):
    """Font cell of a character in the game's own 6 px alphabet, None if it has none."""
    c = ord(char)
    if char.isdigit():
        return c + 0xBA
    if "A" <= char <= "Z":
        return c + 0x2B3
    if "a" <= char <= "z":
        return c + 0x2AD
    return 0x328 + ",.'-!?".index(char) if char in ",.'-!?" else None


def drawn():
    """glyphs.txt: character -> 12 rows of pixel values."""
    out, rows = {}, None
    for number, line in enumerate((ROOT / "tools/font/glyphs.txt").read_text(encoding="utf-8").splitlines(), 1):
        head = re.fullmatch(r"= (.) (\d+)", line)
        if head:
            rows = out[head[1]] = [[] for _ in range(int(head[2]))]
        elif rows is not None:
            if set(line) - INK.keys() or not 0 < len(line) <= CELL_W or len(rows) == CELL_H:
                raise Bad(f"glyphs.txt:{number}: {line!r}")
            rows.append([INK[c] for c in line])
        elif not line.startswith("# "):
            raise Bad(f"glyphs.txt:{number}: {line!r}")
    return {c: [(r + [0] * CELL_W)[:CELL_W] for r in rows + [[]] * (CELL_H - len(rows))] for c, rows in out.items()}


@cache
def glyphs():
    """Character -> (12 rows of 6 pixel values pushed to the left, advance)."""
    rows, own, out = dve.decode((TREE / FONT).read_bytes())[2], drawn(), {" ": ([[0] * CELL_W] * CELL_H, SPACE)}
    for char in LETTERS[1:]:
        if char in own:
            cell = own[char]
        else:
            at = original_cell(char)
            if at is None:
                raise Bad(f"no glyph for {char!r}")
            y, x = at // PER_ROW * CELL_H, at % PER_ROW * CELL_W
            cell = [list(rows[y + i][x:x + CELL_W]) for i in range(CELL_H)]
            if char in LOW:
                cell = [[0] * CELL_W] + cell[:-1]
        inked = [x for x in range(CELL_W) if any(row[x] for row in cell)]
        left = inked[0]
        out[char] = [row[left:] + [0] * left for row in cell], inked[-1] - left + 2
    return out


def font():
    """The font image with the ASCII rows."""
    head, palette, rows, _ = dve.decode((TREE / FONT).read_bytes())
    rows = [bytearray(r) for r in rows]
    for n, char in enumerate(LETTERS):
        y, x = divmod(FIRST_CELL + n, PER_ROW)
        for i, line in enumerate(glyphs()[char][0]):
            rows[y * CELL_H + i][x * CELL_W:(x + 1) * CELL_W] = bytes(line)
    return dve.encode(head, palette, [bytes(r) for r in rows])


@cache
def symbols():
    """Shift-JIS codes the drawing code finds in its list at 0x800367E0 (code, cell; ends with FFFF)."""
    exe, at, out = (TREE / EXE).read_bytes(), 0x800367E0 - 0x8000F800, set()
    while (code := int.from_bytes(exe[at:at + 4], "little")) != 0xFFFF:
        out.add(code)
        at += 8
    return out


def in_font(char):
    """Whether the game draws this full-width character (the ranges tested at 0x800124CC, and its list)."""
    raw = char.encode("cp932", "ignore")
    code = int.from_bytes(raw)
    return len(raw) == 2 and (any(first <= code < first + n for first, n in FULL) or code in symbols())


def width(line):
    """Pixels a line of characters takes: ASCII by its glyph, the button icons and anything else 12."""
    return sum(glyphs()[c][1] if c in glyphs() else WIDE for c in line)


def patch(exe, event):
    """asm/text.asm over the two programs: {path on the disc: bytes}."""
    with tempfile.TemporaryDirectory() as tmp:
        files = {name: Path(tmp) / name for name in ("EXE_IN", "EXE_OUT", "EVENT_IN", "EVENT_OUT", "WIDTHS")}
        files["EXE_IN"].write_bytes(exe)
        files["EVENT_IN"].write_bytes(event)
        files["WIDTHS"].write_bytes(bytes(glyphs()[c][1] for c in LETTERS) + b"\0")
        names = [arg for name, path in files.items() for arg in ("-strequ", name, path.as_posix())]
        r = subprocess.run([str(next((ROOT / "tools/armips").glob("armips*"))), str(ROOT / "asm/text.asm"),
                            "-erroronwarning", "-equ", "ASCII_CODE", str(ASCII_CODE), "-equ", "FIRST_CELL",
                            str(FIRST_CELL), *names], capture_output=True, text=True)
        if r.returncode:
            raise Bad(f"armips: {r.stdout}{r.stderr}")
        return {EXE: files["EXE_OUT"].read_bytes(), EVENT: files["EVENT_OUT"].read_bytes()}


def sheet(path):
    from PIL import Image
    rows = dve.decode(font())[2]
    im = Image.frombytes("L", (256, 256), bytes(min(255, v * 17) for r in rows for v in r))
    im.crop((0, 204, 256, 256)).resize((1024, 208), 0).save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheet", "width"])
    ap.add_argument("arg")
    a = ap.parse_args()
    if a.cmd == "sheet":
        sheet(a.arg)
    else:
        print(width(a.arg))


if __name__ == "__main__":
    main()
