"""Writes gfx/memcard.tsv and gfx/notice.tsv with their style tables. Run from the repo root."""
import sys, json
sys.path.insert(0, 'tools')
from PIL import ImageFont

# ---- styles: the same classes in both groups ----
CLASSES = {  # class: (weight, outline width, align, size)
    'kid': (600, 2.0, 'l', 15),
    'btn': (650, 2.2, 'l', 16),
    'par': (500, 1.6, 'l', 13),
    'head': (600, 1.8, 'c', 13),
}
KID_PITCH, PAR_PITCH = 17, 15


def write(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        for r in rows:
            f.write('\t'.join(str(v) for v in r) + '\n')


def style_table(group, extra=()):
    rows = [['style', 'font', 'weight', 'fill', 'outline', 'width', 'outline2', 'width2', 'shear', 'align', 'leading']]
    fill, line = ('E6E6E6', '101010') if False else ('D5D5D5', '181818')
    for c, (weight, width, align, _) in CLASSES.items():
        rows.append([f'{group}_{c}', 'round', weight, fill, line, width, '-', '-', 0, align, 0])
    rows += extra
    write(f'gfx/styles/{group}.tsv', rows)


def wide(text, cls):
    weight, width, _, size = CLASSES[cls]
    f = ImageFont.truetype('fonts/Fredoka-VF.ttf', size * 6)
    f.set_variation_by_axes([weight, 100])
    return f.getlength(text) / 6 + 2 * width


class Screen:
    def __init__(self, group, name, clears):
        self.group, self.name = group, name
        self.clear = ';'.join(clears)
        self.rows = []

    def add(self, cls, x, y, w, h, text):
        size = CLASSES[cls][3]
        self.rows.append([self.name, self.clear if not self.rows else '-', f'{x},{y},{w},{h}', size,
                          f'{self.group}_{cls}', 0, text])

    def block(self, cls, lines, top, pitch):
        """Left-aligned lines, the block centred on the screen; "" is half a line."""
        most = max(wide(t, cls) for t in lines if t)
        if most > 310:
            print(f'{self.name}: {cls} line {most:.0f} px wide')
        x = max(4, int((320 - most) / 2))
        y = top
        for t in lines:
            if t:
                self.add(cls, x, y, 316 - x, 20, t)
                y += pitch
            else:
                y += pitch // 2

    def button(self, icon_x, icon_y, text):
        """A label right of an icon of 32x30 whose top left is given."""
        self.add('btn', icon_x + 33, icon_y + 5, 316 - icon_x - 33, 20, text)


def height(lines, pitch):
    return sum(pitch if t else pitch // 2 for t in lines) - pitch + 18


PRESS = 'Press this button.'
HEAD = 'For Parents'
NO_PULL = "Don't take out the memory card."
WAIT = 'Wait just a moment.'
POWER = ["Don't turn off the power, press reset,", 'or take out the memory card.']
P_PULL = 'Do not remove the memory card.'
P_POWER = ['Do not turn off the power, press RESET,', 'or remove the memory card.']
SLOT = 'The memory card in MEMORY CARD slot 1'
NO_CARD = ['There is no memory card in', 'MEMORY CARD slot 1.']


def again(what, ing):
    return [f"I couldn't {what}.", f"I'll try {ing} again, so", "d" + POWER[0][1:], POWER[1]]


# number: (kid lines, buttons, parent lines, (kid top, kid bottom) of the Japanese)
MEMCARD = {
    1: (["The memory card isn't ready yet.", '', 'May I get it ready?'], 'yn',
        [SLOT, 'is not formatted.', 'It needs to be formatted.', '', 'Format it?'], (17, 89)),
    2: (["I'll get the memory card ready", 'so we can save.', NO_PULL], None,
        [SLOT, 'will now be formatted.', P_PULL], (39, 92)),
    4: (["I won't get the memory card ready."], 'p',
        ['Formatting of the memory card in', 'MEMORY CARD slot 1 was canceled.'], (39, 59)),
    5: (["I'm saving to the memory card.", NO_PULL, WAIT], None,
        ['Writing data to the memory card.', P_PULL], (36, 88)),
    7: (["I couldn't save."], 'p', ['Save failed.'], (36, 55)),
    11: (["I'm checking the memory card."] + POWER + [WAIT], None,
         ['Checking the memory card.'] + P_POWER, (24, 93)),
    12: (["There's no memory card.", 'Put in a memory card that has', "this game's save data on it."], 'p',
         NO_CARD + ['Please insert a memory card that', 'has save data from this game.'], (30, 82)),
    13: (['The memory card is broken.'], 'p', [SLOT, 'is damaged.', 'Data cannot be loaded from it.'], (38, 58)),
    14: (['The save data is strange!', "I couldn't load it."], 'p',
         ['The save data is invalid.', 'It cannot be loaded.'], (25, 65)),
    15: (['The memory card is all full.', 'To save, you need a memory card', 'with 1 free block or more.'], 'p',
         [SLOT, 'has no free space.', 'To save, you need a memory card', 'with at least 1 free block.'], (11, 105)),
    16: (["I'm loading.", NO_PULL, WAIT], None, ['Loading.', P_PULL], (39, 96)),
    18: (["There's no memory card.", 'To save, put in a memory card', 'with 1 free block or more.'], 'p',
         NO_CARD + ['To save, you need a memory card', 'with at least 1 free block.'], (14, 88)),
    19: (['The memory card is broken.'], 'p', [SLOT, 'is damaged.', 'Data cannot be saved to it.'], (36, 56)),
    21: (['You can still play like this,', 'but nothing will be saved.', 'If you want to save,',
          'put in a memory card.', '', 'Go on without saving?'], 'yn',
         ['You can play on, but data will not be saved.', 'To save, insert a memory card in',
          'MEMORY CARD slot 1.', '', 'Continue without saving?'], (12, 105)),
    23: (["There's no save data on the card.", 'Make new save data?'], 'yn',
         ['There is no save data on the memory card.', 'Create new save data?'], (35, 73)),
    24: (['May I save over the old data?'], 'yn',
         ['Overwrite the previous save data?', '', 'If you overwrite it, the previous save',
          'data will be erased. Is that all right?'], (49, 69)),
    26: (["If I don't get the card ready,", "the data can't be saved. OK?"], 'yn',
         ['If you do not format the card,', 'your data cannot be saved.', 'Is that all right?'], (36, 73)),
    27: (["I didn't save."], 'p', ['No save data was created.'], (40, 60)),
    28: (["I didn't save over it."], 'p', ['The data was not overwritten.'], (40, 60)),
    31: (["I couldn't load.", 'When you want to load, put in a', "memory card with this game's data.", '',
          'Go on without loading?'], 'yn',
         ['Loading failed.', 'To load data, please insert a memory card', 'that has data from this game.', '',
          'Continue without loading?'], (10, 100)),
    32: (again('get it ready', 'getting it ready'), 'y',
         ['An error occurred.', 'Formatting will be tried again.'] + P_POWER, (16, 85)),
    33: (again('save', 'saving'), 'y', ['An error occurred.', 'Saving will be tried again.'] + P_POWER, (16, 85)),
    34: (again('load', 'loading'), 'y', ['An error occurred.', 'Loading will be tried again.'] + P_POWER, (16, 85)),
    35: (['All done loading.'], 'p', ['Loaded successfully.'], (46, 65)),
}


def memcard():
    measured = json.load(open('gfx/gen/ga_meas.json'))
    divider = {21: 146, 31: 142, 32: 132, 33: 125, 34: 132, 35: 134}
    rows = [['id', 'clear', 'box', 'size', 'style', 'turn', 'text']]
    for number, (kid, buttons, par, (top, bottom)) in MEMCARD.items():
        name = f'M_CRD/{number}.0'
        d = divider.get(number, measured[name]['div'][0])
        icons = measured[name]['icons']
        icon_y = icons['o'][1] - 4 if icons else None
        clears = ['empty:0,0,320,240', f'paste:{name}:14,{d},80,4:14,{d}', f'paste:{name}:213,{d},94,4:213,{d}']
        press_x = int((320 - 33 - wide(PRESS, 'btn')) / 2)
        if buttons == 'p':
            clears.append(f'paste:M_CRD/4.0:62,81,32,30:{press_x},{icon_y}')
        elif buttons == 'y':
            clears.append(f'paste:M_CRD/4.0:62,81,32,30:113,{icon_y}')
        elif buttons == 'yn':
            clears.append(f'paste:M_CRD/4.0:62,81,32,30:72,{icon_y}')
            clears.append(f'paste:M_CRD/23.0:152,88,31,30:152,{icon_y}')
        screen = Screen('memcard', name, clears)
        limit = icon_y if buttons else d - 6
        tall = height(kid, KID_PITCH)
        start = round((top + bottom - tall) / 2)
        start = max(3, min(start, limit - tall))
        screen.block('kid', kid, start, KID_PITCH)
        if buttons == 'p':
            screen.button(press_x, icon_y, PRESS)
        elif buttons == 'y':
            screen.button(113, icon_y, 'Yes')
        elif buttons == 'yn':
            screen.button(72, icon_y, 'Yes')
            screen.button(152, icon_y, 'No')
        screen.add('head', 98, d - 7, 113, 18, HEAD)
        screen.block('par', par, d + 7, PAR_PITCH)
        if d + 7 + height(par, PAR_PITCH) > 238:
            print(name, 'parent text ends at', d + 7 + height(par, PAR_PITCH))
        rows += screen.rows
    write('gfx/memcard.tsv', rows)
    style_table('memcard')


def notice():
    rows = [['id', 'clear', 'box', 'size', 'style', 'turn', 'text']]

    s = Screen('notice', 'KEIKOKU/0.0', ['empty:20,45,286,35', 'empty:28,95,266,94'])
    for y, size, text, x, w, cls in [(55, 18, '···· To all good children ····', 20, 280, 'title'),
                                     (101, 18, 'When you play video games,', 38, 270, 'body'),
                                     (131, 18, 'keep the room bright and', 38, 270, 'body'),
                                     (161, 18, 'sit far away from the TV!', 38, 270, 'body')]:
        s.rows.append([s.name, s.clear if not s.rows else '-', f'{x},{y},{w},24', size, f'notice_{cls}', 0, text])
    rows += s.rows

    px = 63
    s = Screen('notice', 'OP/2.0', ['paste:M_CRD/0.0:0,0,320,240:0,0', 'paste:OP/2.0:14,146,80,4:14,146',
                                    'paste:OP/2.0:213,146,94,4:213,146', f'paste:OP/2.0:62,100,32,30:{px},100'])
    s.block('kid', ['With a memory card, this game', 'can save what you do.', '',
                    'You can play without one, too!'], 27, KID_PITCH)
    s.button(px, 100, PRESS)
    s.add('head', 98, 139, 113, 18, HEAD)
    s.block('par', ['This game can save your progress', 'if you use a memory card.', '',
                    'You can also play without a memory card.'], 166, PAR_PITCH)
    rows += s.rows

    s = Screen('notice', 'OP/12.0', ['paste:M_CRD/0.0:0,0,320,240:0,0', 'paste:OP/12.0:223,22,89,48:223,22', 'paste:OP/12.0:216,71,96,49:216,71',
                                     'mask:229,30,83,20:F6ACCD,623139,D56283,DE83A4,94415A:1',
                                     'paste:OP/12.0:14,164,80,4:14,164', 'paste:OP/12.0:213,164,94,4:213,164',
                                     'paste:OP/12.0:123,127,32,30:123,127'])
    # the bubble sits at the right: the child's lines stay left of it
    for n, text in enumerate(['While you are playing,', 'when you see this mark,', 'never turn off the power,',
                              'press reset, or take out', 'the memory card!']):
        s.add('kid', 14, 18 + n * 20, 206, 20, text)
    s.button(123, 127, 'Yes')
    s.add('head', 98, 157, 113, 18, HEAD)
    s.block('par', ['While playing, when this mark is shown,', 'd' + P_POWER[0][1:], P_POWER[1]], 180, 16)
    s.rows.append([s.name, '-', '228,31,78,20', 17, 'notice_save', 0, 'Saving'])
    rows += s.rows
    write('gfx/notice.tsv', rows)
    style_table('notice', [
        ['notice_title', 'round', 600, 'E6E6E6', '101010', 1.2, '-', '-', 0, 'c', 0],
        ['notice_body', 'round', 500, 'E6E6E6', '101010', 1.2, '-', '-', 0, 'l', 0],
        ['notice_save', 'round', 700, 'F6ACCD', '623139', 1.4, '-', '-', 0, 'c', 0],
    ])


memcard()
notice()
