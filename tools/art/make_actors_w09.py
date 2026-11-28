"""Pack A12's meshes and clips: world 9, The Brood Deep. The Skitterkind, evolved (Bladeguard, Egg Cluster, Reaver, Carrier,
Royal Guard), the boss the Queen-Regent, and the hive's props. The Nurse is the Carrier's mesh (the Giant affix makes her
larger); the Queen's guards are the Royal Guard's.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w09.py [-- --only bladeguard,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours (look.json's world 9 row): body wine #5A1430, second bone-tan
#C89A6A, glow amber #FFB02E (ART_DIRECTION 2). The hive's own light is pink-red (its sacs) and lime (its acid), never amber.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, TWO_SIDED, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

WINE, BONE, AMBER, ACID, CHIT = '#5A1430', '#C89A6A', '#FFB02E', '#B8FF3A', '#2A1C14'
MEMB, RESIN, SACC, LAMPC = '#7A1A2A', '#A8601E', '#FF4A6A', '#FFF0C8'


def mats9(m, acid=False):
    m.mat('body', lin(WINE), rough=0.3, coat=0.6)
    m.mat('plate', lin(BONE), rough=0.35, coat=0.4)
    m.mat('dark', lin(CHIT), rough=0.3, coat=0.5)
    m.mat('eye', lin(AMBER), rough=0.2, glow=10.0, flags=FACTION_GLOW)
    if acid:
        m.mat('acid', lin(ACID), rough=0.15, glow=2.5)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def eyes(m, bone, x, z, w=0.08, r=0.035, n=2):
    for k in range(n):
        sy = (k - (n - 1) / 2) * 2 * w / max(1, n - 1) if n > 1 else 0
        m.sph(bone, 'eye', r, (x, sy, z), seg=5)


def spine(m, bone, mat, a, b, r):
    m.cyl(bone, mat, r, r * 0.08, a, b, seg=5)


# ------------------------------------------------------------------ Bladeguard: punishes holding the trigger
def bladeguard():
    m = Model('bladeguard')
    m.bone('body', None, (0, 0, 0.7))
    m.bone('thorax', 'body', (0.3, 0, 0.9))
    m.bone('head', 'thorax', (0.62, 0, 1.32))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('arm_' + s, 'thorax', (0.52, sy * 0.2, 1.22))
        m.bone('blade_' + s, 'arm_' + s, (0.86, sy * 0.3, 1.02))
    mats9(m)
    for k in range(4):                                                                             # the abdomen: low, in plates, behind
        m.sph('body', 'body' if k % 2 == 0 else 'plate', 0.34 - 0.05 * k, (-0.12 - 0.3 * k, 0, 0.72 - 0.06 * k), scale=(1.15, 0.9, 0.7), seg=9)
    m.cyl('thorax', 'body', 0.26, 0.18, (0.25, 0, 0.82), (0.58, 0, 1.32), seg=8)                   # upright, a mantis's
    m.sph('thorax', 'plate', 0.21, (0.42, 0, 1.08), scale=(1.0, 1.15, 0.85), seg=8)
    m.sph('head', 'body', 0.16, (0.72, 0, 1.4), scale=(1.45, 1.0, 0.8), seg=8)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.042, (0.86, sy * 0.09, 1.44), seg=5)
        spine(m, 'head', 'plate', (0.62, sy * 0.06, 1.48), (0.42, sy * 0.16, 1.75), 0.035)          # two horns swept back
    for s, sy in (('l', 1), ('r', -1)):
        m.cyl('arm_' + s, 'body', 0.075, 0.06, (0.52, sy * 0.2, 1.22), (0.86, sy * 0.3, 1.02), seg=6)
        m.box('blade_' + s, 'plate', (1.1, 0.07, 0.3), (1.32, sy * 0.3, 1.16), rot=(0, -0.42, 0), taper=(1.0, 0.25))   # the scythe
        m.box('blade_' + s, 'eye', (0.9, 0.05, 0.025), (1.3, sy * 0.3, 1.07), rot=(0, -0.42, 0))                       # its edge catches the light
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.2, -0.45)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.16, 0.72)), V((lx * 1.15 + 0.05, sy * 0.5, 0.85)), V((lx * 1.3 + 0.1, sy * 0.62, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.06, 0.035), mats=('body', 'dark'))
    m.attach_pt('mouth', 'head', (0.92, 0, 1.38))
    out(m, bevel=0.0)

    def guard(k):                                     # blades up and crossed before the face: the parry
        return {'arm_l': R(x=-0.25 * k, y=-0.9 * k, z=-0.55 * k), 'blade_l': R(y=-0.5 * k, z=-0.35 * k),
                'arm_r': R(x=0.25 * k, y=-0.9 * k, z=0.55 * k), 'blade_r': R(y=-0.5 * k, z=0.35 * k), 'thorax': R(y=-0.15 * k)}

    def run(t):
        p = gait(gp, t, swing=0.55, lift=0.3)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['thorax'] = R(y=0.08)
        p['blade_l'] = p['blade_r'] = R(y=-0.25)
        return p

    def attack(t):                                    # the lunge's slash: both blades down through what is in front
        k = math.sin(pi * min(1.0, t * 1.3))
        return {'arm_l': R(y=0.7 * k), 'arm_r': R(y=0.7 * k), 'blade_l': R(y=0.6 * k), 'blade_r': R(y=0.6 * k), 'thorax': R(y=0.35 * k), 'body': R(d=(0.3 * k, 0, 0))}

    clips(m, [('idle', 40, 30, True, lambda t: {'thorax': R(y=0.04 * sin01(t)), 'blade_l': R(y=-0.1 + 0.08 * sin01(t)), 'blade_r': R(y=-0.1 + 0.08 * cos01(t))}),
              ('run', 16, 30, True, run), ('windup', 10, 30, False, lambda t: guard(0.4 * t)), ('attack', 12, 30, False, attack),
              ('special', 8, 30, False, lambda t: guard(t)), ('hit', 5, 30, False, lambda t: {'thorax': R(y=-0.3 * (1 - t))})])


# ------------------------------------------------------------------ Egg Cluster: a clock on the wall
def egg_cluster():
    m = Model('egg_cluster')
    m.bone('base', None, (0, 0, 0.0))
    m.bone('eggs', 'base', (0, 0, 0.3))
    mats9(m)
    m.mat('egg', lin(BONE), rough=0.15, coat=0.9, glow=0.5, flags=FACTION_GLOW)                    # shells lit from inside
    m.blob('base', 'body', 0.85, (0, 0, 0.05), scale=(1.0, 1.0, 0.3), rough=0.18, seed=3.0)
    rr = random.Random(91)
    spots = [(0.0, 0.0, 0.62, 0.36)] + [(0.42 * math.cos(a), 0.42 * math.sin(a), 0.38, 0.3) for a in (0.3, 1.5, 2.6, 3.7, 4.8, 5.8)]
    for x, y, z, r in spots:
        m.sph('eggs', 'egg', r, (x, y, z), scale=(0.9, 0.9, 1.25), rot=(rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0), seg=10)
    for k in range(7):                                                                             # veins over the clutch
        a = k * 0.9
        m.cyl('eggs', 'body', 0.025, 0.012, (0.15 * math.cos(a), 0.15 * math.sin(a), 0.95), (0.6 * math.cos(a), 0.6 * math.sin(a), 0.15), seg=4)
    out(m, bevel=0.0)

    def beat(t, k=1.0):
        b = max(0.0, math.sin(2 * pi * t)) ** 3
        return {'eggs': R(d=(0, 0, 0.04 * b * k), x=0.03 * b * k)}

    clips(m, [('idle', 36, 30, True, beat), ('run', 36, 30, True, beat), ('special', 12, 30, True, lambda t: beat(t, 2.0)),
              ('hit', 5, 30, False, lambda t: {'eggs': R(y=-0.15 * (1 - t))})])


# ------------------------------------------------------------------ Reaver: the floor it crosses is lost for a while
def reaver():
    m = Model('reaver')
    m.bone('body', None, (0, 0, 0.55))
    m.bone('head', 'body', (0.55, 0, 0.6))
    m.bone('sac', 'body', (-0.45, 0, 0.7))
    mats9(m, acid=True)
    m.sph('body', 'body', 0.32, (0.15, 0, 0.6), scale=(1.4, 1.0, 0.75), seg=10)
    m.sph('body', 'plate', 0.26, (0.2, 0, 0.75), scale=(1.3, 0.9, 0.4), seg=8)                    # its back plate
    m.sph('sac', 'acid', 0.45, (-0.55, 0, 0.72), scale=(1.15, 1.0, 0.9), seg=12)                  # the acid it carries, glowing through the skin
    for k in range(3):
        m.cyl('sac', 'body', 0.47 - 0.05 * k, 0.47 - 0.05 * k, (-0.3 - 0.25 * k, 0, 0.72), (-0.34 - 0.25 * k, 0, 0.72), seg=12)   # hoops of chitin round it
    m.sph('head', 'body', 0.2, (0.68, 0, 0.6), scale=(1.3, 1.0, 0.8), seg=9)
    eyes(m, 'head', 0.86, 0.68, w=0.08)
    for sy in (-1, 1):                                                                             # mandibles, dripping
        m.cyl('head', 'plate', 0.05, 0.015, (0.8, sy * 0.1, 0.52), (1.1, sy * 0.05, 0.45), seg=5)
        m.sph('head', 'acid', 0.035, (1.1, sy * 0.05, 0.4), seg=5)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.42, 0.12, -0.2)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.18, 0.55)), V((lx * 1.3, sy * 0.55, 0.7)), V((lx * 1.5, sy * 0.72, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.05, 0.03), mats=('body', 'dark'))
    m.attach_pt('mouth', 'head', (1.1, 0, 0.5))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.5, lift=0.28)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['sac'] = R(z=0.08 * sin01(t), d=(0, 0, 0.02 * sin01(2 * t + 0.25)))
        return p

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.2 * k, d=(0.3 * k, 0, 0)), 'head': R(y=0.35 * k), 'sac': R(y=-0.15 * k)}

    clips(m, [('idle', 40, 30, True, lambda t: {'sac': R(d=(0, 0, 0.02 * sin01(t))), 'head': R(z=0.2 * sin01(t * 0.5))}), ('run', 14, 30, True, run),
              ('attack', 10, 30, False, attack), ('hit', 5, 30, False, lambda t: {'body': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Carrier (and The Nurse): it drops the brood behind you
def carrier():
    m = Model('carrier')
    m.bone('body', None, (0, 0, 0.6))
    m.bone('head', 'body', (0.85, 0, 0.6))
    m.bone('belly', 'body', (0, 0, 0.3))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('wf_' + s, 'body', (0.25, sy * 0.45, 0.9))
        m.bone('wb_' + s, 'body', (-0.25, sy * 0.45, 0.9))
        m.bone('case_' + s, 'body', (0.2, sy * 0.4, 0.95))
    mats9(m)
    m.mat('wing', lin('#E8C8A8'), rough=0.2, coat=0.5, flags=TWO_SIDED)
    m.sph('body', 'body', 0.75, (0, 0, 0.6), scale=(1.5, 1.0, 0.55), seg=12)                      # a broad carapace
    m.sph('body', 'plate', 0.6, (-0.1, 0, 0.82), scale=(1.5, 0.95, 0.35), seg=10)
    for k in range(5):
        spine(m, 'body', 'plate', (-0.7 + 0.3 * k, 0, 1.0), (-0.85 + 0.3 * k, 0, 1.35 - 0.04 * k), 0.06)
    m.sph('head', 'body', 0.28, (1.05, 0, 0.6), scale=(1.2, 1.0, 0.8), seg=9)
    eyes(m, 'head', 1.3, 0.68, w=0.12, r=0.05)
    for s, sy in (('l', 1), ('r', -1)):
        m.box('case_' + s, 'dark', (1.3, 0.55, 0.08), (-0.2, sy * 0.62, 1.02), rot=(sy * 0.5, 0.15, sy * 0.25), taper=(0.8, 0.8))   # wing cases, lifted
        m.blade('wf_' + s, 'wing', (0.25, sy * 0.45, 0.95), sy * 1.35, 1.6, 0.55, lift=0.15, droop=0.12, seg=6, fold=0.05)
        m.blade('wb_' + s, 'wing', (-0.25, sy * 0.45, 0.92), sy * 1.85, 1.3, 0.45, lift=0.1, droop=0.12, seg=6, fold=0.05)
    for k in range(4):                                                                             # the brood it carries, slung under it
        x, y = (0.35 if k < 2 else -0.4), (0.32 if k % 2 else -0.32)
        m.sph('belly', 'plate', 0.22, (x, y, 0.08), scale=(1.3, 1.0, 1.0), seg=8)
        m.sph('belly', 'eye', 0.035, (x + 0.27, y, 0.12), seg=4)
        m.cyl('belly', 'body', 0.04, 0.04, (x, y, 0.2), (x * 0.6, y * 0.6, 0.45), seg=4)
    for sy in (-1, 1):                                                                             # legs folded up under it
        for lx in (0.4, 0.0, -0.4):
            m.cyl('body', 'dark', 0.04, 0.02, (lx, sy * 0.35, 0.35), (lx + 0.2, sy * 0.55, 0.05), seg=4)
    m.attach_pt('mouth', 'belly', (0, 0, 0.0))
    out(m, bevel=0.0)

    def hover(t, k=1.0):                              # four wings a blur (a beat every two frames), the body bobbing
        b = math.sin(2 * pi * t * 4)
        return {'wf_l': R(x=0.5 * b), 'wf_r': R(x=-0.5 * b), 'wb_l': R(x=0.45 * -b), 'wb_r': R(x=-0.45 * -b),
                'body': R(y=0.04 * sin01(t), d=(0, 0, 0.06 * sin01(t))), 'belly': R(d=(0, 0, 0.03 * sin01(t + 0.3)))}

    def drop(t):                                      # the belly lets the brood go
        p = hover(t)
        k = math.sin(pi * min(1.0, t * 1.5))
        p['belly'] = R(d=(0, 0, -0.25 * k))
        p['body'] = R(y=-0.15 * k)
        return p

    clips(m, [('idle', 30, 30, True, hover), ('run', 30, 30, True, hover), ('attack', 18, 30, False, drop), ('special', 18, 30, False, drop),
              ('hit', 5, 30, False, lambda t: {'body': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Royal Guard (and the Queen's guards): never leaves what it protects
def royal_guard():
    m = Model('royal_guard')
    m.bone('body', None, (0, 0, 1.0))
    m.bone('front', 'body', (0.6, 0, 1.3))
    m.bone('head', 'front', (0.9, 0, 1.7))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('arm_' + s, 'front', (0.75, sy * 0.6, 1.7))
        m.bone('fist_' + s, 'arm_' + s, (1.2, sy * 0.75, 1.0))
    mats9(m)
    m.sph('body', 'body', 0.85, (-0.3, 0, 1.0), scale=(1.4, 1.0, 0.75), seg=12)                   # a hulking abdomen
    m.sph('body', 'plate', 0.7, (-0.4, 0, 1.35), scale=(1.4, 0.95, 0.45), seg=10)
    for k in range(4):                                                                             # its crest
        spine(m, 'body', 'plate', (-0.9 + 0.35 * k, 0, 1.6), (-1.15 + 0.35 * k, 0, 2.2 - 0.08 * k), 0.09)
    m.sph('front', 'body', 0.6, (0.55, 0, 1.4), scale=(1.0, 1.1, 1.0), seg=10)
    m.box('front', 'plate', (0.35, 1.7, 1.6), (0.95, 0, 1.35), rot=(0, -0.12, 0), taper=(0.6, 0.8))   # the bone shield across its front: what it blocks with
    m.box('front', 'dark', (0.37, 1.2, 0.08), (0.97, 0, 1.0), rot=(0, -0.12, 0))
    m.sph('head', 'body', 0.26, (1.05, 0, 1.95), scale=(1.2, 1.0, 0.8), seg=9)
    eyes(m, 'head', 1.28, 2.0, w=0.12, r=0.045)
    for s, sy in (('l', 1), ('r', -1)):
        m.cyl('arm_' + s, 'body', 0.2, 0.16, (0.75, sy * 0.6, 1.7), (1.2, sy * 0.75, 1.0), seg=8)
        m.sph('fist_' + s, 'plate', 0.3, (1.3, sy * 0.78, 0.82), scale=(1.2, 1.0, 1.0), seg=9)      # club fists for the slam
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.3, -0.3, -0.85)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.45, 0.95)), V((lx * 1.1, sy * 0.95, 0.9)), V((lx * 1.2, sy * 1.1, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.12, 0.08), mats=('body', 'dark'))
    m.attach_pt('mouth', 'head', (1.3, 0, 1.9))
    out(m, bevel=0.0)

    def run(t):                                       # a heavy six-legged plod
        p = gait(gp, t, swing=0.35, lift=0.18)
        p['body'] = R(d=(0, 0, 0.04 * sin01(2 * t)), z=0.04 * sin01(t))
        return p

    def windup(t):                                    # it rears, both fists up
        return {'front': R(y=-0.35 * t), 'arm_l': R(y=-1.1 * t), 'arm_r': R(y=-1.1 * t), 'body': R(d=(0, 0, 0.12 * t))}

    def attack(t):                                    # and brings them down
        k = 1.0 - min(1.0, t * 2.2)
        return {'front': R(y=-0.35 * k + 0.2 * (1 - k)), 'arm_l': R(y=-1.1 * k + 0.5 * (1 - k)), 'arm_r': R(y=-1.1 * k + 0.5 * (1 - k)), 'body': R(d=(0, 0, 0.12 * k))}

    clips(m, [('idle', 48, 30, True, lambda t: {'body': R(d=(0, 0, 0.02 * sin01(t))), 'head': R(z=0.15 * sin01(t * 0.5))}), ('run', 26, 30, True, run),
              ('windup', 27, 30, False, windup), ('attack', 14, 30, False, attack), ('hit', 6, 30, False, lambda t: {'front': R(y=-0.15 * (1 - t))})])


# ------------------------------------------------------------------ the Queen-Regent: the hive's queen
def queen_regent():
    m = Model('queen_regent')
    m.bone('body', None, (0, 0, 1.2))
    m.bone('sac', 'body', (-1.4, 0, 1.3))
    m.bone('thorax', 'body', (0.7, 0, 1.5))
    m.bone('head', 'thorax', (1.3, 0, 3.4))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('claw_' + s, 'thorax', (1.2, sy * 0.8, 2.9))
        m.bone('hand_' + s, 'thorax', (1.25, sy * 0.55, 2.3))
    mats9(m, acid=False)
    m.mat('sacm', lin('#8A2A3A'), rough=0.15, coat=0.8, glow=0.3, flags=FACTION_GLOW)              # the egg sac: lit amber from inside
    m.blob('sac', 'sacm', 1.5, (-2.6, 0, 1.4), scale=(1.6, 1.05, 0.85), rough=0.08, freq=1.1, seed=5.0)
    for k in range(6):                                                                             # hoops of chitin down the sac
        m.cyl('sac', 'dark', 1.25 - 0.12 * k, 1.25 - 0.12 * k, (-1.4 - 0.55 * k, 0, 1.4), (-1.5 - 0.55 * k, 0, 1.4), seg=14)
    m.cyl('sac', 'plate', 0.25, 0.08, (-4.6, 0, 1.2), (-5.3, 0, 0.4), seg=8)                      # the ovipositor
    m.sph('body', 'body', 1.0, (0.0, 0, 1.25), scale=(1.3, 1.0, 0.8), seg=12)
    m.cyl('thorax', 'body', 0.9, 0.62, (0.6, 0, 1.5), (1.2, 0, 3.2), seg=12)                       # she rears up
    m.sph('thorax', 'plate', 0.8, (0.98, 0, 2.4), scale=(1.0, 1.25, 1.1), seg=10)
    m.sph('head', 'body', 0.58, (1.5, 0, 3.55), scale=(1.3, 1.0, 0.9), seg=10)
    eyes(m, 'head', 2.12, 3.62, w=0.22, r=0.085, n=4)
    for k in range(7):                                                                             # the crown: bone spines, lit at their tips
        a = -0.9 + 0.3 * k
        tip = (1.2 + 0.6 * math.cos(a) * 0.4, 0.7 * math.sin(a), 4.6 - 0.25 * abs(k - 3))
        spine(m, 'head', 'plate', (1.25, 0.35 * math.sin(a), 3.85), tip, 0.1)
        m.sph('head', 'eye', 0.07, tip, seg=5)
    for s, sy in (('l', 1), ('r', -1)):
        m.cyl('claw_' + s, 'body', 0.22, 0.16, (1.2, sy * 0.8, 2.9), (1.9, sy * 1.35, 2.2), seg=8)
        m.box('claw_' + s, 'plate', (1.6, 0.12, 0.4), (2.4, sy * 1.45, 1.75), rot=(0, 0.55, sy * 0.2), taper=(1.0, 0.2))   # the great claws
        m.cyl('hand_' + s, 'body', 0.1, 0.07, (1.25, sy * 0.55, 2.3), (1.8, sy * 0.6, 1.7), seg=6)
        m.sph('hand_' + s, 'plate', 0.12, (1.85, sy * 0.6, 1.65), seg=6)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.6, 0.0, -0.7)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.7, 1.1)), V((lx * 1.2, sy * 1.6, 1.3)), V((lx * 1.3, sy * 2.0, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.16, 0.1), mats=('body', 'dark'))
    m.attach_pt('mouth', 'head', (2.0, 0, 3.5))
    out(m, bevel=0.0)

    def idle(t):
        return {'sac': R(d=(0, 0, 0.05 * sin01(t))), 'thorax': R(y=0.03 * sin01(t)), 'head': R(z=0.12 * sin01(t * 0.5)),
                'claw_l': R(z=0.05 * sin01(t)), 'claw_r': R(z=-0.05 * sin01(t))}

    def run(t):
        p = gait(gp, t, swing=0.3, lift=0.15)
        p['sac'] = R(z=0.06 * sin01(t))
        return p

    def windup(t):                                    # the claws drawn back
        return {'claw_l': R(z=0.7 * t, y=-0.5 * t), 'claw_r': R(z=-0.7 * t, y=-0.5 * t), 'thorax': R(y=-0.2 * t)}

    def attack(t):                                    # the sweep
        k = math.sin(pi * min(1.0, t * 1.4))
        return {'claw_l': R(z=-0.8 * k, y=0.4 * k), 'claw_r': R(z=0.8 * k, y=0.4 * k), 'thorax': R(y=0.25 * k)}

    def special(t):                                   # laying: the sac heaves
        b = max(0.0, math.sin(2 * pi * t * 2)) ** 2
        return {'sac': R(y=0.08 * b, d=(-0.1 * b, 0, -0.08 * b)), 'thorax': R(y=-0.1 * b), 'head': R(y=-0.1 * b)}

    clips(m, [('idle', 60, 30, True, idle), ('run', 30, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 15, 30, False, attack),
              ('special', 60, 30, False, special), ('hit', 6, 30, False, lambda t: {'thorax': R(y=-0.1 * (1 - t))})])


# ------------------------------------------------------------------ the hive's props
def props():
    MATS = dict(memb=(lin(MEMB), dict(rough=0.25, coat=0.7)), memb2=(lin('#4A0C18'), dict(rough=0.3, coat=0.6)), resin=(lin(RESIN), dict(rough=0.12, coat=0.9)),
                resin2=(lin('#6A3610'), dict(rough=0.2, coat=0.8)), chit=(lin(CHIT), dict(rough=0.3, coat=0.6)), bone=(lin('#E2D4BC'), dict(rough=0.5)),
                egg=(lin('#D8B890'), dict(rough=0.15, coat=0.9)), silk=(lin('#D6C4A0'), dict(rough=0.7)), meat=(lin('#7A2A2A'), dict(rough=0.35, coat=0.4)),
                sac=(lin(SACC), dict(rough=0.2, glow=4.0)), lamp=(lin(LAMPC), dict(rough=0.2, glow=7.0)), void=(lin('#050203'), dict(rough=1.0)),
                deep=(lin('#FF6A3A'), dict(rough=0.5, glow=1.5)), acid=(lin(ACID), dict(rough=0.15, glow=2.0)))
    USE = {'w09_fold': 'memb memb2', 'w09_spines': 'chit bone', 'w09_eggs': 'memb egg', 'w09_mound': 'memb memb2 egg', 'w09_sac': 'memb sac',
           'w09_lamp': 'resin resin2 lamp', 'w09_pillar': 'resin resin2 memb', 'w09_stump': 'resin resin2 memb', 'w09_cocoon': 'silk memb resin2',
           'w09_carcass': 'meat bone silk', 'w09_strand': 'resin', 'w09_burrow': 'void memb memb2', 'w09_rib': 'chit bone', 'w09_bones': 'bone',
           'w09_bed': 'memb memb2 egg', 'w09_plate': 'chit bone', 'w09_pit': 'void memb2 resin deep', 'w09_door': 'memb memb2 resin2',
           'w09_door_s': 'memb memb2 resin2', 'w09_ring': 'memb memb2', 'w09_wall': 'resin resin2 bone egg', 'w09_wall_s': 'resin resin2 bone'}
    rr = random.Random(909)

    def P(name):
        m = Model(name)
        m.bone('root')
        for k in USE[name].split():
            col, kw = MATS[k]
            m.mat(k, col, **kw)
        return m

    def veins(m, mat, a, b, n=4, r=0.03, spread=0.25):
        for k in range(n):
            o = V((rr.uniform(-spread, spread), rr.uniform(-spread, spread), rr.uniform(-spread, spread)))
            m.cyl('root', mat, r, r * 0.4, V(a) + o * 0.3, V(b) + o, seg=4)

    m = P('w09_fold')                                # a fold of the hive's wall, 3 by 2, 2.4 m: the rim, a blocker of 1.4
    m.blob('root', 'memb', 1.4, (0, 0, 0.9), scale=(1.1, 0.8, 1.0), rough=0.22, seed=1.0)
    m.blob('root', 'memb2', 0.9, (0.6, 0.3, 1.8), scale=(1.0, 0.8, 0.8), rough=0.25, seed=2.0)
    veins(m, 'memb2', (0, 0, 2.2), (0, 0, 0.2), n=5, r=0.05, spread=1.1)
    out(m, bevel=0.0)

    m = P('w09_spines')                              # a stand of chitin spines, 1.6 m, r 0.9
    for k in range(6):
        a = k * 1.05 + rr.uniform(-0.3, 0.3)
        b = (0.15 * math.cos(a), 0.15 * math.sin(a), 0.0)
        t = (0.6 * math.cos(a), 0.6 * math.sin(a), 1.0 + 0.6 * rr.random())
        m.cyl('root', 'chit', 0.22, 0.05, b, t, seg=6)
        m.cyl('root', 'bone', 0.05, 0.005, t, (t[0] * 1.15, t[1] * 1.15, t[2] + 0.3), seg=5)
    m.blob('root', 'chit', 0.5, (0, 0, 0.2), scale=(1.0, 1.0, 0.5), rough=0.2, seed=3.0)
    out(m, bevel=0.0)

    m = P('w09_eggs')                                # eggs laid along the wall, 0.6 m: no blocker
    m.blob('root', 'memb', 0.55, (0, 0, 0.05), scale=(1.0, 1.0, 0.3), rough=0.2, seed=4.0)
    for k in range(5):
        a = k * 1.26
        m.sph('root', 'egg', 0.17, (0.25 * math.cos(a), 0.25 * math.sin(a), 0.22), scale=(0.9, 0.9, 1.25), seg=8)
    m.sph('root', 'egg', 0.2, (0, 0, 0.32), scale=(0.9, 0.9, 1.25), seg=8)
    out(m, bevel=0.0)

    m = P('w09_mound')                               # a great clutch (NEST), r 1.6, 1.6 m
    m.blob('root', 'memb', 1.6, (0, 0, 0.3), scale=(1.0, 1.0, 0.55), rough=0.15, seed=5.0)
    m.blob('root', 'memb2', 1.0, (0, 0, 0.7), scale=(1.0, 1.0, 0.6), rough=0.2, seed=6.0)
    for k in range(12):
        a = k * 0.52 + rr.uniform(-0.1, 0.1)
        rad_ = 0.9 + 0.35 * (k % 2)
        m.sph('root', 'egg', 0.28, (rad_ * math.cos(a), rad_ * math.sin(a), 0.75 + 0.2 * (k % 3)), scale=(0.9, 0.9, 1.3), seg=8)
    m.sph('root', 'egg', 0.38, (0, 0, 1.25), scale=(0.9, 0.9, 1.3), seg=10)
    out(m, bevel=0.0)

    m = P('w09_sac')                                 # a glow sac on a stalk, 1.5 m: the hive's own light
    m.cyl('root', 'memb', 0.12, 0.07, (0, 0, 0), (0.15, 0, 1.0), seg=6)
    m.blob('root', 'memb', 0.22, (0, 0, 0.08), scale=(1.0, 1.0, 0.4), rough=0.2, seed=7.0)
    m.sph('root', 'sac', 0.3, (0.18, 0, 1.25), scale=(0.9, 0.9, 1.15), seg=10)
    veins(m, 'memb', (0.18, 0, 1.55), (0.18, 0, 0.95), n=3, r=0.025, spread=0.3)
    out(m, bevel=0.0)

    m = P('w09_lamp')                                # light worms in a resin cup on a stalk, 1.9 m (BLACKOUT's lamps)
    m.cyl('root', 'resin2', 0.14, 0.09, (0, 0, 0), (0, 0, 1.4), seg=7)
    m.cyl('root', 'resin', 0.2, 0.36, (0, 0, 1.4), (0, 0, 1.85), seg=10)
    m.sph('root', 'lamp', 0.26, (0, 0, 1.85), scale=(1.0, 1.0, 0.5), seg=9)
    out(m, bevel=0.0)

    m = P('w09_pillar')                              # a column of resin to the roof, r 1.1, 7 m: the far side only
    m.cyl('root', 'resin', 1.1, 0.75, (0, 0, 0), (0, 0, 3.5), seg=12)
    m.cyl('root', 'resin', 0.75, 1.2, (0, 0, 3.5), (0, 0, 7.0), seg=12)
    m.blob('root', 'resin2', 1.25, (0, 0, 0.2), scale=(1.0, 1.0, 0.35), rough=0.2, seed=8.0)
    veins(m, 'memb', (0, 0, 6.8), (0, 0, 0.5), n=4, r=0.07, spread=1.0)
    out(m, bevel=0.0)

    m = P('w09_stump')                               # the same, broken off at 1.4 m: the near side
    m.cyl('root', 'resin', 1.1, 0.85, (0, 0, 0), (0, 0, 1.3), seg=12)
    m.blob('root', 'resin2', 0.85, (0, 0, 1.3), scale=(1.0, 1.0, 0.3), rough=0.35, seed=9.0)
    m.blob('root', 'resin2', 1.25, (0, 0, 0.2), scale=(1.0, 1.0, 0.35), rough=0.2, seed=8.5)
    veins(m, 'memb', (0, 0, 1.3), (0, 0, 0.3), n=3, r=0.05, spread=0.9)
    out(m, bevel=0.0)

    m = P('w09_cocoon')                              # a cocoon hung from the roof, r 0.7: its foot 0.3 m off the floor, its strand up out of sight
    m.blob('root', 'silk', 0.7, (0, 0, 1.3), scale=(0.9, 0.9, 1.5), rough=0.12, freq=2.0, seed=10.0)
    m.cyl('root', 'silk', 0.18, 0.05, (0, 0, 2.3), (0.05, 0, 4.5), seg=6)
    for k in range(5):                                                                             # silk bands round it
        z = 0.6 + 0.3 * k
        m.cyl('root', 'resin2', 0.62 - 0.08 * abs(k - 2), 0.62 - 0.08 * abs(k - 2), (0, 0, z), (0, 0, z + 0.06), seg=12)
    veins(m, 'memb', (0, 0, 2.0), (0, 0, 0.5), n=3, r=0.03, spread=0.6)
    out(m, bevel=0.0)

    m = P('w09_carcass')                             # what the brood keeps, hung on the far wall, 2.6 m
    m.blob('root', 'meat', 0.5, (0, 0, 1.4), scale=(0.8, 0.7, 1.6), rough=0.25, seed=11.0)
    m.cyl('root', 'silk', 0.06, 0.04, (0, 0, 2.2), (0, 0, 3.6), seg=5)
    for k in range(4):
        m.cyl('root', 'bone', 0.05, 0.03, (0.1, -0.2 + 0.13 * k, 1.8 - 0.25 * k), (0.4, -0.25 + 0.15 * k, 1.5 - 0.3 * k), seg=4)
    m.cyl('root', 'silk', 0.55, 0.55, (0, 0, 1.0), (0, 0, 1.1), seg=10)
    out(m, bevel=0.0)

    m = P('w09_strand')                              # resin strands from the roof, ending 1.5 m up: the far side only
    for k in range(3):
        x, y = rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6)
        m.cyl('root', 'resin', 0.07, 0.03, (x, y, 6.0), (x * 1.2, y * 1.2, 1.3 + 0.5 * k), seg=5)
        m.sph('root', 'resin', 0.07, (x * 1.2, y * 1.2, 1.3 + 0.5 * k), scale=(1, 1, 1.6), seg=5)
    out(m, bevel=0.0)

    m = P('w09_burrow')                              # a hole in the flesh, flat: where the burrows are
    m.cyl('root', 'void', 0.55, 0.55, (0, 0, 0), (0, 0, 0.02), seg=12)
    for k in range(8):
        a = k * 0.785
        m.blob('root', 'memb' if k % 2 else 'memb2', 0.22, (0.62 * math.cos(a), 0.62 * math.sin(a), 0.04), scale=(1.2, 0.8, 0.45), rough=0.2, sub=1, seed=12.0 + k)
    out(m, bevel=0.0, ground=False)

    m = P('w09_rib')                                 # a rib of the gullet standing at its wall, 3 m
    for k in range(5):
        a = 0.2 + k * 0.28
        m.box('root', 'chit', (0.35, 0.3, 0.75), (0.0, 1.3 * math.cos(a) - 0.6, 1.3 * math.sin(a) + 0.4), rot=(a, 0, 0))
    m.cyl('root', 'bone', 0.06, 0.01, (0, 0.6, 1.9), (0, 1.0, 2.6), seg=5)
    out(m, bevel=0.01)

    m = P('w09_bones')                               # bleached bones: what the acid left, no blocker
    for k in range(5):
        a = rr.uniform(0, 6.28)
        c = V((rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), 0.05))
        d = V((math.cos(a), math.sin(a), 0)) * rr.uniform(0.3, 0.55)
        m.cyl('root', 'bone', 0.04, 0.035, c - d, c + d, seg=5)
        m.sph('root', 'bone', 0.06, c + d, seg=5)
    m.sph('root', 'bone', 0.16, (0.2, 0.1, 0.12), scale=(1.2, 1.0, 0.8), seg=7)
    out(m, bevel=0.0)

    m = P('w09_bed')                                 # the Queen-Regent's laying bed, r 1.8, 0.45 m: no blocker
    m.blob('root', 'memb', 1.9, (0, 0, -0.1), scale=(1.0, 1.0, 0.18), rough=0.12, seed=13.0)
    m.blob('root', 'memb2', 1.2, (0, 0, 0.05), scale=(1.0, 1.0, 0.12), rough=0.15, seed=14.0)
    for k in range(10):
        a = k * 0.628
        m.sph('root', 'egg', 0.16, (1.55 * math.cos(a), 1.55 * math.sin(a), 0.18), scale=(0.9, 0.9, 1.2), seg=7)
    out(m, bevel=0.0)

    m = P('w09_plate')                               # a shed plate of chitin stood on edge, 1.8 by 0.7, 0.9 m: low cover
    m.box('root', 'chit', (1.8, 0.4, 0.9), (0, 0, 0.42), rot=(0.15, 0, 0), taper=(0.8, 0.6))
    m.box('root', 'bone', (1.6, 0.42, 0.08), (0, 0, 0.82), rot=(0.15, 0, 0))
    out(m, bevel=0.02)

    m = P('w09_pit')                                 # a hole into the deep, r 1 (scaled to its pit): flat; the brood's lights far down
    m.cyl('root', 'void', 1.0, 1.0, (0, 0, 0), (0, 0, 0.015), seg=20)
    for k in range(12):                                                                            # its lip: resin poured round the edge
        a = k * 0.5236
        m.blob('root', 'resin' if k % 3 else 'memb2', 0.22, (1.02 * math.cos(a), 1.02 * math.sin(a), 0.03), scale=(1.4, 0.8, 0.35), rough=0.2, sub=1, seed=15.0 + k)
    for k in range(9):
        a, r_ = rr.uniform(0, 6.28), rr.uniform(0.15, 0.75)
        m.sph('root', 'deep', 0.025 + 0.02 * rr.random(), (r_ * math.cos(a), r_ * math.sin(a), 0.02), seg=4)
    out(m, bevel=0.0, ground=False)

    def door(m, w, d, h):
        """A sphincter's flesh, w across the way (x), d along it (y), h tall: muscle folds pressed together."""
        m.blob('root', 'memb', 1.0, (0, 0, h * 0.45), scale=(w * 0.55, d * 0.5, h * 0.5), rough=0.1, freq=2.4, seed=16.0)
        for k in range(int(d / 1.2) + 1):
            y = -d / 2 + 0.6 + 1.2 * k
            if y > d / 2 - 0.3:
                break
            m.cyl('root', 'memb2', w * 0.3, w * 0.3, (-w * 0.52, y, h * 0.5), (w * 0.52, y, h * 0.5), seg=8)
        m.box('root', 'resin2', (w * 1.05, d, 0.12), (0, 0, 0.06))

    m = P('w09_door')                                # The Throat's sphincter, one half: 1.6 across, 11 along (scaled to its length), 2.2 m
    door(m, 1.6, 11.0, 2.2)
    out(m, bevel=0.0)
    m = P('w09_door_s')                              # an antechamber door: 3.5 across its way, 1.0 thick, 2.2 m
    m.blob('root', 'memb', 1.0, (0, 0, 1.0), scale=(1.85, 0.55, 1.15), rough=0.1, freq=2.4, seed=17.0)
    for k in range(5):
        a = -0.9 + 0.45 * k
        m.cyl('root', 'memb2', 0.09, 0.05, (0, 0, 1.05), (1.7 * math.sin(a), 0.0, 1.05 + 1.0 * math.cos(a)), seg=5)
    m.box('root', 'resin2', (3.6, 1.0, 0.12), (0, 0, 0.06))
    out(m, bevel=0.0)

    m = P('w09_ring')                                # where a sphincter meets the wall: its muscle, always there, 2.6 m
    for k in range(6):
        a = k * 0.55
        m.blob('root', 'memb' if k % 2 else 'memb2', 0.6, (0.0, 0.5 * math.cos(a), 0.3 + 2.0 * math.sin(a) * 0.6), scale=(1.4, 1.0, 1.0), rough=0.2, sub=2, seed=18.0 + k)
    out(m, bevel=0.0)

    def wall(m, length):
        """Resin poured into a wall, 2.0 m, along x; eggs and bones caught in it."""
        m.box('root', 'resin', (length, 1.2, 1.7), (0, 0, 0.85), taper=(0.97, 0.75))
        n = max(2, int(length / 1.4))
        for k in range(n):
            x = -length / 2 + (k + 0.5) * length / n
            m.blob('root', 'resin2', 0.55, (x, 0, 1.75), scale=(1.4, 0.9, 0.6), rough=0.3, sub=2, seed=20.0 + k)
            if k % 2:
                m.sph('root', 'bone', 0.09, (x + 0.3, 0.6, 1.0 + 0.3 * (k % 3)), scale=(2.0, 1, 1), seg=5)

    m = P('w09_wall')                                # 8.2 m of resin wall
    wall(m, 8.2)
    for k in range(4):
        m.sph('root', 'egg', 0.15, (-3 + 2 * k, -0.62, 0.6 + 0.35 * (k % 2)), scale=(0.9, 0.9, 1.2), seg=7)
    out(m, bevel=0.0)
    m = P('w09_wall_s')                              # 2.2 m of it, beside a door
    wall(m, 2.2)
    out(m, bevel=0.0)


if __name__ == '__main__':
    for name, fn in (('bladeguard', bladeguard), ('egg_cluster', egg_cluster), ('reaver', reaver), ('carrier', carrier), ('royal_guard', royal_guard),
                     ('queen_regent', queen_regent), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W09 done')
