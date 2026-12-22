-- With warp.lua, SCENE='parents': the parents' screen with the play time TIME set (byte 4 of the save block: 0 no limit,
-- 1-4 = 30, 60, 90, 120 minutes). The screen listens to the second controller only, which emu.py doesn't press.
local M = WARP
L.on_frame(function()
  local card = M.u32(0x8003E1D0)
  if card > 0x80010000 and card < 0x801FF000 then M.w8(card + 4, TIME) end
end)
