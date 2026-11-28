"""Reads exported .sqm / .sqa files back (through sq_check's reader, so the picture proves the files, not the
generator) and renders a sheet of posed actors at the game's camera angle.

    blender -b --factory-startup -t 4 -P tools/art/preview.py -- --out captures/a1_actors.png --sheet actors|props
"""
import math
import os
import sys

import bpy
from mathutils import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sq_check as sq  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(n, d):
    return argv[argv.index(n) + 1] if n in argv else d
OUT = os.path.abspath(arg('--out', 'captures/preview.png'))
SHEET = arg('--sheet', 'actors')
SEATS = [(1.0, 0.25, 0.02), (0.03, 0.30, 1.0), (1.0, 0.66, 0.02), (0.36, 1.0, 0.04)]
FACTION = {'a5': (0.035, 0.74, 0.63), 'a6': (1.0, 0.195, 0.027), 'a7': (0.56, 0.26, 1.0), 'a8': (1.0, 0.75, 0.07), 'a9': (1.0, 0.102, 0.007), 'a1': (0.042, 0.87, 1.0)}.get(SHEET[:2], (1.0, 0.03, 0.25))      # the world's fauna glow, linear: 2 teal, 3 ember, 4 violet, 5 lantern yellow, 1 magenta
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
_cache = {}


def load(kind, name):
    key = (kind, name)
    if key not in _cache:
        path = os.path.join(ROOT, 'assets', 'mesh' if kind == 'm' else 'anim', name + ('.sqm' if kind == 'm' else '.sqa'))
        _cache[key] = sq.read_sqm(path) if kind == 'm' else sq.read_sqa(path)
    return _cache[key]


def frame_of(mesh, name, clip, f):
    if clip is None:
        return [(b['pivot'], (0, 0, 0, 1)) for b in mesh['bones']]
    a = load('a', name)
    c = next(c for c in a['clips'] if c['name'] == clip)
    return a['frames'][c['first'] + f % c['frames']]


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


