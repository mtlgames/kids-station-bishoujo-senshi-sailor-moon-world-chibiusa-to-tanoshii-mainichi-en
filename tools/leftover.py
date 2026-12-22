"""Is any Japanese text left on a disc image? Reads the image itself, not the sources. Exit 1 if there is.

    python -X utf8 tools/leftover.py [IMAGE.bin]        (default: build/sailor_moon_world_en.bin)

Script lines: each must be an English one (engine.ASCII_CODE in front); kana inside it only in the kana chart, script 003.
Programs: every string of the original in them must be a row of docs/re/nontext.tsv (debug prints, machine code), the save
title Latin.
Lettered pictures are not text: tools/qa.py finds those on the screenshots, tools/residue.py looks for crumbs.
"""
import re
import sys
from pathlib import Path

import archive
import disc
import engine
import evscript
import gametext

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/recon"))
import cstrings  # noqa: E402

KANA_CHART = 3
JAPANESE = re.compile("[\u3040-\u30ff\u4e00-\u9fff]")


def script_lines(image):
    """(lines read, what is wrong with some of them)."""
    chars, bad, count = evscript.char_table(), [], 0
    scripts = dict(archive.Archive(disc.read(image, gametext.EVP)).items())
    named = [(f"{slot:03d}", slot, data) for slot, data in scripts.items()]
    named += [(path, slot, disc.read(image, path)) for slot, path in gametext.SINGLES.items()]
    for name, slot, data in named:
        for at, _, raw in gametext.lines(data, chars):
            if not gametext.to_cell(raw, chars)[0]:
                continue
            count += 1
            if raw[0] != engine.ASCII_CODE:
                bad.append(f"{name}:{at:04x} {gametext.to_cell(raw, chars)[0]}")
            elif slot != KANA_CHART and JAPANESE.search(raw[1:].decode("cp932", "replace")):
                bad.append(f"{name}:{at:04x} {raw[1:].decode('cp932', 'replace')}")
    return count, bad


def program_strings(image):
    rows = (ROOT / "docs/re/nontext.tsv").read_text(encoding="utf-8").splitlines()[1:]
    known = {(name, int(at, 16)) for name, at, *_ in (row.split("\t") for row in rows)}
    original = {(name, text) for (name, at), text in cstrings.found().items()}  # caption pictures decode as text by chance
    bad = []
    for name in cstrings.PROGRAMS:
        data = disc.read(image, name)
        bad += [f"{name}:{at:05x} {text!r}" for at, text in cstrings.strings(data)
                if (name, at) not in known and (name, text) in original and (name, at) != (gametext.EXE, gametext.TITLE_AT)]
        if name == gametext.EXE and JAPANESE.search(gametext.title(data)):
            bad.append(f"save title {gametext.title(data)}")
    return len(known), bad


def main():
    image = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/sailor_moon_world_en.bin"
    count, bad = script_lines(image)
    known, more = program_strings(image)
    for line in (bad + more)[:20]:
        print("Japanese:", line)
    print(f"{image.name}: {count} script lines, {len(bad)} not English; {known} known strings that are not text, {len(more)} others")
    return int(bool(bad or more))


if __name__ == "__main__":
    sys.exit(main())
