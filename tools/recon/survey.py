"""Graphics-text survey: resolve survey_rows.txt to archive parts, find every identical copy, write docs/re/graphics.tsv.

    python -X utf8 tools/recon/survey.py write     (re)write docs/re/graphics.tsv
    python -X utf8 tools/recon/survey.py check     fail if it is out of date or a row does not decode

Part ids are ARCHIVE/entry.part (part = index in the entry's own offset table, 0 when the entry is one image).
The title cards (MINI entries 171-178 and 189-200) carry the logo in full-screen art and are added here by range.
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import dve  # noqa: E402
from packs import entries  # noqa: E402

TREE = ROOT / "work/disc/tree"
FILES = {"KEIKOKU": "KEIKOKU.DVE", "M_CRD": "M_CRD.CHM", "OP": "DATA/OP.CHM", "K_PAK": "DATA/K_PAK.CHM",
         "MINI": "DATA/MINI.CHM"}
OUT = ROOT / "docs/re/graphics.tsv"
HEAD = "id\tsize\tbpp\tbytes\tgroup\tjp\tcopies\tnote"
TITLES = [*range(171, 179), *range(189, 201)]


def parts():
    """{(archive, entry, offset in entry): (id, blob)} for every image on the disc."""
    out = {}
    for name, path in FILES.items():
        data = (TREE / path).read_bytes()
        for entry, off, size in entries(data) or [(0, 0, len(data))]:
            blob = data[off:off + size]
            for part, at, length in entries(blob) or [(0, 0, size)]:
                out[name, entry, at] = f"{name}/{entry}.{part}", blob[at:at + length]
    return out


def rows():
    where = group = note = None
    for line in (HERE / "survey_rows.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line:
            continue
        head = re.match(r"(\w+)/(\d+) \[(\w+)\] ?(.*)", line)
        if head:
            where, group, note = (head[1], int(head[2])), head[3], head[4]
            continue
        off, jp = line.split(" = ", 1)
        yield (*where, int(off, 16)), group, jp, note
    for entry in TITLES:
        yield ("MINI", entry, 0), "logo", "美少女戦士セーラームーンワールド ちびうさとたのしいまいにち", "eyecatch title card, logo in the art"


def build():
    images = parts()
    same = defaultdict(list)
    for ident, blob in images.values():
        same[blob[:64]].append((ident, blob))
    lines, listed = [], set()
    for key, group, jp, note in rows():
        if key not in images:
            sys.exit(f"{key[0]}/{key[1]} offset {key[2]:x}: no image starts there")
        ident, blob = images[key]
        head, _, _, end = dve.decode(blob)
        # up to the image's own end: what follows is padding, and not always zeros
        copies = [i for i, other in same[blob[:64]] if i != ident and other[:end] == blob[:end]]
        listed.update([ident, *copies])
        lines.append("\t".join([ident, f"{head['w']}x{head['h']}", str(head["bpp"]), str(end), group, jp,
                                " ".join(copies) or "-", note or "-"]))
    return HEAD + "\n" + "\n".join(lines) + "\n", len(lines), len(listed), len(images)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["write", "check"])
    args = ap.parse_args()
    text, count, listed, total = build()
    if args.cmd == "write":
        OUT.write_text(text, encoding="utf-8", newline="\n")
    elif not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
        sys.exit("docs/re/graphics.tsv is out of date: run survey.py write")
    print(f"graphics survey: {count} rows, {listed} images with copies, of {total} images on the disc")


if __name__ == "__main__":
    main()
