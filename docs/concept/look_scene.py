# Look-direction concept scene for the co-op shooter (working folder CoopShooter).
# Blender 5.2, headless:  blender -b --factory-startup -t 4 -P look_scene.py -- --style B --out x --scale 1 --samples 128
# Writes <out>.exr and <out>.npy (linear RGBA, top row first). look_post.py turns that into the picture.
# Styles: A = blockbuster (gritty, cinematic), B = animated feature (chunky, vivid), C = ink (cel shaded, outlined).
# World: X right, Y away from the camera, Z up. Everything is built from primitives here; nothing is loaded.
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default):
    return argv[argv.index(name) + 1] if name in argv else default

STYLE = arg('--style', 'B')
WORLD = int(arg('--world', '1'))       # 2, 3, 4: light and ground studies of other worlds (the fauna are stand-ins)
OUT = os.path.abspath(arg('--out', 'look_' + STYLE))
SCALE = float(arg('--scale', '1'))
SAMPLES = int(arg('--samples', '128'))
random.seed(11)
LIGHT_K = 0.15      # effect lights against the sun: a muzzle flash is about twice the sun at one metre
EMIT_K = 0.42       # glowing meshes
FIRE_K = 0.62       # fire volumes
HERO_SCALE = 1.15

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COL = scene.collection
rad = math.radians
V = Vector

# ------------------------------------------------------------------ style tables
# Colours are linear RGB.
PLAYERS = {'orange': (1.0, 0.25, 0.015), 'blue': (0.02, 0.28, 1.0), 'yellow': (1.0, 0.66, 0.02), 'lime': (0.36, 1.0, 0.04)}
STY = {
    'A': dict(limb=0.82, head=0.82, pad=0.74, gun=0.92, sat=0.74, val=0.86, grime=1.0, fog=0.012, sun=7.6,
              sun_col=(1.0, 0.78, 0.52), sky=(0.08, 0.16, 0.24), sky_e=1.15,
              chitin=(0.045, 0.028, 0.022), chitin2=(0.11, 0.045, 0.03), flesh=(0.42, 0.07, 0.04), glow=(1.0, 0.22, 0.03),
              leaf=[(0.035, 0.10, 0.02), (0.05, 0.13, 0.03), (0.025, 0.07, 0.03)], bulb=(0.25, 0.9, 0.55), bulb_e=3.0,
              dirt=(0.11, 0.075, 0.045), mud=(0.035, 0.026, 0.02), moss=(0.045, 0.10, 0.025), dry=(0.19, 0.145, 0.09)),
    'B': dict(limb=1.0, head=1.16, pad=1.0, gun=1.30, sat=1.0, val=1.0, grime=0.0, fog=0.006, sun=6.4,
              sun_col=(1.0, 0.84, 0.62), sky=(0.10, 0.20, 0.30), sky_e=1.3,
              chitin=(0.035, 0.012, 0.20), chitin2=(0.16, 0.02, 0.34), flesh=(0.9, 0.08, 0.42), glow=(1.0, 0.04, 0.5),
              leaf=[(0.03, 0.26, 0.05), (0.02, 0.20, 0.13), (0.10, 0.30, 0.03)], bulb=(0.05, 0.85, 1.0), bulb_e=9.0,
              dirt=(0.20, 0.12, 0.06), mud=(0.07, 0.045, 0.03), moss=(0.06, 0.24, 0.05), dry=(0.36, 0.25, 0.13)),
}
STY['C'] = dict(STY['B'], fog=0.0, sun=4.0, sky_e=0.0)
S = STY[STYLE]
S.setdefault('cap', S['moss'])
S.setdefault('spore', (0.8, 1.0, 0.5))
WORLDS = {
    2: dict(sun=10.5, sun_col=(1.0, 0.96, 0.88), sky=(0.50, 0.38, 0.24), sky_e=1.5, fog=0.012,
            chitin=(0.25, 0.07, 0.023), chitin2=(0.58, 0.48, 0.32), flesh=(0.30, 0.20, 0.12), glow=(0.035, 0.75, 0.63),
            dirt=(0.62, 0.58, 0.52), dry=(0.80, 0.77, 0.70), mud=(0.03, 0.03, 0.035), moss=(0.42, 0.16, 0.05), cap=(0.42, 0.16, 0.05),
            spore=(1.0, 0.85, 0.6)),
    3: dict(sun=3.4, sun_col=(0.40, 0.60, 1.0), sky=(0.03, 0.08, 0.20), sky_e=2.2, fog=0.010,
            chitin=(0.72, 0.82, 0.90), chitin2=(0.16, 0.33, 0.55), flesh=(0.45, 0.65, 0.9), glow=(1.0, 0.20, 0.03),
            dirt=(0.62, 0.68, 0.78), dry=(0.80, 0.86, 0.93), mud=(0.07, 0.20, 0.40), moss=(0.30, 0.32, 0.36), cap=(0.85, 0.9, 0.95),
            spore=(0.9, 0.95, 1.0)),
    4: dict(sun=0.0, sky=(0.004, 0.010, 0.014), sky_e=0.8, fog=0.016,
            chitin=(0.02, 0.022, 0.045), chitin2=(0.07, 0.14, 0.10), flesh=(0.30, 0.16, 0.55), glow=(0.56, 0.26, 1.0),
            dirt=(0.05, 0.055, 0.06), dry=(0.08, 0.085, 0.09), mud=(0.005, 0.008, 0.01), moss=(0.04, 0.30, 0.14), cap=(0.04, 0.30, 0.14),
            bulb=(0.2, 1.0, 0.35), bulb_e=16.0, spore=(0.5, 1.0, 0.3)),
}
if WORLD in WORLDS:
    S.update(WORLDS[WORLD])
FLORA = {1: (1, 1, 1, 1, 1, 1), 2: (0, 0, 0, 0, 0, 2.0), 3: (0, 0, 0, 0, 0, 1.5), 4: (0, 0.25, 0.2, 1.5, 2.5, 1.4)}[WORLD]   # big, fern, grass, bulb, shroom, rock
TOON = STYLE == 'C'

def tone(c, sat=None, val=None):
    sat = S['sat'] if sat is None else sat
    val = S['val'] if val is None else val
    l = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return tuple((l + (x - l) * sat) * val for x in c)

