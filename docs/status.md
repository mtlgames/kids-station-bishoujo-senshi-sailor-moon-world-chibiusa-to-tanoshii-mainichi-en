# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup done 2026-12-22). Last build: none yet.
- **Done:** Phase 0: hooks, `tools/check.py`, `rom.sha1`, PCSX-Redux QA fork + BIOS, mkpsxiso, armips and xdelta3 are in place. On the original disc, `emu.py --selfcheck --mash-key circle --frames 3400` passes (boot, input, Lua) and `tools/routes/boot.txt` reaches the title logo. The guard hook blocked the sed canary in-session. The owner's standing answers are D1-D8 in `docs/decisions.md`.
- **Next:** Phase 1 recon into `docs/re/`: earlier patches, disc file listing (`dumpsxiso`), executable and overlays, text encoding, pointer tables, compression, free space, graphics-text survey.
- **Seen so far (screenshots only, for the survey):** three boot notices, each with a kana message for children above a kanji one for parents; a "play in a bright room" notice; the "セーブちゅう" saving mark; the title logo inside the opening movie; the Kids Station logo with キッズステーション under the English.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) check that the PCSX-Redux window in `tools/pcsx/` takes your keyboard; this unattended run only proved input through headless `emu.py`. README placeholders stay until phase 9.
