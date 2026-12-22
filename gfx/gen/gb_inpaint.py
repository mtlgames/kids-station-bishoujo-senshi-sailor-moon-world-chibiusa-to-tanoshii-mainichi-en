"""What lies under the lettering of the flower cards (202) and the traffic-light cards (236)."""
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, "gfx/gen")
from gb_common import BIG, SMALL, arr, clean_plate, synth


def greetings():
    """212.12-14: no empty card of their size; the three of them and their mirror images cover most of it."""
    names = ["MINI/212.12", "MINI/212.13", "MINI/212.14"]
    stack = np.stack([arr(n) for n in names] + [arr(n)[:, ::-1] for n in names])
    paper = np.array((197, 115, 106, 255))
    corner = Counter()
    for p in stack[:, :, :13].reshape(-1, 4):
        corner[tuple(p)] += 1
    inks = [(131, 41, 49), (230, 230, 230), (139, 57, 57)]
    shades = {k for k, c in corner.items() if c > 40 and k[0] > 120 and k[1] < 125 and k[2] < 125
              and all(sum(abs(k[i] - ink[i]) for i in range(3)) > 20 for ink in inks)}
    out = {}
    for n in names:
        a = arr(n)
        hole = letter_mask(a, ["832931", "E6E6E6", "8B3939"], (6, 9, 68, 54))
        want = a.copy()
        for y, x in zip(*np.nonzero(hole)):
            column = [tuple(p) for p in stack[:, y, x]]
            found = Counter(p for p in column if p in shades)
            if tuple(paper) in column or not found or (10 <= x < 70 and 20 <= y < 50):
                want[y, x] = paper
            else:
                want[y, x] = found.most_common(1)[0][0]
        out[n] = ";".join(synth(n, want, hole))
    return out

sys.path.insert(0, "tools")
import images


def letter_mask(a, colours, box, by=1):
    near = np.zeros(a.shape[:2], bool)
    for c in colours:
        rgb = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
        near |= np.abs(a[:, :, :3] - rgb).sum(axis=2) <= 60
    x, y, w, h = box
    keep = np.zeros_like(near)
    keep[y:y + h, x:x + w] = near[y:y + h, x:x + w]
    grown = np.array(Image.fromarray(keep).convert("L").filter(ImageFilter.MaxFilter(2 * by + 1))) > 0
    return grown


def nearest(want, hole, known):
    """Fill what is left from the nearest known pixel, then take the most common colour round it once."""
    ys, xs = np.nonzero(known & (want[:, :, :3].sum(axis=2) > 200))  # an outline must not spread into a blot
    out = want.copy()
    for y, x in zip(*np.nonzero(hole)):
        d = (ys - y) ** 2 + (xs - x) ** 2
        i = d.argmin()
        out[y, x] = want[ys[i], xs[i]]
    smooth = out.copy()
    for y, x in zip(*np.nonzero(hole)):
        c = Counter(tuple(p) for p in out[y - 2:y + 3, x - 2:x + 3].reshape(-1, 4))
        smooth[y, x] = c.most_common(1)[0][0]
    return smooth


