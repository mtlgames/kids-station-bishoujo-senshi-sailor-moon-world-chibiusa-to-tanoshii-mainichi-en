"""The English disc changes what it should and nothing else: every changed file is taken apart and compared with the
original, entry by entry and command by command; then the built disc is compared with the dump, sector by sector."""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]
import archive  # noqa: E402
import build  # noqa: E402
import captions  # noqa: E402
import disc  # noqa: E402
import dve  # noqa: E402
import engine  # noqa: E402
import evscript  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import images  # noqa: E402
import movies  # noqa: E402
import pictures  # noqa: E402
import tints  # noqa: E402
import unpack  # noqa: E402
import wordtiles  # noqa: E402
from test_text import walk  # noqa: E402

TREE = unpack.DISC / "tree"
DUMP = next((ROOT / "rom").glob("*.bin"))


@pytest.fixture(scope="module")
def new():
    unpack.unpack()
    return build.changes()


def old(path):
    return (TREE / path).read_bytes()


def test_the_changed_files(new):
    assert set(new) == {gametext.EXE, *captions.CALLS, gametext.EVP, *gametext.SINGLES.values(), engine.FONT,
                        *images.FILES.values(), "MOVIE/OP_01.STR"}
    assert all(blob != old(path) for path, blob in new.items())


def test_programs_change_in_their_own_places(new):
    title = (gametext.TITLE_AT, gametext.TITLE_AT + gametext.TITLE_SIZE)
    allowed = {gametext.EXE: [title], "EVENT.BIN": [], "OPENING.BIN": []}
    for name, (base, ranges) in engine.CODES.items():
        allowed[name] += [(lo - base, hi - base) for lo, hi in ranges]
    for name, calls in captions.CALLS.items():
        allowed[name] += [(at - captions.BASE, at - captions.BASE + 4) for at in calls]
    for name, ranges in allowed.items():
        a, b = old(name), new[name]
        assert len(b) == len(a) if name == gametext.EXE else captions.BASE + len(b) <= captions.LIMIT
        stray = [i for i in range(len(a)) if a[i] != b[i] and not any(lo <= i < hi for lo, hi in ranges)]
        assert not stray, f"{name}: {stray[0]:#x}"
    exe_words = len(old(gametext.EXE)) - 0x800
    assert struct.unpack_from("<I", new[gametext.EXE], 0x1C)[0] == exe_words


def test_every_line_is_the_english_of_its_row(new):
    chars = evscript.char_table()
    before, after = (archive.Archive(blob) for blob in (old(gametext.EVP), new[gametext.EVP]))
    english = {r["id"]: r["en"] for p in gametext.SCRIPT.glob("*.tsv") for r in gametext.read(p)}
    assert all(english.values()), "a line without English"
    assert gametext.title(new[gametext.EXE]).translate({0x3000: " "} | {0xFEE0 + c: c for c in range(0x21, 0x7F)}) == \
        english.pop("exe:save_title")
    for slot, data in before.items():
        here, done = wordtiles.patch(slot, data), after[slot]
        assert walk(done, chars) == walk(here, chars), f"script {slot}: a command or a jump changed"
        for (at, voice, raw), (_, voice2, now) in zip(gametext.lines(data, chars), gametext.lines(done, chars), strict=True):
            cell, waits = gametext.to_cell(raw, chars)
            want = gametext.english(english.pop(f"{slot:03d}:{at:04x}")) + b"\x15" * waits + b"\0" if cell else raw
            assert now == want and voice2 == voice, f"{slot:03d}:{at:04x}"
    assert not english, f"rows that reach no line: {sorted(english)[:5]}"
    for slot, name in gametext.SINGLES.items():
        assert after[slot].startswith(new[name])


def test_the_riddles_spell_english(new):
    words = wordtiles.words(archive.Archive(new[gametext.EVP])[wordtiles.SCRIPT])
    assert ["".join(w) for w in words] == ["CAR", "FISH", "CHERRY", "PENCIL", "VINE", "APPLE"]


def leaves(pack, blob):
    """{name: stored bytes} of every picture of a picture file."""
    if pack == "KEIKOKU":
        return {"KEIKOKU/0.0": blob}
    out = {}
    for slot, entry in archive.Archive(blob).items():
        inner = archive.nested(entry)
        out |= {f"{pack}/{slot}.{part}": b for part, b in (inner.items() if inner else [(0, entry)])}
    return out


