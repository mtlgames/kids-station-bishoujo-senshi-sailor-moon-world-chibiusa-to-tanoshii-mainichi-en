"""Compare the survey rows with the independent reading of the contact sheets (survey_review.sh). Recon only.

    python -X utf8 tools/recon/survey_compare.py work/sheets/*/*.review.txt

Prints lettered cells only the reviewer saw (candidates for survey_rows.txt) and rows only the survey has.
"""
import re
import sys
from pathlib import Path

import survey

NAMES = {"mcrd": "M_CRD", "op": "OP", "kpak": "K_PAK", "": "MINI", "KEIKOKU": "KEIKOKU", "HMKKNJ": "FONT"}


def key(label):
    m = re.match(r"(mcrd|op|kpak|KEIKOKU|HMKKNJ|)(\d*)_([0-9a-f]+)$", label)
    return m and (NAMES[m[1]], int(m[2] or 0), int(m[3], 16))


def main():
    images = survey.parts()
    known = {k for k, *_ in survey.rows()}
    blobs = {images[k][1].rstrip(b"\0") for k in known}
    shown, said = set(), {}
    for name in sys.argv[1:]:
        index = Path(name).parent / "index.tsv"
        number = str(int(re.search(r"sheet_(\d+)", name)[1]))
        for line in index.read_text(encoding="utf-8").splitlines()[1:]:
            cells = line.split("\t")
            if cells[0] == number:
                shown.add(key(cells[3]))
        for line in Path(name).read_text(encoding="utf-8").splitlines():
            label, _, text = line.partition("\t")
            if key(label.strip()):
                said[key(label.strip())] = text
    new = [k for k in said if k in images and images[k][1].rstrip(b"\0") not in blobs]
    print(f"{len(said)} cells read by the reviewer, {len(new)} not in the survey:")
    for k in sorted(new):
        print(f"  {k[0]}/{k[1]} {k[2]:x}  {said[k]}")
    print("odd labels:", [k for k in said if k not in images])
    missed = sorted(k for k in known & shown if k not in said)
    print(f"{len(missed)} survey rows the reviewer did not list:", " ".join(f"{a}/{b}@{c:x}" for a, b, c in missed))
    print(f"{len(known - shown)} survey rows not on these sheets under their own label")


if __name__ == "__main__":
    main()
