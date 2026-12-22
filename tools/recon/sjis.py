"""List Shift-JIS runs in files: offset, byte length, text. Recon only.

    python -X utf8 tools/recon/sjis.py FILE.. [--min 3] [--kana]

--kana keeps only runs holding at least one kana (drops most graphics noise).
"""
import argparse
import re
from pathlib import Path

RUN = re.compile(rb"(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]|[\x20-\x7e\n])+")
KANA = re.compile("[ぁ-んァ-ヶ]")
WIDE = re.compile("[^\x00-\x7f]")


def runs(data, least, kana):
    for m in RUN.finditer(data):
        try:
            text = m.group().decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(WIDE.findall(text)) >= least and (not kana or KANA.search(text)):
            yield m.start(), len(m.group()), text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--min", type=int, default=3)
    ap.add_argument("--kana", action="store_true")
    args = ap.parse_args()
    for name in args.files:
        found = list(runs(Path(name).read_bytes(), args.min, args.kana))
        print(f"== {name}: {len(found)} runs")
        for off, size, text in found:
            print(f"{off:06x} {size:4d} {text!r}")


if __name__ == "__main__":
    main()
