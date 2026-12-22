"""The build chain: archives and the whole disc come back byte-identical, and a changed file changes only its own sectors."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import archive  # noqa: E402
import build  # noqa: E402
import disc  # noqa: E402
import unpack  # noqa: E402

DUMP = next((ROOT / "rom").glob("*.bin"))


@pytest.fixture(scope="module")
def tree():
    unpack.unpack()
    return unpack.DISC / "tree"


def test_disc_is_identical():
    assert build.identity()


def test_archives_are_identical(tree):
    inner = 0
    for name in build.ARCHIVES:
        data = (tree / name).read_bytes()
        outer = archive.Archive(data)
        assert outer.dump() == data, name
        for slot, blob in outer.items():
            pack = archive.nested(blob)
            if pack:
                inner += 1
                assert pack.dump() == blob, f"{name} entry {slot}"
    assert inner == 123  # 231 entries of MINI.CHM less 108 single images


def test_changed_entry_moves_the_later_ones(tree):
    a = archive.Archive((tree / "DATA/EVE_M.EVP").read_bytes())
    before = dict(a.items())
    a[1] = before[1] + b"x"
    b = archive.Archive(a.dump())
    after = dict(b.items())
    assert after.pop(1) == before.pop(1) + b"x" + bytes(0x7FF)
    assert after == before


def test_changed_files_touch_only_their_own_sectors(tree):
    """One file grows and moves, one shrinks, one keeps its size: all other sectors stay as on the dump."""
    old = disc.listing(DUMP)
    grown = (tree / "DATA/EVE_M.EVP").read_bytes() + b"GROWN".ljust(0x800, b"\0")
    shorter = (tree / "DATA/OP.CHM").read_bytes()[:-0x1000]
    same = b"SAME" + (tree / "M_CRD.CHM").read_bytes()[4:]
    want = {"DATA/EVE_M.EVP": grown, "DATA/OP.CHM": shorter, "M_CRD.CHM": same}
    image = disc.build(ROOT / "work/test_build/changed.cue", want)
    try:
        new = disc.listing(image)
        assert image.stat().st_size == DUMP.stat().st_size
        assert new.keys() == old.keys()
        assert new["DATA/EVE_M.EVP"][0] == old[disc.FILLER][0]
        for path, blob in want.items():
            assert disc.read(image, path) == blob, path
        for path in old.keys() - want.keys() - {disc.FILLER}:
            assert new[path] == old[path], path
        allowed = set(range(16, min(lba for lba, _ in old.values())))  # volume descriptor, path tables, directories
        for path in want:
            for lba, size in (old[path], new[path]):
                allowed |= set(range(lba, lba + disc.sectors(size)))
        # the filler's last sector carries the end-of-file mark, wherever the filler ends
        allowed.add(old[disc.FILLER][0] + disc.sectors(old[disc.FILLER][1]) - 1)
        assert set(disc.changed_sectors(DUMP, image)) <= allowed
    finally:
        image.unlink()


def test_bad_changes_are_refused(tree):
    with pytest.raises(ValueError, match="not on the disc"):
        disc.build(ROOT / "work/test_build/bad.cue", {"DATA/NOPE.BIN": b"x"})
    with pytest.raises(ValueError, match="keep its size"):
        disc.build(ROOT / "work/test_build/bad.cue", {"MOVIE/MK_00.STR": b"x"})
    with pytest.raises(ValueError, match="more than the filler"):
        disc.build(ROOT / "work/test_build/bad.cue", {"DATA/OP.CHM": bytes(13500 * 0x800)})
