"""Pack A4's arenas: Verdigris Basin's other five (The Clearing is make_ground.py's). Formats: docs/TECH_SPEC.md 9.3.
Also the library the later worlds' ground and arena scripts import (make_w02.py): fbm, save_material, Arena.

    python -I -B tools/art/make_arenas.py [--only w01_root_maze]

Writes assets/arena/w01_<name>.json and w01_<name>_splat.png, and captures/fable/a4_arena_<name>.png: the ground as the
shader would mix it with the layout drawn over it (white: blockers, dashed for low ones; magenta dots: burrows; red:
edges; cyan: sky; pink rings: nests; yellow: the pod; small colour dots: props; soft discs: fixed lights).

Limits the game has today (src/sim/defs.h): 64 blockers and 32 spawners an arena, 24 fixed lights, 1024 props. The
simulation spawns from `burrow` and `edge` spawners only, so every quadrant has some of those.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, 'assets', 'tex')
ARENA = os.path.join(ROOT, 'assets', 'arena')
CAP = os.path.join(ROOT, 'captures', 'fable')
ONLY = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
S = 256
PLANTS, ROCKS, SHROOMS = ['w01_plant_big_a', 'w01_plant_big_b'], ['w01_rock_a', 'w01_rock_b', 'w01_rock_c'], ['w01_shroom_a', 'w01_shroom_b']
BULB, FIRE, EGG, LILY = '#3FE8FF', '#FF8A3A', '#FF2E8A', '#FFE08A'


def fbm(n, beta, seed, lo=1):
    """Tiling noise in 0..1 (as make_ground.py's)."""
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


def sat(a):
    return np.clip(a, 0, 1)


def seg_dist(x, y, x0, y0, x1, y1):
    """Distance from points to a segment (arrays or numbers)."""
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - (x0 + t * dx), y - (y0 + t * dy))


