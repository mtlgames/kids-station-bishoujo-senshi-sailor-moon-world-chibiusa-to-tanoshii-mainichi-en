"""Test disc: the original game with its archives grown and moved to the end of the disc (build/moved.cue).

    python -X utf8 tools/recon/moved.py && python -X utf8 tools/debug/check.py build/moved.cue

Every entry of EVE_M.EVP and MINI.CHM is a sector longer and so starts later; the other archives and the font grow at
the end. The old sectors are zeros, so a file the game finds by a fixed sector number instead of its name fails to load.
debug/check.py leaves its states in work/states: run it without an image afterwards to get the original's back.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import archive  # noqa: E402
import disc  # noqa: E402
import unpack  # noqa: E402

TREE = unpack.DISC / "tree"


def main():
    unpack.unpack()
    out = {}
    for name in ("DATA/EVE_M.EVP", "DATA/MINI.CHM"):
        a = archive.Archive((TREE / name).read_bytes())
        for slot, blob in a.items():
            a[slot] = blob + bytes(0x800)
        out[name] = a.dump()
    for name in ("DATA/OP.CHM", "DATA/K_PAK.CHM", "M_CRD.CHM", "KEIKOKU.DVE", "DATA/HMKKNJ.DAT", "DATA/EVE_000.EVE",
                 "DATA/EVE_201.EVE"):
        out[name] = (TREE / name).read_bytes() + bytes(0x800)
    (ROOT / "build").mkdir(exist_ok=True)
    image = disc.build(ROOT / "build/moved.cue", out)
    old = disc.listing(next((ROOT / "rom").glob("*.bin")))
    for path, (lba, size) in sorted(disc.listing(image).items(), key=lambda kv: kv[1]):
        if (lba, size) != old[path]:
            print(f"{path}: sector {old[path][0]} -> {lba}, {old[path][1]} -> {size} bytes")


if __name__ == "__main__":
    main()
