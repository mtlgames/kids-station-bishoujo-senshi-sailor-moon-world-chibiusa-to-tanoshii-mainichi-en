"""The gate of phase 8: everything the game shows was seen on the built disc, in English, and passed its review.

    python -X utf8 tools/qa.py            all checks on what the tour left in work/qa; exit 1 if one fails (~1 minute)
    python -X utf8 tools/qa.py sheets     after a tour: new sheets, the manifest, and what still needs a verdict

What it reads is made by `sh tools/routes/everything.sh [JOBS]`, which runs all of these but the last (each skips what is
already there for this disc; ~300 MB of memory an emulator):
    python -X utf8 tools/tour.py run [--extra]       every menu and event played by itself; the directed runs
    python -X utf8 tools/debug/check.py build/sailor_moon_world_en.cue      every scene and stress save
    sh tools/routes/opening_shots.sh                 title, eyecatches, parents' screen
    sh tools/routes/stress_menus.sh                  the stress saves' album and story menu
    python -X utf8 tools/linecheck.py --shoot        every line typed in the game's box
    sh tools/routes/movie_shots.sh                   every movie
    python -X utf8 tools/sheets.py originals         the scenes on the original disc, once
and reviewed with vqa.py (docs/visual-qa-brief.md; the command is printed by `sheets`).
"""
import subprocess
import sys
from pathlib import Path

import images
import gfx
import onscreen
import sheets
import tour
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
QA, CUE = ROOT / "work/qa", ROOT / "build/sailor_moon_world_en.cue"
MANIFEST, VERDICTS, CHUNKS = QA / "manifest.tsv", QA / "verdicts", QA / "chunks"
SEEN = ROOT / "docs/re/pictures_seen.tsv"      # rows the pixel search can't find: name, shot below work/, reason
CENTRED = ROOT / "docs/re/centred.tsv"         # shot below work/ or picture, rect inside the plate, ink colour or -, what it is
PY = [sys.executable, "-X", "utf8"]


def skill(script, *args):
    return subprocess.run(PY + [str(Path(SKILL) / "scripts" / script), *map(str, args)], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def table(path):
    return [r.split("\t") for r in path.read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]


def newer(path):
    return path.is_file() and path.stat().st_mtime > CUE.with_suffix(".bin").stat().st_mtime


def smoke():
    r = skill("emu.py", CUE, "--out", QA / "smoke", "--route", ROOT / "tools/routes/boot.txt", "--smoke")
    return r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1]


def played():
    key = tour.key(False, [])
    missing = [s for s in tour.SCENES if not tour.pool.current(tour.PLAY[False] / f"{s}_1/done", key)]
    return not missing, f"{len(tour.SCENES) - len(missing)}/{len(tour.SCENES)} menus and events played on this disc {' '.join(missing[:9])}"


def scenes():
    names = [r[0] for r in table(ROOT / "tools/debug/scenes.tsv")]
    menus = sheets.stress()
    missing = [n for n in names if not any(newer(p) for p in sheets.STATES.glob(f"*{n}.png"))]
    missing += [n for n, p in menus if not newer(p)]
    total = len(names) + len(menus)
    return bool(menus) and not missing, (f"{total - len(missing)}/{total} scenes and menus of the stress saves on this disc "
                                         f"{' '.join(missing[:9])}")


def lines():
    r = subprocess.run(PY + [str(ROOT / "tools/linecheck.py")], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1]


def coverage():
    r = skill("textcover.py", QA / "lines", QA / "lines/strings.tsv")
    return r.returncode == 0, (r.stdout + r.stderr).strip().splitlines()[-1]


def pictures():
    """Every row of the survey: found on a shot by its pixels, seen on a named shot, or kept as it is."""
    on, kept = {n for n, *_ in tour.found()}, set(gfx.kept()) | onscreen.blank()
    found = {n for n in onscreen.pictures() if on.issuperset(onscreen.pieces([n]))}
    seen, bad = {}, []
    for name, shot, reason in table(SEEN):
        if newer(ROOT / "work" / shot):
            seen[name] = reason
        else:
            bad.append(f"{name}: no shot {shot} of this disc")
    rows = [r["id"] for r in images.survey()]
    bad += [n for n in rows if n not in found and n not in seen and n not in kept]
    return not bad, (f"{len(rows)} lettered pictures: {sum(n in found for n in rows)} found by their pixels, "
                     f"{sum(n in seen and n not in found for n in rows)} on named shots, {sum(n in kept for n in rows)} kept or blank; "
                     f"missing: {' '.join(bad) or 'none'}")


def captions():
    rows = table(sheets.CAPTIONS)
    want = sum(r["kind"] != "kept" for r in sheets.movie_table.rows())
    bad = [r for r in rows if float(r[2]) < 0.9 or not newer(ROOT / r[3])]
    return len(rows) == want and not bad, f"{len(rows) - len(bad)}/{want} movie captions on shots of this disc"


def centred():
    bad, rows, best = [], table(CENTRED), {}
    for name, shot, x, y, fit in tour.found():
        if name not in best or fit > best[name][3]:
            best[name] = shot, x, y, fit
    for shot, rect, ink, what in rows:
        if shot.startswith("MINI/"):  # a picture: its best shot, and the rect moved to where it stands there
            if shot not in best:
                bad.append(f"{what}: {shot} is on no shot")
                continue
            shot, left, top, _ = best[shot]
            x, y, w, h = map(int, rect.split(","))
            rect = f"{x + left},{y + top},{w},{h}"
        r = skill("inkbox.py", ROOT / "work" / shot, rect, "--tol", 3, *(["--ink", ink] if ink != "-" else []))
        if r.returncode or not newer(ROOT / "work" / shot):
            bad.append(f"{what}: {(r.stdout + r.stderr).strip()}")
    return not bad, f"{len(rows) - len(bad)}/{len(rows)} plates centred {' | '.join(bad)}"


def verdicts():
    r = skill("qa_gate.py", "check", MANIFEST, VERDICTS)
    return r.returncode == 0, " | ".join((r.stdout + r.stderr).strip().splitlines()[-6:])


def new_sheets():
    if subprocess.run(PY + [str(ROOT / "tools/sheets.py")], cwd=ROOT).returncode:
        return 1
    r = skill("qa_gate.py", "init", MANIFEST, sheets.OUT, "--glob", "*.png", "--build", CUE.with_suffix(".bin"))
    print(r.stdout + r.stderr)
    for old in CHUNKS.glob("chunk_*.txt"):
        old.unlink()
    r = skill("qa_gate.py", "todo", MANIFEST, VERDICTS, "--out-dir", CHUNKS)
    print(r.stdout + r.stderr)
    print("review: python -X utf8 $SKILL/scripts/vqa.py claude:claude-opus-5-6:high work/qa/chunks/chunk_*.txt "
          "--verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary glossary.md")
    return r.returncode


def main():
    if sys.argv[1:] == ["sheets"]:
        return new_sheets()
    failed = 0
    for check in (played, scenes, lines, coverage, pictures, captions, centred, verdicts, smoke):
        ok, text = check()
        failed |= not ok
        print("ok  " if ok else "FAIL", f"{check.__name__}: {text}", flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
