import sys

sys.path.insert(0, "gfx/gen")
from gb_common import arr


def plate(n, x, w):
    """rows: over every paper row of a plate (the outline's soft edge reaches the frame's), the frame untouched."""
    a = arr("MINI/" + n)
    top = bottom = a.shape[0] // 2
    paper = a[top, 10]
    while (a[top - 1, 10] == paper).all():
        top -= 1
    while (a[bottom + 1, 10] == paper).all():
        bottom += 1
    # one clean column of paper, repeated (flat: would take the frame's colour from the rows above and below)
    return ";".join(f"paste:MINI/{n}:10,{top},1,{bottom - top + 1}:{i},{top}" for i in range(x, x + w))
