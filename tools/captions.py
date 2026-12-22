"""Captions drawn over the movies at run time: lettering, the data asm/movie.asm reads, and the patched overlays.

tools/movies.py holds the table and calls this. A caption is a picture of 15 colours and "nothing", cut into strips of
16 pixels as the movie player decodes them, with fades. The player runs in EVENT.BIN and, a second copy, in
OPENING.BIN; both overlays are loaded whole at 0x80063E68 and nothing uses the memory behind them up to 0x800A0000
(docs/re/disc.md), so the code and the captions of its movies are added to the end of each file.
"""
import math
import struct
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gfx

ROOT = Path(__file__).resolve().parents[1]
BASE, LIMIT, CODE_ROOM = 0x80063E68, 0x800A0000, 0x400
# overlay -> the four calls asm/movie.asm takes over: CdSearchFile, StGetNext, DecDCTin, LoadImage
CALLS = {"EVENT.BIN": (0x80065E50, 0x80066570, 0x80066038, 0x800664A8),
         "OPENING.BIN": (0x8006775C, 0x80067EB0, 0x80067968, 0x80067DE8)}
SIZE = 84  # bytes of a caption's head
STRIP = 16
NOTE = "♪"  # not in the font: drawn here
# look -> font size of each line (the last one for the rest), weight, line height, align, outline, its width
LOOKS = {"cast": ((20, 18), 600, 23, "r", "3C3C44", 1.9), "song": ((16,), 600, 17, "c", "2A1414", 1.7),
         "voice": ((18,), 600, 19, "c", "1C1C50", 1.9), "event": ((13,), 600, 17, "r", "101010", 1.4),
         "title": ((12, 15), 600, 17, "l", "181010", 1.4)}
FILL = "FFFFFF"
# The orange stripe behind the song title, rows 200-213 of DC_00: its colours, and where its left end stands
STRIPE = {"title": (200, 156, 178, ["C08058", "FB8C3E", "FA8B3E", "ED6933", "C6420C", "C1350C", "C1340C", "B93412", "A51F00",
                                   "8F1B00", "8C1800", "8C1701", "8B1601", "6A1404"])}


class Bad(ValueError):
    pass


@lru_cache(None)
def note(size):
    """The mark of a song as a mask, SCALE times too large, standing on its lower edge."""
    s = size * gfx.SCALE
    im = Image.new("L", (int(s * 0.56), int(s * 0.78)))
    d, w, h = ImageDraw.Draw(im), im.width, im.height
    d.ellipse((0, h * 0.68, w * 0.60, h - 1), fill=255)
    d.rectangle((w * 0.44, 0, w * 0.60, h * 0.84), fill=255)
    d.polygon([(w * 0.55, 0), (w * 0.72, h * 0.20), (w - 1, h * 0.36), (w * 0.92, h * 0.62), (w * 0.84, h * 0.44),
               (w * 0.55, h * 0.30)], fill=255)
    return im


def missing(text):
    """Characters of the text nobody can draw."""
    font = gfx.font("round", 20, 600, 100)
    none = font.getmask("\U0010ffff").getbbox(), bytes(font.getmask("\U0010ffff"))
    return sorted({c for c in text if c not in " " + NOTE and (font.getmask(c).getbbox(), bytes(font.getmask(c))) == none})


def line(text, size, weight):
    """Mask of one line, SCALE times too large, with its baseline at 1.0 * size."""
    font = gfx.font("round", size * gfx.SCALE, weight, 100)
    pieces, wide = [], 0.0
    for part in text.replace(NOTE, f"\0{NOTE}\0").split("\0"):
        if part:
            pieces.append((wide, part))
            wide += note(size).width * 1.05 if part == NOTE else font.getlength(part)
    im = Image.new("L", (math.ceil(wide) + 1, int(size * gfx.SCALE * 1.35)))
    d, base = ImageDraw.Draw(im), size * gfx.SCALE
    for x, part in pieces:
        if part == NOTE:
            im.paste(note(size), (round(x), base - note(size).height + 2))
        else:
            d.text((x, base), part, fill=255, font=font, anchor="ls")
    return im


