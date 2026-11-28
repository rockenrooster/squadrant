"""Pack A12, world 9, The Brood Deep: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w09.py [--only w09_egg_hall] [--no-ground]

Writes assets/tex/w09_albedo_0..3.png, w09_nrh_0..3.png (0 resin, 1 membrane, 2 chitin plate, 3 acid pool), w09_gobo.png
(the membrane's veins: the hive's light comes through its walls), assets/arena/w09_<name>.json + _splat.png, and
captures/fable/a12_ground.png and a12_arena_<name>.png. The splat's channels: red membrane ("membrane"), green chitin plate
("chitin"), blue acid ("acid"), what is left resin; alpha (wetness) high everywhere, highest on the membrane and the acid.

Inside the hive (CONTENT 1): no sky. The light is a wet red glow through the membrane overhead (look.json's world 9 `sun`,
the veins its gobo) that beats with the heart (ambient.pulseSeconds), the pink-red glow sacs on the walls and the lime light
of the acid, carried by fixed lights. The fauna are wine-red chitin with bone-tan plates and amber eyes: amber is never the
hive's own light, so an amber point is always an enemy. Nothing over about 3 m stands in or on the camera's side of the
play area. The sphincter doors (`rhythm-door`) close on the beat; their blockers carry "door" and are left out of the
pocket and reach checks (those are for the ground with every door open).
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
SAC, ACIDL, LAMPL = '#FF4A6A', '#B8FF3A', '#FFF0C8'       # the hive's glow sacs, the acid's light, the bioluminescent lamps (BLACKOUT)
SAC_S, ACID_S, LAMP_S = 3.2, 2.4, 3.6
BEAT = 1.2                                                 # look.json world 9 ambient.pulseSeconds: the doors keep to it
TINT = {'w09_fold': ((120, 30, 40), 1.4), 'w09_spines': ((70, 46, 34), 0.9), 'w09_eggs': ((226, 196, 150), 0.6), 'w09_mound': ((232, 204, 160), 1.6),
        'w09_sac': ((255, 74, 106), 0.45), 'w09_lamp': ((255, 240, 200), 0.3), 'w09_pillar': ((160, 96, 34), 1.1), 'w09_stump': ((160, 96, 34), 1.1),
        'w09_cocoon': ((214, 190, 150), 0.7), 'w09_carcass': ((150, 60, 60), 0.8), 'w09_strand': ((170, 100, 36), 0.2), 'w09_burrow': ((40, 10, 15), 0.6),
        'w09_rib': ((70, 46, 34), 0.5), 'w09_bones': ((222, 212, 192), 0.5), 'w09_bed': ((200, 150, 100), 1.8), 'w09_plate': ((60, 44, 34), 0.9)}
for k_ in ('w09_pit', 'w09_door', 'w09_door_s', 'w09_ring', 'w09_wall', 'w09_wall_s'):
    TINT[k_] = ((0, 0, 0), 0)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def mix(alb, col, t):
    return alb * (1 - t[..., None]) + hexc(col)[None, None, :] * t[..., None]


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
    big, mid, fine = fbm(N, 1.9, 461, lo=2), fbm(N, 1.3, 462, lo=8), fbm(N, 0.7, 463, lo=40)
    # 0 resin: amber poured in layers: flow lines bent round what it swallowed, bubbles caught in it, grit sunk in it
    warp = fbm(N, 1.6, 464, lo=2)
    flow = 0.5 + 0.5 * np.sin(yy / N * 2 * np.pi * 6 + warp * 9.0)
    d1, _, i1 = cells(N, 80, 465)
    bub = sat(1.0 - d1 / 5.0) * (i1 % 3 == 0)
    grit = sat((fine - 0.8) * 8) * 0.5
    alb = lerp3(hexc('#4A2610'), hexc('#8E4C18'), sat(0.2 + 0.45 * flow * mid + 0.35 * big))
    alb = mix(mix(alb, '#E0982E', bub * 0.55), '#26140A', grit)
    mats.append(alb)
    save_material(9, 0, alb, sat(0.45 + 0.25 * flow * big - 0.3 * bub), sat(0.2 + 0.1 * fine + 0.3 * grit), 0.02)
    # 1 membrane: wet red flesh with a net of veins over it, two sizes, and a fold now and then
    _, gA, _ = cells(N, 14, 471)
    _, gB, _ = cells(N, 48, 472)
    w2 = fbm(N, 1.4, 473, lo=3)
    vein = sat(1.0 - gA / (2.0 + 3.0 * w2)) * 0.9 + sat(1.0 - gB / (1.2 + 1.5 * w2)) * 0.5
    fold = sat((big - 0.55) * 3)
    pore = sat((fine - 0.84) * 10) * 0.35
    alb = lerp3(hexc('#4C0C18'), hexc('#8C2232'), sat(0.3 + 0.5 * mid + 0.2 * fold))
    alb = mix(mix(alb, '#2A0410', sat(vein) * 0.75), '#C8506A', pore)
    mats.append(alb)
    save_material(9, 1, alb, sat(0.4 + 0.3 * fold + 0.35 * vein), sat(0.26 + 0.1 * fine - 0.1 * vein), 0.05)
    # 2 chitin plate: overlapping plates, dark and glossy, each its own tone, worn pale at the edges, black seams
    dC, gC, iC = cells(N, 22, 481)
    seam = sat(1.0 - gC / 3.0)
    edge = sat(1.0 - gC / 14.0) * (1 - seam)
    tone = (iC % 7) / 7.0
    dome = sat(1.0 - dC / 60.0) * 0.25
    alb = lerp3(hexc('#1A100C'), hexc('#3C2818'), sat(0.3 + 0.4 * tone + 0.3 * mid))
    alb = mix(alb, '#7A5A3A', edge * 0.55) * (1 - seam[..., None] * 0.8)
    mats.append(alb)
    save_material(9, 2, alb, sat(0.55 + dome - 0.55 * seam + 0.1 * tone - 0.1 * edge), sat(0.28 + 0.2 * edge + 0.3 * seam), 0.04)
    # 3 acid: lime, a scum drifting on it, bubbles coming up through it
    scum = sat((fbm(N, 1.5, 491, lo=3) - 0.58) * 5)
    dD, _, iD = cells(N, 90, 492)
    bub = sat(1.0 - dD / 4.0) * (iD % 4 == 0)
    alb = lerp3(hexc('#5A7A0A'), hexc('#A8D020'), sat(0.35 + 0.45 * mid + 0.2 * big))
    alb = mix(mix(alb, '#C8C86A', scum * 0.5), '#E8FF8A', bub)
    mats.append(alb)
    save_material(9, 3, alb, sat(0.5 + 0.2 * scum + 0.3 * bub), sat(0.05 + 0.4 * scum), 0.01)
    # the gobo: the membrane's veins against the glow behind it
    _, gG, _ = cells(N, 16, 499)
    _, gH, _ = cells(N, 52, 498)
    wg = fbm(N, 1.4, 497, lo=3)
    v = sat(1.0 - gG / (3.0 + 4.0 * wg)) * 0.75 + sat(1.0 - gH / (1.5 + 2.0 * wg)) * 0.4
    g = sat(1.0 - v) * (0.75 + 0.25 * fbm(N, 1.6, 496, lo=2))
    Image.fromarray((g * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w09_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 5, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w09_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    sheet.paste(Image.fromarray((g * 255).astype(np.uint8)).convert('RGB'), (4 * N, 0))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a12_ground.png'))
    print('W09 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w09_')) // 1024))


class Hive(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, field=None):
        super().__init__(key, name, W, H, rx, ry, seed, field=field, world=9)
        self.tint = TINT
        self.weather = dict(kind='motes', density=0.8, color='#FFB08A')
        self.membrane = np.zeros((S, S), np.float32)
        self.chitin = np.zeros((S, S), np.float32)
        self.acid = np.zeros((S, S), np.float32)
        self.pits = np.zeros((S, S), np.float32)
        self.ndrop = 0

    # ---- ground
    def splat9(self):
        """Channels: red membrane, green chitin plate, blue acid; what is left resin; alpha the wet. A pit is membrane at
        its darkest and wettest (the deep), with its prop over it."""
        acid = sat(self.acid)
        pit = sat(self.pits)
        chitin = sat(self.chitin) * (1 - acid) * (1 - pit)
        membrane = sat(np.maximum(self.membrane, pit)) * (1 - acid) * (1 - chitin)
        wet = sat(0.4 + 0.18 * self.n[3] + 0.25 * membrane + 0.55 * acid + 0.6 * pit)
        self.sp = sat(np.stack([membrane, chitin, acid, wet], -1))
        self.wet = np.maximum(acid, pit)                       # (scatter keeps props out of what is wet)
        if float((acid > 0.5).mean()) > 0.0:
            self.base_hazards.append(dict(kind='acid', where='splat.acid > 0.5', damage=15, status='acid', heroesOnly=True,
                                          note='acid (CONTENT 1): 15 a second to a hero in it, and corroded (+15% damage taken) while in it and 5 s after; '
                                               'the brood is of the hive and walks it unhurt'))
        print('%s splat: membrane %.2f, chitin %.2f, acid %.3f, pits %.3f' % (self.key, float(membrane.mean()), float(chitin.mean()),
                                                                             float((acid > 0.5).mean()), float((pit > 0.5).mean())))

    def disc(self, name, x, y, r, soft=2.0, v=1.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((r - np.hypot(self.x - x, self.y - y)) * soft + 0.5)))

    def band(self, name, x0, y0, x1, y1, w, v=1.0, soft=2.0):
        a = getattr(self, name)
        setattr(self, name, np.maximum(a, v * sat((w - seg_dist(self.x, self.y, x0, y0, x1, y1)) * soft + 0.5)))

    def puddles(self, spots):
        """Acid drips: a pool where the ceiling weeps, its edge eaten ragged."""
        for x, y, r in spots:
            wob = (self.n[2] - 0.5) * 0.8
            self.acid = np.maximum(self.acid, sat((r + wob - np.hypot(self.x - x, self.y - y)) * 3 + 0.5))

    def light(self, x, y, color, z=1.6, strength=SAC_S, rng=7.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    # ---- things
    def sac(self, x, y, yaw=None, s=1.0):
        """A glow sac on a stalk at the wall: the hive's own light, pink-red."""
        self.prop('w09_sac', x, y, self.r.uniform(0, 6.28) if yaw is None else yaw, s)
        self.light(x, y, SAC, 1.4 * s, SAC_S, 7.5)

    def acid_light(self, x, y):
        self.light(x, y, ACIDL, 0.7, ACID_S, 7.0)

    def lamp(self, x, y):
        """A lamp of the hive's light worms in a resin cup (BLACKOUT's lamps): cold white-gold, 1.8 m."""
        self.prop('w09_lamp', x, y, 0.0, 1.0)
        self.circle(x, y, 0.3)
        self.light(x, y, LAMPL, 1.9, LAMP_S, 9.0)

    def round_(self, mesh, x, y, r, s=1.0, yaw=None, **extra):
        self.prop(mesh, x, y, self.r.uniform(0, 6.28) if yaw is None else yaw, s)
        self.circle(x, y, r * s, **extra)

    def boxprop(self, mesh, x, y, w, d, yaw=0.0, s=1.0):
        self.prop(mesh, x, y, yaw, s)
        self.box(x, y, w, d, yaw)

    def door(self, x, y, w, d, yaw, every, closed, phase, mesh='w09_door'):
        """A sphincter door: a box of flesh across a way that closes for `closed` of every `every` seconds, on the beat; a
        hero in it as it shuts is pushed out and takes 10. Its blocker is the one whose middle is (x, y)."""
        self.box(x, y, w, d, yaw, door=True)
        self.prop(mesh, x, y, yaw, d / 11.0 if mesh == 'w09_door' else 1.0)          # (The Throat's: its mesh is 11 m long)
        self.hazards.append(dict(kind='rhythm-door', x=round(x, 2), y=round(y, 2), w=round(w, 2), d=round(d, 2), everySeconds=every, onSeconds=closed,
                                 warnSeconds=0.6, damage=10, phaseSeconds=round(phase % every, 2),
                                 note='a sphincter on the heart\'s beat: closed %.1f s of every %.1f; it twitches 0.6 s before it shuts' % (closed, every)))

    def dropegg(self, every=22.0, phase=0.0, where=None):
        h = dict(kind='drop-egg', everySeconds=every, warnSeconds=1.5, radius=1.3, damage=15, lastsSeconds=5.0, count=2, phaseSeconds=round(phase % every, 1),
                 note='the roof lets an egg go over a hero now and then: a red disc 1.5 s, 15 under it; left whole it hatches two Skitters 5 s later')
        if where:
            h['where'] = where
        self.hazards.append(h)
        self.ndrop += 1

    def cocoon(self, x, y, s=1.0):
        """A cocoon hung from the roof (The Larder): cover until it is shot open; half hold scrap, half hold teeth."""
        self.prop('w09_cocoon', x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, 0.7 * s)
        self.hazards.append(dict(kind='breakable-wall', x=round(x, 2), y=round(y, 2), radius=round(0.7 * s, 2), health=90, mesh='w09_cocoon',
                                 holds=dict(scrap=30, teeth=2, teethShare=0.5, kind='hatchling'),
                                 note='shot to nothing it splits: 30 scrap, or (half of them) two Skitters that were waiting in it'))

    def pit(self, x, y, r):
        """A hole into the deep (The Lattice): feet stop at its lip, shots fly over (a low blocker)."""
        self.circle(x, y, r, low=True)
        self.prop('w09_pit', x, y, self.r.uniform(0, 6.28), r)
        self.pits = np.maximum(self.pits, sat((r - 0.2 - np.hypot(self.x - x, self.y - y)) * 2.5 + 0.5))
        self.membrane = np.maximum(self.membrane, sat((r + 1.2 - np.hypot(self.x - x, self.y - y)) * 1.5))

    def rim9(self, folds=7, spines=8, eggs=26, strands=14, ok=None):
        """The hive's wall round the floor: membrane folds and chitin spines (blockers), eggs laid along it, resin strands
        hanging on the far side."""
        far = lambda x, y: y > 6.0 and (ok is None or ok(x, y))
        self.scatter('w09_fold', folds, 1.06, 2.2, 0.9, 1.2, block=1.4, ok=ok)
        self.scatter('w09_spines', spines, 1.03, 2.0, 0.8, 1.3, block=0.9, ok=ok)
        self.scatter('w09_eggs', eggs, 0.92, 1.8, 0.7, 1.3, ok=ok)
        self.scatter('w09_strand', strands, 0.95, 1.6, 0.8, 1.3, ok=far)
        self.scatter('w09_bones', 6, 0.5, 1.0, 0.7, 1.1, ok=ok)

    def _free(self, r):
        """The ground with every sphincter open: a door's blocker is not a wall for the pocket and reach checks."""
        keep = self.blockers
        self.blockers = [b for b in keep if not b.get('door')]
        try:
            return super()._free(r)
        finally:
            self.blockers = keep

    def finish(self, **kw):
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w09_burrow', q['x'], q['y'], self.r.uniform(0, 6.28), 1.0)
        self.save(**kw)


def sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ The Throat: a tunnel that squeezes on the pulse
def the_throat():
    A = Hive('w09_the_throat', 'The Throat', 84, 32, 39, 12.5, 1001)
    A.pod = dict(x=-31.0, y=0.0, yaw=0.0)
    A.membrane = sat(0.45 + 0.9 * (A.n[0] - 0.5)) + sat((A.o - 0.7) * 3)                          # flesh, resin where it pooled
    for rx in (-32, -25, -11, -4, 4, 11, 25, 32):                                                  # the rings of the gullet: chitin ribs across the floor
        A.band('chitin', rx, -14, rx, 14, 0.55)
    A.puddles([(-22.0, -6.5, 1.3), (-7.5, 7.0, 1.1), (8.0, -7.0, 1.4), (22.5, 6.5, 1.2), (30.0, -5.0, 1.0)])
    A.splat9()
    sph = (-18.0, 0.0, 18.0)
    for k, sx in enumerate(sph):                                                                   # three sphincters, a wave down the gullet: each a beat after the last
        top = 12.5 * math.sqrt(max(0.0, 1 - (sx / 39.0) ** 2)) + 1.2
        h = top - 1.6
        for sy in (1, -1):
            A.door(sx, sy * (1.6 + h / 2), 1.6, h, 0.0, every=5 * BEAT, closed=2 * BEAT, phase=k * BEAT)
            A.prop('w09_ring', sx, sy * (top - 0.4), 0.0 if sy > 0 else math.pi, 1.0)
    for k, (sx, sy) in enumerate(((-35, 9.5), (-27, -10.5), (-13, 11.5), (-5, -12.2), (6, 12.2), (13, -11.5), (27, 10.5), (35, -9.0))):
        A.sac(sx, sy * 1.05)
    for ax, ay, r in ((-22.0, -6.5, 1.3), (8.0, -7.0, 1.4), (22.5, 6.5, 1.2)):
        A.acid_light(ax, ay)
    lamps = [[-26.0, 3.0], [-11.0, -3.5], [-4.0, 4.0], [7.0, -3.0], [14.0, 4.0], [28.0, -2.0]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    for bx in (-33, -25, -15, -5, 5, 15, 25, 33):
        yl = 12.5 * math.sqrt(max(0.0, 1 - (bx / 39.0) ** 2)) - 2.2
        A.spawn('burrow', bx, yl)
        A.spawn('burrow', bx, -yl)
    A.spawn('edge', -40.0, 0.0, quadrant=False)
    A.spawn('edge', 40.0, 0.0, quadrant=False)
    A.dropegg(22.0, 4.0)
    ribs = lambda x, y: min(abs(x - s_) for s_ in sph) > 3.0
    A.scatter('w09_rib', 14, 1.0, 1.25, 0.9, 1.1, ok=ribs)
    A.scatter('w09_fold', 10, 1.02, 1.6, 0.9, 1.2, block=1.4, ok=ribs)
    A.scatter('w09_eggs', 16, 0.9, 1.4, 0.7, 1.2, ok=ribs)
    A.scatter('w09_spines', 4, 0.2, 0.75, 0.8, 1.0, block=0.9, pad=2.0, ok=lambda x, y: ribs(x, y) and abs(x) < 34)
    A.scatter('w09_strand', 10, 0.9, 1.4, 0.8, 1.2, ok=lambda x, y: y > 4)
    sites(A, [-21.0, -2.0], nests=[[-30, -5], [-6, 2], [8, 3], [30, 0]], crates=[[-24, 0], [-5, -4], [6, 4], [25, 2]],
          haul=[[30, 0], [20, 3.5], [10, -3], [0, 3], [-10, -2.5], [-20, 1.5], [-30, 0]], hunt=[[-35, 3], [30, -3], [0, 9], [0, -9]],
          podReturn=[[-5, -3], [22, 3.5], [30, 0]], lamps=lamps, rush=dict(start=[-31, 0], end=[31, 0], gates=[[-9, 0], [9, 0], [24, 0]]))
    A.finish(edge_r=1.3)


# ------------------------------------------------------------------ Egg Hall: clusters on every wall
def egg_hall():
    A = Hive('w09_egg_hall', 'Egg Hall', 64, 48, 25, 18, 1011)
    A.pod = dict(x=-4.0, y=-3.0, yaw=0.0)
    rr = np.hypot(A.x / 1.3, A.y)
    A.chitin = sat((11.0 - rr) * 1.2) * sat((A.n[1] - 0.25) * 4)                                   # the hall's plated floor
    A.membrane = sat((A.o - 0.72) * 4) + sat((A.n[0] - 0.7) * 4) * 0.8                             # flesh up the walls
    A.puddles([(-9.0, 9.5, 1.1), (11.0, -10.0, 1.2), (19.0, 3.0, 1.0), (-20.0, -3.5, 1.0)])
    A.splat9()
    nests = [[-15.0, 8.0], [15.0, 8.0], [16.0, -8.0], [-15.0, -8.0]]
    for nx, ny in nests:                                                                          # the four great clutches: NEST's
        A.round_('w09_mound', nx, ny, 1.6, 1.0, yaw=math.atan2(-ny, -nx))
    for px, py in ((-7.5, 6.5), (7.5, 6.5)):
        A.round_('w09_pillar', px, py, 1.1, 1.0)                                                  # columns of resin to the roof: the far side only
    for px, py in ((-8.0, -6.5), (8.0, -6.0)):
        A.round_('w09_stump', px, py, 1.1, 1.0)                                                   # ... on the near side they are stumps
    for k, (sx, sy) in enumerate(((-23, 6), (-12, 15.5), (0, 17.6), (12, 15.5), (23, 6.5), (23.5, -6), (11, -16), (-11, -16), (-23.5, -6.5))):
        A.sac(sx, sy)
    for ax, ay in ((-9.0, 9.5), (11.0, -10.0)):
        A.acid_light(ax, ay)
    lamps = [[-12.0, 0.5], [-4.0, 10.5], [5.0, 10.0], [12.0, 0.0], [4.0, -10.5], [-6.0, -11.0]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    for k in range(2):
        A.dropegg(22.0, 3.0 + k * 11.0)
    A.rim9(folds=6, spines=6, eggs=40, strands=14)
    A.scatter('w09_spines', 5, 0.15, 0.7, 0.8, 1.1, block=0.9, pad=2.2)
    A.scatter('w09_eggs', 10, 0.5, 0.9, 0.6, 1.0)
    sites(A, [1.0, -1.5], nests=nests, crates=[[-9, -1], [9, 1], [10, -10], [-10, 11]],
          haul=[[22, 0], [12, -2], [4, -4], [-4, -3]], hunt=[[-21, 7], [21, 8], [20, -9], [-20, -9]], podReturn=[[5, 3], [0, -9], [-14, 1]], lamps=lamps)
    A.finish(edge_r=1.3)


# ------------------------------------------------------------------ Acid Baths: islands in acid
def acid_baths():
    A = Hive('w09_acid_baths', 'Acid Baths', 64, 48, 25, 18, 1021)
    A.pod = dict(x=-3.0, y=-2.5, yaw=0.0)
    isles = [(0.0, 0.0, 7.5), (-14.0, 7.5, 4.5), (14.0, 7.5, 4.5), (-14.0, -7.5, 4.5), (14.0, -7.5, 4.5), (-21.5, 0.0, 3.0), (21.5, 0.0, 3.0)]
    ways = [((0, 0), (-14, 7.5)), ((0, 0), (14, 7.5)), ((0, 0), (-14, -7.5)), ((0, 0), (14, -7.5)), ((-14, 7.5), (-21.5, 0)), ((-14, -7.5), (-21.5, 0)),
            ((14, 7.5), (21.5, 0)), ((14, -7.5), (21.5, 0)), ((-14, 7.5), (-11, 17)), ((14, 7.5), (11, 17)), ((-14, -7.5), (-11, -17)), ((14, -7.5), (11, -17)),
            ((-21.5, 0), (-26, 0)), ((21.5, 0), (26, 0))]
    land = np.zeros((S, S), np.float32)
    wob = (A.n[2] - 0.5) * 1.2
    for ix, iy, r in isles:
        land = np.maximum(land, sat((r + wob - np.hypot(A.x - ix, A.y - iy)) * 2 + 0.5))
    walk = np.zeros((S, S), np.float32)
    for (x0, y0), (x1, y1) in ways:                                                                # the causeways: resin poured over chitin, 2.6 m
        walk = np.maximum(walk, sat((1.3 - seg_dist(A.x, A.y, x0, y0, x1, y1)) * 3 + 0.5))
    shore = sat((A.o - 0.84) * 14)
    dry = np.maximum(np.maximum(land, walk), shore)
    A.acid = sat((1.0 - dry) * 3)
    A.chitin = land * sat((A.n[1] - 0.2) * 3) * (1 - walk)
    A.membrane = shore * sat((A.o - 0.95) * 4) + land * sat((A.n[0] - 0.72) * 5)
    A.splat9()
    for cx, cy, yaw in ((-3.0, 3.5, 0.2), (4.0, -3.5, 1.4), (4.5, 3.0, 2.6)):                      # low chitin plates on the middle island: cover
        A.boxprop('w09_plate', cx, cy, 1.8, 0.7, yaw)
    for ix, iy, r in isles[1:5]:
        A.round_('w09_spines', ix + (1.2 if ix > 0 else -1.2), iy + (1.0 if iy > 0 else -1.0), 0.9, 0.9)
    for ax, ay in ((-7.0, 8.0), (7.0, 8.5), (-7.5, -8.0), (7.0, -8.5), (-19.0, 8.5), (19.0, -8.5), (0.0, 12.5), (0.0, -12.5)):
        A.acid_light(ax, ay)
    for sx, sy in ((-24.5, 5.5), (-16, 16.5), (16, 16.5), (24.5, -5.5), (14.5, -16.5), (-14.5, -16.5)):
        A.sac(sx, sy)
    A.burrow_ring(12, 24.0, 17.0)
    A.edges()
    A.dropegg(22.0, 6.0)
    A.rim9(folds=6, spines=6, eggs=20, strands=10, ok=lambda x, y: A.field(x, y) > 1.0)
    A.scatter('w09_bones', 5, 0.86, 1.0, 0.7, 1.0)
    sites(A, [1.5, 0.5], nests=[[-14, 7.5], [14, 7.5], [14, -7.5], [-14, -7.5]], crates=[[-14, 8], [14, 7], [14, -8], [-21.5, 0], [21.5, 0]],
          haul=[[21.5, 0], [14, -7.5], [0, 0], [-3, -2]], hunt=[[-21.5, 0], [21.5, 0], [14, -7.5], [-14, 7.5]], podReturn=[[14, 7.5], [-14, -7.5], [0, 0]],
          islands=[[ix, iy, r] for ix, iy, r in isles])
    A.finish(edge_r=1.3)


# ------------------------------------------------------------------ The Lattice: resin bridges over the deep
def the_lattice():
    A = Hive('w09_the_lattice', 'The Lattice', 64, 48, 25, 18, 1031)
    A.pod = dict(x=-3.0, y=-1.0, yaw=0.0)
    pits = [(0.0, 9.5, 3.2), (0.0, -9.5, 3.2), (-8.5, 4.6, 2.8), (8.5, 4.6, 2.8), (-8.5, -4.6, 2.8), (8.5, -4.6, 2.8), (-17.0, 0.0, 3.2), (17.0, 0.0, 3.2),
            (-15.5, 10.0, 2.4), (15.5, 10.0, 2.4), (-15.5, -10.0, 2.4), (15.5, -10.0, 2.4)]
    for px, py, r in pits:
        A.pit(px, py, r)
    near = np.full((S, S), 99.0, np.float32)
    for px, py, r in pits:
        near = np.minimum(near, np.hypot(A.x - px, A.y - py) - r)
    A.chitin = sat((near - 1.6) * 1.2) * sat((A.n[1] - 0.3) * 3)                                    # plates where the walks are wide; resin on the bridges
    A.membrane = np.maximum(A.membrane, sat((A.o - 0.8) * 4))
    A.splat9()
    for k, (sx, sy) in enumerate(((-23, 6.5), (-8, 16.5), (8, 16.5), (23, 6.5), (23.5, -6.5), (8, -16.8), (-8, -16.8), (-23.5, -6.5))):
        A.sac(sx, sy)
    lamps = [[-4.0, 4.0], [4.0, -4.0], [-12.5, 6.5], [12.5, 6.5], [12.5, -6.5], [-12.5, -6.5]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    A.burrow_ring(12, 23.5, 16.6, phase=0.0)
    A.edges()
    A.dropegg(22.0, 5.0)
    A.rim9(folds=7, spines=7, eggs=24, strands=12)
    sites(A, [1.5, 0.5], nests=[[-12.5, 0], [12.5, 0], [0, 15], [0, -15]], crates=[[-4, 7], [4, -7], [-12, -6.5], [12, 6.5]],
          haul=[[22, 0], [12.5, 6.5], [4, 2.5], [-3, -1]], hunt=[[-21, 7], [21, 7], [20, -8], [-20, -8]], podReturn=[[4, 2], [0, -4.5], [-12.5, 6.5]],
          lamps=lamps, pits=[[px, py, r] for px, py, r in pits])
    A.finish(edge_r=1.3)


# ------------------------------------------------------------------ Royal Antechamber: round, four doors (the Queen-Regent's)
def royal_antechamber():
    A = Hive('w09_royal_antechamber', 'Royal Antechamber', 60, 52, 23, 20, 1041)
    A.pod = dict(x=-3.0, y=-2.5, yaw=0.0)
    hall = np.hypot(A.x, A.y)
    A.chitin = sat((8.5 - hall) * 1.5) * sat((A.n[1] - 0.2) * 3)                                    # the hall's plated floor
    A.membrane = sat((hall - 9.0) * 0.8) * sat((A.n[0] - 0.35) * 3) + sat((A.o - 0.8) * 4)          # flesh in the chambers
    A.splat9()
    R_, T = 9.5, 1.2
    side = 2 * R_ * math.tan(math.pi / 8)
    for k in range(8):                                                                             # the hall's wall, an octagon; a door in each of its four square sides
        th = k * math.pi / 4
        cx, cy, tang = R_ * math.cos(th), R_ * math.sin(th), th + math.pi / 2
        if k % 2:
            A.boxprop('w09_wall', cx, cy, side + 0.3, T, tang)
        else:
            for sgn in (1, -1):
                ox, oy = cx + math.cos(tang) * sgn * 2.85, cy + math.sin(tang) * sgn * 2.85
                A.boxprop('w09_wall_s', ox, oy, 2.2, T, tang)
            A.door(cx, cy, 3.5, 1.0, tang, every=6 * BEAT, closed=3 * BEAT, phase=(0.0 if k in (2, 6) else 3 * BEAT), mesh='w09_door_s')
    for k in range(4):                                                                             # the walls between the chambers, out to the corners
        th = math.pi / 4 + k * math.pi / 2
        A.box(23.0 * math.cos(th), 23.0 * math.sin(th), 26.0, T, th)
        for rr_ in (14.1, 22.3, 30.5):
            A.prop('w09_wall', rr_ * math.cos(th), rr_ * math.sin(th), th, 1.0)
    chambers = [[0.0, 15.0], [17.5, 0.0], [0.0, -15.0], [-17.5, 0.0]]
    for cx, cy in chambers:
        A.prop('w09_bed', cx, cy, math.atan2(-cy, -cx), 1.0)                                       # her laying beds: flat, no blocker
    for sx, sy in ((-5, 19), (5, 19), (22, 4), (22, -4), (5, -19), (-5, -19), (-22, -4), (-22, 4)):   # two sacs on each chamber's far wall
        A.sac(sx, sy)
    for k in range(8):                                                                             # the hall's own, on its wall
        if k % 2:
            th = k * math.pi / 4
            A.sac(8.4 * math.cos(th), 8.4 * math.sin(th))
    lamps = [[-5.0, 4.0], [5.0, -4.0], [-5.0, 14.5], [15.0, 4.5], [5.0, -14.5], [-15.0, -4.5]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    ell = lambda th: 1.0 / math.sqrt((math.cos(th) / 23.0) ** 2 + (math.sin(th) / 20.0) ** 2)
    for cx, cy in chambers:                                                                        # three burrows a chamber, toward its far wall
        th = math.atan2(cy, cx)
        for da in (-0.42, 0.0, 0.42):
            A.spawn('burrow', 0.8 * ell(th + da) * math.cos(th + da), 0.8 * ell(th + da) * math.sin(th + da))
    A.edges()
    A.dropegg(22.0, 8.0)
    A.rim9(folds=8, spines=4, eggs=30, strands=10, ok=lambda x, y: A.field(x, y) > 1.0)
    A.scatter('w09_eggs', 16, 0.55, 0.95, 0.6, 1.0, ok=lambda x, y: math.hypot(x, y) > 11.5)
    sites(A, [1.5, 1.0], nests=[[c[0] * 0.85, c[1] * 0.85] for c in chambers], crates=[[-5, 5], [5, -5], [13, 6], [-13, -6]],
          haul=[[17, 0], [10, 0], [3, 1], [-3, -2]], hunt=[[0, 15], [17, 0], [0, -15], [-17, 0]], podReturn=[[4, 3], [-4, 4], [3, -5]],
          lamps=lamps, boss=dict(at=chambers[0], chambers=chambers))
    A.finish(edge_r=1.3)


# ------------------------------------------------------------------ The Larder: hanging cocoons, cover that may hold scrap or teeth
def the_larder():
    A = Hive('w09_the_larder', 'The Larder', 64, 48, 25, 18, 1051)
    A.pod = dict(x=-2.0, y=-1.0, yaw=0.0)
    A.chitin = sat((0.8 - A.o) * 3) * sat((A.n[1] - 0.3) * 3)                                       # the larder's plated floor
    A.membrane = sat((A.o - 0.7) * 4) + sat((A.n[0] - 0.75) * 5) * 0.7
    A.puddles([(-12.0, 11.0, 1.0), (13.0, -11.5, 1.1), (21.0, 4.0, 0.9)])
    A.splat9()
    spots = [(-18.0, 6.0), (-12.0, -2.0), (-9.0, 7.5), (-17.0, -8.0), (-6.0, -8.5), (-2.0, 5.5), (5.0, 9.0), (3.5, -6.0), (9.0, 1.5), (13.0, 8.5),
             (11.5, -7.5), (18.0, -1.5), (19.0, 9.0), (-21.0, -1.0)]
    for k, (cx, cy) in enumerate(spots):
        A.cocoon(cx + A.r.uniform(-0.6, 0.6), cy + A.r.uniform(-0.5, 0.5), 1.0 if k % 3 else 1.15)
    for k, (sx, sy) in enumerate(((-23, 6), (-12, 15.5), (0, 17.6), (12, 15.5), (23, 6.5), (23.5, -6), (11, -16), (-11, -16), (-23.5, -6.5))):
        A.sac(sx, sy)
    A.acid_light(-12.0, 11.0)
    A.acid_light(13.0, -11.5)
    lamps = [[-14.0, 2.0], [-5.0, 11.0], [7.0, 4.5], [15.0, 3.0], [7.0, -11.0], [-9.0, -4.0]]
    for lx, ly in lamps:
        A.lamp(lx, ly)
    A.burrow_ring(12, 22.4, 15.6)
    A.edges()
    A.dropegg(22.0, 7.0)
    A.rim9(folds=6, spines=6, eggs=18, strands=10)
    A.scatter('w09_carcass', 8, 1.0, 1.5, 0.8, 1.1, ok=lambda x, y: y > 4)                       # what the brood keeps: hung up on the far wall
    A.scatter('w09_bones', 8, 0.2, 0.95, 0.7, 1.1)
    sites(A, [0.5, 1.5], nests=[[-16, 4], [16, -3], [6, 12], [-8, -12]], crates=[[-15, 2], [-1, 9], [7, -4], [16, 5], [-9, -12]],
          haul=[[22, 0], [12, -2], [4, -1], [-2, -1]], hunt=[[-21, 7], [21, 8], [20, -9], [-20, -9]], podReturn=[[5, 3], [0, -9], [-14, 1]],
          lamps=lamps, cocoons=[[round(s[0], 1), round(s[1], 1)] for s in spots])
    A.finish(edge_r=1.3)


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w09_the_throat', the_throat), ('w09_egg_hall', egg_hall), ('w09_acid_baths', acid_baths), ('w09_the_lattice', the_lattice),
                    ('w09_royal_antechamber', royal_antechamber), ('w09_the_larder', the_larder)):
        if ONLY is None or key in ONLY:
            fn()
