"""Pack A13, world 10, Brightacre Tower: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w10.py [--only w10_lobby] [--no-ground]

Writes assets/tex/w10_albedo_0..3.png, w10_nrh_0..3.png (0 white marble, 1 carpet, 2 glass floor, 3 server grille),
w10_gobo.png (the window mullions: the earthlight comes in through the tower's glass), assets/arena/w10_<name>.json +
_splat.png, and captures/fable/a13_ground.png and a13_arena_<name>.png. The splat's channels: red carpet ("carpet"), green
glass floor ("glass"), blue server grille ("grille"), what is left marble; alpha (wetness) low: the tower is dry and polished.

The client's orbital head office (CONTENT 1): white marble and gold, blue earthlight through glass, red alarm. The light is
the earth's (look.json's world 10 `sun`, blue-white, through the window mullions: the gobo) and the office's own warm white
fixed lights. Red in the tower is always security: a laser grid, a turret that has not been turned, an eye. The far side of
every floor is the tower's glass (`breakable-wall` panes that vent when broken, then seal); its sides are office walls; the
camera's side is low partitions and planters (nothing over about 3 m stands there).
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_arenas import CAP, S, TEX, Arena, fbm, sat, save_material, seg_dist  # noqa: E402

ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
N = 512
WARM, EARTHL, LAMPL, SRV = '#FFF2DC', '#BFD8FF', '#FFF0C8', '#5AFFB0'   # office light, earthlight by the glass, emergency lamps, the racks' glow
WARM_S, EARTH_S, LAMP_S, SRV_S = 2.6, 2.2, 3.6, 1.6
TINT = {'w10_column': ((236, 234, 228), 0.75), 'w10_column_s': ((236, 234, 228), 0.75), 'w10_desk': ((240, 240, 244), 0.6), 'w10_desk_row': ((240, 240, 244), 0.0),
        'w10_chair': ((30, 30, 36), 0.3), 'w10_plant': ((60, 130, 70), 0.5), 'w10_planter': ((60, 130, 70), 0.0), 'w10_reception': ((236, 234, 228), 2.5),
        'w10_logo': ((200, 160, 74), 2.4), 'w10_gate': ((150, 154, 164), 0.0), 'w10_laser_post': ((255, 46, 90), 0.25), 'w10_turret': ((255, 46, 90), 0.6),
        'w10_window': ((26, 42, 68), 0.0), 'w10_mullion': ((240, 240, 244), 0.3), 'w10_wall': ((240, 240, 244), 0.0), 'w10_wall_low': ((240, 240, 244), 0.0),
        'w10_rack': ((18, 20, 24), 0.0), 'w10_duct': ((40, 44, 52), 0.55), 'w10_lamp': ((255, 240, 200), 0.3), 'w10_cooler': ((220, 236, 255), 0.3),
        'w10_sofa': ((18, 20, 24), 0.0), 'w10_bar': ((106, 74, 48), 0.0), 'w10_table': ((106, 74, 48), 0.0), 'w10_tree': ((60, 130, 70), 1.3),
        'w10_safe': ((154, 160, 170), 0.0), 'w10_alcove': ((236, 234, 228), 0.0), 'w10_screen': ((90, 184, 255), 0.0)}


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def mix(alb, col, t):
    return alb * (1 - t[..., None]) + hexc(col)[None, None, :] * t[..., None]


def ground():
    mats = []
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    big, mid, fine = fbm(N, 1.9, 1061, lo=2), fbm(N, 1.3, 1062, lo=8), fbm(N, 0.7, 1063, lo=40)
    # 0 white marble: 1 m slabs (four to the 4 m tile) with hairline seams, each slab its own cut of grey veins
    seam = np.maximum(sat(1.0 - np.abs(((xx + 64) % 128) - 64) / 1.2), sat(1.0 - np.abs(((yy + 64) % 128) - 64) / 1.2))
    slab = ((xx // 128).astype(np.int32) * 7 + (yy // 128).astype(np.int32) * 13) % 5
    warp = fbm(N, 1.6, 1064, lo=2)
    vein = sat(1.0 - np.abs(np.sin((xx * (0.6 + 0.1 * slab) + yy * 0.8) / N * 2 * np.pi * 3 + warp * 7.0)) * 14) * sat((mid - 0.35) * 3)
    alb = lerp3(hexc('#CFCBC3'), hexc('#E2DED6'), sat(0.4 + 0.3 * big + 0.06 * slab))
    alb = mix(mix(alb, '#8A867E', vein * 0.6), '#A8A296', seam * 0.85)
    mats.append(alb)
    save_material(10, 0, alb, sat(0.5 - 0.4 * seam + 0.05 * fine), sat(0.08 + 0.05 * fine + 0.3 * seam), 0.006)
    # 1 carpet: the client's navy, a woven grain and a small gold diamond in a 0.5 m repeat
    weave = 0.5 + 0.5 * np.sin(xx * 2 * np.pi / 4) * np.sin(yy * 2 * np.pi / 4)
    dx, dy = np.abs(((xx + 32) % 64) - 32), np.abs(((yy + 32) % 64) - 32)
    diamond = sat(1.0 - np.abs(dx + dy - 10) / 1.5) * 0.8
    alb = lerp3(hexc('#202A44'), hexc('#2E3C5E'), sat(0.4 + 0.3 * fine + 0.2 * weave + 0.1 * big))
    alb = mix(alb, '#8A7440', diamond)
    mats.append(alb)
    save_material(10, 1, alb, sat(0.5 + 0.2 * weave + 0.2 * fine), sat(0.85 + 0.1 * fine), 0.004)
    # 2 glass floor: 1 m panes in thin white frames over the drop: deep blue, the earth's glow far below in soft patches
    frame = np.maximum(sat(1.0 - np.abs(((xx + 64) % 128) - 64) / 2.5), sat(1.0 - np.abs(((yy + 64) % 128) - 64) / 2.5))
    glow = sat((fbm(N, 1.8, 1071, lo=2) - 0.45) * 2.2)
    alb = lerp3(hexc('#0C1426'), hexc('#2A4A78'), sat(glow * 0.8 + 0.1 * mid))
    alb = mix(mix(alb, '#BFD8FF', sat((glow - 0.6) * 2.5) * 0.5), '#E8ECF2', frame * 0.9)
    mats.append(alb)
    save_material(10, 2, alb, sat(0.5 + 0.4 * frame), sat(0.03 + 0.25 * frame), 0.004)
    # 3 server grille: a steel grating, 5 cm squares over the dark under the floor, a cable or a light far down now and then
    gx, gy = (xx % 16), (yy % 16)
    bar = np.maximum(sat(1.0 - np.abs(gx - 8) / 2.0), sat(1.0 - np.abs(gy - 8) / 2.0))
    under = sat((fbm(N, 1.5, 1081, lo=3) - 0.55) * 4) * 0.4
    alb = lerp3(hexc('#06080C'), hexc('#1A2A24'), under) * (1 - bar[..., None]) + lerp3(hexc('#5A6068'), hexc('#7A8088'), sat(0.4 + 0.4 * mid))[...] * bar[..., None]
    mats.append(alb)
    save_material(10, 3, alb, sat(0.2 + 0.8 * bar), sat(0.35 + 0.15 * fine), 0.03)
    # the gobo: the tower's window frames, six panes to its 24 m (mullions 0.6 m, a transom every 6 m), the glass a little uneven
    mull = np.maximum(sat(1.0 - np.abs(((xx + 43) % 85.33) - 42.67) / 6.5), sat(1.0 - np.abs(((yy + 64) % 128) - 64) / 4.0))
    g = sat(1.0 - mull) * (0.85 + 0.15 * fbm(N, 1.6, 1096, lo=2))
    Image.fromarray((g * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w10_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 5, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w10_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    sheet.paste(Image.fromarray((g * 255).astype(np.uint8)).convert('RGB'), (4 * N, 0))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a13_ground.png'))
    print('W10 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w10_')) // 1024))


class Tower(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=10)
        self.tint = TINT
        self.weather = dict(kind='none', density=0.0, color='#FFFFFF')
        self.carpet = np.zeros((S, S), np.float32)
        self.glass = np.zeros((S, S), np.float32)
        self.grille = np.zeros((S, S), np.float32)
        self.nlaser = 0

    # ---- ground
    def splat10(self):
        """Channels: red carpet, green glass floor, blue server grille; what is left marble; alpha low (polished, dry). Out past
        the windows the glass floor stands for the night outside."""
        out = sat((self.o - 1.12) * 6)
        glass = sat(np.maximum(self.glass, out))
        grille = sat(self.grille) * (1 - glass)
        carpet = sat(self.carpet) * (1 - glass) * (1 - grille)
        wet = sat(0.06 + 0.04 * self.n[3] + 0.25 * glass)
        self.sp = sat(np.stack([carpet, glass, grille, wet], -1))
        print('%s splat: carpet %.2f, glass %.2f, grille %.2f' % (self.key, float(carpet.mean()), float(glass.mean()), float(grille.mean())))

    def disc(self, name, x, y, r, soft=2.0, v=1.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((r - np.hypot(self.x - x, self.y - y)) * soft + 0.5)))

    def band(self, name, x0, y0, x1, y1, w, v=1.0, soft=2.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((w - seg_dist(self.x, self.y, x0, y0, x1, y1)) * soft + 0.5)))

    def rect(self, name, x0, y0, x1, y1, v=1.0, soft=3.0):
        a = getattr(self, name)
        inside = np.minimum(np.minimum(self.x - x0, x1 - self.x), np.minimum(self.y - y0, y1 - self.y))
        setattr(self, name, np.maximum(a, v * sat(inside * soft + 0.5)))

    def light(self, x, y, color=WARM, z=3.2, strength=WARM_S, rng=9.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    # ---- the rim: glass on the far side, walls at the sides, low partitions on the camera's side
    def ell(self, th, k=1.0):
        return k * self.rx * math.cos(th), k * self.ry * math.sin(th)

    DEEP, OVER = 14.0, 3.0    # a rim blocker reaches this far out into the dark and this far past each end: the outside is solid

    def chord(self, th0, th1):
        """The wall line (the ellipse at 1.07) from th0 to th1 as a straight run: its middle, length, heading, outward normal
        (the ellipse runs counter-clockwise) and its start."""
        a, b = self.ell(th0, 1.07), self.ell(th1, 1.07)
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.hypot(b[0] - a[0], b[1] - a[1]), yaw, math.sin(yaw), -math.cos(yaw), a

    def slab(self, mx, my, w, yaw, ox, oy, start, low=False):
        """A rim blocker from `start` m outside the wall line out into the dark, overlapping its neighbours: nothing gets out,
        and the outside leaves no pocket for the fill."""
        c = start + (self.DEEP - start) / 2
        self.box(mx + ox * c, my + oy * c, w + 2 * self.OVER, self.DEEP - start, yaw, **({'low': True} if low else {}))

    def doors(self):
        """Where security comes in from the rest of the tower: inside the walls, at the two ends and on the camera's side."""
        for th in (0.0, math.pi, 1.5 * math.pi + 0.6):
            x, y = self.ell(th, 0.9)
            self.spawn('edge', x, y, quadrant=False)

    def windows(self, th0, th1, n, health=60, stage=0, vent=8.0, pull=4.5, reach=12.0):
        """n panes of the tower's glass along the wall line from th0 to th1 (radians, the far side): each a thin blocker (what
        breaks) with the dark behind it (what does not), and a `breakable-wall` that vents through its hole for `vent` s,
        then seals."""
        for k in range(n):
            x, y, w, tang, ox, oy, a = self.chord(th0 + k * (th1 - th0) / n, th0 + (k + 1) * (th1 - th0) / n)
            self.box(x, y, w + 0.1, 0.5, tang)
            self.slab(x, y, w, tang, ox, oy, 0.25)
            s = w / 3.7                                    # one pane to the run (a broken one hides its prop), as tall as it is wide
            self.prop('w10_window', x, y, tang, s)
            self.prop('w10_mullion', a[0], a[1], tang, s)
            h = dict(kind='breakable-wall', x=round(x, 2), y=round(y, 2), radius=round(w / 2, 2), health=health, damage=12, lastsSeconds=vent, mesh='w10_window',
                     vents=dict(pull=pull, reach=reach),
                     note='the tower\'s glass: shot to nothing (or shot out by the Chairman\'s craft) it goes, and the room vents through the hole for '
                          '%.0f s: heroes within %.0f m are drawn to it (one at the hole holds the frame: 12, and is thrown back in), small security '
                          'are drawn out into the dark; then the emergency glazing seals it' % (vent, reach))
            if stage:
                h['stage'] = stage
            self.hazards.append(h)
        b = self.ell(th1, 1.07)
        self.prop('w10_mullion', b[0], b[1], tang, s)

    def walls(self, th0, th1, n, low=False):
        """n office walls (or, on the camera's side, low partitions: feet stop, shots fly over) along the wall line."""
        for k in range(n):
            x, y, w, yaw, ox, oy, a = self.chord(th0 + k * (th1 - th0) / n, th0 + (k + 1) * (th1 - th0) / n)
            self.slab(x, y, w, yaw, ox, oy, -0.25, low=low)
            m = max(1, int(math.ceil(w / 4.0)))            # 4 m panels end to end along the run, scaled to fill it
            for j in range(m):
                t = ((j + 0.5) / m - 0.5) * w
                self.prop('w10_wall_low' if low else 'w10_wall', x + math.cos(yaw) * t, y + math.sin(yaw) * t, yaw, w / (4.0 * m))

    def rim10(self, glass=(0.55, 2.59), panes=8, stage=0, health=60):
        """The usual floor, closed all round: the glass across the far side, office walls down the ends, the camera's side
        low; security comes in by the doors (doors())."""
        g0, g1 = glass
        self.windows(g0, g1, panes, health=health, stage=stage)
        self.walls(g1, math.pi + 0.35, 2)
        self.walls(math.pi + 0.35, 2 * math.pi - 0.35, 5, low=True)
        self.walls(-0.35, g0, 2)

    # ---- things
    def round_(self, mesh, x, y, r, s=1.0, yaw=0.0, **extra):
        self.prop(mesh, x, y, yaw, s)
        self.circle(x, y, r * s, **extra)

    def boxprop(self, mesh, x, y, w, d, yaw=0.0, s=1.0, low=False):
        self.prop(mesh, x, y, yaw, s)
        self.box(x, y, w, d, yaw, **({'low': True} if low else {}))

    def column(self, x, y):
        """A marble column: full height on the far side, a planted drum on the camera's side."""
        self.round_('w10_column' if y > 1.0 else 'w10_column_s', x, y, 0.65)

    def laser(self, x, y, w, d, every=6.0, on=3.0, phase=None, stage=0, posts=True):
        """A laser grid across a way (a box w by d), on `on` of every `every` s; several take turns; posts at its ends."""
        h = dict(kind='laser-grid', x=round(x, 2), y=round(y, 2), w=round(w, 2), d=round(d, 2), everySeconds=every, onSeconds=on, warnSeconds=0.6, damage=12,
                 heroesOnly=True, note='a laser grid: on %.0f s of every %.0f, a flicker 0.6 s before; a hero in it takes 12, and again each half second; '
                                       'a dash goes through. Security walks it' % (on, every))
        if phase is not None:
            h['phaseSeconds'] = round(phase % every, 2)
        if stage:
            h['stage'] = stage
        self.hazards.append(h)
        if posts:
            along = w > d
            L = max(w, d) / 2 + 0.25
            for sgn in (1, -1):
                px, py = (x + sgn * L, y) if along else (x, y + sgn * L)
                self.round_('w10_laser_post', px, py, 0.25)
        self.nlaser += 1

    def turret(self, x, y, reach=14.0, every=0.6, damage=5, health=40, turned=12.0, stage=0):
        """A floor turret on a post (r 0.55): it fires at the nearest hero in reach with a clear line; `health` of shots on its
        post turns it to the squad's side for `turned` s."""
        self.round_('w10_turret', x, y, 0.55)
        h = dict(kind='turret', x=round(x, 2), y=round(y, 2), radius=reach, d=0.55, everySeconds=every, damage=damage, health=health, lastsSeconds=turned,
                 note='a turret: %.0f a shot every %.2f s at the nearest hero within %.0f m it can see; %d of shots on its post (times the '
                      'contract\'s health) turns it to the squad for %.0f s: then it shoots security, as hard as security is tough' % (damage, every, reach, health, turned))
        if stage:
            h['stage'] = stage
        self.hazards.append(h)
        self.light(x, y, '#FF6A80', 1.6, 0.8, 4.0)

    def lowgrav(self, x, y, r, traction=0.3, stage=0):
        h = dict(kind='low-gravity', x=x, y=y, radius=r, traction=traction,
                 note='low gravity: a hero takes %.1f times as long to get going and to stop, and a dash goes half again as far; a shove carries '
                      'security a long way' % (1 / traction))
        if stage:
            h['stage'] = stage
        self.hazards.append(h)

    def lamp(self, x, y):
        """An emergency lamp on a post (BLACKOUT's lamps): warm white, 1.9 m."""
        self.prop('w10_lamp', x, y, 0.0, 1.0)
        self.circle(x, y, 0.3)
        self.light(x, y, LAMPL, 1.9, LAMP_S, 9.0)

    def earthlight(self, k=5):
        """Blue earthlight along the glass on the far side."""
        for j in range(k):
            th = 0.6 + (j + 0.5) * (math.pi - 1.2) / k
            x, y = self.ell(th, 0.9)
            self.light(x, y, EARTHL, 3.0, EARTH_S, 10.0)

    def finish(self, **kw):
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w10_duct', q['x'], q['y'], 0.0, 1.0)
        self.save(**kw)


def sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


def corners(A):
    return dict(hunt=[[-20, 7], [20, 7], [19, -8], [-19, -8]], podReturn=[[5, 3], [0, -9], [-14, 1]])


# ------------------------------------------------------------------ The Lobby: reception, gates, the client's sun on the floor
def lobby():
    A = Tower('w10_lobby', 'The Lobby', 64, 48, 25, 18, 2001)
    A.pod = dict(x=-3.0, y=-4.5, yaw=0.0)
    A.band('carpet', 0, -19, 0, 1.5, 1.8)                                                           # the runner from the doors to the desk
    A.disc('carpet', 0, 4.5, 4.4)
    A.splat10()
    A.round_('w10_reception', 0.0, 4.5, 2.5)
    A.prop('w10_logo', 0.0, -1.5, 0.0, 1.0)
    for x, y in ((-9, 7), (9, 7), (-18, 3), (18, 3), (-9, -7), (9, -7)):
        A.column(x, y)
    for sx in (1, -1):                                                                             # the security gates: posts, lasers between them
        for gy in (-6.5, -2.0, 2.5, 7.0):
            A.boxprop('w10_gate', sx * 14.0, gy, 0.4, 1.2, 0.0)
        for k, gy in enumerate((-4.25, 0.25, 4.75)):
            A.laser(sx * 14.0, gy, 0.3, 3.3, every=6.0, on=3.0, phase=(k + (sx > 0)) * 2.0, posts=False)
    for sx in (1, -1):
        A.turret(sx * 5.5, 9.5)
        A.boxprop('w10_sofa', sx * 6.0, -10.5, 2.2, 0.9, 0.0, low=True)
        A.round_('w10_plant', sx * 3.5, -11.0, 0.45)
        A.round_('w10_plant', sx * 11.5, -12.0, 0.45)
    A.rim10()
    for x, y in ((-6, 0), (6, 0), (0, 12), (-14, 10), (14, 10), (-12, -9), (12, -9), (0, -12)):
        A.light(x, y)
    A.earthlight(5)
    A.burrow_ring(12, 22.0, 15.4)
    A.doors()
    sites(A, [1.0, -1.5], nests=[[-15, 8], [15, 8], [16, -8], [-15, -8]], crates=[[-9, -1], [9, 1], [10, -10], [-10, 11]],
          haul=[[22, 0], [12, -2], [4, -4], [-4, -3]], **corners(A))
    A.finish(edge_r=1.8)


