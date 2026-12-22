-- Debug warp: from a cold boot to any scene of scenes.lua, in ~2,300 frames plus the scene's own time. Notes and
-- addresses: docs/re/debug.md.
--   emu.py <cue> --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='event_202'" --frames 9000 --sheet
--   The run ends by itself once the scene is reached and has settled; --frames is only the budget.
--   Options, each --var NAME=1: STAY (don't end the run: go on with your own --mash or --route-str), TRACE (log the
--   script position at every change). PRESS={'cross'} and GAP=50 replace the scene's own keys and
--   the frames between them (to lose a mini-game, say). SETTLE=300 stays at least that long at the scene (a full
--   text box needs about 200). RAND=n seeds what the event draws at random. Under scene_states.py each run adds "scene, most sprite-packet bytes" to work/qa/pool.txt.
--   scene_states.py regen also passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached): this logs
--   "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time the check flips, and the last line must be SCENE_OK.
--   The check is the flag AND the scene's mark, so a run that stops short of its mark fails.
-- No --debugger needed: everything is polled at vsync.

local ffi = require("ffi")
local DIR = ROOT .. "tools/debug/"
local S, WALK = dofile(DIR .. "scenes.lua"), dofile(DIR .. "script.lua").walk
local mem = PCSX.getMemPtr()
local M = {}
function M.u8(a) return mem[a % 0x200000] end
function M.u16(a) return M.u8(a) + M.u8(a + 1) * 0x100 end
function M.u32(a) return M.u16(a) + M.u16(a + 2) * 0x10000 end
function M.w8(a, v) mem[a % 0x200000] = v % 256 end
function M.w16(a, v) M.w8(a, v); M.w8(a + 1, math.floor(v / 256)) end
function M.w32(a, v) M.w16(a, v % 0x10000); M.w16(a + 2, math.floor(v / 0x10000)) end
function M.bytes(a, s) for i = 1, #s do M.w8(a + i - 1, s:byte(i)) end end

-- The overlay in memory is known by its first string; both load at 0x80063E68.
local OVERLAY, OPENING, EVENT = 0x80063E68, 0x564F4D5C, 0x5441445C  -- "\MOV", "\DAT"
local OPEN_STATE = 0x8003E180  -- 00 logo movie, 10 health notice, 11 card check, 20 opening, 40 title, 50 leave, 80 parents
local MOVIE_CALLS, JAL_MOVIE = { 0x8006449C, 0x8006451C, 0x80064540 }, 0x0C019DCF  -- jal 0x8006773C
local MOVIE_TURN = 0x80068320  -- 0: OP_00 plays next, 1: OP_01
local BIOS_RAND = 0x80009010             -- state of the BIOS's rand(), the only one the game uses (command D1, EXE)
local LAST_DRAW = 0x80076418             -- D1 adds 1 to n-1 to it: never the last question again, never number 0 after a boot
local SAVE_PTR, PLAYED = 0x8003E1D0, 0x1E  -- save block; its byte 0x1E is set once the button lesson was seen
local MESSAGE, MESSAGE_DRAWN = 0x8003E1C8, 0x8003E1C4  -- memory-card message wanted, and the one last drawn
local NOT_LOADED, checked, stays = 0x1F, false, 0  -- stays: frames our message has been up
local VM_PC, VM_RUN, VM_SP, VM_BASE = 0x800177D8, 0x800177DC, 0x800177E4, 0x800177E8
local SETUP, PACK = 0x80075185, 0x80076468  -- command 96's progress (0 idle); the MINI entry it loaded
local MINI_TABLE = 0x800750F4  -- pointer to MINI.CHM's table of offsets and sizes
local BANKS = 0x8003E5C0       -- variable banks 11-14, 0x100 halfwords each
local STUB = 0xF000            -- free tail of the 64 KB script buffer, as a script offset

function M.var(bank, i) return BANKS + (bank - 0x11) * 0x200 + i * 2 end
function M.pc() return M.u32(VM_PC) - M.u32(VM_BASE) end
function M.in_event() return M.u32(OVERLAY) == EVENT and M.u16(VM_RUN) == 1 end

local function word(v) return string.char(v % 256, math.floor(v / 256) % 256) end
-- The game's own way out of an event: stop the voice, clear the box, fade, CC (load a script), wait B8, CD (enter it).
local function goto_script(n)
  local s = "\174\177\133" .. "\0\0" .. "\179" .. "\204\16" .. word(n) .. "\0"
  local loop = STUB + #s
  return s .. "\5\184\46\16\0\0\0" .. word(loop + 12) .. "\6" .. word(loop) .. "\205\0"
