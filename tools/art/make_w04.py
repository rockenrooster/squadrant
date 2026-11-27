"""Pack A7, world 4, The Underglow: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w04.py [--only w04_mirror_pool] [--no-ground]

Writes assets/tex/w04_albedo_0..3.png, w04_nrh_0..3.png (0 wet rock, 1 mycelium mat, 2 glow moss, 3 black water),
w04_gobo.png (plain white: no sun, no gobo), assets/arena/w04_<name>.json + _splat.png, and captures/fable/a7_ground.png
and a7_arena_<name>.png. The splat's channels: red mycelium mat, green glow moss, blue black water, what is left wet
rock; alpha is wetness (at most 0.8).

There is no sun down here (look.json: sun 0, ambient #101820): an arena is what its fixed lights show, 24 at most.
Green is the fungus, cyan the moss pools, the company's few survey lamps are orange; the fauna's violet is theirs alone.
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
GREEN, CYAN, LAMP = '#6CFF7A', '#4AF0E0', '#FF9A4A'
GLOW_S, LAMP_S = 3.2, 5.5                             # fixed-light strengths: a lamp's pool needs about 5 to show (world 3); at 5 the fungus burnt its moss to flat green
SHROOMS, STALAGS = ['w04_shroom_a', 'w04_shroom_b'], ['w04_stalag_a', 'w04_stalag_b']
TINT = {'w04_shroom_a': ((110, 255, 120), 0.5), 'w04_shroom_b': ((110, 255, 120), 0.5), 'w04_shroom_big': ((110, 255, 120), 1.2), 'w04_puffcap': ((230, 190, 150), 0.7),
        'w04_stalag_a': ((120, 124, 134), 0.8), 'w04_stalag_b': ((120, 124, 134), 0.8), 'w04_rock': ((90, 94, 104), 0.9), 'w04_moss': ((74, 240, 224), 0.8),
        'w04_lamp': ((255, 154, 74), 0.5), 'w04_pillar': ((150, 154, 164), 1.6), 'w04_column': ((150, 154, 164), 2.0), 'w04_shroom_tree': ((110, 255, 120), 2.0)}
for k in ('w04_wall', 'w04_rubble', 'w04_root'):
    TINT[k] = ((0, 0, 0), 0)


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
    d, _ = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return d[:, 0].reshape(n, n).astype(np.float32), (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32)


def ground():
    mats = []
    # 0 wet rock: dark slate, water-smoothed, glossy in its hollows
    big, mid = fbm(N, 2.0, 141), fbm(N, 1.4, 142, lo=5)
    d1, gap = cells(N, 40, 143)
    seam = sat(1.0 - gap / 3.0)
    alb = lerp3(hexc('#2C3038'), hexc('#4A4E58'), sat(0.2 + 0.6 * big + 0.2 * mid))
    alb = alb * (1 - 0.45 * seam[..., None])
    h = sat(0.5 * big + 0.3 * mid + 0.2 * sat(d1 / 40.0) - 0.3 * seam)
    mats.append(alb)
    save_material(4, 0, alb, h, sat(0.5 - 0.3 * (1 - h)), 0.09)
    # 1 mycelium mat: a pale felt of threads over the rock, veins running through it
    d1, gap = cells(N, 22, 151)
    vein = sat(1.0 - gap / 4.0)
    d2, gap2 = cells(N, 120, 152)
    thread = sat(1.0 - gap2 / 1.6) * 0.6
    big = fbm(N, 1.8, 153, lo=2)
    alb = lerp3(hexc('#4E4A52'), hexc('#7C7684'), sat(0.3 + 0.5 * big + 0.3 * thread))
    alb = alb * (1 - vein[..., None] * 0.6) + hexc('#B8B0C0')[None, None, :] * vein[..., None] * 0.6
    h = sat(0.4 + 0.2 * big + 0.35 * vein + 0.15 * thread)
    mats.append(alb)
    save_material(4, 1, alb, h, sat(0.85 - 0.15 * vein), 0.05)
    # 2 glow moss: cushions of green; it cannot emit, so it is bright and the lights by it are what glow
    d1, gap = cells(N, 70, 161)
    cush = sat(d1 / 14.0)
    big = fbm(N, 1.6, 162, lo=3)
    alb = lerp3(hexc('#2A6A44'), hexc('#58B878'), sat(0.15 + 0.6 * (1 - cush) + 0.3 * (big - 0.5)))
    alb = alb * (1 - 0.5 * sat(1.0 - gap / 2.5)[..., None])
    h = sat(0.3 + 0.6 * (1 - cush))
    mats.append(alb)
    save_material(4, 2, alb, h, sat(0.9 - 0.2 * cush), 0.08)
    # 3 black water: still, a skin of spores on it
    big, mid = fbm(N, 2.4, 171), fbm(N, 1.2, 172, lo=8)
    scum = sat((mid - 0.66) * 6)
    alb = lerp3(hexc('#06080C'), hexc('#10161E'), big)
    alb = alb * (1 - scum[..., None] * 0.5) + hexc('#3A4A44')[None, None, :] * scum[..., None] * 0.5
    h = sat(0.2 + 0.05 * big + 0.1 * scum)
    mats.append(alb)
    save_material(4, 3, alb, h, sat(0.04 + 0.4 * scum), 0.01)
    Image.new('L', (N, N), 255).save(os.path.join(TEX, 'w04_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 4, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w04_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a7_ground.png'))
    print('W04 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w04_')) // 1024))


class Cave(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=4)
        self.tint = TINT
        self.weather = dict(kind='spores', density=1.4, color='#B8FFC8')
        self.base_hazards = [dict(kind='dark', name='the dark', viewMetres=0, note='no sky: heroes carry a cone of light, guns light the room (CONTENT 1)')]
        self.puffs, self.pools = [], []

    def splat4(self, mat, moss, water, wet=None):
        """Channels: red mycelium mat, green glow moss, blue black water; what is left is wet rock; alpha wetness."""
        mat, moss, water = sat(mat), sat(moss), sat(water)
        self.wet = np.zeros_like(mat)
        sp = np.stack([mat * (1 - moss) * (1 - water), moss * (1 - water), water, sat(water * 0.8 if wet is None else wet)], -1)
        tot = sp[..., :3].sum(-1)
        sp[..., :3] /= np.maximum(tot, 1.0)[..., None]
        self.sp = sat(sp)
        print('%s splat: mat %.2f, moss %.2f, water %.2f, rock %.2f' % (self.key, float(sp[..., 0].mean()), float(sp[..., 1].mean()), float(sp[..., 2].mean()),
                                                                        float(1 - sp[..., :3].sum(-1).mean())))

    def glow(self, x, y, color=GREEN, z=1.6, strength=GLOW_S, rng=8.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    def island(self, x, y, big=True, moss=None):
        """A fungus island: a big cap or a ring of small ones, its green light, the moss it stands in (returned as a field)."""
        if big:
            self.prop('w04_shroom_big', x, y, self.r.uniform(0, 6.28), self.r.uniform(0.9, 1.15))
            self.circle(x, y, 0.8)
        for k in range(4 if big else 6):
            a = k * (1.57 if big else 1.05) + self.r.uniform(0, 0.6)
            d = self.r.uniform(1.6, 2.8) if big else self.r.uniform(0.6, 1.8)
            self.prop(SHROOMS[k % 2], x + d * math.cos(a), y + d * math.sin(a), a, self.r.uniform(0.8, 1.3))
        self.glow(x, y)
        return sat(1.25 - np.hypot(self.x - x, self.y - y) / (4.2 if big else 3.0))

    def lamp(self, x, y):
        self.prop('w04_lamp', x, y, 0.0, 1.0)
        self.circle(x, y, 0.4)
        self.glow(x, y, LAMP, 2.2, LAMP_S, 8.0)

    def puff(self, x, y):
        self.prop('w04_puffcap', x, y, self.r.uniform(0, 6.28), self.r.uniform(0.9, 1.2))
        self.circle(x, y, 0.6)
        self.puffs.append([round(x, 1), round(y, 1)])

    def pool(self, x, y, r=2.6):
        self.prop('w04_moss', x, y, self.r.uniform(0, 6.28), r / 2.6)
        self.glow(x, y, CYAN, 0.6, GLOW_S * 0.8, 6.0)
        self.pools.append([round(x, 1), round(y, 1)])
        return sat(1.3 - np.hypot(self.x - x, self.y - y) / r)

    def rim4(self, rocks=14, stalags=12, shrooms=20, columns=3, trees=2, ok=None):
        """The cave's edge: boulders and dripstone all round; columns and the tall fungus on the far side only."""
        far = lambda x, y: y > 6.0 and (ok is None or ok(x, y))
        self.scatter('w04_column', columns, 1.4, 2.4, 0.9, 1.2, block=2.0, ok=far)
        n0 = len(self.props)
        self.scatter('w04_shroom_tree', trees, 1.3, 2.2, 0.9, 1.1, block=1.0, ok=far)
        for p in self.props[n0:]:
            self.glow(p['x'], p['y'] - 2.0, GREEN, 3.5, GLOW_S, 11.0)
        self.scatter('w04_rock', rocks, 1.05, 2.2, 1.0, 2.2, block=0.9, ok=ok)
        self.scatter(STALAGS, stalags, 1.0, 2.2, 0.8, 1.4, block=0.7, ok=ok)
        self.scatter(SHROOMS, shrooms, 0.95, 2.4, 0.7, 1.3, ok=ok)

    def finish(self, **kw):
        for px, py in self.puffs:
            self.hazards.append(dict(kind='chain-explosive', x=px, y=py, radius=3.0, damage=40, litBy='burn', chainMetres=5.0))
        for px, py in self.pools:
            self.hazards.append(dict(kind='heal-pool', x=px, y=py, radius=2.6, healPerSecond=20, heals='enemies'))
        self.sites['puffCaps'], self.sites['glowPools'] = self.puffs, self.pools
        self.save(**kw)