# ------------------------------------------------------------------ Open Plan: rows of desks, lasers across the aisles
def open_plan():
    A = Tower('w10_open_plan', 'Open Plan', 64, 48, 25, 18, 2011)
    A.pod = dict(x=-3.5, y=0.8, yaw=0.0)
    A.carpet = sat((1.05 - A.o) * 6)
    aisle = np.minimum(np.abs(A.x), np.abs(A.y * 1.2))
    A.carpet = A.carpet * sat((aisle - 1.6) * 3)                                                    # marble aisles in a cross
    A.splat10()
    for qx in (1, -1):
        for qy in (1, -1):
            for k in range(2):                                                                     # two rows of desks a quarter
                x, y = qx * (6.5 + 6.0 * k), qy * 7.0
                A.boxprop('w10_desk_row', x, y, 4.8, 1.8, 0.0, low=True)
    for x, y in ((0.0, 9.0), (-19.0, 3.0), (19.0, -3.0)):
        A.column(x, y)
    for k, (x, y, w, d) in enumerate(((7.5, 0.0, 0.3, 3.4), (-7.5, 0.0, 0.3, 3.4), (0.0, 4.2, 3.4, 0.3), (0.0, -4.2, 3.4, 0.3))):
        A.laser(x, y, w, d, every=8.0, on=2.5, phase=k * 2.0)                                       # four grids, each on in turn
    A.turret(-16.0, 9.0)
    A.turret(16.0, 9.0)
    A.round_('w10_cooler', -3.5, 11.0, 0.3)
    A.round_('w10_plant', 3.0, 11.5, 0.45)
    A.round_('w10_plant', -22.0, -2.0, 0.45)
    A.round_('w10_plant', 21.5, 2.5, 0.45)
    A.rim10()
    for x, y in ((-9.5, 7), (9.5, 7), (-9.5, -7), (9.5, -7), (0, 0), (-18, 0), (18, 0), (0, 12)):
        A.light(x, y)
    A.earthlight(5)
    A.burrow_ring(12, 22.0, 15.4)
    A.doors()
    sites(A, [1.0, 1.0], nests=[[-14, 1], [14, -1], [0, 13], [0, -12]], crates=[[-3, 6], [3, -6], [-18, -6], [18, 6]],
          haul=[[22, 0], [12, 0], [4, 1], [-3, -1]], **corners(A))
    A.finish(edge_r=1.8)


