"""The QA tour: every menu and event plays itself in the emulator, and what it showed is counted.

    python -X utf8 tools/tour.py run [--jp] [--seeds 1,2] [--only event_202,game_*] [--force]    play (resumable)
    python -X utf8 tools/tour.py lines [--missing]              dialogue lines seen, by script
    python -X utf8 tools/tour.py pictures [--missing]           redrawn pictures found on the shots -> work/qa/pictures.tsv

One run = one scene of tools/debug/scenes.lua and one seed: warp.lua goes there from a cold boot, tour.lua presses keys and
shoots each new text and sprite, into work/qa/play/<scene>_<seed> (with --jp, the original disc, work/qa/play_jp). The
seed also sets the difficulty, and with it the questions: 1, 4, .. normal, 2, 5, .. easy, 3, 6, .. hard. A run is skipped while its image, scripts and settings are the ones it was made with.
"""
import argparse
import concurrent.futures
import fnmatch
import functools
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
import disc  # noqa: E402
import onscreen  # noqa: E402
import viewer  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import pool  # noqa: E402

BUILT = ROOT / "build/sailor_moon_world_en.cue"
PLAY = {False: ROOT / "work/qa/play", True: ROOT / "work/qa/play_jp"}
LUA = [ROOT / "tools/debug" / f for f in ("warp.lua", "tour.lua", "scenes.lua", "script.lua")]
GAMES = [n for n in range(202, 238) if n not in (219, 223)]
SCENES = ["main_menu", "talk", "kana_team", "stickers", "other_games", "goodbye", "story_start", "reward_first",
          "reward_sticker", "reward_last", "reward_finished", *(f"story_select_{n}" for n in range(1, 5)),
          *(f"minigames_{n}" for n in range(1, 7)), *(f"event_{n}" for n in range(201, 238)),
          *(f"game_{n}" for n in GAMES)]
LIMIT = 20000
# Directed runs for what random keys seldom reach: scene, name of the run (its number is the seed), more --var settings.
# tour.lua knows a picture by its place in video memory, so it misses one that is loaded over another: these runs also
# shoot at a fixed rate (f*.png).
EVERY = "--shot-every=45"
EXTRA = [
         ("game_209", "doll1", [EVERY, "FORCE={{0x12, 0x00, 0}}"]), ("game_209", "doll2", [EVERY, "FORCE={{0x12, 0x00, 0}}"]),
         ("game_209", "doll3", [EVERY, "FORCE={{0x12, 0x00, 0}}"]),
         ("game_220", "luck1", [EVERY, "FORCE={{0x12, 0x02, 0}}"]), ("game_233", "letgo1", [EVERY]),
         # FORCE only suits a draw nothing else hangs on: in these the answers were loaded for the script's own draw
         *((f"game_{n}", f"draw{seed}", [EVERY, "LIMIT=11000"]) for n in (203, 209, 212, 221, 227) for seed in range(20, 28)),
         *((f"game_{n}", f"more{seed}", [EVERY]) for n in (211, 214, 220, 221, 231, 233, 235) for seed in (10, 11, 12, 13)),
         *((f"story_select_{n}", "left1", ["KEYS={'square'}"]) for n in range(1, 5)),
         ("other_games", "page1", ["KEYS={'triangle'}", "GAP=300", "LIMIT=5000"]),
         ("other_games", "album1", ["KEYS={'triangle','square'}", "GAP=300", "LIMIT=5000"]),
         ("reward_finished", "all1", ["KEYS={'circle'}", "LIMIT=6000"]),
         # all 46 letters looked at ([C8]-[FE]), the thanks for it not yet heard
         ("kana_chart", "all1", ["KEYS={'circle','circle','square'}", "LIMIT=12000", EVERY, "FORCE=(function() local t = {} for k = 0, 54 do "
                                 "t[#t + 1] = {0x11, 0xC8 + k, k < 46 and 1 or 0} end return t end)()"]),
         *(("talk", f"more{n}", ["KEYS={'circle','circle','triangle'}"]) for n in (4, 7, 10)),
         # f[6A] = who to talk to: 2 Mercury, 3 Mars, each with four topics at random
         *(("talk", f"with{who}_{n}", ["KEYS={'circle'}", "LIMIT=14000", EVERY, f"FORCE={{{{0x14, 0x6A, {who}}}}}"])
           for who in (2, 3) for n in (1, 4, 7, 10)),
         *(("stickers", f"page{n}", ["KEYS={'circle','right','right','down'}"]) for n in (4, 7, 10)),
         # f[0B] page and f[0A] place in the album: the fortune stick, the crayons
         ("stickers", "fortune1", ["KEYS={'circle'}", "LIMIT=5000", "FORCE={{0x14, 0x0B, 3}, {0x14, 0x0A, 0}}"]),
         ("stickers", "crayons1", ["KEYS={'circle'}", "LIMIT=5000", "FORCE={{0x14, 0x0B, 2}, {0x14, 0x0A, 5}}"])]