def save_material(world, k, albedo, height, rough, bump):
    """One of a world's four ground materials (as make_ground.py's): albedo sRGB float; height, rough 0..1; the normal
    comes from the height (bump = metres of relief over the 4 m tile). Writes wNN_albedo_K.png and wNN_nrh_K.png."""
    n = height.shape[0]
    px = 4.0 / n
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * bump / (2 * px)
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * bump / (2 * px)
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    nrh = np.stack([(-gx * nz) * 0.5 + 0.5, (gy * nz) * 0.5 + 0.5, rough, height], -1)
    Image.fromarray((np.clip(albedo, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w%02d_albedo_%d.png' % (world, k)), optimize=True)
    Image.fromarray((np.clip(nrh, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(TEX, 'w%02d_nrh_%d.png' % (world, k)), optimize=True)


class Arena:
    def __init__(self, key, name, W, H, rx, ry, seed, field=None, world=1):
        self.key, self.name, self.W, self.H, self.rx, self.ry = key, name, float(W), float(H), float(rx), float(ry)
        self.world = world
        self.tint = {}                                      # mesh name -> (rgb, radius in metres) for the check picture
        self.base_hazards = [dict(kind='slow-ground', where='splat.mud > 0.5', speed=0.7),
                             dict(kind='cloud', mesh='w01_shroom_a', note='a spore pod: shot, a slowing cloud for 4 s (CONTENT 1)')] if world == 1 else []
        self.weather = dict(kind='spores', density=1.0, color='#D8FF9A')
        ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
        self.x = (xs + 0.5) / S * W - W / 2
        self.y = H / 2 - (ys + 0.5) / S * H                 # row 0 is the far side (+y)
        self.field = field or (lambda x, y: (x / rx) ** 2 + (y / ry) ** 2)      # 1 at the playable ground's edge
        self.o = self.field(self.x, self.y)
        self.n = [fbm(S, b, seed + i, lo=l) for i, (b, l) in enumerate(((1.6, 3), (1.5, 3), (1.4, 5), (1.2, 8)))]
        self.r = np.random.default_rng(seed)
        self.props, self.blockers, self.spawners, self.lights = [], [], [], []
        self.wet = np.zeros((S, S), np.float32)
        self.sites, self.hazards, self.pod = {}, [], None

    # ---- ground
    def splat(self, moss, mud, litter, wet):
        moss, mud, litter, wet = sat(moss), sat(mud), sat(litter), sat(wet)
        self.wet = wet
        self.mud = mud
        sp = np.stack([moss * (1 - mud), mud, litter * (1 - mud) * (1 - moss * 0.6), wet], -1)
        self.sp = sat(sp)
        print('%s splat: moss %.2f, mud %.2f, litter %.2f, water %.3f of the arena' % (self.key, float(sp[..., 0].mean()), float(mud.mean()),
                                                                                         float(sp[..., 2].mean()), float((wet > 0.5).mean())))

    def at(self, a, x, y):
        i = int(np.clip((self.H / 2 - y) / self.H * S, 0, S - 1))
        j = int(np.clip((x + self.W / 2) / self.W * S, 0, S - 1))
        return float(a[i, j])

    # ---- things
    def hit(self, x, y, pad):
        for b in self.blockers:
            if b['kind'] == 'circle':
                if math.hypot(x - b['x'], y - b['y']) < b['r'] + pad:
                    return True
            else:
                c, s = math.cos(b.get('yaw', 0)), math.sin(b.get('yaw', 0))
                lx, ly = (x - b['x']) * c + (y - b['y']) * s, -(x - b['x']) * s + (y - b['y']) * c
                if abs(lx) < b['w'] / 2 + pad and abs(ly) < b['d'] / 2 + pad:
                    return True
        return False

    def circle(self, x, y, r, **extra):
        self.blockers.append(dict(kind='circle', x=round(x, 2), y=round(y, 2), r=round(r, 2), **extra))

    def box(self, x, y, w, d, yaw=0.0, **extra):
        self.blockers.append(dict(kind='box', x=round(x, 2), y=round(y, 2), yaw=round(yaw, 3), w=round(w, 2), d=round(d, 2), **extra))

    def prop(self, mesh, x, y, yaw=0.0, scale=1.0, light=None, lz=1.3, strength=0.5, rng=3.5):
        self.props.append(dict(mesh=mesh, x=round(float(x), 2), y=round(float(y), 2), yaw=round(float(yaw) % 6.2832, 2), scale=round(float(scale), 2)))
        if light and len(self.lights) < 24:
            self.lights.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=round(lz * scale, 2), color=light, strength=strength, range=rng))

    def scatter(self, mesh, count, omin, omax, smin, smax, block=0.0, light=None, pad=0.3, ok=None, wet_ok=False, lz=1.3):
        r, done, tries = self.r, 0, 0
        while done < count and tries < count * 120:
            tries += 1
            x, y = r.uniform(-self.W / 2 + 1, self.W / 2 - 1), r.uniform(-self.H / 2 + 1, self.H / 2 - 1)
            o = self.field(x, y)
            if not omin <= o <= omax or (not wet_ok and self.at(self.wet, x, y) > 0.2) or (ok and not ok(x, y)):
                continue
            s = float(r.uniform(smin, smax))
            if block and any(math.hypot(x - q['x'], y - q['y']) < 2.0 + block * s for q in self.spawners):
                continue
            if block and any(q['kind'] == 'edge' and seg_dist(x, y, q['x'], q['y'], 0.0, 0.0) < 4.0 + block * s for q in self.spawners):
                continue                            # the way in from an edge stays 8 m wide: a Maul (r 1.8) arrives there
            if self.hit(x, y, pad + block * s) or (self.pod and math.hypot(x - self.pod['x'], y - self.pod['y']) < 4.0 + block * s):
                continue
            self.prop(mesh if isinstance(mesh, str) else mesh[int(r.integers(len(mesh)))], x, y, r.uniform(0, 6.283), s, light=light, lz=lz)
            if block:
                self.circle(x, y, block * s)
            done += 1
        if done < count:
            print('   note: %s placed %d of %d' % (mesh, done, count))

    def rim(self, trunks=8, rocks=10, plants=60, ferns=90, grass=240, bulbs=10, shrooms=16, inner_rocks=0, ok=None):
        """The jungle round the playable ground, as The Clearing's."""
        # trunks stand on the far side only: one on the camera's side hides 6 m of the fight behind it (the camera is 34 m back at 57 degrees)
        self.scatter('w01_trunk', trunks, 1.3, 2.2, 0.8, 1.1, block=1.5, ok=lambda x, y: y > 2.0 and (ok is None or ok(x, y)))
        self.scatter(ROCKS, rocks, 1.04, 2.0, 0.8, 2.0, block=0.85, ok=ok)
        if inner_rocks:
            self.scatter(ROCKS, inner_rocks, 0.2, 0.8, 0.9, 1.4, block=0.85, pad=2.5, ok=ok)
        self.scatter(PLANTS, plants, 1.0, 2.6, 0.8, 1.5, ok=ok)
        self.scatter(PLANTS, 8, 0.84, 1.0, 0.6, 0.9, ok=ok)
        self.scatter('w01_fern', ferns, 0.8, 2.6, 0.8, 1.6, ok=ok)
        self.scatter('w01_fern', 12, 0.2, 0.8, 0.5, 0.8, ok=ok)
        self.scatter('w01_grass', grass, 0.0, 2.2, 0.7, 1.6, ok=ok)
        self.scatter('w01_bulb', bulbs, 0.9, 1.6, 0.9, 1.5, light=BULB, ok=ok)
        self.scatter(SHROOMS, shrooms, 0.8, 1.9, 0.7, 1.5, ok=ok)

    def quadrant(self, x, y):
        k = self.H / self.W
        return ('up' if y > 0 else 'down') if abs(y) > abs(x) * k else ('right' if x > 0 else 'left')

    def spawn(self, kind, x, y, quadrant=True):
        assert len(self.spawners) < 32, self.key + ': more than 32 spawners'
        d = dict(kind=kind, x=round(float(x), 2), y=round(float(y), 2))
        if quadrant:
            d['quadrant'] = self.quadrant(x, y)
        self.spawners.append(d)

    def burrow_ring(self, n, rx, ry, phase=0.5, cy=0.0):
        for k in range(n):
            a = 2 * math.pi * (k + phase) / n
            x, y = rx * math.cos(a), cy + ry * math.sin(a)
            assert not self.hit(x, y, 1.0), '%s: burrow %d is inside a blocker' % (self.key, k)
            self.spawn('burrow', x, y)

    def edges(self, top=True, sides='lrbt'):
        spots = dict(l=(-self.W / 2 + 2, 0), r=(self.W / 2 - 2, 0), b=(0, -self.H / 2 + 2), t=(0, self.H / 2 - 2))
        for x, y in [spots[k] for k in sides if k != 't' or top]:
            self.spawn('edge', x, y, quadrant=False)

    # ---- out
    def save(self, weather=None, edge_r=1.8):
        assert len(self.blockers) <= 64, '%s: %d blockers' % (self.key, len(self.blockers))
        assert self.pod and not self.hit(self.pod['x'], self.pod['y'], 2.5), self.key + ': the pod is in a blocker'
        quads = {q: sum(1 for s in self.spawners if s.get('quadrant') == q and s['kind'] == 'burrow') for q in ('up', 'right', 'down', 'left')}
        assert min(quads.values()) >= 2, '%s: burrows a quadrant %s' % (self.key, quads)
        self.fill_pockets()
        assert len(self.blockers) <= 64, '%s: %d blockers after the pockets were filled' % (self.key, len(self.blockers))
        self.reach(edge_r)
        Image.fromarray((self.sp * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(ARENA, self.key + '_splat.png'))
        arena = dict(
            _schema='TECH_SPEC 9.3: an arena. Metres; x right, y away from the camera; the origin is the middle. A blocker with "low" stops feet, not shots '
                    '(water, a trench lip): the game does not read it yet. sites, hazards and weather are for the mission rules and are not packed yet.',
            name=self.name, world=self.world, size=[self.W, self.H], bounds=dict(kind='ellipse', rx=self.rx, ry=self.ry),
            splat=self.key + '_splat.png', ground=['w%02d_albedo_%%d.png' % self.world, 'w%02d_nrh_%%d.png' % self.world], gobo='w%02d_gobo.png' % self.world,
            pod=self.pod, sites=self.sites, spawners=self.spawners, props=self.props, blockers=self.blockers, lights=self.lights,
            hazards=self.base_hazards + self.hazards, weather=weather or self.weather)
        json.dump(arena, open(os.path.join(ARENA, self.key + '.json'), 'w'), indent=1)
        print('%s: %d props, %d blockers, %d spawners %s, %d lights' % (self.key, len(self.props), len(self.blockers), len(self.spawners), quads, len(self.lights)))
        self.picture()

    def _free(self, r):
        """The simulation's 0.5 m grid: where a body of radius r can stand, labelled by connected region."""
        n, m = int(self.H * 2), int(self.W * 2)
        ys, xs = np.mgrid[0:n, 0:m]
        cx, cy = (xs + 0.5) * 0.5 - self.W / 2, (ys + 0.5) * 0.5 - self.H / 2
        free = (np.abs(cx) < self.W / 2 - 1) & (np.abs(cy) < self.H / 2 - 1)
        for b in self.blockers:
            if b['kind'] == 'circle':
                free &= np.hypot(cx - b['x'], cy - b['y']) > b['r'] + r
            else:
                c, s_ = math.cos(b.get('yaw', 0)), math.sin(b.get('yaw', 0))
                lx, ly = (cx - b['x']) * c + (cy - b['y']) * s_, -(cx - b['x']) * s_ + (cy - b['y']) * c
                free &= ~((np.abs(lx) < b['w'] / 2 + r) & (np.abs(ly) < b['d'] / 2 + r))
        lab, _ = ndimage.label(free)
        return lab, n, m

    def fill_pockets(self):
        """A pocket is ground a small body can stand on with no way to the pod (a corner the rim's blockers close off).
        What is shoved or slides into one cannot be reached, and a contract that needs it dead or off the beacon never
        ends (the bake's 900 s stalls). Each is filled with one more blocker and the world's rim prop."""
        mesh, mesh_r = {1: ('w01_rock_a', 0.85), 2: ('w02_junk_pile', 2.1), 3: ('w03_drift', 2.4), 4: ('w04_rock', 0.9), 5: ('w05_crate', 1.1), 6: ('w06_slag_small', 1.0), 7: ('w07_slate', 1.2), 8: ('w08_rubble', 1.0), 9: ('w09_spines', 0.9), 10: ('w10_column_s', 0.75)}.get(self.world, ('w01_rock_a', 0.85))
        for _ in range(8):
            lab, n, m = self._free(0.3)
            j, i = int(np.clip((self.pod['x'] + 3.5 + self.W / 2) * 2, 0, m - 1)), int(np.clip((self.pod['y'] - 3.5 + self.H / 2) * 2, 0, n - 1))
            home, found = lab[i, j], 0
            assert home, self.key + ': the ground by the pod is blocked'
            for k in range(1, lab.max() + 1):
                if k == home:
                    continue
                cells = np.argwhere(lab == k)
                ii, jj = cells.mean(0)
                x, y = (jj + 0.5) * 0.5 - self.W / 2, (ii + 0.5) * 0.5 - self.H / 2
                r = float(np.hypot((cells[:, 1] - jj) * 0.5, (cells[:, 0] - ii) * 0.5).max()) + 0.9
                self.prop(mesh, x, y, 0.7 * k, max(0.5, min(2.5, r / mesh_r)))
                self.circle(x, y, r)
                found += 1
            if not found:
                return
        raise AssertionError(self.key + ': pockets left after eight passes')

    def reach(self, edge_r=1.8):
        """Every spawner the simulation uses must have a way to the pod: for a small body (r 0.5) from a burrow, for a
        Maul (r 1.8; a boss arena passes its boss's radius) from an edge. Checked on the simulation's own 0.5 m grid."""
        for kind, r in (('burrow', 0.5), ('edge', edge_r)):
            lab, n, m = self._free(r)

            def at(x, y):
                j, i = int(np.clip((x + self.W / 2) * 2, 0, m - 1)), int(np.clip((y + self.H / 2) * 2, 0, n - 1))
                best = 0
                for di in range(-3, 4):                     # a spawner may sit a cell or two inside the rim: the nearest free cell
                    for dj in range(-3, 4):
                        ii, jj = min(max(i + di, 0), n - 1), min(max(j + dj, 0), m - 1)
                        if lab[ii, jj] and not best:
                            best = lab[ii, jj]
                return best
            home = at(self.pod['x'] + 3.5, self.pod['y'] - 3.5)
            assert home, self.key + ': the ground by the pod is blocked'
            for q in self.spawners:
                if q['kind'] == kind:
                    assert at(q['x'], q['y']) == home, '%s: no way for a body of r %.1f from the %s spawner at %.1f, %.1f to the pod' % (self.key, r, kind, q['x'], q['y'])

    def picture(self, PX=12):
        N = 512
        alb = [np.asarray(Image.open(os.path.join(TEX, 'w%02d_albedo_%d.png' % (self.world, k))).convert('RGB'), np.float32) / 255 for k in range(4)]
        gobo = np.asarray(Image.open(os.path.join(TEX, 'w%02d_gobo.png' % self.world)).convert('L'), np.float32) / 255
        gw, gh = int(self.W * PX), int(self.H * PX)
        yy, xx = np.mgrid[0:gh, 0:gw]
        u, v = (xx * N // (4 * PX)) % N, (yy * N // (4 * PX)) % N
        sp = np.stack([np.asarray(Image.fromarray((self.sp[..., c] * 255).astype(np.uint8)).resize((gw, gh), Image.BICUBIC), np.float32) / 255 for c in range(4)], -1)
        img = alb[0][v, u] * sat(1 - sp[..., 0] - sp[..., 1] - sp[..., 2])[..., None]
        for k in (1, 2, 3):
            img = img + alb[k][v, u] * sp[..., k - 1:k]
        wet = sp[..., 3:4]
        img = img * (1 - 0.55 * wet) + np.array([0.05, 0.10, 0.12], np.float32) * 0.5 * wet
        img = img * (0.42 + 0.58 * gobo[(yy * N // (24 * PX)) % N, (xx * N // (24 * PX)) % N][..., None])
        im = Image.fromarray((sat(img) * 255).astype(np.uint8)).convert('RGBA')
        ov = Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        def P(x, y):
            return ((x + self.W / 2) * PX, (self.H / 2 - y) * PX)
        for L in self.lights:
            cx, cy = P(L['x'], L['y'])
            rr = L['range'] * PX
            h = L['color'].lstrip('#')
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (46,))
        tint = {'w01_trunk': (70, 50, 30), 'w01_grass': (130, 190, 70), 'w01_fern': (40, 150, 120), 'w01_bulb': (60, 230, 255), 'w01_reed': (150, 200, 80),
                'w01_lily': (250, 240, 200), 'w01_egg': (255, 60, 150), 'w01_egg_mound': (160, 60, 170), 'w01_stump': (110, 80, 50)}
        for p in self.props:
            cx, cy = P(p['x'], p['y'])
            m = p['mesh']
            c = tint.get(m, (120, 122, 128) if 'rock' in m or 'cliff' in m else (200, 204, 210) if 'wreck' in m else (90, 60, 40) if 'root' in m or 'log' in m
                         else (240, 110, 50) if 'shroom' in m else (50, 140, 60))
            rr = {'w01_trunk': 1.4, 'w01_grass': 0.15, 'w01_fern': 0.4, 'w01_stump': 2.4, 'w01_egg_mound': 1.5}.get(m, 0.9 if 'plant' in m or 'rock' in m else 0.35) * p['scale'] * PX
            if 'root' in m or 'wreck' in m or 'cliff' in m or 'log' in m:
                continue                                    # drawn by their blockers
            if m in self.tint:
                c, rr = self.tint[m][0], self.tint[m][1] * p['scale'] * PX
                if rr <= 0:
                    continue
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=c + (230,))
        for b in self.blockers:
            col = (255, 255, 255, 140 if b.get('low') else 255)
            if b['kind'] == 'circle':
                cx, cy = P(b['x'], b['y'])
                rr = b['r'] * PX
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=1 if b.get('low') else 2)
            else:
                c, s = math.cos(b['yaw']), math.sin(b['yaw'])
                pts = [P(b['x'] + lx * c - ly * s, b['y'] + lx * s + ly * c) for lx, ly in ((-b['w'] / 2, -b['d'] / 2), (b['w'] / 2, -b['d'] / 2), (b['w'] / 2, b['d'] / 2), (-b['w'] / 2, b['d'] / 2))]
                d.polygon(pts, fill=(60, 50, 50, 150), outline=col)
        for s in self.spawners:
            cx, cy = P(s['x'], s['y'])
            col = {'burrow': (255, 0, 255), 'edge': (255, 40, 40), 'sky': (0, 255, 255), 'nest': (255, 120, 190)}[s['kind']]
            if s['kind'] == 'nest':
                d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), outline=col + (255,), width=3)
            else:
                d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col + (255,), outline=(0, 0, 0, 255))
        cx, cy = P(self.pod['x'], self.pod['y'])
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), outline=(255, 210, 30, 255), width=4)
        for k, pts in self.sites.items():
            if isinstance(pts, dict) or not pts:
                continue
            for q in (pts if isinstance(pts[0], (list, tuple)) else [pts]):
                cx, cy = P(q[0], q[1])
                d.rectangle((cx - 4, cy - 4, cx + 4, cy + 4), outline=(255, 255, 255, 200))
        d.text((8, 6), '%s  %g x %g m' % (self.name, self.W, self.H), fill=(255, 255, 255, 255))
        os.makedirs(CAP, exist_ok=True)
        Image.alpha_composite(im, ov).convert('RGB').save(os.path.join(CAP, 'a%d_arena_%s.png' % (self.world + 3, self.key[4:])))