# ------------------------------------------------------------------ node helpers
def ntree(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    return nt

def setin(node, name, value):
    s = node.inputs.get(name)
    if s is None:
        print('WARN no input', name, 'on', node.bl_idname)
        return
    s.default_value = value

def nmath(nt, op, a, b=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def nmix(nt, fac, a, b):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = (*v, 1.0)
        else:
            nt.links.new(v, sock)
    return n.outputs[2]

def nramp(nt, fac, stops, interp='LINEAR'):
    n = nt.nodes.new('ShaderNodeValToRGB')
    cr = n.color_ramp
    cr.interpolation = interp
    while len(cr.elements) < len(stops):
        cr.elements.new(0.5)
    for e, (p, c) in zip(cr.elements, stops):
        e.position = p
        e.color = (*c, 1.0)
    nt.links.new(fac, n.inputs[0])
    return n.outputs[0]

def nnoise(nt, vec, scale, detail=4.0, rough=0.55):
    n = nt.nodes.new('ShaderNodeTexNoise')
    setin(n, 'Scale', scale)
    setin(n, 'Detail', detail)
    setin(n, 'Roughness', rough)
    if vec is not None:
        nt.links.new(vec, n.inputs['Vector'])
    return n.outputs[0]

# ------------------------------------------------------------------ materials
MATS = {}

def toon_surface(nt, color_sock_or_tuple, shade=0.42):
    """Flat lit / shade pair: a toon lobe for the light side, emission for the shade side."""
    toonb = nt.nodes.new('ShaderNodeBsdfToon')
    toonb.component = 'DIFFUSE'
    setin(toonb, 'Size', 0.62)
    setin(toonb, 'Smooth', 0.03)
    em = nt.nodes.new('ShaderNodeEmission')
    if isinstance(color_sock_or_tuple, tuple):
        c = color_sock_or_tuple
        setin(toonb, 'Color', (*c, 1))
        setin(em, 'Color', (c[0] * 0.55 + 0.02, c[1] * 0.55 + 0.01, c[2] * 0.8 + 0.05, 1))
    else:
        nt.links.new(color_sock_or_tuple, toonb.inputs['Color'])
        tint = nmix(nt, 0.35, color_sock_or_tuple, (0.10, 0.08, 0.35))
        nt.links.new(tint, em.inputs['Color'])
    setin(em, 'Strength', shade)
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(toonb.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    return add.outputs[0]

def mat(name, color, rough=0.5, metal=0.0, coat=0.0, sss=0.0, emit=None, estr=0.0, grime=None, raw=False):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    nt = ntree(m)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    c = color if (raw or color is None) else tone(color)
    if emit is not None and estr > 0 and color is None:      # pure light
        em = nt.nodes.new('ShaderNodeEmission')
        setin(em, 'Color', (*emit, 1))
        setin(em, 'Strength', estr)
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    elif TOON:
        surf = toon_surface(nt, c)
        if emit is not None and estr > 0:
            em = nt.nodes.new('ShaderNodeEmission')
            setin(em, 'Color', (*emit, 1))
            setin(em, 'Strength', estr)
            add = nt.nodes.new('ShaderNodeAddShader')
            nt.links.new(surf, add.inputs[0])
            nt.links.new(em.outputs[0], add.inputs[1])
            surf = add.outputs[0]
        nt.links.new(surf, out.inputs['Surface'])
    else:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        g = S['grime'] if grime is None else grime
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
        setin(ao, 'Distance', 0.35)
        base = nmix(nt, 1.0, (c[0], c[1], c[2]), (c[0], c[1], c[2]))
        # contact darkening: the stand-in for AO baked into vertex colours
        dark = nmix(nt, nmath(nt, 'POWER', ao.outputs['AO'], 1.6, clamp=True), tuple(x * 0.25 for x in c), base)
        if g > 0:
            nz = nnoise(nt, tc.outputs['Object'], 7.0, 6.0, 0.7)
            dirt = nmath(nt, 'MULTIPLY', nmath(nt, 'SUBTRACT', nz, 0.42, clamp=True), 2.2 * g, clamp=True)
            dark = nmix(nt, dirt, dark, (0.05, 0.035, 0.022))
            rs = nmath(nt, 'ADD', rough, nmath(nt, 'MULTIPLY', dirt, 0.45), clamp=True)
            nt.links.new(rs, b.inputs['Roughness'])
            bump = nt.nodes.new('ShaderNodeBump')
            setin(bump, 'Strength', 0.25)
            setin(bump, 'Distance', 0.02)
            nt.links.new(nz, bump.inputs['Height'])
            nt.links.new(bump.outputs[0], b.inputs['Normal'])
        else:
            setin(b, 'Roughness', rough)
        nt.links.new(dark, b.inputs['Base Color'])
        setin(b, 'Metallic', metal)
        setin(b, 'Coat Weight', coat)
        setin(b, 'Coat Roughness', 0.12)
        if sss > 0:
            setin(b, 'Subsurface Weight', sss)
            setin(b, 'Subsurface Radius', (0.25, 0.12, 0.1))
            setin(b, 'Subsurface Scale', 0.25)
        if emit is not None and estr > 0:
            setin(b, 'Emission Color', (*emit, 1))
            setin(b, 'Emission Strength', estr)
        nt.links.new(b.outputs[0], out.inputs['Surface'])
    MATS[name] = m
    return m

def light_mat(name, color, strength):
    return mat(name, None, emit=color, estr=strength * EMIT_K)

def ink_mat():
    if 'ink' in MATS:
        return MATS['ink']
    m = bpy.data.materials.new('ink')
    nt = ntree(m)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    em = nt.nodes.new('ShaderNodeEmission')
    setin(em, 'Color', (0.012, 0.008, 0.03, 1))
    setin(em, 'Strength', 1.0)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Backfacing'], mx.inputs[0])
    nt.links.new(em.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    MATS['ink'] = m
    return m

def beam_mat(name, color, strength, opacity):
    m = bpy.data.materials.new(name)
    nt = ntree(m)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    setin(em, 'Color', (*color, 1))
    setin(em, 'Strength', strength)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    setin(mx, 'Fac', opacity)
    nt.links.new(tr.outputs[0], mx.inputs[1])
    nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m

def volume_mat(name, kind, k=40.0, heat=1.0, nscale=1.5):
    """kind 'fire': emissive noise ball. kind 'smoke': dark scattering noise ball. Falls off to the unit sphere's edge."""
    m = bpy.data.materials.new(name)
    nt = ntree(m)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nnoise(nt, geo.outputs['Position'], nscale, 5.0, 0.62)
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    nt.links.new(tc.outputs['Object'], ln.inputs[0])
    fall = nt.nodes.new('ShaderNodeMapRange')
    fall.interpolation_type = 'SMOOTHSTEP'
    nt.links.new(ln.outputs['Value'], fall.inputs[0])
    for i, v in ((1, 0.2), (2, 1.0), (3, 1.0), (4, 0.0)):
        fall.inputs[i].default_value = v
    d = nmath(nt, 'MULTIPLY', nmath(nt, 'MULTIPLY', nmath(nt, 'SUBTRACT', nz, 0.34), 3.0, clamp=True), fall.outputs[0])
    if kind == 'fire':
        hot = (1.0, 0.82, 0.45)
        mid = (1.0, 0.30, 0.03)
        cool = (0.45, 0.03, 0.004)
        if heat < 0.5:
            hot, mid = mid, cool
        col = nramp(nt, d, [(0.0, (0, 0, 0)), (0.22, cool), (0.55, mid), (1.0, hot)])
        em = nt.nodes.new('ShaderNodeEmission')
        nt.links.new(col, em.inputs['Color'])
        nt.links.new(nmath(nt, 'MULTIPLY', d, k), em.inputs['Strength'])
        nt.links.new(em.outputs[0], out.inputs['Volume'])
    else:
        pv = nt.nodes.new('ShaderNodeVolumePrincipled')
        setin(pv, 'Color', (0.10, 0.09, 0.085, 1))
        nt.links.new(nmath(nt, 'MULTIPLY', d, k), pv.inputs['Density'])
        nt.links.new(pv.outputs[0], out.inputs['Volume'])
    return m

# ------------------------------------------------------------------ geometry builder
class Part:
    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _place(self, verts, M, m):
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        i = self.mi(m)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = i

    def box(self, size, loc, m, rot=(0, 0, 0), taper=(1.0, 1.0)):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r['verts']
        for v in vs:
            v.co.x *= size[0]
            v.co.y *= size[1]
            v.co.z *= size[2]
            if v.co.z > 0:
                v.co.x *= taper[0]
                v.co.y *= taper[1]
        M = Matrix.Translation(loc) @ (Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'))
        self._place(vs, M, m)

    def cyl(self, r1, r2, p0, p1, m, seg=14):
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-6:
            return
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=max(r2, 1e-4), depth=L)
        q = V((0, 0, 1)).rotation_difference(d.normalized())
        M = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        self._place(r['verts'], M, m)

    def sph(self, r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0), seg=14):
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(6, seg // 2 + 2), radius=r)
        M = (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
             @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0)))
        self._place(res['verts'], M, m)

    def blob(self, r, loc, m, scale=(1, 1, 1), rough=0.25, freq=1.3, sub=3, seed=0.0):
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=1.0)
        for v in res['verts']:
            n = noise.noise(v.co * freq + V((seed, seed * 1.7, seed * 0.3)))
            n2 = noise.noise(v.co * freq * 2.7 + V((seed + 9, 0, 0)))
            v.co *= 1.0 + rough * n + rough * 0.4 * n2
        M = Matrix.Translation(loc) @ Matrix.Diagonal((r * scale[0], r * scale[1], r * scale[2], 1.0))
        self._place(res['verts'], M, m)

    def blade(self, base, yaw, length, width, m, lift=0.7, droop=0.7, seg=7, fold=0.25):
        """A leaf: a strip that rises, then droops, with a V fold along the midrib."""
        bm = self.bm
        i = self.mi(m)
        d = V((math.cos(yaw), math.sin(yaw), 0))
        side = V((-d.y, d.x, 0))
        prev = None
        for k in range(seg + 1):
            t = k / seg
            w = 0.5 * width * math.sin(math.pi * (0.06 + 0.92 * t)) ** 0.7
            c = V(base) + d * (length * t * (1 - 0.18 * t)) + V((0, 0, lift * length * t - droop * length * t * t))
            row = (bm.verts.new(c + side * w + V((0, 0, fold * w))), bm.verts.new(c), bm.verts.new(c - side * w + V((0, 0, fold * w))))
            if prev:
                for a in (0, 1):
                    f = bm.faces.new((prev[a], prev[a + 1], row[a + 1], row[a]))
                    f.material_index = i
            prev = row

    def finish(self, name, loc=(0, 0, 0), yaw=0.0, scale=1.0, bevel=0.0, smooth=True, outline=0.0):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        if smooth and len(me.polygons):
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
            try:
                me.set_sharp_from_angle(angle=rad(46))
            except Exception as e:
                print('WARN sharp', e)
        ob = bpy.data.objects.new(name, me)
        COL.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (0, 0, yaw)
        ob.scale = (scale, scale, scale)
        if bevel > 0:
            md = ob.modifiers.new('bev', 'BEVEL')
            md.width = bevel
            md.segments = 2
            md.limit_method = 'ANGLE'
            md.angle_limit = rad(38)
        if TOON and outline > 0:
            me.materials.append(ink_mat())
            sd = ob.modifiers.new('ink', 'SOLIDIFY')
            sd.thickness = outline
            sd.offset = 1.0
            sd.use_flip_normals = True
            sd.use_rim = False
            sd.material_offset = 64
        return ob

def dup(ob, loc, yaw=0.0, scale=1.0):
    o = ob.copy()
    COL.objects.link(o)
    o.location = loc
    o.rotation_euler = (0, 0, yaw)
    o.scale = (scale, scale, scale)
    return o

def point_light(loc, color, watts, size=0.15):
    L = bpy.data.lights.new('pl', 'POINT')
    L.energy = watts * LIGHT_K
    L.color = color
    L.shadow_soft_size = size
    o = bpy.data.objects.new('pl', L)
    COL.objects.link(o)
    o.location = loc
    return o

# ------------------------------------------------------------------ ground
def clearing(x, y):
    return (x / 11.5) ** 2 + ((y - 0.6) / 6.6) ** 2

def gz(x, y):
    h = 0.27 * noise.noise(V((x * 0.17 + 3.1, y * 0.17 - 1.7, 0.0))) + 0.06 * noise.noise(V((x * 0.75, y * 0.75, 5.0)))
    return h + max(0.0, clearing(x, y) - 1.0) * 0.30

WATER_Z = -0.055

def make_ground():
    nx, ny = 300, 240
    x0, x1, y0, y1 = -36.0, 36.0, -18.0, 40.0
    bm = bmesh.new()
    grid = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for row in grid:
        for v in row:
            v.co.z = gz(v.co.x, v.co.y)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new('ground')
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new('ground', me)
    COL.objects.link(ob)

    m = bpy.data.materials.new('ground')
    nt = ntree(m)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    pos = geo.outputs['Position']
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(pos, sep.inputs[0])
    n_big = nnoise(nt, pos, 0.22, 5.0, 0.6)
    n_mid = nnoise(nt, pos, 1.4, 6.0, 0.65)
    n_fine = nnoise(nt, pos, 9.0, 6.0, 0.7)
    moss_f = nmath(nt, 'MULTIPLY', nmath(nt, 'SUBTRACT', nmath(nt, 'ADD', n_big, nmath(nt, 'MULTIPLY', n_mid, 0.35)), 0.66), 7.0, clamp=True)
    dry_f = nmath(nt, 'MULTIPLY', nmath(nt, 'SUBTRACT', n_mid, 0.5), 4.0, clamp=True)
    wet = nt.nodes.new('ShaderNodeMapRange')
    nt.links.new(sep.outputs[2], wet.inputs[0])
    for i, v in ((1, WATER_Z - 0.01), (2, WATER_Z + 0.16), (3, 1.0), (4, 0.0)):
        wet.inputs[i].default_value = v
    wetv = wet.outputs[0]
    if TOON:
        col = nramp(nt, n_mid, [(0.0, tone(S['dirt'])), (0.47, tone(S['dirt'])), (0.5, tone(S['dry'])), (1.0, tone(S['dry']))], 'CONSTANT')
        col = nmix(nt, nmath(nt, 'GREATER_THAN', moss_f, 0.5), col, tone(S['moss']))
        col = nmix(nt, nmath(nt, 'GREATER_THAN', wetv, 0.45), col, tone(S['mud']))
        nt.links.new(toon_surface(nt, col, 0.5), out.inputs['Surface'])
    else:
        col = nmix(nt, dry_f, tone(S['dirt']), tone(S['dry']))
        col = nmix(nt, nmath(nt, 'MULTIPLY', n_fine, 0.5), col, tone(S['mud']))
        col = nmix(nt, moss_f, col, tone(S['moss']))
        col = nmix(nt, wetv, col, tone(S['mud']))
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(col, b.inputs['Base Color'])
        rough = nmath(nt, 'SUBTRACT', nmath(nt, 'ADD', 0.62, nmath(nt, 'MULTIPLY', n_fine, 0.35)), nmath(nt, 'MULTIPLY', wetv, 0.6), clamp=True)
        nt.links.new(rough, b.inputs['Roughness'])
        bump = nt.nodes.new('ShaderNodeBump')
        setin(bump, 'Strength', 0.55)
        setin(bump, 'Distance', 0.05)
        nt.links.new(nmath(nt, 'ADD', n_fine, nmath(nt, 'MULTIPLY', n_mid, 0.6)), bump.inputs['Height'])
        nt.links.new(bump.outputs[0], b.inputs['Normal'])
        nt.links.new(b.outputs[0], out.inputs['Surface'])
    me.materials.append(m)

    # puddles: one plane; the ground's hollows dip under it
    wm = bpy.data.materials.new('water')
    nt = ntree(wm)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if TOON:
        nt.links.new(toon_surface(nt, (0.03, 0.22, 0.30), 0.8), out.inputs['Surface'])
    else:
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        setin(b, 'Base Color', (0.015, 0.035, 0.03, 1))
        setin(b, 'Roughness', 0.025)
        setin(b, 'Metallic', 0.0)
        setin(b, 'Specular IOR Level', 1.0)
        setin(b, 'Coat Weight', 1.0)
        setin(b, 'Coat Roughness', 0.02)
        nt.links.new(b.outputs[0], out.inputs['Surface'])
    p = Part()
    p.box((72, 58, 0.02), (0, 11, WATER_Z - 0.01), wm)
    p.finish('water', smooth=False)

# ------------------------------------------------------------------ plants, rocks, litter
def leaf_mats():
    return [mat('leaf%d' % i, c, rough=0.42, sss=0.25, grime=0.0) for i, c in enumerate(S['leaf'])]

def make_flora():
    leaves = leaf_mats()
    stem = mat('stem', (0.05, 0.10, 0.04), rough=0.6)
    bulb = mat('bulb', S['bulb'], rough=0.3, emit=S['bulb'], estr=S['bulb_e'], grime=0.0)
    capm = mat('cap', (0.9, 0.16, 0.05), rough=0.35, sss=0.4, grime=0.0)
    capdot = light_mat('capdot', (1.0, 0.75, 0.25), 6.0 if STYLE != 'A' else 2.0)
    rockm = mat('rock', (0.13, 0.13, 0.135), rough=0.85)
    mossm = mat('rockmoss', S['cap'], rough=0.95)
    protos = {'big': [], 'fern': [], 'grass': [], 'bulb': [], 'shroom': [], 'rock': []}
    for v in range(3):
        p = Part()
        n = random.randint(6, 9)
        for k in range(n):
            a = 2 * math.pi * k / n + random.uniform(-0.3, 0.3)
            p.blade((0, 0, 0), a, random.uniform(1.6, 2.7), random.uniform(0.55, 0.95), leaves[(v + k) % 3],
                    lift=random.uniform(0.75, 1.1), droop=random.uniform(0.8, 1.15), seg=9, fold=0.3)
        p.cyl(0.10, 0.06, (0, 0, 0), (0, 0, 0.35), stem)
        protos['big'].append(p.finish('big%d' % v))
    for v in range(3):
        p = Part()
        n = random.randint(9, 13)
        for k in range(n):
            a = 2 * math.pi * k / n + random.uniform(-0.25, 0.25)
            p.blade((0, 0, 0), a, random.uniform(0.6, 1.05), random.uniform(0.13, 0.2), leaves[v], lift=0.95, droop=0.85, seg=6, fold=0.5)
        protos['fern'].append(p.finish('fern%d' % v))
    for v in range(3):
        p = Part()
        for k in range(9):
            a = random.uniform(0, 2 * math.pi)
            b0 = (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), 0)
            p.blade(b0, a, random.uniform(0.22, 0.5), 0.045, leaves[(v + k) % 3], lift=1.7, droop=0.9, seg=4, fold=0.2)
        protos['grass'].append(p.finish('grass%d' % v))
    for v in range(2):
        p = Part()
        h = 0.9 + 0.5 * v
        pts = [V((0.10 * math.sin(i * 0.9), 0.06 * i, h * i / 5)) for i in range(6)]
        for a, b in zip(pts, pts[1:]):
            p.cyl(0.04, 0.035, a, b, stem, seg=8)
        p.sph(0.16 + 0.05 * v, pts[-1] + V((0, 0, 0.12)), bulb, scale=(1, 1, 1.25))
        for k in range(4):
            p.blade(pts[-1], k * math.pi / 2 + 0.4, 0.42, 0.16, leaves[1], lift=0.2, droop=0.9, seg=4)
        protos['bulb'].append(p.finish('bulbp%d' % v, outline=0.02))
    for v in range(2):
        p = Part()
        p.cyl(0.09, 0.06, (0, 0, 0), (0.04, 0, 0.5 + 0.2 * v), mat('stalk', (0.75, 0.68, 0.55), rough=0.6))
        p.sph(0.38 + 0.1 * v, (0.04, 0, 0.5 + 0.2 * v), capm, scale=(1, 1, 0.42))
        for k in range(7):
            a = k * 2.4
            rr = 0.1 + 0.03 * k
            p.sph(0.035, (0.04 + rr * math.cos(a), rr * math.sin(a), 0.5 + 0.2 * v + 0.15 - rr * 0.22), capdot, seg=8)
        protos['shroom'].append(p.finish('shroom%d' % v, outline=0.02))
    for v in range(4):
        p = Part()
        p.blob(1.0, (0, 0, 0.15), rockm, scale=(1.0, 0.8, 0.6), rough=0.33, freq=1.1, sub=4, seed=v * 3.3)
        p.blob(0.72, (0.1, 0.05, 0.42), mossm, scale=(0.95, 0.75, 0.3), rough=0.3, freq=1.6, sub=3, seed=v * 5.1)
        protos['rock'].append(p.finish('rock%d' % v, outline=0.03))
    for group in protos.values():
        for o in group:
            o.location = (0, -200, -50)          # prototypes parked out of sight

    def place(kind, n, cmin, cmax, smin, smax, xr=(-22, 22), yr=(-9, 22)):
        k = 0
        tries = 0
        while k < n and tries < n * 60:
            tries += 1
            x, y = random.uniform(*xr), random.uniform(*yr)
            c = clearing(x, y)
            if not (cmin <= c <= cmax):
                continue
            if gz(x, y) < WATER_Z + 0.02 and kind != 'rock':
                continue
            dup(random.choice(protos[kind]), (x, y, gz(x, y) - 0.02), random.uniform(0, 6.28), random.uniform(smin, smax))
            k += 1

    place('big', int(70 * FLORA[0]), 1.02, 3.2, 0.8, 1.5)
    place('big', int(9 * FLORA[0]), 0.82, 1.02, 0.6, 0.9)
    place('fern', int(130 * FLORA[1]), 0.80, 3.0, 0.8, 1.6)
    place('fern', int(14 * FLORA[1]), 0.25, 0.8, 0.5, 0.8)
    place('grass', int(520 * FLORA[2]), 0.55, 2.6, 0.8, 1.7)
    place('grass', int(150 * FLORA[2]), 0.0, 0.55, 0.6, 1.1)
    place('bulb', int(26 * FLORA[3]), 0.86, 2.2, 0.9, 1.6)
    place('shroom', int(22 * FLORA[4]), 0.78, 2.0, 0.7, 1.5)
    place('rock', int(22 * FLORA[5]), 0.92, 2.6, 0.7, 2.1)
    place('rock', int(5 * FLORA[5]), 0.35, 0.9, 0.3, 0.55)
    # the near edge: big dark leaves that frame the bottom of the picture
    for x in ((-11.5, -8.0, -3.5, 3.0, 7.5, 11.0) if WORLD == 1 else ()):
        dup(random.choice(protos['big']), (x + random.uniform(-0.8, 0.8), -7.4 + random.uniform(-0.4, 0.5), gz(x, -7.2)),
            random.uniform(0, 6.28), random.uniform(1.3, 1.8))
    # trunk bases beyond the clearing
    bark = mat('bark', (0.07, 0.045, 0.03), rough=0.9)
    for (x, y, r) in (((-13.5, 9.5, 1.3), (-4.0, 12.5, 1.6), (6.5, 12.0, 1.2), (14.0, 8.0, 1.5), (-16.5, 1.0, 1.2), (16.5, -1.5, 1.4), (12.0, 15.0, 1.7), (-10, 16, 1.5)) if WORLD == 1 else ()):
        p = Part()
        p.cyl(r * 1.25, r * 0.9, (0, 0, -0.3), (0, 0, 2.2), bark, seg=18)
        p.cyl(r * 0.9, r * 0.8, (0, 0, 2.2), (0.3, 0.2, 9.0), bark, seg=18)
        for k in range(6):
            a = k * 1.05 + random.uniform(-0.2, 0.2)
            p.cyl(r * 0.42, 0.08, (math.cos(a) * r * 0.7, math.sin(a) * r * 0.7, 1.0), (math.cos(a) * r * 2.6, math.sin(a) * r * 2.6, -0.1), bark, seg=8)
        o = p.finish('trunk', loc=(x, y, gz(x, y)), outline=0.04)

    # litter and pebbles, one mesh each
    lit = [mat('lit0', (0.30, 0.13, 0.02), rough=0.7), mat('lit1', (0.36, 0.26, 0.04), rough=0.7), mat('lit2', (0.10, 0.17, 0.03), rough=0.7)]
    if WORLD != 1:
        lit = [mat('lit0', S['dry'], rough=0.8)] * 3
    p = Part()
    for _ in range(900):
        x, y = random.uniform(-15, 15), random.uniform(-8, 10)
        if gz(x, y) < WATER_Z + 0.01:
            continue
        p.sph(1.0, (x, y, gz(x, y) + 0.012), random.choice(lit), scale=(random.uniform(0.05, 0.11), random.uniform(0.03, 0.05), 0.006),
              rot=(random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.28)), seg=6)
    p.finish('litter')
    p = Part()
    peb = mat('pebble', (0.16, 0.15, 0.14), rough=0.8)
    for _ in range(420):
        x, y = random.uniform(-15, 15), random.uniform(-8, 10)
        s = random.uniform(0.03, 0.11)
        p.sph(1.0, (x, y, gz(x, y) + s * 0.3), peb, scale=(s, s * random.uniform(0.6, 1.0), s * 0.55), rot=(0, 0, random.uniform(0, 6.28)), seg=6)
    p.finish('pebbles')

