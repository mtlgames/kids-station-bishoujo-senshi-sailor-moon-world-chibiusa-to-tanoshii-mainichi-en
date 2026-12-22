"""Contact sheets of the QA tour for the reviewers (docs/visual-qa-brief.md), into work/qa/sheets.

    python -X utf8 tools/sheets.py [lines] [pictures] [scenes] [movies]        default: all four

lines     every line the tour saw typed (tools/tour.py), once: the text box at 2x
pictures  frames that together show every redrawn picture the tour found, at 2x; beside each the same frame with the
          original pictures laid over it, at 1x
scenes    the proof shot of every scene (tools/debug/check.py), beside it the original disc's (work/states_jp, made by
          `tools/sheets.py originals`), and the menus of the stress saves (sh tools/routes/stress_menus.sh)
movies    every caption at full strength (sh tools/routes/movie_shots.sh)
"""
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import captions
import images
import movies as movie_table
import onscreen
import tour
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
OUT, STATES, STATES_JP = ROOT / "work/qa/sheets", ROOT / "work/states", ROOT / "work/states_jp"
MOVIES, CAPTIONS = ROOT / "work/qa/movies", ROOT / "work/qa/captions.tsv"
BOX = (40, 165, 320, 228)
SCENE_OF = {"OP_01": "opening_movie_2", "DC_00": "dance_movie", "MK_00": "transform_0"}


def tile(im, label, zoom):
    im = im.convert("RGB").resize((im.width * zoom, im.height * zoom), 0)
    out = Image.new("RGB", (im.width, im.height + 14), "black")
    out.paste(im, (0, 14))
    ImageDraw.Draw(out).text((3, 1), label, fill="yellow")
    return out


def beside(im, label, other, note):
    """The frame at 2x, and right of it the original at 1x."""
    left, right = tile(im, label, 2), tile(other, note, 1) if other else None
    out = Image.new("RGB", (left.width + 326, left.height), "black")
    out.paste(left, (0, 0))
    if right:
        out.paste(right, (left.width + 6, 0))
    return out


