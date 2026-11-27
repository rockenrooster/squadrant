"""Pack A1's meshes and clips: the hero, six weapons, four Skitterkind, Verdigris Basin's props, pickups.

    blender -b --factory-startup -t 4 -P tools/art/make_actors.py [-- --only hero,skitter]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Shapes follow docs/concept/look_scene.py (the owner's chosen look).
"""
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sq_art import FACTION_GLOW, SEAT, SEAT_GLOW, TWO_SIDED, Model, V, cos01, lin, sin01  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
MESH = os.path.join(ROOT, 'assets', 'mesh')
ANIM = os.path.join(ROOT, 'assets', 'anim')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ONLY = set(argv[argv.index('--only') + 1].split(',')) if '--only' in argv else None
bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(21)
HERO_SCALE = 1.15
pi = math.pi


def want(name):
    return ONLY is None or name in ONLY


def out(m, bevel=0.018, ground=True):
    m.export(os.path.join(MESH, m.name + '.sqm'), bevel=bevel, ground=ground)


def R(x=0.0, y=0.0, z=0.0, d=(0, 0, 0)):
    return ((x, y, z), d)


# ------------------------------------------------------------------ the hero
def hero():
    m = Model('hero', HERO_SCALE)
    hs = 1.16
    m.bone('root')
    m.bone('pelvis', 'root', (0, 0, 1.06))
    for s, sy in (('l', 1), ('r', -1)):
        m.bone('thigh_' + s, 'pelvis', (0, sy * 0.19, 1.0))
        m.bone('shin_' + s, 'thigh_' + s, (0, sy * 0.21, 0.62))
    m.bone('torso', 'pelvis', (0, 0, 1.18), upper=True)
    m.bone('head', 'torso', (0.03, 0, 1.80), upper=True)
    hands = {'r': V((0.34, -0.30, 1.22)), 'l': V((0.78, -0.10, 1.30))}
    elbows = {}
    for s, sy in (('l', 1), ('r', -1)):
        sh = V((0.0, sy * 0.50, 1.62))
        elbows[s] = (sh + hands[s]) * 0.5 + V((-0.08, sy * 0.20, -0.14))
        m.bone('arm_' + s, 'torso', sh, upper=True)
        m.bone('fore_' + s, 'arm_' + s, elbows[s], upper=True)
    m.mat('dark', lin('#3F434D'), rough=0.42, metal=0.6)
    m.mat('steel', lin('#8B9099'), rough=0.40, metal=0.5)
    m.mat('seat', (0.80, 0.80, 0.80), rough=0.32, coat=0.5, flags=SEAT)
    m.mat('white', lin('#E4E6EA'), rough=0.35, coat=0.4)
    m.mat('glow', (0.9, 0.9, 0.9), rough=0.3, glow=9.0, flags=SEAT_GLOW)
    for s, sy in (('l', 1), ('r', -1)):
        y = sy * 0.21
        m.cyl('thigh_' + s, 'dark', 0.17, 0.155, (0, sy * 0.19, 1.0), (0, y, 0.62))
        m.sph('shin_' + s, 'seat', 0.15, (0.05, y, 0.62))
        m.cyl('shin_' + s, 'steel', 0.135, 0.125, (0, y, 0.62), (0, y, 0.18))
        m.box('shin_' + s, 'dark', (0.40, 0.25, 0.20), (0.06, y, 0.10))
        sh = V((0.0, sy * 0.50, 1.62))
        m.cyl('arm_' + s, 'dark', 0.12, 0.11, sh, elbows[s])
        m.cyl('fore_' + s, 'seat', 0.12, 0.14, elbows[s], hands[s])
        m.sph('fore_' + s, 'steel', 0.13, hands[s])
        tilt = (-sy * 0.38, 0, 0)           # pauldron: two stacked plates tilted out, the top one the seat's, a white stripe
        m.box('torso', 'dark', (0.52, 0.46, 0.16), sh + V((0, sy * 0.10, 0.05)), rot=tilt, taper=(0.82, 0.78))
        m.box('torso', 'seat', (0.46, 0.40, 0.15), sh + V((0, sy * 0.12, 0.17)), rot=tilt, taper=(0.74, 0.72))
        m.box('torso', 'white', (0.10, 0.31, 0.05), sh + V((0.02, sy * 0.13, 0.26)), rot=tilt)
        m.sph('torso', 'glow', 0.06, sh + V((0.2, sy * 0.16, 0.12)), seg=8)
        m.box('torso', 'glow', (0.05, 0.14, 0.14), (-0.585, sy * 0.17, 1.60))
    m.box('pelvis', 'dark', (0.40, 0.58, 0.26), (0, 0, 1.06))
    m.box('torso', 'seat', (0.46, 0.60, 0.56), (0.02, 0, 1.46), taper=(1.15, 1.32))
    m.box('torso', 'steel', (0.16, 0.42, 0.30), (0.27, 0, 1.52), taper=(1.0, 1.2))
    m.box('torso', 'glow', (0.05, 0.16, 0.10), (0.36, 0, 1.56))
    m.cyl('torso', 'dark', 0.10, 0.10, (0.02, 0, 1.72), (0.03, 0, 1.86))
    m.box('torso', 'dark', (0.34, 0.60, 0.56), (-0.40, 0, 1.52))          # the pack
    m.box('torso', 'seat', (0.26, 0.44, 0.05), (-0.40, 0, 1.82))
    hz = 1.86 + 0.2 * hs
    m.sph('head', 'seat', 0.25 * hs, (0.04, 0, hz), scale=(1.14, 1.0, 0.92), seg=14)
    m.box('head', 'glow', (0.14, 0.40 * hs, 0.11 * hs), (0.04 + 0.2 * hs, 0, hz - 0.01))            # visor
    m.box('head', 'white', (0.52 * hs, 0.075, 0.17), (-0.03, 0, hz + 0.2 * hs), taper=(0.7, 1.0))    # crest: shows the facing
    m.box('head', 'dark', (0.18, 0.54 * hs, 0.11), (-0.02, 0, hz - 0.13 * hs))
    m.attach_pt('grip', 'torso', (0.45, -0.24, 1.25), (1, 0, 0))
    m.attach_pt('head', 'head', (0.04, 0, hz + 0.45), (0, 0, 1))
    m.attach_pt('pack', 'torso', (-0.58, 0, 1.52), (-1, 0, 0))
    out(m)

    def run(t):
        s, c = sin01(t), cos01(t)
        return {'pelvis': R(z=0.05 * s, d=(0, 0, 0.03 * cos01(2 * t))),
                'thigh_l': R(y=-0.62 * s), 'shin_l': R(y=0.12 + 0.95 * max(0.0, c)),
                'thigh_r': R(y=0.62 * s), 'shin_r': R(y=0.12 + 0.95 * max(0.0, -c)),
                'torso': R(y=0.13, z=-0.05 * s), 'head': R(y=-0.09),
                'arm_l': R(y=0.03 * sin01(2 * t)), 'arm_r': R(y=0.03 * sin01(2 * t))}

    def idle(t):
        s = sin01(t)
        return {'torso': R(y=0.02 * s, d=(0, 0, 0.008 * s)), 'head': R(y=-0.02 * s, z=0.04 * sin01(t * 0.5 + 0.1)),
                'thigh_l': R(y=-0.05), 'thigh_r': R(y=0.05)}

    def dash(t):
        k = math.sin(pi * t)
        return {'pelvis': R(d=(0, 0, -0.12 * k)), 'torso': R(y=0.55 * k), 'head': R(y=-0.35 * k),
                'thigh_l': R(y=-0.95 * k), 'shin_l': R(y=1.25 * k), 'thigh_r': R(y=0.75 * k), 'shin_r': R(y=0.35 * k)}

    def down(t):
        s = sin01(t)
        return {'root': R(y=1.40, d=(0, 0, 0.06)), 'thigh_l': R(y=0.25 * s), 'thigh_r': R(y=-0.25 * s),
                'shin_l': R(y=0.3 + 0.3 * s), 'shin_r': R(y=0.3 - 0.3 * s), 'head': R(y=-0.55),
                'arm_l': R(y=-0.9 + 0.5 * s), 'arm_r': R(y=-0.9 - 0.5 * s)}

    def hit(t):
        k = 1.0 - t
        return {'torso': R(y=-0.18 * k), 'head': R(y=-0.22 * k), 'pelvis': R(d=(-0.04 * k, 0, 0))}

    m.export_clips(os.path.join(ANIM, 'hero.sqa'), [('idle', 30, 30, True, idle), ('run', 20, 30, True, run),
                                                    ('dash', 8, 30, False, dash), ('down', 24, 30, True, down), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ weapons (origin at the grip, +x down the barrel)
def weapon_mats(m):
    m.mat('gun', lin('#2A2D33'), rough=0.30, metal=1.0)
    m.mat('steel', lin('#8B9099'), rough=0.40, metal=0.5)
    m.mat('brass', lin('#F2C14E'), rough=0.25, metal=1.0)
    m.mat('seat', (0.80, 0.80, 0.80), rough=0.32, coat=0.5, flags=SEAT)


def weapons():
    m = Model('wpn_timecard', HERO_SCALE)
    m.bone('body')
    weapon_mats(m)
    m.box('body', 'gun', (0.52, 0.13, 0.19), (0.20, 0, 0))
    m.box('body', 'steel', (0.34, 0.11, 0.13), (0.60, 0, 0.0))
    m.cyl('body', 'gun', 0.034, 0.034, (0.70, 0, 0.02), (1.12, 0, 0.02), seg=8)
    m.cyl('body', 'steel', 0.05, 0.05, (1.04, 0, 0.02), (1.16, 0, 0.02), seg=8)
    m.box('body', 'gun', (0.11, 0.09, 0.26), (0.26, 0, -0.19), rot=(0, 0.25, 0))
    m.box('body', 'gun', (0.28, 0.11, 0.15), (-0.16, 0, -0.03))
    m.box('body', 'seat', (0.20, 0.135, 0.05), (0.18, 0, 0.11))
    m.box('body', 'steel', (0.06, 0.04, 0.07), (0.40, 0, 0.13))
    m.attach_pt('muzzle', 'body', (1.17, 0, 0.02))
    m.attach_pt('eject', 'body', (0.22, -0.08, 0.06), (0.2, -1, 0.5))
    out(m, ground=False)

    m = Model('wpn_shredder', HERO_SCALE)
    m.bone('body')
    weapon_mats(m)
    m.box('body', 'gun', (0.46, 0.17, 0.20), (0.16, 0, 0))
    for sy in (-0.045, 0.045):
        m.cyl('body', 'steel', 0.05, 0.05, (0.36, sy, 0.03), (1.0, sy, 0.03), seg=10)
    m.box('body', 'seat', (0.26, 0.19, 0.11), (0.62, 0, -0.07))
    m.box('body', 'gun', (0.30, 0.13, 0.16), (-0.18, 0, -0.04))
    for i in range(4):
        m.cyl('body', 'brass', 0.03, 0.03, (0.05 + 0.08 * i, -0.105, 0.0), (0.05 + 0.08 * i, -0.105, 0.11), seg=8)
    m.attach_pt('muzzle', 'body', (1.02, 0, 0.03))
    m.attach_pt('eject', 'body', (0.20, -0.10, 0.08), (0.1, -1, 0.6))
    out(m, ground=False)

    m = Model('wpn_leafblower', HERO_SCALE)
    m.bone('body')
    weapon_mats(m)
    m.mat('tank', lin('#D8342A'), rough=0.3, coat=0.6)
    m.mat('pilot', (1.0, 0.55, 0.15), rough=0.3, glow=10.0)
    m.box('body', 'gun', (0.62, 0.17, 0.22), (0.10, 0, 0))
    m.cyl('body', 'steel', 0.055, 0.055, (0.30, 0, 0.02), (1.24, 0, 0.02), seg=10)
    m.cyl('body', 'gun', 0.10, 0.085, (1.20, 0, 0.02), (1.52, 0, 0.02), seg=12)
    m.cyl('body', 'brass', 0.03, 0.03, (0.5, 0, -0.07), (1.44, 0, -0.07), seg=8)
    m.sph('body', 'pilot', 0.035, (1.50, 0, -0.07), seg=8)
    m.cyl('body', 'tank', 0.11, 0.11, (0.0, 0, -0.26), (0.5, 0, -0.26), seg=12)
    m.sph('body', 'tank', 0.11, (0.5, 0, -0.26))
    m.sph('body', 'tank', 0.11, (0.0, 0, -0.26))
    m.box('body', 'seat', (0.16, 0.18, 0.05), (0.05, 0, 0.13))
    m.attach_pt('muzzle', 'body', (1.54, 0, 0.02))
    m.attach_pt('eject', 'body', (0.1, -0.1, 0.0), (0, -1, 0))
    out(m, ground=False)

    m = Model('wpn_jumper', HERO_SCALE)
    m.bone('body')
    weapon_mats(m)
    m.mat('coil', (0.25, 0.75, 1.0), rough=0.2, glow=12.0)
    m.box('body', 'gun', (0.57, 0.22, 0.26), (0.08, 0, 0))
    m.cyl('body', 'steel', 0.045, 0.045, (0.25, 0, 0), (1.45, 0, 0), seg=10)
    for x in (0.65, 0.94, 1.22):
        m.cyl('body', 'brass', 0.16, 0.16, (x, 0, 0), (x + 0.05, 0, 0), seg=16)
    m.sph('body', 'coil', 0.11, (1.47, 0, 0))
    for sy in (-0.15, 0.15):
        m.box('body', 'coil', (0.22, 0.06, 0.16), (0.06, sy, 0.02))
    m.box('body', 'seat', (0.18, 0.14, 0.05), (-0.05, 0, 0.15))
    m.attach_pt('muzzle', 'body', (1.50, 0, 0))
    m.attach_pt('eject', 'body', (0.1, -0.1, 0.0), (0, -1, 0))
    out(m, ground=False)

    m = Model('wpn_accountant', HERO_SCALE)
    m.bone('body')
    m.bone('barrels', 'body', (0.48, 0, 0))
    weapon_mats(m)
    m.box('body', 'gun', (0.73, 0.26, 0.30), (0.12, 0, 0))
    m.box('body', 'steel', (0.30, 0.10, 0.08), (0.10, 0, 0.19))
    m.cyl('body', 'seat', 0.24, 0.24, (0.08, 0.02, -0.42), (0.08, 0.02, -0.14), seg=16)
    m.cyl('body', 'brass', 0.26, 0.26, (0.08, 0.02, -0.31), (0.08, 0.02, -0.25), seg=16)
    for b in range(6):
        a = b * pi / 3
        off = V((0, 0.08 * math.cos(a), 0.08 * math.sin(a)))
        m.cyl('barrels', 'steel', 0.03, 0.03, V((0.48, 0, 0)) + off, V((1.75, 0, 0)) + off, seg=6)
    for x in (0.72, 1.62):
        m.cyl('barrels', 'gun', 0.125, 0.125, (x, 0, 0), (x + 0.06, 0, 0), seg=14)
    m.attach_pt('muzzle', 'body', (1.78, 0, 0))
    m.attach_pt('eject', 'body', (0.10, -0.14, -0.05), (0.1, -1, 0.3))
    out(m, ground=False)
    m.export_clips(os.path.join(ANIM, 'wpn_accountant.sqa'), [
        ('idle', 1, 30, True, lambda t: {}), ('attack', 12, 30, True, lambda t: {'barrels': R(x=2 * pi * t / 6 * 6 / 6)})])

    m = Model('wpn_finalnotice', HERO_SCALE)
    m.bone('body')
    weapon_mats(m)
    T = V((0, 0, 0.06))
    m.cyl('body', 'gun', 0.20, 0.20, T + V((-0.60, 0, 0)), T + V((1.20, 0, 0)), seg=16)
    m.cyl('body', 'steel', 0.27, 0.20, T + V((-0.84, 0, 0)), T + V((-0.58, 0, 0)), seg=16)
    m.cyl('body', 'steel', 0.20, 0.26, T + V((1.14, 0, 0)), T + V((1.36, 0, 0)), seg=16)
    m.cyl('body', 'seat', 0.215, 0.215, T + V((0.15, 0, 0)), T + V((0.42, 0, 0)), seg=16)
    m.box('body', 'steel', (0.24, 0.07, 0.14), T + V((0.62, 0, 0.26)))
    m.box('body', 'gun', (0.10, 0.08, 0.24), (0.0, 0, -0.20))
    m.attach_pt('muzzle', 'body', (1.40, 0, 0.06))
    m.attach_pt('eject', 'body', (-0.86, 0, 0.06), (-1, 0, 0))
    out(m, ground=False)


# ------------------------------------------------------------------ the Skitterkind (world 1 colours)
def fauna_mats(m):
    m.mat('shell', lin('#3A1E78'), rough=0.22, coat=0.8)
    m.mat('shell2', lin('#7A2A88'), rough=0.30, coat=0.5)
    m.mat('bone', lin('#E8DDC0'), rough=0.40)
    m.mat('sac', lin('#F0408C'), rough=0.20, glow=1.2, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)


def legs(m, hips, parent='body', r=(0.05, 0.04), mats=('shell', 'shell2')):
    """hips: (name, hip, knee, foot). A leg is two bones: <name>a from the hip, <name>b from the knee."""
    for name, hip, knee, foot in hips:
        m.bone(name + 'a', parent, hip)
        m.bone(name + 'b', name + 'a', knee)
        m.cyl(name + 'a', mats[0], r[0], r[1], hip, knee, seg=8)
        m.cyl(name + 'b', mats[1], r[1], r[1] * 0.3, knee, foot, seg=8)


def gait(names_phase, t, swing=0.4, lift=0.28, about='z'):
    """Legs that stick out sideways: swing fore and aft about z, lift about x. names_phase: (name, side, phase)."""
    pose = {}
    for name, side, ph in names_phase:
        s, c = math.sin(2 * pi * t + ph), math.cos(2 * pi * t + ph)
        pose[name + 'a'] = R(x=side * lift * max(0.0, c), z=-side * swing * s)
        pose[name + 'b'] = R(x=-side * 0.25 * max(0.0, c))
    return pose


def skitter():
    m = Model('skitter')
    m.bone('body', None, (0, 0, 0.34))
    m.bone('head', 'body', (0.40, 0, 0.30))
    fauna_mats(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.34), scale=(0.52, 0.36, 0.22))
    m.sph('body', 'shell2', 1.0, (-0.12, 0, 0.42), scale=(0.36, 0.28, 0.17))
    for i, x in enumerate((0.12, -0.10, -0.30)):
        m.cyl('body', 'bone', 0.05, 0.004, (x, 0, 0.50), (x - 0.10, 0, 0.74 - 0.05 * i), seg=6)
    m.sph('body', 'sac', 0.17, (-0.48, 0, 0.36), scale=(1.15, 1, 0.9), seg=10)
    m.sph('head', 'shell2', 0.17, (0.46, 0, 0.30), scale=(1.2, 1.0, 0.8), seg=10)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        m.cyl('head', 'bone', 0.05, 0.005, (0.56, sy * 0.10, 0.27), (0.86, sy * 0.05, 0.20), seg=6)
        m.sph('head', 'eye', 0.035, (0.56, sy * 0.10, 0.37), seg=6)
        m.sph('head', 'eye', 0.025, (0.50, sy * 0.15, 0.40), seg=6)
        for i, lx in enumerate((0.28, 0.0, -0.28)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.26, 0.32)), V((lx + 0.06 * (1 - i), sy * 0.58, 0.56)), V((lx + 0.14 * (1 - i), sy * 0.80, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, (0 if (i + (sy > 0)) % 2 else pi)))
    legs(m, hips)
    m.attach_pt('mouth', 'head', (0.80, 0, 0.24))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t)
        p['body'] = R(x=0.04 * sin01(t), d=(0, 0, 0.02 * sin01(2 * t)))
        p['head'] = R(y=0.08 * sin01(2 * t))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.015 * sin01(t))), 'head': R(z=0.15 * sin01(t), y=0.05 * sin01(2 * t))}

    def attack(t):
        k = math.sin(pi * t)
        p = {'body': R(y=-0.25 * k, d=(0.35 * k, 0, 0.05 * k)), 'head': R(y=-0.5 * k)}
        p['l0a'] = R(x=0.6 * k, z=-0.5 * k)
        p['r0a'] = R(x=-0.6 * k, z=0.5 * k)
        return p

    def hit(t):
        k = 1 - t
        return {'body': R(x=0.3 * k, d=(-0.12 * k, 0, 0.04 * k))}

    m.export_clips(os.path.join(ANIM, 'skitter.sqa'), [('idle', 24, 30, True, idle), ('run', 12, 30, True, run),
                                                       ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


def spitter():
    m = Model('spitter')
    m.bone('body', None, (0, 0, 0.95))
    m.bone('sac', 'body', (-0.45, 0, 1.20))
    pts = [V((0.3, 0, 1.05)), V((0.55, 0, 1.4)), V((0.85, 0, 1.55)), V((1.1, 0, 1.45))]
    m.bone('neck1', 'body', pts[0])
    m.bone('neck2', 'neck1', pts[1])
    m.bone('head', 'neck2', pts[2])
    fauna_mats(m)
    m.mat('flesh', lin('#C8306E'), rough=0.35)
    m.sph('body', 'shell', 1.0, (0, 0, 0.95), scale=(0.45, 0.36, 0.34))
    m.sph('sac', 'sac', 0.48, (-0.55, 0, 1.25), scale=(1.1, 1.0, 1.0))
    m.sph('sac', 'sac', 0.2, (-0.25, 0.25, 1.25), seg=8)
    m.sph('sac', 'sac', 0.2, (-0.25, -0.25, 1.25), seg=8)
    for bn, a, b in (('neck1', pts[0], pts[1]), ('neck2', pts[1], pts[2]), ('head', pts[2], pts[3])):
        m.cyl(bn, 'flesh', 0.14, 0.12, a, b, seg=10)
        m.sph(bn, 'flesh', 0.13, b, seg=8)
    m.sph('head', 'shell2', 0.2, (1.2, 0, 1.42), scale=(1.25, 0.9, 0.8), seg=10)
    m.cyl('head', 'bone', 0.11, 0.14, (1.3, 0, 1.40), (1.5, 0, 1.36), seg=10)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        m.sph('head', 'eye', 0.04, (1.25, sy * 0.15, 1.52), seg=6)
        for i, lx in enumerate((0.25, -0.25)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.28, 0.9)), V((lx * 1.6, sy * 0.75, 1.25)), V((lx * 2.0, sy * 0.95, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.08, 0.06))
    m.attach_pt('mouth', 'head', (1.52, 0, 1.36), (1, 0, 0.3))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.3, lift=0.2)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['neck1'] = R(y=0.06 * sin01(2 * t))
        return p

    def idle(t):
        return {'neck1': R(y=0.05 * sin01(t), z=0.1 * sin01(t)), 'sac': R(d=(0, 0, 0.02 * sin01(t)))}

    def windup(t):
        return {'neck1': R(y=-0.55 * t), 'neck2': R(y=-0.35 * t), 'body': R(y=-0.12 * t), 'sac': R(d=(0, 0, 0.06 * t))}

    def attack(t):
        k = 1 - t
        w = math.sin(pi * min(1.0, t * 2.5))
        return {'neck1': R(y=-0.55 * k + 0.5 * w * k), 'neck2': R(y=-0.35 * k + 0.6 * w * k), 'head': R(y=0.4 * w * k), 'body': R(y=-0.12 * k)}

    m.export_clips(os.path.join(ANIM, 'spitter.sqa'), [('idle', 30, 30, True, idle), ('run', 16, 30, True, run),
                                                       ('windup', 12, 30, False, windup), ('attack', 12, 30, False, attack)])


