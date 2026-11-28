"""The songs' levels (AUDIO_DIRECTION 2): renders every song's four layers with squadrant_headless --render-music, measures
their loudness (ffmpeg's ebur128), and writes each song's `level` into design/songs.json: `trim` (dB, every layer) puts
Work at -24.5 LUFS (the room's reverb in the game adds a little), `idle` (dB over the trim) puts Idle at -16. The trims
are gains after the band's soft drive, so one pass lands them; run tools/audio/make_songs.py and rebuild after.

    python -I -B tools/audio/music_levels.py [--dry]
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SONGS = os.path.join(ROOT, 'design', 'songs.json')
EXE = os.path.join(ROOT, 'build', 'desktop-dev', 'squadrant_headless.exe')
OUT = os.path.join(ROOT, 'captures', 'music')
WORK, IDLE = -24.5, -16.0


def lufs(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    t = r.stderr[r.stderr.rfind('Summary:'):]
    m = re.search(r'I:\s+(-?[\d.]+) LUFS', t)
    p = re.search(r'Peak:\s+(-?[\d.]+) dBFS', t)
    return float(m.group(1)), float(p.group(1))


def main():
    songs = json.load(open(SONGS, encoding='utf-8'))['songs']
    os.makedirs(OUT, exist_ok=True)
    text = open(SONGS, encoding='utf-8').read()
    print('song               Idle   Work   Rush   Boss   (LUFS; true peak of the loudest)  trim  idle')
    for i, s in enumerate(songs):
        got = []
        for layer in range(4):
            wav = os.path.join(OUT, 'level_s%d_l%d.wav' % (i, layer))
            subprocess.run([EXE, '--render-music', '%d,%d' % (i, layer), '--seconds', '24', '--out', wav], check=True,
                           capture_output=True)
            got.append(lufs(wav))
        lv = s.get('level', {})
        trim0, idle0 = lv.get('trim', 0.0), lv.get('idle', 8.0)
        dt = WORK - got[1][0]
        trim = round(trim0 + dt, 1)
        idle = round(idle0 + (IDLE - got[0][0]) - dt, 1)
        print('%-18s %6.1f %6.1f %6.1f %6.1f   %5.1f dBTP %27s %5.1f %5.1f' % (
            s['name'], got[0][0], got[1][0], got[2][0], got[3][0], max(g[1] for g in got), '', trim, idle))
        level = '"level": {"trim": %.1f, "idle": %.1f}, ' % (trim, idle)
        pat = re.compile(r'("world": %d, )("level": \{[^}]*\}, )?' % s['world'])
        if not pat.search(text):
            print('  (no "world": %d, in songs.json)' % s['world'])
            continue
        text = pat.sub(lambda m: m.group(1) + level, text, count=1)
    if '--dry' not in sys.argv:
        json.loads(text)
        open(SONGS, 'w', encoding='utf-8', newline='\n').write(text)
        print('wrote design/songs.json: run tools/audio/make_songs.py and rebuild')
    return 0


if __name__ == '__main__':
    sys.exit(main())
