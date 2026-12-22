"""Redraws the lettered pictures in English: gfx/*.tsv -> palette pictures -> DVE bytes for the build.

    python -X utf8 tools/gfx.py make [GROUP|NAME ..]       draw to work/gfx/en/<name>.png (all without a name)
    python -X utf8 tools/gfx.py sheet OUT.png GROUP|NAME.. [--zoom 2]   Japanese beside English, labelled
    python -X utf8 tools/gfx.py check                      every survey row drawn or in gfx/keep.tsv, every text fits

gfx/<group>.tsv, one row a step, steps of a picture in file order, columns:
  id     name as in docs/re/graphics.tsv; its identical copies follow by themselves
  clear  what to do with the old lettering first, steps joined with ";" ("-" = nothing):
           fill:x,y,w,h      paint the rectangle with colours running in from its four edges, with the paper's grain
           rows:x,y,w,h      the same from the left and right edge only (a rectangle that spans a gradient's height)
           cols:x,y,w,h      the same from the top and bottom edge only
           paper:x,y,w,h     like rows, for coarse drawing paper: colours are means of the clean 24 columns on either side
                             and the grain is cut from them, so no streaks
           flat:x,y,w,h      one colour: the commonest one on the rectangle's border
           empty:x,y,w,h     transparent
           mask:x,y,w,h:RRGGBB,RRGGBB:N   only pixels within 60 of these colours, grown by N pixels, filled from the
                             rest of the rectangle; "title" and "plate" stand for the colours of those letterings
           tilt:x,y,w,h,T:RRGGBB,RRGGBB:N the same in a rectangle turned by T degrees (as in "turn"); x,y is its middle
           paste:NAME:sx,sy,w,h:x,y       a piece of another original (a button icon, an empty plate)
  box    x,y,w,h the text may take, outline included; "-" = no text
  size   letter height class: the font size in pixels, never changed; a long text is condensed, down to 62%
  style  a row of gfx/styles.tsv
  turn   degrees counter-clockwise, 0 for upright
  text   "\\n" breaks a line; "-" = none

gfx/styles.tsv, and gfx/styles/<group>.tsv for a group's own: style, font, weight, fill (one colour or top>bottom), outline colour, outline width, second outline colour,
its width ("-" = none), shear (0 = upright), align (l c r), leading (line height in pixels, 0 = the font's).
Colours are matched to the picture's own palette; pixels that don't change keep their index.
"""
import argparse
import csv
import hashlib
import math
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import dve
import images

ROOT = Path(__file__).resolve().parents[1]
GFX, OUT, CACHE = ROOT / "gfx", ROOT / "work/gfx/en", ROOT / "work/gfx/cache"
FIELDS = ["id", "clear", "box", "size", "style", "turn", "text"]
FONTS = {"round": "Fredoka-VF.ttf", "brush": "CaveatBrush-Regular.ttf"}
SCALE = 6  # drawn this much larger, then averaged down
INKS = {"title": "622931,835A52,5A4A4A,9C7B62,C5A473,E6DE94,EEE6BD,E6B48B,A47362,B4836A,CD9C7B,C58B73,946252,625273,62394A,"
                 "D5C583,736A83,5A6A6A",
        "plate": "7B3939,8B4141,AC8383,BD9C94,D5C5BD,E6E6E6"}  # the Japanese letterings, outline to fill
CONDENSE = 62  # percent: narrower letters than this are not readable at these sizes


class Bad(ValueError):
    pass