# ------------------------------------------------------------------ Root Maze: great roots make lanes round a broken giant
def root_maze():
    A = Arena('w01_root_maze', 'Root Maze', 64, 48, 25, 18, 201)
    A.pod = dict(x=-12.0, y=-7.0, yaw=0.4)
    x, y, o, n = A.x, A.y, A.o, A.n
    spokes = []
    A.prop('w01_stump', 0, 0, 0.3, 1.0)
    A.circle(0, 0, 2.6)
    near = np.full((S, S), 99.0, np.float32)
    for k in range(6):
        a = k * math.pi / 3
        c, s = math.cos(a), math.sin(a)
        parts = [('w01_root_a', 9.5, 7.0, 1.3)] + ([('w01_root_b', 19.0, 5.0, 1.2)] if k % 3 == 0 else [])   # the two level spokes run on, with a gap to pass
        for mesh, rc, ln, dp in parts:
            A.prop(mesh, rc * c, rc * s, a + (math.pi if k % 2 else 0), 1.0)
            A.box(rc * c, rc * s, ln, dp, a)
            near = np.minimum(near, seg_dist(x, y, (rc - ln / 2) * c, (rc - ln / 2) * s, (rc + ln / 2) * c, (rc + ln / 2) * s))
        spokes.append(a)
    hub = np.hypot(x, y)
    moss = sat(1.25 - near / 2.2) * 0.95 + sat((n[0] - 0.6) * 5) * 0.6 + sat((o - 0.9) * 1.5) * sat((n[0] - 0.3) * 4)
    wet = sat((0.30 - n[2]) * 14) * sat((1.1 - o) * 4) * sat(near - 2.0) * sat(hub / 6 - 1)
    mud = sat(ndimage.gaussian_filter(wet, 3.0) * 1.6 + (n[1] - 0.72) * 2)
    litter = sat((n[1] - 0.30) * 3) * sat(o - 0.15) + sat(1.4 - hub / 5) * 0.8
    A.splat(moss, mud, litter, wet * 1.5)
    A.burrow_ring(12, 22.5, 15.8)
    A.edges()
    A.rim(trunks=10, rocks=12, plants=64, ferns=100, grass=240, bulbs=10, shrooms=22)
    A.scatter(SHROOMS, 10, 0.05, 0.8, 0.7, 1.3, ok=lambda px, py: A.at(near, px, py) < 2.2)             # spore pods under the roots
    A.scatter('w01_bulb', 4, 0.1, 0.7, 0.9, 1.3, light=BULB, ok=lambda px, py: 1.2 < A.at(near, px, py) < 2.4)
    A.sites = dict(beacon=[-4.0, -2.3], nests=[[-14, 9], [14, 9], [14, -9], [-14, -9]], crates=[[-9, 5.5], [9, 5.5], [10, -5.5], [-4, -10]],
                   haul=[[-22, 3], [-10, 12], [10, 12], [22, -3]], lamps=[[-15, 0], [-7.5, 13], [7.5, 13], [15, 0], [7.5, -13], [-7.5, -13]],
                   hunt=[[-20, 4], [0, 15], [20, -4], [3, -15]], podReturn=[[12, 7], [-12, 7], [12, -7]])
    A.save()


