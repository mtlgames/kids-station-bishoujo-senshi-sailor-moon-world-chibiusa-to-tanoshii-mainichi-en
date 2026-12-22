"""Compact MIPS listing of the game's code by RAM address: the EXE, or EVENT.BIN from 0x80063E68 up.

    python -X utf8 tools/recon/mips.py 80012148 [COUNT]
"""
import sys
from pathlib import Path

import capstone

TREE = Path(__file__).resolve().parents[2] / "work/disc/tree"
EXE_BASE, EVENT_BASE = 0x8000F800, 0x80063E68


def main():
    at, count = int(sys.argv[1], 16), int(sys.argv[2]) if len(sys.argv) > 2 else 60
    name, base = ("EVENT.BIN", EVENT_BASE) if at >= EVENT_BASE else ("SLPS_033.17", EXE_BASE)
    code = (TREE / name).read_bytes()[at - base:][:count * 4]
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    for i in md.disasm(code, at):
        print(f"{i.address & 0xFFFFFFF:07x} {i.mnemonic} {i.op_str.replace('$', '')}")


if __name__ == "__main__":
    main()
