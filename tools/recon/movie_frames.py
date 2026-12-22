"""Where the lettering of a movie changes: frame ranges and one strip per range, to read the captions from.

    python -X utf8 tools/recon/movie_frames.py unpack MOVIE            every frame -> work/movies/f/MOVIE/NNNN.png (from 1)
    python -X utf8 tools/recon/movie_frames.py ranges MOVIE X,Y,W,H [--ink N] [--change N]
        runs of frames whose bright ink in that box stays the same; prints first, last, ink; sheet in work/movies/

Frame numbers count from 1, 15 a second. Needs ffmpeg on PATH; the .str2352 copies are made here.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

WORK = ROOT / "work/movies"
WHITE = 200  # every colour channel at least this: caption ink


def unpack(movie):
    raw = WORK / f"{movie}.str2352"
    out = WORK / "f" / movie
    out.mkdir(parents=True, exist_ok=True)
    if not raw.exists():
        subprocess.run([sys.executable, "-X", "utf8", Path(SKILL) / "scripts/str2352.py",
                        ROOT / f"work/disc/tree/MOVIE/{movie}.STR", raw], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", raw, "-an", "-fps_mode", "passthrough",
                    out / "%04d.png"], check=True)
    print(f"{len(list(out.glob('*.png')))} frames in {out}")


def ranges(movie, box, least, change):
    x, y, w, h = box
    frames = sorted((WORK / "f" / movie).glob("*.png"))
    masks = [(np.asarray(Image.open(p).convert("RGB").crop((x, y, x + w, y + h))) >= WHITE).all(axis=2) for p in frames]
    runs = []
    for n, m in enumerate(masks, 1):
        shown = m.sum() >= least
        same = runs and shown and runs[-1][1] == n - 1 and (m ^ masks[n - 2]).sum() <= change
        if same:
            runs[-1][1] = n
        elif shown:
            runs.append([n, n])
    runs = [r for r in runs if r[1] - r[0] >= 3]
    for a, b in runs:
        print(f"{a}\t{b}\t{masks[(a + b) // 2].sum()}")
    columns = 2
    sheet = Image.new("RGB", (columns * (w * 2 + 90), (h * 2 + 6) * ((len(runs) + 1) // columns)), "black")
    pen = ImageDraw.Draw(sheet)
    for i, (a, b) in enumerate(runs):
        at = (i % columns * (w * 2 + 90), i // columns * (h * 2 + 6))
        cut = Image.open(frames[(a + b) // 2 - 1]).convert("RGB").crop((x, y, x + w, y + h)).resize((w * 2, h * 2))
        sheet.paste(cut, (at[0] + 86, at[1]))
        pen.text((at[0] + 2, at[1] + 4), f"{a}-{b}", fill="white")
    sheet.save(WORK / f"{movie}-ranges.png")


def option(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("unpack", "ranges"):
        sys.exit(__doc__)
    if sys.argv[1] == "unpack":
        unpack(sys.argv[2])
    else:
        ranges(sys.argv[2], [int(v) for v in sys.argv[3].split(",")], option("--ink", 150), option("--change", 200))