# ------------------------------------------------------------------ Twin Pools: two ponds cut it into a figure of eight
def twin_pools():
    A = Arena('w01_twin_pools', 'Twin Pools', 72, 44, 30, 17.5, 211)
    A.pod = dict(x=0.0, y=5.0, yaw=-0.6)
    x, y, o, n = A.x, A.y, A.o, A.n
    wob = (n[3] - 0.5) * 0.35
    pond = np.minimum(((x + 14) / 8.6) ** 2 + (y / 6.0) ** 2, ((x - 14) / 8.6) ** 2 + (y / 6.0) ** 2) + wob      # under 1: water
    for sx in (-1, 1):
        for dx, r in ((-3.7, 4.9), (0.0, 5.6), (3.7, 4.9)):
            A.circle(sx * 14 + dx, 0, r, low=True)
    water = sat((1.0 - pond) * 9)
    moss = sat((n[0] - 0.5) * 5) * 0.8 + sat((o - 0.85) * 1.6) * sat((n[0] - 0.3) * 4)
    mud = sat((1.42 - pond) * 3.2) * (1 - water) + sat((n[1] - 0.74) * 2)
    litter = sat((n[1] - 0.45) * 3) * sat(o - 0.6)
    A.splat(moss * (1 - water), sat(mud + water * 0.6), litter * (1 - water), water * 0.8)      # 0.8: full wetness draws black, not water
    pv = lambda px, py: min(((px + 14) / 8.6) ** 2 + (py / 6.0) ** 2, ((px - 14) / 8.6) ** 2 + (py / 6.0) ** 2)
    A.scatter('w01_reed', 46, 0, 1.2, 0.8, 1.4, pad=-9, wet_ok=True, ok=lambda px, py: 0.86 < pv(px, py) < 1.22)
    A.scatter('w01_lily', 8, 0, 1.0, 0.9, 1.5, pad=-9, wet_ok=True, light=LILY, lz=0.4, ok=lambda px, py: pv(px, py) < 0.55)
    A.scatter('w01_lily', 8, 0, 1.0, 0.8, 1.2, pad=-9, wet_ok=True, ok=lambda px, py: pv(px, py) < 0.7)
    A.burrow_ring(12, 27.8, 15.6)
    A.edges()
    dry = lambda px, py: pv(px, py) > 1.35
    A.rim(trunks=9, rocks=10, plants=60, ferns=90, grass=230, bulbs=6, shrooms=14, ok=dry)
    A.scatter(ROCKS, 3, 0.0, 0.7, 0.8, 1.2, block=0.85, pad=2.5, ok=lambda px, py: abs(px) < 3 and abs(py) > 7)      # a little cover on the bridge's ends
    A.hazards.append(dict(kind='deep-water', where='splat.wet > 0.7', note='the ponds: no walking, shots pass over (the "low" blockers)'))
    A.sites = dict(beacon=[0.0, 3.7], nests=[[-27, 0], [27, 0], [0, 14.5], [0, -14.5]], crates=[[-14, 11], [14, 11], [14, -11], [-14, -11]],
                   haul=[[-26, -9], [-14, -12], [0, -9], [0, 0]], lamps=[[-25, 6], [-14, 12], [0, 12], [14, 12], [25, -6], [0, -12]],
                   hunt=[[-26, 0], [26, 0], [0, -14], [14, 12]], podReturn=[[0, -6], [-14, 11.5], [14, -11.5]])
    A.save()


