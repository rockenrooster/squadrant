"""The band's songs: design/songs.json into src/audio/songs.inc (included by src/audio/band.cpp).

The chords are voiced as LIGHTWELL's tools/songs.py does RAVEFORM's (per chord a bass note, a four-note pad voicing, a
stab triad and a sixteen-step arpeggio, voice-led so the pads move by the smallest steps); the Boss section's chords go on
from where the song's left off. A melody without its notes gets them from its rhythm: an arch over the four bars (up from
about A4 to F#5 and home), chord tones on the beats, the scale between, steps preferred, the last note the chord's root.

    python -I -B tools/audio/make_songs.py [--check]
"""
import itertools
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, 'design', 'songs.json')
OUT = os.path.join(ROOT, 'src', 'audio', 'songs.inc')

PC = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
      'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}
QUAL = {'': [0, 4, 7], 'm': [0, 3, 7], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], 'm9': [0, 3, 7, 10, 14],
        '6': [0, 4, 7, 9], '7': [0, 4, 7, 10], '9': [0, 4, 7, 10, 14], 'add9': [0, 4, 7, 14], 'm6': [0, 3, 7, 9],
        'sus2': [0, 2, 7], 'sus4': [0, 5, 7], 'm7b5': [0, 3, 6, 10], '7sus4': [0, 5, 7, 10], 'maj9': [0, 4, 7, 11, 14],
        'madd9': [0, 3, 7, 14], 'dim': [0, 3, 6]}
SCALES = {'minor': [0, 2, 3, 5, 7, 8, 10], 'dorian': [0, 2, 3, 5, 7, 9, 10], 'phrygian': [0, 1, 3, 5, 7, 8, 10],
          'harmonic': [0, 2, 3, 5, 7, 8, 11], 'lydian': [0, 2, 4, 6, 7, 9, 11], 'major': [0, 2, 4, 5, 7, 9, 11]}
ARPS = {
    'updown': [0, 1, 2, 3, 2, 1, 2, 1, 0, 1, 2, 3, 'p', 2, 1, 2],
    'fall': [3, 2, 1, 0, 2, 1, 0, 1, 3, 2, 1, 0, 1, 0, 1, 2],
    'cell3': [0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2, 3],
    'pedal': [4, 0, 4, 1, 4, 2, 4, 1, 4, 0, 4, 1, 4, 2, 4, 3],
    'broken': [0, 2, 1, 3, 2, 4, 3, 5, 4, 3, 2, 4, 1, 3, 0, 2],
    'harp': [0, 1, 2, 3, 4, 3, 2, 1, 1, 2, 3, 4, 5, 4, 3, 2],
}
LEAD = {'saw': 'kLSaw', 'square': 'kLSquare', 'wah': 'kLWah', 'twang': 'kLTwang', 'reed': 'kLReed', 'glass': 'kLGlass',
        'mallet': 'kLMallet', 'siren': 'kLSiren', 'surf': 'kLSurf', 'piano': 'kLPiano', 'throat': 'kLThroat'}
BASS = {'saw': 'kBSaw', 'slap': 'kBSlap', 'sub': 'kBSub', 'dist': 'kBDist', 'synth': 'kBSynth', 'round': 'kBRound'}
STAB = {'saw': 'kSSaw', 'piano': 'kSPiano', 'neon': 'kSNeon', 'mallet': 'kSMallet'}
PAD = {'saw': 'kPSaw', 'bell': 'kPBell', 'breath': 'kPBreath', 'storm': 'kPStorm', 'drone': 'kPDrone', 'organ': 'kPOrgan'}
DRUM = {'kick': 'kKick', 'clap': 'kClap', 'snare': 'kSnare', 'hat': 'kHat', 'ohat': 'kOhat', 'shaker': 'kShaker',
        'impact': 'kImpact', 'wood': 'kWood', 'anvil': 'kAnvil', 'scrap': 'kScrap', 'tom': 'kTom', 'click': 'kClick',
        'hammer': 'kHammer', 'hand': 'kHand', 'radio': 'kRadio', 'rattle': 'kRattle', 'heart': 'kHeart', 'tick': 'kTick',
        'none': 'kDrums'}
