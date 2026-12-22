"""Crumbs of the Japanese lettering left in the redrawn pictures.

    python -X utf8 tools/residue.py [MINI/0.2 ..] [--min 40]

A crumb is a small group of pixels that kept the original's colour while everything around it was repainted, and whose
colour stands out from what is around it now. Prints picture, place, size and contrast of each; exit 1 if there are any.
Groups that belong to the art are listed in gfx/crumbs.tsv (picture, x,y, reason).
"""
import argparse
import sys
from pathlib import Path

import numpy as np

import dve
import gfx
import images

ROOT = Path(__file__).resolve().parents[1]
KNOWN = ROOT / "gfx/crumbs.tsv"
MOST = 14  # pixels of a crumb


def groups(mask):
    """Connected groups (8 ways) of at most MOST pixels."""
    left = {(int(y), int(x)) for y, x in zip(*np.nonzero(mask))}
    while left:
        todo, group = [left.pop()], []
        while todo:
            y, x = todo.pop()
            group.append((y, x))
            for near in [(y + dy, x + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]:
                if near in left:
                    left.discard(near)
                    todo.append(near)
        if len(group) <= MOST:
            yield group


def crumbs(name, steps):
    """Looked for on the cleaned picture before the English goes on (its letters match an old pixel now and then), and
    only where the English leaves it as it is."""
    old = np.array(images.original(name)).astype(int)
    new = np.array(images.picture(*gfx.draw(name, [{**row, "text": "-"} for row in steps]))).astype(int)
    done = np.array(images.picture(*dve.decode(gfx.encoded(name, steps))[:3])).astype(int)
    same = (old == new).all(axis=2) & (new == done).all(axis=2)
    high, wide = same.shape
    for group in groups(same):
        ys, xs = np.array(group).T
        if ys.min() == 0 or xs.min() == 0 or ys.max() == high - 1 or xs.max() == wide - 1:
            continue
        inside = set(group)
        ring = {(y + dy, x + dx) for y, x in group for dy in (-1, 0, 1) for dx in (-1, 0, 1)} - inside
        around = np.array([new[p] for p in ring])
        mine = np.array([new[p] for p in group])
        if (around[:, 3] > 0).sum() < len(around) or (mine[:, 3] == 0).any():
            clear = (around[:, 3] == 0).mean() > 0.9 and (mine[:, 3] > 0).all()  # a speck on nothing
            if clear:
                yield int(xs.min()), int(ys.min()), len(group), 255
            continue
        # distance to the nearest colour around it: part of a letter or of a grain has a like neighbour
        far = np.abs(mine[:, None, :3] - around[None, :, :3]).sum(axis=2).min(axis=1).max()
        yield int(xs.min()), int(ys.min()), len(group), int(far)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--min", type=int, default=40, help="contrast (sum of R, G, B steps) that counts")
    a = ap.parse_args()
    known = {tuple(r.split("\t")[:2]) for r in KNOWN.read_text(encoding="utf-8").splitlines()[1:]} if KNOWN.is_file() else set()
    bad = 0
    specs = gfx.specs()
    for name in a.names or specs:
        found = [c for c in crumbs(name, specs[name]) if c[3] >= a.min]
        found = [c for c in found if (name, f"{c[0]},{c[1]}") not in known]
        if found:
            bad += 1
            print(name, " ".join(f"{x},{y}:{n}px/{far}" for x, y, n, far in found[:12]), f"({len(found)})")
    print(f"{bad} pictures with crumbs")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