# ------------------------------------------------------------------ heroes
def hero(color, weapon, pos, yaw, stride):
    pc = PLAYERS[color]
    k, hs, ps, gs = S['limb'], S['head'], S['pad'], S['gun']
    if STYLE == 'A':
        col = mat('pA_' + color, (0.16, 0.17, 0.13), rough=0.55, metal=0.3)     # drab plate; the colour lives in trim and light
        trim = mat('ptrim_' + color, tone(pc, 0.9, 0.8), rough=0.45, raw=True)
    else:
        col = mat('p_' + color, pc, rough=0.32, coat=0.5, grime=0.0)
        trim = col
    arm = mat('armor', (0.055, 0.06, 0.075), rough=0.42, metal=0.6)
    arm2 = mat('armor2', (0.22, 0.24, 0.27), rough=0.4, metal=0.5)
    gunm = mat('gun', (0.03, 0.033, 0.04), rough=0.3, metal=1.0)
    glow = mat('pglow_' + color, pc, rough=0.3, emit=pc, estr=9.0, grime=0.0, raw=True)
    brass = mat('brass', (0.9, 0.55, 0.12), rough=0.25, metal=1.0, grime=0.0)
    white = mat('white', (0.78, 0.79, 0.82), rough=0.35, coat=0.4)
    P = Part()
    for sy, ph in ((0.21, stride), (-0.21, -stride)):
        fx = ph * 0.36
        P.box((0.40, 0.25, 0.20), (fx + 0.06, sy, 0.10), arm)
        P.cyl(0.125 * k, 0.135 * k, (fx, sy, 0.18), (fx * 0.5, sy, 0.62), arm2)
        P.sph(0.15 * k, (fx * 0.5 + 0.05, sy, 0.62), trim)
        P.cyl(0.155 * k, 0.17 * k, (fx * 0.5, sy, 0.62), (0, sy * 0.9, 1.0), arm)
    P.box((0.40, 0.58, 0.26), (0, 0, 1.06), arm)
    P.box((0.46, 0.60, 0.56), (0.02, 0, 1.46), col, taper=(1.15, 1.32))
    P.box((0.16, 0.42, 0.30), (0.27, 0, 1.52), arm2, taper=(1.0, 1.2))
    P.box((0.05, 0.16, 0.10), (0.36, 0, 1.56), glow)
    # weapon-specific hand targets (local, +X is the aim)
    hands = {'minigun': ((0.34, -0.30, 1.22), (0.78, -0.10, 1.30)),
             'rocket': ((0.30, -0.44, 1.70), (0.70, -0.30, 1.72)),
             'flame': ((0.32, -0.28, 1.25), (0.80, -0.12, 1.28)),
             'tesla': ((0.32, -0.28, 1.28), (0.76, -0.10, 1.32))}[weapon]
    for sy, hand in ((-1, hands[0]), (1, hands[1])):
        sh = V((0.0, sy * 0.50, 1.62))
        hd = V(hand)
        el = (sh + hd) * 0.5 + V((-0.08, sy * 0.20, -0.14))
        P.cyl(0.12 * k, 0.11 * k, sh, el, arm)
        P.cyl(0.12 * k, 0.14 * k, el, hd, trim)
        P.sph(0.13 * k, hd, arm2)
        # pauldron: two stacked plates tilted out, the top one in the player's colour, with a white stripe
        tilt = (-sy * 0.38, 0, 0)
        P.box((0.52 * ps, 0.46 * ps, 0.16), sh + V((0, sy * 0.10, 0.05)), arm, rot=tilt, taper=(0.82, 0.78))
        P.box((0.46 * ps, 0.40 * ps, 0.15), sh + V((0, sy * 0.12, 0.17)), trim, rot=tilt, taper=(0.74, 0.72))
        P.box((0.10, 0.31 * ps, 0.05), sh + V((0.02, sy * 0.13, 0.26)), white, rot=tilt)
        P.sph(0.06, sh + V((0.2 * ps, sy * 0.16, 0.12)), glow, seg=8)
    P.cyl(0.10, 0.10, (0.02, 0, 1.72), (0.03, 0, 1.86), arm)
    hz = 1.86 + 0.2 * hs
    P.sph(0.25 * hs, (0.04, 0, hz), col if STYLE != 'A' else arm2, scale=(1.14, 1.0, 0.92))
    P.box((0.14, 0.40 * hs, 0.11 * hs), (0.04 + 0.2 * hs, 0, hz - 0.01), glow)              # visor
    P.box((0.52 * hs, 0.075, 0.17), (-0.03, 0, hz + 0.2 * hs), white if STYLE != 'A' else trim, taper=(0.7, 1.0))   # crest: shows the facing from above
    P.box((0.18, 0.54 * hs, 0.11), (-0.02, 0, hz - 0.13 * hs), arm)
    if weapon != 'flame':
        P.box((0.34, 0.60, 0.56), (-0.40, 0, 1.52), arm)
        P.box((0.26, 0.44, 0.05), (-0.40, 0, 1.82), col)
        for sy in (-0.17, 0.17):
            P.box((0.05, 0.14, 0.14), (-0.585, sy, 1.60), glow)
    G = V((0.45, -0.24, 1.25))
    muzzle = None
    if weapon == 'minigun':
        P.box((0.56 * gs, 0.26, 0.30), G + V((0.12, 0, 0)), gunm)
        P.box((0.30, 0.10, 0.08), G + V((0.10, 0, 0.19)), arm2)
        for b in range(6):
            a = b * math.pi / 3
            off = V((0, 0.08 * math.cos(a), 0.08 * math.sin(a)))
            P.cyl(0.03, 0.03, G + V((0.38, 0, 0)) + off, G + V((0.38 + 0.98 * gs, 0, 0)) + off, arm2, seg=8)
        for x in (0.62, 0.38 + 0.92 * gs):
            P.cyl(0.125, 0.125, G + V((x, 0, 0)), G + V((x + 0.06, 0, 0)), gunm, seg=16)
        P.cyl(0.24, 0.24, G + V((0.08, 0.02, -0.42)), G + V((0.08, 0.02, -0.14)), trim, seg=18)
        P.cyl(0.26, 0.26, G + V((0.08, 0.02, -0.31)), G + V((0.08, 0.02, -0.25)), brass, seg=18)
        muzzle = G + V((0.42 + 0.98 * gs, 0, 0))
    elif weapon == 'rocket':
        T = V((0, -0.44, 1.92))
        P.cyl(0.15 * gs, 0.15 * gs, T + V((-0.62, 0, 0)), T + V((1.05, 0, 0)), gunm, seg=18)
        P.cyl(0.21 * gs, 0.15 * gs, T + V((-0.80, 0, 0)), T + V((-0.60, 0, 0)), arm2, seg=18)
        P.cyl(0.15 * gs, 0.20 * gs, T + V((1.0, 0, 0)), T + V((1.16, 0, 0)), arm2, seg=18)
        P.cyl(0.165 * gs, 0.165 * gs, T + V((0.1, 0, 0)), T + V((0.3, 0, 0)), trim, seg=18)
        P.box((0.22, 0.07, 0.14), T + V((0.5, 0, 0.2)), arm2)
        P.box((0.10, 0.08, 0.26), T + V((0.3, 0.05, -0.24)), gunm)
        muzzle = T + V((1.2, 0, 0))
    elif weapon == 'flame':
        tank = mat('tank', (0.75, 0.05, 0.03), rough=0.3, coat=0.6, grime=0.3)
        for sy in (-0.17, 0.17):
            P.cyl(0.165, 0.165, (-0.40, sy, 1.16), (-0.40, sy, 1.80), tank, seg=16)
            P.sph(0.165, (-0.40, sy, 1.80), tank)
            P.cyl(0.05, 0.05, (-0.40, sy, 1.95), (-0.40, sy, 2.02), brass, seg=8)
        P.box((0.14, 0.50, 0.12), (-0.40, 0, 1.45), arm2)
        P.box((0.50 * gs, 0.17, 0.22), G + V((0.1, 0, 0)), gunm)
        P.cyl(0.055, 0.055, G + V((0.3, 0, 0.02)), G + V((0.3 + 0.95 * gs, 0, 0.02)), arm2, seg=10)
        P.cyl(0.10, 0.085, G + V((0.95 * gs + 0.05, 0, 0.02)), G + V((0.95 * gs + 0.34, 0, 0.02)), gunm, seg=12)
        P.cyl(0.03, 0.03, G + V((0.5, 0, -0.07)), G + V((0.95 * gs + 0.3, 0, -0.07)), brass, seg=8)
        P.cyl(0.035, 0.035, (-0.32, -0.17, 1.2), G + V((0.0, 0, -0.1)), gunm, seg=8)
        muzzle = G + V((0.95 * gs + 0.36, 0, 0.02))
    else:  # tesla
        coil = light_mat('coil', (0.25, 0.75, 1.0), 30.0)
        P.box((0.44 * gs, 0.22, 0.26), G + V((0.08, 0, 0)), gunm)
        P.cyl(0.045, 0.045, G + V((0.25, 0, 0)), G + V((0.25 + 0.92 * gs, 0, 0)), arm2, seg=10)
        for x in (0.5, 0.72, 0.94):
            P.cyl(0.16, 0.16, G + V((x * gs, 0, 0)), G + V((x * gs + 0.05, 0, 0)), brass, seg=18)
        P.sph(0.11, G + V((0.27 + 0.92 * gs, 0, 0)), coil)
        for sy in (-0.15, 0.15):
            P.box((0.22, 0.06, 0.16), G + V((0.06, sy, 0.02)), coil)
        muzzle = G + V((0.30 + 0.92 * gs, 0, 0))
    z = gz(pos[0], pos[1])
    ob = P.finish('hero_' + color, loc=(pos[0], pos[1], z), yaw=yaw, scale=HERO_SCALE, bevel=0.018, outline=0.035)
    R = Matrix.Rotation(yaw, 3, 'Z')
    # the ring under each player, in their colour
    cu = bpy.data.curves.new('ring', 'CURVE')
    cu.dimensions = '3D'
    spl = cu.splines.new('POLY')
    spl.points.add(47)
    for i in range(48):
        a = i * math.pi / 24
        x, y = pos[0] + math.cos(a) * 1.05, pos[1] + math.sin(a) * 1.05
        spl.points[i].co = (x, y, max(gz(x, y), WATER_Z) + 0.05, 1.0)
    spl.use_cyclic_u = True
    cu.bevel_depth = 0.028
    cu.materials.append(light_mat('ring_' + color, pc, 22.0))
    COL.objects.link(bpy.data.objects.new('ring', cu))
    return ob, V((pos[0], pos[1], z)) + R @ (muzzle * HERO_SCALE)

