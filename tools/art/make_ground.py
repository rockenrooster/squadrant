"""Pack A1's ground: Verdigris Basin's four tiling materials, its gobo, and the arena The Clearing (splat map and
layout). Formats: docs/TECH_SPEC.md 9.3.

    python -I -B tools/art/make_ground.py            writes assets/tex/w01_*.png, assets/arena/w01_clearing.*
                                                     and captures/a1_ground.png (the arena as the shader would mix it)
"""
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEX = os.path.join(ROOT, 'assets', 'tex')
ARENA = os.path.join(ROOT, 'assets', 'arena')
N = 512
rng = np.random.default_rng(101)


def fbm(n, beta, seed, lo=1):
    """Tiling noise in 0..1: white noise with its spectrum shaped as 1 / f^beta."""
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


def blur(a, s):
    return ndimage.gaussian_filter(a, s, mode='wrap')


def stamps(n, count, rmin, rmax, seed, aspect=(1, 1), soft=1.0):
    """Tiling field of ellipses: returns coverage 0..1 and an id image (0 where empty)."""
    r = np.random.default_rng(seed)
    cov = np.zeros((n, n), np.float32)
    ident = np.zeros((n, n), np.float32)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    for i in range(count):
        cx, cy = r.uniform(0, n, 2)
        rad = r.uniform(rmin, rmax)
        asp = r.uniform(*aspect)
        ang = r.uniform(0, math.pi)
        dx = (xx - cx + n / 2) % n - n / 2
        dy = (yy - cy + n / 2) % n - n / 2
        u = dx * math.cos(ang) + dy * math.sin(ang)
        v = -dx * math.sin(ang) + dy * math.cos(ang)
        d = np.sqrt((u / rad) ** 2 + (v / (rad * asp)) ** 2)
        m = np.clip((1.0 - d) * rad / soft, 0, 1)
        ident = np.where(m > cov, r.uniform(0.05, 1.0), ident)
        cov = np.maximum(cov, m)
    return cov, ident


