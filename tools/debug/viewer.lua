-- String viewer: shows any text line of any event script in the game's own box. Run it through viewer.py, after
-- warp.lua with SCENE='main_menu'. VIEW_LIST = a file of "script offset length window" lines (offsets of command 85).
-- The script is loaded from the disc with the game's own command CC into the spare buffer; each line is then copied,
-- as it is on the disc, behind a command 85 in a small loop that runs in place of the menu script.
-- Log: "TEXT <script*0x10000+offset>", then "BOX <same> <hex of line 1>|<line 2>|<line 3>" read back from the game's
-- line buffers once the line is typed. With VIEW_SHOTS=1 a shot per line: t_<script>_<offset>.png.
local M = WARP
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local VM_PC, VM_SP, VM_BASE = 0x800177D8, 0x800177E4, 0x800177E8
local BUFFER_FLAG, BUFFER_A, BUFFER_B = 0x80072B24, 0x800751A0, 0x800751B4  -- CC loads into A when the flag is set
local TYPER, TYPING, LINES = 0x80075A6C, 7, 0x800759E8
local BLOCKS = { 0xF100, 0xF800 }  -- script offsets of two blocks used in turn

local list = {}
for line in assert(io.open(VIEW_LIST, "r")):lines() do
  local s, o, l, w = line:match("^(%d+) (%d+) (%d+) (%d+)")
  if s then list[#list + 1] = { script = tonumber(s), at = tonumber(o), len = tonumber(l), window = tonumber(w) } end
end

local function word(v) return string.char(v % 256, math.floor(v / 256) % 256) end
local block, idle_jump = 1, nil  -- idle_jump: address of the running loop's jump target
-- Write `code` and an idle loop to the block that isn't running, then point the running loop at it.
local function run(make)
  local base, at = M.u32(VM_BASE), BLOCKS[block]
  local code = make(at)
  local idle = at + #code
  M.bytes(base + at, code .. "\144\1\0" .. "\6" .. word(idle))
  if idle_jump then M.w16(idle_jump, at)
  else M.w32(VM_SP, 0); M.w32(VM_PC, base + at) end
  idle_jump, block = base + idle + 4, 3 - block
  return idle
end
local function load_script(n)
  return function(at)
    return "\204\16" .. word(n) .. "\0" .. "\5\184\46\16\0\0\0" .. word(at + 5 + 12) .. "\6" .. word(at + 5)
  end
end

local i, loaded, state, idle, since = 1, nil, "start", 0, 0
local function spare() return M.u32(M.u8(BUFFER_FLAG) ~= 0 and BUFFER_A or BUFFER_B) end
local function hexline(k)
  local s = ffi.string(mem + (LINES + 0x28 * k) % 0x200000, 0x28)
  return (s:match("^[^%z]*"):gsub(".", function(c) return string.format("%02x", c:byte()) end))
end

L.on_frame(function(n)
  if M.phase() ~= "there" or n < M.since() + 60 then return end
  local t = list[i]
  if state == "start" then
    idle, state, since = run(function() return "\177\133\0\0" end), "ready", n
    return
  end
  local pc = M.pc()
  local idling = pc >= idle and pc <= idle + 6
  if n > since + 1200 then
    L.fail(string.format("viewer: stuck in %s, string %d (%s), pc %04x idle %04x", state, i, t and t.at or "-", pc, idle))
    return
  end
  if state == "ready" and idling then
    if not t then L.log("VIEWED " .. #list); L.stop(); state = "end"; return end
    if loaded ~= t.script then
      idle, state, since, loaded = run(load_script(t.script)), "ready", n, t.script
      return
    end
    local text = ffi.string(mem + (spare() + t.at) % 0x200000, t.len)
    if text:byte(1) ~= 0x85 then L.fail(string.format("viewer: no text at %d:%04x", t.script, t.at)); return end
    -- window 0: the box doesn't hold the script up, so the next line needs no button
    idle, state, since = run(function() return "\133\0" .. text:sub(3) end), "typing", n
    L.log(string.format("TEXT %x", t.script * 0x10000 + t.at))
  elseif state == "typing" and idling and M.u16(TYPER) ~= TYPING then
    state, since = "drawn", n
  elseif state == "drawn" and n >= since + 2 then
    L.log(string.format("BOX %x %s|%s|%s", t.script * 0x10000 + t.at, hexline(0), hexline(1), hexline(2)))
    if VIEW_SHOTS then L.shot(string.format("t_%03d_%04x.png", t.script, t.at)) end
    i, state = i + 1, "ready"
    since = n
  end
end)