LAYERS = ['idle', 'work', 'rush', 'boss']
PATTERNS = ['kick', 'back', 'hat', 'hat16', 'ohat', 'perc0', 'perc1', 'rushKick', 'rushBack', 'bossKick', 'bossBack',
            'bossHat', 'bossPerc']
problems = []


def problem(song, what):
    problems.append('%s: %s' % (song.get('name', '?'), what))


def parse(sym):
    root = sym[:2] if len(sym) > 1 and sym[1] in '#b' else sym[:1]
    return PC[root], QUAL[sym[len(root):]]


def voice(pcs, lo, hi, prev, centre, n, span=15):
    """n notes, one of each chosen pitch class, in [lo, hi], spanning at most `span` semitones; nearest the previous voicing
    (or the centre), seconds between neighbours avoided (they muddy a pad in this register)."""
    best, bestCost = None, 1e9
    options = [[p + 12 * o for o in range(0, 11) if lo <= p + 12 * o <= hi] for p in pcs]
    for combo in itertools.product(*options):
        notes = sorted(combo)
        if len(set(notes)) < n or notes[-1] - notes[0] > span:
            continue
        cost = sum(abs(a - b) for a, b in zip(notes, prev)) if prev else abs(sum(notes) / n - centre) * n
        cost += 3 * sum(1 for a, b in zip(notes, notes[1:]) if b - a <= 2)
        if cost < bestCost:
            best, bestCost = notes, cost
    return best


def chord_data(song, syms, prevPad=None, prevStab=None):
    key = PC[song['key']]
    scale = [(key + s) % 12 for s in SCALES[song['scale']]]
    out = []
    for sym in syms:
        r, ivs = parse(sym)
        pcs = [(r + i) % 12 for i in ivs]
        bass = next(m for m in range(40, 52) if m % 12 == r)
        padPcs = pcs if len(pcs) <= 4 else pcs[1:5]  # a ninth chord rootless (third, fifth, seventh, ninth): the bass has the root
        if len(padPcs) == 3:
            padPcs = padPcs + [padPcs[0]]
        pad = voice(padPcs[:3] if len(set(padPcs)) == 3 else padPcs, 53, 74, prevPad, 62, 3 if len(set(padPcs)) == 3 else 4)
        if len(pad) == 3:
            pad = sorted(pad + [pad[0] + 12])
        stab = voice([pcs[0], pcs[1], pcs[2]], 64, 80, prevStab, 72, 3, span=9)
        prevPad, prevStab = pad, stab
        # the riff's ladder (RAVEFORM's): the triad up through the octaves, from the root nearest F#4 (66), or C4 for the
        # shapes that climb past the octave
        ladder = sorted({p + 12 * o for p in pcs[:3] for o in range(3, 9)})
        shape = ARPS[song['riff']['shape']]
        reach = max(i for i in shape if i != 'p')
        target = 66 if reach <= 3 else 60
        start = min((i for i in range(len(ladder)) if ladder[i] % 12 == r), key=lambda i: abs(ladder[i] - target))
        arp = []
        for idx in shape:
            if idx == 'p':
                top = ladder[start + 3]
                arp.append(max(m for m in range(top - 3, top) if m % 12 in scale))
            else:
                arp.append(ladder[start + idx])
        out.append(dict(bass=bass, pad=pad, stab=stab, arp=arp, pcs=pcs))
    return out, prevPad, prevStab


def kick_hz(song):
    """The kick's body tuned to the key: of the root and fifth, the frequency nearest 55 Hz."""
    cands = [440.0 * 2 ** ((pc + 12 * octave - 69) / 12) for pc in (PC[song['key']], (PC[song['key']] + 7) % 12)
             for octave in range(1, 4)]
    cands = [f for f in cands if 46.0 <= f <= 66.0] or [55.0]
    return round(min(cands, key=lambda f: abs(f - 55.0)), 2)


