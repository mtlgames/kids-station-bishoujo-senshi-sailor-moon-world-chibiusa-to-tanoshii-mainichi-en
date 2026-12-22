"""Writes gfx/story.tsv and gfx/styles/story.tsv."""
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, "gfx/gen")
from gb_common import BIG, SMALL, arr, clean_plate, pastes, synth
from gb_flower import flowers
from gb_plate import plate
from gb_inpaint import greetings, light

rows = []


def merged(steps):
    """One paste for runs that repeat on following rows."""
    out, open_ = [], {}
    for step in steps:
        part = step.split(":")
        if part[0] == "paste":
            sx, sy, w, h = map(int, part[2].split(","))
            x, y = map(int, part[3].split(","))
            key = (part[1], sx, x, w, y - sy)
            if key in open_ and out[open_[key]][3] + out[open_[key]][5] == y:
                out[open_[key]][5] += h
                continue
            open_[key] = len(out)
            out.append([part[1], sx, x, y, w, h, y - sy])
        else:
            out.append(step)
    return [o if isinstance(o, str) else f"paste:{o[0]}:{o[1]},{o[3] - o[6]},{o[4]},{o[5]}:{o[2]},{o[3]}" for o in out]


def add(n, clear, box, size, style, text, turn=0):
    steps = merged(clear.split(";"))
    while len(steps) > 150:
        rows.append((f"MINI/{n}", ";".join(steps[:150]), "-", "-", "-", "0", "-"))
        steps = steps[150:]
    rows.append((f"MINI/{n}", ";".join(steps), box, str(size), style, str(turn), text))


def styles():
    out = ["style\tfont\tweight\tfill\toutline\twidth\toutline2\twidth2\tshear\talign\tleading"]

    def s(name, fill, outline, width=1.3, lead=0, font="round", shear=0, weight=650):
        out.append(f"{name}\t{font}\t{weight}\t{fill}\t{outline}\t{width}\t-\t-\t{shear}\tc\t{lead}")

    s("story_card", "E6E6E6", "6A3139")
    s("story_manners", "E6E6E6", "73394A", lead=22)
    s("story_greet_card", "E6E6DE", "8B4A4A", 1.5, lead=23)
    s("story_time_card", "E6E6E6", "832931", lead=20)
    s("story_red", "E6E6DE", "832931")
    s("story_dark", "E6E6DE", "73394A")
    s("story_teal", "E6E6DE", "395252")
    s("story_greet", "E6CD7B>EEA483", "622931", 1.6)
    s("story_start", "E6D57B>EE9483", "622931", 3, shear=0.22, weight=700)
    s("story_paint_red", "E6E6D5", "621818", 1.6)
    s("story_paint_blue", "E6E6D5", "18185A", 1.6)
    s("story_paint_yellow", "E6E6D5", "834108", 1.6)
    s("story_paint_white", "E6E6D5", "525241", 1.6)
    s("story_fl_blue", "E6E6E6", "29315A", 1.8)
    s("story_fl_red", "E6E6E6", "6A2931", 1.8)
    s("story_fl_yellow", "E6E6E6", "5A4118", 1.8)
    s("story_light_red", "E6E6E6", "733129", 2.6)
    s("story_light_green", "E6E6E6", "29626A", 2.6)
    s("story_brush", "181818", "181818", 0.2, font="brush", weight=400)
    return "\n".join(out) + "\n"


# flower colours, on the flower
under = flowers()
for n, colour, style in ((16, "Blue", "story_fl_blue"), (17, "Red", "story_fl_red"), (18, "Yellow", "story_fl_yellow")):
    add(f"202.{n}", under[f"MINI/202.{n}"], "6,20,60,28", 22, style, colour)

# cards: the empty background is put together from the other cards
want, pics, _, _ = clean_plate(SMALL)
for n, text in ((13, "Tulip"), (14, "Sunflower"), (15, "Carnation"), (16, "Dandelion")):
    add(f"203.{n}", ";".join(pastes(f"MINI/203.{n}", (5, 13, 62, 38), want, pics)), "5,22,62,22", 15, "story_card", text)

want, pics, _, _ = clean_plate(BIG)
for n, text in ((9, "Say you\\nneed to use\\nthe toilet"), (10, "Don't say\\nanything")):
    add(f"206.{n}", ";".join(pastes(f"MINI/206.{n}", (7, 7, 82, 78), want, pics)), "7,8,82,76", 19, "story_manners", text)
for n, text in enumerate(("Good\\nmorning", "Hello", "Good\\nevening", "Thank\\nyou", "I'm\\nsorry"), 17):
    add(f"232.{n}", ";".join(pastes(f"MINI/232.{n}", (6, 22, 84, 42), want, pics)), "7,18,82,50", 21,
        "story_greet_card", text)

add("207.32", "empty:0,0,208,56", "1,0,206,56", 50, "story_start", "Start!")
add("213.47", "empty:0,0,208,56", "1,0,206,56", 50, "story_start", "Start!")

add("208.15", plate("208.15", 9, 71), "7,6,74,20", 15, "story_teal", "Example")
add("208.33", plate("208.33", 16, 58), "7,6,74,20", 15, "story_red", "OK")
add("224.27", plate("224.27", 16, 58), "7,6,74,20", 15, "story_red", "OK")
add("217.19", plate("217.19", 14, 61), "7,6,74,20", 15, "story_dark", "OK")
add("214.19", plate("214.19", 17, 40), "7,6,58,20", 14, "story_dark", "Look")
add("214.20", plate("214.20", 12, 52), "7,6,58,20", 14, "story_dark", "Cross")
add("218.15", plate("218.15", 12, 83), "7,6,90,20", 15, "story_dark", "Put Away")
add("218.16", plate("218.16", 9, 55), "6,6,60,20", 14, "story_dark", "Throw Away")