_mat = None
def material():
    global _mat
    if _mat:
        return _mat
    m = bpy.data.materials.new('vc')
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    col = nt.nodes.new('ShaderNodeAttribute')
    col.attribute_name = 'col'
    glow = nt.nodes.new('ShaderNodeAttribute')
    glow.attribute_name = 'glow'
    prm = nt.nodes.new('ShaderNodeAttribute')
    prm.attribute_name = 'prm'
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(prm.outputs['Color'], sep.inputs[0])
    nt.links.new(col.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(sep.outputs[0], b.inputs['Roughness'])
    nt.links.new(sep.outputs[1], b.inputs['Metallic'])
    nt.links.new(sep.outputs[2], b.inputs['Coat Weight'])
    nt.links.new(glow.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 1.0
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    _mat = m
    return m


def add(name, clip=None, f=0, at=(0, 0), yaw=0.0, seat=0, weapon=None, lod=0, scale=1.0):
    mesh = load('m', name)
    fr = frame_of(mesh, name, clip, f)
    parts = [(mesh, fr, None)]
    if weapon:
        w = load('m', weapon)
        grip = next(a for a in mesh['attach'] if a['name'] == 'grip')
        parts.append((w, [(b['pivot'], (0, 0, 0, 1)) for b in w['bones']], grip))
    cy, sy = math.cos(yaw), math.sin(yaw)
    verts, tris, cols, glows, prms = [], [], [], [], []
    for m, frm, grip in parts:
        base = len(verts)
        first, count = m['lods'][lod]
        for v in m['verts']:
            p = sq.pose_vertex(m, frm, v)
            if grip:                                    # a weapon rides the bone its attach point belongs to
                gb = grip['bone']
                piv = mesh['bones'][gb]['pivot']
                pos, q = fr[gb]
                rel = (grip['pos'][0] + p[0] - piv[0], grip['pos'][1] + p[1] - piv[1], grip['pos'][2] + p[2] - piv[2])
                r = sq.rotate(q, rel)
                p = (pos[0] + r[0], pos[1] + r[1], pos[2] + r[2])
            p = (p[0] * scale, p[1] * scale, p[2] * scale)                 # (a prop at its arena scale; at may give a height: a flier)
            verts.append((at[0] + cy * p[0] - sy * p[1], at[1] + sy * p[0] + cy * p[1], p[2] + (at[2] if len(at) > 2 else 0.0)))
            mt = m['mats'][v[11]]
            c = [lin(v[7]), lin(v[8]), lin(v[9])]
            if mt['flags'] & 1:
                c = [c[i] * SEATS[seat][i] / 0.60 for i in range(3)]
            ao = v[10] / 255.0
            g = (0, 0, 0)
            if mt['glow'] > 0:
                tint = SEATS[seat] if mt['flags'] & 2 else (FACTION if mt['flags'] & 4 else c)
                g = tuple(tint[i] * mt['glow'] for i in range(3))
            cols.append((c[0] * ao, c[1] * ao, c[2] * ao, 1.0))
            glows.append((*g, 1.0))
            prms.append((mt['rough'], mt['metal'], mt['coat'], 1.0))
        idx = m['idx'][first:first + count]
        tris += [(base + idx[i], base + idx[i + 1], base + idx[i + 2]) for i in range(0, count, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], tris)
    for an, data in (('col', cols), ('glow', glows), ('prm', prms)):
        at_ = me.color_attributes.new(an, 'FLOAT_COLOR', 'POINT')
        at_.data.foreach_set('color', [x for c in data for x in c])
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(46))
    me.materials.append(material())
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


if SHEET == 'actors':
    row = [('hero', 'idle', 0, 0, 'wpn_timecard'), ('hero', 'run', 5, 1, 'wpn_accountant'), ('hero', 'run', 15, 2, 'wpn_leafblower'),
           ('hero', 'dash', 4, 3, 'wpn_finalnotice'), ('hero', 'down', 6, 0, None), ('hero', 'idle', 10, 1, 'wpn_jumper'), ('hero', 'idle', 0, 2, 'wpn_shredder')]
    for i, (n, c, f, seat, w) in enumerate(row):
        add(n, c, f, at=(-10.5 + i * 3.4, -4.0), yaw=0.5, seat=seat, weapon=w)
    for i, (c, f) in enumerate((('idle', 0), ('run', 0), ('run', 3), ('run', 6), ('attack', 5), ('hit', 0))):
        add('skitter', c, f, at=(-10.5 + i * 2.2, 0.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('windup', 11), ('attack', 3))):
        add('spitter', c, f, at=(3.5 + i * 3.0, 0.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 2), ('windup', 14))):
        add('burster', c, f, at=(-10.5 + i * 2.4, 3.6), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('windup', 19), ('attack', 6))):
        add('maul', c, f, at=(-2.0 + i * 5.6, 5.2), yaw=0.35)
    add('skitter', 'run', 3, at=(-3.2, 3.2), yaw=0.4, lod=1)        # the far LOD, for comparison
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('windup', 8), ('special', 6), ('special', 16))):
        add('hopper', c, f, at=(-10.5 + i * 2.6, 6.8), yaw=0.4)
    for i, n in enumerate(('health_pack', 'heavy_ammo', 'powerup', 'crate', 'scrap')):
        add(n, at=(-13.2, -4.0 + i * 2.0), seat=1)
    add('hero', 'run', 5, at=(13.5, -4.0), yaw=0.5, seat=3, weapon='wpn_timecard', lod=1)
    target, dist = V((0.8, 0.9, 0.5)), 32.0
elif SHEET == 'a4_boss':                      # Goremaw's clips, a hero beside it for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 5), ('windup', 12), ('windup', 23))):
        add('goremaw', c, f, at=(-21 + i * 12.5, 7.0), yaw=0.35)
    for i, (c, f) in enumerate((('attack', 5), ('attack', 15), ('special', 8), ('hit', 0))):
        add('goremaw', c, f, at=(-21 + i * 12.5, -6.0), yaw=0.35)
    add('hero', 'idle', 0, at=(-25.5, -6.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.5)), 62.0
elif SHEET == 'a4_prime':                     # Mauler Prime beside a Maul and a hero
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('windup', 19), ('attack', 6))):
        add('mauler_prime', c, f, at=(-12 + i * 8.0, 4.0), yaw=0.35)
    add('mauler_prime', 'idle', 0, at=(-4.0, -5.0), yaw=2.6)
    add('mauler_prime', 'idle', 0, at=(4.0, -5.0), yaw=-1.2)
    add('maul', 'idle', 0, at=(-12.0, -5.0), yaw=0.35)
    add('hero', 'idle', 0, at=(11.0, -5.0), yaw=0.5, seat=1, weapon='wpn_timecard')
    target, dist = V((0.0, 0.5, 1.0)), 40.0
