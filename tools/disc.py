"""Write a disc image from the unpacked original (work/disc, tools/unpack.py) plus changed files, with mkpsxiso.

    disc.build(Path("build/game.cue"), {"DATA/EVE_M.EVP": data})        -> the .bin's path

Every file nobody changed keeps its sectors, so the patch stays small and savestates of unchanged scenes stay valid:
- a changed file that still fits its old sectors stays where it is;
- a bigger one moves to the filler at the end of the disc (ZZZ3M.DMY: 13,500 sectors of zeros that no code names),
  which shrinks by as much; its old place becomes dummy sectors.
The game opens files by name, so they may move (docs/re/disc.md). The pristine tree in work/disc is never written to.
"""
import os
import shutil
import struct
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import unpack

ROOT = Path(__file__).resolve().parents[1]
FILLER = "ZZZ3M.DMY"
RAW, DATA, HEAD = 2352, 2048, 24  # MODE2/2352: 24 bytes of sync, header and subheader before the data


def sectors(size):
    return -(-size // DATA)


def layout(xml, sizes, changes):
    """The project tree for `changes` (path -> size); `sizes` holds the original sizes. Sources are set by build()."""
    tree = ET.fromstring(xml)
    root = tree.find("track/directory_tree")
    left = dict(changes)
    moved = []

    def visit(node, prefix):
        for child in list(node):
            path = prefix + child.get("name", "")
            if child.tag == "dir":
                visit(child, path + "/")
            elif child.tag == "file" and path in left:
                size = left.pop(path)
                if child.get("type") != "data" and size != sizes[path]:
                    raise ValueError(f"{path}: a voice or movie file must keep its size")
                if child.get("type") != "data":
                    continue
                old, new = sectors(sizes[path]), sectors(size)
                at = list(node).index(child)
                if new > old:
                    node.remove(child)
                    node.insert(at, ET.Element("dummy", sectors=str(old), type="0"))
                    moved.append((prefix, child, new))
                elif new < old:
                    node.insert(at + 1, ET.Element("dummy", sectors=str(old - new), type="0"))

    visit(root, "")
    if left:
        raise ValueError(f"not on the disc: {', '.join(left)}")
    at = next(i for i, child in enumerate(root) if child.get("name") == FILLER)
    for prefix, child, _ in moved:
        parent = root
        for name in prefix.split("/")[:-1]:
            holder = ET.Element("dir", name=name)
            if parent is root:
                root.insert(at, holder)
                at += 1
            else:
                parent.append(holder)
            parent = holder
        if parent is root:
            root.insert(at, child)
            at += 1
        else:
            parent.append(child)
    room = sectors(sizes[FILLER]) - sum(new for *_, new in moved)
    if room < 1:
        raise ValueError(f"the grown files need {1 - room} sectors more than the filler has")
    return tree, room


def build(cue, changes):
    unpack.unpack()
    disc = unpack.DISC
    sizes = {p.relative_to(disc / "tree").as_posix(): p.stat().st_size for p in (disc / "tree").rglob("*") if p.is_file()}
    if FILLER in changes:
        raise ValueError(f"{FILLER} is the room for grown files")
    tree, room = layout((disc / "layout.xml").read_text(encoding="utf-8"), sizes, {k: len(v) for k, v in changes.items()})
    files = dict(changes)
    if room != sectors(sizes[FILLER]):
        files[FILLER] = bytes(room * DATA)

    cue = Path(cue).resolve()
    stage = cue.with_suffix(".files")  # the changed files and the layout, kept for a look at what went in
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    pristine = Path(os.path.relpath(disc / "tree", stage)).as_posix()  # paths in the XML count from its own folder
    tree.find("track/license").set("file", f"{pristine}/license_data.dat")
    top = tree.find("track/directory_tree")
    top.set("source", pristine)

    def sources(node, prefix):
        for child in node:
            path = prefix + child.get("name", "")
            if child.tag == "dir":
                sources(child, path + "/")
            elif child.tag == "file":
                child.set("source", path if path in files else f"{pristine}/{path}")

    sources(top, "")
    for path, blob in files.items():
        (stage / path).parent.mkdir(parents=True, exist_ok=True)
        (stage / path).write_bytes(blob)
    ET.ElementTree(tree).write(stage / "layout.xml", encoding="utf-8")

    image = cue.with_suffix(".bin")
    exe = next((ROOT / "tools/mkpsxiso").rglob("mkpsxiso.exe" if os.name == "nt" else "mkpsxiso"))
    r = subprocess.run([str(exe), "-y", "-q", "-o", str(image), "-c", str(cue), str(stage / "layout.xml")],
                       capture_output=True, text=True, errors="replace")
    if r.returncode or not image.is_file():
        raise RuntimeError(f"mkpsxiso failed ({r.returncode}):\n{r.stdout[-800:]}{r.stderr[-800:]}")
    return image


def listing(image):
    """{path: (first sector, size in bytes)} from the image's own directory records."""
    out = {}
    with open(image, "rb") as f:
        def read(lba, size):
            data = b""
            for n in range(sectors(size)):
                f.seek((lba + n) * RAW + HEAD)
                data += f.read(DATA)
            return data

        def walk(lba, size, prefix):
            data = read(lba, size)
            for start in range(0, len(data), DATA):
                at = start
                while at < start + DATA and data[at]:
                    where, length = struct.unpack_from("<I4xI", data, at + 2)
                    name = data[at + 33:at + 33 + data[at + 32]]
                    if name not in (b"\0", b"\1"):
                        path = prefix + name.decode("ascii").split(";")[0]
                        if data[at + 25] & 2:
                            walk(where, length, path + "/")
                        else:
                            out[path] = where, length
                    at += data[at]

        walk(*struct.unpack_from("<I4xI", read(16, DATA), 156 + 2), "")
    return out


def read(image, path):
    """One data file's bytes out of an image."""
    lba, size = listing(image)[path]
    with open(image, "rb") as f:
        f.seek(lba * RAW)
        raw = f.read(sectors(size) * RAW)
    return b"".join(raw[at + HEAD:at + HEAD + DATA] for at in range(0, len(raw), RAW))[:size]


def changed_sectors(a, b):
    """Sector numbers that differ between two images of the same size."""
    out, lba, step = [], 0, 4096
    with open(a, "rb") as fa, open(b, "rb") as fb:
        while True:
            x, y = fa.read(RAW * step), fb.read(RAW * step)
            if len(x) != len(y):
                raise ValueError("the images differ in size")
            if not x:
                return out
            if x != y:
                out += [lba + n for n in range(len(x) // RAW) if x[n * RAW:(n + 1) * RAW] != y[n * RAW:(n + 1) * RAW]]
            lba += step
