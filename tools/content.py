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
import math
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


# A build (not --check) leaves out an arena prop whose mesh is not there yet, with a warning: the planner's pack may be half
# written while the game is built. --check (the planner's gate, test.ps1) still refuses it.
STRICT = '--check' in sys.argv
SKIPPED = {}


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


GAME_TABLES = ('heroes', 'weapons', 'enemies', 'contracts', 'powerups', 'gadgets', 'suits', 'affixes', 'bosses')

# The vocabulary (CONTENT 2): what the code knows. A row naming anything else fails the check.
VOCAB = {
    'pattern': {'single', 'burst', 'auto', 'spin-up', 'alternate', 'fan', 'flat-row', 'charge-release', 'beam', 'spray', 'lob',
                'place', 'melee-arc', 'orbit', 'salvo'},
    'projectile': {'bullet', 'slug', 'pellet', 'nail', 'rocket', 'grenade', 'bomblet-line', 'mortar', 'flame', 'jet', 'fog', 'pool',
                   'arc', 'beam', 'rail', 'orb', 'disc', 'returning', 'seeker', 'foam', 'harpoon', 'singularity', 'wall', 'strike'},
    'status': {'burn', 'shock', 'acid', 'frost', 'mark', 'stagger', 'pin', 'shrunk', 'foamed', 'gilded'},
    'move': {'chase', 'flank', 'keep-range', 'orbit', 'charge', 'leap', 'burrow', 'fly', 'dive', 'slide', 'roll', 'phase', 'rooted',
             'pack', 'guard', 'shun-light', 'seek-light', 'flee'},
    'attack': {'bite', 'spit', 'lob', 'burst', 'slam', 'beam', 'tether', 'grab', 'spawn', 'hatch', 'aura', 'heal', 'shield', 'reflect',
               'cloud', 'trail', 'split', 'clone', 'mark', 'push', 'pull', 'mine', 'charge'},
    'defence': {'front-armour', 'curl', 'parry', 'invisible', 'immune-while', 'linked-regeneration', 'bubble'},
    'shape': {'trickle', 'build', 'peak', 'ambush', 'siege'},
    'mission': {'sweep', 'hold', 'haul', 'hunt', 'nest', 'salvage', 'blackout', 'rush', 'last-call', 'boss', 'payday'},
}