def burster():
    m = Model('burster')
    m.bone('body', None, (0, 0, 0.55))
    m.bone('head', 'body', (0.36, 0, 0.42))
    fauna_mats(m)
    m.sph('body', 'sac', 0.44, (-0.05, 0, 0.66), scale=(1.05, 1.0, 0.95), seg=14)
    m.sph('body', 'shell', 1.0, (0.02, 0, 0.42), scale=(0.44, 0.34, 0.16))
    for a in range(5):
        an = a * 1.256
        m.cyl('body', 'bone', 0.04, 0.004, (-0.05 + 0.3 * math.cos(an), 0.3 * math.sin(an), 0.95), (-0.05 + 0.42 * math.cos(an), 0.42 * math.sin(an), 1.16), seg=6)
    m.sph('head', 'shell2', 0.15, (0.44, 0, 0.40), scale=(1.2, 1, 0.8), seg=10)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        m.sph('head', 'eye', 0.035, (0.54, sy * 0.09, 0.46), seg=6)
        for i, lx in enumerate((0.22, -0.22)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.24, 0.40)), V((lx * 1.4, sy * 0.52, 0.55)), V((lx * 1.7, sy * 0.66, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips)
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.5, lift=0.3)
        p['body'] = R(y=0.10, d=(0, 0, 0.03 * sin01(2 * t)))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.02 * sin01(t)))}

    def windup(t):
        return {'body': R(x=0.12 * sin01(t * 6) * t, d=(0, 0, -0.10 * t)), 'head': R(y=0.3 * t)}

    m.export_clips(os.path.join(ANIM, 'burster.sqa'), [('idle', 24, 30, True, idle), ('run', 10, 30, True, run), ('windup', 15, 30, False, windup)])