# ------------------------------------------------------------------ aliens
def alien_mats():
    shell = mat('chitin', S['chitin'], rough=0.22, coat=0.8 if STYLE == 'B' else 0.3, metal=0.0)
    shell2 = mat('chitin2', S['chitin2'], rough=0.3, coat=0.5)
    flesh = mat('flesh', S['flesh'], rough=0.35, sss=0.5, grime=0.0)
    sac = mat('sac', S['flesh'], rough=0.2, sss=0.6, emit=S['glow'], estr=2.6, grime=0.0)
    eye = light_mat('eye', S['glow'], 18.0)
    bone = mat('bone', (0.72, 0.66, 0.5), rough=0.4, grime=0.2)
    return shell, shell2, flesh, sac, eye, bone

def skitter(phase):
    shell, shell2, flesh, sac, eye, bone = alien_mats()
    P = Part()
    P.sph(1.0, (0, 0, 0.34), shell, scale=(0.52, 0.36, 0.22))
    P.sph(1.0, (-0.12, 0, 0.42), shell2, scale=(0.36, 0.28, 0.17))
    P.sph(0.17, (0.46, 0, 0.30), shell2, scale=(1.2, 1.0, 0.8))
    for sy in (-1, 1):
        P.cyl(0.05, 0.005, (0.56, sy * 0.10, 0.27), (0.86, sy * 0.05, 0.20), bone, seg=8)
        P.sph(0.035, (0.56, sy * 0.10, 0.37), eye, seg=8)
        P.sph(0.025, (0.50, sy * 0.15, 0.40), eye, seg=8)
        for i, lx in enumerate((0.28, 0.0, -0.28)):
            sw = math.sin(phase + i * 2.1 + (0 if sy > 0 else math.pi)) * 0.14
            hip = V((lx, sy * 0.26, 0.32))
            knee = V((lx + sw * 0.5 + 0.06 * (1 - i), sy * 0.58, 0.56))
            foot = V((lx + sw + 0.14 * (1 - i), sy * 0.80, 0.0))
            P.cyl(0.05, 0.04, hip, knee, shell, seg=8)
            P.cyl(0.04, 0.012, knee, foot, shell2, seg=8)
    for i, x in enumerate((0.12, -0.10, -0.30)):
        P.cyl(0.05, 0.004, (x, 0, 0.50), (x - 0.10, 0, 0.74 - 0.05 * i), bone, seg=8)
    P.sph(0.17, (-0.48, 0, 0.36), sac, scale=(1.15, 1, 0.9))
    return P.finish('skitter', loc=(0, -200, -50), outline=0.028)