def lerp3(a, b, t):
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def save_material(k, albedo, height, rough, bump):
    """albedo sRGB float; height, rough 0..1. The normal comes from the height (bump = metres of relief over the 4 m tile)."""
    px = 4.0 / N
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * bump / (2 * px)
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * bump / (2 * px)
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
    nrh = np.stack([(-gx * nz) * 0.5 + 0.5, (gy * nz) * 0.5 + 0.5, rough, height], -1)   # image y runs down: +y in the world is up the picture
    Image.fromarray((np.clip(albedo, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w01_albedo_%d.png' % k))
    Image.fromarray((np.clip(nrh, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(TEX, 'w01_nrh_%d.png' % k))
    return albedo, nrh


os.makedirs(TEX, exist_ok=True)
os.makedirs(ARENA, exist_ok=True)
mats = []

# 0 damp earth: brown, pebbled
big, mid, fine = fbm(N, 1.8, 1), fbm(N, 1.2, 2, lo=6), fbm(N, 0.6, 3, lo=24)
peb, pid = stamps(N, 260, 2, 7, 4, aspect=(0.6, 1.0), soft=1.5)
alb = lerp3(hexc('#5E4128'), hexc('#8A6844'), np.clip(big * 1.2 - 0.1 + (fine - 0.5) * 0.5, 0, 1))
alb = alb * (0.85 + 0.3 * mid[..., None])
alb = np.where(peb[..., None] > 0.5, lerp3(hexc('#6E6860'), hexc('#A39C90'), pid), alb)
h = np.clip(0.35 * big + 0.25 * mid + 0.15 * fine + 0.45 * peb, 0, 1)
mats.append(save_material(0, alb, h, np.clip(0.72 + 0.2 * (fine - 0.5) - 0.2 * peb, 0, 1), 0.10))

# 1 moss: green, soft, lumpy
big, mid, fine = fbm(N, 2.0, 11), fbm(N, 1.4, 12, lo=5), fbm(N, 0.5, 13, lo=30)
alb = lerp3(hexc('#35601F'), hexc('#6FA034'), np.clip(mid * 1.3 - 0.15, 0, 1))
alb = alb * (0.8 + 0.4 * fine[..., None]) * (0.9 + 0.2 * big[..., None])
h = np.clip(0.5 * mid + 0.3 * big + 0.2 * fine, 0, 1)
mats.append(save_material(1, alb, h, np.clip(0.88 + 0.1 * (fine - 0.5), 0, 1), 0.12))

# 2 mud: dark, smooth, rippled
big, mid = fbm(N, 2.2, 21), fbm(N, 1.6, 22, lo=4)
alb = lerp3(hexc('#2E2018'), hexc('#4A3626'), np.clip(big * 1.4 - 0.2, 0, 1)) * (0.92 + 0.16 * mid[..., None])
h = np.clip(0.6 * big + 0.4 * mid, 0, 1)
mats.append(save_material(2, alb, h, np.clip(0.30 + 0.25 * mid, 0, 1), 0.04))

# 3 leaf litter: earth with fallen leaves
base = lerp3(hexc('#553A24'), hexc('#7A5C3A'), fbm(N, 1.6, 31))
lf, lid = stamps(N, 520, 5, 11, 32, aspect=(0.35, 0.6), soft=1.2)
cols = np.stack([hexc('#B8642A'), hexc('#D8A63A'), hexc('#8A4A22'), hexc('#6E8A30')])
pick = cols[(lid * 3.999).astype(int)]
alb = np.where(lf[..., None] > 0.5, pick * (0.75 + 0.5 * fbm(N, 0.8, 33, lo=12)[..., None]), base)
h = np.clip(0.3 * fbm(N, 1.6, 34) + 0.6 * lf, 0, 1)
mats.append(save_material(3, alb, h, np.clip(0.70 - 0.1 * lf, 0, 1), 0.06))

# gobo: the canopy's shadow, tiling over 24 m. White is sun.
cov, _ = stamps(N, 110, 12, 34, 41, aspect=(0.3, 0.6), soft=6.0)
cov2, _ = stamps(N, 20, 30, 62, 42, aspect=(0.5, 0.9), soft=10.0)
shade = np.clip(np.maximum(cov, cov2 * 0.9), 0, 1)
gobo = 1.0 - 0.80 * blur(shade, 2.0)
print('GOBO mean (the sun let through) %.2f' % float(gobo.mean()))
Image.fromarray((np.clip(gobo, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(TEX, 'w01_gobo.png'))

# ------------------------------------------------------------------ The Clearing
W, H = 64.0, 48.0                       # metres; the origin is the middle
S = 256
ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
wx = (xs + 0.5) / S * W - W / 2
wy = H / 2 - (ys + 0.5) / S * H        # row 0 is the far side (+y)
oval = (wx / 24.0) ** 2 + (wy / 17.0) ** 2            # 1 at the clearing's edge
n1, n2, n3 = fbm(S, 1.6, 51, lo=3), fbm(S, 1.5, 52, lo=3), fbm(S, 1.4, 53, lo=5)
moss = np.clip((n1 - 0.56) * 6, 0, 1) * 0.9 + np.clip((oval - 0.85) * 1.6, 0, 1) * np.clip((n1 - 0.30) * 4, 0, 1)
moss = np.clip(moss, 0, 1)
puddle = np.clip((0.345 - n3) * 14, 0, 1) * np.clip((1.15 - oval) * 4, 0, 1)
print('SPLAT moss %.2f, puddle %.3f of the arena' % (float(moss.mean()), float((puddle > 0.5).mean())))
mud = np.clip(blur(puddle, 3.0) * 1.6 + (n2 - 0.7) * 2, 0, 1)
litter = np.clip((n2 - 0.45) * 3, 0, 1) * np.clip(oval - 0.55, 0, 1.0) * (1 - moss * 0.6)
splat = np.stack([moss * (1 - mud), mud, litter * (1 - mud), np.clip(puddle * 1.5, 0, 1)], -1)
Image.fromarray((np.clip(splat, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(ARENA, 'w01_clearing_splat.png'))

r = np.random.default_rng(7)
props, blockers, lights = [], [], []


def wet_at(x, y):
    i = int(np.clip((H / 2 - y) / H * S, 0, S - 1))
    j = int(np.clip((x + W / 2) / W * S, 0, S - 1))
    return float(puddle[i, j])


def scatter(mesh, count, omin, omax, smin, smax, block=0.0, light=None):
    done = tries = 0
    while done < count and tries < count * 80:
        tries += 1
        x, y = r.uniform(-W / 2 + 1, W / 2 - 1), r.uniform(-H / 2 + 1, H / 2 - 1)
        o = (x / 24.0) ** 2 + (y / 17.0) ** 2
        if not omin <= o <= omax or wet_at(x, y) > 0.2:
            continue
        if any((x - p['x']) ** 2 + (y - p['y']) ** 2 < (block * 2.2) ** 2 for p in props if p.get('r')):
            continue
        s = float(r.uniform(smin, smax))
        p = dict(mesh=mesh if isinstance(mesh, str) else mesh[int(r.integers(len(mesh)))], x=round(float(x), 2), y=round(float(y), 2),
                 yaw=round(float(r.uniform(0, 6.283)), 2), scale=round(s, 2))
        if block:
            p['r'] = round(block * s, 2)
            blockers.append(dict(kind='circle', x=p['x'], y=p['y'], r=p['r']))
        if light:
            lights.append(dict(x=p['x'], y=p['y'], z=round(1.3 * s, 2), color=light, strength=0.5, range=3.5))
        props.append(p)
        done += 1


scatter('w01_trunk', 9, 1.25, 1.9, 0.8, 1.1, block=1.5)
scatter(['w01_rock_a', 'w01_rock_b', 'w01_rock_c'], 16, 1.02, 1.9, 0.8, 2.0, block=0.85)
scatter(['w01_rock_a', 'w01_rock_b', 'w01_rock_c'], 5, 0.25, 0.8, 0.9, 1.4, block=0.85)
scatter('w01_log', 2, 0.35, 0.7, 1.0, 1.0, block=0.0)
scatter(['w01_plant_big_a', 'w01_plant_big_b'], 60, 1.0, 2.2, 0.8, 1.5)
scatter(['w01_plant_big_a', 'w01_plant_big_b'], 8, 0.82, 1.0, 0.6, 0.9)
scatter('w01_fern', 90, 0.8, 2.2, 0.8, 1.6)
scatter('w01_fern', 12, 0.2, 0.8, 0.5, 0.8)
scatter('w01_grass', 260, 0.0, 2.0, 0.7, 1.6)
scatter('w01_bulb', 12, 0.9, 1.5, 0.9, 1.5, light='#3FE8FF')
scatter(['w01_shroom_a', 'w01_shroom_b'], 18, 0.8, 1.8, 0.7, 1.5)
for p in props:                                  # the log's blocker is a box along it
    if p['mesh'] == 'w01_log':
        blockers.append(dict(kind='box', x=p['x'], y=p['y'], yaw=p['yaw'], w=3.3, d=0.9))

spawners = []
for k in range(12):                              # burrow mounds round the clearing's edge, three a quadrant
    a = 2 * math.pi * (k + 0.5) / 12
    x, y = 21.5 * math.cos(a), 15.0 * math.sin(a)
    q = 'up' if abs(y) > abs(x) * 17 / 24 and y > 0 else 'down' if abs(y) > abs(x) * 17 / 24 else 'right' if x > 0 else 'left'
    spawners.append(dict(kind='burrow', x=round(x, 2), y=round(y, 2), quadrant=q))
for x, y in ((-30, 0), (30, 0), (0, 22), (0, -22)):
    spawners.append(dict(kind='edge', x=x, y=y))
arena = dict(
    _schema='TECH_SPEC 9.3: an arena. Metres; x right, y away from the camera; the origin is the middle.',
    name='The Clearing', world=1, size=[W, H], bounds=dict(kind='ellipse', rx=24.0, ry=17.0),
    splat='w01_clearing_splat.png', ground=['w01_albedo_%d.png', 'w01_nrh_%d.png'], gobo='w01_gobo.png',
    pod=dict(x=-9.0, y=4.5, yaw=0.0),
    sites=dict(beacon=[0.0, 0.0], nests=[[-15, 8], [15, 8], [15, -8], [-15, -8]], crates=[[-6, -6], [8, 3], [2, 10], [-12, -2]],
               haul=[[-20, -10], [-6, -4], [6, 4], [20, 10]], lamps=[[-12, 6], [0, 11], [12, 6], [12, -6], [0, -11], [-12, -6]]),
    spawners=spawners, props=props, blockers=blockers, lights=lights,
    hazards=[dict(kind='slow-ground', where='splat.mud > 0.5', speed=0.7),
             dict(kind='cloud', mesh='w01_shroom_a', note='a spore pod: shot, a slowing cloud for 4 s (CONTENT 1)')],
    weather=dict(kind='spores', density=1.0, color='#D8FF9A'))
json.dump(arena, open(os.path.join(ARENA, 'w01_clearing.json'), 'w'), indent=1)

# ------------------------------------------------------------------ what the shader would draw (a check picture, 16 px a metre)
PX = 16
gw, gh = int(W * PX), int(H * PX)
yy, xx = np.mgrid[0:gh, 0:gw]
u = (xx * N // (4 * PX)) % N
v = (yy * N // (4 * PX)) % N
# channel by channel: Pillow multiplies colour by alpha when it resizes an RGBA picture, and here alpha is wetness, not coverage
sp = np.stack([np.asarray(Image.fromarray((splat[..., c] * 255).astype(np.uint8)).resize((gw, gh), Image.BICUBIC), np.float32) / 255 for c in range(4)], -1)
w0 = np.clip(1 - sp[..., 0] - sp[..., 1] - sp[..., 2], 0, 1)
img = mats[0][0][v, u] * w0[..., None]
for k in (1, 2, 3):
    img = img + mats[k][0][v, u] * sp[..., k - 1:k]
wet = sp[..., 3:4]
img = img * (1 - 0.55 * wet) + np.array([0.05, 0.10, 0.12], np.float32) * 0.5 * wet
gy = (yy * N // (24 * PX)) % N
gx = (xx * N // (24 * PX)) % N
img = img * (0.42 + 0.58 * gobo[gy, gx][..., None])
out = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
os.makedirs(os.path.join(ROOT, 'captures'), exist_ok=True)
out.save(os.path.join(ROOT, 'captures', 'a1_ground.png'))
print('GROUND wrote 4 materials, gobo, splat, arena: %d props, %d blockers, %d spawners, %d lights' % (len(props), len(blockers), len(spawners), len(lights)))
