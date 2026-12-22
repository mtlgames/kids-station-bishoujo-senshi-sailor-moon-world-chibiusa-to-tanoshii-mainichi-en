"""The English of the movies: gfx/movies/captions.tsv, drawn over the picture at run time (decision D10, phase 7).

    python -X utf8 tools/movies.py check             every movie on the disc covered, every caption in English and in its box
    python -X utf8 tools/movies.py pairs OUT.txt     the captions as a reviewer's pairs file

Columns, one row a caption, in order:
  movie   name in MOVIE/ without .STR
  first, last   frames it is on screen, counted from 1, 15 a second (fades included)
  kind    lettering: Japanese in the picture; voice: spoken, gets a subtitle; kept: stays as it is, en is "-"
  who     speaker of a voice line, else "-"
  box     x,y,w,h on the 320x240 picture the English may take
  jp, en  "\\n" breaks a line (the lyrics are described, not copied: decision D14)
  note    what the original looks like, or why it is kept
"""
import csv
import sys
from pathlib import Path

import engine

ROOT = Path(__file__).resolve().parents[1]
TABLE, MOVIES = ROOT / "gfx/movies/captions.tsv", ROOT / "work/disc/tree/MOVIE"
FIELDS = ["movie", "first", "last", "kind", "who", "box", "jp", "en", "note"]
KINDS = ("lettering", "voice", "kept")
LINE = 14  # pixels a line of the game's font takes
SHORTEST = 15  # frames: a caption on screen for under a second can't be read


def rows(path=TABLE):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def lengths():
    """Frames of each movie: ten sectors of 2336 bytes a frame."""
    return {p.stem: p.stat().st_size // 23360 for p in MOVIES.glob("*.STR")}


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
            if r["en"] != "-" or r["note"] == "-":
                bad.append(f"{at}: a kept row has en '-' and a reason in note")
            continue
        text = r["en"].split("\\n")
        strange = {c for line in text for c in line if c not in engine.glyphs() and not engine.in_font(c)}
        if r["en"] == "-" or strange:
            bad.append(f"{at}: no English, or letters the font lacks: {sorted(strange)}")
            continue
        if last - first + 1 < SHORTEST:
            bad.append(f"{at}: only {last - first + 1} frames on screen")
        if len(text) * LINE > box[3] or max(map(engine.width, text)) > box[2]:
            bad.append(f"{at}: {max(map(engine.width, text))}x{len(text) * LINE} px does not fit {box[2]}x{box[3]}")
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


def main(argv):
    if argv[:1] == ["pairs"] and len(argv) == 2:
        Path(argv[1]).write_text(pairs(), encoding="utf-8", newline="\n")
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
