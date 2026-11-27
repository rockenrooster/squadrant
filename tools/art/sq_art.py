"""SQUADRANT's model builder and exporter (Blender 5.2 module; import it from a script run with blender -b -P).

A Model is rigid parts on a simple skeleton, built from primitives, each primitive given a bone and a material.
export() writes a .sqm (two LODs, baked ambient occlusion, vertex colours); export_clips() writes a .sqa from
functions of time. The formats are docs/TECH_SPEC.md 9.3; tools/art/sq_check.py reads them back.

Axes: +x is the way a character faces, z is up, metres.
"""
import math
import os
import random
import struct

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector as V, noise
from mathutils.bvhtree import BVHTree

SEAT, SEAT_GLOW, FACTION_GLOW, TWO_SIDED = 1, 2, 4, 8
rad = math.radians


def lin(hexstr):
    """'#RRGGBB' (sRGB) to linear floats."""
    h = hexstr.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def srgb8(c):
    def f(x):
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return tuple(int(round(f(x) * 255)) for x in c)


def _name16(s):
    b = s.encode('ascii')
    assert 0 < len(b) < 16 and all(48 <= c <= 57 or 97 <= c <= 122 or c == 95 for c in b), 'bad name ' + s
    return b + b'\0' * (16 - len(b))


_rng = random.Random(5)
_AO_DIRS = []
while len(_AO_DIRS) < 40:                       # cosine-weighted hemisphere around +z
    u, v = _rng.random(), _rng.random()
    r, a = math.sqrt(u), 2 * math.pi * v
    _AO_DIRS.append(V((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - u)))))


