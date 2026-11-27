"""Pack A5's meshes and clips: world 2, Rustwater Flats. The Scrapshells (Scrapback, Dustdevil, Magnetick, Sandjaw,
Junkhurler), the supervisor The Repo Man, the boss The Hoarder (in its container and bare), and the world's props.

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w02.py [-- --only scrapback,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours: body rust #8A4A2A, second bone #C8B89A, glow teal
#35E0D0 (ART_DIRECTION 2); every kind wears or throws something the salt pan's wrecks left behind.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, TWO_SIDED, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

RUST, BONE, TEAL, STEEL, DARK, HAZ = '#8A4A2A', '#C8B89A', '#35E0D0', '#7A7F88', '#2A2D36', '#FFB01E'


def mats2(m):
    m.mat('shell', lin(RUST), rough=0.45, coat=0.3)
    m.mat('shell2', lin(BONE), rough=0.40)
    m.mat('junk', lin(STEEL), rough=0.45, metal=0.7)
    m.mat('sac', lin(TEAL), rough=0.20, glow=1.2, flags=FACTION_GLOW)
    m.mat('eye', (1.0, 1.0, 1.0), rough=0.2, glow=12.0, flags=FACTION_GLOW)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


# ------------------------------------------------------------------ Scrapback: a crab behind a car door
def scrapback():
    m = Model('scrapback')
    m.bone('body', None, (0, 0, 0.6))
    m.bone('head', 'body', (0.55, 0, 0.5))
    m.bone('shield', 'body', (0.85, 0, 0.7))
    mats2(m)
    m.sph('body', 'shell', 1.0, (0, 0, 0.6), scale=(0.72, 0.58, 0.40))
    m.sph('body', 'shell2', 1.0, (-0.15, 0, 0.78), scale=(0.45, 0.42, 0.26))
    m.box('body', 'junk', (0.5, 0.32, 0.04), (-0.2, 0, 1.03), rot=(0.1, -0.3, 0.3))          # a number plate on its back
    m.sph('body', 'sac', 0.2, (-0.7, 0, 0.6), seg=10)
    m.sph('head', 'shell2', 0.2, (0.6, 0, 0.5), scale=(1.1, 1.0, 0.8), seg=10)
    for sy in (-1, 1):
        m.sph('head', 'eye', 0.04, (0.72, sy * 0.1, 0.6), seg=6)
        m.cyl('shield', 'shell2', 0.09, 0.07, (0.5, sy * 0.45, 0.6), (1.02, sy * 0.5, 0.8), seg=8)     # the arms that hold it
    m.box('shield', 'junk', (0.12, 1.75, 1.3), (1.1, 0, 0.78), rot=(0, -0.16, 0))
    m.box('shield', 'dark', (0.13, 0.9, 0.42), (1.14, 0.1, 1.12), rot=(0, -0.16, 0))                  # the door's window
    m.box('shield', 'shell', (0.13, 0.55, 0.3), (1.07, -0.5, 0.45), rot=(0, -0.16, 0))                # rust
    m.box('shield', 'dark', (0.16, 0.2, 0.06), (1.13, 0.6, 0.72), rot=(0, -0.16, 0))                  # the handle
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.3, -0.3)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.4, 0.55)), V((lx * 1.3, sy * 0.95, 0.8)), V((lx * 1.6, sy * 1.15, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.09, 0.07))
    m.attach_pt('mouth', 'head', (0.8, 0, 0.5))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.35, lift=0.22)
        p['body'] = R(x=0.04 * sin01(t), d=(0, 0, 0.03 * sin01(2 * t)))
        p['shield'] = R(y=0.05 * sin01(2 * t))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.02 * sin01(t))), 'shield': R(z=0.06 * sin01(t)), 'head': R(z=0.2 * sin01(t + 0.2))}

    def attack(t):
        k = math.sin(pi * t)
        return {'body': R(y=0.1 * k, d=(0.25 * k, 0, 0)), 'shield': R(y=0.45 * k, d=(0.35 * k, 0, 0))}

    def hit(t):
        k = 1 - t
        return {'body': R(d=(-0.1 * k, 0, 0)), 'shield': R(y=-0.25 * k)}

    clips(m, [('idle', 24, 30, True, idle), ('run', 14, 30, True, run), ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Dustdevil: three sickles turning round a stinger
def dustdevil():
    m = Model('dustdevil')
    m.bone('body', None, (0, 0, 0.7))
    m.bone('spin', 'body', (0, 0, 0.7))
    mats2(m)
    m.sph('body', 'shell2', 0.28, (0, 0, 0.78), scale=(1, 1, 1.25), seg=10)
    m.sph('body', 'sac', 0.15, (0, 0, 1.14), seg=8)
    m.cyl('body', 'shell2', 0.13, 0.01, (0, 0, 0.5), (0, 0, 0.02), seg=8)
    for k in range(3):
        a = k * 2 * pi / 3
        p0 = V((0.25 * math.cos(a), 0.25 * math.sin(a), 0.72))
        p1 = V((0.78 * math.cos(a + 0.5), 0.78 * math.sin(a + 0.5), 0.58))
        p2 = V((1.1 * math.cos(a + 1.15), 1.1 * math.sin(a + 1.15), 0.36))
        m.cyl('spin', 'shell', 0.12, 0.09, p0, p1, seg=8)
        m.sph('spin', 'shell', 0.09, p1, seg=6)
        m.cyl('spin', 'shell', 0.09, 0.01, p1, p2, seg=8)
        m.sph('spin', 'eye', 0.035, p1 + V((0, 0, 0.1)), seg=6)
    m.attach_pt('mouth', 'body', (0.3, 0, 0.7))
    out(m, bevel=0.0)
    third = 2 * pi / 3                                  # three-fold: a third of a turn is a whole loop

    def idle(t):
        return {'spin': R(z=third * t), 'body': R(d=(0, 0, 0.05 * sin01(t)))}

    def run(t):
        return {'spin': R(z=third * t), 'body': R(y=0.28, d=(0, 0, 0.04 * sin01(t)))}

    def attack(t):
        k = math.sin(pi * t)
        return {'spin': R(z=third * 2 * t), 'body': R(y=0.28 + 0.5 * k, d=(0.3 * k, 0, -0.1 * k))}

    def hit(t):
        k = 1 - t
        return {'spin': R(z=third * t), 'body': R(y=-0.4 * k, x=0.3 * k)}

    clips(m, [('idle', 20, 30, True, idle), ('run', 8, 30, True, run), ('attack', 10, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Magnetick: a tick under a horseshoe magnet
def magnetick():
    m = Model('magnetick')
    m.bone('body', None, (0, 0, 0.75))
    m.bone('head', 'body', (0.7, 0, 0.55))
    m.bone('magnet', 'body', (-0.1, 0, 1.2))
    mats2(m)
    m.sph('body', 'shell', 1.0, (-0.1, 0, 0.78), scale=(0.88, 0.78, 0.6), seg=14)
    for i, x in enumerate((0.25, -0.2, -0.6)):
        m.sph('body', 'shell2', 1.0, (x, 0, 1.0 - 0.05 * i), scale=(0.2, 0.7 - 0.08 * i, 0.38), seg=10)
    m.sph('head', 'shell2', 0.2, (0.78, 0, 0.5), scale=(1.1, 1, 0.8), seg=10)
    for sy in (-1, 1):
        m.cyl('head', 'shell2', 0.05, 0.005, (0.9, sy * 0.1, 0.45), (1.2, sy * 0.05, 0.3), seg=6)
        m.sph('head', 'eye', 0.04, (0.88, sy * 0.12, 0.6), seg=6)
        m.cyl('magnet', 'junk', 0.17, 0.17, (-0.1, sy * 0.48, 1.15), (0.2, sy * 0.48, 2.0), seg=10)       # the prongs
        m.cyl('magnet', 'sac', 0.18, 0.18, (0.2, sy * 0.48, 2.0), (0.27, sy * 0.48, 2.22), seg=10)        # their lit tips
    m.cyl('magnet', 'junk', 0.17, 0.17, (-0.1, -0.56, 1.15), (-0.1, 0.56, 1.15), seg=10)
    m.box('magnet', 'dark', (0.3, 0.5, 0.2), (-0.1, 0, 1.2))
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.4, 0.0, -0.4)):
            hips.append(('%s%d' % (sn, i), V((lx, sy * 0.55, 0.6)), V((lx * 1.2, sy * 1.0, 0.75)), V((lx * 1.4, sy * 1.2, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.08, 0.06))
    m.attach_pt('mouth', 'magnet', (0.25, 0, 2.1), (0.3, 0, 1))
    out(m, bevel=0.0)

    def run(t):
        p = gait(gp, t, swing=0.28, lift=0.18)
        p['body'] = R(d=(0, 0, 0.03 * sin01(2 * t)))
        p['magnet'] = R(y=0.04 * sin01(2 * t))
        return p

    def idle(t):
        return {'body': R(d=(0, 0, 0.02 * sin01(t))), 'magnet': R(z=0.12 * sin01(t)), 'head': R(z=0.15 * sin01(t + 0.3))}

    def windup(t):
        return {'magnet': R(y=0.75 * t), 'body': R(y=-0.1 * t, d=(0, 0, 0.08 * t))}

    def attack(t):                                    # holding the pull: the prongs levelled at its target, humming
        return {'magnet': R(y=0.75 + 0.06 * sin01(t * 4), x=0.05 * sin01(t * 6)), 'body': R(y=-0.1, d=(0, 0, 0.08))}

    def hit(t):
        k = 1 - t
        return {'body': R(x=0.15 * k, d=(-0.1 * k, 0, 0)), 'magnet': R(y=-0.3 * k)}

    clips(m, [('idle', 30, 30, True, idle), ('run', 18, 30, True, run), ('windup', 12, 30, False, windup), ('attack', 30, 30, True, attack),
              ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Sandjaw (and The Repo Man): a fin and two sickles out of the sand
def sandjaw(name='sandjaw'):
    repo = name != 'sandjaw'
    m = Model(name)
    m.bone('body', None, (0, 0, 0.4))
    m.bone('tail', 'body', (-0.9, 0, 0.35))
    m.bone('jaw_l', 'body', (0.9, 0.4, 0.35))
    m.bone('jaw_r', 'body', (0.9, -0.4, 0.35))
    mats2(m)
    if repo:
        m.mat('hazard', lin(HAZ), rough=0.4)
        m.mat('lamp', lin('#FFB01E'), rough=0.3, glow=9.0)
    m.sph('body', 'shell', 1.0, (0, 0, 0.42), scale=(1.05, 0.62, 0.34), seg=14)
    m.box('body', 'shell2', (0.7, 0.9, 0.36), (0.85, 0, 0.36), taper=(0.75, 0.8))
    for i, x in enumerate((0.45, -0.05, -0.55)):                                              # the fin that shows while it ploughs
        m.sph('body', 'shell2', 1.0, (x, 0, 0.62), scale=(0.3, 0.5 - 0.06 * i, 0.16), seg=10)
        m.cyl('body', 'shell', 0.2 - 0.03 * i, 0.01, (x + 0.1, 0, 0.66), (x - 0.35, 0, 1.45 - 0.18 * i), seg=6)
    for sy in (-1, 1):
        for i in range(2):
            m.sph('body', 'eye', 0.05, (1.05 + 0.1 * i, sy * (0.34 - 0.1 * i), 0.56), seg=6)
        for x in (0.45, -0.5):
            m.sph('body', 'shell', 0.26, (x, sy * 0.62, 0.22), scale=(1.5, 0.8, 0.5), seg=8)  # paddles
        jn = 'jaw_l' if sy > 0 else 'jaw_r'
        p0, p1, p2 = V((0.9, sy * 0.4, 0.35)), V((1.65, sy * 0.78, 0.4)), V((2.3, sy * 0.22, 0.36))
        m.cyl(jn, 'shell2', 0.17, 0.12, p0, p1, seg=8)
        m.sph(jn, 'shell2', 0.12, p1, seg=8)
        m.cyl(jn, 'shell2', 0.12, 0.01, p1, p2, seg=8)
        for u in (0.3, 0.6, 0.9):
            b = p0.lerp(p1, u)
            m.cyl(jn, 'shell2', 0.06, 0.005, b, b + V((0.12, -sy * 0.28, 0)), seg=5)
    m.sph('tail', 'sac', 0.22, (-0.95, 0, 0.52), seg=10)
    m.cyl('tail', 'shell', 0.3, 0.04, (-0.9, 0, 0.35), (-2.1, 0, 0.18), seg=10)
    if repo:
        m.box('body', 'junk', (0.22, 1.5, 0.26), (1.12, 0, 0.66))                             # a bumper for a brow
        m.box('body', 'hazard', (0.3, 0.3, 0.2), (-0.25, 0, 0.82))                            # the beacon it never switched off
        m.sph('body', 'lamp', 0.16, (-0.25, 0, 1.0), seg=8)
        m.box('jaw_l', 'hazard', (0.45, 0.4, 0.34), (1.45, 0.68, 0.4), rot=(0, 0, 0.45))      # a wheel clamp it could not shake
        m.cyl('tail', 'junk', 0.07, 0.07, (-2.05, 0, 0.2), (-2.6, 0, 0.5), seg=6)             # the tow hook
        m.cyl('tail', 'junk', 0.07, 0.07, (-2.6, 0, 0.5), (-2.85, 0, 0.3), seg=6)
        m.cyl('tail', 'junk', 0.07, 0.02, (-2.85, 0, 0.3), (-2.7, 0, 0.08), seg=6)
    m.attach_pt('mouth', 'body', (1.6, 0, 0.4))
    out(m, bevel=0.0)

    def jaws(o):
        return {'jaw_l': R(z=o), 'jaw_r': R(z=-o)}

    def idle(t):
        p = jaws(0.25 + 0.15 * sin01(t))
        p.update({'body': R(d=(0, 0, 0.02 * sin01(t))), 'tail': R(z=0.25 * sin01(t))})
        return p

    def run(t):                                       # under the sand: the fin and the sickles' backs show
        p = jaws(0.05)
        p.update({'body': R(z=0.07 * sin01(t), d=(0, 0, -0.42 + 0.04 * cos01(2 * t))), 'tail': R(z=-0.3 * sin01(t))})
        return p

    def windup(t):                                    # it comes up under its ring, jaws wide
        k = t * t * (3 - 2 * t)
        p = jaws(0.05 + 0.95 * k)
        p.update({'body': R(y=-0.45 * k, d=(0, 0, -0.42 + 0.9 * k))})
        return p

    def attack(t):
        k = min(1.0, t * 2.5)
        p = jaws(1.0 if t < 0.3 else max(-0.12, 1.0 - (t - 0.3) * 9))
        p.update({'body': R(y=-0.45 * (1 - k), d=(0.5 * k, 0, 0.48 * (1 - k)))})
        return p

    def special(t):                                   # stuck above for 2 s
        p = jaws(0.35 + 0.1 * sin01(t * 2))
        p.update({'body': R(x=0.1 * sin01(t), d=(0.5, 0, 0)), 'tail': R(z=0.5 * sin01(t * 2))})
        return p

    def hit(t):
        k = 1 - t
        p = jaws(0.3)
        p.update({'body': R(y=-0.15 * k, d=(-0.12 * k, 0, 0))})
        return p

    clips(m, [('idle', 30, 30, True, idle), ('run', 14, 30, True, run), ('windup', 30, 30, False, windup), ('attack', 10, 30, False, attack),
              ('special', 30, 30, True, special), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ Junkhurler: a mound of scrap with one long arm
def junkhurler():
    m = Model('junkhurler')
    m.bone('root')
    m.bone('arm1', 'root', (0, 0, 1.0))
    m.bone('arm2', 'arm1', (-0.5, 0, 2.3))
    mats2(m)
    rr = random.Random(31)
    m.blob('root', 'shell', 1.15, (0, 0, 0.35), scale=(1.0, 1.0, 0.7), rough=0.22, freq=1.3, sub=3, seed=2.0)
    for k in range(5):
        a = k * 1.256 + 0.3
        m.cyl('root', 'dark', 0.42, 0.42, (1.2 * math.cos(a), 1.2 * math.sin(a), 0.1), (1.25 * math.cos(a), 1.25 * math.sin(a), 0.36), seg=10)     # tyres
    m.box('root', 'junk', (0.9, 0.06, 0.6), (-0.5, 0.75, 0.85), rot=(0.5, 0.2, 0.4))
    m.box('root', 'junk', (0.7, 0.06, 0.5), (-0.4, -0.8, 0.8), rot=(-0.5, 0.1, -0.5))
    m.sph('root', 'sac', 0.27, (0.85, 0, 0.8), seg=10)
    for sy in (-1, 1):
        m.sph('root', 'eye', 0.05, (0.95, sy * 0.3, 1.0), seg=6)
    sh, el, hd = V((0, 0, 1.0)), V((-0.5, 0, 2.3)), V((0.6, 0, 3.0))
    m.sph('arm1', 'shell2', 0.3, sh, seg=8)
    m.cyl('arm1', 'shell2', 0.22, 0.18, sh, el, seg=10)
    m.sph('arm2', 'shell', 0.22, el, seg=8)
    m.cyl('arm2', 'shell2', 0.18, 0.14, el, hd, seg=10)
    for k in range(3):
        a = k * 2.09
        m.cyl('arm2', 'shell2', 0.08, 0.01, hd, hd + V((0.45, 0.35 * math.cos(a), 0.3 + 0.35 * math.sin(a))), seg=6)
    m.box('arm2', 'junk', (0.6, 0.55, 0.5), hd + V((0.3, 0, 0.35)), rot=(0.4, 0.3, 0.2))        # what it is about to throw
    m.box('arm2', 'shell', (0.3, 0.57, 0.2), hd + V((0.3, 0, 0.5)), rot=(0.4, 0.3, 0.2))
    m.attach_pt('mouth', 'arm2', hd + V((0.3, 0, 0.35)), (1, 0, 0.5))
    out(m, bevel=0.0)

    def idle(t):
        return {'arm1': R(y=0.06 * sin01(t), z=0.1 * sin01(t + 0.2)), 'arm2': R(y=0.08 * sin01(t + 0.1))}

    def windup(t):
        k = math.sin(pi * 0.5 * t)
        return {'arm1': R(y=-0.6 * k), 'arm2': R(y=-0.9 * k)}

    def attack(t):
        k = min(1.0, t * 3.0)
        return {'arm1': R(y=-0.6 + 1.3 * k - 0.4 * max(0.0, t - 0.4)), 'arm2': R(y=-0.9 + 1.7 * k - 0.5 * max(0.0, t - 0.4))}

    def hit(t):
        k = 1 - t
        return {'arm1': R(y=-0.2 * k, x=0.15 * k)}

    clips(m, [('idle', 36, 30, True, idle), ('windup', 14, 30, False, windup), ('attack', 12, 30, False, attack), ('hit', 5, 30, False, hit)])


# ------------------------------------------------------------------ The Hoarder: a hermit thing in a shipping container
def hoarder(name='hoarder'):
    bare = name != 'hoarder'                          # hoarder_bare: out of its shell, running for the next one
    m = Model(name)
    m.bone('root')
    m.bone('body', 'root', (0, 0, 1.6))
    m.bone('head', 'body', (1.9, 0, 1.8))
    arms = {'r': (V((1.8, -1.0, 1.6)), V((3.2, -1.7, 2.3)), V((4.7, -1.4, 1.6)), 1.0), 'l': (V((1.8, 1.0, 1.6)), V((2.9, 1.6, 1.5)), V((3.9, 1.3, 1.1)), 0.62)}
    for sn, (sh, el, hd, sc) in arms.items():
        m.bone('arm_' + sn, 'body', sh)
        m.bone('fore_' + sn, 'arm_' + sn, el)
    mats2(m)
    m.mat('crate', lin('#D8D0C0'), rough=0.5, metal=0.3)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.sph('body', 'shell', 1.0, (1.2, 0, 1.7), scale=(1.3, 1.1, 0.9), seg=14)
    if bare:
        for (x, y, z, r) in ((-0.5, 0, 1.75, 1.15), (-1.9, 0.1, 1.5, 0.95), (-2.9, 0.5, 1.1, 0.7), (-3.2, 1.1, 0.7, 0.45)):
            m.sph('body', 'sac', r, (x, y, z), seg=12)
    else:
        cx, L, W, H, z0 = -1.4, 6.2, 2.6, 2.6, 0.9
        m.box('body', 'crate', (L, W, 0.12), (cx, 0, z0 + H))
        m.box('body', 'crate', (L, W, 0.12), (cx, 0, z0))
        for sy in (-1, 1):
            m.box('body', 'crate', (L, 0.12, H), (cx, sy * W / 2, z0 + H / 2))
            for k in range(9):                        # the corrugation
                m.box('body', 'crate', (0.16, 0.08, H - 0.3), (cx - L / 2 + 0.5 + k * 0.65, sy * (W / 2 + 0.07), z0 + H / 2))
            m.box('body', 'shell', (1.3, 0.14, 0.9), (cx - 1.2 + sy * 0.8, sy * W / 2, z0 + 0.6))              # rust
            m.box('body', 'hazard', (0.3, 0.14, H), (cx + L / 2 - 0.2, sy * W / 2, z0 + H / 2))
        m.box('body', 'crate', (0.12, W, H), (cx - L / 2, 0, z0 + H / 2))
        m.box('body', 'hazard', (0.3, W, 0.14), (cx + L / 2 - 0.2, 0, z0 + H))
        m.box('body', 'crate', (1.3, 0.1, H - 0.2), (cx + L / 2 + 0.55, W / 2 + 0.25, z0 + H / 2), rot=(0, 0, 0.5))   # one door still on
        m.sph('body', 'sac', 0.5, (cx - L / 2 - 0.1, 0, z0 + 1.5), scale=(0.5, 1, 1), seg=10)                    # what shows through the rust at the back
    m.sph('head', 'shell2', 0.45, (2.3, 0, 1.6), scale=(1.2, 1, 0.8), seg=10)
    for sy in (-1, 1):
        m.cyl('head', 'shell2', 0.1, 0.08, (2.1, sy * 0.4, 1.9), (2.7, sy * 0.65, 3.0), seg=8)
        m.sph('head', 'eye', 0.2, (2.72, sy * 0.66, 3.08), seg=8)
        m.cyl('head', 'shell2', 0.1, 0.01, (2.6, sy * 0.25, 1.5), (3.1, sy * 0.1, 1.2), seg=6)
    for sn, (sh, el, hd, sc) in arms.items():
        sy = 1 if sn == 'l' else -1
        m.sph('arm_' + sn, 'shell', 0.42 * sc, sh, seg=8)
        m.cyl('arm_' + sn, 'shell', 0.36 * sc, 0.32 * sc, sh, el, seg=10)
        m.sph('fore_' + sn, 'shell2', 0.4 * sc, el, seg=8)
        m.cyl('fore_' + sn, 'shell', 0.36 * sc, 0.55 * sc, el, hd, seg=12)
        m.sph('fore_' + sn, 'shell', 0.62 * sc, hd, seg=10)
        for dz, ln in ((0.3, 1.9), (-0.32, 1.5)):                                                             # the pincer
            m.cyl('fore_' + sn, 'shell2', 0.36 * sc, 0.02, hd + V((0.2, 0, dz * sc)), hd + V((ln * sc, sy * 0.15, dz * 0.3 * sc - 0.1)), seg=8)
        if sn == 'r':
            m.box('fore_' + sn, 'junk', (1.3, 0.08, 0.9), (el + hd) * 0.5 + V((0, -0.5, 0.1)), rot=(0.2, 0.45, 0.2))      # a bonnet for a gauntlet
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        for i, lx in enumerate((0.9, 0.0, -0.9)):
            hips.append(('%s%d' % (sn, i), V((lx + 0.3, sy * 1.0, 1.3)), V((lx * 1.3 + 0.3, sy * 2.5, 2.1)), V((lx * 1.6 + 0.3, sy * 3.1, 0.0))))
            gp.append(('%s%d' % (sn, i), sy, 0 if (i + (sy > 0)) % 2 else pi))
    legs(m, hips, r=(0.2, 0.15))
    m.attach_pt('mouth', 'head', (3.0, 0, 1.4))
    out(m, bevel=0.0 if bare else 0.02)

    def idle(t):
        s = sin01(t)
        return {'body': R(d=(0, 0, 0.05 * s)), 'head': R(z=0.15 * sin01(t + 0.2)), 'arm_r': R(y=0.06 * s), 'fore_r': R(y=0.08 * s), 'arm_l': R(z=0.1 * s)}

    def run(t):
        p = gait(gp, t, swing=0.3, lift=0.2)
        p['body'] = R(x=0.03 * sin01(t), d=(0, 0, 0.08 * sin01(2 * t)))
        p['arm_r'] = R(y=0.1 * sin01(t))
        p['arm_l'] = R(y=-0.1 * sin01(t))
        return p

    def windup(t):
        k = math.sin(pi * 0.5 * t)
        return {'body': R(y=-0.14 * k, d=(-0.2 * k, 0, 0.1 * k)), 'arm_r': R(y=-0.95 * k), 'fore_r': R(y=-0.5 * k), 'head': R(y=-0.2 * k)}

    def attack(t):
        k = 1.0 - min(1.0, t * 3.0)
        j = math.sin(pi * min(1.0, t * 1.5))
        return {'body': R(y=-0.14 * k + 0.12 * j, d=(-0.2 * k + 0.4 * j, 0, 0.1 * k)), 'arm_r': R(y=-0.95 * k + 0.55 * j), 'fore_r': R(y=-0.5 * k + 0.3 * j)}

    def special(t):                                   # stunned: down on its belly, the claws slack
        s = sin01(t)
        return {'body': R(x=0.05 * s, d=(0, 0, -0.55)), 'arm_r': R(y=0.5), 'fore_r': R(y=0.3 + 0.05 * s), 'arm_l': R(y=0.4), 'head': R(y=0.3, z=0.2 * s)}

    def hit(t):
        k = 1 - t
        return {'body': R(y=-0.06 * k, d=(-0.15 * k, 0, 0)), 'head': R(y=0.2 * k)}

    clips(m, [('idle', 40, 30, True, idle), ('run', 20, 30, True, run), ('windup', 22, 30, False, windup), ('attack', 14, 30, False, attack),
              ('special', 30, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ props (one bone, no clips)
def props():
    rr = random.Random(55)

    def P(name):
        m = Model(name)
        m.bone('root')
        return m

    def wheels(m, spots, r, w=0.3):
        for x, y, on in spots:
            if on:
                m.cyl('root', 'tyre', r, r, (x, y - w / 2, r), (x, y + w / 2, r), seg=12)

    def wreck_mats(m, paint):
        m.mat('paint', lin(paint), rough=0.55)
        m.mat('rust', lin(RUST), rough=0.8)
        m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
        m.mat('glass', lin('#1E2A30'), rough=0.2)
        m.mat('tyre', lin('#18181C'), rough=0.9)
        m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)

    m = P('w02_wreck_car')                           # 4.4 x 2.0, 1.5 high
    wreck_mats(m, '#B8A070')
    m.box('root', 'paint', (4.2, 1.8, 0.7), (0, 0, 0.62))
    m.box('root', 'paint', (2.0, 1.6, 0.6), (-0.3, 0, 1.2), taper=(0.78, 0.9))
    m.box('root', 'glass', (1.7, 1.64, 0.36), (-0.3, 0, 1.2), taper=(0.84, 1.0))
    m.box('root', 'rust', (1.3, 1.84, 0.3), (1.4, 0, 0.8))
    m.box('root', 'rust', (0.9, 1.5, 0.05), (-1.5, 0, 0.99))
    m.box('root', 'steel', (0.14, 1.9, 0.2), (2.12, 0, 0.42))
    m.box('root', 'paint', (1.2, 1.5, 0.06), (1.6, 0, 1.25), rot=(0, -0.7, 0))                    # the bonnet up
    wheels(m, ((1.4, 0.9, 1), (1.4, -0.9, 0), (-1.4, 0.9, 1), (-1.4, -0.9, 1)), 0.38)
    out(m, bevel=0.03)

    m = P('w02_wreck_truck')                         # 6.6 x 2.6, 2.6 high
    wreck_mats(m, '#7E8E72')
    m.box('root', 'paint', (2.0, 2.4, 1.9), (2.2, 0, 1.55))
    m.box('root', 'glass', (0.3, 2.0, 0.7), (3.1, 0, 2.0))
    m.box('root', 'rust', (2.04, 2.44, 0.5), (2.2, 0, 0.9))
    m.box('root', 'steel', (4.4, 2.4, 0.3), (-1.0, 0, 1.05))
    for sy in (-1, 1):
        m.box('root', 'paint', (4.4, 0.1, 0.7), (-1.0, sy * 1.2, 1.5))
    m.box('root', 'rust', (0.1, 2.4, 0.7), (-3.2, 0, 1.5), rot=(0, 0.5, 0))                       # the tailgate down
    m.box('root', 'rust', (1.2, 1.1, 0.8), (-0.6, 0.3, 1.6), rot=(0.1, 0.1, 0.4))                 # its last load
    m.cyl('root', 'steel', 0.3, 0.3, (-2.4, -0.7, 1.5), (-1.2, -0.5, 1.5), seg=8)
    wheels(m, ((2.2, 1.15, 1), (2.2, -1.15, 1), (-1.8, 1.15, 0), (-1.8, -1.15, 1), (-0.6, 1.15, 1)), 0.55, 0.36)
    out(m, bevel=0.03)

    m = P('w02_container')                           # 6.2 x 2.6, 2.6 high
    m.mat('crate', lin('#A0503A'), rough=0.6, metal=0.3)
    m.mat('rust', lin('#6A3A22'), rough=0.85)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.box('root', 'crate', (6.2, 2.5, 2.6), (0, 0, 1.3))
    for sy in (-1, 1):
        for k in range(11):
            m.box('root', 'crate', (0.18, 0.1, 2.3), (-2.75 + k * 0.55, sy * 1.28, 1.3))
        m.box('root', 'rust', (1.5, 0.12, 1.0), (sy * 1.4, sy * 1.26, 0.6))
    m.box('root', 'dark', (0.1, 2.1, 2.2), (3.1, 0, 1.3))
    for sy in (-1, 1):
        m.box('root', 'hazard', (0.14, 0.2, 2.4), (3.12, sy * 1.12, 1.3))
        m.cyl('root', 'dark', 0.04, 0.04, (3.17, sy * 0.4, 0.3), (3.17, sy * 0.4, 2.3), seg=5)
    m.box('root', 'rust', (2.2, 1.6, 0.04), (-1.0, 0.2, 2.61))
    out(m, bevel=0.03)

    m = P('w02_tanker')                              # 10 x 3.0, 2.8 high: the tank off its wheels, the cab's shell
    m.mat('tank', lin('#B8BCC2'), rough=0.4, metal=0.7)
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('paint', lin('#9A4A3A'), rough=0.55)
    m.mat('oil', lin('#141210'), rough=0.15)
    m.cyl('root', 'tank', 1.35, 1.35, (-4.6, 0, 1.4), (2.6, 0, 1.4), seg=18)
    m.sph('root', 'tank', 1.35, (-4.6, 0, 1.4), scale=(0.35, 1, 1), seg=14)
    m.sph('root', 'tank', 1.35, (2.6, 0, 1.4), scale=(0.35, 1, 1), seg=14)
    for x in (-3.4, -1.0, 1.4):
        m.cyl('root', 'hazard' if x == -1.0 else 'rust', 1.38, 1.38, (x, 0, 1.4), (x + 0.22, 0, 1.4), seg=18)
    m.cyl('root', 'dark', 0.4, 0.4, (-1.8, 0, 2.7), (-1.8, 0, 2.95), seg=10)
    m.box('root', 'dark', (7.4, 1.2, 0.3), (-1.0, 0, 0.15))
    m.box('root', 'paint', (1.6, 2.4, 1.9), (4.1, 0, 1.0), rot=(0, 0.08, 0))
    m.box('root', 'dark', (0.3, 2.0, 0.7), (4.85, 0, 1.45), rot=(0, 0.08, 0))
    m.sph('root', 'oil', 1.0, (0.5, 1.3, 0.02), scale=(1.6, 0.9, 0.03), seg=10)                   # what leaked
    out(m, bevel=0.03)

    m = P('w02_crusher')                             # 7 x 5, 3.2 high: its mouth is the two open ends along x
    m.mat('frame', lin('#5E6068'), rough=0.5, metal=0.6)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('lamp', lin(HAZ), rough=0.3, glow=9.0)
    m.mat('steel', lin('#B8BCC2'), rough=0.35, metal=0.8)
    m.box('root', 'dark', (7.0, 5.0, 0.4), (0, 0, 0.2))
    for sy in (-1, 1):
        m.box('root', 'frame', (7.0, 0.6, 2.6), (0, sy * 2.2, 1.5))
        m.box('root', 'hazard', (7.0, 0.62, 0.3), (0, sy * 2.2, 2.75))
        for x in (-2.2, 2.2):
            m.cyl('root', 'steel', 0.2, 0.2, (x, sy * 1.5, 2.9), (x, sy * 1.5, 2.3), seg=8)
    m.box('root', 'frame', (5.8, 3.6, 0.5), (0, 0, 2.95))                                         # the press
    for sx in (-1, 1):
        m.box('root', 'hazard', (0.3, 3.62, 0.52), (sx * 2.75, 0, 2.95))
    m.box('root', 'rust', (1.9, 1.7, 0.8), (0.4, 0.2, 0.8), rot=(0, 0, 0.2))                      # the last car, a cube now
    m.cyl('root', 'dark', 0.08, 0.08, (-3.3, 2.3, 2.8), (-3.3, 2.3, 3.4), seg=6)
    m.sph('root', 'lamp', 0.2, (-3.3, 2.3, 3.5), seg=8)
    out(m, bevel=0.03)

    m = P('w02_magnet')                              # a magnet on a post, 3.3 high (blocker r 1.0); the lamp is the hazard's
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('coil', lin('#B86A3A'), rough=0.35, metal=0.8)
    m.mat('lamp', lin(HAZ), rough=0.3, glow=10.0)
    m.cyl('root', 'dark', 1.0, 0.9, (0, 0, 0), (0, 0, 0.25), seg=14)
    m.cyl('root', 'steel', 0.26, 0.22, (0, 0, 0.25), (0, 0, 2.5), seg=10)
    m.cyl('root', 'coil', 0.5, 0.5, (0, 0, 2.2), (0, 0, 2.55), seg=12)
    m.cyl('root', 'hazard', 0.95, 0.95, (0, 0, 2.55), (0, 0, 2.95), seg=16)
    m.cyl('root', 'dark', 0.97, 0.97, (0, 0, 2.68), (0, 0, 2.8), seg=16)
    m.sph('root', 'lamp', 0.24, (0, 0, 3.1), seg=8)
    for k in range(3):
        a = k * 2.09
        m.cyl('root', 'steel', 0.07, 0.07, (0.9 * math.cos(a), 0.9 * math.sin(a), 0.2), (0.22 * math.cos(a), 0.22 * math.sin(a), 1.3), seg=5)
    out(m, bevel=0.02)

    def lattice(m, mat, base, top, h, r, levels):
        cs = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
        for k in range(levels):
            z0, z1 = h * k / levels, h * (k + 1) / levels
            w0, w1 = base + (top - base) * k / levels, base + (top - base) * (k + 1) / levels
            for i, (sx, sy) in enumerate(cs):
                nx, ny = cs[(i + 1) % 4]
                m.cyl('root', mat, r, r, (sx * w0, sy * w0, z0), (sx * w1, sy * w1, z1), seg=5)
                m.cyl('root', mat, r * 0.7, r * 0.7, (sx * w0, sy * w0, z0), (nx * w1, ny * w1, z1), seg=4)

    m = P('w02_crane')                               # 12 m: the far rim only
    m.mat('frame', lin(HAZ), rough=0.5)
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    lattice(m, 'frame', 0.9, 0.7, 9.5, 0.11, 4)
    m.box('root', 'dark', (2.4, 2.4, 0.4), (0, 0, 0.2))
    m.box('root', 'frame', (2.0, 1.8, 1.5), (0.2, 0, 10.2))
    m.box('root', 'dark', (0.2, 1.4, 0.7), (1.2, 0, 10.4))
    for sy in (-0.4, 0.4):
        m.cyl('root', 'rust', 0.1, 0.08, (0.8, sy, 10.6), (8.0, sy * 0.3, 11.8), seg=5)
    m.cyl('root', 'rust', 0.08, 0.08, (0.2, 0, 10.9), (-3.0, 0, 10.4), seg=5)
    m.box('root', 'dark', (1.2, 1.4, 1.0), (-3.2, 0, 10.2))
    m.cyl('root', 'dark', 0.04, 0.04, (7.6, 0, 11.7), (7.6, 0, 7.6), seg=4)
    m.cyl('root', 'steel', 0.8, 0.8, (7.6, 0, 7.2), (7.6, 0, 7.6), seg=12)
    out(m, bevel=0.0)

    m = P('w02_pylon')                               # 9 m, a wire still hanging: the far rim only
    m.mat('steel', lin(STEEL), rough=0.55, metal=0.5)
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    lattice(m, 'steel', 1.2, 0.3, 8.6, 0.09, 4)
    for z, w in ((6.6, 5.2), (7.8, 3.8)):
        m.box('root', 'rust', (0.16, w, 0.16), (0, 0, z))
        for sy in (-1, 1):
            m.cyl('root', 'dark', 0.07, 0.03, (0, sy * w / 2, z), (0, sy * w / 2, z - 0.5), seg=5)
    m.cyl('root', 'dark', 0.03, 0.03, (0, 2.6, 6.1), (0.8, 3.4, 2.2), seg=4)
    out(m, bevel=0.0)

    m = P('w02_junk_pile')                           # r 2.1, 2 m high: cover, and where The Hoarder keeps its spare shells
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('paint', lin('#B8A070'), rough=0.55)
    m.mat('tyre', lin('#18181C'), rough=0.9)
    m.mat('crate', lin('#A0503A'), rough=0.6, metal=0.3)
    for k in range(6):
        a = k * 1.05
        m.blob('root', ('rust', 'steel', 'dark')[k % 3], rr.uniform(0.8, 1.1), (1.1 * math.cos(a), 1.1 * math.sin(a), 0.3), scale=(1.1, 1.0, 0.75), rough=0.3, sub=2, seed=k * 2.1)
    m.blob('root', 'rust', 1.2, (0, 0, 0.9), scale=(1.0, 1.0, 0.8), rough=0.3, sub=2, seed=9.0)
    m.box('root', 'paint', (1.5, 0.08, 1.0), (0.9, -1.0, 1.0), rot=(0.7, 0.2, 0.5))
    m.box('root', 'crate', (1.8, 1.2, 0.9), (-0.5, 0.6, 1.5), rot=(0.3, 0.2, 0.9))
    m.box('root', 'steel', (2.4, 0.14, 0.2), (-0.2, -0.4, 1.75), rot=(0.1, 0.3, 2.2))
    for x, y, z, a in ((1.7, 0.6, 0.35, 0.3), (-1.6, -0.9, 0.35, 1.2), (0.2, 1.7, 0.3, 2.0)):
        m.cyl('root', 'tyre', 0.45, 0.45, (x, y, z), (x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), z + 0.1), seg=10)
    out(m, bevel=0.02)

    m = P('w02_junk_small')
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('steel', lin(STEEL), rough=0.5, metal=0.6)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.box('root', 'rust', (0.9, 0.6, 0.4), (0, 0, 0.2), rot=(0.1, 0.1, 0.4))
    m.box('root', 'steel', (0.7, 0.06, 0.5), (0.3, 0.3, 0.4), rot=(0.6, 0.2, 1.0))
    m.cyl('root', 'dark', 0.12, 0.12, (-0.6, -0.2, 0.12), (0.2, -0.5, 0.14), seg=6)
    m.box('root', 'rust', (0.35, 0.35, 0.3), (-0.4, 0.4, 0.15), rot=(0, 0, 0.7))
    out(m, bevel=0.02)

    m = P('w02_tires')
    m.mat('tyre', lin('#18181C'), rough=0.9)
    m.mat('dark', lin('#0C0C0E'), rough=0.9)
    for k, (x, y) in enumerate(((0, 0), (0.05, -0.04), (-0.04, 0.05))):
        m.cyl('root', 'tyre', 0.48, 0.48, (x, y, 0.02 + k * 0.27), (x, y, 0.26 + k * 0.27), seg=12)
    m.cyl('root', 'dark', 0.26, 0.26, (-0.04, 0.05, 0.78), (-0.04, 0.05, 0.815), seg=10)
    m.cyl('root', 'tyre', 0.48, 0.48, (0.75, 0.3, 0.2), (0.95, 0.38, 0.38), seg=12)
    out(m, bevel=0.03)

    m = P('w02_barrel')
    m.mat('paint', lin('#B8342A'), rough=0.5)
    m.mat('dark', lin(DARK), rough=0.5, metal=0.5)
    m.mat('hazard', lin(HAZ), rough=0.4)
    m.cyl('root', 'paint', 0.3, 0.3, (0, 0, 0), (0, 0, 0.9), seg=12)
    for z in (0.3, 0.6):
        m.cyl('root', 'dark', 0.315, 0.315, (0, 0, z), (0, 0, z + 0.04), seg=12)
    m.cyl('root', 'hazard', 0.305, 0.305, (0, 0, 0.4), (0, 0, 0.54), seg=12)
    m.cyl('root', 'dark', 0.26, 0.26, (0, 0, 0.9), (0, 0, 0.92), seg=10)
    out(m, bevel=0.02)

    for v in range(2):
        m = P('w02_salt_%s' % 'ab'[v])               # salt grown into spars (blocker r 0.8)
        m.mat('salt', lin('#F2EEE4'), rough=0.3, coat=0.5)
        m.mat('salt2', lin('#D8D0C0'), rough=0.45)
        for k in range(6 + v):
            a = k * 1.1 + v
            d = 0.15 + 0.1 * (k % 3)
            m.box('root', 'salt' if k % 2 else 'salt2', (0.4 - 0.03 * k, 0.4 - 0.03 * k, 1.5 - 0.15 * k), (d * 2.2 * math.cos(a), d * 2.2 * math.sin(a), 0.45 - 0.04 * k),
                  rot=(0.5 * math.sin(a) * (0.5 + d), -0.5 * math.cos(a) * (0.5 + d), a), taper=(0.35, 0.35))
        m.blob('root', 'salt2', 0.6, (0, 0, 0.0), scale=(1.3, 1.3, 0.3), rough=0.25, sub=2, seed=v * 3.0 + 1)
        out(m, bevel=0.0)

    m = P('w02_dune')                                # 11 x 5, 1.5 high
    m.mat('sand', lin('#8E6648'), rough=0.9)
    m.mat('sand2', lin('#A47E5C'), rough=0.9)
    m.blob('root', 'sand', 1.0, (0, 0, -0.25), scale=(5.5, 2.6, 1.7), rough=0.1, freq=0.8, sub=3, seed=4.0)
    m.blob('root', 'sand2', 1.0, (1.6, -0.6, -0.2), scale=(3.4, 1.9, 1.35), rough=0.1, freq=0.9, sub=3, seed=7.0)
    out(m, bevel=0.0)

    m = P('w02_bones')                               # something big died here
    m.mat('bone', lin(BONE), rough=0.45)
    m.cyl('root', 'bone', 0.12, 0.08, (-1.3, 0, 0.3), (1.2, 0, 0.42), seg=6)
    for k in range(5):
        x = -1.0 + k * 0.5
        h = 1.1 - 0.12 * abs(k - 2)
        for sy in (-1, 1):
            m.cyl('root', 'bone', 0.07, 0.06, (x, 0, 0.35), (x, sy * 0.55, 0.1 + h * 0.6), seg=5)
            m.cyl('root', 'bone', 0.06, 0.01, (x, sy * 0.55, 0.1 + h * 0.6), (x + 0.05, sy * 0.3, h + 0.15), seg=5)
    m.blob('root', 'bone', 0.36, (1.6, 0.1, 0.3), scale=(1.4, 1.0, 0.8), rough=0.2, sub=2, seed=3.0)
    out(m, bevel=0.0)

    m = P('w02_scrub')                               # dead brush
    m.mat('twig', lin('#A89070'), rough=0.7, flags=TWO_SIDED)
    m.mat('stem', lin('#6A5038'), rough=0.8)
    for k in range(9):
        m.blade('root', 'twig', (rr.uniform(-0.1, 0.1), rr.uniform(-0.1, 0.1), 0), k * 0.7 + rr.uniform(-0.2, 0.2), rr.uniform(0.5, 0.9), 0.06, lift=1.3, droop=0.9, seg=3, fold=0.2)
    for k in range(4):
        a = k * 1.57 + 0.4
        m.cyl('root', 'stem', 0.03, 0.01, (0, 0, 0), (0.35 * math.cos(a), 0.35 * math.sin(a), 0.55), seg=4)
    out(m, bevel=0.0)

    m = P('w02_pipe')                                # 4.2 x 1.2, 1.1 high
    m.mat('steel', lin('#8E9298'), rough=0.5, metal=0.6)
    m.mat('rust', lin(RUST), rough=0.8)
    m.mat('dark', lin('#0C0C0E'), rough=0.9)
    m.cyl('root', 'steel', 0.55, 0.55, (-2.1, 0, 0.55), (2.1, 0, 0.55), seg=14)
    for x in (-2.0, -0.1, 1.9):
        m.cyl('root', 'rust', 0.62, 0.62, (x, 0, 0.55), (x + 0.14, 0, 0.55), seg=14)
    for sx in (-1, 1):
        m.cyl('root', 'dark', 0.46, 0.46, (sx * 2.08, 0, 0.55), (sx * 2.14, 0, 0.55), seg=12)
    out(m, bevel=0.02)


if __name__ == '__main__':
    for name, fn in (('scrapback', scrapback), ('dustdevil', dustdevil), ('magnetick', magnetick), ('sandjaw', sandjaw), ('repo_man', lambda: sandjaw('repo_man')),
                     ('junkhurler', junkhurler), ('hoarder', hoarder), ('hoarder_bare', lambda: hoarder('hoarder_bare')), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W02 done')
