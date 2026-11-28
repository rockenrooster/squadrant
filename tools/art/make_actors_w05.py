"""Pack A8's meshes and clips: world 5, Tidebreak Rig. The Tidefolk (Deckcrab, Arc Eel, Inker, Gullwing, Barnacle),
the supervisor The Harbourmaster, the boss Undertow (its head and a tentacle), and the rig's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w05.py [-- --only deckcrab,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body sea green #1F5A5E, second shell #D8C9A8, glow
lantern yellow #FFE14A (ART_DIRECTION 2). Nothing of the rig's own is yellow: its paint is white, its lamps cold
white, its beacons red, its cargo rust red and blue.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

TEAL, SHELL, YEL, DARK, STEEL, RUST, WHITE, CARGO, BLUE, WOOD = '#1F5A5E', '#D8C9A8', '#FFE14A', '#0E2428', '#59656F', '#7A4A30', '#C4CACD', '#8A3A2A', '#2A5A8A', '#4E6878'


def mats5(m):
    m.mat('shell', lin(TEAL), rough=0.3, coat=0.5)
    m.mat('shell2', lin(SHELL), rough=0.5)
    m.mat('sac', lin(YEL), rough=0.20, glow=1.6, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('dark', lin(DARK), rough=0.6)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


# ------------------------------------------------------------------ Deckcrab (and The Harbourmaster): wide, sideways, claws up when it is looked at
def deckcrab(name='deckcrab', s=1.0):
    boss = name != 'deckcrab'
    m = Model(name)

    def P(x, y, z):
        return (x * s, y * s, z * s)
    m.bone('body', None, P(0, 0, 0.42))
    for sn, sy in (('l', 1), ('r', -1)):
        m.bone('claw_' + sn, 'body', P(0.3, sy * 0.55, 0.45))
    mats5(m)
    if boss:
        m.mat('coat', lin('#E8E4D8'), rough=0.5)
        m.mat('cap', lin('#101820'), rough=0.4)
    m.sph('body', 'shell', 0.55 * s, P(0, 0, 0.48), scale=(0.85, 1.25, 0.42), seg=12)
    m.sph('body', 'shell2', 0.5 * s, P(0.02, 0, 0.4), scale=(0.8, 1.15, 0.36), seg=10)
    for k in range(5):                                                      # a yellow seam along the shell's front lip: seen from above
        y = -0.4 + k * 0.2
        m.sph('body', 'sac', 0.055 * s, P(0.4 - 0.3 * abs(y), y, 0.56), seg=5)
    for sy in (-1, 1):
        m.cyl('body', 'shell2', 0.035 * s, 0.03 * s, P(0.36, sy * 0.16, 0.5), P(0.46, sy * 0.2, 0.78), seg=5)
        m.sph('body', 'eye', 0.06 * s, P(0.47, sy * 0.2, 0.8), seg=6)
        m.cyl('body', 'shell', 0.1 * s, 0.03 * s, P(-0.1, sy * 0.5, 0.6), P(-0.2, sy * 0.72, 0.75), seg=5)          # a horn at each corner of the shell
    for sn, sy in (('l', 1), ('r', -1)):
        a, b, c = V(P(0.3, sy * 0.55, 0.45)), V(P(0.62, sy * 0.72, 0.4)), V(P(0.95, sy * 0.5, 0.42))
        m.cyl('claw_' + sn, 'shell', 0.1 * s, 0.09 * s, a, b, seg=6)
        m.sph('claw_' + sn, 'shell2', 0.26 * s, (b + c) / 2 + V(P(0.05, 0, 0)), scale=(1.5, 0.8, 0.75), seg=8)
        m.cyl('claw_' + sn, 'shell2', 0.12 * s, 0.02 * s, c - V(P(0.1, 0, 0)), c + V(P(0.32, -sy * 0.12, 0.05)), seg=5)
        m.cyl('claw_' + sn, 'shell', 0.09 * s, 0.02 * s, c - V(P(0.1, sy * 0.12, 0)), c + V(P(0.3, -sy * 0.3, 0.02)), seg=5)
        m.sph('claw_' + sn, 'sac', 0.07 * s, c + V(P(0.02, -sy * 0.12, 0.12)), seg=5)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.18, -0.05, -0.28)):
            hips.append(('%s%d' % (sn, i), V(P(lx, sy * 0.5, 0.42)), V(P(lx * 1.3, sy * 0.95, 0.62)), V(P(lx * 1.6, sy * 1.2, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.06 * s, 0.045 * s), mats=('shell', 'shell2'))
    if boss:                                                                # a peaked cap, a white coat's collar, a storm lantern on a boat hook, barnacles
        m.sph('body', 'cap', 0.3 * s, P(0.12, 0, 0.72), scale=(1, 1, 0.5), seg=10)
        m.box('body', 'cap', (0.34 * s, 0.5 * s, 0.03 * s), P(0.36, 0, 0.7), rot=(0, 0.25, 0))
        m.cyl('body', 'coat', 0.31 * s, 0.31 * s, P(0.12, 0, 0.68), P(0.12, 0, 0.73), seg=10)
        m.sph('body', 'sac', 0.05 * s, P(0.4, 0, 0.78), seg=5)
        m.box('body', 'coat', (0.16 * s, 1.36 * s, 0.1 * s), P(-0.2, 0, 0.6), rot=(0, 0.2, 0))
        m.cyl('body', 'dark', 0.03 * s, 0.03 * s, P(-0.25, 0.3, 0.6), P(-0.6, 0.55, 1.5), seg=5)
        m.cyl('body', 'dark', 0.02 * s, 0.02 * s, P(-0.6, 0.55, 1.5), P(-0.45, 0.55, 1.62), seg=4)
        m.sph('body', 'sac', 0.12 * s, P(-0.6, 0.55, 1.32), seg=8)
        for k in range(6):
            a = k * 1.1
            m.cyl('body', 'shell2', 0.07 * s, 0.03 * s, P(-0.15 + 0.25 * math.cos(a), 0.4 * math.sin(a), 0.6), P(-0.15 + 0.27 * math.cos(a), 0.43 * math.sin(a), 0.72), seg=5)
    m.attach_pt('mouth', 'body', P(0.5, 0, 0.42))
    out(m, bevel=0.0)

    def run(t):                                       # it walks sideways: the body yawed a quarter across its heading
        p = gait(gp, t, swing=0.45, lift=0.3)
        p['body'] = R(z=0.9, d=(0, 0, 0.03 * s * sin01(2 * t)))
        p['claw_l'], p['claw_r'] = R(y=-0.2 + 0.1 * sin01(t)), R(y=-0.2 - 0.1 * sin01(t))
        return p

    def idle(t):
        k = sin01(t)
        return {'body': R(d=(0, 0, 0.02 * s * k)), 'claw_l': R(z=0.1 * k), 'claw_r': R(z=-0.1 * k)}

    def guard(k):                                     # the claws crossed in front of its face
        return {'body': R(y=-0.25 * k, d=(-0.08 * s * k, 0, 0.05 * s * k)), 'claw_l': R(z=-0.75 * k, y=-0.9 * k), 'claw_r': R(z=0.75 * k, y=-0.9 * k)}

    def windup(t):
        return guard(math.sin(pi * 0.5 * t))

    def special(t):
        p = guard(1.0)
        p['body'] = R(y=-0.25, d=(-0.08 * s, 0, (0.05 + 0.015 * sin01(t * 2)) * s))
        return p

    def attack(t):                                    # the lunge: claws flung wide and shut
        k = math.sin(pi * t)
        j = 1.0 - min(1.0, t * 2.5)
        p = guard(j)
        p['body'] = R(y=0.2 * k, d=(0.5 * s * k, 0, 0.04 * s * k))
        if j <= 0:
            p['claw_l'], p['claw_r'] = R(z=0.5 * k), R(z=-0.5 * k)
        return p

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.3 * k, d=(-0.12 * s * k, 0, 0))}

    clips(m, [('idle', 30, 30, True, idle), ('run', 12, 30, True, run), ('windup', 8, 30, False, windup), ('special', 20, 30, True, special),
              ('attack', 12, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Arc Eel: in pairs, a live line between them
def arc_eel():
    m = Model('arc_eel')
    m.bone('head', None, (0.5, 0, 0.35))
    prev, segs = 'head', []
    for i in range(4):
        m.bone('s%d' % i, prev, (0.25 - i * 0.42, 0, 0.33))
        prev = 's%d' % i
        segs.append(prev)
    mats5(m)
    m.sph('head', 'shell', 0.24, (0.55, 0, 0.36), scale=(1.5, 0.9, 0.8), seg=10)
    m.sph('head', 'shell2', 0.2, (0.58, 0, 0.3), scale=(1.4, 0.85, 0.6), seg=8)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.045, (0.78, sy * 0.12, 0.42), seg=6)
        m.cyl('head', 'dark', 0.03, 0.02, (0.6, sy * 0.14, 0.48), (0.5, sy * 0.3, 0.95), seg=5)       # two prongs: the tether leaves from between them
        m.sph('head', 'sac', 0.08, (0.5, sy * 0.3, 0.98), seg=6)
    for i in range(4):
        x0, x1 = 0.3 - i * 0.42, 0.3 - (i + 1) * 0.42
        r0, r1 = 0.2 - i * 0.035, 0.2 - (i + 1) * 0.035
        m.cyl(segs[i], 'shell', r0, r1, (x0, 0, 0.33), (x1, 0, 0.3), seg=8)
        m.sph(segs[i], 'sac', r0 * 0.5, ((x0 + x1) / 2, 0, 0.33 + r0 * 0.75), scale=(1.6, 1, 0.6), seg=6)   # a lamp a segment along its back
        m.box(segs[i], 'shell2', (0.3, 0.02, 0.2 - i * 0.03), ((x0 + x1) / 2 - 0.1, 0, 0.33 + r0 + 0.02), rot=(0, 0.5, 0))
    m.box('s3', 'shell2', (0.4, 0.02, 0.36), (-1.55, 0, 0.3))
    m.attach_pt('mouth', 'head', (0.5, 0, 0.98), (0, 0, 1))
    out(m, bevel=0.0)

    def wave(t, amp, f=1.0):
        p = {'head': R(z=-amp * 0.5 * sin01(t * f))}
        for i in range(4):
            p['s%d' % i] = R(z=amp * math.sin(2 * pi * (t * f - 0.22 * (i + 1))))
        return p

    def attack(t):                                    # the tether held: the head up, the body braced
        p = wave(t, 0.15, 2.0)
        p['head'] = R(y=-0.5, d=(0, 0, 0.15))
        return p

    def hit(t):
        return {'head': R(z=0.5 * (1 - t), d=(-0.1 * (1 - t), 0, 0))}

    clips(m, [('idle', 40, 30, True, lambda t: wave(t, 0.18)), ('run', 14, 30, True, lambda t: wave(t, 0.5)), ('attack', 20, 30, True, attack),
              ('special', 8, 30, True, lambda t: wave(t, 0.8)), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Inker: it spits at the player, not at the hero
def inker():
    m = Model('inker')
    m.bone('body', None, (0, 0, 0.7))
    m.bone('mantle', 'body', (-0.1, 0, 0.9))
    mats5(m)
    m.mat('ink', lin('#05080C'), rough=0.1, coat=1.0)
    m.sph('body', 'shell2', 0.36, (0.05, 0, 0.72), scale=(1.1, 1, 0.8), seg=10)
    m.sph('mantle', 'shell', 0.46, (-0.3, 0, 1.05), scale=(1.5, 0.95, 0.85), seg=12)
    m.cyl('mantle', 'shell', 0.3, 0.04, (-0.8, 0, 1.15), (-1.3, 0, 1.4), seg=8)
    for sy in (-1, 1):
        m.box('mantle', 'shell2', (0.5, 0.4, 0.03), (-0.75, sy * 0.45, 1.2), rot=(sy * 0.3, 0, sy * 0.4))       # fins
        m.sph('body', 'sac', 0.13, (0.3, sy * 0.24, 0.84), seg=8)                                             # big lamp eyes
        m.sph('body', 'dark', 0.06, (0.4, sy * 0.26, 0.85), seg=5)
    m.cyl('body', 'dark', 0.14, 0.1, (0.3, 0, 0.66), (0.62, 0, 0.6), seg=8)                                   # the siphon
    m.sph('body', 'ink', 0.09, (0.62, 0, 0.6), seg=6)
    for k in range(4):
        a = k * 1.57 + 0.5
        m.sph('mantle', 'sac', 0.05, (-0.35 + 0.3 * math.cos(a), 0.25 * math.sin(a), 1.42), seg=5)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.2, 0.0, -0.2)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.25, 0.55)), V((lx * 1.8, sy * 0.6, 0.5)), V((lx * 2.4, sy * 0.75, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.07, 0.03), mats=('shell2', 'shell'))
    m.attach_pt('mouth', 'body', (0.66, 0, 0.6))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.4, lift=0.25)
        p['mantle'] = R(y=0.08 * sin01(2 * t))
        return p

    def idle(t):
        return {'mantle': R(y=0.05 * sin01(t), d=(0, 0, 0.02 * sin01(t))), 'body': R(d=(0, 0, 0.02 * sin01(t)))}

    def windup(t):                                    # the mantle swells and rears
        return {'mantle': R(y=-0.4 * t, d=(-0.1 * t, 0, 0.1 * t)), 'body': R(y=-0.15 * t)}

    def attack(t):
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * min(1.0, t * 1.5))
        return {'mantle': R(y=-0.4 * k + 0.3 * j, d=(-0.1 * k + 0.15 * j, 0, 0.1 * k)), 'body': R(y=-0.15 * k + 0.1 * j, d=(0.1 * j, 0, 0))}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.3 * k, d=(-0.1 * k, 0, 0)), 'mantle': R(y=-0.2 * k)}

    clips(m, [('idle', 36, 30, True, idle), ('run', 14, 30, True, run), ('windup', 12, 30, False, windup), ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Gullwing: off the screen, then down a white line
def gullwing():
    m = Model('gullwing')
    m.bone('body', None, (0, 0, 2.2))
    for sn, sy in (('l', 1), ('r', -1)):
        m.bone('wing_' + sn, 'body', (0.05, sy * 0.18, 2.25))
        m.bone('tip_' + sn, 'wing_' + sn, (0.0, sy * 0.85, 2.25))
    mats5(m)
    m.sph('body', 'shell2', 0.24, (0, 0, 2.2), scale=(2.2, 0.9, 0.8), seg=10)
    m.sph('body', 'shell', 0.2, (-0.05, 0, 2.28), scale=(2.2, 0.9, 0.6), seg=8)
    m.cyl('body', 'sac', 0.07, 0.01, (0.48, 0, 2.2), (0.85, 0, 2.12), seg=6)                                  # the beak
    m.box('body', 'shell', (0.4, 0.5, 0.03), (-0.6, 0, 2.22), taper=(0.4, 1.0))                               # the tail
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.035, (0.42, sy * 0.1, 2.28), seg=5)
    for k in range(3):                                                                                        # three bombs under it
        m.sph('body', 'sac', 0.1, (0.22 - k * 0.24, 0, 2.02), scale=(1.2, 1, 1), seg=6)
    for sn, sy in (('l', 1), ('r', -1)):
        m.box('wing_' + sn, 'shell', (0.5, 0.7, 0.04), (0.0, sy * 0.52, 2.25))
        m.box('wing_' + sn, 'shell2', (0.2, 0.66, 0.045), (-0.22, sy * 0.52, 2.24))
        m.box('tip_' + sn, 'shell', (0.42, 0.75, 0.035), (-0.08, sy * 1.2, 2.25), taper=(0.35, 1.0))
        m.box('tip_' + sn, 'dark', (0.12, 0.2, 0.04), (-0.2, sy * 1.5, 2.25))
    m.attach_pt('mouth', 'body', (0.1, 0, 2.0), (0, 0, -1))
    out(m, bevel=0.0, ground=False)

    def flap(t, amp=0.45):
        k = sin01(t)
        return {'wing_l': R(x=amp * k), 'wing_r': R(x=-amp * k), 'tip_l': R(x=amp * 0.8 * sin01(t - 0.15)), 'tip_r': R(x=-amp * 0.8 * sin01(t - 0.15)),
                'body': R(d=(0, 0, -0.06 * k))}

    def attack(t):                                    # the dive: wings swept back, nose down, level again at the end
        k = math.sin(pi * t)
        return {'body': R(y=0.5 * k, d=(0, 0, -0.9 * k)), 'wing_l': R(z=-0.5 * k, x=0.2 * k), 'wing_r': R(z=0.5 * k, x=-0.2 * k), 'tip_l': R(z=-0.5 * k), 'tip_r': R(z=0.5 * k)}

    def hit(t):
        return {'body': R(x=0.9 * (1 - t), d=(-0.1 * (1 - t), 0, 0))}

    clips(m, [('idle', 30, 30, True, lambda t: flap(t, 0.2)), ('run', 12, 30, True, flap), ('attack', 45, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Barnacle: harmless small, a trap grown
def barnacle():
    m = Model('barnacle')
    m.bone('root')
    plates = {'lid_f': 0.0, 'lid_l': 2.094, 'lid_r': -2.094}
    for pn, a in plates.items():
        m.bone(pn, 'root', (0.3 * math.cos(a), 0.3 * math.sin(a), 0.75))
    mats5(m)
    m.cyl('root', 'shell2', 0.75, 0.42, (0, 0, -0.05), (0, 0, 0.75), seg=12)
    for k in range(6):
        a = k * 1.047 + 0.3
        m.cyl('root', 'shell', 0.14, 0.05, (0.72 * math.cos(a), 0.72 * math.sin(a), 0.0), (0.42 * math.cos(a), 0.42 * math.sin(a), 0.78), seg=5)
    m.sph('root', 'sac', 0.36, (0, 0, 0.7), scale=(1, 1, 0.6), seg=10)                                        # what is inside: seen through the gaps, bare when it opens
    m.cyl('root', 'sac', 0.47, 0.47, (0, 0, 0.74), (0, 0, 0.78), seg=12)
    for pn, a in plates.items():
        c, s_ = math.cos(a), math.sin(a)
        m.cyl(pn, 'shell2', 0.3, 0.03, (0.3 * c, 0.3 * s_, 0.75), (0.04 * c, 0.04 * s_, 1.25), seg=6)
        m.cyl(pn, 'shell', 0.06, 0.01, (0.05 * c, 0.05 * s_, 1.2), (0.0, 0.0, 1.5), seg=4)
    m.attach_pt('mouth', 'root', (0, 0, 1.0), (0, 0, 1))
    out(m, bevel=0.0)

    def lids(k):                                      # +1: the plates thrown wide
        return {'lid_f': R(y=1.1 * k), 'lid_l': R(y=-0.55 * k, x=-0.95 * k), 'lid_r': R(y=-0.55 * k, x=0.95 * k)}

    def hit(t):
        return lids(-0.1 * (1 - t))

    clips(m, [('idle', 40, 30, True, lambda t: lids(0.05 + 0.04 * sin01(t))), ('windup', 15, 30, False, lambda t: lids(0.5 * t)),
              ('attack', 10, 30, False, lambda t: lids(0.5 + 0.5 * math.sin(pi * min(1.0, t * 2)) if t < 0.5 else 1.0 - (t - 0.5) * 1.9)), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Undertow: six tentacles through the deck, and the head under the moon pool
def undertow_arm():
    m = Model('undertow_arm')
    m.bone('root')
    n, L = 5, 1.1
    prev = 'root'
    for i in range(n):
        m.bone('t%d' % i, prev, (0, 0, 0.1 + i * L))
        prev = 't%d' % i
    mats5(m)
    m.mat('steel', lin(STEEL), rough=0.45, metal=0.6)
    for k in range(7):                                                                                        # the deck torn up round it
        a = k * 0.9
        m.box('root', 'steel', (0.9, 0.7, 0.05), (1.15 * math.cos(a), 1.15 * math.sin(a), 0.22), rot=(0.5 * math.sin(a), -0.5 * math.cos(a), a))
    for i in range(n):
        z0, z1 = 0.1 + i * L, 0.1 + (i + 1) * L
        r0, r1 = 0.75 - i * 0.12, 0.75 - (i + 1) * 0.12
        b = 't%d' % i
        m.cyl(b, 'shell', r0, r1, (0, 0, z0), (0, 0, z1), seg=10)
        m.sph(b, 'shell', r1, (0, 0, z1), seg=8)
        for j in range(2):                                                                                    # suckers down its face (the side that comes down on you)
            z = z0 + (j + 0.5) * L / 2
            rr = r0 + (r1 - r0) * (j + 0.5) / 2
            m.cyl(b, 'shell2', rr * 0.42, rr * 0.3, (rr * 0.8, 0, z), (rr * 1.05, 0, z), seg=7)
            m.sph(b, 'sac', rr * 0.2, (rr * 1.05, 0, z), seg=5)
        m.cyl(b, 'sac', r0 * 1.02, r0 * 1.02, (0, 0, z0 + 0.02), (0, 0, z0 + 0.1), seg=10)                    # a yellow band a joint: its height read from above
    m.cyl('t4', 'shell2', 0.16, 0.01, (0, 0, 5.55), (0.5, 0, 6.1), seg=6)                                     # the hook
    m.attach_pt('mouth', 't4', (0, 0, 5.6), (0, 0, 1))
    out(m, bevel=0.0)

    def pose(bends, sway=0.0, t=0.0):
        p = {}
        for i, b in enumerate(bends):
            p['t%d' % i] = R(y=b, x=sway * math.sin(2 * pi * (t - 0.15 * i)))
        return p

    def idle(t):
        return pose([0.06, 0.1, 0.14, 0.2, 0.3], 0.07, t)

    def windup(t):                                    # it rears back, 1 s
        k = math.sin(pi * 0.5 * t)
        return pose([-0.25 * k, -0.25 * k, -0.2 * k, -0.1 * k, 0.3])

    def attack(t):                                    # and comes down along its face, flat on the deck
        k = min(1.0, t * 2.5)
        k = k * k
        return pose([-0.25 + 1.2 * k, -0.25 + 0.6 * k, -0.2 + 0.2 * k, -0.1 + 0.05 * k, 0.3 - 0.4 * k])

    def special(t):                                   # beaten down: slumped across the deck, twitching, until it comes back
        return pose([1.25, 0.25, 0.05 + 0.03 * sin01(t), 0.0, -0.2 + 0.1 * sin01(t * 2)])

    def hit(t):
        k = 1 - t
        return pose([-0.1 * k, -0.12 * k, -0.1 * k, 0.2, 0.3])

    clips(m, [('idle', 50, 30, True, idle), ('run', 50, 30, True, idle), ('windup', 30, 30, False, windup), ('attack', 14, 30, False, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, hit)])


def undertow():
    m = Model('undertow')
    m.bone('root')
    m.bone('head', 'root', (0, 0, 0))
    m.bone('jaw_l', 'head', (0.6, 1.0, 2.2))
    m.bone('jaw_r', 'head', (0.6, -1.0, 2.2))
    mats5(m)
    m.mat('steel', lin(STEEL), rough=0.45, metal=0.6)
    for k in range(10):                                                                                       # the moon pool's cover, burst outward (stays on the deck)
        a = k * 0.628
        m.box('root', 'steel', (1.4, 1.5, 0.06), (4.3 * math.cos(a), 4.3 * math.sin(a), 0.3), rot=(0.45 * math.sin(a), -0.45 * math.cos(a), a))
    rr = random.Random(23)
    m.sph('head', 'shell', 3.2, (-0.4, 0, 1.2), scale=(1.15, 1.0, 1.0), seg=20)                                # the skull
    m.sph('head', 'shell2', 2.6, (0.5, 0, 0.9), scale=(1.0, 0.9, 0.8), seg=14)
    for k in range(9):                                                                                        # a crest of yellow lamps over the crown: all that shows while it is under
        a = -1.2 + k * 0.3
        m.cyl('head', 'shell', 0.3, 0.05, (-0.4 + 2.9 * math.cos(a) * 0.3, 2.9 * math.sin(a) * 0.75, 3.9 - 0.9 * abs(math.sin(a))),
              (-0.5 + 3.4 * math.cos(a) * 0.3, 3.3 * math.sin(a) * 0.8, 5.0 - 1.2 * abs(math.sin(a))), seg=5)
        m.sph('head', 'sac', 0.22, (-0.5 + 3.4 * math.cos(a) * 0.3, 3.3 * math.sin(a) * 0.8, 5.05 - 1.2 * abs(math.sin(a))), seg=6)
    for k in range(14):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.5, 2.6)
        m.sph('head', 'shell2', rr.uniform(0.15, 0.35), (-0.4 + 1.15 * d * math.cos(a), d * math.sin(a), 1.2 + 3.2 * math.sqrt(max(0.0, 1 - (d / 3.2) ** 2))), scale=(1, 1, 0.5), seg=5)
    m.sph('head', 'sac', 1.15, (2.3, 0, 2.0), seg=14)                                                         # the eye in its throat: the weak place, bare when the beak opens
    m.sph('head', 'dark', 0.5, (3.25, 0, 2.05), scale=(0.5, 0.35, 1.2), seg=8)
    for sy in (-1, 1):
        for k in range(3):
            m.sph('head', 'eye', 0.16, (2.0 + 0.3 * k, sy * (1.9 - 0.25 * k), 3.2 - 0.3 * k), seg=6)
    for sn, sy in (('l', 1), ('r', -1)):                                                                      # the beak: two halves that part sideways
        b = 'jaw_' + sn
        m.sph(b, 'shell2', 1.5, (2.3, sy * 0.85, 2.0), scale=(1.5, 0.62, 1.25), seg=12)
        m.cyl(b, 'shell2', 0.8, 0.05, (3.6, sy * 0.6, 2.0), (5.0, sy * 0.15, 1.5), seg=8)
        m.cyl(b, 'dark', 0.2, 0.2, (1.2, sy * 1.2, 1.0), (3.4, sy * 0.8, 0.9), seg=5)
    m.attach_pt('mouth', 'head', (3.4, 0, 2.0))
    out(m, bevel=0.0)
    DOWN = -4.3                                       # under the deck: only the crest's lamps are above it

    def jaws(k):
        return {'jaw_l': R(z=0.6 * k), 'jaw_r': R(z=-0.6 * k)}

    def idle(t):
        p = {'head': R(d=(0, 0, DOWN + 0.12 * sin01(t)))}
        p.update(jaws(0.0))
        return p

    def special(t):                                   # up through the moon pool, the beak open on the eye: 6 s of it
        p = {'head': R(y=-0.12 + 0.02 * sin01(t), d=(0, 0, 0.2 + 0.1 * sin01(t)))}
        p.update(jaws(0.9 + 0.1 * sin01(t * 2)))
        return p

    def windup(t):                                    # it shoulders up half way
        k = math.sin(pi * 0.5 * t)
        p = {'head': R(y=-0.2 * k, d=(0, 0, DOWN + 2.6 * k))}
        p.update(jaws(0.3 * k))
        return p

    def attack(t):                                    # and drops: the wave goes out
        k = 1.0 - min(1.0, t * 2.0)
        p = {'head': R(y=-0.2 * k, d=(0, 0, DOWN + 2.6 * k))}
        p.update(jaws(0.3 * k))
        return p

    def hit(t):
        k = 1 - t
        p = {'head': R(x=0.04 * k, d=(-0.2 * k, 0, 0.2))}
        p.update(jaws(0.9))
        return p

    clips(m, [('idle', 60, 30, True, idle), ('run', 60, 30, True, idle), ('windup', 30, 30, False, windup), ('attack', 14, 30, False, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    def P(name):
        m = Model(name)
        m.bone('root')
        m.mat('steel', lin(STEEL), rough=0.45, metal=0.6)
        m.mat('dark', lin('#1A2026'), rough=0.6, metal=0.4)
        m.mat('white', lin(WHITE), rough=0.5)
        m.mat('rust', lin(RUST), rough=0.7)
        return m

    def B(m, mat, size, c, **kw):
        m.box('root', mat, size, c, **kw)

    def C(m, mat, r0, r1, a, b, seg=10):
        m.cyl('root', mat, r0, r1, a, b, seg=seg)

    m = P('w05_crate')                               # a cargo crate of blue-grey ply (not yellow: that is the fauna's), 1.8 m square, 1.5 high (blocker 1.8 x 1.8)
    m.mat('wood', lin(WOOD), rough=0.8)
    B(m, 'wood', (1.7, 1.7, 1.4), (0, 0, 0.78))
    for x in (-0.6, 0.6):
        B(m, 'steel', (0.12, 1.76, 1.46), (x, 0, 0.78))
    B(m, 'dark', (1.8, 1.8, 0.1), (0, 0, 0.05))
    B(m, 'white', (0.5, 0.02, 0.3), (0, -0.86, 0.9))
    out(m, bevel=0.0)

    m = P('w05_container')                           # a 20-foot box, 6.2 x 2.6, 2.6 high
    m.mat('cargo', lin(CARGO), rough=0.6)
    m.mat('cargo2', lin(BLUE), rough=0.6)
    B(m, 'cargo', (6.1, 2.5, 2.5), (0, 0, 1.3))
    for k in range(15):
        B(m, 'cargo', (0.14, 2.6, 2.3), (-2.8 + k * 0.4, 0, 1.3))
        B(m, 'cargo', (0.14, 2.3, 0.06), (-2.8 + k * 0.4, 0, 2.58))
    for x in (-3.05, 3.05):
        for y in (-1.25, 1.25):
            B(m, 'dark', (0.14, 0.14, 2.6), (x, y, 1.3))
    B(m, 'cargo2', (0.06, 2.3, 2.3), (3.1, 0, 1.3))
    B(m, 'white', (1.6, 0.02, 0.5), (-1.2, -1.31, 1.8))
    out(m, bevel=0.0)

    m = P('w05_load')                                # the crane's load: a slung pallet of cargo, 5.5 m square (the Crane Deck's crusher)
    m.mat('cargo', lin(CARGO), rough=0.6)
    m.mat('cargo2', lin(BLUE), rough=0.6)
    B(m, 'dark', (5.6, 5.6, 0.25), (0, 0, 0.12))
    B(m, 'cargo', (5.0, 2.4, 2.2), (0, 1.3, 1.35))
    B(m, 'cargo2', (5.0, 2.4, 2.2), (0, -1.3, 1.35))
    for x in (-2.7, 2.7):
        for y in (-2.7, 2.7):
            C(m, 'steel', 0.05, 0.05, (x, y, 0.2), (0, 0, 6.0), seg=5)
    C(m, 'white', 0.3, 0.2, (0, 0, 6.0), (0, 0, 6.8), seg=8)
    out(m, bevel=0.0)

    m = P('w05_pipe_run')                            # 8 m of three pipes on saddles (blocker 8 x 1.4), 1.3 m high
    for k, (y, z, r, mat) in enumerate(((-0.4, 0.55, 0.3, 'steel'), (0.35, 0.6, 0.34, 'white'), (0.0, 1.05, 0.22, 'rust'))):
        C(m, mat, r, r, (-4, y, z), (4, y, z))
        for x in (-2.0, 2.0):
            C(m, 'dark', r + 0.07, r + 0.07, (x - 0.06, y, z), (x + 0.06, y, z))
    for x in (-3.4, 0.0, 3.4):
        B(m, 'dark', (0.3, 1.4, 0.3), (x, 0, 0.15))
    C(m, 'rust', 0.12, 0.12, (1.0, 0, 1.05), (1.0, 0, 1.45), seg=6)
    C(m, 'rust', 0.3, 0.3, (1.0, 0, 1.45), (1.0, 0, 1.5), seg=8)
    out(m, bevel=0.0)

    m = P('w05_tank')                                # a pressure tank, r 1.8, 2.6 m
    C(m, 'white', 1.75, 1.75, (0, 0, 0.1), (0, 0, 2.0), seg=16)
    m.sph('root', 'white', 1.75, (0, 0, 2.0), scale=(1, 1, 0.35), seg=14)
    C(m, 'rust', 1.8, 1.8, (0, 0, 0.9), (0, 0, 1.15), seg=16)
    C(m, 'dark', 1.85, 1.85, (0, 0, 0), (0, 0, 0.15), seg=16)
    C(m, 'steel', 0.15, 0.15, (0.6, 0.4, 2.4), (0.6, 0.4, 3.0), seg=6)
    out(m, bevel=0.0)

    m = P('w05_winch')                               # a mooring winch (blocker r 1.1), 1.3 m
    B(m, 'dark', (1.9, 1.5, 0.2), (0, 0, 0.1))
    C(m, 'rust', 0.5, 0.5, (0, -0.6, 0.75), (0, 0.6, 0.75), seg=12)
    for y in (-0.65, 0.65):
        C(m, 'steel', 0.72, 0.72, (0, y - 0.04, 0.75), (0, y + 0.04, 0.75), seg=12)
        B(m, 'steel', (0.5, 0.12, 0.75), (0, y * 1.15, 0.4))
    B(m, 'white', (0.5, 0.5, 0.5), (0.75, 0, 0.45))
    out(m, bevel=0.0)

    m = P('w05_bollard')                             # a mooring bollard (blocker r 0.45), 0.8 m
    C(m, 'white', 0.3, 0.26, (0, 0, 0), (0, 0, 0.7))
    C(m, 'white', 0.42, 0.42, (0, 0, 0.66), (0, 0, 0.8))
    C(m, 'dark', 0.45, 0.45, (0, 0, 0), (0, 0, 0.08))
    out(m, bevel=0.0)

    m = P('w05_pump')                                # a pump (blocker r 1.5), 1.9 m
    m.mat('body', lin('#3E6A72'), rough=0.5)
    C(m, 'dark', 1.45, 1.45, (0, 0, 0), (0, 0, 0.2), seg=12)
    C(m, 'body', 0.9, 0.9, (0, 0, 0.2), (0, 0, 1.5), seg=12)
    m.sph('root', 'body', 0.9, (0, 0, 1.5), scale=(1, 1, 0.4), seg=10)
    C(m, 'steel', 0.45, 0.45, (0, 0, 1.0), (1.4, 0, 1.0))
    C(m, 'white', 0.55, 0.55, (1.3, 0, 1.0), (1.42, 0, 1.0))
    C(m, 'steel', 0.3, 0.3, (0, 0, 0.6), (0, -1.4, 0.6))
    C(m, 'rust', 0.38, 0.38, (0, -1.3, 0.6), (0, -1.42, 0.6))
    C(m, 'rust', 0.08, 0.08, (0, 0, 1.8), (0, 0, 2.1), seg=5)
    C(m, 'rust', 0.3, 0.3, (0, 0, 2.1), (0, 0, 2.15), seg=8)
    out(m, bevel=0.0)

    m = P('w05_lamp')                                # a deck floodlight on a post, 2.7 m (blocker r 0.4): faces along +x
    m.mat('glow', lin('#CFE6FF'), rough=0.3, glow=10.0)
    C(m, 'steel', 0.07, 0.07, (0, 0, 0), (0, 0, 2.5), seg=6)
    C(m, 'dark', 0.3, 0.1, (0, 0, 0), (0, 0, 0.25), seg=8)
    B(m, 'dark', (0.3, 0.7, 0.4), (0.05, 0, 2.6), rot=(0, 0.5, 0))
    B(m, 'glow', (0.06, 0.6, 0.3), (0.2, 0, 2.52), rot=(0, 0.5, 0))
    out(m, bevel=0.0)

    m = P('w05_mast')                                # a lightning mast, 3 m (blocker r 0.4): a red beacon and a spike
    m.mat('glow', lin('#FF3A2A'), rough=0.3, glow=8.0)
    C(m, 'white', 0.08, 0.05, (0, 0, 0), (0, 0, 2.6), seg=6)
    C(m, 'rust', 0.085, 0.07, (0, 0, 0.9), (0, 0, 1.5), seg=6)
    C(m, 'dark', 0.3, 0.12, (0, 0, 0), (0, 0, 0.3), seg=8)
    m.sph('root', 'glow', 0.16, (0, 0, 2.65), seg=8)
    C(m, 'steel', 0.03, 0.005, (0, 0, 2.7), (0, 0, 3.3), seg=4)
    for k in range(3):
        a = k * 2.094
        C(m, 'steel', 0.012, 0.012, (0, 0, 2.2), (0.9 * math.cos(a), 0.9 * math.sin(a), 0.02), seg=3)
    out(m, bevel=0.0)

    m = P('w05_hatch')                               # a deck hatch, 1.4 m, its cover thrown back: what comes up through the deck comes up here (flat, no blocker)
    B(m, 'dark', (1.4, 1.4, 0.06), (0, 0, 0.03))
    B(m, 'steel', (1.5, 0.1, 0.1), (0, 0.72, 0.05))
    B(m, 'steel', (1.5, 0.1, 0.1), (0, -0.72, 0.05))
    B(m, 'steel', (0.1, 1.5, 0.1), (0.72, 0, 0.05))
    B(m, 'steel', (0.1, 1.5, 0.1), (-0.72, 0, 0.05))
    B(m, 'steel', (1.3, 1.3, 0.05), (-1.25, 0, 0.12), rot=(0, 0.12, 0))
    out(m, bevel=0.0, ground=False)

    m = P('w05_vent')                                # a steam vent, r 1.3, flat: a white ring round a grille (the Pump Hall's hazard)
    C(m, 'white', 1.3, 1.3, (0, 0, 0), (0, 0, 0.04), seg=16)
    C(m, 'dark', 1.05, 1.05, (0, 0, 0.02), (0, 0, 0.06), seg=16)
    for k in range(5):
        B(m, 'steel', (2.0 - abs(k - 2) * 0.35, 0.08, 0.05), (0, -0.7 + k * 0.35, 0.07))
    out(m, bevel=0.0, ground=False)

    m = P('w05_barrel')                              # an oil drum (blocker r 0.35), 0.9 m
    m.mat('drum', lin('#A8382A'), rough=0.5)
    C(m, 'drum', 0.33, 0.33, (0, 0, 0), (0, 0, 0.9))
    for z in (0.3, 0.6):
        C(m, 'drum', 0.35, 0.35, (0, 0, z - 0.02), (0, 0, z + 0.02))
    C(m, 'dark', 0.3, 0.3, (0, 0, 0.9), (0, 0, 0.91))
    out(m, bevel=0.0)

    m = P('w05_coil')                                # a coil of mooring rope, flat (no blocker)
    m.mat('rope', lin('#B8A070'), rough=0.9)
    for k in range(3):
        C(m, 'rope', 0.75 - k * 0.08, 0.75 - k * 0.08, (0, 0, k * 0.14), (0, 0, k * 0.14 + 0.13), seg=12)
    C(m, 'dark', 0.4, 0.4, (0, 0, 0.3), (0, 0, 0.43), seg=10)
    C(m, 'rope', 0.07, 0.07, (0.7, 0, 0.07), (1.5, 0.5, 0.07), seg=5)
    out(m, bevel=0.0)

    m = P('w05_buoy')                                # a marker buoy in the sea, 1.6 m: its lamp takes the arena light's colour (red to port, green to starboard)
    m.mat('float', lin('#B8402A'), rough=0.5)
    m.mat('glow', (1.0, 1.0, 1.0), rough=0.3, glow=6.0)
    C(m, 'float', 0.6, 0.45, (0, 0, -0.2), (0, 0, 0.5), seg=10)
    for k in range(3):
        a = k * 2.094
        C(m, 'steel', 0.03, 0.03, (0.4 * math.cos(a), 0.4 * math.sin(a), 0.5), (0, 0, 1.4), seg=4)
    m.sph('root', 'glow', 0.16, (0, 0, 1.45), seg=8)
    out(m, bevel=0.0, ground=False)

    m = P('w05_rail')                                # 4 m of guard rail, 1.1 m: along x (the deck's edge; outside the bounds, no blocker)
    for x in (-2.0, 0.0, 2.0):
        C(m, 'white', 0.04, 0.04, (x, 0, 0), (x, 0, 1.1), seg=5)
    for z in (0.55, 1.1):
        C(m, 'white', 0.035, 0.035, (-2.05, 0, z), (2.05, 0, z), seg=5)
    B(m, 'dark', (4.1, 0.12, 0.12), (0, 0, 0.06))
    out(m, bevel=0.0)

    m = P('w05_bulkhead')                            # 8 m of the hall's far wall, 3.4 m high: plates, a pipe, a door; faces -y
    B(m, 'steel', (8.0, 0.4, 3.4), (0, 0, 1.7))
    for k in range(5):
        B(m, 'dark', (0.14, 0.5, 3.4), (-4 + k * 2.0, 0, 1.7))
    C(m, 'white', 0.18, 0.18, (-4, -0.4, 2.6), (4, -0.4, 2.6), seg=8)
    C(m, 'rust', 0.12, 0.12, (-4, -0.35, 2.2), (4, -0.35, 2.2), seg=6)
    B(m, 'white', (1.0, 0.06, 2.0), (1.0, -0.22, 1.0))
    C(m, 'dark', 0.2, 0.2, (1.0, -0.26, 1.2), (1.0, -0.3, 1.2), seg=8)
    B(m, 'rust', (8.0, 0.44, 0.3), (0, 0, 0.15))
    out(m, bevel=0.0)

    m = P('w05_bridge')                              # a gangway's frame, 6.6 x 5 m: kerbs along its sides, the sea under its grating (flat, no blocker)
    for y in (-2.5, 2.5):
        B(m, 'white', (6.6, 0.16, 0.3), (0, y, 0.15))
        for x in (-3.0, 0.0, 3.0):
            B(m, 'rust', (0.2, 0.2, 0.36), (x, y, 0.18))
    for x in (-3.25, 3.25):
        B(m, 'dark', (0.14, 5.0, 0.06), (x, 0, 0.03))
    out(m, bevel=0.0, ground=False)

    def lattice(m, base, top, h, z0=0.0, mat='steel', r=0.12, bays=4):
        for sx in (-1, 1):
            for sy in (-1, 1):
                C(m, mat, r, r * 0.8, (sx * base, sy * base, z0), (sx * top, sy * top, z0 + h), seg=5)
        for k in range(bays):
            f0, f1 = k / bays, (k + 1) / bays
            w0, w1 = base + (top - base) * f0, base + (top - base) * f1
            za, zb = z0 + h * f0, z0 + h * f1
            for a, b in (((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1)), ((1, -1), (1, 1))):
                C(m, mat, r * 0.5, r * 0.5, (a[0] * w0, a[1] * w0, za), (b[0] * w1, b[1] * w1, zb), seg=4)
                C(m, mat, r * 0.5, r * 0.5, (a[0] * w1, a[1] * w1, zb), (b[0] * w1, b[1] * w1, zb), seg=4)

    m = P('w05_derrick')                             # a drilling derrick, 13 m, on its own legs out of the sea: the far side only
    m.mat('glow', lin('#FF3A2A'), rough=0.3, glow=8.0)
    B(m, 'dark', (5.4, 5.4, 0.5), (0, 0, 0.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            C(m, 'rust', 0.4, 0.4, (sx * 2.2, sy * 2.2, -1.0), (sx * 2.2, sy * 2.2, 0.6), seg=8)
    lattice(m, 2.3, 0.6, 11.5, z0=0.85, r=0.14, bays=5)
    B(m, 'white', (1.6, 1.6, 0.5), (0, 0, 12.5))
    m.sph('root', 'glow', 0.3, (0, 0, 13.0), seg=8)
    out(m, bevel=0.0, ground=False)

    m = P('w05_stack')                               # a flare stack, 10 m, banded red and white, burning: the far side only
    m.mat('band', lin('#B8402A'), rough=0.5)
    m.mat('fire', lin('#FF8A3A'), rough=0.3, glow=9.0)
    C(m, 'rust', 0.5, 0.5, (0, 0, -1.0), (0, 0, 0.5), seg=8)
    B(m, 'dark', (3.0, 3.0, 0.4), (0, 0, 0.5))
    for k in range(6):
        C(m, 'band' if k % 2 else 'white', 0.75 - k * 0.05, 0.7 - k * 0.05, (0, 0, 0.7 + k * 1.45), (0, 0, 0.7 + (k + 1) * 1.45), seg=10)
    m.sph('root', 'fire', 0.7, (0.2, 0, 10.1), scale=(1.0, 0.8, 1.6), seg=8)
    m.sph('root', 'fire', 0.4, (0.6, 0.1, 11.0), scale=(1.0, 0.8, 1.5), seg=6)
    out(m, bevel=0.0, ground=False)

    m = P('w05_crane')                               # the deck crane: a pedestal 6 m, a cab, a 12 m boom along +x (the arena turns it over the deck)
    m.mat('boom', lin('#C8502A'), rough=0.5)
    m.mat('glow', lin('#CFE6FF'), rough=0.3, glow=10.0)
    C(m, 'white', 1.5, 1.3, (0, 0, -1.0), (0, 0, 6.0), seg=12)
    C(m, 'dark', 1.9, 1.9, (0, 0, 6.0), (0, 0, 6.4), seg=12)
    B(m, 'boom', (3.2, 2.6, 2.2), (-0.3, 0, 7.5))
    B(m, 'dark', (0.1, 1.8, 1.0), (1.32, 0, 7.8))
    B(m, 'glow', (0.1, 0.8, 0.3), (1.35, 0, 6.8))
    for sy in (-1, 1):
        C(m, 'boom', 0.14, 0.1, (1.0, sy * 0.9, 6.8), (12.0, sy * 0.25, 10.5), seg=5)
        C(m, 'boom', 0.1, 0.08, (0.5, sy * 0.7, 8.6), (12.0, sy * 0.2, 10.9), seg=5)
    for k in range(8):
        x = 1.6 + k * 1.35
        f = (x - 1.0) / 11.0
        yw, zl, zu = 0.9 - 0.65 * f, 6.8 + 3.7 * f, 8.6 + 2.3 * f
        C(m, 'boom', 0.05, 0.05, (x, -yw, zl), (x + 0.67, yw, zl + 0.2), seg=4)
        C(m, 'boom', 0.05, 0.05, (x, yw, zl), (x, yw * 0.8, zu), seg=4)
        C(m, 'boom', 0.05, 0.05, (x, -yw, zl), (x, -yw * 0.8, zu), seg=4)
    C(m, 'steel', 0.03, 0.03, (11.8, 0, 10.6), (11.8, 0, 7.6), seg=4)
    m.sph('root', 'steel', 0.25, (11.8, 0, 7.5), seg=6)
    out(m, bevel=0.0, ground=False)


if __name__ == '__main__':
    for name, fn in (('deckcrab', deckcrab), ('harbourmaster', lambda: deckcrab('harbourmaster', 1.5)), ('arc_eel', arc_eel), ('inker', inker), ('gullwing', gullwing),
                     ('barnacle', barnacle), ('undertow_arm', undertow_arm), ('undertow', undertow), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W05 done')