cards = greetings()
for n, text in ((12, "Morning\\nGreeting"), (13, "Daytime\\nGreeting"), (14, "Evening\\nGreeting")):
    add(f"212.{n}", cards[f"MINI/212.{n}"], "6,16,68,46", 16, "story_time_card", text)
for n, text in ((15, "Good morning"), (16, "Hello"), (17, "Good evening")):
    add(f"212.{n}", "flat:6,9,116,31", "8,10,112,29", 22, "story_greet", text)

for n, text, style in ((6, "Red", "red"), (7, "Blue", "blue"), (8, "Yellow", "yellow"), (9, "White", "white")):
    add(f"225.{n}", "flat:8,19,56,32", "8,22,56,28", 20, f"story_paint_{style}", text)

for n, text in ((19, "Fox"), (20, "Rabbit"), (21, "Elephant"), (22, "Giraffe")):
    add(f"230.{n}", plate(f"230.{n}", 17, 63), "14,6,68,20", 15, "plate", text)

# the big light's two windows are at 16,16 and 16,80
add("236.20", light("MINI/236.20", "733129", "MINI/236.18", (16, 16)), "5,22,86,42", 34, "story_light_red", "Red")
add("236.21", light("MINI/236.21", "29626A", "MINI/236.19", (16, 80)), "5,22,86,42", 34, "story_light_green",
    "Green")


# ---- the fortune box: the label is light paper with dark brush strokes ----
def label_clear(name):
    a = arr(name)
    light = (a[:, :, 0] > 200) & (a[:, :, 1] > 200) & (a[:, :, 2] > 190) & (a[:, :, 3] > 0)
    steps, spots = [], []
    for y in range(a.shape[0]):
        xs = np.nonzero(light[y])[0]
        if len(xs) < 2:
            continue
        x0, x1 = xs.min(), xs.max() + 1
        dark = np.nonzero(np.abs(a[y, x0:x1, :3] - a[y, xs[0], :3]).sum(axis=1) > 24)[0]
        if len(dark):
            lo, hi = x0 + dark.min(), x0 + dark.max() + 1
            paper = (230, 222, 213, 255)  # flat: would take the highlight's colour on some rows
            want = a.copy()
            want[y, lo:hi] = paper
            hole = np.zeros(a.shape[:2], bool)
            hole[y, lo:hi] = True
            steps += synth(name, want, hole)
            spots += [(x, y) for x in range(lo, hi) if np.abs(a[y, x, :3]).sum() < 200]
    pts = np.array(spots, float)
    vals, vecs = np.linalg.eigh(np.cov((pts - pts.mean(axis=0)).T))
    axis = vecs[:, vals.argmax()]
    if axis[1] < 0:
        axis = -axis
    angle = np.degrees(np.arctan2(axis[1], axis[0]))
    print(name, "text centre", pts.mean(axis=0).round(), "angle", angle.round(1), "extent", pts.min(axis=0), pts.max(axis=0))
    return ";".join(steps)


add("220.7", label_clear("MINI/220.7"), "22,34,84,84", 22, "story_brush", "Fortune", -71)
add("220.8", label_clear("MINI/220.8"), "44,-14,90,90", 23, "story_brush", "Fortune", -70)


# ---- the fortune sticks: each written row is replaced by a clean row of the stick higher up ----
def stick_clear(name):
    a = arr(name)
    h, w = a.shape[:2]

    def span(y):
        xs = np.nonzero(a[y, :, 3] > 0)[0]
        return (xs.min(), xs.max() + 1) if len(xs) else None

    def ink(y, lo, hi):
        # the stick is an outline and a shade on each side; anything else that is not wood is writing
        return [x for x in range(lo + 5, hi - 5) if np.abs(a[y, x, :3] - (222, 206, 172)).sum() > 60]

    written, clean = [], []
    for y in range(h):
        s = span(y)
        if not s:
            continue
        lo, hi = s
        got = ink(y, lo, hi)
        (written if got else clean).append((y, lo, hi, got))
    steps, spots = [], []
    for y, lo, hi, got in written:
        spots += [(x, y) for x in got]
        same = [c for c in clean if c[2] - c[1] == hi - lo and c[0] < 100]
        if same:
            def off(c):
                n = c[2] - c[1]
                return int((np.abs(a[c[0], c[1]:c[2]] - a[y, lo:hi]).sum(axis=1) > 60).sum()) if n else 999
            best = min(same, key=off)
            steps.append(f"paste:{name}:{best[1]},{best[0]},{hi - lo},1:{lo},{y}")
        else:
            steps.append(f"mask:{min(got) - 1},{y},{max(got) - min(got) + 3},1:181818,525231:1")
    pts = np.array(spots, float)
    vals, vecs = np.linalg.eigh(np.cov((pts - pts.mean(axis=0)).T))
    axis = vecs[:, vals.argmax()]
    if axis[1] < 0:
        axis = -axis
    angle = np.degrees(np.arctan2(axis[1], axis[0]))
    print(name, "text centre", pts.mean(axis=0).round(), "angle", angle.round(1), "extent", pts.min(axis=0), pts.max(axis=0))
    return ";".join(steps)


for n, text in ((9, "Little Luck"), (10, "Good Luck"), (11, "Great Luck")):
    add(f"220.{n}", stick_clear(f"MINI/220.{n}"), "7,40,88,88", 19, "story_brush", text, -71)

head = "id\tclear\tbox\tsize\tstyle\tturn\ttext\n"
with open("gfx/story.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write(head + "".join("\t".join([r[0], r[1] or "-", *r[2:]]) + "\n" for r in rows))
with open("gfx/styles/story.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write(styles())
print(len({r[0] for r in rows}), "pictures")
