"""Condensed control flow of a command handler: fetches, branches with the compare that feeds them, switches. Recon only.

    python -X utf8 tools/recon/argflow.py work/ram/ev.bin 86 87 a3
"""
import struct
import sys
from pathlib import Path

import handlers as H


def main():
    H.RAM = Path(sys.argv[1]).read_bytes()
    for op in sys.argv[2:]:
        addr = struct.unpack_from("<I", H.RAM, H.TABLE - 0x80000000 + 4 * (int(op, 16) - 0x80))[0]
        code = H.body(addr)
        targets = {int(i.op_str.split(",")[-1].strip(), 16) for i in code
                   if (i.mnemonic[0] == "b" and i.mnemonic != "break") or i.mnemonic == "j"}
        last = max((n for n, i in enumerate(code) if i.mnemonic == "jal" and int(i.op_str, 16) in H.FETCH), default=0)
        print(f"== {op} {addr:08X}")
        for n, i in enumerate(code[:last + 14]):
            short = f"{i.address & 0xFFFF:04X}"
            mark = ">" if i.address in targets else " "
            if i.mnemonic == "jal":
                kind = H.FETCH.get(int(i.op_str, 16))
                delay = code[n + 1]
                print(f"{mark}{short} {'FETCH ' + kind if kind else 'call ' + i.op_str}   [{delay.mnemonic} {delay.op_str}]")
            elif i.mnemonic[0] == "b" or i.mnemonic in ("j", "jr"):
                print(f"{mark}{short}   {i.mnemonic} {i.op_str}")
            elif i.mnemonic in ("slti", "sltiu", "andi", "xori") or ("$zero" in i.op_str and i.mnemonic == "addiu"):
                print(f"{mark}{short}     {i.mnemonic} {i.op_str}")
            elif mark == ">":
                print(f"{mark}{short}     {i.mnemonic} {i.op_str}")


if __name__ == "__main__":
    main()