def hopper():
    """A leaper: a small body slung between two huge folded hind legs, like nothing else in the basin from above."""
    m = Model('hopper')
    m.bone('body', None, (0, 0, 0.55))
    m.bone('head', 'body', (0.42, 0, 0.55))
    fauna_mats(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.55), scale=(0.50, 0.26, 0.22), rot=(0, -0.25, 0))
    m.sph('body', 'sac', 0.14, (-0.45, 0, 0.44), seg=8)
    m.sph('head', 'shell2', 0.18, (0.50, 0, 0.62), scale=(1.1, 1.0, 0.9), seg=10)
    m.cyl('head', 'bone', 0.05, 0.005, (0.62, 0, 0.56), (0.92, 0, 0.42), seg=6)
    hips = []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        m.sph('head', 'eye', 0.05, (0.60, sy * 0.12, 0.72), seg=6)
        hip, knee, foot = V((-0.20, sy * 0.24, 0.55)), V((-0.75, sy * 0.52, 1.25)), V((-0.30, sy * 0.60, 0.0))
        m.bone('hind_%sa' % sn, 'body', hip)
        m.bone('hind_%sb' % sn, 'hind_%sa' % sn, knee)
        m.cyl('hind_%sa' % sn, 'shell2', 0.16, 0.10, hip, knee, seg=10)          # the thigh: thick, the kind's signature
        m.sph('hind_%sa' % sn, 'shell', 0.13, knee, seg=8)
        m.cyl('hind_%sb' % sn, 'shell', 0.08, 0.03, knee, foot, seg=8)
        m.cyl('hind_%sb' % sn, 'bone', 0.05, 0.005, foot, foot + V((0.35, 0, 0.0)), seg=6)
        hips.append(('f%s' % sn, V((0.25, sy * 0.20, 0.50)), V((0.40, sy * 0.42, 0.55)), V((0.50, sy * 0.50, 0.0))))
    legs(m, hips, r=(0.045, 0.035))
    m.attach_pt('mouth', 'head', (0.9, 0, 0.45))
    out(m, bevel=0.0)

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.02 * s)), 'head': R(z=0.2 * sin01(t + 0.3))}

    def run(t):                                         # short hops
        k = abs(sin01(t))
        return {'body': R(y=-0.15 * k, d=(0, 0, 0.25 * k)), 'hind_la': R(y=0.7 * k), 'hind_lb': R(y=-1.0 * k), 'hind_ra': R(y=0.7 * k), 'hind_rb': R(y=-1.0 * k),
                'fla': R(x=0.3 * k), 'fra': R(x=-0.3 * k)}

    def windup(t):                                      # crouch before the leap
        return {'body': R(y=0.25 * t, d=(-0.05 * t, 0, -0.22 * t)), 'hind_la': R(y=-0.45 * t), 'hind_lb': R(y=0.55 * t), 'hind_ra': R(y=-0.45 * t), 'hind_rb': R(y=0.55 * t), 'head': R(y=-0.3 * t)}

    def special(t):                                     # in the air: legs trailing, then swung forward to land
        a = 1.0 - 2.0 * t
        return {'body': R(y=-0.5 * a), 'hind_la': R(y=1.1 * max(a, -0.3)), 'hind_lb': R(y=-1.3 * max(a, 0)), 'hind_ra': R(y=1.1 * max(a, -0.3)), 'hind_rb': R(y=-1.3 * max(a, 0)),
                'fla': R(x=0.5), 'fra': R(x=-0.5)}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=-0.2 * k, d=(0.25 * k, 0, 0)), 'head': R(y=-0.5 * k)}

    m.export_clips(os.path.join(ANIM, 'hopper.sqa'), [('idle', 24, 30, True, idle), ('run', 14, 30, True, run), ('windup', 9, 30, False, windup),
                                                      ('special', 21, 30, False, special), ('attack', 8, 30, False, attack)])


