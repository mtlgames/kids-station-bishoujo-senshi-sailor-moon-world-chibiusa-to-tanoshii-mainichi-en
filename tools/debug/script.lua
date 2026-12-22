-- Walks an event script in memory instruction by instruction, so a scene can name "the 2nd A6 command" and find it in
-- any build. Same formats as tools/evscript.py (docs/re/scripts.md); tests/test_debug.py compares the two tables.
local ARGS = {
  [0x80] = "w", [0x81] = "w", [0x82] = "w", [0x83] = "w", [0x84] = "eeeeeeeee", [0x85] = "bt", [0x86] = "ebe",
  [0x87] = "eeeeeeee", [0x88] = "eeeeeee", [0x89] = "eee", [0x8A] = "wwbw", [0x8B] = "wwbw", [0x8C] = "e",
  [0x8D] = "eeee", [0x8E] = "e", [0x8F] = "b", [0x90] = "w", [0x91] = "bb", [0x92] = "bee", [0x93] = "se",
  [0x94] = "ee", [0x95] = "ee", [0x96] = "eesee", [0x97] = "e", [0x98] = "", [0x99] = "e", [0x9A] = "",
  [0x9B] = "bbb", [0x9C] = "e", [0x9D] = "b", [0x9E] = "b", [0x9F] = "e", [0xA0] = "", [0xA1] = "e", [0xA2] = "e",
  [0xA3] = "eb*", [0xA4] = "ee", [0xA5] = "e", [0xA6] = "e", [0xA7] = "e", [0xA8] = "", [0xA9] = "eee",
  [0xAA] = "eeeee", [0xAB] = "b", [0xAC] = "eeb", [0xAD] = "ebeeeebbb", [0xAE] = "", [0xAF] = "", [0xB0] = "wbw",
  [0xB1] = "", [0xB2] = "", [0xB3] = "", [0xB4] = "e", [0xB5] = "", [0xB6] = "s", [0xB7] = "e", [0xB8] = "",
  [0xB9] = "b", [0xBA] = "bbbbwwwwbb", [0xBB] = "bb", [0xBC] = "eeeeweeewebe", [0xBD] = "w", [0xBE] = "",
  [0xBF] = "eb*", [0xC0] = "eeeeeebe", [0xC1] = "eee", [0xC2] = "eeeeweeewebb", [0xC3] = "e", [0xC4] = "e",
  [0xC6] = "se", [0xC7] = "w", [0xC8] = "eeeeeeeeeeeb", [0xC9] = "eb*", [0xCA] = "eb*", [0xCB] = "", [0xCC] = "e",
  [0xCD] = "", [0xCE] = "e", [0xCF] = "wb", [0xD0] = "", [0xD1] = "bb", [0xD2] = "e", [0xD3] = "bbb",
  [0xD4] = "eeb", [0xD5] = "e", [0xD6] = "e", [0xD7] = "ws", [0xD8] = "ws", [0xD9] = "e", [0xDA] = "eeee",
  [0xDB] = "", [0xDC] = "eeeee", [0xDD] = "e",
}

local function extra(op, sub)
  local tens, ones = math.floor(sub / 10), sub % 10
  if op == 0xA3 then return tens <= 3 and ones <= 3 and "eeeee" or "ee" end
  if op == 0xBF then return sub < 18 and "e" or "" end
  if op == 0xC9 then
    return (sub == 0 or sub == 1 or sub == 10 or sub == 11 or sub == 20 or sub == 30) and "eeeee" or "ee"
  end
  return sub < 7 and "eeee" or ""
end

-- data: the script as a Lua string. Returns a list of { at = offset, op = opcode, pads = bool }, up to the first
-- thing that isn't an instruction (the stale bytes behind the script's end). pads: the instruction reads the pad.
local function walk(data)
  local pos, pads = 0, false
  local expr, command
  local function byte()
    pos = pos + 1
    return data:byte(pos) or error("end", 0)
  end
  local function word() return byte() + byte() * 256 end
  local logic
  -- One operand; returns the token after it.
  local function call(tok)
    if tok == 0x21 then return call(byte()) end  -- minus sign
    if tok == 0x10 then word()
    elseif (tok >= 0x11 and tok < 0x20) or tok == 0x24 then logic(byte())
    elseif tok >= 0x80 then command(tok)
    else return tok end
    return byte()
  end
  -- Precedence doesn't matter for finding the end: operands and operators alternate until 00 or a closing bracket.
  function logic(tok)
    tok = call(tok)
    while tok >= 0x20 and tok <= 0x30 and tok ~= 0x24 and tok ~= 0x25 do tok = call(byte()) end
    return tok
  end
  function expr()
    if logic(byte()) ~= 0 then error("expression", 0) end
  end
  local function str() while byte() ~= 0 do end end
  local function text()
    while true do
      local c = byte()
      if c == 0 then return end
      if c == 0x13 or (c >= 0x80 and c < 0xA0) or c >= 0xE0 then byte() end
    end
  end
  local READ = { b = byte, w = word, e = function() expr() end, s = str, t = text }
  function command(op)
    if op == 0x91 then pads = true end
    local todo, last = ARGS[op] or error("command", 0), nil
    local i = 1
    while i <= #todo do
      local k = todo:sub(i, i)
      if k == "*" then todo = todo:sub(1, i) .. extra(op, last) else last = READ[k]() end
      i = i + 1
    end
  end
  local out = {}
  local function step()
    local at, op = pos, byte()
    pads = false
    if op >= 0x80 then command(op)
    elseif op == 1 or op == 5 then expr(); word()
    elseif op == 6 or op == 7 then word()
    elseif op == 3 then expr()
    elseif op >= 0x11 and op <= 0x14 then
      expr()
      local how = byte()
      if how ~= 0x1E and how ~= 0x1F then expr() end
    elseif not (op == 0 or op == 2 or op == 4 or op == 8) then error("opcode", 0) end
    out[#out + 1] = { at = at, op = op, pads = pads }
  end
  while pos < #data do
    if not pcall(step) then break end
  end
  return out
end

return { walk = walk, ARGS = ARGS }