def test_only_the_redrawn_pictures_change(new):
    english, seen = gfx.english(), set()
    tinted = tints.pictures(english)
    assert tinted
    for pack, path in images.FILES.items():
        before, after = leaves(pack, old(path)), leaves(pack, new[path])
        assert before.keys() == after.keys()
        for name, blob in after.items():
            if name in tinted:  # another palette, the same pixels as the redrawn picture or the original
                assert blob.startswith(tinted[name]) and not any(blob[len(tinted[name]):]), name
                (head, palette, rows), was = dve.decode(blob)[:3], dve.decode(english.get(name, before[name]))[:3]
                assert (head, rows) == (was[0], was[2]) and palette != was[1], name
                assert dve.decode(blob)[0] == dve.decode(before[name])[0], f"{name}: size"
                seen |= {name} & english.keys()
            elif name in english:
                assert blob.startswith(english[name]) and not any(blob[len(english[name]):]), name
                assert dve.decode(blob)[:2] == dve.decode(before[name])[:2], f"{name}: size or palette"
                seen.add(name)
            else:
                assert blob == before[name], name
    assert seen == set(english)
    done = {r["id"] for r in images.survey()} - set(english) - set(gfx.kept())
    copies = {c: r["id"] for r in images.survey() for c in r["copies"].split()}
    assert not {n for n in done if copies.get(n) not in english and copies.get(n) not in gfx.kept()}, "rows left out"


def test_an_entry_too_big_for_its_buffer_is_refused():
    with pytest.raises(pictures.Bad, match="buffer"):
        pictures.changes({"MINI/120.0": bytes(0x7801)})
    with pytest.raises(pictures.Bad, match="buffer"):
        pictures.changes({"OP/2.0": bytes(0x37000)})


def test_opening_movie_borrows_the_clean_frames(new):
    """Every frame with a Japanese caption is OP_00's, every other one the original; the sound does not change."""
    a, b, clean = old("MOVIE/OP_01.STR"), new["MOVIE/OP_01.STR"], old("MOVIE/OP_00.STR")
    spans = [(int(r["first"]) - 1, int(r["last"])) for r in movies.rows() if r["cover"] == "OP_00"]
    assert len(a) == len(b) == len(clean) and len(spans) == 8
    whole = len(a) // movies.SECTOR
    a, b, clean = (np.frombuffer(m, "uint8")[:whole * movies.SECTOR].reshape(whole, movies.SECTOR) for m in (a, b, clean))
    frame = np.arange(whole) // movies.FRAME
    borrowed = np.any([(lo <= frame) & (frame < hi) for lo, hi in spans], axis=0)
    assert (b[borrowed] == clean[borrowed]).all() and (b[~borrowed] == a[~borrowed]).all()
    differ = set(frame[(b != clean).any(axis=1)].tolist())
    assert differ <= {359}, "frame 360, part of the logo, is the only other difference between the two movies"
    sound = a[:, 2] == 0x64
    assert sound.any() and (a[sound] == b[sound]).all()


def test_the_disc_holds_them_and_nothing_else(new):
    image = disc.build(ROOT / "work/test_changes/en.cue", new)
    try:
        before, after = disc.listing(DUMP), disc.listing(image)
        assert image.stat().st_size == DUMP.stat().st_size and after.keys() == before.keys()
        allowed = set(range(16, min(lba for lba, _ in before.values())))
        for path, blob in new.items():
            if not path.startswith("MOVIE/"):
                assert disc.read(image, path) == blob, path
            for lba, size in (before[path], after[path]):
                allowed |= set(range(lba, lba + disc.sectors(size)))
        lba, size = before[disc.FILLER]
        allowed.add(lba + disc.sectors(size) - 1)
        assert all(after[p] == before[p] for p in before.keys() - new.keys() - {disc.FILLER})
        assert set(disc.changed_sectors(DUMP, image)) <= allowed
        shipped = build.OUT.with_suffix(".bin")
        if shipped.exists():
            print("build/ is", "current" if build.sha1(shipped) == build.sha1(image) else "older than the sources")
    finally:
        image.unlink(missing_ok=True)
