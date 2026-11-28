"""Pack A8, world 5, Tidebreak Rig: its ground set, gobo and six arenas. Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_w05.py [--only w05_helipad] [--no-ground]

Writes assets/tex/w05_albedo_0..3.png, w05_nrh_0..3.png (0 deck plate, 1 rusted grating, 2 worn white paint, 3 the
sea), w05_gobo.png (plain white: no sun, no gobo), assets/arena/w05_<name>.json + _splat.png, and
captures/fable/a8_ground.png and a8_arena_<name>.png. The splat's channels: red grating ("rust"), green paint
("paint"), blue the sea ("water"), what is left deck plate; alpha is wetness (rain: 0.25 everywhere, 0.55 in the puddles; the sea 0.8).

A platform at night in a storm (look.json: sun 0 but for lightning, ambient #1A2836): an arena is what its floodlights
show, 24 fixed lights at most. Floodlights are cold white, the masts' beacons red, the buoys red to the left and green
to the right; the fauna's lantern yellow is theirs alone, so nothing of the rig's is yellow (the paint is white).
Nothing taller than about 3 m stands in or on the camera's side of the play area: the derricks, the crane and the
stacks stand out of the sea on the far side.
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
WHITE, RED, GREEN, WORK = '#CFE6FF', '#FF3A2A', '#3CFF9A', '#FFD9A8'
FLOOD_S, BEACON_S = 7.0, 3.0                          # a lamp's pool needs about 5 to show (worlds 3 and 4)
TINT = {'w05_crate': ((150, 120, 80), 0.9), 'w05_tank': ((140, 150, 160), 1.8), 'w05_winch': ((120, 130, 140), 1.1), 'w05_bollard': ((200, 200, 210), 0.45),
        'w05_pump': ((110, 140, 150), 1.5), 'w05_lamp': ((207, 230, 255), 0.5), 'w05_mast': ((255, 58, 42), 0.5), 'w05_hatch': ((40, 44, 50), 0.7),
        'w05_vent': ((230, 230, 240), 1.3), 'w05_barrel': ((170, 60, 50), 0.35), 'w05_buoy': ((60, 255, 154), 0.6), 'w05_derrick': ((90, 100, 110), 2.4),
        'w05_stack': ((90, 100, 110), 1.6), 'w05_crane': ((230, 120, 40), 2.6), 'w05_coil': ((190, 170, 120), 0.7)}
for k_ in ('w05_container', 'w05_pipe_run', 'w05_rail', 'w05_bulkhead', 'w05_bridge'):
    TINT[k_] = ((0, 0, 0), 0)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def ground():
    mats = []
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    # 0 deck plate: tread plate in 2 m sheets, welded seams, rust running from the seams
    big, mid = fbm(N, 2.0, 181), fbm(N, 1.3, 182, lo=6)
    u, v = (xx + yy) * (2 * math.pi / 16.0), (xx - yy) * (2 * math.pi / 16.0)
    tread = sat((np.cos(u) * 0.5 + 0.5) ** 6 * 1.4) * (np.sin(v * 0.5) > 0) + sat((np.cos(v) * 0.5 + 0.5) ** 6 * 1.4) * (np.sin(u * 0.5) > 0)
    tread = sat(tread)
    sx_, sy_ = np.abs((xx % 256) - 128), np.abs((yy % 256) - 128)
    seam = sat(1.0 - (128 - np.maximum(sx_, sy_)) / 3.0)
    rust = sat((mid - 0.58) * 5) * sat(0.4 + sat(1.0 - (128 - np.maximum(sx_, sy_)) / 40.0))
    alb = lerp3(hexc('#39444F'), hexc('#566470'), sat(0.25 + 0.5 * big + 0.25 * tread))
    alb = alb * (1 - 0.5 * seam[..., None])
    alb = alb * (1 - rust[..., None] * 0.7) + hexc('#6E4630')[None, None, :] * rust[..., None] * 0.7
    h = sat(0.45 + 0.35 * tread - 0.4 * seam + 0.05 * big)
    mats.append(alb)
    save_material(5, 0, alb, h, sat(0.38 + 0.3 * rust - 0.1 * tread), 0.02)
    # 1 rusted grating: bars 12.5 cm apart over the dark below, bearers every metre
    bar = np.maximum(sat(1.0 - np.abs((xx % 16) - 8) / 2.2), sat(1.0 - np.abs((yy % 32) - 16) / 2.0))
    bearer = sat(1.0 - np.abs((xx % 128) - 64) / 5.0)
    bar = np.maximum(bar, bearer)
    big = fbm(N, 1.6, 191, lo=3)
    alb = lerp3(hexc('#05090C'), hexc('#5A4A40'), bar) * (0.75 + 0.5 * big[..., None])
    alb = alb + hexc('#8A5230')[None, None, :] * (bar * sat((big - 0.55) * 4))[..., None] * 0.4
    mats.append(alb)
    save_material(5, 1, alb, sat(0.15 + 0.7 * bar), sat(0.55 + 0.25 * (1 - bar)), 0.05)
    # 2 worn white paint on the tread plate: the helipad's ring, the wave lanes' chevrons, the drop zones
    wear = sat((fbm(N, 1.4, 201, lo=5) - 0.42) * 5)
    alb = lerp3(hexc('#4A5660'), hexc('#C4CACD'), sat(0.25 + 0.75 * wear - 0.15 * tread))
    mats.append(alb)
    save_material(5, 2, alb, sat(0.5 + 0.3 * tread + 0.05 * wear), sat(0.5 - 0.15 * wear), 0.02)
    # 3 the sea: black water, foam in torn lines
    big, mid = fbm(N, 1.7, 211, lo=4), fbm(N, 1.2, 212, lo=6)
    foam = sat((1.0 - np.abs(mid - 0.5) * 9.0)) * sat((big - 0.45) * 4)
    alb = lerp3(hexc('#050B10'), hexc('#0E222A'), big)
    alb = alb * (1 - foam[..., None] * 0.6) + hexc('#9FB6BA')[None, None, :] * foam[..., None] * 0.6
    mats.append(alb)
    save_material(5, 3, alb, sat(0.3 + 0.4 * big + 0.2 * foam), sat(0.06 + 0.5 * foam), 0.12)
    Image.new('L', (N, N), 255).save(os.path.join(TEX, 'w05_gobo.png'), optimize=True)
    sheet = Image.new('RGB', (N * 4, N * 2))
    for k in range(4):
        sheet.paste(Image.fromarray((sat(mats[k]) * 255).astype(np.uint8)), (k * N, 0))
        sheet.paste(Image.open(os.path.join(TEX, 'w05_nrh_%d.png' % k)).convert('RGB'), (k * N, N))
    os.makedirs(CAP, exist_ok=True)
    sheet.save(os.path.join(CAP, 'a8_ground.png'))
    print('W05 ground set: %d KB' % (sum(os.path.getsize(os.path.join(TEX, f)) for f in os.listdir(TEX) if f.startswith('w05_')) // 1024))


class Rig(Arena):
    def __init__(self, key, name, W, H, rx, ry, seed, indoors=False):
        super().__init__(key, name, W, H, rx, ry, seed, world=5)
        self.tint = TINT
        self.indoors = indoors
        self.weather = dict(kind='rain', density=0.5 if indoors else 1.5, color='#BFD4E6')
        self.base_hazards = [dict(kind='dark', name='the night', viewMetres=0, note='no sun: floodlights, the lamp each hero carries, the guns and the lightning')]
        if not indoors:
            self.base_hazards.append(dict(kind='edge', where='outside the bounds', damage=30, note='an open edge: a hero shoved or dashed over it takes 30 and is put back at the edge (CONTENT 1)'))
        self.masts, self.lanes = [], []
        self.paint = np.zeros((S, S), np.float32)
        self.grate = np.zeros((S, S), np.float32)

    # ---- ground
    def splat5(self, sea=None):
        """Channels: red grating, green paint, blue the sea; what is left is deck plate; alpha wetness."""
        if sea is None:
            sea = np.zeros((S, S), np.float32) if self.indoors else sat((self.o - 1.2) * 10)
        sea = sat(sea)
        paint, grate = sat(self.paint) * (1 - sea), sat(self.grate) * (1 - sea)
        grate = grate * (1 - paint)
        wet = sat(0.25 + 0.3 * sat((self.n[2] - 0.5) * 5)) if not self.indoors else sat(0.1 + 0.2 * sat((self.n[2] - 0.6) * 5))
        self.sea = sea
        self.sp = sat(np.stack([grate, paint, sea, np.maximum(wet * (1 - sea), sea * 0.8)], -1))
        print('%s splat: grating %.2f, paint %.2f, sea %.2f' % (self.key, float(grate.mean()), float(paint.mean()), float(sea.mean())))

    def stripe(self, x0, y0, x1, y1, w):
        self.paint = np.maximum(self.paint, sat((w / 2 - seg_dist(self.x, self.y, x0, y0, x1, y1)) * 4 + 0.5))

    def grate_box(self, x, y, w, d):
        self.grate = np.maximum(self.grate, sat((w / 2 - np.abs(self.x - x)) * 4 + 0.5) * sat((d / 2 - np.abs(self.y - y)) * 4 + 0.5))

    def grate_disc(self, x, y, r):
        self.grate = np.maximum(self.grate, sat((r - np.hypot(self.x - x, self.y - y)) * 4 + 0.5))

    def lane(self, x, w=5.0, damage=15, push=6.0, phase=0.0):
        """A wave lane: the sea comes over the near rail and runs up the deck along a strip marked with chevrons."""
        for sx in (-1, 1):
            self.stripe(x + sx * w / 2, -self.H / 2, x + sx * w / 2, self.H / 2, 0.3)
        for cy in np.arange(-self.ry + 2, self.ry - 1, 4.0):
            self.stripe(x - w / 2 + 0.4, cy - 1.0, x, cy, 0.35)
            self.stripe(x + w / 2 - 0.4, cy - 1.0, x, cy, 0.35)
        self.lanes.append(dict(x=x, w=w))
        self.hazards.append(dict(kind='wave-lane', x=x, y=0.0, w=w, d=self.H, everySeconds=15, warnSeconds=2.0, lastsSeconds=1.6, damage=damage, pushMetres=push,
                                 direction=[0, 1], phaseSeconds=phase, note='a wave up the lane from the near side: a push and 15 damage to everything in it (CONTENT 1)'))

    # ---- things
    def glow(self, x, y, color=WHITE, z=3.0, strength=FLOOD_S, rng=12.0):
        if len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=z, color=color, strength=strength, range=rng))

    def flood(self, x, y, color=WHITE):
        self.prop('w05_lamp', x, y, math.atan2(-y, -x), 1.0)
        self.circle(x, y, 0.4)
        self.glow(x, y, color)

    def mast(self, x, y):
        """A lightning mast, 3 m: the tallest thing on the deck, so the lightning takes it (and whoever stands by it)."""
        self.prop('w05_mast', x, y, 0.0, 1.0)
        self.circle(x, y, 0.4)
        self.glow(x, y, RED, 3.0, BEACON_S, 5.0)
        self.masts.append([round(x, 1), round(y, 1)])

    def container(self, x, y, yaw=0.0):
        self.prop('w05_container', x, y, yaw, 1.0)
        self.box(x, y, 6.2, 2.6, yaw)

    def crate(self, x, y, s=1.0):
        self.prop('w05_crate', x, y, self.r.uniform(-0.3, 0.3), s)
        self.box(x, y, 1.8 * s, 1.8 * s)

    def pipe(self, x, y, yaw=0.0):
        self.prop('w05_pipe_run', x, y, yaw, 1.0)
        self.box(x, y, 8.0, 1.4, yaw)

    def round_(self, mesh, x, y, r, s=1.0):
        self.prop(mesh, x, y, self.r.uniform(0, 6.28), s)
        self.circle(x, y, r * s)

    def hatches(self):
        for q in self.spawners:
            if q['kind'] == 'burrow':
                self.prop('w05_hatch', q['x'], q['y'], self.r.uniform(0, 6.28), 1.0)       # what comes up through the deck comes up here

    def rails(self, at=1.1, skip=None):
        per = math.pi * (3 * (self.rx + self.ry) - math.sqrt((3 * self.rx + self.ry) * (self.rx + 3 * self.ry))) * at
        n = int(per / 4.15)
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = self.rx * at * math.cos(a), self.ry * at * math.sin(a)
            if any(q['kind'] == 'edge' and math.hypot(x - q['x'], y - q['y']) < 5.0 for q in self.spawners) or (skip and skip(x, y)):
                continue
            self.prop('w05_rail', x, y, math.atan2(self.ry * math.cos(a), -self.rx * math.sin(a)), 1.0)

    def rim5(self, derricks=2, stacks=2, buoys=6, crane=None):
        far = lambda x, y: y > 5.0
        n0 = len(self.props)
        if crane:
            self.prop('w05_crane', crane[0], crane[1], crane[2], 1.0)
        self.scatter('w05_derrick', derricks, 1.75, 2.5, 0.9, 1.1, ok=far, wet_ok=True, pad=3.0)
        self.scatter('w05_stack', stacks, 1.6, 2.4, 0.9, 1.2, ok=far, wet_ok=True, pad=2.0)
        for p in self.props[n0:]:
            self.glow(p['x'], p['y'] - 1.5, RED, 4.0, BEACON_S, 9.0)
        n0 = len(self.props)
        self.scatter('w05_buoy', buoys, 1.45, 2.3, 0.9, 1.2, wet_ok=True, pad=2.0, ok=lambda x, y: y < 4.0)
        for p in self.props[n0:]:
            self.glow(p['x'], p['y'], RED if p['x'] < 0 else GREEN, 1.4, BEACON_S, 5.0)

    def finish(self, **kw):
        for mx, my in self.masts:
            self.hazards.append(dict(kind='lightning', x=mx, y=my, radius=3.5, everySeconds=24, warnSeconds=1.2, damage=25,
                                     note='lightning takes the mast (the tallest thing): a white disc round it first; look.json sun.lightningStrength lights the frame'))
        self.sites['masts'] = self.masts
        if self.lanes:
            self.sites['waveLanes'] = [[q['x'], q['w']] for q in self.lanes]
        self.hatches()
        self.save(**kw)


def common_sites(A, beacon, **more):
    A.sites = dict(beacon=beacon, **more)


# ------------------------------------------------------------------ Main Deck: broad, with cargo
def main_deck():
    A = Rig('w05_main_deck', 'Main Deck', 68, 48, 28, 19, 601)
    A.pod = dict(x=-7.0, y=0.5, yaw=0.2)
    for cx, cy, yaw in ((-17, 9, 0.0), (17, 9, 0.0), (-16, -9, 0.0), (17, -8, 0.0)):
        A.container(cx, cy, yaw)
    for cx, cy, s in ((-21, 2, 1.0), (-19.2, 3.9, 0.8), (21.5, -1, 1.0), (4, 11, 1.1), (5.9, 12.4, 0.8), (-5, -11.5, 1.1), (-3, -12.8, 0.8), (8, -4, 1.0), (6, 5, 0.9)):
        A.crate(cx, cy, s)
    A.round_('w05_tank', -8, 12.5, 1.8)
    A.round_('w05_winch', 22, 4.5, 1.1)
    A.round_('w05_winch', -11, -4.5, 1.1)
    for fx, fy in ((-24, 7), (24, 7), (-24, -7), (24, -7), (0, 16.5), (0, -16.5), (-12, 2), (12.5, -1)):
        A.flood(fx, fy)
    A.mast(-2.5, 7.5)
    A.mast(3, -8)
    A.lane(12.5)
    A.grate_box(0, 0, 4, 44)
    A.grate_box(-24, 0, 3, 30)
    A.splat5()
    A.burrow_ring(12, 25.3, 16.2)
    A.edges()
    A.rails()
    A.scatter('w05_barrel', 10, 0.25, 0.9, 0.9, 1.1, block=0.35, pad=1.2)
    A.scatter('w05_coil', 5, 0.3, 0.95, 0.9, 1.2)
    A.rim5()
    common_sites(A, [-2.5, 2.5], nests=[[-20, -2.5], [20, 1.5], [9, 12], [-9, -12]], crates=[[-13, 6], [9, 7], [11, -6], [-8, -8]],
                 haul=[[24, 0], [12, 3], [1, 3], [-6, 1]], hunt=[[-23, 8], [23, 9], [22, -11], [-22, -10]], podReturn=[[8, 2], [0, -6], [-16, 2]])
    A.finish()


# ------------------------------------------------------------------ Helipad: round, open to the sea on every side
def helipad():
    A = Rig('w05_helipad', 'Helipad', 60, 48, 22, 19, 611)
    A.pod = dict(x=-10.0, y=2.0, yaw=0.3)
    x, y = A.x, A.y
    o = A.o
    A.paint = np.maximum(A.paint, sat((0.035 - np.abs(np.sqrt(o) - 0.72)) * 60 + 0.5))          # the ring
    for sx in (-1, 1):
        A.stripe(sx * 2.5, -4.5, sx * 2.5, 4.5, 1.1)                                             # the H
    A.stripe(-2.5, 0, 2.5, 0, 1.1)
    A.grate = sat((np.sqrt(o) - 0.93) * 30)                                                      # a grating skirt round the plate
    for k in range(8):                                                                           # the pad's lights, flush in the deck: no post to hide behind
        a = k * math.pi / 4 + math.pi / 8
        A.glow(19.0 * math.cos(a), 16.4 * math.sin(a), GREEN, 0.5, BEACON_S, 6.0)
        A.prop('w05_hatch', 19.0 * math.cos(a), 16.4 * math.sin(a), a, 0.5)
    for fx, fy in ((-15.5, 13.2), (15.5, 13.2), (-15.5, -13.2), (15.5, -13.2)):
        A.flood(fx, fy)
    A.mast(4.5, 13.0)
    for cx, cy, s in ((-12, -8.5, 1.0), (12, 8.5, 1.0), (13.5, -7, 0.9), (-13, 9, 0.9)):         # four crates: all the cover there is
        A.crate(cx, cy, s)
    for bx, by in ((7, -13), (-7, -13), (18, 0), (-18.5, -3)):
        A.round_('w05_bollard', bx, by, 0.45)
    sea = sat((o - 1.2) * 10) * (1 - sat((3.0 - np.abs(x)) * 2) * sat((y - 15) * 2))             # one gangway back to the rig, on the far side
    A.splat5(sea)
    A.burrow_ring(12, 19.6, 16.4, phase=0.0)
    A.edges()
    A.rails(skip=lambda px, py: abs(px) < 4 and py > 0)
    A.rim5(derricks=3, stacks=2, buoys=8)
    common_sites(A, [-3.0, 3.0], nests=[[-15, 0], [15, 0], [0, 12], [0, -12]], crates=[[-9, 8], [9, 5], [8, -8], [-6, -9]],
                 haul=[[18, 3], [9, 2], [0, 4], [-8, 4]], hunt=[[-17, 5], [17, 5], [12, -12], [-12, -12]], podReturn=[[6, 0], [0, -9], [-12, -6]])
    A.finish(edge_r=2.6)                                                                         # The Harbourmaster, Giant


# ------------------------------------------------------------------ Pump Hall: indoors, among pipes
def pump_hall():
    A = Rig('w05_pump_hall', 'Pump Hall', 64, 48, 25, 18, 621, indoors=True)
    A.pod = dict(x=-3.0, y=-1.0, yaw=0.3)
    for k in range(8):                                                                           # the far bulkhead; the near side is cut away for the camera
        A.prop('w05_bulkhead', -28 + k * 8, 20.5, 0.0, 1.0)
    for px, py, yaw in ((-14, 7.5, 0.0), (0, 13, 0.0), (14, 7.5, 0.0), (-19, -3, 1.571), (19, -3, 1.571), (-9, -11, 0.0), (10, -11, 0.0), (9.5, 3.5, 1.571), (-11, 3, 1.571)):
        A.pipe(px, py, yaw)
    for px, py in ((-14, -5.5), (14, -5), (-5, 8), (5, 8.5)):
        A.round_('w05_pump', px, py, 1.5)
    vents = [[-6.0, -5.0], [5.0, -4.0], [-15.0, 3.0], [15.0, 3.5], [0.0, -13.0]]
    for k, (vx, vy) in enumerate(vents):
        A.prop('w05_vent', vx, vy, 0.0, 1.0)
        A.hazards.append(dict(kind='vent', x=vx, y=vy, radius=2.2, everySeconds=7, warnSeconds=1.0, damage=20, liftsEnemies=True, phaseSeconds=round(k * 1.4, 1)))
    for fx, fy in ((-21, 6), (21, 6), (-22, -9), (22, -9), (0, 5), (-8, -14.5), (8, -14.5), (0, 16.5)):
        A.flood(fx, fy, WORK)
    for gx in (-12, 0, 12):
        A.grate_box(gx, 0, 3.0, 40)
    A.grate_box(0, -8, 52, 3.0)
    A.grate = np.maximum(A.grate, sat((A.o - 1.25) * 8))
    A.stripe(-25, 17.8, 25, 17.8, 0.4)
    A.splat5()
    A.burrow_ring(12, 22.4, 15.6)
    A.edges(top=False)
    A.scatter('w05_barrel', 12, 0.2, 0.95, 0.9, 1.1, block=0.35, pad=1.2)
    A.scatter('w05_tank', 5, 1.3, 2.0, 0.9, 1.2, ok=lambda px, py: py < 14)
    A.scatter('w05_crate', 10, 1.15, 2.0, 0.8, 1.3, ok=lambda px, py: py < 14)
    for bx in (-24, -8, 8, 24):
        A.glow(bx, 19.0, RED, 3.2, BEACON_S, 7.0)
    common_sites(A, [1.5, 2.0], nests=[[-18, 2], [18, 2], [5, 12], [-5, -13]], crates=[[-8, 10], [8, 12], [14, -8], [-12, -8]],
                 haul=[[22, 0], [13, 1], [4, 1], [-3, 2]], hunt=[[-21, 9], [21, 9], [20, -10], [-20, -10]], podReturn=[[6, 0], [0, -8], [-15, 0]],
                 vents=vents)
    A.finish()


# ------------------------------------------------------------------ Crane Deck: a load swinging overhead
def crane_deck():
    A = Rig('w05_crane_deck', 'Crane Deck', 64, 48, 25, 18, 631)
    A.pod = dict(x=-9.0, y=-1.0, yaw=0.2)
    drops = [[-1.0, 7.0], [10.0, -2.0], [-6.0, -9.0]]
    for k, (dx, dy) in enumerate(drops):                                                         # three drop zones, each a painted box; the load comes down in one after another
        for a, b in (((-3, -3), (3, -3)), ((3, -3), (3, 3)), ((3, 3), (-3, 3)), ((-3, 3), (-3, -3)), ((-3, -3), (3, 3)), ((-3, 3), (3, -3))):
            A.stripe(dx + a[0], dy + a[1], dx + b[0], dy + b[1], 0.35)
        A.hazards.append(dict(kind='crusher', x=dx, y=dy, w=6.0, d=6.0, everySeconds=12, warnSeconds=1.6, damage=60, phaseSeconds=k * 4.0, mesh='w05_load',
                              note='the crane sets its load down here on the clock: a red box first, then w05_load drops from 9 m in the last 0.4 s and lifts again; enemies under it die'))
    for cx, cy, yaw in ((-16, 7, 0.2), (15, 6.8, -0.15), (-17, -6.5, 0.0), (17, -7, 0.1)):
        A.container(cx, cy, yaw)
    for cx, cy, s in ((-9, 10, 1.0), (8.5, 11.5, 1.1), (20, 1, 1.0), (-21, 1, 0.9), (4, -12, 1.0), (-13, -12.5, 0.8), (17, -2.5, 0.8)):
        A.crate(cx, cy, s)
    A.round_('w05_winch', 0, 14, 1.1)
    A.round_('w05_winch', 3, -5.5, 1.1)
    for fx, fy in ((-21.5, 6), (21.5, 6), (-21.5, -6), (21.5, -6), (-8, 15), (9, 15.3), (0, -15.5), (-16, 1.5)):
        A.flood(fx, fy)
    A.mast(11, 5)
    A.mast(-13, -4)
    A.grate_box(0, 0, 46, 2.5)
    A.splat5()
    A.burrow_ring(12, 22.4, 15.5)
    A.edges()
    A.rails()
    A.scatter('w05_barrel', 8, 0.3, 0.9, 0.9, 1.1, block=0.35, pad=1.4, ok=lambda px, py: all(max(abs(px - d[0]), abs(py - d[1])) > 4.2 for d in drops))
    A.scatter('w05_coil', 5, 0.3, 0.95, 0.9, 1.2, ok=lambda px, py: all(max(abs(px - d[0]), abs(py - d[1])) > 4.2 for d in drops))
    A.rim5(derricks=1, stacks=2, crane=(0.0, 25.5, -1.571))
    A.glow(0, 22.5, WHITE, 5.0, FLOOD_S, 14.0)
    common_sites(A, [-4.5, 1.0], nests=[[-17, 3], [17, 3.5], [5, 12], [-10, -13]], crates=[[-10, 6], [8, 6.5], [13, -8], [-12, -6]],
                 haul=[[22, -2], [14, 2], [4, 2], [-5, 1]], hunt=[[-21, 9], [21, 9], [20, -10], [-20, -10]], podReturn=[[5, 2], [1, -9], [-15, 4]],
                 dropZones=drops)
    A.finish()


# ------------------------------------------------------------------ The Gangways: three platforms joined by narrow bridges
def gangways():
    A = Rig('w05_gangways', 'The Gangways', 84, 32, 39, 12.5, 641)
    A.pod = dict(x=-30.0, y=0.0, yaw=0.0)
    x, y, o = A.x, A.y, A.o
    gaps, by, bw = (-12.5, 12.5), (4.6, -4.6), 5.0                                               # two gaps 6 m wide, each crossed by two bridges 5 m wide (a Maul is 3.6)
    sea = sat((o - 1.2) * 10)
    for gx in gaps:
        g = sat((3.0 - np.abs(x - gx)) * 4 + 0.5)
        for b in by:
            g = g * (1 - sat((bw / 2 - np.abs(y - b)) * 4 + 0.5))
            A.grate_box(gx, b, 6.6, bw)
            A.prop('w05_bridge', gx, b, 0.0, 1.0)
        sea = np.maximum(sea, g)
        A.box(gx, 0.0, 6.0, by[0] * 2 - bw, low=True)
        for s_ in (1, -1):
            A.box(gx, s_ * (by[0] + bw / 2 + 5.0), 6.0, 10.0, low=True)
    for cx, cy, yaw in ((-24, 4, 0.0), (24, -4, 0.0), (0, 7, 0.0)):
        A.container(cx, cy, yaw)
    for cx, cy, s in ((-21, -6.5, 1.0), (-30, -6, 0.9), (21, 6.5, 1.0), (30, 6, 0.9), (4.5, -7.5, 1.0), (-5, -1, 0.9), (27, 3, 0.8)):
        A.crate(cx, cy, s)
    A.round_('w05_winch', -17, -2, 1.1)
    A.round_('w05_winch', 17, 2, 1.1)
    for fx, fy in ((-35, -2), (-20, 9), (-3, -9.3), (4.5, 9.2), (20, -9), (35, 2), (-12.5, 0), (12.5, 0)):
        A.flood(fx, fy)
    A.mast(-27, -2.5)
    A.mast(3, 2)
    A.mast(30, 8)
    A.lane(12.5, w=6.0)
    A.splat5(sea)
    for bx in (-33, -25, -18, -6, 0, 6, 18, 25, 33):
        yl = 12.5 * math.sqrt(max(0.0, 1 - (bx / 39.0) ** 2)) - 2.2
        A.spawn('burrow', bx, yl)
        A.spawn('burrow', bx, -yl)
    A.spawn('burrow', -36.0, 1.5)
    A.spawn('burrow', 36.0, -1.5)
    A.spawn('edge', -40.0, 0.0, quadrant=False)
    A.spawn('edge', 40.0, 0.0, quadrant=False)
    A.rails(skip=lambda px, py: min(abs(px - g) for g in gaps) < 3.5)
    A.scatter('w05_barrel', 9, 0.2, 0.9, 0.9, 1.1, block=0.35, pad=1.4, ok=lambda px, py: min(abs(px - g) for g in gaps) > 5.5)
    A.rim5(derricks=2, stacks=2, buoys=8)
    common_sites(A, [-20.0, -1.5], nests=[[-30, -6], [-6, 4], [8, -5], [30, 0]], crates=[[-24, 2], [-3, -5], [6, 4], [24, -3]],
                 haul=[[34, 0], [18, 4.6], [0, 0], [-18, -4.6], [-30, 0]], hunt=[[-35, 3], [35, -3], [0, 9], [0, -9]], podReturn=[[-5, 2], [22, 0], [34, 0]],
                 rush=dict(start=[-30, 0], end=[33, 0], gates=[[-12.5, 4.6], [0, -2], [12.5, -4.6]]), bridges=[[g, b] for g in gaps for b in by])
    A.finish()


# ------------------------------------------------------------------ Storm Deck: waves cross three lanes
def storm_deck():
    A = Rig('w05_storm_deck', 'Storm Deck', 68, 48, 28, 19, 651)
    A.pod = dict(x=-8.0, y=-3.0, yaw=0.3)
    arms = [[-8.0, 11.0], [8.0, 11.0], [-21.5, 2.0], [21.5, 2.0], [-8.0, -12.0], [8.0, -12.0]]   # Undertow's six tentacles: between the lanes, round the moon pool
    head = [0.0, 3.5]
    A.grate_disc(head[0], head[1], 4.2)                                                          # the moon pool's cover: the head comes up through it
    A.paint = np.maximum(A.paint, sat((0.3 - np.abs(np.hypot(A.x - head[0], A.y - head[1]) - 4.6)) * 5 + 0.5))
    for ax, ay in arms:
        A.grate_disc(ax, ay, 1.6)
    for k, lx in enumerate((-15.0, 0.0, 15.0)):
        A.lane(lx, phase=k * 5.0)
    for cx, cy, s in ((-8, 4.5, 1.0), (8.5, -4, 1.0), (-22, -8.5, 1.0), (22, 9.5, 1.0), (21.5, -8.5, 0.9), (-22.5, 10, 0.9)):
        A.crate(cx, cy, s)
    for bx, by_ in ((-11.5, -6), (11.5, 6.5), (-4.5, 13.5), (4.5, -14), (-19.5, -3.5), (19.5, -3)):
        A.round_('w05_bollard', bx, by_, 0.45)
    A.round_('w05_winch', -7.5, -8, 1.1)
    A.round_('w05_winch', 12, 13.5, 1.1)
    for fx, fy in ((-24.5, 6.5), (24.5, 6.5), (-24.5, -6.5), (24.5, -6.5), (-9.8, 15.8), (9.8, -15.8), (-9.8, -15.8), (8, 2.5)):
        A.flood(fx, fy)
    A.mast(-9.5, 0)
    A.mast(10.5, -9)
    A.splat5()
    A.burrow_ring(12, 25.3, 16.2)
    A.edges()
    A.rails()
    A.rim5(derricks=2, stacks=3, buoys=8)
    common_sites(A, [-4.0, -1.0], nests=[[-21, 5], [21, 5], [5, 13], [-5, -14]], crates=[[-9, 8], [9, 8], [10, -7], [-5, -9]],
                 haul=[[24, 0], [10, 0], [4, -3], [-6, -1]], hunt=[[-23, 8], [23, 8], [22, -11], [-22, -11]], podReturn=[[7, -1], [0, -9], [-20, 2]],
                 boss=dict(at=head, arms=arms))
    A.finish(edge_r=2.4)


if __name__ == '__main__':
    if '--no-ground' not in sys.argv and ONLY is None:
        ground()
    for key, fn in (('w05_main_deck', main_deck), ('w05_helipad', helipad), ('w05_pump_hall', pump_hall), ('w05_crane_deck', crane_deck),
                    ('w05_gangways', gangways), ('w05_storm_deck', storm_deck)):
        if ONLY is None or key in ONLY:
            fn()
