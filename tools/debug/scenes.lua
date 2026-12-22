-- Scene table for warp.lua; scenes.tsv holds each scene's proof byte and frame budget. Fields:
--   script   event script to enter (1-7, 201-237)
--   vars     { {bank, index, value [, last index]}, .. } written before it loads
--   mark     the place in the script: { op = 0xA6, nth = 2 [, arg = first word after the opcode's 10] } or
--            { pads = true, nth = 1 } (the nth place that reads the pad). The warp presses `keys` (default circle, `gap`
--            frames apart) until the script gets there. No mark: reached once the scene's images are loaded.
--            any = true instead of nth: any of the places will do
--   hold     like vars, but written every frame until the mark is reached: what the script draws at random
--   poke     { {offset, value}, .. } bytes changed in the loaded script, for a draw that is used in the same frame
--   via      { mark = .., press = { keys } }: an earlier place, and the keys to press there (a menu on the way)
--   after    keys pressed once at the mark, `after_gap` frames apart, to go further (menu pages, submenus)
--   settle   frames from there to the end of the run: the shot and the state are taken then
--   state    opening-overlay state instead of a script, step = { address, value } its sub-step; movie = 0/1 lets the
--            movies play (which opening is next)
--   save     { {offset, value [, last offset]}, .. } written into the save block at the title (layout: save.py)
--   message  memory-card message (M_CRD.CHM entry)
--   eyecatch MINI entry shown while the script loads; setup = command 96's progress at that time
local T = { scenes = {}, packs = {} }
local scenes = T.scenes

-- MINI.CHM entry each script loads; no two scripts share one. Script 7 loads none.
local PACKS = { [0] = 0x00, [1] = 0x01, [2] = 0x0A, [3] = 0x4B, [4] = 0x50, [5] = 0x4F, [6] = 0x13,
  [226] = 0xED, [227] = 0xE8, [228] = 0xEB, [229] = 0xEC, [230] = 0xE9, [231] = 0xEA, [232] = 0xE3, [233] = 0xE5,
  [234] = 0xE6, [235] = 0xE7, [236] = 0xE4, [237] = 0xE2 }
for n = 201, 225 do PACKS[n] = n end
T.packs = PACKS

-- Saved variables of bank 11 (docs/re/debug.md)
local V = 0x11
local PLAYED, FINISHED, MODE, PLACE, STICKER, BACK = 0x02, 0x59, 0x63, 0x64, 0x65, 0x85
local LOADED, EVENT_NO, GROUP, GAME, BATTLE = 0x89, 0x8E, 0x91, 0x92, 0x98
local ALL = { { V, PLAYED, 1, PLAYED + 35 }, { V, FINISHED, 1 } }
local STICKERS = { V, STICKER, 1, STICKER + 31 }

local function with(...)
  local out = {}
  for _, list in ipairs({ ... }) do
    if type(list[1]) == "table" then for _, v in ipairs(list) do out[#out + 1] = v end else out[#out + 1] = list end
  end
  return out
end
local function event(n, mode)
  return { { V, MODE, mode }, { V, EVENT_NO, n - 202 }, { V, BATTLE, mode == 0 and n > 225 and n or 0 } }
end

-- Opening overlay
scenes.logo_movie = { state = 0x00, movie = 0, settle = 1000 }
scenes.notice = { state = 0x10, step = { 0x80068321, 3 }, settle = 200 }
scenes.card_notice = { state = 0x11, step = { 0x80068324, 1 }, settle = 60 }
scenes.save_notice = { state = 0x11, step = { 0x80068324, 6 }, settle = 60 }
scenes.opening_movie_1 = { state = 0x20, movie = 0, settle = 1650 }  -- title logo
scenes.opening_movie_2 = { state = 0x20, movie = 1, settle = 2700 }  -- cast caption, only in this one
scenes.title = { state = 0x40, step = { 0x80068328, 0x11 }, settle = 60 }
scenes.parents = { state = 0x80, settle = 240 }
-- all counters at 99, skills at +50 and -50 (the difficulty words), two hours
scenes.parents_full = { state = 0x80, settle = 240, save = { { 4, 4 }, { 5, 99, 16 }, { 0x12, 50 }, { 0x14, 50 },
                        { 0x16, 50 }, { 0x18, 0xCE }, { 0x19, 0xFF }, { 0x1A, 0xCE }, { 0x1B, 0xFF } } }
for _, n in ipairs({ 1, 2, 4, 5, 7, 11, 12, 13, 14, 15, 16, 18, 19, 21, 23, 24, 26, 27, 28, 31, 32, 33, 34, 35 }) do
  scenes[string.format("card_%02d", n)] = { message = n, settle = 60 }
end

-- Menus
scenes.main_menu = { mark = { pads = true } }
for page = 1, 4 do
  scenes["story_select_" .. page] = { script = 1, vars = with(ALL, { V, PLACE, page * 2 - 2 }), mark = { pads = true } }
end
scenes.story_quit = { script = 1, vars = with(ALL), keys = { "cross" }, mark = { op = 0xA6 } }
scenes.story_start = { script = 1, vars = with(ALL), mark = { op = 0xA6, nth = 2 } }
-- Rewards on coming back from a story: the first sticker (exactly 8 owned), a new one, the last one, and all 24 stories
-- played. The place's own four stickers must not all be owned. Marked by the wait of the reward's loop.
local function reward(stickers, place)
  return { script = 1, vars = with(ALL, { V, STICKER, 0, STICKER + 31 }, { V, STICKER, 1, STICKER + stickers - 1 },
           { V, PLACE, place }, { V, BACK, 1 }), mark = { op = 0x90, nth = 12 }, settle = 420 }
end
scenes.reward_first = reward(8, 0)
scenes.reward_sticker = reward(9, 2)
scenes.reward_last = reward(31, 7)
scenes.reward_finished = { script = 1, vars = with({ V, PLAYED, 1, PLAYED + 35 }, { V, FINISHED, 0 }),
                           mark = { op = 0x90, nth = 14 }, settle = 700 }
scenes.talk = { script = 2, mark = { pads = true } }
scenes.talk_page = { script = 2, mark = { pads = true }, after = { "square" }, settle = 120 }
scenes.talk_quit = { script = 2, keys = { "cross" }, mark = { op = 0xA6 } }
scenes.kana_team = { script = 3, mark = { pads = true } }
scenes.kana_ask = { script = 3, keys = { "square" }, mark = { op = 0xA6, nth = 2 }, settle = 300 }
scenes.kana_chart = { script = 3, keys = { "square", "circle" }, mark = { pads = true, nth = 2 }, settle = 200 }
scenes.stickers = { script = 4, vars = with(ALL, STICKERS), mark = { pads = true }, settle = 300 }
for group = 1, 6 do
  scenes["minigames_" .. group] = { script = 5, mark = { pads = true },
    vars = with(ALL, { V, BACK, 1 }, { V, EVENT_NO, group - 1 }, { V, GROUP, group - 1 }, { V, GAME, 0 }) }
end
scenes.other_games = { script = 6, vars = with(ALL, { V, LOADED, 1 }), mark = { pads = true } }
scenes.other_games_2 = { script = 6, vars = with(ALL, { V, LOADED, 1 }), mark = { pads = true }, after = { "triangle" },
                         settle = 180 }
scenes.goodbye ={ script = 7, mark = { op = 0x85, nth = 2 }, settle = 90 }
scenes.saving = { script = 7, mark = { op = 0x9C }, settle = 20 }
-- the game's own save on an empty card ("make new save data?" yes): leaves a real card in the run's memcard1.mcd
scenes.saved = { script = 7, mark = { op = 0x9C }, wait = 300, after = { "circle" }, settle = 900 }

-- Events: the first spoken line; the mini-game alone (MODE 1), waiting for the player; its "well done" animation
for n = 201, 237 do
  scenes["event_" .. n] = { script = n, vars = event(n, 0), mark = { op = 0x85, nth = 1 } }
end
for n = 202, 237 do
  if n ~= 219 and n ~= 223 then
    -- the first pad reads of 207 and 233 belong to other parts of the event
    local nth = n == 207 and 4 or n == 233 and 3 or 1
    scenes["game_" .. n] = { script = n, vars = event(n, 1), mark = { pads = true, nth = nth } }
  end
end
-- The questions come in random order and the draw depends on loading times, so on another build: no scene may count on
-- one button being right. The keys go round; 220 draws one of three fortunes, each with its own CB; in 235 f[1] is the
-- colour asked for (0 = orange) and f[2]-f[4] are the doors (2 = the orange one).
local ROUND = { "triangle", "square", "circle" }
local function doors(content) return { { 0x14, 1, 0 }, { 0x14, 2, content, 4 } } end
for _, n in ipairs({ 202, 203, 212, 213, 215, 216, 217, 219, 220, 221, 222, 223, 224, 235 }) do
  scenes["win_" .. n] = { script = n, vars = event(n, n == 219 and 0 or n == 223 and 0 or 1),
                          mark = { op = 0xCB, any = true }, settle = 45, keys = ROUND,
                          hold = n == 235 and doors(2) or nil }
end
-- 202 after a right answer, the line about the two pictures beside it (202:0ce9, traffic light and Earth), nth = its place
-- among the commands 85. The colour f[1] is held at 0 = blue; the flower is loaded in the frame of the draw, before the
-- hold takes effect, so its load (025c) reads the unused f[63] = 0 instead.
scenes.blue_202 = { script = 202, vars = event(202, 1), mark = { op = 0x85, nth = 28 }, settle = 200, keys = ROUND,
                    hold = { { 0x14, 1, 0 }, { 0x14, 0x63, 0 } }, poke = { { 0x267, 0x63 } } }
-- Yes/no questions inside events. 232 and 234-237 ask "try again?" after a lost game: 235 has no
-- right door here, and in 232, 234 and 236 the choice (bank 12 [CE]) is one that is never right (which button is wrong is
-- drawn at random). 207 asks at once when it is only a mini-game.
for _, n in ipairs({ 204, 207, 232, 233, 234, 235, 236, 237 }) do
  scenes["ask_" .. n] = { script = n, vars = event(n, n == 207 and 1 or 0), mark = { op = 0xA6 }, settle = 300,
                          keys = ROUND,
                          hold = n == 235 and doors(0) or (n == 232 or n == 234 or n == 236) and { { 0x12, 0xCE, 8 } } or nil }
end
-- Movies inside events: MK_00-MK_05, and the dance (DC_00)
for movie, n in pairs({ [0] = 234, [1] = 229, [2] = 227, [3] = 226, [4] = 230, [5] = 228 }) do
  scenes["transform_" .. movie] = { script = n, vars = event(n, 0), mark = { op = 0xD5, arg = movie }, settle = 620 }
end
scenes.dance_movie = { script = 6, vars = with(ALL, { V, LOADED, 1 }), mark = { op = 0xD5 }, settle = 2400,
                       via = { mark = { pads = true }, press = { "triangle", "square" } } }

-- Title cards shown while a story (171-178) or a battle (189-199) loads
-- and the rock-paper-scissors hand on the story cards: rock while loading (0A), scissors (0B), paper (0C)
for e = 171, 178 do
  scenes["eyecatch_" .. e] = { script = 202, vars = event(202, 0), eyecatch = e, setup = 0x0C, settle = 24 }
end
scenes.eyecatch_rock = { script = 202, vars = event(202, 0), eyecatch = 171, setup = 0x0A, settle = 24 }
scenes.eyecatch_scissors = { script = 202, vars = event(202, 0), eyecatch = 171, setup = 0x0B, settle = 24 }
for e, n in pairs({ [189] = 232, [190] = 237, [191] = 233, [192] = 235, [193] = 234, [194] = 236, [195] = 226,
                    [196] = 227, [197] = 228, [198] = 229, [199] = 230 }) do
  scenes["eyecatch_" .. e] = { script = n, vars = event(n, 0), eyecatch = e, setup = 0x21, settle = 230 }
end
for _, s in pairs(scenes) do  -- in a script, long enough for a full text box and the two plates of a question
  if s.script and not s.settle then s.settle = 300 end
end
scenes.main_menu.settle = 300
return T
