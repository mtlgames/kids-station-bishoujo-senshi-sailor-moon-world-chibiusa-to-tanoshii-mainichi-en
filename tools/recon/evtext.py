"""Decode the event scripts' packed text with the EXE's character table, and list or search it. Recon only.

    python -X utf8 tools/recon/evtext.py FILE.. [--find TEXT] [--min 3]

Packing (EXE 0x8001771C): bytes 40-7F and A0-DF are indexes (byte - 0x40) into the 2-byte table at 0x80017990;
13 copies the next byte raw; bytes below 40 are copied raw; 80-9F and E0-FF copy themselves and the next byte
(plain Shift-JIS); 00 ends the string.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "work/disc/tree/SLPS_033.17"
TABLE = 0x8190


def table():
    data = EXE.read_bytes()[TABLE:TABLE + 0x140]
    return [data[i:i + 2] for i in range(0, len(data), 2)]


def unpack(data, pos, chars):
    """The raw bytes the game builds from the packed string at pos, and the offset after its 00."""
    out = bytearray()
    while pos < len(data):
        c = data[pos]
        pos += 1
        if c == 0:
            return bytes(out), pos
        if c == 0x13:
            out += data[pos:pos + 1]
            pos += 1
        elif c < 0x40:
            out.append(c)
        elif c < 0x80 or 0xA0 <= c < 0xE0:
            out += chars[c - 0x40]
        else:
            out.append(c)
            out += data[pos:pos + 1]
            pos += 1
    return bytes(out), pos


def pack(text, chars):
    """Shortest packing of text: table index where the character has one."""
    out = bytearray()
    for ch in text:
        raw = ch.encode("cp932")
        if raw in chars:
            out.append(chars.index(raw) + 0x40)
        else:
            out += raw
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--find")
    ap.add_argument("--min", type=int, default=3)
    args = ap.parse_args()
    chars = table()
    needle = pack(args.find, chars) if args.find else None
    for name in args.files:
        data = Path(name).read_bytes()
        if needle:
            at = data.find(needle)
            while at >= 0:
                print(f"{name} {at:06x} before={data[max(0, at - 12):at].hex(' ')}")
                at = data.find(needle, at + 1)
            continue
        pos = 0
        while pos < len(data):
            raw, end = unpack(data, pos, chars)
            text = raw.decode("cp932", "replace")
            kana = sum("ぁ" <= ch <= "ヶ" for ch in text)
            if kana >= args.min and "\ufffd" not in text:
                print(f"{Path(name).name} {pos:06x} {end - pos:3d} {text!r}")
            pos = end
    return 0


if __name__ == "__main__":
    main()
