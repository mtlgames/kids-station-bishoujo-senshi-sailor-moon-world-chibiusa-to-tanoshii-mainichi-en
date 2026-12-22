"""The letter tiles of the riddles in script 221: which tile stands where, for the English words (docs/wordgames.md).

    data = wordtiles.patch(221, data)      other scripts come back as they are

A tile is placed by the instruction `12 10 <layer> 00 00 2F BC 10 <part> 00 00 ...`; <part> is the picture MINI/221.<part>.
The table names instructions of the original script, so this runs before the text goes in (gametext.changes).
"""
SCRIPT = 221
PART = 8  # place of <part> in the instruction
TILES = {0x08: "C", 0x09: "A", 0x0A: "R", 0x0B: "F", 0x0C: "I", 0x0D: "SH", 0x0E: "CH", 0x0F: "E", 0x10: "Y", 0x11: "P",
         0x12: "EN", 0x13: "IL", 0x14: "V", 0x15: "N", 0x16: "PP", 0x17: "LE", 0x18: ""}  # 18: the empty tile
# offset: (part in the original, part in English)
MOVES = {0x0A50: (0x0B, 0x0E), 0x0A85: (0x08, 0x0F), 0x0ABA: (0x0E, 0x0A), 0x0AEF: (0x0F, 0x0A), 0x0BEC: (0x0F, 0x12),
         0x0C21: (0x12, 0x08), 0x0D1E: (0x0B, 0x0C), 0x0D88: (0x16, 0x0F), 0x0E1B: (0x17, 0x09), 0x0E50: (0x0F, 0x16),
         0x0E85: (0x18, 0x17)}


class Bad(ValueError):
    pass


def patch(number, data):
    if number != SCRIPT:
        return data
    out = bytearray(data)
    for at, (old, new) in MOVES.items():
        here = data[at:at + 11]
        if here[:2] != b"\x12\x10" or here[5:8] != b"\x2f\xbc\x10" or here[PART:] != bytes([old, 0, 0]):
            raise Bad(f"script {SCRIPT}, {at:04x}: {here.hex(' ')} is not the tile {old:02x}")
        out[at + PART] = new
    return bytes(out)


def words(data):
    """The words the tiles spell, in script order: a new word starts at layer 1 (tests)."""
    out, at = [], 0
    while (at := data.find(b"\x2f\xbc\x10", at + 1)) >= 0:
        layer, part = data[at - 3], data[at + 3]
        if data[at - 5:at - 3] == b"\x12\x10" and part in TILES:
            if layer == 1 or not out:
                out.append([])
            out[-1].append(TILES[part])
    return out
