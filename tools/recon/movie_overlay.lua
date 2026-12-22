-- Proof that captions can be drawn over a movie at run time (docs/re/disc.md, "Movies"): every decoded 16x240 strip
-- passes one call of LoadImage in EVENT.BIN; this sends it through nine instructions that paint rows 100-109 white.
--   emu.py build/marker.cue --script tools/debug/warp.lua --var "SCENE='dance_movie'" --var STAY=1
--          --script tools/recon/movie_overlay.lua --out work/qa/overlay --frames 5000 --sheet
-- Needs a disc with asm/text.asm: the routine sits in words that patch leaves free.
local M = WARP
local FREE, CALL, JAL_LOAD_IMAGE = 0x800122AC, 0x800664A8, 0x0C00AA45
local CODE = { 0x24A812C0, 0x250901E0, 0x240AFFFF, 0xAD0A0000, 0x25080004, 0x1509FFFD, 0, 0x0800AA45, 0 }
local done = false
L.on_frame(function(n)
  if done or M.u32(CALL) ~= JAL_LOAD_IMAGE or M.u32(FREE) ~= 0 then return end
  for i, w in ipairs(CODE) do M.w32(FREE + i * 4 - 4, w) end
  M.w32(CALL, 0x0C000000 + (FREE % 0x10000000) / 4)
  done = true
  L.log("OVERLAY frame " .. n)
end)
