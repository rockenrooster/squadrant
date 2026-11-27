"""The content pack (TECH_SPEC 9.2): design tables and assets checked and packed into one file the game reads in place.

    python -I -B tools/content.py [--out build/content/squadrant.sqpack] [--check]

--check builds the pack in memory and writes nothing: exit 1 on any problem, each named by file, row and field.

The file (little-endian):
    header, 32 bytes:   "SQPK", u32 version (1), u32 entry count, u32 0, u64 content hash, u64 file size
    table of contents:  per entry, 64 bytes: char name[48] (zero-padded), u32 offset, u32 size, u64 FNV-1a of the bytes
    data:               each entry at a 16-byte boundary
The content hash is FNV-1a 64 over every entry's name and bytes in order: co-op peers compare it (TECH_SPEC 8.3).

Entries (P0):
    tuning      design/tuning.json and design/look.json flattened: u32 count, then per value {char name[56], f32 value,
                u32 0}, sorted by name. Names are dotted paths ("hero.runSpeed", "look.camera.pitchDegrees"; arrays by index,
                "look.worlds.0.exposure"); "#RRGGBB" colours become three linear values, name.r, name.g, name.b
    font        design/vector_font.txt with LF line ends
    mesh/<n>    assets/mesh/<n>.sqm as it is (checked by tools/art/sq_check.py's reader)
    anim/<n>    assets/anim/<n>.sqa as it is (checked; its bone count must match mesh/<n>)
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'art'))
import sq_check  # noqa: E402

PROBLEMS = []


def problem(where, what):
    PROBLEMS.append('%s: %s' % (where, what))


def fnv(data, h=0xcbf29ce484222325):
    for b in data:
        h = ((h ^ b) * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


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
    for name, _ in entries:
        if len(name.encode('ascii')) >= 48:
            problem(name, 'entry name too long')
    # layout
    count = len(entries)
    offset = 32 + 64 * count
    toc = bytearray()
    data = bytearray()
    h = 0xcbf29ce484222325
    for name, blob in entries:
        pad = (-(offset + len(data))) % 16
        data += b'\0' * pad
        at = offset + len(data)
        nb = name.encode('ascii')
        toc += nb + b'\0' * (48 - len(nb)) + struct.pack('<IIQ', at, len(blob), fnv(blob))
        data += blob
        h = fnv(nb, h)
        h = fnv(blob, h)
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
