"""Every Japanese C string in the disc's program files: the scan docs/re/nontext.tsv must account for (test_text.py).

    python -X utf8 tools/recon/cstrings.py

Compilers put a string at a multiple of 4 and end it with 00, so each such spot is tried: it counts when all of it is
valid Shift-JIS text with a word in it, two full-width letters or three half-width kana in a row. Anything shorter is
machine code that happens to decode (600 spots), so a one-letter string would be missed.
"""
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = ROOT / "work/disc/tree"
PROGRAMS = ["SLPS_033.17", "EVENT.BIN", "OPENING.BIN", "SYSTEM.CNF"]
WORD = re.compile("[ぁ-んァ-ヶー一-龥]{2}|[ｦ-ﾟ]{3}")


def strings(data):
    """(offset, text), the tails of a string not listed again."""
    end = 0
    for at in range(0, len(data), 4):
        stop = data.find(0, at)
        if at < end or stop <= at:
            continue
        try:
            text = data[at:stop].decode("cp932")
        except UnicodeDecodeError:
            continue
        if WORD.search(text) and all(c in "\n\r\t" or unicodedata.category(c)[0] != "C" for c in text):
            end = stop
            yield at, text


def found():
    return {(name, at): text for name in PROGRAMS for at, text in strings((TREE / name).read_bytes())}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for (name, at), text in found().items():
        print(name, f"{at:05x}", text.replace("\n", "\\n"), sep="\t")
