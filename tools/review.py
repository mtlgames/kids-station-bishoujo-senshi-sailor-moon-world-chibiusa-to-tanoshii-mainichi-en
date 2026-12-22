"""Independent review of the translation by the review agent (docs/decisions.md D8), several jobs side by side.

    python -X utf8 tools/review.py batch [bNNN ..]       one report per batch: work/qa/review/bNNN.md
    python -X utf8 tools/review.py story [CHAPTER ..]    one report per chapter: work/qa/story/reports/NAME.md

Without names: every batch or chapter. A report that exists and is newer than its input is kept; --again redoes it.
Input files come from `batches.py pairs` (made here) and `batches.py chapters` (run it first).
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
SPEC = "antigravity:gemini-4-neon-high"
WORKERS = 9  # each job only waits about 3 minutes for a remote model; the computer has little to do
REFERENCES = ("glossary.md", "docs/style-reference.md", "docs/synopsis.md", "docs/wordgames.md")
FACTS = """The game is for small children (3 to 6) and speaks to them all the time. Text limits: 2 lines of about 35
narrow letters, breaks are placed by hand (\\n), so a suggested EN must fit that. Icons such as [circle] are buttons.
Where the voice actor's sentence is cut over two boxes, each box is an entry of its own.
Every line is voiced in Japanese; the English is read as a subtitle.
Report only real defects. An empty list is a good result. Do not suggest a change that is only another way to say it."""


def job(kind, name):
    if kind == "batch":
        source, out = ROOT / f"work/qa/review/{name}.pairs.txt", ROOT / f"work/qa/review/{name}.md"
        subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/batches.py", "pairs", name, "--out", source],
                       check=True, stdout=subprocess.DEVNULL)
        brief = ROOT / "docs/reviewer-brief.md"
    else:
        source, out = ROOT / f"work/qa/story/chapters/{name}.txt", ROOT / f"work/qa/story/reports/{name}.md"
        brief = ROOT / "docs/story-reviewer-brief.md"
    text = source.read_text(encoding="utf-8")
    kept = out.with_suffix(".input")  # the text the report was written on
    if "--again" not in sys.argv and out.exists() and kept.exists() and kept.read_text(encoding="utf-8") == text:
        return name, "kept"
    prompt = "\n\n".join([brief.read_text(encoding="utf-8").replace("<Game title>", "Sailor Moon World")
                          .replace("`<target language>`", "English"),"# This game\n" + FACTS]
                         + [f"# {r}\n" + (ROOT / r).read_text(encoding="utf-8") for r in REFERENCES]
                         + [f"# The {'pairs' if kind == 'batch' else 'chapter'} file: {name}\n" + text])
    r = subprocess.run([sys.executable, "-X", "utf8", Path(SKILL) / "scripts/review_agent.py", SPEC, "--out", out],
                       input=prompt.encode("utf-8"), cwd=ROOT, capture_output=True)
    if r.returncode:
        return name, "FAILED " + r.stderr.decode("utf-8", "replace").strip()[-300:]
    kept.write_text(text, encoding="utf-8", newline="\n")
    return name, "written"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args or args[0] not in ("batch", "story"):
        sys.exit(__doc__)
    kind, names = args[0], args[1:]
    if not names:
        names = sorted(p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")) if kind == "batch" else \
            sorted(p.stem for p in (ROOT / "work/qa/story/chapters").glob("*.txt"))
    (ROOT / ("work/qa/review" if kind == "batch" else "work/qa/story/reports")).mkdir(parents=True, exist_ok=True)
    bad = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, state in pool.map(lambda n: job(kind, n), names):
            print(f"{name}: {state}", flush=True)
            bad += state.startswith("FAILED")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
