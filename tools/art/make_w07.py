"""Pack A10, world 7, Glasswind Canyon: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w07.py [--only w07_echo_bowl] [--no-ground]

Writes assets/tex/w07_albedo_0..3.png, w07_nrh_0..3.png (0 red sand, 1 glass sand, 2 crystal bed, 3 slate),
w07_gobo.png (crystal caustics: a net of bright lines, tiling over 24 m; one channel, so the colours ART_DIRECTION
asks for are not in it), assets/arena/w07_<name>.json + _splat.png, and captures/fable/a10_ground.png and
a10_arena_<name>.png. The splat's channels: red glass sand ("glass"), green crystal bed ("crystal"), blue slate
("slate"), what is left red sand; alpha (wetness) 0 but on the Glass Flats, where 0.5 makes the bed a mirror.

A canyon at sunset (look.json: a low red sun, 1.1, lilac ambient): the sun lights it; each standing crystal carries a
small cyan fixed light so the cover reads in a long shadow. The fauna are glass white and lilac with cyan lamps; the
canyon's own crystals are lilac and its sand red, so a Facet is the palest thing on the floor.
Nothing taller than about 3 m stands in or on the camera's side of the play area.
"""
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_arenas import CAP, S, TEX, Arena, fbm, sat, save_material, seg_dist  # noqa: E402

ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
N = 512
CYAN, LAMP = '#3AF0FF', '#FF9A4A'
CRYS_S, LAMP_S = 2.6, 5.5
CRYSTALS = ['w07_crystal_a', 'w07_crystal_b']
TINT = {'w07_crystal_a': ((184, 160, 255), 0.8), 'w07_crystal_b': ((184, 160, 255), 0.8), 'w07_crystal_small': ((200, 180, 255), 0.45), 'w07_crystal_big': ((160, 140, 240), 2.2),
        'w07_shard_cover': ((230, 236, 255), 1.0), 'w07_mirror': ((60, 240, 255), 1.0), 'w07_slate': ((80, 74, 90), 1.2), 'w07_mesa': ((120, 60, 50), 4.0),
        'w07_razor_grass': ((150, 230, 220), 2.0), 'w07_lamp': ((255, 154, 74), 0.5), 'w07_burrow': ((90, 40, 30), 0.6)}
