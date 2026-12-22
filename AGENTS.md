# Kids Station: Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi (PS1) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; `python tools/skill.py` prints its directory). Read it before ROM, text or QA work. Once after cloning: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/sailor_moon_world_en.cue (checks the dump against `rom.sha1` first; `--identity` proves the unedited rebuild equals the dump)
- Check:    `python -X utf8 tools/check.py`  (ROM hash, lints, tests, in parallel; `tests/test_changes.py` builds the disc and proves that only the intended entries, lines and code change; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/sailor_moon_world_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke` (before the first build: the same on the `.cue` in `rom/`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/sailor_moon_world_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 16000 --sheet` (names: `tools/debug/scenes.tsv`; the run ends by itself at the scene, `--var STAY=1` goes on; never ask the user to play to a scene)
- Scenes:   `python -X utf8 tools/debug/check.py [build/sailor_moon_world_en.cue]` (runs `scene_states.py regen` over all scenes and edited saves, and types every line; states and proof shots in `work/states`; default image: `rom/`)
- Line:     `python -X utf8 tools/debug/viewer.py 202:048d [--script 1] [--rom CUE --evp EVE_M.EVP]` (any dialogue line in the game's own box; ids: `tools/evscript.py text`)
- Marker:   `python -X utf8 tools/marker.py` -> build/marker.cue (every line shows its id); `python -X utf8 tools/boxcheck.py` = width gate (`shots` renews its proof from that disc)
- Text:     `python -X utf8 tools/batches.py fix FILE` (id, tab, English), `check`, `chapters`; review: `tools/review.py batch|story [NAME ..]`; all of phase 6: `python -X utf8 tools/translated.py` (`stale` names the reviews a text change made old)
- Pictures: tables in `gfx/` -> `python -X utf8 tools/gfx.py sheet OUT.png GROUP|NAME.. --zoom 2` (Japanese beside English), `check`; originals: `tools/images.py sheet`; into the archives: `tools/pictures.py`; colour only: `gfx/tints/tints.tsv` (`tools/tints.py`)
- Movies:   `gfx/movies/captions.tsv` -> `python -X utf8 tools/movies.py sheet OUT.png` (captions on their frames), `check`; drawn by `asm/movie.asm` + `tools/captions.py`; in the emulator: `sh tools/routes/movie_shots.sh` -> `work/qa/movies`
- Save:     `python -X utf8 tools/debug/save.py make OUT.mcd --stories --stickers` (memory card with any progress; load it with `--sav OUT.mcd --route tools/routes/load.txt`)
- QA:       `python -X utf8 tools/qa.py` (phase 8 gate, ~1 minute). After a new disc: `sh tools/routes/everything.sh 3` in the background (all emulator runs, resumable), `tools/qa.py sheets` (prints the review command), then the gate. Never wrap `tools/tour.py` or `tools/sheets.py` in `timeout`: it breaks their process pools
- Release:  `python -X utf8 tools/release.py --version X.Y --force` (phase 9; ~5 minutes: build, all gates, patch, re-apply, audit, zip in `release/`; zip README: `docs/patch/README.md`; never publish without the user). Japanese left on the disc: `tools/leftover.py`
- Playtest: `docs/playtester-brief.md`, findings in `docs/bugs.md`; start states: `work/play/start/`, battles `work/states/event_2NN.sstate`
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: the one `.cue` + `.bin` in `rom/` (single MODE2/2352 track; gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (release `qa-2`, `https://github.com/mtlgames/pcsx-redux/releases/download/qa-2/pcsx-redux-qa-70bd9f85-win64.zip`; gitignored), BIOS `tools/bios/scph5500.bin`. Disc tools: `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0). All come from the skill's `fetch_emu.py`; each has a `SOURCE.txt`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Unpacked disc: `work/disc/tree` (`python -X utf8 tools/unpack.py`; never edit it: changed files go through `changes()` in `build.py`). Archives: `tools/archive.py`; disc writer: `tools/disc.py`. Event scripts: `tools/evscript.py`; DVE images: `tools/dve.py`; graphics-text rows: `docs/re/graphics.tsv`; recon helpers: `tools/recon/`.
- Text: `script/NNN.tsv`, one per event script, and `system.tsv` (save title); columns id, voice, en, jp. `python -X utf8 tools/gametext.py dump` rewrites them from the disc and keeps the English; `build.py` inserts it. English text engine: `asm/text.asm` + `tools/engine.py` + `tools/font/glyphs.txt` (`docs/re/text.md`). The character table is read from the EXE, there is no `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Boot: logos and notices run to ~frame 3200, then circle advances three notices (circle = yes, cross = no) into the opening movie. Earlier presses did nothing. `tools/routes/boot.txt` does this and ends on the title logo. Cross skips the opening movie.
- Never pipe `emu.py` through tail/head (the guard blocks it): redirect to a file and read its exit code. Run independent emulator jobs in parallel (`pool.py`, or `&` + `wait` on each PID).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
