"""The English text engine: it changes only its own code, unpacks what gametext packs, and every letter has a glyph."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug"), str(ROOT / "tests")]
import dve  # noqa: E402
import engine  # noqa: E402
import evscript  # noqa: E402
import gametext  # noqa: E402
import r3000  # noqa: E402
import unpack  # noqa: E402
import viewer  # noqa: E402

BASE = 0x8000F800
ALL = "".join(engine.LETTERS)


@pytest.fixture(scope="module")
def exes():
    unpack.unpack()
    before = {name: (engine.TREE / name).read_bytes() for name in (engine.EXE, engine.EVENT)}
    return before, engine.patch(*before.values())


def run(exe, packed):
    """The unpacker at 0x8001771C (tests/r3000.py). Returns the unpacked bytes and the script position it leaves."""
    ram = bytearray(0x200000)
    ram[0xF800:0xF800 + len(exe)] = exe
    source, regs = 0x100000, [0x55555555] * 32
    regs[0], regs[31] = 0, 0x80000004
    ram[source:source + len(packed)] = packed
    struct.pack_into("<I", ram, 0x177D8, 0x80000000 | source)
    ram[0x177F0:0x178F0] = b"\xAA" * 0x100
    r3000.run(ram, 0x8001771C, regs, {0x80000004})
    out = ram[0x177F0:0x178F0]
    return bytes(out[:out.index(0)]), struct.unpack_from("<I", ram, 0x177D8)[0] - (0x80000000 | source)


def test_only_its_own_code_changes(exes):
    before, after = exes
    assert before.keys() == after.keys() == engine.CODES.keys()
    for name, (base, ranges) in engine.CODES.items():
        assert before[name] != after[name] and all(
            any(lo <= i + base < hi for lo, hi in ranges)
            for i, (a, b) in enumerate(zip(before[name], after[name], strict=True)) if a != b), name


def test_unpacker(exes):
    """English and Japanese lines come out of the patched routine as the decoder says, from start to end."""
    chars = evscript.char_table()
    cells = [ALL.translate({ord(c): None for c in "[]\\"})[:39], "A[circle]b\\nあ ♪ z~", "", "@"]
    english = [gametext.english(c) + b"\x15\0" for c in cells]
    japanese = {raw for _, data in list(evscript.scripts([]))[:12] for _, _, raw in gametext.lines(data, chars)}
    for raw in english + sorted(japanese):
        assert run(exes[1][engine.EXE], raw) == (viewer.unpacked(raw, chars), len(raw)), raw
    odd = b"\x13A\x13z\x05\x9F\x40\xE0\x41\0"  # raw codes, plain Shift-JIS
    assert run(exes[1][engine.EXE], odd) == (b"Az\x05\x9F\x40\xE0\x41", len(odd))


def test_font():
    head, palette, before, _ = dve.decode((engine.TREE / engine.FONT).read_bytes())
    after = dve.decode(engine.font())
    assert after[0] == head and after[1] == palette
    top = engine.FIRST_CELL // engine.PER_ROW * engine.CELL_H
    assert after[2][:top] == before[:top] and after[2][252:] == before[252:]
    shapes = {char: tuple(map(tuple, rows)) for char, (rows, _) in engine.glyphs().items()}
    assert len(set(shapes.values())) == len(ALL) == 95
    for char, (rows, advance) in engine.glyphs().items():
        assert 3 <= advance <= 7 or char in "!|:" "il.", (char, advance)
        assert not any(any(row[advance - 1:]) for row in rows), f"{char} runs into the next letter"


def test_limits():
    assert gametext.english("a" * 39 + "\\n" + "b" * 39)
    for cell in ("a" * 40, "a\\nb\\nc", "é", "漢", "[15]", "\\"):
        with pytest.raises(gametext.Bad):
            gametext.english(cell)
    assert engine.width("il|") == 6 and engine.width("あ") == 12
