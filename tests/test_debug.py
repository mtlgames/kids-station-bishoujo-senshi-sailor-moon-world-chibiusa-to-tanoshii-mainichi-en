"""The debug tool without an emulator: its Lua side runs in the lua51.dll that PCSX-Redux ships."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import evscript  # noqa: E402
import save  # noqa: E402
import scene_table  # noqa: E402

EVP = ROOT / "work/disc/tree/DATA/EVE_M.EVP"
needs_files = pytest.mark.skipif(not (scene_table.DLL.is_file() and EVP.is_file()),
                                 reason="needs tools/pcsx and work/disc")


@needs_files
def test_lua_walker_matches_the_decoder():
    out = scene_table.lua(f"""
        local walk = dofile([[{(ROOT / 'tools/debug/script.lua').as_posix()}]]).walk
        local f = assert(io.open([[{EVP.as_posix()}]], "rb")); local d = f:read("*a"); f:close()
        local function u32(i) local a, b, c, e = d:byte(i + 1, i + 4); return a + b * 256 + c * 65536 + e * 16777216 end
        local out = {{}}
        for i = 0, u32(0) - 8, 8 do
          if u32(i + 4) > 0 then
            for _, s in ipairs(walk(d:sub(u32(i) + 1, u32(i) + u32(i + 4)))) do
              out[#out + 1] = string.format("%03d %04x %02x", i / 8, s.at, s.op)
            end
          end
        end
        return table.concat(out, "\\n")""")
    walked = {}
    for line in out.splitlines():
        name, at, op = line.split()
        walked.setdefault(name, []).append((int(at, 16), int(op, 16)))
    chars, n = evscript.char_table(), 0
    for name, data in evscript.scripts([]):
        want = [(at, op) for at, op, _ in evscript.Script(data, chars).sweep()]
        assert walked[name][:len(want)] == want, name
        n += len(want)
    assert n > 40000


@needs_files
def test_scene_table_is_complete():
    """scenes.tsv is current, and every script and every card message with letters has a scene."""
    assert scene_table.TABLE.read_text(encoding="utf-8") == scene_table.table(), "run tools/debug/scene_table.py"
    rows = scene_table.scenes()
    scripts = {int(name) for name, _ in evscript.scripts([])}
    assert scripts - {0} <= {script for _, script, _, _, _ in rows}
    survey = (ROOT / "docs/re/graphics.tsv").read_text(encoding="utf-8").splitlines()
    cards = {int(line.split("\t")[0].split("/")[1].split(".")[0]) for line in survey if line.startswith("M_CRD/")}
    assert cards and cards <= {message for _, _, message, _, _ in rows}


def test_saves_are_valid_and_read_back(tmp_path):
    for name, options in save.CASES.items():
        path = tmp_path / f"{name}.mcd"
        save.write(path, save.edit(save.Save(), **options))
        card = path.read_bytes()
        assert len(card) == 128 * 1024
        assert all(save.frame(card[i:i + 127]) == card[i:i + 128] for i in range(0, 36 * 128, 128))
        back = save.read(path)
        assert back.valid() and back.flag(0x65) == 1
    back.data[0x20] ^= 1
    assert not back.valid()


def test_flags_outside_the_save_are_refused():
    assert save.Save.offset(0x59) == 0x58
    with pytest.raises(ValueError):
        save.Save.offset(0x30)
