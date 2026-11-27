"""Pack A5, world 2, Rustwater Flats: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w02.py [--only w02_salt_pan] [--no-ground]

Writes assets/tex/w02_albedo_0..3.png, w02_nrh_0..3.png (0 cracked salt, 1 rust sand, 2 oil stain, 3 plate steel),
w02_gobo.png (thin cloud), assets/arena/w02_<name>.json + _splat.png, and captures/fable/a5_ground.png and
a5_arena_<name>.png (make_arenas.py's check picture). The splat's channels: red rust sand, green oil, blue plate
steel, what is left cracked salt; alpha is wetness (the rustwater: at most 0.8, full wetness draws black).

The camera is 34 m back at 57 degrees: nothing taller than about 3 m stands in or on the camera's side of the play area;
cranes and pylons are on the far rim only.
"""
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_arenas import CAP, S, TEX, Arena, fbm, sat, save_material, seg_dist  # noqa: E402

ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
N = 512
AMBER, TEAL = '#FFB01E', '#35E0D0'
SALT, JUNK = ['w02_salt_a', 'w02_salt_b'], ['w02_junk_small', 'w02_tires', 'w02_barrel']
# the check picture's dots: colour, radius in metres (0: drawn by its blocker)
TINT = {'w02_scrub': ((170, 150, 110), 0.3), 'w02_salt_a': ((250, 250, 250), 0.7), 'w02_salt_b': ((250, 250, 250), 0.7), 'w02_bones': ((220, 205, 170), 0.6),
        'w02_junk_small': ((110, 100, 96), 0.7), 'w02_tires': ((30, 30, 34), 0.6), 'w02_barrel': ((200, 70, 40), 0.4), 'w02_junk_pile': ((90, 80, 76), 2.0),
        'w02_magnet': ((255, 176, 30), 1.0), 'w02_crane': ((240, 200, 40), 1.6), 'w02_pylon': ((150, 150, 160), 1.0)}
for k in ('w02_wreck_car', 'w02_wreck_truck', 'w02_container', 'w02_tanker', 'w02_crusher', 'w02_dune', 'w02_pipe'):
    TINT[k] = ((0, 0, 0), 0)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def cells(n, count, seed):
    """Tiling Voronoi: distance to the nearest point, the gap to the second nearest (0 on a cell's edge), a value a cell."""
    r = np.random.default_rng(seed)
    pts = r.uniform(0, n, (count, 2))
    val = r.uniform(0, 1, count)
    tiled = np.concatenate([pts + (dx * n, dy * n) for dx in (-1, 0, 1) for dy in (-1, 0, 1)])
    yy, xx = np.mgrid[0:n, 0:n]
    d, i = cKDTree(tiled).query(np.stack([xx.ravel(), yy.ravel()], -1), k=2)
    return d[:, 0].reshape(n, n).astype(np.float32), (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32), val[i[:, 0] % count].reshape(n, n).astype(np.float32)


