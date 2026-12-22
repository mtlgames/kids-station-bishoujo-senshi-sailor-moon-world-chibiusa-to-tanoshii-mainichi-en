"""Width gate: every kind of text box is measured in the game, and every English line fits its box.

    python -X utf8 tools/boxcheck.py            the skill's boxes.py over script/ and docs/boxes.tsv, then every line's
                                                pixels against engine.LINE_PX (exit 1 on any failure)
    python -X utf8 tools/boxcheck.py shots      new proof shots from build/marker.cue (tools/marker.py):
                                                work/qa/shots/box_<group>.png, each a completely typed marker line whose
                                                id, read from the game's line buffer, says which group it belongs to

A group is a part of the game and the kind of line: "speech" (command 85 01, waits for the button or the voice) or
"help" (85 00, stays up). 003 is the kana chart, 201 the button lesson, 202-225 stories, 226-237 battles. Not here: the
save title, which the console's own card screen draws; gametext.title_bytes keeps it within its slot.
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import archive
import engine
import evscript
import gametext
import unpack
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
BOXES, SHOTS, EXPORT = ROOT / "docs/boxes.tsv", ROOT / "work/qa/shots", ROOT / "work/qa/boxes_text.tsv"
PARTS = {0: "menu", 1: "storyselect", 2: "talk", 3: "kana", 4: "stickers", 5: "minigames", 6: "othergames", 7: "goodbye",
         201: "lesson"}
# Scenes of tools/debug/scenes.tsv and how many frames to stay there without a key. The album describes a sticker and the
# lesson repeats its question only after a long wait.
SCENES = {"event_201": 11000, "stickers": 5000, **dict.fromkeys(
    "main_menu story_select_1 talk kana_team minigames_1 other_games goodbye game_207 game_227".split(), 2000)}


def groups():
    """Line id -> group, from the original disc."""
    out, chars = {}, evscript.char_table()
    for slot, data in archive.Archive((gametext.TREE / gametext.EVP).read_bytes()).items():
        part = PARTS.get(slot, "story" if slot < 226 else "battle")
        for at, op, args in evscript.Script(data, chars).sweep():
            if op == 0x85:
                out[f"{slot:03d}:{at:04x}"] = f"{part}_{'speech' if args[0] else 'help'}"
    return out


def drawn(cell):
    """A cell as the box shows it: a button icon is one full-width character."""
    return re.sub(r"\[\w+\]", "◎", cell)


def check():
    group, rows = groups(), [r for p in sorted(gametext.SCRIPT.glob("[0-9]*.tsv")) for r in gametext.read(p)]
    EXPORT.parent.mkdir(parents=True, exist_ok=True)
    EXPORT.write_text("".join(f"{r['id']}\t{group[r['id']]}\t{drawn(r['jp'])}\t{drawn(r['en'])}\n" for r in rows),
                      encoding="utf-8", newline="\n")
    bad = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/boxes.py"), str(EXPORT), str(BOXES),
                          "--root", str(ROOT)]).returncode
    for r in rows:
        for line in drawn(r["en"]).split("\\n"):
            if engine.width(line) > engine.LINE_PX:
                print(f"LONG {r['id']}: {engine.width(line)} px, the box takes {engine.LINE_PX}: {line}")
                bad = 1
    return bad


def typed(scene):
    """Stay in a scene of the marker disc: [(id, line 1|line 2, shot)] of the lines typed there."""
    out = ROOT / "work/qa/boxes" / scene
    for old in out.glob("b_*.png"):
        old.unlink()
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(ROOT / "build/marker.cue"),
                        "--out", str(out), "--script", str(ROOT / "tools/debug/warp.lua"), "--script",
                        str(ROOT / "tools/debug/boxes.lua"), "--var", f"SCENE='{scene}'", "--var",
                        f"SETTLE={SCENES[scene]}", "--frames", "16000"], cwd=ROOT, capture_output=True)
    if r.returncode:
        print(f"MISS {scene}: emu.py exit {r.returncode}: {(r.stdout + r.stderr).decode('utf-8', 'replace')[-400:]}")
        return []
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace")
    return [(f"{s}:{at}", text, out / f"b_{s}_{at}.png")
            for text, s, at in re.findall(r"^FULL (\((\d+):(\w+)\).*)$", log, re.M)]


def shots():
    group, best = groups(), {}
    want = {r["id"]: r["en"].replace("\\n", "|") for p in (ROOT / "work/marker").glob("[0-9]*.tsv") for r in gametext.read(p)}
    SHOTS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(10) as pool:
        for scene, lines in zip(SCENES, pool.map(typed, SCENES)):
            full = [(i, png) for i, text, png in lines if text.rstrip("|") == want.get(i, "").rstrip("|") != ""]
            print(f"{scene}: {len(full)} of {len(lines)} lines whole: {' '.join(sorted({group[i] for i, _ in full}))}")
            for i, png in full:
                best.setdefault(group[i], (i, png))
    for name, (i, png) in best.items():
        (SHOTS / f"box_{name}.png").write_bytes(png.read_bytes())
    missing = {group[i] for i in want} - best.keys()
    print(f"{len(best)} groups shown; no shot: {', '.join(sorted(missing)) or 'none'}")
    return bool(missing)


if __name__ == "__main__":
    unpack.unpack()
    sys.exit(shots() if sys.argv[1:] == ["shots"] else check())
