"""Prove the debug tool on one disc image: every scene from a cold boot, every edited save, every dialogue line.

    python -X utf8 tools/debug/check.py [GAME.cue] [--jobs N] [--resume]        default image: the one in rom/

Runs at the same time: scene_states.py regen over scenes.tsv (state and proof shot of each scene in work/states, saves
of save.py loaded through the game's menus) and viewer.py --all. Exit 1 if either misses anything or two scenes have
the same proof shot; logs in work/qa.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def twins():
    """Scenes with the same proof shot: their proof byte was right and the screen wasn't (it happened)."""
    seen, failed = {}, 0
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        shot = ROOT / "work/states" / (line.split("\t")[0] + ".png")
        if line.startswith("#") or not shot.is_file():
            continue
        first = seen.setdefault(shot.read_bytes(), shot.stem)
        if first != shot.stem:
            print(f"MISS {shot.stem}: same picture as {first}")
            failed = 1
    return failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", nargs="?")
    ap.add_argument("--jobs", type=int, default=max(2, min(16, (os.cpu_count() or 4) - 4)), help="emulators at a time")
    ap.add_argument("--resume", action="store_true", help="skip scenes whose state is newer than the image")
    a = ap.parse_args()
    rom = a.rom or str(next((ROOT / "rom").glob("*.cue")))
    subprocess.run(PY + [str(ROOT / "tools/debug/save.py"), "cases", str(ROOT / "work/saves")], check=True)
    route = (ROOT / "tools/routes/load.txt").read_text(encoding="utf-8").splitlines()
    route = ";".join(line for line in route if line and not line.startswith("#"))
    scripts = []
    if a.rom:  # the viewer types that image's own lines
        evp = ROOT / "work/qa/EVE_M.EVP"
        evp.parent.mkdir(parents=True, exist_ok=True)
        evp.write_bytes(disc.read(Path(a.rom).with_suffix(".bin"), "DATA/EVE_M.EVP"))
        scripts = ["--evp", str(evp)]
    text_jobs = max(1, a.jobs // (2 if a.rom else 4))  # longer English lines take the viewer as long as the scenes
    jobs = {
        "scenes": [str(Path(SKILL) / "scripts/scene_states.py"), "regen", str(ROOT / "tools/debug/scenes.tsv"),
                   "--rom", rom, "--warp", str(ROOT / "tools/debug/warp.lua"), "--out", str(ROOT / "work/states"),
                   "--jobs", str(a.jobs - text_jobs), "--sav-cases", str(ROOT / "work/saves/stress_*.mcd"),
                   "--sav-route", route, "--sav-flag", "8003E68A=01"] + ["--resume"] * a.resume,
        "lines": [str(ROOT / "tools/debug/viewer.py"), "--all", "--no-shots", "--jobs", str(text_jobs), "--rom", rom] + scripts,
    }
    (ROOT / "work/qa").mkdir(parents=True, exist_ok=True)
    logs = {name: ROOT / f"work/qa/debug_{name}.log" for name in jobs}
    runs = {name: subprocess.Popen(PY + cmd, cwd=ROOT, stdout=logs[name].open("wb"), stderr=subprocess.STDOUT)
            for name, cmd in jobs.items()}
    failed = 0
    runs["scenes"].wait()
    failed |= twins()
    for name, run in runs.items():
        code = run.wait()
        failed |= code != 0
        lines = logs[name].read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"{name}: exit {code}")
        for line in lines:
            if line.startswith("MISS") or " ok: " in line or "lines typed" in line:
                print("  " + line)
        if code and not any(line.startswith("MISS") for line in lines):
            print("  " + "\n  ".join(lines[-5:]))
    return failed


if __name__ == "__main__":
    sys.exit(main())
