"""A small MIPS interpreter for the patched routines, as strict as the console's R3000: a value loaded is not there yet
for the next instruction, and a multiplication too close behind mflo is refused."""
import struct

SPAN = 0x1FFFFF


def signed(v):
    return v - (v >> 31 << 32)


def run(ram, pc, regs, ends, limit=20000):
    """Run from pc until it reaches one of the addresses `ends`; regs (32 words) and ram change. Returns the address."""
    nxt, late, hi, lo, taken = pc + 4, None, 0, 0, -9
    for count in range(limit):
        if pc in ends:
            if late:
                regs[late[0]] = late[1]
            return pc
        w = struct.unpack_from("<I", ram, pc & SPAN)[0]
        op, rs, rt, rd, sa, fn = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w >> 6 & 31, w & 63
        imm = (w & 0xFFFF) - (w & 0x8000) * 2
        after, load, to, value = nxt + 4, None, 0, 0
        a, b = regs[rs], regs[rt]
        at = (a + imm) & SPAN
        if op == 0 and fn in (0x00, 0x02, 0x03, 0x21, 0x23, 0x24, 0x25, 0x2A, 0x2B, 0x12):
            to = rd
            if fn == 0x12:
                value, taken = lo, count
            else:
                value = {0x00: b << sa, 0x02: b >> sa, 0x03: signed(b) >> sa, 0x21: a + b, 0x23: a - b, 0x24: a & b,
                         0x25: a | b, 0x2A: int(signed(a) < signed(b)), 0x2B: int(a < b)}[fn]
        elif op == 0 and fn == 0x08:
            after = a
        elif op == 0 and fn in (0x18, 0x1B):
            assert count - taken > 2, f"{pc:08x}: a multiplication or division within 2 instructions of mflo"
            if fn == 0x18:
                hi, lo = signed(a) * signed(b) >> 32 & 0xFFFFFFFF, signed(a) * signed(b) & 0xFFFFFFFF
            else:
                hi, lo = a % b, a // b
        elif op in (4, 5):
            after = nxt + imm * 4 if (a == b) == (op == 4) else after
        elif op in (2, 3):
            after = pc & 0xF0000000 | (w & 0x3FFFFFF) << 2
            to, value = (31, nxt + 4) if op == 3 else (0, 0)
        elif op in (8, 9, 10, 11, 12, 13, 15):
            to, value = rt, {8: a + imm, 9: a + imm, 10: int(signed(a) < imm), 11: int(a < imm & 0xFFFFFFFF),
                             12: a & w & 0xFFFF, 13: a | w & 0xFFFF, 15: imm << 16}[op]
        elif op in (0x23, 0x24, 0x25):
            assert not (op == 0x23 and at % 4 or op == 0x25 and at % 2), f"{pc:08x}: load from an odd address {at:x}"
            load = rt, {0x23: lambda: struct.unpack_from("<I", ram, at)[0], 0x24: lambda: ram[at],
                        0x25: lambda: struct.unpack_from("<H", ram, at)[0]}[op]()
        elif op == 0x28:
            ram[at] = b & 0xFF
        elif op == 0x2B:
            assert at % 4 == 0, f"{pc:08x}: store to an odd address {at:x}"
            struct.pack_into("<I", ram, at, b)
        else:
            raise AssertionError(f"{pc:08x}: {w:08x} not known to this test")
        if late:
            regs[late[0]] = late[1]
        if to:
            regs[to] = value & 0xFFFFFFFF
        late, pc, nxt = load, nxt, after
    raise AssertionError("the routine does not end")
