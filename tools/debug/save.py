"""Save editor: read a memory card's save, or build a card with any progress. Layout: docs/re/debug.md.

    python -X utf8 tools/debug/save.py show CARD.mcd
    python -X utf8 tools/debug/save.py make OUT.mcd [--from CARD.mcd] [--stories] [--stickers] [--correct N]
                    [--tries N] [--skill N] [--limit 0-4] [--flag 8D=1 ..]
    python -X utf8 tools/debug/save.py cases [work/saves]      stress_*.mcd for scene_states.py --sav-cases

A new card is built from nothing (blank icon), so no game data is stored here. --flag takes the index of a variable of
bank 11 in hex; only 00-25 and 46-F9 are saved.
"""
import argparse
import struct
import sys
from pathlib import Path

NAME = b"BISLPS-03317"
BLOCK, FRAME, DATA = 0x2000, 0x80, 0x200  # card block and frame; the save's 0x100 bytes sit behind the file header
SIZE = 0x100
RANGES = [(0x00, 0x26, 0x1F), (0x46, 0x82, 0x45), (0xC8, 0x32, 0xC7)]  # first variable, count, offset in the save
SUBJECTS = ["numbers", "words", "shapes", "colours", "manners", "games"]
STORIES, FINISHED, STICKERS = range(0x02, 0x26), 0x59, range(0x65, 0x85)


class Save:
    def __init__(self, data=bytes(SIZE)):
        assert len(data) == SIZE
        self.data = bytearray(data)

    @staticmethod
    def offset(var):
        for first, count, at in RANGES:
            if first <= var < first + count:
                return at + var - first
        raise ValueError(f"variable {var:02x} isn't saved")

    def flag(self, var):
        return self.data[self.offset(var)]

    def set(self, var, value):
        self.data[self.offset(var)] = value

    def total(self):
        return sum(sum(self.data[at:at + count]) for _, count, at in RANGES)

    def valid(self):
        """The game's own test (0x80015ECC)."""
        first, second = struct.unpack_from("<I", self.data, 0)[0], struct.unpack_from("<I", self.data, 0xFC)[0]
        return (first == second == self.total() and self.data[4] < 5 and max(self.data[5:0x11]) < 100
                and all(-50 <= v <= 50 for v in struct.unpack_from("<6h", self.data, 0x12)))

    def packed(self):
        for at in (0, 0xFC):
            struct.pack_into("<I", self.data, at, self.total())
        return bytes(self.data)


def frame(data):
    """A directory frame: 127 bytes and their XOR."""
    data = data.ljust(FRAME - 1, b"\0")
    check = 0
    for b in data:
        check ^= b
    return data + bytes([check])


def blank_card():
    card = bytearray(BLOCK * 16)
    card[:FRAME] = frame(b"MC")
    for i in range(1, 16):
        card[i * FRAME:(i + 1) * FRAME] = frame(struct.pack("<IIH", 0xA0, 0, 0xFFFF))
    for i in range(16, 36):  # list of broken sectors: none
        card[i * FRAME:(i + 1) * FRAME] = frame(struct.pack("<iIH", -1, 0, 0xFFFF))
    card[63 * FRAME:64 * FRAME] = frame(b"MC")
    return card


def find(card):
    """Offset of the save's 0x100 bytes in the card, or None."""
    for i in range(1, 16):
        f = card[i * FRAME:(i + 1) * FRAME]
        if f[0] == 0x51 and f[0x0A:0x0A + len(NAME)] == NAME:
            return i * BLOCK + DATA
    return None


def read(path):
    card = Path(path).read_bytes()
    at = find(card)
    if at is None:
        sys.exit(f"{path}: no save of this game")
    return Save(card[at:at + SIZE])


def write(path, save, base=None):
    card = bytearray(Path(base).read_bytes()) if base else blank_card()
    at = find(card)
    if at is None:
        card[FRAME:2 * FRAME] = frame(struct.pack("<IIH", 0x51, BLOCK, 0xFFFF) + NAME)
        card[BLOCK:BLOCK + 4] = b"SC\x11\x01"
        title = "ＳＡＩＬＯＲ　ＭＯＯＮ　ＴＥＳＴ".encode("cp932")
        card[BLOCK + 4:BLOCK + 4 + len(title)] = title
        at = BLOCK + DATA
    card[at:at + SIZE] = save.packed()
    assert save.valid(), "the game would call this save broken"
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(card)


def edit(save, stories=False, stickers=False, correct=None, tries=None, skill=None, limit=None, flags=()):
    save.data[0x1E] = 1  # button lesson seen: the game starts at the main menu
    if stories:
        for v in [*STORIES, FINISHED]:
            save.set(v, 1)
    if stickers:
        for v in STICKERS:
            save.set(v, 1)
    if correct is not None:
        save.data[5:0x0B] = bytes([correct] * 6)
    if tries is not None:
        save.data[0x0B:0x11] = bytes([tries] * 6)
    if skill is not None:
        struct.pack_into("<6h", save.data, 0x12, *[skill] * 6)
    if limit is not None:
        save.data[4] = limit
    for var, value in flags:
        save.set(var, value)
    return save


# Every case owns the first sticker: --sav-flag 8003E68A=01 (variable 65) then proves that the save was loaded.
FIRST = [(0x65, 1)]
CASES = {
    "full": dict(stories=True, stickers=True, correct=99, tries=99, skill=50),
    "low": dict(correct=0, tries=99, skill=-50, flags=FIRST),
    "early": dict(correct=1, tries=2, skill=0, flags=FIRST + [(0x02, 1)]),
    "limit": dict(stories=True, stickers=True, correct=50, tries=99, skill=20, limit=4),
}


def show(save):
    d = save.data
    print("valid" if save.valid() else "BROKEN", f"time limit {d[4]}, lesson seen {d[0x1E]}")
    skills = struct.unpack_from("<6h", d, 0x12)
    for i, name in enumerate(SUBJECTS):
        print(f"  {name:8} {d[5 + i]:2}/{d[0x0B + i]:2}  skill {skills[i]:+d}")
    for first, count, _ in RANGES:
        for var in range(first, first + count):
            if save.flag(var):
                print(f"  variable {var:02x} = {save.flag(var)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("show").add_argument("card")
    make = sub.add_parser("make")
    make.add_argument("out")
    make.add_argument("--from", dest="base")
    for name in ("--stories", "--stickers"):
        make.add_argument(name, action="store_true")
    for name in ("--correct", "--tries", "--skill", "--limit"):
        make.add_argument(name, type=int)
    make.add_argument("--flag", action="append", default=[], metavar="VAR=VALUE")
    sub.add_parser("cases").add_argument("dir", nargs="?", default="work/saves")
    a = ap.parse_args()
    if a.cmd == "show":
        show(read(a.card))
    elif a.cmd == "make":
        flags = [(int(v, 16), int(n)) for v, n in (f.split("=") for f in a.flag)]
        save = edit(read(a.base) if a.base else Save(), a.stories, a.stickers, a.correct, a.tries, a.skill, a.limit,
                    flags)
        write(a.out, save, a.base)
    else:
        for name, options in CASES.items():
            write(Path(a.dir) / f"stress_{name}.mcd", edit(Save(), **options))
        print(len(CASES), "cards in", a.dir)


if __name__ == "__main__":
    main()
