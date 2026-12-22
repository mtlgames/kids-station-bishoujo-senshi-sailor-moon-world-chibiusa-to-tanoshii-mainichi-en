"""The game's DVE image format: decode, encode, find. Reversed from the EXE's decoder at 0x80016B94.

    python -X utf8 tools/dve.py list FILE..                 every DVE inside the files (offset, size, w x h, bpp)
    python -X utf8 tools/dve.py png FILE.. --out DIR        decode every DVE to DIR/<file>_<offset>.png
    python -X utf8 tools/dve.py test FILE..                 decode, re-encode, decode again, compare pixels

Header (16 bytes, little-endian): "DVE " or "DVEB", u16 width, u16 height, u16 bpp flag (0 = 4bpp, else 8bpp),
u16 colours, u16 palettes, u16 0x100. Then `colours` 16-bit PS1 colours stored BIG-endian, then the pixels.
"DVEB": plain pixels, 4bpp with the two pixels of a byte swapped. "DVE ": per row, an index line of width/2 entries
is XORed with the row above by run opcodes (op byte: top 2 bits = kind, low 6 bits = count - 1; 0 skip, 1 repeat a
byte, 2 a rising byte, 3 literal bytes); then each index names a unit (one byte = 2 pixels at 4bpp, two bytes at
8bpp): 0 reads a new unit from the stream into the next ring slot (1..255, then 1 again), n reuses slot n.
"""
import argparse
import struct
import sys
import zlib
from pathlib import Path


class Bad(ValueError):
    pass


def swap(b):
    return (b >> 4 | b << 4) & 0xFF


def header(data, pos):
    if len(data) < pos + 16 or data[pos:pos + 3] != b"DVE" or data[pos + 3] not in b" B":
        raise Bad("no DVE magic")
    w, h, flag, colours, palettes, last = struct.unpack_from("<6H", data, pos + 4)
    if not (0 < w <= 1024 and 0 < h <= 1024 and colours <= 256 and flag in (0, 4)) or w % 2:
        raise Bad(f"odd header {w}x{h} flag {flag} colours {colours}")
    return dict(packed=data[pos + 3] == 0x20, w=w, h=h, bpp=8 if flag else 4, colours=colours, palettes=palettes,
                flag=flag, last=last)


def decode(data, pos=0):
    """(header, palette words, rows of pixel indexes, end offset)."""
    head = header(data, pos)
    pos += 16
    if pos + 2 * head["colours"] > len(data):
        raise Bad("data ends early")
    palette =struct.unpack_from(f">{head['colours']}H", data, pos)
    pos += 2 * head["colours"]
    units, wide = head["w"] // 2, head["bpp"] == 8
    line, ring, slot, rows = bytearray(units), [None] * 256, 1, []

    def unit():
        nonlocal pos
        size = 2 if wide else 1
        if pos + size > len(data):
            raise Bad("data ends early")
        raw = data[pos:pos + size]
        pos += size
        return raw if wide else bytes([raw[0] >> 4, raw[0] & 15])

    for _ in range(head["h"]):
        row = bytearray()
        if not head["packed"]:
            for _ in range(units):
                row += unit()
            rows.append(bytes(row))
            continue
        x = 0
        while x < units:
            if pos >= len(data):
                raise Bad("data ends early")
            op, count = data[pos] >> 6, (data[pos] & 0x3F) + 1
            pos += 1
            if pos + (count if op == 3 else op > 0) > len(data):
                raise Bad("data ends early")
            if x + count > units:
                raise Bad("run past the row")
            if op == 3:
                values = data[pos:pos + count]
                pos += count
            elif op:
                first = data[pos]
                pos += 1
                values = bytes(first + (i if op == 2 else 0) & 0xFF for i in range(count))
            else:
                values = bytes(count)
            for i, v in enumerate(values):
                line[x + i] ^= v
            x += count
        for index in line:
            if index == 0:
                ring[slot] = unit()
                row += ring[slot]
                slot = slot % 255 + 1
            elif ring[index] is None:
                raise Bad("empty ring slot")
            else:
                row += ring[index]
        rows.append(bytes(row))
    return head, palette, rows, pos


