"""The English of the movies: gfx/movies/captions.tsv, drawn over the picture at run time (decision D10).

    python -X utf8 tools/movies.py check             every movie on the disc covered, every caption in English and in its box
    python -X utf8 tools/movies.py pairs OUT.txt     the captions as a reviewer's pairs file
    python -X utf8 tools/movies.py sheet OUT.png     every caption on a frame of its movie, as the game will draw it
                                                     (needs the frames of tools/recon/movie_frames.py unpack)

changes() gives build.py the two overlays with the captions in them (tools/captions.py, asm/movie.asm) and OP_01.STR
without its Japanese captions.

Columns, one row a caption, in order; captions of a movie that share a frame are drawn in this order:
  movie   name in MOVIE/ without .STR
  first, last   frames it is on screen, counted from 1, 15 a second (fades included)
  kind    lettering: Japanese in the picture; voice: spoken, gets a subtitle; kept: stays as it is, en is "-"
  who     speaker of a voice line, else "-"
  box     x,y,w,h on the 320x240 picture the English may take
  look    lettering, one of captions.LOOKS
  cover   what hides the Japanese: "x,w,top,split,bottom" (x and w in whole strips of 16): rows top to split-1 repeat the
          row above, split to bottom-1 the row below; "OP_00": those frames come from OP_00, the same footage without
          captions; "-": nothing to hide
  fade    frames of the fade in and of the fade out
  jp, en  "\\n" breaks a line (the lyrics are described, not copied: decision D14)
  note    what the original looks like, or why it is kept
"""
import csv
import sys
from pathlib import Path

import captions

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
TABLE, MOVIES = ROOT / "gfx/movies/captions.tsv", TREE / "MOVIE"
FIELDS = ["movie", "first", "last", "kind", "who", "box", "look", "cover", "fade", "jp", "en", "note"]
KINDS = ("lettering", "voice", "kept")
SHORTEST = 15  # frames: a caption on screen for under a second can't be read
SECTOR, FRAME = 2336, 10  # bytes of a sector in a .STR, sectors of a frame
CLEAN = {"OP_01": "OP_00"}  # movie with captions -> the same footage without


class Bad(ValueError):
    pass


