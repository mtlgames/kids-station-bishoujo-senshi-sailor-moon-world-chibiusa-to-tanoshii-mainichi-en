"""Phase 6 check: everything is translated, reviewed and redrawn. Exit 0 only if every step passes.

    python -X utf8 tools/translated.py

Steps, side by side: every line has English that passes the lint (batches.py check, lint), every line fits its box
(boxcheck.py), every batch and every story chapter has a review verdict ok or fixed on its current text (qa_gate.py), every
picture of docs/re/graphics.tsv is redrawn or listed in gfx/keep.tsv (gfx.py check).
"""
import subprocess
import sys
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
    "pictures": ["tools/gfx.py", "check"],
}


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
    main()
