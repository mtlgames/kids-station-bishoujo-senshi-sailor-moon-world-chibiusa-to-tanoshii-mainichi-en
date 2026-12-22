"""Argument fetches made by each event-script command handler (0x80-0xDD), from a RAM dump. Recon only.

    python -X utf8 tools/recon/handlers.py work/ram/ev.bin [--dis 85]

Fetchers: b = byte, w = word, d = dword, e = expression, s = raw string, t = packed text. A call to another function
that fetches is shown as name{...}; a backward branch over fetches as <loop>, a conditional branch as ?.
"""
import argparse
import re
import struct
from functools import lru_cache
from pathlib import Path

import capstone

FETCH = {0x80017638: "b", 0x80017658: "w", 0x80017684: "d", 0x800176C8: "e", 0x800176F0: "s", 0x8001771C: "t"}
TABLE = 0x80072E78
MD = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
RAM = b""


def body(addr):
    """Instructions from addr to the return of its last reachable block."""
    out, far = [], addr
    for ins in MD.disasm(RAM[addr - 0x80000000:addr - 0x80000000 + 0x4000], addr):
        out.append(ins)
        if ins.mnemonic.startswith("b") or ins.mnemonic == "j":
            target = ins.op_str.split(",")[-1].strip()
            if target.startswith("0x") and addr <= int(target, 16) < addr + 0x4000:
                far = max(far, int(target, 16))
        if len(out) > 1 and out[-2].mnemonic == "jr" and out[-2].op_str == "$ra" and ins.address >= far:
            break
    return out


@lru_cache(None)
def fetches(addr, depth=0):
    if depth > 4:
        return ""
    parts, marks = [], []
    for ins in body(addr):
        if ins.mnemonic == "jal":
            target = int(ins.op_str, 16)
            if target in FETCH:
                parts.append(FETCH[target])
                marks.append(ins.address)
            elif 0x80010000 <= target < 0x80080000:
                inner = fetches(target, depth + 1)
                if set(re.sub(r"<[^>]*>|[0-9a-f]{8}\{", "", inner)) & set("bwdest"):
                    parts.append(f"{target:x}{{{inner}}}")
                    marks.append(ins.address)
        elif ins.mnemonic.startswith("b") and ins.mnemonic != "break":
            target = int(ins.op_str.split(",")[-1].strip(), 16)
            if target < ins.address and any(target <= m <= ins.address for m in marks):
                parts.append(f"<loop to {target:x}>")
            elif parts and parts[-1] != "?":
                parts.append("?")
        elif ins.mnemonic == "jr" and ins.op_str != "$ra":
            parts.append("<switch>")
    return " ".join(parts)


def main():
    global RAM
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ram")
    ap.add_argument("--dis", help="disassemble this command (hex) or address instead")
    args = ap.parse_args()
    RAM = Path(args.ram).read_bytes()
    if args.dis:
        addr = int(args.dis, 16)
        if addr < 0x100:
            addr = struct.unpack_from("<I", RAM, TABLE - 0x80000000 + 4 * (addr - 0x80))[0]
        for ins in body(addr):
            note = ""
            if ins.mnemonic == "jal":
                note = " ; " + FETCH.get(int(ins.op_str, 16), "")
            print(f"{ins.address:08X} {ins.mnemonic:7s} {ins.op_str}{note}")
        return
    for op in range(0x80, 0xDE):
        addr = struct.unpack_from("<I", RAM, TABLE - 0x80000000 + 4 * (op - 0x80))[0]
        print(f"{op:02X} {addr:08X} {fetches(addr) if addr else '-'}"[:230])


if __name__ == "__main__":
    main()
