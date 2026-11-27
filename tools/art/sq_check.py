"""Reads SQUADRANT's mesh (.sqm) and clip (.sqa) files back, checks them against docs/TECH_SPEC.md 9.3 and prints
what is in them. Standard library only, so the build can run it.

    python -I -B tools/art/sq_check.py assets/mesh/hero.sqm [assets/anim/hero.sqa ...]     exit 1 on a bad file
"""
import math
import struct
import sys


class Bad(Exception):
    pass


def _name(raw):
    s = raw.split(b'\0', 1)[0]
    if not s or not all(48 <= c <= 57 or 97 <= c <= 122 or c == 95 for c in s):
        raise Bad('bad name %r' % raw)
    return s.decode('ascii')


def read_sqm(path):
    d = open(path, 'rb').read()
    if d[:4] != b'SQM1':
        raise Bad('magic')
    ver, nb, na, nm, nl, zero, nv, ni = struct.unpack_from('<HHHHHHII', d, 4)
    if ver != 1 or zero != 0:
        raise Bad('version')
    if not (1 <= nb <= 32 and 1 <= nm <= 8 and 1 <= nl <= 2 and 0 < nv <= 65535 and ni % 3 == 0):
        raise Bad('counts: bones %d materials %d lods %d verts %d indices %d' % (nb, nm, nl, nv, ni))
    bounds = struct.unpack_from('<6f', d, 24)
    o = 48
    bones = []
    for i in range(nb):
        nm_, parent, flags, px, py, pz = struct.unpack_from('<16shH3f', d, o)
        o += 32
        if parent >= i or parent < -1:
            raise Bad('bone %d parent %d (parents come first)' % (i, parent))
        bones.append(dict(name=_name(nm_), parent=parent, upper=bool(flags & 1), pivot=(px, py, pz)))
    attach = []
    for i in range(na):
        nm_, bone, z, px, py, pz, dx, dy, dz = struct.unpack_from('<16sHH3f3f', d, o)
        o += 44
        if bone >= nb:
            raise Bad('attach bone')
        if abs(math.sqrt(dx * dx + dy * dy + dz * dz) - 1.0) > 1e-3:
            raise Bad('attach %s direction is not unit' % _name(nm_))
        attach.append(dict(name=_name(nm_), bone=bone, pos=(px, py, pz), dir=(dx, dy, dz)))
    mats = []
    for i in range(nm):
        r, m, g, f, c, a, b, e = struct.unpack_from('<8B', d, o)
        o += 8
        mats.append(dict(rough=r / 255, metal=m / 255, glow=g / 16, flags=f, coat=c / 255))
    lods = []
    for i in range(nl):
        first, count = struct.unpack_from('<II', d, o)
        o += 8
        if first + count > ni or count % 3:
            raise Bad('lod %d range' % i)
        lods.append((first, count))
    verts = []
    vo = o
    if len(d) != vo + nv * 24 + ni * 2:
        raise Bad('file size %d, expected %d' % (len(d), vo + nv * 24 + ni * 2))
    used_bones, used_mats = set(), set()
    for i in range(nv):
        x, y, z, nx, ny, nz, bone, r, g, b, ao, mat, p0, p1, p2 = struct.unpack_from('<3f3bB3BBB3B', d, vo + i * 24)
        if bone >= nb or mat >= nm:
            raise Bad('vertex %d: bone %d material %d' % (i, bone, mat))
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) / 127.0
        if not 0.9 < ln < 1.1:
            raise Bad('vertex %d: normal length %.2f' % (i, ln))
        if not (bounds[0] - 1e-3 <= x <= bounds[3] + 1e-3 and bounds[1] - 1e-3 <= y <= bounds[4] + 1e-3 and bounds[2] - 1e-3 <= z <= bounds[5] + 1e-3):
            raise Bad('vertex %d outside the bounds' % i)
        used_bones.add(bone)
        used_mats.add(mat)
        verts.append((x, y, z, nx / 127, ny / 127, nz / 127, bone, r, g, b, ao, mat))
    io = vo + nv * 24
    idx = struct.unpack_from('<%dH' % ni, d, io)
    if ni and max(idx) >= nv:
        raise Bad('index out of range')
    return dict(path=path, bones=bones, attach=attach, mats=mats, lods=lods, verts=verts, idx=idx, bounds=bounds,
                used_bones=used_bones, used_mats=used_mats, size=len(d))


