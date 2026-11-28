"""Pack A13's meshes and clips: world 10, Brightacre Tower. Corporate Security (Intern, Auditor, Middle Manager, Legal, HR
Mech), the Board's directors' pods and its logo, its second stage Executive Decision, and the tower's props. The Vice
President of People is the HR Mech's mesh (the Giant affix makes it larger).

    blender -b --factory-startup -t 4 -P tools/art/make_actors_w10.py [-- --only intern,props]

Writes assets/mesh/*.sqm and assets/anim/*.sqa. Fauna colours (look.json's world 10 row): body office white #F4F4F6, second
gold #C8A04A, glow alarm red #FF2E5A (ART_DIRECTION 2). Corporate Security are machines in the client's livery: white
plates, gold trim, a red eye. The tower's own light is the blue earthlight through its glass and warm office white; red in
the tower is always security (an enemy, a laser, a turret that has not been turned).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, TWO_SIDED, Model, R, V, cos01, gait, legs, lin, out, pi, sin01, want  # noqa: E402

WHITE, GOLD, RED, JOINT, BLACK = '#F4F4F6', '#C8A04A', '#FF2E5A', '#2A2E38', '#121418'
MARBLE, MARBLE2, CARPET, WOOD, GLASS, EARTH = '#ECEAE4', '#C9C4BA', '#2C3A5A', '#6A4A30', '#1A2A44', '#BFD8FF'


def mats10(m, glow=10.0):
    m.mat('plate', lin(WHITE), rough=0.22, coat=0.75)
    m.mat('gold', lin(GOLD), rough=0.28, coat=0.6)
    m.mat('joint', lin(JOINT), rough=0.4, coat=0.3)
    m.mat('eye', lin(RED), rough=0.2, glow=glow, flags=FACTION_GLOW)


def clips(m, lst):
    m.export_clips(os.path.join(ANIM, m.name + '.sqa'), lst)


def biped(m, hip_y, hip_z, knee_x, foot_y, r=(0.09, 0.07), mats=('plate', 'joint')):
    """Two legs (l, r) for legs(); the gait's table for gait()."""
    hips, gp = [], []
    for sy, sn in ((1, 'l'), (-1, 'r')):
        hips.append((sn + '0', V((0.0, sy * hip_y, hip_z)), V((knee_x, sy * (hip_y + 0.04), hip_z * 0.52)), V((0.05, sy * foot_y, 0.0))))
        gp.append((sn + '0', sy, 0 if sy > 0 else pi))
    legs(m, hips, r=r, mats=mats)
    return gp


def walk(gp, t, swing=0.45):
    """A biped's step: the legs swing fore and aft (about y), not out to the side."""
    p = {}
    for name, side, ph in gp:
        s, c = math.sin(2 * pi * t + ph), math.cos(2 * pi * t + ph)
        p[name + 'a'] = R(y=-swing * s)
        p[name + 'b'] = R(y=0.5 * max(0.0, c))
    return p


# ------------------------------------------------------------------ Intern: a security drone, twelve at a time
def intern():
    m = Model('intern')
    m.bone('body', None, (0, 0, 0.18))
    for k in range(4):
        m.bone('rotor_%d' % k, 'body', (0.2 * math.cos(pi / 4 + k * pi / 2), 0.2 * math.sin(pi / 4 + k * pi / 2), 0.24))
    mats10(m, glow=12.0)
    m.mat('blur', lin('#9AA0AA'), rough=0.5, flags=TWO_SIDED)
    m.sph('body', 'plate', 0.15, (0, 0, 0.18), scale=(1.25, 1.0, 0.55), seg=10)                   # the shell, wider than tall
    m.cyl('body', 'gold', 0.155, 0.155, (0, 0, 0.17), (0, 0, 0.2), seg=12)                          # its gold band
    m.sph('body', 'eye', 0.05, (0.17, 0, 0.17), scale=(0.7, 1.0, 1.0), seg=6)                       # one red lens in front
    for sy in (-1, 1):                                                                             # the taser prongs under the lens
        m.cyl('body', 'gold', 0.012, 0.006, (0.12, sy * 0.04, 0.1), (0.24, sy * 0.045, 0.06), seg=4)
        m.sph('body', 'eye', 0.012, (0.24, sy * 0.045, 0.06), seg=4)
    for k in range(4):
        a = pi / 4 + k * pi / 2
        c, s = math.cos(a), math.sin(a)
        m.cyl('body', 'joint', 0.018, 0.018, (0.08 * c, 0.08 * s, 0.2), (0.2 * c, 0.2 * s, 0.24), seg=4)   # the arms
        m.cyl('rotor_%d' % k, 'plate', 0.085, 0.085, (0.2 * c, 0.2 * s, 0.235), (0.2 * c, 0.2 * s, 0.25), seg=10)   # the duct
        m.box('rotor_%d' % k, 'blur', (0.15, 0.025, 0.004), (0.2 * c, 0.2 * s, 0.252))                 # the blade, a blur when it spins
    m.attach_pt('mouth', 'body', (0.24, 0, 0.06))
    out(m, bevel=0.0)

    def fly(t, tilt=0.0):
        p = {'body': R(y=tilt, d=(0, 0, 0.03 * sin01(t)), x=0.06 * sin01(t * 2 + 0.3))}
        for k in range(4):
            p['rotor_%d' % k] = R(z=(1 if k % 2 else -1) * 2 * pi * 6 * t)
        return p

    def attack(t):                                    # it darts its prongs into you
        p = fly(t, 0.35)
        p['body'] = R(y=0.35, d=(0.25 * math.sin(pi * t), 0, 0))
        return p

    clips(m, [('idle', 20, 30, True, fly), ('run', 20, 30, True, lambda t: fly(t, 0.3)), ('attack', 9, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'body': R(x=0.5 * (1 - t), y=-0.3 * (1 - t))})])


