"""Which of the redrawn pictures are on a screenshot, and where: their own pixels are searched in it.

    python -X utf8 tools/onscreen.py SHOT.png.. [--pack 221] [--part MINI/221.8 ..]

find(shot, names) returns [(name, x, y, share of the picture's solid pixels that fit)]. A picture counts from FIT on:
other sprites may cover a part of it. Colours are compared exactly, in the console's 15 bits. Scaled, turned or tinted
pictures aren't found.
"""
import argparse
import functools
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # else every process that imports numpy reserves 600 MB for threads
import numpy as np
from PIL import Image

import dve
import gfx
import tints

FIT = 0.80
PROBES = 24     # solid pixels looked at first, over all places at once


@functools.lru_cache(None)
def pictures():
    english = gfx.english()
    return english | {n: data for n, data in tints.pictures(english).items() if n in english}


# Pictures the game draws in pieces: x, y, w, h of each. A piece's name is the picture's, "#" and its number.
PIECES = {
    **{f"MINI/229.{n}": [(0, 0, 112, 24)] for n in (18, *range(22, 47))},  # behind the plate: strips with its last sound
    **{f"MINI/1.{n}": [(0, 0, 120, 92), (0, 92, 120, 92)] for n in (1, 2, 3, 4)},          # two story cards each
    "OP/5.0": [(0, y, 64, 16) for y in (0, 16, 32)],       # the difficulty words
    "OP/8.0": [(0, y, 48, 24) for y in range(0, 120, 24)],  # play times, chosen
    "OP/9.0": [(0, y, 48, 20) for y in range(0, 100, 20)],  # and the others
}


def pieces(names):
    """The names to search for: pictures, or their pieces."""
    return [p for n in names for p in ([f"{n}#{k}" for k in range(len(PIECES[n]))] if n in PIECES else [n])]


@functools.lru_cache(None)
def solid(name):
    """(ys, xs, colours) of the solid pixels, the ones that tell most first."""
    name, _, piece = name.partition("#")
    head, palette, rows, _ = dve.decode(pictures()[name])
    index = np.frombuffer(b"".join(rows), np.uint8).reshape(head["h"], head["w"])
    if piece:
        x, y, w, h = PIECES[name][int(piece)]
        index = index[y:y + h, x:x + w]
        head = {**head, "w": w, "h": h}
    colours = head["colours"] // max(1, head["palettes"])
    words = np.array(list(palette[:colours]) + [0] * (256 - colours), np.int32)[index]
    ys, xs = np.nonzero(words)
    words = (words[ys, xs] & 0x7FFF).astype(np.uint16)
    # rare colours first, spread by a fixed shuffle: a plate's plain background says little
    values, back, count = np.unique(words, return_inverse=True, return_counts=True)
    order = np.lexsort((np.random.default_rng(1).permutation(len(words)), count[back] // max(1, len(words) // 12)))
    return ys[order], xs[order], words[order], (head["h"], head["w"])


def screen(path):
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.uint16) >> 3
    return im[..., 0] | im[..., 1] << 5 | im[..., 2] << 10


def find(shot, names):
    """shot: an array of screen() or a path."""
    if not isinstance(shot, np.ndarray):
        shot = screen(shot)
    out, (high, wide) = [], shot.shape[:2]
    for name in names:
        ys, xs, words, (h, w) = solid(name)
        if h > high or w > wide or not len(ys):
            continue
        rows, cols = high - h + 1, wide - w + 1
        hits = np.zeros((rows, cols), np.uint8)
        for y, x, word in zip(ys[:PROBES], xs[:PROBES], words[:PROBES]):
            hits += shot[y:y + rows, x:x + cols] == word
        best = None
        for place in np.nonzero(hits.ravel() >= max(PROBES * 0.4, int(hits.max()) - 1))[0][:12]:
            y, x = divmod(int(place), cols)
            fit = float((shot[ys + y, xs + x] == words).mean())
            if 0.45 < fit < FIT and h * w >= 5000:  # a large picture drawn as a quad: its rows and columns shift by one
                part = np.pad(shot[y:y + h, x:x + w], 1)
                near = np.zeros(len(ys), bool)
                for dy in (0, 1, 2):
                    for dx in (0, 1, 2):
                        near |= part[ys + dy, xs + dx] == words
                fit = float(near.mean())
            if best is None or fit > best[3]:
                best = name, x, y, fit
        if best and best[3] >= FIT:
            out.append(best)
    # letters of one size look alike: in one place, give or take 2 pixels, only the best fit counts (and its copies)
    return [f for f in out if not any(g[3] > f[3] and abs(g[1] - f[1]) <= 2 and abs(g[2] - f[2]) <= 2
                                      and solid(g[0])[3] == solid(f[0])[3] for g in out)]


def blank():
    """Pictures with nothing left in them: counters that have no English."""
    return {n for n in pictures() if not len(solid(n)[0])}


def of_pack(entry):
    return [n for n in pictures() if n.startswith(f"MINI/{entry}.")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", nargs="+", type=Path)
    ap.add_argument("--pack", type=int)
    ap.add_argument("--part", nargs="*", default=[])
    a = ap.parse_args()
    names = a.part + (of_pack(a.pack) if a.pack is not None else [])
    for path in a.shots:
        for name, x, y, fit in find(path, names or list(pictures())):
            print(f"{path.name}\t{name}\t{x},{y}\t{fit:.2f}")


if __name__ == "__main__":
    sys.exit(main())
