"""Phase 6 check: everything is translated, reviewed and redrawn. Exit 0 only if every step passes.

    python -X utf8 tools/translated.py

Steps, side by side: every line has English that passes the lint (batches.py check, lint), every line fits its box
(boxcheck.py), every batch and every story chapter has a review verdict ok or fixed on its current text (qa_gate.py; the
reviewed files are made again from script/ and gfx/movies and must be the same), every picture of docs/re/graphics.tsv is
redrawn or listed in gfx/keep.tsv (gfx.py check), every movie's captions are in English or kept (movies.py check).

After a change of text, `python -X utf8 tools/translated.py stale` names the reviews to do again.
"""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parent.parent
GATE = str(Path(SKILL) / "scripts/qa_gate.py")
STEPS = {
    "lines": ["tools/batches.py", "check"],
    "lint": ["tools/batches.py", "lint"],
    "boxes": ["tools/boxcheck.py"],
    "batch reviews": [GATE, "check", "work/qa/review/manifest.tsv", "work/qa/review/verdicts"],
    "story reviews": [GATE, "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"],
    "reviewed text": ["tools/translated.py", "stale"],
    "pictures": ["tools/gfx.py", "check"],
    "movies": ["tools/movies.py", "check"],
}


def stale():
    """Reviewed files (named by review.py) that are not what script/ and gfx/movies give today, or are missing."""
    import review
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        for kind in ("batch", "story"):
            names = review.make(kind, Path(tmp) / kind)
            manifest = ROOT / review.FOLDER[kind] / "manifest.tsv"
            gated = {Path(line.split("\t")[1]).name for line in manifest.read_text(encoding="utf-8").splitlines() if line}
            for name, fresh in names.items():
                done = review.source(kind, name)
                if not done.exists() or done.read_bytes() != fresh.read_bytes():
                    bad.append(f"{kind} {name}: the reviewed text is not the current text")
                if done.name not in gated:
                    bad.append(f"{kind} {name}: not in {manifest.relative_to(ROOT).as_posix()}")
            print(f"{kind}: {len(names)} files compared")
    print("\n".join(bad))
    return 1 if bad else 0


def run(step):
    r = subprocess.run([sys.executable, "-X", "utf8", *STEPS[step]], cwd=ROOT, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    return step, r.returncode, r.stdout.rstrip()


def main():
    failed = []
    with ThreadPoolExecutor(len(STEPS)) as pool:
        for step, code, out in pool.map(run, STEPS):
            print(f"== {step}: exit {code}\n{out[-1500:]}", flush=True)
            if code:
                failed.append(step)
    if failed:
        sys.exit("not done: " + ", ".join(failed))
    print("translated: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["stale"]:
        sys.exit(stale())
    main()