FOUND = ROOT / "work/qa/pictures.tsv"


def cue(jp):
    return next((ROOT / "rom").glob("*.cue")) if jp else BUILT


@functools.lru_cache(None)
def image_id(jp):
    """Hash of the image, remembered by size and time of the file."""
    path = cue(jp).with_suffix(".bin")
    stat, note = path.stat(), ROOT / f"work/qa/image_{'jp' if jp else 'en'}.txt"
    stamp = f"{stat.st_size} {stat.st_mtime_ns} "
    if not note.is_file() or not note.read_text().startswith(stamp):
        with path.open("rb") as f:
            note.write_text(stamp + hashlib.file_digest(f, "sha1").hexdigest())
    return note.read_text().split()[-1]


def key(jp, extra):
    h = hashlib.sha1(image_id(jp).encode())
    for f in LUA:
        h.update(f.read_bytes())
    return h.hexdigest() + "".join(sorted(extra))


def play(scene, seed, jp=False, extra=(), limit=LIMIT):
    """One run; extra: more --var settings (FORCE, KEYS, ..)."""
    out = PLAY[jp] / f"{scene}_{seed}"
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(cue(jp)), "--out", str(out),
           "--script", str(LUA[0]), "--script", str(LUA[1]), "--frames", str(limit + 6000),
           "--timeout", "1500"]
    number = int(re.sub(r"\D", "", str(seed)) or 1)
    skill = {1: 0, 2: -50, 0: 50}[number % 3]
    for var in [f"SCENE='{scene}'", "STAY=1", "PRESS={}", f"SEED={number}", f"SKILL={skill}",
                f"RAND={number * 0x9E3779B1 & 0x7FFFFFFF}", f"LIMIT={limit}", *extra]:
        if var.startswith("--"):
            cmd += var.split("=")
            continue
        if var.startswith("KEYS="):  # emu.py has a local table of that name: set the global one from inside a value
            var = f"HAS_KEYS=(function() {var} return 1 end)()"
        cmd += ["--var", var]
    # emu.py has its own timeout for the emulator; this one also counts the wait for a slot on a shared machine
    code = pool.run_cmd(cmd, out / "emu.log", 5400)
    log = out / "log.txt"
    text = log.read_text(encoding="utf-8") if log.is_file() else ""
    return code or int(not re.search(r"^(LEFT|LIMIT) ", text, re.M))


