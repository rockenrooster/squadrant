"""Pack A11's meshes and clips: world 8, Greenfall City. The Overgrowth and old security (Creeper, Stalker, Hound and
the Alpha Hound, Riotbot, Podmortar), the supervisor Alpha (the Alpha Hound's mesh, larger), the boss Topiary and its vine
arm, and the city's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w08.py [-- --only creeper,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours (look.json's world 8 row): body dark green #27482A, second
grey armour #8A8F99, glow red #FF4A3A (ART_DIRECTION 2). The city is grey and black and its light pink, cyan and amber: a
red eye in the rain is always an enemy.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

BODY, ARMOUR, RED, BARK, LEAF, CONC, ASPH = '#27482A', '#8A8F99', '#FF4A3A', '#4A3626', '#3A6A2E', '#7A7A74', '#2A2C30'
PINK, CYAN, AMBER = '#FF3A9A', '#3AF0FF', '#FFB46A'


def mats8(m):
    m.mat('body', lin(BODY), rough=0.55)
    m.mat('leaf', lin(LEAF), rough=0.6)
    m.mat('bark', lin(BARK), rough=0.75)
    m.mat('armour', lin(ARMOUR), rough=0.35, metal=0.6)
    m.mat('dark', lin('#202226'), rough=0.4, metal=0.5)
    m.mat('eye', lin(RED), rough=0.3, glow=10.0, flags=FACTION_GLOW)
    m.mat('bud', lin('#E83A50'), rough=0.4, glow=3.0, flags=FACTION_GLOW)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def tendril(m, bone, mat, a, b, r, bend=0.3, seg=4):
    """A vine: a few tapering pieces from a to b with a bow in the middle."""
    a, b = V(a), V(b)
    mid = (a + b) * 0.5 + V((0, 0, bend))
    m.cyl(bone, mat, r, r * 0.7, a, mid, seg=seg)
    m.cyl(bone, mat, r * 0.7, r * 0.25, mid, b, seg=seg)


# ------------------------------------------------------------------ Creeper: stops you where the horde is going
def creeper():
    m = Model('creeper')
    m.bone('body', None, (0, 0, 0.2))
    m.bone('stalk', 'body', (0, 0, 0.5))
    m.bone('head', 'stalk', (0, 0, 1.3))
    mats8(m)
    for k in range(6):                                                                            # its roots in the crack
        a = k * 1.047
        tendril(m, 'body', 'bark', (0.1 * math.cos(a), 0.1 * math.sin(a), 0.2), (0.75 * math.cos(a), 0.75 * math.sin(a), 0.0), 0.08, bend=0.15)
    m.cyl('stalk', 'body', 0.16, 0.11, (0, 0, 0.3), (0.05, 0, 1.3), seg=7)
    m.sph('head', 'leaf', 0.32, (0.1, 0, 1.45), scale=(1.2, 1.0, 0.8), seg=10)                   # a head of leaves round a red bud
    m.sph('head', 'bud', 0.12, (0.36, 0, 1.45), seg=7)
    for sy in (-1, 1):
        tendril(m, 'head', 'body', (0.15, sy * 0.2, 1.4), (0.9, sy * 0.55, 1.0), 0.05, bend=0.25)
        tendril(m, 'head', 'body', (0.0, sy * 0.25, 1.35), (0.5, sy * 0.85, 0.6), 0.045, bend=0.3)
    m.attach_pt('mouth', 'head', (0.5, 0, 1.45))
    out(m, bevel=0.0)

    def idle(t):
        return {'stalk': R(x=0.06 * sin01(t), y=0.05 * cos01(t)), 'head': R(z=0.2 * sin01(t * 0.5))}

    def windup(t):                                    # it draws back, the vines gathering
        return {'stalk': R(y=-0.35 * t), 'head': R(y=-0.2 * t, d=(0, 0, 0.05 * t))}

    def attack(t):                                    # the lash: head forward and down
        k = math.sin(pi * min(1.0, t * 1.6))
        return {'stalk': R(y=0.55 * k), 'head': R(y=0.35 * k)}

    clips(m, [('idle', 40, 30, True, idle), ('run', 40, 30, True, idle), ('windup', 15, 30, False, windup), ('attack', 12, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'stalk': R(y=-0.3 * (1 - t))})])


# ------------------------------------------------------------------ Stalker: you hear it before you see it
def stalker():
    m = Model('stalker')
    m.bone('body', None, (0, 0, 0.8))
    m.bone('head', 'body', (0.55, 0, 0.95))
    mats8(m)
    m.sph('body', 'body', 1.0, (0, 0, 0.85), scale=(0.75, 0.28, 0.22), seg=10)                   # long, low and thin
    m.sph('body', 'leaf', 1.0, (-0.25, 0, 0.98), scale=(0.45, 0.2, 0.12), seg=8)
    m.sph('head', 'body', 0.2, (0.72, 0, 0.98), scale=(1.5, 0.9, 0.8), seg=9)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.035, (0.95, sy * 0.08, 1.02), seg=5)
        tendril(m, 'head', 'body', (0.85, sy * 0.06, 0.92), (1.25, sy * 0.12, 0.7), 0.035, bend=-0.05)      # mandibles
    tendril(m, 'body', 'leaf', (-0.6, 0, 0.9), (-1.4, 0, 0.75), 0.07, bend=0.2)                  # the tail
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.35, -0.35)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.15, 0.8)), V((lx * 1.2, sy * 0.45, 0.95)), V((lx * 1.4, sy * 0.55, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.05, 0.02), mats=('body', 'leaf'))
    m.attach_pt('mouth', 'head', (1.0, 0, 0.95))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.55, lift=0.3)
        p['body'] = R(y=0.05, d=(0, 0, 0.04 * sin01(2 * t)))
        return p

    def attack(t):                                    # the backstab: a lunge
        k = math.sin(pi * t)
        return {'body': R(y=0.3 * k, d=(0.4 * k, 0, -0.05 * k)), 'head': R(y=0.3 * k)}

    clips(m, [('idle', 40, 30, True, lambda t: {'body': R(d=(0, 0, 0.02 * sin01(t))), 'head': R(z=0.25 * sin01(t * 0.5))}), ('run', 14, 30, True, run),
              ('attack', 10, 30, False, attack), ('hit', 5, 30, False, lambda t: {'body': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Hound (and the Alpha Hound, and Alpha): a pack animal of roots
def hound(name='hound', collar=False):
    m = Model(name)
    m.bone('body', None, (0, 0, 0.55))
    m.bone('head', 'body', (0.42, 0, 0.62))
    mats8(m)
    m.sph('body', 'body', 1.0, (0, 0, 0.6), scale=(0.55, 0.24, 0.24), seg=10)
    m.sph('body', 'bark', 1.0, (-0.08, 0, 0.72), scale=(0.42, 0.18, 0.12), seg=8)                # a ridge of bark down the back
    for k in range(4):
        m.cyl('body', 'leaf', 0.05, 0.005, (-0.25 + 0.15 * k, 0, 0.78), (-0.33 + 0.15 * k, 0, 0.98 - 0.03 * k), seg=5)
    m.sph('head', 'body', 0.18, (0.6, 0, 0.66), scale=(1.4, 0.9, 0.85), seg=9)
    m.box('head', 'bark', (0.28, 0.16, 0.08), (0.78, 0, 0.58))                                    # the jaw
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.03, (0.75, sy * 0.08, 0.72), seg=5)
        m.cyl('head', 'leaf', 0.04, 0.005, (0.52, sy * 0.08, 0.78), (0.42, sy * 0.14, 0.98), seg=5)      # ears of leaf
    if collar:                                                                                     # the collar light: the one that howls
        m.cyl('head', 'dark', 0.17, 0.17, (0.45, 0, 0.62), (0.5, 0, 0.62), seg=10)
        m.sph('head', 'eye', 0.07, (0.48, 0, 0.42), seg=6)
    tendril(m, 'body', 'leaf', (-0.5, 0, 0.62), (-0.95, 0, 0.8), 0.05, bend=0.1)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.3, -0.3)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.13, 0.55)), V((lx * 1.1, sy * 0.18, 0.28)), V((lx * 1.15, sy * 0.18, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.055, 0.035), mats=('body', 'bark'))
    m.attach_pt('mouth', 'head', (0.85, 0, 0.6))
    out(m, bevel=0.0)

    def run(t):                                       # a gallop: legs in pairs, the back flexing
        p = gait(gp, t, swing=0.7, lift=0.2)
        p['body'] = R(y=0.12 * sin01(t), d=(0, 0, 0.06 * sin01(2 * t)))
        p['head'] = R(y=-0.1 * sin01(t))
        return p

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.2 * k, d=(0.25 * k, 0, 0.05 * k)), 'head': R(y=0.35 * k)}

    def special(t):                                   # the howl: head up
        k = math.sin(pi * min(1.0, t))
        return {'head': R(y=-0.7 * k), 'body': R(y=-0.15 * k)}

    clips(m, [('idle', 36, 30, True, lambda t: {'body': R(d=(0, 0, 0.015 * sin01(t))), 'head': R(z=0.2 * sin01(t * 0.5))}), ('run', 12, 30, True, run),
              ('attack', 9, 30, False, attack), ('special', 24, 30, False, special), ('hit', 5, 30, False, lambda t: {'body': R(y=-0.3 * (1 - t))})])


# ------------------------------------------------------------------ Riotbot: a walking wall
def riotbot():
    m = Model('riotbot')
    m.bone('pelvis', None, (0, 0, 0.9))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('thigh_' + s, 'pelvis', (0, sy * 0.22, 0.85))
        m.bone('shin_' + s, 'thigh_' + s, (0, sy * 0.22, 0.45))
    m.bone('torso', 'pelvis', (0, 0, 1.05))
    m.bone('shield', 'torso', (0.45, 0.4, 1.25))
    m.bone('baton', 'torso', (0.2, -0.5, 1.35))
    mats8(m)
    for s, sy in (('l', 1), ('r', -1)):
        m.cyl('thigh_' + s, 'dark', 0.12, 0.11, (0, sy * 0.22, 0.85), (0, sy * 0.22, 0.45), seg=7)
        m.cyl('shin_' + s, 'armour', 0.12, 0.13, (0, sy * 0.22, 0.45), (0, sy * 0.22, 0.08), seg=7)
        m.box('shin_' + s, 'dark', (0.36, 0.22, 0.14), (0.06, sy * 0.22, 0.07))
    m.box('pelvis', 'dark', (0.4, 0.55, 0.22), (0, 0, 0.9))
    m.box('torso', 'armour', (0.55, 0.75, 0.6), (0, 0, 1.4), taper=(1.0, 1.15))                   # a boxy old guard unit, the city's colours worn off
    m.box('torso', 'dark', (0.3, 0.5, 0.25), (0.05, 0, 1.85))
    m.box('torso', 'eye', (0.06, 0.34, 0.06), (0.21, 0, 1.88))                                     # its visor slit
    for sy in (-1, 1):
        m.sph('torso', 'body', 0.12, (-0.2, sy * 0.3, 1.7), seg=6)                                # the Overgrowth through its seams
    tendril(m, 'torso', 'leaf', (-0.25, 0.2, 1.6), (-0.4, 0.45, 1.1), 0.04, bend=0.1)
    m.box('shield', 'armour', (0.08, 0.95, 1.35), (0.55, 0.3, 1.2))                               # the riot shield
    m.box('shield', 'eye', (0.09, 0.7, 0.05), (0.56, 0.3, 1.72))
    m.cyl('baton', 'dark', 0.04, 0.04, (0.25, -0.5, 1.2), (0.85, -0.5, 1.35), seg=6)
    m.box('baton', 'eye', (0.18, 0.06, 0.06), (0.85, -0.5, 1.35))
    m.attach_pt('mouth', 'baton', (0.9, -0.5, 1.35))
    out(m, bevel=0.01)

    def run(t):
        s, c = sin01(t), cos01(t)
        return {'thigh_l': R(y=-0.4 * s), 'shin_l': R(y=0.1 + 0.6 * max(0.0, c)), 'thigh_r': R(y=0.4 * s), 'shin_r': R(y=0.1 + 0.6 * max(0.0, -c)),
                'torso': R(z=0.05 * s), 'pelvis': R(d=(0, 0, 0.03 * cos01(2 * t)))}

    def attack(t):                                    # the baton comes down
        k = math.sin(pi * min(1.0, t * 1.4))
        return {'baton': R(y=0.9 * k, z=-0.3 * k), 'torso': R(z=-0.2 * k)}

    clips(m, [('idle', 40, 30, True, lambda t: {'torso': R(d=(0, 0, 0.01 * sin01(t)))}), ('run', 22, 30, True, run), ('attack', 14, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'torso': R(y=-0.15 * (1 - t))})])


# ------------------------------------------------------------------ Podmortar: its shots can be shot out of the air
def podmortar():
    m = Model('podmortar')
    m.bone('body', None, (0, 0, 0.4))
    m.bone('tube', 'body', (0, 0, 1.2))
    mats8(m)
    for k in range(7):
        a = k * 0.9
        tendril(m, 'body', 'bark', (0.2 * math.cos(a), 0.2 * math.sin(a), 0.35), (0.95 * math.cos(a), 0.95 * math.sin(a), 0.0), 0.09, bend=0.2)
    m.sph('body', 'body', 0.75, (0, 0, 0.75), scale=(1.0, 1.0, 0.85), seg=12)                     # a swollen pod
    m.sph('body', 'leaf', 0.5, (0, 0, 1.15), seg=10)
    m.cyl('tube', 'bark', 0.24, 0.2, (0, 0, 1.2), (0.35, 0, 2.2), seg=8)                          # the barrel, tipped toward its target
    m.cyl('tube', 'bud', 0.2, 0.2, (0.35, 0, 2.2), (0.38, 0, 2.3), seg=8)
    for k in range(4):
        a = k * 1.571 + 0.4
        m.sph('body', 'bud', 0.11, (0.55 * math.cos(a), 0.55 * math.sin(a), 1.05), seg=6)          # seeds ripening
    m.attach_pt('mouth', 'tube', (0.38, 0, 2.35))
    out(m, bevel=0.0)

    def windup(t):
        return {'body': R(d=(0, 0, -0.08 * t)), 'tube': R(y=-0.25 * t)}

    def attack(t):                                    # the recoil
        k = 1.0 - min(1.0, t * 2.0)
        return {'body': R(d=(0, 0, -0.1 * k)), 'tube': R(y=0.3 * k, d=(0, 0, -0.1 * k))}

    clips(m, [('idle', 50, 30, True, lambda t: {'body': R(d=(0, 0, 0.02 * sin01(t))), 'tube': R(z=0.15 * sin01(t * 0.5))}), ('run', 50, 30, True, lambda t: {}),
              ('windup', 27, 30, False, windup), ('attack', 12, 30, False, attack), ('hit', 5, 30, False, lambda t: {'body': R(y=-0.15 * (1 - t))})])


# ------------------------------------------------------------------ the vine arm: a whip as thick as a tree
def vine_arm():
    m = Model('vine_arm')
    m.bone('a', None, (0, 0, 0.0))
    m.bone('b', 'a', (0.2, 0, 1.6))
    m.bone('c', 'b', (0.5, 0, 3.0))
    mats8(m)
    for k in range(5):
        a = k * 1.26
        tendril(m, 'a', 'bark', (0.15 * math.cos(a), 0.15 * math.sin(a), 0.3), (1.0 * math.cos(a), 1.0 * math.sin(a), 0.0), 0.12, bend=0.25)
    m.cyl('a', 'bark', 0.42, 0.34, (0, 0, -0.2), (0.2, 0, 1.6), seg=9)
    m.cyl('b', 'body', 0.34, 0.24, (0.2, 0, 1.6), (0.5, 0, 3.0), seg=9)
    m.cyl('c', 'leaf', 0.24, 0.05, (0.5, 0, 3.0), (1.6, 0, 3.6), seg=8)
    for k in range(6):
        z = 0.6 + 0.45 * k
        m.sph('b' if k > 2 else 'a', 'leaf', 0.16, (0.25 + 0.06 * k, (0.3 if k % 2 else -0.3), z), seg=6)
    m.sph('c', 'bud', 0.14, (1.6, 0, 3.6), seg=6)
    out(m, bevel=0.0)

    def idle(t):
        return {'b': R(y=0.08 * sin01(t), x=0.06 * cos01(t)), 'c': R(y=0.12 * sin01(t + 0.2))}

    def windup(t):                                    # it rears back
        return {'b': R(y=-0.5 * t), 'c': R(y=-0.6 * t)}

    def attack(t):                                    # the whip comes down in front of it
        k = math.sin(pi * min(1.0, t * 1.5))
        return {'a': R(y=0.3 * k), 'b': R(y=0.9 * k), 'c': R(y=0.8 * k)}

    clips(m, [('idle', 48, 30, True, idle), ('run', 48, 30, True, idle), ('windup', 27, 30, False, windup), ('attack', 15, 30, False, attack),
              ('hit', 6, 30, False, lambda t: {'b': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Topiary: a plant the size of an office block
def topiary():
    m = Model('topiary')
    m.bone('root', None, (0, 0, 0.0))
    m.bone('trunk', 'root', (0, 0, 0.5))
    m.bone('crown', 'trunk', (0, 0, 4.0))
    m.bone('heart', 'trunk', (0.4, 0, 2.2))
    m.bone('leaf_l', 'trunk', (0.6, 1.2, 2.2))
    m.bone('leaf_r', 'trunk', (0.6, -1.2, 2.2))
    mats8(m)
    rr = random.Random(81)
    for k in range(9):                                                                            # roots heaving up the paving
        a = k * 0.698
        tendril(m, 'root', 'bark', (0.8 * math.cos(a), 0.8 * math.sin(a), 0.4), (3.4 * math.cos(a), 3.4 * math.sin(a), 0.0), 0.32, bend=0.6)
    m.cyl('trunk', 'bark', 1.6, 1.2, (0, 0, -0.2), (0, 0, 3.6), seg=12)
    for k in range(7):                                                                            # the clipped hedge it grew from, gone wild: green masses up the trunk
        a = k * 0.9
        m.sph('trunk', 'leaf', 1.0 + 0.2 * (k % 3), (1.1 * math.cos(a), 1.1 * math.sin(a), 1.6 + 0.35 * k), scale=(1.0, 1.0, 0.8), seg=10)
    m.sph('crown', 'leaf', 2.1, (0, 0, 4.6), scale=(1.1, 1.1, 0.75), seg=14)
    m.sph('crown', 'body', 1.4, (-0.4, 0.3, 5.3), seg=10)
    for k in range(5):
        a = k * 1.256
        m.sph('crown', 'bud', 0.2, (1.9 * math.cos(a), 1.9 * math.sin(a), 4.4), seg=6)              # the seed mortars' buds
    m.sph('heart', 'eye', 0.55, (1.15, 0, 2.2), scale=(0.8, 1.0, 1.2), seg=10)                    # the heart bulb, behind two great leaves
    for s, sy in (('leaf_l', 1), ('leaf_r', -1)):
        m.box(s, 'leaf', (0.25, 1.4, 2.0), (1.35, sy * 0.65, 2.2), rot=(0, 0, sy * 0.35), taper=(0.6, 0.4))
    m.attach_pt('mouth', 'crown', (1.2, 0, 4.8))
    out(m, bevel=0.0)

    def idle(t):
        return {'crown': R(x=0.03 * sin01(t), y=0.02 * cos01(t)), 'trunk': R(z=0.02 * sin01(t * 0.5))}

    def windup(t):                                    # the mortars draw: the crown swells back
        return {'crown': R(y=-0.18 * t, d=(0, 0, 0.15 * t))}

    def attack(t):
        k = 1.0 - min(1.0, t * 2.0)
        return {'crown': R(y=0.12 * k, d=(0, 0, 0.1 * k))}

    def special(t):                                   # three arms cut: the great leaves open on the heart
        k = math.sin(pi * 0.5 * min(1.0, t * 2.0))
        return {'leaf_l': R(z=0.9 * k), 'leaf_r': R(z=-0.9 * k), 'heart': R(d=(0.25 * k, 0, 0)), 'crown': R(y=-0.1 * k)}

    clips(m, [('idle', 60, 30, True, idle), ('run', 60, 30, True, idle), ('windup', 30, 30, False, windup), ('attack', 12, 30, False, attack),
              ('special', 180, 30, False, special), ('hit', 6, 30, False, lambda t: {'crown': R(y=-0.08 * (1 - t))})])


# ------------------------------------------------------------------ the city's props
def props():
    MATS = dict(paint=(lin('#7A2E2A'), dict(rough=0.35, coat=0.6)), paint2=(lin('#2E4A6A'), dict(rough=0.35, coat=0.6)),
                glass=(lin('#1A2430'), dict(rough=0.08, metal=0.2, coat=0.9)), steel=(lin('#6A6E76'), dict(rough=0.4, metal=0.7)),
                dark=(lin(ASPH), dict(rough=0.6)), conc=(lin(CONC), dict(rough=0.8)), conc2=(lin('#5A5A56'), dict(rough=0.85)),
                rust=(lin('#5A3A28'), dict(rough=0.8)), leaf=(lin(LEAF), dict(rough=0.6)), bark=(lin(BARK), dict(rough=0.75)),
                pink=(lin(PINK), dict(rough=0.3, glow=6.0)), cyan=(lin(CYAN), dict(rough=0.3, glow=6.0)), amber=(lin(AMBER), dict(rough=0.3, glow=8.0)),
                white=(lin('#DCDCD4'), dict(rough=0.5)))
    USE = {'w08_car': 'paint glass dark amber pink', 'w08_wreck': 'rust dark leaf', 'w08_sign': 'steel dark pink cyan', 'w08_lamp': 'steel amber',
           'w08_planter': 'conc leaf', 'w08_hedge': 'bark leaf', 'w08_bench': 'steel dark', 'w08_statue': 'conc rust leaf', 'w08_pillar': 'conc amber',
           'w08_barrier': 'white paint', 'w08_ac': 'steel dark', 'w08_tank': 'steel bark', 'w08_vines': 'leaf', 'w08_crack': 'dark conc2',
           'w08_rubble': 'conc conc2', 'w08_kiosk': 'conc2 glass cyan dark', 'w08_shopfront': 'conc2 glass pink cyan leaf', 'w08_parapet': 'conc leaf',
           'w08_building': 'conc2 glass amber leaf', 'w08_tram': 'paint2 glass dark leaf', 'w08_stairs': 'conc conc2 steel cyan'}

    def P(name):
        m = Model(name)
        m.bone('root')
        for k in USE[name].split():
            col, kw = MATS[k]
            m.mat(k, col, **kw)
        return m

    def car(m, mat, burnt=False):
        """A small city car, 4.2 by 1.9, 1.5 m: along x."""
        m.box('root', mat, (4.1, 1.85, 0.7), (0, 0, 0.6), taper=(1.0, 0.95))
        m.box('root', 'glass' if not burnt else 'dark', (2.2, 1.6, 0.6), (-0.15, 0, 1.2), taper=(0.75, 0.85))
        for sx in (-1.3, 1.3):
            for sy in (-0.85, 0.85):
                m.cyl('root', 'dark', 0.33, 0.33, (sx, sy - 0.12, 0.33), (sx, sy + 0.12, 0.33), seg=10)
        if not burnt:
            for sy in (-0.6, 0.6):
                m.box('root', 'amber', (0.06, 0.3, 0.12), (2.06, sy, 0.75))
                m.box('root', 'pink', (0.06, 0.3, 0.1), (-2.06, sy, 0.75))

    m = P('w08_car')                                 # a live car: shot to nothing it goes up (hazard exploding-prop)
    car(m, 'paint')
    out(m, bevel=0.03)
    m = P('w08_wreck')                               # a burnt-out one: cover only
    car(m, 'rust', burnt=True)
    for k in range(4):
        m.sph('root', 'leaf', 0.35, (-1.5 + k, 0.7 * (1 if k % 2 else -1), 1.1), seg=6)
    out(m, bevel=0.02)

    m = P('w08_sign')                                # a live sign on a post, 3.2 m: it comes down (hazard falling-sign)
    m.cyl('root', 'steel', 0.08, 0.08, (0, 0, 0), (0, 0, 2.6), seg=6)
    m.box('root', 'dark', (0.2, 1.6, 0.9), (0, 0.5, 2.9))
    m.box('root', 'pink', (0.22, 1.3, 0.12), (0, 0.5, 3.1))
    m.box('root', 'cyan', (0.22, 1.0, 0.1), (0, 0.5, 2.75))
    out(m, bevel=0.0)

    m = P('w08_lamp')                                # a sodium street lamp, 3.6 m
    m.cyl('root', 'steel', 0.08, 0.06, (0, 0, 0), (0, 0, 3.4), seg=6)
    m.cyl('root', 'steel', 0.05, 0.05, (0, 0, 3.4), (0.7, 0, 3.6), seg=5)
    m.box('root', 'amber', (0.5, 0.25, 0.1), (0.75, 0, 3.55))
    out(m, bevel=0.0)

    m = P('w08_planter')                             # a concrete planter gone wild, 2.2 by 1.1, 0.8 m: cover
    m.box('root', 'conc', (2.2, 1.1, 0.7), (0, 0, 0.35))
    for k in range(5):
        m.sph('root', 'leaf', 0.45, (-0.8 + 0.4 * k, 0.1 * (1 if k % 2 else -1), 0.85 + 0.1 * (k % 2)), seg=7)
    out(m, bevel=0.03)

    m = P('w08_hedge')                               # a hedge, 4.2 by 1.0, 1.2 m
    m.box('root', 'bark', (4.2, 0.9, 0.3), (0, 0, 0.15))
    for k in range(7):
        m.sph('root', 'leaf', 0.6, (-1.8 + 0.6 * k, 0, 0.7 + 0.12 * (k % 3)), scale=(1.0, 0.8, 0.9), seg=8)
    out(m, bevel=0.0)

    m = P('w08_bench')
    m.box('root', 'steel', (1.8, 0.5, 0.08), (0, 0, 0.45))
    m.box('root', 'steel', (1.8, 0.08, 0.4), (0, -0.22, 0.7))
    for sx in (-0.8, 0.8):
        m.box('root', 'dark', (0.08, 0.5, 0.45), (sx, 0, 0.22))
    out(m, bevel=0.01)

    m = P('w08_statue')                              # a founder in bronze on a plinth, 2.8 m, the vines up him
    m.box('root', 'conc', (1.6, 1.6, 1.0), (0, 0, 0.5))
    m.cyl('root', 'rust', 0.28, 0.22, (0, 0, 1.0), (0, 0, 2.2), seg=8)
    m.sph('root', 'rust', 0.2, (0, 0, 2.45), seg=8)
    m.cyl('root', 'rust', 0.08, 0.06, (0.1, 0.25, 2.1), (0.5, 0.5, 2.6), seg=5)
    for k in range(3):
        m.sph('root', 'leaf', 0.3, (0.3 * math.cos(k * 2.1), 0.3 * math.sin(k * 2.1), 1.2 + 0.4 * k), seg=6)
    out(m, bevel=0.02)

    m = P('w08_pillar')                              # a parking deck's column, 3.6 m, r 0.55
    m.cyl('root', 'conc', 0.55, 0.55, (0, 0, 0), (0, 0, 3.6), seg=10)
    m.box('root', 'amber', (1.12, 1.12, 0.15), (0, 0, 1.0))                                       # a painted band
    out(m, bevel=0.0)

    m = P('w08_barrier')                             # a jersey barrier, 2.0 by 0.6, 0.8 m
    m.box('root', 'white', (2.0, 0.6, 0.8), (0, 0, 0.4), taper=(1.0, 0.45))
    m.box('root', 'paint', (2.02, 0.4, 0.1), (0, 0, 0.55))
    out(m, bevel=0.01)

    m = P('w08_ac')                                  # a roof air-conditioning unit, r 0.9, 1.2 m
    m.box('root', 'steel', (1.6, 1.4, 1.1), (0, 0, 0.55))
    m.cyl('root', 'dark', 0.5, 0.5, (0, 0, 1.1), (0, 0, 1.16), seg=12)
    out(m, bevel=0.02)

    m = P('w08_tank')                                # a water tank on legs, r 2, 5 m: the roof's far edge
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl('root', 'steel', 0.1, 0.1, (sx * 1.2, sy * 1.2, 0), (sx * 1.2, sy * 1.2, 2.0), seg=5)
    m.cyl('root', 'bark', 2.0, 2.0, (0, 0, 2.0), (0, 0, 4.6), seg=14)
    m.cyl('root', 'bark', 2.0, 0.1, (0, 0, 4.6), (0, 0, 5.4), seg=14)
    out(m, bevel=0.0)

    m = P('w08_vines')                               # a clump of creeping vines, 0.6 m: no blocker
    for k in range(6):
        a = k * 1.05
        tendril(m, 'root', 'leaf', (0, 0, 0.05), (0.8 * math.cos(a), 0.8 * math.sin(a), 0.05), 0.07, bend=0.35)
    m.sph('root', 'leaf', 0.35, (0, 0, 0.2), seg=7)
    out(m, bevel=0.0)

    m = P('w08_crack')                               # a burst in the asphalt, flat: where the burrow spawners are
    m.cyl('root', 'dark', 0.55, 0.55, (0, 0, 0), (0, 0, 0.03), seg=9)
    for k in range(6):
        a = k * 1.05
        m.box('root', 'conc2', (0.45, 0.32, 0.1), (0.6 * math.cos(a), 0.6 * math.sin(a), 0.07), rot=(0.35 * math.sin(a), -0.35 * math.cos(a), a))
    out(m, bevel=0.0, ground=False)

    m = P('w08_rubble')                              # broken concrete, r 1.0, 1 m: also the pockets' filler
    for k in range(5):
        m.box('root', 'conc' if k % 2 else 'conc2', (0.9, 0.7, 0.5), (0.4 * math.cos(k * 1.3), 0.4 * math.sin(k * 1.3), 0.25 + 0.15 * (k % 3)), rot=(0.3 * math.sin(k), 0.2, k))
    out(m, bevel=0.01)

    m = P('w08_kiosk')                               # a street kiosk shut for good, 4.6 by 2.4, 2.6 m: cover with a lit sign
    m.box('root', 'conc2', (4.6, 2.4, 2.4), (0, 0, 1.2))
    m.box('root', 'glass', (4.0, 0.05, 1.2), (0, -1.22, 1.3))
    m.box('root', 'cyan', (3.0, 0.06, 0.25), (0, -1.24, 2.25))
    m.box('root', 'dark', (4.8, 2.6, 0.12), (0, 0, 2.46))
    out(m, bevel=0.02)

    m = P('w08_shopfront')                           # 8 m of shop frontage, 4.5 m: the far wall, out of play
    m.box('root', 'conc2', (8.2, 3.0, 4.5), (0, 0, 2.25))
    for k in range(3):
        m.box('root', 'glass', (2.2, 0.05, 2.0), (-2.6 + 2.6 * k, -1.52, 1.4))
        m.box('root', 'pink' if k % 2 else 'cyan', (2.0, 0.06, 0.3), (-2.6 + 2.6 * k, -1.55, 2.9))
    m.box('root', 'leaf', (8.2, 0.4, 0.6), (0, -1.4, 4.2))
    out(m, bevel=0.02)

    m = P('w08_parapet')                             # 8 m of low parapet: the near side, a hero sees over it
    m.box('root', 'conc', (8.2, 0.5, 0.9), (0, 0, 0.45))
    for k in range(3):
        m.sph('root', 'leaf', 0.3, (-3 + 3 * k, 0, 0.95), seg=6)
    out(m, bevel=0.01)

    m = P('w08_building')                            # a block the forest took, 8 by 7, 9 m: past the far edge only
    m.box('root', 'conc2', (8.0, 7.0, 9.0), (0, 0, 4.5))
    for fl in range(3):
        for k in range(3):
            m.box('root', 'glass' if (fl + k) % 3 else 'amber', (1.6, 0.05, 1.2), (-2.6 + 2.6 * k, -3.52, 1.8 + 2.6 * fl))
    for k in range(6):
        m.sph('root', 'leaf', 1.3, (-3.5 + 1.4 * k, -3.0, 8.6 - 1.6 * (k % 3)), seg=8)
    out(m, bevel=0.0)

    m = P('w08_tram')                                # a dead tram, 12 by 2.6, 3.2 m: out of play on the far side
    m.box('root', 'paint2', (12.0, 2.6, 2.6), (0, 0, 1.6))
    for k in range(5):
        m.box('root', 'glass', (1.6, 2.65, 1.0), (-4.6 + 2.3 * k, 0, 2.1))
    m.box('root', 'dark', (12.2, 2.0, 0.3), (0, 0, 3.05))
    for k in range(4):
        m.sph('root', 'leaf', 0.8, (-5 + 3.3 * k, 0, 3.2), seg=7)
    out(m, bevel=0.02)

    m = P('w08_stairs')                              # the metro stairs going down, 5 by 7: a low block with steps, the sign over it
    for k in range(6):
        m.box('root', 'conc' if k % 2 else 'conc2', (5.0 - 0.6 * k, 7.0, 0.25), (-0.3 * k, 0, 0.9 - 0.15 * k))
    m.box('root', 'steel', (0.1, 7.0, 1.0), (2.5, 0, 1.4))
    m.box('root', 'cyan', (0.2, 3.0, 0.5), (2.5, 0, 2.3))
    out(m, bevel=0.01)


if __name__ == '__main__':
    for name, fn in (('creeper', creeper), ('stalker', stalker), ('hound', hound), ('hound_alpha', lambda: hound('hound_alpha', collar=True)),
                     ('riotbot', riotbot), ('podmortar', podmortar), ('vine_arm', vine_arm), ('topiary', topiary), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W08 done')
