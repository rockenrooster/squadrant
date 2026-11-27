"""The content pack (TECH_SPEC 9.2): design tables and assets checked and packed into one file the game reads in place.

    python -I -B tools/content.py [--out build/content/squadrant.sqpack] [--check]

--check builds the pack in memory and writes nothing: exit 1 on any problem, each named by file, row and field.

The file (little-endian):
    header, 32 bytes:   "SQPK", u32 version (1), u32 entry count, u32 0, u64 content hash, u64 file size
    table of contents:  per entry, 64 bytes: char name[48] (zero-padded), u32 offset, u32 size, u64 BLAKE2b-64 of the bytes
    data:               each entry at a 16-byte boundary
The content hash is BLAKE2b (8 bytes) over every entry's name and bytes in order: co-op peers compare it (TECH_SPEC 8.3);
the game reads it from the header and never computes it.

Entries (P0):
    tuning      design/tuning.json and design/look.json flattened: u32 count, then per value {char name[56], f32 value,
                u32 0}, sorted by name. Names are dotted paths ("hero.runSpeed", "look.camera.pitchDegrees"; arrays by index,
                "look.worlds.0.exposure"); "#RRGGBB" colours become three linear values, name.r, name.g, name.b
    font        design/vector_font.txt with LF line ends
    mesh/<n>    assets/mesh/<n>.sqm as it is (checked by tools/art/sq_check.py's reader)
    anim/<n>    assets/anim/<n>.sqa as it is (checked; its bone count must match mesh/<n>)
"""
import hashlib
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'art'))
import sq_check  # noqa: E402

PROBLEMS = []


def problem(where, what):
    PROBLEMS.append('%s: %s' % (where, what))


def h64(data):
    return struct.unpack('<Q', hashlib.blake2b(data, digest_size=8).digest())[0]


def linear(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def flatten(prefix, node, out, where):
    if isinstance(node, dict):
        for k, v in node.items():
            if k.startswith('_') or k == 'note':
                continue
            flatten(prefix + '.' + k if prefix else k, v, out, where)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            flatten('%s.%d' % (prefix, i), v, out, where)
    elif isinstance(node, bool):
        out[prefix] = 1.0 if node else 0.0
    elif isinstance(node, (int, float)):
        out[prefix] = float(node)
    elif isinstance(node, str):
        if len(node) == 7 and node[0] == '#':
            try:
                rgb = [int(node[i:i + 2], 16) for i in (1, 3, 5)]
            except ValueError:
                problem(where, '%s: bad colour %r' % (prefix, node))
                return
            for ch, v in zip('rgb', rgb):
                out[prefix + '.' + ch] = linear(v)
        # other strings (names, file names, notes) are not numbers: they stay out of the table
    elif node is None:
        pass
    else:
        problem(where, '%s: unexpected %r' % (prefix, node))


def load_json(rel):
    p = os.path.join(ROOT, rel)
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError) as e:
        problem(rel, str(e))
        return {}


def tuning_entry():
    values = {}
    flatten('', load_json('design/tuning.json'), values, 'design/tuning.json')
    flatten('look', load_json('design/look.json'), values, 'design/look.json')
    out = bytearray(struct.pack('<I', len(values)))
    for name in sorted(values):
        b = name.encode('ascii')
        if len(b) >= 56:
            problem('tuning', 'name too long: ' + name)
            continue
        out += b + b'\0' * (56 - len(b)) + struct.pack('<fI', values[name], 0)
    return bytes(out), len(values)


def png_info(path):
    """Width, height, channels from the IHDR; the CRC-32 of the decoded pixels when Pillow is there (0 otherwise)."""
    d = open(path, 'rb').read()
    if d[:8] != b'\x89PNG\r\n\x1a\n' or d[12:16] != b'IHDR':
        problem(path, 'not a PNG')
        return None
    w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', d[16:29])
    ch = {0: 1, 2: 3, 6: 4}.get(ctype)
    if depth != 8 or ch is None or interlace:
        problem(path, 'depth %d, colour type %d, interlace %d: the game reads 8-bit grey, RGB or RGBA, not interlaced'
                % (depth, ctype, interlace))
        return None
    digest = 0
    try:
        from PIL import Image
        im = Image.open(path)
        im.load()
        digest = zlib.crc32(im.tobytes())
    except ImportError:
        pass
    return d, w, h, ch, digest


