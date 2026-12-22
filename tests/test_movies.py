"""tools/movies.py: the caption table is refused when a movie, a text or a frame range is missing or wrong."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import movies  # noqa: E402

VALUES = ["MK_02", "34", "96", "voice", "Sailor Mercury", "10,184,300,42", "voice", "-", "3,4", "メイク・アップ！", "Make Up!", "call"]
GOOD = dict(zip(movies.FIELDS, VALUES, strict=True))
KEPT = dict(GOOD, movie="OP_00", kind="kept", who="-", box="0,0,320,240", look="-", fade="-", en="-", note="logo")
FRAMES = {"MK_02": 210, "OP_00": 1530}


def test_a_full_table_passes():
    assert movies.problems([GOOD, KEPT], FRAMES) == []


@pytest.mark.parametrize("change, problem", [
    ({"en": ""}, "empty"), ({"en": "-"}, "no English"), ({"en": "Make Up\U0001f319"}, "font lacks"), ({"last": "300"}, "frames"),
    ({"last": "40"}, "only 7 frames"), ({"en": "Make Up! " * 9}, "does not fit"), ({"who": "-"}, "speaker"),
    ({"box": "30,220,300,34"}, "leaves the picture"), ({"kind": "song"}, "unknown"), ({"look": "big"}, "unknown look"),
    ({"kind": "lettering"}, "needs a cover"), ({"cover": "10,32,20,30,40"}, "whole strips"), ({"cover": "OP_00"}, "cover"),
    ({"fade": "40,40"}, "fade")])
def test_problems(change, problem):
    bad = movies.problems([dict(GOOD, **change), KEPT], FRAMES)
    assert any(problem in b for b in bad), bad


def test_a_movie_without_a_row():
    assert movies.problems([GOOD], FRAMES) == ["OP_00: no row in captions.tsv"]


def test_captions_do_not_overlap():
    assert any("overlaps" in b for b in movies.problems([GOOD, dict(GOOD, first="90", last="120"), KEPT], FRAMES))
