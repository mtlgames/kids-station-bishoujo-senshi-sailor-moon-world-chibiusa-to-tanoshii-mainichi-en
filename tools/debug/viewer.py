"""String viewer: show any dialogue line in the game's own box, from a cold boot, and check what the game drew.

    python -X utf8 tools/debug/viewer.py 202:048d [003:1382 ..]         one or a few lines, with shots
    python -X utf8 tools/debug/viewer.py --script 202 [--script 1]      whole scripts
    python -X utf8 tools/debug/viewer.py --all [--no-shots] [--jobs 6]  every non-empty line

A line's id is script:offset of its command 85 on the original disc, as in script/. The lines come from the disc being
run; --evp names the same disc's EVE_M.EVP (default: the unpacked original), whose lines are matched by their order. Each line is typed by the game,
then its line buffers are read back and compared with the decoder: exit 1 if any line is missing or differs.
Output (--out, default work/qa/viewer): strings.tsv (id, address: input of textcover.py), run_NN/log.txt and, unless
--no-shots, run_NN/t_<script>_<offset>.png.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import evscript  # noqa: E402
from engine import ASCII_CODE  # noqa: E402
from skill import SKILL  # noqa: E402

BUFFER = 0x28   # bytes of a line buffer
COST, SLOW = 50, 3  # frames a line and each of its bytes take at most on average (load of a script included)


def unpacked(raw, chars):
    """The bytes the game's typer gets for a packed text (0x8001771C)."""
    out, i, plain = b"", 0, False
    while raw[i]:
        c = raw[i]
        if c == ASCII_CODE:
            plain, i = True, i + 1
        elif c == 0x13:
            out, i = out + raw[i + 1:i + 2], i + 2
        elif c < 0x40 or plain and c < 0x80:
            out, i = out + raw[i:i + 1], i + 1
        elif c < 0x80 or 0xA0 <= c < 0xE0:
            out, i = out + chars[c - 0x40], i + 1
        else:
            out, i = out + raw[i:i + 2], i + 2
    return out


def box(raw, chars):
    """The three line buffers after typing: 0D starts the next line, 15 ends the text."""
    text = unpacked(raw, chars).split(b"\x15")[0]
    lines, line, i = [], b"", 0
    while i < len(text):
        c = text[i]
        if c == 0x0D:
            lines, line, i = lines + [line], b"", i + 1
            continue
        step = 2 if 0x80 <= c < 0xA0 or c >= 0xE0 else 1
        line, i = line + text[i:i + step], i + step
    lines.append(line)
    return (lines + [b"", b"", b""])[:max(3, len(lines))]


def strings(evp):
    """(id, script, offset, length of the whole command, window byte, expected lines) of every non-empty line."""
    chars = evscript.char_table()

    def shown(evp):
        for name, data in evscript.scripts([evp] if evp else []):
            for at, op, values in evscript.Script(data, chars).sweep():
                if op == 0x85 and values[1][0]:
                    yield name, at, values

    for (name, first, _), (same, at, values) in zip(shown(None), shown(evp), strict=True):
        assert name == same, "the disc's scripts have other lines than the original's"
        raw = values[1][1]
        yield f"{name}:{first:04x}", int(name), at, 2 + len(raw), values[0], box(raw, chars)


def run(args, number, block):
    out = args.out / f"run_{number:02d}"
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("t_*.png"), *out.glob("log.txt")]:
        old.unlink()
    listing = out / "list.txt"
    listing.write_text("".join(f"{s} {at} {n} {w}\n" for _, s, at, n, w, _ in block), encoding="ascii")
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/emu.py"), str(args.rom), "--out", str(out),
           "--script", str(ROOT / "tools/debug/warp.lua"), "--script", str(ROOT / "tools/debug/viewer.lua"),
           "--var", "SCENE='main_menu'", "--var", f"VIEW_LIST=[[{listing.as_posix()}]]",
           "--frames", str(3000 + sum(COST + SLOW * n for _, _, _, n, _, _ in block))]
    if not args.no_shots:
        cmd += ["--var", "VIEW_SHOTS=1"]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = out / "log.txt"
    seen = {}
    for m in re.finditer(r"^BOX ([0-9a-f]+) (\S*)$", log.read_text(encoding="utf-8") if log.is_file() else "", re.M):
        seen[int(m[1], 16)] = [bytes.fromhex(h) for h in m[2].split("|")]
    bad = []
    for name, script, at, _, _, want in block:
        got = seen.get(script << 16 | at)
        if got is None:
            bad.append(f"{name} not shown")
        elif got != want:
            bad.append(f"{name} drew {got} instead of {want}")
    if r.returncode:
        bad.append(f"run_{number:02d}: emu.py exit {r.returncode}: {(r.stdout + r.stderr)[-400:]}")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--script", type=int, action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--rom", type=Path, help="cue to run (default: the original in rom/)")
    ap.add_argument("--evp", type=Path, help="EVE_M.EVP of that disc")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/viewer")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-shots", action="store_true")
    args = ap.parse_args()
    args.rom, args.out = args.rom or next((ROOT / "rom").glob("*.cue")), args.out.resolve()
    if args.rom.resolve().parent != ROOT / "rom" and not args.evp:
        ap.error("--rom needs --evp: the lines are looked up in that disc's scripts")
    if not (args.ids or args.script or args.all):
        ap.error("name ids, --script or --all")
    every = list(strings(args.evp))
    todo = [s for s in every if args.all or s[0] in args.ids or s[1] in args.script]
    unknown = set(args.ids) - {s[0] for s in todo}
    if unknown or not todo:
        sys.exit(f"no such line: {' '.join(sorted(unknown)) or 'nothing selected'}")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "strings.tsv").write_text("".join(f"{s[0]}\t0x{s[1] << 16 | s[2]:x}\n" for s in every),
                                          encoding="ascii")
    jobs = min(args.jobs, (len(todo) + 39) // 40)
    size = -(-len(todo) // jobs)
    blocks = [todo[i:i + size] for i in range(0, len(todo), size)]
    with ThreadPoolExecutor(jobs) as pool:
        bad = sum(pool.map(lambda b: run(args, *b), enumerate(blocks)), [])
    print(f"{len(todo) - len(bad)}/{len(todo)} lines typed by the game as decoded, {len(blocks)} runs -> {args.out}")
    for line in bad[:40]:
        print("MISS", line)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