def spitter():
    shell, shell2, flesh, sac, eye, bone = alien_mats()
    P = Part()
    P.sph(1.0, (0, 0, 0.95), shell, scale=(0.45, 0.36, 0.34))
    P.sph(0.48, (-0.55, 0, 1.25), sac, scale=(1.1, 1.0, 1.0))
    P.sph(0.2, (-0.25, 0.25, 1.25), sac)
    P.sph(0.2, (-0.25, -0.25, 1.25), sac)
    pts = [V((0.3, 0, 1.05)), V((0.55, 0, 1.4)), V((0.85, 0, 1.55)), V((1.1, 0, 1.45))]
    for a, b in zip(pts, pts[1:]):
        P.cyl(0.14, 0.12, a, b, flesh, seg=10)
        P.sph(0.13, b, flesh, seg=10)
    P.sph(0.2, (1.2, 0, 1.42), shell2, scale=(1.25, 0.9, 0.8))
    P.cyl(0.11, 0.14, (1.3, 0, 1.40), (1.5, 0, 1.36), bone, seg=10)
    for sy in (-1, 1):
        P.sph(0.04, (1.25, sy * 0.15, 1.52), eye, seg=8)
        for lx in (0.25, -0.25):
            hip = V((lx, sy * 0.28, 0.9))
            knee = V((lx * 1.6, sy * 0.75, 1.25))
            foot = V((lx * 2.0, sy * 0.95, 0.0))
            P.cyl(0.08, 0.06, hip, knee, shell, seg=8)
            P.cyl(0.06, 0.015, knee, foot, shell2, seg=8)
    return P.finish('spitter', loc=(0, -200, -50), outline=0.03)

def brute(pos, yaw):
    shell, shell2, flesh, sac, eye, bone = alien_mats()
    P = Part()
    hide = mat('hide', tuple(x * 0.55 for x in S['chitin2']), rough=0.45, sss=0.2)
    P.sph(1.0, (0, 0, 1.75), hide, scale=(1.55, 1.2, 1.0))
    for i, x in enumerate((0.95, 0.25, -0.5, -1.2)):
        sc = 1.0 - 0.14 * i
        P.sph(1.0, (x, 0, 2.3 - 0.16 * i), shell, scale=(0.62 * sc, 1.25 * sc, 0.5 * sc), rot=(0, -0.3, 0))
        for sy in (-0.65, 0, 0.65):
            P.cyl(0.14 * sc, 0.01, (x, sy * sc, 2.55 - 0.16 * i), (x - 0.25, sy * sc * 1.15, 3.1 - 0.2 * i - abs(sy) * 0.3), bone, seg=8)
    for i, x in enumerate((0.6, -0.15, -0.85)):
        for sy in (-1, 1):
            P.sph(0.26, (x, sy * 0.95, 2.05 - 0.1 * i), sac)
    P.box((0.9, 0.85, 0.6), (1.75, 0, 1.35), shell2, taper=(0.8, 0.7), rot=(0, 0.25, 0))
    P.box((0.7, 0.6, 0.2), (1.85, 0, 0.98), bone, taper=(0.9, 0.9), rot=(0, 0.35, 0))
    for sy in (-1, 1):
        for i in range(3):
            P.sph(0.06, (2.08, sy * (0.14 + 0.13 * i), 1.52 + 0.04 * i), eye, seg=8)
        P.cyl(0.12, 0.01, (2.05, sy * 0.33, 1.0), (2.5, sy * 0.22, 0.72), bone, seg=8)
        sh = V((1.05, sy * 1.15, 1.9))
        el = V((1.7, sy * 1.9, 1.35))
        hd = V((2.5, sy * 1.6, 0.42))
        P.cyl(0.38, 0.34, sh, el, hide, seg=14)
        P.sph(0.42, el, shell, scale=(1, 1, 1))
        P.cyl(0.40, 0.48, el, hd, shell2, seg=14)
        P.sph(0.5, hd, shell)
        for c in (-0.3, 0, 0.3):
            P.cyl(0.13, 0.01, hd + V((0.25, c, -0.05)), hd + V((0.95, c * 1.5, -0.35)), bone, seg=8)
        hip = V((-1.0, sy * 0.9, 1.4))
        kn = V((-1.3, sy * 1.5, 1.0))
        ft = V((-1.0, sy * 1.6, 0.0))
        P.cyl(0.36, 0.3, hip, kn, hide, seg=12)
        P.cyl(0.3, 0.22, kn, ft, shell2, seg=12)
        P.sph(0.3, ft + V((0.1, 0, 0.1)), shell, scale=(1.4, 1, 0.6))
    P.cyl(0.4, 0.05, (-1.5, 0, 1.6), (-2.5, 0, 1.0), shell2, seg=12)
    return P.finish('brute', loc=(pos[0], pos[1], gz(pos[0], pos[1])), yaw=yaw, bevel=0.03, outline=0.05)