# ------------------------------------------------------------------ Auditor: never where you last saw it
def auditor():
    m = Model('auditor')
    m.bone('body', None, (0, 0, 1.0))
    m.bone('chest', 'body', (0, 0, 1.35))
    m.bone('head', 'chest', (0.02, 0, 1.78))
    m.bone('arm_r', 'chest', (0.0, -0.26, 1.62))
    m.bone('fore_r', 'arm_r', (0.18, -0.3, 1.25))
    m.bone('arm_l', 'chest', (0.0, 0.26, 1.62))
    m.bone('fore_l', 'arm_l', (0.1, 0.3, 1.22))
    mats10(m)
    m.box('body', 'joint', (0.26, 0.3, 0.22), (0, 0, 1.0), taper=(0.9, 0.9))                      # the pelvis
    m.box('chest', 'plate', (0.3, 0.46, 0.55), (0, 0, 1.42), taper=(0.75, 1.0))                     # a narrow torso, wide at the shoulders
    m.box('chest', 'gold', (0.32, 0.12, 0.42), (0.02, 0, 1.44))                                     # its gold lapel stripe
    for sy in (-1, 1):
        m.sph('chest', 'plate', 0.09, (0, sy * 0.26, 1.64), seg=8)
    m.cyl('head', 'joint', 0.05, 0.05, (0, 0, 1.68), (0, 0, 1.78), seg=6)
    m.sph('head', 'plate', 0.13, (0.02, 0, 1.88), scale=(1.0, 0.85, 1.25), seg=10)                 # an egg of a head
    m.box('head', 'eye', (0.03, 0.18, 0.035), (0.14, 0, 1.9))                                       # the red visor line
    m.box('head', 'gold', (0.2, 0.2, 0.02), (0.01, 0, 2.03))                                        # a gold cap ring
    m.cyl('arm_r', 'plate', 0.055, 0.05, (0.0, -0.26, 1.62), (0.18, -0.3, 1.25), seg=6)
    m.cyl('fore_r', 'gold', 0.05, 0.06, (0.18, -0.3, 1.25), (0.5, -0.3, 1.25), seg=8)               # the beam emitter, forearm and all
    m.sph('fore_r', 'eye', 0.045, (0.52, -0.3, 1.25), seg=6)
    m.cyl('arm_l', 'plate', 0.055, 0.05, (0.0, 0.26, 1.62), (0.1, 0.3, 1.22), seg=6)
    m.cyl('fore_l', 'plate', 0.045, 0.04, (0.1, 0.3, 1.22), (0.32, 0.3, 1.05), seg=6)
    m.box('fore_l', 'joint', (0.22, 0.03, 0.3), (0.36, 0.3, 1.08), rot=(0, 0.4, 0))                 # the tablet: its findings
    m.box('fore_l', 'eye', (0.18, 0.032, 0.05), (0.37, 0.3, 1.16), rot=(0, 0.4, 0))
    gp = biped(m, 0.11, 0.95, 0.06, 0.13, r=(0.06, 0.045))
    m.attach_pt('mouth', 'fore_r', (0.56, -0.3, 1.25))
    out(m, bevel=0.0)

    def idle(t):
        return {'chest': R(z=0.08 * sin01(t * 0.5)), 'head': R(z=0.25 * sin01(t * 0.5 + 0.2)), 'fore_l': R(y=0.05 * sin01(t))}

    def windup(t):                                    # the emitter up and level, the head down the line
        return {'arm_r': R(y=-0.55 * t, z=0.25 * t), 'fore_r': R(y=-0.2 * t), 'chest': R(z=0.15 * t), 'head': R(y=0.1 * t)}

    def attack(t):
        k = 1.0 - t
        return {'arm_r': R(y=-0.55 * k + 0.15 * (1 - k), z=0.25 * k), 'fore_r': R(y=-0.2 * k), 'chest': R(y=-0.12 * math.sin(pi * t))}

    def special(t):                                   # the blink: it folds in on itself
        k = math.sin(pi * t)
        return {'chest': R(y=0.3 * k), 'arm_r': R(x=-0.6 * k), 'arm_l': R(x=0.6 * k), 'body': R(d=(0, 0, -0.15 * k))}

    def stand(t):
        p = idle(t)
        p.update(walk(gp, 0.0, 0.0))
        return p

    clips(m, [('idle', 60, 30, True, stand), ('run', 60, 30, True, stand), ('windup', 27, 30, False, windup), ('attack', 12, 30, False, attack),
              ('special', 10, 30, False, special), ('hit', 5, 30, False, lambda t: {'chest': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Middle Manager: makes the rest worse
def middle_manager():
    m = Model('middle_manager')
    m.bone('body', None, (0, 0, 0.95))
    m.bone('head', 'body', (0.0, 0, 1.45))
    m.bone('arm_r', 'body', (0.05, -0.42, 1.2))
    m.bone('arm_l', 'body', (0.05, 0.42, 1.2))
    m.bone('dish', 'head', (-0.05, 0, 1.75))
    mats10(m)
    m.mat('suit', lin('#3A4256'), rough=0.45, coat=0.2)
    m.sph('body', 'plate', 0.48, (0, 0, 1.0), scale=(0.95, 1.0, 1.05), seg=14)                    # a round body: it has lunched
    m.sph('body', 'suit', 0.49, (-0.04, 0, 0.98), scale=(0.92, 1.01, 1.0), seg=14)                  # its jacket, open at the front
    m.box('body', 'plate', (0.2, 0.3, 0.6), (0.4, 0, 1.06), taper=(0.6, 1.0))                       # the shirt front
    m.box('body', 'gold', (0.06, 0.08, 0.5), (0.49, 0, 1.02), taper=(0.4, 1.0))                     # the gold tie
    m.sph('head', 'plate', 0.2, (0.02, 0, 1.6), scale=(1.0, 1.1, 0.8), seg=10)
    m.box('head', 'eye', (0.04, 0.24, 0.05), (0.2, 0, 1.62))                                        # its red visor
    m.cyl('dish', 'gold', 0.025, 0.025, (-0.05, 0, 1.72), (-0.08, 0, 2.0), seg=5)                   # the aura's antenna
    m.cyl('dish', 'eye', 0.13, 0.02, (-0.08, 0, 2.0), (-0.12, 0, 2.08), seg=10)                     # a dish that glows while it works
    for sy, sn in ((1, 'l'), (-1, 'r')):
        m.cyl('arm_' + sn, 'suit', 0.09, 0.08, (0.05, sy * 0.42, 1.2), (0.25, sy * 0.5, 0.85), seg=7)
        m.sph('arm_' + sn, 'plate', 0.08, (0.27, sy * 0.5, 0.82), seg=7)
    m.cyl('arm_r', 'gold', 0.05, 0.14, (0.3, -0.5, 0.85), (0.62, -0.5, 0.95), seg=10)               # the megaphone
    gp = biped(m, 0.18, 0.62, 0.05, 0.2, r=(0.09, 0.07), mats=('suit', 'joint'))
    m.attach_pt('mouth', 'arm_r', (0.62, -0.5, 0.95))
    out(m, bevel=0.0)

    def idle(t):                                      # it points the megaphone at its staff
        return {'arm_r': R(y=-0.35 + 0.1 * sin01(t), z=0.3 * sin01(t * 0.5)), 'head': R(z=0.2 * sin01(t * 0.5)), 'dish': R(z=2 * pi * t)}

    def run(t):
        p = walk(gp, t, 0.4)
        p['body'] = R(x=0.08 * sin01(t), d=(0, 0, 0.04 * abs(cos01(t))))
        p['arm_r'] = R(y=-0.35)
        p['dish'] = R(z=2 * pi * t)
        return p

    clips(m, [('idle', 40, 30, True, idle), ('run', 18, 30, True, run), ('hit', 6, 30, False, lambda t: {'body': R(y=-0.25 * (1 - t))})])


# ------------------------------------------------------------------ Legal: its dome keeps everything out
def legal():
    m = Model('legal')
    m.bone('body', None, (0, 0, 0.7))
    m.bone('arm_r', 'body', (0.05, -0.38, 0.95))
    m.bone('crown', 'body', (-0.05, 0, 1.25))
    mats10(m)
    m.box('body', 'plate', (0.6, 0.62, 0.62), (0, 0, 0.82), taper=(0.85, 0.9))                     # a squat block
    m.box('body', 'gold', (0.62, 0.64, 0.08), (0, 0, 0.62))                                         # its gold belt
    m.box('body', 'eye', (0.04, 0.36, 0.06), (0.31, 0, 1.0))                                        # a red visor slot
    m.cyl('crown', 'gold', 0.2, 0.26, (-0.05, 0, 1.13), (-0.05, 0, 1.26), seg=12)                   # the dome projector on its back
    for k in range(6):
        a = k * pi / 3
        m.sph('crown', 'eye', 0.035, (-0.05 + 0.22 * math.cos(a), 0.22 * math.sin(a), 1.27), seg=5)
    m.sph('crown', 'eye', 0.08, (-0.05, 0, 1.3), scale=(1, 1, 0.5), seg=8)
    m.cyl('arm_r', 'joint', 0.06, 0.06, (0.05, -0.38, 0.95), (0.2, -0.42, 0.62), seg=6)
    m.box('arm_r', 'gold', (0.5, 0.12, 0.38), (0.26, -0.44, 0.42))                                  # the briefcase
    m.box('arm_r', 'joint', (0.12, 0.13, 0.06), (0.26, -0.44, 0.63))
    gp = biped(m, 0.2, 0.55, 0.05, 0.24, r=(0.1, 0.08))
    m.attach_pt('mouth', 'arm_r', (0.5, -0.44, 0.42))
    out(m, bevel=0.0)

    def run(t):
        p = walk(gp, t, 0.35)
        p['body'] = R(x=0.06 * sin01(t), d=(0, 0, 0.03 * abs(cos01(t))))
        p['arm_r'] = R(y=0.15 * sin01(t))
        return p

    def attack(t):                                    # the briefcase, swung
        k = math.sin(pi * min(1.0, t * 1.3))
        return {'arm_r': R(y=-1.2 * k, z=0.5 * k), 'body': R(z=-0.3 * k)}

    clips(m, [('idle', 48, 30, True, lambda t: {'crown': R(z=2 * pi * t), 'body': R(d=(0, 0, 0.015 * sin01(t)))}), ('run', 20, 30, True, run),
              ('attack', 12, 30, False, attack), ('hit', 5, 30, False, lambda t: {'body': R(y=-0.2 * (1 - t))})])


# ------------------------------------------------------------------ HR Mech (and the Vice President of People): takes a player out of the fight
def hr_mech():
    m = Model('hr_mech')
    m.bone('body', None, (0, 0, 1.6))
    m.bone('torso', 'body', (0, 0, 2.0))
    m.bone('arm_r', 'torso', (0.1, -0.95, 2.55))
    m.bone('claw_r', 'arm_r', (0.95, -1.15, 1.75))
    m.bone('jaw_r', 'claw_r', (1.45, -1.15, 1.6))
    m.bone('pod', 'torso', (-0.15, 0.85, 2.85))
    m.bone('arm_l', 'torso', (0.1, 0.85, 2.35))
    mats10(m)
    m.box('body', 'joint', (0.8, 0.9, 0.5), (0, 0, 1.6), taper=(0.9, 0.9))                         # the hips
    m.box('torso', 'plate', (1.3, 1.5, 1.1), (0.05, 0, 2.45), taper=(0.8, 0.85))                    # the cab
    m.box('torso', 'gold', (1.32, 1.52, 0.12), (0.05, 0, 2.05))
    m.box('torso', 'eye', (0.05, 0.8, 0.12), (0.71, 0, 2.7))                                        # its sensor bar
    m.box('torso', 'gold', (0.3, 0.7, 0.25), (-0.55, 0, 2.95))                                      # an HR badge of a backpack
    m.cyl('arm_r', 'plate', 0.24, 0.2, (0.1, -0.95, 2.55), (0.95, -1.15, 1.75), seg=10)             # the claw arm
    m.sph('arm_r', 'joint', 0.28, (0.1, -0.95, 2.55), seg=10)
    m.cyl('claw_r', 'gold', 0.22, 0.26, (0.95, -1.15, 1.75), (1.4, -1.15, 1.6), seg=10)
    for sz in (1, -1):                                                                             # the claw's two fingers above, one below
        m.box('claw_r', 'plate', (0.7, 0.14, 0.12), (1.75, -1.15 + sz * 0.16, 1.72), rot=(0, -0.15, 0), taper=(0.6, 0.8))
    m.box('jaw_r', 'plate', (0.7, 0.18, 0.12), (1.75, -1.15, 1.42), rot=(0, 0.15, 0), taper=(0.6, 0.8))
    m.box('pod', 'plate', (0.8, 0.6, 0.5), (-0.15, 0.95, 2.95))                                     # the missile pod on its shoulder
    for k in range(4):                                                                             # its four tubes
        y, z = 0.82 + 0.26 * (k % 2), 2.88 + 0.16 * (k // 2)
        m.cyl('pod', 'eye', 0.07, 0.07, (0.22, y, z), (0.26, y, z), seg=6)
    m.cyl('arm_l', 'plate', 0.16, 0.14, (0.1, 0.85, 2.35), (0.55, 1.0, 1.6), seg=8)                 # a small arm on the left
    m.sph('arm_l', 'gold', 0.18, (0.58, 1.0, 1.55), seg=8)
    gp = biped(m, 0.42, 1.55, -0.35, 0.55, r=(0.22, 0.18))
    for sy in (-1, 1):                                                                             # broad feet
        m.box('l0b' if sy > 0 else 'r0b', 'gold', (0.7, 0.4, 0.18), (0.1, sy * 0.55, 0.09))
    m.attach_pt('mouth', 'pod', (0.3, 0.95, 3.0))
    out(m, bevel=0.0)

    def run(t):                                       # a heavy stomp
        p = walk(gp, t, 0.3)
        p['body'] = R(x=0.05 * sin01(t), d=(0, 0, 0.06 * abs(cos01(t))))
        p['torso'] = R(z=0.06 * sin01(t))
        return p

    def windup(t):                                    # the claw drawn back, open
        return {'arm_r': R(y=-0.6 * t, z=0.4 * t), 'jaw_r': R(y=0.7 * t), 'torso': R(z=0.25 * t)}

    def attack(t):                                    # and in, shut
        k = math.sin(pi * min(1.0, t * 1.2))
        return {'arm_r': R(y=0.35 * k, z=-0.3 * k), 'jaw_r': R(y=-0.1 * k), 'torso': R(z=-0.2 * k), 'body': R(d=(0.2 * k, 0, 0))}

    def special(t):                                   # the pod fires: a kick back
        k = math.exp(-6 * t) * math.sin(pi * min(1.0, t * 4))
        return {'pod': R(y=-0.35 * k, d=(-0.15 * k, 0, 0)), 'torso': R(y=-0.08 * k)}

    clips(m, [('idle', 54, 30, True, lambda t: {'torso': R(z=0.05 * sin01(t * 0.5)), 'jaw_r': R(y=0.1 * sin01(t)), 'body': R(d=(0, 0, 0.02 * sin01(t)))}),
              ('run', 30, 30, True, run), ('windup', 21, 30, False, windup), ('attack', 14, 30, False, attack), ('special', 16, 30, False, special),
              ('hit', 6, 30, False, lambda t: {'torso': R(y=-0.12 * (1 - t))})])


# ------------------------------------------------------------------ a director's pod: open only while its quadrant is lit
def director_pod():
    m = Model('director_pod')
    m.bone('base', None, (0, 0, 0))
    m.bone('shell', 'base', (0, 0, 0.6))
    m.bone('hatch', 'shell', (0.9, 0, 1.2))
    mats10(m)
    m.mat('leather', lin('#3A1E1A'), rough=0.5, coat=0.3)
    m.cyl('base', 'gold', 1.55, 1.6, (0, 0, 0), (0, 0, 0.3), seg=20)                               # the plinth
    m.sph('shell', 'plate', 1.4, (0, 0, 1.2), scale=(1.0, 1.0, 1.0), seg=18)                      # an egg of armour
    for k in range(6):                                                                             # its seams, gold
        a = k * pi / 3
        m.box('shell', 'gold', (0.06, 0.06, 2.4), (1.38 * math.cos(a), 1.38 * math.sin(a), 1.25), rot=(0, 0, a))
    m.box('hatch', 'joint', (0.5, 1.4, 0.9), (1.2, 0, 1.35), taper=(0.9, 0.85))                     # the window bay in front
    m.box('hatch', 'eye', (0.06, 1.2, 0.5), (1.45, 0, 1.4))                                         # its window: red, the director behind it
    m.box('shell', 'leather', (0.4, 0.8, 0.7), (0.2, 0, 1.0))                                       # the director's chair inside
    m.sph('shell', 'joint', 0.2, (0.5, 0, 1.55), seg=8)                                             # the director
    m.cyl('shell', 'gold', 0.05, 0.05, (-0.2, 0, 2.55), (-0.2, 0, 3.1), seg=5)                      # its antenna, and a name plate on it
    m.box('shell', 'gold', (0.06, 0.5, 0.18), (-0.2, 0, 3.15))
    out(m, bevel=0.0)

    def attack(t):                                    # the window slit opens and it objects
        k = math.sin(pi * min(1.0, t * 1.5))
        return {'hatch': R(d=(0.1 * k, 0, 0.05 * k)), 'shell': R(y=-0.04 * k)}

    clips(m, [('idle', 60, 30, True, lambda t: {'shell': R(z=0.03 * sin01(t * 0.5), d=(0, 0, 0.02 * sin01(t)))}), ('run', 60, 30, True, lambda t: {}),
              ('windup', 18, 30, False, lambda t: {'hatch': R(d=(0.08 * t, 0, 0))}), ('attack', 12, 30, False, attack),
              ('hit', 5, 30, False, lambda t: {'shell': R(y=-0.06 * (1 - t))})])


# ------------------------------------------------------------------ the Board: the logo over the table, in session
def the_board():
    m = Model('the_board')
    m.bone('base', None, (0, 0, 0))
    m.bone('logo', 'base', (0, 0, 2.6))
    m.mat('holo', lin(GOLD), rough=0.2, glow=4.0, flags=TWO_SIDED)
    m.mat('core', lin('#FFE6A0'), rough=0.2, glow=8.0)
    m.cyl('base', 'holo', 0.35, 0.45, (0, 0, 0.0), (0, 0, 0.12), seg=12)                          # the projector in the table
    for k in range(24):                                                                            # a ring of light
        a = k * 2 * pi / 24
        m.box('logo', 'holo', (0.36, 0.07, 0.12), (1.5 * math.cos(a), 1.5 * math.sin(a), 2.6), rot=(0, 0, a + pi / 2))
    m.sph('logo', 'core', 0.55, (0, 0, 2.45), scale=(1.0, 1.0, 0.5), seg=12)                       # the rising sun of Brightacre
    for k in range(7):                                                                             # and its rays, fanned upward
        th = k * pi / 6
        m.box('logo', 'holo', (0.08, 0.08, 0.8), (0, 0.95 * math.cos(th), 2.45 + 0.95 * math.sin(th)), rot=(th - pi / 2, 0, 0))
    out(m, bevel=0.0)
    clips(m, [('idle', 120, 30, True, lambda t: {'logo': R(z=2 * pi * t, d=(0, 0, 0.08 * sin01(t * 2)))}), ('run', 120, 30, True, lambda t: {'logo': R(z=2 * pi * t)}),
              ('hit', 5, 30, False, lambda t: {'logo': R(d=(0, 0, -0.1 * (1 - t)))})])


# ------------------------------------------------------------------ Executive Decision: the Chairman's escape craft
def executive_decision():
    m = Model('executive_decision')
    m.bone('body', None, (0, 0, 0.9))
    m.bone('nose', 'body', (1.9, 0, 0.75))
    for k, (fx, fy) in enumerate(((1.1, 1.5), (1.1, -1.5), (-1.3, 1.6), (-1.3, -1.6))):
        m.bone('fan_%d' % k, 'body', (fx, fy, 1.0))
    m.bone('rack', 'body', (-0.2, 0, 1.4))
    mats10(m)
    m.mat('canopy', lin('#FF2E5A'), rough=0.05, coat=1.0, glow=3.0, flags=FACTION_GLOW)
    m.mat('blur', lin('#B8BEC8'), rough=0.5, flags=TWO_SIDED)
    m.sph('body', 'plate', 1.0, (0, 0, 0.95), scale=(2.3, 0.95, 0.6), seg=18)                      # a teardrop of white enamel
    m.sph('body', 'gold', 1.0, (-0.25, 0, 0.92), scale=(2.0, 0.97, 0.18), seg=16)                   # the gold waist line
    m.sph('body', 'canopy', 0.7, (0.95, 0, 1.3), scale=(1.4, 0.8, 0.45), seg=14)                    # the Chairman's canopy, lit red
    m.cyl('body', 'plate', 0.35, 0.05, (-2.0, 0, 1.0), (-2.9, 0, 1.15), seg=10)                     # the tail
    m.box('body', 'gold', (0.8, 0.06, 0.7), (-2.4, 0, 1.45), rot=(0, 0.35, 0), taper=(0.5, 1.0))    # its fin
    for k, (fx, fy) in enumerate(((1.1, 1.5), (1.1, -1.5), (-1.3, 1.6), (-1.3, -1.6))):
        m.cyl('body', 'joint', 0.1, 0.1, (fx * 0.6, fy * 0.4, 0.95), (fx, fy, 1.0), seg=6)        # the pylons
        m.cyl('body', 'plate', 0.55, 0.55, (fx, fy, 0.82), (fx, fy, 1.18), seg=16)                  # the ducts
        m.cyl('body', 'eye', 0.42, 0.42, (fx, fy, 0.8), (fx, fy, 0.82), seg=14)                     # their thrust, glowing under
        m.box('fan_%d' % k, 'blur', (0.95, 0.12, 0.02), (fx, fy, 1.05))
    m.cyl('nose', 'gold', 0.12, 0.18, (1.9, 0, 0.7), (2.4, 0, 0.6), seg=10)                         # Severance, under the nose
    m.sph('nose', 'eye', 0.1, (2.42, 0, 0.6), seg=8)
    for sy in (-1, 1):                                                                             # Downsizing: missile racks on stub wings
        m.box('rack', 'joint', (1.2, 0.5, 0.25), (-0.2, sy * 1.05, 1.35))
        for k in range(3):
            m.cyl('rack', 'eye', 0.06, 0.06, (0.35, sy * (0.9 + 0.15 * k), 1.35), (0.45, sy * (0.9 + 0.15 * k), 1.35), seg=6)
    m.attach_pt('mouth', 'nose', (2.5, 0, 0.6))
    out(m, bevel=0.0)

    def hover(t, tilt=0.0):
        p = {'body': R(y=tilt, x=0.05 * sin01(t), d=(0, 0, 0.12 * sin01(t)))}
        for k in range(4):
            p['fan_%d' % k] = R(z=(1 if k % 2 else -1) * 2 * pi * 4 * t)
        return p

    def windup(t):                                    # it levels its nose at you
        p = hover(t)
        p['body'] = R(y=0.12 * t)
        p['nose'] = R(y=0.15 * t)
        return p

    def special(t):                                   # the racks fire: a shudder
        p = hover(t)
        k = math.exp(-5 * t) * math.sin(pi * min(1.0, t * 5))
        p['rack'] = R(d=(-0.15 * k, 0, 0))
        p['body'] = R(y=-0.06 * k)
        return p

    clips(m, [('idle', 60, 30, True, hover), ('run', 60, 30, True, lambda t: hover(t, 0.12)), ('windup', 30, 30, False, windup),
              ('attack', 12, 30, False, lambda t: hover(t, 0.12 * (1 - t))), ('special', 16, 30, False, special),
              ('hit', 6, 30, False, lambda t: {'body': R(x=0.15 * (1 - t))})])


# ------------------------------------------------------------------ the tower's props
def props():
    MATS = dict(marble=(lin(MARBLE), dict(rough=0.12, coat=0.9)), marble2=(lin(MARBLE2), dict(rough=0.2, coat=0.7)), gold=(lin(GOLD), dict(rough=0.25, coat=0.6)),
                white=(lin(WHITE), dict(rough=0.3, coat=0.5)), dark=(lin('#30343E'), dict(rough=0.4, coat=0.3)), black=(lin(BLACK), dict(rough=0.35, coat=0.6)),
                wood=(lin(WOOD), dict(rough=0.35, coat=0.6)), carpet=(lin(CARPET), dict(rough=0.9)), leaf=(lin('#2E6A3A'), dict(rough=0.55)),
                leaf2=(lin('#4A8A3E'), dict(rough=0.55)), soil=(lin('#3A2A1E'), dict(rough=0.9)), glass=(lin(GLASS), dict(rough=0.04, coat=1.0)),
                earth=(lin(EARTH), dict(rough=0.2, glow=1.2)), red=(lin(RED), dict(rough=0.2, glow=8.0)), screen=(lin('#5AB8FF'), dict(rough=0.2, glow=2.0)),
                led=(lin('#5AFFB0'), dict(rough=0.2, glow=5.0)), lamp=(lin('#FFF4D8'), dict(rough=0.2, glow=7.0)), steel=(lin('#9AA0AA'), dict(rough=0.3, coat=0.4)),
                void=(lin('#050608'), dict(rough=1.0)), water=(lin('#8ACCFF'), dict(rough=0.05, coat=1.0)))
    USE = {'w10_column': 'marble marble2 gold', 'w10_column_s': 'marble marble2 gold leaf leaf2 soil','w10_desk': 'white dark black screen',
           'w10_desk_row': 'white dark black screen gold', 'w10_chair': 'black dark', 'w10_plant': 'white leaf leaf2 soil', 'w10_planter': 'marble2 leaf leaf2 soil',
           'w10_reception': 'marble gold white screen', 'w10_logo': 'gold marble2', 'w10_gate': 'steel gold red dark', 'w10_laser_post': 'steel dark red',
           'w10_turret': 'white gold dark red', 'w10_window': 'glass gold earth', 'w10_mullion': 'white gold', 'w10_wall': 'white gold marble2',
           'w10_wall_low': 'white gold', 'w10_rack': 'black dark led', 'w10_duct': 'void steel dark', 'w10_lamp': 'steel lamp gold',
           'w10_cooler': 'white water dark', 'w10_sofa': 'black gold dark', 'w10_bar': 'wood gold marble', 'w10_table': 'wood gold black screen',
           'w10_tree': 'marble2 leaf leaf2 soil wood', 'w10_safe': 'steel gold dark red', 'w10_alcove': 'marble marble2 gold', 'w10_screen': 'black screen gold'}
    rr = random.Random(1010)

    def P(name):
        m = Model(name)
        m.bone('root')
        for k in USE[name].split():
            col, kw = MATS[k]
            m.mat(k, col, **kw)
        return m

    def column(m, h):
        m.cyl('root', 'marble2', 0.75, 0.75, (0, 0, 0), (0, 0, 0.3), seg=16)                       # a plinth
        m.cyl('root', 'marble', 0.55, 0.5, (0, 0, 0.3), (0, 0, h - 0.3), seg=16)
        for k in range(8):                                                                         # fluting
            a = k * pi / 4
            m.box('root', 'marble2', (0.05, 0.05, h - 0.7), (0.53 * math.cos(a), 0.53 * math.sin(a), h / 2), rot=(0, 0, a))
        m.cyl('root', 'gold', 0.7, 0.7, (0, 0, h - 0.3), (0, 0, h), seg=16)

    m = P('w10_column')                              # a marble column to the ceiling, r 0.6, 6 m: the far side only
    column(m, 6.0)
    out(m, bevel=0.0)
    m = P('w10_column_s')                            # the near side's: a short marble drum with a planting on it, 1.3 m
    m.cyl('root', 'marble2', 0.75, 0.75, (0, 0, 0), (0, 0, 0.3), seg=16)
    m.cyl('root', 'marble', 0.6, 0.6, (0, 0, 0.3), (0, 0, 1.0), seg=16)
    m.cyl('root', 'gold', 0.65, 0.65, (0, 0, 1.0), (0, 0, 1.08), seg=16)
    m.cyl('root', 'soil', 0.55, 0.55, (0, 0, 1.08), (0, 0, 1.1), seg=12)
    for k in range(7):
        a = k * 0.9
        m.blob('root', 'leaf' if k % 2 else 'leaf2', 0.25, (0.25 * math.cos(a), 0.25 * math.sin(a), 1.3), scale=(1.2, 1.0, 0.6), rough=0.3, sub=1, seed=1.0 + k)
    out(m, bevel=0.0)

    def desk(m, x, y, yaw=0.0):
        c, s = math.cos(yaw), math.sin(yaw)
        P2 = lambda dx, dy, z: (x + dx * c - dy * s, y + dx * s + dy * c, z)
        m.box('root', 'white', (1.6, 0.8, 0.06), P2(0, 0, 0.74), rot=(0, 0, yaw))
        for dx in (-0.75, 0.75):
            m.box('root', 'dark', (0.06, 0.7, 0.72), P2(dx, 0, 0.36), rot=(0, 0, yaw))
        m.box('root', 'black', (0.6, 0.04, 0.38), P2(0, 0.22, 1.02), rot=(0, 0, yaw))             # the monitor
        m.box('root', 'screen', (0.54, 0.045, 0.32), P2(0, 0.2, 1.02), rot=(0, 0, yaw))
        m.box('root', 'dark', (0.06, 0.06, 0.2), P2(0, 0.24, 0.84), rot=(0, 0, yaw))

    m = P('w10_desk')                                # an office desk, 1.6 by 0.8, 0.75 m (a low blocker)
    desk(m, 0, 0)
    out(m, bevel=0.01)
    m = P('w10_desk_row')                            # three desks in a row with a gold-topped partition behind, 4.8 by 1.7, 1.2 m (low)
    for k in range(3):
        desk(m, -1.6 + 1.6 * k, -0.4)
    m.box('root', 'white', (4.8, 0.08, 1.15), (0, 0.45, 0.58))
    m.box('root', 'gold', (4.82, 0.1, 0.05), (0, 0.45, 1.17))
    for k in range(3):
        desk(m, -1.6 + 1.6 * k, 1.3, pi)
    out(m, bevel=0.01)
    m = P('w10_chair')                               # an office chair: no blocker
    m.cyl('root', 'dark', 0.05, 0.05, (0, 0, 0.1), (0, 0, 0.45), seg=6)
    for k in range(5):
        a = k * 2 * pi / 5
        m.box('root', 'dark', (0.32, 0.05, 0.04), (0.15 * math.cos(a), 0.15 * math.sin(a), 0.06), rot=(0, 0, a))
    m.box('root', 'black', (0.5, 0.5, 0.1), (0, 0, 0.5))
    m.box('root', 'black', (0.08, 0.46, 0.55), (-0.24, 0, 0.82), rot=(0, -0.1, 0))
    out(m, bevel=0.01)

    def leaves(m, n, z0, z1, rad, seed):
        for k in range(n):
            a = rr.uniform(0, 2 * pi)
            r_ = rad * rr.uniform(0.3, 1.0)
            m.blob('root', 'leaf' if k % 2 else 'leaf2', rr.uniform(0.18, 0.3), (r_ * math.cos(a), r_ * math.sin(a), rr.uniform(z0, z1)),
                   scale=(1.3, 0.9, 0.7), rough=0.35, sub=1, seed=seed + k)

    m = P('w10_plant')                               # a potted plant, r 0.45, 1.5 m
    m.cyl('root', 'white', 0.32, 0.42, (0, 0, 0), (0, 0, 0.55), seg=12)
    m.cyl('root', 'soil', 0.4, 0.4, (0, 0, 0.55), (0, 0, 0.57), seg=12)
    leaves(m, 12, 0.7, 1.5, 0.45, 10.0)
    out(m, bevel=0.0)
    m = P('w10_planter')                             # a long marble planter, 3 by 0.8, 0.9 m (low)
    m.box('root', 'marble2', (3.0, 0.8, 0.6), (0, 0, 0.3))
    m.box('root', 'soil', (2.85, 0.65, 0.04), (0, 0, 0.6))
    for k in range(9):
        m.blob('root', 'leaf' if k % 2 else 'leaf2', 0.28, (-1.3 + 0.33 * k, rr.uniform(-0.2, 0.2), 0.78), scale=(1.2, 1.0, 0.7), rough=0.35, sub=1, seed=30.0 + k)
    out(m, bevel=0.0)
    m = P('w10_reception')                           # the round reception desk, r 2.5, 1.15 m: marble, a gold top, the logo on its face
    for k in range(20):
        a = k * 2 * pi / 20
        m.box('root', 'marble', (0.82, 0.5, 1.1), (2.25 * math.cos(a), 2.25 * math.sin(a), 0.55), rot=(0, 0, a + pi / 2))
        m.box('root', 'gold', (0.84, 0.56, 0.06), (2.25 * math.cos(a), 2.25 * math.sin(a), 1.13), rot=(0, 0, a + pi / 2))
    m.cyl('root', 'marble', 2.0, 2.0, (0, 0, 0), (0, 0, 0.3), seg=24)
    for k in range(3):
        a = k * 2 * pi / 3 + 0.4
        m.box('root', 'screen', (0.5, 0.04, 0.32), (1.75 * math.cos(a), 1.75 * math.sin(a), 1.3), rot=(0, 0, a + pi / 2))
    out(m, bevel=0.01)
    m = P('w10_logo')                                # the Brightacre sun, inlaid in the floor, r 2.4: flat
    m.cyl('root', 'gold', 2.4, 2.4, (0, 0, 0), (0, 0, 0.012), seg=32)
    m.cyl('root', 'marble2', 2.15, 2.15, (0, 0, 0.012), (0, 0, 0.016), seg=32)
    m.sph('root', 'gold', 0.9, (0, -0.3, 0.016), scale=(1.0, 1.0, 0.01), seg=16)
    for k in range(9):
        a = pi * k / 8
        m.box('root', 'gold', (0.12, 0.9, 0.006), (1.45 * math.cos(a), -0.3 + 1.45 * math.sin(a), 0.02), rot=(0, 0, a - pi / 2))
    out(m, bevel=0.0, ground=False)
    m = P('w10_gate')                                # a security gate post, 0.4 by 1.2, 1.1 m: laser grids run between them
    m.box('root', 'steel', (0.35, 1.2, 1.05), (0, 0, 0.53))
    m.box('root', 'gold', (0.37, 1.22, 0.05), (0, 0, 1.06))
    m.box('root', 'red', (0.37, 0.06, 0.8), (0, 0.4, 0.55))
    m.box('root', 'dark', (0.37, 0.3, 0.1), (0, -0.3, 0.9))
    out(m, bevel=0.01)
    m = P('w10_laser_post')                          # a laser emitter post, 0.3 m square, 1.4 m
    m.box('root', 'steel', (0.3, 0.3, 1.35), (0, 0, 0.68))
    m.box('root', 'dark', (0.34, 0.34, 0.08), (0, 0, 1.38))
    for z in (0.3, 0.65, 1.0, 1.3):
        for sx in (-1, 1):
            m.sph('root', 'red', 0.04, (0.16 * sx, 0, z), seg=5)
    out(m, bevel=0.01)
    m = P('w10_turret')                              # a floor turret: a dome on a post, r 0.6, 1.35 m; a ring of red lenses, no one barrel
    m.cyl('root', 'dark', 0.6, 0.5, (0, 0, 0), (0, 0, 0.3), seg=16)
    m.cyl('root', 'white', 0.35, 0.3, (0, 0, 0.3), (0, 0, 0.85), seg=14)
    m.cyl('root', 'gold', 0.45, 0.45, (0, 0, 0.85), (0, 0, 0.93), seg=16)
    m.sph('root', 'white', 0.45, (0, 0, 0.95), scale=(1.0, 1.0, 0.75), seg=16)
    for k in range(8):
        a = k * pi / 4
        m.sph('root', 'red', 0.055, (0.42 * math.cos(a), 0.42 * math.sin(a), 1.08), seg=6)
        m.cyl('root', 'dark', 0.035, 0.035, (0.38 * math.cos(a), 0.38 * math.sin(a), 1.05), (0.55 * math.cos(a), 0.55 * math.sin(a), 1.08), seg=5)
    out(m, bevel=0.0)
    m = P('w10_window')                              # a pane of the tower's glass, 3.6 wide, 4.5 m: night outside and the earth's light in it
    m.box('root', 'glass', (3.6, 0.12, 4.4), (0, 0, 2.3))
    m.box('root', 'gold', (3.7, 0.2, 0.12), (0, 0, 0.06))
    m.box('root', 'gold', (3.7, 0.2, 0.12), (0, 0, 4.5))
    m.box('root', 'earth', (3.4, 0.13, 0.05), (0, 0, 1.1 + 0.6 * rr.random()))                      # a band of the earth's light on the glass
    out(m, bevel=0.0)
    m = P('w10_mullion')                             # the white frame between panes, 0.6 by 0.5, 4.6 m
    m.box('root', 'white', (0.6, 0.5, 4.6), (0, 0, 2.3))
    m.box('root', 'gold', (0.64, 0.54, 0.1), (0, 0, 4.6))
    m.box('root', 'gold', (0.08, 0.52, 4.5), (0, 0, 2.3))
    out(m, bevel=0.01)
    m = P('w10_wall')                                # an office wall, 4 by 0.4, 3 m: white panels, a gold rail, a marble skirting
    m.box('root', 'white', (4.0, 0.4, 3.0), (0, 0, 1.5))
    m.box('root', 'gold', (4.02, 0.44, 0.08), (0, 0, 1.0))
    m.box('root', 'marble2', (4.02, 0.44, 0.2), (0, 0, 0.1))
    out(m, bevel=0.01)
    m = P('w10_wall_low')                            # the near side's partition, 4 by 0.3, 1.1 m
    m.box('root', 'white', (4.0, 0.3, 1.05), (0, 0, 0.53))
    m.box('root', 'gold', (4.02, 0.34, 0.06), (0, 0, 1.08))
    out(m, bevel=0.01)
    m = P('w10_rack')                                # a server rack, 1.0 by 0.9, 2.2 m: black, its lights blue-green
    m.box('root', 'black', (1.0, 0.9, 2.2), (0, 0, 1.1))
    for k in range(10):
        m.box('root', 'dark', (1.02, 0.8, 0.05), (0, 0, 0.25 + 0.19 * k))
        for j in range(3):
            m.sph('root', 'led', 0.018, (0.51, -0.3 + 0.3 * j + rr.uniform(-0.05, 0.05), 0.3 + 0.19 * k), seg=4)
            m.sph('root', 'led', 0.018, (-0.51, -0.3 + 0.3 * j + rr.uniform(-0.05, 0.05), 0.3 + 0.19 * k), seg=4)
    out(m, bevel=0.01)
    m = P('w10_duct')                                # a floor duct, 1.1 m: where security comes up from below (the burrows)
    m.box('root', 'void', (1.0, 1.0, 0.012), (0, 0, 0.006))
    m.box('root', 'steel', (1.12, 1.12, 0.02), (0, 0, 0.002))
    for k in range(6):
        m.box('root', 'dark', (0.06, 1.0, 0.03), (-0.42 + 0.17 * k, 0, 0.02))
    out(m, bevel=0.0, ground=False)
    m = P('w10_lamp')                                # an emergency lamp on a post, 1.9 m (BLACKOUT's lamps)
    m.cyl('root', 'steel', 0.2, 0.08, (0, 0, 0), (0, 0, 1.5), seg=8)
    m.cyl('root', 'gold', 0.2, 0.2, (0, 0, 1.5), (0, 0, 1.6), seg=10)
    m.sph('root', 'lamp', 0.22, (0, 0, 1.78), seg=10)
    out(m, bevel=0.0)
    m = P('w10_cooler')                              # a water cooler, r 0.3, 1.35 m: the office's only sign of life
    m.box('root', 'white', (0.4, 0.4, 0.95), (0, 0, 0.48))
    m.cyl('root', 'water', 0.17, 0.17, (0, 0, 0.95), (0, 0, 1.35), seg=10)
    m.box('root', 'dark', (0.1, 0.08, 0.08), (0.22, 0, 0.75))
    out(m, bevel=0.01)
    m = P('w10_sofa')                                # a lobby sofa, 2.2 by 0.9, 0.8 m (low): black leather, gold feet
    m.box('root', 'black', (2.2, 0.9, 0.42), (0, 0, 0.3))
    m.box('root', 'black', (2.2, 0.22, 0.45), (0, -0.34, 0.65))
    for sx in (-1, 1):
        m.box('root', 'black', (0.22, 0.9, 0.3), (sx * 1.0, 0, 0.6))
        m.box('root', 'gold', (0.08, 0.08, 0.1), (sx * 1.0, 0.35, 0.05))
        m.box('root', 'gold', (0.08, 0.08, 0.1), (sx * 1.0, -0.35, 0.05))
    out(m, bevel=0.02)
    m = P('w10_bar')                                 # the executive bar, 4 by 0.8, 1.1 m: wood, a gold rail, a marble top
    m.box('root', 'wood', (4.0, 0.75, 1.0), (0, 0, 0.5))
    m.box('root', 'marble', (4.1, 0.85, 0.07), (0, 0, 1.04))
    m.cyl('root', 'gold', 0.03, 0.03, (-1.95, 0.5, 0.25), (1.95, 0.5, 0.25), seg=6)
    out(m, bevel=0.01)
    m = P('w10_table')                               # the boardroom table, 10 by 4.4, 0.8 m (low: shots fly over it), the logo's projector in it
    for k in range(28):                                                                            # an oval of wood, built in slices
        x = -4.9 + 0.35 * k + 0.175
        w = 2.2 * math.sqrt(max(0.0, 1 - (x / 5.0) ** 2))
        m.box('root', 'wood', (0.36, 2 * w, 0.08), (x, 0, 0.76))
        m.box('root', 'gold', (0.36, 2 * w + 0.06, 0.03), (x, 0, 0.71))
    m.box('root', 'black', (7.0, 2.4, 0.7), (0, 0, 0.36))
    for k in range(10):                                                                            # the directors' screens set in it
        x = -3.6 + 0.8 * k
        for sy in (-1, 1):
            m.box('root', 'screen', (0.4, 0.3, 0.01), (x, sy * 1.5, 0.805))
    out(m, bevel=0.01)
    m = P('w10_tree')                                # an atrium tree in a round marble bed, r 0.9, 4.5 m: the far side only
    m.cyl('root', 'marble2', 0.95, 0.95, (0, 0, 0), (0, 0, 0.55), seg=16)
    m.cyl('root', 'soil', 0.85, 0.85, (0, 0, 0.55), (0, 0, 0.57), seg=12)
    m.cyl('root', 'wood', 0.14, 0.09, (0, 0, 0.5), (0.1, 0, 3.0), seg=8)
    leaves(m, 22, 2.4, 4.5, 1.4, 50.0)
    out(m, bevel=0.0)
    m = P('w10_safe')                                # the executive vault, 1.6 by 1.0, 2.1 m
    m.box('root', 'steel', (1.6, 1.0, 2.1), (0, 0, 1.05))
    m.cyl('root', 'gold', 0.4, 0.4, (0.0, -0.5, 1.1), (0.0, -0.56, 1.1), seg=16)
    m.cyl('root', 'dark', 0.1, 0.1, (0.0, -0.56, 1.1), (0.0, -0.7, 1.1), seg=8)
    m.sph('root', 'red', 0.04, (0.6, -0.51, 1.8), seg=5)
    out(m, bevel=0.01)
    m = P('w10_alcove')                              # a director's alcove: a marble apse behind its pod, 4.6 wide, 2.4 m
    for k in range(9):
        a = pi * 0.15 + k * pi * 0.7 / 8
        m.box('root', 'marble', (0.62, 0.4, 2.4), (2.2 * math.cos(a), 2.2 * math.sin(a) - 1.4, 1.2), rot=(0, 0, a + pi / 2))
        m.box('root', 'gold', (0.64, 0.42, 0.08), (2.2 * math.cos(a), 2.2 * math.sin(a) - 1.4, 2.42), rot=(0, 0, a + pi / 2))
    out(m, bevel=0.01)
    m = P('w10_screen')                              # a wall screen of the quarter's numbers, 3.2 m wide, 3 m: the far side only
    m.box('root', 'black', (3.2, 0.2, 1.9), (0, 0, 2.0))
    m.box('root', 'screen', (3.0, 0.21, 1.7), (0, 0, 2.0))
    for k in range(6):                                                                             # the chart: always up
        m.box('root', 'gold', (0.3, 0.22, 0.2 + 0.2 * k), (-1.2 + 0.48 * k, 0, 1.25 + 0.1 + 0.1 * k))
    m.box('root', 'black', (0.2, 0.2, 1.05), (0, 0, 0.53))
    out(m, bevel=0.01)


if __name__ == '__main__':
    for name, fn in (('intern', intern), ('auditor', auditor), ('middle_manager', middle_manager), ('legal', legal), ('hr_mech', hr_mech),
                     ('director_pod', director_pod), ('the_board', the_board), ('executive_decision', executive_decision), ('props', props)):
        if want(name):
            fn()
    print('ACTORS W10 done')