def melody(song, chords, rootMidi):
    """64 steps: 0 a rest, 1 held, else a MIDI note."""
    m = song['melody']
    rhythm = m['rhythm']
    if len(rhythm) != 4 or any(len(r) != 16 or set(r) - set('x-.') for r in rhythm):
        problem(song, 'melody.rhythm: four bars of sixteen of x - .')
        return [0] * 64
    scale = [(PC[song['key']] + s) % 12 for s in SCALES[song['scale']]]
    events = [(b, st) for b in range(4) for st in range(16) if rhythm[b][st] == 'x']
    notes = []
    if 'notes' in m:
        given = [n for bar in m['notes'] for n in bar]
        if len(given) != len(events) or any(len(bar) != rhythm[b].count('x') for b, bar in enumerate(m['notes'])):
            problem(song, 'melody.notes: one a note of the rhythm, bar by bar')
            return [0] * 64
        notes = [rootMidi + n for n in given]
    else:
        prev = None
        for idx, (b, st) in enumerate(events):
            p = idx / max(1, len(events) - 1)
            target = 69 + 9 * math.sin(math.pi * p)
            tones = chords[b]['pcs']
            strong = st % 4 == 0
            if idx == len(events) - 1:
                cands = [n for n in range(62, 87) if n % 12 == tones[0]]
            else:
                cands = [n for n in range(62, 87) if n % 12 in (tones if strong else scale)]

            def cost(n):
                c = abs(n - target)
                if prev is not None:
                    c += 0.5 * abs(n - prev) + (2.0 if n == prev else 0.0) + (3.0 if abs(n - prev) > 7 else 0.0)
                return c
            n = min(cands, key=cost)
            notes.append(n)
            prev = n
    mel = [0] * 64
    k = 0
    for b in range(4):
        for st in range(16):
            ch = rhythm[b][st]
            if ch == 'x':
                mel[b * 16 + st] = notes[k]
                k += 1
            elif ch == '-':
                mel[b * 16 + st] = 1
    if mel[0] == 1:
        problem(song, 'melody: the first step holds nothing')
    return mel


def check_pattern(song, name, p, allow_empty=False):
    if allow_empty and p == '':
        return
    if len(p) != 16 or set(p) - set('.123456789'):
        problem(song, '%s: sixteen of 1-9 or .' % name)


def notes_c(lst, cap, song, name):
    if len(lst) > cap:
        problem(song, '%s: at most %d notes' % (name, cap))
        lst = lst[:cap]
    for n in lst:
        if len(n) != 4 or not (0 <= n[0] < 16):
            problem(song, '%s: [step 0-15, semitones, velocity, length]' % name)
    return '{' + ', '.join('{%d, %d, %.2ff, %.2ff}' % (a, b, c, d) for a, b, c, d in lst) + '}', len(lst)


