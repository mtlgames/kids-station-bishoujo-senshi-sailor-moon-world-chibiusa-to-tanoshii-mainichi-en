"""The disc's still images by name (docs/re/graphics.tsv): MINI/209.12 = archive, entry, part; part 0 of a lone image.

    python -X utf8 tools/images.py sheet OUT.png NAME|GROUP.. [--zoom 1] [--width 1400]   labelled originals, zoomed
    python -X utf8 tools/images.py png NAME.. --out DIR        the originals as palette PNGs
"""
import argparse
import csv
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

import archive
import dve

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
FILES = {"MINI": "DATA/MINI.CHM", "OP": "DATA/OP.CHM", "K_PAK": "DATA/K_PAK.CHM", "M_CRD": "M_CRD.CHM",
         "KEIKOKU": "KEIKOKU.DVE"}
SURVEY = ROOT / "docs/re/graphics.tsv"


def survey():
    """The rows of docs/re/graphics.tsv, in order."""
    with open(SURVEY, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


@lru_cache(None)
def blob(pack):
    path = TREE / FILES[pack]
    return (path if path.exists() else TREE / "DATA" / FILES[pack]).read_bytes()


@lru_cache(None)
def outer(pack):
    return archive.Archive(blob(pack))


def raw(name):
    """The stored bytes of an image."""
    pack, where = name.split("/")
    slot, part = map(int, where.split("."))
    if pack == "KEIKOKU":
        return blob(pack)
    entry = outer(pack)[slot]
    inner = archive.nested(entry)
    return inner[part] if inner else entry


def load(name):
    """(header, palette words, rows of pixel indexes) of an original."""
    return dve.decode(raw(name))[:3]


def rgb(word):
    return tuple((word >> s & 31) * 255 // 31 for s in (0, 5, 10))


def picture(head, palette, rows):
    """An RGBA picture; colour 0x0000 is transparent."""
    colours = [(*rgb(w), 0 if w == 0 else 255) for w in palette]
    colours += [(0, 0, 0, 0)] * (256 - len(colours))
    im = Image.new("RGBA", (head["w"], head["h"]))
    im.putdata([colours[p] for row in rows for p in row])
    return im


def original(name):
    return picture(*load(name))


def names(words):
    """Image names; a survey group stands for its rows."""
    rows = survey()
    out = []
    for word in words:
        out += [r["id"] for r in rows if r["group"] == word] or [word]
    return out


def sheet(images, path, zoom=1, width=1400):
    """[(label, picture)] on one grey sheet."""
    x = y = tall = 0
    spots = []
    for label, im in images:
        w, h = max(im.width * zoom, 7 * len(label)) + 6, im.height * zoom + 16
        if x and x + w > width:
            x, y, tall = 0, y + tall, 0
        spots.append((x, y, label, im))
        x, tall = x + w, max(tall, h)
    page = Image.new("RGB", (width, y + tall), (128, 128, 128))
    draw = ImageDraw.Draw(page)
    for x, y, label, im in spots:
        draw.text((x, y), label, fill=(255, 255, 0))
        big = im.resize((im.width * zoom, im.height * zoom), Image.Resampling.NEAREST)
        page.paste(big, (x, y + 13), big)
    page.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheet", "png"])
    ap.add_argument("names", nargs="+")
    ap.add_argument("--out", default="work/gfx/jp")
    ap.add_argument("--zoom", type=int, default=1)
    ap.add_argument("--width", type=int, default=1400)
    a = ap.parse_args()
    if a.cmd == "sheet":
        sheet([(n, original(n)) for n in names(a.names[1:])], a.names[0], a.zoom, a.width)
        return
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for n in names(a.names):
        dve.write_png(Path(a.out) / f"{n.replace('/', '_')}.png", *load(n))


if __name__ == "__main__":
    sys.exit(main())
