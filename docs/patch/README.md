# Kids Station: Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi - English translation v{VERSION}

Unofficial English fan translation of **Kids Station: Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi**
(PlayStation, Bandai, 2001, SLPS-03317).
Project page, source and bug reports:
https://github.com/mtlgames/kids-station-bishoujo-senshi-sailor-moon-world-chibiusa-to-tanoshii-mainichi-en

## What is translated

- All text: the eight stories and their mini-games, the chats, the sticker album, menus, notices, memory-card messages
  and the parents' screen.
- Pictures with lettering: signs, cards, buttons and letter tiles are redrawn in English.
- Movies: English captions for the cast, the song title and the transformation calls. The karaoke bar of the dance
  movie says in our own words what each part of the song is about.
- Word games: the riddles spell English words. "Take a letter away" and the word chain keep the Japanese words, in
  Latin letters with their meaning, because the voices say them.
- Left in Japanese: the voices and songs, the game's logo, and the hiragana chart (it teaches hiragana; the text gives
  each one's reading and meaning).

## Patching

The patch is an xdelta file for the .bin of the Redump dump. You need your own copy of the Japanese disc as .cue + .bin.

1. Check that your .bin matches:
   `Kids Station - Bishoujo Senshi Sailor Moon World - Chibiusa to Tanoshii Mainichi (Japan) (Controller Set).bin`
   {BASE}
2. Apply `Sailor_Moon_World_EN_v{VERSION}.xdelta` to it with Delta Patcher or xdeltaUI (Windows), or with xdelta3 (any system):
   `xdelta3 -d -B 694743168 -s "original .bin" Sailor_Moon_World_EN_v{VERSION}.xdelta "patched .bin"`
3. The patched file should be:
   {PATCHED}
4. Give the patched file the original's name and put it beside the .cue in place of the original.
5. Play the .cue in a PlayStation emulator. Tested in PCSX-Redux with a Japanese BIOS; not tested on a real console.

## Notes

- Start the game from a cold boot. Savestates made with the Japanese version bring back Japanese text and pictures;
  memory-card saves work.
- Circle means yes and cross means no. The game uses the four face buttons only.
- The parents' screen (play time, how your child is doing) opens with a face button of the second controller on the title
  screen.
- The memory-card save's title is "Sailor Moon World".
- Found a bug? Report it at
  https://github.com/mtlgames/kids-station-bishoujo-senshi-sailor-moon-world-chibiusa-to-tanoshii-mainichi-en/issues
  with a screenshot or a savestate.

## Credits

Translation, hacking and QA made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.
Lettering: Fredoka and Caveat Brush (SIL Open Font License).
The game is (c) 2001 Bandai; Sailor Moon is (c) Naoko Takeuchi, Toei Animation. This project is not affiliated with
them. Do not share patched discs.
