"""Pictures whose colours change, redrawn or not: gfx/tints/tints.tsv (picture, the hues to turn "low-high" or "-" for
all, degrees to turn by, reason).

    python -X utf8 tools/tints.py OUT.png       originals beside the tinted ones (without the English lettering)

The game calls the "go" light blue and draws it sky blue; the English text calls it green, so the lamp has to be green
(D16). Only the palette's hues turn; pixels, brightness and the transparent colour stay.
"""
import colorsys
import sys
from pathlib import Path

import dve
import images

TABLE = Path(__file__).resolve().parents[1] / "gfx/tints/tints.tsv"


def rows():
    lines = TABLE.read_text(encoding="utf-8").splitlines()[1:]
    return [line.split("\t") for line in lines if line]


def turned(word, hues, degrees):
    """A 15-bit colour with its hue turned if it is one of `hues`; bit 15 and the transparent 0 stay."""
    if word & 0x7FFF == 0:
        return word
    h, s, v = colorsys.rgb_to_hsv(*((word >> k & 31) / 31 for k in (0, 5, 10)))
    low, high = (0, 360) if hues == "-" else map(int, hues.split("-"))
    if not low <= h * 360 <= high:
        return word
    r, g, b = (round(c * 31) for c in colorsys.hsv_to_rgb((h + degrees / 360) % 1, s, v))
    return word & 0x8000 | r | g << 5 | b << 10


def pictures(english=None):
    """name -> DVE bytes. A picture in `english` (gfx.english()) is tinted as redrawn there."""
    out = {}
    for name, hues, degrees, _ in rows():
        redrawn = (english or {}).get(name)
        head, palette, pixels = dve.decode(redrawn)[:3] if redrawn else images.load(name)
        out[name] = dve.encode(head, [turned(w, hues, int(degrees)) for w in palette], pixels)
    return out


def main():
    pairs = [(name, im) for name, data in pictures().items()
             for im in (images.original(name), images.picture(*dve.decode(data)[:3]))]
    images.sheet(pairs, sys.argv[1], 4, 1000)


if __name__ == "__main__":
    main()