for k_ in ('w07_slate_wall', 'w07_rubble', 'w07_fin'):
    TINT[k_] = ((0, 0, 0), 0)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def cells(n, count, seed):
    r = np.random.default_rng(seed)
    pts = r.uniform(0, n, (count, 2))
    tiled = np.concatenate([pts + (dx * n, dy * n) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:n, 0:n]
    d, idx = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return d[:, 0].reshape(n, n).astype(np.float32), (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32), (idx[:, 0] % count).reshape(n, n)


def ground():
    mats = []
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # 0 red sand: wind ripples across it
    big, mid = fbm(N, 1.9, 261, lo=2), fbm(N, 1.2, 262, lo=8)
    rip = np.sin((yy + 26 * big + 0.15 * xx) * (2 * math.pi / 32.0)) * 0.5 + 0.5
    alb = lerp3(hexc('#644438'), hexc('#8E6450'), sat(0.2 + 0.4 * big + 0.3 * rip + 0.15 * mid))     # browner and darker than a red sand is: under the red sun #8E3C28 came out pure red
    mats.append(alb)
    save_material(7, 0, alb, sat(0.3 + 0.4 * rip + 0.2 * big), sat(0.85 - 0.1 * rip), 0.05)
    # 1 glass sand: pale, coarse, a glint in every handful
    big, fine = fbm(N, 1.6, 271, lo=3), fbm(N, 0.6, 272, lo=30)
    glint = sat((fine - 0.72) * 9)
    alb = lerp3(hexc('#C8A8A4'), hexc('#EAD8D6'), sat(0.25 + 0.6 * big))
    alb = alb * (1 - glint[..., None] * 0.5) + hexc('#FFFFFF')[None, None, :] * glint[..., None] * 0.5
    mats.append(alb)
    save_material(7, 1, alb, sat(0.4 + 0.3 * big + 0.3 * glint), sat(0.6 - 0.45 * glint), 0.03)
    # 2 crystal bed: flat facets, each its own lilac, smooth as a mirror
    d1, gap, idx = cells(N, 46, 281)
    shade = ((idx * 37) % 23) / 23.0
    edge = sat(1.0 - gap / 2.5)
    alb = lerp3(hexc('#A890E8'), hexc('#E6E8FF'), sat(0.15 + 0.8 * shade))
    alb = alb * (1 - 0.35 * edge[..., None])
    mats.append(alb)
    save_material(7, 2, alb, sat(0.35 + 0.4 * shade - 0.3 * edge), sat(0.1 + 0.3 * edge), 0.04)
    # 3 slate: dark, in leaves, split along its bedding
    big, mid = fbm(N, 1.8, 291, lo=2), fbm(N, 1.2, 292, lo=6)
    leaf = np.floor((yy + 40 * big + 0.3 * xx) / 22.0)
    lv = ((leaf * 13) % 7) / 7.0
    lip = sat(1.0 - np.abs(((yy + 40 * big + 0.3 * xx) % 22.0) - 1.0) / 1.6)
    alb = lerp3(hexc('#3A3440'), hexc('#625A6A'), sat(0.2 + 0.5 * lv + 0.3 * mid))
    alb = alb * (1 - 0.5 * lip[..., None])
    mats.append(alb)
    save_material(7, 3, alb, sat(0.3 + 0.5 * lv - 0.3 * lip), sat(0.55 - 0.2 * lv), 0.06)
    # gobo: caustics off the canyon's crystal, a net of bright lines over half shade, tiling over 24 m. White is sun.
    d1, gap, idx = cells(N, 60, 301)
    warp = fbm(N, 1.6, 302, lo=3)
    net = sat(1.0 - gap / (3.0 + 5.0 * warp))
    gobo = sat(0.5 + 0.2 * warp + 0.5 * net ** 2)
    print('W07 gobo mean (the sun let through) %.2f' % float(gobo.mean()))
    Image.fromarray((gobo * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w07_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 5, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w07_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    sheet.paste(Image.open(os.path.join(TEX, 'w07_gobo.png')).convert('RGB'), (4 * N, 0))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a10_ground.png'))
    print('W07 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w07_')) // 1024))


class Canyon(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, gust=20.0):
        super().__init__(key, name, W, H, rx, ry, seed, world=7)
        self.tint = TINT
        self.weather = dict(kind='glitter', density=1.0, color='#E8F0FF')
        self.base_hazards = [dict(kind='gust', everySeconds=gust, warnSeconds=1.5, lastsSeconds=3.0, direction=[1, 0], bendsBullets=True, bendDegrees=12, pushLight=4.0,
                                  note='a gust down the canyon (CONTENT 1): for 3 s shots bend 12 degrees downwind and the light things (small enemies, pickups, scrap) slide 4 m/s')]
        self.glass = np.zeros((S, S), np.float32)
        self.bed = np.zeros((S, S), np.float32)
        self.slate = np.zeros((S, S), np.float32)
        self.mirror = 0.0
        self.crystals, self.razors, self.covers = [], [], []

    # ---- ground
    def splat7(self):
        """Channels: red glass sand, green crystal bed, blue slate; what is left is red sand; alpha the bed's shine."""
        bed = sat(self.bed)
        slate = sat(self.slate) * (1 - bed)
        glass = sat(self.glass) * (1 - bed) * (1 - slate)
        self.sp = sat(np.stack([glass, bed, slate, bed * self.mirror], -1))
        print('%s splat: glass sand %.2f, crystal bed %.2f, slate %.2f' % (self.key, float(glass.mean()), float(bed.mean()), float(slate.mean())))

    def disc(self, name, x, y, r, soft=2.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, sat((r - np.hypot(self.x - x, self.y - y)) * soft + 0.5)))

    def glow(self, x, y, color=CYAN, z=1.4, strength=CRYS_S, rng=6.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    # ---- things
    def crystal(self, x, y, s=1.0, lit=True):
        """A standing crystal, 2.6 m: cover that sends beams and bullets back off its faces."""
        self.prop(CRYSTALS[len(self.crystals) % 2], x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, 0.8 * s)
        self.disc('bed', x, y, 2.2 * s)
        if lit:
            self.glow(x, y)
        self.hazards.append(dict(kind='reflector', x=round(x, 2), y=round(y, 2), radius=round(0.8 * s, 2), reflects=['bullet', 'slug', 'pellet', 'nail', 'beam', 'rail'], keepsDamageShare=0.8,
                                 note='a bullet or beam that meets it leaves at the mirror angle with 0.8 of its damage, and can hit anyone'))
        self.crystals.append([round(x, 1), round(y, 1)])

    def cover(self, x, y, s=1.0):
        """Shard cover: it stops shots until it has taken 120, then it is gone (and its blocker with it)."""
        self.prop('w07_shard_cover', x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, 1.0 * s, breaks=True)
        self.disc('glass', x, y, 2.4 * s)
        self.hazards.append(dict(kind='breakable-wall', x=round(x, 2), y=round(y, 2), radius=round(1.0 * s, 2), health=120, mesh='w07_shard_cover',
                                 shatter=dict(radius=2.0, damage=10), note='cover that breaks: at no health the prop and its blocker go, and it shatters for 10 within 2 m'))
        self.covers.append([round(x, 1), round(y, 1)])

    def razor(self, x, y, r=2.0):
        self.prop('w07_razor_grass', x, y, self.r.uniform(0, 6.28), r / 2.0)
        self.disc('glass', x, y, r + 0.6)
        self.hazards.append(dict(kind='slow-ground', x=round(x, 2), y=round(y, 2), radius=r, speed=0.8, damage=8, damagePerSecond=8, heroesOnly=False,
                                 note='razor grass (CONTENT 1): 8 a second to whatever walks in it, at 0.8 of its speed'))
        self.razors.append([round(x, 1), round(y, 1)])

    def round_(self, mesh, x, y, r, s=1.0):
        self.prop(mesh, x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, r * s)

    def boxprop(self, mesh, x, y, w, d, yaw=0.0):
        self.prop(mesh, x, y, yaw, 1.0)
        self.box(x, y, w, d, yaw)

    def lamp(self, x, y):
        self.prop('w07_lamp', x, y, 0.0, 1.0)
        self.circle(x, y, 0.4)
        self.glow(x, y, LAMP, 2.2, LAMP_S, 8.0)

    def rim7(self, mesas=4, bigs=5, slate=10, smalls=16, ok=None):
        """The canyon round the floor: mesas and tall crystal on the far side only; slate and small crystal all round."""
        far = lambda x, y: y > 6.0 and (ok is None or ok(x, y))
        self.scatter('w07_mesa', mesas, 1.7, 2.6, 0.8, 1.2, block=4.0, ok=far, pad=1.0)
        n0 = len(self.props)
        self.scatter('w07_crystal_big', bigs, 1.35, 2.3, 0.8, 1.3, block=1.6, ok=far)
        for p in self.props[n0:]:
            self.glow(p['x'], p['y'] - 1.5, CYAN, 3.0, CRYS_S, 9.0)
        self.scatter('w07_slate', slate, 1.05, 2.2, 0.8, 1.6, block=1.2, ok=ok)
        self.scatter('w07_crystal_small', smalls, 1.0, 2.4, 0.7, 1.4, ok=ok)
        self.scatter('w07_crystal_small', 6, 0.3, 0.95, 0.6, 0.9, ok=ok)

    def finish(self, **kw):
        self.sites['crystals'], self.sites['razorGrass'], self.sites['shardCover'] = self.crystals, self.razors, self.covers
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w07_burrow', q['x'], q['y'], self.r.uniform(0, 6.28), 1.0)
        self.save(**kw)


def common_sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ Prism Field: standing crystals everywhere
def prism_field():
    A = Canyon('w07_prism_field', 'Prism Field', 64, 48, 25, 18, 801)
    A.pod = dict(x=-4.0, y=0.5, yaw=0.2)
    for k, (cx, cy, s) in enumerate(((-17, 8.5, 1.1), (-9, 11.5, 0.9), (2, 9.5, 1.0), (11, 11.5, 1.1), (18.5, 6.5, 0.9), (-19.5, -2, 1.0), (-11, 4, 0.9), (9, 2.5, 1.0),
                                     (19, -4, 1.1), (-13, -9, 1.0), (-3, -8.5, 0.9), (6, -11.5, 1.1), (13.5, -9, 0.9), (4, -3, 0.8))):
        A.crystal(cx, cy, s, lit=k % 2 == 0)
    A.razor(-6, -13)
    A.razor(15, 2, 1.8)
    A.glass = np.maximum(A.glass, sat((A.n[0] - 0.5) * 4) * 0.9)
    A.slate = sat((A.o - 1.15) * 3) * sat(0.4 + A.n[2])
    A.splat7()
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim7()
    common_sites(A, [0.0, 2.5], nests=[[-16, 2], [16, -1], [6, 12.5], [-8, -12.5]], crates=[[-8, 7.5], [7, 6.5], [10, -6], [-8, -5]],
                 haul=[[22, 0], [13, 0], [5, 0.5], [-2, 1]], hunt=[[-21, 7], [21, 9], [19, -10], [-19, -10]], podReturn=[[4, 3], [0, -6], [-14, 0]])
    A.finish()


# ------------------------------------------------------------------ The Slot: a narrow canyon
def the_slot():
    A = Canyon('w07_the_slot', 'The Slot', 84, 32, 39, 12.5, 811)
    A.pod = dict(x=-31.0, y=0.0, yaw=0.0)
    for k in range(11):                                                                          # the far wall (3 m of slate) and the near one (rubble a hero sees over): both outside the bounds
        cx = -40 + k * 8
        A.prop('w07_slate_wall', cx, 14.8 + 0.6 * math.sin(k * 1.7), 0.06 * math.sin(k * 2.3), 1.0)
        A.prop('w07_rubble', cx, -14.6 + 0.5 * math.sin(k * 1.3), 0.06 * math.sin(k * 1.9), 1.0)
    for k, (cx, cy, s) in enumerate(((-22, 5.5, 1.0), (-14, -5.5, 1.0), (-4, 6, 1.1), (6, -6, 1.0), (15, 5.5, 1.0), (24, -5, 1.1), (0, -0.5, 0.8), (-27, -6.5, 0.9), (29, 5.5, 0.9))):
        A.crystal(cx, cy, s, lit=k % 2 == 0)
    for sx, sy, s in ((-10, 1.5, 1.0), (10.5, 0.5, 1.1), (20, 0.5, 0.9), (-19, -1, 0.9)):
        A.round_('w07_slate', sx, sy, 1.2, s)
    A.razor(-7, -8, 1.8)
    A.razor(18, -8, 1.8)
    A.slate = sat((np.abs(A.y) - 9.5) / 3.0) * 0.9
    A.glass = sat(1.2 - np.abs(A.y - 2.0 * np.sin(A.x / 9.0)) / 2.6) * 0.9                       # a dry stream of glass sand down the middle
    A.splat7()
    for bx in (-33, -25, -15, -5, 5, 15, 25, 33):
        yl = 12.5 * math.sqrt(max(0.0, 1 - (bx / 39.0) ** 2)) - 2.2
        A.spawn('burrow', bx, yl)
        A.spawn('burrow', bx, -yl)
    A.spawn('burrow', -36.0, 2.0)
    A.spawn('burrow', 36.0, -2.0)
    A.spawn('edge', -40.0, 0.0, quadrant=False)
    A.spawn('edge', 40.0, 0.0, quadrant=False)
    A.scatter('w07_crystal_small', 14, 0.3, 2.0, 0.6, 1.2, ok=lambda x, y: abs(y) < 13.5)
    for bx in (-30, -10, 12, 32):
        A.prop('w07_crystal_big', bx, 17.0, 0.0, 1.1)
        A.glow(bx, 13.0, CYAN, 3.0, CRYS_S, 9.0)
    common_sites(A, [-21.0, -2.0], nests=[[-30, -5], [-6, 2], [8, 3], [30, 0]], crates=[[-24, 0], [-5, -4], [6, 4], [25, 2]],
                 haul=[[34, 0], [20, 3.5], [10, -3], [0, 3], [-10, -2.5], [-20, 1.5], [-30, 0]], hunt=[[-35, 3], [35, -3], [0, 9], [0, -9]],
                 podReturn=[[-5, -3], [22, 3.5], [34, 0]], rush=dict(start=[-31, 0], end=[33, 0], gates=[[-15, 0], [2.5, 2.5], [17.5, -2]]))
    A.finish()


# ------------------------------------------------------------------ Glass Flats: a mirror floor
def glass_flats():
    A = Canyon('w07_glass_flats', 'Glass Flats', 68, 48, 28, 19, 821)
    A.pod = dict(x=-7.0, y=-2.0, yaw=0.3)
    A.mirror = 0.5
    A.bed = sat((1.08 - A.o) * 6) * sat(0.75 + 0.5 * A.n[1])                                     # the whole floor is crystal bed, ragged at its edge
    A.slate = sat((A.o - 1.1) * 3)
    lamps = [[-18.0, 5.0], [-7.0, 13.0], [9.0, 13.0], [19.0, 4.0], [9.0, -12.5], [-9.0, -12.5]]
    for lx, ly in lamps:                                                                         # six survey lamps: BLACKOUT's, and at dusk the only warm light on the flats
        A.lamp(lx, ly)
    for k, (cx, cy, s) in enumerate(((-21, -5, 1.1), (21.5, -6, 1.1), (0, 8, 1.0), (4, -6.5, 0.9), (-13, 9.5, 0.9), (14, 9, 0.9))):
        A.crystal(cx, cy, s, lit=k < 4)
    for sx, sy, s in ((-12, -1.5, 1.0), (12.5, 0.5, 1.1), (-2, -13, 0.9), (1, 14.5, 0.9)):
        A.round_('w07_slate', sx, sy, 1.2, s)
    A.splat7()
    A.burrow_ring(12, 25.3, 16.2)
    A.edges()
    A.rim7(smalls=10)
    common_sites(A, [-3.0, 1.0], nests=[[-21, 3], [21, 3], [5, 13], [-5, -13.5]], crates=[[-9, 7], [9, 7], [10, -7], [-12, -7]],
                 haul=[[24, 0], [12, -3], [3, -2], [-4, 0]], hunt=[[-23, 8], [23, 8], [22, -11], [-22, -11]], podReturn=[[5, 0], [0, -9], [-16, 2]],
                 lamps=lamps)
    A.finish(edge_r=2.6)                                                                         # The Gem, Giant


# ------------------------------------------------------------------ Wind Gap: the gusts are stronger and regular
def wind_gap():
    A = Canyon('w07_wind_gap', 'Wind Gap', 64, 48, 25, 18, 831, gust=10.0)
    A.base_hazards[0].update(lastsSeconds=4.0, bendDegrees=20, pushLight=6.0, pushHeroes=2.0,
                             note='the gap funnels it: every 10 s for 4 s, shots bend 20 degrees, light things slide 6 m/s and heroes 2 m/s, downwind (+x); the lee of a fin is still')
    A.pod = dict(x=-6.0, y=1.0, yaw=0.1)
    fins = ((-13, 6.5), (0, 11), (12.5, 6.5), (-13, -6), (2, -10.5), (12.5, -6), (8, 1), (-11, -0.5))
    for fx, fy in fins:                                                                          # slate fins the wind has cut, 6 m long, across it: 3 m of lee behind each
        A.boxprop('w07_fin', fx, fy, 1.3, 6.0, 0.0)
        A.slate = np.maximum(A.slate, sat((1.6 - np.abs(A.x - fx - 1.5) / 2.5)) * sat((3.6 - np.abs(A.y - fy)) * 1.5) * 0.9)
    for k, (cx, cy, s) in enumerate(((-21, 2, 0.9), (21, 1, 0.9), (-6, 7, 0.9), (7, -5.5, 0.9), (-5, -8, 0.8), (6, 7.5, 0.8))):
        A.crystal(cx, cy, s, lit=k % 2 == 0)
    A.razor(19, -12, 1.8)
    A.razor(-20, 11.5, 1.8)
    A.glass = np.maximum(A.glass, sat(np.sin((A.y + 6 * A.n[1]) * 0.9) * 2.5 - 1.2) * 0.9)       # the sand lies in streaks down the wind
    A.splat7()
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim7(bigs=3)
    common_sites(A, [-2.0, 3.0], nests=[[-18, 3], [18, 3.5], [7, 12.5], [-6, -13]], crates=[[-9, 5], [4, 5], [11, -5], [-8, -5]],
                 haul=[[22, -2], [13, -2], [4, -2], [-4, 0]], hunt=[[-21, 7], [21, 7], [19, -10], [-19, -10]], podReturn=[[3, 1], [-2, -6], [-14, 3]],
                 fins=[list(f) for f in fins])
    A.finish()


# ------------------------------------------------------------------ Shard Garden: crystal cover that breaks
def shard_garden():
    A = Canyon('w07_shard_garden', 'Shard Garden', 64, 48, 25, 18, 841)
    A.pod = dict(x=0.5, y=-2.0, yaw=0.3)
    for cx, cy, s in ((-14, 7.5, 1.0), (-8, 12, 0.9), (3, 10.5, 1.1), (13, 9.5, 1.0), (19.5, 3, 0.9), (-20, 1, 1.0), (-10, 4.5, 0.9), (9, 3.5, 1.0),
                      (-14, -8, 1.1), (-5, -9.5, 0.9), (7, -9, 1.0), (15, -8.5, 1.1), (-7, -2, 0.8), (7, -3.5, 0.8), (0, 5, 0.8), (18.5, -3, 0.9)):
        A.cover(cx, cy, s)
    for k, (cx, cy, s) in enumerate(((-13, -1.5, 1.0), (13.5, -2, 1.0), (-2, 13.5, 0.9), (1, -13.5, 0.9))):
        A.crystal(cx, cy, s)
    A.razor(-19, -11, 1.8)
    A.razor(21, 9.5, 1.6)
    A.razor(2, -7, 1.5)
    A.slate = sat((A.o - 1.12) * 3) * sat(0.4 + A.n[2])
    A.splat7()
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim7()
    common_sites(A, [3.5, 1.5], nests=[[-17, 4.5], [17, -1], [8, 12.5], [-9, -13]], crates=[[-11, 8], [8, 7], [11, -5.5], [-10, -5]],
                 haul=[[22, 0], [14, 0.5], [5, 0.5], [-3, 1]], hunt=[[-21, 7], [21, 7], [19, -10], [-19, -10]], podReturn=[[4, -3], [-4, 2], [-14, 1]])
    A.finish()


# ------------------------------------------------------------------ Echo Bowl: an amphitheatre that returns beams
def echo_bowl():
    A = Canyon('w07_echo_bowl', 'Echo Bowl', 60, 48, 22, 19, 851)
    A.pod = dict(x=-10.0, y=-5.0, yaw=0.3)
    ro = np.sqrt(A.o)
    A.slate = sat((0.05 - np.abs(ro - 0.86)) * 40 + 0.5) + sat((0.04 - np.abs(ro - 0.62)) * 40 + 0.5) + sat((ro - 1.06) * 6)      # two steps of slate round the bowl, slate beyond it
    A.bed = sat((0.34 - ro) * 10)                                                                # the floor of the bowl: crystal bed, where Facet stands
    A.glass = sat((0.6 - ro) * 6) * 0.8
    facet = [0.0, 1.0]
    mirrors = [[round(13.5 * math.cos(a), 1), round(11.5 * math.sin(a), 1)] for a in (0.35, 1.25, 1.9, 2.8, 3.75, 4.71, 5.67)]      # seven mirror pillars round it; each turns 45 degrees when it is shot
    for k, (cx, cy, s) in enumerate(((-17, 8, 1.0), (17, 8, 1.0), (17, -8.5, 1.0), (-17.5, -9, 1.0), (6.5, 4, 0.8), (-6.5, -3, 0.8))):
        A.crystal(cx, cy, s)
    for sx, sy, s in ((6, -7.5, 1.0), (-6.5, 7, 1.0)):
        A.round_('w07_slate', sx, sy, 1.2, s)
    for mx, my in mirrors:
        A.glow(mx, my, CYAN, 0.5, CRYS_S * 0.7, 4.0)
    nests = [[-13.0, 9.5], [12.0, 10.5], [13.5, -9.5], [-11.5, -11.0]]
    A.splat7()
    A.burrow_ring(12, 19.6, 16.4)
    for nx, ny in nests:
        A.spawn('nest', nx, ny)
    A.edges()
    A.rim7(mesas=5, bigs=6, slate=8)
    common_sites(A, [-6.0, -1.5], nests=nests, crates=[[-9, 5], [9, 6], [10, -6], [-4, -9]],
                 haul=[[18, 2], [10, 1], [3, -3], [-6, -3]], hunt=[[-17, 5], [17, 5], [12, -12], [-12, -12]], podReturn=[[3, -5], [-3, 6], [11, 2]],
                 boss=dict(at=facet, mirrors=mirrors))
    A.finish(edge_r=2.4)


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w07_prism_field', prism_field), ('w07_the_slot', the_slot), ('w07_glass_flats', glass_flats), ('w07_wind_gap', wind_gap),
                    ('w07_shard_garden', shard_garden), ('w07_echo_bowl', echo_bowl)):
        if ONLY is None or key in ONLY:
            fn()
