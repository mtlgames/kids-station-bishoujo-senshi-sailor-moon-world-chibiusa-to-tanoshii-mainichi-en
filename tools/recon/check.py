"""Phase-1 proof: the formats written down in docs/re/ hold on the original disc. Exit 0 only when all do.

    python -X utf8 tools/recon/check.py

- the dump is the one in rom.sha1, and is unpacked (tools/unpack.py)
- every event script decodes to its end with every jump on an instruction; the two scripts that also exist as single
  files end exactly at those files' sizes; lines seen on screen decode to the same text
- images: a spread of 1 in 12 of all DVE images survives decode, encode, decode with equal pixels and no growth
- docs/re/graphics.tsv is current and every row decodes; the notes the index names exist
"""
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import dve  # noqa: E402
import evscript  # noqa: E402
import survey  # noqa: E402
import unpack  # noqa: E402

SEEN = {  # (script, offset): text read off a screenshot (work/qa/r1, frames 11500-14000)
    ("201", 0x0280): "みんな\u3000げんき？\nさあ\u3000あたしと\u3000あそぼう！{15}",
    ("201", 0x0439): "あそびかたを\u3000おぼえようね。{15}",
    ("201", 0x0475): "４つの\u3000ボタンが\u3000あるから\nしっかり\u3000おぼえてね。{15}",
}


def scripts():
    chars, texts, lines = evscript.char_table(), {}, 0
    for name, data in evscript.scripts([]):
        s, starts = evscript.Script(data, chars), set()
        for at, op, args in s.sweep():
            starts.add(at)
            if op == 0x85:
                lines += 1
                texts[name, at] = args[1][0]
        assert all(to in starts or to == s.pos for _, to in s.jumps), f"{name}: jump into an instruction"
        single = evscript.TREE / f"DATA/EVE_{name}.EVE"
        if single.is_file():
            assert s.pos == single.stat().st_size, f"{name}: ends at {s.pos:x}, not at the size of {single.name}"
    for key, text in SEEN.items():
        assert texts.get(key) == text, f"{key}: {texts.get(key)!r}"
    return f"45 scripts, {lines} text lines"


def image(item):
    ident, blob = item
    head, palette, rows, end = dve.decode(blob)
    again = dve.encode(head, palette, rows)
    assert dve.decode(again)[1:3] == (palette, rows), f"{ident}: pixels changed"
    assert len(again) <= end, f"{ident}: grew from {end} to {len(again)}"


def notes():
    index = (ROOT / "docs/re/README.md").read_text(encoding="utf-8")
    names = re.findall(r"^\| \[([\w.]+)\]", index, re.M)
    assert {"text.md", "scripts.md", "images.md", "disc.md", "graphics.md"} <= set(names), names
    for name in names:
        assert (ROOT / "docs/re" / name).is_file(), f"docs/re/{name} is missing"


def main():
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/check_rom.py")], check=True, cwd=ROOT)
    unpack.unpack()
    print(scripts())
    sample = sorted(survey.parts().values())[::12]
    with ProcessPoolExecutor(6) as pool:
        list(pool.map(image, sample, chunksize=8))
    print(f"{len(sample)} images round-trip")
    text, count, listed, total = survey.build()
    assert survey.OUT.read_text(encoding="utf-8") == text, "docs/re/graphics.tsv is out of date"
    print(f"graphics survey: {count} rows, {listed} of {total} images")
    notes()
    print("recon check: ok")


if __name__ == "__main__":
    main()
