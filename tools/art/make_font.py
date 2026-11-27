"""SQ Stencil, the game's display face (ART_DIRECTION 8.2): drawn here as strokes, written as design/vector_font.txt in
RAVEFORM's stroke-font format with a finer grid, and shown in captures/font.png.

    python -I -B tools/art/make_font.py

Design grid: x 0..8, y 0..12 (y up), halves allowed. Outer corners are chamfered by 2; every bowl and every join to a
stem is cut by a stencil bridge 1 unit wide. Monospaced: advance 11.
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STEM = [(0, 0), (0, 12)]
OL = [(3.5, 12), (2, 12), (0, 10), (0, 2), (2, 0), (3.5, 0)]
OR = [(4.5, 12), (6, 12), (8, 10), (8, 2), (6, 0), (4.5, 0)]
G = {
    'A': [[(0, 0), (0, 9), (3, 12), (3.5, 12)], [(4.5, 12), (5, 12), (8, 9), (8, 0)], [(1, 5), (7, 5)]],
    'B': [STEM, [(1, 12), (6, 12), (8, 10), (8, 8), (7, 7)], [(1, 6), (6, 6)], [(7, 5), (8, 4), (8, 2), (6, 0), (1, 0)]],
    'C': [[(8, 10), (6, 12), (2, 12), (0, 10), (0, 6.5)], [(0, 5.5), (0, 2), (2, 0), (6, 0), (8, 2)]],
    'D': [STEM, [(1, 12), (6, 12), (8, 10), (8, 2), (6, 0), (1, 0)]],
    'E': [STEM, [(1, 12), (8, 12)], [(1, 6), (6, 6)], [(1, 0), (8, 0)]],
    'F': [STEM, [(1, 12), (8, 12)], [(1, 6), (6, 6)]],
    'G': [[(8, 10), (6, 12), (2, 12), (0, 10), (0, 6.5)], [(0, 5.5), (0, 2), (2, 0), (6, 0), (8, 2), (8, 6), (4.5, 6)]],
    'H': [STEM, [(8, 0), (8, 12)], [(1, 6), (7, 6)]],
    'I': [[(1, 12), (7, 12)], [(4, 11), (4, 1)], [(1, 0), (7, 0)]],
    'J': [[(8, 12), (8, 6.5)], [(8, 5.5), (8, 2), (6, 0), (2, 0), (0, 2), (0, 4)]],
    'K': [STEM, [(1.5, 6.5), (8, 12)], [(1.5, 5.5), (8, 0)]],
    'L': [STEM, [(1, 0), (8, 0)]],
    'M': [STEM, [(1, 12), (4, 7), (7, 12)], [(8, 12), (8, 0)]],
    'N': [STEM, [(1, 12), (7, 0)], [(8, 0), (8, 12)]],
    'O': [OL, OR],
    'P': [STEM, [(1, 12), (6, 12), (8, 10), (8, 8), (6, 6), (1, 6)]],
    'Q': [OL, OR, [(5, 3), (8, 0)]],
    'R': [STEM, [(1, 12), (6, 12), (8, 10), (8, 8), (6, 6), (1, 6)], [(4.5, 5), (8, 0)]],
    'S': [[(8, 10), (6, 12), (2, 12), (0, 10), (0, 8), (2, 6), (3.5, 6)], [(4.5, 6), (6, 6), (8, 4), (8, 2), (6, 0), (2, 0), (0, 2)]],
    'T': [[(0, 12), (8, 12)], [(4, 11), (4, 0)]],
    'U': [[(0, 12), (0, 2), (2, 0), (3.5, 0)], [(4.5, 0), (6, 0), (8, 2), (8, 12)]],
    'V': [[(0, 12), (3.5, 0)], [(4.5, 0), (8, 12)]],
    'W': [STEM, [(1, 0), (4, 5), (7, 0)], [(8, 0), (8, 12)]],
    'X': [[(0, 12), (8, 0)], [(0, 0), (3, 4.5)], [(5, 7.5), (8, 12)]],
    'Y': [[(0, 12), (4, 6.5), (8, 12)], [(4, 5.5), (4, 0)]],
    'Z': [[(0, 12), (7, 12)], [(8, 12), (0, 0)], [(1, 0), (8, 0)]],
    '0': [OL, OR, [(2.5, 4), (5.5, 8)]],
    '1': [[(1.5, 9.5), (3.5, 11.5)], [(4, 12), (4, 1)], [(1, 0), (7, 0)]],
    '2': [[(0, 10), (2, 12), (6, 12), (8, 10), (8, 7.5), (0, 1)], [(1, 0), (8, 0)]],
    '3': [[(0, 10), (2, 12), (6, 12), (8, 10), (8, 8), (7, 7)], [(3, 6), (6, 6)], [(7, 5), (8, 4), (8, 2), (6, 0), (2, 0), (0, 2)]],
    '4': [[(5, 12), (0, 4), (5, 4)], [(6, 12), (6, 0)], [(7, 4), (8, 4)]],
    '5': [[(8, 12), (0, 12), (0, 7), (3.5, 7)], [(4.5, 7), (6, 7), (8, 5), (8, 2), (6, 0), (2, 0), (0, 2)]],
    '6': [[(8, 10), (6, 12), (2, 12), (0, 10), (0, 2), (2, 0), (3.5, 0)], [(4.5, 0), (6, 0), (8, 2), (8, 5), (6, 7), (1, 7)]],
    '7': [[(0, 12), (7, 12)], [(8, 12), (3, 0)]],
    '8': [[(3.5, 12), (2, 12), (0, 10), (0, 8), (1.5, 6.5)], [(4.5, 12), (6, 12), (8, 10), (8, 8), (6.5, 6.5)],
          [(1.5, 5.5), (0, 4), (0, 2), (2, 0), (3.5, 0)], [(6.5, 5.5), (8, 4), (8, 2), (6, 0), (4.5, 0)], [(2.5, 6), (5.5, 6)]],
    '9': [[(0, 2), (2, 0), (6, 0), (8, 2), (8, 10), (6, 12), (4.5, 12)], [(3.5, 12), (2, 12), (0, 10), (0, 7), (2, 5), (7, 5)]],
    '.': [[(4, 0), (4, 1.5)]],
    ',': [[(5, 3), (3.5, 0)]],
    ':': [[(4, 2), (4, 3.5)], [(4, 8.5), (4, 10)]],
    '!': [[(4, 12), (4, 4)], [(4, 0), (4, 1.5)]],
    '?': [[(0, 10), (2, 12), (6, 12), (8, 10), (8, 8), (4, 5), (4, 4)], [(4, 0), (4, 1.5)]],
    '-': [[(1.5, 6), (6.5, 6)]],
    '+': [[(1, 6), (7, 6)], [(4, 9), (4, 7)], [(4, 5), (4, 3)]],
    '/': [[(1, 0), (7, 12)]],
    '%': [[(1, 0), (7, 12)], [(0, 9), (0, 12), (3, 12), (3, 9), (0, 9)], [(5, 0), (5, 3), (8, 3), (8, 0), (5, 0)]],
    "'": [[(4, 12), (4, 9.5)]],
    '"': [[(2.5, 12), (2.5, 9.5)], [(5.5, 12), (5.5, 9.5)]],
    '(': [[(5, 12), (3, 10), (3, 2), (5, 0)]],
    ')': [[(3, 12), (5, 10), (5, 2), (3, 0)]],
    '<': [[(7, 10), (1, 6), (7, 2)]],
    '>': [[(1, 10), (7, 6), (1, 2)]],
    '=': [[(1, 8), (7, 8)], [(1, 4), (7, 4)]],
    '_': [[(0, 0), (8, 0)]],
}
D36 = '0123456789abcdefghijklmnopqrstuvwxyz'
HEAD = """// SQ Stencil v1, SQUADRANT's display face. Original design for this game (tools/art/make_font.py writes this file).
//
// RAVEFORM's stroke-font format on a finer grid:
// Grid: x 0..16, y 0..24, y up. y=0 is the baseline, y=24 the cap height. Advance width 24 units (monospaced).
// Line format:  <char><space><strokes>          (lines starting with // are comments)
//   strokes are separated by '|'; a stroke is a polyline of points; a point is two base-36 digits "xy"
//   (0-9 then a-z: g = 16, o = 24). No single-point strokes: dots are short strokes.
//   Lower case maps to upper case. Space has no strokes.
// Style: outer corners chamfered by 4 units; every bowl and every join to a stem cut by a stencil bridge 2 units wide.
// Draw with FLAT-capped lines 3.4 units thick with mitred joins (bridges close up under round caps).
"""
lines = [HEAD]
for ch, strokes in G.items():
    enc = []
    for st in strokes:
        pts = []
        for x, y in st:
            fx, fy = x * 2, y * 2
            assert fx == int(fx) and fy == int(fy) and 0 <= fx <= 16 and 0 <= fy <= 24, (ch, x, y)
            pts.append(D36[int(fx)] + D36[int(fy)])
        enc.append(' '.join(pts))
    lines.append('%s %s' % (ch, '|'.join(enc)))
os.makedirs(os.path.join(ROOT, 'design'), exist_ok=True)
open(os.path.join(ROOT, 'design', 'vector_font.txt'), 'w', encoding='ascii', newline='\n').write('\n'.join(lines) + '\n')


def parse(path):
    out = {}
    for ln in open(path, encoding='ascii'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('//'):
            continue
        out[ln[0]] = [[(D36.index(p[0]), D36.index(p[1])) for p in st.split(' ')] for st in ln[2:].split('|')]
    return out


font = parse(os.path.join(ROOT, 'design', 'vector_font.txt'))        # the picture is drawn from the file, to prove the file


def draw(d, text, x, y, size, fill, thick=3.4):
    u = size / 24.0
    for ch in text.upper():
        for st in font.get(ch, []):
            pts = [(x + px * u, y + (24 - py) * u) for px, py in st]
            d.line(pts, fill=fill, width=max(1, int(round(thick * u))), joint='curve')
        x += 24 * u
    return x


im = Image.new('RGB', (2400, 1000), (10, 12, 20))
d = ImageDraw.Draw(im)
draw(d, 'SQUADRANT', 60, 50, 210, (255, 210, 30))
draw(d, 'ABCDEFGHIJKLM', 60, 320, 110, (242, 237, 224))
draw(d, 'NOPQRSTUVWXYZ', 60, 460, 110, (242, 237, 224))
draw(d, '0123456789 .,:!?-+/%\'"()<>=_', 60, 600, 80, (255, 138, 31))
draw(d, 'WAVE 7/12   X24   48,250   CRIT 1,240', 60, 730, 60, (46, 148, 255))
draw(d, 'THE ACCOUNTANT  LV 6   SWEEP!  CLAUSE 7: HAZARD PAY IS VOID.', 60, 830, 36, (156, 255, 46))
draw(d, 'THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 0123456789  HOLD THE BEACON  412', 60, 900, 22, (242, 237, 224))
draw(d, 'THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 0123456789  REVIVE FIRST. GLOAT SECOND.', 60, 950, 14, (242, 237, 224))
os.makedirs(os.path.join(ROOT, 'captures'), exist_ok=True)
im.save(os.path.join(ROOT, 'captures', 'font.png'))
print('FONT wrote %d glyphs' % len(font))