elif SHEET == 'a4_props':
    for n, x, y, yaw in (('w01_root_a', -12, -5, 0.2), ('w01_root_b', -3, -5, -0.2), ('w01_stump', 7, -4, 0.0), ('w01_wreck_hull', -13, 2, 0.3),
                         ('w01_wreck_hull', -6.5, 2, 2.2), ('w01_wreck_panel', -1, 2, 0.2), ('w01_egg_mound', 4.5, 2.5, -1.2), ('w01_egg', 8.5, 2, 0),
                         ('w01_reed', 11, 2, 0), ('w01_lily', 13.5, 2, 0), ('w01_cliff_a', -9, 10.5, 0), ('w01_cliff_b', 0, 10.5, 0), ('w01_cliff_a', 9, 10.5, 0)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(14.0, -5.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 2.5, 1.0)), 50.0
elif SHEET == 'a5_fauna':                     # world 2's five kinds and The Repo Man, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('attack', 5), ('hit', 0))):
        add('scrapback', c, f, at=(-13 + i * 3.4, 7.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 2), ('attack', 5))):
        add('dustdevil', c, f, at=(2.5 + i * 3.2, 7.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('windup', 11), ('attack', 8))):
        add('magnetick', c, f, at=(-13 + i * 3.8, 2.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 13), ('attack', 4))):
        add('junkhurler', c, f, at=(3.5 + i * 4.2, 2.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 8), ('run', 3), ('windup', 20), ('windup', 29), ('attack', 6), ('special', 5))):
        add('sandjaw', c, f, at=(-13 + i * 4.6, -2.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 8), ('run', 3), ('windup', 29))):
        add('repo_man', c, f, at=(-12 + i * 5.5, -7.0), yaw=0.4)
    add('hero', 'idle', 0, at=(8.0, -7.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 0.5, 0.8)), 38.0
elif SHEET == 'a5_boss':                      # The Hoarder in its container and bare
    for i, (c, f) in enumerate((('idle', 0), ('run', 5), ('windup', 21), ('attack', 8))):
        add('hoarder', c, f, at=(-21 + i * 13.5, 8.0), yaw=0.35)
    add('hoarder', 'special', 5, at=(-21, -6.0), yaw=0.35)
    add('hoarder', 'idle', 0, at=(-7.5, -6.0), yaw=2.4)
    add('hoarder_bare', 'idle', 0, at=(6.0, -6.0), yaw=0.35)
    add('hoarder_bare', 'run', 5, at=(19.5, -6.0), yaw=0.35)
    add('hero', 'idle', 0, at=(-27.0, -6.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.5)), 66.0
elif SHEET == 'a5_props':
    for n, x, y, yaw in (('w02_wreck_car', -15, -7, 0.3), ('w02_wreck_truck', -8, -7, 0.2), ('w02_container', 0.5, -7, -0.2), ('w02_pipe', 8, -7, 0.3),
                         ('w02_junk_pile', 14.5, -6.5, 0), ('w02_tanker', -12, 0.5, 0.1), ('w02_crusher', 0, 1, 0), ('w02_magnet', 8, 0.5, 0),
                         ('w02_junk_small', 11, 0.5, 0), ('w02_tires', 13.5, 0.5, 0), ('w02_barrel', 15.5, 0.5, 0), ('w02_salt_a', -16, 7, 0), ('w02_salt_b', -13.5, 7, 0),
                         ('w02_bones', -9.5, 7, 0.4), ('w02_scrub', -6, 7, 0), ('w02_dune', 3, 8.5, 0), ('w02_pylon', 12, 9, 0.3), ('w02_crane', 17.5, 9, 2.6)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(17.5, -7.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.0)), 54.0