def textures():
    """tex/<name>: u32 width, height, channels, CRC-32 of the pixels (0: not known), then the PNG file."""
    out = []
    srcs = []
    for sub in ('tex', 'arena', 'fx'):
        folder = os.path.join(ROOT, 'assets', sub)
        for fn in sorted(os.listdir(folder)):
            if fn.endswith('.png'):
                srcs.append((fn[:-4], os.path.join(folder, fn)))
    for name, path in srcs:
        info = png_info(path)
        if info:
            d, w, h, ch, digest = info
            out.append(('tex/' + name, struct.pack('<IIII', w, h, ch, digest) + d))
    return out


def arenas(meshes):
    """arena/<name>, from assets/arena/<name>.json (TECH_SPEC 9.3):
    "SQAR", u32 1, f32 size x, y, oval rx, ry, pod x, y, yaw, u32 world, prop count, blocker count, spawner count, light count;
    props {char mesh[24], f32 x, y, yaw, scale}; blockers {u32 kind (0 circle, 1 box), f32 x, y, r or width, depth, yaw};
    spawners {u32 kind (0 burrow, 1 edge, 2 nest, 3 pod, 4 door, 5 sky), f32 x, y, u32 quadrant (0 up, 1 right, 2 down,
    3 left, 255 none)}; lights {f32 x, y, z, r, g, b (linear), strength, range}."""
    out = []
    folder = os.path.join(ROOT, 'assets', 'arena')
    kinds = {'burrow': 0, 'edge': 1, 'nest': 2, 'pod': 3, 'door': 4, 'sky': 5}
    quads = {'up': 0, 'right': 1, 'down': 2, 'left': 3}
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith('.json'):
            continue
        rel = 'assets/arena/' + fn
        a = load_json(rel)
        if not a:
            continue
        try:
            props, blockers, spawners, lights = a.get('props', []), a.get('blockers', []), a.get('spawners', []), a.get('lights', [])
            b = bytearray(b'SQAR' + struct.pack('<I7f5I', 1, a['size'][0], a['size'][1], a['bounds']['rx'], a['bounds']['ry'],
                                                 a['pod']['x'], a['pod']['y'], a['pod'].get('yaw', 0.0), a['world'],
                                                 len(props), len(blockers), len(spawners), len(lights)))
            for i, p in enumerate(props):
                if p['mesh'] not in meshes:
                    problem(rel, 'prop %d: no mesh %s' % (i, p['mesh']))
                m = p['mesh'].encode('ascii')
                b += m + b'\0' * (24 - len(m)) + struct.pack('<4f', p['x'], p['y'], p['yaw'], p['scale'])
            for bl in blockers:
                if bl['kind'] == 'circle':
                    b += struct.pack('<I5f', 0, bl['x'], bl['y'], bl['r'], 0.0, 0.0)
                else:
                    b += struct.pack('<I5f', 1, bl['x'], bl['y'], bl['w'], bl['d'], bl.get('yaw', 0.0))
            for i, sp in enumerate(spawners):
                if sp['kind'] not in kinds:
                    problem(rel, 'spawner %d: kind %s' % (i, sp['kind']))
                    continue
                b += struct.pack('<I2fI', kinds[sp['kind']], sp['x'], sp['y'], quads.get(sp.get('quadrant'), 255))
            for li in lights:
                h = li['color'].lstrip('#')
                rgb = [linear(int(h[k:k + 2], 16)) for k in (0, 2, 4)]
                b += struct.pack('<8f', li['x'], li['y'], li['z'], rgb[0], rgb[1], rgb[2], li['strength'], li['range'])
        except (KeyError, TypeError, ValueError, IndexError) as e:
            problem(rel, 'field %s' % e)
            continue
        out.append(('arena/' + fn[:-5], bytes(b)))
    return out


