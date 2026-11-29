"""The meshes and clips of packs A1, A2 and A4: the hero (with the crew screen's poses), six weapons, the Skitterkind,
Mauler Prime and Goremaw, Verdigris Basin's props, pickups.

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
from mathutils import Euler, Quaternion  # noqa: E402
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
    for s, sy in (('l', 1), ('r', -1)):    # the ankles (last, so the older bones keep their places)
        m.bone('foot_' + s, 'shin_' + s, (0, sy * 0.21, 0.18))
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
        m.box('foot_' + s, 'dark', (0.40, 0.25, 0.20), (0.06, y, 0.10))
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

    # The legs on the ground (the owner, 2026-11-29: "need to fix the legs again"). The run, the backpedal and the side
    # steps place each ankle by two-bone IK: a standing foot lies flat and stays put while the body passes over it, at
    # exactly the stride the game plays the clip at (src/game/view.cpp: run 2.2 m, back 1.7 m, step 1.6 m a cycle in the
    # world; the model is HERO_SCALE smaller). The run's heel lifts off its toe at the end; the swinging foot is picked
    # up, carried in an arc and set down, hanging from its shin in mid-air. The other clips leave the ankles at rest.
    hip = {'l': V((0, 0.19, 1.0)), 'r': V((0, -0.19, 1.0))}
    knee = {'l': V((0, 0.21, 0.62)), 'r': V((0, -0.21, 0.62))}
    ankle = {'l': V((0, 0.21, 0.18)), 'r': V((0, -0.21, 0.18))}
    sole_mid, toe_tip, heel_back = V((0.06, 0, -0.18)), V((0.26, 0, -0.18)), V((-0.14, 0, -0.18))   # from the ankle
    pelvis_at = V((0, 0, 1.06))

    def rot_y(v, a):
        return V((v.x * math.cos(a) + v.z * math.sin(a), v.y, -v.x * math.sin(a) + v.z * math.cos(a)))

    def leg_ik(s, target, prot, pd):
        """The thigh's (rx, ry) and the knee's bend that put the ankle at `target` (model space), the pelvis turned by the
        Euler `prot` and moved by `pd`. The knee bends one way; a target out of reach gets the leg pointed at it."""
        f = Euler(prot, 'XYZ').to_matrix().transposed() @ (V(target) - pelvis_at - V(pd)) + pelvis_at - hip[s]
        k0, s0 = knee[s] - hip[s], ankle[s] - knee[s]
        p = k0.x * s0.x + k0.z * s0.z
        q = k0.x * s0.z - k0.z * s0.x
        a, phi = math.hypot(p, q), math.atan2(q, p)
        c = (f.length_squared - k0.length_squared - s0.length_squared - 2 * k0.y * s0.y) / 2
        bend = phi + math.acos(max(-1.0, min(1.0, c / a)))
        leg = k0 + rot_y(s0, bend)
        rho, gam = math.hypot(leg.y, leg.z), math.atan2(leg.z, leg.y)
        turn = math.acos(max(-1.0, min(1.0, f.y / rho)))
        wrap = lambda r: (r + pi) % (2 * pi) - pi  # noqa: E731
        rx = min((wrap(-turn - gam), wrap(turn - gam)), key=abs)  # the thigh's nearer turn: never the leg flipped over
        mz = leg.y * math.sin(rx) + leg.z * math.cos(rx)
        ry = wrap(math.atan2(f.x, f.z) - math.atan2(leg.x, mz))
        return rx, ry, bend

    def legs_on(feet, prot, pd):
        """feet {side: (ankle target, foot pitch, hold)}: the thigh, shin and foot of each. The foot is pitched `pitch` in
        the model (toe down +) as far as `hold` says (1 on the ground), else it hangs from its shin."""
        out = {}
        mp = Euler(prot, 'XYZ').to_matrix()
        for s, (target, pitch, hold) in feet.items():
            rx, ry, bend = leg_ik(s, target, prot, pd)
            thigh, shin = Euler((rx, ry, 0), 'XYZ').to_matrix(), Euler((0, bend, 0), 'XYZ').to_matrix()
            got = pelvis_at + V(pd) + mp @ (hip[s] - pelvis_at + thigh @ (knee[s] - hip[s] + shin @ (ankle[s] - knee[s])))
            assert (got - target).length < 0.002, ('hero leg out of reach', s, tuple(target), tuple(got))
            flat = ((mp @ thigh @ shin).transposed() @ Euler((0, pitch, 0), 'XYZ').to_matrix()).to_quaternion()
            e = Quaternion().slerp(flat, hold).to_euler('XYZ')
            out.update({'thigh_' + s: R(x=rx, y=ry), 'shin_' + s: R(y=bend), 'foot_' + s: R(x=e.x, y=e.y, z=e.z)})
        return out

    def planted(ground, pitch):
        """The ankle of a foot whose sole's middle lay flat at `ground`, pitched `pitch` (toe down +) about its toe, or
        (toe up) about its heel: that end stays where it was."""
        tip = toe_tip if pitch >= 0 else heel_back
        return ground + (tip - sole_mid) - rot_y(tip, pitch)

    def ease(w, k):
        return 0.5 - 0.5 * math.cos(pi * w ** k)

    def foot(u, duty, down_at, up_at, lift, toe_off=0.0, heel_on=0.0, early=0.7, late=1.5):
        """One foot over the cycle (u in 0..1) as (ankle, foot pitch, hold). On the ground while u < duty, its sole's middle
        from `down_at` to `up_at` at a steady pace; it lands pitched `heel_on` (rolling flat over the first 15%) and its
        heel lifts to `toe_off` over the last 40%. Then in the air: an arc `lift` high, peaking early (`early` < 1),
        carried late (`late` > 1), back to `down_at`."""
        if u < duty:
            k = u / duty
            pitch = toe_off * max(0.0, (k - 0.6) / 0.4) ** 2 + heel_on * max(0.0, 1 - k / 0.15) ** 2
            return planted(down_at.lerp(up_at, k), pitch), pitch, 1.0
        w = (u - duty) / (1 - duty)
        at = planted(up_at, toe_off).lerp(planted(down_at, heel_on), ease(w, late)) + V((0, 0, lift * math.sin(pi * w ** early)))
        return at, toe_off + (heel_on - toe_off) * ease(w, 1.0), 1.0 - math.sin(pi * w)

    s_run, s_back, s_step = 2.2 / HERO_SCALE, 1.7 / HERO_SCALE, 1.6 / HERO_SCALE
    deg = math.radians

    def run(t):
        """Each foot on the ground 36% of the cycle, the left from t 0, the right from 0.5: it lands toes up a little ahead
        of the hip, the knee giving to 38 degrees, and leaves well behind off its toe; the hips lowest at mid-stance."""
        duty, ahead = 0.36, -0.08
        reach = duty * s_run / 2
        prot, pd = (0, 0, -0.06 * cos01(t)), (0, 0, -0.03 - 0.02 * math.cos(4 * pi * (t - duty / 2)))
        feet = {s: foot((t - ph) % 1.0, duty, V((ahead + reach, sy * 0.21, 0)), V((ahead - reach, sy * 0.21, 0)), 0.26,
                        toe_off=deg(30), heel_on=deg(-10))
                for s, sy, ph in (('l', 1, 0.0), ('r', -1, 0.5))}
        q = legs_on(feet, prot, pd)
        q.update({'pelvis': (prot, pd), 'torso': R(y=0.13, z=-prot[2]), 'head': R(y=-0.09),
                  'arm_l': R(y=0.03 * sin01(2 * t)), 'arm_r': R(y=0.03 * sin01(2 * t))})
        return q

    def back(t):
        """A backpedal (the owner, 2026-11-27: "legs do not backpedal or strafe"): each foot lands behind on its toes and
        is passed under the body to the front, 40% of the cycle, then is picked up and reached back; the chest upright, a
        little back, still facing the fight."""
        duty, ahead = 0.40, 0.02
        reach = duty * s_back / 2
        prot, pd = (0, 0, 0.04 * cos01(t)), (0, 0, -0.05 - 0.015 * math.cos(4 * pi * (t - duty / 2)))
        feet = {s: foot((t - ph) % 1.0, duty, V((ahead - reach, sy * 0.21, 0)), V((ahead + reach, sy * 0.21, 0)), 0.18,
                        toe_off=deg(-5), heel_on=deg(8), early=1.0, late=0.8)
                for s, sy, ph in (('l', 1, 0.0), ('r', -1, 0.5))}
        q = legs_on(feet, prot, pd)
        q.update({'pelvis': (prot, pd), 'torso': R(y=-0.05, z=-prot[2]), 'head': R(y=0.03),
                  'arm_l': R(y=0.02 * sin01(2 * t)), 'arm_r': R(y=0.02 * sin01(2 * t))})
        return q

    def strafe(sgn):
        """Side steps toward +y (the hero's left) when sgn is 1, -y when -1, facing the aim, low and wide: the lead foot
        lands out wide, the trail foot a fifth of the cycle later beside it, both pushing across together, then a hop with
        both feet up. The feet stay 0.28 m apart and never cross; the chest leans a little into the move."""
        lead, trail = ('l', 'r') if sgn > 0 else ('r', 'l')
        duty, lag = 0.32, 0.2
        wide = ((duty + lag) * s_step + 0.28) / 2
        first = 0.0 if sgn > 0 else 0.5               # the left foot lands at t 0 and the right at 0.5, as in the run

        def fn(t):
            prot, pd = (0, 0, 0), (0, 0, -0.09 - 0.02 * math.cos(2 * pi * (t - first - 0.33)))
            feet = {lead: foot((t - first) % 1.0, duty, V((0.05, sgn * wide, 0)), V((0.05, sgn * (wide - duty * s_step), 0)),
                               0.12, early=1.0, late=1.0),
                    trail: foot((t - first - lag) % 1.0, duty, V((-0.03, sgn * (duty * s_step - wide), 0)), V((-0.03, -sgn * wide, 0)),
                                0.12, early=1.0, late=1.0)}
            q = legs_on(feet, prot, pd)
            q.update({'pelvis': (prot, pd), 'torso': R(x=-0.05 * sgn, y=0.07), 'head': R(x=0.03 * sgn, y=-0.05),
                      'arm_l': R(y=0.02 * sin01(2 * t)), 'arm_r': R(y=0.02 * sin01(2 * t))})
            return q
        return fn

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

    def pose(p):
        """A held stance for the crew screen's turntable: the longer leg stands on the ground, the chest breathes."""
        def ext(s):
            (rx, a, _), _d = p.get('thigh_' + s, R())
            b = p.get('shin_' + s, R())[0][1]
            return math.cos(rx) * (0.38 * math.cos(a) + 0.52 * math.cos(a + b))
        drop = max(ext('l'), ext('r')) - 0.90

        def fn(t):
            s = sin01(t)
            q = dict(p)
            (px, py, pz), _d = q.get('pelvis', R())
            q['pelvis'] = R(px, py, pz, d=(0, 0, drop))
            (tx, ty, tz), _d = q.get('torso', R())
            q['torso'] = R(tx, ty + 0.015 * s, tz, d=(0, 0, 0.008 * s))
            (hx, hy, hz), _d = q.get('head', R())
            q['head'] = R(hx, hy - 0.02 * s, hz + 0.03 * sin01(t + 0.2))
            return q
        return fn

    poses = {
        'brick': {'thigh_l': R(x=0.20), 'thigh_r': R(x=-0.20), 'torso': R(y=0.07), 'head': R(y=-0.06)},
        'volt': {'pelvis': R(x=0.06), 'thigh_l': R(y=-0.18), 'shin_l': R(y=0.34), 'torso': R(x=-0.05, z=0.25), 'head': R(x=0.12, z=-0.32)},
        'ember': {'thigh_r': R(y=-0.22), 'shin_r': R(y=0.28), 'torso': R(y=-0.12, z=-0.22), 'head': R(y=0.10, z=0.28)},
        'boomer': {'thigh_l': R(x=0.22, y=-0.45), 'thigh_r': R(x=-0.22, y=-0.45), 'shin_l': R(y=0.78), 'shin_r': R(y=0.78), 'torso': R(y=0.18), 'head': R(y=-0.14)},
        'patch': {'thigh_l': R(x=0.07), 'torso': R(z=0.14), 'head': R(z=0.45)},
        'dozer': {'thigh_l': R(x=0.13), 'thigh_r': R(x=-0.13), 'torso': R(y=0.26), 'head': R(y=-0.20)},
        'spook': {'pelvis': R(y=0.10), 'thigh_l': R(y=-0.75), 'shin_l': R(y=1.05), 'thigh_r': R(y=0.10), 'shin_r': R(y=0.55), 'torso': R(y=0.35, z=-0.20),
                  'head': R(y=-0.30, z=0.30)},
        'lucky': {'pelvis': R(x=-0.08), 'thigh_r': R(x=-0.10, y=-0.26), 'shin_r': R(y=0.40), 'torso': R(y=-0.18, z=0.15), 'head': R(x=-0.15, y=-0.25)},
    }
    m.export_clips(os.path.join(ANIM, 'hero.sqa'), [('idle', 30, 30, True, idle), ('run', 24, 30, True, run),
                                                    ('dash', 8, 30, False, dash), ('down', 24, 30, True, down), ('hit', 6, 30, False, hit)]
                   + [('pose_' + k, 30, 30, True, pose(v)) for k, v in poses.items()]
                   + [('back', 24, 30, True, back), ('strafe_l', 24, 30, True, strafe(1)), ('strafe_r', 24, 30, True, strafe(-1))])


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


def maul(name='maul'):
    prime = name != 'maul'            # Mauler Prime, world 1's supervisor: the same skeleton, its own silhouette
    m = Model(name)
    m.bone('body', None, (0, 0, 1.75))
    m.bone('head', 'body', (1.45, 0, 1.45))
    m.bone('tail', 'body', (-1.5, 0, 1.6))
    fauna_mats(m)
    m.mat('hide', lin('#4A1C58'), rough=0.45)
    if prime:
        m.mat('hazard', lin('#FFD21E'), rough=0.4)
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
    if prime:
        for i, y in enumerate((-0.40, -0.20, 0.0, 0.20, 0.40)):            # a crown of horns swept back
            L = 1.0 - 0.28 * abs(i - 2)
            m.cyl('head', 'bone', 0.17, 0.01, (1.55, y, 1.62), (1.55 - 0.75 * L, y * 1.7, 1.75 + 1.35 * L), seg=6)
        m.cyl('head', 'bone', 0.22, 0.02, (1.95, -0.46, 1.02), (3.05, -0.62, 1.95), seg=8)      # one great tusk
        m.cyl('head', 'bone', 0.22, 0.15, (1.95, 0.46, 1.02), (2.45, 0.54, 1.42), seg=8)        # the other broken off
        for i, x in enumerate((0.62, -0.10, -0.82)):                                            # a spine of big sacs: its weak places
            m.sph('body', 'sac', 0.36 - 0.03 * i, (x, 0, 2.86 - 0.17 * i), seg=10)
        m.sph('tail', 'shell', 0.46, (-2.55, 0, 0.98), seg=10)                                  # a mace of a tail
        for a in range(5):
            an = a * 1.256
            m.cyl('tail', 'bone', 0.12, 0.01, (-2.55, 0.3 * math.cos(an), 0.98 + 0.3 * math.sin(an)), (-2.75, 0.85 * math.cos(an), 0.98 + 0.85 * math.sin(an)), seg=6)
        for sy in (-1, 1):
            m.sph('body', 'shell', 0.62, (1.0, sy * 1.25, 2.25), scale=(1.0, 0.9, 0.7), seg=10)
            m.cyl('body', 'bone', 0.16, 0.01, (1.0, sy * 1.45, 2.5), (0.8, sy * 2.05, 3.25), seg=6)
        m.cyl('body', 'hazard', 0.07, 0.07, (-0.45, 0.45, 2.5), (-1.05, 0.95, 4.7), seg=6)      # somebody's survey stake, still in it
        m.box('body', 'hazard', (0.75, 0.05, 0.45), (-1.32, 1.17, 4.42), rot=(0, 0.26, 0.70))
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

    m.export_clips(os.path.join(ANIM, name + '.sqa'), [('idle', 36, 30, True, idle), ('run', 18, 30, True, run), ('windup', 20, 30, False, windup),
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
    for k in range(6):  # (the trunk's old draws, now trunks()' own: every prop after it keeps its shape)
        random.uniform(-0.2, 0.2)


def trunks():
    # The trunk and the log (the UX pass, 2026-11-28): their bark was #4A3626, which read as black shapes over the fight
    # once in the canopy's shadow; now a mid brown with moss climbing the trunk, so a tree reads as a tree. Their own random
    # generator: `--only trunks` remakes them alone.
    rnd = random.Random(657)
    m = Model('w01_trunk')
    m.bone('root')
    m.mat('bark', lin('#806046'), rough=0.9, glow=0.35)  # (lit from behind by world 1's sun: a little light of its own)
    m.mat('moss', lin('#4F8E36'), rough=0.95, glow=0.3)
    m.cyl('root', 'bark', 1.6, 1.15, (0, 0, -0.3), (0, 0, 2.2), seg=14)
    m.cyl('root', 'bark', 1.15, 1.0, (0, 0, 2.2), (0.3, 0.2, 9.0), seg=14)
    for k in range(6):
        a = k * 1.05 + rnd.uniform(-0.2, 0.2)
        m.cyl('root', 'bark', 0.55, 0.08, (math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0), (math.cos(a) * 3.3, math.sin(a) * 3.3, -0.1), seg=8)
    for k in range(7):  # moss up the trunk, round its south side most (the side the camera sees)
        z = 1.2 + 1.05 * k
        a = -math.pi * 0.5 + rnd.uniform(-1.3, 1.3)
        r = 1.15 - 0.15 * min(1.0, z / 9.0)
        m.blob('root', 'moss', 0.55 + 0.1 * (k % 3), (0.3 * z / 9.0 + math.cos(a) * r, 0.2 * z / 9.0 + math.sin(a) * r, z),
               scale=(0.7, 0.7, 1.3), rough=0.35, freq=1.6, sub=2, seed=k * 2.7 + 1.0)
    out(m, bevel=0.0)
    m = Model('w01_log')
    m.bone('root')
    m.mat('bark', lin('#806046'), rough=0.9, glow=0.35)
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


# ------------------------------------------------------------------ pack A4: world 1's boss
def goremaw():
    """Goremaw, Regional Apex Predator: a burrowing maw. Rest pose: surfaced, leaning the way it faces. `run` is it
    ploughing along under the soil with its back out; `windup` it erupting; `attack` the lunge; `special` stuck with
    its mouth open (the throat sac is the weak place)."""
    m = Model('goremaw')
    m.bone('root')
    m.bone('seg1', 'root', (0, 0, 0))
    m.bone('seg2', 'seg1', (0.6, 0, 2.0))
    m.bone('head', 'seg2', (1.6, 0, 3.6))
    m.bone('jaw_u', 'head', (2.9, 0, 5.2))
    m.bone('jaw_d', 'head', (2.9, 0, 3.0))
    m.bone('jaw_l', 'head', (2.9, 1.1, 4.1))
    m.bone('jaw_r', 'head', (2.9, -1.1, 4.1))
    fauna_mats(m)
    m.mat('hide', lin('#4A1C58'), rough=0.45)
    m.mat('flesh', lin('#C8306E'), rough=0.35)
    m.mat('earth', lin('#5E4128'), rough=0.9)
    rr = random.Random(12)
    for k in range(11):                                         # the churned collar where it breaks the ground
        a = k * 2 * pi / 11
        m.blob('root', 'earth', rr.uniform(0.55, 0.85), (2.35 * math.cos(a), 2.35 * math.sin(a), 0.05), scale=(1.2, 1.2, 0.7), rough=0.35, sub=2, seed=k * 1.7)
    for k in range(7):
        a = k * 2 * pi / 7 + 0.3
        m.cyl('root', 'bone', 0.16, 0.01, (2.0 * math.cos(a), 2.0 * math.sin(a), 0.2), (2.9 * math.cos(a), 2.9 * math.sin(a), 1.3), seg=6)
    # the trunk: two segments of hide with plates and spines down the back (-x), wound sacs on the flanks
    for bn, p0, p1, r0, r1 in (('seg1', V((-0.25, 0, -1.8)), V((0.6, 0, 2.0)), 1.5, 1.42), ('seg2', V((0.6, 0, 2.0)), V((1.6, 0, 3.6)), 1.42, 1.36)):
        m.cyl(bn, 'hide', r0, r1, p0, p1, seg=18)
        m.sph(bn, 'hide', r1, p1, seg=14)
        ax = (p1 - p0).normalized()
        back = V((-ax.z, 0, ax.x))                              # across the axis, toward the back
        for j, u in enumerate((0.48, 0.9) if bn == 'seg1' else (0.4, 0.92)):
            c = p0.lerp(p1, u)
            m.sph(bn, 'shell', 1.0, c + back * 0.55, scale=(1.25, 1.35, 0.6), rot=(0, math.atan2(-ax.z, ax.x), 0), seg=12)
            for sy in (-0.6, 0, 0.6):
                m.cyl(bn, 'bone', 0.17, 0.01, c + back * 1.35 + V((0, sy, 0)), c + back * (2.25 - 0.3 * abs(sy)) + V((0, sy * 1.3, 0)) - ax * 0.35, seg=6)
            for sy in (-1, 1):
                m.sph(bn, 'sac', 0.42, c + V((0.25, sy * 1.28, -0.1)), seg=8)
    m.sph('head', 'shell', 1.6, (2.2, 0, 4.1), scale=(1.1, 1.0, 1.0), seg=16)
    m.sph('head', 'flesh', 1.42, (3.0, 0, 4.1), scale=(0.6, 1.0, 1.0), seg=12)             # the gullet
    m.sph('head', 'sac', 0.95, (3.3, 0, 4.1), seg=10)                                         # the throat sac
    for sy in (-1, 1):
        for i in range(4):
            m.sph('head', 'eye', 0.10, (2.75 + 0.1 * i, sy * (1.38 - 0.14 * i), 4.75 + 0.22 * i), seg=6)
    for i, y in enumerate((-0.7, 0, 0.7)):                                                    # a crest of spines
        m.cyl('head', 'bone', 0.2, 0.01, (1.7, y, 5.4 - 0.2 * abs(y)), (0.7, y * 1.5, 6.3 - 0.5 * abs(y)), seg=6)
    # four jaw petals with teeth, hinged at the rim
    for bn, c, sc, inward in (('jaw_u', V((4.0, 0, 5.15)), (1.3, 0.9, 0.32), V((0, 0, -1))), ('jaw_d', V((4.0, 0, 3.05)), (1.3, 0.9, 0.32), V((0, 0, 1))),
                              ('jaw_l', V((4.0, 1.05, 4.1)), (1.3, 0.32, 0.9), V((0, -1, 0))), ('jaw_r', V((4.0, -1.05, 4.1)), (1.3, 0.32, 0.9), V((0, 1, 0)))):
        m.sph(bn, 'shell2', 1.0, c, scale=sc, seg=12)
        side = V((0, 1, 0)) if abs(inward.z) > 0.5 else V((0, 0, 1))
        for tx, ts in ((-0.5, -0.45), (0.1, 0.45), (0.6, -0.3), (0.95, 0.0)):
            b = c + V((tx, 0, 0)) + side * ts + inward * 0.2
            m.cyl(bn, 'bone', 0.14, 0.01, b, b + inward * 0.62 + V((0.12, 0, 0)), seg=6)
        m.cyl(bn, 'bone', 0.2, 0.01, c + V((1.1, 0, 0)), c + V((1.75, 0, 0)) + inward * 0.35, seg=6)
    m.attach_pt('mouth', 'head', (3.4, 0, 4.1))
    out(m, bevel=0.0)

    def jaws(o):
        return {'jaw_u': R(y=-o), 'jaw_d': R(y=o), 'jaw_l': R(z=o), 'jaw_r': R(z=-o)}

    def mix(a, b, k):
        return a + (b - a) * k

    UNDER = dict(s1=1.25, z=-0.70, s2=0.50, hd=0.0, jaw=0.05)        # ploughing under the soil
    REAR = dict(s1=-0.18, z=0.35, s2=-0.28, hd=-0.50, jaw=0.95)      # erupted, reared back, mouth wide
    DOWN = dict(s1=0.42, z=0.10, s2=0.30, hd=0.0, jaw=0.0)           # the lunge landed

    def body(q, wob=0.0, yawn=0.0):
        p = {'seg1': R(y=q['s1'], z=wob, d=(0, 0, q['z'])), 'seg2': R(y=q['s2'], z=wob * 0.6), 'head': R(y=q['hd'], z=-wob)}
        p.update(jaws(max(0.0, q['jaw'] + yawn)))
        return p

    def lerp(a, b, k):
        return {n: mix(a[n], b[n], k) for n in a}

    def idle(t):
        s = sin01(t)
        return body(dict(s1=0.05 * s, z=0.06 * cos01(t), s2=0.06 * sin01(t + 0.15), hd=-0.45 + 0.05 * s, jaw=0.60), wob=0.10 * sin01(t + 0.3), yawn=0.10 * s)

    def run(t):
        s = sin01(t)
        return body(dict(UNDER, s1=1.25 + 0.04 * s, z=-0.70 + 0.10 * cos01(2 * t)), wob=0.07 * s)

    def windup(t):
        k = t * t * (3 - 2 * t)
        return body(lerp(UNDER, REAR, k))

    def attack(t):
        k = min(1.0, t * 2.2)
        q = lerp(REAR, DOWN, k * k)
        q['jaw'] = 0.95 if t < 0.36 else max(0.0, 0.95 - (t - 0.36) * 9)
        return body(q)

    def special(t):
        s = sin01(t)
        return body(dict(DOWN, jaw=1.00, hd=-0.10 + 0.04 * s), wob=0.05 * sin01(2 * t), yawn=0.10 * s)

    def hit(t):
        k = 1 - t
        p = idle(0.0)
        p['seg2'] = R(y=-0.16 * k)
        p['head'] = R(z=0.22 * k)
        return p

    m.export_clips(os.path.join(ANIM, 'goremaw.sqa'), [('idle', 48, 30, True, idle), ('run', 24, 30, True, run), ('windup', 24, 30, False, windup),
                                                       ('attack', 16, 30, False, attack), ('special', 30, 30, True, special), ('hit', 6, 30, False, hit)])


# ------------------------------------------------------------------ pack A4: the props of world 1's other five arenas
def w01_more():
    rr = random.Random(77)
    bark, moss, leaf = lin('#4A3626'), lin('#3E7A2E'), lin('#1F7A66')

    def root(name, pts, r0, r1, rootlets):
        m = Model(name)
        m.bone('root')
        m.mat('bark', lin('#7A5A3C'), rough=0.9)       # lighter than the trunks: a root must read against the litter
        m.mat('moss', moss, rough=0.95)
        n = len(pts) - 1
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n
            ra, rb = mix(r1, r0, math.sin(pi * u0) ** 0.6), mix(r1, r0, math.sin(pi * u1) ** 0.6)
            m.cyl('root', 'bark', ra, rb, pts[i], pts[i + 1], seg=10)
            m.sph('root', 'bark', rb, pts[i + 1], seg=8)
        for k, (i, sy) in enumerate(rootlets):
            a = V(pts[i])
            m.cyl('root', 'bark', 0.2, 0.05, a, (a.x + rr.uniform(-0.5, 0.5), a.y + sy * rr.uniform(1.0, 1.6), -0.1), seg=6)
        for k in range(3):
            c = V(pts[1 + k * (n - 2) // 2])
            m.blob('root', 'moss', 0.5, c + V((0, 0, r0 * 0.75)), scale=(1.5, 0.8, 0.35), rough=0.3, freq=1.5, sub=2, seed=k * 2.3 + len(name))
        out(m, bevel=0.0)

    def mix(a, b, k):
        return a + (b - a) * k

    # great roots that make lanes: 7 m and 5 m long, about a metre high (blockers 7.0 x 1.3 and 5.0 x 1.2)
    root('w01_root_a', [(-3.5 + 7.0 * i / 8, 0.28 * math.sin(i * 1.1), 0.05 + 0.75 * math.sin(pi * i / 8) ** 0.8) for i in range(9)], 0.58, 0.24, [(2, 1), (4, -1), (6, 1)])
    root('w01_root_b', [(-2.5 + 5.0 * i / 6, -0.22 * math.sin(i * 1.4), 0.05 + 0.5 * math.sin(pi * i / 6)) for i in range(7)], 0.5, 0.22, [(1, -1), (3, 1), (5, -1)])

    m = Model('w01_stump')                   # the hub of the Root Maze: a broken giant, 2.4 m high (blocker r 2.6)
    m.bone('root')
    m.mat('bark', bark, rough=0.9)
    m.mat('wood', lin('#B89A6A'), rough=0.7)
    m.mat('moss', moss, rough=0.95)
    m.mat('dot', lin('#FFE08A'), rough=0.3, glow=6.0)
    m.cyl('root', 'bark', 2.5, 2.0, (0, 0, -0.3), (0, 0, 2.1), seg=16)
    m.cyl('root', 'wood', 1.9, 1.9, (0, 0, 2.1), (0, 0, 2.2), seg=16)
    for k in range(9):                       # splinters along the broken side
        a = 0.6 + k * 0.32
        m.cyl('root', 'wood', 0.3, 0.02, (1.6 * math.cos(a), 1.6 * math.sin(a), 2.1), (1.75 * math.cos(a), 1.75 * math.sin(a), 2.9 + rr.uniform(0, 1.3)), seg=5)
    for k in range(8):
        a = k * 0.785 + rr.uniform(-0.2, 0.2)
        m.cyl('root', 'bark', 0.7, 0.1, (math.cos(a) * 1.9, math.sin(a) * 1.9, 0.9), (math.cos(a) * 4.4, math.sin(a) * 4.4, -0.1), seg=8)
    m.blob('root', 'moss', 1.3, (-0.5, -0.3, 2.2), scale=(1.1, 0.9, 0.22), rough=0.3, freq=1.5, sub=2, seed=8.0)
    for k in range(6):
        a = k * 1.9
        m.sph('root', 'dot', 0.07, (2.2 * math.cos(a), 2.2 * math.sin(a), 0.7 + 0.2 * k), seg=6)
    out(m, bevel=0.0)

    def wreck_mats(m):
        m.mat('hull', lin('#C4C8CE'), rough=0.35, metal=0.7)
        m.mat('hazard', lin('#FFB01E'), rough=0.4)
        m.mat('dark', lin('#2A2D36'), rough=0.5, metal=0.5)
        m.mat('scorch', lin('#1A1410'), rough=0.9)
        m.mat('light', lin('#8AFFE8'), rough=0.3, glow=6.0)

    m = Model('w01_wreck_hull')              # a length of pod hull, split open and half sunk (blocker box 4.2 x 2.8)
    m.bone('root')
    wreck_mats(m)
    R0, cz = 1.35, 0.75
    for k in range(9):
        a = math.radians(-35 + k * 31)                # an arc of plates; the missing ones are the breach, turned up and toward the camera
        if k in (6, 7):
            continue
        cy, s_ = math.cos(a), math.sin(a)
        mat = 'scorch' if k in (5, 8) else 'hull'
        m.box('root', mat, (4.0 - 0.35 * (k % 3), 0.80, 0.10), (0.1 * (k % 2), R0 * cy, cz + R0 * s_), rot=(a + pi / 2, 0, 0))
        if k not in (5, 8):
            m.box('root', 'hazard', (0.30, 0.82, 0.11), (-1.2, R0 * cy * 1.01, cz + R0 * s_ * 1.01), rot=(a + pi / 2, 0, 0))
    m.cyl('root', 'dark', 1.3, 1.3, (-1.95, 0, cz), (-1.85, 0, cz), seg=16)
    m.box('root', 'dark', (3.6, 1.6, 0.1), (0, 0, 0.12))
    m.box('root', 'light', (1.6, 0.08, 0.08), (0.3, 0.9, 0.28))
    for k in range(3):
        m.cyl('root', 'dark', 0.08, 0.08, (0.9 * k - 0.9, -0.6, 0.15), (0.9 * k - 0.7, -0.9, 1.2 + 0.3 * k), seg=6)   # torn ribs
    out(m, bevel=0.02)

    m = Model('w01_wreck_panel')             # a hull plate standing in the ground (blocker box 2.6 x 0.7)
    m.bone('root')
    wreck_mats(m)
    m.box('root', 'hull', (2.6, 0.12, 2.2), (0, 0, 0.75), rot=(0.42, 0.10, 0))
    m.box('root', 'hazard', (2.62, 0.13, 0.32), (0, -0.19, 1.2), rot=(0.42, 0.10, 0))
    m.box('root', 'scorch', (0.9, 0.14, 0.8), (0.8, -0.34, 1.55), rot=(0.42, 0.10, 0.0))
    m.cyl('root', 'dark', 0.07, 0.07, (-1.0, 0.1, 0.1), (-1.1, 0.75, 1.5), seg=6)
    out(m, bevel=0.02)

    for v in range(2):                       # the Overhang's wall: 8 m wide, 3.2 m deep, 6.5 m high, its lip out over the player's side (blocker box 8 x 3.2)
        m = Model('w01_cliff_%s' % 'ab'[v])
        m.bone('root')
        m.mat('rock', lin('#6A6C70'), rough=0.85)
        m.mat('rock2', lin('#56585E'), rough=0.9)
        m.mat('moss', moss, rough=0.95)
        m.mat('vine', leaf, rough=0.42, flags=TWO_SIDED)
        m.mat('bulb', lin('#3FE8FF'), rough=0.3, glow=9.0)
        for i, x in enumerate((-2.8, 0.0, 2.8)):
            m.blob('root', 'rock' if (i + v) % 2 else 'rock2', 1.0, (x, 0.2 * (i - 1) * (1 - 2 * v), 2.5), scale=(2.0, 1.55, 3.6), rough=0.22, freq=0.9, sub=3, seed=v * 7.1 + i * 2.9)
        m.blob('root', 'rock2' if v else 'rock', 1.0, (0.3 - 0.6 * v, -0.75, 5.7), scale=(4.3, 2.3, 0.95), rough=0.2, freq=1.0, sub=3, seed=v * 3.3 + 11)
        m.blob('root', 'moss', 1.0, (0.0, -0.5, 6.45), scale=(3.9, 2.0, 0.35), rough=0.3, freq=1.6, sub=2, seed=v * 5.1 + 4)
        for k in range(9):                   # vines off the lip
            x = -3.4 + k * 0.85 + rr.uniform(-0.2, 0.2)
            m.blade('root', 'vine', (x, -2.2 - rr.uniform(0, 0.5), 5.5), -pi / 2 + rr.uniform(-0.3, 0.3), rr.uniform(1.6, 3.4), rr.uniform(0.3, 0.5),
                    lift=-0.25, droop=0.75, seg=6, fold=0.2)
        for k in range(2 + v):
            x = -2.6 + k * 2.4 + v
            m.cyl('root', 'vine', 0.04, 0.03, (x, -2.6, 5.4), (x, -2.75, 4.0 - 0.4 * k), seg=5)
            m.sph('root', 'bulb', 0.16, (x, -2.75, 3.85 - 0.4 * k), scale=(1, 1, 1.25), seg=8)
        out(m, bevel=0.0)

    def eggs(m, bone, spots):
        for x, y, z, r in spots:
            m.sph(bone, 'sac', r, (x, y, z + r * 1.1), scale=(1.0, 1.0, 1.4), seg=10)

    m = Model('w01_egg_mound')               # a nest of the Nursery: 3 m across, its mouth toward +x (blocker r 1.5)
    m.bone('root')
    m.mat('earth', lin('#5E4128'), rough=0.9)
    m.mat('resin', lin('#7A2A88'), rough=0.30, coat=0.5)
    m.mat('dark', lin('#120A14'), rough=0.9)
    m.mat('bone', lin('#E8DDC0'), rough=0.40)
    m.mat('sac', lin('#F0408C'), rough=0.20, glow=1.2, flags=FACTION_GLOW)
    m.blob('root', 'earth', 1.55, (0, 0, 0.15), scale=(1.0, 1.0, 0.62), rough=0.22, freq=1.2, sub=3, seed=3.0)
    m.sph('root', 'dark', 0.62, (0.55, 0, 0.78), scale=(1.0, 1.0, 0.45), rot=(0, 0.5, 0), seg=10)
    for k in range(8):
        a = k * 0.785
        m.blob('root', 'resin', 0.3, (0.55 + 0.72 * math.cos(a), 0.72 * math.sin(a), 0.80 - 0.25 * math.cos(a)), scale=(1, 1, 0.7), rough=0.3, sub=2, seed=k * 1.3)
    for sy in (-1, 1):
        for i, x in enumerate((0.15, 0.6, 1.05)):
            m.cyl('root', 'bone', 0.09, 0.07, (x, sy * 0.95, 0.75 - 0.15 * i), (x, sy * 0.5, 1.75 - 0.18 * i), seg=6)
            m.cyl('root', 'bone', 0.07, 0.01, (x, sy * 0.5, 1.75 - 0.18 * i), (x + 0.05, sy * 0.05, 1.5 - 0.18 * i), seg=6)
    eggs(m, 'root', [(-0.9, 0.7, 0.55, 0.24), (-1.15, -0.2, 0.45, 0.28), (-0.5, -1.0, 0.55, 0.22), (1.25, 1.0, 0.1, 0.22), (1.3, -1.05, 0.1, 0.26), (-0.2, 1.2, 0.35, 0.2)])
    out(m, bevel=0.0)

    m = Model('w01_egg')                     # a clutch of three
    m.bone('root')
    m.mat('resin', lin('#7A2A88'), rough=0.30, coat=0.5)
    m.mat('sac', lin('#F0408C'), rough=0.20, glow=1.2, flags=FACTION_GLOW)
    m.blob('root', 'resin', 0.5, (0, 0, 0.02), scale=(1.1, 1.0, 0.3), rough=0.3, sub=2, seed=6.0)
    eggs(m, 'root', [(0.12, 0.05, 0.08, 0.26), (-0.28, 0.2, 0.05, 0.2), (-0.1, -0.3, 0.05, 0.17)])
    out(m, bevel=0.0)

    m = Model('w01_reed')                    # the Twin Pools' shore
    m.bone('root')
    m.mat('leaf', lin('#5C9A2A'), rough=0.5, flags=TWO_SIDED)
    m.mat('head', lin('#5A3A22'), rough=0.8)
    for k in range(10):
        m.blade('root', 'leaf', (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), 0), rr.uniform(0, 2 * pi), rr.uniform(1.4, 2.3), 0.09, lift=1.5, droop=0.55, seg=4, fold=0.3)
    for k in range(3):
        x, y, h = rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), rr.uniform(1.5, 2.1)
        m.cyl('root', 'leaf', 0.025, 0.02, (x, y, 0), (x + 0.1, y, h), seg=5)
        m.cyl('root', 'head', 0.07, 0.07, (x + 0.1, y, h), (x + 0.12, y, h + 0.38), seg=6)
    out(m, bevel=0.0)

    m = Model('w01_lily')                    # pads on the water with one lit flower
    m.bone('root')
    m.mat('pad', lin('#2E8A3C'), rough=0.35, coat=0.4)
    m.mat('petal', lin('#F4E8F0'), rough=0.4, flags=TWO_SIDED)
    m.mat('glow', lin('#FFE08A'), rough=0.3, glow=7.0)
    for x, y, r in ((0, 0, 0.62), (0.95, 0.35, 0.45), (-0.4, 0.85, 0.38), (0.3, -0.8, 0.3)):
        m.cyl('root', 'pad', r, r * 0.96, (x, y, 0.02), (x, y, 0.06), seg=12)
    for k in range(6):
        m.blade('root', 'petal', (0, 0, 0.06), k * 1.047, 0.36, 0.2, lift=0.9, droop=0.5, seg=3)
    m.sph('root', 'glow', 0.09, (0, 0, 0.2), seg=8)
    out(m, bevel=0.0, ground=False)


if __name__ == '__main__':          # (make_actors_w02.py imports this file for its helpers)
    for name, fn in (('hero', hero), ('weapons', weapons), ('skitter', skitter), ('spitter', spitter), ('burster', burster),
                     ('hopper', hopper), ('maul', maul), ('props', props), ('trunks', trunks), ('pickups', pickups),
                     ('mauler_prime', lambda: maul('mauler_prime')), ('goremaw', goremaw), ('w01_more', w01_more)):
        if want(name):
            fn()
    print('ACTORS done')
