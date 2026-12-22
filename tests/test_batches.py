"""tools/batches.py on this game's script format, in a scratch repo."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches  # noqa: E402

ROWS = [("201:0001", "1:0", "ちびうさは\\nげんき。"), ("201:0002", "", "[square]ボタンを　おしてね。"),
        ("201:0003", "2:0", "うん。"), ("201:0004", "2:0", "うん。"), ("201:0005", "", "１。")]
GOOD = {"201:0001": "Chibiusa is\\ndoing great.", "201:0002": "Press [square].", "201:0003": "Yep.", "201:0005": "1."}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(batches, "ROOT", tmp_path)
    monkeypatch.setattr(batches, "TL", tmp_path / "work/tl")
    monkeypatch.setattr(batches, "SCRIPT", tmp_path / "script")
    monkeypatch.setattr(batches, "GLOSSARY", tmp_path / "glossary.md")
    batches.SCRIPT.mkdir()
    batches.GLOSSARY.write_text("| JP | EN | max | notes | Avoid |\n|---|---|---|---|---|\n"
                                "| ちびうさ | Chibiusa | | | Rini |\n", encoding="utf-8")
    text = "id\tvoice\ten\tjp\n" + "".join(f"{i}\t{v}\t\t{jp}\n" for i, v, jp in ROWS)
    (batches.SCRIPT / "201.tsv").write_text(text, encoding="utf-8", newline="\n")
    batches.main(["split"])
    return tmp_path


def out(rows):
    (batches.TL / "b001.out.tsv").write_text("".join(f"{i}\t{en}\n" for i, en in rows.items()), encoding="utf-8")


def test_split_skips_repeats_and_merge_fills_them(repo):
    assert [r[0] for r in batches.read_tsv(batches.TL / "b001.tsv")] == list(GOOD)
    out(GOOD)
    assert batches.main(["merge", "b001"]) == 0
    assert batches.index()["201:0004"]["en"] == "Yep."
    assert batches.main(["lint"]) == 0
    (repo / "fix.tsv").write_text("201:0003\tYes.\n", encoding="utf-8")
    assert batches.main(["fix", "fix.tsv"]) == 0
    assert batches.index()["201:0004"]["en"] == "Yes."  # it read as the first did, so it follows


def test_reviewers_read_the_shipped_text(repo):
    """pairs shows script/'s English, not the translator's first output; that fills in only before the merge."""
    out(GOOD)
    batches.pairs(["b001"], repo / "p.txt")
    assert "doing great" in (repo / "p.txt").read_text(encoding="utf-8")
    batches.main(["merge", "b001"])
    (repo / "fix.tsv").write_text("201:0001\tChibiusa is fine.\n", encoding="utf-8")
    assert batches.main(["fix", "fix.tsv"]) == 0
    batches.pairs(["b001"], repo / "p.txt")
    text = (repo / "p.txt").read_text(encoding="utf-8")
    assert "Chibiusa is fine." in text and "doing great" not in text


@pytest.mark.parametrize("line, en, problem", [
    ("201:0001", "Rini is great.", "glossary"),
    ("201:0001", "Chibiusa\\nis\\ngreat.", "3 lines"),
    ("201:0001", "Chibiusa is doing really, really well today!", "bytes"),
    ("201:0001", "CHIBIUSA MOMMY WOMMY MOMMY WOMMY MWM", "px"),
    ("201:0001", "Chibiusa です", "Japanese left"),
    ("201:0001", "Chibiusa says caf\u00e9", "unencodable"),
    ("201:0002", "Press square.", "control codes"),
])
def test_problems(repo, line, en, problem):
    assert any(problem in p for p in batches.problems(batches.index()[line], en, batches.glossary()))


def test_same_voice_reads_the_same(repo):
    entries = batches.index()
    entries["201:0003"]["en"], entries["201:0004"]["en"] = "Yep.", "Yeah."
    assert len(batches.voice_problems(entries)) == 1


def test_kana_stays_in_the_kana_chart():
    kana = {"id": "003:0001", "jp": "「あ」"}
    assert batches.problems(kana, '"あ" (a)', []) == []