def rows(path=TABLE):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def lengths():
    """Frames of each movie."""
    return {p.stem: p.stat().st_size // (SECTOR * FRAME) for p in MOVIES.glob("*.STR")}


def cover_problem(row):
    """Why the row's cover column makes no sense, or None."""
    cover = row["cover"]
    if cover == "-":
        return None if row["kind"] == "voice" else "lettering in the picture needs a cover"
    if cover == CLEAN.get(row["movie"]):
        return None
    try:
        x, w, top, split, bottom = (int(v) for v in cover.split(","))
    except ValueError:
        return f"cover {cover!r}"
    if x % 16 or w % 16 or not 0 <= x < x + w <= 320 or not 0 < top <= split <= bottom < 240:
        return f"cover {cover!r} is not in whole strips or leaves the picture"
    return None


def problems(table, frames):
    bad = [f"{m}: no row in {TABLE.name}" for m in sorted(set(frames) - {r["movie"] for r in table})]
    shown = []
    for number, r in enumerate(table, 2):
        at = f"{TABLE.name}:{number} ({r.get('movie')})"
        if list(r) != FIELDS or None in r.values() or not all(r.values()):
            bad.append(f"{at}: an empty or missing column")
            continue
        first, last, box = int(r["first"]), int(r["last"]), [int(v) for v in r["box"].split(",")]
        if r["movie"] not in frames or r["kind"] not in KINDS:
            bad.append(f"{at}: unknown movie or kind {r['kind']}")
            continue
        if not 1 <= first <= last <= frames[r["movie"]]:
            bad.append(f"{at}: frames {first}-{last} of {frames[r['movie']]}")
        if box[0] < 0 or box[1] < 0 or box[0] + box[2] > 320 or box[1] + box[3] > 240:
            bad.append(f"{at}: box {box} leaves the picture")
        if r["kind"] == "kept":
            if (r["en"], r["look"], r["cover"], r["fade"]) != ("-",) * 4 or r["note"] == "-":
                bad.append(f"{at}: a kept row has '-' in en, look, cover and fade, and a reason in note")
            continue
        strange = captions.missing(r["en"].replace("\\n", ""))
        if r["en"] == "-" or strange:
            bad.append(f"{at}: no English, or letters the font lacks: {strange}")
            continue
        if last - first + 1 < SHORTEST:
            bad.append(f"{at}: only {last - first + 1} frames on screen")
        if r["look"] not in captions.LOOKS:
            bad.append(f"{at}: unknown look {r['look']!r}")
            continue
        if cover_problem(r):
            bad.append(f"{at}: {cover_problem(r)}")
        if len(r["fade"].split(",")) != 2 or sum(int(v) for v in r["fade"].split(",")) > last - first:
            bad.append(f"{at}: fade {r['fade']!r}")
        try:
            captions.placed(r)
        except captions.Bad as e:
            bad.append(f"{at}: {e}")
        if r["kind"] == "voice" and r["who"] == "-":
            bad.append(f"{at}: a voice line needs its speaker")
        for m, a, b, (x, y, w, h) in shown:
            if m == r["movie"] and first <= b and a <= last and box[0] < x + w and x < box[0] + box[2] \
                    and box[1] < y + h and y < box[1] + box[3]:
                bad.append(f"{at}: overlaps the caption of frames {a}-{b}")
        shown.append((r["movie"], first, last, box))
    return bad


def pairs():
    """The table for a reviewer: `>> id | frames, kind, speaker | JP` / EN."""
    out = [f">> {r['movie']}:{r['first']} | frames {r['first']}-{r['last']} (15 a second), {r['kind']}, {r['who']} | "
           f"{r['jp']}\n   {r['en']}\n   note: {r['note']}\n" for r in rows()]
    return "".join(out) + f"## END - {len(out)} entries\n"


def without_captions(movie, table):
    """The movie with the sectors of its captioned frames taken from the same footage without captions."""
    data, clean = bytearray((MOVIES / f"{movie}.STR").read_bytes()), (MOVIES / f"{CLEAN[movie]}.STR").read_bytes()
    if len(data) != len(clean):
        raise Bad(f"{movie}: not as long as {CLEAN[movie]}")
    for r in table:
        if r["movie"] == movie and r["cover"] == CLEAN[movie]:
            a, b = ((int(r["first"]) - 1) * FRAME * SECTOR, int(r["last"]) * FRAME * SECTOR)
            data[a:b] = clean[a:b]
    return bytes(data)


def changes(files):
    """The files of the disc the captions change. files: those changed so far, for an overlay that is among them."""
    table = rows()
    out = {name: captions.patch(name, files.get(name) or (TREE / name).read_bytes(), table) for name in captions.CALLS}
    for movie in CLEAN:
        out[f"MOVIE/{movie}.STR"] = without_captions(movie, table)
    return out


def sheet(path):
    import numpy as np
    from PIL import Image, ImageDraw
    todo = [r for r in rows() if r["kind"] != "kept"]
    page = Image.new("RGB", (4 * 324, -(-len(todo) // 4) * 252))
    for n, r in enumerate(todo):
        frame = (int(r["first"]) + int(r["last"])) // 2
        source = CLEAN[r["movie"]] if r["cover"] == CLEAN.get(r["movie"]) else r["movie"]
        im = np.asarray(Image.open(ROOT / f"work/movies/f/{source}/{frame:04d}.png").convert("RGB"))
        at = (n % 4 * 324, n // 4 * 252)
        page.paste(Image.fromarray(captions.shown(r, im)), (at[0], at[1] + 11))
        ImageDraw.Draw(page).text(at, f"{r['movie']} {frame}", fill="yellow")
    page.save(path)


def main(argv):
    if argv[:1] == ["pairs"] and len(argv) == 2:
        Path(argv[1]).write_text(pairs(), encoding="utf-8", newline="\n")
        return 0
    if argv[:1] == ["sheet"] and len(argv) == 2:
        sheet(argv[1])
        return 0
    if argv != ["check"]:
        sys.exit(__doc__)
    table, frames = rows(), lengths()
    bad = problems(table, frames)
    if not frames:
        bad.append(f"no movies in {MOVIES}: run tools/unpack.py")
    print(f"{len(frames)} movies, {len(table)} rows, {sum(r['kind'] == 'kept' for r in table)} kept, {len(bad)} problems")
    print("\n".join(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
