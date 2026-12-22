"""Writes gfx/counters.tsv and gfx/styles/counters.tsv."""
import sys

import numpy as np

sys.path.insert(0, "gfx/gen")
from gb_common import arr
from gb_plate import plate

rows = []


def add(n, clear, box="-", size="-", style="-", text="-"):
    rows.append((f"MINI/{n}", clear, box, str(size), style, "0", text))


# counter words: the digit is drawn elsewhere, so nothing is left
for n, size in (("210.19", (32, 32)), ("210.20", (32, 32)), ("211.31", (32, 32)), ("211.40", (20, 20)),
                ("227.45", (16, 16))):
    add(n, f"empty:0,0,{size[0]},{size[1]}")
add("234.4", "empty:0,0,24,24")


# number plates: the plate is emptied and its own digit put back in the middle
def centred(n):
    a = arr("MINI/" + n)
    h, w = a.shape[:2]
    paper = a[h // 2, 10]
    used = [x for x in range(9, w - 9) if (np.abs(a[8:h - 8, x] - paper).sum(axis=1) > 40).any()]
    first = used[0]
    last = first
    while last + 1 in used:
        last += 1
    # the soft edge of the digit and of what follows it
    left, right = first - 1, min(last + 2, used[-1])
    wide = right - left
    steps = plate(n, used[0] - 2, used[-1] - used[0] + 5)
    top, high = (int(v) for v in steps.split(";")[0].split(":")[2].split(",")[1::2])
    add(n, f"{steps};paste:MINI/{n}:{left},{top},{wide},{high}:{(w - wide) // 2},{top}")


for i in range(41, 50):
    centred(f"211.{i}")
for i in range(17, 26):
    centred(f"227.{i}")

# fruit names, big and small
for n, text, style in ((15, "Orange", "orange"), (16, "Apple", "apple"), (17, "Strawberry", "strawberry"),
                       (18, "Melon", "melon")):
    add(f"211.{n}", "empty:0,0,64,24", "0,0,64,24", 16, f"counters_{style}", text)
    add(f"211.{n + 4}", "empty:0,0,56,20", "0,0,56,20", 14, f"counters_{style}", text)

add("227.46", "empty:0,0,40,24", "0,0,40,24", 16, "counters_minus", "Minus")
# the sign over the shop
add("211.1", "rows:126,13,160,50", "112,17,188,46", 34, "counters_sign", "Fruit Shop")


def styles():
    out = ["style\tfont\tweight\tfill\toutline\twidth\toutline2\twidth2\tshear\talign\tleading"]

    def s(name, fill, outline, width, outline2="-", width2="-", shear=0, weight=650):
        out.append(f"{name}\tround\t{weight}\t{fill}\t{outline}\t{width}\t{outline2}\t{width2}\t{shear}\tc\t0")

    s("counters_orange", "DED56A>C58B41", "5A4131", 1.4, "526A62", 0.6)
    s("counters_apple", "E6CD6A>CD8362", "5A3931", 1.4, "526A6A", 0.6)
    s("counters_strawberry", "E6C59C>D58B83", "5A3939", 1.4, "526A6A", 0.6)
    s("counters_melon", "C5E6A4>94C58B", "39524A", 1.4, "417373", 0.6)
    s("counters_minus", "E6D57B>EE9483", "622931", 1.6)
    s("counters_sign", "EEEEEE", "41414A", 1.2, shear=0.12, weight=700)
    return "\n".join(out) + "\n"


with open("gfx/counters.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write("id\tclear\tbox\tsize\tstyle\tturn\ttext\n" + "".join("\t".join(r) + "\n" for r in rows))
with open("gfx/styles/counters.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write(styles())
print(len(rows), "pictures")
