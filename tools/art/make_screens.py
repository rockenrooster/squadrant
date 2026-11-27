"""Concept pictures of the main screens (ART_DIRECTION 8, GAME_DESIGN 10), drawn with PIL in the game's own stencil
face (read from design/vector_font.txt) at phone size, 2400 x 1080. They are layout and skin targets, not assets.

    python -I -B tools/art/make_screens.py        writes docs/concept/screen_*.png
"""
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CON = os.path.join(ROOT, 'docs', 'concept')
W, H = 2400, 1080
INK, PAPER, HAZ = (10, 12, 20), (242, 237, 224), (255, 210, 30)
SEATS = [(255, 138, 31), (46, 148, 255), (255, 210, 30), (156, 255, 46)]
RARITY = {'issue': (154, 160, 168), 'shop': (90, 212, 106), 'custom': (74, 168, 255), 'prototype': (180, 107, 255), 'illegal': (255, 200, 58)}
GREEN, RED, BLUE, GREY = (90, 240, 120), (255, 70, 80), (120, 210, 255), (150, 156, 168)
D36 = '0123456789abcdefghijklmnopqrstuvwxyz'
FONT = {}
for ln in open(os.path.join(ROOT, 'design', 'vector_font.txt'), encoding='ascii'):
    ln = ln.rstrip('\n')
    if ln and not ln.startswith('//'):
        FONT[ln[0]] = [[(D36.index(p[0]), D36.index(p[1])) for p in st.split(' ')] for st in ln[2:].split('|')]
ROBOTO = os.path.join(ROOT, '..', 'Lightwell', 'assets', 'font', 'Roboto-Black.ttf')
BG = Image.open(os.path.join(CON, 'look_B_clean.png')).convert('RGB')


def T(d, s, x, y, size, fill, anchor='l'):
    """Stencil text; size is the cap height in pixels, y its top."""
    u = size / 24.0
    w = len(s) * 24 * u - 8 * u
    x = x - w / 2 if anchor == 'm' else x - w if anchor == 'r' else x
    for ch in s.upper():
        for st in FONT.get(ch, []):
            d.line([(x + px * u, y + (24 - py) * u) for px, py in st], fill=fill, width=max(2, int(round(3.4 * u))), joint='curve')
        x += 24 * u
    return x


def t(d, s, x, y, size, fill, anchor='la'):
    d.text((x, y), s, font=ImageFont.truetype(ROBOTO, size), fill=fill, anchor=anchor)


def screen(blur=14, dark=0.42):
    im = ImageEnhance.Brightness(BG.filter(ImageFilter.GaussianBlur(blur))).enhance(dark).convert('RGBA')
    return im, ImageDraw.Draw(im, 'RGBA')


def panel(d, box, accent=None, fill=(10, 12, 20, 200), r=22, w=5):
    d.rounded_rectangle(box, r, fill=fill, outline=accent, width=w if accent else 0)


def button(d, box, label, accent, primary=False, pressed=False, size=40, disabled=False):
    x0, y0, x1, y1 = box
    if pressed:                                     # the pressed state: fill, outline and size all change
        g = (x1 - x0) * 0.02
        box = (x0 + g, y0 + g, x1 - g, y1 - g)
        d.rounded_rectangle(box, 20, fill=accent, outline=(255, 255, 255), width=6)
        col = INK
    elif primary:
        d.rounded_rectangle(box, 20, fill=accent)
        col = INK
    else:
        d.rounded_rectangle(box, 20, fill=(10, 12, 20, 210), outline=accent if not disabled else (90, 94, 104), width=5)
        col = accent if not disabled else (90, 94, 104)
    T(d, label, (box[0] + box[2]) / 2, (box[1] + box[3]) / 2 - size / 2, size, col, 'm')


def stripe(d, box, a=HAZ, b=INK, step=44):
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=b)
    h = y1 - y0
    x = x0 - h
    while x < x1:
        d.polygon([(max(x0, min(x1, p)), q) for p, q in ((x, y1), (x + step / 2, y1), (x + step / 2 + h, y0), (x + h, y0))], fill=a)
        x += step


