"""What MINI.CHM's entries are made of: each part's kind (DVE image or the first bytes of anything else). Recon only.

    python -X utf8 tools/recon/parts.py work/disc/tree/DATA/MINI.CHM
"""
import struct
import sys
from collections import Counter
from pathlib import Path

from packs import entries


def kind(blob):
    return blob[:4].decode("latin1") if blob[:3] == b"DVE" else blob[:8].hex(" ")


def main():
    data = Path(sys.argv[1]).read_bytes()
    kinds, odd = Counter(), []
    for index, off, size in entries(data):
        blob = data[off:off + size]
        inner = entries(blob)
        for n, at, length in inner or [(0, 0, size)]:
            part = blob[at:at + length]
            k = kind(part)
            kinds[k if k.startswith("DVE") else "other"] += 1
            if not k.startswith("DVE"):
                odd.append((index, n, len(part), k))
        if inner:
            end = max(at + length for _, at, length in inner)
            assert end <= size
    print(dict(kinds))
    shapes = Counter(k[:5] for *_, k in odd)
    print("other parts by first two bytes:", shapes.most_common(12))
    for index, n, length, k in odd:
        print(f"{index:3d}.{n:<3d} {length:6d}  {k}")


if __name__ == "__main__":
    main()
