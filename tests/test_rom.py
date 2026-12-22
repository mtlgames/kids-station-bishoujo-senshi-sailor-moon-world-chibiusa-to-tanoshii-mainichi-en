"""tools/check_rom.py accepts a matching file and refuses a missing or altered one.

The real dump itself is hashed by tools/check.py's "rom" step, not here, so it is read once per check.
"""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402


@pytest.fixture
def listing(tmp_path):
    rom = tmp_path / "game (disc 1).bin"
    rom.write_bytes(b"pristine")
    path = tmp_path / "rom.sha1"
    # ROOT / <absolute path> is the absolute path, so the listing can name files outside the repo.
    path.write_text(f"# comment\n{hashlib.sha1(b'pristine').hexdigest()}  {rom}\n", encoding="utf-8")
    return path, rom


def test_matching_dump_passes(listing):
    check_rom.check(listing[0])


def test_altered_dump_is_refused(listing):
    listing[1].write_bytes(b"patched!")
    with pytest.raises(SystemExit, match="expected"):
        check_rom.check(listing[0])


def test_missing_dump_is_refused(listing):
    listing[1].unlink()
    with pytest.raises(SystemExit, match="missing"):
        check_rom.check(listing[0])


def test_repo_lists_both_disc_files():
    text = (ROOT / "rom.sha1").read_text(encoding="utf-8")
    names = [line.split(None, 1)[1] for line in text.splitlines() if line.strip() and not line.startswith("#")]
    assert sorted(Path(n).suffix for n in names) == [".bin", ".cue"]
