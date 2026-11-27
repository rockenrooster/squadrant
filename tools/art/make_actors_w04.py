"""Pack A7's meshes and clips: world 4, The Underglow. The Mycelids (Sporeling, Lantern, Rootling, Shambler, Glowmoth),
the supervisor Old Shambles, the boss The Mother Cap and her root node, and the cavern's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w04.py [-- --only sporeling,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body slate #20263A, second lichen #4C6A5A, glow ghost
violet #C58CFF (ART_DIRECTION 2). The cave's own fungus glows green and its moss cyan; violet is the fauna's alone.
The bodies are dark in a dark place on purpose: a Mycelid is read by its violet and by the pale mycelium on it.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, TWO_SIDED, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

SLATE, LICHEN, VIOLET, PALE, DARK, HAZ, ROCK, GREEN, CYAN = '#20263A', '#4C6A5A', '#C58CFF', '#B8B0C0', '#14161E', '#FFB01E', '#4A4E58', '#6CFF7A', '#4AF0E0'


def mats4(m):
    m.mat('shell', lin(SLATE), rough=0.35, coat=0.4)
    m.mat('shell2', lin(LICHEN), rough=0.55)
    m.mat('pale', lin(PALE), rough=0.6)
    m.mat('sac', lin(VIOLET), rough=0.20, glow=1.6, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('dark', lin(DARK), rough=0.6)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def cap(m, bone, c, r, flat=0.45, mat='shell', gills=True, seg=14):
    """A mushroom cap at c: a flattened dome, violet gills under its rim and a violet lip round it (the play camera
    looks down: what is under a cap is never seen, so the glow has to show past its edge)."""
    m.sph(bone, mat, r, c, scale=(1, 1, flat), seg=seg)
    if gills:
        m.cyl(bone, 'sac', r * 1.06, r * 1.06, (c[0], c[1], c[2] - 0.03 * r), (c[0], c[1], c[2] + 0.03 * r), seg=seg)
    if gills:
        m.cyl(bone, 'sac', r * 0.86, r * 0.6, (c[0], c[1], c[2] - r * flat * 0.25), (c[0], c[1], c[2] - r * flat * 0.25 - 0.06 * r - 0.03), seg=seg)


# ------------------------------------------------------------------ Sporeling: a cap on four stub legs
def sporeling():
    m = Model('sporeling')
    m.bone('body', None, (0, 0, 0.4))
    m.bone('cap', 'body', (0, 0, 0.6))
    mats4(m)
    m.cyl('body', 'pale', 0.2, 0.16, (0, 0, 0.25), (0.02, 0, 0.62), seg=8)
    cap(m, 'cap', (0.02, 0, 0.7), 0.42)
    for k in range(5):
        a = k * 1.256
        m.sph('cap', 'sac', 0.055, (0.02 + 0.2 * math.cos(a), 0.2 * math.sin(a), 0.86), seg=5)
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.035, (0.19, sy * 0.08, 0.5), seg=6)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.12, -0.12)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.12, 0.3)), V((lx * 1.6, sy * 0.3, 0.3)), V((lx * 2.0, sy * 0.36, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.06, 0.05), mats=('pale', 'shell2'))
    m.attach_pt('mouth', 'body', (0.25, 0, 0.45))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.5, lift=0.3)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['cap'] = R(y=0.12 * sin01(2 * t))
        return p

    def idle(t):
        return {'cap': R(y=0.06 * sin01(t), d=(0, 0, 0.015 * sin01(t)))}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.3 * k, d=(0.25 * k, 0, 0)), 'cap': R(y=0.5 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.3 * k, d=(-0.1 * k, 0, 0)), 'cap': R(y=-0.4 * k)}

    clips(m, [('idle', 24, 30, True, idle), ('run', 10, 30, True, run), ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Lantern: a light that floats, and it is not on your side
def lantern():
    m = Model('lantern')
    m.bone('body', None, (0, 0, 1.7))
    m.bone('bulb', 'body', (0, 0, 1.6))
    m.bone('tail', 'body', (0, 0, 1.3))
    mats4(m)
    cap(m, 'body', (0, 0, 2.0), 0.5, flat=0.55, gills=False)
    m.sph('bulb', 'sac', 0.36, (0, 0, 1.62), seg=12)                       # the light itself
    m.cyl('body', 'pale', 0.06, 0.06, (0, 0, 1.9), (0, 0, 2.0), seg=6)
    for k in range(5):
        a = k * 1.256 + 0.3
        p0 = V((0.3 * math.cos(a), 0.3 * math.sin(a), 1.85))
        p1 = V((0.42 * math.cos(a), 0.42 * math.sin(a), 1.2))
        p2 = V((0.3 * math.cos(a + 0.4), 0.3 * math.sin(a + 0.4), 0.55))
        m.cyl('body', 'pale', 0.035, 0.03, p0, p1, seg=5)
        m.cyl('tail', 'pale', 0.03, 0.005, p1, p2, seg=5)
    m.attach_pt('mouth', 'bulb', (0, 0, 1.62), (0, 0, -1))
    out(m, bevel=0.0, ground=False)

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.1 * s)), 'bulb': R(d=(0, 0, -0.03 * s)), 'tail': R(x=0.12 * sin01(t + 0.2), y=0.12 * cos01(t))}

    def run(t):
        s = sin01(t)
        return {'body': R(y=0.2, d=(0, 0, 0.08 * s)), 'tail': R(y=-0.45 + 0.1 * s)}

    def attack(t):                                    # the death flash and the flare are the same gesture: the bulb drops and swells out of the hood
        k = math.sin(pi * t)
        return {'bulb': R(d=(0, 0, -0.3 * k)), 'body': R(d=(0, 0, 0.12 * k))}

    def hit(t):
        k = 1 - t
        return {'body': R(x=0.4 * k, d=(-0.1 * k, 0, 0))}

    clips(m, [('idle', 40, 30, True, idle), ('run', 24, 30, True, run), ('attack', 12, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Rootling: a stalk that tethers to its neighbours
def rootling():
    m = Model('rootling')
    m.bone('root')
    m.bone('stalk', 'root', (0, 0, 0.1))
    m.bone('head', 'stalk', (0.1, 0, 1.5))
    mats4(m)
    for k in range(5):
        a = k * 1.256 + 0.2
        m.cyl('root', 'shell2', 0.16, 0.03, (0.1 * math.cos(a), 0.1 * math.sin(a), 0.25), (0.95 * math.cos(a), 0.95 * math.sin(a), 0.0), seg=6)
    m.cyl('stalk', 'shell', 0.24, 0.17, (0, 0, 0.1), (0.1, 0, 1.5), seg=10)
    for z in (0.6, 1.05):
        m.cyl('stalk', 'pale', 0.25, 0.25, (0.03, 0, z), (0.035, 0, z + 0.08), seg=10)
    m.sph('head', 'shell2', 0.32, (0.12, 0, 1.62), scale=(1, 1, 0.9), seg=10)
    m.sph('head', 'sac', 0.2, (0.14, 0, 1.9), seg=8)                        # the node the tether leaves from
    for sy in (-1, 1):
        m.cyl('head', 'pale', 0.06, 0.005, (0.12, sy * 0.25, 1.65), (0.5, sy * 0.6, 1.95), seg=5)
        m.sph('head', 'eye', 0.04, (0.4, sy * 0.12, 1.66), seg=6)
    m.attach_pt('mouth', 'head', (0.14, 0, 1.95), (0, 0, 1))
    out(m, bevel=0.0)

    def idle(t):
        return {'stalk': R(y=0.06 * sin01(t), x=0.05 * cos01(t)), 'head': R(z=0.25 * sin01(t))}

    def windup(t):
        return {'stalk': R(y=-0.3 * t), 'head': R(y=-0.4 * t)}

    def attack(t):                                    # the tether held: it leans into the line and hums
        return {'stalk': R(y=0.18 + 0.03 * sin01(t * 4)), 'head': R(y=0.2, z=0.05 * sin01(t * 6))}

    def hit(t):
        k = 1 - t
        return {'stalk': R(y=-0.25 * k, x=0.15 * k)}

    clips(m, [('idle', 36, 30, True, idle), ('windup', 12, 30, False, windup), ('attack', 30, 30, True, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Shambler (and Old Shambles): a heap of the cave that walks
def shambler(name='shambler'):
    old = name != 'shambler'
    m = Model(name)
    m.bone('body', None, (0, 0, 1.7))
    m.bone('head', 'body', (1.0, 0, 2.2))
    sh = {'l': V((0.5, 1.1, 2.3)), 'r': V((0.5, -1.1, 2.3))}
    el = {'l': V((1.2, 1.7, 1.4)), 'r': V((1.2, -1.7, 1.4))}
    hd = {'l': V((1.9, 1.5, 0.45)), 'r': V((1.9, -1.5, 0.45))}
    for s in ('l', 'r'):
        m.bone('arm_' + s, 'body', sh[s])
        m.bone('fore_' + s, 'arm_' + s, el[s])
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('leg_' + s, 'body', (-0.3, sy * 0.7, 1.1))
    mats4(m)
    if old:
        m.mat('hazard', lin(HAZ), rough=0.4)
        m.mat('lamp', lin('#FF9A4A'), rough=0.3, glow=10.0)
    m.blob('body', 'shell2', 1.0, (0, 0, 1.75), scale=(1.3, 1.15, 1.2), rough=0.18, freq=1.1, sub=3, seed=2.0)
    for k, (x, y, z, r) in enumerate(((-0.5, 0.3, 2.9, 0.75), (0.2, -0.5, 3.0, 0.6), (-0.9, -0.6, 2.5, 0.55), (-0.1, 0.8, 2.6, 0.45))):
        m.cyl('body', 'pale', 0.14, 0.1, (x, y, z - 0.6), (x, y, z), seg=6)                      # caps growing on its back
        cap(m, 'body', (x, y, z), r, seg=10)
    for k, (x, y, z) in enumerate(((-1.1, 0.4, 1.9), (-1.0, -0.2, 2.2), (-0.6, 1.0, 1.7), (-0.7, -1.0, 1.9))):
        m.sph('body', 'sac', 0.24, (x, y, z), seg=8)                                              # the buds it raises the dead with
    cap(m, 'head', (1.1, 0, 2.35), 0.5, flat=0.6, seg=10)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.07, (1.4, sy * 0.2, 2.15), seg=6)
    for s, sy in (('l', 1), ('r', -1)):
        m.sph('arm_' + s, 'shell2', 0.4, sh[s], seg=8)
        m.cyl('arm_' + s, 'pale', 0.22, 0.2, sh[s], el[s], seg=8)                                 # arms of twisted mycelium
        m.cyl('arm_' + s, 'pale', 0.1, 0.1, sh[s] + V((0, 0, -0.3)), el[s] + V((0, sy * 0.2, 0.1)), seg=6)
        m.sph('fore_' + s, 'shell2', 0.26, el[s], seg=8)
        m.cyl('fore_' + s, 'pale', 0.2, 0.26, el[s], hd[s], seg=8)
        m.blob('fore_' + s, 'shell', 0.6, hd[s], scale=(1.1, 1.0, 0.8), rough=0.25, sub=2, seed=4.0 + sy)   # a club of rock it has grown round
        m.cyl('leg_' + s, 'shell2', 0.42, 0.36, (-0.3, sy * 0.7, 1.1), (-0.25, sy * 0.8, 0.2), seg=10)
        m.sph('leg_' + s, 'shell', 0.42, (-0.15, sy * 0.8, 0.15), scale=(1.3, 1, 0.5), seg=8)
    if old:
        m.sph('head', 'hazard', 0.5, (1.1, 0, 2.62), scale=(1, 1, 0.7), seg=10)                   # a miner's helmet, lamp still lit
        m.box('head', 'hazard', (0.5, 1.1, 0.06), (1.35, 0, 2.5))
        m.sph('head', 'lamp', 0.16, (1.55, 0, 2.72), seg=8)
        m.cyl('body', 'pale', 0.07, 0.07, (-0.9, 0.2, 2.6), (-1.9, 0.6, 3.9), seg=6)              # a pickaxe someone left in it
        m.box('body', 'dark', (1.2, 0.1, 0.14), (-1.9, 0.6, 3.9), rot=(0.4, 0.5, 1.2))
        m.box('body', 'hazard', (0.12, 1.9, 0.5), (0.95, 0, 1.6), rot=(0, 0.2, 0))                # what is left of a hi-vis vest
        for k in range(6):                                                                         # a beard of roots
            m.cyl('head', 'pale', 0.05, 0.01, (1.45, -0.25 + k * 0.1, 2.05), (1.6, -0.3 + k * 0.12, 1.3 + 0.1 * (k % 2)), seg=4)
    m.attach_pt('mouth', 'head', (1.5, 0, 2.1))
    out(m, bevel=0.0)

    def run(t):
        s, c = sin01(t), cos01(t)
        return {'body': R(x=0.06 * s, y=0.08, d=(0, 0, 0.08 * abs(c))), 'head': R(y=-0.05 * s),
                'arm_l': R(y=-0.3 * s), 'arm_r': R(y=0.3 * s), 'leg_l': R(y=0.45 * s), 'leg_r': R(y=-0.45 * s)}

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.04 * s)), 'head': R(z=0.15 * sin01(t + 0.2)), 'arm_l': R(x=0.05 * s), 'arm_r': R(x=-0.05 * s)}

    def windup(t):
        k = math.sin(pi * 0.5 * t)
        return {'body': R(y=-0.25 * k, d=(-0.2 * k, 0, 0.1 * k)), 'arm_l': R(y=-1.5 * k), 'arm_r': R(y=-1.5 * k), 'fore_l': R(y=-0.5 * k), 'fore_r': R(y=-0.5 * k)}

    def attack(t):
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * min(1.0, t * 1.5))
        return {'body': R(y=-0.25 * k + 0.3 * j, d=(-0.2 * k + 0.3 * j, 0, 0.1 * k)), 'arm_l': R(y=-1.5 * k + 0.3 * j), 'arm_r': R(y=-1.5 * k + 0.3 * j),
                'fore_l': R(y=-0.5 * k), 'fore_r': R(y=-0.5 * k)}

    def special(t):                                   # raising the dead: arms wide and up, the buds on its back lifting
        s = sin01(t)
        return {'body': R(y=-0.12, d=(0, 0, 0.1 + 0.05 * s)), 'arm_l': R(x=-0.7, y=-0.9 + 0.1 * s), 'arm_r': R(x=0.7, y=-0.9 - 0.1 * s), 'head': R(y=-0.3)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.1 * k, d=(-0.12 * k, 0, 0)), 'head': R(y=0.2 * k)}

    clips(m, [('idle', 40, 30, True, idle), ('run', 24, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 14, 30, False, attack),
              ('special', 30, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ Glowmoth: six of them, at whoever fired last
def glowmoth():
    m = Model('glowmoth')
    m.bone('body', None, (0, 0, 1.3))
    m.bone('wing_l', 'body', (0, 0.08, 1.32))
    m.bone('wing_r', 'body', (0, -0.08, 1.32))
    mats4(m)
    m.cyl('body', 'pale', 0.07, 0.05, (0.18, 0, 1.3), (-0.05, 0, 1.3), seg=6)
    m.sph('body', 'sac', 0.11, (-0.14, 0, 1.28), scale=(1.5, 1, 1), seg=8)
    m.sph('body', 'shell', 0.07, (0.2, 0, 1.31), seg=6)
    for sy, wn in ((1, 'wing_l'), (-1, 'wing_r')):
        m.sph(wn, 'shell2', 1.0, (0.06, sy * 0.3, 1.33), scale=(0.2, 0.27, 0.02), seg=8)
        m.sph(wn, 'pale', 1.0, (-0.12, sy * 0.2, 1.32), scale=(0.13, 0.18, 0.018), seg=6)
        m.sph('body', 'eye', 0.02, (0.25, sy * 0.04, 1.33), seg=5)
    m.attach_pt('mouth', 'body', (0.26, 0, 1.3))
    out(m, bevel=0.0, ground=False)

    def flap(t, amp=0.9):
        s = sin01(t)
        return {'wing_l': R(x=amp * s), 'wing_r': R(x=-amp * s), 'body': R(d=(0, 0, 0.04 * cos01(t)))}

    def attack(t):
        p = flap(t * 2, 0.5)
        p['body'] = R(y=0.7 * math.sin(pi * t), d=(0.2 * math.sin(pi * t), 0, -0.5 * math.sin(pi * t)))
        return p

    def hit(t):
        return {'body': R(x=0.8 * (1 - t), d=(-0.1 * (1 - t), 0, 0))}

    clips(m, [('idle', 6, 30, True, flap), ('run', 6, 30, True, flap), ('attack', 10, 30, False, attack), ('hit', 4, 30, False, hit)])


# ------------------------------------------------------------------ The Mother Cap and her root nodes
def cap_node():
    m = Model('cap_node')
    m.bone('root')
    m.bone('bulb', 'root', (0, 0, 0.6))
    mats4(m)
    for k in range(6):
        a = k * 1.047
        m.cyl('root', 'shell2', 0.2, 0.04, (0.2 * math.cos(a), 0.2 * math.sin(a), 0.45), (1.4 * math.cos(a), 1.4 * math.sin(a), 0.0), seg=6)
    m.sph('bulb', 'sac', 0.6, (0, 0, 0.85), seg=12)
    m.sph('bulb', 'shell', 0.66, (0, 0, 0.95), scale=(1, 1, 0.55), seg=12)
    for k in range(4):
        a = k * 1.57 + 0.4
        m.cyl('bulb', 'pale', 0.07, 0.01, (0.5 * math.cos(a), 0.5 * math.sin(a), 1.0), (0.75 * math.cos(a), 0.75 * math.sin(a), 1.7), seg=5)
    m.attach_pt('mouth', 'bulb', (0, 0, 1.3), (0, 0, 1))
    out(m, bevel=0.0)
    clips(m, [('idle', 30, 30, True, lambda t: {'bulb': R(d=(0, 0, 0.08 * sin01(t)))}), ('hit', 5, 30, False, lambda t: {'bulb': R(x=0.3 * (1 - t))})])


def mother_cap():
    m = Model('mother_cap')
    m.bone('root')
    m.bone('stalk', 'root', (0, 0, 0))
    m.bone('cap', 'stalk', (0, 0, 5.0))
    frills = {'frill_f': 0.0, 'frill_l': pi / 2, 'frill_b': pi, 'frill_r': -pi / 2}
    for fn, a in frills.items():
        m.bone(fn, 'cap', (3.3 * math.cos(a), 3.3 * math.sin(a), 5.2))
    mats4(m)
    rr = random.Random(17)
    for k in range(8):
        a = k * 0.785 + 0.2
        m.cyl('root', 'shell2', 0.6, 0.1, (1.0 * math.cos(a), 1.0 * math.sin(a), 0.9), (4.2 * math.cos(a), 4.2 * math.sin(a), -0.1), seg=8)
    m.cyl('stalk', 'pale', 1.7, 1.15, (0, 0, -0.2), (0, 0, 5.0), seg=18)
    m.cyl('stalk', 'shell2', 2.3, 1.3, (0, 0, 3.1), (0, 0, 3.7), seg=18)                           # the ring on her stalk
    for k in range(5):
        a = k * 1.3
        m.sph('stalk', 'eye', 0.14, (1.45 * math.cos(a), 1.45 * math.sin(a), 1.6 + 0.5 * k), seg=6)
    m.sph('cap', 'shell', 4.2, (0, 0, 5.6), scale=(1, 1, 0.42), seg=24)
    m.cyl('cap', 'sac', 3.9, 1.2, (0, 0, 5.2), (0, 0, 4.8), seg=24)                                # the gills: the weak place, seen when she is stunned
    m.cyl('cap', 'sac', 4.32, 4.32, (0, 0, 5.52), (0, 0, 5.68), seg=24)                            # and their glow past the cap's lip
    for k in range(14):
        a, d = rr.uniform(0, 6.28), rr.uniform(0.4, 3.3)
        m.sph('cap', 'sac' if k % 2 else 'pale', rr.uniform(0.18, 0.4), (d * math.cos(a), d * math.sin(a), 5.6 + 1.7 * math.sqrt(max(0.0, 1 - (d / 4.2) ** 2))), scale=(1, 1, 0.5), seg=6)
    for fn, a in frills.items():                                                                   # four curtains under the rim, one a quadrant
        c, s_ = math.cos(a), math.sin(a)
        for j in (-1, 0, 1):
            b = a + j * 0.42
            m.box(fn, 'shell2', (0.3, 1.5, 1.6), (3.5 * math.cos(b), 3.5 * math.sin(b), 4.5), rot=(0, 0, b), taper=(0.8, 0.7))
        m.box(fn, 'pale', (0.34, 3.6, 0.2), (3.5 * c, 3.5 * s_, 5.2), rot=(0, 0, a))
    m.attach_pt('mouth', 'cap', (0, 0, 7.2), (0, 0, 1))
    out(m, bevel=0.0)

    def fr(k):                                        # the curtains lift: +1 fully up
        return {'frill_f': R(y=-1.2 * k), 'frill_b': R(y=1.2 * k), 'frill_l': R(x=1.2 * k), 'frill_r': R(x=-1.2 * k)}

    def idle(t):
        s = sin01(t)
        p = {'stalk': R(y=0.02 * s, x=0.02 * cos01(t)), 'cap': R(y=0.04 * sin01(t + 0.2), d=(0, 0, 0.1 * s))}
        p.update(fr(0.06 + 0.04 * s))
        return p

    def windup(t):                                    # the cap rears back
        k = math.sin(pi * 0.5 * t)
        p = {'stalk': R(y=-0.08 * k), 'cap': R(y=-0.3 * k, d=(0, 0, 0.3 * k))}
        p.update(fr(0.3 * k))
        return p

    def attack(t):                                    # and snaps down: the spores go
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * min(1.0, t * 1.5))
        p = {'stalk': R(y=-0.08 * k + 0.05 * j), 'cap': R(y=-0.3 * k + 0.2 * j, d=(0, 0, 0.3 * k - 0.3 * j))}
        p.update(fr(0.3 * k))
        return p

    def special(t):                                   # stunned: the cap thrown back, the curtains up, the gills open
        s = sin01(t)
        p = {'stalk': R(y=-0.12), 'cap': R(y=-0.95 + 0.03 * s, d=(-1.0, 0, -0.2))}
        p.update(fr(1.0))
        return p

    def hit(t):
        k = 1 - t
        return {'cap': R(x=0.06 * k, y=0.05 * k)}

    clips(m, [('idle', 60, 30, True, idle), ('run', 60, 30, True, idle), ('windup', 36, 30, False, windup), ('attack', 16, 30, False, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    rr = random.Random(88)

    def P(name):
        m = Model(name)
        m.bone('root')
        return m

    def shroom(m, x, y, h, r, stalk=0.12, glow='glow', lean=0.0):
        m.cyl('root', 'stalk', stalk, stalk * 0.8, (x, y, 0), (x + lean, y, h), seg=7)
        m.sph('root', 'cap', r, (x + lean, y, h), scale=(1, 1, 0.5), seg=10)
        m.cyl('root', glow, r * 0.88, r * 0.5, (x + lean, y, h - 0.02 * r), (x + lean, y, h - 0.1 * r - 0.03), seg=10)
        m.cyl('root', glow, r * 1.05, r * 1.05, (x + lean, y, h - 0.02 * r), (x + lean, y, h + 0.02 * r), seg=10)        # its light past the cap's lip, for a camera that looks down

    def fungus_mats(m):
        m.mat('stalk', lin(PALE), rough=0.6)
        m.mat('cap', lin('#1E4A44'), rough=0.4, coat=0.4)
        m.mat('glow', lin(GREEN), rough=0.3, glow=5.0)
        m.mat('dot', lin('#C8FFD0'), rough=0.3, glow=8.0)

    m = P('w04_shroom_big')                          # 2.8 m: the heart of a fungus island (blocker r 0.8)
    fungus_mats(m)
    shroom(m, 0, 0, 2.5, 1.35, stalk=0.3, lean=0.15)
    for k in range(7):
        a, d = k * 0.9, 0.3 + 0.12 * k
        m.sph('root', 'dot', 0.07, (0.15 + d * math.cos(a), d * math.sin(a), 2.5 + 0.62 * math.sqrt(max(0.0, 1 - (d / 1.35) ** 2))), seg=5)
    m.cyl('root', 'stalk', 0.42, 0.3, (0, 0, 0), (0.02, 0, 0.4), seg=8)
    out(m, bevel=0.0)

    for v in range(2):
        m = P('w04_shroom_%s' % 'ab'[v])             # a cluster of small lit caps
        fungus_mats(m)
        for k in range(4 + v):
            a = k * 1.4 + v
            d = 0.12 + 0.14 * k
            shroom(m, d * math.cos(a), d * math.sin(a), 0.3 + 0.16 * ((k * 3 + v) % 4), 0.16 + 0.05 * ((k + v) % 3), stalk=0.04, lean=0.03 * (k % 3 - 1))
        out(m, bevel=0.0)

    m = P('w04_shroom_tree')                         # 5.5 m: the far rim only
    fungus_mats(m)
    shroom(m, 0, 0, 5.0, 2.7, stalk=0.5, lean=0.4)
    shroom(m, 1.6, 0.8, 2.8, 1.3, stalk=0.25, lean=0.2)
    for k in range(9):
        a, d = k * 0.8, 0.5 + 0.22 * k
        m.sph('root', 'dot', 0.12, (0.4 + d * math.cos(a), d * math.sin(a), 5.0 + 1.3 * math.sqrt(max(0.0, 1 - (d / 2.7) ** 2))), seg=5)
    out(m, bevel=0.0)

    m = P('w04_puffcap')                             # a puff cap: lit by fire it goes off, and sets off its neighbours (blocker r 0.6)
    m.mat('skin', lin('#C8A078'), rough=0.6)
    m.mat('spot', lin('#E8562A'), rough=0.5)
    m.mat('dark', lin(DARK), rough=0.6)
    m.sph('root', 'skin', 0.62, (0, 0, 0.5), scale=(1, 1, 0.9), seg=12)
    m.sph('root', 'skin', 0.36, (0.55, 0.3, 0.28), seg=8)
    for k in range(7):
        a = k * 0.9
        m.sph('root', 'spot', 0.09, (0.42 * math.cos(a), 0.42 * math.sin(a), 0.92 - 0.03 * k), scale=(1, 1, 0.5), seg=5)
    m.cyl('root', 'dark', 0.1, 0.08, (0, 0, 1.0), (0, 0, 1.1), seg=6)
    out(m, bevel=0.0)

    def rock_mats(m):
        m.mat('rock', lin(ROCK), rough=0.5, coat=0.3)
        m.mat('rock2', lin('#363A44'), rough=0.6)
        m.mat('glow', lin(GREEN), rough=0.3, glow=5.0)
        m.mat('stalk', lin(PALE), rough=0.6)

    for v in range(2):
        m = P('w04_stalag_%s' % 'ab'[v])             # a stalagmite, 2.4 and 2.9 m (blocker r 0.75)
        rock_mats(m)
        h = 2.4 + 0.5 * v
        m.cyl('root', 'rock', 0.8, 0.45, (0, 0, -0.1), (0.05, 0, h * 0.45), seg=10)
        m.cyl('root', 'rock2', 0.45, 0.04, (0.05, 0, h * 0.45), (0.1 - 0.2 * v, 0.05, h), seg=10)
        for k in range(3):
            a = k * 2.1 + v
            m.cyl('root', 'rock2', 0.3, 0.03, (0.55 * math.cos(a), 0.55 * math.sin(a), -0.05), (0.7 * math.cos(a), 0.7 * math.sin(a), 0.7 + 0.3 * k), seg=7)
        out(m, bevel=0.0)

    m = P('w04_pillar')                              # a cathedral pillar, broken off 3.2 m up (blocker r 1.6)
    rock_mats(m)
    m.cyl('root', 'rock', 1.9, 1.35, (0, 0, -0.1), (0, 0, 1.0), seg=14)
    m.cyl('root', 'rock2', 1.35, 1.2, (0, 0, 1.0), (0, 0, 2.8), seg=14)
    for k in range(9):
        a = k * 0.7
        m.cyl('root', 'rock', 0.4, 0.03, (0.8 * math.cos(a), 0.8 * math.sin(a), 2.7), (0.9 * math.cos(a), 0.9 * math.sin(a), 3.0 + rr.uniform(0, 0.5)), seg=6)
    for k in range(8):
        a = k * 0.785
        m.cyl('root', 'rock', 0.22, 0.16, (1.36 * math.cos(a), 1.36 * math.sin(a), 0.8), (1.22 * math.cos(a), 1.22 * math.sin(a), 2.8), seg=5)
    out(m, bevel=0.0)

    m = P('w04_column')                              # floor to roof, 9 m: the far rim only
    rock_mats(m)
    m.cyl('root', 'rock', 2.3, 1.3, (0, 0, -0.1), (0, 0, 3.5), seg=14)
    m.cyl('root', 'rock2', 1.3, 1.1, (0, 0, 3.5), (0.2, 0, 6.0), seg=14)
    m.cyl('root', 'rock', 1.1, 2.4, (0.2, 0, 6.0), (0.3, 0, 9.0), seg=14)
    out(m, bevel=0.0)

    m = P('w04_wall')                                # 8 m of cave wall, 3 m high, small caps lit on its face
    rock_mats(m)
    for i, x in enumerate((-2.8, 0.0, 2.8)):
        m.blob('root', 'rock' if i % 2 else 'rock2', 1.0, (x, 0.3, 0.9), scale=(2.0, 1.9, 2.1), rough=0.22, freq=0.9, sub=3, seed=i * 3.1 + 2)
    for k in range(5):
        x = -3.2 + k * 1.6
        m.cyl('root', 'stalk', 0.04, 0.03, (x, -1.75, 0.9 + 0.3 * (k % 2)), (x, -2.0, 1.1 + 0.3 * (k % 2)), seg=5)
        m.sph('root', 'glow', 0.16, (x, -2.0, 1.15 + 0.3 * (k % 2)), scale=(1, 1, 0.5), seg=7)
    out(m, bevel=0.0)

    m = P('w04_rubble')                              # 8 m of fallen rock, 1.2 m high: the tunnel's near side, low enough to see over
    rock_mats(m)
    for i in range(6):
        x = -3.4 + i * 1.36
        m.blob('root', 'rock' if i % 2 else 'rock2', 1.0, (x, 0.2 * math.sin(i * 2.0), 0.2), scale=(1.0, 1.1, 0.75 + 0.2 * (i % 3)), rough=0.3, freq=1.2, sub=2, seed=i * 1.9 + 5)
    out(m, bevel=0.0)

    m = P('w04_rock')
    rock_mats(m)
    m.blob('root', 'rock', 1.0, (0, 0, 0.15), scale=(1.0, 0.85, 0.65), rough=0.33, freq=1.1, sub=3, seed=6.6)
    m.blob('root', 'rock2', 0.6, (0.5, 0.3, 0.1), scale=(1.0, 0.9, 0.6), rough=0.3, freq=1.4, sub=2, seed=2.4)
    out(m, bevel=0.0)

    m = P('w04_root')                                # a tether root, 7 m (blocker 7.0 x 1.3)
    m.mat('root', lin('#6A6470'), rough=0.7)
    m.mat('pale', lin(PALE), rough=0.6)
    m.mat('glow', lin(CYAN), rough=0.3, glow=3.0)
    pts = [(-3.5 + 7.0 * i / 8, 0.25 * math.sin(i * 1.3), 0.05 + 0.65 * math.sin(pi * i / 8) ** 0.8) for i in range(9)]
    for i in range(8):
        ra, rb = 0.26 + 0.3 * math.sin(pi * i / 8) ** 0.6, 0.26 + 0.3 * math.sin(pi * (i + 1) / 8) ** 0.6
        m.cyl('root', 'root', ra, rb, pts[i], pts[i + 1], seg=10)
        m.sph('root', 'root', rb, pts[i + 1], seg=8)
    for i in (2, 4, 6):
        a = V(pts[i])
        m.cyl('root', 'pale', 0.12, 0.03, a, (a.x + 0.3, a.y + (1.2 if i % 4 else -1.2), -0.05), seg=5)
        m.sph('root', 'glow', 0.1, (a.x, a.y, a.z + 0.5), seg=6)
    out(m, bevel=0.0)

    m = P('w04_moss')                                # a pool of glow moss, 2.6 m across at scale 1: it heals what stands in it, and it is not you
    m.mat('moss', lin('#2A8A7A'), rough=0.8)
    m.mat('glow', lin(CYAN), rough=0.4, glow=3.5)
    for k in range(7):
        a = k * 0.9
        d = 0.0 if k == 0 else 1.5
        m.blob('root', 'moss', 1.0, (d * math.cos(a), d * math.sin(a), -0.05), scale=(1.05, 0.95, 0.16), rough=0.25, freq=1.6, sub=2, seed=k * 1.3)
    for k in range(12):
        a, d = k * 1.1, 0.3 + 0.18 * k
        m.sph('root', 'glow', 0.1, (d * math.cos(a), d * math.sin(a), 0.12), scale=(1, 1, 0.5), seg=5)
    out(m, bevel=0.0, ground=False)

    m = P('w04_lamp')                                # a survey lamp on a stake, 2.3 m (blocker r 0.4): the company was here
    m.mat('steel', lin('#8E98A4'), rough=0.45, metal=0.7)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('glow', lin('#FF9A4A'), rough=0.3, glow=10.0)
    m.cyl('root', 'steel', 0.05, 0.05, (0, 0, 0), (0, 0, 2.0), seg=6)
    m.cyl('root', 'steel', 0.2, 0.05, (0, 0, 0), (0, 0, 0.25), seg=6)
    m.box('root', 'hazard', (0.36, 0.36, 0.14), (0, 0, 2.3))
    m.box('root', 'glow', (0.3, 0.3, 0.26), (0, 0, 2.1))
    m.box('root', 'hazard', (0.5, 0.04, 0.3), (0, -0.06, 1.3))
    out(m, bevel=0.0)


if __name__ == '__main__':
    for name, fn in (('sporeling', sporeling), ('lantern', lantern), ('rootling', rootling), ('shambler', shambler), ('old_shambles', lambda: shambler('old_shambles')),
                     ('glowmoth', glowmoth), ('cap_node', cap_node), ('mother_cap', mother_cap), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W04 done')
