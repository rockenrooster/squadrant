"""Pack A10's meshes and clips: world 7, Glasswind Canyon. The Facets (Shardling, Prism, Mirage, Lancer, Geode), the
supervisor The Gem, the boss Facet and its mirror pillar, and the canyon's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w07.py [-- --only shardling,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body glass #F0F4FF, second lilac #B8A0FF, glow cyan
#3AF0FF (ART_DIRECTION 2). The canyon's own crystal is a deeper lilac and never glows by itself (its light is a fixed
light): the palest, sharpest thing on the red sand is always a Facet.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

GLASS, LILAC, CYAN, SLATE, SAND, DEEP, HAZ = '#F0F4FF', '#B8A0FF', '#3AF0FF', '#5A5260', '#A84E34', '#8A70D8', '#FFB01E'


def mats7(m):
    m.mat('shell', lin('#BCC6DC'), rough=0.18, coat=0.6)       # greyer than #F0F4FF: at full white Facet burnt out to a blank shape under the sun
    m.mat('shell2', lin(LILAC), rough=0.25, coat=0.5)
    m.mat('sac', lin(CYAN), rough=0.20, glow=2.0, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('rock', lin(SLATE), rough=0.6)
    m.mat('mirror', (0.9, 0.92, 1.0), rough=0.04, metal=1.0)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def hexc(m, bone, mat, a, b, r, tip=0.35, seg=6):
    """A crystal: a six-sided prism from a to b with a point beyond b."""
    a, b = V(a), V(b)
    m.cyl(bone, mat, r, r * 0.92, a, b, seg=seg)
    m.cyl(bone, mat, r * 0.92, 0.01, b, b + (b - a).normalized() * (r * 2.2 * tip / 0.35), seg=seg)


# ------------------------------------------------------------------ Shardling: hits hardest, dies easiest, hurts its own
def shardling():
    m = Model('shardling')
    m.bone('body', None, (0, 0, 0.35))
    mats7(m)
    m.sph('body', 'sac', 0.16, (0, 0, 0.38), seg=6)
    for k, (dx, dy, dz, r) in enumerate(((0.5, 0, 0.25, 0.11), (-0.35, 0.2, 0.55, 0.1), (-0.35, -0.2, 0.55, 0.1), (-0.1, 0, 0.75, 0.12), (0.25, 0.25, 0.4, 0.08), (0.25, -0.25, 0.4, 0.08))):
        hexc(m, 'body', 'shell' if k % 2 == 0 else 'shell2', (0.05 * dx, 0.05 * dy, 0.36), (dx * 0.8, dy * 0.8, 0.36 + dz * 0.8), r, seg=5)
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.03, (0.3, sy * 0.07, 0.42), seg=5)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.15, -0.15)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.1, 0.32)), V((lx * 1.6, sy * 0.32, 0.36)), V((lx * 2.0, sy * 0.4, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.035, 0.012), mats=('shell2', 'shell'))
    m.attach_pt('mouth', 'body', (0.45, 0, 0.5))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.6, lift=0.35)
        p['body'] = R(y=0.15, d=(0, 0, 0.04 * sin01(2 * t)))
        return p

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.6 * k, d=(0.3 * k, 0, 0.1 * k))}

    clips(m, [('idle', 20, 30, True, lambda t: {'body': R(z=0.15 * sin01(t), d=(0, 0, 0.02 * sin01(t)))}), ('run', 8, 30, True, run), ('attack', 8, 30, False, attack),
              ('hit', 4, 30, False, lambda t: {'body': R(y=-0.4 * (1 - t))})])


# ------------------------------------------------------------------ Prism: your gun is its gun
def prism():
    m = Model('prism')
    m.bone('body', None, (0, 0, 1.5))
    m.bone('face', 'body', (0.35, 0, 1.5))
    mats7(m)
    m.cyl('body', 'shell2', 0.62, 0.62, (-0.1, 0, 0.95), (-0.1, 0, 2.05), seg=3)                 # a three-sided prism, an edge to the back
    m.cyl('body', 'shell2', 0.62, 0.02, (-0.1, 0, 2.05), (-0.1, 0, 2.45), seg=3)
    m.cyl('body', 'shell2', 0.62, 0.02, (-0.1, 0, 0.95), (-0.1, 0, 0.55), seg=3)
    m.box('face', 'mirror', (0.06, 1.0, 1.06), (0.24, 0, 1.5))                                    # the front face: what sends the bullets back
    for z in (0.95, 2.05):
        m.box('face', 'sac', (0.08, 1.04, 0.05), (0.25, 0, z))
    m.sph('body', 'sac', 0.14, (-0.1, 0, 2.5), seg=6)
    m.sph('body', 'sac', 0.1, (-0.1, 0, 0.5), seg=5)
    for sy in (-1, 1):
        m.sph('face', 'eye', 0.04, (0.29, sy * 0.4, 1.9), seg=5)
    m.attach_pt('mouth', 'face', (0.3, 0, 1.5))
    out(m, bevel=0.0, ground=False)

    def idle(t):
        return {'body': R(d=(0, 0, 0.08 * sin01(t)))}

    def attack(t):                                    # the return: the face flares forward
        k = math.sin(pi * t)
        return {'body': R(y=-0.15 * k), 'face': R(d=(0.12 * k, 0, 0))}

    clips(m, [('idle', 40, 30, True, idle), ('run', 40, 30, True, lambda t: {'body': R(y=0.12, d=(0, 0, 0.06 * sin01(t)))}), ('attack', 8, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'body': R(y=-0.2 * (1 - t), d=(-0.1 * (1 - t), 0, 0))})])


# ------------------------------------------------------------------ Mirage: you must find it
def mirage():
    m = Model('mirage')
    m.bone('body', None, (0, 0, 0.9))
    m.bone('head', 'body', (0, 0, 1.45))
    m.bone('halo', 'body', (0, 0, 1.55))
    mats7(m)
    m.cyl('body', 'shell2', 0.2, 0.5, (0, 0, 1.4), (0, 0, 0.15), seg=7)                           # a robe of crystal that does not touch the ground
    m.cyl('body', 'shell', 0.5, 0.05, (0, 0, 0.15), (0, 0, -0.0), seg=7)
    m.sph('body', 'sac', 0.13, (0.24, 0, 1.15), seg=6)                                           # the glint: the real one's flares before it fires (its copies' do not)
    hexc(m, 'head', 'shell', (0, 0, 1.4), (0, 0, 1.85), 0.17)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.035, (0.15, sy * 0.07, 1.68), seg=5)
        m.box('body', 'shell', (0.5, 0.04, 0.7), (-0.1, sy * 0.42, 1.0), rot=(sy * 0.35, 0, sy * 0.3))
    for k in range(5):                                                                            # five shards in a halo: its volley
        a = k * 1.2566
        c, s_ = math.cos(a), math.sin(a)
        hexc(m, 'halo', 'shell', (0.62 * c, 0.62 * s_, 1.5), (0.62 * c, 0.62 * s_, 1.85), 0.05, seg=4)
    m.attach_pt('mouth', 'body', (0.3, 0, 1.2))
    out(m, bevel=0.0, ground=False)

    def idle(t):
        return {'body': R(d=(0, 0, 0.06 * sin01(t))), 'halo': R(z=2 * pi * t)}

    def run(t):
        return {'body': R(y=0.15, d=(0, 0, 0.05 * sin01(t))), 'halo': R(z=2 * pi * t)}

    def special(t):                                   # the glint, 0.5 s: it straightens and the halo stops and lifts
        k = math.sin(pi * 0.5 * t)
        return {'body': R(y=-0.1 * k, d=(0, 0, 0.1 * k)), 'halo': R(d=(0, 0, 0.25 * k)), 'head': R(y=-0.2 * k)}

    def attack(t):                                    # the volley: the halo tips forward and is thrown
        k = min(1.0, t * 3.0)
        return {'body': R(y=0.2 * k, d=(0, 0, 0.1)), 'halo': R(y=1.3 * k, d=(0.5 * k, 0, 0.25 - 0.2 * k))}

    clips(m, [('idle', 40, 30, True, idle), ('run', 30, 30, True, run), ('special', 15, 30, False, special), ('attack', 10, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'body': R(y=-0.3 * (1 - t), d=(-0.1 * (1 - t), 0, 0))})])


# ------------------------------------------------------------------ Lancer: a sniper you can see thinking
def lancer():
    m = Model('lancer')
    m.bone('body', None, (0, 0, 1.0))
    m.bone('lance', 'body', (0, 0, 1.25))
    mats7(m)
    m.sph('body', 'shell2', 0.3, (0, 0, 1.05), scale=(1, 1, 0.8), seg=8)
    m.cyl('body', 'rock', 0.34, 0.34, (0, 0, 0.92), (0, 0, 0.98), seg=8)
    hexc(m, 'lance', 'shell', (-0.7, 0, 1.3), (1.5, 0, 1.3), 0.11, tip=0.6)                       # the lance, 2.6 m
    m.cyl('lance', 'sac', 0.125, 0.125, (0.2, 0, 1.3), (0.3, 0, 1.3), seg=6)
    m.cyl('lance', 'sac', 0.125, 0.125, (0.8, 0, 1.3), (0.9, 0, 1.3), seg=6)
    m.sph('lance', 'sac', 0.16, (-0.75, 0, 1.3), seg=6)
    m.sph('lance', 'eye', 0.05, (1.95, 0, 1.3), seg=5)
    hips, gp = [], []
    for k, a in enumerate((0.0, 2.094, -2.094)):
        c, s_ = math.cos(a + pi), math.sin(a + pi)
        hips.append(('g%d' % k, V((0.2 * c, 0.2 * s_, 0.95)), V((0.6 * c, 0.6 * s_, 1.0)), V((0.85 * c, 0.85 * s_, 0.0))))
        gp.append(('g%d' % k, 1 if s_ >= 0 else -1, k * 2.094))
    legs(m, hips, r=(0.05, 0.02), mats=('shell2', 'shell'))
    m.attach_pt('mouth', 'lance', (2.0, 0, 1.3))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.3, lift=0.25)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        return p

    def idle(t):
        return {'lance': R(z=0.25 * sin01(t), y=-0.15)}

    def windup(t):                                    # the line tracks, then locks: the lance comes level and draws back
        return {'lance': R(y=-0.15 + 0.15 * t, d=(-0.25 * t, 0, 0)), 'body': R(d=(0, 0, -0.05 * t))}

    def attack(t):
        k = 1.0 - min(1.0, t * 2.0)
        return {'lance': R(d=(-0.25 - 0.3 * k, 0, 0), y=-0.1 * k), 'body': R(y=-0.15 * k, d=(-0.1 * k, 0, -0.05))}

    clips(m, [('idle', 50, 30, True, idle), ('run', 16, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 12, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'body': R(y=-0.2 * (1 - t), d=(-0.1 * (1 - t), 0, 0))})])


# ------------------------------------------------------------------ Geode (and The Gem): a boulder with a weak moment
def geode(name='geode', s=1.0):
    boss = name != 'geode'
    m = Model(name)

    def P(x, y, z):
        return (x * s, y * s, z * s)
    m.bone('body', None, P(0, 0, 1.0))
    m.bone('shell_l', 'body', P(0, 0.1, 1.0))
    m.bone('shell_r', 'body', P(0, -0.1, 1.0))
    mats7(m)
    m.sph('body', 'sac', 0.62 * s, P(0, 0, 1.0), seg=12)                                          # the core: a cyan seam between the halves, bare when it cracks open
    for k in range(6):
        a = k * 1.047
        hexc(m, 'body', 'shell', P(0.3 * math.cos(a), 0, 1.0 + 0.3 * math.sin(a)), P(0.62 * math.cos(a), 0, 1.0 + 0.62 * math.sin(a)), 0.09 * s, seg=5)
    rr = random.Random(5)
    for sn, sy in (('l', 1), ('r', -1)):
        b = 'shell_' + sn
        m.blob(b, 'rock', 1.0 * s, P(0, sy * 0.52, 1.0), scale=(1.0, 0.5, 1.0), rough=0.16, freq=1.5 / s, sub=3, seed=3.0 + sy)
        for k in range(5):
            a = rr.uniform(0, 6.28)
            c = V(P(0.75 * math.cos(a), sy * 0.75, 1.0 + 0.75 * math.sin(a)))
            hexc(m, b, 'shell2', c, c + V(P(0.25 * math.cos(a), sy * 0.3, 0.25 * math.sin(a))), 0.08 * s, seg=5)
    if boss:                                                                                      # The Gem: cut and set, a crown of glass round its seam
        for k in range(8):
            a = k * 0.785
            hexc(m, 'body', 'shell', P(0.6 * math.cos(a), 0, 1.0 + 0.6 * math.sin(a)), P(1.2 * math.cos(a), 0, 1.0 + 1.2 * math.sin(a)), 0.1 * s, seg=5)
        for sy in (-1, 1):
            m.sph('shell_l' if sy > 0 else 'shell_r', 'sac', 0.2 * s, P(0, sy * 1.02, 1.0), seg=6)
    m.attach_pt('mouth', 'body', P(1.0, 0, 1.0))
    out(m, bevel=0.0)

    def halves(k):                                    # +1: cracked open
        return {'shell_l': R(x=-0.5 * k, d=(0, 0.45 * s * k, -0.25 * s * k)), 'shell_r': R(x=0.5 * k, d=(0, -0.45 * s * k, -0.25 * s * k))}

    def idle(t):
        p = halves(0.03 + 0.02 * sin01(t))
        p['body'] = R(y=0.05 * sin01(t))
        return p

    def roll(t):
        p = halves(0.0)
        p['body'] = R(y=2 * pi * t)
        return p

    def windup(t):                                    # it rocks back before a roll
        p = halves(0.0)
        p['body'] = R(y=-0.6 * math.sin(pi * 0.5 * t), d=(-0.2 * s * t, 0, 0))
        return p

    def special(t):                                   # cracked open, 3 s: the core bare, the halves shivering
        p = halves(1.0 + 0.04 * math.sin(t * 30))
        p['body'] = R(d=(0, 0, -0.3 * s))
        return p

    def hit(t):
        p = halves(0.1 * (1 - t))
        return p

    clips(m, [('idle', 40, 30, True, idle), ('run', 12, 30, True, roll), ('windup', 15, 30, False, windup), ('attack', 12, 30, True, roll),
              ('special', 30, 30, True, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Facet and its mirror pillars
def mirror_pillar():
    m = Model('mirror_pillar')
    m.bone('root')
    m.bone('head', 'root', (0, 0, 0.5))
    mats7(m)
    m.cyl('root', 'rock', 0.95, 0.8, (0, 0, 0), (0, 0, 0.5), seg=8)
    m.cyl('head', 'shell2', 0.25, 0.25, (0, 0, 0.5), (0, 0, 0.8), seg=6)
    m.box('head', 'mirror', (0.12, 1.9, 2.0), (0, 0, 1.85))                                       # the mirror: it faces +x, and turns an eighth when it is shot
    m.box('head', 'shell2', (0.2, 2.0, 0.12), (0, 0, 0.85))
    m.box('head', 'shell2', (0.2, 2.0, 0.12), (0, 0, 2.87))
    for sy in (-1, 1):
        m.box('head', 'shell2', (0.2, 0.12, 2.0), (0, sy * 0.98, 1.85))
    m.cyl('head', 'sac', 0.16, 0.01, (0.1, 0, 3.0), (0.7, 0, 3.0), seg=5)                         # a cyan pointer on top: which way it faces, read from above
    m.sph('head', 'sac', 0.15, (0, 0, 3.0), seg=6)
    m.attach_pt('mouth', 'head', (0.1, 0, 1.85))
    out(m, bevel=0.0)
    clips(m, [('idle', 30, 30, True, lambda t: {'head': R(d=(0, 0, 0.02 * sin01(t)))}), ('hit', 5, 30, False, lambda t: {'head': R(y=0.15 * (1 - t))}),
              ('special', 8, 30, False, lambda t: {'head': R(z=(pi / 4) * t)})])


def facet():
    m = Model('facet')
    m.bone('root')
    m.bone('body', 'root', (0, 0, 0.5))
    m.bone('ring', 'body', (0, 0, 3.2))
    mats7(m)
    rr = random.Random(31)
    for k in range(9):                                                                            # a bed of crystal it grows from
        a, d = k * 0.7, 1.4 + 0.35 * (k % 3)
        hexc(m, 'root', 'shell2', (d * math.cos(a), d * math.sin(a), -0.1), (d * 1.25 * math.cos(a), d * 1.25 * math.sin(a), 0.8 + 0.4 * (k % 2)), 0.3, seg=6)
    m.cyl('root', 'rock', 2.4, 2.0, (0, 0, -0.1), (0, 0, 0.4), seg=10)
    m.cyl('body', 'shell', 1.25, 1.5, (0, 0, 0.4), (0, 0, 4.3), seg=6)                            # the crystal itself, 6.4 m
    m.cyl('body', 'shell', 1.5, 0.02, (0, 0, 4.3), (0, 0, 6.4), seg=6)
    for k in range(6):
        a = k * 1.047 + 0.52
        m.box('body', 'shell2', (0.1, 0.12, 3.9), (1.38 * math.cos(a), 1.38 * math.sin(a), 2.35), rot=(0, 0, a))
    m.cyl('body', 'shell2', 0.95, 0.95, (1.05, 0, 3.3), (1.4, 0, 3.3), seg=10)                    # the eye's socket, and the eye: where the beam leaves, and where its own beam must land
    m.sph('body', 'sac', 0.75, (1.3, 0, 3.3), scale=(0.6, 1, 1), seg=12)
    m.sph('body', 'eye', 0.25, (1.72, 0, 3.3), seg=8)
    for k in range(4):
        a = k * 1.57 + 0.4
        m.sph('body', 'sac', 0.22, (1.0 * math.cos(a), 1.0 * math.sin(a), 5.0), seg=6)
    for k in range(6):                                                                            # six shards in orbit
        a = k * 1.047
        c, s_ = math.cos(a), math.sin(a)
        hexc(m, 'ring', 'shell', (2.7 * c, 2.7 * s_, 2.7), (2.7 * c, 2.7 * s_, 3.7), 0.2, seg=5)
        m.sph('ring', 'sac', 0.12, (2.7 * c, 2.7 * s_, 2.55), seg=5)
    m.attach_pt('mouth', 'body', (1.8, 0, 3.3))
    out(m, bevel=0.0)

    def idle(t):
        return {'body': R(d=(0, 0, 0.1 * sin01(t))), 'ring': R(z=2 * pi * t)}

    def windup(t):                                    # the shards draw in and rise
        k = math.sin(pi * 0.5 * t)
        return {'body': R(y=-0.05 * k), 'ring': R(z=2 * pi * t * 2, d=(0, 0, 1.2 * k))}

    def attack(t):                                    # the beam, a loop for as long as it burns: it leans into it
        return {'body': R(y=0.06 + 0.01 * math.sin(t * 40)), 'ring': R(z=2 * pi * t * 3, d=(0, 0, 1.2))}

    def special(t):                                   # its own beam has found it: tipped back, the shards fallen round its foot
        return {'body': R(y=-0.3 + 0.02 * sin01(t * 3)), 'ring': R(z=0.3, d=(0, 0, -2.5))}

    clips(m, [('idle', 90, 30, True, idle), ('run', 90, 30, True, idle), ('windup', 36, 30, False, windup), ('attack', 30, 30, True, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, lambda t: {'body': R(x=0.05 * (1 - t))})])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    rr = random.Random(77)

    def P(name):
        m = Model(name)
        m.bone('root')
        m.mat('crystal', lin(DEEP), rough=0.15, coat=0.7)
        m.mat('crystal2', lin(LILAC), rough=0.2, coat=0.6)
        m.mat('glass', lin('#DCE4F4'), rough=0.1, coat=0.8)
        m.mat('slate', lin(SLATE), rough=0.6)
        m.mat('slate2', lin('#3A3440'), rough=0.65)
        m.mat('sand', lin(SAND), rough=0.9)
        return m

    def cluster(m, n, h, r, spread, seed, mats=('crystal', 'crystal2')):
        q = random.Random(seed)
        hexc(m, 'root', mats[0], (0, 0, -0.1), (0.05 * h, 0, h * 0.8), r)
        for k in range(n):
            a = k * 6.283 / n + q.uniform(-0.3, 0.3)
            d = spread * q.uniform(0.6, 1.0)
            hh = h * q.uniform(0.3, 0.6)
            hexc(m, 'root', mats[(k + 1) % 2], (d * 0.5 * math.cos(a), d * 0.5 * math.sin(a), -0.1), (d * math.cos(a) * 1.3, d * math.sin(a) * 1.3, hh), r * q.uniform(0.45, 0.7))

    for v in range(2):
        m = P('w07_crystal_%s' % 'ab'[v])            # a standing crystal, 2.6 and 2.9 m (blocker r 0.8): cover that sends shots back
        cluster(m, 4 + v, 2.6 + 0.3 * v, 0.42, 0.55, 11 + v)
        out(m, bevel=0.0)

    m = P('w07_crystal_small')                       # 0.9 m, r 0.45: no blocker
    cluster(m, 3, 0.9, 0.16, 0.3, 21)
    out(m, bevel=0.0)

    m = P('w07_crystal_big')                         # 7.5 m: the far side only (blocker r 1.6 at scale 1)
    cluster(m, 6, 9.0, 1.1, 1.6, 31)
    out(m, bevel=0.0)

    m = P('w07_shard_cover')                         # cover that breaks: a fan of thin glass blades, 1.6 m, r 1.0
    for k in range(9):
        a = k * 0.698
        c, s_ = math.cos(a), math.sin(a)
        m.box('root', 'glass' if k % 2 else 'crystal2', (0.07, 0.7, 1.2 + 0.4 * (k % 3) * 0.5), (0.6 * c, 0.6 * s_, 0.6 + 0.1 * (k % 3)), rot=(0.25 * s_, -0.25 * c, a + 0.5), taper=(1.0, 0.25))
    hexc(m, 'root', 'glass', (0, 0, -0.1), (0, 0, 1.0), 0.2)
    out(m, bevel=0.0)

    m = P('w07_slate')                               # a stack of slate leaves, r 1.2, 1.0 m
    for k in range(4):
        m.box('root', 'slate' if k % 2 else 'slate2', (2.2 - 0.35 * k, 1.9 - 0.3 * k, 0.26), (0.1 * k, 0.08 * k, 0.13 + 0.25 * k), rot=(0.04 * k, 0.03, 0.35 * k))
    out(m, bevel=0.0)

    m = P('w07_slate_wall')                          # 8 m of the canyon's far wall, 3.2 m high, in leaves
    for k in range(6):
        m.box('root', 'slate' if k % 2 else 'slate2', (8.2, 3.2 - 0.3 * k, 0.56), (0.15 * math.sin(k * 2.0), 0.15 * k, 0.28 + 0.54 * k), rot=(0, 0, 0.02 * math.sin(k * 1.3)))
    cluster(m, 2, 1.2, 0.2, 0.4, 41)
    out(m, bevel=0.0)

    m = P('w07_rubble')                              # 8 m of fallen slate, 1.1 m: the canyon's near side, low enough to see over
    for i in range(7):
        m.box('root', 'slate' if i % 2 else 'slate2', (1.6, 1.3, 0.5 + 0.25 * (i % 3)), (-3.4 + i * 1.15, 0.25 * math.sin(i * 2.0), 0.3 + 0.1 * (i % 3)), rot=(0.2 * math.sin(i), 0.15 * math.cos(i * 1.7), 0.5 * i))
    out(m, bevel=0.0)

    m = P('w07_fin')                                 # a wind-cut fin of slate, 6 m long across the wind (along y), 1.3 m thick, 2.3 m high: lee to stand in
    for k in range(5):
        m.box('root', 'slate' if k % 2 else 'slate2', (1.3 - 0.18 * k, 6.0 - 0.5 * k, 0.48), (0.12 * k, 0.1 * math.sin(k * 1.9), 0.24 + 0.46 * k))
    out(m, bevel=0.0)

    m = P('w07_mesa')                                # a mesa of red rock, r 4, 8 m: the far side only
    for k in range(6):
        m.cyl('root', 'sand' if k % 2 else 'slate', 4.2 - 0.35 * k, 4.0 - 0.35 * k, (0.15 * math.sin(k * 1.7), 0.15 * math.cos(k * 2.3), k * 1.35 - 0.2), (0.15 * math.sin(k * 1.7), 0.15 * math.cos(k * 2.3), (k + 1) * 1.35 - 0.2), seg=9)
    out(m, bevel=0.0)

    m = P('w07_razor_grass')                         # razor grass, a patch r 2.0: glass blades 0.5 m high (flat enough to walk in; it cuts)
    m.mat('blade', lin('#A8F0E8'), rough=0.15, coat=0.6)
    for k in range(34):
        a, d = rr.uniform(0, 6.28), 1.9 * math.sqrt(rr.uniform(0.02, 1.0))
        x, y = d * math.cos(a), d * math.sin(a)
        m.box('root', 'blade', (0.03, 0.16, rr.uniform(0.35, 0.6)), (x, y, 0.22), rot=(rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3.14)), taper=(1.0, 0.1))
    out(m, bevel=0.0)

    m = Model('w07_lamp')                            # a survey lamp on a stake, 2.3 m (blocker r 0.4): BLACKOUT's lamps on the Glass Flats
    m.bone('root')
    m.mat('steel', lin('#8E98A4'), rough=0.45, metal=0.7)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('glow', lin('#FF9A4A'), rough=0.3, glow=10.0)
    m.cyl('root', 'steel', 0.05, 0.05, (0, 0, 0), (0, 0, 2.0), seg=6)
    m.cyl('root', 'steel', 0.2, 0.05, (0, 0, 0), (0, 0, 0.25), seg=6)
    m.box('root', 'hazard', (0.36, 0.36, 0.14), (0, 0, 2.3))
    m.box('root', 'glow', (0.3, 0.3, 0.26), (0, 0, 2.1))
    out(m, bevel=0.0)

    m = P('w07_burrow')                              # a burst in the sand, r 0.6, flat: where burrow spawners are
    m.cyl('root', 'slate2', 0.5, 0.5, (0, 0, 0), (0, 0, 0.03), seg=9)
    for k in range(7):
        a = k * 0.9
        m.box('root', 'sand', (0.4, 0.3, 0.1), (0.55 * math.cos(a), 0.55 * math.sin(a), 0.07), rot=(0.4 * math.sin(a), -0.4 * math.cos(a), a))
    out(m, bevel=0.0, ground=False)


if __name__ == '__main__':
    for name, fn in (('shardling', shardling), ('prism', prism), ('mirage', mirage), ('lancer', lancer), ('geode', geode), ('the_gem', lambda: geode('the_gem', 1.4)),
                     ('mirror_pillar', mirror_pillar), ('facet', facet), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W07 done')