def ground():
    mats = []
    # 0 cracked salt: pale plates with dark cracks, the plates' edges curled up
    d1, gap, val = cells(N, 85, 61)
    crack = sat(1.0 - gap / 5.0)
    fine, mid = fbm(N, 0.7, 62, lo=20), fbm(N, 1.6, 63, lo=3)
    alb = lerp3(hexc('#ACA698'), hexc('#CFC9BB'), sat(0.35 + 0.5 * val + 0.3 * (mid - 0.5)))      # not white: in the engine, under a 1.4 sun, white salt burns out
    alb = alb * (0.94 + 0.12 * fine[..., None])
    alb = alb * (1 - crack[..., None] ** 1.5) + hexc('#6E6456')[None, None, :] * crack[..., None] ** 1.5
    h = sat(0.55 + 0.25 * sat(1 - gap / 22.0) - 0.55 * crack)
    mats.append((alb, h))
    save_material(2, 0, alb, h, sat(0.62 + 0.2 * crack), 0.05)       # (no grain in roughness or height: it is what a PNG cannot pack)
    # 1 rust sand: orange-brown, wind ripples
    big, mid, fine = fbm(N, 1.9, 71), fbm(N, 1.3, 72, lo=5), fbm(N, 0.6, 73, lo=28)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    rip = 0.5 + 0.5 * np.sin((yy * 14 + xx * 3) * 2 * math.pi / N + 5.0 * big)
    alb = lerp3(hexc('#7E563C'), hexc('#A47E5C'), sat(0.25 + 0.5 * big + 0.25 * rip))            # a calm tan: the first, oranger sand hid the rust fauna on it
    alb = alb * (0.9 + 0.2 * fine[..., None])
    h = sat(0.5 * big + 0.4 * rip + 0.1 * mid)
    mats.append((alb, h))
    save_material(2, 1, alb, h, sat(0.82 + 0.08 * rip), 0.06)
    # 2 oil stain: near black, smooth, a little colour where it has thinned
    big, mid = fbm(N, 2.3, 81), fbm(N, 1.5, 82, lo=4)
    sheen = sat((mid - 0.55) * 4)
    alb = lerp3(hexc('#141210'), hexc('#2A2420'), sat(big * 1.3 - 0.1))
    alb = alb + sheen[..., None] * (lerp3(hexc('#1E3040'), hexc('#3A2448'), big) - alb) * 0.6
    h = sat(0.55 * big + 0.25 * mid)
    mats.append((alb, h))
    save_material(2, 2, alb, h, sat(0.14 + 0.2 * mid), 0.02)
    # 3 plate steel: 2 m deck plates, seams, rivets, rust blooming from the seams
    u, v = (xx % (N / 2)) / (N / 2), (yy % (N / 2)) / (N / 2)
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))            # 0 at a seam
    seam = sat(1 - edge / 0.018)
    riv = np.zeros((N, N), np.float32)
    for ry in range(0, N, N // 2):
        for rx in range(0, N, N // 2):
            for k in range(8):
                for cx, cy in ((rx + (k + 0.5) * N / 16, ry + 11), (rx + (k + 0.5) * N / 16, ry + N / 2 - 11), (rx + 11, ry + (k + 0.5) * N / 16), (rx + N / 2 - 11, ry + (k + 0.5) * N / 16)):
                    dx, dy = (xx - cx + N / 2) % N - N / 2, (yy - cy + N / 2) % N - N / 2
                    riv = np.maximum(riv, sat(1.3 - np.hypot(dx, dy) / 3.2))
    big, fine = fbm(N, 1.7, 91, lo=2), fbm(N, 0.5, 92, lo=30)
    rust = sat((big - 0.52) * 4 + sat(1 - edge / 0.12) * 0.5)
    tread = 0.5 + 0.5 * np.sign(np.sin((xx + yy) * 2 * math.pi / 24) * np.sin((xx - yy) * 2 * math.pi / 24))
    alb = lerp3(hexc('#5E6068'), hexc('#7C7F88'), sat(0.4 + 0.3 * fine + 0.25 * tread))
    alb = alb * (1 - rust[..., None] * 0.8) + hexc('#8A4A2A')[None, None, :] * rust[..., None] * 0.8
    alb = alb * (1 - 0.6 * seam[..., None])
    h = sat(0.6 + 0.06 * tread - 0.5 * seam + 0.3 * riv + 0.05 * rust)
    mats.append((alb, h))
    save_material(2, 3, alb, h, sat(0.38 + 0.4 * rust), 0.03)
    # gobo: thin cloud drifting over, tiling over 24 m. White is sun.
    c = fbm(N, 2.4, 95, lo=1)
    gobo = 1.0 - 0.5 * sat((c - 0.48) * 3.5)
    print('W02 gobo mean (the sun let through) %.2f' % float(gobo.mean()))
    Image.fromarray((sat(gobo) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w02_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 4, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k][0]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w02_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a5_ground.png'))
    print('W02 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w02_')) // 1024))


class Flats(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=2)
        self.tint = TINT
        self.weather = dict(kind='dust', density=1.0, color='#E8D2B0')
        self.base_hazards = [dict(kind='dark', name='the storm', everySeconds=40, crossesInSeconds=12, viewMetres=10, note='a dust wall crosses the arena (CONTENT 1)'),
                             dict(kind='slick', where='splat.oil > 0.5', traction=0.5, note='oil: Burn lights it (CONTENT 2, Burn)')]

    def flats_rim(self, dunes=9, piles=5, salt=12, scrub=70, bones=5, junk=26, pylons=3, cranes=1, ok=None):
        """What stands round the playable ground: dunes, junk, salt, dead scrub; pylons and cranes on the far side only."""
        far = lambda x, y: y > 6.0 and (ok is None or ok(x, y))
        self.scatter('w02_crane', cranes, 1.5, 2.4, 1.0, 1.0, block=2.0, ok=far)
        self.scatter('w02_pylon', pylons, 1.35, 2.4, 0.9, 1.1, block=1.2, ok=far)
        self.scatter('w02_dune', dunes, 1.3, 2.3, 0.8, 1.3, block=2.6, ok=ok)
        self.scatter('w02_junk_pile', piles, 1.12, 1.9, 0.8, 1.2, block=2.1, ok=ok)
        self.scatter(SALT, salt, 1.02, 2.0, 0.8, 1.6, block=0.8, ok=ok)
        self.scatter(JUNK, junk, 0.95, 2.4, 0.8, 1.3, ok=ok)
        self.scatter('w02_scrub', scrub, 0.85, 2.6, 0.7, 1.5, ok=ok)
        self.scatter('w02_bones', bones, 0.9, 2.0, 0.8, 1.3, ok=ok)

    def big(self, mesh, x, y, yaw, w, d, scale=1.0, **kw):
        self.prop(mesh, x, y, yaw, scale, **kw)
        self.box(x, y, w * scale, d * scale, yaw)


# ------------------------------------------------------------------ Salt Pan: wide and bare
def salt_pan():
    A = Flats('w02_salt_pan', 'Salt Pan', 72, 48, 30, 19, 301)
    A.pod = dict(x=-10.0, y=3.0, yaw=0.3)
    o, n = A.o, A.n
    sand = sat((o - 0.72) * 2.2) * sat((n[0] - 0.25) * 4) + sat((n[0] - 0.66) * 6) * 0.8
    wet = sat((0.36 - n[2]) * 9) * sat((1.05 - o) * 4)
    oil = sat((n[1] - 0.80) * 8) * 0.9
    A.splat_w02(sand, oil, np.zeros_like(o), wet * 0.8)
    A.burrow_ring(12, 27.5, 16.8)
    A.edges()
    A.scatter(SALT, 6, 0.12, 0.75, 0.8, 1.3, block=0.8, pad=3.0)
    A.scatter('w02_junk_small', 3, 0.2, 0.8, 0.8, 1.0)
    A.scatter('w02_bones', 2, 0.2, 0.7, 0.9, 1.1)
    A.flats_rim(dunes=10, piles=4, salt=14, scrub=70, junk=20)
    A.sites = dict(beacon=[-3.3, 3.0], nests=[[-20, 9], [20, 9], [20, -9], [-20, -9]], crates=[[-12, -8], [12, 8], [0, 12], [14, -6]],
                   haul=[[26, 8], [12, 0], [0, -4], [-10, 3]], lamps=[[-18, 6], [0, 13], [18, 6], [18, -6], [0, -13], [-18, -6]],
                   hunt=[[-25, 0], [25, 0], [0, 15], [0, -15]], podReturn=[[10, 3], [0, -10], [-18, -6]])
    A.save()


# ------------------------------------------------------------------ Wreck Row: hulls in corridors
def wreck_row():
    A = Flats('w02_wreck_row', 'Wreck Row', 68, 48, 28, 19, 311)
    A.pod = dict(x=-6.0, y=0.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    size = {'w02_wreck_truck': (6.6, 2.6), 'w02_wreck_car': (4.4, 2.0), 'w02_container': (6.2, 2.6)}
    rows = [(7.0, [('w02_wreck_truck', -19), ('w02_wreck_car', -10), ('w02_container', 0), ('w02_wreck_car', 10), ('w02_wreck_truck', 19)]),
            (-7.0, [('w02_container', -15), ('w02_wreck_car', -5.5), ('w02_wreck_truck', 5), ('w02_wreck_car', 14.5)])]
    under = np.zeros((S, S), np.float32)
    for ry, row in rows:
        for k, (mesh, rx) in enumerate(row):
            yaw = (0.06 if k % 2 else -0.05) + (math.pi if (k + (ry > 0)) % 2 else 0)
            A.big(mesh, rx, ry + 0.3 * (k % 2), yaw, *size[mesh])
            under = np.maximum(under, sat(1.4 - np.hypot((x - rx) / 3.6, (y - ry) / 2.2)))
    oil = sat(under * 1.2 * sat((n[1] - 0.3) * 3)) + sat((n[1] - 0.82) * 8)
    sand = sat((n[0] - 0.42) * 4) * (1 - under) + sat((o - 0.8) * 2)
    wet = sat((0.30 - n[2]) * 12) * sat((1.05 - o) * 4) * (1 - under)
    A.splat_w02(sand, oil, np.zeros_like(o), wet * 0.8)
    A.burrow_ring(12, 25.5, 16.6)
    A.edges()
    A.scatter(JUNK, 14, 0.05, 0.9, 0.8, 1.2, pad=0.6)
    A.scatter('w02_barrel', 5, 0.1, 0.8, 1.0, 1.0, block=0.45, pad=1.5)
    A.flats_rim(dunes=8, piles=5, salt=8, scrub=60, junk=24)
    A.sites = dict(beacon=[-2.0, 0.0], nests=[[-22, 0], [22, 0], [0, 15], [0, -15]],
                   crates=[[-19, 10.5], [0, 10.5], [19, 10.5], [-15, -10.5], [5, -10.5], [14.5, -3.5]],        # SALVAGE: what the hulls still hold
                   haul=[[24, 0], [12, 0], [0, 0], [-6, 0]], lamps=[[-20, 0], [-10, 13], [10, 13], [20, 0], [10, -13], [-10, -13]],
                   hunt=[[-22, 12], [22, 12], [22, -12], [-22, -12]], podReturn=[[8, 0], [-18, 0], [0, 13]])
    A.save()


# ------------------------------------------------------------------ Crusher Yard: a car crusher on a clock
def crusher_yard():
    A = Flats('w02_crusher_yard', 'Crusher Yard', 64, 48, 25, 18, 321)
    A.pod = dict(x=-11.0, y=-6.0, yaw=0.5)
    x, y, o, n = A.x, A.y, A.o, A.n
    A.big('w02_crusher', 0, 3, 0, 7.0, 5.0, light=AMBER, lz=3.0, strength=0.8, rng=6.0)
    piles = [[-13, 8], [13, 8], [13, -7], [-3, -12]]
    for k, (px, py) in enumerate(piles):                                   # the Hoarder's spare shells are under these
        A.prop('w02_junk_pile', px, py, k * 1.7, 1.0)
        A.circle(px, py, 2.1)
    A.big('w02_wreck_car', -8, 11.5, 0.5, 4.4, 2.0)
    A.big('w02_wreck_car', 8.5, -3.5, 2.2, 4.4, 2.0)
    r = np.hypot(x / 1.25, y - 3)
    plate = sat((11.5 - r) / 1.5) * sat(0.4 + (n[3] - 0.3) * 3)
    lane = sat(1.2 - seg_dist(x, y, -24, 3, -4, 3) / 2.2) + sat(1.2 - seg_dist(x, y, 4, 3, 24, 3) / 2.2)    # the belts in and out: oil
    oil = sat(lane * sat((n[1] - 0.25) * 3) + sat((n[1] - 0.8) * 8))
    sand = sat((n[0] - 0.45) * 4) * (1 - plate) + sat((o - 0.8) * 2)
    wet = sat((0.28 - n[2]) * 12) * sat((1.05 - o) * 4) * (1 - plate)
    A.splat_w02(sand, oil, plate, wet * 0.8)
    A.burrow_ring(12, 22.5, 15.6)
    A.edges()
    A.scatter(JUNK, 12, 0.1, 0.9, 0.8, 1.2, pad=0.6)
    A.scatter('w02_barrel', 4, 0.15, 0.8, 1.0, 1.0, block=0.45, pad=1.5)
    A.flats_rim(dunes=7, piles=3, salt=8, scrub=56, junk=24, cranes=2)
    A.hazards.append(dict(kind='crusher', x=0, y=3, w=7.0, d=5.0, everySeconds=8, warnSeconds=1.5, damage=60,
                          note='its mouth, the two ends along x, slams on the clock: a red shape first; enemies caught in it die'))
    A.sites = dict(beacon=[-3.7, -4.0], nests=[[-18, 0], [18, 0], [0, 14], [0, -14]], crates=[[-14, 5], [14, 5], [10, -10], [-8, -10]],
                   haul=[[22, -2], [10, -6], [0, -6], [-11, -6]], lamps=[[-15, 3], [-7, 12], [7, 12], [15, 3], [7, -10], [-7, -10]],
                   hunt=[[-20, 6], [20, 6], [18, -10], [-18, -10]], podReturn=[[10, -6], [0, -11], [-16, 6]],
                   boss=dict(piles=piles, start=[0, -4]))
    A.save(edge_r=3.1)                                                     # The Hoarder arrives at an edge


# ------------------------------------------------------------------ Magnet Field: two crane magnets sweeping
def magnet_field():
    A = Flats('w02_magnet_field', 'Magnet Field', 68, 46, 28, 18, 331)
    A.pod = dict(x=0.0, y=-8.0, yaw=0.2)
    x, y, o, n = A.x, A.y, A.o, A.n
    mags = [[-12.0, 1.0], [12.0, 1.0]]
    plate = np.zeros((S, S), np.float32)
    for mx, my in mags:
        A.prop('w02_magnet', mx, my, 0.0, 1.0, light=AMBER, lz=3.0, strength=0.9, rng=6.0)
        A.circle(mx, my, 1.0)
        r = np.hypot(x - mx, y - my)
        plate = np.maximum(plate, sat((9.0 - r) / 0.8) * sat(0.55 + (n[3] - 0.35) * 2.5))        # the plate is the magnet's reach, drawn on the ground
    for px, py, a in ((-19.5, -3, 1.3), (19.5, -3, 1.8), (0, 11, 0.1), (0, 2.5, 1.57)):
        A.big('w02_pipe', px, py, a, 4.2, 1.2)
    oil = sat((n[1] - 0.78) * 8)
    sand = sat((n[0] - 0.42) * 4) * (1 - plate) + sat((o - 0.8) * 2)
    wet = sat((0.29 - n[2]) * 12) * sat((1.05 - o) * 4) * (1 - plate)
    A.splat_w02(sand, oil, plate, wet * 0.8)
    A.burrow_ring(12, 25.5, 15.8)
    A.edges()
    A.scatter('w02_junk_small', 16, 0.05, 0.9, 0.7, 1.1, pad=0.6)
    A.flats_rim(dunes=8, piles=4, salt=8, scrub=56, junk=22, cranes=2, pylons=2)
    for mx, my in mags:
        A.hazards.append(dict(kind='magnet', x=mx, y=my, radius=9.0, onSeconds=5, offSeconds=7, dragHeroes=3.0, bendsBullets=True,
                              note='while its lamp is on it drags heroes 3 m/s and bends bullets to itself (CONTENT 1); the two take turns'))
    A.sites = dict(beacon=[0.0, -0.7], nests=[[-22, 8], [22, 8], [22, -9], [-22, -9]], crates=[[-12, 9], [12, 9], [12, -8], [-12, -8]],
                   haul=[[24, 6], [12, 10], [-12, 10], [-20, -4], [0, -8]], lamps=[[-20, 1], [-12, 11], [12, 11], [20, 1], [12, -9], [-12, -9]],
                   hunt=[[-24, 4], [24, 4], [0, 14], [0, -14]], podReturn=[[0, 6], [-22, -4], [22, -4]],
                   rush=dict(start=[-24, -6], end=[24, 6], gates=[[-12, 0], [0, 0], [12, 0]]))
    A.save(edge_r=1.6)                                                     # The Repo Man, Giant: 0.9 x 1.6


# ------------------------------------------------------------------ Dune Bowl: ringed by dunes the burrowers love
def dune_bowl():
    A = Flats('w02_dune_bowl', 'Dune Bowl', 60, 52, 22, 19, 341)
    A.pod = dict(x=-7.0, y=3.0, yaw=-0.3)
    x, y, o, n = A.x, A.y, A.o, A.n
    for k in range(10):                                                    # ten: the gaps at the left and right are the ways in
        a = 2 * math.pi * (k + 0.5) / 10
        dx, dy = 26.5 * math.cos(a), 23.0 * math.sin(a)
        yaw = math.atan2(23.0 * math.cos(a), -26.5 * math.sin(a))          # along the ring
        A.prop('w02_dune', dx, dy, yaw, 1.15 + 0.2 * (k % 3))
        A.circle(dx, dy, 3.0)
    sand = sat(0.25 + (o - 0.12) * 1.5 + (n[0] - 0.5) * 1.2)                # sand everywhere but the bowl's floor
    wet = sat((0.27 - n[2]) * 12) * sat((0.5 - o) * 4)
    oil = sat((n[1] - 0.86) * 8)
    A.splat_w02(sand, oil, np.zeros_like(o), wet * 0.8)
    A.burrow_ring(12, 19.5, 16.5)
    for bx, by in ((-9, 7), (9, 7), (9, -7), (-9, -7)):                     # and four in the floor itself
        A.spawn('burrow', bx, by)
    nests = [[-15.5, 11.5], [15.5, 11.5], [15.5, -11.5], [-15.5, -11.5]]
    for nx, ny in nests:
        A.spawn('nest', nx, ny)
    A.edges(sides='lr')
    A.scatter('w02_bones', 5, 0.1, 0.8, 0.9, 1.3)
    A.scatter(SALT, 4, 0.1, 0.5, 0.8, 1.2, block=0.8, pad=3.0)
    A.flats_rim(dunes=6, piles=2, salt=8, scrub=80, bones=6, junk=14, cranes=0, pylons=2)
    A.sites = dict(beacon=[-2.3, 3.0], nests=nests, crates=[[-9, -6], [9, 6], [9, -6], [0, 11]],
                   haul=[[18, 0], [8, -6], [-2, 0], [-7, 3]], lamps=[[-12, 0], [-6, 10], [6, 10], [12, 0], [6, -10], [-6, -10]],
                   hunt=[[-16, 8], [16, 8], [16, -8], [-16, -8]], podReturn=[[8, 3], [0, -9], [-10, -5]])
    A.save()


# ------------------------------------------------------------------ Tanker Graveyard: long, for RUSH
def tanker_graveyard():
    A = Flats('w02_tanker_graveyard', 'Tanker Graveyard', 80, 30, 37, 12.5, 351, field=lambda px, py: (px / 37.0) ** 4 + (py / 12.5) ** 4)
    A.pod = dict(x=-32.0, y=0.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    spill = np.zeros((S, S), np.float32)
    tankers = [(-20.0, 5.5, 0.12), (-7.0, -5.5, -0.10), (6.0, 5.5, 0.08), (19.0, -5.5, -0.14)]
    for k, (tx, ty, a) in enumerate(tankers):
        A.big('w02_tanker', tx, ty, a + (math.pi if k % 2 else 0), 10.0, 3.0)
        spill = np.maximum(spill, sat(1.5 - np.hypot((x - tx - 2) / 6.0, (y - ty * 0.45) / 3.2)))
    for px, py, a in ((-13, 9.5, 0.0), (0, -10, 0.1), (13, 9.5, 0.0), (27, 3, 1.4)):
        A.big('w02_pipe', px, py, a, 4.2, 1.2)
    oil = sat(spill * sat((n[1] - 0.35) * 3) * 1.2 + sat((n[1] - 0.84) * 8))
    sand = sat((n[0] - 0.45) * 4) * (1 - spill * 0.8) + sat((o - 0.8) * 2)
    wet = sat((0.27 - n[2]) * 12) * sat((1.0 - o) * 4) * (1 - spill)
    A.splat_w02(sand, oil, np.zeros_like(o), wet * 0.8)
    for bx in (-30, -18, -6, 6, 18, 30):
        A.spawn('burrow', bx, 11.0 if abs(bx) < 12 else 10.0)
        A.spawn('burrow', bx, -11.0 if abs(bx) < 12 else -10.0)
    for by in (-6.0, 6.0):
        A.spawn('burrow', -36.0, by)
        A.spawn('burrow', 36.0, by)
    A.edges()
    A.scatter(JUNK, 14, 0.05, 0.9, 0.8, 1.2, pad=0.6)
    A.scatter('w02_barrel', 6, 0.05, 0.8, 1.0, 1.0, block=0.45, pad=1.5)
    A.flats_rim(dunes=8, piles=3, salt=8, scrub=60, junk=20, cranes=1, pylons=3, bones=4)
    A.sites = dict(beacon=[-10.7, 2.0], nests=[[-26, 8], [-2, 8], [12, -8], [30, -8]], crates=[[-20, 1], [-7, -1], [6, 1], [19, -1]],
                   haul=[[32, 0], [12, 0], [-13, 0], [-32, 0]], lamps=[[-28, 0], [-13, 0], [0, 0], [13, 0], [26, 0], [34, 6]],
                   hunt=[[-34, 8], [34, 8], [34, -8], [0, -10]], podReturn=[[-13, 0], [13, 0], [32, 0]],
                   rush=dict(start=[-32, 0], end=[33, 0], gates=[[-13.5, 0], [-0.5, 0], [12.5, 0]]))
    A.save()


def splat_w02(self, sand, oil, plate, wet):
    """Channels: red rust sand, green oil, blue plate steel; what is left is cracked salt; alpha wetness."""
    sand, oil, plate, wet = sat(sand), sat(oil), sat(plate), sat(wet)
    self.wet = wet
    sp = np.stack([sand * (1 - oil) * (1 - plate), oil * (1 - plate * 0.5), plate * (1 - oil * 0.5), wet], -1)
    tot = sp[..., :3].sum(-1)
    sp[..., :3] /= np.maximum(tot, 1.0)[..., None]
    self.sp = sat(sp)
    print('%s splat: sand %.2f, oil %.2f, plate %.2f, salt %.2f, water %.3f of the arena' % (self.key, float(sp[..., 0].mean()), float(sp[..., 1].mean()),
                                                                                               float(sp[..., 2].mean()), float(1 - sp[..., :3].sum(-1).mean()), float((wet > 0.4).mean())))


Flats.splat_w02 = splat_w02

if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w02_salt_pan', salt_pan), ('w02_wreck_row', wreck_row), ('w02_crusher_yard', crusher_yard), ('w02_magnet_field', magnet_field),
                    ('w02_dune_bowl', dune_bowl), ('w02_tanker_graveyard', tanker_graveyard)):
        if ONLY is None or key in ONLY:
            fn()