def read_sqa(path):
    d = open(path, 'rb').read()
    if d[:4] != b'SQA1':
        raise Bad('magic')
    ver, nb, nc, zero = struct.unpack_from('<HHHH', d, 4)
    if ver != 1 or not 1 <= nb <= 32 or nc < 1:
        raise Bad('header')
    o = 12
    clips = []
    total = 0
    for i in range(nc):
        nm_, frames, fps, flags, z, first = struct.unpack_from('<16sHHHHI', d, o)
        o += 28
        if frames < 1 or fps < 1 or first != total:
            raise Bad('clip %d: frames %d fps %d first %d (expected %d)' % (i, frames, fps, first, total))
        total += frames
        clips.append(dict(name=_name(nm_), frames=frames, fps=fps, loop=bool(flags & 1), first=first))
    if len(d) != o + total * nb * 20:
        raise Bad('file size %d, expected %d' % (len(d), o + total * nb * 20))
    frames = []
    for f in range(total):
        row = []
        for b in range(nb):
            px, py, pz, qx, qy, qz, qw = struct.unpack_from('<3f4h', d, o + (f * nb + b) * 20)
            q = (qx / 32767, qy / 32767, qz / 32767, qw / 32767)
            if abs(math.sqrt(sum(c * c for c in q)) - 1.0) > 2e-3:
                raise Bad('frame %d bone %d: quaternion is not unit' % (f, b))
            row.append(((px, py, pz), q))
        frames.append(row)
    return dict(path=path, bones=nb, clips=clips, frames=frames, size=len(d))


def rotate(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def pose_vertex(mesh, frame, v):
    """Where a vertex is drawn: pos_b + rotate(quat_b, v - pivot_b)."""
    b = v[6]
    piv = mesh['bones'][b]['pivot']
    pos, q = frame[b]
    r = rotate(q, (v[0] - piv[0], v[1] - piv[1], v[2] - piv[2]))
    return (pos[0] + r[0], pos[1] + r[1], pos[2] + r[2])


def describe(path):
    if path.endswith('.sqm'):
        m = read_sqm(path)
        b = m['bounds']
        print('%s: %d bytes, %d bones, %d verts, lods %s tris, %d materials, attach [%s], size %.2f x %.2f x %.2f m' % (
            path, m['size'], len(m['bones']), len(m['verts']), '/'.join(str(c // 3) for _, c in m['lods']), len(m['mats']),
            ' '.join(a['name'] for a in m['attach']), b[3] - b[0], b[4] - b[1], b[5] - b[2]))
        unused = [m['bones'][i]['name'] for i in range(len(m['bones'])) if i not in m['used_bones'] and i != 0]
        if unused:
            print('   note: bones with no vertices: %s' % ' '.join(unused))
        return m
    a = read_sqa(path)
    print('%s: %d bytes, %d bones, clips %s' % (path, a['size'], a['bones'], ' '.join(
        '%s(%d@%d%s)' % (c['name'], c['frames'], c['fps'], ' loop' if c['loop'] else '') for c in a['clips'])))
    return a


def main(paths):
    ok = True
    meshes = {}
    for p in paths:
        try:
            r = describe(p)
            key = p.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0]
            if p.endswith('.sqm'):
                meshes[key] = r
            elif key in meshes and len(meshes[key]['bones']) != r['bones']:
                raise Bad('clip file has %d bones, its mesh has %d' % (r['bones'], len(meshes[key]['bones'])))
        except (Bad, struct.error, OSError) as e:
            print('BAD %s: %s' % (p, e))
            ok = False
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
