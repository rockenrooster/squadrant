"""Pack A1's effect atlas: every flipbook and decal of ART_DIRECTION 6, drawn with numpy.

    python -I -B tools/art/make_fx.py        writes assets/fx/fx_atlas.png (2048 x 2048, straight alpha), assets/fx/fx.json
                                             and captures/a1_fx.png (the atlas over dark grey, to look at)

Additive sprites ("add") store their light in RGB with alpha = the brightest channel; the engine multiplies them up into
HDR and by a tint. Alpha sprites ("alpha") are white or grey shapes the engine tints (goo by the fauna's glow colour,
rings by the seat's colour, telegraphs red). Frames run left to right, top to bottom.
"""
import json
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'assets', 'fx')
os.makedirs(OUT, exist_ok=True)
SIZE = 2048
items = []          # name, rgba float array (h, w, 4), cols, rows, frames, fps, blend, pivot


def noise3(frames, n, beta, seed):
    """Noise in 0..1, shape (frames, n, n), smooth and tiling in all three directions."""
    r = np.random.default_rng(seed)
    f = np.fft.fftn(r.standard_normal((frames, n, n)))
    kt, ky, kx = np.meshgrid(np.fft.fftfreq(frames) * frames * (n / frames) * 0.5, np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij')
    k = np.sqrt(kt * kt + ky * ky + kx * kx)
    k[0, 0, 0] = 1
    a = np.real(np.fft.ifftn(f / k ** beta))
    a -= a.min()
    return (a / a.max()).astype(np.float32)


def grid(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return (x + 0.5) / n * 2 - 1, (y + 0.5) / n * 2 - 1        # -1..1, y down


def ramp(v, stops):
    """v in 0..1 to RGB through (position, (r, g, b)) stops."""
    out = np.zeros(v.shape + (3,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        t = np.clip((v - p0) / (p1 - p0), 0, 1)[..., None]
        seg = (v >= p0)[..., None]
        out = np.where(seg, np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t, out)
    return out


def additive(rgb):
    return np.concatenate([rgb, rgb.max(-1, keepdims=True)], -1)


def sheet(frames, cols):
    rows = (len(frames) + cols - 1) // cols
    h, w, _ = frames[0].shape
    out = np.zeros((rows * h, cols * w, 4), np.float32)
    for i, f in enumerate(frames):
        out[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = f
    return out, cols, rows


def put(name, frames, cols, fps, blend, pivot=(0.5, 0.5)):
    img, c, r = sheet(frames, cols)
    items.append((name, img, c, r, len(frames), fps, blend, pivot))


FIRE = [(0.0, (0, 0, 0)), (0.18, (0.55, 0.04, 0.0)), (0.5, (1.0, 0.36, 0.03)), (0.8, (1.0, 0.82, 0.3)), (1.0, (1.0, 1.0, 0.9))]

# ---- fire: a puff that swells, rises and breaks up (16 frames)
n = 128
x, y = grid(n)
nz = noise3(32, n, 1.7, 1)
fr = []
for f in range(16):
    t = f / 15
    rad = 0.35 + 0.55 * t ** 0.6
    d = np.sqrt(x * x + (y + 0.25 * t) ** 2 * 1.1) / rad
    q = np.roll(nz[f * 2], int(f * 5), axis=0)
    v = np.clip((1.0 - d) * 1.5 + (q - 0.5) * (0.9 + 1.6 * t), 0, 1) * (1.0 - t ** 2.2) * min(1.0, 0.45 + f * 0.35)
    fr.append(additive(ramp(np.clip(v, 0, 1), FIRE)))
put('fire', fr, 8, 24, 'add')

# ---- smoke: grey, lit from the top left, thinning (16 frames)
nz = noise3(32, n, 2.0, 2)
fr = []
for f in range(16):
    t = f / 15
    rad = 0.40 + 0.5 * t ** 0.7
    d = np.sqrt(x * x + y * y) / rad
    dens = np.clip((1.0 - d) * 1.6 + (nz[f * 2] - 0.5) * (1.0 + t), 0, 1)
    a = ndimage.gaussian_filter(np.clip(dens * 1.4, 0, 1), 1.5) * (1.0 - t) ** 1.3 * min(1.0, 0.3 + f * 0.4)
    gx, gy = np.gradient(ndimage.gaussian_filter(dens, 7))[::-1]
    shade = np.clip(0.52 + (gx + gy) * 7.0, 0.25, 0.9)      # lit from the top left, as the sun
    fr.append(np.stack([shade, shade, shade * 1.03, a], -1))
put('smoke', fr, 8, 12, 'alpha')

# ---- explosion: a white core, an orange ball that tears, red tatters (16 frames)
n = 192
x, y = grid(n)
nz = noise3(32, n, 1.6, 3)
fr = []
for f in range(16):
    t = f / 15
    rad = 0.25 + 0.72 * (1 - (1 - t) ** 3)
    d = np.sqrt(x * x + y * y) / rad
    heat = 1.0 - 0.9 * t
    v = np.clip((1.0 - d ** 2) * (1.4 - t) + (nz[f * 2] - 0.5) * (0.5 + 2.2 * t), 0, 1) * heat
    v = v * np.clip((1.0 - d) * 6, 0, 1)
    if f < 2:
        v = np.maximum(v, np.clip(1.25 - d * (1.2 + f), 0, 1))
    fr.append(additive(ramp(np.clip(v, 0, 1), FIRE)))
put('explosion', fr, 8, 30, 'add')

# ---- splash: drops flying out of a hit (8 frames, white: tinted by the fauna's colour)
n = 128
x, y = grid(n)
r = np.random.default_rng(4)
drops = [(r.uniform(0, 6.283), r.uniform(0.45, 1.0), r.uniform(0.05, 0.13)) for _ in range(16)]
fr = []
for f in range(8):
    t = (f + 1) / 8
    a = np.clip((0.30 * (1 - t) - np.sqrt(x * x + y * y)) * 14, 0, 1)
    for ang, sp, sz in drops:
        cx, cy = math.cos(ang) * sp * t * 0.85, math.sin(ang) * sp * t * 0.85 + 0.25 * t * t
        s = sz * (1.0 - 0.75 * t)
        u = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang)
        w = -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)
        a = np.maximum(a, np.clip((1.0 - np.sqrt((u / (s * 1.8)) ** 2 + (w / s) ** 2)) * 5, 0, 1))
    core = np.clip(a * 1.2, 0, 1)
    fr.append(np.stack([0.75 + 0.25 * core, 0.75 + 0.25 * core, 0.75 + 0.25 * core, a], -1))
put('splash', fr, 8, 24, 'alpha')

# ---- muzzle flash: four variations of a star whose long tongue points along +x; the pivot is the muzzle
n = 128
x, y = grid(n)
fr = []
for v in range(4):
    r = np.random.default_rng(10 + v)
    xx = x + 0.72
    tongue = np.exp(-(y / (0.07 + 0.10 * np.clip(xx, 0, 2))) ** 2) * np.clip(1.0 - xx / r.uniform(1.25, 1.6), 0, 1) * (xx > 0)
    img = tongue * 1.2 + np.exp(-(xx * xx + y * y) / 0.018) * 1.5
    for k in range(5):
        a = r.uniform(-1.3, 1.3)
        L = r.uniform(0.35, 0.75)
        u = xx * math.cos(a) + y * math.sin(a)
        w = -xx * math.sin(a) + y * math.cos(a)
        img += np.exp(-(w / (0.03 + 0.05 * np.clip(u, 0, 2))) ** 2) * np.clip(1.0 - u / L, 0, 1) * (u > 0) * 0.9
    img = np.clip(img, 0, 1)
    fr.append(additive(ramp(img, [(0.0, (0, 0, 0)), (0.4, (1.0, 0.55, 0.12)), (0.8, (1.0, 0.9, 0.55)), (1.0, (1, 1, 1))])))
put('flash', fr, 4, 30, 'add', pivot=(0.14, 0.5))

# ---- single sprites
n = 128
x, y = grid(n)
d = np.sqrt(x * x + y * y)
g = np.clip(1 - d, 0, 1) ** 2.2
put('glow', [additive(np.stack([g, g, g], -1))], 1, 0, 'add')
n = 256
x, y = grid(n)
d = np.sqrt(x * x + y * y)
ring = np.exp(-((d - 0.86) / 0.035) ** 2) + 0.35 * np.exp(-((d - 0.80) / 0.11) ** 2) * (d < 0.86)
put('ring', [additive(np.stack([np.clip(ring, 0, 1)] * 3, -1))], 1, 0, 'add')
tele = np.clip((0.93 - d) * 40, 0, 1) * 0.30 + np.clip(1 - np.abs(d - 0.93) / 0.035, 0, 1) * 0.9
put('telegraph_disc', [np.stack([np.ones_like(d)] * 3 + [np.clip(tele, 0, 1)], -1)], 1, 0, 'alpha')
fr = []
for notches in (1, 2, 3, 4):                     # the ring under a hero: the seat's number is cut into it (ART_DIRECTION 2)
    a = np.clip(1 - np.abs(d - 0.88) / 0.05, 0, 1) ** 0.8
    ang = np.arctan2(y, x)                       # notches start at the bottom of the ring
    for k in range(notches):
        c = math.pi / 2 + (k - (notches - 1) / 2) * 0.26
        a = a * np.clip((np.abs(np.angle(np.exp(1j * (ang - c)))) - 0.055) * 60, 0, 1)
    halo = 0.22 * np.exp(-((d - 0.88) / 0.10) ** 2)
    fr.append(np.stack([np.ones_like(d)] * 3 + [np.clip(a + halo, 0, 1)], -1))
put('seat_ring', fr, 4, 0, 'alpha')
fr = []
for v in range(2):                               # scorch: black, ragged, with a burnt-brown rim
    nzs = noise3(2, n, 1.8, 20 + v)[0]
    e = np.clip((0.78 - d + (nzs - 0.5) * 0.7) * 5, 0, 1)
    rgb = np.stack([0.05 + 0.10 * (1 - e)] * 2 + [0.04 + 0.05 * (1 - e)], -1)
    fr.append(np.concatenate([rgb, (e * 0.92)[..., None]], -1))
put('scorch', fr, 2, 0, 'alpha')
n = 128
x, y = grid(n)
d = np.sqrt(x * x + y * y)
fr = []
for v in range(4):                               # goo: a wet blot with a pale glint (white: tinted)
    nzs = noise3(2, n, 1.5, 30 + v)[0]
    e = np.clip((0.62 - d + (nzs - 0.5) * 0.95) * 7, 0, 1)
    glint = np.clip((ndimage.gaussian_filter(e, 4) - 0.82) * 10, 0, 1) * np.clip((nzs - 0.55) * 6, 0, 1)
    base = 0.55 + 0.25 * nzs
    rgb = np.stack([np.clip(base + glint, 0, 1)] * 3, -1)
    fr.append(np.concatenate([rgb, (e * 0.9)[..., None]], -1))
put('goo', fr, 4, 0, 'alpha')
nzs = noise3(2, n, 1.2, 40)[0]
frost = np.clip((0.8 - d + (nzs - 0.5) * 0.8) * 4, 0, 1) * (0.45 + 0.55 * np.clip((nzs - 0.4) * 4, 0, 1))
put('frost', [np.stack([np.full_like(d, 0.92)] * 2 + [np.ones_like(d), frost * 0.8], -1)], 1, 0, 'alpha')


def strip(w, h, fn):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return fn((xx + 0.5) / w, (yy + 0.5) / h * 2 - 1)


s = strip(64, 16, lambda u, v: np.exp(-(v / 0.35) ** 2) * u ** 1.5)
put('spark', [additive(np.stack([s, s * 0.85, s * 0.5], -1))], 1, 0, 'add', pivot=(1.0, 0.5))
s = strip(128, 16, lambda u, v: np.exp(-(v / 0.42) ** 2) * np.clip(u * 1.6, 0, 1) * np.clip((1 - u) * 14, 0, 1))
core = strip(128, 16, lambda u, v: np.exp(-(v / 0.16) ** 2) * np.clip(u * 2 - 0.6, 0, 1))
put('tracer', [np.stack([np.clip(s * 0.8 + core, 0, 1)] * 3 + [np.clip(s + core, 0, 1)], -1)], 1, 0, 'add', pivot=(1.0, 0.5))
r = np.random.default_rng(50)
path = ndimage.gaussian_filter1d(r.standard_normal(256) * 0.9, 3) * 0.55
yy, xx = np.mgrid[0:32, 0:256].astype(np.float32)
v = (yy + 0.5) / 32 * 2 - 1 - path[None, :].astype(np.float32) * 0.5
b = np.exp(-(v / 0.10) ** 2) + 0.35 * np.exp(-(v / 0.40) ** 2)
put('bolt', [additive(np.stack([np.clip(b * 0.6, 0, 1), np.clip(b * 0.85, 0, 1), np.clip(b, 0, 1)], -1))], 1, 0, 'add', pivot=(0.0, 0.5))
s = strip(256, 64, lambda u, v: np.clip(1 - np.abs(v), 0, 1) ** 0.6 * (0.30 + 0.6 * (np.abs(v) > 0.82)) * np.clip((1 - u) * 20, 0, 1))
put('telegraph_line', [np.stack([np.ones_like(s)] * 3 + [np.clip(s, 0, 1)], -1)], 1, 0, 'alpha', pivot=(0.0, 0.5))
s = strip(256, 16, lambda u, v: np.exp(-(v / 0.4) ** 2) * (np.sin(u * math.pi * 16) > -0.3) * (1 - u) ** 0.7)
put('quadrant_line', [np.stack([np.ones_like(s)] * 3 + [np.clip(s * 0.7, 0, 1)], -1)], 1, 0, 'alpha', pivot=(0.0, 0.5))
yy, xx = np.mgrid[0:256, 0:32].astype(np.float32)
p = np.exp(-(((xx + 0.5) / 32 * 2 - 1) / 0.5) ** 2) * ((yy + 0.5) / 256) ** 0.8
put('pillar', [additive(np.stack([p] * 3, -1))], 1, 0, 'add', pivot=(0.5, 1.0))
yy, xx = np.mgrid[0:256, 0:64].astype(np.float32)
p = np.exp(-(((xx + 0.5) / 64 * 2 - 1) / 0.6) ** 2) * np.sin((yy + 0.5) / 256 * math.pi) ** 0.7 * 0.6
put('sun_shaft', [additive(np.stack([p, p * 0.92, p * 0.75], -1))], 1, 0, 'add', pivot=(0.5, 1.0))
n = 32
x, y = grid(n)
d = np.sqrt(x * x + y * y)
s = np.clip(1 - d, 0, 1) ** 1.5
put('spore', [additive(np.stack([s] * 3, -1))], 1, 0, 'add')
tri = np.clip((0.8 - np.abs(x) * 1.6 - y * 0.8) * 6, 0, 1) * np.clip((y + 0.85) * 6, 0, 1)
put('shard', [np.stack([np.ones_like(tri)] * 3 + [tri], -1)], 1, 0, 'alpha')
cas = np.clip((0.26 - np.abs(y)) * 14, 0, 1) * np.clip((0.78 - np.abs(x)) * 14, 0, 1)
put('casing_decal', [np.stack([0.80 + 0.15 * (y < 0), 0.62 + 0.15 * (y < 0), np.full_like(cas, 0.22), cas], -1)], 1, 0, 'alpha')

# ---- pack: tallest first, in rows
atlas = np.zeros((SIZE, SIZE, 4), np.float32)
meta = {}
cx = cy = rowh = 0
PAD = 2
for name, img, cols, rows, frames, fps, blend, pivot in sorted(items, key=lambda it: -it[1].shape[0]):
    h, w, _ = img.shape
    if cx + w > SIZE:
        cx, cy, rowh = 0, cy + rowh + PAD, 0
    assert cy + h <= SIZE, 'the atlas is full at ' + name
    atlas[cy:cy + h, cx:cx + w] = img
    meta[name] = dict(rect=[cx, cy, w, h], cols=cols, rows=rows, frames=frames, fps=fps, blend=blend, pivot=list(pivot))
    cx += w + PAD
    rowh = max(rowh, h)
a8 = (np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(a8, 'RGBA').save(os.path.join(OUT, 'fx_atlas.png'))
json.dump(dict(_schema='TECH_SPEC 9.3: rect is x, y, w, h in pixels of fx_atlas.png (y down); frames run left to right, top to bottom; '
                       'pivot is a fraction of one frame; blend add = light (alpha is its brightest channel), alpha = a white or grey shape to tint',
               atlas='fx_atlas.png', size=SIZE, sprites=meta), open(os.path.join(OUT, 'fx.json'), 'w'), indent=1)
used = cy + rowh
view = atlas[:used]
bg = np.full(view.shape[:2] + (3,), 0.16, np.float32)
al = view[..., 3:4]
show = np.where(np.isin(np.zeros(1), 0), bg * (1 - al) + view[..., :3] * al, bg)
os.makedirs(os.path.join(ROOT, 'captures'), exist_ok=True)
Image.fromarray((np.clip(show, 0, 1) * 255).astype(np.uint8)).save(os.path.join(ROOT, 'captures', 'a1_fx.png'))
print('FX wrote %d sprites, %d of %d rows used' % (len(meta), used, SIZE))