def flowers():
    names = ["MINI/202.16", "MINI/202.17", "MINI/202.18"]
    inks = {"MINI/202.16": "29315A", "MINI/202.17": "6A2931", "MINI/202.18": "5A4118"}
    pics = {n: arr(n) for n in names}
    holes = {n: letter_mask(pics[n], ["E6E6E6", inks[n]], (7, 12, 57, 40)) for n in names}
    out = {}
    for n in names:
        a, hole = pics[n], holes[n]
        want = a.copy()
        left = hole.copy()
        for other in names:
            if other == n:
                continue
            b = pics[other]
            seen = {}
            for y, x in zip(*np.nonzero(~hole & ~holes[other])):
                seen.setdefault(tuple(b[y, x]), Counter())[tuple(a[y, x])] += 1
            for y, x in zip(*np.nonzero(left & ~holes[other])):
                if tuple(b[y, x]) in seen:
                    want[y, x] = seen[tuple(b[y, x])].most_common(1)[0][0]
                    left[y, x] = False
        # what is still hidden: card background where its surroundings are background, else flower
        plate = clean_plate(SMALL)[0]
        back = np.abs(want[:, :, :3] - plate[:, :, :3]).sum(axis=2) <= 24
        # the flower's outline, traced on the originals
        shape = Image.new("L", (72, 68))
        ImageDraw.Draw(shape).polygon([(10, 16), (14, 14), (19, 15), (23, 17), (25, 10), (28, 11), (32, 13), (39, 5),
                                       (43, 11), (44, 17), (49, 21), (56, 31), (58, 41), (55, 50), (46, 56), (36, 58),
                                       (26, 56), (18, 51), (14, 45), (11, 36), (10, 26)], fill=255)
        inside = np.array(shape) > 0
        deep = np.array(shape.filter(ImageFilter.MinFilter(5))) > 0
        vivid = want[:, :, :3].max(axis=2) - want[:, :, :3].min(axis=2) > 100  # petals, not the card's ornament
        junk = hole & inside & ~vivid
        filled = nearest(want, (left | junk) & inside, ~left & vivid & inside)
        left = left | junk
        seen = np.unique(a[~hole].reshape(-1, 4), axis=0)

        def closest(value):
            return seen[((seen[:, :3] - value) ** 2).sum(axis=1).argmin()]

        for y, x in zip(*np.nonzero(left)):
            if not inside[y, x]:
                filled[y, x] = closest(plate[y, x, :3])
            elif not deep[y, x]:
                filled[y, x] = closest(np.array([24, 24, 24]))
        want = filled
        out[n] = ";".join(synth(n, want, hole))
    return out


def light(name, ink, lamp, at):
    """The card shows the big light (236.17) smaller and darker: find where, and fit the colours."""
    card = arr(name)
    hole = letter_mask(card, ["E6E6E6", ink], (7, 16, 82, 52), 2)
    hole[:, :6] = hole[:, 90:] = False
    plate = clean_plate(BIG)[0]
    big = images.original("MINI/236.17")
    big.alpha_composite(images.original(lamp), at)
    best = None
    paper = np.array([197, 115, 106])
    seen = ~hole
    for edge in (slice(0, 6), slice(-6, None)):
        seen[edge, :] = False
        seen[:, edge] = False
    for wide in range(int(big.width * 0.6), int(big.width * 0.95)):
        small = np.array(big.resize((wide, round(big.height * wide / big.width)), Image.Resampling.BILINEAR)).astype(float)
        h = small.shape[0]
        for dx in range(10, 30):
            if dx + wide > 96:
                break
            for dy in range(-h + 40, 45):
                layer = np.zeros((92, 96, 4))
                y0, y1 = max(dy, 0), min(dy + h, 92)
                layer[y0:y1, dx:dx + wide] = small[y0 - dy:y1 - dy]
                on = seen & (layer[:, :, 3] > 250)
                if on.sum() < 700:
                    continue
                src, dst = layer[on][:, :3], card[on][:, :3]
                fit = np.stack([np.polyfit(src[:, c], dst[:, c], 1) for c in range(3)])
                err = np.minimum(np.abs(src * fit[:, 0] + fit[:, 1] - dst).sum(axis=1), 150).mean()
                # pixels outside the light should be the card's paper or ornament, not grey metal
                if best is None or err < best[0]:
                    best = (err, wide, dx, dy, layer, fit)
    err, wide, dx, dy, layer, fit = best
    print(name, "fit", round(float(err), 1), wide, dx, dy)
    model = np.clip(layer[:, :, :3] * fit[:, 0] + fit[:, 1], 0, 255)
    colours = np.unique(card[~hole & (card[:, :, 3] > 0)].reshape(-1, 4), axis=0)
    want = card.copy()
    for y, x in zip(*np.nonzero(hole)):
        value = model[y, x] if layer[y, x, 3] > 128 else plate[y, x, :3]
        want[y, x] = colours[((colours[:, :3] - value) ** 2).sum(axis=1).argmin()]
    return ";".join(synth(name, want, hole))
