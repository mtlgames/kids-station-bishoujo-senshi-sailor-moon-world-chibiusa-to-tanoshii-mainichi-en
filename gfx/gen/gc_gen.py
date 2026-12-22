"""Writes gfx/wordgame.tsv (docs/wordgames.md decides what every tile shows)."""
import sys

sys.path.insert(0, "tools")
import gfx

rows = []


def add(name, clear, box="-", size=0, style="plate", text="-"):
    rows.append([f"MINI/{name}", clear, box, str(size or 1), style, "0", text])


# event 209: romaji tiles and answer plates
TILES_209 = {7: "bo", 8: "u", 9: "shi", 12: "ni", 13: "n", 14: "g", 15: "yo", 22: "su", 23: "i", 24: "ka",
             31: "zu", 32: "me", 38: "tsu", 39: "mi", 40: "ki", 46: "ku", 47: "ru", 48: "ma"}
PLATES_209 = {19: "ningyo", 20: "ngyou", 21: "nigyou", 27: "ika", 28: "sui", 29: "suka", 35: "suzu", 36: "sume",
              37: "zume", 43: "tsuki", 44: "kimi", 45: "mitsu", 51: "kuma", 52: "ruma", 53: "kuru"}
TILE_CLEAR = "flat:6,6,20,39;flat:5,7,3,37;flat:24,7,3,37"
for n, t in TILES_209.items():
    add(f"209.{n}", TILE_CLEAR, "4,6,24,40", 20, "plate", t)
for n, t in PLATES_209.items():
    add(f"209.{n}", "flat:9,8,78,24", "9,6,78,28", 22, "plate", t)

# event 221: English letter tiles (picture 24 is the spare) and the answer buttons
TILES_221 = dict(zip(range(8, 25), "C A R F I SH CH E Y P EN IL V N PP LE -".split()))
for n, t in TILES_221.items():
    add(f"221.{n}", TILE_CLEAR, "-" if t == "-" else "5,6,22,40", 0 if t == "-" else 21, "wordgame_221", t)
for n, t in zip(range(26, 31), "SH R P I A".split()):
    add(f"221.{n}", "rows:16,6,40,24", "10,4,52,28", 22, "wordgame_221", t)

# event 233: shiritori plates. number: (offset of the game's highlight window on the plate, before, gold, after)
WORDS = {
    18: (28, "", "me", "gane"), 22: (68, "asaga", "o", ""), 23: (56, "wa", "ni", ""), 24: (68, "onigi", "ri", ""),
    25: (68, "niwato", "ri", ""), 26: (56, "ri", "su", ""), 27: (60, "sui", "ka", ""), 28: (60, "suzu", "me", ""),
    29: (80, "kasutanet", "to", ""), 30: (60, "mega", "ne", ""), 31: (60, "toke", "i", ""), 32: (56, "ne", "ko", ""),
    33: (56, "i", "ka", ""), 34: (56, "i", "nu", ""), 35: (68, "korok", "ke", ""), 36: (68, "kasute", "ra", ""),
    37: (76, "nuiguru", "mi", ""), 38: (68, "keshigo", "mu", ""), 39: (60, "raku", "da", ""),
    40: (60, "miru", "ku", ""), 41: (76, "mushimega", "ne", ""), 42: (56, "ku", "ma", ""),
    43: (60, "kuru", "ma", ""), 44: (68, "manbo", "u", ""), 45: (56, "u", "shi", ""), 46: (68, "shingo", "u", "")}
SIZE, BIG, OUT, GAP = 14, 17, 1.33, 3  # GAP: room for the popped sound, as between the kana
EMPTY = "paste:MINI/229.23:10,0,24,24"  # bare paper with the frame lines above and below
small = gfx.font("round", SIZE * 6, 650, 100)
big = gfx.font("round", BIG * 6, 650, 100)


def box(font, text, origin, base):
    """Box of a right-aligned row whose pen starts at x=origin on the baseline `base`."""
    right = origin + font.getbbox(text, anchor="ls")[2] / 6 + OUT
    cap = -font.getbbox("H", anchor="ls")[1] / 6
    high = 28
    return f"{round(right) - 200},{round(base - (high + cap) / 2)},200,{high}"


for n, (d, pre, gold, post) in WORDS.items():
    name = f"229.{n}"
    lead = GAP if pre else 0  # extra room before the gold sound
    tail = GAP if post else 0
    # pen position of the word that puts the gold sound in the middle of the window
    origin = d + 12 - (small.getlength(pre) + small.getlength(pre + gold)) / 12 - lead

    def frame(at, large):
        add(name, f"{EMPTY}:{at},0")
        o = origin + at - d
        for piece, before, extra in ((pre, "", 0), (post, pre + gold, lead + tail)):
            if piece:
                add(name, "-", box(small, piece, o + small.getlength(before) / 6 + extra, 16), SIZE, "wordgame_word",
                    piece)
        if large:
            start = at + 12 - big.getlength(gold) / 12
            add(name, "-", box(big, gold, start, 17), BIG, "wordgame_gold", gold)
        else:
            add(name, "-", box(small, gold, o + small.getlength(pre) / 6 + lead, 16), SIZE, "wordgame_gold", gold)

    for at, large in ((112, False), (136, True)) if post else ((136, True), (112, False)):
        frame(at, large)
    add(name, f"paste:MINI/{name}:0,0,112,24:0,0;rows:10,5,92,14;rows:10,19,92,1")
    for piece, before, extra in ((pre, "", 0), (gold, pre, lead), (post, pre + gold, lead + tail)):
        if piece:
            add(name, "-", box(small, piece, origin + small.getlength(before) / 6 + extra, 16), SIZE, "wordgame_word",
                piece)

# the two buttons: catch her, or let her go (names from glossary.md; `gfx.py check` compares them)
for n, style, text in ((73, "wordgame_red", "Don't Let Go"), (74, "wordgame_blue", "Let Go")):
    add(f"229.{n}", "empty:42,0,118,25;flat:42,25,112,4", "43,1,112,30", 22, style, text)

with open("gfx/wordgame.tsv", "w", encoding="utf-8", newline="\n") as f:
    for r in [gfx.FIELDS, *rows]:
        f.write("\t".join(r) + "\n")
print(len({r[0] for r in rows}), "pictures")
