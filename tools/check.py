"""One-command check: every test plus the translation lint. The pre-commit hook runs this.

    python -X utf8 tools/check.py

The steps don't depend on each other, so they run at the same time; every step always runs to its end, its output
is printed whole, and any failure makes the exit code 1. Steps whose inputs don't exist yet (no translation
batches) are skipped with a note, so the check stays green through the early phases.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def steps():
    yield "rom", PY + ["tools/check_rom.py"]
    for path in sorted((ROOT / "tests").glob("test_*.py")):  # a process each; they share no output folder
        yield path.stem, PY + ["-m", "pytest", "-q", "-p", "no:cacheprovider", f"tests/{path.name}"]
    if (ROOT / "tools/batches.py").is_file() and (ROOT / "work/tl").is_dir():
        yield "batches", PY + ["tools/batches.py", "check"]
    else:
        print("== batches: skipped, no translation batches yet")


def run(step):
    label, cmd = step
    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                       errors="replace")
    return label, r.returncode, r.stdout


def main():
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
