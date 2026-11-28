"""Pack A11, world 8, Greenfall City: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w08.py [--only w08_the_plaza] [--no-ground]

Writes assets/tex/w08_albedo_0..3.png, w08_nrh_0..3.png (0 cracked asphalt, 1 moss-eaten paving, 2 tram steel, 3 shallow
flood), w08_gobo.png (plain white: a night city has no sun to throw a pattern), assets/arena/w08_<name>.json + _splat.png,
and captures/fable/a11_ground.png and a11_arena_<name>.png. The splat's channels: red paving ("paving"), green tram
steel ("steel"), blue flood ("flood"), what is left asphalt; alpha (wetness) the rain's sheen everywhere, more in the flood.

A megacity the plants took back, at night in the rain (look.json: a weak blue moon, 0.25; exposure 1.4): the light is the
city's own, dead neon that still flickers and sodium lamps, carried by fixed lights; the wet asphalt mirrors them. The fauna
are dark green with red lamps and grey armour, the city grey and black with pink, cyan and amber light, so a red eye in the
dark is always an enemy. Nothing taller than about 3 m stands in or on the camera's side of the play area; the tall
buildings stand on the far rim.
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
PINK, CYAN, AMBER, GREEN = '#FF3A9A', '#3AF0FF', '#FFB46A', '#7AFF6A'
NEON_S, LAMP_S = 3.0, 4.5
TINT = {'w08_car': ((150, 60, 50), 1.6), 'w08_wreck': ((60, 50, 46), 1.6), 'w08_sign': ((255, 60, 160), 0.5), 'w08_lamp': ((255, 180, 106), 0.4),
        'w08_planter': ((70, 120, 60), 1.0), 'w08_hedge': ((50, 100, 50), 1.4), 'w08_bench': ((120, 100, 80), 0.6), 'w08_statue': ((150, 150, 140), 0.9),
        'w08_pillar': ((140, 140, 136), 0.6), 'w08_barrier': ((200, 200, 190), 0.8), 'w08_ac': ((130, 134, 140), 0.9), 'w08_tank': ((110, 116, 122), 2.4),
        'w08_vines': ((60, 110, 50), 0.8), 'w08_crack': ((30, 30, 30), 0.6), 'w08_rubble': ((90, 88, 84), 1.0), 'w08_kiosk': ((80, 84, 92), 1.2)}
for k_ in ('w08_building', 'w08_shopfront', 'w08_tram', 'w08_stairs', 'w08_parapet'):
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
    # 0 cracked asphalt: fine grit, a net of cracks the weeds found, lighter patches where it was mended
    big, mid, fine = fbm(N, 1.9, 361, lo=2), fbm(N, 1.3, 362, lo=8), fbm(N, 0.7, 363, lo=40)
    d1, gap, idx = cells(N, 18, 364)
    crack = sat(1.0 - gap / (1.2 + 2.0 * mid)) * sat((big - 0.25) * 3)
    patch = sat((fbm(N, 1.7, 365, lo=3) - 0.62) * 8)
    alb = lerp3(hexc('#26282C'), hexc('#3E4046'), sat(0.3 + 0.4 * mid + 0.3 * fine))
    alb = alb * (1 - patch[..., None] * 0.2) + hexc('#4C4E52')[None, None, :] * patch[..., None] * 0.2
    alb = alb * (1 - crack[..., None]) + hexc('#1C2A18')[None, None, :] * crack[..., None]                         # moss in the cracks
    mats.append(alb)
    save_material(8, 0, alb, sat(0.55 + 0.3 * fine - 0.5 * crack), sat(0.72 + 0.15 * fine - 0.2 * crack), 0.03)
    # 1 moss-eaten paving: square slabs, a metre each, moss in every joint and over the oldest slabs
    cell = 512 / 4.0                                                                                                 # four slabs across the 4 m tile
    jx, jy = np.abs(((xx + 0.5) % cell) - cell / 2) / (cell / 2), np.abs(((yy + 0.5) % cell) - cell / 2) / (cell / 2)
    joint = sat((np.maximum(jx, jy) - 0.92) * 14)
    slab = ((np.floor(xx / cell) * 7 + np.floor(yy / cell) * 13) % 5) / 5.0
    moss = sat((fbm(N, 1.5, 371, lo=3) - 0.45) * 3) * 0.7
    alb = lerp3(hexc('#5E5C58'), hexc('#7E7C74'), sat(0.3 + 0.5 * slab + 0.2 * mid))
    m = sat(joint + moss)
    alb = alb * (1 - m[..., None]) + lerp3(hexc('#22361C'), hexc('#3A5A2A'), fine)[...] * m[..., None]
    mats.append(alb)
    save_material(8, 1, alb, sat(0.6 + 0.2 * slab - 0.5 * joint), sat(0.7 + 0.2 * moss - 0.1 * joint), 0.04)
    # 2 tram steel: riveted plates with two bright rails across them
    plate = sat((np.abs(((xx + 0.5) % 256) - 128) / 128 - 0.97) * 30) + sat((np.abs(((yy + 0.5) % 256) - 128) / 128 - 0.97) * 30)
    rail = sat(1.0 - np.abs(((yy + 0.5) % 256) - 64) / 7.0) + sat(1.0 - np.abs(((yy + 0.5) % 256) - 192) / 7.0)
    rust = sat((fbm(N, 1.6, 381, lo=4) - 0.55) * 4) * 0.6
    alb = lerp3(hexc('#3A3E44'), hexc('#555A62'), sat(0.4 + 0.4 * mid))
    alb = alb * (1 - rust[..., None]) + hexc('#5A3A28')[None, None, :] * rust[..., None]
    alb = alb * (1 - 0.6 * sat(plate)[..., None])
    alb = alb * (1 - rail[..., None]) + hexc('#9AA2AC')[None, None, :] * rail[..., None]
    mats.append(alb)
    save_material(8, 2, alb, sat(0.5 + 0.4 * rail - 0.4 * sat(plate)), sat(0.4 - 0.3 * rail + 0.3 * rust), 0.03)
    # 3 shallow flood: black water over asphalt, the rain's rings on it
    rings = np.zeros((N, N), np.float32)
    r_ = np.random.default_rng(391)
    for _ in range(46):
        cx, cy, rr = r_.uniform(0, N), r_.uniform(0, N), r_.uniform(6, 22)
        dx = np.minimum(np.abs(xx - cx), N - np.abs(xx - cx))
        dy = np.minimum(np.abs(yy - cy), N - np.abs(yy - cy))
        rings = np.maximum(rings, sat(1.0 - np.abs(np.hypot(dx, dy) - rr) / 1.5) * 0.5)
    alb = lerp3(hexc('#0E1216'), hexc('#1A2028'), sat(0.3 + 0.5 * big))
    mats.append(alb)
    save_material(8, 3, alb, sat(0.5 + 0.3 * rings), sat(0.04 + 0.1 * rings), 0.01)
    Image.fromarray(np.full((N, N), 255, np.uint8)).save(os.path.join(TEX, 'w08_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 5, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w08_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a11_ground.png'))
    print('W08 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w08_')) // 1024))


class City(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=8)
        self.tint = TINT
        self.weather = dict(kind='rain', density=1.0, color='#9AB4D8')
        self.base_hazards = [dict(kind='slow-ground', where='splat.flood > 0.5', speed=0.8, conducts=True,
                                  note='a flooded street (CONTENT 1): 0.8 of the speed, and a shock on anything standing in it jumps to everything else in the same water within 6 m')]
        self.paving = np.zeros((S, S), np.float32)
        self.steel = np.zeros((S, S), np.float32)
        self.flood = np.zeros((S, S), np.float32)
        self.cars, self.signs, self.lamps_ = [], [], []
        self.nsign = 0

    # ---- ground
    def splat8(self):
        """Channels: red paving, green tram steel, blue flood; what is left is asphalt; alpha the rain's sheen."""
        flood = sat(self.flood)
        steel = sat(self.steel) * (1 - flood)
        paving = sat(self.paving) * (1 - flood) * (1 - steel)
        wet = sat(0.28 + 0.2 * self.n[3] + 0.55 * flood)
        self.sp = sat(np.stack([paving, steel, flood, wet], -1))
        print('%s splat: paving %.2f, steel %.2f, flood %.2f' % (self.key, float(paving.mean()), float(steel.mean()), float((flood > 0.5).mean())))

    def disc(self, name, x, y, r, soft=2.0, v=1.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((r - np.hypot(self.x - x, self.y - y)) * soft + 0.5)))

    def band(self, name, x0, y0, x1, y1, w, v=1.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((w - seg_dist(self.x, self.y, x0, y0, x1, y1)) * 2.0 + 0.5)))

    def light(self, x, y, color, z=2.6, strength=NEON_S, rng=7.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    # ---- things
    def car(self, x, y, yaw=0.0, live=True):
        """A car: cover; a live one is a hazard too: shot to nothing it burns, then goes up (4 m, 40 to everything)."""
        self.prop('w08_car' if live else 'w08_wreck', x, y, yaw, 1.0)
        self.box(x, y, 4.2, 1.9, yaw)
        if live and sum(1 for h in self.hazards if h['kind'] == 'exploding-prop') < 6:
            self.hazards.append(dict(kind='exploding-prop', x=round(x, 2), y=round(y, 2), radius=1.2, health=60, mesh='w08_car', shatter=dict(radius=4.0, damage=40),
                                     note='a car that goes up when it is shot to nothing: its blocker goes, and 40 to everything within 4 m'))
            self.cars.append([round(x, 1), round(y, 1)])

    def sign(self, x, y, color=PINK):
        """A live neon sign on a post: on its clock (every 30 s, each its own phase) a red disc, then it comes down."""
        self.prop('w08_sign', x, y, self.r.uniform(0, 6.28), 1.0)
        self.circle(x, y, 0.3)
        self.light(x, y, color, 2.8, NEON_S, 7.0)
        self.hazards.append(dict(kind='falling-sign', x=round(x, 2), y=round(y, 2), radius=2.0, everySeconds=30.0, warnSeconds=1.4, damage=30,
                                 phaseSeconds=round(7.5 * self.nsign % 30.0, 1), note='a live sign comes down: 1.4 s of red disc, then 30 within 2 m'))
        self.nsign += 1
        self.signs.append([round(x, 1), round(y, 1)])

    def lamp(self, x, y, color=AMBER):
        self.prop('w08_lamp', x, y, 0.0, 1.0)
        self.circle(x, y, 0.25)
        self.light(x, y, color, 3.6, LAMP_S, 9.0)
        self.lamps_.append([round(x, 1), round(y, 1)])

    def round_(self, mesh, x, y, r, s=1.0, yaw=None):
        self.prop(mesh, x, y, self.r.uniform(0, 6.28) if yaw is None else yaw, s)
        self.circle(x, y, r * s)

    def boxprop(self, mesh, x, y, w, d, yaw=0.0, s=1.0):
        self.prop(mesh, x, y, yaw, s)
        self.box(x, y, w, d, yaw)

    def rim8(self, buildings=5, wrecks=4, rubble=10, vines=24, ok=None):
        """The city round the floor: tall blocks on the far side only; wrecks, rubble and creeping vines all round."""
        far = lambda x, y: y > 12.0 and (ok is None or ok(x, y))       # (9 m high: past the playable ground's far edge, or it hides heroes)
        self.scatter('w08_building', buildings, 2.2, 3.4, 0.9, 1.1, block=4.5, ok=far, pad=1.0)
        self.scatter('w08_wreck', wrecks, 1.08, 2.0, 0.9, 1.1, block=1.6, ok=ok)
        self.scatter('w08_rubble', rubble, 1.04, 2.2, 0.8, 1.6, block=1.0, ok=ok)
        self.scatter('w08_vines', vines, 0.9, 2.6, 0.7, 1.4, ok=ok)
        self.scatter('w08_vines', 8, 0.3, 0.9, 0.5, 0.8, ok=ok)

    def finish(self, **kw):
        self.sites['cars'], self.sites['signs'] = self.cars, self.signs
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w08_crack', q['x'], q['y'], self.r.uniform(0, 6.28), 1.0)
        self.save(**kw)


def common_sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ Crossroads: a four-way junction, a quadrant each
def crossroads():
    A = City('w08_crossroads', 'Crossroads', 64, 48, 25, 18, 901)
    A.pod = dict(x=-3.0, y=-2.5, yaw=0.0)
    corner = sat((np.abs(A.x) - 8.5) * 2) * sat((np.abs(A.y) - 6.5) * 2)                       # the four corners are pavement, the cross is road
    A.paving = corner
    A.band('steel', -32, 0.0, 32, 0.0, 1.3)                                                      # the tram line along the road
    for sx in (-1, 1):
        for sy in (-1, 1):
            A.disc('flood', sx * 8.8, sy * 7.2 + sy * 0.3 * A.n[0][0, 0], 2.4, soft=1.2)       # a flood at each kerb where the drains failed
    A.splat8()
    for cx, cy, yaw in ((-12, 2.6, 0.12), (10.5, -2.8, 3.0), (3, 9.5, 1.6), (-4.5, -11, 1.45), (16, 3.0, 0.2), (-16.5, -3.2, 3.2)):
        A.car(cx, cy, yaw)
    for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        A.boxprop('w08_planter', sx * 12.5, sy * 9.4, 2.2, 1.1, 0.0)
        A.lamp(sx * 9.8, sy * 7.6, AMBER if sx * sy > 0 else '#9AD8FF')
    A.sign(-12.5, 13.5, PINK)
    A.sign(13, 12.5, CYAN)
    A.sign(12.5, -13.0, GREEN)
    A.sign(-12.5, -13.2, PINK)
    A.prop('w08_tram', -2, 22.5, 0.0, 1.0)                                                        # a dead tram on the far side, out of play
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim8()
    common_sites(A, [1.0, -1.0], nests=[[-16, 4], [16, -4], [6, 12.5], [-8, -12.5]], crates=[[-8, 7.5], [7, 6.5], [10, -6], [-8, -5]],
                 haul=[[22, 0], [13, 0], [5, 0.5], [-2, 1]], hunt=[[-21, 7], [21, 9], [19, -10], [-19, -10]], podReturn=[[4, 3], [0, -6], [-14, 0]])
    A.finish()


# ------------------------------------------------------------------ The Plaza: a square round a dry fountain (Topiary's)
def the_plaza():
    A = City('w08_the_plaza', 'The Plaza', 64, 48, 25, 18.5, 911)
    A.pod = dict(x=-12.0, y=-6.0, yaw=0.4)
    rr = np.hypot(A.x, A.y - 1.0)
    A.paving = sat((rr - 4.5) * 2) * sat((1.06 - A.o) * 6)                                        # the square: paving out to the kerb
    A.flood = sat((4.6 - rr) * 1.5) * 0.9                                                         # the old fountain's basin, flooded
    A.splat8()
    boss = [0.0, 1.0]
    arms = [[round(6.8 * math.cos(a), 1), round(1.0 + 6.0 * math.sin(a), 1)] for a in (0.52, 1.57, 2.62, 3.67, 4.71, 5.76)]
    for k, a in enumerate((0.0, 1.05, 2.1, 3.14, 4.19, 5.24)):                                    # six planters round the basin: cover, with gaps to walk through
        A.boxprop('w08_planter', 12.0 * math.cos(a), 1.0 + 9.5 * math.sin(a), 2.4, 1.1, a + 1.5708)
    for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
        A.round_('w08_statue', sx * 18.5, 1.0 + sy * 10.5, 0.9, 1.0, yaw=math.atan2(-sy, -sx))
        A.boxprop('w08_bench', sx * 6.5, 1.0 + sy * 13.0, 1.8, 0.6, 0.0)
    lamps = [[-18.0, 5.0], [-8.0, 14.0], [8.0, 14.0], [18.0, 5.0], [9.0, -12.5], [-9.0, -12.5]]
    for k, (lx, ly) in enumerate(lamps):
        A.lamp(lx, ly, AMBER if k % 2 else '#9AD8FF')
    A.sign(-22, 10, PINK)
    A.sign(22, 11, CYAN)
    A.car(-21, -9.5, 0.3)
    A.car(21.5, -8.5, 2.8)
    A.burrow_ring(12, 22.4, 16.0)
    A.edges()
    A.rim8(ok=lambda x, y: abs(x) > 3 or y < 0)
    common_sites(A, [-4.0, -5.0], nests=[[-16, 4], [16, 4], [8, 13], [-8, -13]], crates=[[-9, 7], [9, 7], [10, -7], [-12, -7]],
                 haul=[[24, 0], [12, -3], [3, -5], [-4, -5]], hunt=[[-23, 8], [23, 8], [22, -11], [-22, -11]], podReturn=[[5, -6], [0, -9], [-16, 2]],
                 lamps=lamps, boss=dict(at=boss, arms=arms))
    A.finish(edge_r=2.0)


# ------------------------------------------------------------------ Parking Structure: pillars and cars, under a deck
def parking_structure():
    A = City('w08_parking_structure', 'Parking Structure', 64, 48, 25, 18, 921)
    A.base_hazards.append(dict(kind='dark', note='under the deck above: no moon, the heroes carry their lamps (as a cave)'))
    A.pod = dict(x=-4.5, y=-4.5, yaw=0.0)
    A.steel = sat(0.5 - np.abs(((A.x + 2.0) % 9.0) - 4.5)) * sat(np.abs(A.y) - 5.5) * 0.0       # (no tram steel here)
    A.paving = sat(1.0 - np.abs(((A.x + 4.5) % 9.0) - 4.5) / 0.35) * sat((np.abs(A.y) - 2.8) * 2) * 0.8          # the bays' painted lines
    A.flood = sat((A.n[1] - 0.72) * 5)                                                            # puddles where the deck leaks
    A.splat8()
    for px in (-18, -9, 0, 9, 18):
        for py in (-9, 0, 9):
            if math.hypot(px - A.pod['x'], py - A.pod['y']) < 5.0:
                continue
            A.round_('w08_pillar', px, py, 0.55, 1.0, yaw=0.0)
    for cx, cy, yaw, live in ((-13.5, 5.5, 1.5708, True), (4.5, 5.0, 1.62, True), (13.5, -5.2, 1.52, True), (-13.5, -5.5, 1.6, True),
                              (13.5, 5.6, 1.5, True), (-4.5, 11.0, 1.5708, True), (22.0, 0.0, 0.1, False), (-22.5, 1.5, 3.1, False)):
        A.car(cx, cy, yaw, live)
    lamps = [[-18.0, 4.5], [-4.5, 9.0], [9.0, 4.5], [18.0, -4.5], [4.5, -9.0], [-13.5, -9.0]]
    for k, (lx, ly) in enumerate(lamps):                                                          # strip lights: BLACKOUT's lamps, cold white
        A.prop('w08_lamp', lx, ly, 0.0, 0.8)
        A.light(lx, ly, '#D8EEFF', 3.2, LAMP_S, 9.0)
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.scatter('w08_barrier', 10, 1.05, 2.0, 0.9, 1.2, block=1.0)
    A.scatter('w08_rubble', 6, 1.05, 2.0, 0.8, 1.3, block=1.0)
    A.scatter('w08_vines', 16, 0.95, 2.6, 0.7, 1.3)
    common_sites(A, [0.0, 0.5], nests=[[-16, 2], [16, -1], [6, 12.5], [-8, -12.5]], crates=[[-8, 7.5], [7, 6.5], [10, -6], [-8, -5]],
                 haul=[[22, 0], [13, 0], [5, 0.5], [-2, 1]], hunt=[[-21, 7], [21, 9], [19, -10], [-19, -10]], podReturn=[[4, 3], [0, -6], [-14, 0]],
                 lamps=lamps)
    A.finish()


# ------------------------------------------------------------------ Metro Mouth: the long way down to the trains
def metro_mouth():
    A = City('w08_metro_mouth', 'Metro Mouth', 84, 32, 39, 12.5, 931)
    A.pod = dict(x=-31.0, y=0.0, yaw=0.0)
    A.band('steel', -42, -1.6, 42, -1.6, 0.9)                                                     # two tram tracks down the length
    A.band('steel', -42, 1.6, 42, 1.6, 0.9)
    A.paving = sat((np.abs(A.y) - 5.5) * 2) * 0.9                                                  # the platforms either side
    A.flood = sat((6.0 - np.abs(A.x - 6.0)) * 0.5) * sat((4.5 - np.abs(A.y)) * 0.8)               # the dip in the middle flooded
    A.splat8()
    for k in range(11):                                                                            # the far wall (shopfronts) and the near one (a low parapet): both outside the bounds
        cx = -40 + k * 8
        A.prop('w08_shopfront', cx, 15.2, 0.0, 1.0)
        A.prop('w08_parapet', cx, -14.6, 0.0, 1.0)
    A.boxprop('w08_stairs', 36.5, 0.0, 5.0, 7.0, 0.0)                                              # the stairs down at the far end
    for bx, by in ((-18, 5.5), (-6, -6.0), (8, 6.0), (20, -5.5)):
        A.boxprop('w08_barrier', bx, by, 2.0, 0.6, 0.0)
    for cx, cy, yaw in ((-12, -4.0, 0.05), (14, 4.2, 3.1)):
        A.car(cx, cy, yaw)
    for k, (sx, sy, c) in enumerate(((-24, 8.5, PINK), (-6, -9.0, CYAN), (10, 8.8, GREEN), (27, -8.8, PINK))):
        A.sign(sx, sy, c)
    for lx in (-30, -10, 4, 22):
        A.light(lx, 0.0, AMBER, 5.0, LAMP_S, 12.0)
    for bx in (-33, -25, -15, -5, 5, 15, 25):
        yl = 12.5 * math.sqrt(max(0.0, 1 - (bx / 39.0) ** 2)) - 2.2
        A.spawn('burrow', bx, yl)
        A.spawn('burrow', bx, -yl)
    A.spawn('burrow', -36.0, 2.0)
    A.spawn('burrow', 32.0, -4.0)
    A.spawn('edge', -40.0, 0.0, quadrant=False)
    A.spawn('edge', 40.0, 6.0, quadrant=False)
    A.scatter('w08_vines', 14, 0.3, 2.0, 0.6, 1.2, ok=lambda x, y: abs(y) < 13.5)
    common_sites(A, [-21.0, -2.0], nests=[[-30, -5], [-6, 2], [8, 3], [30, 0]], crates=[[-24, 0], [-5, -4], [6, 4], [25, 2]],
                 haul=[[30, 0], [20, 3.5], [10, -3], [0, 3], [-10, -2.5], [-20, 1.5], [-30, 0]], hunt=[[-35, 3], [30, -3], [0, 9], [0, -9]],
                 podReturn=[[-5, -3], [22, 3.5], [30, 0]], rush=dict(start=[-31, 0], end=[30, 0], gates=[[-15, 0], [2.5, 2.5], [17.5, -2]]))
    A.finish()


# ------------------------------------------------------------------ Rooftop Garden: edges all round
def rooftop_garden():
    A = City('w08_rooftop_garden', 'Rooftop Garden', 60, 48, 23, 17, 941)
    A.base_hazards.append(dict(kind='edge', damage=30, note='the roof has no rail: over it is a fall (30, back on the roof at the edge)'))
    A.pod = dict(x=-6.0, y=-3.0, yaw=0.2)
    A.paving = sat((1.0 - A.o) * 8)                                                                # roof tiles to the parapet
    A.flood = sat((A.n[1] - 0.7) * 5) * sat((0.85 - A.o) * 4)                                    # rain standing on the flat roof
    A.splat8()
    for k, (hx, hy, yaw) in enumerate(((-13, 7, 0.0), (13, 7.5, 0.0), (-12, -8, 0.0), (12.5, -8.5, 0.0), (0, 10.5, 0.0), (0.5, -11, 0.0))):
        A.boxprop('w08_hedge', hx, hy, 4.2, 1.0, yaw)
    for k, (px, py) in enumerate(((-6, 4.5), (7, 3.5), (5, -5.5), (-17, 0.5), (17.5, -0.5))):
        A.boxprop('w08_planter', px, py, 2.2, 1.1, 0.4 * k)
    for ax, ay in ((-19, 9), (18.5, 10), (-19, -9.5), (18, -10)):
        A.round_('w08_ac', ax, ay, 0.9, 1.0, yaw=0.0)
    A.round_('w08_tank', 0.0, 17.5, 2.0, 1.0, yaw=0.0)                                             # the water tank on the far edge
    lamps = [[-14.0, 3.0], [-4.0, 11.0], [10.0, 11.0], [15.0, 2.5], [8.0, -11.0], [-8.0, -11.5]]
    for k, (lx, ly) in enumerate(lamps):
        A.lamp(lx, ly, PINK if k % 3 == 0 else AMBER)
    A.burrow_ring(12, 20.0, 14.6)
    A.edges()
    A.scatter('w08_vines', 18, 0.5, 0.95, 0.6, 1.2)
    common_sites(A, [-1.0, 0.0], nests=[[-16, 4], [16, -3], [6, 12], [-8, -12]], crates=[[-9, 5], [4, 6], [11, -5], [-8, -5]],
                 haul=[[20, -2], [12, -2], [4, -2], [-4, 0]], hunt=[[-19, 6], [19, 6], [17, -9], [-17, -9]], podReturn=[[3, 1], [-2, -6], [-14, 3]],
                 lamps=lamps)
    A.finish(edge_r=2.0)


# ------------------------------------------------------------------ Arcade Row: shop fronts and alleys
def arcade_row():
    A = City('w08_arcade_row', 'Arcade Row', 64, 48, 25, 18, 951)
    A.pod = dict(x=2.0, y=1.5, yaw=0.0)
    A.paving = sat((np.abs(A.y) - 7.0) * 2)                                                       # pavements either side of the street
    A.band('steel', -32, 0.0, 32, 0.0, 1.2)
    A.flood = sat((1.2 - np.abs(np.abs(A.y) - 6.6)) * 1.5) * sat((A.n[0] - 0.4) * 4)             # the gutters run full
    A.splat8()
    for k, bx in enumerate((-21, -9.5, 2, 11.5)):                                                 # four shops each side, alleys between them
        for sy in (1, -1):
            A.boxprop('w08_kiosk', bx + (-2.0 if sy < 0 else 0.0), sy * 12.5, 4.6, 2.4, 0.0)
    for cx, cy, yaw in ((-15, 3.2, 0.0), (8, -3.4, 3.14), (17, 3.0, 0.1), (-6, -3.6, 3.1)):
        A.car(cx, cy, yaw)
    for k, (sx, sy, c) in enumerate(((-14.5, 10.0, PINK), (7.5, 10.0, CYAN), (-3.5, -10.0, GREEN), (18.5, -10.0, PINK))):
        A.sign(sx, sy, c)
    for lx, ly in ((-22, 7.5), (0, 7.5), (22, 7.5), (-11, -7.5), (11, -7.5)):
        A.lamp(lx, ly, AMBER)
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.rim8(buildings=0, wrecks=3)
    for k in range(9):
        A.prop('w08_shopfront', -32 + k * 8, 20.5, 0.0, 1.0)                                       # the arcade's far frontage, out of play
    common_sites(A, [1.0, 1.5], nests=[[-17, 4.5], [17, -1], [8, 12.5], [-9, -13]], crates=[[-11, 8], [8, 7], [11, -5.5], [-10, -5]],
                 haul=[[22, 0], [14, 0.5], [5, 0.5], [-3, 1]], hunt=[[-21, 7], [21, 7], [19, -10], [-19, -10]], podReturn=[[4, -3], [-4, 2], [-14, 1]])
    A.finish()


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w08_crossroads', crossroads), ('w08_the_plaza', the_plaza), ('w08_parking_structure', parking_structure), ('w08_metro_mouth', metro_mouth),
                    ('w08_rooftop_garden', rooftop_garden), ('w08_arcade_row', arcade_row)):
        if ONLY is None or key in ONLY:
            fn()
