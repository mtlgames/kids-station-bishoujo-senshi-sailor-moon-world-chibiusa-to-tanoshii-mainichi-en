"""The flower cards of 202: the flower under the lettering is drawn again, smooth, from the outline that shows."""
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "gfx/gen")
from gb_common import SMALL, arr, clean_plate, synth
from gb_inpaint import letter_mask

S = 8  # drawn this much larger, then averaged down

# outer edge of the black outline, clockwise from the tip of the left petal (card pixels)
OUTER = [(8.3, 20), (11, 16.8), (15, 15.4), (19.5, 16.2), (23.8, 19), (24.8, 14), (28, 11.4), (32, 12.4), (35.6, 16),
         (36.6, 11), (38.2, 7.6), (40.3, 7), (42.6, 8.6), (45.2, 13), (48, 18), (54, 22), (59.5, 28), (62.3, 35),
         (62, 42), (59.5, 48.5), (54.5, 53.8), (47, 58), (40, 59.3), (35.2, 60.2), (30, 58.8), (24, 55.5),
         (19, 50.5), (14.5, 43), (10.5, 34), (8.2, 26)]
CORNERS = {4, 8}  # where two petals meet
# lines between the petals
INNER = [[(23.8, 18.5), (25.5, 23), (28.5, 27)], [(33.5, 13), (37.2, 18), (41.5, 22.5)],
         [(29.5, 46), (31.5, 50.5), (34, 54), (37.5, 57.8)]]


def spline(points, corners):
    """A closed Catmull-Rom curve through the points, sharp at the corners."""
    out, n = [], len(points)
    for i in range(n):
        p0, p1, p2, p3 = (np.array(points[(i + k - 1) % n], float) for k in range(4))
        if i in corners:
            p0 = p1
        if (i + 1) % n in corners:
            p3 = p2
        for t in np.linspace(0, 1, 12, endpoint=False):
            out.append(tuple(S * 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                         + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out


def drawing(back, black, mid, light, dark):
    """The whole flower on the empty card."""
    big = Image.fromarray(back.astype("uint8"), "RGBA").resize((back.shape[1] * S, back.shape[0] * S),
                                                              Image.Resampling.NEAREST)
    shape = Image.new("L", big.size)
    edge = spline(OUTER, CORNERS)
    ImageDraw.Draw(shape).polygon(edge, fill=255)
    paint = Image.new("RGBA", big.size, mid)
    d = ImageDraw.Draw(paint)
    # the light upper part of the two top petals, the shade at the foot of the left one
    d.polygon([(S * x, S * y) for x, y in ((24, 10), (31, 11), (33, 17), (31, 22), (26, 21), (24, 17))], fill=light)
    d.polygon([(S * x, S * y) for x, y in ((37, 5), (43, 7), (44, 15), (42, 21), (39, 17), (37, 12))], fill=light)
    d.polygon([(S * x, S * y) for x, y in ((12, 38), (19, 44), (27, 50), (32, 53), (35, 58), (26, 58), (16, 49))],
              fill=dark)
    for line in INNER:
        d.line([(S * x, S * y) for x, y in line], fill=black, width=int(1.6 * S), joint="curve")
    d.line(edge + edge[:2], fill=black, width=int(4.2 * S), joint="curve")  # half of it falls outside the shape
    big.paste(paint, (0, 0), shape)
    px = np.array(big).astype(float)
    return px.reshape(back.shape[0], S, back.shape[1], S, 4).mean(axis=(1, 3))


def flowers():
    out = {}
    plate = clean_plate(SMALL)[0]
    for n, ink, mid, light, dark in (("MINI/202.16", "29315A", (35, 30), (28, 15), (24, 51)),
                                     ("MINI/202.17", "6A2931", (35, 30), (28, 15), (24, 51)),
                                     ("MINI/202.18", "5A4118", (40, 45), (28, 15), (24, 51))):
        a = arr(n)
        hole = letter_mask(a, ["E6E6E6", ink], (7, 12, 57, 40))
        colour = [tuple(int(v) for v in a[y, x]) for x, y in (mid, light, dark)]
        black = tuple(int(v) for v in a[59, 36])
        model = drawing(plate, black, *colour)
        seen = np.unique(a.reshape(-1, 4), axis=0)
        want = a.copy()
        for y, x in zip(*np.nonzero(hole)):
            want[y, x] = seen[((seen[:, :3] - model[y, x, :3]) ** 2).sum(axis=1).argmin()]
        out[n] = ";".join(synth(n, want, hole))
    return out