def run(a):
    seeds = [int(s) for s in a.seeds.split(",")]
    names = [s for s in SCENES if not a.only or any(fnmatch.fnmatch(s, p) for p in a.only.split(","))]
    todo = [(s, seed) for seed in seeds for s in names]
    more = {(s, tag): extra for s, tag, extra in EXTRA if not a.only or any(fnmatch.fnmatch(s, p) for p in a.only.split(","))}
    if a.extra:
        todo = list(more)
    if a.force:
        for s, seed in todo:
            (PLAY[a.jp] / f"{s}_{seed}" / "done").unlink(missing_ok=True)
    got = pool.run_pool(todo, lambda j: play(*j, jp=a.jp, extra=more.get(j, ())), workers=a.jobs,
                        key=lambda j: key(a.jp, more.get(j, [])),
                        marker=lambda j: PLAY[a.jp] / f"{j[0]}_{j[1]}" / "done")
    bad = {j: r for j, r in got.items() if r not in ("ok", "skipped")}
    print(f"{len(got) - len(bad)}/{len(got)} runs, {sum(r == 'skipped' for r in got.values())} of them already there")
    for j, r in bad.items():
        print("MISS", *j, r)
    return int(bool(bad))


@functools.lru_cache(None)
def texts(jp):
    """{script: {"hex|hex": [ids]}} of the disc's lines, and {id: script}."""
    evp = ROOT / f"work/qa/EVE_M_{'jp' if jp else 'en'}.EVP"
    evp.write_bytes(disc.read(cue(jp).with_suffix(".bin"), "DATA/EVE_M.EVP"))
    out = {}
    for name, script, _, _, _, box in viewer.strings(evp):
        out.setdefault(script, {}).setdefault("|".join(b.hex() for b in box[:2]), []).append(name)
    return out


def script_of(scene):
    m = re.search(r"_(2\d\d)$", scene)
    if m:
        return int(m[1])
    for start, n in {"main": 0, "story": 1, "reward": 1, "talk": 2, "kana": 3, "stickers": 4, "minigames": 5, "other": 6,
                     "goodbye": 7}.items():
        if scene.startswith(start):
            return n
    return None


def runs(jp=False):
    """(folder, scene, script) of every finished run."""
    for done in sorted(PLAY[jp].glob("*/done")):
        scene = done.parent.name.rpartition("_")[0]
        yield done.parent, scene, script_of(scene)


def shown(jp=False):
    """id -> [(folder, frame)] of every line seen typed out."""
    out = {}
    for folder, _, script in runs(jp):
        for m in re.finditer(r"^LINE (\d+) \S+ (\S+)$", (folder / "log.txt").read_text(encoding="utf-8"), re.M):
            for name in texts(jp).get(script, {}).get(m[2], []):
                out.setdefault(name, []).append((folder, int(m[1])))
    return out


def lines(a):
    seen, total, left = shown(a.jp), 0, 0
    for script, by_text in sorted(texts(a.jp).items()):
        ids = sorted(i for group in by_text.values() for i in group)
        missing = [i for i in ids if i not in seen]
        total, left = total + len(ids), left + len(missing)
        print(f"{script:03d}\t{len(ids) - len(missing)}/{len(ids)}" + ("\t" + " ".join(missing) if a.missing else ""))
    print(f"{total - left}/{total} lines")


def of_script(script):
    """Names of the redrawn pictures the scenes of a script can show, copies left out."""
    entries = {0: [0], 1: [*range(1, 10), 116, 117], 2: [*range(10, 19)], 3: [*range(20, 79), 116, 117], 4: [*range(80, 120)],
               5: [79], 6: [19]}.get(script, [])
    entries = set(entries) | ({_packs()[script]} if script in _packs() else set())
    return [n for n in onscreen.pictures() if n.startswith("K_PAK/") or
            n.startswith("MINI/") and int(n[5:].split(".")[0]) in entries]


@functools.lru_cache(None)
def _packs():
    """Script -> its MINI entry, from scenes.lua."""
    text = LUA[2].read_text(encoding="utf-8").split("local PACKS")[1].split("}")[0]
    packs = {int(k): int(v, 16) for k, v in re.findall(r"\[(\d+)\] = (0x[0-9A-F]+)", text)}
    return {**{n: n for n in range(201, 226)}, **packs}


