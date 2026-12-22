"""The English pictures of tools/gfx.py put into the game's archives: changes() for build.py.

Apart from gfx.py, whose own bytes are part of its cache's key. A picture keeps its size on screen and its colours, but
its packed bytes may be more than the original's; the archives grow, and the buffers below say how far.
"""
import archive
import gfx
import images
import tints

# Buffers the game allocates for a file it loads in one piece (docs/re/disc.md, "Load buffers")
WHOLE = {"OP": 0x37000, "K_PAK": 0x8000, "M_CRD": 0x4E000, "KEIKOKU": 0x4000}
FACES, FACE_ROOM, ENTRY_ROOM = range(120, 165), 0x7800, 0x64000  # entries of MINI.CHM are loaded one by one


class Bad(ValueError):
    pass


def spot(name):
    """MINI/209.12 -> ("MINI", 209, 12)."""
    pack, where = name.split("/")
    slot, part = where.split(".")
    return pack, int(slot), int(part)


def packed(pack, slots):
    """The archive with the pictures {slot: {part: DVE bytes}} in it."""
    if pack == "KEIKOKU":
        return slots[0][0]
    outer = archive.Archive(images.blob(pack))
    for slot, parts in slots.items():
        inner = archive.nested(outer[slot])
        if inner:
            for part, data in parts.items():
                inner[part] = data
            outer[slot] = inner.dump()
        else:
            outer[slot] = parts[0]
        limit = FACE_ROOM if slot in FACES else ENTRY_ROOM
        if pack == "MINI" and len(outer[slot]) > limit:
            raise Bad(f"MINI entry {slot}: {len(outer[slot]):#x} bytes, the game's buffer takes {limit:#x}")
    return outer.dump()


def changes(pictures=None):
    """The changed files of the disc: path -> bytes. pictures: name -> DVE bytes, all English and tinted ones by default."""
    todo, out = {}, {}
    if pictures is None:
        english = gfx.english()
        pictures = english | tints.pictures(english)
    for name, data in pictures.items():
        pack, slot, part = spot(name)
        todo.setdefault(pack, {}).setdefault(slot, {})[part] = data
    for pack, slots in todo.items():
        blob = packed(pack, slots)
        if pack in WHOLE and len(blob) > WHOLE[pack]:
            raise Bad(f"{images.FILES[pack]}: {len(blob):#x} bytes, the game's buffer takes {WHOLE[pack]:#x}")
        out[images.FILES[pack]] = blob
    return out
