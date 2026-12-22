"""Ends of the Japanese strokes that stuck out of a cleared rectangle and stayed in the redrawn picture.

    python -X utf8 tools/gfx.py make && python -X utf8 tools/recon/cut_strokes.py        (3 seconds)

tools/residue.py finds specks inside a repainted area; this finds the pieces at its edge: a small group of unchanged pixels
that belonged to a larger stroke in the original, stands out from what is around it now and has no new letter beside it.
Most hits are dots and holes of the new letters, so look at them: `tools/gfx.py sheet OUT.png NAME --zoom 3`.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
MOST = 24  # pixels of a piece


def grow(im, seed, limit, near):
    """Pixels joined to the seed (8 ways) with a colour close to the seed's; stops above limit."""
    h, w = im.shape[:2]
    base, todo, got = im[seed], [seed], {seed}
    while todo and len(got) <= limit:
        y, x = todo.pop()
        for yy in range(max(0, y - 1), min(h, y + 2)):
            for xx in range(max(0, x - 1), min(w, x + 2)):
                if (yy, xx) not in got and np.abs(im[yy, xx] - base).sum() <= near:
                    got.add((yy, xx))
                    todo.append((yy, xx))
    return got


def pieces(name):
    """(picture, [(size, contrast, x, y)]), biggest first; None for a copy of another picture."""
    import images
    path = ROOT / "work/gfx/en" / f"{name.replace('/', '_')}.png"
    if not path.is_file():
        return name, None
    jp = np.asarray(images.original(name).convert("RGBA")).astype(int)
    en = np.asarray(Image.open(path).convert("RGBA")).astype(int)
    if jp.shape != en.shape:
        return name, None
    changed = np.abs(jp - en).sum(2) > 0
    h, w = changed.shape
    beside, padded = np.zeros_like(changed), np.pad(changed, 1)
    for dy in range(3):
        for dx in range(3):
            beside |= padded[dy:dy + h, dx:dx + w]
    out, seen = [], set()
    for y, x in zip(*np.nonzero(beside & ~changed)):
        y, x = int(y), int(x)
        if (y, x) in seen or en[y, x, 3] == 0:
            continue
        group = grow(en, (y, x), MOST, 70)
        seen |= group
        if len(group) > MOST or any(changed[q] for q in group):
            continue
        ys, xs = [q[0] for q in group], [q[1] for q in group]
        around = en[max(0, min(ys) - 2):max(ys) + 3, max(0, min(xs) - 2):max(xs) + 3]
        if (np.abs(around - en[y, x]).sum(2) <= 100).sum() > len(group) + 1:
            continue
        ring = {(yy, xx) for a, b in group for yy in range(max(0, a - 1), min(h, a + 2))
                for xx in range(max(0, b - 1), min(w, b + 2))} - group
        contrast = float(np.median([np.abs(en[q] - en[y, x]).sum() for q in ring]))
        if (contrast >= 90 and sum(changed[q] for q in ring) >= 0.1 * len(ring)
                and len(grow(jp, (y, x), 80, 130)) >= 3 * len(group)):
            out.append((len(group), int(contrast), x, y))
    return name, sorted(out, reverse=True)


if __name__ == "__main__":
    import onscreen
    with ProcessPoolExecutor(4) as workers:
        for picture, found in workers.map(pieces, list(onscreen.pictures()), chunksize=8):
            if found and sum(f[0] for f in found) >= 2:
                print(picture, " ".join(f"{x},{y}:{n}px/{c}" for n, c, x, y in found[:5]), f"({len(found)})")
