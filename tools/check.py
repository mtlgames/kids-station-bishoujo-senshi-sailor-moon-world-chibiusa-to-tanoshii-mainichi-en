"""One-command check: the ROM hash, every test, the text, box, picture and caption lints. The pre-commit hook runs this.

    python -X utf8 tools/check.py

tests/test_changes.py is the proof of the insertion: it builds the disc and compares it with the dump (only the intended
files, and in them only the intended entries, lines and code), so a green check means the sources make a sound disc.
What it can't see is the screen: pictures and text are looked at in the emulator (phase 8).

The steps don't depend on each other, so they run at the same time; every step always runs to its end, its output
is printed whole, and any failure makes the exit code 1.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
LINTS = {"rom": ["check_rom.py"], "lines": ["batches.py", "lint"], "boxes": ["boxcheck.py"], "pictures": ["gfx.py", "check"],
         "movies": ["movies.py", "check"]}


def steps():
    for label, (tool, *args) in LINTS.items():
        if label == "boxes" and not (ROOT / "work/qa/shots").is_dir():
            print("== boxes: skipped, a fresh clone has no shots of the boxes (tools/marker.py, then boxcheck.py shots)")
            continue
        yield label, PY + [f"tools/{tool}", *args]
    for path in sorted((ROOT / "tests").glob("test_*.py")):  # a process each; they share no output folder
        yield path.stem, PY + ["-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{path.name}"]


def run(step):
    label, cmd = step
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       errors="replace")
    return label, r.returncode, r.stdout


def main():
    subprocess.run(PY + ["tools/unpack.py"], cwd=ROOT, check=True)  # once, before the steps that read the disc's files
    todo = list(steps())
    failed = []
    with ThreadPoolExecutor(len(todo)) as pool:
        for label, code, out in pool.map(run, todo):
            print(f"== {label}: exit {code}\n{out.rstrip()}", flush=True)
            if code:
                failed.append(label)
    if failed:
        sys.exit("check failed: " + ", ".join(failed))
    print("check: ok")


if __name__ == "__main__":
    main()
