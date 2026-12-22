"""Unpack the original disc into work/disc/tree (+ layout.xml) with dumpsxiso, once.

    python -X utf8 tools/unpack.py [--force]

The path given to dumpsxiso is relative: it is written verbatim into layout.xml (platform-ps1.md, Disc rebuild).
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT / "work/disc"
MARK = DISC / "tree/SLPS_033.17"


def unpack(force=False):
    if MARK.is_file() and (DISC / "layout.xml").is_file() and not force:
        return
    cue = next((ROOT / "rom").glob("*.cue"))
    exe = next((ROOT / "tools/mkpsxiso").rglob("dumpsxiso*"))
    DISC.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(exe), "-x", "work/disc/tree", "-s", "work/disc/layout.xml", str(cue)], cwd=ROOT,
                       capture_output=True, text=True, errors="replace")
    if r.returncode or not MARK.is_file():
        sys.exit(f"dumpsxiso failed ({r.returncode}):\n{r.stdout[-800:]}{r.stderr[-800:]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    unpack(ap.parse_args().force)
    print(f"disc unpacked in {DISC / 'tree'}")


if __name__ == "__main__":
    main()
