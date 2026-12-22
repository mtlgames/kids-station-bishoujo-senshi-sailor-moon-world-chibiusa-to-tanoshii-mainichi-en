"""Labelled contact sheets of decoded images, duplicates dropped, small ones packed tighter. Recon only.

    python -X utf8 tools/recon/imgsheet.py DIR.. --out work/sheets [--width 1500] [--height 1400]

Every image is drawn at native size, or halved when wider than 200 px. The label is <file>_<offset>.
Writes sheet_NN.png and index.tsv (sheet, x, y, label, size, copies).
"""
import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1500)
    ap.add_argument("--height", type=int, default=1400)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    seen, order = {}, []
    for d in args.dirs:
        for path in sorted(Path(d).glob("*.png")):
            im = Image.open(path).convert("RGBA")
            key = hashlib.sha1(im.tobytes() + str(im.size).encode()).digest()
            if key in seen:
                seen[key][2] += 1
                continue
            seen[key] = item = [path.stem, im, 1]
            order.append(item)
    order.sort(key=lambda it: (-(it[1].height // 24), it[0]))  # shelves of similar height
    sheet = draw = None
    number, x, y, shelf, rows = 0, 0, 0, 0, []

    def flush():
        if sheet:
            sheet.save(out / f"sheet_{number:02d}.png")

    for label, im, copies in order:
        size = im.size
        if im.width > 200:
            im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        w, h = max(im.width, 66) + 4, im.height + 14
        if sheet and x + w > args.width:
            x, y, shelf = 0, y + shelf, 0
        if sheet is None or y + h > args.height:
            flush()
            number += 1
            sheet = Image.new("RGB", (args.width, args.height), (70, 90, 110))
            draw = ImageDraw.Draw(sheet)
            x = y = shelf = 0
        draw.text((x + 1, y), label, fill=(255, 255, 0))
        sheet.paste(im, (x, y + 12), im)
        rows.append(f"{number}\t{x}\t{y}\t{label}\t{size[0]}x{size[1]}\t{copies}")
        x += w
        shelf = max(shelf, h)
    flush()
    (out / "index.tsv").write_text("sheet\tx\ty\tlabel\tsize\tcopies\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(f"{len(order)} distinct images on {number} sheets")


if __name__ == "__main__":
    main()