end

local scene = SCENE and SCENE ~= "" and (S.scenes[SCENE] or error("warp.lua: no scene " .. tostring(SCENE))) or nil
local phase, since, from_base = "boot", 0, nil
function M.phase() return phase end
function M.since() return since end
local function enter(p, n) phase, since = p, n; L.log("PHASE " .. p .. " frame " .. n) end

local function tap(key, gap) if L.route_done() then L.press(key, 6); L.press("-", gap) end end

-- The bytes [from, to) of the mark's instruction: the nth with that opcode, or the nth place that reads the pad
-- (reads closer than 0x40 bytes belong to one place). With m.any, a list of all of them.
local mark
local function find_mark(m)
  local ops, count, last, all = WALK(ffi.string(mem + M.u32(VM_BASE) % 0x200000, 0x10000)), 0, -0x40, {}
  for i, op in ipairs(ops) do
    local hit = false
    if m.pads then
      hit = op.pads and op.at >= last + 0x40
      if op.pads then last = op.at end
    else hit = op.op == m.op and (m.arg == nil or M.u16(M.u32(VM_BASE) + op.at + 2) == m.arg) end
    if hit then count = count + 1 end
    if hit and (m.any or count == (m.nth or 1)) then
      local after = ops[math.min(i + (m.pads and 3 or 1), #ops)]
      local range = { from = op.at, to = after.at + 1 }
      if not m.any then return range end
      all[#all + 1] = range
    end
  end
  if #all > 0 then return all end
  error(string.format("warp.lua: %s: no such mark in script %s", SCENE, tostring(scene.script)), 0)
end

local via  -- true once the script came by scene.via.mark and its keys are queued
local function at_via()
  via = via or find_mark(scene.via.mark)
  local pc = M.pc()
  if via == true or pc < via.from or pc > via.to then return end
  via = true
  for _, k in ipairs(scene.via.press) do L.press("-", 60); L.press(k, 6) end
  L.press("-", 60)
end

local function at_mark()
  if not scene then return true end
  if scene.message then return stays >= 60 and M.u32(MESSAGE_DRAWN) == scene.message end
  if scene.state then
    return M.u32(OVERLAY) == OPENING and M.u8(OPEN_STATE) == scene.state
      and (not scene.step or M.u8(scene.step[1]) == scene.step[2])
  end
  if scene.eyecatch then return phase == "jump" and M.u8(SETUP) == scene.setup end
  if phase ~= "there" then return false end
  if not scene.mark then return true end
  mark = mark or find_mark(scene.mark)
  local pc = M.pc()
  for _, range in ipairs(scene.mark.any and mark or { mark }) do
    if pc >= range.from and pc <= range.to then return true end
  end
  return false
end

local function opening(n)
  local st = M.u8(OPEN_STATE)
  if scene and scene.message and st == 0x11 then
    -- While the game checks the card it writes the message anew every frame. Force ours only once the check is over
    -- (an empty card ends on NOT_LOADED, a yes/no question), and count how long it stays without help.
    if M.u8(0x80068324) < 4 then tap("circle", 24) end  -- past the first notice, into the card check
    checked = checked or M.u32(MESSAGE_DRAWN) == NOT_LOADED
    if checked then
      if M.u32(MESSAGE) ~= scene.message then M.w32(MESSAGE, scene.message); stays = 0 else stays = stays + 1 end
    end
    return
  end
  if scene and scene.movie then M.w8(MOVIE_TURN, scene.movie) end
  if scene and scene.state == 0x80 and st == 0x40 then
    for _, v in ipairs(scene.save or {}) do
      for i = v[1], v[3] or v[1] do M.w8(M.u32(SAVE_PTR) + i, v[2]) end
    end
    M.w8(OPEN_STATE, 0x80)
  end
  if st == 0x50 and M.u32(SAVE_PTR) ~= 0 then M.w8(M.u32(SAVE_PTR) + PLAYED, 1) end
  if not (scene and scene.state == st and (st ~= 0x11 or at_mark())) then tap("circle", 24) end
end

local function set(vars)
  for _, v in ipairs(vars or {}) do
    for i = v[2], v[4] or v[2] do M.w16(M.var(v[1], i), v[3]) end
  end
end

local function jump(n)
  local base = M.u32(VM_BASE)
  set(scene.vars)
  if scene.eyecatch then  -- stories draw one of entries 171-178 at random: make all eight the wanted one
    local t = M.u32(MINI_TABLE)
    local off, size = M.u32(t + scene.eyecatch * 8), M.u32(t + scene.eyecatch * 8 + 4)
    if scene.eyecatch < 180 then
      for e = 171, 178 do M.w32(t + e * 8, off); M.w32(t + e * 8 + 4, size) end
    end
  end
  from_base = from_base or base
  M.bytes(base + STUB, goto_script(scene.script))
  M.w32(VM_SP, 0)
  M.w32(VM_PC, base + STUB)
end

-- Sprite packets go into one of two buffers of POOL_SIZE bytes; peak = the most a frame has used.
local POOL, POOL_SIZE, POOL_AT, peak = 0x8003EDC0, 24000, 0x80061EE8, 0
local last_ok, last_pc, last_setup, reached, keyed
L.on_frame(function(n)
  local used = M.u32(POOL_AT) - POOL
  if used >= 0 and used < 2 * POOL_SIZE then peak = math.max(peak, used % POOL_SIZE) end
  if phase == "boot" then
    if not (scene and scene.movie) then
      for _, a in ipairs(MOVIE_CALLS) do if M.u32(a) == JAL_MOVIE then M.w32(a, 0) end end
    end
    if M.u32(OVERLAY) == OPENING then opening(n)
    elseif M.in_event() and M.u8(SETUP) == 0 and M.pc() > 0x100 then enter("menu", n) end
  elseif phase == "menu" then
    if not (scene and scene.script) then
      for _, v in ipairs(scene and scene.vars or {}) do M.w16(M.var(v[1], v[2]), v[3]) end
      from_base = M.u32(VM_BASE)
      enter("there", n)
    elseif n > since + 30 then
      if RAND then  -- the game never seeds it: runs of the same length draw the same
        M.w32(BIOS_RAND, RAND)
        M.w32(LAST_DRAW, RAND % 60)
      end
      jump(n)
      enter("jump", n)
    end
  elseif phase == "jump" then
    if M.u32(VM_BASE) ~= from_base then
      if not scene.eyecatch and M.u8(SETUP) == 0 and M.pc() > 0x31
         and (S.packs[scene.script] == nil or M.u8(PACK) == S.packs[scene.script]) then
        for _, v in ipairs(scene.poke or {}) do M.w8(M.u32(VM_BASE) + v[1], v[2]) end
        enter("there", n)
      end
    elseif M.pc() < STUB and n > since + 60 then
      jump(n); since = n  -- the interpreter was running and wrote its own position back: again
      L.log("RETRY frame " .. n)
    end
  end
  if scene and not reached then
    if phase == "there" then set(scene.hold) end  -- what the script drew at random, until the scene is reached
    if scene.via and phase == "there" then at_via() end
    if at_mark() then reached = n; L.log("REACHED frame " .. n)
    elseif phase == "there" and L.route_done() then
      for _, k in ipairs(PRESS or scene.keys or { "circle" }) do L.press(k, 6); L.press("-", GAP or scene.gap or 20) end
    end
  end
  if reached and scene and scene.after and not keyed and n >= reached + (scene.wait or 60) then
    keyed = n
    for _, k in ipairs(scene.after) do L.press(k, 6); L.press("-", scene.after_gap or 90) end
  end
  if TRACE and M.in_event() and (M.pc() ~= last_pc or M.u8(SETUP) ~= last_setup) then
    last_pc, last_setup = M.pc(), M.u8(SETUP)
    L.log(string.format("PC %d pack %02x %04x setup %02x", n, M.u8(PACK), last_pc, last_setup))
  end
  -- A script waiting for the pad passes its mark once a round, and `after` keys leave it: once the mark was reached,
  -- the scene is proven by its flag alone.
  local ok = (reached or at_mark()) and (not SCENE_FLAG or M.u8(SCENE_FLAG) == SCENE_VAL)
  if SCENE_FLAG and ok ~= last_ok then
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
    last_ok = ok
  end
  if scene and reached and not STAY and (not scene.after or (keyed and L.route_done()))
     and n >= (keyed or reached) + math.max(scene.settle or 60, SETTLE or 0) then
    local f = SCENE_FLAG and io.open(ROOT .. "work/qa/pool.txt", "a")
    if f then f:write(string.format("%s\t%d\n", SCENE, peak)); f:close() end
    L.stop()
  end
end)
WARP = M
