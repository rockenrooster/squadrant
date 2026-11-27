"""P6's wiring check (subplans/P6 exit 1): every event of design/audio.json is posted by the game, and every sample in
assets/audio is used by an event. Reads the sources, no build needed.
  python -I -B tools/audio_wiring.py        exit 0 when nothing is unwired
An event counts as posted when the view posts it: by name in the code (eventIndex("x")), through view.cpp's kSoundNames
table with its id posted (ev_[sX]), or through a weapon's or enemy's sound.* row whose field the view posts (v.shot ...)."""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


audio = json.loads(read('design/audio.json'))
events = audio['events']
names = list(events.keys()) if isinstance(events, dict) else [e['id'] for e in events]
src = ''.join(read(os.path.relpath(p, ROOT)) for p in glob.glob(os.path.join(ROOT, 'src', '**', '*.cpp'), recursive=True))
view = read('src/game/view.cpp')

# a name the code spells out (eventIndex("x"), or chosen between: c ? "x" : "y"), the name table aside
names_block = re.search(r'kSoundNames\[sCount\] = \{.*?\};', view, re.S).group(0)
posted = set(re.findall(r'"([a-z0-9_]+)"', src.replace(names_block, ''))) & set(names)
# kSoundNames: posted when its id is used as ev_[sX] somewhere other than the table fill
ids = re.search(r'enum SoundId \{(.*?)\};', view, re.S).group(1).replace('\n', ' ')
ids = [t.strip() for t in ids.split(',') if t.strip() and t.strip() != 'sCount']
table = re.findall(r'"([a-z0-9_]+)"', re.search(r'kSoundNames\[sCount\] = \{(.*?)\};', view, re.S).group(1))
unposted_ids = []
rest = src.replace(re.search(r'enum SoundId \{.*?\};', view, re.S).group(0), '')
for sid, name in zip(ids, table):
    if re.search(r'\b' + sid + r'\b', rest):  # (ev_[sX], ev_[c ? sX : sY], ev_[sQuad1 + q] with its range below)
        posted.add(name)
    else:
        unposted_ids.append(name)
for m in re.finditer(r'ev_\[(s\w+) \+ clampv\([^,]+, 0, (\d)\)\]', src):  # a run of ids from one
    k = ids.index(m.group(1))
    posted.update(table[k:k + int(m.group(2)) + 1])
# the tables' sound rows, by the view field each fills
fields = {}
for m in re.finditer(r'v\.(\w+) = ev\("(\w+)"\)', view):
    fields[m.group(2)] = m.group(1)
for table_name, var in (('weapons', 'wv'), ('enemies', 'ev')):
    rows = json.loads(read(f'design/{table_name}.json'))
    rows = rows[table_name] if isinstance(rows, dict) else rows
    for row in rows:
        for k, n in (row.get('sound') or {}).items():
            f = fields.get(k)
            if f and re.search(r'\.' + f + r'\b', view.replace(f'v.{f} = ev', '')):
                posted.add(n)
unwired = [n for n in names if n not in posted]
# samples: each event's files
used = set()


def wavs(x):
    if isinstance(x, str) and x.endswith('.wav'):
        used.add(os.path.basename(x))
    elif isinstance(x, dict):
        for v in x.values():
            wavs(v)
    elif isinstance(x, list):
        for v in x:
            wavs(v)


wavs(events)
samples = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, 'assets', 'audio', '*.wav')))
unused = [s for s in samples if s not in used]
print(f'audio wiring: {len(names) - len(unwired)} of {len(names)} events posted; {len(samples) - len(unused)} of {len(samples)} samples used')
if unwired:
    print('  not posted:', ', '.join(unwired))
if unused:
    print('  samples no event uses:', ', '.join(unused))
sys.exit(1 if unwired or unused else 0)
