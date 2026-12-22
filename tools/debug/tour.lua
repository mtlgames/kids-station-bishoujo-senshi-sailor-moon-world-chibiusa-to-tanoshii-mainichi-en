-- Plays a scene of warp.lua by itself and shoots what is new on the screen; run by tools/tour.py after warp.lua with
-- STAY=1 and PRESS={}. Keys are drawn from KEYS by SEED, GAP frames apart, and never before the line on the screen is
-- typed and shot. Ends when the script leaves for another one, or after LIMIT frames.
--   l_<frame>.png + "LINE <frame> <pc> <hex line 1>|<line 2>"   a text the box hasn't shown in this run, fully typed
--   p_<frame>.png + "PIC <frame> <pc>"                          a sprite that wasn't drawn before, once nothing moves
-- FORCE = { {bank, index, value}, .. } is written every frame: what the script draws at random (docs/re/debug.md).
-- SKILL = -50, 0, 50: held in the save block's six skills, so the event asks its easy, normal or hard questions (term A1).
-- KNOW = { ["<hex line 1>|<line 2>"] = "circle", .. }: the key to press while that text is up.
local M = WARP
local ffi = require("ffi")
local bit = require("bit")
local mem = PCSX.getMemPtr()
local LINES, TYPER, TYPING = 0x800759E8, 0x80075A6C, 7
local POOL, POOL_SIZE, POOL_AT = 0x8003EDC0, 24000, 0x80061EE8
local VM_BASE = 0x800177E8
local MOST = 90  -- pictures shot in one run

local seed = (SEED or 1) * 7919 + 13
local function draw(n) seed = (seed * 1103515245 + 12345) % 2147483648; return math.floor(seed / 65536) % n + 1 end
local keys = KEYS or { "circle", "circle", "circle", "triangle", "triangle", "square", "square", "up", "down", "left", "right" }

local function hexline(k)
  local s = ffi.string(mem + (LINES + 0x28 * k) % 0x200000, 0x28)
  return (s:match("^[^%z]*"):gsub(".", function(c) return string.format("%02x", c:byte()) end))
end

-- Sprites of the frame: { [clut and texture place] = screen place }, letters of the text box left out (12x12).
local function sprites()
  local out, at, stop = {}, nil, M.u32(POOL_AT)
  local off = stop - POOL
  if off <= 0 or off >= 2 * POOL_SIZE then return out end
  at = POOL + (off > POOL_SIZE and POOL_SIZE or 0)
  while at < stop do
    local len = M.u8(at + 3)
    if len == 0 or len > 16 then break end
    local code = bit.band(M.u8(at + 7), 0xFC)
    if code == 0x64 then
      if not (M.u16(at + 16) == 12 and M.u16(at + 18) == 12) then out[M.u32(at + 12)] = M.u32(at + 8) end
    elseif code == 0x2C then
      out[M.u32(at + 12) + (M.u16(at + 22) % 32) * 0x100000000] = M.u32(at + 8)
    end
    at = at + 4 * (len + 1)
  end
  return out
end

local start, base, last_key, typed, still = nil, nil, 0, 0, 0
local lines, seen, before, fresh, shots = {}, {}, {}, nil, 0
L.on_frame(function(n)
  local card = M.u32(0x8003E1D0)
  if SKILL and M.phase() ~= "boot" and card > 0x80010000 and card < 0x801FF000 then
    for k = 0, 5 do M.w16(card + 0x12 + 2 * k, SKILL % 0x10000) end
  end
  if M.phase() ~= "there" then return end
  if not start then start, base, last_key = n, M.u32(VM_BASE), n end
  if M.u32(VM_BASE) ~= base then L.log("LEFT " .. n); L.stop(); return end
  if n > start + (LIMIT or 30000) then L.log("LIMIT " .. n); L.stop(); return end
  for _, v in ipairs(FORCE or {}) do M.w16(M.var(v[1], v[2]), v[3]) end

  local text = hexline(0) .. "|" .. hexline(1)
  typed = M.u16(TYPER) ~= TYPING and typed + 1 or 0
  if typed == 4 and #text > 1 and not lines[text] then
    lines[text] = true
    L.shot(string.format("l_%06d.png", n))
    L.log(string.format("LINE %d %04x %s", n, M.pc(), text))
  end

  if n % 2 == 0 and shots < MOST then
    local now, moved = sprites(), false
    for key, place in pairs(now) do
      if before[key] ~= place then moved = true end
      if not seen[key] then seen[key] = true; fresh = fresh or n end
    end
    before = now
    still = moved and 0 or still + 1
    if fresh and n > fresh + 8 and (still >= 3 or n > fresh + 80) then
      fresh, shots = nil, shots + 1
      L.shot(string.format("p_%06d.png", n))
      L.log(string.format("PIC %d %04x", n, M.pc()))
    end
  end

  -- a yes/no question (command A6, 5 bytes) shows its two plates only after its line: look at them before answering
  local at = M.u32(VM_BASE) + M.pc()
  local asks = M.u8(at) == 0xA6 or M.u8(at - 5) == 0xA6
  if L.route_done() and typed > (asks and 110 or WAIT or 14) and n >= last_key + (GAP or 24) and not (fresh and n < last_key + 120) then
    last_key = n
    L.press(KNOW and KNOW[text] or keys[draw(#keys)], 5)
    L.press("-", 4)
  end
end)
