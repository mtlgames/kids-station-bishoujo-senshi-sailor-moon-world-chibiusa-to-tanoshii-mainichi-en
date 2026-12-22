# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/emulator-qa.md: `emu.py --selfcheck` on this PS1 game fails at its default frame 900 and still at 2000, because logos and notices take no input until ~frame 3200; `--mash-key circle --frames 3400` passes. Make one contact sheet of an idle boot first to pick the frame.
- references/pipeline.md §Recon: PS1 archives can pad entries with stale bytes of older builds instead of zeros, so a linear disassembly "fails" at the end of nearly every script. Follow the control flow from offset 0 to find the real end; a loose copy of one entry on the disc proves it.
- references/pipeline.md §Recon: a script VM's argument layouts come fast from listing each command handler's calls to the few argument-fetch routines (byte, word, expression, string) in a RAM dump; "every jump lands on an instruction start" then proves the whole table at once.
- references/platform-ps1.md §Text: look at the whole font sheet before planning a VWF: this game ships an unused half-width Latin alphabet that its text routine already draws for single-byte codes.
- references/graphics.md §Survey: when every still uses one image format, decode all of them to labelled, deduplicated contact sheets: 1,668 images fit 14 sheets, and the survey is complete without a tour. Prefix the file names with the archive, or equal entry numbers overwrite each other.
- scripts/setup_repo.py: `--rom` takes one file; a cue + bin disc needs its second `rom.sha1` line written by hand.