def lettering(look, text):
    """RGBA array of the text at its size on screen."""
    sizes, weight, lead, align, edge, width = LOOKS[look]
    scale = gfx.SCALE
    masks = [line(t, sizes[min(n, len(sizes) - 1)], weight) for n, t in enumerate(text.split("\\n"))]
    pad = math.ceil(width) + 1
    wide = max(m.width for m in masks)
    page = Image.new("L", ((math.ceil(wide / scale) + 2 * pad) * scale,
                           (lead * (len(masks) - 1) + math.ceil(masks[-1].height / scale) + 2 * pad) * scale))
    for n, m in enumerate(masks):
        x = {"l": 0, "c": (wide - m.width) // 2, "r": wide - m.width}[align]
        page.paste(255, (pad * scale + x, (pad + n * lead) * scale), m)  # through itself: the line above keeps its tails
    shape = (page.height // scale, scale, page.width // scale, scale)
    ink = np.asarray(page).reshape(shape).mean(axis=(1, 3)) / 255
    cover = np.asarray(gfx.grown(page, width * scale)).reshape(shape).mean(axis=(1, 3)) / 255
    colour = np.array(gfx.colour(FILL)) * ink[..., None] + np.array(gfx.colour(edge)) * (1 - ink[..., None])
    out = np.concatenate([colour, cover[..., None] * 255], axis=2)
    rows, cols = np.nonzero(cover.max(axis=1))[0], np.nonzero(cover.max(axis=0))[0]
    return out[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]


def placed(row):
    """(x, y, RGBA array) of a caption on the 320 x 240 picture."""
    x, y, w, h = (int(v) for v in row["box"].split(","))
    im = lettering(row["look"], row["en"])
    if im.shape[0] > h or im.shape[1] > w:
        raise Bad(f"{im.shape[1]}x{im.shape[0]} px does not fit {w}x{h}")
    x += {"l": 0, "c": (w - im.shape[1]) // 2, "r": w - im.shape[1]}[LOOKS[row["look"]][3]]
    y += (h - im.shape[0]) // 2
    if row["look"] in STRIPE:
        x, y, im = striped(x, y, im, *STRIPE[row["look"]])
    return x, y, im


def striped(x, y, im, top, left, full, colours):
    """The caption over its stripe: from `left` on, at full strength from `full` on, to the right edge of the picture."""
    x0, y0 = min(x, left), min(y, top)
    y1 = max(y + im.shape[0], top + len(colours))
    page = np.zeros((y1 - y0, 320 - x0, 4))
    for n, c in enumerate(colours):
        reach = np.clip((np.arange(x0, 320) - left + 1) / (full - left), 0, 1)
        page[top - y0 + n, :, :3] = np.array(gfx.colour(c)) * (0.8 + 0.2 * reach[:, None])
        page[top - y0 + n, :, 3] = np.clip((np.arange(x0, 320) - left + 1) / 3, 0, 1) * 255  # runs into the original
    part = page[y - y0:y - y0 + im.shape[0], x - x0:x - x0 + im.shape[1]]
    a, b = im[..., 3:] / 255, part[..., 3:] / 255
    total = a + b * (1 - a)
    part[..., :3] = np.where(total > 0, (im[..., :3] * a + part[..., :3] * b * (1 - a)) / np.maximum(total, 1e-6), 0)
    part[..., 3:] = total * 255
    return x0, y0, page


def reduced(im):
    """(indexes, 16 words red, green, blue, strength 0-8): the picture in 15 colours, 0 = nothing."""
    strength = np.round(im[..., 3] / 255 * 8)
    seen = strength > 0
    points = np.concatenate([im[..., :3], strength[..., None] * 24], axis=2)[seen]
    every, back, count = np.unique(points.round(), axis=0, return_inverse=True, return_counts=True)
    centres = every[[int(count.argmax())]]
    while len(centres) < min(15, len(every)):  # start from the colours farthest apart, then settle (k-means)
        far = ((every[:, None] - centres[None]) ** 2).sum(axis=2).min(axis=1)
        centres = np.concatenate([centres, every[[int((far * np.sqrt(count)).argmax())]]])
    for _ in range(30):
        near = ((every[:, None] - centres[None]) ** 2).sum(axis=2).argmin(axis=1)
        centres = np.array([np.average(every[near == k], axis=0, weights=count[near == k]) if (near == k).any()
                            else centres[k] for k in range(len(centres))])
    near = ((every[:, None] - centres[None]) ** 2).sum(axis=2).argmin(axis=1)
    index = np.zeros(strength.shape, "uint8")
    index[seen] = near[back.reshape(-1)] + 1
    words = [0] * 16
    for k, (r, g, b, a) in enumerate(centres, 1):
        words[k] = round(r) | round(g) << 8 | round(b) << 16 | round(a / 24) << 24
    return index, words


def step(frames):
    """Strength a frame adds in a fade of so many frames, in 16ths; the last frame of the fade is full."""
    return min(255, math.ceil(128 / max(1, frames)))


def encoded(row, at):
    """(head without the address of the pixels filled in from `at`, pixels) of a caption."""
    x, y, im = placed(row)
    first, last = x // STRIP, (x + im.shape[1] - 1) // STRIP
    index, words = reduced(im)
    page = np.zeros((im.shape[0], (last - first + 1) * STRIP), "uint8")
    page[:, x - first * STRIP:x - first * STRIP + im.shape[1]] = index
    pixels = b"".join((s[:, ::2] | s[:, 1::2] << 4).tobytes() for s in np.split(page, last - first + 1, axis=1))
    cover = (0, 0, 0, 0, 0)
    if "," in row["cover"]:
        cx, cw, *rows_ = (int(v) for v in row["cover"].split(","))
        cover = (cx // STRIP, cw // STRIP, *rows_)
    fades = [step(int(n)) for n in row["fade"].split(",")]
    head = struct.pack("<HH4B5B2BxI16I", int(row["first"]), int(row["last"]), first, last - first + 1, y, im.shape[0],
                       *cover, *fades, at, *words)
    assert len(head) == SIZE
    return head, pixels


def data(names, table, at):
    """Everything asm/movie.asm reads, to stand at address `at`. names: movie -> address of its file name."""
    lists = {m: [r for r in table if r["movie"] == m and r["kind"] != "kept"] for m in names}
    lists = {m: rows for m, rows in lists.items() if rows}
    heads_at = at + 8 * len(lists) + 8
    pixels_at = heads_at + sum(SIZE * (len(rows) + 1) for rows in lists.values())
    index, heads, pixels = b"", b"", b""
    for movie, rows in lists.items():
        index += struct.pack("<II", names[movie], heads_at + len(heads))
        for row in rows:
            head, more = encoded(row, pixels_at + len(pixels))
            heads, pixels = heads + head, pixels + more
        heads += bytes(SIZE)
    return index + bytes(8) + heads + pixels


def patch(name, overlay, table):
    """The overlay with asm/movie.asm in it and the captions of its movies behind it."""
    names = {}
    for movie in {r["movie"] for r in table}:
        at = overlay.find(f"\\MOVIE\\{movie}.STR;1\0".encode())
        if at >= 0:
            names[movie] = BASE + at
    names = dict(sorted(names.items()))
    code = -(-(BASE + len(overlay)) // 16) * 16
    movies = code + CODE_ROOM
    whole = overlay.ljust(movies - BASE, b"\0") + data(names, table, movies)
    whole += bytes(-len(whole) % 4)
    if BASE + len(whole) > LIMIT:
        raise Bad(f"{name}: ends at {BASE + len(whole):#x}, the memory behind it is free up to {LIMIT:#x}")
    with tempfile.TemporaryDirectory() as tmp:
        old, new = Path(tmp) / "old", Path(tmp) / "new"
        old.write_bytes(whole)
        numbers = dict(zip(("FIND", "NEXT", "DECODE", "UPLOAD"), CALLS[name]), CODE=code, CODE_ROOM=CODE_ROOM, MOVIES=movies)
        args = [a for k, v in numbers.items() for a in ("-equ", k, f"0x{v:X}")]
        r = subprocess.run([str(next((ROOT / "tools/armips").glob("armips*"))), str(ROOT / "asm/movie.asm"), "-erroronwarning",
                            "-strequ", "OVERLAY_IN", old.as_posix(), "-strequ", "OVERLAY_OUT", new.as_posix(), *args],
                           capture_output=True, text=True)
        if r.returncode:
            raise Bad(f"armips: {r.stdout}{r.stderr}")
        return new.read_bytes()


def shown(row, frame):
    """A frame of the movie (RGB array) with the caption at full strength: what the console draws, for a sheet."""
    out = frame.astype(float)
    if "," in row["cover"]:
        cx, cw, top, split, bottom = (int(v) for v in row["cover"].split(","))
        out[top:split, cx:cx + cw] = out[top - 1, cx:cx + cw]
        out[split:bottom, cx:cx + cw] = out[bottom, cx:cx + cw]
    x, y, im = placed(row)
    index, words = reduced(im)
    colours = np.array([[w >> s & 255 for s in (0, 8, 16, 24)] for w in words], float)[index]
    part = out[y:y + im.shape[0], x:x + im.shape[1]]
    part += (colours[..., :3] - part) * colours[..., 3:] / 8
    return out.clip(0, 255).astype("uint8")