# ------------------------------------------------------------------ Crash Site: pod wreckage for cover and a trench
def crash_site():
    A = Arena('w01_crash_site', 'Crash Site', 64, 48, 24, 17, 221)
    A.pod = dict(x=-10.0, y=-9.0, yaw=0.9)
    x, y, o, n = A.x, A.y, A.o, A.n
    t0, t1 = (-27.0, 15.5), (5.0, -1.5)                                    # the furrow the first pod ploughed, top left to the middle
    td = seg_dist(x, y, *t0, *t1)
    trench = sat(1.25 - td / 2.2)                                          # 5 m wide
    scar = sat(1.3 - td / 5.5)
    yaw = math.atan2(t1[1] - t0[1], t1[0] - t0[0])
    for mesh, px, py, a in (('w01_wreck_hull', 8.0, -3.0, yaw), ('w01_wreck_hull', 14.5, 2.5, 0.9), ('w01_wreck_hull', 3.5, -9.5, 2.1)):
        A.prop(mesh, px, py, a, 1.0, light=FIRE, lz=1.0, strength=0.9, rng=5.0)
        A.box(px, py, 4.2, 2.8, a)
    for px, py, a in ((1.0, 3.5, 0.4), (11.0, -8.5, -0.5), (17.5, -3.5, 1.4), (-3.0, -4.5, 2.6), (9.0, 7.5, 0.1), (-8.0, 8.0, yaw + 1.57), (19.0, 7.0, -0.9)):
        A.prop('w01_wreck_panel', px, py, a, 1.0, light=FIRE, lz=0.8, strength=0.7, rng=5.0)        # each plate still burns: 1.10 is fought by these
        A.box(px, py, 2.6, 0.7, a)
    for k in range(14):                                                    # the furrow's thrown-up lip: small stones, no blockers
        u = (k + 0.5) / 14
        cx, cy = t0[0] + (t1[0] - t0[0]) * u, t0[1] + (t1[1] - t0[1]) * u
        side = 1 if k % 2 else -1
        A.prop(ROCKS[k % 3], cx - math.sin(yaw) * side * 3.3, cy + math.cos(yaw) * side * 3.3, k * 1.7, 0.45 + 0.1 * (k % 3))
    moss = (sat((n[0] - 0.55) * 6) * 0.9 + sat((o - 0.85) * 1.6) * sat((n[0] - 0.3) * 4)) * (1 - scar)
    wet = sat((0.33 - n[2]) * 14) * sat((1.15 - o) * 4) * (1 - scar) + trench * sat((n[2] - 0.45) * 6) * 0.45
    mud = sat(trench * 0.85 + ndimage.gaussian_filter(sat(wet), 3.0) * 1.2)
    litter = sat((n[1] - 0.45) * 3) * sat(o - 0.55) * (1 - scar)
    A.splat(moss, mud, litter, wet * 1.4)
    A.burrow_ring(12, 21.5, 15.0)
    A.edges()
    clear = lambda px, py: seg_dist(px, py, *t0, *t1) > 4.5
    A.rim(trunks=9, rocks=12, plants=58, ferns=86, grass=230, bulbs=8, shrooms=14, inner_rocks=2, ok=clear)
    A.scatter('w01_log', 2, 1.0, 1.5, 1.0, 1.0, ok=lambda px, py: seg_dist(px, py, *t0, *t1) < 6)      # trees it brought down
    A.hazards.append(dict(kind='slow-ground', where='the furrow (splat.mud > 0.5)', speed=0.7))
    A.sites = dict(beacon=[-3.3, -1.0], nests=[[-15, 8], [15, 9], [16, -9], [-16, -7]],
                   crates=[[8.0, -5.6], [14.5, 5.2], [3.5, -12.2], [11.0, 0.0], [18.0, -7.0], [6.0, 5.5]],      # SALVAGE: the wreck's cargo
                   haul=[[20, 10], [12, 0], [0, -6], [-10, -9]], lamps=[[-12, 6], [0, 11], [12, 8], [14, -8], [0, -12], [-14, -3]],
                   hunt=[[-19, 6], [19, 6], [16, -10], [-4, 13]], podReturn=[[-14, 4], [10, 11], [16, -9], [-2, -13]])
    A.save()