def runs(delta):
    """Shortest op stream for one row of XOR values (dynamic programme over the four run kinds)."""
    n = len(delta)
    best = [(0, None)] * (n + 1)
    same, rise = [1] * n, [1] * n
    for i in range(n - 2, -1, -1):
        if delta[i + 1] == delta[i]:
            same[i] = same[i + 1] + 1
        if delta[i + 1] == (delta[i] + 1) & 0xFF:
            rise[i] = rise[i + 1] + 1
    for i in range(n - 1, -1, -1):
        choices = []
        if delta[i] == 0:
            c = min(same[i], 64)
            choices.append((best[i + c][0] + 1, (0, c)))
        for op, length in ((1, same[i]), (2, rise[i])):
            c = min(length, 64)
            choices.append((best[i + c][0] + 2, (op, c)))
        for c in range(1, min(64, n - i) + 1):
            choices.append((best[i + c][0] + 1 + c, (3, c)))
        best[i] = min(choices, key=lambda x: x[0])
    out, i = bytearray(), 0
    while i < n:
        op, c = best[i][1]
        out.append(op << 6 | c - 1)
        if op == 3:
            out += delta[i:i + c]
        elif op:
            out.append(delta[i])
        i += c
    return bytes(out)


def encode(head, palette, rows):
    wide = head["bpp"] == 8
    out = bytearray(b"DVE " if head["packed"] else b"DVEB")
    out += struct.pack("<6H", head["w"], head["h"], head["flag"], len(palette), head["palettes"], head["last"])
    out += struct.pack(f">{len(palette)}H", *palette)
    above, ring, where, slot = bytes(head["w"] // 2), [None] * 256, {}, 1
    for row in rows:
        units = [bytes(row[i:i + 2]) for i in range(0, len(row), 2)]
        line, fresh = bytearray(), bytearray()
        for x, u in enumerate(units):
            raw = u if wide else bytes([u[0] << 4 | u[1]])
            if not head["packed"]:
                fresh += raw
                continue
            keep = above[x]
            if keep and ring[keep] == u:
                line.append(keep)
            elif u in where:
                line.append(where[u])
            else:
                if ring[slot] is not None and where.get(ring[slot]) == slot:
                    del where[ring[slot]]
                ring[slot], where[u] = u, slot
                slot = slot % 255 + 1
                line.append(0)
                fresh += raw
        if head["packed"]:
            out += runs(bytes(a ^ b for a, b in zip(line, above)))
            above = bytes(line)
        out += fresh
    return bytes(out)


def find(data):
    """Offsets of every DVE that decodes cleanly."""
    pos = data.find(b"DVE")
    while pos >= 0:
        try:
            yield pos, *decode(data, pos)
        except Bad:
            pass
        pos = data.find(b"DVE", pos + 1)


def write_png(path, head, palette, rows):
    """Palette PNG; colour 0x0000 (never drawn by the PS1) becomes transparent."""
    size = 16 if head["bpp"] == 4 else 256
    words = (list(palette) + [0] * size)[:size]
    plte = b"".join(bytes(((w >> s & 31) * 255 // 31) for s in (0, 5, 10)) for w in words)
    trns = bytes(0 if w == 0 else 255 for w in words)
    raw = b"".join(b"\0" + r for r in rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", head["w"], head["h"], 8, 3, 0, 0, 0))
                           + chunk(b"PLTE", plte) + chunk(b"tRNS", trns) + chunk(b"IDAT", zlib.compress(raw))
                           + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "png", "test"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="work/dve")
    args = ap.parse_args()
    total = same = bad = 0
    if args.cmd == "png":
        Path(args.out).mkdir(parents=True, exist_ok=True)
    for name in args.files:
        data = Path(name).read_bytes()
        magic = data.count(b"DVE ") + data.count(b"DVEB")
        count = 0
        for pos, head, palette, rows, end in find(data):
            count += 1
            total += 1
            if args.cmd == "list":
                print(f"{name} {pos:06x} {end - pos:6x} {head['w']}x{head['h']} {head['bpp']}bpp colours={len(palette)} "
                      f"palettes={head['palettes']}{'' if head['packed'] else ' plain'}")
            elif args.cmd == "png":
                write_png(Path(args.out) / f"{Path(name).stem}_{pos:06x}.png", head, palette, rows)
            else:
                again = encode(head, palette, rows)
                same += again == data[pos:end]
                if decode(again)[2] != rows:
                    bad += 1
                    print(f"{name} {pos:06x}: pixels differ after re-encoding")
        if count != magic:
            print(f"{name}: {magic} magics, {count} decoded")
    print(f"{total} images" + (f", {same} byte-identical, {bad} wrong" if args.cmd == "test" else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
