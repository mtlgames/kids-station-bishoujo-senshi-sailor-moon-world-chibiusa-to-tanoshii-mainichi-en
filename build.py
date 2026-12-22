"""Build the English disc: build/sailor_moon_world_en.cue (+ .bin).

    python -X utf8 build.py              the translated disc
    python -X utf8 build.py --identity   prove the tool chain: every archive taken apart and put together again, the
                                         disc rebuilt from the results, compared with the dump's SHA-1 (exit 1 if not equal)

The dump in rom/ is checked against rom.sha1 first. Close any emulator that has the image open.
"""
import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import archive  # noqa: E402
import check_rom  # noqa: E402
import disc  # noqa: E402
import gametext  # noqa: E402
import movies  # noqa: E402
import pictures  # noqa: E402
import unpack  # noqa: E402

OUT = ROOT / "build/sailor_moon_world_en.cue"
ARCHIVES = ["DATA/EVE_M.EVP", "DATA/MINI.CHM", "DATA/OP.CHM", "DATA/K_PAK.CHM", "M_CRD.CHM"]


def sha1(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def repacked():
    """Every archive, and every archive inside one, rebuilt from its entries."""
    out = {}
    for name in ARCHIVES:
        outer = archive.Archive((unpack.DISC / "tree" / name).read_bytes())
        for slot, blob in outer.items():
            inner = archive.nested(blob)
            if inner:
                outer.slots[slot] = inner.dump()
        out[name] = outer.dump()
    return out


def identity():
    """Rebuild the disc from repacked archives in work/identity. True if it equals the dump."""
    unpack.unpack()
    image = disc.build(ROOT / "work/identity/identity.cue", repacked())
    want = next(line.split()[0] for line in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
                if line.endswith(".bin"))
    got = sha1(image)
    if got == want:
        shutil.rmtree(image.parent)  # 700 MB; a wrong one stays for a look
    print(f"identity: {'ok' if got == want else 'DIFFERENT'}, sha1 {got}, expected {want}")
    return got == want


def changes():
    """The translated files: path on the disc -> bytes."""
    out = gametext.changes()
    out |= pictures.changes()
    out |= movies.changes(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    a = ap.parse_args()
    check_rom.check()
    if a.identity:
        sys.exit(0 if identity() else 1)
    unpack.unpack()
    OUT.parent.mkdir(exist_ok=True)
    last = OUT.with_suffix(".bin")
    before = (sha1(last), last.stat()) if last.exists() else None
    image = disc.build(OUT, changes())
    now = sha1(image)
    if before and before[0] == now:  # the same disc keeps its date: tools/qa.py asks which shots are newer than it
        os.utime(image, ns=(before[1].st_atime_ns, before[1].st_mtime_ns))
    print(f"{OUT.relative_to(ROOT)}: sha1 of the .bin {now}{' (unchanged)' if before and before[0] == now else ''}")


if __name__ == "__main__":
    main()
