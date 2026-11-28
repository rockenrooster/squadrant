"""NEST's nest (GAME_DESIGN 7): one mesh for every world's NEST contracts. A squat mound of dark rock plated in rusted iron,
armoured all round but for one side, where a vent glows: shots from that side get in, and the nest turns it (the
simulation turns the actor's facing; the glow is the mesh's +x). Fauna come out of the vent.

    blender -b --factory-startup -t 4 -P tools/art/make_nest.py

Writes assets/mesh/nest.sqm and assets/anim/nest.sqa. The glow is warm orange, in no world's fauna colour.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_actors import ANIM, FACTION_GLOW, Model, R, lin, out, pi, sin01  # noqa: E402


def nest():
    m = Model('nest')
    m.bone('base', None, (0, 0, 0))
    m.bone('shell', 'base', (0, 0, 0.6))
    m.bone('vent', 'shell', (1.0, 0, 0.8))
    m.mat('rock', lin('#2E2A2C'), rough=0.7)
    m.mat('rock2', lin('#463E3A'), rough=0.6)
    m.mat('iron', lin('#6A4A38'), rough=0.45, coat=0.3)
    m.mat('rivet', lin('#9A8A78'), rough=0.35, coat=0.4)
    m.mat('glow', lin('#FF8A2E'), rough=0.2, glow=9.0, flags=FACTION_GLOW)
    m.mat('dark', lin('#0E0A0A'), rough=1.0)
    m.blob('base', 'rock', 1.6, (0, 0, 0.35), scale=(1.0, 1.0, 0.5), rough=0.25, seed=2.0)
    m.blob('shell', 'rock2', 1.2, (-0.1, 0, 0.95), scale=(1.0, 1.0, 0.75), rough=0.2, seed=3.0)
    for k in range(7):                                                   # iron plates round it, but not on the vent's side
        a = pi / 4 + k * (3 * pi / 2) / 6
        x, y = 1.25 * math.cos(a), 1.25 * math.sin(a)
        m.box('shell', 'iron', (0.25, 0.95, 1.05), (x, y, 0.85), rot=(0, -0.35, a), taper=(0.75, 0.85))
        m.sph('shell', 'rivet', 0.06, (x * 1.12, y * 1.12, 1.15), seg=5)
    m.cyl('vent', 'dark', 0.55, 0.42, (0.9, 0, 0.75), (1.35, 0, 0.6), seg=12)   # the vent: a dark mouth, glowing round its rim
    m.cyl('vent', 'glow', 0.62, 0.62, (0.95, 0, 0.78), (1.02, 0, 0.77), seg=14)
    for k in range(5):
        a = -0.7 + 0.35 * k
        m.sph('vent', 'glow', 0.07, (1.1, 0.55 * math.sin(a), 0.75 + 0.45 * math.cos(a)), seg=5)
    m.attach_pt('mouth', 'vent', (1.45, 0, 0.6))
    out(m, bevel=0.0)

    def breathe(t, k=1.0):                                              # it heaves; the vent swells as it spawns
        b = max(0.0, math.sin(2 * pi * t)) ** 2
        return {'shell': R(d=(0, 0, 0.04 * b * k)), 'vent': R(y=-0.08 * b * k, d=(0.04 * b * k, 0, 0))}

    m.export_clips(os.path.join(ANIM, 'nest.sqa'), [('idle', 48, 30, True, breathe), ('run', 48, 30, True, breathe),
                                                    ('attack', 18, 30, False, lambda t: breathe(t, 2.0)),
                                                    ('hit', 5, 30, False, lambda t: {'shell': R(y=-0.05 * (1 - t))})])


nest()
print('NEST done')
