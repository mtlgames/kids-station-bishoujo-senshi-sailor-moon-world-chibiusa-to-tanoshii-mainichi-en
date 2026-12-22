"""The extracted text: it goes back byte for byte, nothing Japanese is left out, and longer text moves the jumps along."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tools/recon")]
import archive  # noqa: E402
import cstrings  # noqa: E402
import engine  # noqa: E402
import evscript  # noqa: E402
import gametext  # noqa: E402
import unpack  # noqa: E402


@pytest.fixture(scope="module")
def game():
    """(character table, {script: its bytes}) of the original disc."""
    unpack.unpack()
    return evscript.char_table(), dict(archive.Archive((gametext.TREE / gametext.EVP).read_bytes()).items())


def end(data, chars):
    return evscript.Script(data, chars).reach()[0]


def walk(data, chars):
    """(commands with their arguments, texts left out; the command each jump lands on) of a script."""
    s, order, ops, jumps = evscript.Script(data, chars), {}, [], []
    for at, op, args in s.sweep():
        order[at] = len(order)
        jumps += s.jumps
        s.jumps.clear()
        ops.append((op, [a for a in args if not str(a).startswith("->")] if op != 0x85 else args[0]))
    order[s.pos] = len(order)
    return ops, [order[to] for _, to in jumps]


def test_every_line_goes_back_byte_for_byte(game):
    chars, scripts = game
    count = empty = 0
    for slot, data in scripts.items():
        for at, _, raw in gametext.lines(data, chars):
            cell, waits = gametext.to_cell(raw, chars)
            assert gametext.from_cell(cell, waits, chars) == raw, f"{slot:03d}:{at:04x}"
            assert "[13" not in cell and evscript.Script(raw, chars).text()[0].count("{") == \
                cell.count("[") + waits + cell.count(" "), f"{slot:03d}:{at:04x}: code lost or stored oddly"
            count += 1
            empty += not cell
    assert (len(scripts), count, empty) == (45, 3520, 317)  # 316 clear the box, 225:1237 only waits


def test_files_hold_the_text_of_the_disc(game):
    """script/ is what the extractor gives today, whatever the English beside it."""
    fresh = {stem: rows for stem, rows in gametext.extract().items() if rows}
    assert {p.stem for p in gametext.SCRIPT.glob("*.tsv")} == set(fresh)
    for stem, rows in fresh.items():
        got = gametext.read(gametext.SCRIPT / f"{stem}.tsv")
        assert [{**row, "en": ""} for row in got] == rows, stem
        assert all(row["jp"] for row in rows)
    assert sum(map(len, fresh.values())) == 3204  # 3,203 lines and the save title


def test_dump_keeps_the_english(game, tmp_path):
    gametext.dump(tmp_path)
    rows = gametext.read(tmp_path / "202.tsv")
    rows[3]["en"] = 'Hi,\\n"you".'
    gametext.write(tmp_path / "202.tsv", rows)
    gametext.dump(tmp_path)
    assert gametext.read(tmp_path / "202.tsv") == rows
    gametext.write(tmp_path / "202.tsv", [{**rows[0], "id": "202:0001", "en": "Lost"}])
    with pytest.raises(gametext.Bad, match="202:0001"):
        gametext.dump(tmp_path)


def test_putting_the_japanese_back_changes_nothing(game, tmp_path):
    """Through the build's own path: files -> text -> scripts with their jumps rewritten -> archives and EXE."""
    chars, scripts = game
    gametext.dump(tmp_path)
    assert gametext.changes(tmp_path) == {}
    assert gametext.changes(tmp_path, field="jp") == {}
    for slot, data in scripts.items():
        texts = {at: raw for at, _, raw in gametext.lines(data, chars)}
        assert gametext.rebuild(data, texts, chars) == data[:end(data, chars)], slot
    for slot, name in gametext.SINGLES.items():
        single = (gametext.TREE / name).read_bytes()
        assert single == scripts[slot][:end(scripts[slot], chars)], name


def test_longer_text_moves_every_jump(game):
    """The grown script runs the same commands, and each jump still lands on the command it meant."""
    chars, scripts = game
    for slot, data in scripts.items():
        texts = {at: gametext.from_cell(gametext.to_cell(raw, chars)[0] + f"\\nLine {n}", True, chars)
                 for n, (at, _, raw) in enumerate(gametext.lines(data, chars))}
        grown = gametext.rebuild(data, texts, chars)
        assert [raw for _, _, raw in gametext.lines(grown, chars)] == list(texts.values()), slot
        assert walk(grown, chars) == walk(data, chars), slot
        assert end(grown, chars) == len(grown), slot