# ------------------------------------------------------------------ Overhang: a cliff along the far side; things drop from its lip
def overhang():
    A = Arena('w01_overhang', 'Overhang', 72, 40, 33, 16, 231, field=lambda px, py: (px / 33.0) ** 4 + ((py + 3.0) / 16.0) ** 4)
    A.pod = dict(x=-14.0, y=-6.0, yaw=0.2)
    x, y, o, n = A.x, A.y, A.o, A.n
    for k in range(9):
        cx = -32 + k * 8
        A.prop('w01_cliff_' + 'ab'[k % 2], cx, 15.0, 0.0, 1.0, light=BULB if k % 2 == 0 else None, lz=3.8, strength=0.6, rng=4.5)
    A.box(0, 16.3, 72, 5.8)                                                # back to the far edge (the ground ends at 19): no pocket behind the cliff
    foot = sat((y - 6.5) / 5.0)                                            # 0 out on the floor, 1 at the wall's foot
    moss = (sat((n[0] - 0.5) * 5) * 0.9 + sat((o - 0.9) * 1.5) * sat((n[0] - 0.3) * 4)) * (1 - foot * 0.85)
    wet = sat((0.36 - n[2]) * 12) * sat(foot * 1.6) * sat((12.6 - y) * 2) + sat((0.29 - n[2]) * 14) * sat((1.1 - o) * 4) * (1 - foot)
    mud = sat(ndimage.gaussian_filter(sat(wet), 3.0) * 1.5 + (n[1] - 0.72) * 2)
    litter = sat((n[1] - 0.5) * 3) * sat(o - 0.5) * (1 - foot)
    A.splat(moss, mud, litter, wet * 1.4)
    for qx in (-22, 0, 22):                                                # every quadrant keeps burrows the simulation can use today
        A.spawn('burrow', qx * 0.45, 9.5)
        A.spawn('burrow', qx, -17.0)
    for qy in (-9.0, 0.0, 7.0):
        A.spawn('burrow', -31.0, qy)
        A.spawn('burrow', 31.0, qy)
    for k in range(7):
        A.spawn('sky', -27 + k * 9, 11.8)                                  # the lip: what drops from it lands here
    A.edges(top=False)
    below = lambda px, py: py < 12.5
    A.rim(trunks=7, rocks=10, plants=50, ferns=80, grass=230, bulbs=6, shrooms=14, ok=below)
    A.scatter(ROCKS, 9, 0.0, 1.0, 0.5, 1.1, ok=lambda px, py: 9.5 < py < 12.6)             # scree at the foot, no blockers
    A.scatter(ROCKS, 4, 0.0, 0.6, 1.0, 1.5, block=0.85, pad=2.5, ok=lambda px, py: -12 < py < 6)      # boulders that came off it: cover from a charge
    A.hazards.append(dict(kind='falling-prop', where='y > 9.5', note='the lip sheds a rock on a red disc now and then (HAUL and the supervisor)'))
    A.sites = dict(beacon=[-4.7, 0.0], nests=[[-26, 8], [26, 8], [22, -14], [-24, -13]], crates=[[-20, 8], [0, 9], [20, 8], [10, -10]],
                   haul=[[30, 4], [16, 6], [2, 2], [-8, -3], [-14, -6]], lamps=[[-24, 4], [-8, 9], [8, 9], [24, 4], [12, -12], [-12, -12]],
                   hunt=[[-28, 6], [28, 6], [20, -14], [-22, -14]], podReturn=[[14, -6], [0, -12], [-24, 2]])
    A.save()