def write(name, tiles, cols, rows):
    """name_01.png, name_02.png, ..; older sheets of that name go."""
    for old in OUT.glob(name + "_[0-9][0-9].png"):
        old.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    pages = [tiles[i:i + cols * rows] for i in range(0, len(tiles), cols * rows)]
    for n, page in enumerate(pages, 1):
        w, h = max(t.width for t in page) + 6, max(t.height for t in page) + 4
        sheet = Image.new("RGB", (w * cols, h * -(-len(page) // cols)), (60, 60, 60))
        for i, t in enumerate(page):
            sheet.paste(t, (i % cols * w, i // cols * h))
        sheet.save(OUT / f"{name}_{n:02d}.png")
    return len(pages)


def shot(folder, frame):
    return Image.open(folder / f"l_{frame:06d}.png")


def flashed(folder, frame):
    """The box is white: the line was typed during a flash."""
    return np.asarray(shot(folder, frame).crop(BOX).convert("L")).mean() > 200


def typed(name):
    """The line's shot from the viewer (tools/linecheck.py --shoot): the same box without the scene around it."""
    lines = ROOT / "work/qa/lines"
    at = next(int(r.split("\t")[1], 16) for r in (lines / "strings.tsv").read_text(encoding="ascii").splitlines()
              if r.startswith(name + "\t"))
    return Image.open(next(lines.glob(f"run_*/t_{at >> 16:03d}_{at & 0xFFFF:04x}.png")))


def clean(kind):
    """Sheets of a kind whose scripts change from tour to tour: none may stay behind."""
    for old in OUT.glob(f"{kind}_*.png"):
        old.unlink()


def lines():
    by_script, texts = {}, set()
    clean("lines")
    for name, places in sorted(tour.shown().items()):
        folder, frame = next((p for p in places[:6] if not flashed(*p)), places[0])
        if (folder, frame) not in texts:  # lines with the same words share a shot
            texts.add((folder, frame))
            by_script.setdefault(name[:3], []).append((name, folder, frame))
    count = 0
    for script, rows in by_script.items():
        # a line the game always types during a flash is shown as the viewer drew it
        count += write(f"lines_{script}", [tile((typed(i) if flashed(f, n) else shot(f, n)).crop(BOX), i, 2)
                                           for i, f, n in rows], 2, 14)
    print(f"lines: {len(texts)} shots on {count} sheets")


def original_frame(im, found):
    """The frame with the original pictures in the places of the English ones."""
    out = im.convert("RGBA")
    for name, x, y in found:
        name, _, piece = name.partition("#")
        art = images.original(name).convert("RGBA")
        if piece:
            left, top, w, h = onscreen.PIECES[name][int(piece)]
            art = art.crop((left, top, left + w, top + h))
        out.alpha_composite(art, (x, y))
    return out


def pictures():
    on = {}  # shot -> [(name, x, y, fit)]
    for name, path, x, y, fit in tour.found():
        on.setdefault(path, []).append((name, x, y, fit))
    left = {n for rows in on.values() for n, *_ in rows}
    chosen = []
    best = {n: max(f for rows in on.values() for m, _, _, f in rows if m == n) for n in left}
    while left:  # the frame that shows most of what is left, each as whole as it was ever seen
        good = {p: {n for n, _, _, f in rows if n in left and f >= best[n] - 0.02} for p, rows in on.items()}
        path = max(sorted(good), key=lambda p: len(good[p]))
        chosen.append((path, sorted(good[path])))
        left -= good[path]
    by_scene = {}
    for path, names in sorted(chosen):
        scene = path.split("/")[1 if path.startswith("states/") else 2]
        by_scene.setdefault((re.search(r"2\d\d", scene) or re.match(r"[a-z]+", scene))[0], []).append((path, names))
    count, listing = 0, {}
    clean("pictures")
    for scene, rows in by_scene.items():
        tiles = []
        for path, names in rows:
            im = Image.open(ROOT / "work" / path)
            label = path.removeprefix("qa/play/") + "  " + " ".join(n.split("/")[1] for n in names)
            tiles.append(beside(im, label[:105], original_frame(im, [r[:3] for r in on[path]]), "original pictures"))
            listing.update(dict.fromkeys(names, path))
        count += write(f"pictures_{scene}", tiles, 1, 4)
    print(f"pictures: {len(listing)} on {len(chosen)} frames, {count} sheets")


def stress():
    """[(save and menu, its shot)] of tools/routes/stress_menus.sh."""
    return [(f"{p.stem}_{menu}", ROOT / f"work/qa/stress/{p.stem}_{menu}/final.png")
            for p in sorted((ROOT / "work/saves").glob("stress_*.mcd")) for menu in ("album", "stories")]


def scenes():
    names = [r.split("\t")[0] for r in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
             if not r.startswith("#")]
    tiles, missing = [], []
    for name in names:
        here = sorted(STATES.glob(f"*{name}.png"), key=lambda p: len(p.name))
        twin = sorted(STATES_JP.glob(f"*{name}.png"), key=lambda p: len(p.name))
        if not here:
            missing.append(name)
            continue
        tiles.append(beside(Image.open(here[0]), name, Image.open(twin[0]) if twin else None, "original"))
    menus = []
    for name, path in stress():
        if path.is_file():
            menus.append(tile(Image.open(path), name, 2))
        else:
            missing.append(name)
    print(f"stress saves: {len(menus)} menus on {write('stress', menus, 2, 3)} sheets")
    print(f"scenes: {len(tiles)} on {write('scenes', tiles, 1, 4)} sheets; no shot: {' '.join(missing) or 'none'}")
    return bool(missing)


def solid(row):
    """(ys, xs, colours) of the caption's solid pixels on the screen."""
    x, y, im = captions.placed(row)
    index, words = captions.reduced(im)
    ys, xs = np.nonzero(np.array([w >> 24 for w in words])[index] == 8)
    colours = np.array([[w >> s & 255 for s in (0, 8, 16)] for w in words])[index]
    return ys + y, xs + x, colours[ys, xs]


def caption_fit(want, im):
    """Share of those pixels that are on the frame."""
    ys, xs, colours = want
    return float((np.abs(im[ys, xs].astype(int) - colours) <= 16).all(1).mean())


def movies():
    rows = [r for r in movie_table.rows() if r["kind"] != "kept"]
    tiles, out, bad, frames = [], [], False, {}
    for row in rows:
        scene = SCENE_OF.get(row["movie"]) or f"transform_{int(row['movie'][3:])}"
        if scene not in frames:
            opened = [(p, Image.open(p)) for p in sorted((MOVIES / scene).glob("f*.png"))]
            frames = {scene: [(p, np.asarray(im.convert("RGB"))) for p, im in opened if im.size == (320, 240)]}
        want = solid(row)
        best = max(((caption_fit(want, im), p) for p, im in frames[scene]), default=(0, None))
        words = row["en"].replace("\\n", " / ")
        print(f"  {row['movie']} {row['first']}: {best[0]:.2f} {best[1].name if best[1] else '-'} {words[:60]}")
        bad |= best[0] < 0.9
        if best[1]:
            tiles.append(tile(Image.open(best[1]), f"{row['movie']} frame {row['first']}-{row['last']}", 2))
            out.append(f"{row['movie']}\t{row['first']}\t{best[0]:.3f}\t{best[1].relative_to(ROOT).as_posix()}\n")
    CAPTIONS.write_text("".join(out), encoding="utf-8")
    print(f"movies: {len(tiles)}/{len(rows)} captions on {write('movies', tiles, 2, 3)} sheets")
    return bad


def originals(jobs="3"):
    """The scenes on the original disc, for the comparison."""
    rom = str(next((ROOT / "rom").glob("*.cue")))
    route = [r for r in (ROOT / "tools/routes/load.txt").read_text(encoding="utf-8").splitlines() if r and r[0] != "#"]
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/scene_states.py"), "regen",
                           str(ROOT / "tools/debug/scenes.tsv"), "--rom", rom, "--warp", str(ROOT / "tools/debug/warp.lua"),
                           "--out", str(STATES_JP), "--jobs", jobs, "--resume", "--sav-cases",
                           str(ROOT / "work/saves/stress_*.mcd"), "--sav-route", ";".join(route),
                           "--sav-flag", "8003E68A=01"]).returncode


def main():
    todo = sys.argv[1:] or ["lines", "pictures", "scenes", "movies"]
    kinds = {f.__name__: f for f in (lines, pictures, scenes, movies, originals)}
    if set(todo) - kinds.keys():
        sys.exit(__doc__)
    return int(any([kinds[k]() for k in todo]))


if __name__ == "__main__":
    sys.exit(main())