def fx_table():
    """fx: u32 count; per sprite {char name[24], u16 x, y, w, h, cols, rows, frames, u8 blend (0 add, 1 alpha), u8 0,
    f32 fps, pivot x, pivot y} (52 bytes) from assets/fx/fx.json."""
    j = load_json('assets/fx/fx.json')
    sprites = j.get('sprites', {})
    b = bytearray(struct.pack('<I', len(sprites)))
    for name in sorted(sprites):
        s = sprites[name]
        n = name.encode('ascii')
        if len(n) >= 24 or s.get('blend') not in ('add', 'alpha'):
            problem('assets/fx/fx.json', 'sprite %s' % name)
            continue
        x, y, w, h = s['rect']
        b += n + b'\0' * (24 - len(n)) + struct.pack('<7HBB3f', x, y, w, h, s['cols'], s['rows'], s['frames'],
                                                     0 if s['blend'] == 'add' else 1, 0, float(s.get('fps') or 0),
                                                     s['pivot'][0], s['pivot'][1])
    return [('fx', bytes(b))]


def build():
    entries = []
    tuning, n = tuning_entry()
    entries.append(('tuning', tuning))
    font = open(os.path.join(ROOT, 'design', 'vector_font.txt'), 'rb').read().replace(b'\r\n', b'\n')
    if b'\nS ' not in font:
        problem('design/vector_font.txt', 'no glyph for S')
    entries.append(('font', font))
    meshes = {}
    mdir = os.path.join(ROOT, 'assets', 'mesh')
    for fn in sorted(os.listdir(mdir)):
        if not fn.endswith('.sqm'):
            continue
        p = os.path.join(mdir, fn)
        try:
            m = sq_check.read_sqm(p)
        except (sq_check.Bad, struct.error) as e:
            problem('assets/mesh/' + fn, str(e))
            continue
        meshes[fn[:-4]] = m
        entries.append(('mesh/' + fn[:-4], open(p, 'rb').read()))
    adir = os.path.join(ROOT, 'assets', 'anim')
    for fn in sorted(os.listdir(adir)):
        if not fn.endswith('.sqa'):
            continue
        p = os.path.join(adir, fn)
        try:
            a = sq_check.read_sqa(p)
        except (sq_check.Bad, struct.error) as e:
            problem('assets/anim/' + fn, str(e))
            continue
        m = meshes.get(fn[:-4])
        if m is None:
            problem('assets/anim/' + fn, 'no mesh of that name')
        elif len(m['bones']) != a['bones']:
            problem('assets/anim/' + fn, '%d bones, its mesh has %d' % (a['bones'], len(m['bones'])))
        entries.append(('anim/' + fn[:-4], open(p, 'rb').read()))
    entries += textures()
    entries += arenas(meshes)
    entries += fx_table()
    for name, _ in entries:
        if len(name.encode('ascii')) >= 48:
            problem(name, 'entry name too long')
    # layout
    count = len(entries)
    offset = 32 + 64 * count
    toc = bytearray()
    data = bytearray()
    whole = hashlib.blake2b(digest_size=8)
    for name, blob in entries:
        pad = (-(offset + len(data))) % 16
        data += b'\0' * pad
        at = offset + len(data)
        nb = name.encode('ascii')
        toc += nb + b'\0' * (48 - len(nb)) + struct.pack('<IIQ', at, len(blob), h64(blob))
        data += blob
        whole.update(nb)
        whole.update(blob)
    h = struct.unpack('<Q', whole.digest())[0]
    total = offset + len(data)
    head = b'SQPK' + struct.pack('<IIIQQ', 1, count, 0, h, total)
    return head + bytes(toc) + bytes(data), count, n, h


def main(argv):
    out = os.path.join(ROOT, 'build', 'content', 'squadrant.sqpack')
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    pack, count, n, h = build()
    if PROBLEMS:
        for p in PROBLEMS:
            print('content: ' + p)
        return 1
    print('content: %d entries, %d tuning values, %.2f MB, hash %016x' % (count, n, len(pack) / 1e6, h))
    if '--check' in argv:
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    old = open(out, 'rb').read() if os.path.exists(out) else None
    if old != pack:  # unchanged content leaves the file's time alone (no relink, no re-copy)
        open(out, 'wb').write(pack)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