def test_english_reaches_all_copies(game, tmp_path):
    chars, scripts = game
    gametext.dump(tmp_path)
    for stem, row in (("000", 0), ("201", 5), ("202", 0), ("system", 0)):
        rows = gametext.read(tmp_path / f"{stem}.tsv")
        rows[row]["en"] = "Sailor Moon World"
        gametext.write(tmp_path / f"{stem}.tsv", rows)
    out = gametext.changes(tmp_path)
    assert set(out) == {gametext.EVP, gametext.EXE, engine.EVENT, engine.FONT, *gametext.SINGLES.values()}
    after = dict(archive.Archive(out[gametext.EVP]).items())
    assert {slot for slot in scripts if after[slot] != scripts[slot]} == {0, 201, 202}
    for slot, name in gametext.SINGLES.items():
        assert after[slot][:len(out[name])] == out[name]
    assert gametext.title(out[gametext.EXE]) == "Ｓａｉｌｏｒ　Ｍｏｏｎ　Ｗｏｒｌｄ"
    before = (gametext.TREE / gametext.EXE).read_bytes()
    slots = [range(gametext.TITLE_AT, gametext.TITLE_AT + gametext.TITLE_SIZE),
             *(range(lo - 0x8000F800, hi - 0x8000F800) for lo, hi in engine.CODES[gametext.EXE][1])]
    assert all(a == b for i, (a, b) in enumerate(zip(before, out[gametext.EXE], strict=True))
               if not any(i in slot for slot in slots))


def test_nothing_japanese_is_left_out(game):
    """Scripts: commands lie end to end, and the only other Japanese in them is debug print. Programs: every Japanese
    string the scan finds is the save title or a row of docs/re/nontext.tsv."""
    chars, scripts = game
    for slot, data in scripts.items():
        s, last, shown = evscript.Script(data, chars), 0, 0
        read_text = s.text

        def count_text():
            nonlocal shown
            shown += 1
            return read_text()

        stop = end(data, chars)
        s.text = count_text
        for at, op, args in s.sweep():
            assert at == last, f"{slot:03d}: gap at {last:04x}"
            last = s.pos
            japanese = [a for a in args if isinstance(a, str) and not a.isascii()]
            assert not japanese or op == 0x93, f"{slot:03d}:{at:04x}: {japanese}"
        assert last == stop, slot
        # every text command the decoder met while following the code, those inside expressions included, is a line
        # (reach() ran once inside sweep())
        twice = evscript.Script(data, chars)
        seen = twice.reach()[1]
        reached = sum(data[at] == 0x85 for at in seen)
        assert shown == reached + sum(1 for _ in gametext.lines(data, chars)), slot
    rows = (ROOT / "docs/re/nontext.tsv").read_text(encoding="utf-8").splitlines()[1:]
    known = {(name, int(at, 16)): text for name, at, _, text in (row.split("\t") for row in rows)}
    found = {key: text.replace("\n", "\\n") for key, text in cstrings.found().items()}
    assert found.pop((gametext.EXE, gametext.TITLE_AT)) == gametext.title((gametext.TREE / gametext.EXE).read_bytes())
    assert found == known


def test_encoder_refuses_what_the_game_cannot_take(game):
    chars, _ = game
    assert gametext.encode("Hi, 5[circle]\\nあ", chars)[:4] == b"\x13H\x13i"
    assert gametext.decode(gametext.encode("Hi, 5[circle]\\nあ", chars), chars) == "Hi, 5[circle]\\nあ"
    assert gametext.decode(gametext.encode("[8140][01]", chars), chars) == "[8140][01]"  # the game packs a space as 1 byte
    for cell, why in (("é", "not a character"), ("ｱ", "not a character"), ("[star]", "unknown code"),
                      ("[00]", "end the text"), ("x" * 255, "unpacked")):
        with pytest.raises(gametext.Bad, match=why):
            gametext.encode(cell, chars)
    with pytest.raises(gametext.Bad, match="slot takes 47"):
        gametext.title_bytes("x" * 48)
    with pytest.raises(gametext.Bad, match="no text command"):
        gametext.rebuild(game[1][202], {1: b"\0"}, chars)