class Model:
    def __init__(self, name, scale=1.0):
        self.name = name
        self.scale = scale
        self.bones = []
        self.attach = []
        self.mats = []
        self.bm = [bmesh.new(), bmesh.new()]    # LOD 0 and LOD 1
        self.slots = {}

    # ---- skeleton, materials
    def bone(self, name, parent=None, pivot=(0, 0, 0), upper=False):
        self.bones.append(dict(name=name, parent=-1 if parent is None else self.bi(parent), pivot=V(pivot), upper=upper))
        return name

    def bi(self, name):
        return next(i for i, b in enumerate(self.bones) if b['name'] == name)

    def mat(self, name, rgb, rough=0.5, metal=0.0, glow=0.0, coat=0.0, flags=0):
        assert len(self.mats) < 8, self.name + ': more than 8 materials'
        self.mats.append(dict(name=name, rgb=rgb, rough=rough, metal=metal, glow=glow, coat=coat, flags=flags))
        return name

    def mi(self, name):
        return next(i for i, m in enumerate(self.mats) if m['name'] == name)

    def attach_pt(self, name, bone, pos, direction=(1, 0, 0)):
        self.attach.append(dict(name=name, bone=self.bi(bone), pos=V(pos), dir=V(direction).normalized()))

    def _slot(self, bone, mat):
        return self.slots.setdefault((self.bi(bone), self.mi(mat)), len(self.slots))

    def _place(self, lod, verts, M, slot):
        bm = self.bm[lod]
        bmesh.ops.transform(bm, matrix=M, verts=verts)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = slot

    @staticmethod
    def _rot(rot):
        return Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')

    # ---- primitives (each goes into both LODs)
    def box(self, bone, mat, size, loc, rot=(0, 0, 0), taper=(1.0, 1.0)):
        s = self._slot(bone, mat)
        for lod in (0, 1):
            vs = bmesh.ops.create_cube(self.bm[lod], size=1.0)['verts']
            for v in vs:
                v.co.x *= size[0]
                v.co.y *= size[1]
                v.co.z *= size[2]
                if v.co.z > 0:
                    v.co.x *= taper[0]
                    v.co.y *= taper[1]
            self._place(lod, vs, Matrix.Translation(loc) @ self._rot(rot), s)

    def cyl(self, bone, mat, r1, r2, p0, p1, seg=12):
        s = self._slot(bone, mat)
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        if d.length < 1e-6:
            return
        M = Matrix.Translation((p0 + p1) * 0.5) @ V((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        for lod in (0, 1):
            n = seg if lod == 0 else max(5, seg // 2)
            vs = bmesh.ops.create_cone(self.bm[lod], cap_ends=True, cap_tris=False, segments=n, radius1=r1, radius2=max(r2, 1e-4), depth=d.length)['verts']
            self._place(lod, vs, M, s)

    def sph(self, bone, mat, r, loc, scale=(1, 1, 1), rot=(0, 0, 0), seg=12):
        s = self._slot(bone, mat)
        M = Matrix.Translation(loc) @ self._rot(rot) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        for lod in (0, 1):
            u = seg if lod == 0 else max(6, seg // 2)
            vs = bmesh.ops.create_uvsphere(self.bm[lod], u_segments=u, v_segments=max(4, u // 2 + 1), radius=r)['verts']
            self._place(lod, vs, M, s)

    def blob(self, bone, mat, r, loc, scale=(1, 1, 1), rough=0.25, freq=1.3, sub=3, seed=0.0):
        s = self._slot(bone, mat)
        M = Matrix.Translation(loc) @ Matrix.Diagonal((r * scale[0], r * scale[1], r * scale[2], 1.0))
        for lod in (0, 1):
            vs = bmesh.ops.create_icosphere(self.bm[lod], subdivisions=max(1, sub - lod), radius=1.0)['verts']
            for v in vs:
                n = noise.noise(v.co * freq + V((seed, seed * 1.7, seed * 0.3)))
                n2 = noise.noise(v.co * freq * 2.7 + V((seed + 9, 0, 0)))
                v.co *= 1.0 + rough * n + rough * 0.4 * n2
            self._place(lod, vs, M, s)

    def blade(self, bone, mat, base, yaw, length, width, lift=0.7, droop=0.7, seg=6, fold=0.25):
        s = self._slot(bone, mat)
        d = V((math.cos(yaw), math.sin(yaw), 0))
        side = V((-d.y, d.x, 0))
        for lod in (0, 1):
            bm = self.bm[lod]
            n = seg if lod == 0 else max(2, seg // 2)
            prev = None
            for k in range(n + 1):
                t = k / n
                w = 0.5 * width * math.sin(math.pi * (0.06 + 0.92 * t)) ** 0.7
                c = V(base) + d * (length * t * (1 - 0.18 * t)) + V((0, 0, lift * length * t - droop * length * t * t))
                row = (bm.verts.new(c + side * w + V((0, 0, fold * w))), bm.verts.new(c), bm.verts.new(c - side * w + V((0, 0, fold * w))))
                if prev:
                    for a in (0, 1):
                        bm.faces.new((prev[a], prev[a + 1], row[a + 1], row[a])).material_index = s
                prev = row

    # ---- export
    def _lod(self, lod, bevel, ground):
        me = bpy.data.meshes.new('%s_lod%d' % (self.name, lod))
        bm = self.bm[lod]
        bm.normal_update()
        bm.to_mesh(me)
        for i in range(max(1, len(self.slots))):
            me.materials.append(bpy.data.materials.new('slot%d' % i))
        if len(me.polygons):
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
            me.set_sharp_from_angle(angle=rad(46))
        ob = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if bevel > 0 and lod == 0:
            md = ob.modifiers.new('bev', 'BEVEL')
            md.width = bevel
            md.segments = 1
            md.limit_method = 'ANGLE'
            md.angle_limit = rad(40)
        dg = bpy.context.evaluated_depsgraph_get()
        eo = ob.evaluated_get(dg)
        em = eo.to_mesh()
        em.calc_loop_triangles()
        cn = em.corner_normals
        slot2 = {v: k for k, v in self.slots.items()}
        seen, vs, idx = {}, [], []
        for lt in em.loop_triangles:
            bone, mat = slot2[lt.material_index]
            for vi, li in zip(lt.vertices, lt.loops):
                n = cn[li].vector
                key = (vi, round(n.x * 24), round(n.y * 24), round(n.z * 24), lt.material_index)
                i = seen.get(key)
                if i is None:
                    i = seen[key] = len(vs)
                    vs.append([em.vertices[vi].co.copy(), n.normalized(), bone, mat, 255])
                idx.append(i)
        tree = BVHTree.FromPolygons([v.co.copy() for v in em.vertices], [tuple(lt.vertices) for lt in em.loop_triangles])
        D = 0.55
        for v in vs:
            n = v[1]
            t = n.orthogonal().normalized()
            b = n.cross(t)
            o = v[0] + n * 0.006
            occ = 0.0
            for dv in _AO_DIRS:
                dr = t * dv.x + b * dv.y + n * dv.z
                hit = tree.ray_cast(o, dr, D)
                dist = hit[3] if hit[0] is not None else None
                if ground and dr.z < -1e-4:
                    tg = -o.z / dr.z
                    if 0 <= tg < D and (dist is None or tg < dist):
                        dist = tg
                if dist is not None:
                    occ += 1.0 - dist / D
            v[4] = int(round(255 * max(0.18, 1.0 - 1.15 * occ / len(_AO_DIRS))))
        eo.to_mesh_clear()
        bpy.data.objects.remove(ob)
        return vs, idx

    def export(self, path, bevel=0.018, ground=True):
        s = self.scale
        v0, i0 = self._lod(0, bevel, ground)
        v1, i1 = self._lod(1, 0.0, ground)
        verts = v0 + v1
        idx = i0 + [i + len(v0) for i in i1]
        assert len(verts) <= 65535, '%s: %d vertices' % (self.name, len(verts))
        assert 1 <= len(self.bones) <= 32
        xs = [v[0] * s for v in verts]
        mn = [min(p[k] for p in xs) for k in range(3)]
        mx = [max(p[k] for p in xs) for k in range(3)]
        out = bytearray()
        out += b'SQM1' + struct.pack('<HHHHHHII', 1, len(self.bones), len(self.attach), len(self.mats), 2, 0, len(verts), len(idx))
        out += struct.pack('<6f', *mn, *mx)
        for b in self.bones:
            p = b['pivot'] * s
            out += _name16(b['name']) + struct.pack('<hH3f', b['parent'], 1 if b['upper'] else 0, p.x, p.y, p.z)
        for a in self.attach:
            p = a['pos'] * s
            out += _name16(a['name']) + struct.pack('<HH3f3f', a['bone'], 0, p.x, p.y, p.z, a['dir'].x, a['dir'].y, a['dir'].z)
        for m in self.mats:
            out += struct.pack('<8B', int(round(m['rough'] * 255)), int(round(m['metal'] * 255)), min(255, int(round(m['glow'] * 16))),
                               m['flags'], int(round(m['coat'] * 255)), 0, 0, 0)
        out += struct.pack('<II', 0, len(i0)) + struct.pack('<II', len(i0), len(i1))
        for co, n, bone, mat, ao in verts:
            r, g, b = srgb8(self.mats[mat]['rgb'])
            out += struct.pack('<3f3bB3BBB3B', co.x * s, co.y * s, co.z * s, int(round(n.x * 127)), int(round(n.y * 127)), int(round(n.z * 127)),
                               bone, r, g, b, ao, mat, 0, 0, 0)
        out += struct.pack('<%dH' % len(idx), *idx)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(out)
        print('SQM %s: %d bones, %d verts, %d / %d tris, %d bytes' % (self.name, len(self.bones), len(verts), len(i0) // 3, len(i1) // 3, len(out)))

    def export_clips(self, path, clips):
        """clips: (name, frames, fps, loop, fn). fn(t) returns {bone: ((rx, ry, rz), (dx, dy, dz))} with t in 0..1
        (a loop never reaches 1). A bone's rotation is about its own pivot, in its parent's frame; the offset is added
        to the pivot. Missing bones rest."""
        s = self.scale
        out = bytearray(b'SQA1' + struct.pack('<HHHH', 1, len(self.bones), len(clips), 0))
        first = 0
        for name, frames, fps, loop, fn in clips:
            out += _name16(name) + struct.pack('<HHHHI', frames, fps, 1 if loop else 0, 0, first)
            first += frames
        for name, frames, fps, loop, fn in clips:
            last = [None] * len(self.bones)
            for f in range(frames):
                t = f / frames if loop else (f / (frames - 1) if frames > 1 else 0.0)
                pose = fn(t)
                unknown = set(pose) - {b['name'] for b in self.bones}
                assert not unknown, '%s.%s: unknown bones %s' % (self.name, name, unknown)
                world = []
                for i, b in enumerate(self.bones):
                    e, d = pose.get(b['name'], ((0, 0, 0), (0, 0, 0)))
                    q = Euler(e, 'XYZ').to_quaternion()
                    target = b['pivot'] + V(d)
                    if b['parent'] < 0:
                        pos, wq = target, q
                    else:
                        ppos, pq = world[b['parent']]
                        pos = ppos + pq @ (target - self.bones[b['parent']]['pivot'])
                        wq = pq @ q
                    wq.normalize()
                    if last[i] is not None and last[i].dot(wq) < 0:
                        wq.negate()
                    last[i] = wq.copy()
                    world.append((pos, wq))
                    out += struct.pack('<3f4h', pos.x * s, pos.y * s, pos.z * s, *(int(round(c * 32767)) for c in (wq.x, wq.y, wq.z, wq.w)))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'wb').write(out)
        print('SQA %s: %s, %d bytes' % (self.name, ' '.join('%s(%d)' % (c[0], c[1]) for c in clips), len(out)))


def sin01(t):
    return math.sin(2 * math.pi * t)


def cos01(t):
    return math.cos(2 * math.pi * t)
