# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/emulator-qa.md: `emu.py --selfcheck` on this PS1 game fails at its default frame 900 and still at 2000, because logos and notices take no input until ~frame 3200; `--mash-key circle --frames 3400` passes. Make one contact sheet of an idle boot first to pick the frame.
- references/pipeline.md §Recon: PS1 archives can pad entries with stale bytes of older builds instead of zeros, so a linear disassembly "fails" at the end of nearly every script. Follow the control flow from offset 0 to find the real end; a loose copy of one entry on the disc proves it.
- references/pipeline.md §Recon: a script VM's argument layouts come fast from listing each command handler's calls to the few argument-fetch routines (byte, word, expression, string) in a RAM dump; "every jump lands on an instruction start" then proves the whole table at once.
- references/platform-ps1.md §Text: look at the whole font sheet before planning a VWF: this game ships an unused half-width Latin alphabet that its text routine already draws for single-byte codes.
- references/graphics.md §Survey: when every still uses one image format, decode all of them to labelled, deduplicated contact sheets: 1,668 images fit 14 sheets, and the survey is complete without a tour. Prefix the file names with the archive, or equal entry numbers overwrite each other.
- references/emulator-qa.md §Debug tool: a script VM that loads the next script into a spare buffer gives both tools cheaply: the string viewer loads scripts there without entering them, and the warp writes the game's own "load, wait, enter" commands into the buffer's free tail, so no loader has to be called from Lua. 3,204 lines typed and compared in 90 s.
- references/emulator-qa.md §Debug tool: a flag byte alone passes scenes too early (the pack loads long before the menu is up). Make the warp add its own condition, the interpreter resting on a named instruction ("2nd yes/no command"), found by walking the script in Lua: it survives text edits, unlike an offset.
- references/emulator-qa.md §Debug tool: polling at vsync never sees a command that finishes within its frame, and sees a pad-reading loop only now and then. Mark the wait instruction, and latch the mark once reached.
- scripts/scene_states.py: a forced value can satisfy the RAM flag while the screen shows something else (24 memory-card messages passed with one picture). It should fail when two scenes give the same proof shot; `tools/debug/check.py` here does it. Look at the sheets once anyway: white flashes and missed logos pass too.
- scripts/emu.py: its Lua driver has a global `KEYS`; `--var KEYS=...` replaces it and every press fails with "unknown key". Name warp options something else.
- scripts/emu.py (PS1): the emulator ships `lua51.dll`; loaded with ctypes it runs the warp's Lua in pytest without an emulator (switch `faulthandler` off, LuaJIT's errors look like crashes to it).
- scripts/setup_repo.py: `--rom` takes one file; a cue + bin disc needs its second `rom.sha1` line written by hand.