elif SHEET == 'a6_fauna':                     # world 3's five kinds and Nanny Frost, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('attack', 5))):
        add('rimeling', c, f, at=(-14 + i * 2.4, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('attack', 5), ('special', 0))):
        add('shardback', c, f, at=(-5 + i * 3.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('windup', 17), ('special', 3))):
        add('sledder', c, f, at=(-14 + i * 4.2, 3.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 0), ('windup', 9), ('windup', 17), ('attack', 5))):
        add('ventworm', c, f, at=(3.5 + i * 3.0, 3.5), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 6), ('windup', 17))):
        add('frostmother', c, f, at=(-12 + i * 6.0, -2.5), yaw=0.4)
    add('nanny_frost', 'idle', 0, at=(7.0, -2.5), yaw=0.4)
    add('nanny_frost', 'run', 6, at=(13.5, -2.5), yaw=2.6)
    add('hero', 'idle', 0, at=(-15.5, -2.5), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 0.8)), 40.0
elif SHEET == 'a6_boss':                      # Permafrost
    for i, (c, f) in enumerate((('idle', 0), ('run', 8), ('windup', 29), ('attack', 12))):
        add('permafrost', c, f, at=(-21 + i * 13.5, 8.0), yaw=0.35)
    add('permafrost', 'special', 5, at=(-21, -8.0), yaw=0.35)
    add('permafrost', 'idle', 0, at=(-7.5, -8.0), yaw=2.4)
    add('permafrost', 'idle', 0, at=(6.0, -8.0), yaw=-1.3)
    add('hero', 'idle', 0, at=(-28.0, -8.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 3.0)), 70.0
elif SHEET == 'a6_props':
    for n, x, y, yaw in (('w03_container', -15, -7, 0.2), ('w03_pump', -8.5, -7, 0.3), ('w03_pipe_run', 0, -7, 0.1), ('w03_valve', 6.5, -7, 0.3), ('w03_vent', 9.5, -7, 0),
                         ('w03_lamp', 12.5, -7, -0.6), ('w03_tank', -14, 0.5, 0), ('w03_drift', -6.5, 0.5, 0.2), ('w03_ice_a', -2, 0.5, 0), ('w03_ice_b', 0.5, 0.5, 0),
                         ('w03_rock', 3.5, 0.5, 0), ('w03_barrel', 6, 0.5, 0), ('w03_crate', 8, 0.5, 0), ('w03_fence', 14.5, 1.5, 0.2), ('w03_ridge', -13, 9, 0),
                         ('w03_pine', -5, 9, 0), ('w03_tower', 0, 9.5, 0.2), ('w03_bigtank', 11, 12, 0)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(16.5, -7.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 1.0)), 56.0
elif SHEET == 'a7_fauna':                     # world 4's five kinds, Old Shambles and a root node, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 2), ('attack', 5))):
        add('sporeling', c, f, at=(-14 + i * 2.2, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 6), ('attack', 6))):
        add('lantern', c, f, at=(-6 + i * 2.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 11), ('attack', 5))):
        add('rootling', c, f, at=(3 + i * 2.8, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('idle', 2), ('attack', 5))):
        add('glowmoth', c, f, at=(12 + i * 1.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 6), ('windup', 29), ('special', 5))):
        add('shambler', c, f, at=(-12 + i * 6.0, 1.5), yaw=0.4)
    add('cap_node', 'idle', 0, at=(13.0, 1.5))
    add('old_shambles', 'idle', 0, at=(-10.0, -5.5), yaw=0.4)
    add('old_shambles', 'run', 6, at=(-3.0, -5.5), yaw=2.6)
    add('old_shambles', 'attack', 6, at=(4.5, -5.5), yaw=-0.9)
    add('hero', 'idle', 0, at=(11.0, -5.5), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.0)), 42.0
elif SHEET == 'a7_boss':                      # The Mother Cap
    for i, (c, f) in enumerate((('idle', 0), ('windup', 35), ('attack', 12), ('special', 5))):
        add('mother_cap', c, f, at=(-24 + i * 16.0, 4.0), yaw=0.0)
    add('cap_node', 'idle', 0, at=(-16.0, -6.0))
    add('hero', 'idle', 0, at=(-12.0, -6.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 0.5, 3.0)), 70.0
elif SHEET == 'a7_props':
    for n, x, y, yaw in (('w04_shroom_big', -15, -7, 0), ('w04_shroom_a', -11.5, -7, 0), ('w04_shroom_b', -9.5, -7, 0), ('w04_puffcap', -7, -7, 0), ('w04_moss', -2.5, -7, 0),
                         ('w04_lamp', 1.5, -7, 0), ('w04_rock', 4.5, -7, 0), ('w04_stalag_a', 7.5, -7, 0), ('w04_stalag_b', 10, -7, 0), ('w04_root', -12, 0, 0.2),
                         ('w04_rubble', -2, 0, 0.1), ('w04_pillar', 6, 0.5, 0), ('w04_wall', -11, 8, 0), ('w04_shroom_tree', 0, 9, 0), ('w04_column', 9, 9, 0)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(13.0, -7.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 1.0, 1.0)), 50.0
