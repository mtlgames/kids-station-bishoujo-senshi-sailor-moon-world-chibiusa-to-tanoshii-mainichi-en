"""The English text engine: it changes only its own code, unpacks what gametext packs, and every letter has a glyph."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import dve  # noqa: E402
import engine  # noqa: E402
import evscript  # noqa: E402
import gametext  # noqa: E402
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
    """The unpacker at 0x8001771C on a small MIPS interpreter with the R3000's load delay: a value loaded is not there
    yet for the next instruction. Returns the unpacked bytes and the script position it leaves."""
    ram = bytearray(0x200000)
    ram[0xF800:0xF800 + len(exe)] = exe
    source, regs = 0x100000, [0x55555555] * 32
    regs[0] = 0
    ram[source:source + len(packed)] = packed
    struct.pack_into("<I", ram, 0x177D8, 0x80000000 | source)
    ram[0x177F0:0x178F0] = b"\xAA" * 0x100
    regs[31], pc, nxt, late = 0x80000004, 0x8001771C, 0x80017720, None
    for _ in range(20000):
        if pc == 0x80000004:
            out = ram[0x177F0:0x178F0]
            return bytes(out[:out.index(0)]), struct.unpack_from("<I", ram, 0x177D8)[0] - (0x80000000 | source)
        w = struct.unpack_from("<I", ram, pc & 0x1FFFFF)[0]
        op, rs, rt, rd, sa, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = (w & 0xFFFF) - (w & 0x8000) * 2
        after, load, to, value = nxt + 4, None, 0, 0
        a, b, signed = regs[rs], regs[rt], regs[rs] - (regs[rs] >> 31 << 32)
        at = (a + imm) & 0x1FFFFF
        if op == 0 and fn in (0x00, 0x21):
            to, value = rd, b << sa if fn == 0 else a + b
        elif op == 0 and fn == 0x08:
            after = a
        elif op in (4, 5):
            after = nxt + imm * 4 if (a == b) == (op == 4) else after
        elif op == 2:
            after = pc & 0xF0000000 | (w & 0x3FFFFFF) << 2
        elif op in (8, 9, 10, 13, 15):
            to, value = rt, {8: a + imm, 9: a + imm, 10: int(signed < imm), 13: a | w & 0xFFFF, 15: imm << 16}[op]
        elif op in (0x23, 0x24):
            load = rt, struct.unpack_from("<I", ram, at)[0] if op == 0x23 else ram[at]
        elif op == 0x28:
            ram[at] = b & 0xFF
        elif op == 0x2B:
            struct.pack_into("<I", ram, at, b)
        else:
            raise AssertionError(f"{pc:08x}: {w:08x} not known to this test")
        if late:
            regs[late[0]] = late[1]
        if to:
            regs[to] = value & 0xFFFFFFFF
        late, pc, nxt = load, nxt, after
    raise AssertionError("the unpacker does not end")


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