# ------------------------------------------------------------------ Server Floor: racks in rows, grille underfoot
def server_floor():
    A = Tower('w10_server_floor', 'Server Floor', 64, 48, 25, 18, 2021)
    A.pod = dict(x=-3.0, y=-1.0, yaw=0.0)
    A.grille = sat((0.92 - A.o) * 5)
    A.grille = A.grille * (1 - sat((2.4 - np.abs(A.y)) * 2))                                        # a marble walk across the middle
    A.splat10()
    rows = [(-14.0, 7.0), (-5.0, 7.0), (5.0, 7.0), (14.0, 7.0), (-14.0, -7.0), (-5.0, -7.0), (5.0, -7.0), (14.0, -7.0)]
    for x, y in rows:                                                                              # a row of four racks a block (a blocker 4.2 by 1.0)
        A.box(x, y, 4.2, 1.0, 0.0)
        for k in range(4):
            A.prop('w10_rack', x - 1.5 + k, y, 0.0, 1.0)
        A.light(x, y + (1.4 if y > 0 else -1.4), SRV, 1.2, SRV_S, 5.0)
    A.laser(-9.5, 7.0, 0.3, 3.0, every=6.0, on=3.0, phase=0.0)                                      # the cold aisles between racks
    A.laser(9.5, -7.0, 0.3, 3.0, every=6.0, on=3.0, phase=3.0)
    A.turret(0.0, 12.5)
    A.turret(-21.0, 0.0)
    A.turret(21.0, 0.0)
    lamps = [[-10.0, 2.0], [0.0, 4.0], [10.0, 2.0], [10.0, -3.5], [0.0, -4.5], [-10.0, -3.5]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    A.rim10(panes=7)
    for x, y in ((-18, 0), (18, 0), (0, 0)):
        A.light(x, y)
    A.earthlight(4)
    A.burrow_ring(12, 22.0, 15.4)
    A.doors()
    sites(A, [1.0, 1.5], nests=[[-18, 3], [18, -3], [0, 11], [0, -11]], crates=[[-9, 0], [9, 0], [0, 10], [0, -10]],
          haul=[[22, 0], [12, 0], [4, 0], [-3, 0]], lamps=lamps, rush=dict(start=[-20, 0], end=[20, 0], gates=[[-8, 0], [3, 0], [13, 0]]), **corners(A))
    A.finish(edge_r=1.8)


# ------------------------------------------------------------------ The Atrium: a glass floor over the drop, gravity gone thin
def atrium():
    A = Tower('w10_atrium', 'The Atrium', 64, 52, 25, 20, 2031)
    A.pod = dict(x=-3.0, y=-15.0, yaw=0.0)
    A.disc('glass', 0, 0, 9.0, soft=3.0)
    A.carpet = sat((np.hypot(A.x, A.y * 1.2) - 15.0) * 0.6) * sat((1.0 - A.o) * 6)                  # a carpet round the edges
    A.splat10()
    A.lowgrav(0.0, 0.0, 9.0)
    for k in range(8):                                                                             # the ring round the glass: trees on the far side, planters near
        th = (k + 0.5) * math.pi / 4
        x, y = 11.6 * math.cos(th), 11.6 * math.sin(th)
        if y > 1.0:
            A.round_('w10_tree', x, y, 0.9)
        else:
            A.boxprop('w10_planter', x, y, 3.0, 0.8, th + math.pi / 2, low=True)
    for sx in (1, -1):
        A.turret(sx * 17.0, -6.0)
        A.laser(sx * 19.5, -2.0, 0.3, 3.6, every=7.0, on=3.0, phase=(sx > 0) * 3.5)
        A.round_('w10_plant', sx * 17.5, 9.5, 0.45)
    A.rim10(glass=(0.4, 2.74), panes=10)
    for x, y in ((-12, 0), (12, 0), (0, 12), (0, -12), (-18, 9), (18, 9)):
        A.light(x, y)
    A.light(0, 0, EARTHL, 0.5, 2.6, 10.0)                                                           # the drop under the glass, lit by the earth
    A.earthlight(6)
    A.burrow_ring(12, 22.0, 17.0)
    A.doors()
    sites(A, [0.0, -9.0], nests=[[-15, 6], [15, 6], [15, -8], [-15, -8]], crates=[[-6, -11], [6, -11], [14, 4], [-14, 4]],
          haul=[[22, 0], [14, -8], [4, -12], [-3, -12]], hunt=[[-20, 8], [20, 8], [18, -10], [-18, -10]], podReturn=[[5, -12], [-14, -9], [14, -9]])
    A.finish(edge_r=1.8)


# ------------------------------------------------------------------ Executive Suite: the corner office, the bar, the vault
def executive_suite():
    A = Tower('w10_executive_suite', 'Executive Suite', 64, 48, 25, 18, 2041)
    A.pod = dict(x=-2.0, y=-4.0, yaw=0.0)
    A.carpet = sat((1.0 - A.o) * 6) * sat((np.abs(A.x) - 6.5) * 2)                                 # carpet in the offices left and right, marble in the hall
    A.splat10()
    A.boxprop('w10_desk', 0.0, 9.5, 2.6, 1.3, 0.0, s=1.6)                                           # the big desk, and its chair
    A.prop('w10_chair', 0.0, 11.3, math.pi, 1.3)
    A.prop('w10_logo', 0.0, 2.0, 0.0, 1.2)
    A.boxprop('w10_bar', -17.0, 6.0, 4.0, 0.8, 0.5, low=True)
    A.boxprop('w10_safe', 17.5, 6.0, 1.6, 1.0, -0.5)
    A.laser(15.0, 3.5, 3.4, 0.3, every=6.0, on=3.0)                                                 # the vault's grid
    for sx in (1, -1):
        A.boxprop('w10_sofa', sx * 9.0, -8.5, 2.2, 0.9, 0.0, low=True)
        A.round_('w10_plant', sx * 12.5, -10.5, 0.45)
        A.turret(sx * 8.5, 7.5)
        A.column(sx * 7.0, 13.0)
        A.column(sx * 7.0, -11.0)
        A.prop('w10_screen', sx * 4.5, 15.2, 0.0, 1.0)
    A.rim10()
    for x, y in ((-14, 0), (14, 0), (0, 4), (0, -8), (-6, 10), (6, 10), (-18, -6), (18, -6)):
        A.light(x, y)
    A.earthlight(5)
    A.burrow_ring(12, 22.0, 15.4)
    A.doors()
    sites(A, [1.0, -1.0], nests=[[-15, 8], [15, 8], [16, -8], [-15, -8]], crates=[[-12, 2], [12, -2], [0, 6], [-8, -6], [8, -6]],
          haul=[[22, 0], [12, -2], [4, -3], [-3, -2]], **corners(A))
    A.finish(edge_r=1.8)


# ------------------------------------------------------------------ The Boardroom: the table, four pods, glass all round (the Board's)
def boardroom():
    A = Tower('w10_boardroom', 'The Boardroom', 60, 52, 24, 21, 2051)
    A.pod = dict(x=-4.0, y=-7.5, yaw=0.0)
    A.disc('carpet', 0, 0, 1.0)
    A.carpet = np.maximum(A.carpet, sat((1.0 - np.hypot(A.x / 8.0, A.y / 5.2)) * 6))               # a carpet oval under the table
    A.splat10()
    A.boxprop('w10_table', 0.0, 0.0, 9.4, 3.6, 0.0, low=True)
    A.prop('w10_logo', 0.0, -6.5, 0.0, 0.8)
    pods = [[0.0, 17.0], [20.5, 0.0], [0.0, -17.0], [-20.5, 0.0]]
    for px, py in pods:                                                                            # the directors' alcoves behind their pods
        yaw = math.atan2(-py, -px) - math.pi / 2
        A.prop('w10_alcove', px, py, yaw + math.pi, 1.0)
    for sx in (1, -1):
        A.turret(sx * 11.5, 11.0, stage=2)
        for sy in (1, -1):
            A.column(sx * 11.0, sy * 6.5)
    A.laser(0.0, 9.0, 12.0, 0.3, every=6.0, on=3.0, phase=0.0, stage=1)                             # the craft's grids: across the room, in turn
    A.laser(0.0, -9.5, 12.0, 0.3, every=6.0, on=3.0, phase=3.0, stage=1)
    A.lowgrav(0.0, 0.0, 34.0, traction=0.35, stage=3)                                               # the tower's gravity, gone
    A.windows(0.45, 2.69, 10, stage=2)                                                               # glass all round the far side: the craft shoots it out
    A.walls(2.69, math.pi + 0.35, 2)
    A.walls(math.pi + 0.35, 2 * math.pi - 0.35, 5, low=True)
    A.walls(-0.35, 0.45, 2)
    for x, y in ((-7, 4), (7, 4), (-7, -4), (7, -4), (0, 13), (0, -13), (-16, 9), (16, 9), (-16, -9), (16, -9)):
        A.light(x, y)
    A.earthlight(6)
    ell = lambda th: 1.0 / math.sqrt((math.cos(th) / 24.0) ** 2 + (math.sin(th) / 21.0) ** 2)
    for k in range(12):                                                                            # the ducts, between the pods
        th = (k + 0.5) * math.pi / 6
        if min(abs(((th - a) + math.pi) % (2 * math.pi) - math.pi) for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi)) < 0.3:
            th += 0.3
        A.spawn('burrow', 0.82 * ell(th) * math.cos(th), 0.82 * ell(th) * math.sin(th))
    A.doors()
    sites(A, [1.0, -6.0], nests=[[c[0] * 0.7, c[1] * 0.7] for c in pods], crates=[[-6, -6], [6, -6], [12, 4], [-12, 4]],
          haul=[[18, 0], [10, -4], [3, -6], [-3, -6]], hunt=pods, podReturn=[[4, -6], [-6, -6], [6, 6]], boss=dict(at=[0.0, 0.0], nodes=pods))
    A.finish(edge_r=2.0)


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w10_lobby', lobby), ('w10_open_plan', open_plan), ('w10_server_floor', server_floor), ('w10_atrium', atrium),
                    ('w10_executive_suite', executive_suite), ('w10_boardroom', boardroom)):
        if ONLY is None or key in ONLY:
            fn()
