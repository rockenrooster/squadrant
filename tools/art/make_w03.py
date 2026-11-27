"""Pack A6, world 3, Coldharbor: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w03.py [--only w03_frozen_lake] [--no-ground]

Writes assets/tex/w03_albedo_0..3.png, w03_nrh_0..3.png (0 packed snow, 1 blue ice, 2 frosted concrete, 3 grating),
w03_gobo.png (world 3 has no gobo, look.json's goboStrength is 0: a plain white tile, so no other world's is borrowed),
assets/arena/w03_<name>.json + _splat.png, and captures/fable/a6_ground.png and a6_arena_<name>.png.
The splat's channels: red blue ice, green frosted concrete, blue grating, what is left packed snow; alpha is wetness
(meltwater round the vents and lamps, at most 0.8).

Blue dusk: the sun is 0.5, so every arena carries work lamps as fixed lights (24 at most). Nothing taller than about
3 m stands in or on the camera's side of the play area; light towers, the big tanks and dead pines are on the far rim.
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
LAMP, EMBER = '#FF8A30', '#FF7A2E'
SPIKES, BITS = ['w03_ice_a', 'w03_ice_b'], ['w03_barrel', 'w03_crate', 'w03_rock']
TINT = {'w03_ice_a': ((150, 200, 240), 0.7), 'w03_ice_b': ((150, 200, 240), 0.7), 'w03_rock': ((120, 126, 136), 0.8), 'w03_barrel': ((60, 100, 170), 0.4),
        'w03_crate': ((150, 120, 80), 0.6), 'w03_lamp': ((255, 154, 74), 0.5), 'w03_vent': ((40, 44, 52), 1.0), 'w03_drift': ((240, 244, 250), 2.4),
        'w03_tower': ((255, 200, 120), 1.0), 'w03_bigtank': ((170, 176, 186), 5.0), 'w03_pine': ((60, 70, 60), 1.0), 'w03_tank': ((180, 186, 196), 2.6),
        'w03_valve': ((200, 60, 50), 0.6)}
for k in ('w03_container', 'w03_pump', 'w03_pipe_run', 'w03_fence', 'w03_ridge'):
    TINT[k] = ((0, 0, 0), 0)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def cells(n, count, seed):
    """Tiling Voronoi (as make_w02.py's): the gap to the second nearest point is 0 on a cell's edge."""
    r = np.random.default_rng(seed)
    pts = r.uniform(0, n, (count, 2))
    tiled = np.concatenate([pts + (dx * n, dy * n) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:n, 0:n]
    d, _ = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32)


def ground():
    mats = []
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # 0 packed snow: pale blue-white, wind-scoured, boot-packed lumps (not white: it must stay under the fauna's frost white)
    big, mid, fine = fbm(N, 2.0, 101), fbm(N, 1.4, 102, lo=5), fbm(N, 0.6, 103, lo=26)
    sast = 0.5 + 0.5 * np.sin((xx * 9 + yy * 4) * 2 * math.pi / N + 6.0 * big)
    alb = lerp3(hexc('#9A9EA6'), hexc('#C2C6CC'), sat(0.2 + 0.5 * mid + 0.3 * sast))        # near neutral: the dusk's blue light does the tinting (a blue albedo under it went electric)
    alb = alb * (0.95 + 0.1 * fine[..., None])
    h = sat(0.45 * mid + 0.35 * sast + 0.2 * big)
    mats.append(alb)
    save_material(3, 0, alb, h, sat(0.78 + 0.1 * sast), 0.07)
    # 1 blue ice: deep blue, glassy, white cracks and frozen-in bubbles
    gap = cells(N, 26, 111)
    crack = sat(1.0 - gap / 2.2)
    hair = sat(1.0 - cells(N, 90, 112) / 1.2) * 0.5
    big, mid = fbm(N, 2.2, 113), fbm(N, 1.3, 114, lo=6)
    alb = lerp3(hexc('#2E5E8A'), hexc('#5A92BE'), sat(big * 1.2 - 0.1 + 0.2 * (mid - 0.5)))
    white = sat(crack + hair + sat((mid - 0.72) * 6) * 0.6)
    alb = alb * (1 - white[..., None] * 0.75) + hexc('#D6E6F2')[None, None, :] * white[..., None] * 0.75
    h = sat(0.5 + 0.1 * big - 0.25 * crack)
    mats.append(alb)
    save_material(3, 1, alb, h, sat(0.08 + 0.35 * white), 0.015)
    # 2 frosted concrete: 4 m slabs with a joint, frost creeping in from the joints, tyre scuffs
    u, v = xx / N, yy / N
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    joint = sat(1 - edge / 0.008)
    big, mid, fine = fbm(N, 1.8, 121, lo=2), fbm(N, 1.2, 122, lo=6), fbm(N, 0.5, 123, lo=30)
    frost = sat((big - 0.5) * 3.5 + sat(1 - edge / 0.16) * 0.7)
    alb = lerp3(hexc('#5E646C'), hexc('#7C828A'), sat(0.3 + 0.5 * mid + 0.2 * fine))
    alb = alb * (1 - frost[..., None] * 0.4) + hexc('#A4AAB2')[None, None, :] * frost[..., None] * 0.4       # soft: at 0.7 the slab read as camouflage
    alb = alb * (1 - 0.55 * joint[..., None])
    h = sat(0.55 + 0.08 * mid - 0.45 * joint + 0.08 * frost)
    mats.append(alb)
    save_material(3, 2, alb, h, sat(0.7 - 0.25 * frost), 0.03)
    # 3 grating: steel bars over the dark, 32 to the tile, rime on the bars
    px = N / 32
    bx, by = np.abs((xx % px) / px - 0.5), np.abs((yy % px) / px - 0.5)
    bar = sat((np.maximum(bx, by) - 0.30) / 0.06)
    frame = sat(1 - np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) / 0.02)
    bar = np.maximum(bar, frame)
    big = fbm(N, 1.8, 131, lo=2)
    rime = sat((big - 0.55) * 4)
    steel = lerp3(hexc('#4A5058'), hexc('#6A727C'), sat(0.4 + 0.6 * big))
    steel = steel * (1 - rime[..., None] * 0.6) + hexc('#B4C2D0')[None, None, :] * rime[..., None] * 0.6
    alb = hexc('#0E1014')[None, None, :] * (1 - bar[..., None]) + steel * bar[..., None]
    h = sat(0.15 + 0.7 * bar)
    mats.append(alb)
    save_material(3, 3, alb, h, sat(0.45 + 0.3 * (1 - bar)), 0.05)
    Image.new('L', (N, N), 255).save(os.path.join(TEX, 'w03_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 4, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w03_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a6_ground.png'))
    print('W03 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w03_')) // 1024))


class Harbor(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=3)
        self.tint = TINT
        self.weather = dict(kind='snow', density=1.0, color='#E6F0FF')
        self.base_hazards = [dict(kind='slick', where='splat.ice > 0.5', traction=0.3, note='ice: traction 30% (CONTENT 1)')]

    def splat3(self, ice, concrete, grating, wet):
        """Channels: red blue ice, green frosted concrete, blue grating; what is left is packed snow; alpha wetness."""
        ice, concrete, grating, wet = sat(ice), sat(concrete), sat(grating), sat(wet)
        self.wet = np.zeros_like(wet)                        # (meltwater does not keep props away)
        sp = np.stack([ice * (1 - grating), concrete * (1 - ice) * (1 - grating), grating, wet], -1)
        tot = sp[..., :3].sum(-1)
        sp[..., :3] /= np.maximum(tot, 1.0)[..., None]
        self.sp = sat(sp)
        print('%s splat: ice %.2f, concrete %.2f, grating %.2f, snow %.2f' % (self.key, float(sp[..., 0].mean()), float(sp[..., 1].mean()), float(sp[..., 2].mean()),
                                                                              float(1 - sp[..., :3].sum(-1).mean())))

    def big(self, mesh, x, y, yaw, w, d, scale=1.0, **kw):
        self.prop(mesh, x, y, yaw, scale, **kw)
        self.box(x, y, w * scale, d * scale, yaw)

    def lamp(self, x, y, yaw=0.0):
        """A work lamp on its stand (r 0.4) and the pool of orange it throws."""
        self.prop('w03_lamp', x, y, yaw, 1.0, light=LAMP, lz=2.4, strength=5.5, rng=9.0)       # (at 1.0 and at 2.6 the pools barely showed against the dusk)
        self.circle(x, y, 0.4)

    def rim3(self, drifts=9, spikes=12, rocks=8, bits=18, pines=6, towers=2, bigtanks=1, ok=None):
        """What stands round the playable ground: drifts, ice, rocks, depot litter; towers, big tanks and pines on the far side only."""
        far = lambda x, y: y > 6.0 and (ok is None or ok(x, y))
        self.scatter('w03_bigtank', bigtanks, 1.7, 2.6, 0.9, 1.1, block=5.0, ok=lambda x, y: y > 12.0 and (ok is None or ok(x, y)))
        for _ in range(towers):
            n0 = len(self.props)
            self.scatter('w03_tower', 1, 1.35, 2.2, 1.0, 1.0, block=1.0, ok=far)
            if len(self.props) > n0 and len(self.lights) < 24:
                p = self.props[-1]
                self.lights.append(dict(x=p['x'], y=p['y'] - 3.0, z=5.0, color='#FFD9A0', strength=1.2, range=14.0))
        self.scatter('w03_pine', pines, 1.4, 2.6, 0.8, 1.2, block=0.5, ok=far)
        self.scatter('w03_drift', drifts, 1.25, 2.3, 0.8, 1.3, block=2.4, ok=ok)
        self.scatter('w03_rock', rocks, 1.05, 2.0, 0.8, 1.8, block=0.85, ok=ok)
        self.scatter(SPIKES, spikes, 1.0, 2.2, 0.8, 1.5, block=0.7, ok=ok)
        self.scatter(BITS, bits, 0.95, 2.4, 0.8, 1.2, ok=ok)


# ------------------------------------------------------------------ Pump Station: a grid of steam vents
def pump_station():
    A = Harbor('w03_pump_station', 'Pump Station', 64, 48, 25, 18, 401)
    A.pod = dict(x=-7.0, y=0.0, yaw=0.3)
    x, y, o, n = A.x, A.y, A.o, A.n
    vents = [[vx, vy] for vy in (7.0, -7.0) for vx in (-14.0, 0.0, 14.0)]
    grate = np.zeros((S, S), np.float32)
    melt = np.zeros((S, S), np.float32)
    for vx, vy in vents:
        A.prop('w03_vent', vx, vy, 0.0, 1.0)
        r = np.hypot(x - vx, y - vy)
        grate = np.maximum(grate, sat((2.6 - r) / 0.3))
        melt = np.maximum(melt, sat((4.6 - r) / 1.5))
    for px, py, a in ((-21, 0, 1.57), (21, 0, 1.57), (7, 0, 0.0), (-7, 13, 0.0), (7, -13, 0.0)):
        A.big('w03_pump', px, py, a, 3.2, 2.2)
    for lx, ly in ((-14, 0), (14, 0), (0, 13.5), (0, -13.5), (-21, 10), (21, 10), (-21, -10), (21, -10)):
        A.lamp(lx, ly)
    pad = sat((1.0 - (x / 23.0) ** 4 - (y / 15.5) ** 4) * 6)                # the station's slab
    lanes = sat(1.3 - np.abs(y) / 1.6) * sat((22 - np.abs(x)) / 2)          # the grated service trench between the two rows
    ice = sat((n[0] - 0.62) * 6) * (1 - pad) + sat((n[2] - 0.7) * 6) * pad * 0.8
    A.splat3(ice, pad, np.maximum(grate, lanes * 0.9), melt * 0.8 * sat(0.3 + n[3]))
    A.burrow_ring(12, 22.5, 15.8)
    A.edges()
    A.scatter(BITS, 10, 0.1, 0.9, 0.8, 1.1, pad=0.8)
    A.rim3()
    for vx, vy in vents:
        A.hazards.append(dict(kind='vent', x=vx, y=vy, radius=2.2, everySeconds=6, warnSeconds=1.0, damage=20, liftsEnemies=True))
    A.sites = dict(beacon=[-2.3, 2.0], nests=[[-18, 6], [18, 6], [18, -6], [-18, -6]], crates=[[-7, 7], [7, 7], [7, -7], [-7, -7]],
                   haul=[[22, 5], [10, 3], [0, 3], [-7, 0]], lamps=[[-14, 3], [0, 10], [14, 3], [14, -3], [0, -10], [-14, -3]],
                   hunt=[[-20, 5], [20, 5], [0, 15], [0, -15]], podReturn=[[7, 4], [0, -4], [-16, 4]], vents=vents)
    A.save()


# ------------------------------------------------------------------ Frozen Lake: all ice, with thin patches
def frozen_lake():
    A = Harbor('w03_frozen_lake', 'Frozen Lake', 68, 48, 28, 19, 411)
    A.pod = dict(x=-12.0, y=4.0, yaw=0.2)
    x, y, o, n = A.x, A.y, A.o, A.n
    lake = sat((1.0 - (x / 27.0) ** 2 - (y / 17.0) ** 2 + (n[3] - 0.5) * 0.25) * 8)
    thin = [[-4.0, -7.0], [9.0, 5.0], [16.0, -5.0], [-17.0, -4.0], [2.0, 9.0]]
    dark = np.zeros((S, S), np.float32)
    for tx, ty in thin:
        dark = np.maximum(dark, sat((2.6 - np.hypot(x - tx, y - ty)) / 0.7))
    snowcap = sat((n[0] - 0.68) * 7) * 0.9                                   # blown snow lying on the ice
    A.splat3(lake * (1 - snowcap), np.zeros_like(o), np.zeros_like(o), dark * 0.7)
    A.burrow_ring(12, 25.5, 16.4)
    A.edges()
    for lx, ly in ((-22, 13), (0, 17.5), (22, 13), (-24, -11), (0, -17.5), (24, -11), (-29, 8), (29, 8)):
        A.lamp(lx, ly)
    A.scatter(SPIKES, 5, 0.25, 0.8, 0.9, 1.3, block=0.7, pad=3.5, ok=lambda px, py: all(math.hypot(px - tx, py - ty) > 5 for tx, ty in thin))
    A.rim3(drifts=11, spikes=14, rocks=8, pines=8, towers=2, bigtanks=0)
    for tx, ty in thin:
        A.hazards.append(dict(kind='thin-ice', x=tx, y=ty, radius=2.4, steps=3, damage=15, note='it cracks under three steps: a hole for 10 s, cold water'))
    A.sites = dict(beacon=[-4.0, 3.3], nests=[[-20, 0], [20, 0], [0, 13], [0, -13]], crates=[[-10, -8], [10, 8], [0, 11], [14, -7]],
                   haul=[[24, 6], [10, 0], [0, -3], [-12, 4]], lamps=[[-18, 5], [0, 12], [18, 5], [18, -5], [0, -12], [-18, -5]],
                   hunt=[[-23, 0], [23, 0], [0, 14], [0, -14]], podReturn=[[10, 4], [0, -9], [-18, -5]], thinIce=thin,
                   boss=dict(plates=['up', 'right', 'down', 'left'], lanes=[[-22, 0, 22, 0], [-16, -10, 16, 10], [-16, 10, 16, -10], [0, -14, 0, 14]], start=[6, 0]))
    A.save(edge_r=3.2)                                                     # Permafrost arrives at an edge


# ------------------------------------------------------------------ Tank Farm: round tanks as pillars
def tank_farm():
    A = Harbor('w03_tank_farm', 'Tank Farm', 64, 48, 25, 18, 421)
    A.pod = dict(x=-6.5, y=0.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    tanks = [[tx, ty] for ty in (7.5, -7.5) for tx in (-13.0, 0.0, 13.0)]
    ring = np.zeros((S, S), np.float32)
    for tx, ty in tanks:
        A.prop('w03_tank', tx, ty, 0.3 * tx, 1.0)
        A.circle(tx, ty, 2.7)
        r = np.hypot(x - tx, y - ty)
        ring = np.maximum(ring, sat((4.3 - r) / 0.3) * sat((r - 2.4) / 0.3))    # the grated bund round each
    for lx, ly in ((-6.5, 7.5), (6.5, 7.5), (-6.5, -7.5), (6.5, -7.5), (-20, 0), (20, 0), (0, 15), (0, -15)):
        A.lamp(lx, ly)
    for px, py, a in ((-20, 12, 0.5), (20, -12, 0.5)):
        A.big('w03_pump', px, py, a, 3.2, 2.2)
    pad = sat((1.0 - (x / 22.0) ** 4 - (y / 14.5) ** 4) * 6)
    ice = sat((n[0] - 0.6) * 6) * (1 - pad) + sat((n[2] - 0.66) * 6) * pad
    A.splat3(ice, pad, ring, sat((n[2] - 0.7) * 5) * pad * 0.6)
    A.burrow_ring(12, 22.5, 15.8)
    A.edges()
    A.scatter(BITS, 10, 0.1, 0.9, 0.8, 1.1, pad=0.8)
    A.rim3(bigtanks=2)
    A.sites = dict(beacon=[-2.2, 2.0], nests=[[-20, 7], [20, 7], [20, -7], [-20, -7]], crates=[[-13, 0], [13, 0], [0, 12.5], [0, -12.5]],
                   haul=[[22, 0], [6.5, 0], [-6.5, 0], [-6.5, 0]], lamps=[[-18, 0], [-6.5, 12], [6.5, 12], [18, 0], [6.5, -12], [-6.5, -12]],
                   hunt=[[-21, 8], [21, 8], [21, -8], [-21, -8]], podReturn=[[6.5, 0], [-18, 0], [0, 0]])
    A.save()


# ------------------------------------------------------------------ Loading Dock: containers in rows
def loading_dock():
    A = Harbor('w03_loading_dock', 'Loading Dock', 68, 46, 28, 18, 431)
    A.pod = dict(x=-5.0, y=0.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    rows = [(7.5, [-20.0, -9.5, 1.0, 11.5, 22.0]), (-7.5, [-15.5, -5.0, 5.5, 16.0])]
    for ry, xs in rows:
        for k, rx in enumerate(xs):
            if (ry > 0 and k == 2) or (ry < 0 and k == 1):
                continue                                                   # a gap in each row to cut through
            A.big('w03_container', rx, ry + 0.25 * (k % 2), (0.04 if k % 2 else -0.05) + (math.pi if k % 2 else 0), 6.2, 2.6)
    for fx in (-22.0, -10.0, 10.0, 22.0):
        A.big('w03_fence', fx, 17.6, 0.0, 8.0, 0.3)
    for lx, ly in ((-20, 0), (-9.5, 12), (11.5, 12), (20, 0), (5.5, -12), (-15.5, -12), (1, 7.5), (-5, -7.5)):
        A.lamp(lx, ly)
    pad = sat((1.0 - (x / 26.0) ** 4 - (y / 14.5) ** 4) * 6)
    lane = sat(1.3 - np.abs(y) / 1.4) * sat((24 - np.abs(x)) / 2)           # the drain down the middle
    ice = sat((n[0] - 0.6) * 6) * (1 - pad) + sat((n[2] - 0.64) * 6) * pad
    A.splat3(ice, pad, lane * 0.9, sat((n[2] - 0.72) * 5) * pad * 0.6)
    A.burrow_ring(12, 25.5, 15.8)
    A.edges()
    A.scatter(BITS, 14, 0.05, 0.9, 0.8, 1.1, pad=0.8)
    A.rim3(bigtanks=1, towers=2, ok=lambda px, py: py < 14.0 or abs(px) > 28)
    A.sites = dict(beacon=[-1.7, 2.0], nests=[[-20, 11.5], [22, 11.5], [16, -11.5], [-15.5, -11.5]],
                   crates=[[-20, 4.5], [-9.5, 4.5], [11.5, 4.5], [22, 4.5], [5.5, -4.5], [16, -4.5]],
                   haul=[[24, 0], [12, 0], [0, 0], [-5, 0]], lamps=[[-20, 0], [-10, 12.5], [10, 12.5], [20, 0], [10, -12.5], [-10, -12.5]],
                   hunt=[[-23, 12], [23, 12], [23, -12], [-23, -12]], podReturn=[[8, 0], [-18, 0], [1, 7.5]])
    A.save()


# ------------------------------------------------------------------ The Pipeline: a long HAUL route
def pipeline():
    A = Harbor('w03_pipeline', 'The Pipeline', 80, 30, 37, 12.5, 441, field=lambda px, py: (px / 37.0) ** 4 + (py / 12.5) ** 4)
    A.pod = dict(x=-32.0, y=-2.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    for k in range(10):                                                    # the line itself, along the far side, a valve station at each third
        px = -36 + k * 8
        if k in (3, 6):
            A.prop('w03_valve', px, 13.2, 0.0, 1.0, light=LAMP, lz=1.6, strength=0.8, rng=6.0)
            A.box(px, 13.2, 8.0, 1.6)                                       # no way through: nothing may end up behind the line where a bot cannot follow
            continue
        A.big('w03_pipe_run', px, 13.2, 0.0, 8.0, 1.6)                     # hard against the far edge (the ground ends at 14): no pocket behind it
    for lx in (-28, -12, 4, 20, 34):
        A.lamp(lx, -9.5)
    for lx in (-20, 4, 28):
        A.lamp(lx, 10.0)
    for px, py, a in ((-16, -3, 0.2), (0, 2, -0.1), (16, -4, 0.15)):
        A.big('w03_container', px, py, a, 6.2, 2.6)
    road = sat(1.25 - np.abs(y + 1.0) / 4.5) * sat((36 - np.abs(x)) / 2)    # the service road: concrete under the snow
    ice = sat((n[0] - 0.55) * 6) * sat(1 - road * 0.7) + sat((n[2] - 0.72) * 6)
    leak = sat(1.4 - np.abs(y - 11.5) / 1.2) * sat((n[1] - 0.5) * 4)
    A.splat3(ice, road * sat(0.4 + n[3]), np.zeros_like(o), leak * 0.7)
    for bx in (-30, -18, -6, 6, 18, 30):
        A.spawn('burrow', bx, -11.5)
        A.spawn('burrow', bx + 4, 9.5)
    for by in (-6.0, 3.0):
        A.spawn('burrow', -36.5, by)
        A.spawn('burrow', 36.5, by)
    A.edges(sides='lrb')
    A.scatter(BITS, 14, 0.05, 0.9, 0.8, 1.1, pad=0.8, ok=lambda px, py: py < 10.5)
    A.rim3(drifts=8, pines=0, towers=0, bigtanks=0, ok=lambda px, py: py < 11.0)
    A.sites = dict(beacon=[-10.7, 1.3], nests=[[-24, -8], [-4, 5], [10, -8], [30, 4]], crates=[[-22, 4], [-8, -7], [8, 5], [22, -7]],
                   haul=[[33, -1], [16, 1], [0, -3], [-16, 1], [-32, -2]], lamps=[[-28, -1], [-12, -1], [0, 5], [12, -1], [26, -1], [34, 4]],
                   hunt=[[-34, 5], [34, 5], [34, -8], [0, -10]], podReturn=[[-12, -1], [12, -1], [32, -1]],
                   rush=dict(start=[-32, -2], end=[33, -1], gates=[[-12, -1], [4, -1], [20, -1]]))
    A.save()


# ------------------------------------------------------------------ Whiteout Ridge: a blizzard that comes and goes
def whiteout_ridge():
    A = Harbor('w03_whiteout_ridge', 'Whiteout Ridge', 68, 46, 31, 18, 451, field=lambda px, py: (px / 31.0) ** 4 + ((py + 2.5) / 17.5) ** 4)
    A.pod = dict(x=-10.0, y=-5.0, yaw=0.4)
    x, y, o, n = A.x, A.y, A.o, A.n
    for k in range(9):                                                     # the ridge along the far side: rock under snow, 3 m high
        A.prop('w03_ridge', -32 + k * 8, 17.0 + 0.6 * math.sin(k * 1.9), 0.06 * math.sin(k * 2.3), 1.0)
    A.box(0, 18.8, 68, 6.8)                                                # back to the far edge: no pocket behind the ridge
    for lx, ly in ((-22, 9), (0, 11), (22, 9), (-26, -8), (0, -14), (26, -8)):
        A.lamp(lx, ly)
    for px, py, s in ((-14, 4, 1.0), (10, 2, 1.2), (18, -9, 0.9), (-4, -11, 1.1)):
        A.prop('w03_drift', px, py, 0.4 * px, s * 0.7)                      # low drifts to fight round: r 1.7
        A.circle(px, py, 1.7 * s)
    scour = sat((n[0] - 0.5) * 5)                                           # the wind strips the ridge's foot to ice
    ice = scour * sat((y + 6) / 12.0) + sat((n[2] - 0.74) * 6)
    A.splat3(ice, np.zeros_like(o), np.zeros_like(o), np.zeros_like(o))
    for qx in (-20, 0, 20):
        A.spawn('burrow', qx * 0.5, 12.0)
        A.spawn('burrow', qx, -18.5)
    for qy in (-10.0, -1.0, 8.0):
        A.spawn('burrow', -29.5, qy)
        A.spawn('burrow', 29.5, qy)
    for k in range(6):
        A.spawn('sky', -25 + k * 10, 13.5)
    A.edges(sides='lrb')
    A.scatter(SPIKES, 4, 0.1, 0.8, 0.9, 1.3, block=0.7, pad=3.0, ok=lambda px, py: py < 10)
    A.rim3(drifts=9, spikes=12, rocks=10, pines=0, towers=1, bigtanks=0, ok=lambda px, py: py < 13.5)
    A.scatter('w03_pine', 7, 0.0, 9.0, 0.8, 1.2, ok=lambda px, py: py > 19.5)              # pines on the ridge's back
    A.hazards.append(dict(kind='dark', name='the blizzard', everySeconds=30, lastsSeconds=10, viewMetres=9, note='a whiteout comes and goes (CONTENT 1.1)'))
    A.sites = dict(beacon=[-3.3, 0.3], nests=[[-24, 7], [24, 7], [22, -13], [-22, -13]], crates=[[-18, 8], [0, 7], [18, 8], [8, -10]],
                   haul=[[27, 4], [14, 6], [0, 2], [-10, -5]], lamps=[[-22, 3], [-8, 9], [8, 9], [22, 3], [10, -12], [-10, -12]],
                   hunt=[[-26, 6], [26, 6], [20, -14], [-20, -14]], podReturn=[[12, -5], [0, -11], [-22, 2]])
    A.save(edge_r=2.6)                                                     # Nanny Frost, Giant: 1.6 x 1.6


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w03_pump_station', pump_station), ('w03_frozen_lake', frozen_lake), ('w03_tank_farm', tank_farm), ('w03_loading_dock', loading_dock),
                    ('w03_pipeline', pipeline), ('w03_whiteout_ridge', whiteout_ridge)):
        if ONLY is None or key in ONLY:
            fn()
