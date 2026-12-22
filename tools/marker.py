"""Marker disc: every dialogue line replaced by its own id and filler up to the last pixel of the text box.

    python -X utf8 tools/marker.py [--line 202:048d="TEXT" ..]      -> build/marker.cue
    python -X utf8 tools/debug/check.py build/marker.cue            every scene and every line on it

"(202:048d) The quick brown ..." on two full lines, so a box that shows Japanese, no id or text over its edge gives
itself away. --line sets single lines instead (rulers, all glyphs). Script 003 has room for less: its lines are cut to
the average that fits. The texts are written to work/marker/ in the format of script/.
"""
import argparse
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))
import archive  # noqa: E402
import build  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import evscript  # noqa: E402
import gametext  # noqa: E402
import unpack  # noqa: E402

WORDS = "The quick brown fox jumps over the lazy dog. PACK MY BOX with five dozen liquor jugs! "
OUT, CUE = ROOT / "work/marker", ROOT / "build/marker.cue"


def full(start, letters=gametext.ROW_BYTES):
    """start and filler: LINE_PX wide to the pixel where the letters allow it, at most `letters` of them."""
    line = start
    for char in itertools.cycle(WORDS):
        if len(line) == letters or engine.width(line + char) > engine.LINE_PX:
            break
        line += char
    while len(line) < letters and engine.width(line + "|") <= engine.LINE_PX:
        line += "|"
    return line


def room(data, count, chars):
    """Bytes a text may take on average so that the script stays within 16-bit jump targets."""
    texts = {at: b"\0" for at, _, raw in gametext.lines(data, chars) if gametext.to_cell(raw, chars)[0]}
    return (0xFFFF - len(gametext.rebuild(data, texts, chars))) // count


def texts(lines):
    """The marker rows of every script file."""
    chars, scripts = evscript.char_table(), dict(archive.Archive((gametext.TREE / gametext.EVP).read_bytes()).items())
    for stem, rows in gametext.extract().items():
        if not rows:
            continue
        spare = 999 if stem == "system" else room(scripts[int(stem)], len(rows), chars) - 3  # codes 14, 0D, 15
        for row in rows:
            head = f"({row['id']}) "
            first = min(gametext.ROW_BYTES, spare)
            row["en"] = lines.pop(row["id"], None) or \
                full(head, first) + ("\\n" + full("", min(gametext.ROW_BYTES, spare - first)) if spare > first else "")
            if stem == "system":
                row["en"] = row["id"]
        yield stem, rows
    if lines:
        raise gametext.Bad(f"no such line: {' '.join(lines)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--line", action="append", default=[])
    a = ap.parse_args()
    unpack.unpack()
    OUT.mkdir(parents=True, exist_ok=True)
    for stem, rows in texts(dict(line.split("=", 1) for line in a.line)):
        gametext.write(OUT / f"{stem}.tsv", rows)
    CUE.parent.mkdir(exist_ok=True)
    disc.build(CUE, gametext.changes(OUT))
    print(f"{CUE.relative_to(ROOT)}: sha1 of the .bin {build.sha1(CUE.with_suffix('.bin'))}")


if __name__ == "__main__":
    main()
