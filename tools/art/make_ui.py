"""Pack A3, the interface: the icon atlas, the logo and mark, the app icon, the paper and stamp set.

    python -I -B tools/art/make_ui.py [--install]

Writes assets/ui/: icons.png + icons.json (one 96 px cell an icon, 8-bit grey = coverage: the interface tints it),
logo.png, logo_mono.png, mark.png, paper_tile.png, stamps.png + stamps.json, and app_icon/ (the masters).
--install also copies the app icon over the files the builds already use (android/app/src/main/res/mipmap-*/
ic_launcher*.png and web/icon-180/192/512.png): same names and sizes, so no build file changes.
Check pictures: captures/fable/a3_icons.png, a3_brand.png, a3_paper.png.

Icons are drawn on a 64-unit grid, y down, as fat flat shapes (nothing thinner than 4 units: ART_DIRECTION 4).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UI = os.path.join(ROOT, 'assets', 'ui')
CAP = os.path.join(ROOT, 'captures', 'fable')
INK, PAPER, HAZ = (10, 12, 20), (242, 237, 224), (255, 210, 30)
SEATS = [(255, 138, 31), (46, 148, 255), (255, 210, 30), (156, 255, 46)]
D36 = '0123456789abcdefghijklmnopqrstuvwxyz'
FONT = {}
for ln in open(os.path.join(ROOT, 'design', 'vector_font.txt'), encoding='ascii'):
    ln = ln.rstrip('\n')
    if ln and not ln.startswith('//'):
        FONT[ln[0]] = [[(D36.index(p[0]), D36.index(p[1])) for p in st.split(' ')] for st in ln[2:].split('|')]
SS, CELL = 6, 96
pi = math.pi


def stencil(d, s, x, y, size, fill, anchor='l', weight=3.4):
    """SQ Stencil text; size is the cap height in pixels, y its top (as make_screens.py's T)."""
    u = size / 24.0
    w = len(s) * 24 * u - 8 * u
    x = x - w / 2 if anchor == 'm' else x - w if anchor == 'r' else x
    for ch in s.upper():
        for st in FONT.get(ch, []):
            d.line([(x + px * u, y + (24 - py) * u) for px, py in st], fill=fill, width=max(2, int(round(weight * u))), joint='curve')
        x += 24 * u
    return x


def rot(pts, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


class I:
    """One icon being drawn. v=0 cuts."""
    def __init__(self):
        self.im = Image.new('L', (64 * SS, 64 * SS), 0)
        self.d = ImageDraw.Draw(self.im)

    def P(self, pts, v=255):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=v)

    def L(self, pts, w=5, v=255, round_ends=False):
        q = [(x * SS, y * SS) for x, y in pts]
        self.d.line(q, fill=v, width=int(w * SS), joint='curve')
        for x, y in (q if round_ends else q[1:-1]):
            r = w * SS / 2
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=v)

    def C(self, x, y, r, v=255, sx=1.0, sy=1.0):
        self.d.ellipse(((x - r * sx) * SS, (y - r * sy) * SS, (x + r * sx) * SS, (y + r * sy) * SS), fill=v)

    def R(self, x, y, r, w=5, v=255):
        self.d.ellipse(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), outline=v, width=int(w * SS))

    def A(self, x, y, r, a0, a1, w=5, v=255):
        """An arc, degrees clockwise from 3 o'clock; r is its outer radius."""
        self.d.arc(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), a0, a1, fill=v, width=int(w * SS))

    def B(self, x0, y0, x1, y1, r=0, v=255):
        self.d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), r * SS, fill=v)

    def BO(self, x0, y0, x1, y1, r=0, w=5, v=255):
        self.d.rounded_rectangle((x0 * SS, y0 * SS, x1 * SS, y1 * SS), r * SS, outline=v, width=int(w * SS))

    def pie(self, x, y, r, a0, a1, v=255):
        self.d.pieslice(((x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS), a0, a1, fill=v)

    # ---- motifs
    def bullet(self, x, y, a=0.0, n=22, w=10, v=255):
        """Nose at (x, y), flying along angle a (0 = right)."""
        pts = [(0, 0), (-w * 0.55, -w / 2), (-n, -w / 2), (-n, w / 2), (-w * 0.55, w / 2)]
        self.P(rot([(x + px, y + py) for px, py in pts], x, y, a), v)
        self.L(rot([(x - n * 0.62, y - w / 2), (x - n * 0.62, y + w / 2)], x, y, a), 1.6, 0 if v else 255)

    def bolt(self, x, y, s=1.0, v=255):
        self.P([(x + px * s, y + py * s) for px, py in ((4, -22), (-12, 3), (-2, 3), (-6, 22), (12, -5), (2, -5), (9, -22))], v)

    def flame(self, x, y, s=1.0, v=255):
        self.P([(x + px * s, y + py * s) for px, py in ((0, -24), (7, -12), (14, -4), (16, 8), (11, 18), (0, 22), (-11, 18), (-16, 8), (-13, -2), (-7, -8), (-5, 0), (-2, -12))], v)
        self.P([(x + px * s, y + py * s) for px, py in ((0, 2), (5, 9), (4, 15), (0, 17), (-4, 15), (-5, 9))], 0 if v else 255)

    def drop(self, x, y, s=1.0, v=255):
        self.C(x, y + 5 * s, 9 * s, v)
        self.P([(x, y - 14 * s), (x + 8 * s, y + 1 * s), (x - 8 * s, y + 1 * s)], v)

    def flake(self, x, y, r=20, w=4.5, v=255):
        for k in range(3):
            a = k * pi / 3
            c, s = math.cos(a), math.sin(a)
            self.L([(x - r * c, y - r * s), (x + r * c, y + r * s)], w, v)
            for sg in (-1, 1):
                bx, by = x + sg * r * 0.62 * c, y + sg * r * 0.62 * s
                for da in (-0.9, 0.9):
                    self.L([(bx, by), (bx + sg * r * 0.36 * math.cos(a + da), by + sg * r * 0.36 * math.sin(a + da))], w * 0.8, v)

    def burst(self, x, y, r=22, n=8, inner=0.5, v=255, a0=0.0):
        self.P([(x + (r if k % 2 == 0 else r * inner) * math.cos(a0 + k * pi / n), y + (r if k % 2 == 0 else r * inner) * math.sin(a0 + k * pi / n)) for k in range(2 * n)], v)

    def cross(self, x, y, s=12, w=8, v=255):
        self.B(x - s, y - w / 2, x + s, y + w / 2, 0, v)
        self.B(x - w / 2, y - s, x + w / 2, y + s, 0, v)

    def person(self, x, y, s=1.0, v=255):
        """Head and shoulders; (x, y) is the middle of the base."""
        self.C(x, y - 22 * s, 7.5 * s, v)
        self.pie(x, y, 14 * s, 180, 360, v)

    def bug(self, x, y, s=1.0, v=255):
        self.C(x, y, 9 * s, v, sx=1.0, sy=1.35)
        self.C(x, y - 13 * s, 5 * s, v)
        for sg in (-1, 1):
            for k, yy in enumerate((-6, 1, 8)):
                self.L([(x + sg * 6 * s, y + yy * s), (x + sg * 15 * s, y + (yy - 5 + 4 * k) * s), (x + sg * 19 * s, y + (yy + 2 + 5 * k) * s)], 3.2 * s, v)

    def nut(self, x, y, r=14, v=255):
        self.P([(x + r * math.cos(k * pi / 3), y + r * math.sin(k * pi / 3)) for k in range(6)], v)
        self.C(x, y, r * 0.42, 0 if v else 255)

    def arrow(self, x0, y0, x1, y1, w=5, head=9, v=255):
        a = math.atan2(y1 - y0, x1 - x0)
        bx, by = x1 - head * math.cos(a), y1 - head * math.sin(a)
        self.L([(x0, y0), (bx, by)], w, v)
        self.P([(x1, y1), (bx - head * 0.75 * math.sin(a), by + head * 0.75 * math.cos(a)), (bx + head * 0.75 * math.sin(a), by - head * 0.75 * math.cos(a))], v)

    def clock(self, x, y, r=20, v=255):
        self.R(x, y, r, 5, v)
        self.L([(x, y - r * 0.6), (x, y), (x + r * 0.45, y + r * 0.2)], 4.5, v)

    def crate(self, x, y, s=1.0, v=255):
        self.B(x - 18 * s, y - 13 * s, x + 18 * s, y + 14 * s, 3 * s, v)
        self.L([(x - 18 * s, y - 4 * s), (x + 18 * s, y - 4 * s)], 3 * s, 0 if v else 255)

    def shield(self, x, y, s=1.0, v=255):
        self.P([(x + px * s, y + py * s) for px, py in ((0, -22), (17, -15), (17, 2), (11, 14), (0, 22), (-11, 14), (-17, 2), (-17, -15))], v)

    def quad(self, x, y, r=22, w=7, v=255, gap=7):
        for a0 in (225, 315, 45, 135):
            self.A(x, y, r, a0 + gap, a0 + 90 - gap, w, v)

    def vest(self, v=255, long=False):
        b = 58 if long else 52
        self.P([(20, 8), (27, 8), (32, 16), (37, 8), (44, 8), (56, 18), (50, 27), (46, 24), (46, b), (18, b), (18, 24), (14, 27), (8, 18)], v)

    def crown(self, x, y, s=1.0, v=255):
        self.P([(x + px * s, y + py * s) for px, py in ((-16, 10), (-18, -10), (-8, 0), (0, -14), (8, 0), (18, -10), (16, 10))], v)

    def mine(self, x, y, s=1.0, v=255):
        self.C(x, y, 9 * s, v, sy=0.62)
        self.B(x - 2.5 * s, y - 11 * s, x + 2.5 * s, y - 3 * s, 0, v)
        self.C(x, y, 2.6 * s, 0 if v else 255)

    def heart(self, x, y, s=1.0, v=255):
        self.C(x - 8 * s, y - 6 * s, 9.5 * s, v)
        self.C(x + 8 * s, y - 6 * s, 9.5 * s, v)
        self.P([(x - 16.5 * s, y - 1 * s), (x + 16.5 * s, y - 1 * s), (x, y + 18 * s)], v)

    def moon(self, x, y, r=20, v=255):
        self.C(x, y, r, v)
        self.C(x + r * 0.5, y - r * 0.3, r * 0.86, 0 if v else 255)

    def turret(self, x, y, s=1.0, v=255):
        self.L([(x, y), (x - 12 * s, y + 16 * s)], 4 * s, v)
        self.L([(x, y), (x + 12 * s, y + 16 * s)], 4 * s, v)
        self.L([(x, y), (x, y + 16 * s)], 4 * s, v)
        self.B(x - 11 * s, y - 12 * s, x + 7 * s, y + 1 * s, 2 * s, v)
        self.B(x + 5 * s, y - 9 * s, x + 21 * s, y - 4 * s, 0, v)

    def qmark(self, x, y, s=1.0, w=6, v=255):
        self.A(x, y - 8 * s, 10 * s, 180, 90, w, v)
        self.L([(x, y + 1 * s), (x, y + 7 * s)], w, v)
        self.C(x, y + 15 * s, w * 0.62, v)


ICONS = {}


def icon(name):
    def reg(fn):
        ICONS[name] = fn
        return fn
    return reg


# ------------------------------------------------------------------ weapon families (CONTENT 4)
@icon('fam_autos')
def _(i):
    for k, (x, y) in enumerate(((50, 17), (58, 32), (50, 47))):
        i.bullet(x, y, 0, 24, 10)
        i.L([(x - 30, y), (x - 40 + 2 * (k == 1), y)], 4)


@icon('fam_scatters')
def _(i):
    for k in range(5):
        a = (k - 2) * 0.33
        i.L([(10 + 12 * math.cos(a), 32 + 12 * math.sin(a)), (10 + 34 * math.cos(a), 32 + 34 * math.sin(a))], 4)
        i.C(10 + 44 * math.cos(a), 32 + 44 * math.sin(a), 4.5)
    i.C(10, 32, 5)


@icon('fam_launchers')
def _(i):
    body = [(26, -5), (14, -9), (-10, -9), (-10, 9), (14, 9)]
    fins = [(-10, -9), (-22, -17), (-17, 0), (-22, 17), (-10, 9)]
    for pts in (body, fins):
        i.P(rot([(32 + px, 30 + py) for px, py in pts], 32, 30, -pi / 4))
    i.L(rot([(32 + 2, 30 - 9), (32 + 2, 30 + 9)], 32, 30, -pi / 4), 2.5, 0)
    i.burst(13, 50, 10, 6, 0.45)


@icon('fam_burners')
def _(i):
    i.flame(32, 33, 1.15)


@icon('fam_arcs')
def _(i):
    i.bolt(32, 32, 1.2)


@icon('fam_longs')
def _(i):
    i.R(32, 32, 19, 5)
    for a in range(4):
        c, s = math.cos(a * pi / 2), math.sin(a * pi / 2)
        i.L([(32 + 13 * c, 32 + 13 * s), (32 + 27 * c, 32 + 27 * s)], 5)
    i.C(32, 32, 4)


@icon('fam_tools')
def _(i):
    i.B(28, 20, 36, 59, 2)                             # a hammer
    i.B(12, 6, 52, 23, 2)
    i.P([(52, 6), (60, 10), (60, 19), (52, 23)])
    i.L([(21, 6), (21, 23)], 2.5, 0)


@icon('fam_oddjobs')
def _(i):
    i.A(30, 30, 22, 200, 110, 7)                      # a boomerang's sweep that comes back on itself
    i.P([(8, 30), (18, 14), (24, 30)])
    i.burst(46, 46, 12, 4, 0.35, a0=pi / 4)


@icon('fam_sidearms')
def _(i):
    i.B(8, 16, 56, 29, 2)
    i.P([(12, 27), (28, 27), (24, 52), (10, 52)])
    i.A(33, 30, 9, 0, 180, 3.5)
    i.B(50, 11, 55, 17)


# ------------------------------------------------------------------ gadgets (CONTENT 6)
@icon('gad_frag_grenade')
def _(i):
    i.C(30, 38, 18)
    i.B(23, 12, 37, 22, 1)
    i.L([(37, 15), (48, 17), (51, 30)], 4)
    i.R(18, 14, 6, 3)
    i.L([(12, 38), (48, 38)], 2.5, 0)
    i.L([(30, 21), (30, 56)], 2.5, 0)


@icon('gad_sticky_charge')
def _(i):
    i.B(16, 16, 48, 48, 4)
    for x, y, a in ((32, 16, -pi / 2), (48, 32, 0), (32, 48, pi / 2), (16, 32, pi)):
        i.P(rot([(x, y - 6), (x + 10, y), (x, y + 6)], x, y, a))
    i.C(32, 32, 7, 0)
    i.C(32, 32, 3.5)


@icon('gad_bait_canister')
def _(i):
    i.B(23, 26, 41, 58, 4)
    i.B(27, 20, 37, 27, 1)
    i.L([(23, 38), (41, 38)], 2.5, 0)
    for r in (15, 24):
        i.A(32, 20, r, 205, 255, 4)
        i.A(32, 20, r, 285, 335, 4)


@icon('gad_sentry_gun')
def _(i):
    i.turret(28, 32, 1.25)


@icon('gad_shock_mines')
def _(i):
    i.mine(32, 48, 1.7)
    i.bolt(32, 19, 0.72)


@icon('gad_foam_wall')
def _(i):
    for x, y, r in ((14, 44, 9), (30, 46, 10), (48, 44, 9), (21, 30, 9), (40, 29, 10), (30, 15, 8)):
        i.C(x, y, r)
        i.A(x, y, r - 3, 200, 260, 2, 0)
    i.B(6, 53, 58, 58)


@icon('gad_med_station')
def _(i):
    i.quad(32, 32, 26, 6, gap=5)
    i.cross(32, 32, 13, 9)


@icon('gad_ammo_drop')
def _(i):
    i.pie(32, 24, 20, 180, 360)
    for x in (13, 32, 51):
        i.L([(x, 24), (32, 40)], 2.5)
    i.B(19, 40, 45, 58, 2)
    i.bullet(40, 49, 0, 15, 7, 0)


@icon('gad_flashbang_flare')
def _(i):
    i.burst(36, 24, 21, 8, 0.42)
    i.C(36, 24, 6, 0)
    i.L([(26, 36), (10, 54)], 7)


@icon('gad_tether_stakes')
def _(i):
    for x in (10, 54):
        i.P([(x - 5, 24), (x + 5, 24), (x, 59)])
        i.C(x, 20, 6.5)
    i.L([(16, 20), (22, 28), (27, 10), (32, 30), (37, 10), (42, 28), (48, 20)], 3.2)


@icon('gad_orbital_ping')
def _(i):
    i.d.ellipse((8 * SS, 40 * SS, 56 * SS, 58 * SS), outline=255, width=int(4 * SS))
    i.C(32, 49, 4.5, sy=0.7)
    i.arrow(32, 4, 32, 40, 7, 13)


@icon('gad_spring_plate')
def _(i):
    i.B(8, 50, 56, 57, 2)
    i.B(10, 30, 54, 36, 2)
    i.L([(18, 50), (46, 46), (18, 42), (46, 38), (30, 36)], 3.5)
    i.arrow(32, 28, 32, 5, 6, 11)


# ------------------------------------------------------------------ suits (CONTENT 6)
@icon('suit_standard_issue')
def _(i):
    i.vest()
    i.quad(32, 37, 8, 3, 0, gap=10)


@icon('suit_hi_vis')
def _(i):
    i.vest()
    i.B(18, 32, 46, 37, 0, 0)
    i.B(18, 42, 46, 47, 0, 0)
    i.L([(24, 9), (32, 22), (40, 9)], 3, 0)


@icon('suit_ballistic_apron')
def _(i):
    i.vest(long=True)
    for x in (27.5, 36.5):
        i.L([(x, 26), (x, 58)], 2.5, 0)
    for y in (26, 36, 47):
        i.L([(18, y), (46, y)], 2.5, 0)


@icon('suit_running_late')
def _(i):
    i.P([(30, 8), (36, 8), (40, 15), (44, 8), (50, 8), (60, 18), (55, 26), (52, 24), (52, 52), (28, 52), (28, 24), (25, 26), (20, 18)])
    for y, x0 in ((22, 4), (33, 2), (44, 6)):
        i.L([(x0, y), (22, y)], 4.5)


@icon('suit_lead_lined')
def _(i):
    i.vest()
    i.P([(23, 26), (41, 26), (41, 47), (23, 47)], 0)
    i.B(27, 30, 37, 43)


@icon('suit_reflective_vest')
def _(i):
    i.P([(10, 8), (17, 8), (22, 16), (27, 8), (34, 8), (44, 18), (39, 26), (36, 24), (36, 52), (8, 52), (8, 24), (5, 26), (2, 18)])
    i.L([(60, 22), (44, 36), (60, 50)], 4.5)
    i.P([(62, 54), (50, 52), (60, 42)])


@icon('suit_insulated')
def _(i):
    i.vest()
    i.bolt(32, 37, 0.62, 0)


@icon('suit_hazmat')
def _(i):
    i.C(32, 20, 15)
    i.B(22, 14, 42, 25, 4, 0)
    i.P([(14, 58), (16, 38), (48, 38), (50, 58)])
    i.C(32, 48, 5, 0)


@icon('suit_exo_frame')
def _(i):
    i.P([(24, 10), (29, 10), (32, 15), (35, 10), (40, 10), (48, 18), (44, 25), (42, 23), (42, 50), (22, 50), (22, 23), (20, 25), (16, 18)])
    for sg in (-1, 1):
        x = 32 + sg * 22
        i.L([(x, 14), (x, 34), (x - sg * 4, 56)], 4)
        i.C(x, 34, 5)
        i.L([(x, 14), (32 + sg * 12, 10)], 4)


@icon('suit_golden_tie')
def _(i):
    i.vest()
    i.P([(26, 9), (32, 20), (38, 9), (42, 9), (32, 30), (22, 9)], 0)
    i.P([(29, 16), (35, 16), (37, 21), (35, 44), (32, 50), (29, 44), (27, 21)])


# ------------------------------------------------------------------ certifications (CONTENT 6)
@icon('cert_first_aid')
def _(i):
    i.B(8, 14, 56, 54, 6)
    i.B(22, 7, 42, 16, 3)
    i.B(27, 10, 37, 14, 0, 0)
    i.cross(32, 34, 12, 8, 0)


@icon('cert_forklift')
def _(i):
    i.B(8, 26, 34, 48, 3)
    i.P([(12, 26), (16, 10), (30, 10), (30, 26), (26, 26), (26, 14), (19, 14), (16, 26)])
    i.L([(40, 6), (40, 50)], 5)
    i.L([(40, 44), (60, 44)], 5)
    i.C(15, 51, 7)
    i.C(31, 51, 7)
    i.C(15, 51, 2.5, 0)
    i.C(31, 51, 2.5, 0)


@icon('cert_night_shift')
def _(i):
    i.moon(28, 34, 22)
    i.burst(48, 16, 9, 4, 0.35)


@icon('cert_overtime_pay')
def _(i):
    i.clock(26, 28, 20)
    i.C(47, 47, 15, 0)
    i.nut(47, 47, 12)


@icon('cert_union_rep')
def _(i):
    i.B(18, 16, 48, 40, 5)                             # a raised fist
    for x in (25.5, 33, 40.5):
        i.L([(x, 16), (x, 27)], 2.5, 0)
    i.B(10, 26, 24, 38, 4)
    i.L([(20, 30), (48, 30)], 2.5, 0)
    i.B(22, 40, 44, 58, 2)


@icon('cert_safety_first')
def _(i):
    i.pie(32, 40, 22, 180, 360)
    i.B(4, 38, 60, 46, 3)
    i.B(28, 12, 36, 40, 2)
    i.L([(26, 22), (26, 38)], 2, 0)
    i.L([(38, 22), (38, 38)], 2, 0)


@icon('cert_time_and_a_half')
def _(i):
    i.R(32, 32, 24, 5)
    i.pie(32, 32, 17, -90, 90)
    i.pie(32, 32, 17, 90, 180)


@icon('cert_quick_hands')
def _(i):
    i.A(32, 32, 22, 200, 340, 6)
    i.P([(56, 14), (58, 32), (42, 26)])
    i.A(32, 32, 22, 20, 160, 6)
    i.P([(8, 50), (6, 32), (22, 38)])


@icon('cert_steel_toes')
def _(i):
    i.P([(14, 6), (34, 6), (34, 30), (54, 36), (58, 44), (58, 52), (14, 52)])
    i.B(10, 52, 60, 58, 1)
    i.A(52, 52, 17, 180, 300, 3, 0)
    i.L([(14, 16), (34, 16)], 2.5, 0)


@icon('cert_ladder_safety')
def _(i):
    i.L([(20, 6), (16, 58)], 5)
    i.L([(44, 6), (48, 58)], 5)
    for y in (16, 28, 40, 52):
        k = (y - 6) / 52
        i.L([(20 - 4 * k, y), (44 + 4 * k, y)], 4.5)


@icon('cert_fire_warden')
def _(i):
    i.shield(32, 32, 1.25)
    i.flame(32, 33, 0.72, 0)


@icon('cert_electrician')
def _(i):
    i.B(18, 22, 46, 44, 4)                             # a plug
    i.B(22, 6, 28, 22)
    i.B(36, 6, 42, 22)
    i.L([(32, 44), (32, 52), (24, 58)], 5)
    i.bolt(32, 33, 0.4, 0)


@icon('cert_chemist')
def _(i):
    i.P([(25, 6), (39, 6), (39, 24), (54, 52), (50, 58), (14, 58), (10, 52), (25, 24)])
    i.B(22, 4, 42, 9, 1)
    i.P([(27, 12), (37, 12), (37, 26), (41, 34), (23, 34), (27, 26)], 0)
    i.C(27, 46, 3, 0)
    i.C(37, 50, 2.5, 0)


@icon('cert_refrigeration')
def _(i):
    i.flake(32, 32, 24, 5)


@icon('cert_demolition_licence')
def _(i):
    i.B(12, 34, 52, 58, 3)                             # the plunger box
    i.L([(32, 34), (32, 14)], 5)
    i.L([(16, 14), (48, 14)], 6)
    i.L([(12, 46), (52, 46)], 2.5, 0)
    i.burst(53, 26, 8, 5, 0.4)


@icon('cert_marksman')
def _(i):
    i.R(32, 32, 26, 5)
    i.R(32, 32, 15, 5)
    i.C(32, 32, 5)


@icon('cert_close_quarters')
def _(i):
    i.L([(6, 16), (22, 32), (6, 48)], 7)
    i.L([(58, 16), (42, 32), (58, 48)], 7)
    i.burst(32, 32, 10, 4, 0.4, a0=pi / 4)


@icon('cert_scrapper')
def _(i):
    i.nut(26, 36, 19)
    i.nut(50, 16, 9)
    i.nut(52, 50, 7)


@icon('cert_second_wind')
def _(i):
    i.heart(32, 30, 1.45)
    i.L([(6, 32), (22, 32), (27, 20), (34, 42), (39, 32), (58, 32)], 3.5, 0)


@icon('cert_team_lead')
def _(i):
    i.person(12, 56, 0.72)
    i.person(52, 56, 0.72)
    i.C(32, 56, 19, 0)
    i.person(32, 58, 1.1)
    i.L([(22, 14), (32, 5), (42, 14)], 4.5)


@icon('cert_lone_wolf')
def _(i):
    i.R(32, 32, 27, 4.5)
    i.person(32, 50, 1.0)


@icon('cert_sweeper')
def _(i):
    i.quad(32, 32, 27, 8)
    i.clock(32, 32, 11)


@icon('cert_hazard_trained')
def _(i):
    i.P([(32, 5), (60, 54), (4, 54)])
    i.B(28.5, 22, 35.5, 40, 1, 0)
    i.C(32, 46, 3.6, 0)


@icon('cert_collector')
def _(i):
    i.quad(32, 32, 20, 5, gap=12)
    i.C(32, 32, 8)
    i.cross(52, 12, 8, 4.5)


# ------------------------------------------------------------------ power-ups (CONTENT 7)
@icon('pow_double_time')
def _(i):
    for x in (8, 30):
        i.P([(x, 10), (x + 24, 32), (x, 54), (x, 42), (x + 10, 32), (x, 22)])


@icon('pow_big_iron')
def _(i):
    i.bullet(32, 4, -pi / 2, 54, 26)


@icon('pow_scatterbrain')
def _(i):
    for a in (-0.5, 0.0, 0.5):
        i.bullet(8 + 50 * math.cos(a), 32 + 50 * math.sin(a), a, 20, 10)
    i.C(8, 32, 5)


@icon('pow_hot_lead')
def _(i):
    i.bullet(60, 40, 0, 26, 13)
    i.flame(20, 30, 0.95)


@icon('pow_live_current')
def _(i):
    i.bullet(60, 42, 0, 26, 13)
    i.bolt(20, 30, 1.0)


@icon('pow_acid_wash')
def _(i):
    i.bullet(60, 20, 0, 30, 13)
    i.drop(18, 30, 1.0)
    i.drop(42, 48, 0.7)


@icon('pow_deep_freeze')
def _(i):
    i.bullet(60, 46, 0, 26, 12)
    i.flake(21, 24, 17, 4)


@icon('pow_pierce_order')
def _(i):
    i.B(20, 8, 27, 56, 1)
    i.B(38, 8, 45, 56, 1)
    i.L([(2, 32), (60, 32)], 11, 0)
    i.arrow(4, 32, 60, 32, 5.5, 12)


@icon('pow_ricochet_memo')
def _(i):
    i.B(4, 4, 60, 9)
    i.B(4, 55, 60, 60)
    i.L([(8, 40), (22, 14), (38, 50)], 5)
    i.arrow(38, 50, 54, 18, 5, 11)


@icon('pow_seeker')
def _(i):
    i.A(26, 44, 30, 180, 300, 5.5)
    i.P([(52, 12), (36, 12), (46, 28)])
    i.R(50, 44, 9, 4)
    i.C(50, 44, 3)


@icon('pow_giant_rounds')
def _(i):
    i.bullet(24, 4, -pi / 2, 54, 24)
    i.bullet(50, 30, -pi / 2, 28, 11)


@icon('pow_bottomless')
def _(i):
    i.R(19, 32, 14, 6.5)
    i.R(45, 32, 14, 6.5)


@icon('pow_bubble')
def _(i):
    i.R(32, 32, 27, 5)
    i.A(32, 32, 20, 195, 265, 4)
    i.person(32, 50, 0.8)


@icon('pow_coffee')
def _(i):
    i.P([(10, 28), (46, 28), (42, 58), (14, 58)])
    i.R(48, 40, 10, 4.5)
    i.P([(12, 30), (44, 30), (43, 36), (13, 36)], 0)
    for x in (20, 30, 40):
        i.L([(x, 22), (x - 3, 16), (x + 3, 10), (x, 4)], 3.2)


@icon('pow_thorns')
def _(i):
    i.burst(32, 32, 29, 9, 0.56)
    i.C(32, 32, 10, 0)
    i.C(32, 32, 5)


@icon('pow_ghost')
def _(i):
    i.pie(32, 28, 21, 180, 360)
    i.P([(11, 27), (53, 27), (53, 58), (46, 50), (39, 58), (32, 50), (25, 58), (18, 50), (11, 58)])
    i.C(24, 28, 4.5, 0)
    i.C(40, 28, 4.5, 0)


@icon('pow_medkit')
def _(i):
    i.B(6, 20, 58, 56, 5)
    i.BO(22, 8, 42, 24, 3, 4.5)
    i.cross(32, 38, 12, 8, 0)


@icon('pow_rebar')
def _(i):
    i.shield(32, 32, 1.3)
    for x in (22, 32, 42):
        i.L([(x, 16), (x, 46)], 3.5, 0)


@icon('pow_giant')
def _(i):
    i.person(24, 58, 1.55)
    i.C(50, 58, 13, 0)
    i.person(52, 58, 0.62)


@icon('pow_nuke')
def _(i):
    i.C(32, 20, 16, sx=1.45, sy=0.9)
    i.C(18, 26, 8)
    i.C(46, 26, 8)
    i.P([(26, 26), (38, 26), (36, 44), (42, 56), (22, 56), (28, 44)])
    i.A(32, 44, 22, 20, 160, 3.5)


@icon('pow_time_clock')
def _(i):
    i.B(12, 5, 52, 11, 1)                              # an hourglass
    i.B(12, 53, 52, 59, 1)
    i.P([(16, 11), (48, 11), (34, 32), (48, 53), (16, 53), (30, 32)])
    i.P([(23, 15), (41, 15), (32, 27)], 0)


@icon('pow_magnet')
def _(i):
    i.A(32, 30, 22, 180, 360, 11)
    i.B(10, 30, 21, 48)
    i.B(43, 30, 54, 48)
    i.L([(10, 40), (21, 40)], 2.5, 0)
    i.L([(43, 40), (54, 40)], 2.5, 0)
    i.nut(32, 52, 7)


@icon('pow_turret_drop')
def _(i):
    i.turret(26, 40, 0.95)
    i.arrow(50, 4, 50, 26, 6, 11)


@icon('pow_air_support')
def _(i):
    i.P([(32, 4), (38, 20), (60, 30), (60, 36), (38, 32), (36, 44), (42, 50), (42, 54), (22, 54), (22, 50), (28, 44), (26, 32), (4, 36), (4, 30), (26, 20)])
    for x in (14, 50):
        i.C(x, 48, 3.5, sy=1.6)


@icon('pow_decoy_squad')
def _(i):
    i.person(20, 56, 1.05)
    for a in range(0, 360, 60):
        i.A(46, 34, 8, a, a + 34, 3)
    i.A(46, 56, 15, 180, 232, 3)
    i.A(46, 56, 15, 246, 294, 3)
    i.A(46, 56, 15, 308, 360, 3)


@icon('pow_shockwave')
def _(i):
    i.C(32, 32, 6)
    for r, w in ((16, 4.5), (24, 4), (31, 3.5)):
        for a0 in (-50, 130):
            i.A(32, 32, r, a0, a0 + 100, w)


@icon('pow_minefield')
def _(i):
    i.mine(32, 20, 1.15)
    i.mine(16, 46, 1.15)
    i.mine(48, 46, 1.15)


@icon('pow_drone_buddy')
def _(i):
    i.C(32, 34, 10)
    i.C(32, 36, 4, 0)
    for sg in (-1, 1):
        i.L([(32 + sg * 8, 28), (32 + sg * 20, 18)], 4)
        i.C(32 + sg * 20, 16, 9, sy=0.36)
    i.A(32, 36, 26, 30, 150, 3.5)


@icon('pow_gold_rush')
def _(i):
    i.nut(20, 44, 13)
    i.nut(44, 44, 13)
    i.nut(32, 22, 13)
    i.burst(54, 12, 8, 4, 0.35)


@icon('pow_sweep_assist')
def _(i):
    i.quad(32, 32, 28, 8, gap=4)
    i.L([(21, 32), (29, 41), (44, 24)], 6)


@icon('pow_overtime_now')
def _(i):
    i.C(32, 32, 28)
    i.bolt(32, 32, 0.95, 0)


@icon('pow_mystery_box')
def _(i):
    i.B(6, 12, 58, 56, 5)
    i.qmark(32, 30, 1.0, 6.5, 0)


# ------------------------------------------------------------------ mutators (CONTENT 8)
@icon('mut_short_staffed')
def _(i):
    i.person(14, 54, 0.95)
    for x in (36, 54):
        for a in range(0, 360, 72):
            i.A(x, 33, 7, a, a + 40, 3)
        i.A(x, 54, 9, 180, 240, 3)
        i.A(x, 54, 9, 300, 360, 3)


@icon('mut_pest_season')
def _(i):
    for x, y in ((16, 20), (46, 18), (30, 42), (54, 48), (10, 52)):
        i.bug(x, y, 0.52)


@icon('mut_big_game')
def _(i):
    i.bug(32, 36, 1.45)


@icon('mut_hostile_workplace')
def _(i):
    i.bug(32, 42, 0.95)
    i.crown(32, 12, 0.8)


@icon('mut_micromanagement')
def _(i):
    for x, y in ((10, 12), (54, 12), (10, 52), (54, 52)):
        i.L([(32, 32), (x, y)], 3.5)
        i.C(x, y, 7)
    i.C(32, 32, 13)
    i.C(32, 32, 5, 0)


@icon('mut_volatile_stock')
def _(i):
    i.C(28, 38, 18)                                    # a round bomb, lit
    i.B(24, 14, 32, 22, 1)
    i.L([(28, 14), (34, 6), (44, 8)], 3.5)
    i.burst(50, 10, 9, 5, 0.4)
    i.A(28, 38, 12, 190, 250, 3, 0)


@icon('mut_glass_ceiling')
def _(i):
    i.B(4, 10, 60, 19)
    i.L([(26, 8), (30, 14), (27, 21)], 2.5, 0)
    i.L([(40, 8), (36, 15), (41, 21)], 2.5, 0)
    i.arrow(32, 58, 32, 24, 7, 13)
    i.L([(18, 28), (12, 36)], 3)
    i.L([(46, 28), (52, 36)], 3)


@icon('mut_budget_cuts')
def _(i):
    i.R(14, 48, 9, 4.5)                                # scissors
    i.R(34, 52, 9, 4.5)
    i.L([(19, 41), (52, 6)], 5.5)
    i.L([(33, 43), (26, 6)], 5.5)
    i.nut(52, 40, 9)


@icon('mut_casual_friday')
def _(i):
    i.P([(20, 8), (27, 8), (32, 14), (37, 8), (44, 8), (60, 20), (52, 32), (46, 27), (46, 56), (18, 56), (18, 27), (12, 32), (4, 20)])     # a T-shirt
    i.burst(32, 38, 9, 5, 0.45, 0)


@icon('mut_open_bar')
def _(i):
    i.P([(8, 8), (56, 8), (35, 34), (35, 50), (46, 54), (46, 58), (18, 58), (18, 54), (29, 50), (29, 34)])
    i.P([(18, 13), (46, 13), (32, 30)], 0)
    i.P([(23, 20), (41, 20), (32, 30)])
    i.L([(40, 16), (54, 2)], 3)


@icon('mut_night_audit')
def _(i):
    i.moon(24, 26, 19)
    i.P([(22, 48), (40, 36), (58, 48), (40, 60)])     # an eye
    i.C(40, 48, 6, 0)
    i.C(40, 48, 2.5)


@icon('mut_fog_of_work')
def _(i):
    i.C(20, 28, 12)
    i.C(34, 20, 14)
    i.C(46, 28, 11)
    i.B(10, 26, 54, 38, 6)
    i.L([(8, 46), (48, 46)], 4.5)
    i.L([(18, 55), (58, 55)], 4.5)


@icon('mut_low_gravity')
def _(i):
    i.B(4, 54, 60, 59, 1)
    i.person(32, 40, 0.85)
    for x in (10, 54):
        i.arrow(x, 46, x, 14, 5, 10)
    i.L([(24, 47), (40, 47)], 2.5)


@icon('mut_buddy_system')
def _(i):
    i.person(18, 50, 0.95)
    i.person(46, 50, 0.95)
    i.L([(18, 57), (46, 57)], 4.5)
    i.L([(26, 40), (38, 40)], 4)


@icon('mut_rush_hour')
def _(i):
    i.clock(36, 36, 20)                                # a stopwatch in a hurry
    i.B(32, 8, 40, 16)
    i.L([(51, 19), (56, 14)], 4.5)
    for y in (26, 36, 46):
        i.L([(2, y), (12, y)], 4)


@icon('mut_performance_bonus')
def _(i):
    for k, (x, h) in enumerate(((8, 16), (24, 28), (40, 40))):
        i.B(x, 58 - h, x + 12, 58)
    i.arrow(6, 30, 50, 6, 4.5, 11)
    i.nut(54, 44, 8)


# ------------------------------------------------------------------ mission types (GAME_DESIGN 7)
@icon('mis_sweep')
def _(i):
    i.quad(32, 32, 28, 10, gap=6)
    i.C(32, 32, 5)


@icon('mis_hold')
def _(i):
    i.P([(27, 26), (37, 26), (46, 58), (18, 58)])
    i.P([(29, 36), (35, 36), (38, 50), (26, 50)], 0)
    i.C(32, 20, 7)
    for r in (15, 24):
        i.A(32, 20, r, 210, 330, 4)


@icon('mis_haul')
def _(i):
    i.B(8, 18, 50, 42, 3)
    i.L([(8, 28), (50, 28)], 2.5, 0)
    i.C(18, 46, 8)
    i.C(40, 46, 8)
    i.C(18, 46, 3, 0)
    i.C(40, 46, 3, 0)
    i.B(2, 55, 62, 59)
    i.P([(54, 20), (63, 30), (54, 40)])


@icon('mis_hunt')
def _(i):
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        i.L([(32 + sx * 26, 32 + sy * 12), (32 + sx * 26, 32 + sy * 26), (32 + sx * 12, 32 + sy * 26)], 5.5)
    i.crown(32, 32, 0.85)


@icon('mis_nest')
def _(i):
    i.pie(32, 54, 28, 180, 360)
    i.B(4, 52, 60, 58, 1)
    i.C(32, 46, 9, 0, sy=0.8)
    for x, y in ((14, 46), (50, 46), (24, 32), (40, 32)):
        i.C(x, y, 4, 0, sy=1.3)
    i.C(32, 14, 5, sy=1.3)


@icon('mis_salvage')
def _(i):
    i.crate(32, 44, 1.15)
    i.arrow(32, 26, 32, 3, 7, 12)


@icon('mis_blackout')
def _(i):
    i.C(32, 26, 15)
    i.B(25, 38, 39, 50, 2)
    i.L([(25, 44), (39, 44)], 2, 0)
    i.B(28, 50, 36, 55, 1)
    for a in (-150, -120, -60, -30, 180, 0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        i.L([(32 + 20 * c, 26 + 20 * s), (32 + 28 * c, 26 + 28 * s)], 3.5)
    i.L([(27, 30), (32, 22), (37, 30)], 2.5, 0)


@icon('mis_rush')
def _(i):
    for x in (4, 20, 36):
        i.L([(x, 14), (x + 14, 32), (x, 50)], 6.5)
    i.B(55, 8, 60, 56)


@icon('mis_last_call')
def _(i):
    i.P([(24, 4), (40, 4), (44, 12), (44, 30), (36, 40), (28, 40), (20, 30), (20, 12)])     # the pod coming down on its ring
    i.B(26, 12, 38, 22, 2, 0)
    for x in (10, 54):
        i.L([(x, 4), (x, 20)], 3.5)
    i.d.ellipse((6 * SS, 42 * SS, 58 * SS, 60 * SS), outline=255, width=int(4 * SS))


@icon('mis_payday')
def _(i):
    i.nut(32, 34, 20)
    for a in range(8):
        c, s = math.cos(a * pi / 4 + pi / 8), math.sin(a * pi / 4 + pi / 8)
        i.L([(32 + 25 * c, 34 + 25 * s), (32 + 30 * c, 34 + 30 * s)], 4)


@icon('mis_supervisor')
def _(i):
    i.crown(32, 28, 1.5)
    i.B(8, 46, 56, 54, 1)


@icon('mis_boss')
def _(i):
    i.C(32, 32, 28)
    i.C(32, 32, 19, 0)
    for k in range(6):
        a = k * pi / 3 + pi / 6
        i.P([(32 + 21 * math.cos(a - 0.26), 32 + 21 * math.sin(a - 0.26)), (32 + 21 * math.cos(a + 0.26), 32 + 21 * math.sin(a + 0.26)), (32 + 10 * math.cos(a), 32 + 10 * math.sin(a))])


GROUPS = [('fam_', 'WEAPON FAMILIES', (242, 237, 224)), ('gad_', 'GADGETS', SEATS[1]), ('suit_', 'SUITS', SEATS[0]), ('cert_', 'CERTIFICATIONS', (90, 240, 120)),
          ('pow_', 'POWER-UPS', HAZ), ('mut_', 'MUTATORS', (255, 70, 80)), ('mis_', 'MISSION TYPES', (120, 210, 255))]


def icons():
    names = list(ICONS)
    cols = 12
    rows = (len(names) + cols - 1) // cols
    atlas = Image.new('L', (cols * CELL, rows * CELL), 0)
    table = {}
    for k, n in enumerate(names):
        i = I()
        ICONS[n](i)
        im = i.im.resize((CELL - 8, CELL - 8), Image.LANCZOS)          # a 4 px margin a side, so bilinear reads do not bleed
        x, y = (k % cols) * CELL, (k // cols) * CELL
        atlas.paste(im, (x + 4, y + 4))
        table[n] = [x, y, CELL, CELL]
    atlas.save(os.path.join(UI, 'icons.png'), optimize=True)
    json.dump(dict(_schema='The icon atlas (ART_DIRECTION 9, pack A3): icons.png is 8-bit grey coverage, one 96 px cell an icon with a 4 px margin; '
                           'rect is x, y, w, h in pixels. Draw it tinted: the seat colour, the rarity colour or hazard yellow. Names: fam_ a weapon family, '
                           'gad_ a gadget id, suit_ a suit id, cert_ a certification, pow_ a power-up id, mut_ a mutator, mis_ a mission type.',
                   cell=CELL, size=list(atlas.size), icons=table), open(os.path.join(UI, 'icons.json'), 'w'), indent=1)
    # the check sheet: every icon on ink at 96 px and at 32 px, named
    from PIL import ImageFont
    f = ImageFont.load_default()
    cw, chh = 150, 150
    sheet = Image.new('RGB', (cols * cw, 0 + sum(40 + ((sum(1 for n in names if n.startswith(p)) + cols - 1) // cols) * chh for p, _, _ in GROUPS)), INK)
    d = ImageDraw.Draw(sheet)
    y = 0
    for p, title, col in GROUPS:
        stencil(d, title, 12, y + 10, 20, col)
        y += 40
        mine = [n for n in names if n.startswith(p)]
        for k, n in enumerate(mine):
            x0, y0 = (k % cols) * cw, y + (k // cols) * chh
            r = table[n]
            a = atlas.crop((r[0], r[1], r[0] + CELL, r[1] + CELL))
            sheet.paste(Image.new('RGB', a.size, col), (x0 + 8, y0 + 4), a)
            small = a.resize((32, 32), Image.LANCZOS)
            sheet.paste(Image.new('RGB', small.size, col), (x0 + 110, y0 + 60), small)
            d.text((x0 + 8, y0 + 106), n[len(p):][:22], fill=(200, 205, 215), font=f)
        y += ((len(mine) + cols - 1) // cols) * chh
    sheet.save(os.path.join(CAP, 'a3_icons.png'))
    print('ICONS %d in %d x %d' % (len(names), atlas.size[0], atlas.size[1]))


# ------------------------------------------------------------------ the mark, the logo, the app icon
def mark(size, width=None, glow=0.0, cols=SEATS, gap=6):
    """The quadrant: a ring cut in four by a diagonal cross, up, right, down, left (ART_DIRECTION 8.4)."""
    s4 = size * 4
    im = Image.new('RGBA', (s4, s4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = s4 * 0.46
    w = int((width or 0.25) * r)
    for a0, col in zip((225, 315, 45, 135), cols):
        d.arc((s4 / 2 - r, s4 / 2 - r, s4 / 2 + r, s4 / 2 + r), a0 + gap, a0 + 90 - gap, fill=col + (255,), width=w)
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(s4 * 0.035))
        g.putalpha(g.getchannel('A').point(lambda v: int(v * glow)))
        im = Image.alpha_composite(g, im)
    return im.resize((size, size), Image.LANCZOS)


def logo(mono=False):
    """SQUADRANT in SQ Stencil, its Q the mark."""
    H = 160
    u = H / 24.0
    adv = 24 * u
    W = int(adv * 9 - 8 * u + 2 * 40)
    im = Image.new('RGBA', (W * 2, (H + 80) * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (255, 255, 255, 255) if mono else HAZ + (255,)
    x = 80
    for k, ch in enumerate('SQUADRANT'):
        if ch == 'Q':
            m = mark(int(26 * u * 2), 0.30, cols=[(255, 255, 255)] * 4 if mono else SEATS)
            im.alpha_composite(m, (int(x + 8 * u * 2 - m.size[0] / 2), int(80 + 12 * u * 2 - m.size[1] / 2)))
            d.line([(x + 10.5 * u * 2, 80 + 14.5 * u * 2), (x + 17 * u * 2, 80 + 22 * u * 2)], fill=col, width=int(3.6 * u * 2))    # the Q's tail
        else:
            stencil(d, ch, x, 80, H * 2, col, weight=3.6)
        x += adv * 2
    return im.resize((W, H + 80), Image.LANCZOS)


def app_icon(install):
    out = os.path.join(UI, 'app_icon')
    os.makedirs(out, exist_ok=True)
    S = 432                                                # the adaptive icon's layers at xxxhdpi: 108 dp, the middle 66 dp always shown
    # background: ink with a soft pool of light (a hazard band was tried: a launcher's mask left a sliver of it)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rr = np.hypot(xx - S / 2, yy - S / 2) / (S * 0.5)
    base = np.array(INK, np.float32)[None, None, :] + np.clip(1 - rr, 0, 1)[..., None] ** 1.5 * np.array([26, 30, 52], np.float32)
    bg = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGB')
    fg = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    m = mark(int(S * 0.56), 0.30, glow=0.55)              # 242 px: inside the 264 px safe circle
    fg.alpha_composite(m, ((S - m.size[0]) // 2, (S - m.size[1]) // 2 - 6))
    d = ImageDraw.Draw(fg)
    d.ellipse((S / 2 - 15, S / 2 - 21, S / 2 + 15, S / 2 + 9), fill=(255, 255, 255, 255))               # the squad: the dot the four sides close on
    bg.save(os.path.join(out, 'adaptive_background_432.png'))
    fg.save(os.path.join(out, 'adaptive_foreground_432.png'))
    # the plain square (browser, legacy launcher): the two layers' middle 72 of 108 dp, enlarged
    full = Image.alpha_composite(bg.convert('RGBA'), fg)
    c = int(S * 18 / 108)
    sq = full.crop((c, c, S - c, S - c)).resize((1024, 1024), Image.LANCZOS)
    sq.save(os.path.join(out, 'icon_1024.png'))
    web = {n: sq.resize((n, n), Image.LANCZOS).convert('RGB') for n in (180, 192, 512)}
    for n, im in web.items():
        im.save(os.path.join(out, 'icon-%d.png' % n), optimize=True)
    dens = {'mdpi': 1.0, 'hdpi': 1.5, 'xhdpi': 2.0, 'xxhdpi': 3.0, 'xxxhdpi': 4.0}
    legacy = {}
    for name, k in dens.items():
        n = int(48 * k)
        r = sq.resize((n * 4, n * 4), Image.LANCZOS)
        mk = Image.new('L', (n * 4, n * 4), 0)
        ImageDraw.Draw(mk).rounded_rectangle((n * 0.16, n * 0.16, n * 4 - n * 0.16, n * 4 - n * 0.16), n * 0.9, fill=255)
        r.putalpha(mk)
        legacy[name] = r.resize((n, n), Image.LANCZOS)
        legacy[name].save(os.path.join(out, 'ic_launcher_%s.png' % name))
    if install:
        res = os.path.join(ROOT, 'android', 'app', 'src', 'main', 'res')
        for name, k in dens.items():
            n = int(108 * k)
            folder = os.path.join(res, 'mipmap-' + name)
            bg.resize((n, n), Image.LANCZOS).save(os.path.join(folder, 'ic_launcher_background.png'), optimize=True)
            fg.resize((n, n), Image.LANCZOS).save(os.path.join(folder, 'ic_launcher_foreground.png'), optimize=True)
            legacy[name].save(os.path.join(folder, 'ic_launcher.png'), optimize=True)
        for n, im in web.items():
            im.save(os.path.join(ROOT, 'web', 'icon-%d.png' % n), optimize=True)
        print('APP ICON installed over android res mipmap-* and web/icon-*.png')
    return bg, fg, sq, legacy


def brand(install):
    lg, lm = logo(), logo(mono=True)
    lg.save(os.path.join(UI, 'logo.png'), optimize=True)
    lm.save(os.path.join(UI, 'logo_mono.png'), optimize=True)
    mk = mark(512, 0.30)
    mk.save(os.path.join(UI, 'mark.png'), optimize=True)
    bg, fg, sq, legacy = app_icon(install)
    sheet = Image.new('RGB', (1800, 1000), (40, 44, 58))
    sheet.paste(INK, (0, 0, 1800, 300))
    sheet.paste(lg.resize((lg.size[0] * 3 // 5, lg.size[1] * 3 // 5)), (40, 40), lg.resize((lg.size[0] * 3 // 5, lg.size[1] * 3 // 5)))
    small = lm.resize((lm.size[0] // 4, lm.size[1] // 4), Image.LANCZOS)
    sheet.paste(small, (40, 210), small)
    sheet.paste(PAPER, (1150, 30, 1780, 270))
    ink = Image.new('RGBA', lm.size, INK + (255,))
    ink.putalpha(lm.getchannel('A'))
    ink = ink.resize((lm.size[0] * 2 // 5, lm.size[1] * 2 // 5), Image.LANCZOS)
    sheet.paste(ink, (1180, 100), ink)
    sheet.paste(mk.resize((200, 200), Image.LANCZOS), (900, 50), mk.resize((200, 200), Image.LANCZOS))
    x = 40
    sheet.paste(bg.resize((300, 300)), (x, 340))
    f2 = Image.new('RGB', (300, 300), (90, 94, 104))
    f2.paste(fg.resize((300, 300), Image.LANCZOS), (0, 0), fg.resize((300, 300), Image.LANCZOS))
    sheet.paste(f2, (x + 320, 340))
    sheet.paste(sq.resize((300, 300), Image.LANCZOS), (x + 640, 340))
    for k, shape in enumerate(('circle', 'squircle')):          # what a launcher's mask leaves of the adaptive layers
        full = Image.alpha_composite(bg.convert('RGBA'), fg)
        c = int(432 * 18 / 108)
        v = full.crop((c, c, 432 - c, 432 - c)).resize((300, 300), Image.LANCZOS)
        m = Image.new('L', (300, 300), 0)
        if shape == 'circle':
            ImageDraw.Draw(m).ellipse((0, 0, 299, 299), fill=255)
        else:
            ImageDraw.Draw(m).rounded_rectangle((0, 0, 299, 299), 90, fill=255)
        sheet.paste(v, (x + 960 + k * 320, 340), m)
    xx = 40
    for n in ('xxxhdpi', 'xxhdpi', 'xhdpi', 'hdpi', 'mdpi'):
        sheet.paste(legacy[n], (xx, 700), legacy[n])
        xx += legacy[n].size[0] + 30
    for n in (180, 96, 48, 32):
        sheet.paste(sq.resize((n, n), Image.LANCZOS), (xx + 60, 700))
        xx += n + 30
    sheet.save(os.path.join(CAP, 'a3_brand.png'))
    print('BRAND logo %s, mark 512, app icon masters in assets/ui/app_icon' % (lg.size,))


# ------------------------------------------------------------------ paper and stamps
def fbm(n, beta, seed, lo=1):
    r = np.random.default_rng(seed)
    f = np.fft.fft2(r.standard_normal((n, n)))
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij')
    k = np.sqrt(fx * fx + fy * fy)
    k[0, 0] = 1
    amp = 1.0 / k ** beta
    amp[k < lo] = 0
    a = np.real(np.fft.ifft2(f * amp))
    a -= a.min()
    return (a / a.max()).astype(np.float32)


def paper_and_stamps():
    # the sheet: a 256 px tile of #F2EDE0 with fibre and a faint mottle; multiply-safe, tiles in both directions
    n = 256
    g = 0.5 * fbm(n, 1.8, 5) + 0.3 * fbm(n, 0.9, 6, lo=8) + 0.2 * np.abs(fbm(n, 0.4, 7, lo=40) - 0.5) * 2
    shade = 1.0 - 0.04 * (g - g.mean()) / (g.std() + 1e-6) * 0.5
    tile = np.clip(np.array(PAPER, np.float32)[None, None, :] * shade[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(tile, 'RGB').save(os.path.join(UI, 'paper_tile.png'), optimize=True)

    # the stamps: one atlas, 8-bit grey coverage with the rubber's wear in it (tint: red #D8342A on paper, or ink)
    words = ['PAID', 'CLEARED', 'APPROVED', 'VOID', 'OVERDUE', 'DEDUCTED', 'HAZARD PAY', 'FINAL NOTICE', 'TERMS APPLY', 'OVERTIME', 'FAILED', 'ILLEGAL']
    wear = fbm(1024, 1.1, 9, lo=6)
    cells = []
    for k, w in enumerate(words):
        size = 64
        tw = len(w) * size - size / 3
        W, H = int(tw + 76), 132
        im = Image.new('L', (W * 2, H * 2), 0)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, W * 2 - 8, H * 2 - 8), 22, outline=255, width=12)
        d.rounded_rectangle((30, 30, W * 2 - 30, H * 2 - 30), 10, outline=255, width=4)
        stencil(d, w, W, H - size, size * 2, 255, 'm', weight=3.8)
        im = im.resize((W, H), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255
        wr = wear[(k * 97) % 512:(k * 97) % 512 + H, (k * 53) % 300:(k * 53) % 300 + W]
        a = a * np.clip((wr - 0.30) * 5.0, 0.0, 1.0) * (0.86 + 0.14 * wear[:H, :W])
        cells.append((w.lower().replace(' ', '_'), Image.fromarray((a * 255).astype(np.uint8), 'L')))
    # the round ones: the star (a quadrant, struck once a star on the pay stub), the punch hole, a coffee ring, a paper clip's shadow is not needed
    def round_stamp(draw_fn, size=132, worn=True, seed=0):
        im = Image.new('L', (size * 2, size * 2), 0)
        draw_fn(ImageDraw.Draw(im), size * 2)
        im = im.resize((size, size), Image.LANCZOS)
        a = np.asarray(im, np.float32) / 255
        if worn:
            wr = wear[600 + seed * 40:600 + seed * 40 + size, 300 + seed * 60:300 + seed * 60 + size]
            a = a * np.clip((wr - 0.28) * 5.0, 0.0, 1.0)
        return Image.fromarray((a * 255).astype(np.uint8), 'L')

    def star(d, s):
        r = s * 0.44
        for a0 in (225, 315, 45, 135):
            d.arc((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), a0 + 7, a0 + 83, fill=255, width=int(r * 0.34))
        d.ellipse((s / 2 - r * 0.2, s / 2 - r * 0.2, s / 2 + r * 0.2, s / 2 + r * 0.2), fill=255)

    def hole(d, s):
        d.ellipse((s * 0.2, s * 0.2, s * 0.8, s * 0.8), fill=255)

    def ring(d, s):
        d.arc((s * 0.08, s * 0.08, s * 0.92, s * 0.92), 20, 330, fill=255, width=int(s * 0.035))
        d.arc((s * 0.11, s * 0.10, s * 0.93, s * 0.94), 60, 250, fill=150, width=int(s * 0.02))

    def seal(d, s):
        r = s * 0.46
        d.ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), outline=255, width=int(s * 0.04))
        d.ellipse((s / 2 - r * 0.78, s / 2 - r * 0.78, s / 2 + r * 0.78, s / 2 + r * 0.78), outline=255, width=int(s * 0.015))
        stencil(d, 'SQ', s / 2, s / 2 - s * 0.19, s * 0.2, 255, 'm')
        stencil(d, 'CLEARANCE', s / 2, s / 2 + s * 0.05, s * 0.065, 255, 'm')
        stencil(d, 'CO', s / 2, s / 2 + s * 0.15, s * 0.065, 255, 'm')
    cells += [('star', round_stamp(star, seed=1)), ('star_clean', round_stamp(star, worn=False)), ('punch_hole', round_stamp(hole, 64, worn=False)),
              ('coffee_ring', round_stamp(ring, 200, seed=2)), ('seal', round_stamp(seal, 200, seed=3))]
    # the perforated edge (a strip that tiles along x) and a barcode
    perf = Image.new('L', (64, 24), 255)
    pd = ImageDraw.Draw(perf)
    for x in (16, 48):
        pd.ellipse((x - 9, -9, x + 9, 9), fill=0)
    cells.append(('perforation', perf))
    bc = Image.new('L', (200, 56), 0)
    bd = ImageDraw.Draw(bc)
    r = np.random.default_rng(4)
    x = 4
    while x < 192:
        w = int(r.integers(2, 7))
        bd.rectangle((x, 0, x + w - 1, 55), fill=255)
        x += w + int(r.integers(2, 6))
    cells.append(('barcode', bc))
    # pack them in rows of 1024
    AW, x, y, rowh, table = 1024, 0, 0, 0, {}
    placed = []
    for name, im in cells:
        if x + im.size[0] + 4 > AW:
            x, y, rowh = 0, y + rowh + 4, 0
        placed.append((name, im, x, y))
        table[name] = [x, y, im.size[0], im.size[1]]
        x += im.size[0] + 4
        rowh = max(rowh, im.size[1])
    atlas = Image.new('L', (AW, y + rowh), 0)
    for name, im, x, y in placed:
        atlas.paste(im, (x, y))
    atlas.save(os.path.join(UI, 'stamps.png'), optimize=True)
    json.dump(dict(_schema='The paper and stamp set (ART_DIRECTION 8.1, pack A3). stamps.png is 8-bit grey coverage with the rubber\'s wear in it; rect is x, y, w, h. '
                           'Tint a stamp ink red #D8342A (or #0A0C14) and turn it a few degrees. star: struck once a star on the pay stub (star_clean for the HUD and the '
                           'board). punch_hole: drawn in the screen behind\'s colour. perforation: a 64 px strip that tiles along x, cut from a sheet\'s top edge. '
                           'paper_tile.png: 256 px, tiles both ways, the sheet\'s colour with its fibre.',
                   size=list(atlas.size), inkRed='#D8342A', stamps=table), open(os.path.join(UI, 'stamps.json'), 'w'), indent=1)
    # the check picture: a pay stub made of them
    W, H = 1100, 760
    im = Image.new('RGB', (W, H), (40, 44, 58))
    sheet = Image.new('RGB', (760, 660))
    for yy in range(0, 660, n):
        for xx in range(0, 760, n):
            sheet.paste(Image.fromarray(tile, 'RGB'), (xx, yy))
    sd = ImageDraw.Draw(sheet)
    stencil(sd, 'PAY STUB', 90, 40, 44, INK)
    stencil(sd, 'CONTRACT 1.3  ROOT CAUSE ANALYSIS', 90, 110, 18, INK)
    for k, (a, b) in enumerate((('BASE PAY', '372'), ('SWEEPS X19', '190'), ('NOISE COMPLAINT', '-11'), ('TOTAL', '551'))):
        stencil(sd, a, 90, 180 + k * 54, 24, INK)
        stencil(sd, b, 660, 180 + k * 54, 24, INK, 'r')

    def put(name, x, y, col, ang=0.0, scale=1.0):
        r = table[name]
        a = atlas.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
        if scale != 1.0:
            a = a.resize((int(a.size[0] * scale), int(a.size[1] * scale)), Image.LANCZOS)
        a = a.rotate(ang, expand=True, resample=Image.BICUBIC)
        sheet.paste(Image.new('RGB', a.size, col), (x, y), a)
    red = (216, 52, 42)
    put('punch_hole', 14, 20, (40, 44, 58))
    put('coffee_ring', 520, 20, (150, 110, 70))
    for k in range(3):
        put('star', 90 + k * 140, 420, red, ang=(-8, 5, -3)[k])
    put('cleared', 380, 560, red, ang=-6, scale=0.8)
    put('paid', 540, 400, (10, 12, 20), ang=8, scale=0.8)
    put('barcode', 90, 590, INK)
    pr = table['perforation']
    pf = atlas.crop((pr[0], pr[1], pr[0] + pr[2], pr[1] + pr[3]))
    for xx in range(0, 760, 64):
        sheet.paste((40, 44, 58), (xx, 0), ImageChops.invert(pf))
    im.paste(sheet, (40, 50))
    xx, yy = 830, 50
    for name in ('void', 'overdue', 'deducted', 'failed', 'illegal', 'overtime'):
        r = table[name]
        a = atlas.crop((r[0], r[1], r[0] + r[2], r[1] + r[3])).resize((int(r[2] * 0.45), int(r[3] * 0.45)), Image.LANCZOS)
        im.paste(Image.new('RGB', a.size, PAPER), (xx, yy), a)
        yy += 70
    r = table['seal']
    a = atlas.crop((r[0], r[1], r[0] + r[2], r[1] + r[3]))
    im.paste(Image.new('RGB', a.size, PAPER), (xx, yy + 10), a)
    im.save(os.path.join(CAP, 'a3_paper.png'))
    print('PAPER tile 256, STAMPS %d in %d x %d' % (len(cells), atlas.size[0], atlas.size[1]))


if __name__ == '__main__':
    os.makedirs(UI, exist_ok=True)
    os.makedirs(CAP, exist_ok=True)
    icons()
    brand('--install' in sys.argv)
    paper_and_stamps()