def quadrant(d, cx, cy, r, lit=(1, 1, 1, 1), width=None, cols=SEATS):
    """The game's mark: a ring cut in four by a diagonal cross, up, right, down, left."""
    width = width or max(4, int(r * 0.26))
    for k, (a0, col) in enumerate(zip((225, 315, 45, 135), (cols[0], cols[1], cols[2], cols[3]))):
        c = col if lit[k] else (60, 64, 76)
        d.arc((cx - r, cy - r, cx + r, cy + r), a0 + 6, a0 + 84, fill=c, width=width)


def stars(d, x, y, n, r=20):
    for k in range(3):
        quadrant(d, x + k * (r * 2.5), y, r, lit=(1, 1, 1, 1) if k < n else (0, 0, 0, 0), cols=[HAZ] * 4)


def paper(im, box, angle=-1.5):
    x0, y0, x1, y1 = box
    sheet = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheet)
    sd.rounded_rectangle((0, 0, x1 - x0 - 1, y1 - y0 - 1), 10, fill=PAPER + (255,))
    sd.ellipse((40, 40, 84, 84), fill=(60, 62, 70, 255))                   # the punch hole
    return sheet, sd, (x0, y0), angle


def stamp_paper(im, sheet, pos, angle):
    rot = sheet.rotate(angle, expand=True, resample=Image.BICUBIC)
    sh = Image.new('RGBA', rot.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), mask=rot.getchannel('A'))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)), (pos[0] + 14, pos[1] + 18))
    im.alpha_composite(rot, pos)


def chip(d, x, y, label, col, w=None, h=56, size=24, filled=False):
    w = w or (len(label) * size + 34)
    d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=col if filled else (10, 12, 20, 220), outline=col, width=4)
    T(d, label, x + w / 2, y + h / 2 - size / 2, size, INK if filled else col, 'm')
    return x + w


# ------------------------------------------------------------------ title
im = ImageEnhance.Brightness(BG).enhance(0.62).convert('RGBA')
d = ImageDraw.Draw(im, 'RGBA')
d.rectangle((0, 0, 1300, H), fill=(10, 12, 20, 170))
stripe(d, (0, 0, 1300, 26))
stripe(d, (0, H - 26, 1300, H))
quadrant(d, 180, 236, 84)
T(d, 'SQUADRANT', 300, 180, 108, HAZ)
T(d, 'CLEARANCE CO.', 304, 322, 44, PAPER)
t(d, 'WE CLEAR IT.  YOU PAY FOR IT.  TERMS APPLY.', 304, 392, 30, GREY)
button(d, (96, 520, 760, 680), 'PLAY', HAZ, primary=True, size=72)
button(d, (96, 712, 412, 852), 'CO-OP', SEATS[1], size=44)
button(d, (444, 712, 760, 852), 'CREW', SEATS[0], size=44)
button(d, (96, 884, 412, 1024), 'LOCKER', SEATS[3], size=44)
button(d, (444, 884, 760, 1024), 'OVERTIME', GREY, size=34, disabled=True)
panel(d, (800, 520, 1240, 760), GREY)
T(d, 'RANK 7', 1020, 548, 40, PAPER, 'm')
d.rounded_rectangle((840, 622, 1200, 646), 12, fill=(40, 44, 58))
d.rounded_rectangle((840, 622, 840 + 360 * 0.62, 646), 12, fill=HAZ)
t(d, 'NEXT: BALLISTIC APRON', 1020, 664, 28, GREY, 'ma')
t(d, '4,810', 1020, 702, 40, (255, 200, 58), 'ma')
chip(d, 1760, 52, 'UPDATE  BUILD 12', GREEN, h=68, filled=True, size=26)
d.rounded_rectangle((2264, 36, 2364, 136), 22, fill=(10, 12, 20, 200), outline=PAPER, width=5)
for k in range(3):
    d.rounded_rectangle((2290, 62 + k * 22, 2338, 72 + k * 22), 5, fill=PAPER)
