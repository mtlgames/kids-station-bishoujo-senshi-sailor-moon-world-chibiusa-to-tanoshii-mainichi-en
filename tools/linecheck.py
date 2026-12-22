"""Every dialogue line as the game draws it, pixel by pixel, against the font: no wrong, missing, cut or shifted letter.

    python -X utf8 tools/linecheck.py [--shoot] [--jobs 12]

--shoot types every line of the built disc in the game's own box first (tools/debug/viewer.py, a shot of each, about
5 minutes, into work/qa/lines). Then the text rows of each shot must equal the letters of script/ set with the font and
widths of tools/engine.py at the places of docs/re/text.md: each ink level one colour everywhere, no ink elsewhere.
Exit 1 on any line that differs or has no shot newer than the disc.
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from PIL import Image

import boxcheck
import disc
import dve
import engine
import gametext

ROOT = Path(__file__).resolve().parents[1]
CUE, OUT = ROOT / "build/sailor_moon_world_en.cue", ROOT / "work/qa/lines"
LEFT, TOPS, HIGH = 70, (185, 205), engine.CELL_H
ICONS = {"[circle]": 0x0F, "[cross]": 0x10, "[square]": 0x11, "[triangle]": 0x12}


def shoot(jobs):
    evp = OUT / "EVE_M.EVP"
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("run_*/t_*.png"):
        old.unlink()
    evp.write_bytes(disc.read(CUE.with_suffix(".bin"), "DATA/EVE_M.EVP"))
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/viewer.py"), "--all", "--rom", str(CUE),
                           "--evp", str(evp), "--out", str(OUT), "--jobs", str(jobs)], cwd=ROOT).returncode


def expected(cell):
    """(ink levels of the two rows, True where the letters are the ASCII ones this font draws)."""
    ink = np.zeros((2, HIGH, engine.LINE_PX + 12), np.uint8)
    known = np.ones_like(ink, bool)
    for n, line in enumerate(boxcheck.drawn(cell).split("\\n")):
        x = 0
        for char in line:
            if char in engine.glyphs():
                rows, step = engine.glyphs()[char]
                ink[n, :, x:x + engine.CELL_W] |= np.array(rows, np.uint8)
            else:
                step = engine.WIDE
                known[n, :, x:x + step] = False
            x += step
    return ink, known


def area(path):
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.int32)
    im = im[..., 0] << 16 | im[..., 1] << 8 | im[..., 2]
    return np.stack([im[t:t + HIGH, LEFT:LEFT + engine.LINE_PX + 12] for t in TOPS])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shoot", action="store_true")
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    bad = shoot(a.jobs) if a.shoot else 0
    cells = {r["id"]: r["en"] for p in sorted(gametext.SCRIPT.glob("[0-9]*.tsv")) for r in gametext.read(p)}
    # the shots carry the offsets of the built disc; strings.tsv pairs them with the ids
    shots, missing, built = {}, [], CUE.with_suffix(".bin").stat().st_mtime
    where = {p.name: p for p in OUT.glob("run_*/t_*.png")}
    for row in (OUT / "strings.tsv").read_text(encoding="ascii").splitlines():
        name, at = row.split("\t")
        path = where.get(f"t_{int(at, 16) >> 16:03d}_{int(at, 16) & 0xFFFF:04x}.png")
        if name not in cells:
            continue
        if path is None or path.stat().st_mtime < built:
            missing.append(name)
        else:
            shots[name] = path
    missing += sorted(cells.keys() - shots.keys() - set(missing))
    with ThreadPoolExecutor(8) as ex:
        screens = dict(zip(shots, ex.map(area, shots.values())))
    want = {n: expected(cells[n]) for n in shots}
    # what each ink level looks like: its commonest colour over all lines; level 0 has one per place (the box itself)
    stack = np.stack([screens[n] for n in shots])
    inks, knowns = np.stack([want[n][0] for n in shots]), np.stack([want[n][1] for n in shots])
    empty = np.where((inks == 0) & knowns, stack, -1)
    paper = np.zeros(stack.shape[1:], np.int32)
    for place in np.ndindex(paper.shape):
        values, count = np.unique(empty[(slice(None), *place)], return_counts=True)
        count[values == -1] = 0
        paper[place] = values[count.argmax()]
    colour = {}
    for level in np.unique(inks[inks > 0]):
        values, count = np.unique(stack[(inks == level) & knowns], return_counts=True)
        colour[int(level)] = int(values[count.argmax()])
    print("ink colours:", {k: f"{v:06x}" for k, v in colour.items()})
    image = np.broadcast_to(paper, stack.shape).copy()
    for level, value in colour.items():
        image[inks == level] = value
    wrong = ((image != stack) & knowns).sum((1, 2, 3))
    for name, count in zip(shots, wrong):
        if count:
            print(f"DIFF {name}: {count} pixels: {cells[name]}  ({shots[name].relative_to(ROOT)})")
    print(f"{len(shots) - int((wrong > 0).sum())}/{len(cells)} lines drawn exactly as the font has them; "
          f"{len(missing)} without a shot {' '.join(missing[:10])}")
    return int(bool(bad or missing or wrong.any()))


if __name__ == "__main__":
    sys.exit(main())