def flatten_text(prefix, node, out):
    """The strings of a table (names, ids, verbs, words): dotted name to text."""
    if isinstance(node, dict):
        for k, v in node.items():
            if not k.startswith('_') and k != 'note':
                flatten_text(prefix + '.' + k if prefix else k, v, out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            flatten_text('%s.%d' % (prefix, i), v, out)
    elif isinstance(node, str) and not (len(node) == 7 and node[0] == '#'):
        out[prefix] = node


def check_tables(t, meshes, events):
    """References and the vocabulary, named by file, row and field."""
    def need(cond, where, what):
        if not cond:
            problem(where, what)
    weapons = {w['id'] for w in t['weapons'].get('weapons', [])}
    enemies = {e['id'] for e in t['enemies'].get('enemies', [])}
    for w in t['weapons'].get('weapons', []):
        at = 'design/weapons.json %s' % w.get('id')
        need(w.get('pattern', {}).get('kind') in VOCAB['pattern'], at, 'pattern.kind %r' % w.get('pattern', {}).get('kind'))
        need(w.get('projectile', {}).get('kind') in VOCAB['projectile'], at, 'projectile.kind')
        st = w.get('projectile', {}).get('status')
        need(st is None or st in VOCAB['status'], at, 'projectile.status %r' % st)
        need(w.get('mesh') in meshes, at, 'mesh %r' % w.get('mesh'))
        need(w.get('slot') in ('primary', 'heavy'), at, 'slot')
        for k, ev in w.get('sound', {}).items():
            need(ev in events, at, 'sound.%s %r is no event of audio.json' % (k, ev))
    for e in t['enemies'].get('enemies', []):
        at = 'design/enemies.json %s' % e.get('id')
        need(e.get('move', {}).get('verb') in VOCAB['move'], at, 'move.verb')
        for i, a in enumerate(e.get('attacks', [])):
            need(a.get('verb') in VOCAB['attack'], at, 'attacks.%d.verb %r' % (i, a.get('verb')))
        if 'defence' in e:
            need(e['defence'].get('verb') in VOCAB['defence'], at, 'defence.verb')
        need(e.get('mesh') in meshes, at, 'mesh %r' % e.get('mesh'))
        for k, ev in e.get('sound', {}).items():
            need(ev in events, at, 'sound.%s %r is no event of audio.json' % (k, ev))
    for c in t['contracts'].get('contracts', []):
        at = 'design/contracts.json %s' % c.get('id')
        need(c.get('type') in VOCAB['mission'], at, 'type %r' % c.get('type'))
        for k in ('primary', 'heavy'):
            need(c.get('kit', {}).get(k, 'timecard') in weapons, at, 'kit.%s' % k)
        for wi, wave in enumerate(c.get('waves', [])):
            for bi, beat in enumerate(wave.get('beats', [])):
                need(beat.get('shape') in VOCAB['shape'], at, 'waves.%d.beats.%d.shape' % (wi, bi))
                for kind in list(beat.get('mix', {})) + list(beat.get('elites', {})) + list(beat.get('exactly', {})):
                    need(kind in enemies, at, 'waves.%d.beats.%d: no enemy %r' % (wi, bi, kind))


def text_entry(tables):
    """text: u32 count, then per string {char name[56], u32 offset, u32 length} sorted by name, then the strings (each
    followed by a zero)."""
    out = {}
    for name, j in tables.items():
        flatten_text('look' if name == 'look' else '', j, out)
    names = sorted(out)
    head = bytearray(struct.pack('<I', len(names)))
    blob = bytearray()
    for n in names:
        b = n.encode('ascii')
        s = out[n].encode('utf-8')
        if len(b) >= 56:
            problem('text', 'name too long: ' + n)
            continue
        head += b + b'\0' * (56 - len(b)) + struct.pack('<II', len(blob), len(s))
        blob += s + b'\0'
    return bytes(head + blob)


BUSES = ('own_gun', 'squad_guns', 'impact', 'fauna', 'big', 'music', 'interface')
EVENT_BUS = {'gun': 0, 'impact': 2, 'fauna': 3, 'big': 4, 'music': 5, 'interface': 6}


def audio_entries():
    """audio: "SQAU", u32 sample count, event count, file-list length, f32 bus dB[7]; samples {char name[40], u32 first, u32
    length} (in 16-bit samples of snd); events {char name[32], u8 bus, priority, flags (1 loop, 2 telegraph), layer count,
    u16 minGapMs, u16 maxPerFrame, then 3 layers {u16 first file, u16 file count, f32 gainDb, delayMs, pitch lo, hi, level lo,
    hi}}; then the file list (u16 sample indices). snd: every sample, 16-bit mono at audio.json's rate, one after another."""
    j = load_json('design/audio.json')
    folder = os.path.join(ROOT, 'assets', 'audio')
    import wave
    names = sorted(f for f in os.listdir(folder) if f.endswith('.wav'))
    index, snd, samples = {}, bytearray(), bytearray()
    for n in names:
        try:
            w = wave.open(os.path.join(folder, n))
            if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != j.get('sampleRate', 32000):
                problem('assets/audio/' + n, 'not 16-bit mono at %s Hz' % j.get('sampleRate'))
                continue
            pcm = w.readframes(w.getnframes())
        except (OSError, EOFError, wave.Error) as e:
            problem('assets/audio/' + n, str(e))
            continue
        index[n] = len(index)
        nb = n.encode('ascii')
        samples += nb + b'\0' * (40 - len(nb)) + struct.pack('<II', len(snd) // 2, len(pcm) // 2)
        snd += pcm
    events = j.get('events', {})
    files = []
    ev = bytearray()
    for name in sorted(events):
        e = events[name]
        layers = e.get('layers', [])
        if len(layers) > 3 or e.get('bus') not in EVENT_BUS:
            problem('design/audio.json', '%s: bus or layers' % name)
            continue
        nb = name.encode('ascii')
        flags = (1 if e.get('loop') else 0) | (2 if e.get('telegraph') else 0)
        ev += nb + b'\0' * (32 - len(nb)) + struct.pack('<4B2H', EVENT_BUS[e['bus']], int(e.get('priority', 5)), flags, len(layers),
                                                       int(e.get('minGapMs', 0)), int(e.get('maxPerFrame', 0)))
        for k in range(3):
            if k < len(layers):
                L = layers[k]
                first = len(files)
                for f in L['files']:
                    if f not in index:
                        problem('design/audio.json', '%s: no file %s' % (name, f))
                    files.append(index.get(f, 0))
                ev += struct.pack('<2H6f', first, len(L['files']), L.get('gainDb', 0), L.get('delayMs', 0), L['pitch'][0],
                                  L['pitch'][1], L['levelDb'][0], L['levelDb'][1])
            else:
                ev += struct.pack('<2H6f', 0, 0, 0, 0, 1, 1, 0, 0)
    head = b'SQAU' + struct.pack('<3I', len(index), len(events), len(files)) + struct.pack(
        '<7f', *[float(j.get('buses', {}).get(b, -20)) for b in BUSES])
    return [('audio', head + bytes(samples) + bytes(ev) + struct.pack('<%dH' % len(files), *files)), ('snd', bytes(snd))], set(events)


def arena_weather():
    """Each arena's `weather` (kind, density, colour) and `sites` (points by name) as arenas.<id>.weather.* and
    arenas.<id>.sites.* in the tables."""
    folder = os.path.join(ROOT, 'assets', 'arena')
    out = {}
    for fn in sorted(os.listdir(folder)):
        if fn.endswith('.json'):
            a = load_json('assets/arena/' + fn)
            row = {k: a[k] for k in ('weather', 'sites') if a and isinstance(a.get(k), dict)}
            if row:
                out[fn[:-5]] = row
    return {'arenas': out}


def tuning_entry():
    values = {}
    flatten('', load_json('design/tuning.json'), values, 'design/tuning.json')
    flatten('look', load_json('design/look.json'), values, 'design/look.json')
    for t in GAME_TABLES:
        flatten('', load_json('design/%s.json' % t), values, 'design/%s.json' % t)
    # pack A3's atlases: each icon's and stamp's rect in pixels (assets/ui/icons.json, stamps.json)
    for name in ('icons', 'stamps'):
        path = os.path.join(ROOT, 'assets', 'ui', name + '.json')
        if os.path.exists(path):
            j = load_json('assets/ui/%s.json' % name)
            flatten('ui.' + name, j.get(name, {}), values, 'assets/ui/%s.json' % name)
            flatten('ui.%sSize' % name, j.get('size', [1, 1]), values, 'assets/ui/%s.json' % name)
    flatten('', arena_weather(), values, 'assets/arena')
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


def png_pixels(path):
    """An 8-bit, non-interlaced PNG decoded with the standard library: (width, height, channels, bytes, row 0 at the top)."""
    d = open(path, 'rb').read()
    w, h, _, ctype, _, _, _ = struct.unpack('>IIBBBBB', d[16:29])
    ch = {0: 1, 2: 3, 6: 4}[ctype]
    idat = bytearray()
    at = 8
    while at < len(d):
        n, kind = struct.unpack('>I4s', d[at:at + 8])
        if kind == b'IDAT':
            idat += d[at + 8:at + 8 + n]
        at += 12 + n
    raw = zlib.decompress(bytes(idat))
    stride = w * ch
    out = bytearray(stride * h)
    prev = bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        row = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = row[i - ch] if i >= ch else 0
            b = prev[i]
            if f == 1:
                row[i] = (row[i] + a) & 255
            elif f == 2:
                row[i] = (row[i] + b) & 255
            elif f == 3:
                row[i] = (row[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                c = prev[i - ch] if i >= ch else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                row[i] = (row[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = row
        prev = row
    return w, h, ch, bytes(out)


def textures():
    """tex/<name>: u32 width, height, channels, CRC-32 of the pixels (0: not known), then the PNG file."""
    out = []
    srcs = []
    for sub, prefix in (('tex', ''), ('arena', ''), ('fx', ''), ('ui', 'ui_')):  # (assets/ui: pack A3's interface images)
        folder = os.path.join(ROOT, 'assets', sub)
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.endswith('.png'):
                srcs.append((prefix + fn[:-4], os.path.join(folder, fn)))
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
    (kind + 2 when "low": it stops feet, not shots);
    spawners {u32 kind (0 burrow, 1 edge, 2 nest, 3 pod, 4 door, 5 sky, 6 vent: sites.vents), f32 x, y, u32 quadrant (0 up, 1 right, 2 down,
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
            if not STRICT:
                for p in props:
                    if p['mesh'] not in meshes:
                        SKIPPED[rel] = SKIPPED.get(rel, 0) + 1
                props = [p for p in props if p['mesh'] in meshes]
                b[40:44] = struct.pack('<I', len(props))  # the header's prop count (after version, 7 floats, world), after the skip
            for i, p in enumerate(props):
                if p['mesh'] not in meshes:
                    problem(rel, 'prop %d: no mesh %s' % (i, p['mesh']))
                m = p['mesh'].encode('ascii')
                b += m + b'\0' * (24 - len(m)) + struct.pack('<4f', p['x'], p['y'], p['yaw'], p['scale'])
            for bl in blockers:
                low = 2 if bl.get('low') else 0
                if bl['kind'] == 'circle':
                    b += struct.pack('<I5f', 0 | low, bl['x'], bl['y'], bl['r'], 0.0, 0.0)
                else:
                    b += struct.pack('<I5f', 1 | low, bl['x'], bl['y'], bl['w'], bl['d'], bl.get('yaw', 0.0))
            for i, sp in enumerate(spawners):
                if sp['kind'] not in kinds:
                    problem(rel, 'spawner %d: kind %s' % (i, sp['kind']))
                    continue
                b += struct.pack('<I2fI', kinds[sp['kind']], sp['x'], sp['y'], quads.get(sp.get('quadrant'), 255))
            # the arena's vents (sites.vents: where a Ventworm comes up) as spawners of kind 6, after the others
            vents = a.get('sites', {}).get('vents', [])
            for v in vents:
                b += struct.pack('<I2fI', 6, v[0], v[1], 255)
            b[48:52] = struct.pack('<I', len(spawners) + len(vents))  # the header's spawner count
            for li in lights:
                h = li['color'].lstrip('#')
                rgb = [linear(int(h[k:k + 2], 16)) for k in (0, 2, 4)]
                b += struct.pack('<8f', li['x'], li['y'], li['z'], rgb[0], rgb[1], rgb[2], li['strength'], li['range'])
        except (KeyError, TypeError, ValueError, IndexError) as e:
            problem(rel, 'field %s' % e)
            continue
        out.append(('arena/' + fn[:-5], bytes(b)))
    return out


# The hazard vocabulary (CONTENT 2): an arena's `hazards` name these; the number is the code's.
HAZARD_KINDS = {'slow-ground': 1, 'cloud': 2, 'falling-prop': 3, 'deep-water': 4, 'dark': 5, 'slick': 6, 'crusher': 7, 'magnet': 8,
                'thin-ice': 9, 'vent': 10, 'chain-explosive': 11, 'heal-pool': 12, 'vent-jet': 10, 'wave-lane': 13, 'lightning': 14,
                'edge': 15, 'lava': 16, 'conveyor': 17, 'flame-stack': 18, 'reflector': 19, 'gust': 20, 'exploding-prop': 21,
                'falling-sign': 22, 'flood': 23, 'acid': 24, 'rhythm-door': 25, 'drop-egg': 26, 'laser-grid': 27, 'turret': 28,
                'low-gravity': 29, 'breakable-wall': 30}
# a splat map's channels by the names `where` uses (assets/README.md: each world's splat)
SPLAT_CHANNELS = {'moss': 0, 'mud': 1, 'litter': 2, 'rust': 0, 'oil': 1, 'plate': 2, 'ice': 0, 'concrete': 1, 'grating': 2,
                  'wet': 3, 'water': 2, 'paint': 1, 'slag': 0, 'walkway': 1, 'lava': 2,
                  'paving': 0, 'steel': 1, 'flood': 2, 'membrane': 0, 'chitin': 1, 'acid': 2,
                  'carpet': 0, 'glass': 1, 'grille': 2}
# w10: red carpet, green glass floor, blue server grille (marble the rest). w9: red membrane, green chitin plate, blue acid. w8: red paving, green tram steel, blue flood. w4: red mycelium, green glow
# moss, blue black water; w5: green paint; w6: red slag, green walkway, blue lava


def hazard_entries():
    """hazard/<arena>, from an arena's `hazards` (TECH_SPEC 9.3): "SQHZ", u32 1, record count, grid width, grid height; records
    {u32 kind (HAZARD_KINDS), u32 flags (1 lifts enemies, 2 bends bullets, 4 lit by burn, 8 heals enemies, 16 conducts, 32 corrodes,
    64 heroes only), f32 x, y, a (radius or width), b (depth), every, warn, lasts (or on), off, damage, value, chain, region, phase (-1
    none), count, share, amount} (version 2: count, share and amount are world 9's: a drop-egg's hatchlings; a cocoon's teeth, the
    share of cocoons that hold them, the scrap the rest hold); then the ground grid, one byte a 0.5 m
    cell over the arena's rectangle (row 0 at -y): 0, or 1 + the record whose `where` covers it (slow, slick, deep water).
    `where` is "splat.<channel> > t" (the splat map sampled at the cell) or "x|y >|< v" (a region: falling props)."""
    import re
    out = []
    folder = os.path.join(ROOT, 'assets', 'arena')
    for fn in sorted(os.listdir(folder)):
        if not fn.endswith('.json'):
            continue
        rel = 'assets/arena/' + fn
        a = load_json(rel)
        hz = a.get('hazards', []) if a else []
        if not hz:
            continue
        sx, sy = a['size']
        gw, gh = min(160, int(math.ceil(sx / 0.5))), min(128, int(math.ceil(sy / 0.5)))
        grid = bytearray(gw * gh)
        recs = bytearray()
        splat = None
        n = 0
        for i, h in enumerate(hz):
            kind = HAZARD_KINDS.get(h.get('kind'))
            if kind is None:
                problem(rel, 'hazard %d: kind %r is not in the vocabulary' % (i, h.get('kind')))
                continue
            if h['kind'] == 'cloud' and 'x' not in h:
                continue  # shootable pods named by mesh: not a place (the code has no shootable props yet)
            flags = (1 if h.get('liftsEnemies') else 0) | (2 if h.get('bendsBullets') else 0) | \
                (4 if h.get('litBy') == 'burn' else 0) | (8 if h.get('heals') == 'enemies' else 0) | (16 if h.get('conducts') else 0) | \
                (32 if h.get('status') == 'acid' else 0) | (64 if h.get('heroesOnly') else 0) | (128 if h.get('vents') else 0)
            value = h.get('speed', h.get('traction', h.get('dragHeroes', h.get('healPerSecond', h.get('steps', h.get('viewMetres',
                          h.get('pushMetres', h.get('pushLight', h.get('keepsDamageShare', h.get('health', 0))))))))))
            # a gust's heroes' push (m/s) and a breakable wall's shatter ride in `damage`; their bend (degrees) and the
            # shatter's radius in `chain`
            shatter = h.get('shatter', {})
            damage = h.get('damage', h.get('pushHeroes', shatter.get('damage', 0)))
            region = 0.0
            if 'direction' in h:  # a wave lane's way: the axis (1 x, 2 y) times its sign
                dx, dy = h['direction']
                region = (1.0 if abs(dx) > abs(dy) else 2.0) * (1.0 if (dx if abs(dx) > abs(dy) else dy) > 0 else -1.0)
            where = h.get('where', '')
            m = re.search(r'splat\.(\w+)\s*>\s*([0-9.]+)', where)
            r = re.match(r'\s*([xy])\s*([<>])\s*(-?[0-9.]+)', where)
            if r:  # a region: encoded as axis (1 x, 2 y) times the sign of the test, the bound in `chain`
                region = (1.0 if r.group(1) == 'x' else 2.0) * (1.0 if r.group(2) == '>' else -1.0)
            holds = h.get('holds', {})
            vent = h.get('vents', {}) if isinstance(h.get('vents'), dict) else {}
            recs += struct.pack('<II19f', kind, flags, float(h.get('x', 0)), float(h.get('y', 0)),
                                float(h.get('radius', h.get('w', 0))), float(h.get('d', 0)),
                                float(h.get('everySeconds', 0)), float(h.get('warnSeconds', 0)),
                                float(h.get('lastsSeconds', h.get('onSeconds', h.get('crossesInSeconds', 0)))),
                                float(h.get('offSeconds', 0)), float(damage), float(value),
                                float(h.get('chainMetres', h.get('bendDegrees', shatter.get('radius', float(r.group(3)) if r else 0)))),
                                region,
                                float(h.get('phaseSeconds', -1)),
                                float(h.get('count', holds.get('teeth', 0))), float(holds.get('teethShare', 0)), float(holds.get('scrap', 0)),
                                float(h.get('stage', 0)), float(vent.get('pull', 0)), float(vent.get('reach', 0)))
            if m:
                ch = SPLAT_CHANNELS.get(m.group(1))
                if ch is None:
                    problem(rel, 'hazard %d: no splat channel named %s' % (i, m.group(1)))
                else:
                    if splat is None:
                        splat = png_pixels(os.path.join(folder, a['splat']))
                    w, hh, pch, px = splat
                    t = float(m.group(2)) * 255.0
                    for cy in range(gh):
                        v = 1.0 - (cy + 0.5) * 0.5 / sy
                        py = min(hh - 1, max(0, int(v * hh)))
                        for cx in range(gw):
                            u = (cx + 0.5) * 0.5 / sx
                            pxx = min(w - 1, max(0, int(u * w)))
                            if ch < pch and px[(py * w + pxx) * pch + ch] > t:
                                grid[cy * gw + cx] = n + 1
            n += 1
        out.append(('hazard/' + fn[:-5], b'SQHZ' + struct.pack('<4I', 3, n, gw, gh) + bytes(recs) + bytes(grid)))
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
    if len(meshes) > 384:  # src/game/game.h and scene.h kMaxMeshes: the game loads that many (by name) and leaves out the rest
        problem('assets/mesh', '%d meshes, more than the game loads (384)' % len(meshes))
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
    entries += hazard_entries()
    entries += fx_table()
    sound, events = audio_entries()
    entries += sound
    tables = {t: load_json('design/%s.json' % t) for t in GAME_TABLES}
    check_tables(tables, meshes, events)
    tables['tuning'] = load_json('design/tuning.json')
    tables['look'] = load_json('design/look.json')
    tables['arenaWeather'] = arena_weather()
    entries.append(('text', text_entry(tables)))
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
    for rel, n in sorted(SKIPPED.items()):
        print('content: warning: %s: %d props left out (their meshes are not there yet)' % (rel, n))
    if '--check' in argv:
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    old = open(out, 'rb').read() if os.path.exists(out) else None
    if old != pack:  # unchanged content leaves the file's time alone (no relink, no re-copy)
        open(out, 'wb').write(pack)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