t(d, 'v0.1.0   LAN + WEB CO-OP   1-4 PLAYERS', 2364, 1040, 26, (200, 205, 215), 'rd')
im.convert('RGB').save(os.path.join(CON, 'screen_title.png'))

# ------------------------------------------------------------------ contract board
im, d = screen()
stripe(d, (0, 0, W, 20))
T(d, 'CONTRACT BOARD', 80, 60, 64, HAZ)
worlds = ['VERDIGRIS', 'RUSTWATER', 'COLDHARBOR', 'UNDERGLOW', 'TIDEBREAK', 'SLAGWORKS', 'GLASSWIND', 'GREENFALL', 'BROOD DEEP', 'BRIGHTACRE']
x = 80
for k, wn in enumerate(worlds[:6]):
    sel, locked = k == 0, k > 1
    col = HAZ if sel else (90, 94, 104) if locked else PAPER
    x = chip(d, x, 168, '%d %s' % (k + 1, wn), col, h=84, size=28, filled=sel) + 18
chip(d, x, 168, '7-10', (90, 94, 104), h=84, size=28)
types = ['SWEEP', 'HOLD', 'SWEEP', 'NEST', 'SALVAGE', 'PAYDAY', 'HAUL', 'HUNT', 'SWEEP', 'LAST CALL', 'SUPERVISOR', 'BOSS']
done = [3, 3, 2, 3, 1]
for k, ty in enumerate(types):
    cx, cy = 80 + (k % 6) * 262, 300 + (k // 6) * 360
    box = (cx, cy, cx + 240, cy + 330)
    state = 'done' if k < len(done) else 'next' if k == len(done) else 'locked'
    acc = HAZ if state == 'next' else PAPER if state == 'done' else (70, 74, 86)
    panel(d, box, acc, w=8 if state == 'next' else 4)
    if state == 'locked':
        for s in range(-330, 240, 36):
            d.line((cx + max(0, s), cy + max(0, -s), cx + min(240, s + 330), cy + min(330, 330 - (s + 330 - 240) if s + 330 > 240 else 330)), fill=(40, 44, 56), width=6)
    T(d, '1.%d' % (k + 1), cx + 22, cy + 24, 56 if k < 9 else 42, acc)
    T(d, ty, cx + 22, cy + 112, 26 if len(ty) < 9 else 20, acc)
    if state == 'done':
        stars(d, cx + 44, cy + 208, done[k], r=20)
        for j, (lab, col) in enumerate((('S', GREEN), ('H', HAZ), ('HP', RED))):
            chip(d, cx + 22 + j * 70, cy + 252, lab, col if j == 0 or (k < 2 and j == 1) else (70, 74, 86), w=62, h=50, size=20, filled=(j == 0))
    elif state == 'next':
        T(d, 'NEW', cx + 22, cy + 200, 40, HAZ)
        t(d, 'PAY 444', cx + 22, cy + 262, 30, (255, 200, 58))
    if ty in ('SUPERVISOR', 'BOSS'):
        d.polygon([(cx + 176, cy + 262), (cx + 216, cy + 262), (cx + 196, cy + 302)], fill=RED if state != 'locked' else (70, 74, 86))
py = 284
panel(d, (1690, py, 2320, 1020), HAZ)
T(d, '1.6  PAYDAY', 1730, py + 30, 46, HAZ)
t(d, 'THE NURSERY', 1730, py + 98, 34, PAPER)
t(d, 'A short bonus site. Crates, and the', 1730, py + 150, 30, (200, 205, 215))
t(d, 'harmless fast things that carry scrap.', 1730, py + 188, 30, (200, 205, 215))
for j, (k_, v) in enumerate((('PAY', '444'), ('PAR', '1:30'), ('FAUNA', 'SKITTERKIND'), ('MUTATORS', 'NONE'))):
    t(d, k_, 1730, py + 256 + j * 54, 28, GREY)
    T(d, v, 2280, py + 256 + j * 54, 28, PAPER, 'r')
t(d, 'Clause 14: "cleared" means cleared.', 1730, py + 478, 28, GREY)
for j, (lab, col, on) in enumerate((('STANDARD', GREEN, True), ('HAZARD', HAZ, False), ('HELLPAY', RED, False))):
    chip(d, 1730 + j * 190, py + 530, lab, col if on else (70, 74, 86), w=176, h=64, size=20, filled=on)
button(d, (1730, py + 614, 2280, py + 716), 'BRIEFING', HAZ, primary=True, size=48)
im.convert('RGB').save(os.path.join(CON, 'screen_board.png'))

# ------------------------------------------------------------------ briefing: the work order and the squad
im, d = screen()
sheet, sd, pos, ang = paper(im, (110, 40, 1130, 1040))
T(sd, 'WORK ORDER', 120, 44, 54, INK)
T(sd, '1.1', 900, 44, 54, (200, 60, 50), 'r')
sd.line((60, 132, 960, 132), fill=INK, width=5)
T(sd, 'SITE SURVEY', 60, 164, 72, INK)
for j, (k_, v) in enumerate((('JOB', 'SWEEP: CLEAR EVERY WAVE'), ('SITE', 'VERDIGRIS BASIN, THE CLEARING'), ('FAUNA', 'SKITTER, SPITTER, BURSTER, MAUL'), ('MUTATORS', 'NONE'),
                             ('PAY', '300 PLUS SCRAP'), ('PAR', '3:30'))):
    t(sd, k_, 60, 286 + j * 78, 30, (120, 112, 100))
    t(sd, v, 300, 280 + j * 78, 38, INK)
    sd.line((60, 340 + j * 78, 960, 340 + j * 78), fill=(200, 194, 180), width=2)
t(sd, 'Clause 3: fauna is the contractor\'s problem.', 60, 770, 32, (90, 84, 74))
st = Image.new('RGBA', (430, 150), (0, 0, 0, 0))
sdd = ImageDraw.Draw(st)
sdd.rounded_rectangle((6, 6, 424, 144), 16, outline=(200, 50, 40, 230), width=9)
T(sdd, 'APPROVED', 215, 46, 56, (200, 50, 40, 230), 'm')
sheet.alpha_composite(st.rotate(11, expand=True, resample=Image.BICUBIC), (560, 800))
stamp_paper(im, sheet, pos, ang)
d = ImageDraw.Draw(im, 'RGBA')
T(d, 'THE SQUAD', 1240, 78, 54, HAZ)
kits = [('P1', 'BRICK', 'TIMECARD LV 3', 'THE ACCOUNTANT', 'FRAG GRENADE', True), ('P2', 'VOLT', 'JUMPER CABLES LV 2', 'FINAL NOTICE', 'SENTRY GUN', True),
        ('P3', 'EMBER', 'LEAF BLOWER LV 4', 'THE ACCOUNTANT', 'MED STATION', False), ('P4', 'OPEN SEAT', '', '', '', None)]
for k, (tag, hero, pri, hvy, gad, ready) in enumerate(kits):
    y = 170 + k * 176
    col = SEATS[k] if ready is not None else (70, 74, 86)
    panel(d, (1240, y, 2310, y + 156), col)
    d.rounded_rectangle((1262, y + 22, 1374, y + 134), 18, fill=col)
    T(d, tag, 1318, y + 56, 44, INK, 'm')
    T(d, hero, 1404, y + 26, 44, PAPER if ready is not None else (110, 114, 126))
    if ready is None:
        t(d, 'Room code  7K2Q   or find SQUADRANT on this Wi-Fi', 1404, y + 92, 30, GREY)
        continue
    t(d, pri, 1404, y + 88, 30, (200, 205, 215))
    t(d, hvy + '   ' + gad, 1404, y + 120, 26, GREY)
    chip(d, 2080, y + 48, 'READY' if ready else 'KIT...', GREEN if ready else GREY, w=200, h=60, size=24, filled=bool(ready))
button(d, (1240, 890, 1600, 1010), 'KIT', PAPER, size=44)
button(d, (1640, 890, 2310, 1010), 'GO', HAZ, primary=True, size=64)
im.convert('RGB').save(os.path.join(CON, 'screen_briefing.png'))

# ------------------------------------------------------------------ pay stub and requisition
im, d = screen()
sheet, sd, pos, ang = paper(im, (130, 60, 1090, 1020), angle=1.2)
T(sd, 'PAY STUB', 120, 44, 54, INK)
sd.line((60, 132, 900, 132), fill=INK, width=5)
rows = [('BASE PAY', '300', INK), ('SCRAP COLLECTED', '1,240', INK), ('SWEEPS  X4', '+ 480', INK), ('SQUARED SWEEP  X1', '+ 250', INK), ('NO ONE BLED OUT', '+ 150', INK),
        ('UNIFORM CLEANING (BIOLOGICAL)', '- 12', (200, 50, 40)), ('NOISE COMPLAINT', '- 9', (200, 50, 40))]
for j, (k_, v, col) in enumerate(rows):
    t(sd, k_, 60, 168 + j * 70, 34, col)
    T(sd, v, 900, 170 + j * 70, 32, col, 'r')
    sd.line((60, 222 + j * 70, 900, 222 + j * 70), fill=(200, 194, 180), width=2)
sd.line((60, 672, 900, 672), fill=INK, width=5)
T(sd, 'NET', 60, 700, 60, INK)
T(sd, '2,399', 900, 700, 60, INK, 'r')
stars(sd, 110, 850, 3, r=34)
T(sd, 'RANK 7', 420, 822, 36, INK)
sd.rounded_rectangle((420, 872, 900, 900), 14, fill=(200, 194, 180))
sd.rounded_rectangle((420, 872, 420 + 480 * 0.78, 900), 14, fill=(200, 60, 50))
stamp_paper(im, sheet, pos, ang)
d = ImageDraw.Draw(im, 'RGBA')
T(d, 'REQUISITION', 1220, 78, 54, HAZ)
t(d, 'Pick one. The other two go back to stores.', 1220, 150, 32, (200, 205, 215))
items = [('prototype', 'PAPER SHREDDER', 'SCATTER  PRIMARY', ['RICOCHET', 'LEECH', 'EMPTY SLOT']), ('custom', 'RICOCHET', 'MOD', ['ONE BOUNCE', 'FITS ANY GUN']),
         ('shop', 'STICKY NOTE', 'LAUNCHER  PRIMARY', ['EMPTY SLOT'])]
for k, (rar, name, kind, lines) in enumerate(items):
    x = 1220 + k * 372
    col = RARITY[rar]
    sel = k == 0
    panel(d, (x, 220, x + 348, 860), col, w=10 if sel else 5, fill=(10, 12, 20, 225))
    d.rounded_rectangle((x + 20, 240, x + 328, 300), 14, fill=col)
    T(d, rar, x + 174, 256, 28, INK, 'm')
    d.polygon([(x + 174, 340), (x + 290, 420), (x + 250, 560), (x + 98, 560), (x + 58, 420)], outline=col, width=8)     # where the item's icon goes
    quadrant(d, x + 174, 455, 46, cols=[col] * 4)
    T(d, name, x + 174, 600, 26 if len(name) < 12 else 21, PAPER, 'm')
    t(d, kind, x + 174, 650, 26, GREY, 'ma')
    for j, ln in enumerate(lines):
        t(d, ln, x + 174, 700 + j * 44, 28, col if 'EMPTY' not in ln else (110, 114, 126), 'ma')
button(d, (1220, 900, 1940, 1010), 'TAKE IT', RARITY['prototype'], primary=True, size=50)
button(d, (1980, 900, 2312, 1010), 'BOARD', PAPER, size=40)
im.convert('RGB').save(os.path.join(CON, 'screen_paystub.png'))

# ------------------------------------------------------------------ locker
im, d = screen()
stripe(d, (0, 0, W, 20))
T(d, 'LOCKER', 80, 60, 64, HAZ)
t(d, '4,810', 2310, 66, 54, (255, 200, 58), 'ra')
t(d, 'PARTS 3', 2310, 128, 30, GREY, 'ra')
x = 80
for k, fam in enumerate(['AUTOS', 'SCATTERS', 'LAUNCHERS', 'BURNERS', 'ARCS', 'LONGS', 'TOOLS', 'ODDJOBS', 'SIDEARMS']):
    x = chip(d, x, 168, fam, HAZ if k == 0 else PAPER, h=76, size=24, filled=(k == 0)) + 14
guns = [('timecard', 'TIMECARD', 'custom', 3, 'P'), ('nine', 'NINE-TO-FIVE', 'shop', 1, 'P'), ('rivet', 'RIVET RIFLE', 'issue', 1, 'P'), ('jam', 'PAPER JAM', 'issue', 0, 'P'),
         ('twin', 'TWIN STAMPS', 'issue', 0, 'P'), ('staple', 'STAPLE GUN', 'issue', 0, 'P'), ('tape', 'RED TAPE', 'issue', 0, 'P'), ('acct', 'THE ACCOUNTANT', 'prototype', 2, 'H'),
         ('over', 'OVERHEAD', 'issue', 0, 'H')]
for k, (_, name, rar, lvl, slot) in enumerate(guns):
    cx, cy = 80 + (k % 3) * 500, 284 + (k // 3) * 250
    owned = lvl > 0
    col = RARITY[rar] if owned else (70, 74, 86)
    panel(d, (cx, cy, cx + 476, cy + 226), col, w=9 if k == 0 else 4, fill=(10, 12, 20, 225))
    d.rectangle((cx + 4, cy + 30, cx + 18, cy + 196), fill=col)
    T(d, name, cx + 40, cy + 26, 30 if len(name) < 13 else 24, PAPER if owned else (110, 114, 126))
    d.rounded_rectangle((cx + 40, cy + 82, cx + 330, cy + 150), 12, outline=col, width=4)          # where the gun's picture goes
    d.line((cx + 70, cy + 116, cx + 300, cy + 116), fill=col, width=10)
    chip(d, cx + 356, cy + 86, slot, col, w=90, h=58, size=28)
    if owned:
        T(d, 'LV %d' % lvl, cx + 40, cy + 172, 28, col)
        for j in range({'issue': 0, 'shop': 1, 'custom': 2, 'prototype': 3}[rar]):
            d.rounded_rectangle((cx + 200 + j * 46, cy + 170, cx + 236 + j * 46, cy + 204), 8, fill=col if j < 2 else None, outline=col, width=4)
    else:
        t(d, 'WORLD 2 SHOP' if k < 6 else 'NOT FOUND YET', cx + 40, cy + 168, 28, (110, 114, 126))
panel(d, (1600, 284, 2320, 1010), RARITY['custom'], fill=(10, 12, 20, 232))
T(d, 'TIMECARD', 1640, 316, 52, PAPER)
t(d, 'CUSTOM   AUTO   PRIMARY', 1640, 388, 30, RARITY['custom'])
for j, (k_, a, b) in enumerate((('DAMAGE', 0.46, 0.52), ('RATE', 0.62, 0.62), ('RANGE', 0.70, 0.70), ('CROWD', 0.30, 0.30))):
    y = 452 + j * 62
    t(d, k_, 1640, y, 28, GREY)
    d.rounded_rectangle((1840, y + 6, 2280, y + 30), 12, fill=(40, 44, 58))
    d.rounded_rectangle((1840, y + 6, 1840 + 440 * b, y + 30), 12, fill=GREEN)
    d.rounded_rectangle((1840, y + 6, 1840 + 440 * a, y + 30), 12, fill=PAPER)
t(d, 'MODS', 1640, 712, 28, GREY)
for j, (lab, col) in enumerate((('PIERCING', RARITY['custom']), ('MOMENTUM', RARITY['custom']))):
    chip(d, 1840 + j * 226, 700, lab, col, w=212, h=60, size=22)
t(d, 'The starter rifle. No heat, no surprises.', 1640, 790, 30, (200, 205, 215))
button(d, (1640, 880, 2280, 980), 'LEVEL 4   307', GREEN, primary=True, size=40)
im.convert('RGB').save(os.path.join(CON, 'screen_locker.png'))
print('SCREENS wrote title, board, briefing, paystub, locker')
