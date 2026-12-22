"""tools/dve.py on made-up images (no disc needed): decode(encode(x)) gives x back, damaged data is refused."""
import random
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import dve  # noqa: E402


def picture(bpp, packed, w=64, h=40, busy=False):
    rng = random.Random(bpp * 10 + packed + busy)
    top = 16 if bpp == 4 else 256
    rows = [bytes(rng.randrange(top) if busy else (x // 9 + y // 7) % top for x in range(w)) for y in range(h)]
    head = dict(packed=packed, w=w, h=h, bpp=bpp, colours=top, palettes=1, flag=0 if bpp == 4 else 4, last=0x100)
    return head, tuple(rng.randrange(0x8000) for _ in range(top)), rows


@pytest.mark.parametrize("bpp", [4, 8])
@pytest.mark.parametrize("packed", [True, False])
@pytest.mark.parametrize("busy", [True, False])
def test_roundtrip(bpp, packed, busy):
    head, palette, rows = picture(bpp, packed, busy=busy)
    blob = dve.encode(head, palette, rows)
    got_head, got_palette, got_rows, end = dve.decode(blob)
    assert (got_head, got_palette, got_rows, end) == (head, palette, rows, len(blob))


def test_flat_image_is_small():
    head, palette, _ = picture(8, True)
    assert len(dve.encode(head, palette, [bytes(64)] * 40)) < 16 + 512 + 60


def test_cut_short():
    head, palette, rows = picture(8, True)
    with pytest.raises(dve.Bad):
        dve.decode(dve.encode(head, palette, rows)[:-3])
