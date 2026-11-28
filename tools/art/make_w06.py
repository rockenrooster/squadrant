"""Pack A9, world 6, Slagworks: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w06.py [--only w06_crucible] [--no-ground]

Writes assets/tex/w06_albedo_0..3.png, w06_nrh_0..3.png (0 fire brick, 1 slag, 2 steel walkway, 3 molten metal),
w06_gobo.png (plain white: no sun, no gobo), assets/arena/w06_<name>.json + _splat.png, and
captures/fable/a9_ground.png and a9_arena_<name>.png. The splat's channels: red slag ("slag"), green walkway
("walkway"), blue molten metal ("lava"), what is left fire brick; alpha (wetness) is 0: nothing here is wet.

A foundry lit from the floor (look.json: sun 0, ambient #2A1810): the light is the molten metal's, as fixed lights
along every channel and pit (24 an arena at most), orange #FFA858; the furnaces' mouths on the far wall are the same. Four cool white high bay lamps an arena
(#DCE6F0, 6 m up, no prop) keep a hero from being lit orange alone: without them the whole picture was one red.
The ground cannot glow, so the molten albedo is bright and a light lies on it. Molten metal is a "low" blocker (feet
stop at its lip, shots cross) and a `lava` hazard for what is pushed or carried in. The fauna's molten orange is close
to the floor's on purpose (they came out of it): a Cinderkin is read by its soot-black body against the lit brick.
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
MOLTEN, WORK, BAY = '#FFA858', '#FFD9A8', '#DCE6F0'
MOLTEN_S, WORK_S, BAY_S = 5.0, 6.0, 4.5
TINT = {'w06_ladle': ((255, 150, 60), 1.5), 'w06_mould': ((200, 120, 60), 0.9), 'w06_slag_heap': ((70, 62, 58), 2.6), 'w06_slag_small': ((80, 70, 64), 1.0),
        'w06_pillar': ((120, 124, 130), 0.6), 'w06_stack': ((255, 90, 20), 0.9), 'w06_grate': ((255, 170, 90), 1.0), 'w06_drain': ((30, 30, 34), 0.6),
        'w06_cart': ((110, 100, 90), 1.2), 'w06_chimney': ((90, 70, 60), 1.8), 'w06_gantry': ((120, 110, 100), 2.5), 'w06_lamp': ((255, 217, 168), 0.5)}
for k_ in ('w06_ingots', 'w06_belt', 'w06_furnace', 'w06_rail', 'w06_plate', 'w06_hammer'):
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
    d, _ = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return d[:, 0].reshape(n, n).astype(np.float32), (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32)


def ground():
    mats = []
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # 0 fire brick: bricks 25 x 12.5 cm in a running bond, sooted, a few spalled
    row = np.floor(yy / 16)
    bx = (xx + (row % 2) * 16) % 32
    mortar = np.maximum(sat(1.0 - np.minimum(bx, 32 - bx) / 1.6), sat(1.0 - np.minimum(yy % 16, 16 - yy % 16) / 1.6))
    bid = (np.floor((xx + (row % 2) * 16) / 32) * 7 + row * 13) % 17 / 17.0
    big, mid = fbm(N, 1.8, 221, lo=2), fbm(N, 1.2, 222, lo=8)
    alb = lerp3(hexc('#40342E'), hexc('#70584A'), sat(0.2 + 0.45 * bid + 0.2 * big + 0.2 * mid))
    alb = alb * (1 - 0.6 * mortar[..., None])
    soot = sat((big - 0.55) * 4)
    alb = alb * (1 - 0.22 * soot[..., None])
    h = sat(0.55 + 0.1 * bid - 0.45 * mortar + 0.1 * mid)
    mats.append(alb)
    save_material(6, 0, alb, h, sat(0.8 - 0.1 * bid), 0.03)
    # 1 slag: black glassy clinker in lumps, rust-brown where it has weathered
    d1, gap = cells(N, 90, 231)
    lump = sat(d1 / 18.0)
    big = fbm(N, 1.6, 232, lo=3)
    alb = lerp3(hexc('#2A2420'), hexc('#5A4C40'), sat(0.2 + 0.5 * (1 - lump) + 0.3 * (big - 0.5)))
    alb = alb + hexc('#5A3018')[None, None, :] * sat((big - 0.6) * 4)[..., None] * 0.35
    alb = alb * (1 - 0.5 * sat(1.0 - gap / 2.0)[..., None])
    h = sat(0.25 + 0.65 * (1 - lump))
    mats.append(alb)
    save_material(6, 1, alb, h, sat(0.25 + 0.5 * lump), 0.12)
    # 2 steel walkway: chequer plate in 1 m sheets, worn bright down the middle of each
    u, v = (xx + yy) * (2 * math.pi / 16.0), (xx - yy) * (2 * math.pi / 16.0)
    tread = sat((np.cos(u) * 0.5 + 0.5) ** 6 * 1.4) * (np.sin(v * 0.5) > 0) + sat((np.cos(v) * 0.5 + 0.5) ** 6 * 1.4) * (np.sin(u * 0.5) > 0)
    tread = sat(tread)
    sx_, sy_ = np.abs((xx % 128) - 64), np.abs((yy % 128) - 64)
    seam = sat(1.0 - (64 - np.maximum(sx_, sy_)) / 2.5)
    big = fbm(N, 1.7, 241, lo=3)
    alb = lerp3(hexc('#3C3A3A'), hexc('#6E6A66'), sat(0.2 + 0.4 * big + 0.4 * tread))
    alb = alb * (1 - 0.55 * seam[..., None])
    mats.append(alb)
    save_material(6, 2, alb, sat(0.45 + 0.35 * tread - 0.4 * seam), sat(0.4 - 0.12 * tread), 0.02)
    # 3 molten metal: yellow-white where it runs, a dark crust in plates on it
    d1, gap = cells(N, 26, 251)
    crack = sat(1.0 - gap / 5.0)
    big, mid = fbm(N, 1.8, 252, lo=2), fbm(N, 1.3, 253, lo=6)
    hot = sat(0.35 + 0.9 * crack + 0.5 * (big - 0.5))
    alb = lerp3(hexc('#7A1E06'), hexc('#FF7A1A'), sat(hot * 1.4))
    alb = alb + hexc('#FFD870')[None, None, :] * sat((hot - 0.75) * 3)[..., None] * 0.6
    crust = sat((mid - 0.62) * 6) * (1 - crack)
    alb = alb * (1 - crust[..., None] * 0.8) + hexc('#2A0E06')[None, None, :] * crust[..., None] * 0.8
    mats.append(alb)
    save_material(6, 3, alb, sat(0.3 + 0.3 * crust - 0.15 * crack), sat(0.25 + 0.5 * crust), 0.04)
    Image.new('L', (N, N), 255).save(os.path.join(TEX, 'w06_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 4, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w06_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a9_ground.png'))
    print('W06 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w06_')) // 1024))


class Works(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed):
        super().__init__(key, name, W, H, rx, ry, seed, world=6)
        self.tint = TINT
        self.weather = dict(kind='embers', density=1.3, color='#FFB060')
        self.base_hazards = []
        self.lava = np.zeros((S, S), np.float32)
        self.walk = np.zeros((S, S), np.float32)
        self.slag = np.zeros((S, S), np.float32)
        self.molten = []

    # ---- ground
    def splat6(self):
        """Channels: red slag, green walkway, blue molten metal; what is left is fire brick; alpha 0."""
        lava = sat(self.lava)
        walk = sat(self.walk) * (1 - lava)
        slag = sat(self.slag) * (1 - lava) * (1 - walk)
        self.sp = sat(np.stack([slag, walk, lava, np.zeros_like(lava)], -1))
        print('%s splat: slag %.2f, walkway %.2f, molten %.3f' % (self.key, float(slag.mean()), float(walk.mean()), float(lava.mean())))

    def walk_box(self, x, y, w, d):
        self.walk = np.maximum(self.walk, sat((w / 2 - np.abs(self.x - x)) * 4 + 0.5) * sat((d / 2 - np.abs(self.y - y)) * 4 + 0.5))

    def glow(self, x, y, color=MOLTEN, z=0.9, strength=MOLTEN_S, rng=8.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    def channel(self, x0, y0, x1, y1, w=2.2, lights=2, block=True):
        """A molten channel along x or along y: its splat, a low blocker, a lava hazard, lights down its length."""
        cx, cy, lx, ly = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0), abs(y1 - y0)
        bw, bd = (lx, w) if lx >= ly else (w, ly)
        self.lava = np.maximum(self.lava, sat((bw / 2 - np.abs(self.x - cx)) * 4 + 0.5) * sat((bd / 2 - np.abs(self.y - cy)) * 4 + 0.5))
        self.slag = np.maximum(self.slag, sat((bw / 2 + 0.9 - np.abs(self.x - cx)) * 2) * sat((bd / 2 + 0.9 - np.abs(self.y - cy)) * 2) * 0.9)     # a lip of slag along it
        if block:
            self.box(cx, cy, bw, bd, low=True)
            self.hazards.append(dict(kind='lava', x=round(cx, 2), y=round(cy, 2), w=round(bw, 2), d=round(bd, 2), damage=60, damagePerSecond=60,
                                     note='molten metal: 60 a second to anything in it (CONTENT 1); feet stop at its lip, a push or a belt carries over it'))
        for k in range(lights):
            t = (k + 0.5) / lights
            self.glow(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        self.molten.append([round(cx, 1), round(cy, 1)])

    def pit(self, x, y, r, lights=1):
        self.lava = np.maximum(self.lava, sat((r - np.hypot(self.x - x, self.y - y)) * 4 + 0.5))
        self.slag = np.maximum(self.slag, sat((r + 1.0 - np.hypot(self.x - x, self.y - y)) * 2) * 0.9)
        self.circle(x, y, r, low=True)
        self.hazards.append(dict(kind='lava', x=x, y=y, radius=r, damage=60, damagePerSecond=60))
        if lights == 1:
            self.glow(x, y, rng=max(8.0, r * 2.5))
        for k in range(lights if lights > 1 else 0):
            a = 2 * math.pi * k / lights
            self.glow(x + (r + 0.8) * math.cos(a), y + (r + 0.8) * math.sin(a), rng=9.0)
        self.molten.append([x, y])

    # ---- things
    def boxprop(self, mesh, x, y, w, d, yaw=0.0):
        self.prop(mesh, x, y, yaw, 1.0)
        self.box(x, y, w, d, yaw)

    def round_(self, mesh, x, y, r, s=1.0):
        self.prop(mesh, x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, r * s)

    def grate(self, x, y):
        """A floor grate over the slag drain: a pool of orange light with nothing to hide behind."""
        self.prop('w06_grate', x, y, 0.0, 1.0)
        self.glow(x, y, MOLTEN, 0.6, MOLTEN_S * 0.8, 7.0)

    def lamp(self, x, y):
        self.prop('w06_lamp', x, y, math.atan2(-y, -x), 1.0)
        self.circle(x, y, 0.4)
        self.glow(x, y, WORK, 2.8, WORK_S, 10.0)

    def furnaces(self, n=6, y=None, lit=(1, 4)):
        y = self.ry + 3.6 if y is None else y
        for k in range(n):
            x = (k - (n - 1) / 2) * 8.0
            self.prop('w06_furnace', x, y, 0.0, 1.0)
            if k in lit:
                self.glow(x, y - 2.5, MOLTEN, 1.6, MOLTEN_S, 11.0)

    def rim6(self, slag=10, chimneys=3, gantry=1, ok=None):
        for k in range(chimneys):                                             # behind the furnaces, on the far side only
            self.prop('w06_chimney', (k - (chimneys - 1) / 2) * 17.0, self.ry + 4.8, 0.0, 1.0 + 0.1 * (k % 2))
        if gantry:
            self.prop('w06_gantry', 8.5, self.ry + 4.9, 0.0, 1.0)
        near = lambda x, y: y < self.ry + 1.0 and (ok is None or ok(x, y))
        self.scatter('w06_slag_heap', 4, 1.25, 2.2, 0.8, 1.2, block=2.6, ok=lambda x, y: y < 2.0 and near(x, y))
        self.scatter('w06_slag_small', slag, 1.05, 2.0, 0.8, 1.5, block=1.0, ok=near)
        self.scatter('w06_ingots', 4, 1.1, 1.9, 1.0, 1.0, block=1.3, ok=near)
        self.scatter('w06_cart', 3, 1.1, 1.9, 1.0, 1.0, block=1.2, ok=near)

    def bays(self, fx=0.5, fy=0.5):
        """Four high bay lamps under the roof (no prop: the roof is never seen): cool white, so a hero is not only lit orange."""
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.lights.insert(0, dict(x=round(sx * self.rx * fx, 2), y=round(sy * self.ry * fy, 2), z=6.0, color=BAY, strength=BAY_S, range=17.0))
        del self.lights[24:]

    def finish(self, **kw):
        self.bays()
        self.sites['molten'] = self.molten
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w06_drain', q['x'], q['y'], self.r.uniform(0, 6.28), 1.0)       # what comes up out of the slag drains comes up here
        self.save(**kw)


def common_sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ Casting Floor: a grid of molten channels
def casting_floor():
    A = Works('w06_casting_floor', 'Casting Floor', 64, 48, 25, 18, 701)
    A.pod = dict(x=-5.0, y=1.0, yaw=0.2)
    for sx in (-1, 1):                                                       # two channels down, two across, each cut by a crossing 6 m wide
        A.channel(sx * 13, 3.0, sx * 13, 12.5)
        A.channel(sx * 13, -12.5, sx * 13, -3.0)
        A.walk_box(sx * 13, 0, 4.0, 6.0)
        for sy in (-1, 1):
            A.channel(sx * 6.0, sy * 8, sx * 20.0, sy * 8)
            A.walk_box(0, sy * 8, 12.0, 4.0)
    for mx, my in ((-9.5, 11.5), (9.5, 11.5), (-18, -4), (18, 4), (0, 12.5), (6, -12.5)):
        A.boxprop('w06_mould', mx, my, 1.8, 1.8)
    A.round_('w06_ladle', 7, 3.5, 1.5)
    A.round_('w06_ladle', -7.5, -4.5, 1.5)
    for px, py in ((-3, 6.5), (3.5, -5.5)):
        A.round_('w06_pillar', px, py, 0.6)
    A.furnaces()
    A.splat6()
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim6()
    common_sites(A, [-1.0, 3.0], nests=[[-18, 3], [18, -3], [3, 12.5], [-3, -12.5]], crates=[[-8, 5], [9, -4], [4, -11], [-17, -11.5]],
                 haul=[[22, 0], [13, 0], [3, 1], [-4, 3]], hunt=[[-21, 5], [21, 5], [17, -12], [-17, 12.5]], podReturn=[[5, 0], [0, -5], [-9, -1]])
    A.finish()


# ------------------------------------------------------------------ Conveyor Hall: belts in both directions
def conveyor_hall():
    A = Works('w06_conveyor_hall', 'Conveyor Hall', 68, 48, 28, 19, 711)
    A.pod = dict(x=-23.0, y=0.0, yaw=0.0)
    belts = [dict(y=7.5, dir=1), dict(y=-7.5, dir=-1)]
    for b in belts:                                                          # each belt 40 x 5 m, flat; it empties into a pit of molten metal at its end
        for k in range(5):
            A.prop('w06_belt', -16 + k * 8, b['y'], 0.0 if b['dir'] > 0 else math.pi, 1.0)
        A.walk_box(0, b['y'], 40.0, 5.0)
        A.hazards.append(dict(kind='conveyor', x=0.0, y=b['y'], w=40.0, d=5.0, speed=3.0, direction=[b['dir'], 0],
                              note='it carries everything on it 3 m/s (CONTENT 1): heroes, enemies, crates, pickups, pools'))
        A.pit(b['dir'] * 22.6, b['y'], 2.2)
    for ix, iy in ((-9, 0.8), (9, -0.8), (0, 13.5), (-12, -13.5), (13, -14), (-14, 14)):
        A.boxprop('w06_ingots', ix, iy, 2.6, 1.7)
    for px, py in ((-16, 2.5), (16, -2.5), (0, -2.8), (2, 3)):
        A.round_('w06_pillar', px, py, 0.6)
    for gx, gy in ((-12, 0), (12, 0), (0, 0), (-8, 13), (8, 13), (-6, -13.5), (8, -13.5), (-22, 9), (22, -9)):
        A.grate(gx, gy)
    A.lamp(24.5, 0)
    A.lamp(-18, -3.5)
    A.furnaces(lit=(0, 2, 3, 5))
    A.splat6()
    A.burrow_ring(12, 25.3, 16.2)
    A.edges()
    A.rim6()
    common_sites(A, [-13.0, 0.0], nests=[[-10, 3], [10, -3], [18, 12], [-18, -12]], crates=[[-5, 12], [6, -12], [14, 3], [-4, -3]],
                 haul=[[24, 2], [12, 2.5], [0, 2.5], [-12, 2]], hunt=[[-22, 11], [23, 10], [22, -11], [-22, -11]], podReturn=[[-10, -2], [6, 1], [20, 2]],
                 rush=dict(start=[-23, 0], end=[24, 2.5], gates=[[-9, -3], [3, 0.5], [15, 2]]), belts=[[b['y'], b['dir']] for b in belts])
    A.finish()


# ------------------------------------------------------------------ The Crucible: a ring round a molten pit
def crucible():
    A = Works('w06_crucible', 'The Crucible', 60, 48, 22, 19, 721)
    A.pod = dict(x=-13.5, y=2.0, yaw=0.3)
    A.pit(0.0, 0.0, 6.5, lights=8)
    A.walk = sat((0.06 - np.abs(np.sqrt(A.o) - 0.62)) * 40 + 0.5)                                # a plate walk round the ring
    for k, a in enumerate((0.5, 1.6, 2.45, 3.7, 4.75, 5.8)):
        x, y = 14.5 * math.cos(a), 12.5 * math.sin(a)
        if k % 2:
            A.round_('w06_ladle', x, y, 1.5)
        else:
            A.boxprop('w06_mould', x, y, 1.8, 1.8)
    for px, py in ((10, 0), (-9.5, -9), (0, 10.5), (0, -10.5)):
        A.round_('w06_pillar', px, py, 0.6)
    rail = [[round(25.4 * math.cos(2 * math.pi * k / 16), 1), round(22.2 * math.sin(2 * math.pi * k / 16), 1)] for k in range(16)]
    per = 150.0
    n = int(per / 4.1)
    for k in range(n):                                                                           # the Foreman's rail, all the way round outside the bounds
        a = 2 * math.pi * k / n
        A.prop('w06_rail', 25.4 * math.cos(a), 22.2 * math.sin(a), math.atan2(22.2 * math.cos(a), -25.4 * math.sin(a)), 1.0)
    for a in (0.8, 2.35, 3.95, 5.5):
        A.grate(17.5 * math.cos(a), 15.0 * math.sin(a))
    A.furnaces(n=5, y=27.5, lit=(0, 2, 4))
    A.splat6()
    A.burrow_ring(12, 19.6, 16.4)
    A.edges()
    A.rim6(slag=6, ok=lambda x, y: (x / 27.0) ** 2 + (y / 23.8) ** 2 > 1.0)
    common_sites(A, [-9.5, 4.5], nests=[[-15, -3], [15, 0], [0, 13], [0, -13]], crates=[[-9, 9], [9, 9], [10, -8], [-8, -9]],
                 haul=[[18, 3], [11, 8], [0, 11], [-10, 7]], hunt=[[-17, 6], [17, 6], [12, -12], [-12, -12]], podReturn=[[-10, -5], [0, -11], [11, -4]],
                 boss=dict(at=rail[4], rail=rail, pit=[0.0, 0.0, 6.5]))
    A.finish(edge_r=2.4)


# ------------------------------------------------------------------ Slag Heaps: hills that block sight
def slag_heaps():
    A = Works('w06_slag_heaps', 'Slag Heaps', 64, 48, 25, 18, 731)
    A.pod = dict(x=0.5, y=-2.5, yaw=0.3)
    heaps = ((-12.5, 6.5, 1.2), (11.5, 7, 1.1), (-15, -7, 1.1), (13.5, -6.5, 1.25), (1, 11.5, 1.0), (-2, -12, 1.0), (9, 0.5, 1.0), (-8, 1, 1.1))
    for hx, hy, s in heaps:                                                  # 2.4 m high at scale 1: over a hero's head, under the camera's 3 m
        A.round_('w06_slag_heap', hx, hy, 2.6, s)
        A.slag = np.maximum(A.slag, sat(1.5 - np.hypot(A.x - hx, A.y - hy) / (4.0 * s)))
    A.slag = np.maximum(A.slag, sat((A.n[0] - 0.45) * 4) * 0.8)
    A.pit(-6.5, 8.5, 2.0)
    A.pit(7.5, -8.0, 2.0)
    A.pit(18, -1.5, 1.6)
    A.pit(-18, 2.5, 1.6)
    for gx, gy in ((0, 4), (-9, -6), (9, 6), (0, -8), (16, 3), (-15, -1.5), (5, 14), (-6, -15)):
        A.grate(gx, gy)
    for sx, sy in ((4, 5.5), (-4.5, -6.5), (13, -2.5), (-12.5, 4)):
        A.round_('w06_slag_small', sx, sy, 1.0)
    A.walk_box(0, 0, 50, 2.2)
    A.furnaces(lit=(0, 2, 3, 5))
    A.splat6()
    A.burrow_ring(12, 22.4, 15.6)
    nests = [[-11.0, 12.0], [10.0, 13.0], [12.5, -12.5], [-9.5, -12.5]]
    for nx, ny in nests:
        A.spawn('nest', nx, ny)
    A.edges()
    A.rim6(slag=14)
    common_sites(A, [3.5, 2.0], nests=nests, crates=[[-11, 5], [10, 5], [12, -4.5], [-10, -3.5]],
                 haul=[[22, -2], [14, 0], [4, 1.5], [-3, 2]], hunt=[[-21, 7], [21, 7], [19, -10], [-19, -10]], podReturn=[[5, -3], [-4, 3], [-13, -2]])
    A.finish()


# ------------------------------------------------------------------ Rolling Mill: crushers in sequence
def rolling_mill():
    A = Works('w06_rolling_mill', 'Rolling Mill', 84, 32, 39, 12.5, 741)
    A.pod = dict(x=-31.0, y=0.0, yaw=0.0)
    A.walk_box(0, 0, 70, 3.0)                                                                    # the roller table down the middle
    hammers = []
    for k, hx in enumerate((-20, -10, 0, 10, 20)):                                               # five drop hammers, one after another, left to right: alternate sides, so there is a way through
        hy = 3.6 if k % 2 == 0 else -3.6
        A.walk_box(hx, hy, 4.4, 7.4)
        A.hazards.append(dict(kind='crusher', x=float(hx), y=hy, w=4.0, d=7.0, everySeconds=7.5, warnSeconds=1.5, damage=40, phaseSeconds=k * 1.5, mesh='w06_hammer',
                              note='a drop hammer: a red box first, then w06_hammer comes down from 8 m in the last 0.3 s; enemies under it die'))
        hammers.append([hx, hy])
        A.round_('w06_pillar', hx, (hy + (5.6 if hy > 0 else -5.6)), 0.6)
    A.channel(-34, 14.6, 34, 14.6, w=2.6, lights=8, block=False)                                 # the runner along the far wall, outside the bounds: the hall's light
    for ix, iy in ((-27, 3.5), (27, -3.5), (-5, -7.5), (5, 7.5), (15, 6.5), (-15, -6.5)):
        A.boxprop('w06_ingots', ix, iy, 2.6, 1.7)
    for cx, cy in ((-25, -5), (30, 4.5)):
        A.boxprop('w06_cart', cx, cy, 2.4, 1.4)
    for gx, gy in ((-30, -6), (-15, 0), (-5, 0), (5, 0), (15, 0), (30, -4), (-10, -9.5), (10, -9.5), (25, 0), (-25, 0)):
        A.grate(gx, gy)
    A.furnaces(n=8, y=18.5, lit=(1, 3, 4, 6))
    A.splat6()
    for bx in (-33, -25, -15, -5, 5, 15, 25, 33):
        yl = 12.5 * math.sqrt(max(0.0, 1 - (bx / 39.0) ** 2)) - 2.2
        A.spawn('burrow', bx, yl)
        A.spawn('burrow', bx, -yl)
    A.spawn('burrow', -36.0, 2.0)
    A.spawn('burrow', 36.0, -2.0)
    A.spawn('edge', -40.0, 0.0, quadrant=False)
    A.spawn('edge', 40.0, 0.0, quadrant=False)
    A.scatter('w06_slag_small', 12, 1.1, 2.4, 0.8, 1.4, block=1.0, ok=lambda x, y: y < 11.0)
    for cx in (-22, 2, 24):
        A.prop('w06_chimney', cx, 22.5, 0.0, 1.1)
    common_sites(A, [-21.0, -2.0], nests=[[-30, -5], [-5, 4], [8, -4], [30, 0]], crates=[[-24, 2], [-4, -4.5], [6, 4.5], [24, -2.5]],
                 haul=[[34, 0], [20, -3.6], [10, 3.6], [0, -3.6], [-10, 3.6], [-20, -3.6], [-30, 0]], hunt=[[-35, 3], [35, -3], [0, 9], [0, -9]],
                 podReturn=[[-5, -4], [22, 4], [34, 0]], rush=dict(start=[-31, 0], end=[33, 0], gates=[[-15, 0], [0, 3], [15, 0]]), hammers=hammers)
    A.finish()


# ------------------------------------------------------------------ Stack Row: flame stacks along the middle
def stack_row():
    A = Works('w06_stack_row', 'Stack Row', 68, 48, 28, 19, 751)
    A.pod = dict(x=-5.0, y=-6.5, yaw=0.3)
    stacks = []
    for k, sx in enumerate((-18, -9, 0, 9, 18)):                                                 # five stacks down the middle, lit one after another: the row is a wall that opens and shuts
        A.round_('w06_stack', sx, 0.0, 0.9)
        A.hazards.append(dict(kind='flame-stack', x=float(sx), y=0.0, radius=3.2, everySeconds=8, warnSeconds=1.2, lastsSeconds=2.0, damage=30, damagePerSecond=30,
                              phaseSeconds=k * 1.6, status='burn', note='a ring of flame round the stack for 2 s: a red ring first; it burns heroes and enemies alike'))
        A.glow(sx, 0.0, MOLTEN, 1.6, MOLTEN_S * 0.8, 7.0)
        stacks.append([sx, 0.0])
    A.walk_box(0, 0, 46, 2.4)
    for sy in (-1, 1):
        A.channel(-14, sy * 12.5, -4, sy * 12.5)
        A.channel(4, sy * 12.5, 14, sy * 12.5)
        A.walk_box(0, sy * 12.5, 8.0, 4.0)
    for mx, my in ((-13.5, 6), (13.5, 6), (13.5, -6), (-14, -6.5), (4.5, 7), (-20, 9)):
        A.boxprop('w06_mould', mx, my, 1.8, 1.8)
    A.round_('w06_ladle', 21, -6, 1.5)
    A.round_('w06_ladle', -4.5, 6.5, 1.5)
    for ix, iy in ((4.5, -5.5), (-21.5, -8.5), (20.5, 9)):
        A.boxprop('w06_ingots', ix, iy, 2.6, 1.7)
    for gx, gy in ((-9, 7), (9, 7), (9, -7), (-12, -9), (-24, 0), (25, 0)):
        A.grate(gx, gy)
    A.furnaces(lit=())
    A.splat6()
    A.burrow_ring(12, 25.3, 16.2)
    A.edges()
    A.rim6()
    common_sites(A, [-1.5, -5.0], nests=[[-21, 7], [21, -7], [9, 14], [-9, -15]], crates=[[-9, 9], [9, 10], [10, -9], [-10, -4]],
                 haul=[[24, -2.5], [13.5, -3], [4.5, -2.5], [-3, -5]], hunt=[[-23, 8], [23, 8], [22, -11], [-22, -11]], podReturn=[[4, -9], [-12, -3], [0, 5]],
                 stacks=stacks)
    A.finish(edge_r=2.2)                                                                         # the Shift Boss, Giant: 1.3 x 1.6


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w06_casting_floor', casting_floor), ('w06_conveyor_hall', conveyor_hall), ('w06_crucible', crucible), ('w06_slag_heaps', slag_heaps),
                    ('w06_rolling_mill', rolling_mill), ('w06_stack_row', stack_row)):
        if ONLY is None or key in ONLY:
            fn()