# ------------------------------------------------------------------ The Nursery: egg mounds behind narrow mouths
def nursery():
    A = Arena('w01_nursery', 'The Nursery', 60, 52, 22, 19, 241)
    A.pod = dict(x=-8.0, y=4.0, yaw=0.0)
    x, y, o, n = A.x, A.y, A.o, A.n
    nests, near = [], np.full((S, S), 99.0, np.float32)
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        mx, my = 23.5 * math.cos(a), 20.5 * math.sin(a)
        inward = math.atan2(-my, -mx)
        A.prop('w01_egg_mound', mx, my, inward, 1.0, light=EGG, lz=1.2, strength=0.6, rng=4.5)
        A.circle(mx, my, 1.5)
        nests.append([round(mx, 2), round(my, 2)])
        near = np.minimum(near, np.hypot(x - mx, y - my))
        gx, gy = mx * 0.80, my * 0.80                                      # the mouth: two big stones, 4.7 m apart
        for side in (-1, 1):
            rx_, ry_ = gx - math.sin(inward) * side * 3.9, gy + math.cos(inward) * side * 3.9
            A.prop(ROCKS[(k + side) % 3], rx_, ry_, k * 1.3 + side, 1.8)
            A.circle(rx_, ry_, 1.53)
        wa = k * math.pi / 3                                               # the wall between two pockets; none at the left and right, the ways in
        if k % 3:
            A.prop(ROCKS[k % 3], 26.0 * math.cos(wa), 22.5 * math.sin(wa), k * 0.9, 2.3)
            A.circle(26.0 * math.cos(wa), 22.5 * math.sin(wa), 1.95)
        for j in range(3):
            ea = a + (j - 1) * 0.16
            A.prop('w01_egg', mx * 0.9 + 2.6 * math.cos(ea + 1.9 * (j - 1)), my * 0.9 + 2.6 * math.sin(ea + 1.9 * (j - 1)), j * 2.1, 0.9 + 0.2 * j)
    moss = sat((n[0] - 0.55) * 5) * 0.8 * sat(near / 6 - 0.4) + sat((o - 1.25) * 1.5) * sat((n[0] - 0.3) * 4)
    wet = sat((0.30 - n[2]) * 14) * sat((1.0 - o) * 4)
    mud = sat(1.5 - near / 4.2) + sat(ndimage.gaussian_filter(sat(wet), 3.0) * 1.4)          # the brood's churned ground round each mound
    litter = sat((n[1] - 0.5) * 3) * sat(o - 0.4) * sat(near / 7 - 0.5)
    A.splat(moss, sat(mud), litter, wet * 1.4)
    for k in range(6):                                                     # a burrow in each mouth and one between: what the simulation uses today
        a = math.pi / 6 + k * math.pi / 3
        A.spawn('burrow', 23.5 * 0.86 * math.cos(a), 20.5 * 0.86 * math.sin(a))
        A.spawn('burrow', 19.5 * math.cos(a + math.pi / 6), 16.5 * math.sin(a + math.pi / 6))
    for mx, my in nests:
        A.spawn('nest', mx, my)
    A.edges(sides='lr')                                                    # (a mound stands in front of the top and bottom edges)
    far = lambda px, py: A.at(near, px, py) > 4.5
    A.rim(trunks=10, rocks=4, plants=60, ferns=90, grass=220, bulbs=6, shrooms=12, ok=far)
    A.scatter('w01_egg', 14, 0.55, 1.05, 0.7, 1.2, ok=lambda px, py: 3.0 < A.at(near, px, py) < 9.0)
    A.hazards.append(dict(kind='slow-ground', where='round the mounds (splat.mud > 0.5)', speed=0.7))
    A.sites = dict(beacon=[-2.7, 3.3], nests=nests, crates=[[-9, -6], [9, 6], [9, -6], [0, 11]],
                   haul=[[18, 0], [8, -6], [-2, 0], [-8, 4]], lamps=[[-12, 0], [-6, 10], [6, 10], [12, 0], [6, -10], [-6, -10]],
                   hunt=[[-15, 8], [15, 8], [15, -8], [-15, -8]], podReturn=[[8, 4], [0, -9], [-10, -5]],
                   boss=dict(circles=[[0, 0], [-9, 7], [9, 7], [9, -7], [-9, -7], [0, 12], [0, -12]], lanes=[[-16, 0, 16, 0], [-11, -10, 11, 10], [-11, 10, 11, -10]]))
    A.save(edge_r=2.7)                                                     # Goremaw arrives at an edge


if __name__ == '__main__':
    for key, fn in (('w01_root_maze', root_maze), ('w01_twin_pools', twin_pools), ('w01_crash_site', crash_site), ('w01_overhang', overhang), ('w01_nursery', nursery)):
        if ONLY is None or key in ONLY:
            fn()
