"""Event-script (EVE) disassembler: every instruction, jump target and text of a script. Format: docs/re/scripts.md.

    python -X utf8 tools/evscript.py check [EVP|EVE ..]     sweep all scripts: decode, jump targets, coverage
    python -X utf8 tools/evscript.py list EVE               instruction listing
    python -X utf8 tools/evscript.py text [EVP|EVE ..]      every text line: script, offset, window byte, text
    python -X utf8 tools/evscript.py ops [EVP|EVE ..]       how often each command is used

Without files it reads DATA/EVE_M.EVP of the unpacked disc in work/disc/tree.
"""
import argparse
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
TABLE_AT = 0x8190  # file offset in the EXE of the 160-entry character table (RAM 0x80017990)

# Argument kinds: b byte, w word, j jump target, e expression, s raw string, t packed text, * extra by sub-code.
ARGS = {
    0x80: "w", 0x81: "w", 0x82: "w", 0x83: "w", 0x84: "e" * 9, 0x85: "bt", 0x86: "ebe", 0x87: "e" * 8,
    0x88: "e" * 7, 0x89: "eee", 0x8A: "wwbw", 0x8B: "wwbw", 0x8C: "e", 0x8D: "eeee", 0x8E: "e", 0x8F: "b", 0x90: "w",
    0x91: "bb", 0x92: "bee", 0x93: "se", 0x94: "ee", 0x95: "ee", 0x96: "eesee", 0x97: "e", 0x98: "", 0x99: "e",
    0x9A: "", 0x9B: "bbb", 0x9C: "e", 0x9D: "b", 0x9E: "b", 0x9F: "e", 0xA0: "", 0xA1: "e", 0xA2: "e", 0xA3: "eb*",
    0xA4: "ee", 0xA5: "e", 0xA6: "e", 0xA7: "e", 0xA8: "", 0xA9: "eee", 0xAA: "eeeee", 0xAB: "b", 0xAC: "eeb",
    0xAD: "ebeeeebbb", 0xAE: "", 0xAF: "", 0xB0: "wbw", 0xB1: "", 0xB2: "", 0xB3: "", 0xB4: "e", 0xB5: "", 0xB6: "s",
    0xB7: "e", 0xB8: "", 0xB9: "b", 0xBA: "bbbbwwwwbb", 0xBB: "bb", 0xBC: "e" + "eeew" * 2 + "ebe", 0xBD: "w",
    0xBE: "", 0xBF: "eb*", 0xC0: "eeeeeebe", 0xC1: "eee", 0xC2: "e" + "eeew" * 2 + "ebb", 0xC3: "e", 0xC4: "e",
    0xC6: "se", 0xC7: "w", 0xC8: "e" + "ee" * 4 + "eeb", 0xC9: "eb*", 0xCA: "eb*", 0xCB: "", 0xCC: "e", 0xCD: "",
    0xCE: "e", 0xCF: "wb", 0xD0: "", 0xD1: "bb", 0xD2: "e", 0xD3: "bbb", 0xD4: "eeb", 0xD5: "e", 0xD6: "e", 0xD7: "ws",
    0xD8: "ws", 0xD9: "e", 0xDA: "eeee", 0xDB: "", 0xDC: "eeeee", 0xDD: "e",
}


def extra(op, sub):
    """Arguments after the sub-code byte of the commands that switch on it."""
    if op == 0xA3:
        return "eeeee" if sub in (0, 1, 2, 3, 10, 11, 12, 13, 20, 21, 22, 23, 30, 31, 32, 33) else "ee"
    if op == 0xBF:
        return "e" if sub < 18 else ""
    if op == 0xC9:
        return "eeeee" if sub in (0, 1, 10, 11, 20, 30) else "ee"
    return "eeee" if sub < 7 else ""


class Bad(ValueError):
    pass


def char_table():
    data = (TREE / "SLPS_033.17").read_bytes()[TABLE_AT:TABLE_AT + 0x140]
    return [data[i:i + 2] for i in range(0, len(data), 2)]


