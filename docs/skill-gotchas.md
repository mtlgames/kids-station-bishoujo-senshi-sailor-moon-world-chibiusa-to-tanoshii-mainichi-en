# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- references/emulator-qa.md: `emu.py --selfcheck` on this PS1 game fails at its default frame 900 and still at 2000, because logos and notices take no input until ~frame 3200; `--mash-key circle --frames 3400` passes. Make one contact sheet of an idle boot first to pick the frame.
- scripts/setup_repo.py: `--rom` takes one file; a cue + bin disc needs its second `rom.sha1` line written by hand.