def emit(songs):
    lines = ['// Generated by tools/audio/make_songs.py from design/songs.json: do not edit by hand.',
             'constexpr int kSongCount = %d;' % len(songs), 'const Song kSongs[kSongCount] = {']
    for s in songs:
        rootMidi = 48 + PC[s['key']]
        work, pp, ps = chord_data(s, s['chords'])
        boss, _, _ = chord_data(s, s['boss'], pp, ps)
        v = s['voices']
        d = s['drums']
        for name in PATTERNS:
            check_pattern(s, 'drums.' + name, d.get(name, ''), allow_empty=name.startswith('rush'))
        for name in ('work', 'boss'):
            check_pattern(s, 'stab.' + name, s['stab'][name])
        check_pattern(s, 'riff.gate', s['riff']['gate'])
        for k, table in (('riff', LEAD), ('melody', LEAD)):
            if v[k] not in table:
                problem(s, 'voices.%s: %r' % (k, v[k]))
        for k, table in (('bass', BASS), ('stab', STAB), ('pad', PAD)):
            if len(v[k]) != 2 or any(x not in table for x in v[k]):
                problem(s, 'voices.%s: two of %s' % (k, sorted(table)))
        for k in ('back', 'hat'):
            if v[k] not in DRUM:
                problem(s, 'voices.%s: %r' % (k, v[k]))
        if len(v['perc']) != 2 or any(x not in DRUM for x in v['perc']):
            problem(s, 'voices.perc: two drums')
        if any(l not in LAYERS for l in s['melody']['layers']):
            problem(s, 'melody.layers: of %s' % LAYERS)
        if problems:
            continue
        mel = melody(s, boss if s['melody']['layers'] == ['boss'] else work, rootMidi)
        pulse, np_ = notes_c(s['bass']['pulse'], 8, s, 'bass.pulse')
        groove, ng = notes_c(s['bass']['groove'], 12, s, 'bass.groove')
        bb, nb = notes_c(s['bass']['boss'], 12, s, 'bass.boss')
        layers = sum(1 << LAYERS.index(l) for l in s['melody']['layers'])

        def chords_c(cs):
            return '{' + ', '.join('{%d, {%s}, {%s}, {%s}}' % (c['bass'], ', '.join(map(str, c['pad'])), ', '.join(map(str, c['stab'])),
                                                               ', '.join(map(str, c['arp']))) for c in cs) + '}'

        def q(p):
            return '"%s"' % p
        lines.append('    // %s (world %d): %s %s at %d, %s | boss %s; %s.' % (
            s['name'], s['world'], s['key'], s['scale'], s['bpm'], ' '.join(s['chords']), ' '.join(s['boss']), s.get('word', 'the theme')))
        lines.append('    {.name = "%s", .bpm = %.1ff, .rootMidi = %d, .swingPct = %d,' % (s['name'], s['bpm'], rootMidi, s['swing']))
        lines.append('     .kickHz = %.2ff, .kickDecay = %.3ff, .kickDrive = %.2ff, .kickClick = %.2ff,' % (
            s['kick'].get('hz', kick_hz(s)), s['kick']['decay'], s['kick']['drive'], s['kick']['click']))
        lines.append('     .riff = %s, .melody = %s, .melodyLayers = %d,' % (LEAD[v['riff']], LEAD[v['melody']], layers))
        lines.append('     .bass = {%s, %s}, .stab = {%s, %s}, .pad = {%s, %s},' % (
            BASS[v['bass'][0]], BASS[v['bass'][1]], STAB[v['stab'][0]], STAB[v['stab'][1]], PAD[v['pad'][0]], PAD[v['pad'][1]]))
        lines.append('     .back = Band::%s, .hat = Band::%s, .perc = {Band::%s, Band::%s},' % (
            DRUM[v['back']], DRUM[v['hat']], DRUM[v['perc'][0]], DRUM[v['perc'][1]]))
        lines.append('     .delayFb = %.2ff, .delayMix = %.2ff, .trimDb = %.1ff, .idleDb = %.1ff,' % (
            s['delay']['feedback'], s['delay']['mix'], s.get('level', {}).get('trim', 0.0), s.get('level', {}).get('idle', 8.0)))
        lines.append('     .chords = %s,' % chords_c(work))
        lines.append('     .boss = %s,' % chords_c(boss))
        lines.append('     .kick = %s, .backPat = %s, .hatOff = %s, .hat16 = %s, .ohat = %s, .perc0 = %s, .perc1 = %s,' % tuple(
            q(d[k]) for k in ('kick', 'back', 'hat', 'hat16', 'ohat', 'perc0', 'perc1')))
        lines.append('     .stabPat = %s, .riffGate = %s, .rushKick = %s, .rushBack = %s,' % (
            q(s['stab']['work']), q(s['riff']['gate']), q(d['rushKick']), q(d['rushBack'])))
        lines.append('     .bossKick = %s, .bossBack = %s, .bossHat = %s, .bossPerc = %s, .bossStab = %s,' % (
            q(d['bossKick']), q(d['bossBack']), q(d['bossHat']), q(d['bossPerc']), q(s['stab']['boss'])))
        lines.append('     .mel = {%s},' % ', '.join(map(str, mel)))
        lines.append('     .pulse = %s, .pulseN = %d,' % (pulse, np_))
        lines.append('     .groove = %s, .grooveN = %d,' % (groove, ng))
        lines.append('     .bossBass = %s, .bossBassN = %d},' % (bb, nb))
    lines.append('};')
    return '\n'.join(lines) + '\n'


def main():
    songs = json.load(open(SRC, encoding='utf-8'))['songs']
    if [s['world'] for s in songs] != list(range(len(songs))):
        problems.append('songs: one a world, 0 (the theme) to 10, in order')
    text = emit(songs)
    if problems:
        for p in problems:
            print('design/songs.json: ' + p)
        return 1
    if '--check' in sys.argv:
        cur = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
        print('songs.inc is current' if cur == text else 'songs.inc is stale: run tools/audio/make_songs.py')
        return 0 if cur == text else 1
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    for s in songs:
        print('%-18s %3d bpm %-2s %-9s kick %.1f Hz  melody %s' % (s['name'], s['bpm'], s['key'], s['scale'], s['kick'].get('hz', kick_hz(s)),
                                                                   '+'.join(s['melody']['layers'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