# ------------------------------------------------------------------ effects
def fire_ball(loc, r, heat, k, puff_mats=None):
    if TOON:
        p = Part()
        p.blob(r * 0.80, (0, 0, 0), puff_mats[0 if heat > 0.6 else 1], rough=0.28, freq=1.6, seed=loc[0] * 3 + loc[1])
        return p.finish('puff', loc=loc, outline=0.035)
    key = 'fire_%.1f_%d' % (heat, k)
    if key not in MATS:
        MATS[key] = volume_mat(key, 'fire', k=k * FIRE_K, heat=heat, nscale=1.7)
    p = Part()
    res = bmesh.ops.create_icosphere(p.bm, subdivisions=2, radius=1.0)
    p._place(res['verts'], Matrix.Identity(4), MATS[key])
    o = p.finish('fire', loc=loc, smooth=False)
    o.scale = (r, r, r)
    return o

def smoke_ball(loc, r, k=6.0):
    if TOON:
        p = Part()
        p.blob(r * 0.36, (0, 0, 0), mat('puffsmoke', (0.42, 0.40, 0.46), rough=1.0), rough=0.3, freq=1.4, seed=loc[0] + loc[2])
        return p.finish('spuff', loc=loc, outline=0.035)
    key = 'smoke_%d' % int(k * 10)
    if key not in MATS:
        MATS[key] = volume_mat(key, 'smoke', k=k, nscale=1.3)
    p = Part()
    res = bmesh.ops.create_icosphere(p.bm, subdivisions=2, radius=1.0)
    p._place(res['verts'], Matrix.Identity(4), MATS[key])
    o = p.finish('smoke', loc=loc, smooth=False)
    o.scale = (r, r, r)
    return o

def muzzle_flash(p, yaw, color, size=1.0, watts=2600):
    m = light_mat('flash_%d' % int(color[2] * 100), color, 90.0)
    P = Part()
    d = V((math.cos(yaw), math.sin(yaw), 0))
    P.sph(0.16 * size, p + d * 0.1, m, scale=(1.5, 1, 1), rot=(0, 0, yaw))
    P.cyl(0.13 * size, 0.0, p, p + d * 0.95 * size, m, seg=8)
    for a in (-1.0, -0.5, 0.5, 1.0):
        e = V((math.cos(yaw + a), math.sin(yaw + a), 0.25 * math.sin(a * 5)))
        P.cyl(0.07 * size, 0.0, p + d * 0.05, p + e * 0.55 * size, m, seg=6)
    P.cyl(0.06 * size, 0.0, p, p + V((0, 0, 0.5 * size)), m, seg=6)
    P.finish('flash', smooth=False)
    point_light(p + d * 0.4 + V((0, 0, 0.25)), color, watts, 0.2)

def bolt(p0, p1, m, jag=0.28, n=10, depth=0.035):
    cu = bpy.data.curves.new('bolt', 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(n)
    for i in range(n + 1):
        t = i / n
        q = p0.lerp(p1, t)
        if 0 < i < n:
            q = q + V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.6, 0.6))) * jag
        sp.points[i].co = (q.x, q.y, q.z, 1.0)
    cu.bevel_depth = depth
    cu.bevel_resolution = 2
    cu.materials.append(m)
    o = bpy.data.objects.new('bolt', cu)
    COL.objects.link(o)
    return o

def goo(center, r, m):
    P = Part()
    for _ in range(random.randint(5, 9)):
        a = random.uniform(0, 6.28)
        d = random.uniform(0, r)
        s = random.uniform(0.12, 0.45) * r
        x, y = center[0] + math.cos(a) * d, center[1] + math.sin(a) * d
        P.sph(1.0, (x, y, gz(x, y) + 0.012), m, scale=(s, s * random.uniform(0.6, 1.0), 0.018), rot=(0, 0, a), seg=10)
    P.finish('goo')

def scorch(center, r):
    m = MATS.get('scorch')
    if m is None:
        m = bpy.data.materials.new('scorch')
        nt = ntree(m)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        tc = nt.nodes.new('ShaderNodeTexCoord')
        ln = nt.nodes.new('ShaderNodeVectorMath')
        ln.operation = 'LENGTH'
        nt.links.new(tc.outputs['Object'], ln.inputs[0])
        nz = nnoise(nt, tc.outputs['Object'], 5.0, 4.0, 0.6)
        f = nmath(nt, 'SUBTRACT', nmath(nt, 'ADD', ln.outputs['Value'], nmath(nt, 'MULTIPLY', nz, 0.5)), 0.55)
        f = nmath(nt, 'ADD', nmath(nt, 'MULTIPLY', nmath(nt, 'MULTIPLY', f, 2.2, clamp=True), 0.72), 0.28)
        d = nt.nodes.new('ShaderNodeBsdfDiffuse')
        setin(d, 'Color', (0.006, 0.005, 0.005, 1))
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(f, mx.inputs[0])
        nt.links.new(d.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])
        MATS['scorch'] = m
    P = Part()
    res = bmesh.ops.create_circle(P.bm, cap_ends=True, cap_tris=True, segments=28, radius=1.0)
    P._place(res['verts'], Matrix.Identity(4), m)
    o = P.finish('scorch', loc=(center[0], center[1], gz(center[0], center[1]) + 0.05), smooth=False)
    o.scale = (r, r, 1)

# ------------------------------------------------------------------ build
make_ground()
make_flora()
if WORLD == 2:        # wrecked hulls and plate on the salt
    rust = mat('rust', (0.33, 0.11, 0.035), rough=0.75, metal=0.3, grime=0.6)
    plate = mat('plate', (0.20, 0.21, 0.23), rough=0.5, metal=0.8, grime=0.5)
    for _ in range(26):
        x, y = random.uniform(-22, 22), random.uniform(-8, 20)
        if not 1.05 <= clearing(x, y) <= 3.0:
            continue
        P = Part()
        w, d, h = random.uniform(2, 6), random.uniform(1.5, 3), random.uniform(1.2, 3.2)
        P.box((w, d, h), (0, 0, h * 0.42), rust, rot=(random.uniform(-0.15, 0.15), random.uniform(-0.2, 0.2), 0), taper=(random.uniform(0.7, 1), 0.9))
        P.box((w * 0.5, d * 1.05, 0.3), (0, 0, h * 0.5), plate)
        P.cyl(0.25, 0.25, (w * 0.3, 0, h * 0.8), (w * 0.3, 0, h * 0.8 + random.uniform(1, 3)), plate, seg=8)
        P.finish('wreck', loc=(x, y, gz(x, y)), yaw=random.uniform(0, 6.28), bevel=0.05, outline=0.05)
if WORLD == 3:        # fuel tanks and work lamps in the snow
    tank = mat('tankw', (0.75, 0.78, 0.82), rough=0.45, metal=0.2, grime=0.2)
    stripe = mat('stripe', (0.9, 0.25, 0.03), rough=0.5, grime=0.2)
    lampm = light_mat('lamp', (1.0, 0.5, 0.12), 60.0)
    pole = mat('pole', (0.08, 0.09, 0.1), rough=0.5, metal=0.8)
    for (x, y, r) in ((-14, 10, 3.0), (-5, 13.5, 2.6), (5.5, 13, 3.2), (14.5, 8.5, 2.8), (-17, 0, 2.6), (17.5, -2, 3.0)):
        P = Part()
        P.cyl(r, r, (0, 0, -0.2), (0, 0, 4.2), tank, seg=24)
        P.cyl(r * 1.02, r * 1.02, (0, 0, 2.6), (0, 0, 3.1), stripe, seg=24)
        P.cyl(r, r * 0.6, (0, 0, 4.2), (0, 0, 4.9), tank, seg=24)
        P.finish('tank', loc=(x, y, gz(x, y)), bevel=0.04, outline=0.05)
    for (x, y) in ((-9.5, 7.5), (9.5, 7.0), (-11, -4.5), (11.5, -4.0), (0.5, 9.5)):
        P = Part()
        P.cyl(0.09, 0.07, (0, 0, 0), (0, 0, 3.6), pole, seg=8)
        P.box((0.5, 0.3, 0.2), (0.15, 0, 3.6), lampm)
        P.finish('lamp', loc=(x, y, gz(x, y)), outline=0.02)
        point_light((x + 0.2, y - 0.3, gz(x, y) + 3.3), (1.0, 0.5, 0.12), 3800, 0.3)

heroes = {}
specs = [('orange', 'minigun', (-2.7, 0.7), rad(13), 0.6), ('blue', 'tesla', (0.3, 3.0), rad(58), -0.5),
         ('yellow', 'flame', (1.3, -1.9), rad(-10), 0.4), ('lime', 'rocket', (-4.6, -2.0), rad(28), -0.7)]
for c, w, pos, yaw, st in specs:
    heroes[c] = (*hero(c, w, pos, yaw, st), yaw, pos)