class Script:
    def __init__(self, data, chars):
        self.data, self.chars, self.jumps, self.pos = data, chars, [], 0

    def byte(self):
        if self.pos >= len(self.data):
            raise Bad("ran off the end")
        self.pos += 1
        return self.data[self.pos - 1]

    def word(self):
        return self.byte() | self.byte() << 8

    # Expressions: same nesting as the interpreter (0x800170E8..0x8001760C); each level returns the next token.
    def expr(self):
        start, tok = self.pos, self.logic(self.byte())
        while tok:
            at = self.pos
            tok = self.logic(tok)
            if tok and self.pos == at:  # the game would hang here
                raise Bad(f"stray token {tok:02x} in the expression at {start:04x}")
        return self.data[start:self.pos - 1]

    def logic(self, tok):
        tok = self.compare(tok)
        return self.compare(self.byte()) if tok in (0x26, 0x27, 0x28) else tok

    def compare(self, tok):
        tok = self.sums(tok)
        return self.sums(self.byte()) if 0x29 <= tok <= 0x2E else tok

    def sums(self, tok):
        tok = self.modulo(tok)
        while tok in (0x20, 0x21):
            tok = self.modulo(self.byte())
        return tok

    def modulo(self, tok):
        tok = self.product(tok)
        while tok == 0x30:
            tok = self.call(self.byte())
        return tok

    def product(self, tok):
        tok = self.call(tok)
        while tok in (0x22, 0x23):
            tok = self.call(self.byte())
        return tok

    def call(self, tok):
        tok = self.group(tok)
        if tok & 0x80:
            self.pos -= 1
            self.command(self.byte())
            tok = self.byte()
        return tok

    def group(self, tok):
        tok = self.value(tok)
        if tok == 0x24:
            self.logic(self.byte())
            tok = self.byte()
        return tok

    def value(self, tok):
        if tok == 0x21:
            tok = self.call(self.byte())
        if tok == 0x10:
            self.word()
            return self.byte()
        if 0x11 <= tok < 0x20:
            self.logic(self.byte())
            return self.byte()
        return tok

    def raw_string(self):
        end = self.data.index(0, self.pos)
        out = self.data[self.pos:end]
        self.pos = end + 1
        return out.decode("cp932", "replace")

    def text(self):
        """The unpacked text as the game builds it (0x8001771C), control bytes as {xx}."""
        out, start = "", self.pos
        while True:
            c = self.byte()
            if c == 0:
                return out, self.data[start:self.pos]
            if c == 0x13:
                out += "{13%02x}" % self.byte()
            elif c == 0x0D:
                out += "\n"
            elif c < 0x40:
                out += "{%02x}" % c
            else:
                raw = self.chars[c - 0x40] if c < 0x80 or 0xA0 <= c < 0xE0 else bytes([c, self.byte()])
                try:
                    out += raw.decode("cp932")
                except UnicodeDecodeError as e:
                    raise Bad(f"bad character {raw.hex()}") from e

    def command(self, op):
        if op not in ARGS:
            raise Bad(f"unknown command {op:02x}")
        out, todo = [], ARGS[op]
        while todo:
            kind, todo = todo[0], todo[1:]
            if kind == "*":
                todo = extra(op, out[-1])
            else:
                out.append({"b": self.byte, "w": self.word, "e": self.expr, "s": self.raw_string, "t": self.text}[kind]())
        return out

    def jump(self):
        at = self.pos
        self.jumps.append((at, self.word()))
        return f"->{self.jumps[-1][1]:04x}"

    def step(self):
        """One instruction at self.pos: (offset, op, args)."""
        at, op = self.pos, self.byte()
        if op & 0x80:
            return at, op, self.command(op)
        if op in (1, 5):
            return at, op, [self.expr(), self.jump()]
        if op in (6, 7):
            return at, op, [self.jump()]
        if op == 3:
            return at, op, [self.expr()]
        if 0x11 <= op <= 0x14:
            index, how = self.expr(), self.byte()
            return at, op, [index, how] + ([] if how in (0x1E, 0x1F) else [self.expr()])
        if op in (0, 2, 4, 8):
            return at, op, []
        raise Bad(f"unknown opcode {op:02x}")

    def reach(self):
        """End of the code that control flow from offset 0 reaches. The sectors after it hold stale bytes."""
        todo, seen, end = [0], set(), 0
        while todo:
            self.pos = todo.pop()
            while self.pos not in seen:
                seen.add(self.pos)
                self.jumps = []
                op = self.checked_step()[1]
                end = max(end, self.pos)
                todo += [to for _, to in self.jumps]
                if op in (0, 3, 4, 6):  # end, return, return, goto
                    break
        self.pos, self.jumps = 0, []
        return end, seen

    def checked_step(self):
        at = self.pos
        try:
            return self.step()
        except (Bad, ValueError, IndexError) as e:
            raise Bad(f"{at:04x}: {e} [{self.data[at:at + 16].hex(' ')}]") from e

    def sweep(self):
        """All instructions, dead ones included, up to the last reachable one."""
        end = self.reach()[0]
        while self.pos < end:
            yield self.checked_step()


def scripts(paths):
    for path in paths or [TREE / "DATA/EVE_M.EVP"]:
        data = Path(path).read_bytes()
        if Path(path).suffix.upper() != ".EVP":
            yield Path(path).stem, data
            continue
        for i in range(0, struct.unpack_from("<I", data)[0] - 7, 8):
            off, size = struct.unpack_from("<II", data, i)
            if size:
                yield f"{i // 8:03d}", data[off:off + size]


def show(arg):
    if isinstance(arg, tuple):
        return repr(arg[0])
    if isinstance(arg, bytes):
        return f"({arg.hex(' ')})"
    return f"{arg:x}" if isinstance(arg, int) else repr(arg) if not str(arg).startswith("->") else arg


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["check", "list", "text", "ops"])
    ap.add_argument("files", nargs="*")
    args = ap.parse_args()
    chars, ops, failed, total, lines = char_table(), Counter(), 0, 0, 0
    for name, data in scripts(args.files):
        s, starts = Script(data, chars), set()
        try:
            for at, op, values in s.sweep():
                starts.add(at)
                ops[op] += 1
                lines += op == 0x85
                if args.cmd == "list":
                    print(f"{at:04x} {op:02x} " + " ".join(show(v) for v in values))
                elif args.cmd == "text" and op == 0x85:
                    print(f"{name}\t{at:04x}\t{values[0]:x}\t{values[1][0]!r}")
        except Bad as e:
            failed += 1
            print(f"{name}: FAIL {e}")
            continue
        wild = [f"{at:04x}->{to:04x}" for at, to in s.jumps if to not in starts and to != s.pos]
        total += 1
        failed += bool(wild)
        if args.cmd == "check":
            dead = len(starts - Script(data, chars).reach()[1])
            print(f"{name}: {len(data):#x} bytes, ends {s.pos:#x}, {len(starts)} ops, {dead} dead, {len(s.jumps)} jumps"
                  + (f", BAD TARGETS {' '.join(wild[:8])}" if wild else ""))
    if args.cmd == "ops":
        print(" ".join(f"{op:02x}:{n}" for op, n in sorted(ops.items())))
    if args.cmd == "check":
        print(f"{total} scripts swept, {lines} text lines, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