elif SHEET == 'a8_fauna':                     # world 5's five kinds and The Harbourmaster, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('special', 0), ('attack', 6))):
        add('deckcrab', c, f, at=(-14 + i * 3.0, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 4), ('attack', 5))):
        add('arc_eel', c, f, at=(0 + i * 3.4, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 11), ('attack', 5))):
        add('inker', c, f, at=(-13 + i * 3.4, 2.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('attack', 22))):
        add('gullwing', c, f, at=(-1 + i * 3.6, 2.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 14), ('attack', 4))):
        add('barnacle', c, f, at=(10.5 + i * 2.4, 5.0), yaw=0.4)
    add('harbourmaster', 'idle', 0, at=(-10.0, -5.5), yaw=0.4)
    add('harbourmaster', 'special', 0, at=(-3.0, -5.5), yaw=0.4)
    add('harbourmaster', 'attack', 6, at=(4.5, -5.5), yaw=-0.9)
    add('hero', 'idle', 0, at=(11.0, -5.5), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.0)), 42.0
elif SHEET == 'a8_boss':                      # Undertow: the head under the deck, coming up, up; a tentacle standing, reared, down, beaten
    for i, (c, f) in enumerate((('idle', 0), ('windup', 29), ('special', 5))):
        add('undertow', c, f, at=(-22 + i * 14.0, 6.0), yaw=-1.2)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 29), ('attack', 13), ('special', 5))):
        add('undertow_arm', c, f, at=(-20 + i * 9.0, -9.0), yaw=-1.2)
    add('hero', 'idle', 0, at=(16.0, -9.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((-4.0, 0.0, 2.0)), 70.0
elif SHEET == 'a8_props':
    for n, x, y, yaw in (('w05_crate', -15, -8, 0.2), ('w05_barrel', -12.5, -8, 0), ('w05_bollard', -11, -8, 0), ('w05_coil', -9, -8, 0), ('w05_hatch', -6, -8, 0),
                         ('w05_vent', -2.5, -8, 0), ('w05_lamp', 0.5, -8, -1.2), ('w05_mast', 2.5, -8, 0), ('w05_winch', 5.5, -8, 0.3), ('w05_buoy', 8.5, -8, 0),
                         ('w05_container', -12, -2, 0.1), ('w05_pipe_run', -3, -2, 0), ('w05_pump', 4.5, -2, 0), ('w05_tank', 9.5, -2, 0), ('w05_rail', -13, 3, 0),
                         ('w05_bridge', -6, 4, 0), ('w05_load', 2.5, 5, 0.2), ('w05_bulkhead', -10, 10, 0), ('w05_stack', 0, 12, 0), ('w05_derrick', 8, 12, 0.4),
                         ('w05_crane', 14, 6, -2.2)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(12.5, -8.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 1.0)), 58.0
elif SHEET == 'a9_fauna':                     # world 6's five kinds and the Shift Boss, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 2), ('attack', 4))):
        add('cinder', c, f, at=(-14 + i * 2.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 5), ('special', 11))):
        add('slagger', c, f, at=(-4 + i * 3.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('attack', 5))):
        add('fixer', c, f, at=(9 + i * 2.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 17), ('attack', 8))):
        add('bellows', c, f, at=(-13 + i * 3.6, 2.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 19), ('attack', 11))):
        add('ladler', c, f, at=(0 + i * 4.4, 2.0), yaw=0.4)
    add('shift_boss', 'idle', 0, at=(-10.0, -5.5), yaw=0.4)
    add('shift_boss', 'run', 5, at=(-4.0, -5.5), yaw=2.6)
    add('shift_boss', 'special', 11, at=(3.0, -5.5), yaw=-0.9)
    add('hero', 'idle', 0, at=(11.0, -5.5), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.0)), 42.0
