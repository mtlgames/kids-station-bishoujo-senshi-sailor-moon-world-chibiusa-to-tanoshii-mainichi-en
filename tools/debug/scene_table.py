"""Write tools/debug/scenes.tsv (the input of scene_states.py regen) from scenes.lua. Run after every change there:

    python -X utf8 tools/debug/scene_table.py

tests/test_debug.py fails while the file is out of date.
"""
import ctypes
import faulthandler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DLL = ROOT / "tools/pcsx/lua51.dll"  # the emulator's own LuaJIT
SCENES, TABLE = ROOT / "tools/debug/scenes.lua", ROOT / "tools/debug/scenes.tsv"
FRAMES = {"opening": 6000, "card": 6000, "menu": 14000, "title": 6000, "event": 16000}
HEAD = """\
# Written by tools/debug/scene_table.py from scenes.lua, where each scene is explained. scene, proof byte, frame budget.
# Proof bytes, all written by the game: 80076468 = MINI.CHM entry of the running event, 8003E180 = state of the
# opening overlay, 8003E1C4 = memory-card message drawn, 80075185 = progress of the scene load (title cards).
# warp.lua adds its own condition, the scene's mark, and ends each run itself: the budget is only an upper limit.
"""


def lua(code):
    """Run Lua code that returns one string."""
    lib = ctypes.CDLL(str(DLL))
    lib.luaL_newstate.restype = ctypes.c_void_p
    lib.lua_tolstring.restype = ctypes.c_char_p
    for name in ("luaL_openlibs", "lua_close"):
        getattr(lib, name).argtypes = [ctypes.c_void_p]
    lib.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.lua_pcall.argtypes = [ctypes.c_void_p] + [ctypes.c_int] * 3
    lib.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    faulthandler.disable()  # LuaJIT unwinds pcall errors with a Windows exception, which pytest would dump as a crash
    state = lib.luaL_newstate()
    try:
        lib.luaL_openlibs(state)
        failed = lib.luaL_loadstring(state, code.encode()) or lib.lua_pcall(state, 0, 1, 0)
        out = lib.lua_tolstring(state, -1, None).decode()
    finally:
        lib.lua_close(state)
    if failed:
        raise RuntimeError(out)
    return out


def scenes():
    """(name, script or -1, card message or -1, kind, proof byte) of every scene, sorted."""
    out = lua(f"""
        local S = dofile([[{SCENES.as_posix()}]])
        local out = {{}}
        for name, s in pairs(S.scenes) do
          local kind, flag
          if s.message then kind, flag = "card", string.format("8003E1C4=%02X", s.message)
          elseif s.state then kind, flag = "opening", string.format("8003E180=%02X", s.state)
          elseif s.eyecatch then kind, flag = "title", string.format("80075185=%02X", s.setup)
          else
            kind = (s.script or 0) < 200 and "menu" or "event"
            flag = string.format("80076468=%02X", S.packs[s.script or 0] or 0xFF)  -- script 7 loads no entry
          end
          out[#out + 1] = table.concat({{ name, s.script or -1, s.message or -1, kind, flag }}, " ")
        end
        return table.concat(out, "\\n")""")
    rows = [line.split() for line in out.splitlines()]
    order = list(FRAMES)
    return sorted(((n, int(s), int(m), k, f) for n, s, m, k, f in rows), key=lambda r: (order.index(r[3]), r[0]))


def table():
    return HEAD + "".join(f"{name}\t{flag}\t{FRAMES[kind]}\n" for name, _, _, kind, flag in scenes())


if __name__ == "__main__":
    TABLE.write_text(table(), encoding="utf-8", newline="\n")
    print(len(scenes()), "scenes in", TABLE.relative_to(ROOT))
