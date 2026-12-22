"""List or unpack the game's (offset, size) archives: CHM, EVP. Recon only.

    python -X utf8 tools/recon/packs.py FILE [--out DIR]

The header is u32 pairs (offset, size) up to the first entry's offset; a pair may be empty (size 0).
"""
import argparse
import struct
from pathlib import Path


def entries(data):
    first = struct.unpack_from("<I", data, 0)[0]
    if not 8 <= first <= len(data) or first % 4:
        return []
    out = []
    for pos in range(0, first - 7, 8):
        off, size = struct.unpack_from("<II", data, pos)
        if off + size > len(data):
            return []
        if size:
            out.append((pos // 8, off, size))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--out")
    args = ap.parse_args()
    data = Path(args.file).read_bytes()
    found = entries(data)
    print(f"{args.file}: {len(data):#x} bytes, {len(found)} entries")
    for index, off, size in found:
        head = data[off:off + 16]
        inner = len(entries(data[off:off + size]))
        print(f"{index:4d} {off:08x} {size:08x} {head.hex(' ')} inner={inner}")
        if args.out:
            Path(args.out).mkdir(parents=True, exist_ok=True)
            (Path(args.out) / f"{index:03d}.bin").write_bytes(data[off:off + size])


if __name__ == "__main__":
    main()