sk = [skitter(ph) for ph in (0.0, 1.3, 2.6, 4.0)]
sp = spitter()
hero_xy = [V((s[2][0], s[2][1])) for s in specs]
skit_pos = []
tries = 0
while len(skit_pos) < 46 and tries < 5000:
    tries += 1
    a = rad(random.uniform(-62, 128))
    r = random.uniform(3.4, 12.5) ** 1.0
    p = V((0.2 + math.cos(a) * r * 1.15, 0.4 + math.sin(a) * r * 0.72))
    if p.x < -6 or p.y > 8.2 or p.y < -6 or p.x > 13:
        continue
    if (p - V((7.6, 4.4))).length < 3.2:
        continue
    if any((p - q).length < 0.95 for q in skit_pos) or any((p - h).length < 2.0 for h in hero_xy):
        continue
    skit_pos.append(p)
for p in (V((-8.2, -3.4)), V((-9.3, -1.9)), V((-7.4, -5.0)), V((-10.4, -4.0)), V((-6.6, 5.6)), V((-8.0, 6.6))):
    skit_pos.append(p)
for p in skit_pos:
    tgt = min(hero_xy, key=lambda h: (h - p).length)
    yaw = math.atan2(tgt.y - p.y, tgt.x - p.x) + random.uniform(-0.3, 0.3)
    dup(random.choice(sk), (p.x, p.y, gz(p.x, p.y)), yaw, random.choice((0.85, 1.0, 1.0, 1.15, 1.3, 1.55)))
spit_pos = [V((3.2, 6.9)), V((6.2, 7.6)), V((10.6, 1.6)), V((-2.2, 7.4)), V((11.4, -3.0))]
for p in spit_pos:
    tgt = min(hero_xy, key=lambda h: (h - p).length)
    dup(sp, (p.x, p.y, gz(p.x, p.y)), math.atan2(tgt.y - p.y, tgt.x - p.x), random.uniform(1.0, 1.2))
BR = V((7.7, 4.5))
brute(BR, math.atan2(0.6 - BR.y, -2.0 - BR.x))

shell, shell2, flesh, sac, eye, bone = alien_mats()
goo_m = mat('goo', tuple(x * 0.45 for x in S['flesh']), rough=0.06, coat=1.0, emit=S['glow'], estr=0.25, grime=0.0)
for _ in range(16):
    a = rad(random.uniform(-50, 120))
    r = random.uniform(2.2, 5.5)
    goo((0.0 + math.cos(a) * r, 0.5 + math.sin(a) * r * 0.75), random.uniform(0.35, 0.8), goo_m)
# gibs: loose legs and shell bits
P = Part()
for _ in range(34):
    a = rad(random.uniform(-50, 120))
    r = random.uniform(2.0, 5.5)
    x, y = math.cos(a) * r, 0.5 + math.sin(a) * r * 0.75
    z = gz(x, y) + 0.05
    b = random.uniform(0, 6.28)
    if random.random() < 0.6:
        P.cyl(0.045, 0.012, (x, y, z), (x + math.cos(b) * 0.45, y + math.sin(b) * 0.45, z + 0.03), shell2, seg=6)
    else:
        P.sph(1.0, (x, y, z + 0.03), shell, scale=(0.2, 0.14, 0.07), rot=(0.4, 0.2, b), seg=8)
P.finish('gibs', outline=0.02)

# ---- minigun: flash, tracers, casings, sparks
ob, mz, yaw, pos = heroes['orange']
tr_m = light_mat('tracer', (1.0, 0.72, 0.25), 70.0)
muzzle_flash(mz, yaw, (1.0, 0.72, 0.3), 1.15, 3200)
P = Part()
for i in range(11):
    a = yaw + random.uniform(-0.05, 0.05)
    d0 = 1.0 + i * 0.95 + random.uniform(0, 0.4)
    L = random.uniform(1.0, 1.9)
    d = V((math.cos(a), math.sin(a), random.uniform(-0.03, 0.0)))
    P.cyl(0.03, 0.02, mz + d * d0, mz + d * (d0 + L), tr_m, seg=6)
P.finish('tracers', smooth=False)
brass_m = mat('brass', (0.9, 0.55, 0.12), rough=0.25, metal=1.0, grime=0.0)
P = Part()
for _ in range(420):
    a = yaw - rad(95) + random.gauss(0, 0.8)
    r = abs(random.gauss(0.2, 1.1)) + 0.35
    x, y = pos[0] + math.cos(a) * r, pos[1] + math.sin(a) * r
    b = random.uniform(0, 6.28)
    z = gz(x, y) + 0.03
    P.cyl(0.028, 0.028, (x, y, z), (x + math.cos(b) * 0.11, y + math.sin(b) * 0.11, z + random.uniform(0, 0.02)), brass_m, seg=6)
for i in range(7):   # casings in the air
    t = i / 6
    q = mz + V((-0.9 - 0.25 * i * math.cos(yaw) + 0.3 * math.sin(yaw) * i * 0.3, -0.25 - 0.28 * i, 0.25 + 0.5 * math.sin(t * 3.0)))
    P.cyl(0.03, 0.03, q, q + V((0.07, 0.08, 0.05)), brass_m, seg=6)
P.finish('casings')
spark_m = light_mat('spark', (1.0, 0.8, 0.4), 60.0)
hitdir = V((math.cos(yaw), math.sin(yaw), 0))
for dist in (5.2, 8.4):
    hp = mz + hitdir * dist + V((0, 0, -0.5))
    P = Part()
    for _ in range(12):
        e = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.1, 1))).normalized()
        P.cyl(0.02, 0.0, hp, hp + e * random.uniform(0.25, 0.7), spark_m, seg=5)
    P.sph(0.12, hp, spark_m, seg=8)
    P.finish('sparks', smooth=False)
    point_light(hp + V((0, 0, 0.3)), (1.0, 0.6, 0.25), 700, 0.1)
    goo((hp.x + 0.3, hp.y + 0.1), 0.5, goo_m)

# ---- flamethrower
ob, mz, yaw, pos = heroes['yellow']
puffs = [light_mat('puff_hot', (1.0, 0.75, 0.2), 14.0), light_mat('puff_cool', (1.0, 0.25, 0.03), 8.0)] if TOON else None
d = V((math.cos(yaw), math.sin(yaw), 0))
side = V((-d.y, d.x, 0))
n = 13
for i in range(n):
    t = i / (n - 1)
    r = 0.26 + 1.15 * t ** 0.9
    q = mz + d * (0.25 + 5.6 * t) + side * (0.30 * math.sin(i * 1.7) * t) + V((0, 0, 0.05 + 0.45 * t * t))
    fire_ball(q, r, 1.0 if t < 0.66 else 0.4, 120 if t < 0.3 else (70 if t < 0.7 else 34), puffs)
for t in (0.85, 1.0):
    q = mz + d * (0.25 + 6.0 * t) + V((0, 0, 1.0 + 0.8 * t))
    smoke_ball(q, 0.8 + 0.3 * t, 1.6)
for t, w in ((0.12, 1500), (0.45, 2600), (0.8, 1800)):
    point_light(mz + d * (5.6 * t) + V((0, 0, 0.7)), (1.0, 0.42, 0.08), w, 0.5)
scorch((mz + d * 3.6).to_2d(), 2.6)
# three skitters caught in it
for t, off in ((0.42, 0.5), (0.63, -0.6), (0.86, 0.35)):
    q = mz + d * (5.6 * t) + side * off
    dup(sk[1], (q.x, q.y, gz(q.x, q.y)), yaw + math.pi + random.uniform(-0.5, 0.5), 1.15)

# ---- tesla
ob, mz, yaw, pos = heroes['blue']
bolt_m = light_mat('boltm', (0.35, 0.8, 1.0), 150.0)
t1 = V((spit_pos[0].x - 0.3, spit_pos[0].y - 0.2, 1.3))
chain = [mz, t1, V((5.0, 5.6, 0.5)), V((6.2, 7.5, 1.3)), V((3.6, 8.3, 0.5))]
for a, b in zip(chain, chain[1:]):
    bolt(a, b, bolt_m, jag=0.22, n=max(6, int((b - a).length * 2.4)), depth=0.04)
    bolt(a.lerp(b, 0.45), a.lerp(b, 0.7) + V((random.uniform(-1, 1), random.uniform(-1, 1), 0.4)) * 0.9, bolt_m, jag=0.15, n=5, depth=0.02)
    point_light(b + V((0, 0, 0.3)), (0.3, 0.7, 1.0), 2600, 0.1)
    P = Part()
    P.sph(0.2, b, bolt_m, seg=8)
    P.finish('arc', smooth=False)
point_light(mz + V((0, 0, 0.2)), (0.3, 0.7, 1.0), 1800, 0.1)

# ---- rocket: one in flight with a smoke trail, one bursting on the brute
ob, mz, yaw, pos = heroes['lime']
hit = V((BR.x + 0.9, BR.y + 1.3, 2.6))
fl = mz.lerp(hit, 0.52) + V((0, 0, 0.25))
dirr = (hit - mz).normalized()
P = Part()
rk = mat('rocketbody', (0.8, 0.8, 0.82), rough=0.35, metal=0.6)
P.cyl(0.09, 0.09, fl - dirr * 0.35, fl + dirr * 0.25, rk, seg=10)
P.cyl(0.09, 0.0, fl + dirr * 0.25, fl + dirr * 0.5, mat('rockettip', PLAYERS['lime'], rough=0.3, grime=0.0), seg=10)
P.cyl(0.10, 0.0, fl - dirr * 0.35, fl - dirr * 1.3, light_mat('rflame', (1.0, 0.6, 0.2), 80.0), seg=8)
P.finish('rocket', outline=0.02)
point_light(fl - dirr * 0.7, (1.0, 0.55, 0.2), 1500, 0.1)
for i in range(9):
    t = i / 8
    q = mz.lerp(fl - dirr * 1.0, t) + V((random.uniform(-0.12, 0.12), random.uniform(-0.12, 0.12), 0.1 + 0.25 * (1 - t)))
    smoke_ball(q, 0.34 + 0.26 * (1 - t), 7.0)
