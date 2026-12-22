# Kids Station: Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi English translation

Unofficial English fan translation of **Kids Station: Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi**
(PlayStation, Bandai, 2001): the source text and tools that build the patch.

A talking picture book for small children: eight stories with Chibiusa, Usagi and the other Sailor Guardians, full of
little games about colors, counting, manners and words.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Stories, mini-games, chats and sticker album (3,203 lines) | Translated |
| Menus, notices, memory-card messages, parents' screen, save title | Translated |
| Pictures with lettering: signs, cards, buttons, word tiles | Translated (redrawn) |
| Riddles of the shrine story | Translated: the letter tiles spell English words |
| "Take a letter away" and the word chain (shiritori) | Japanese words in Latin letters with their meaning, because the voices say them |
| Hiragana chart | The hiragana stay, with their reading and meaning: they are the lesson |
| Movies | English captions for the cast, the song title and the transformation calls; the karaoke bar of the dance movie says what each part of the song is about |
| Voices and songs | Japanese |
| Game logo, on the title screen and on the cards between scenes | Left in Japanese: there is no official English one |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Tables the redrawn pictures and movie captions are made from. |
| `glossary.md` | Binding names, terms and style rules. |
| `asm/` | The English text engine and the movie captions (MIPS assembly). |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (needs the dump in `rom/`). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched disc

Needs Python 3.12+ and your own dump of the Japanese game (SLPS-03317, one track).

```sh
git clone https://github.com/mtlgames/kids-station-bishoujo-senshi-sailor-moon-world-chibiusa-to-tanoshii-mainichi-en
cd kids-station-bishoujo-senshi-sailor-moon-world-chibiusa-to-tanoshii-mainichi-en
# copy your .bin and .cue to rom/, named as in rom.sha1
#   (.bin: 694,743,168 bytes, CRC32 7826EA27, MD5 69677932221118f590860d708fc8afeb,
#    SHA-1 a9c58ee96199b27924672cbb19207a310ee48278; the build refuses any other dump)
python -X utf8 build.py                                # -> build/sailor_moon_world_en.cue
python -X utf8 tools/check.py                          # tests + text lint
```

The tools it calls (mkpsxiso, armips, xdelta3) go into `tools/`; versions are in `AGENTS.md`.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Bandai's and is included only so
the translation can be checked against it. The game is (c) 2001 Bandai; Sailor Moon is (c) Naoko Takeuchi, Toei
Animation. This project is not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