elif SHEET == 'a9_boss':                      # The Foreman: standing, the boom out, pouring, its ladle on itself
    for i, (c, f) in enumerate((('idle', 0), ('windup', 29), ('attack', 19), ('special', 5))):
        add('foreman', c, f, at=(-24 + i * 15.0, 2.0), yaw=-1.2)
    add('hero', 'idle', 0, at=(-4.0, -9.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 0.0, 2.5)), 70.0
elif SHEET == 'a9_props':
    for n, x, y, yaw in (('w06_mould', -15, -8, 0.2), ('w06_drain', -12.5, -8, 0), ('w06_grate', -10, -8, 0), ('w06_slag_small', -7, -8, 0), ('w06_pillar', -4.5, -8, 0.3),
                         ('w06_stack', -2, -8, 0), ('w06_lamp', 0.5, -8, -1.2), ('w06_cart', 3.5, -8, 0.3), ('w06_ingots', 7.5, -8, 0.2),
                         ('w06_ladle', -13, -2, 0.4), ('w06_slag_heap', -6, -1.5, 0), ('w06_belt', 3, -2, 0), ('w06_rail', 11, -2, 0.3), ('w06_hammer', -11, 6, 0.2),
                         ('w06_furnace', 0, 9, 0), ('w06_chimney', 8, 12, 0), ('w06_gantry', 14, 6, -0.6)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(12.5, -8.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 1.0)), 58.0