def common_sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ Glow Garden: bright fungus islands in the dark
def glow_garden():
    A = Cave('w04_glow_garden', 'Glow Garden', 64, 48, 25, 18, 501)
    A.pod = dict(x=-6.0, y=1.0, yaw=0.2)
    n = A.n
    moss = np.zeros((S, S), np.float32)
    for k, (ix, iy) in enumerate(((-16, 8), (0, 11), (16, 8), (-17, -7), (0, -11), (17, -7), (8, 0), (-10, -1.5))):
        moss = np.maximum(moss, A.island(ix, iy, big=k < 6))
    for px, py in ((-8, 9), (9, -8), (20, 1)):
        A.puff(px, py)
    for lx, ly in ((-22, 1), (22, 12), (0, 0)):
        A.lamp(lx, ly)
    A.splat4(sat((n[0] - 0.5) * 4) * 0.8, moss * sat(0.5 + n[3]), sat((0.3 - n[2]) * 10) * (1 - moss))
    A.burrow_ring(12, 22.5, 15.8)
    A.edges()
    A.rim4()
    common_sites(A, [-2.0, 2.3], nests=[[-18, 0], [18, 0], [8, 12], [-8, -12]], crates=[[-8, 5], [8, 5], [8, -5], [-8, -6]],
                 haul=[[22, 4], [10, 4], [0, 4], [-6, 1]], lamps=[[-16, 3], [-6, 11], [8, 11], [18, 2], [8, -11], [-8, -11]],
                 hunt=[[-21, 8], [21, 8], [20, -10], [-20, -10]], podReturn=[[6, 4], [0, -5], [-14, 3]])
    A.finish()