def table(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


@lru_cache(None)
def styles():
    out = {}
    for path in [GFX / "styles.tsv", *sorted((GFX / "styles").glob("*.tsv"))]:
        for r in table(path):
            if r["style"] in out:
                raise Bad(f"{path.name}: style {r['style']} is defined twice")
            out[r["style"]] = r
    return out


def specs(groups=()):
    """name -> its steps, over every gfx/*.tsv (or those groups only); a picture may be in one file only."""
    out, home = {}, {}
    for path in sorted(GFX.glob("*.tsv")):
        if path.name in ("styles.tsv", "keep.tsv") or groups and path.stem not in groups:
            continue
        for number, row in enumerate(table(path), 2):
            if list(row) != FIELDS or None in row.values():
                raise Bad(f"{path.name}:{number}: columns {list(row)}, expected {FIELDS}")
            if home.setdefault(row["id"], path.name) != path.name:
                raise Bad(f"{path.name}:{number}: {row['id']} is already in {home[row['id']]}")
            out.setdefault(row["id"], []).append(row)
    return out


def kept():
    return {r["id"]: r["reason"] for r in table(GFX / "keep.tsv")}


def binding(text):
    """Japanese -> English of the drawn cards and buttons, from those two sections of glossary.md."""
    parts = [s for s in text.split("\n## ") if s.startswith(("Stories (", "Buttons drawn as pictures"))]
    if len(parts) != 2:
        raise Bad("glossary.md: the sections 'Stories (' and 'Buttons drawn as pictures' are not both there")
    body = re.sub(r"\([^)]*\)", "", " ".join(line for s in parts for line in s.split("\n")[1:]))
    pairs = re.findall(r"([ぁ-ヿ０-９～一-鿿]+)\s+([A-Za-z][^;,.]*)", body)
    return {jp: " ".join(en.split()) for jp, en in pairs}


def misnamed(rows, every, names):
    """Problems: a picture whose whole Japanese is a glossary name and whose English is another one. Line breaks, and
    words split over steps or letters set below each other, don't count; capitals do."""
    bad = []
    for r in rows:
        want = names.get(re.sub(r"\s", "", r["jp"]))
        if want and r["id"] in every:
            text = "".join(s["text"] for s in every[r["id"]] if s["text"] != "-")
            if text.replace("\\n", "").replace(" ", "") not in (want.replace(" ", ""), want.replace(" ", "").upper()):
                bad.append(f"{r['id']}: drawn as {text!r}, glossary.md has {want!r} for {r['jp']}")
    return bad


def colour(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


def numbers(text, count):
    got = [int(n) for n in text.split(",")]
    if len(got) != count:
        raise Bad(f"{text!r}: expected {count} numbers")
    return got


# ---- clearing: every function takes and returns a float RGBA array ----

def spread(area, hole, ways):
    """Fill hole from the pixels around it: each one the mean of the nearest ones along `ways`, nearer ones count more."""
    out = area.copy()
    ys, xs = np.nonzero(hole)
    for y, x in zip(ys, xs):
        total, weight = np.zeros(4), 0.0
        for dy, dx in ways:
            j, i, far = y + dy, x + dx, 1
            while 0 <= j < hole.shape[0] and 0 <= i < hole.shape[1] and hole[j, i]:
                j, i, far = j + dy, i + dx, far + 1
            if 0 <= j < hole.shape[0] and 0 <= i < hole.shape[1] and area[j, i, 3] > 0:
                total, weight = total + area[j, i] / far, weight + 1 / far
        if weight:
            out[y, x] = total / weight
    return out


def paper(im, x, y, w, h, side=24, block=8):
    """Colours for x,y,w,h from the clean columns left and right of it: their row means, smoothed, run into each other;
    over them blocks of the columns' own grain."""
    if x < side or x + w + side > im.shape[1]:
        raise Bad(f"paper:{x},{y},{w},{h}: needs {side} clean columns on both sides")
    means, grain = [], []
    for part in (im[y:y + h, x - side:x, :3].astype(float), im[y:y + h, x + w:x + w + side, :3].astype(float)):
        row = np.pad(part.mean(axis=1), ((4, 4), (0, 0)), mode="edge")
        row = np.stack([row[k:k + 9].mean(axis=0) for k in range(h)])
        means.append(row)
        grain.append(part - row[:, None])
    t = ((np.arange(w) + 0.5) / w)[None, :, None]
    out = means[0][:, None] * (1 - t) + means[1][:, None] * t
    draw = np.random.default_rng(x * 7919 + y)
    for top in range(0, h, block):
        for left in range(0, w, block):
            high, wide = min(block, h - top), min(block, w - left)
            j, i = draw.integers(0, h - high + 1), draw.integers(0, side - wide + 1)
            out[top:top + high, left:left + wide] += grain[draw.integers(2)][j:j + high, i:i + wide]
    return np.clip(out, 0, 255)


SIDES = {"fill":((0, 1), (0, -1), (1, 0), (-1, 0)), "rows": ((0, 1), (0, -1)), "cols": ((1, 0), (-1, 0))}
SIDES["mask"] = SIDES["fill"] + ((1, 1), (1, -1), (-1, 1), (-1, -1))


def inked(part, colours, by):
    """Where the part has one of the colours (or nearly), grown by `by` pixels."""
    near = np.zeros(part.shape[:2], bool)
    for c in INKS.get(colours, colours).split(","):
        near |= (np.abs(part[:, :, :3] - colour(c)).sum(axis=2) <= 60) & (part[:, :, 3] > 0)
    return np.array(Image.fromarray(near).convert("L").filter(ImageFilter.MaxFilter(2 * by + 1))) > 0


def clear(im, step):
    how, *args = step.split(":")
    if how == "paste":
        (sx, sy, w, h), (x, y) = numbers(args[1], 4), numbers(args[2], 2)
        im[y:y + h, x:x + w] = np.array(images.original(args[0]))[sy:sy + h, sx:sx + w]
        return im
    if how == "tilt":
        x, y, w, h, turn = numbers(args[0], 5)
        across, down = np.meshgrid(np.arange(im.shape[1]) - x, np.arange(im.shape[0]) - y)
        c, s = math.cos(math.radians(-turn)), math.sin(math.radians(-turn))
        inside = (np.abs(across * c + down * s) <= w / 2) & (np.abs(down * c - across * s) <= h / 2)
        if inside[0].any() or inside[-1].any() or inside[:, 0].any() or inside[:, -1].any():
            raise Bad(f"{step}: outside the picture")
        hole = inked(im, args[1], int(args[2])) & inside
        area = im.copy()
        area[~inside] = 0  # only the paper inside the rectangle runs in
        im[hole] = spread(area, hole, SIDES["mask"])[hole]
        return im
    x, y, w, h = numbers(args[0], 4)
    if x < 0 or y < 0 or x + w > im.shape[1] or y + h > im.shape[0]:
        raise Bad(f"{step}: outside the picture")
    if how == "empty":
        im[y:y + h, x:x + w] = 0
        return im
    if how == "flat":
        top, left = max(y - 1, 0), max(x - 1, 0)
        ring = im[top:y + h + 1, left:x + w + 1].copy()
        inside = np.zeros(ring.shape[:2], bool)
        inside[y - top:y - top + h, x - left:x - left + w] = True
        edge = ring[~inside]
        found, count = np.unique(edge[edge[:, 3] > 0], axis=0, return_counts=True)
        im[y:y + h, x:x + w] = found[count.argmax()]
        return im
    if how == "paper":
        im[y:y + h, x:x + w, :3] = paper(im, x, y, w, h)
        return im
    if how not in SIDES:
        raise Bad(f"unknown clear step {step!r}")
    hole = np.zeros(im.shape[:2], bool)
    if how == "mask":
        part = im[y:y + h, x:x + w]
        hole[y:y + h, x:x + w] = inked(part, args[1], int(args[2]))
        # only the paper inside the rectangle runs in: its frame is just outside
        im[y:y + h, x:x + w] = spread(part, hole[y:y + h, x:x + w], SIDES["mask"])
        return im
    else:
        hole[y:y + h, x:x + w] = True
    out = spread(im, hole, SIDES[how])
    px = im[max(y - 1, 0):y + h + 1, max(x - 2, 0):x + w + 2, :3]  # the plates have a grain; a smooth patch shows
    across = np.concatenate([px[0, 1:] - px[0, :-1], px[-1, 1:] - px[-1, :-1]]).mean(axis=1)
    noise = np.random.default_rng(x * 7919 + y).normal(0, float(np.median(np.abs(across))), hole.shape)
    out[hole, :3] = np.clip(out[hole, :3] + noise[hole, None], 0, 255)
    return out


# ---- lettering ----

@lru_cache(None)
def font(name, size, weight, width):
    f = ImageFont.truetype(str(ROOT / "fonts" / FONTS[name]), size)
    if name == "round":
        f.set_variation_by_axes([weight, width])
    return f


def letters(text, size, style):
    """Coverage masks (fill, outline, second outline) of the text at natural width, SCALE times too large."""
    line1, line2 = (float(style[k]) if style[k] != "-" else 0.0 for k in ("width", "width2"))
    out = []
    for percent in (100, 75):  # the font's own condensed letters first, then squeezing
        f = font(style["font"], size * SCALE, int(style["weight"]), percent)
        up, down = f.getmetrics()
        lead = float(style["leading"]) * SCALE or up + down
        rows = text.split("\\n")
        edge = math.ceil((line1 + line2) * SCALE) + SCALE
        wide = max(f.getlength(r) for r in rows)
        mask = Image.new("L", (int(wide) + 2 * edge, int(lead * (len(rows) - 1)) + up + down + 2 * edge))
        draw = ImageDraw.Draw(mask)
        for n, r in enumerate(rows):
            at = {"l": 0, "c": (wide - f.getlength(r)) / 2, "r": wide - f.getlength(r)}[style["align"]]
            draw.text((edge + at, edge + n * lead), r, fill=255, font=f)
        out.append(mask)
        if style["font"] != "round":
            break
    return out, line1, line2


def grown(mask, by):
    """The mask made wider by `by` pixels all round, with round corners."""
    if by <= 0:
        return mask
    r = max(1, round(by))
    pad = np.pad(np.array(mask), r)
    out = pad.copy()
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        row = np.roll(pad, dy, axis=0)
        wide = Image.fromarray(row).filter(ImageFilter.BoxBlur((dx, 0))) if dx else Image.fromarray(row)
        out = np.maximum(out, np.where(np.array(wide) > 0, 255, 0).astype("uint8"))
    return Image.fromarray(out[r:-r, r:-r])


def lettering(row):
    """(RGBA picture of the text, how far it was condensed in percent), cut to its ink."""
    style = styles().get(row["style"])
    if not style:
        raise Bad(f"{row['id']}: no style {row['style']!r}")
    w, h = numbers(row["box"], 4)[2:]
    turn = float(row["turn"])
    room = (h, w) if turn % 180 == 90 else (w, h)
    masks, line1, line2 = letters(row["text"], int(row["size"]), style)
    shear = float(style["shear"])
    for mask in masks:
        ink = mask.getbbox()
        ink_w = (ink[2] - ink[0]) / SCALE + 2 * (line1 + line2) + shear * (ink[3] - ink[1]) / SCALE
        ink_h = (ink[3] - ink[1]) / SCALE + 2 * (line1 + line2)
        if ink_w <= room[0]:
            break
    natural = ((ink[2] - ink[0]) / SCALE)
    squeeze = 1.0
    if ink_w > room[0]:
        squeeze = (room[0] - 2 * (line1 + line2) - shear * (ink[3] - ink[1]) / SCALE) / natural
    percent = round(squeeze * (75 if mask is masks[-1] and len(masks) > 1 else 100))
    if ink_h > room[1] + 0.5:
        raise Bad(f"{row['id']}: {row['text']!r} is {ink_h:.0f} px high, the box {room[1]}")
    if percent < CONDENSE:
        raise Bad(f"{row['id']}: {row['text']!r} would be condensed to {percent}%, the limit is {CONDENSE}%")
    mask = mask.crop(ink)
    if squeeze < 1:
        mask = mask.resize((max(1, int(mask.width * squeeze)), mask.height), Image.Resampling.LANCZOS)
    edge = math.ceil((line1 + line2 + 1) * SCALE)
    page = Image.new("L", (mask.width + 2 * edge, mask.height + 2 * edge))
    page.paste(mask, (edge, edge))
    if shear:
        lean = int(shear * page.height)
        page = page.transform((page.width + lean, page.height), Image.Transform.AFFINE, (1, shear, -lean, 0, 1, 0),
                              Image.Resampling.BILINEAR)
    layers = []
    if line2:
        layers.append((grown(page, (line1 + line2) * SCALE), style["outline2"]))
    if line1:
        layers.append((grown(page, line1 * SCALE), style["outline"]))
    layers.append((page, style["fill"]))
    size = (page.width, page.height)
    out = Image.new("RGBA", size)
    for cover, name in layers:
        ends = [colour(c) for c in name.split(">")]
        paint = Image.new("RGBA", size, (*ends[0], 255))
        if len(ends) > 1:
            t = np.clip((np.arange(size[1]) - edge) / max(1, mask.height - 1), 0, 1)[:, None]
            ramp = np.array(ends[0]) * (1 - t) + np.array(ends[1]) * t
            px = np.repeat(np.concatenate([ramp, np.full((size[1], 1), 255)], axis=1)[:, None], size[0], axis=1)
            paint = Image.fromarray(px.astype("uint8"), "RGBA")
        paint.putalpha(cover)
        out = Image.alpha_composite(out, paint)
    if turn:
        out = out.rotate(turn, expand=True, resample=Image.Resampling.BICUBIC)
    return out, percent


def put(im, row):
    """Draw a row's text into the middle (or the left, the right) of its box."""
    x, y, w, h = numbers(row["box"], 4)
    big = lettering(row)[0]
    ink = big.getchannel("A").getbbox()
    big = big.crop(ink)
    wide, high = big.width / SCALE, big.height / SCALE
    at_x = {"l": x, "c": x + (w - wide) / 2, "r": x + w - wide}[styles()[row["style"]]["align"]] if not float(row["turn"]) \
        else x + (w - wide) / 2
    at_y = y + (h - high) / 2
    if not float(row["turn"]) and "\\n" not in row["text"]:  # labels of a class share a baseline: centre the capitals
        style = styles()[row["style"]]
        f = font(style["font"], int(row["size"]) * SCALE, int(style["weight"]), 100)
        drop = f.getbbox(row["text"], anchor="ls")[3] - f.getbbox("H", anchor="ls")[3]
        rise = f.getbbox("H", anchor="ls")[1] - f.getbbox(row["text"], anchor="ls")[1]
        at_y = min(max(at_y + (drop - rise) / 2 / SCALE, y), y + h - high)
    page = Image.new("RGBA", (im.shape[1] * SCALE, im.shape[0] * SCALE))
    page.paste(big, (round(at_x * SCALE), round(at_y * SCALE)))
    # average the colours weighted by their cover, or the edges go dark
    px = np.array(page).astype(float)
    px[:, :, :3] *= px[:, :, 3:] / 255
    small = px.reshape(im.shape[0], SCALE, im.shape[1], SCALE, 4).mean(axis=(1, 3))
    cover = small[:, :, 3:] / 255
    back = im[:, :, 3:] / 255
    out = im.copy()
    total = cover + back * (1 - cover)
    mixed = (small[:, :, :3] + im[:, :, :3] * back * (1 - cover)) / np.maximum(total, 1e-6)
    out[:, :, :3] = np.where(cover > 0, mixed, im[:, :, :3])
    out[:, :, 3:] = total * 255
    return out


# ---- a whole picture ----

def draw(name, steps):
    """(header, palette, rows of indexes) of the English picture."""
    head, palette, old = images.load(name)
    before = np.array(images.picture(head, palette, old)).astype(float)
    im = before.copy()
    for row in steps:
        try:
            for step in row["clear"].split(";"):
                if step.strip() != "-":
                    im = clear(im, step.strip())
            if row["text"] != "-":
                im = put(im, row)
        except (Bad, ValueError, IndexError) as e:
            raise Bad(f"{name}: {e}") from e
    used = [i for i, word in enumerate(palette) if word]
    known = np.array([images.rgb(palette[i]) for i in used]).astype(float)
    index = np.array([list(r) for r in old], dtype=int)
    changed = (np.abs(im - before) > 0.5).any(axis=2)
    empty = next((i for i, word in enumerate(palette) if word == 0), None)
    for y, x in zip(*np.nonzero(changed)):
        if im[y, x, 3] < 128:
            if empty is None:
                raise Bad(f"{name}: no transparent colour in the palette")
            index[y, x] = empty
        else:
            off = known - im[y, x, :3]
            index[y, x] = used[int((off * off * (3, 5, 2)).sum(axis=1).argmin())]
    return head, palette, [bytes(r) for r in index.astype("uint8").tolist()]


def digest(name, steps):
    """Changes when anything the picture is made from does."""
    h = hashlib.sha1(images.raw(name) + Path(__file__).read_bytes())
    for row in steps:
        h.update("\t".join(row.values()).encode())
        if row["style"] in styles():
            h.update("\t".join(styles()[row["style"]].values()).encode())
    return h.hexdigest()


def encoded(name, steps):
    """DVE bytes of the English picture, kept in work/gfx/cache until its row, style or this file changes."""
    path = CACHE / f"{name.replace('/', '_')}.{digest(name, steps)}.dve"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        for old in CACHE.glob(f"{name.replace('/', '_')}.*.dve"):
            old.unlink(missing_ok=True)
        path.write_bytes(dve.encode(*draw(name, steps)))
    return path.read_bytes()


def english():
    """name -> DVE bytes of every redrawn picture and of its identical copies."""
    copies = {r["id"]: [c for c in r["copies"].split() if c != "-"] for r in images.survey()}
    out = {}
    for name, steps in specs().items():
        data = encoded(name, steps)
        for one in [name, *copies.get(name, [])]:
            out[one] = data
    return out


def chosen(words):
    """Names of the drawn pictures the words mean: a gfx/<group>.tsv, a name, or all."""
    if all((GFX / f"{w}.tsv").exists() for w in words):  # another group may be half written
        return specs(words)
    every = specs()
    out = {}
    for word in words:
        path = GFX / f"{word}.tsv"
        hits = {r["id"] for r in table(path)} if path.exists() else {word}
        out |= {n: every[n] for n in every if n in hits}
    return out


def check():
    """Problems: a survey row neither drawn nor kept, a text that doesn't fit, a stray row, a picture left as it was."""
    bad, every, keep, rows = [], specs(), kept(), images.survey()
    same = {c: r["id"] for r in rows for c in r["copies"].split() if c != "-"}
    ids = {r["id"] for r in rows}
    for r in rows:
        n = r["id"]
        if n not in every and n not in keep and same.get(n) not in every and same.get(n) not in keep:
            bad.append(f"{n} ({r['group']}): neither in gfx/*.tsv nor in gfx/keep.tsv: {r['jp']}")
    bad += [f"{n}: in gfx/keep.tsv and drawn too" for n in keep if n in every]
    bad += [f"{n}: not in docs/re/graphics.tsv (add it through tools/recon/survey_rows.txt)" for n in every if n not in ids]
    bad += misnamed(rows, every, binding((ROOT / "glossary.md").read_text(encoding="utf-8")))
    for name, steps in every.items():
        try:
            new, old = dve.decode(encoded(name, steps)), images.load(name)
            if new[2] == old[2]:
                bad.append(f"{name}: the English picture is the original")
            if new[:2] != old[:2]:
                bad.append(f"{name}: size, depth or palette changed: {new[0]} / {old[0]}")
        except Bad as e:
            bad.append(str(e))
    print(f"{len(rows)} survey rows, {len(every)} drawn, {len(keep)} kept, {len(bad)} problems")
    print("\n".join(bad[:100]))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["make", "sheet", "check"])
    ap.add_argument("names", nargs="*")
    ap.add_argument("--zoom", type=int, default=2)
    ap.add_argument("--width", type=int, default=1400)
    a = ap.parse_args()
    if a.cmd == "check":
        return check()
    todo = chosen(a.names[1:] if a.cmd == "sheet" else a.names)
    if not todo:
        sys.exit("nothing drawn goes by that name")
    pages, bad = [], 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, steps in todo.items():
        try:
            head, palette, rows = dve.decode(encoded(name, steps))[:3]
        except Bad as e:
            print(e)
            bad = 1
            continue
        dve.write_png(OUT / f"{name.replace('/', '_')}.png", head, palette, rows)
        pages += [(name, images.original(name)), ("EN", images.picture(head, palette, rows))]
    if a.cmd == "sheet":
        images.sheet(pages, a.names[0], a.zoom, a.width)
    print(f"{len(pages) // 2} pictures in {OUT.relative_to(ROOT)}")
    return bad


if __name__ == "__main__":
    sys.exit(main())
