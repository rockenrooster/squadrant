"""Pack A6's meshes and clips: world 3, Coldharbor. The Rimefolk (Rimeling, Shardback, Sledder, Ventworm, Frostmother),
the supervisor Nanny Frost, the boss Permafrost, and the depot's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w03.py [-- --only rimeling,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body frost white #DDE9F2, second ice blue #6E9CC4,
glow ember orange #FF7A2E (ART_DIRECTION 2): white things with a coal inside, on blue ground.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, TWO_SIDED, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

FROST, BLUE, EMBER, DARK, HAZ, SNOW, STEEL = '#DDE9F2', '#6E9CC4', '#FF7A2E', '#2A3040', '#FFB01E', '#E6EEF6', '#8E98A4'


def mats3(m):
    m.mat('shell', lin(FROST), rough=0.30, coat=0.6)
    m.mat('shell2', lin(BLUE), rough=0.20, coat=0.8)
    m.mat('ice', lin('#A8D0F0'), rough=0.10, coat=1.0)
    m.mat('sac', lin(EMBER), rough=0.20, glow=1.4, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def six_legs(m, xs, y0, y1, y2, z0, z1, r, parent='body'):
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate(xs):
            hips.append(('%s%d' % (sn, i), V((lx, sy * y0, z0)), V((lx * 1.25, sy * y1, z1)), V((lx * 1.5, sy * y2, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, parent=parent, r=r, mats=('shell', 'shell2'))
    return gp


# ------------------------------------------------------------------ Rimeling: a frost mite with a coal in its tail
def rimeling():
    m = Model('rimeling')
    m.bone('body', None, (0, 0, 0.36))
    m.bone('head', 'body', (0.34, 0, 0.32))
    mats3(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.38), scale=(0.42, 0.36, 0.28), seg=12)
    for i, x in enumerate((0.15, -0.05, -0.25)):
        m.cyl('body', 'ice', 0.09, 0.005, (x, 0, 0.55), (x - 0.18, 0, 0.98 - 0.1 * i), seg=6)
        for sy in (-1, 1):
            m.cyl('body', 'ice', 0.06, 0.005, (x, sy * 0.16, 0.5), (x - 0.12, sy * 0.4, 0.78 - 0.08 * i), seg=5)
    m.sph('body', 'sac', 0.15, (-0.4, 0, 0.36), seg=8)
    m.sph('head', 'shell2', 0.16, (0.4, 0, 0.3), scale=(1.15, 1, 0.8), seg=8)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.03, (0.5, sy * 0.09, 0.36), seg=6)
        m.cyl('head', 'ice', 0.04, 0.004, (0.5, sy * 0.08, 0.26), (0.72, sy * 0.04, 0.18), seg=5)
    gp = six_legs(m, (0.2, 0.0, -0.2), 0.24, 0.5, 0.66, 0.32, 0.5, (0.045, 0.035))
    m.attach_pt('mouth', 'head', (0.68, 0, 0.22))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t)
        p['body'] = R(x=0.04 * sin01(t), d=(0, 0, 0.02 * sin01(2 * t)))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.012 * sin01(t))), 'head': R(z=0.18 * sin01(t))}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=-0.22 * k, d=(0.3 * k, 0, 0.04 * k)), 'head': R(y=-0.4 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(x=0.3 * k, d=(-0.1 * k, 0, 0.03 * k))}

    clips(m, [('idle', 24, 30, True, idle), ('run', 12, 30, True, run), ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Shardback: a back of ice shards that it curls under
def shardback():
    m = Model('shardback')
    m.bone('body', None, (0, 0, 0.8))
    m.bone('head', 'body', (0.75, 0, 0.6))
    m.bone('tail', 'body', (-0.8, 0, 0.6))
    mats3(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.8), scale=(0.9, 0.62, 0.5), seg=14)
    rr = random.Random(41)
    for i in range(5):                                # the shards: five rows down the back, mirror-bright
        x = 0.6 - i * 0.3
        for j, sy in enumerate((-0.38, 0, 0.38)):
            h = (0.75 if sy == 0 else 0.55) - 0.05 * abs(i - 2)
            m.box('body', 'ice' if (i + j) % 2 else 'shell2', (0.3, 0.3, h * 1.6), (x, sy, 1.1 + h * 0.3), rot=(sy * 0.9, -0.35 + 0.15 * i, rr.uniform(0, 1.5)), taper=(0.15, 0.15))
    m.sph('body', 'sac', 0.2, (0.1, 0, 0.42), scale=(1.6, 1, 0.6), seg=8)          # the coal under its belly
    m.sph('head', 'shell2', 0.24, (0.85, 0, 0.55), scale=(1.2, 1, 0.8), seg=10)
    m.cyl('head', 'ice', 0.1, 0.01, (1.0, 0, 0.5), (1.35, 0, 0.4), seg=6)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.04, (0.98, sy * 0.14, 0.64), seg=6)
    m.cyl('tail', 'shell', 0.26, 0.04, (-0.8, 0, 0.6), (-1.5, 0, 0.35), seg=8)
    m.box('tail', 'ice', (0.2, 0.2, 0.6), (-1.2, 0, 0.7), rot=(0, -0.6, 0), taper=(0.15, 0.15))
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.45, -0.45)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.42, 0.65)), V((lx * 1.2, sy * 0.8, 0.7)), V((lx * 1.35, sy * 0.9, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.12, 0.09))
    m.attach_pt('mouth', 'head', (1.3, 0, 0.42))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.35, lift=0.2)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['tail'] = R(z=0.15 * sin01(t))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.02 * sin01(t))), 'head': R(z=0.15 * sin01(t)), 'tail': R(z=0.1 * sin01(t + 0.3))}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=-0.12 * k, d=(0.3 * k, 0, 0)), 'head': R(y=-0.35 * k)}

    def special(t):                                   # curled: the shards outward, everything soft tucked under
        s = sin01(t)
        p = {'body': R(y=0.5, d=(0, 0, -0.32 + 0.01 * s)), 'head': R(y=1.3), 'tail': R(y=-1.2)}
        for sn in ('l', 'r'):
            for i in (0, 1):
                p['%s%da' % (sn, i)] = R(x=(-1 if sn == 'l' else 1) * 0.9)
        return p

    def hit(t):
        k = 1 - t
        return {'body': R(y=0.2 * k, d=(-0.1 * k, 0, 0)), 'head': R(y=0.3 * k)}

    clips(m, [('idle', 30, 30, True, idle), ('run', 16, 30, True, run), ('attack', 10, 30, False, attack), ('special', 30, 30, True, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Sledder: a wedge on two ice runners
def sledder():
    m = Model('sledder')
    m.bone('body', None, (0, 0, 0.55))
    m.bone('head', 'body', (0.9, 0, 0.6))
    m.bone('flip_l', 'body', (0.1, 0.5, 0.5))
    m.bone('flip_r', 'body', (0.1, -0.5, 0.5))
    mats3(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.6), scale=(1.15, 0.55, 0.42), seg=14)
    m.sph('body', 'shell2', 1.0, (-0.2, 0, 0.82), scale=(0.7, 0.4, 0.2), seg=10)
    for sy in (-1, 1):
        m.box('body', 'ice', (2.2, 0.12, 0.2), (0.05, sy * 0.42, 0.12), taper=(0.9, 0.6))           # the runners
        m.cyl('body', 'ice', 0.07, 0.07, (0.7, sy * 0.42, 0.2), (0.6, sy * 0.4, 0.45), seg=5)
        m.cyl('body', 'ice', 0.07, 0.07, (-0.6, sy * 0.42, 0.2), (-0.5, sy * 0.4, 0.45), seg=5)
        fn = 'flip_l' if sy > 0 else 'flip_r'
        m.sph(fn, 'shell2', 1.0, (0.0, sy * 0.85, 0.42), scale=(0.5, 0.42, 0.08), rot=(sy * -0.4, 0, sy * -0.4), seg=8)
        m.sph('head', 'eye', 0.05, (1.25, sy * 0.2, 0.78), seg=6)
    m.box('head', 'ice', (0.7, 0.9, 0.5), (1.25, 0, 0.55), rot=(0, 0.5, 0), taper=(0.6, 0.3))      # the ram
    m.sph('head', 'shell', 0.3, (1.0, 0, 0.7), seg=8)
    m.sph('body', 'sac', 0.24, (-1.1, 0, 0.6), seg=10)                                              # what pushes it
    m.cyl('body', 'dark', 0.2, 0.26, (-1.0, 0, 0.6), (-1.3, 0, 0.6), seg=8)
    m.attach_pt('mouth', 'head', (1.6, 0, 0.5))
    out(m, bevel=0.0)

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.02 * s)), 'head': R(z=0.2 * sin01(t + 0.2)), 'flip_l': R(x=0.15 * s), 'flip_r': R(x=-0.15 * s)}

    def run(t):                                       # off the line it can only shuffle on its flippers
        s = sin01(t)
        return {'body': R(z=0.08 * s, x=0.06 * s, d=(0, 0, 0.03 * abs(s))), 'flip_l': R(z=0.5 * s, x=0.2 * max(0, s)), 'flip_r': R(z=0.5 * s, x=-0.2 * max(0, -s))}

    def windup(t):
        return {'body': R(y=-0.25 * t, d=(-0.35 * t, 0, 0.08 * t)), 'head': R(y=0.3 * t), 'flip_l': R(x=0.6 * t), 'flip_r': R(x=-0.6 * t)}

    def special(t):                                   # the slide: flat, flippers back
        s = sin01(t * 2)
        return {'body': R(y=0.06, x=0.03 * s, d=(0, 0, -0.03)), 'head': R(y=0.2), 'flip_l': R(z=-0.9), 'flip_r': R(z=0.9)}

    def hit(t):
        k = 1 - t
        return {'body': R(x=0.25 * k, d=(-0.1 * k, 0, 0))}

    clips(m, [('idle', 30, 30, True, idle), ('run', 16, 30, True, run), ('windup', 18, 30, False, windup), ('special', 12, 30, True, special),
              ('attack', 12, 30, True, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Ventworm: up out of a steam vent, three icicles, gone
def ventworm():
    m = Model('ventworm')
    m.bone('root')
    m.bone('seg1', 'root', (0, 0, 0))
    m.bone('seg2', 'seg1', (0.15, 0, 1.0))
    m.bone('head', 'seg2', (0.45, 0, 1.9))
    mats3(m)
    for k in range(6):
        a = k * pi / 3
        m.blob('root', 'shell', 0.3, (0.7 * math.cos(a), 0.7 * math.sin(a), 0.02), scale=(1.2, 1.2, 0.6), rough=0.3, sub=2, seed=k * 1.1)      # rime round the hole
    pts = [V((0, 0, -0.9)), V((0.15, 0, 1.0)), V((0.45, 0, 1.9)), V((0.95, 0, 2.45))]
    for bn, a, b, r0, r1 in (('seg1', pts[0], pts[1], 0.42, 0.38), ('seg2', pts[1], pts[2], 0.38, 0.34), ('head', pts[2], pts[3], 0.34, 0.36)):
        m.cyl(bn, 'shell', r0, r1, a, b, seg=12)
        m.sph(bn, 'shell', r1, b, seg=10)
        mid = a.lerp(b, 0.5)
        m.cyl(bn, 'shell2', r0 + 0.04, r0 + 0.04, mid - (b - a).normalized() * 0.08, mid + (b - a).normalized() * 0.08, seg=12)
    hd = pts[3]
    m.sph('head', 'sac', 0.24, hd + V((0.14, 0, 0.08)), seg=8)                                    # the mouth
    for k in range(3):
        a = k * 2.09 + 0.5
        o = V((0.05, 0.3 * math.cos(a), 0.3 * math.sin(a)))
        m.cyl('head', 'ice', 0.1, 0.005, hd + o, hd + o * 1.25 + V((0.75, 0, 0.3)), seg=6)       # the three icicles it throws
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.05, hd + V((-0.1, sy * 0.3, 0.2)), seg=6)
    m.attach_pt('mouth', 'head', hd + V((0.4, 0, 0.15)), (1, 0, 0.3))
    out(m, bevel=0.0)

    def idle(t):
        s = sin01(t)
        return {'seg1': R(y=0.08 * s, x=0.06 * cos01(t)), 'seg2': R(y=0.1 * sin01(t + 0.15)), 'head': R(y=0.1 * sin01(t + 0.3), z=0.2 * s)}

    def run(t):                                       # under the grating: only the rime and a breath of the head show
        return {'seg1': R(d=(0, 0, -2.6 + 0.05 * sin01(t)))}

    def windup(t):
        k = t * t * (3 - 2 * t)
        return {'seg1': R(y=-0.25 * k, d=(0, 0, -2.6 * (1 - k))), 'seg2': R(y=-0.35 * k), 'head': R(y=-0.5 * k)}

    def attack(t):
        k = 1 - min(1.0, t * 3)
        j = math.sin(pi * min(1.0, t * 1.5))
        return {'seg1': R(y=-0.25 * k + 0.3 * j), 'seg2': R(y=-0.35 * k + 0.4 * j), 'head': R(y=-0.5 * k + 0.5 * j)}

    def hit(t):
        k = 1 - t
        return {'seg2': R(y=-0.25 * k), 'head': R(z=0.3 * k)}

    clips(m, [('idle', 36, 30, True, idle), ('run', 12, 30, True, run), ('windup', 18, 30, False, windup), ('attack', 12, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Frostmother (and Nanny Frost): three brood sacs on a slow white hill
def frostmother(name='frostmother'):
    nanny = name != 'frostmother'
    m = Model(name)
    m.bone('body', None, (0, 0, 1.5))
    m.bone('head', 'body', (1.35, 0, 1.0))
    sacs = {'sac_a': V((-0.2, 0, 2.55)), 'sac_b': V((-0.9, 0.75, 2.2)), 'sac_c': V((-0.9, -0.75, 2.2))}
    for bn, c in sacs.items():
        m.bone(bn, 'body', c - V((0, 0, 0.5)))
    mats3(m)
    if nanny:
        m.mat('hazard', lin(HAZ), rough=0.4)
        m.mat('lamp', lin('#FF9A4A'), rough=0.3, glow=10.0)
    m.sph('body', 'shell', 1.0, (0, 0, 1.5), scale=(1.6, 1.3, 1.05), seg=16)
    for k in range(12):                               # a skirt of icicles
        a = k * pi / 6 + 0.2
        m.cyl('body', 'ice', 0.14, 0.01, (1.45 * math.cos(a), 1.18 * math.sin(a), 1.1), (1.6 * math.cos(a), 1.3 * math.sin(a), 0.35), seg=5)
    for i, x in enumerate((0.9, 0.25)):
        m.sph('body', 'shell2', 1.0, (x, 0, 2.2 - 0.05 * i), scale=(0.3, 1.0 - 0.1 * i, 0.45), seg=10)
    for bn, c in sacs.items():
        m.sph(bn, 'sac', 0.52 if bn == 'sac_a' else 0.46, c, seg=12)
        m.cyl(bn, 'shell2', 0.4, 0.5, c - V((0, 0, 0.55)), c - V((0, 0, 0.25)), seg=10)          # the cup each sits in
    m.sph('head', 'shell2', 0.42, (1.5, 0, 0.95), scale=(1.2, 1, 0.8), seg=10)
    for sy in (-1, 1):
        for i in range(2):
            m.sph('head', 'eye', 0.055, (1.82 + 0.05 * i, sy * (0.16 + 0.14 * i), 1.08 + 0.05 * i), seg=6)
        m.cyl('head', 'ice', 0.1, 0.01, (1.8, sy * 0.25, 0.8), (2.25, sy * 0.15, 0.55), seg=6)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.75, -0.75)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.95, 1.1)), V((lx * 1.2, sy * 1.5, 1.05)), V((lx * 1.3, sy * 1.6, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.3, 0.24))
    if nanny:
        for k in range(9):                            # a bonnet of ice round the head
            a = -1.2 + k * 0.3
            m.box('head', 'ice', (0.22, 0.22, 0.9), (1.45 + 0.1 * math.cos(a), 0.62 * math.sin(a), 1.25 + 0.5 * math.cos(a)), rot=(-0.9 * math.sin(a), -0.5, 0), taper=(0.2, 0.2))
        m.cyl('body', 'dark', 0.06, 0.06, (0.9, 0.2, 2.5), (1.9, 0.5, 3.3), seg=6)               # a work lamp it took, on a crook
        m.cyl('body', 'dark', 0.05, 0.05, (1.9, 0.5, 3.3), (2.1, 0.55, 2.9), seg=6)
        m.box('body', 'hazard', (0.4, 0.4, 0.34), (2.1, 0.55, 2.7))
        m.sph('body', 'lamp', 0.2, (2.1, 0.55, 2.48), seg=8)
        m.box('body', 'hazard', (0.9, 2.3, 0.1), (-1.0, 0, 1.75), rot=(0, 0.5, 0))                # an apron of hazard tape across its back
    m.attach_pt('mouth', 'head', (2.2, 0, 0.6))
    out(m, bevel=0.0)

    def sacp(k):
        return {bn: R(d=(0, 0, k * (0.14 if bn == 'sac_a' else 0.1))) for bn in sacs}

    def run(t):
        p = gait(gp, t, swing=0.22, lift=0.14)
        p['body'] = R(x=0.03 * sin01(t), d=(0, 0, 0.04 * sin01(2 * t)))
        p.update(sacp(0.3 * sin01(2 * t)))
        return p

    def idle(t):
        p = {'body': R(d=(0, 0, 0.03 * sin01(t))), 'head': R(z=0.12 * sin01(t + 0.2))}
        p.update(sacp(0.5 + 0.5 * sin01(t)))
        return p

    def windup(t):                                    # the sacs swell before a brood drops
        p = {'body': R(y=0.06 * t, d=(0, 0, 0.1 * t)), 'head': R(y=0.2 * t)}
        p.update(sacp(1.0 + 1.6 * t))
        return p

    def attack(t):
        k = 1 - t
        p = {'body': R(y=0.06 * k, d=(0, 0, 0.1 * k - 0.18 * math.sin(pi * t))), 'head': R(y=0.2 * k)}
        p.update(sacp(2.6 * k))
        return p

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.05 * k, d=(-0.08 * k, 0, 0)), 'head': R(y=0.2 * k)}

    clips(m, [('idle', 40, 30, True, idle), ('run', 24, 30, True, run), ('windup', 18, 30, False, windup), ('attack', 12, 30, False, attack), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ Permafrost: an ice colossus behind four freezer doors
def permafrost():
    m = Model('permafrost')
    m.bone('root')
    m.bone('pelvis', 'root', (0, 0, 3.2))
    m.bone('torso', 'pelvis', (0, 0, 4.0))
    m.bone('head', 'torso', (0.2, 0, 6.7))
    sh = {'l': V((0, 2.0, 6.0)), 'r': V((0, -2.0, 6.0))}
    el = {'l': V((0.3, 2.9, 4.2)), 'r': V((0.3, -2.9, 4.2))}
    hd = {'l': V((1.0, 2.8, 2.3)), 'r': V((1.0, -2.8, 2.3))}
    hip = {'l': V((0, 0.9, 3.2)), 'r': V((0, -0.9, 3.2))}
    kn = {'l': V((0.2, 1.0, 1.7)), 'r': V((0.2, -1.0, 1.7))}
    for s in ('l', 'r'):
        m.bone('arm_' + s, 'torso', sh[s])
        m.bone('fore_' + s, 'arm_' + s, el[s])
    for s in ('l', 'r'):
        m.bone('leg_' + s, 'pelvis', hip[s])
        m.bone('shin_' + s, 'leg_' + s, kn[s])
    for pn in ('plate_f', 'plate_b', 'plate_l', 'plate_r'):
        m.bone(pn, 'torso', (0, 0, 5.2))
    mats3(m)
    m.mat('door', lin('#B8C0C8'), rough=0.4, metal=0.6)
    m.mat('hazard', lin(HAZ), rough=0.4)
    rr = random.Random(9)
    m.box('pelvis', 'shell2', (1.5, 2.4, 1.0), (0, 0, 3.3), taper=(1.1, 1.15))
    m.box('torso', 'ice', (2.0, 3.0, 2.6), (0, 0, 5.2), taper=(1.1, 1.2))
    m.sph('torso', 'sac', 0.85, (0, 0, 5.2), seg=12)                                              # the core: it shows where a door is gone
    for k in range(4):
        m.box('torso', 'sac', (0.5, 0.5, 0.5), (1.02 * math.cos(k * pi / 2), 1.52 * math.sin(k * pi / 2), 5.2))     # its light at each face, behind the door
    doors = (('plate_f', V((1.25, 0, 5.2)), 0.0, 2.9), ('plate_b', V((-1.25, 0, 5.2)), pi, 2.9), ('plate_l', V((0, 1.72, 5.2)), pi / 2, 2.0), ('plate_r', V((0, -1.72, 5.2)), -pi / 2, 2.0))
    for pn, c, yaw, w in doors:                       # four freezer doors, one a quadrant
        m.box(pn, 'door', (0.22, w, 2.5), c, rot=(0, 0, yaw))
        o = V((math.cos(yaw), math.sin(yaw), 0)) * 0.13
        side = V((-math.sin(yaw), math.cos(yaw), 0))
        m.box(pn, 'hazard', (0.06, w, 0.3), c + o + V((0, 0, 1.0)), rot=(0, 0, yaw))
        m.box(pn, 'dark', (0.1, 0.12, 0.9), c + o + side * (w * 0.36), rot=(0, 0, yaw))           # the handle
        m.box(pn, 'shell', (0.08, w * 0.7, 0.5), c + o * 0.8 + V((0, 0, -0.9)), rot=(0, 0, yaw))  # frost creeping up it
    m.box('head', 'shell2', (1.1, 1.3, 1.0), (0.2, 0, 7.1), taper=(0.8, 0.8))
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.14, (0.78, sy * 0.32, 7.2), seg=6)
        for i in range(2):
            m.cyl('head', 'ice', 0.12, 0.01, (0.6, sy * (0.2 + 0.3 * i), 6.65), (0.75, sy * (0.2 + 0.3 * i), 5.9 + 0.2 * i), seg=5)     # an icicle beard
    for k in range(5):
        a = -1.0 + k * 0.5
        m.box('head', 'ice', (0.3, 0.3, 1.1), (0.0, 0.6 * math.sin(a), 7.6 + 0.3 * math.cos(a)), rot=(-0.7 * math.sin(a), -0.3, 0), taper=(0.15, 0.15))
    for s, sy in (('l', 1), ('r', -1)):
        m.box('torso', 'shell', (1.5, 1.3, 1.0), sh[s] + V((0, sy * 0.2, 0.3)), taper=(0.7, 0.7))           # shoulders of packed snow
        m.cyl('arm_' + s, 'shell2', 0.55, 0.5, sh[s], el[s], seg=8)
        m.sph('fore_' + s, 'ice', 0.6, el[s], seg=8)
        m.cyl('fore_' + s, 'shell2', 0.5, 0.65, el[s], hd[s], seg=8)
        m.blob('fore_' + s, 'ice', 1.0, hd[s], scale=(1.0, 0.95, 0.9), rough=0.25, sub=2, seed=3.0 + sy)   # a fist like a boulder of ice
        for k in range(3):
            b = sh[s].lerp(el[s], 0.3 + 0.25 * k)
            m.cyl('arm_' + s, 'ice', 0.1, 0.01, b + V((0, sy * 0.3, -0.3)), b + V((0, sy * 0.35, -1.0 - 0.2 * rr.random())), seg=5)
        m.box('leg_' + s, 'shell2', (1.0, 1.1, 1.7), (hip[s] + kn[s]) * 0.5, taper=(0.9, 0.9))
        m.box('shin_' + s, 'ice', (1.1, 1.2, 1.5), (kn[s].x, kn[s].y, 0.95), taper=(0.85, 0.85))
        m.box('shin_' + s, 'shell', (1.7, 1.4, 0.4), (kn[s].x + 0.2, kn[s].y, 0.2))
    m.attach_pt('mouth', 'head', (0.9, 0, 7.0))
    out(m, bevel=0.03)

    def idle(t):
        s = sin01(t)
        return {'torso': R(y=0.02 * s, d=(0, 0, 0.05 * s)), 'head': R(z=0.12 * sin01(t + 0.2)), 'arm_l': R(x=0.04 * s), 'arm_r': R(x=-0.04 * s)}

    def run(t):
        s, c = sin01(t), cos01(t)
        return {'pelvis': R(z=0.06 * s, d=(0, 0, 0.12 * abs(c))), 'torso': R(z=-0.1 * s, y=0.06),
                'leg_l': R(y=-0.4 * s), 'shin_l': R(y=0.5 * max(0, c)), 'leg_r': R(y=0.4 * s), 'shin_r': R(y=0.5 * max(0, -c)),
                'arm_l': R(y=0.35 * s), 'arm_r': R(y=-0.35 * s), 'fore_l': R(y=-0.15), 'fore_r': R(y=-0.15)}

    def windup(t):                                    # the right fist goes up over its head
        k = math.sin(pi * 0.5 * t)
        return {'torso': R(y=-0.15 * k, z=0.2 * k), 'arm_r': R(y=-2.4 * k), 'fore_r': R(y=-0.5 * k), 'head': R(y=-0.1 * k)}

    def attack(t):                                    # and comes down in front of it
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * 0.5 * min(1.0, t * 2.0))
        return {'pelvis': R(d=(0, 0, -0.4 * j)), 'torso': R(y=-0.15 * k + 0.5 * j, z=0.2 * k), 'arm_r': R(y=-2.4 * k - 0.5 * j), 'fore_r': R(y=-0.5 * k - 0.4 * j),
                'leg_l': R(y=-0.25 * j), 'shin_l': R(y=0.4 * j), 'leg_r': R(y=-0.25 * j), 'shin_r': R(y=0.4 * j)}

    def special(t):                                   # down on a knee with its doors hanging: the core is open
        s = sin01(t)
        return {'pelvis': R(d=(0, 0, -1.3)), 'torso': R(y=0.45 + 0.02 * s), 'head': R(y=0.3),
                'leg_l': R(y=-1.1), 'shin_l': R(y=1.5), 'leg_r': R(y=0.2), 'shin_r': R(y=1.1),
                'arm_l': R(y=-0.3), 'fore_l': R(y=-0.3), 'arm_r': R(y=-0.35), 'fore_r': R(y=-0.3),
                'plate_f': R(y=0.5, d=(0.2, 0, -0.3)), 'plate_l': R(x=-0.3), 'plate_r': R(x=0.3)}

    def hit(t):
        k = 1 - t
        return {'torso': R(y=-0.08 * k), 'head': R(y=0.15 * k)}

    clips(m, [('idle', 48, 30, True, idle), ('run', 32, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 16, 30, False, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    rr = random.Random(66)

    def P(name):
        m = Model(name)
        m.bone('root')
        return m

    def snowcap(m, x, y, z, sx, sy, seed, h=0.22):
        m.blob('root', 'snow', 1.0, (x, y, z), scale=(sx, sy, h), rough=0.18, freq=1.4, sub=2, seed=seed)

    m = P('w03_tank')                                # a round tank, r 2.6, 3 m high: a pillar you can see over
    m.mat('tank', lin('#AEB6C0'), rough=0.4, metal=0.6)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('rust', lin('#7A5A48'), rough=0.8)
    m.cyl('root', 'tank', 2.6, 2.6, (0, 0, 0), (0, 0, 2.6), seg=24)
    m.sph('root', 'tank', 2.6, (0, 0, 2.6), scale=(1, 1, 0.16), seg=20)
    m.cyl('root', 'hazard', 2.63, 2.63, (0, 0, 1.2), (0, 0, 1.5), seg=24)
    m.cyl('root', 'rust', 2.62, 2.62, (0, 0, 0), (0, 0, 0.3), seg=24)
    snowcap(m, 0.2, 0.1, 2.95, 2.0, 1.9, 1.0)
    for k in range(7):
        m.box('root', 'dark', (0.5, 0.06, 0.05), (0, -2.66, 0.35 + k * 0.35))
    for sx in (-0.25, 0.25):
        m.cyl('root', 'dark', 0.04, 0.04, (sx, -2.68, 0.1), (sx, -2.68, 2.8), seg=5)
    m.cyl('root', 'dark', 0.2, 0.2, (2.3, 1.2, 0.5), (3.0, 1.6, 0.5), seg=8)
    out(m, bevel=0.0)

    m = P('w03_container')                           # 6.2 x 2.6, 2.6 high, snow on its roof
    m.mat('crate', lin('#4E6A86'), rough=0.6, metal=0.3)
    m.mat('frost', lin('#B4C2D0'), rough=0.5)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.box('root', 'crate', (6.2, 2.5, 2.6), (0, 0, 1.3))
    for sy in (-1, 1):
        for k in range(7):
            m.box('root', 'crate', (0.2, 0.1, 2.3), (-2.7 + k * 0.9, sy * 1.28, 1.3))
        m.box('root', 'frost', (6.22, 0.12, 0.7), (0, sy * 1.26, 0.35))
    m.box('root', 'dark', (0.1, 2.1, 2.2), (3.1, 0, 1.3))
    for sy in (-1, 1):
        m.box('root', 'hazard', (0.14, 0.2, 2.4), (3.12, sy * 1.12, 1.3))
    snowcap(m, 0, 0, 2.62, 3.0, 1.2, 2.0, h=0.2)
    out(m, bevel=0.03)

    m = P('w03_pump')                                # a pump unit, 3.2 x 2.2, 2 m high
    m.mat('unit', lin('#5A6E66'), rough=0.5, metal=0.3)
    m.mat('steel', lin(STEEL), rough=0.45, metal=0.7)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.box('root', 'dark', (3.2, 2.2, 0.3), (0, 0, 0.15))
    m.box('root', 'unit', (1.6, 1.8, 1.5), (-0.7, 0, 1.05))
    m.cyl('root', 'steel', 0.6, 0.6, (0.2, 0, 0.9), (1.4, 0, 0.9), seg=12)
    m.cyl('root', 'steel', 0.25, 0.25, (0.8, 0, 0.9), (0.8, 0, 2.0), seg=8)
    m.cyl('root', 'steel', 0.25, 0.25, (0.8, 0, 2.0), (0.8, 1.1, 2.0), seg=8)
    m.cyl('root', 'hazard', 0.62, 0.62, (0.5, 0, 0.9), (0.62, 0, 0.9), seg=12)
    m.box('root', 'dark', (0.1, 0.5, 0.4), (-1.52, 0.3, 1.3))
    snowcap(m, -0.7, 0, 1.82, 0.8, 0.9, 3.0, h=0.18)
    out(m, bevel=0.03)

    m = P('w03_pipe_run')                            # 8 m of the line on its trestles, 1.7 m high, icicles under it
    m.mat('steel', lin('#9AA2AC'), rough=0.45, metal=0.6)
    m.mat('rust', lin('#7A5A48'), rough=0.8)
    m.mat('ice', lin('#A8D0F0'), rough=0.1, coat=1.0)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.cyl('root', 'steel', 0.55, 0.55, (-4.0, 0, 1.1), (4.0, 0, 1.1), seg=14)
    for x in (-3.9, 0.0, 3.76):
        m.cyl('root', 'rust', 0.63, 0.63, (x, 0, 1.1), (x + 0.14, 0, 1.1), seg=14)
    for x in (-2.6, 0.0, 2.6):
        m.box('root', 'dark', (0.3, 1.3, 0.2), (x, 0, 0.1))
        for sy in (-1, 1):
            m.box('root', 'dark', (0.16, 0.16, 0.7), (x, sy * 0.5, 0.4))
    m.box('root', 'snow', (7.8, 0.6, 0.12), (0, 0, 1.66))
    for k in range(9):
        x = -3.6 + k * 0.9 + rr.uniform(-0.2, 0.2)
        m.cyl('root', 'ice', 0.07, 0.005, (x, -0.2, 0.62), (x, -0.2, 0.62 - rr.uniform(0.25, 0.6)), seg=5)
    out(m, bevel=0.0)

    m = P('w03_valve')                               # a valve station where the line can be ducked under
    m.mat('steel', lin('#9AA2AC'), rough=0.45, metal=0.6)
    m.mat('wheel', lin('#C8342A'), rough=0.5)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.cyl('root', 'steel', 0.4, 0.4, (0, 0, 0), (0, 0, 1.2), seg=10)
    m.box('root', 'dark', (1.0, 1.0, 0.2), (0, 0, 0.1))
    m.cyl('root', 'steel', 0.12, 0.12, (0, 0, 1.2), (0, -0.2, 1.7), seg=6)
    m.cyl('root', 'wheel', 0.6, 0.6, (0, -0.2, 1.68), (0, -0.26, 1.76), seg=14)
    m.cyl('root', 'dark', 0.42, 0.42, (0, -0.19, 1.67), (0, -0.27, 1.77), seg=12)
    for k in range(3):
        a = k * pi / 3
        m.box('root', 'wheel', (1.1, 0.06, 0.08), (0, -0.24, 1.73), rot=(0.3, a, 0))
    m.sph('root', 'snow', 0.42, (0, 0, 1.2), scale=(1, 1, 0.3), seg=8)
    out(m, bevel=0.0)

    m = P('w03_vent')                                # a steam vent: a grate in a collar, flat
    m.mat('steel', lin('#6A727C'), rough=0.5, metal=0.6)
    m.mat('dark', lin('#0E1014'), rough=0.9)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.cyl('root', 'steel', 1.3, 1.25, (0, 0, 0), (0, 0, 0.14), seg=18)
    m.cyl('root', 'dark', 1.0, 1.0, (0, 0, 0.1), (0, 0, 0.16), seg=16)
    for k in range(5):
        m.box('root', 'steel', (1.9 - 0.25 * abs(k - 2), 0.08, 0.05), (0, -0.6 + k * 0.3, 0.17))
    for k in range(4):
        a = k * pi / 2 + pi / 4
        m.box('root', 'hazard', (0.3, 0.12, 0.03), (1.15 * math.cos(a), 1.15 * math.sin(a), 0.15), rot=(0, 0, a + pi / 2))
    out(m, bevel=0.0, ground=False)

    m = P('w03_lamp')                                # a work lamp on a tripod, 2.5 m: the orange pools of the depot
    m.mat('steel', lin(STEEL), rough=0.45, metal=0.7)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('glow', lin('#FF9A4A'), rough=0.3, glow=10.0)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    for k in range(3):
        a = k * 2.09 + 0.5
        m.cyl('root', 'steel', 0.04, 0.04, (0.55 * math.cos(a), 0.55 * math.sin(a), 0), (0, 0, 1.3), seg=5)
    m.cyl('root', 'steel', 0.05, 0.05, (0, 0, 1.2), (0, 0, 2.2), seg=6)
    m.box('root', 'hazard', (0.3, 0.7, 0.45), (0, 0, 2.35), rot=(0, 0.35, 0))
    m.box('root', 'glow', (0.06, 0.6, 0.36), (0.16, 0, 2.3), rot=(0, 0.35, 0))
    m.box('root', 'dark', (0.3, 0.3, 0.2), (0, 0.3, 0.1))
    out(m, bevel=0.0)

    def lattice(m, mat, base, top, h, r, levels):
        cs = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
        for k in range(levels):
            z0, z1 = h * k / levels, h * (k + 1) / levels
            w0, w1 = base + (top - base) * k / levels, base + (top - base) * (k + 1) / levels
            for i, (sx, sy) in enumerate(cs):
                nx, ny = cs[(i + 1) % 4]
                m.cyl('root', mat, r, r, (sx * w0, sy * w0, z0), (sx * w1, sy * w1, z1), seg=5)
                m.cyl('root', mat, r * 0.7, r * 0.7, (sx * w0, sy * w0, z0), (nx * w1, ny * w1, z1), seg=4)

    m = P('w03_tower')                               # a light tower, 9.5 m: the far rim only
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    m.mat('glow', lin('#FFD9A0'), rough=0.3, glow=10.0)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    lattice(m, 'steel', 0.8, 0.45, 8.6, 0.08, 4)
    m.box('root', 'dark', (0.5, 2.6, 0.9), (0, 0, 9.0), rot=(0, 0, pi / 2))
    for k in range(4):
        m.box('root', 'glow', (0.5, 0.08, 0.6), (-0.9 + k * 0.6, -0.28, 9.0), rot=(0.3, 0, 0))
    out(m, bevel=0.0)

    m = P('w03_bigtank')                             # a storage tank, r 5, 8 m: the far rim only
    m.mat('tank', lin('#9EA6B0'), rough=0.45, metal=0.5)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.mat('rust', lin('#7A5A48'), rough=0.8)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.cyl('root', 'tank', 5.0, 5.0, (0, 0, 0), (0, 0, 7.4), seg=28)
    m.sph('root', 'snow', 5.0, (0, 0, 7.4), scale=(1, 1, 0.18), seg=22)
    m.cyl('root', 'rust', 5.03, 5.03, (0, 0, 0), (0, 0, 0.6), seg=28)
    m.cyl('root', 'hazard', 5.04, 5.04, (0, 0, 3.6), (0, 0, 4.1), seg=28)
    for k in range(14):                               # the stair round it
        a = -1.2 - k * 0.14
        m.box('root', 'dark', (0.9, 0.5, 0.08), (5.3 * math.cos(a), 5.3 * math.sin(a), 0.5 + k * 0.5), rot=(0, 0, a))
    out(m, bevel=0.0)

    m = P('w03_pine')                                # a dead pine under snow, 6 m: the far rim only
    m.mat('bark', lin('#4A4038'), rough=0.9)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.cyl('root', 'bark', 0.28, 0.06, (0, 0, 0), (0.15, 0.1, 6.0), seg=8)
    for k in range(7):
        z = 1.4 + k * 0.62
        ln = 1.9 - k * 0.22
        for j in range(3):
            a = k * 1.3 + j * 2.09
            tip = (ln * math.cos(a), ln * math.sin(a), z - 0.5)
            m.cyl('root', 'bark', 0.07, 0.02, (0.03 * k, 0.02 * k, z), tip, seg=5)
            m.blob('root', 'snow', 0.3, (tip[0] * 0.6, tip[1] * 0.6, z - 0.2), scale=(ln * 0.9, 0.9, 0.35), rough=0.2, sub=1, seed=k + j * 3.1)
    out(m, bevel=0.0)

    m = P('w03_drift')                               # a snow drift, 5 x 2.8, 1.2 high (blocker r 2.4)
    m.mat('snow', lin('#C8D4E2'), rough=0.7)
    m.mat('snow2', lin(SNOW), rough=0.6)
    m.blob('root', 'snow', 1.0, (0, 0, -0.2), scale=(2.6, 1.5, 1.4), rough=0.12, freq=0.9, sub=3, seed=5.0)
    m.blob('root', 'snow2', 1.0, (0.7, -0.3, -0.1), scale=(1.6, 1.0, 1.05), rough=0.12, freq=1.0, sub=2, seed=8.0)
    out(m, bevel=0.0)

    for v in range(2):
        m = P('w03_ice_%s' % 'ab'[v])                # ice heaved up into spars (blocker r 0.7)
        m.mat('ice', lin('#A8D0F0'), rough=0.1, coat=1.0)
        m.mat('ice2', lin(BLUE), rough=0.2, coat=0.8)
        for k in range(6 + v):
            a = k * 1.1 + v * 0.7
            d = 0.12 + 0.1 * (k % 3)
            m.box('root', 'ice' if k % 2 else 'ice2', (0.4 - 0.03 * k, 0.36 - 0.03 * k, 2.0 - 0.2 * k), (d * 2.0 * math.cos(a), d * 2.0 * math.sin(a), 0.6 - 0.05 * k),
                  rot=(0.45 * math.sin(a) * (0.5 + d), -0.45 * math.cos(a) * (0.5 + d), a), taper=(0.25, 0.25))
        out(m, bevel=0.0)

    m = P('w03_rock')
    m.mat('rock', lin('#5E646E'), rough=0.85)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.blob('root', 'rock', 1.0, (0, 0, 0.15), scale=(1.0, 0.8, 0.6), rough=0.33, freq=1.1, sub=3, seed=2.2)
    m.blob('root', 'snow', 0.75, (0.05, 0.05, 0.45), scale=(1.0, 0.8, 0.32), rough=0.2, freq=1.5, sub=2, seed=4.1)
    out(m, bevel=0.0)

    m = P('w03_barrel')
    m.mat('paint', lin('#3A5E9A'), rough=0.5)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.4)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.cyl('root', 'paint', 0.3, 0.3, (0, 0, 0), (0, 0, 0.9), seg=12)
    for z in (0.3, 0.6):
        m.cyl('root', 'dark', 0.315, 0.315, (0, 0, z), (0, 0, z + 0.04), seg=12)
    m.sph('root', 'snow', 0.3, (0, 0, 0.9), scale=(1, 1, 0.3), seg=8)
    out(m, bevel=0.02)

    m = P('w03_crate')
    m.mat('wood', lin('#8E744E'), rough=0.8)
    m.mat('dark', lin('#4A3C2A'), rough=0.8)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.box('root', 'wood', (0.9, 0.9, 0.8), (0, 0, 0.4), rot=(0, 0, 0.2))
    for z in (0.12, 0.68):
        m.box('root', 'dark', (0.94, 0.94, 0.1), (0, 0, z), rot=(0, 0, 0.2))
    m.box('root', 'wood', (0.6, 0.6, 0.5), (0.7, 0.3, 0.25), rot=(0, 0, 0.9))
    m.blob('root', 'snow', 0.5, (0, 0, 0.82), scale=(0.9, 0.9, 0.2), rough=0.2, sub=2, seed=1.0)
    out(m, bevel=0.02)

    m = P('w03_fence')                               # 8 m of yard fence, 2.2 m (blocker 8 x 0.3)
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('snow', lin(SNOW), rough=0.6)
    for k in range(5):
        m.cyl('root', 'steel', 0.06, 0.06, (-4 + k * 2.0, 0, 0), (-4 + k * 2.0, 0, 2.2), seg=6)
    for z in (0.3, 0.8, 1.3, 1.8, 2.15):
        m.cyl('root', 'steel', 0.03, 0.03, (-4, 0, z), (4, 0, z), seg=4)
    m.box('root', 'hazard', (1.0, 0.04, 0.6), (1.0, -0.05, 1.5))
    m.box('root', 'snow', (8.0, 0.5, 0.16), (0, 0, 0.06))
    out(m, bevel=0.0)

    m = P('w03_ridge')                               # 8 m of the ridge: rock under snow, 3.2 m high, icicles on its face
    m.mat('rock', lin('#5E646E'), rough=0.85)
    m.mat('rock2', lin('#4C525C'), rough=0.9)
    m.mat('snow', lin(SNOW), rough=0.6)
    m.mat('ice', lin('#A8D0F0'), rough=0.1, coat=1.0)
    for i, x in enumerate((-2.8, 0.0, 2.8)):
        m.blob('root', 'rock' if i % 2 else 'rock2', 1.0, (x, 0.2 * (i - 1), 1.0), scale=(2.0, 1.7, 2.0), rough=0.22, freq=0.9, sub=3, seed=i * 2.9 + 1)
    m.blob('root', 'snow', 1.0, (0, 0.2, 2.75), scale=(4.2, 2.0, 0.6), rough=0.15, freq=1.0, sub=3, seed=12.0)
    for k in range(10):
        x = -3.6 + k * 0.8 + rr.uniform(-0.2, 0.2)
        m.cyl('root', 'ice', 0.12, 0.01, (x, -1.55, 2.5), (x, -1.6, 2.5 - rr.uniform(0.5, 1.3)), seg=5)
    out(m, bevel=0.0)


if __name__ == '__main__':
    for name, fn in (('rimeling', rimeling), ('shardback', shardback), ('sledder', sledder), ('ventworm', ventworm), ('frostmother', frostmother),
                     ('nanny_frost', lambda: frostmother('nanny_frost')), ('permafrost', permafrost), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W03 done')
