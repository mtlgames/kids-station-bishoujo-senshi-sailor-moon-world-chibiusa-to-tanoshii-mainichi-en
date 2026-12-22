import sys
from collections import Counter

import numpy as np

sys.path.insert(0, "tools")
import images

SMALL = [f"MINI/203.{i}" for i in range(13, 17)] + [f"MINI/222.{i}" for i in range(9, 18)] \
    + [f"MINI/215.{i}" for i in range(17, 21)]
BIG = [f"MINI/232.{i}" for i in range(17, 22)] + ["MINI/204.19", "MINI/204.20", "MINI/206.9", "MINI/206.10"] \
    + [f"MINI/228.{i}" for i in range(11, 19)] + [f"MINI/233.{i}" for i in range(18, 21)]
SMALL = [n for n in SMALL if not n.startswith("MINI/215.")]


def arr(n):
    return np.array(images.original(n)).astype(int)


def clean_plate(names):
    """(wanted background, {name: picture}): per pixel the commonest value that is a colour of the empty card."""
    pics = {n: arr(n) for n in names}
    stack = np.stack(list(pics.values()))
    h, w = stack.shape[1:3]
    edge = Counter()
    for y in range(h):
        for x in range(w):
            if y < 13 or y >= h - 13 or x < 11 or x >= w - 11:
                v, c = np.unique(stack[:, y, x], axis=0, return_counts=True)
                if c.max() > len(names) // 2:
                    edge[tuple(v[c.argmax()])] += 1
    bg = {k for k, n in edge.items() if n >= 6}
    paper = (197, 115, 106, 255)
    lettered = ("MINI/203.", "MINI/206.", "MINI/232.")  # their outlines have ornament colours
    plain = [i for i, n in enumerate(names) if not n.startswith(lettered)]
    want = np.zeros((h, w, 4), int)
    missing = 0
    for y in range(h):
        for x in range(w):
            # an ornament is never paper in any card, an item never has the paper's colour
            if (stack[:, y, x] == paper).all(axis=1).any():
                want[y, x] = paper
                continue
            c = Counter(tuple(p) for p in stack[plain, y, x] if tuple(p) in bg)
            if not c:  # hidden everywhere: the card is symmetrical
                c = Counter(tuple(p) for p in stack[:, y, w - 1 - x] if tuple(p) in bg)
            if c:
                want[y, x] = c.most_common(1)[0][0]
            else:
                want[y, x] = paper
                missing += 1
    # the middle of a card has no ornament: text outlines and pictures there must not be taken for one
    if (h, w) == (92, 96):
        want[14:70, 16:80] = paper
    else:
        want[22:45, 14:58] = paper
    return want, pics, bg, missing


RUNS = {}


def longest(colour, pics):
    """(name, x, y, length) of the longest horizontal run of one colour in the cards."""
    key = (colour, tuple(pics))
    if key not in RUNS:
        best = (None, 0, 0, 0)
        for n, p in pics.items():
            same = (p == colour).all(axis=2)
            for y in range(p.shape[0]):
                run = 0
                for x in range(p.shape[1]):
                    run = run + 1 if same[y, x] else 0
                    if run > best[3]:
                        best = (n, x - run + 1, y, run)
        RUNS[key] = best
    return RUNS[key]


def pastes(target, box, want, pics):
    """paste steps that turn target's rectangle into the wanted background."""
    x0, y0, w, h = box
    mine = arr(target)
    steps = []
    for y in range(y0, y0 + h):
        x = x0
        while x < x0 + w:
            if (mine[y, x] == want[y, x]).all():
                x += 1
                continue
            best, far = None, x
            for n, p in pics.items():
                i = x
                while i < x0 + w and (p[y, i] == want[y, i]).all():
                    i += 1
                if i > far:
                    best, far = n, i
            if best:
                steps.append(f"paste:{best}:{x},{y},{far - x},1:{x},{y}")
                x = far
            else:
                # no card shows this pixel empty: take a run of the same colour from anywhere
                length = 1
                while x + length < x0 + w and (want[y, x + length] == want[y, x]).all() \
                        and not any((p[y, x + length] == want[y, x + length]).all() for p in pics.values()):
                    length += 1
                n, sx, sy, got = longest(tuple(want[y, x]), pics)
                length = min(length, got)
                steps.append(f"paste:{n}:{sx},{sy},{length},1:{x},{y}")
                x += length
    return steps


def synth(name, want, hole):
    """paste steps that give the hole pixels of a picture the wanted colours, copied from the picture itself."""
    a = arr(name)
    pics = {name: a}
    steps = []
    for y in range(a.shape[0]):
        x = 0
        while x < a.shape[1]:
            if not hole[y, x] or (a[y, x] == want[y, x]).all():
                x += 1
                continue
            length = 1
            while x + length < a.shape[1] and hole[y, x + length] and (want[y, x + length] == want[y, x]).all():
                length += 1
            n, sx, sy, got = longest(tuple(want[y, x]), pics)
            if not got:
                raise ValueError(f"{name}: no pixel of colour {want[y, x]}")
            length = min(length, got)
            steps.append(f"paste:{n}:{sx},{sy},{length},1:{x},{y}")
            x += length
    return steps


def inkbox(a, inner, back=None):
    """Bounding box (x, y, w, h) inside `inner` of pixels that differ from the background."""
    x0, y0, w, h = inner
    part = a[y0:y0 + h, x0:x0 + w]
    if back is None:
        v, c = np.unique(part.reshape(-1, 4), axis=0, return_counts=True)
        ref = v[c.argmax()]
    else:
        ref = back[y0:y0 + h, x0:x0 + w]
    diff = np.abs(part - ref).sum(axis=2) > 36
    ys, xs = np.nonzero(diff)
    if not len(xs):
        return None
    return (int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max() - xs.min()) + 1, int(ys.max() - ys.min()) + 1)


def hexes(a, box, n=6):
    x, y, w, h = box
    c = Counter("%02X%02X%02X" % tuple(p[:3]) for row in a[y:y + h, x:x + w] for p in row if p[3])
    return " ".join(f"{k}:{v}" for k, v in c.most_common(n))