# ------------------------------------------------------------------ The Vein: a winding tunnel
def the_vein():
    A = Cave('w04_the_vein', 'The Vein', 80, 30, 38, 9, 511, field=lambda px, py: (px / 38.0) ** 4 + ((py - 3.0 * np.sin(px / 8.0)) / 8.0) ** 4)
    A.pod = dict(x=-33.0, y=3.0 * math.sin(-33 / 8.0), yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    mid = lambda px: 3.0 * math.sin(px / 8.0)
    for k in range(10):                                                    # the far wall (3 m of rock) and the near one (low rubble): the tunnel is 16 m wide between them
        cx = -36 + k * 8
        yt, yb = mid(cx) + 8.0, mid(cx) - 8.0
        A.prop('w04_wall', cx, yt + 1.5, 0.3 * math.cos(cx / 8.0) * 0.375, 1.0)
        A.box(cx, (yt + 15.0) / 2, 8.4, 15.0 - yt)
        A.prop('w04_rubble', cx, yb - 1.0, 0.3 * math.cos(cx / 8.0) * 0.375, 1.0)
        A.box(cx, (yb - 15.0) / 2, 8.4, yb + 15.0)
    moss = np.zeros((S, S), np.float32)
    for ix in (-24, -8, 8, 24):
        moss = np.maximum(moss, A.island(ix, mid(ix) + (5.0 if (ix // 8) % 2 else -5.0), big=False))
    for ix in (-16, 0, 16, 32):
        moss = np.maximum(moss, A.pool(ix, mid(ix) + (-4.5 if (ix // 8) % 2 else 4.5), 2.2))
    for lx in (-33, -12, 12, 33):
        A.lamp(lx, mid(lx) + 5.6)
    for px in (-20, 4, 20):
        A.puff(px, mid(px) - 5.5)
    A.splat4(sat((n[0] - 0.45) * 4) * 0.9 * sat(1.2 - o), moss, sat((0.26 - n[2]) * 10) * sat(1.0 - o) * (1 - moss))
    for bx in (-30, -18, -6, 6, 18, 30):
        A.spawn('burrow', bx, mid(bx) + 5.0)
        A.spawn('burrow', bx + 3, mid(bx + 3) - 5.0)
    for sx in (-37.0, 37.0):
        A.spawn('burrow', sx, mid(sx) + 3.0)
        A.spawn('burrow', sx, mid(sx) - 3.0)
    A.spawn('edge', -37.5, mid(-37.5), quadrant=False)
    A.spawn('edge', 37.5, mid(37.5), quadrant=False)
    A.scatter(STALAGS, 6, 0.1, 0.8, 0.7, 1.0, block=0.7, pad=3.0)
    A.scatter(SHROOMS, 16, 0.3, 1.2, 0.7, 1.2)
    common_sites(A, [-11.0, 1.0], nests=[[-24, mid(-24)], [-6, mid(-6)], [12, mid(12)], [30, mid(30)]], crates=[[-20, mid(-20) + 4], [-4, mid(-4) - 4], [12, mid(12) + 4], [28, mid(28) - 4]],
                 haul=[[33, mid(33)], [16, mid(16)], [0, 0], [-16, mid(-16)], [-33, mid(-33)]], lamps=[[x_, round(mid(x_), 1)] for x_ in (-28, -16, -4, 8, 20, 32)],
                 hunt=[[-34, mid(-34)], [34, mid(34)], [10, mid(10) + 5], [-10, mid(-10) - 5]], podReturn=[[-12, mid(-12)], [12, mid(12)], [33, mid(33)]],
                 rush=dict(start=[-33, round(mid(-33), 1)], end=[34, round(mid(34), 1)], gates=[[-12, round(mid(-12), 1)], [4, round(mid(4), 1)], [20, round(mid(20), 1)]]))
    A.finish()


# ------------------------------------------------------------------ Spore Cathedral: a vast cave with pillars
def spore_cathedral():
    A = Cave('w04_spore_cathedral', 'Spore Cathedral', 68, 48, 28, 19, 521)
    A.pod = dict(x=-14.0, y=-4.0, yaw=0.3)
    x, y, o, n = A.x, A.y, A.o, A.n
    for px in (-19.5, -6.5, 6.5, 19.5):                                    # a nave of pillars: broken 3 m up, their tops lost to the dark
        for py in (8.0, -8.0):
            A.prop('w04_pillar', px, py, 0.4 * px, 1.0)
            A.circle(px, py, 1.6)
    nodes = [[-12.0, 0.0], [12.0, 0.0], [0.0, 7.5], [0.0, -7.5]]            # the Mother Cap's root nodes, one a quadrant (left, right, up, down of her)
    moss = np.zeros((S, S), np.float32)
    for ix, iy in ((-26, 6), (26, -6), (-13, 16), (13, 16), (-13, -16), (13, -16)):
        moss = np.maximum(moss, A.island(ix, iy, big=True))
    for ix, iy in ((-6.5, 2), (6.5, -2)):
        moss = np.maximum(moss, A.pool(ix, iy, 2.0))
    for lx, ly in ((-19.5, 3), (19.5, -3), (0, 15.5), (0, -15.5)):
        A.lamp(lx, ly)
    for px, py in ((-13, 5), (13, -5), (0, 12)):
        A.puff(px, py)
    aisle = sat(1.3 - np.abs(y) / 4.5) * sat((26 - np.abs(x)) / 3)
    A.splat4(sat(aisle * 0.9 + (n[0] - 0.6) * 4), moss, sat((0.25 - n[2]) * 10) * (1 - moss) * (1 - aisle))
    A.burrow_ring(12, 25.5, 16.4)
    A.edges()
    A.rim4(columns=4, trees=2)
    common_sites(A, [-4.7, 0.7], nests=[[-20, 5], [20, 5], [20, -5], [-20, -5]], crates=[[-13, 4], [13, 4], [13, -4], [0, -12]],
                 haul=[[24, 0], [10, 0], [-2, 0], [-14, -4]], lamps=[[-20, 4], [-7, 13], [7, 13], [20, 4], [7, -13], [-7, -13]],
                 hunt=[[-24, 8], [24, 8], [22, -12], [-22, -12]], podReturn=[[10, 0], [0, -12], [-22, 6]],
                 boss=dict(at=[0.0, 0.0], nodes=nodes))
    A.finish(edge_r=3.2)                                                   # the Mother Cap arrives at an edge until a boss can be placed (sites.boss.at)


# ------------------------------------------------------------------ Dripstone: a forest of stalagmites
def dripstone():
    A = Cave('w04_dripstone', 'Dripstone', 64, 48, 25, 18, 531)
    A.pod = dict(x=-8.0, y=2.0, yaw=0.1)
    n = A.n
    moss = np.zeros((S, S), np.float32)
    for ix, iy in ((-18, 9), (18, 9), (-18, -9), (18, -9), (0, 13), (0, -13)):
        moss = np.maximum(moss, A.island(ix, iy, big=False))
    for ix, iy in ((6, 3), (-12, -3)):
        moss = np.maximum(moss, A.pool(ix, iy, 2.2))
    for lx, ly in ((-20, 0), (20, 0), (0, 0)):
        A.lamp(lx, ly)
    A.burrow_ring(12, 22.5, 15.8)
    A.edges()
    A.scatter(STALAGS, 22, 0.04, 0.82, 0.8, 1.3, block=0.75, pad=3.2)       # the forest: 5 m and more between trunks, so a Shambler can pass
    for px, py in ((10, 9), (-9, -10), (14, -3)):
        A.puff(px, py)
    A.splat4(sat((n[0] - 0.55) * 4) * 0.8, moss, sat((0.3 - n[2]) * 10) * (1 - moss))
    A.rim4(stalags=18, rocks=10)
    common_sites(A, [-2.7, 2.7], nests=[[-18, 4], [18, 4], [14, -10], [-14, -10]], crates=[[-10, 8], [10, 8], [10, -6], [-4, -11]],
                 haul=[[22, 0], [10, 4], [0, 0], [-8, 2]], lamps=[[-16, 4], [-6, 12], [8, 12], [18, 3], [8, -11], [-8, -11]],
                 hunt=[[-21, 8], [21, 8], [20, -10], [-20, -10]], podReturn=[[8, 2], [0, -8], [-16, -4]])
    A.finish()


# ------------------------------------------------------------------ Mirror Pool: black water in the middle
def mirror_pool():
    A = Cave('w04_mirror_pool', 'Mirror Pool', 68, 48, 28, 19, 541)
    A.pod = dict(x=-18.0, y=3.0, yaw=0.3)
    x, y, o, n = A.x, A.y, A.o, A.n
    pv = (x / 12.5) ** 2 + (y / 7.5) ** 2 + (n[3] - 0.5) * 0.3
    for dx, r in ((-6.0, 5.6), (0.0, 7.0), (6.0, 5.6)):
        A.circle(dx, 0, r, low=True)
    water = sat((1.0 - pv) * 8)
    shore = sat((1.5 - pv) * 3) * (1 - water)
    moss = shore * sat(0.4 + n[1])
    for a in range(8):                                                     # lights all round the shore: the pool shows them back
        an = a * math.pi / 4 + 0.2
        px, py = 14.8 * math.cos(an), 9.6 * math.sin(an)
        if a % 2:
            moss = np.maximum(moss, A.island(px, py, big=False))
        else:
            A.prop('w04_moss', px, py, an, 0.9)
            A.glow(px, py, CYAN, 0.6, GLOW_S * 0.8, 7.0)
    for lx, ly in ((-24, -6), (24, 6), (0, 16.5), (0, -16.5)):
        A.lamp(lx, ly)
    for px, py in ((-18, -8), (18, 8), (22, -4)):
        A.puff(px, py)
    A.splat4(sat((n[0] - 0.5) * 4) * 0.8 * (1 - shore), moss, water)
    A.burrow_ring(12, 25.5, 16.4)
    A.edges()
    A.rim4()
    A.hazards.append(dict(kind='deep-water', where='splat.water > 0.7', note='the pool: no walking, shots pass over (the "low" blockers)'))
    common_sites(A, [-6.0, 3.0], nests=[[-24, 0], [24, 0], [0, 14], [0, -14]], crates=[[-16, 10], [16, 10], [16, -10], [-16, -10]],
                 haul=[[24, -6], [12, -12], [-6, -12], [-18, 3]], lamps=[[-22, 4], [-10, 13], [10, 13], [22, 4], [10, -13], [-10, -13]],
                 hunt=[[-25, 0], [25, 0], [0, 15], [0, -15]], podReturn=[[18, 3], [0, -13], [0, 13]])
    A.finish(edge_r=2.6)                                                   # Old Shambles, Giant: 1.6 x 1.6


# ------------------------------------------------------------------ Deep Roots: a web of tether roots
def deep_roots():
    A = Cave('w04_deep_roots', 'Deep Roots', 64, 48, 25, 18, 551)
    A.pod = dict(x=0.0, y=-2.5, yaw=0.4)
    x, y, o, n = A.x, A.y, A.o, A.n
    near = np.full((S, S), 99.0, np.float32)
    web = [(-16, 9, 0.5), (-8, 13, -0.2), (6, 12, 0.3), (17, 7, -0.7), (13, -11, 0.4), (0, -13, -0.1), (-12, -11, -0.5), (9, 2, 0.9), (-9, 3, -0.9)]
    for k, (rx_, ry_, a) in enumerate(web):                                # roots as thick as a man, 7 m each, with ways through between them
        rx_, ry_ = rx_ * 0.82, ry_ * 0.82                                   # (the web sits inside the burrows' ring)
        A.prop('w04_root', rx_, ry_, a, 1.0)
        A.box(rx_, ry_, 7.0, 1.3, a)
        c, s_ = math.cos(a), math.sin(a)
        near = np.minimum(near, seg_dist(x, y, rx_ - 3.5 * c, ry_ - 3.5 * s_, rx_ + 3.5 * c, ry_ + 3.5 * s_))
    moss = np.zeros((S, S), np.float32)
    for ix, iy in ((-22, 9), (22, 11), (22, -11), (-21, -11), (2, 6), (-2, -7)):
        moss = np.maximum(moss, A.island(ix, iy, big=False))
    for ix, iy in ((14, 0), (-14, -5)):
        moss = np.maximum(moss, A.pool(ix, iy, 2.0))
    for lx, ly in ((-3, 4), (5, -5), (-14, 4)):
        A.lamp(lx, ly)
    nests = [[-13.0, 8.0], [13.0, 9.0], [15.0, -7.0], [-15.0, -8.0]]
    A.splat4(sat(1.3 - near / 2.6) * 0.95 + sat((n[0] - 0.62) * 4), moss, sat((0.26 - n[2]) * 10) * (1 - moss) * sat(near - 2.0))
    A.burrow_ring(12, 22.5, 15.8)
    for nx, ny in nests:
        A.spawn('nest', nx, ny)
    A.edges()
    for px, py in ((6, 7), (-7, -3), (10, -9)):
        A.puff(px, py)
    A.rim4(stalags=10)
    common_sites(A, [0.0, 1.2], nests=nests, crates=[[-9, 8], [9, 7], [8, -8], [-6, -9]],
                 haul=[[22, 3], [12, 6], [2, 2], [-3, -1]], lamps=[[-16, 3], [-6, 9], [8, 8], [16, -2], [6, -10], [-8, -8]],
                 hunt=[[-21, 6], [21, 6], [19, -10], [-19, -10]], podReturn=[[6, 2], [0, -8], [-12, 0]])
    A.finish()                                                             # (a Giant cannot thread the web: the supervisor's contract is on the Mirror Pool)


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w04_glow_garden', glow_garden), ('w04_the_vein', the_vein), ('w04_spore_cathedral', spore_cathedral), ('w04_dripstone', dripstone),
                    ('w04_mirror_pool', mirror_pool), ('w04_deep_roots', deep_roots)):
        if ONLY is None or key in ONLY:
            fn()