def of_state(scene):
    """The same for a scene's proof shot: title cards and the opening's screens have their own archives."""
    script = script_of(scene)
    if scene.startswith("eyecatch"):
        return [n for n in onscreen.pictures() if n.startswith("MINI/170.")]
    return of_script(script) if script is not None else [n for n in onscreen.pictures() if not n.startswith("MINI/")]


@functools.lru_cache(None)
def _search_id():
    """Changes with the way of searching and with the pictures."""
    h = hashlib.sha1(Path(onscreen.__file__).read_bytes())
    for name, data in onscreen.pictures().items():
        h.update(name.encode() + data)
    return h.hexdigest()


def search(job):
    """Look for pictures on shots: (list to write, its key, [(shot, names)])."""
    cache, key, shots = job
    rows = [(n, s.relative_to(ROOT / "work").as_posix(), x, y, fit) for s, names in shots
            for n, x, y, fit in onscreen.find(s, onscreen.pieces(names))]
    cache.write_text(f"# {key}\n" + "".join(f"{n}\t{s}\t{x}\t{y}\t{f:.3f}\n" for n, s, x, y, f in rows), encoding="utf-8")


def found():
    """[(picture, shot below work/, x, y, fit)] on the shots of the tour and on the proof shots of the scenes. Each
    folder's list is kept until its shots, the pictures or the search change."""
    jobs = []
    for folder, scene, _ in runs(False):
        names = of_state(scene)
        jobs.append((folder / "pictures.tsv", [(s, names) for s in sorted(folder.glob("[lpf][_0]*.png"))]))
    states = [(s, of_state(s.stem)) for s in sorted((ROOT / "work/states").glob("*.png"))]
    jobs += [(ROOT / f"work/qa/pictures_states{k}.tsv", states[k::4]) for k in range(4)]
    for folder in sorted(p for p in (ROOT / "work/qa/opening").glob("*") if p.is_dir()):  # tools/routes/opening_shots.sh
        names = of_state(folder.name)
        jobs.append((folder / "pictures.tsv", [(s, names) for s in sorted(folder.glob("f*.png"))]))
    todo = []
    for cache, shots in jobs:
        h = hashlib.sha1(_search_id().encode())
        for s, names in shots:
            h.update(f"{s.name} {s.stat().st_mtime_ns} {' '.join(names)}".encode())
        if not cache.is_file() or cache.read_text(encoding="utf-8").partition("\n")[0] != f"# {h.hexdigest()}":
            todo.append((cache, h.hexdigest(), shots))
    if todo:
        with concurrent.futures.ProcessPoolExecutor(4) as workers:
            list(workers.map(search, sorted(todo, key=lambda j: -len(j[2]))))
    out = []
    for cache, _ in jobs:
        rows = [r.split("\t") for r in cache.read_text(encoding="utf-8").splitlines()[1:]]
        out += [(n, s, int(x), int(y), float(f)) for n, s, x, y, f in rows]
    return out


def pictures(a):
    best = {}
    for name, shot, x, y, fit in found():
        if name not in best or fit > float(best[name][3]):
            best[name] = shot, str(x), str(y), str(fit)
    names = onscreen.pieces(onscreen.pictures())
    FOUND.write_text("".join("\t".join((n, *best[n])) + "\n" for n in names if n in best), encoding="utf-8")
    missing = [n for n in names if n not in best and n not in onscreen.blank()]
    print(f"{len(names) - len(missing)}/{len(names)} pictures and pieces found on the shots (or blank) -> "
          f"{FOUND.relative_to(ROOT)}")
    if a.missing:
        print(" ".join(missing))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["run", "lines", "pictures"])
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--only")
    ap.add_argument("--extra", action="store_true", help="the directed runs of EXTRA instead")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--missing", action="store_true")
    ap.add_argument("--jobs", type=int, default=5, help="emulators at a time, ~300 MB each")
    a = ap.parse_args()
    return {"run": run, "lines": lines, "pictures": pictures}[a.what](a)


if __name__ == "__main__":
    sys.exit(main())
