"""asm/movie.asm on a small R3000 (tests/r3000.py): it finds a movie's captions, counts its frames, and draws into the
decoded strips what tools/captions.py shows on its sheet; outside a caption's frames it leaves every pixel alone."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
import captions  # noqa: E402
import movies  # noqa: E402
import r3000  # noqa: E402
import unpack  # noqa: E402

FIND_FILE, NEXT_FRAME, START, LOAD_IMAGE = 0x800241BC, 0x80024F2C, 0x8002E314, 0x8002A914
STRIP_AT, RECT_AT, STACK = 0x100000, 0x110000, 0x801FFF00
KEPT = {n: 0x1000 + n for n in (*range(16, 24), 28, 30)}  # registers a routine must give back


class Player:
    """The patched overlay in memory, and its four calls."""

    def __init__(self, name):
        unpack.unpack()
        self.name, self.old = name, (movies.TREE / name).read_bytes()
        self.new = captions.patch(name, self.old, movies.rows())
        self.ram = bytearray(0x200000)
        at = captions.BASE & r3000.SPAN
        self.ram[at:at + len(self.new)] = self.new
        self.calls = [0x80000000 | (struct.unpack_from("<I", self.new, c - captions.BASE)[0] & 0x3FFFFFF) << 2
                      for c in captions.CALLS[name]]

    def go(self, which, a0, a1, end):
        regs = [0x55555555] * 32
        regs[0], regs[4], regs[5], regs[29], regs[31] = 0, a0, a1, STACK, 0x80000004
        for n, v in KEPT.items():
            regs[n] = v
        r3000.run(self.ram, self.calls[which], regs, {end}, 200000)
        assert (regs[29], regs[31]) == (STACK, 0x80000004) or end == NEXT_FRAME
        assert all(regs[n] == v for n, v in KEPT.items()), "a register is not given back"
        assert end == NEXT_FRAME or regs[4:6] == [a0, a1], "the original routine gets other arguments"
        return regs

    def open(self, movie):
        self.go(0, 0x80120000, captions.BASE + self.old.index(f"\\MOVIE\\{movie}.STR;1\0".encode()), FIND_FILE)

    def frame(self, number):
        """The disc delivers this frame, then it goes to the decoder."""
        header = 0x130000
        struct.pack_into("<I", self.ram, header + 8, number)
        regs = self.go(1, 0x80120010, 0x80120020, NEXT_FRAME)
        struct.pack_into("<I", self.ram, 0x120020, 0x80000000 | header)
        regs[2] = 0  # StGetNext: there is one
        r3000.run(self.ram, regs[31], regs, {0x80000004})
        assert regs[29] == STACK and regs[2] == 0
        self.go(2, 0x80120030, 3, START)

    def picture(self, im):
        """The picture as the console gets it: strip by strip through the upload call."""
        out = np.empty_like(im)
        for n in range(20):
            self.ram[STRIP_AT:STRIP_AT + 240 * 48] = im[:, n * 16:n * 16 + 16].tobytes()
            struct.pack_into("<4H", self.ram, RECT_AT, n * 24, 240, 24, 240)
            self.go(3, 0x80000000 | RECT_AT, 0x80000000 | STRIP_AT, LOAD_IMAGE)
            out[:, n * 16:n * 16 + 16] = np.frombuffer(self.ram[STRIP_AT:STRIP_AT + 240 * 48], "uint8").reshape(240, 16, 3)
        return out


@pytest.fixture(scope="module", params=list(captions.CALLS))
def player(request):
    return Player(request.param)


@pytest.fixture(scope="module")
def noise():
    return np.random.default_rng(1).integers(0, 256, (240, 320, 3), "uint8")


def samples(name):
    """One caption of every look, and the two that share a frame."""
    table = [r for r in movies.rows() if r["kind"] != "kept" and (r["movie"] == "OP_01") == (name == "OPENING.BIN")]
    return table, list({r["look"]: r for r in table}.values())


def test_it_draws_what_the_sheet_shows(player, noise):
    table, some = samples(player.name)
    for row in some:
        player.open(row["movie"])
        middle = (int(row["first"]) + int(row["last"])) // 2
        want = noise
        for r in table:
            if r["movie"] == row["movie"] and int(r["first"]) <= middle <= int(r["last"]):
                want = captions.shown(r, want)
        player.frame(middle)
        got = player.picture(noise)
        assert np.abs(got.astype(int) - want.astype(int)).max() <= 2, row["en"]
        assert (got != noise).any()


def test_fades_and_other_frames(player, noise):
    table, some = samples(player.name)
    row = next(r for r in some if "," not in r["cover"])  # nothing but the letters changes
    first, last = int(row["first"]), int(row["last"])
    player.open(row["movie"])
    changed = []
    for number in (first - 1, first, first + 1, first + 8, last, last + 1):
        player.frame(number)
        changed.append(int(np.abs(player.picture(noise).astype(int) - noise).sum()))
    assert changed[0] == changed[5] == 0 < changed[1] < changed[2] < changed[3] > changed[4] > 0


def test_a_movie_without_captions_is_left_alone(player, noise):
    row = samples(player.name)[1][0]
    player.go(0, 0x80120000, 0x80063E70, FIND_FILE)  # a name that is not in the table
    player.frame((int(row["first"]) + int(row["last"])) // 2)
    assert (player.picture(noise) == noise).all()


def test_the_second_row_leaves_the_tails_of_the_first():
    white = lambda im: int(((im[..., :3].min(axis=2) > 200) & (im[..., 3] > 200)).sum())  # noqa: E731
    one, two = (white(captions.lettering("song", t)) for t in ("shy girl,", "shy girl,\\nshy girl,"))
    assert two == 2 * one


def test_the_colours_of_a_caption():
    for row in samples("EVENT.BIN")[1]:
        _, _, im = captions.placed(row)
        index, words = captions.reduced(im)
        assert words[0] == 0 and all(0 <= w >> 24 <= 8 for w in words)
        assert (index[im[..., 3] < 8] == 0).all() and (im[index == 0, 3] < 24).all()