elif SHEET == 'a10_fauna':                    # world 7's five kinds and The Gem, a hero for size
    for i, (c, f) in enumerate((('idle', 0), ('run', 2), ('attack', 4))):
        add('shardling', c, f, at=(-14 + i * 2.0, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('attack', 4))):
        add('prism', c, f, at=(-6 + i * 2.6, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('special', 14), ('attack', 9))):
        add('mirage', c, f, at=(1.5 + i * 2.8, 8.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('windup', 29), ('attack', 2))):
        add('lancer', c, f, at=(-13 + i * 4.4, 2.0), yaw=0.4)
    for i, (c, f) in enumerate((('idle', 0), ('run', 3), ('special', 5))):
        add('geode', c, f, at=(2 + i * 4.2, 2.0), yaw=0.4)
    add('the_gem', 'idle', 0, at=(-10.0, -5.5), yaw=0.4)
    add('the_gem', 'special', 5, at=(-2.5, -5.5), yaw=0.4)
    add('mirror_pillar', 'idle', 0, at=(5.0, -5.5), yaw=0.6)
    add('hero', 'idle', 0, at=(11.0, -5.5), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((0.0, 1.5, 1.0)), 42.0
elif SHEET == 'a10_boss':                     # Facet: standing, charging, the beam, struck; a mirror pillar
    for i, (c, f) in enumerate((('idle', 0), ('windup', 35), ('attack', 5), ('special', 5))):
        add('facet', c, f, at=(-24 + i * 14.0, 3.0), yaw=-1.2)
    add('mirror_pillar', 'idle', 0, at=(-10.0, -9.0), yaw=-1.0)
    add('hero', 'idle', 0, at=(-4.0, -9.0), yaw=0.5, seat=0, weapon='wpn_timecard')
    target, dist = V((-3.0, 0.0, 2.5)), 70.0
elif SHEET == 'a10_props':
    for n, x, y, yaw in (('w07_crystal_a', -15, -8, 0), ('w07_crystal_b', -12, -8, 0), ('w07_crystal_small', -9.5, -8, 0), ('w07_shard_cover', -7, -8, 0), ('w07_slate', -3.5, -8, 0),
                         ('w07_lamp', -0.5, -8, 0), ('w07_burrow', 1.5, -8, 0), ('w07_razor_grass', 5.5, -8, 0), ('w07_fin', -13, -1, 0.2), ('w07_rubble', -5, -1, 0.1),
                         ('w07_slate_wall', 6, 0, 0), ('w07_crystal_big', -10, 9, 0), ('w07_mesa', 4, 11, 0)):
        add(n, at=(x, y), yaw=yaw)
    add('hero', 'idle', 0, at=(11.5, -8.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, 2.0, 1.0)), 58.0
elif SHEET == 'a11_fauna':                    # world 8's kinds, the Alpha, Topiary and a vine arm, a hero for size
    row = [('creeper', 'idle', 0), ('creeper', 'attack', 4), ('stalker', 'run', 3), ('hound', 'run', 2), ('hound_alpha', 'special', 12),
           ('riotbot', 'run', 5), ('riotbot', 'attack', 6), ('podmortar', 'windup', 20)]
    for i, (n, c, f) in enumerate(row):
        add(n, c, f, at=(-12.0 + i * 3.4, 3.5), yaw=0.6)
    add('hound_alpha', 'run', 4, at=(-10.0, -2.5), yaw=0.6)
    add('hero', 'idle', 0, at=(-12.0, -2.5), yaw=0.6, seat=1, weapon='wpn_timecard')
    add('vine_arm', 'windup', 20, at=(-4.0, -3.0), yaw=0.5)
    add('topiary', 'idle', 0, at=(4.5, -4.0), yaw=0.4)
    add('topiary', 'special', 60, at=(14.0, -4.0), yaw=0.4)
    target, dist = V((1.0, 0.0, 1.6)), 40.0
elif SHEET == 'a11_props':                    # the city's props
    for i, n in enumerate(('w08_car', 'w08_wreck', 'w08_sign', 'w08_lamp', 'w08_planter', 'w08_hedge', 'w08_bench', 'w08_statue', 'w08_pillar', 'w08_barrier', 'w08_ac')):
        add(n, at=(-15.0 + (i % 6) * 6.0, 3.0 - (i // 6) * 6.0), yaw=0.4)
    for i, n in enumerate(('w08_vines', 'w08_crack', 'w08_rubble', 'w08_kiosk', 'w08_stairs')):
        add(n, at=(-15.0 + i * 7.0, -9.0), yaw=0.3)
    add('hero', 'idle', 0, at=(17.0, -3.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((0.0, -2.0, 1.0)), 44.0
elif SHEET == 'a12_fauna':                    # world 9's kinds (the Carrier at its flying height), a hero for size; the Queen-Regent
    row = [('bladeguard', 'run', 4), ('bladeguard', 'special', 7), ('bladeguard', 'attack', 5), ('egg_cluster', 'idle', 9), ('reaver', 'run', 3),
           ('reaver', 'attack', 5)]
    for i, (n, c, f) in enumerate(row):
        add(n, c, f, at=(-12.0 + i * 3.6, 4.0), yaw=0.6)
    add('hero', 'idle', 0, at=(-12.0, -2.5), yaw=0.6, seat=1, weapon='wpn_timecard')
    add('royal_guard', 'run', 6, at=(-8.0, -2.5), yaw=0.6)
    add('royal_guard', 'windup', 26, at=(-3.0, -2.5), yaw=0.6)
    add('carrier', 'idle', 0, at=(3.0, -2.5, 1.8), yaw=0.6)
    add('queen_regent', 'idle', 0, at=(13.0, -1.0), yaw=0.5)
    add('queen_regent', 'attack', 6, at=(13.0, -12.0), yaw=0.5)
    target, dist = V((1.0, -1.0, 1.6)), 46.0
elif SHEET == 'a12_props':                    # the hive's props
    for i, n in enumerate(('w09_fold', 'w09_spines', 'w09_eggs', 'w09_mound', 'w09_sac', 'w09_lamp', 'w09_stump', 'w09_cocoon', 'w09_carcass', 'w09_rib', 'w09_bones',
                           'w09_bed')):
        add(n, at=(-15.0 + (i % 6) * 6.0, 4.0 - (i // 6) * 6.0), yaw=0.4)
    for i, (n, s) in enumerate((('w09_pit', 2.0), ('w09_burrow', 1.0), ('w09_plate', 1.0), ('w09_door_s', 1.0), ('w09_wall_s', 1.0), ('w09_ring', 1.0))):
        add(n, at=(-15.0 + i * 6.0, -9.0), yaw=0.3, scale=s)
    add('w09_pillar', at=(19.0, 6.0), yaw=0.2)
    add('w09_wall', at=(4.0, -16.0), yaw=0.0)
    add('w09_strand', at=(19.0, -3.0), yaw=0.0)
    add('hero', 'idle', 0, at=(19.0, -9.0), yaw=0.5, seat=2, weapon='wpn_timecard')
    target, dist = V((2.0, -3.0, 1.0)), 52.0
elif SHEET == 'hero_moves':                   # the hero's legs: run and backpedal side on, the two shuffles face on
    for row, (clip, n, yaw) in enumerate((('run', 20, 0.0), ('back', 20, 0.0), ('strafe_l', 18, -1.5708), ('strafe_r', 18, -1.5708))):
        for k in range(5):
            add('hero', clip, (k * n) // 5, at=(-8.0 + k * 4.0, 15.0 - row * 10.0), yaw=yaw, seat=row, weapon='wpn_timecard')
    target, dist = V((0.0, 0.0, 1.0)), 46.0
elif SHEET == 'a3_poses':                     # the crew screen's eight stances, and the three pickups of pack A2
    for i, h in enumerate(('brick', 'volt', 'ember', 'boomer', 'patch', 'dozer', 'spook', 'lucky')):
        add('hero', 'pose_' + h, 8, at=(-10.5 + (i % 4) * 4.2, 2.6 - (i // 4) * 5.2), yaw=-0.9, seat=i % 4, weapon='wpn_timecard')
    for i, n in enumerate(('health_pack', 'heavy_ammo', 'powerup')):
        add(n, 'idle' if n == 'powerup' else None, 6, at=(8.0, 2.6 - i * 2.6), yaw=-0.5, seat=1)
        add(n, 'idle' if n == 'powerup' else None, 0, at=(10.5, 2.6 - i * 2.6), yaw=0.9, seat=2)
    target, dist = V((0.0, 0.0, 1.0)), 31.0
else:
    names = ['w01_plant_big_a', 'w01_plant_big_b', 'w01_fern', 'w01_grass', 'w01_bulb', 'w01_shroom_a', 'w01_shroom_b',
             'w01_rock_a', 'w01_rock_b', 'w01_rock_c', 'w01_log', 'crate', 'scrap', 'casing', 'pod', 'w01_trunk']
    xs = [-9, -4.5, -1.2, 0.6, 2.2, 4.0, 5.8, -9, -6, -3, 1.0, 5.0, 6.8, 7.6, -5.0, 9.5]
    ys = [-3, -3, -3, -3, -3, -3, -3, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 6.0, 5.0]
    for n, x, y in zip(names, xs, ys):
        add(n, at=(x, y), seat=1)
    target, dist = V((0.0, 1.0, 0.5)), 28.0

# ground, light, camera
gm = bpy.data.meshes.new('ground')
gm.from_pydata([(-40, -30, 0), (40, -30, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
g = bpy.data.materials.new('g')
try:
    g.use_nodes = True
except Exception:
    pass
pb = next(n for n in g.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
pb.inputs['Base Color'].default_value = {'a5': (0.42, 0.36, 0.28, 1), 'a6': (0.16, 0.24, 0.36, 1), 'a7': (0.22, 0.26, 0.28, 1), 'a8': (0.2, 0.24, 0.28, 1), 'a9': (0.25, 0.17, 0.13, 1), 'a1': (0.4, 0.14, 0.09, 1)}.get(SHEET[:2], (0.14, 0.10, 0.07, 1))
pb.inputs['Roughness'].default_value = 0.8
gm.materials.append(g)
scene.collection.objects.link(bpy.data.objects.new('ground', gm))
sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = 5.0
sun.color = (1.0, 0.89, 0.71)
sun.angle = math.radians(2.5)
so = bpy.data.objects.new('sun', sun)
scene.collection.objects.link(so)
so.rotation_euler = V((0.62, -0.50, -0.60)).normalized().to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w')
scene.world = w
try:
    w.use_nodes = True
except Exception:
    pass
bg = next(n for n in w.node_tree.nodes if n.bl_idname == 'ShaderNodeBackground')
bg.inputs[0].default_value = (0.23, 0.35, 0.47, 1)
bg.inputs[1].default_value = 1.0
cam = bpy.data.cameras.new('cam')
cam.lens = 40
co = bpy.data.objects.new('cam', cam)
scene.collection.objects.link(co)
pitch = math.radians(24 if SHEET == 'hero_moves' else 57)  # (the legs' sheet from low down, to see them)
co.location = target + V((0, -math.cos(pitch) * dist, math.sin(pitch) * dist))
co.rotation_euler = (target - co.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = co
scene.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    pr.compute_device_type = 'HIP'
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type != 'CPU'
    scene.cycles.device = 'GPU'
except Exception as e:
    print('gpu', e)
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 2400, 1080
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = -1.1
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('PREVIEW wrote', OUT)