muzzle_flash(mz, yaw, (1.0, 0.6, 0.25), 0.9, 1500)
for i in range(9):
    a = i * 2.4
    rr = 0.0 if i == 0 else random.uniform(0.4, 0.95)
    q = hit + V((math.cos(a) * rr, math.sin(a) * rr, random.uniform(-0.2, 0.7)))
    fire_ball(q, 1.0 if i == 0 else random.uniform(0.45, 0.8), 1.0 if i < 5 else 0.4, 90 if i < 4 else 40, puffs)
for i in range(4):
    a = i * 1.4 + 0.8
    smoke_ball(hit + V((math.cos(a) * 1.4, abs(math.sin(a)) * 1.4 + 0.4, 1.0 + 0.3 * i)), random.uniform(0.7, 1.0), 2.0)
point_light(hit + V((-0.6, -0.8, 0.3)), (1.0, 0.5, 0.12), 26000, 0.8)
P = Part()
for _ in range(46):
    e = V((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.1, 1))).normalized()
    r0 = random.uniform(1.0, 2.0)
    P.cyl(0.025, 0.0, hit + e * r0, hit + e * (r0 + random.uniform(0.4, 1.4)), spark_m, seg=5)
P.finish('exsparks', smooth=False)

# ---- spitter globs in the air
glob_m = light_mat('glob', S['glow'], 40.0)
for a, b in ((spit_pos[1], hero_xy[1]), (spit_pos[2], hero_xy[2]), (spit_pos[3], hero_xy[1])):
    for t in (0.42,):
        q = V((a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, 1.9))
        P = Part()
        P.sph(0.2, q, glob_m, seg=10)
        dd = V((b.x - a.x, b.y - a.y, 0)).normalized()
        P.cyl(0.15, 0.0, q, q - dd * 1.1 + V((0, 0, 0.1)), glob_m, seg=8)
        P.finish('glob', smooth=False)
        point_light(q, S['glow'], 900, 0.1)

# ---- loot: scrap gems, and a crate under a light pillar
gem_m = light_mat('gem', (1.0, 0.72, 0.12), 16.0)
P = Part()
for _ in range(15):
    a = rad(random.uniform(-40, 110))
    r = random.uniform(1.8, 4.6)
    x, y = math.cos(a) * r, 0.6 + math.sin(a) * r * 0.7
    res = bmesh.ops.create_icosphere(P.bm, subdivisions=1, radius=0.11)
    P._place(res['verts'], Matrix.Translation((x, y, gz(x, y) + 0.22)) @ Matrix.Diagonal((1, 1, 1.5, 1)), gem_m)
P.finish('gems', smooth=False)
cx, cy = -5.6, 2.9
cz = gz(cx, cy)
P = Part()
crate = mat('crate', (0.10, 0.10, 0.13), rough=0.4, metal=0.7)
seam = light_mat('seam', (0.7, 0.25, 1.0), 26.0)
P.box((1.0, 0.7, 0.55), (0, 0, 0.30), crate)
P.box((1.04, 0.06, 0.06), (0, 0, 0.44), seam)
P.box((0.06, 0.74, 0.06), (0, 0, 0.44), seam)
P.box((0.3, 0.3, 0.05), (0, 0, 0.60), seam)
P.finish('crate', loc=(cx, cy, cz), yaw=0.5, bevel=0.03, outline=0.03)
P = Part()
P.cyl(0.32, 0.20, (cx, cy, cz + 0.6), (cx, cy, cz + 11.0), beam_mat('beam', (0.6, 0.2, 1.0), 2.4, 0.5), seg=20)
o = P.finish('pillar', smooth=True)
o.visible_shadow = False
point_light((cx, cy, cz + 1.1), (0.6, 0.2, 1.0), 1500, 0.3)

# ---- drop pod the squad came in
px, py = -11.2, 6.4
pz = gz(px, py)
P = Part()
hull = mat('hull', (0.55, 0.57, 0.6), rough=0.35, metal=0.7)
haz = mat('hazard', (1.0, 0.45, 0.02), rough=0.4, grime=0.4)
podlight = light_mat('podlight', (0.3, 1.0, 0.85), 14.0)
a0, a1 = V((0.4, -0.3, -0.5)), V((-0.9, 0.7, 3.6))
ax = (a1 - a0).normalized()
P.cyl(1.25, 1.25, a0, a1, hull, seg=24)
P.cyl(1.25, 0.5, a1, a1 + ax * 1.0, haz, seg=24)
P.cyl(1.32, 1.32, a0.lerp(a1, 0.3), a0.lerp(a1, 0.36), haz, seg=24)
P.cyl(1.30, 1.30, a0.lerp(a1, 0.62), a0.lerp(a1, 0.65), podlight, seg=24)
for k in range(3):
    a = k * 2.09 + 0.5
    P.box((0.12, 1.5, 1.3), a0.lerp(a1, 0.75) + V((math.cos(a) * 1.3, math.sin(a) * 1.3, 0)), hull, rot=(0.3, 0, a + 1.57))
P.box((1.7, 1.2, 0.1), (1.9, -0.9, 0.12), hull, rot=(0.0, -0.08, -0.5))
P.finish('pod', loc=(px, py, pz), bevel=0.03, outline=0.05)
point_light((px + 1.2, py - 0.8, pz + 1.0), (0.3, 1.0, 0.85), 1600, 0.4)
scorch((px + 0.6, py - 0.4), 2.4)

# ---- spores in the air
P = Part()
spore = light_mat('spore', S['spore'], 7.0)
for _ in range(210):
    P.sph(random.uniform(0.012, 0.03), (random.uniform(-13, 13), random.uniform(-7, 9), random.uniform(0.3, 4.5)), spore, seg=5)
P.finish('spores', smooth=False)

# ------------------------------------------------------------------ canopy shadow, fog, lights, camera
sun_to = V((0.62, -0.50, -0.60)).normalized()            # travels right, toward the camera, down: light from the top left
canopy = mat('canopy', (0.02, 0.05, 0.02), rough=1.0, grime=0.0)
P = Part()
for _ in range(84 if WORLD == 1 else 0):
    x, y = random.uniform(-36, 30), random.uniform(-6, 40)
    z = random.uniform(15, 21)
    for k in range(random.randint(3, 6)):
        P.blade((x, y, z), random.uniform(0, 6.28), random.uniform(3.5, 7.0), random.uniform(1.8, 3.2), canopy, lift=0.1, droop=0.3, seg=4)
o = P.finish('canopy')
o.visible_camera = False
o.visible_glossy = False

if S['fog'] > 0:
    fm = bpy.data.materials.new('fog')
    nt = ntree(fm)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    vs = nt.nodes.new('ShaderNodeVolumeScatter')
    setin(vs, 'Density', S['fog'])
    setin(vs, 'Anisotropy', 0.55)
    setin(vs, 'Color', (0.85, 0.95, 1.0, 1))
    nt.links.new(vs.outputs[0], out.inputs['Volume'])
    P = Part()
    P.box((80, 70, 14), (0, 10, 6.6), fm)
    P.finish('fogbox', smooth=False)

sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = S['sun']
sun.color = S['sun_col']
sun.angle = rad(0.5 if TOON else 2.5)
so = bpy.data.objects.new('sun', sun)
COL.objects.link(so)
so.rotation_euler = sun_to.to_track_quat('-Z', 'Y').to_euler()

world = bpy.data.worlds.new('world')
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
wnt = world.node_tree
wnt.nodes.clear()
wo = wnt.nodes.new('ShaderNodeOutputWorld')
bg = wnt.nodes.new('ShaderNodeBackground')
setin(bg, 'Color', (*S['sky'], 1))
setin(bg, 'Strength', S['sky_e'])
wnt.links.new(bg.outputs[0], wo.inputs['Surface'])

cam = bpy.data.cameras.new('cam')
cam.lens = 40
cam.sensor_width = 36
cam.clip_start = 0.5
cam.clip_end = 300
co = bpy.data.objects.new('cam', cam)
COL.objects.link(co)
target = V((0.0, 0.9, 0.4))
pitch = rad(57)
dist = 27.5
co.location = target + V((0, -math.cos(pitch) * dist, math.sin(pitch) * dist))
co.rotation_euler = (target - co.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = co
if STYLE == 'A':
    cam.dof.use_dof = True
    cam.dof.focus_distance = dist
    cam.dof.aperture_fstop = 6.0

# ------------------------------------------------------------------ render
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'HIP'
    prefs.get_devices()
    for dv in prefs.devices:
        dv.use = dv.type != 'CPU'
    scene.cycles.device = 'GPU'
except Exception as e:
    print('WARN gpu', e)
cy = scene.cycles
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
cy.max_bounces = 6 if not TOON else 3
cy.diffuse_bounces = 3 if not TOON else 0
cy.glossy_bounces = 3
cy.transparent_max_bounces = 24
cy.volume_bounces = 1
cy.sample_clamp_indirect = 8.0
cy.sample_clamp_direct = 0.0
scene.render.resolution_x = int(2400 * SCALE)
scene.render.resolution_y = int(1080 * SCALE)
scene.render.resolution_percentage = 100
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_depth = '32'
scene.render.filepath = OUT + '.exr'
print('LOOK objects', len(bpy.data.objects), 'style', STYLE)
bpy.ops.render.render(write_still=True)

img = bpy.data.images.load(OUT + '.exr')
w, h = img.size
px = np.empty(w * h * 4, dtype=np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[::-1].copy()
np.save(OUT + '.npy', px)
print('LOOK wrote', OUT + '.npy', px.shape, 'mean', float(px[..., :3].mean()), 'max', float(px[..., :3].max()))
