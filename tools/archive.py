"""The game's (offset, size) archives, CHM and EVP: take apart, change entries, put together (docs/re/disc.md).

    a = Archive(data); a[201] = new_script; data = a.dump()

Entries lie back to back in slot order. Unchanged entries keep their stored bytes, stale padding included, so an
archive nobody touched comes back byte-identical. A changed entry is zero-padded to the archive's own alignment.
"""
import struct


class Bad(ValueError):
    pass


class Archive:
    def __init__(self, data):
        first = struct.unpack_from("<I", data, 0)[0] if len(data) >= 8 else 0
        if not 8 <= first <= len(data) or first % 8:
            raise Bad("no (offset, size) table")
        self.slots, self.empty, at, spots = [], {}, first, []
        for slot, (off, size) in enumerate(struct.iter_unpack("<II", data[:first])):
            if not size:
                self.empty[slot] = off  # 0 or the first entry's offset; which one means nothing we know of
            elif off != at or off + size > len(data):
                raise Bad(f"slot {slot}: entry at {off:#x}+{size:#x}, expected at {at:#x}")
            else:
                spots.append(off)
                at += size
            self.slots.append(data[off:off + size] if size else b"")
        self.tail = data[at:]  # stale bytes after the last entry (entries of MINI.CHM)
        self.align = 0x800 if spots and all(off % 0x800 == 0 for off in spots) else 4

    def __len__(self):
        return len(self.slots)

    def __getitem__(self, slot):
        return self.slots[slot]

    def __setitem__(self, slot, blob):
        if slot in self.empty:
            raise Bad(f"slot {slot} is empty in the original")
        if not blob:
            raise Bad(f"slot {slot}: no data")
        if blob != self.slots[slot]:
            self.slots[slot] = bytes(blob) + bytes(-len(blob) % self.align)
            self.tail = b""

    def items(self):
        return [(slot, blob) for slot, blob in enumerate(self.slots) if blob]

    def dump(self):
        at = 8 * len(self.slots)
        table = bytearray()
        for slot, blob in enumerate(self.slots):
            table += struct.pack("<II", at if blob else self.empty[slot], len(blob))
            at += len(blob)
        return bytes(table) + b"".join(self.slots) + self.tail


def nested(blob):
    """The archive inside an entry, or None for an entry that is one image or script."""
    try:
        return None if blob[:3] == b"DVE" else Archive(blob)
    except Bad:
        return None
