"""Independent review of the translation by the review agent (docs/decisions.md D8), several jobs side by side.

    python -X utf8 tools/review.py batch [bNNN .. movies]   one report per batch: work/qa/review/bNNN.md
    python -X utf8 tools/review.py story [CHAPTER ..]       one report per chapter: work/qa/story/reports/NAME.md
    python -X utf8 tools/review.py batch|story verdicts     record the reports' verdicts for the gate (after the reviews)

Without names: every batch (and the movie captions, "movies") or chapter. The input files are made here from script/ and
gfx/movies. A report that was written on the text of today is kept; --again redoes it.
"""
import contextlib
import io
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
SPEC = "claude:claude-opus-5-6:high"
WORKERS = 8  # each job only waits a few minutes for a remote model; the computer has little to do
FOLDER = {"batch": "work/qa/review", "story": "work/qa/story"}
REFERENCES = ("glossary.md", "docs/style-reference.md", "docs/synopsis.md", "docs/wordgames.md")
FACTS = """The game is for small children (3 to 6) and speaks to them all the time. Text limits: 2 lines of about 35
narrow letters, breaks are placed by hand (\\n), so a suggested EN must fit that. Icons such as [circle] are buttons.
Where the voice actor's sentence is cut over two boxes, each box is an entry of its own.
Every line is voiced in Japanese; the English is read as a subtitle.
Report only real defects. An empty list is a good result. Do not suggest a change that is only another way to say it."""


def source(kind, name):
    """The file a review reads."""
    return ROOT / FOLDER[kind] / (f"{name}.pairs.txt" if kind == "batch" else f"chapters/{name}.txt")


def make(kind, folder):
    """Today's review files, written to `folder`: {name: path}."""
    folder.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        if kind == "story":
            if batches.chapters(ROOT / "docs/synopsis.md", folder):
                sys.exit("batches.py chapters: a line is in no chapter")
            return {p.stem: p for p in sorted(folder.glob("*.txt"))}
        out = {}
        for name in sorted(p.stem for p in batches.existing()):
            out[name] = folder / f"{name}.pairs.txt"
            batches.pairs([name], out[name])
    out["movies"] = folder / "movies.pairs.txt"
    subprocess.run([sys.executable, "-X", "utf8", ROOT / "tools/movies.py", "pairs", out["movies"]], check=True)
    return out


def report(kind, name):
    return ROOT / FOLDER[kind] / (f"{name}.md" if kind == "batch" else f"reports/{name}.md")


def verdicts(kind, made):
    """Record each report's own verdict for qa_gate.py; a report written on another text than today's is refused."""
    old = [n for n, p in made.items() if not report(kind, n).with_suffix(".input").exists()
           or report(kind, n).with_suffix(".input").read_bytes() != p.read_bytes()]
    if old:
        print(f"{kind}: review these again first: {' '.join(old)}")
        return 1
    gate, folder = [sys.executable, "-X", "utf8", Path(SKILL) / "scripts/qa_gate.py"], ROOT / FOLDER[kind]
    where, pattern = (folder, "*.pairs.txt") if kind == "batch" else (folder / "chapters", "*.txt")
    subprocess.run([*gate, "init", folder / "manifest.tsv", where, "--glob", pattern], cwd=ROOT, check=True)
    for name in made:
        out = folder / "verdicts" / f"{source(kind, name).stem}.tsv"
        subprocess.run([*gate, "verdict", report(kind, name), out], cwd=ROOT, check=True)
    return subprocess.run([*gate, "check", folder / "manifest.tsv", folder / "verdicts"], cwd=ROOT).returncode


def job(kind, name):
    path, out = source(kind, name), report(kind, name)
    brief = ROOT / ("docs/reviewer-brief.md" if kind == "batch" else "docs/story-reviewer-brief.md")
    text = path.read_text(encoding="utf-8")
    kept = out.with_suffix(".input")  # the text the report was written on
    if "--again" not in sys.argv and out.exists() and kept.exists() and kept.read_text(encoding="utf-8") == text:
        return name, "kept"
    prompt = "\n\n".join([brief.read_text(encoding="utf-8").replace("<Game title>", "Sailor Moon World")
                          .replace("`<target language>`", "English"), "# This game\n" + FACTS]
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
    if not args or args[0] not in FOLDER:
        sys.exit(__doc__)
    kind = args[0]
    (ROOT / FOLDER[kind] / "reports").mkdir(parents=True, exist_ok=True)
    made = make(kind, ROOT / "work/qa/fresh" / kind)
    names = args[1:] or list(made)
    if names == ["verdicts"]:
        sys.exit(verdicts(kind, made))
    for name in names:
        if name not in made:
            sys.exit(f"no {kind} {name}: {', '.join(made)}")
        source(kind, name).parent.mkdir(parents=True, exist_ok=True)
        if not source(kind, name).exists() or source(kind, name).read_bytes() != made[name].read_bytes():
            shutil.copyfile(made[name], source(kind, name))
    bad = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, state in pool.map(lambda n: job(kind, n), names):
            print(f"{name}: {state}", flush=True)
            bad += state.startswith("FAILED")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
