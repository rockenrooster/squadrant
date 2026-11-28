"""The missions' own rows (GAME_DESIGN 7; Opus as the planner): the nest every NEST contract stands up at its arena's
sites.nests (its health, spawn and glow are each contract's `nest`), and contract 10.8's `haul` in the numbers the other
HAUL contracts use.

    python -I -B tools/rows/mission_rows.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')

NEST = dict(id='nest', name='Nest', world=0, mesh='nest', scale=1.0, size='large', role='boss-part', health=500, speed=0, radius=1.4, hitRadius=1.6, cost=0,
            arrival=['burrow'], move=dict(verb='rooted', turnDegreesPerSecond=0),
            note='NEST\'s nest: health, what it spawns and how often, its armour and its glow are the contract\'s `nest`; armoured but on the side '
                 'that glows (its facing, which turns)',
            sound=dict(death='explosion_medium'), hit='armour', gooScale=1.5, scrap=60, shake=0.3)


def load(path):
    raw = open(path, 'rb').read()
    return raw.decode('utf-8').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n')


p = os.path.join(D, 'enemies.json')
s, nl = load(p)
s = '\n'.join(ln for ln in s.split('\n') if not ln.startswith('  {"id": "nest"'))
a = s.rindex('\n ]\n}')
head = s[:a].rstrip()
head = head[:-1] if head.endswith(',') else head
s = head + ',\n  ' + json.dumps(NEST) + s[a:]
json.loads(s)
open(p, 'w', encoding='utf-8', newline=nl).write(s)
print('enemies.json: the nest')

p = os.path.join(D, 'contracts.json')
s, nl = load(p)
old = '"haul": {"legs": 4, "carrySpeedTimes": 0.85}'
new = '"haul": {"speed": 1.5, "withinMetres": 5, "stops": 3, "stopSeconds": 14}'
if old in s:
    s = s.replace(old, new)
    json.loads(s)
    open(p, 'w', encoding='utf-8', newline=nl).write(s)
    print('contracts.json: 10.8 haul as the others')