def maul():
    m = Model('maul')
    m.bone('body', None, (0, 0, 1.75))
    m.bone('head', 'body', (1.45, 0, 1.45))
    m.bone('tail', 'body', (-1.5, 0, 1.6))
    fauna_mats(m)
    m.mat('hide', lin('#4A1C58'), rough=0.45)
    m.sph('body', 'hide', 1.0, (0, 0, 1.75), scale=(1.55, 1.2, 1.0), seg=16)
    for i, x in enumerate((0.95, 0.25, -0.5, -1.2)):
        sc = 1.0 - 0.14 * i
        m.sph('body', 'shell', 1.0, (x, 0, 2.3 - 0.16 * i), scale=(0.62 * sc, 1.25 * sc, 0.5 * sc), rot=(0, -0.3, 0))
        for sy in (-0.65, 0, 0.65):
            m.cyl('body', 'bone', 0.14 * sc, 0.01, (x, sy * sc, 2.55 - 0.16 * i), (x - 0.25, sy * sc * 1.15, 3.1 - 0.2 * i - abs(sy) * 0.3), seg=6)
    for i, x in enumerate((0.6, -0.15, -0.85)):
        for sy in (-1, 1):
            m.sph('body', 'sac', 0.26, (x, sy * 0.95, 2.05 - 0.1 * i), seg=8)
    m.box('head', 'shell2', (0.9, 0.85, 0.6), (1.75, 0, 1.35), taper=(0.8, 0.7), rot=(0, 0.25, 0))
    m.box('head', 'bone', (0.7, 0.6, 0.2), (1.85, 0, 0.98), taper=(0.9, 0.9), rot=(0, 0.35, 0))
    m.cyl('tail', 'shell2', 0.4, 0.05, (-1.5, 0, 1.6), (-2.5, 0, 1.0), seg=10)
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i in range(3):
            m.sph('head', 'eye', 0.06, (2.08, sy * (0.14 + 0.13 * i), 1.52 + 0.04 * i), seg=6)
        m.cyl('head', 'bone', 0.12, 0.01, (2.05, sy * 0.33, 1.0), (2.5, sy * 0.22, 0.72), seg=6)
        sh, el, hd = V((1.05, sy * 1.15, 1.9)), V((1.7, sy * 1.9, 1.35)), V((2.5, sy * 1.6, 0.42))
        m.bone('arm_' + sn, 'body', sh)
        m.bone('fore_' + sn, 'arm_' + sn, el)
        m.cyl('arm_' + sn, 'hide', 0.38, 0.34, sh, el, seg=12)
        m.sph('fore_' + sn, 'shell', 0.42, el, seg=10)
        m.cyl('fore_' + sn, 'shell2', 0.40, 0.48, el, hd, seg=12)
        m.sph('fore_' + sn, 'shell', 0.5, hd, seg=10)
        for c in (-0.3, 0, 0.3):
            m.cyl('fore_' + sn, 'bone', 0.13, 0.01, hd + V((0.25, c, -0.05)), hd + V((0.95, c * 1.5, -0.35)), seg=6)
        hip, kn, ft = V((-1.0, sy * 0.9, 1.4)), V((-1.3, sy * 1.5, 1.0)), V((-1.0, sy * 1.6, 0.0))
        m.bone('leg_' + sn, 'body', hip)
        m.bone('shin_' + sn, 'leg_' + sn, kn)
        m.cyl('leg_' + sn, 'hide', 0.36, 0.3, hip, kn, seg=10)
        m.cyl('shin_' + sn, 'shell2', 0.3, 0.22, kn, ft, seg=10)
        m.sph('shin_' + sn, 'shell', 0.3, ft + V((0.1, 0, 0.1)), scale=(1.4, 1, 0.6), seg=8)
    m.attach_pt('mouth', 'head', (2.3, 0, 1.1))
    out(m, bevel=0.0)

    def run(t):
        s, c = sin01(t), cos01(t)
        return {'body': R(y=0.10 * s, d=(0, 0, 0.10 * abs(c))), 'head': R(y=-0.10 * s),
                'arm_l': R(y=-0.45 * s), 'fore_l': R(y=0.25 * max(0, c)), 'arm_r': R(y=0.45 * s), 'fore_r': R(y=0.25 * max(0, -c)),
                'leg_l': R(y=0.40 * s), 'shin_l': R(y=0.3 * max(0, -c)), 'leg_r': R(y=-0.40 * s), 'shin_r': R(y=0.3 * max(0, c)),
                'tail': R(z=0.2 * s)}

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.04 * s)), 'head': R(z=0.12 * sin01(t + 0.2)), 'tail': R(z=0.15 * s)}

    def windup(t):
        k = math.sin(pi * 0.5 * t)
        return {'body': R(y=-0.35 * k, d=(-0.3 * k, 0, 0.15 * k)), 'head': R(y=0.3 * k),
                'arm_l': R(y=-1.15 * k), 'arm_r': R(y=-1.15 * k), 'fore_l': R(y=-0.4 * k), 'fore_r': R(y=-0.4 * k)}

    def attack(t):
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * min(1.0, t * 1.5))
        return {'body': R(y=-0.35 * k + 0.30 * j, d=(-0.3 * k + 0.5 * j, 0, 0.15 * k)), 'head': R(y=0.3 * k - 0.2 * j),
                'arm_l': R(y=-1.15 * k + 0.5 * j), 'arm_r': R(y=-1.15 * k + 0.5 * j), 'fore_l': R(y=-0.4 * k), 'fore_r': R(y=-0.4 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.12 * k, d=(-0.15 * k, 0, 0)), 'head': R(y=0.2 * k)}

    m.export_clips(os.path.join(ANIM, 'maul.sqa'), [('idle', 36, 30, True, idle), ('run', 18, 30, True, run), ('windup', 20, 30, False, windup),
                                                    ('attack', 14, 30, False, attack), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props and pickups (one bone, no clips)
def props():
    leaves = [lin('#2E8A3C'), lin('#1F7A66'), lin('#5C9A2A')]
    for v in range(2):
        m = Model('w01_plant_big_%s' % 'ab'[v])
        m.bone('root')
        for i, c in enumerate(leaves):
            m.mat('leaf%d' % i, c, rough=0.42, flags=TWO_SIDED)
        m.mat('stem', lin('#3C5A2E'), rough=0.6)
        n = 7 + v
        for k in range(n):
            a = 2 * pi * k / n + random.uniform(-0.3, 0.3)
            m.blade('root', 'leaf%d' % ((v + k) % 3), (0, 0, 0), a, random.uniform(1.6, 2.7), random.uniform(0.55, 0.95),
                    lift=random.uniform(0.75, 1.1), droop=random.uniform(0.8, 1.15), seg=8, fold=0.3)
        m.cyl('root', 'stem', 0.10, 0.06, (0, 0, 0), (0, 0, 0.35), seg=8)
        out(m, bevel=0.0)
    m = Model('w01_fern')
    m.bone('root')
    m.mat('leaf', leaves[1], rough=0.42, flags=TWO_SIDED)
    for k in range(11):
        m.blade('root', 'leaf', (0, 0, 0), 2 * pi * k / 11 + random.uniform(-0.25, 0.25), random.uniform(0.6, 1.05), random.uniform(0.13, 0.2),
                lift=0.95, droop=0.85, seg=5, fold=0.5)
    out(m, bevel=0.0)
    m = Model('w01_grass')
    m.bone('root')
    m.mat('leaf', leaves[2], rough=0.5, flags=TWO_SIDED)
    for k in range(8):
        m.blade('root', 'leaf', (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), 0), random.uniform(0, 2 * pi),
                random.uniform(0.22, 0.5), 0.05, lift=1.7, droop=0.9, seg=3, fold=0.2)
    out(m, bevel=0.0)
    m = Model('w01_bulb')
    m.bone('root')
    m.mat('stem', lin('#3C5A2E'), rough=0.6)
    m.mat('bulb', lin('#3FE8FF'), rough=0.3, glow=9.0)
    m.mat('leaf', leaves[1], rough=0.42, flags=TWO_SIDED)
    pts = [V((0.10 * math.sin(i * 0.9), 0.06 * i, 1.1 * i / 5)) for i in range(6)]
    for a, b in zip(pts, pts[1:]):
        m.cyl('root', 'stem', 0.04, 0.035, a, b, seg=6)
    m.sph('root', 'bulb', 0.18, pts[-1] + V((0, 0, 0.12)), scale=(1, 1, 1.25), seg=10)
    for k in range(4):
        m.blade('root', 'leaf', pts[-1], k * pi / 2 + 0.4, 0.42, 0.16, lift=0.2, droop=0.9, seg=3)
    out(m, bevel=0.0)
    for v in range(2):
        m = Model('w01_shroom_%s' % 'ab'[v])
        m.bone('root')
        m.mat('stalk', lin('#E0D4B8'), rough=0.6)
        m.mat('cap', lin('#F26A2A'), rough=0.35)
        m.mat('dot', lin('#FFE08A'), rough=0.3, glow=6.0)
        h = 0.5 + 0.2 * v
        m.cyl('root', 'stalk', 0.09, 0.06, (0, 0, 0), (0.04, 0, h), seg=8)
        m.sph('root', 'cap', 0.38 + 0.1 * v, (0.04, 0, h), scale=(1, 1, 0.42), seg=12)
        for k in range(7):
            a, rr = k * 2.4, 0.1 + 0.03 * k
            m.sph('root', 'dot', 0.035, (0.04 + rr * math.cos(a), rr * math.sin(a), h + 0.15 - rr * 0.22), seg=6)
        out(m, bevel=0.0)
    for v in range(3):
        m = Model('w01_rock_%s' % 'abc'[v])
        m.bone('root')
        m.mat('rock', lin('#6A6C70'), rough=0.85)
        m.mat('moss', lin('#3E7A2E'), rough=0.95)
        m.blob('root', 'rock', 1.0, (0, 0, 0.15), scale=(1.0, 0.8, 0.6), rough=0.33, freq=1.1, sub=3, seed=v * 3.3)
        m.blob('root', 'moss', 0.72, (0.1, 0.05, 0.42), scale=(0.95, 0.75, 0.3), rough=0.3, freq=1.6, sub=2, seed=v * 5.1)
        out(m, bevel=0.0)
    m = Model('w01_trunk')
    m.bone('root')
    m.mat('bark', lin('#4A3626'), rough=0.9)
    m.cyl('root', 'bark', 1.6, 1.15, (0, 0, -0.3), (0, 0, 2.2), seg=14)
    m.cyl('root', 'bark', 1.15, 1.0, (0, 0, 2.2), (0.3, 0.2, 9.0), seg=14)
    for k in range(6):
        a = k * 1.05 + random.uniform(-0.2, 0.2)
        m.cyl('root', 'bark', 0.55, 0.08, (math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0), (math.cos(a) * 3.3, math.sin(a) * 3.3, -0.1), seg=8)
    out(m, bevel=0.0)
    m = Model('w01_log')
    m.bone('root')
    m.mat('bark', lin('#4A3626'), rough=0.9)
    m.mat('wood', lin('#B89A6A'), rough=0.7)
    m.mat('moss', lin('#3E7A2E'), rough=0.95)
    m.cyl('root', 'bark', 0.45, 0.40, (-1.6, 0, 0.42), (1.6, 0, 0.38), seg=12)
    m.cyl('root', 'wood', 0.40, 0.40, (1.58, 0, 0.38), (1.63, 0, 0.38), seg=12)
    m.blob('root', 'moss', 0.5, (0.2, 0, 0.72), scale=(1.6, 0.7, 0.3), rough=0.3, freq=1.5, sub=2, seed=4.0)
    m.cyl('root', 'bark', 0.12, 0.05, (-0.4, 0.3, 0.55), (-0.7, 0.9, 0.9), seg=6)
    out(m, bevel=0.0)


def pickups():
    m = Model('crate')
    m.bone('root')
    m.mat('box', lin('#2A2D36'), rough=0.4, metal=0.7)
    m.mat('seam', (0.9, 0.9, 0.9), rough=0.3, glow=10.0, flags=SEAT_GLOW)      # tinted by the rarity colour
    m.box('root', 'box', (1.0, 0.7, 0.55), (0, 0, 0.30))
    m.box('root', 'seam', (1.04, 0.06, 0.06), (0, 0, 0.44))
    m.box('root', 'seam', (0.06, 0.74, 0.06), (0, 0, 0.44))
    m.box('root', 'seam', (0.3, 0.3, 0.05), (0, 0, 0.60))
    out(m, bevel=0.03)
    m = Model('scrap')
    m.bone('root')
    m.mat('gold', lin('#FFC83A'), rough=0.25, metal=1.0, glow=2.5)
    m.cyl('root', 'gold', 0.12, 0.12, (0, 0, 0.10), (0, 0, 0.17), seg=6)
    out(m, bevel=0.0, ground=False)
    m = Model('casing')
    m.bone('root')
    m.mat('brass', lin('#F2C14E'), rough=0.25, metal=1.0)
    m.cyl('root', 'brass', 0.028, 0.028, (-0.055, 0, 0), (0.055, 0, 0), seg=6)
    out(m, bevel=0.0, ground=False)
    m = Model('health_pack')
    m.bone('root')
    m.mat('case', lin('#E4E6EA'), rough=0.35, coat=0.4)
    m.mat('cross', lin('#5AF078'), rough=0.3, glow=8.0)
    m.mat('dark', lin('#2A2D36'), rough=0.5, metal=0.5)
    m.box('root', 'case', (0.62, 0.44, 0.40), (0, 0, 0.24))
    m.box('root', 'dark', (0.30, 0.06, 0.05), (0, 0, 0.47))
    m.box('root', 'cross', (0.30, 0.10, 0.02), (0, -0.225, 0.26), rot=(1.5708, 0, 0))
    m.box('root', 'cross', (0.10, 0.30, 0.02), (0, -0.225, 0.26), rot=(1.5708, 0, 0))
    m.box('root', 'cross', (0.34, 0.11, 0.02), (0, 0, 0.445))
    m.box('root', 'cross', (0.11, 0.34, 0.02), (0, 0, 0.445))
    out(m, bevel=0.03)
    m = Model('heavy_ammo')
    m.bone('root')
    m.mat('box', lin('#3F5A3A'), rough=0.5)
    m.mat('brass', lin('#F2C14E'), rough=0.25, metal=1.0, glow=1.0)
    m.mat('dark', lin('#2A2D36'), rough=0.5, metal=0.5)
    m.box('root', 'box', (0.70, 0.40, 0.34), (0, 0, 0.19))
    m.box('root', 'dark', (0.74, 0.44, 0.05), (0, 0, 0.36))
    for k in range(7):
        m.cyl('root', 'brass', 0.04, 0.04, (-0.27 + k * 0.09, -0.14, 0.40), (-0.27 + k * 0.09, 0.14, 0.40), seg=8)
    out(m, bevel=0.02)
    m = Model('powerup')                     # a token that floats and turns; its glow is tinted by the power-up's pillar colour
    m.bone('root')
    m.bone('spin', 'root', (0, 0, 0.9))
    m.mat('core', (0.9, 0.9, 0.9), rough=0.2, glow=10.0, flags=SEAT_GLOW)
    m.mat('frame', lin('#E4E6EA'), rough=0.3, metal=0.8)
    for a0 in range(4):                      # the quadrant mark, standing up
        ang = a0 * pi / 2 + pi / 4
        for k in range(5):
            t0, t1 = ang - 0.62 + k * 0.248, ang - 0.62 + (k + 1) * 0.248
            m.cyl('spin', 'frame', 0.05, 0.05, (0.42 * math.cos(t0), 0, 0.9 + 0.42 * math.sin(t0)), (0.42 * math.cos(t1), 0, 0.9 + 0.42 * math.sin(t1)), seg=6)
    m.sph('spin', 'core', 0.20, (0, 0, 0.9), seg=10)
    out(m, bevel=0.0, ground=False)
    m.export_clips(os.path.join(ANIM, 'powerup.sqa'), [('idle', 48, 30, True, lambda t: {'spin': R(z=2 * pi * t, d=(0, 0, 0.08 * sin01(t * 2)))})])
    m = Model('pod')
    m.bone('root')
    m.bone('hatch', 'root', (1.2, -0.3, 0.2))
    m.mat('hull', lin('#C4C8CE'), rough=0.35, metal=0.7)
    m.mat('hazard', lin('#FFB01E'), rough=0.4)
    m.mat('light', lin('#8AFFE8'), rough=0.3, glow=10.0)
    m.mat('dark', lin('#2A2D36'), rough=0.5, metal=0.5)
    a0, a1 = V((0.4, -0.3, -0.5)), V((-0.9, 0.7, 3.6))
    ax = (a1 - a0).normalized()
    m.cyl('root', 'hull', 1.25, 1.25, a0, a1, seg=20)
    m.cyl('root', 'hazard', 1.25, 0.5, a1, a1 + ax * 1.0, seg=20)
    m.cyl('root', 'hazard', 1.32, 1.32, a0.lerp(a1, 0.3), a0.lerp(a1, 0.36), seg=20)
    m.cyl('root', 'light', 1.30, 1.30, a0.lerp(a1, 0.62), a0.lerp(a1, 0.65), seg=20)
    for k in range(3):
        a = k * 2.09 + 0.5
        m.box('root', 'hull', (0.12, 1.5, 1.3), a0.lerp(a1, 0.75) + V((math.cos(a) * 1.3, math.sin(a) * 1.3, 0)), rot=(0.3, 0, a + 1.57))
    m.box('hatch', 'dark', (1.7, 1.2, 0.1), (1.9, -0.9, 0.12), rot=(0.0, -0.08, -0.5))
    m.attach_pt('door', 'root', (1.4, -0.7, 0.4), (0.8, -0.6, 0))
    out(m, bevel=0.03)


for name, fn in (('hero', hero), ('weapons', weapons), ('skitter', skitter), ('spitter', spitter), ('burster', burster),
                 ('hopper', hopper), ('maul', maul), ('props', props), ('pickups', pickups)):
    if want(name):
        fn()
print('ACTORS done')
