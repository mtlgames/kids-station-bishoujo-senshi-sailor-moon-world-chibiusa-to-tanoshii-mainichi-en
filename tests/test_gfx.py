"""tools/gfx.py on made-up pictures (no disc needed): clearing stays inside its rectangle, text that doesn't fit is refused."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import gfx  # noqa: E402

PAPER, INK, FRAME = (200, 120, 120, 255), (120, 56, 56, 255), (80, 40, 40, 255)


def plate(w=80, h=30):
    """A plain plate with a frame and a letter-like block of ink at 30..49, 10..19."""
    im = np.zeros((h, w, 4), "int32")
    im[:] = FRAME
    im[3:-3, 3:-3] = PAPER
    im[10:20, 30:50] = INK
    return im


@pytest.mark.parametrize("step", ["rows:28,8,24,14", "cols:28,8,24,14", "fill:28,8,24,14", "flat:28,8,24,14",
                                  "mask:28,8,24,14:783838:1"])
def test_clear_takes_the_ink_and_nothing_else(step):
    before = plate()
    after = np.array(gfx.clear(before.copy(), step))
    assert np.abs(after[10:20, 30:50, :3] - np.array(PAPER[:3])).max() < 12  # paper, give or take its grain
    outside = np.ones(before.shape[:2], bool)
    outside[8:22, 28:52] = False
    assert (after[outside] == before[outside]).all()


def test_paper_has_the_grain_of_its_sides_and_no_streaks():
    draw = np.random.default_rng(1)
    im = np.zeros((30, 120, 4), "int32")
    im[..., 3] = 255
    im[..., :3] = 120 + draw.normal(0, 6, (30, 120, 1))
    im[5:25, 30:90, :3] = 0
    after = np.array(gfx.clear(im.copy(), "paper:30,5,60,20"))[5:25, 30:90, 0].astype(float)
    assert 4 < after.std() < 8 and after.mean(axis=1).std() < 2.5 and abs(after.mean() - 120) < 2
    with pytest.raises(gfx.Bad):
        gfx.clear(im.copy(), "paper:10,5,60,20")


def test_empty_is_transparent():
    assert not np.array(gfx.clear(plate(), "empty:28,8,24,14"))[8:22, 28:52].any()


@pytest.mark.parametrize("step", ["rows:70,8,24,14", "smudge:1,1,4,4"])
def test_bad_steps_are_refused(step):
    with pytest.raises(gfx.Bad):
        gfx.clear(plate(), step)


def row(box, text, size="14"):
    return dict(id="X/1.0", clear="-", box=box, size=size, style="plate", turn="0", text=text)


def test_text_is_drawn_inside_its_box():
    before = plate()
    after = np.array(gfx.put(before.copy(), row("5,5,70,20", "Back")))
    changed = (after != before).any(axis=2)
    assert changed.any()
    changed[5:25, 5:75] = False
    assert not changed.any()


def test_drawn_buttons_carry_the_glossary_names():
    names = gfx.binding("# G\n## Stories (menu cards)\n- おかいもの Shopping; おまけ Bonus (spoken: Extra).\n"
                        "## Buttons drawn as pictures (x)\n- にがさない Don't Let Go; にがす Let Go; NEW.\n- 花: ひまわり Sunflower.\n")
    assert names == {"おかいもの": "Shopping", "おまけ": "Bonus", "にがさない": "Don't Let Go", "にがす": "Let Go",
                     "ひまわり": "Sunflower"}
    rows = [{"id": "A", "jp": "にがさない"}, {"id": "B", "jp": "おか いもの"}, {"id": "C", "jp": "ほか"}]
    drawn = {"A": [row("1,1,9,9", "No escape!")], "B": [row("1,1,9,9", "Shop\\nping")], "C": [row("1,1,9,9", "Else")]}
    assert [p.split(":")[0] for p in gfx.misnamed(rows, drawn, names)] == ["A"]


def test_text_too_long_is_refused():
    with pytest.raises(gfx.Bad):
        gfx.put(plate(), row("5,5,30,20", "A much longer label"))
