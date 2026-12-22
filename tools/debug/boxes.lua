-- For tools/boxcheck.py shots, after warp.lua on the marker disc: whenever a line has stood unchanged in the text box
-- for 24 frames, a shot b_<script>_<offset>.png named after the id in the line, and "FULL <line 1>|<line 2>" in the log.
local M = WARP
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local function row(a) return ffi.string(mem + a % 0x200000) end

local last, still, seen = "", 0, {}
L.on_frame(function(n)
  if M.phase() ~= "there" then return end
  local text = row(0x800759E8) .. "|" .. row(0x80075A10)
  still = text == last and still + 1 or 0
  last = text
  local script, at = text:match("^%((%d+):(%x+)%) ")
  if still == 24 and script and not seen[at] then
    seen[at] = true
    L.shot("b_" .. script .. "_" .. at .. ".png")
    L.log("FULL " .. text)
  end
end)
