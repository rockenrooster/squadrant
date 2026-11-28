"""Pack A9's meshes and clips: world 6, Slagworks. The Cinderkin and rogue plant (Cinder, Slagger, Bellows, Fixer,
Ladler), the supervisor the Shift Boss, the boss The Foreman, and the foundry's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w06.py [-- --only cinder,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body soot #2A2420, second iron #6A5A50, glow molten
#FF5A14 (ART_DIRECTION 2). The floor's own light is the same orange on purpose; a Cinderkin is a black shape with
molten seams on lit brick, and the plant (Fixer, Bellows, Ladler, The Foreman) is iron with one molten thing each.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

SOOT, IRON, MOLT, DARK, HAZ, BRICK, STEEL = '#2A2420', '#6A5A50', '#FF5A14', '#120E0C', '#FFB01E', '#5A3A2C', '#5A5856'


def mats6(m):
    m.mat('shell', lin(SOOT), rough=0.55, coat=0.2)
    m.mat('shell2', lin(IRON), rough=0.45, metal=0.6)
    m.mat('sac', lin(MOLT), rough=0.25, glow=2.0, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('dark', lin(DARK), rough=0.7)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


# ------------------------------------------------------------------ Cinder: it draws burning lines across your floor
def cinder():
    m = Model('cinder')
    m.bone('body', None, (0, 0, 0.45))
    m.bone('head', 'body', (0.4, 0, 0.5))
    m.bone('tail', 'body', (-0.4, 0, 0.5))
    mats6(m)
    m.sph('body', 'shell', 0.28, (0, 0, 0.47), scale=(1.7, 0.85, 0.8), seg=10)
    for k in range(4):                                                      # molten seams across its back: what the camera sees
        x = 0.3 - k * 0.2
        m.box('body', 'sac', (0.05, 0.4 - 0.05 * abs(k - 1.5), 0.04), (x, 0, 0.69 - 0.02 * abs(k - 1.5)))
    m.sph('head', 'shell', 0.2, (0.52, 0, 0.55), scale=(1.3, 0.9, 0.8), seg=8)
    m.box('head', 'shell2', (0.3, 0.2, 0.06), (0.68, 0, 0.47))
    m.box('head', 'sac', (0.24, 0.16, 0.03), (0.66, 0, 0.51))
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.04, (0.62, sy * 0.1, 0.62), seg=5)
        m.cyl('head', 'shell', 0.05, 0.01, (0.45, sy * 0.12, 0.66), (0.3, sy * 0.2, 0.86), seg=4)
    m.cyl('tail', 'sac', 0.12, 0.02, (-0.42, 0, 0.5), (-1.0, 0, 0.72), seg=6)                   # the flame it trails
    m.sph('tail', 'sac', 0.14, (-0.5, 0, 0.52), seg=6)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.3, -0.3)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.16, 0.4)), V((lx * 1.2, sy * 0.3, 0.3)), V((lx * 1.4 + 0.05, sy * 0.3, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.06, 0.045), mats=('shell', 'shell2'))
    m.attach_pt('mouth', 'head', (0.8, 0, 0.5))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.6, lift=0.3)
        p['body'] = R(y=0.08 * sin01(2 * t), d=(0, 0, 0.05 * sin01(2 * t)))
        p['tail'] = R(z=0.4 * sin01(t), y=-0.2)
        return p

    def idle(t):
        return {'head': R(z=0.2 * sin01(t)), 'tail': R(z=0.3 * sin01(t * 2), y=-0.1 * sin01(t))}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(d=(0.3 * k, 0, 0.05 * k)), 'head': R(y=-0.4 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.3 * k, d=(-0.1 * k, 0, 0))}

    clips(m, [('idle', 24, 30, True, idle), ('run', 8, 30, True, run), ('attack', 9, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Slagger (and the Shift Boss): one enemy is seven
def slagger(name='slagger', s=1.0):
    boss = name != 'slagger'
    m = Model(name)

    def P(x, y, z):
        return (x * s, y * s, z * s)
    m.bone('body', None, P(0, 0, 0.9))
    for sn, sy in (('l', 1), ('r', -1)):
        m.bone('arm_' + sn, 'body', P(0.2, sy * 0.75, 1.1))
        m.bone('leg_' + sn, 'body', P(0, sy * 0.4, 0.5))
    mats6(m)
    if boss:
        m.mat('hazard', lin(HAZ), rough=0.4)
        m.mat('white', lin('#E8E4D8'), rough=0.5)
    m.blob('body', 'shell', 0.9 * s, P(0, 0, 1.0), scale=(1.0, 1.05, 0.95), rough=0.2, freq=1.3 / s, sub=3, seed=3.0)
    m.cyl('body', 'sac', 0.95 * s, 0.95 * s, P(0, -0.035, 1.0), P(0, 0.035, 1.0), seg=16)       # the seam it splits along: a molten band over its crown, front to back
    m.cyl('body', 'sac', 0.93 * s, 0.93 * s, P(-0.035, 0, 1.05), P(0.035, 0, 1.05), seg=16)    # and the next one, side to side
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.08 * s, P(0.78, sy * 0.25, 1.25), seg=6)
        m.blob('body', 'shell', 0.38 * s, P(-0.2, sy * 0.45, 1.75), scale=(1, 1, 0.7), rough=0.3, sub=2, seed=5.0 + sy)
    m.box('body', 'shell2', (0.2 * s, 0.6 * s, 0.14 * s), P(0.82, 0, 0.85))                      # an iron jaw
    for sn, sy in (('l', 1), ('r', -1)):
        a, b = V(P(0.2, sy * 0.75, 1.1)), V(P(0.75, sy * 1.05, 0.6))
        m.cyl('arm_' + sn, 'shell', 0.24 * s, 0.2 * s, a, b, seg=7)
        m.blob('arm_' + sn, 'shell', 0.36 * s, b, scale=(1.1, 1, 0.9), rough=0.3, sub=2, seed=7.0 + sy)
        m.sph('arm_' + sn, 'sac', 0.14 * s, b + V(P(0.1, 0, 0.26)), seg=6)
        m.cyl('leg_' + sn, 'shell', 0.32 * s, 0.3 * s, P(0, sy * 0.4, 0.55), P(0.02, sy * 0.45, 0.1), seg=8)
        m.sph('leg_' + sn, 'shell2', 0.34 * s, P(0.1, sy * 0.45, 0.1), scale=(1.3, 1, 0.45), seg=8)
    if boss:                                                                # a hard hat, a hi-vis sash, a clipboard, a whistle on a chain
        m.sph('body', 'hazard', 0.52 * s, P(0.05, 0, 1.78), scale=(1, 1, 0.6), seg=10)
        m.box('body', 'hazard', (0.5 * s, 0.9 * s, 0.05 * s), P(0.5, 0, 1.76), rot=(0, 0.2, 0))
        m.box('body', 'hazard', (0.14 * s, 2.0 * s, 0.3 * s), P(0.55, 0, 0.75), rot=(0.5, 0, 0))
        m.box('arm_l', 'white', (0.06 * s, 0.5 * s, 0.65 * s), P(0.95, 1.05, 0.75), rot=(0, 0.3, 0.2))
        m.sph('body', 'shell2', 0.09 * s, P(0.88, 0.2, 0.62), seg=5)
    m.attach_pt('mouth', 'body', P(0.9, 0, 0.9))
    out(m, bevel=0.0)

    def run(t):
        k, c = sin01(t), cos01(t)
        return {'body': R(x=0.08 * k, d=(0, 0, 0.06 * s * abs(c))), 'arm_l': R(y=-0.35 * k), 'arm_r': R(y=0.35 * k), 'leg_l': R(y=0.5 * k), 'leg_r': R(y=-0.5 * k)}

    def idle(t):
        k = sin01(t)
        return {'body': R(d=(0, 0, 0.03 * s * k)), 'arm_l': R(x=0.06 * k), 'arm_r': R(x=-0.06 * k)}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.25 * k, d=(0.3 * s * k, 0, 0)), 'arm_l': R(y=-0.9 * k, z=-0.3 * k), 'arm_r': R(y=-0.9 * k, z=0.3 * k)}

    def special(t):                                   # about to split: it swells and shakes, arms thrown out (0.4 s before it comes apart)
        k = t
        w = 0.05 * math.sin(t * 40)
        return {'body': R(x=w, d=(0, 0, 0.15 * s * k)), 'arm_l': R(x=-0.8 * k), 'arm_r': R(x=0.8 * k), 'leg_l': R(x=-0.2 * k), 'leg_r': R(x=0.2 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.15 * k, d=(-0.1 * s * k, 0, 0))}

    clips(m, [('idle', 36, 30, True, idle), ('run', 20, 30, True, run), ('attack', 12, 30, False, attack), ('special', 12, 30, False, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Bellows: it moves you into the lava
def bellows():
    m = Model('bellows')
    m.bone('body', None, (0, 0, 0.8))
    m.bone('bag', 'body', (-0.1, 0, 1.2))
    m.bone('nozzle', 'body', (0.6, 0, 0.9))
    mats6(m)
    m.mat('hide', lin('#4A3428'), rough=0.8)
    m.cyl('body', 'shell2', 0.5, 0.5, (-0.6, 0, 0.85), (0.5, 0, 0.85), seg=12)
    for x in (-0.55, 0.0, 0.45):
        m.cyl('body', 'dark', 0.54, 0.54, (x - 0.04, 0, 0.85), (x + 0.04, 0, 0.85), seg=12)
    for k in range(4):                                                      # the bag: four folds that rise and fall
        m.cyl('bag', 'hide', 0.48 - 0.03 * k, 0.4 - 0.03 * k, (-0.1, 0, 1.25 + k * 0.17), (-0.1, 0, 1.34 + k * 0.17), seg=10)
        m.cyl('bag', 'dark', 0.36, 0.36, (-0.1, 0, 1.34 + k * 0.17), (-0.1, 0, 1.42 + k * 0.17), seg=8)
    m.cyl('bag', 'shell2', 0.5, 0.5, (-0.1, 0, 1.93), (-0.1, 0, 2.0), seg=10)
    m.sph('bag', 'sac', 0.14, (-0.1, 0, 2.03), seg=6)
    m.cyl('nozzle', 'shell2', 0.3, 0.45, (0.5, 0, 0.9), (1.25, 0, 0.9), seg=10)
    m.cyl('nozzle', 'sac', 0.38, 0.38, (1.2, 0, 0.9), (1.22, 0, 0.9), seg=10)                    # the mouth glows: it has been breathing the furnace
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.06, (0.45, sy * 0.36, 1.15), seg=5)
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.3, -0.4)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.4, 0.7)), V((lx * 1.2, sy * 0.75, 0.6)), V((lx * 1.3, sy * 0.8, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.1, 0.08), mats=('shell2', 'dark'))
    m.attach_pt('mouth', 'nozzle', (1.25, 0, 0.9))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.35, lift=0.2)
        p['bag'] = R(d=(0, 0, -0.12 + 0.1 * sin01(2 * t)))
        return p

    def idle(t):
        return {'bag': R(d=(0, 0, -0.1 + 0.1 * sin01(t))), 'nozzle': R(z=0.15 * sin01(t))}

    def windup(t):                                    # the bag fills
        return {'bag': R(d=(0, 0, 0.3 * t)), 'body': R(y=-0.12 * t), 'nozzle': R(y=-0.1 * t)}

    def attack(t):                                    # and is driven flat: the blast
        k = min(1.0, t * 4.0)
        return {'bag': R(d=(0, 0, 0.3 - 0.75 * k)), 'body': R(y=-0.12 + 0.2 * k, d=(-0.15 * math.sin(pi * t), 0, 0)), 'nozzle': R(y=-0.1 + 0.1 * k)}

    def special(t):                                   # the pull: the bag drawn slowly up from flat
        return {'bag': R(d=(0, 0, -0.45 + 0.75 * t)), 'nozzle': R(y=0.05)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.2 * k, d=(-0.1 * k, 0, 0))}

    clips(m, [('idle', 40, 30, True, idle), ('run', 16, 30, True, run), ('windup', 18, 30, False, windup), ('attack', 9, 30, False, attack),
              ('special', 30, 30, False, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Fixer: it undoes your damage from behind the crowd
def fixer():
    m = Model('fixer')
    m.bone('body', None, (0, 0, 1.8))
    m.bone('rotor', 'body', (0, 0, 2.1))
    m.bone('arm', 'body', (0.2, 0, 1.65))
    mats6(m)
    m.box('body', 'shell2', (0.55, 0.45, 0.35), (0, 0, 1.8))
    m.box('body', 'dark', (0.2, 0.5, 0.2), (-0.3, 0, 1.85))
    m.sph('body', 'eye', 0.09, (0.29, 0, 1.85), seg=6)
    m.cyl('rotor', 'dark', 0.04, 0.04, (0, 0, 1.97), (0, 0, 2.12), seg=5)
    for k in range(3):
        a = k * 2.094
        m.box('rotor', 'shell', (0.62, 0.12, 0.02), (0.31 * math.cos(a), 0.31 * math.sin(a), 2.12), rot=(0, 0, a))
    m.cyl('rotor', 'shell2', 0.66, 0.66, (0, 0, 2.08), (0, 0, 2.1), seg=14)                      # the rotor's guard ring, so it reads as a disc from above
    m.cyl('rotor', 'dark', 0.6, 0.6, (0, 0, 2.085), (0, 0, 2.105), seg=14)
    m.sph('rotor', 'sac', 0.12, (0, 0, 2.16), seg=6)                                             # a lamp on the hub: the first thing to find in a crowd
    m.cyl('arm', 'shell2', 0.05, 0.04, (0.2, 0, 1.65), (0.55, 0, 1.25), seg=5)
    m.cyl('arm', 'dark', 0.06, 0.03, (0.55, 0, 1.25), (0.62, 0, 1.05), seg=5)
    m.sph('arm', 'sac', 0.09, (0.63, 0, 1.0), seg=6)                                             # the welding tip
    for sy in (-1, 1):
        m.cyl('body', 'shell2', 0.03, 0.03, (0, sy * 0.2, 1.65), (-0.05, sy * 0.3, 1.4), seg=4)
        m.sph('body', 'sac', 0.06, (0.1, sy * 0.23, 1.99), seg=5)
    m.attach_pt('mouth', 'arm', (0.63, 0, 1.0), (0, 0, -1))
    out(m, bevel=0.0, ground=False)

    def base(t, tilt=0.0):
        return {'rotor': R(z=2 * pi * t), 'body': R(y=tilt, d=(0, 0, 0.05 * sin01(t)))}

    def attack(t):                                    # the weld: the arm down on its patient, a loop while it heals
        p = base(t, 0.15)
        p['arm'] = R(y=0.5 + 0.08 * math.sin(t * 25))
        return p

    def hit(t):
        p = base(t)
        p['body'] = R(x=0.6 * (1 - t), d=(-0.1 * (1 - t), 0, 0))
        return p

    clips(m, [('idle', 6, 30, True, base), ('run', 6, 30, True, lambda t: base(t, 0.3)), ('attack', 12, 30, True, attack), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ Ladler: it takes the floor away piece by piece
def ladler():
    m = Model('ladler')
    m.bone('body', None, (0, 0, 1.3))
    m.bone('arm', 'body', (0.1, -0.5, 1.9))
    m.bone('pot', 'arm', (1.3, -0.5, 2.1))
    for sn, sy in (('l', 1), ('r', -1)):
        m.bone('leg_' + sn, 'body', (0, sy * 0.4, 0.95))
    mats6(m)
    m.cyl('body', 'shell2', 0.55, 0.65, (0, 0, 0.95), (0, 0, 1.9), seg=10)                       # a boiler of a body
    m.sph('body', 'shell2', 0.55, (0, 0, 1.9), scale=(1, 1, 0.5), seg=10)
    for z in (1.1, 1.5):
        m.cyl('body', 'dark', 0.68 - (z - 1.1) * 0.1, 0.68 - (z - 1.1) * 0.1, (0, 0, z), (0, 0, z + 0.07), seg=10)
    m.box('body', 'sac', (0.05, 0.4, 0.25), (0.6, 0, 1.45))                                      # the firebox door
    m.cyl('body', 'dark', 0.12, 0.1, (-0.3, 0.25, 2.0), (-0.35, 0.3, 2.6), seg=6)
    for sy in (-1, 1):
        m.sph('body', 'eye', 0.06, (0.48, sy * 0.2, 1.85), seg=5)
    m.sph('arm', 'dark', 0.22, (0.1, -0.5, 1.9), seg=7)
    m.cyl('arm', 'shell2', 0.1, 0.08, (0.1, -0.5, 1.9), (1.3, -0.5, 2.1), seg=6)
    m.cyl('pot', 'shell', 0.42, 0.34, (1.3, -0.5, 2.25), (1.3, -0.5, 1.75), seg=10)              # the ladle, brim up to the camera
    m.cyl('pot', 'sac', 0.36, 0.36, (1.3, -0.5, 2.22), (1.3, -0.5, 2.27), seg=10)
    m.box('pot', 'shell', (0.25, 0.12, 0.08), (1.72, -0.5, 2.2))
    for sn, sy in (('l', 1), ('r', -1)):
        m.cyl('leg_' + sn, 'shell2', 0.2, 0.16, (0, sy * 0.4, 0.95), (0.05, sy * 0.45, 0.15), seg=7)
        m.box('leg_' + sn, 'dark', (0.6, 0.36, 0.16), (0.12, sy * 0.45, 0.08))
    m.attach_pt('mouth', 'pot', (1.3, -0.5, 2.3), (0, 0, 1))
    out(m, bevel=0.0)

    def run(t):
        k = sin01(t)
        return {'body': R(x=0.06 * k, d=(0, 0, 0.04 * abs(cos01(t)))), 'leg_l': R(y=0.4 * k), 'leg_r': R(y=-0.4 * k), 'arm': R(z=0.05 * k)}

    def idle(t):
        return {'arm': R(z=0.08 * sin01(t)), 'body': R(d=(0, 0, 0.02 * sin01(t)))}

    def windup(t):                                    # the ladle drawn back and low
        return {'arm': R(z=-1.0 * t, y=0.3 * t), 'body': R(z=-0.3 * t)}

    def attack(t):                                    # and slung
        k = min(1.0, t * 3.0)
        return {'arm': R(z=-1.0 + 1.6 * k, y=0.3 - 0.8 * k), 'body': R(z=-0.3 + 0.5 * k), 'pot': R(y=0.9 * k)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.15 * k, d=(-0.1 * k, 0, 0))}

    clips(m, [('idle', 40, 30, True, idle), ('run', 24, 30, True, run), ('windup', 20, 30, False, windup), ('attack', 12, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ The Foreman: a crane on a rail round the arena
def foreman():
    m = Model('foreman')
    m.bone('root')
    m.bone('turret', 'root', (0, 0, 1.6))
    m.bone('boom', 'turret', (0.8, 0, 3.4))
    m.bone('ladle', 'boom', (6.6, 0, 5.3))
    m.bone('magnet', 'turret', (-0.6, 1.6, 3.0))
    mats6(m)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('steel', lin(STEEL), rough=0.45, metal=0.6)
    m.box('root', 'dark', (4.4, 2.6, 0.9), (0, 0, 0.85))                                          # the carriage: it runs along +x
    for x in (-1.6, 1.6):
        for y in (-1.2, 1.2):
            m.cyl('root', 'steel', 0.45, 0.45, (x, y - 0.12, 0.45), (x, y + 0.12, 0.45), seg=10)
    m.box('root', 'hazard', (4.5, 0.08, 0.35), (0, -1.32, 1.0))
    m.box('root', 'hazard', (4.5, 0.08, 0.35), (0, 1.32, 1.0))
    m.cyl('turret', 'steel', 1.2, 1.2, (0, 0, 1.3), (0, 0, 1.7), seg=14)
    m.box('turret', 'shell2', (2.4, 2.2, 1.9), (-0.2, 0, 2.65))                                   # the cab
    m.box('turret', 'hazard', (2.5, 2.3, 0.2), (-0.2, 0, 3.65))
    m.box('turret', 'sac', (0.06, 1.5, 0.5), (1.02, 0, 3.0))                                      # its window: the furnace is in there
    for sy in (-1, 1):
        m.sph('turret', 'eye', 0.14, (1.05, sy * 0.85, 3.4), seg=6)
        m.cyl('turret', 'dark', 0.14, 0.1, (-0.9, sy * 0.6, 3.7), (-1.0, sy * 0.6, 4.6), seg=6)
    for sy in (-1, 1):                                                                            # the boom: two chords and a lattice, out over the floor
        m.cyl('boom', 'hazard', 0.13, 0.1, (0.8, sy * 0.5, 3.4), (6.8, sy * 0.25, 5.5), seg=5)
        m.cyl('boom', 'hazard', 0.1, 0.08, (0.6, sy * 0.4, 4.3), (6.8, sy * 0.2, 5.9), seg=5)
    for k in range(7):
        x = 1.2 + k * 0.8
        f = (x - 0.8) / 6.0
        m.cyl('boom', 'steel', 0.05, 0.05, (x, -0.5 + 0.25 * f, 3.4 + 2.1 * f), (x + 0.4, 0.5 - 0.25 * f, 3.4 + 2.1 * f + 0.14), seg=4)
        m.cyl('boom', 'steel', 0.05, 0.05, (x, 0.45 - 0.2 * f, 3.4 + 2.1 * f), (x, 0.4 - 0.2 * f, 4.3 + 1.6 * f), seg=4)
    m.cyl('ladle', 'steel', 0.05, 0.05, (6.6, 0, 5.5), (6.6, 0, 4.2), seg=4)                      # the ladle on its bail: what to shoot while it is over you
    m.cyl('ladle', 'steel', 0.07, 0.07, (6.6, -1.25, 3.6), (6.6, 1.25, 3.6), seg=5)
    for sy in (-1, 1):
        m.cyl('ladle', 'steel', 0.05, 0.05, (6.6, sy * 1.25, 3.6), (6.6, 0, 4.2), seg=4)
    m.cyl('ladle', 'shell', 1.15, 0.9, (6.6, 0, 4.0), (6.6, 0, 2.6), seg=14)
    m.cyl('ladle', 'sac', 1.02, 1.02, (6.6, 0, 3.95), (6.6, 0, 4.03), seg=14)
    m.box('ladle', 'shell', (0.5, 0.4, 0.15), (7.7, 0, 3.9))
    m.cyl('magnet', 'steel', 0.08, 0.08, (-0.6, 1.2, 3.0), (-0.6, 3.2, 3.6), seg=5)               # the magnet on its own short jib
    m.cyl('magnet', 'steel', 0.03, 0.03, (-0.6, 3.2, 3.6), (-0.6, 3.2, 2.6), seg=4)
    m.cyl('magnet', 'dark', 0.8, 0.8, (-0.6, 3.2, 2.6), (-0.6, 3.2, 2.3), seg=12)
    m.cyl('magnet', 'sac', 0.6, 0.6, (-0.6, 3.2, 2.3), (-0.6, 3.2, 2.26), seg=12)
    m.attach_pt('mouth', 'ladle', (6.6, 0, 2.6), (0, 0, -1))
    out(m, bevel=0.0)

    def idle(t):
        k = sin01(t)
        return {'turret': R(z=0.08 * k), 'ladle': R(y=0.05 * sin01(t + 0.2)), 'magnet': R(x=0.05 * k)}

    def run(t):                                       # trundling along the rail: the ladle swings behind the motion
        return {'root': R(d=(0, 0, 0.03 * abs(sin01(t * 4)))), 'ladle': R(y=-0.18 + 0.05 * sin01(t)), 'magnet': R(x=0.1 * sin01(t))}

    def windup(t):                                    # the boom dips out over the floor, the ladle starting to tip
        k = math.sin(pi * 0.5 * t)
        return {'boom': R(y=0.22 * k), 'ladle': R(x=0.35 * k)}

    def attack(t):                                    # it pours
        k = min(1.0, t * 2.5)
        return {'boom': R(y=0.22), 'ladle': R(x=0.35 + 1.0 * k)}

    def special(t):                                   # its ladle shot through over its own cab: the boom thrown back, the pot tipped on itself, 4 s of it
        k = sin01(t)
        return {'turret': R(z=0.05 * math.sin(t * 30)), 'boom': R(y=-1.05 + 0.03 * k), 'ladle': R(y=1.05, x=1.2), 'magnet': R(x=0.5 + 0.1 * k)}

    def hit(t):
        k = 1 - t
        return {'turret': R(x=0.04 * k, y=-0.04 * k)}

    clips(m, [('idle', 60, 30, True, idle), ('run', 30, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 20, 30, False, attack),
              ('special', 40, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    rr = random.Random(66)

    def P(name):
        m = Model(name)
        m.bone('root')
        m.mat('steel', lin(STEEL), rough=0.45, metal=0.6)
        m.mat('dark', lin('#161412'), rough=0.6, metal=0.3)
        m.mat('brick', lin(BRICK), rough=0.8)
        m.mat('slag', lin('#5E544C'), rough=0.6)
        m.mat('glow', lin('#FF8A3A'), rough=0.3, glow=5.0)
        return m

    def B(m, mat, size, c, **kw):
        m.box('root', mat, size, c, **kw)

    def C(m, mat, r0, r1, a, b, seg=10):
        m.cyl('root', mat, r0, r1, a, b, seg=seg)

    m = P('w06_mould')                               # an ingot mould, 1.8 m square, 0.7 high, full (blocker 1.8 x 1.8)
    B(m, 'dark', (1.8, 1.8, 0.7), (0, 0, 0.35), taper=(0.9, 0.9))
    for k in range(3):
        B(m, 'glow', (1.3, 0.34, 0.06), (0, -0.48 + k * 0.48, 0.71))
    for sy in (-1, 1):
        B(m, 'steel', (0.3, 0.12, 0.2), (0, sy * 0.95, 0.5))
    out(m, bevel=0.0)

    m = P('w06_ladle')                               # a standing ladle on its trunnions, r 1.5, 2.3 m, full
    C(m, 'dark', 1.35, 1.05, (0, 0, 2.2), (0, 0, 0.6), seg=14)
    C(m, 'glow', 1.2, 1.2, (0, 0, 2.16), (0, 0, 2.22), seg=14)
    C(m, 'steel', 1.4, 1.4, (0, 0, 1.5), (0, 0, 1.7), seg=14)
    for sy in (-1, 1):
        B(m, 'steel', (0.5, 0.25, 1.7), (0, sy * 1.5, 0.85), taper=(0.6, 1.0))
        C(m, 'steel', 0.15, 0.15, (0, sy * 1.3, 1.6), (0, sy * 1.65, 1.6), seg=6)
    B(m, 'dark', (0.5, 0.4, 0.14), (1.4, 0, 2.1))
    out(m, bevel=0.0)

    m = P('w06_ingots')                              # a stack of ingots, 2.6 x 1.7, 1.1 m: the top row still dull red
    m.mat('warm', lin('#6A3020'), rough=0.5, glow=0.25)
    for lay in range(3):
        for k in range(4 - lay):
            B(m, 'warm' if lay == 2 else 'steel', (2.4 - 0.2 * lay, 0.34, 0.3), (0, (k - (3 - lay) / 2) * 0.4, 0.18 + lay * 0.34), taper=(0.96, 0.8))
    B(m, 'dark', (2.6, 1.7, 0.06), (0, 0, 0.03))
    out(m, bevel=0.0)

    m = P('w06_slag_heap')                           # a heap of slag, r 2.6, 2.4 m: it blocks sight and shots
    m.blob('root', 'slag', 2.4, (0, 0, 0.1), scale=(1.05, 1.0, 0.95), rough=0.28, freq=0.7, sub=3, seed=9.1)
    m.blob('root', 'dark', 1.3, (1.5, 0.6, 0.0), scale=(1.0, 1.0, 0.8), rough=0.3, freq=1.0, sub=2, seed=4.2)
    for k in range(5):
        a = k * 1.3
        m.sph('root', 'glow', 0.1, (1.6 * math.cos(a), 1.6 * math.sin(a), 1.75), scale=(1.5, 1, 0.5), seg=5)       # it is still hot inside
    out(m, bevel=0.0)

    m = P('w06_slag_small')                          # a lump of slag, r 1.0, 0.9 m
    m.blob('root', 'slag', 1.0, (0, 0, 0.1), scale=(1.0, 0.9, 0.75), rough=0.33, freq=1.2, sub=3, seed=2.7)
    out(m, bevel=0.0)

    m = P('w06_pillar')                              # a steel column cut off at 3 m (blocker r 0.6): an H section on a base plate
    B(m, 'dark', (1.1, 1.1, 0.12), (0, 0, 0.06))
    B(m, 'steel', (0.12, 0.7, 3.0), (0, 0, 1.5))
    for x in (-0.3, 0.3):
        B(m, 'steel', (0.1, 0.8, 3.0), (x, 0, 1.5), rot=(0, 0, pi / 2))
    B(m, 'brick', (0.9, 0.9, 0.5), (0, 0, 0.3))
    out(m, bevel=0.0)

    m = P('w06_stack')                               # a flame stack, r 0.9, 1.5 m: a ring of burners round a capped pipe (Stack Row's hazard)
    C(m, 'dark', 0.9, 0.7, (0, 0, 0), (0, 0, 0.5), seg=12)
    C(m, 'steel', 0.5, 0.45, (0, 0, 0.5), (0, 0, 1.4), seg=10)
    C(m, 'dark', 0.62, 0.62, (0, 0, 1.4), (0, 0, 1.52), seg=10)
    for k in range(8):
        a = k * 0.785
        m.sph('root', 'glow', 0.1, (0.72 * math.cos(a), 0.72 * math.sin(a), 0.5), seg=5)
    C(m, 'glow', 0.3, 0.3, (0, 0, 1.52), (0, 0, 1.55), seg=8)
    out(m, bevel=0.0)

    m = P('w06_grate')                               # a floor grate over the slag drain, r 1.0, flat: light, and nothing to hide behind
    C(m, 'glow', 0.95, 0.95, (0, 0, 0), (0, 0, 0.03), seg=14)
    for k in range(6):
        B(m, 'dark', (1.9 - abs(k - 2.5) * 0.3, 0.14, 0.05), (0, -0.75 + k * 0.3, 0.05))
    C(m, 'dark', 1.05, 1.05, (0, 0, 0), (0, 0, 0.02), seg=14)
    out(m, bevel=0.0, ground=False)

    m = P('w06_drain')                               # a slag drain's cover, r 0.6, flat: where burrow spawners are
    C(m, 'dark', 0.62, 0.62, (0, 0, 0), (0, 0, 0.05), seg=10)
    C(m, 'steel', 0.5, 0.5, (0, 0, 0.04), (0, 0, 0.07), seg=10)
    B(m, 'glow', (0.6, 0.06, 0.02), (0, 0, 0.08))
    out(m, bevel=0.0, ground=False)

    m = P('w06_cart')                                # a slag cart, 2.4 x 1.4, 1.3 m
    B(m, 'steel', (2.3, 1.3, 0.8), (0, 0, 0.8), taper=(0.8, 0.8))
    m.blob('root', 'slag', 0.9, (0, 0, 1.0), scale=(1.1, 0.65, 0.4), rough=0.3, sub=2, seed=1.3)
    for x in (-0.8, 0.8):
        for y in (-0.7, 0.7):
            C(m, 'dark', 0.3, 0.3, (x, y - 0.06, 0.3), (x, y + 0.06, 0.3), seg=8)
    out(m, bevel=0.0)

    m = P('w06_lamp')                                # a work lamp on a post, 2.9 m (blocker r 0.4): faces along +x
    m.mat('lamp', lin('#FFD9A8'), rough=0.3, glow=10.0)
    C(m, 'steel', 0.07, 0.07, (0, 0, 0), (0, 0, 2.7), seg=6)
    C(m, 'dark', 0.3, 0.1, (0, 0, 0), (0, 0, 0.25), seg=8)
    B(m, 'dark', (0.3, 0.7, 0.4), (0.05, 0, 2.8), rot=(0, 0.5, 0))
    B(m, 'lamp', (0.06, 0.6, 0.3), (0.2, 0, 2.72), rot=(0, 0.5, 0))
    out(m, bevel=0.0)

    m = P('w06_furnace')                             # 8 m of the far wall, 4 m high: a furnace mouth in brick; faces -y
    B(m, 'brick', (8.0, 1.6, 4.0), (0, 0, 2.0))
    for k in range(5):
        B(m, 'dark', (0.2, 1.7, 4.0), (-4 + k * 2.0, 0, 2.0))
    B(m, 'dark', (3.0, 0.3, 2.4), (0, -0.75, 1.2))
    B(m, 'glow', (2.4, 0.1, 1.7), (0, -0.92, 1.0))
    C(m, 'dark', 1.5, 1.5, (0, -0.7, 2.4), (0, -0.95, 2.4), seg=12)
    C(m, 'glow', 1.2, 1.2, (0, -0.9, 2.3), (0, -0.98, 2.3), seg=12)
    B(m, 'steel', (8.0, 0.3, 0.3), (0, -0.85, 3.6))
    out(m, bevel=0.0)

    m = P('w06_chimney')                             # a brick chimney, 13 m: behind the furnaces only
    C(m, 'brick', 1.7, 1.1, (0, 0, 0), (0, 0, 12.5), seg=12)
    C(m, 'dark', 1.25, 1.25, (0, 0, 12.5), (0, 0, 13.0), seg=12)
    for z in (4.0, 8.0):
        C(m, 'steel', 1.55 - z * 0.045, 1.55 - z * 0.045, (0, 0, z), (0, 0, z + 0.2), seg=12)
    m.sph('root', 'glow', 0.7, (0, 0, 13.1), scale=(1, 1, 0.5), seg=8)
    out(m, bevel=0.0, ground=False)

    m = P('w06_gantry')                              # an overhead crane's gantry, 12 m wide, 9 m high: behind the furnaces only
    for x in (-6, 6):
        B(m, 'steel', (0.5, 0.5, 9.0), (x, 0, 4.5))
    B(m, 'steel', (12.6, 0.7, 0.8), (0, 0, 9.0))
    B(m, 'dark', (2.0, 1.2, 1.0), (1.5, 0, 8.2))
    C(m, 'dark', 0.04, 0.04, (1.5, 0, 7.7), (1.5, 0, 5.2), seg=4)
    B(m, 'steel', (0.8, 0.3, 0.3), (1.5, 0, 5.1))
    out(m, bevel=0.0, ground=False)

    m = P('w06_belt')                                # 8 m of conveyor, 5 m wide, flat: it runs toward +x (chevrons); no blocker
    m.mat('rubber', lin('#3E3C3A'), rough=0.7)
    m.mat('mark', lin('#B8B4AC'), rough=0.6)
    B(m, 'rubber', (8.0, 4.6, 0.08), (0, 0, 0.04))
    for y in (-2.4, 2.4):
        B(m, 'steel', (8.0, 0.2, 0.22), (0, y, 0.11))
    for k in range(4):
        x = -3.0 + k * 2.0
        B(m, 'mark', (0.14, 1.8, 0.02), (x - 0.35, 0.62, 0.09), rot=(0, 0, -0.7))
        B(m, 'mark', (0.14, 1.8, 0.02), (x - 0.35, -0.62, 0.09), rot=(0, 0, 0.7))
    out(m, bevel=0.0, ground=False)

    m = P('w06_rail')                                # 4 m of the Foreman's rail, flat: two rails on sleepers (outside the bounds, no blocker)
    for y in (-1.2, 1.2):
        B(m, 'steel', (4.1, 0.14, 0.18), (0, y, 0.14))
    for k in range(5):
        B(m, 'dark', (0.3, 3.0, 0.1), (-1.6 + k * 0.8, 0, 0.05))
    out(m, bevel=0.0, ground=False)

    m = P('w06_hammer')                              # a drop hammer's head, 4 x 7 m, 3 m: for the Rolling Mill's crushers to drop (no arena places it)
    B(m, 'steel', (4.0, 7.0, 2.4), (0, 0, 1.2))
    B(m, 'dark', (4.2, 7.2, 0.4), (0, 0, 0.2))
    B(m, 'brick', (3.0, 5.0, 0.6), (0, 0, 2.7))
    for x in (-1.6, 1.6):
        for y in (-3.0, 3.0):
            C(m, 'dark', 0.2, 0.2, (x, y, 2.4), (x, y, 8.0), seg=6)
    for k in range(5):
        B(m, 'glow', (4.05, 0.3, 0.3), (0, -2.8 + k * 1.4, 0.55))
    out(m, bevel=0.0)


if __name__ == '__main__':
    for name, fn in (('cinder', cinder), ('slagger', slagger), ('shift_boss', lambda: slagger('shift_boss', 1.3)), ('bellows', bellows), ('fixer', fixer),
                     ('ladler', ladler), ('foreman', foreman), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W06 done')
