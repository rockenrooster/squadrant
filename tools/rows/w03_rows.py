"""The planner's working file for world 3's rows: writes contracts 3.1 to 3.12 into design/contracts.json (replacing any
rows of world 3 there), in the file's own layout, as w02_rows.py does for world 2. K scales a contract's budgets.

    python -I -B tools/rows/w03_rows.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, 'design', 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK, BU, DD, SB, MA = 'skitter', 'burster', 'dustdevil', 'scrapback', 'maul'
RL, SH, SL, VW, FM = 'rimeling', 'shardback', 'sledder', 'ventworm', 'frostmother'
WORLD = 3


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


full = {RL: 6, SH: 2, SL: 2, VW: 1}
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 8) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


contract(1, 'haul', 'w03_pipeline', 'Cold Chain', 215, K=0.50, ends='hauler-arrives', haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         hints=["THEIR BITE SLOWS YOU. FIRE THAWS YOU.", "A WHITE LINE ON THE ICE: SOMETHING IS ABOUT TO COME DOWN IT."], waves=[
    W('Leg 1', [B('trickle', 10, 18, {RL: 1}), B('build', 24, 80, {RL: 6, SL: 1}), B('peak', 12, 65, {RL: 6, SL: 2})]),
    W('Leg 2', [B('ambush', 6, 35, {RL: 1}, **{'from': ['up']}), B('build', 26, 105, {RL: 6, SL: 2, SK: 2}), B('peak', 14, 90, {RL: 6, SL: 2, SK: 2})], 'heavy_ammo'),
    W('Leg 3', [B('build', 26, 120, {RL: 6, SL: 2, SK: 2, DD: 1}), B('peak', 16, 110, {RL: 6, SL: 2, DD: 2}, elites={SL: 1}, eliteAffixes=['armoured'])], 'powerup')])

contract(2, 'sweep', 'w03_pump_station', 'Pressure Test', 220, K=0.50, hints=["SHOOT A SHARDBACK AND IT CURLS: YOUR BULLETS COME BACK. WAIT FOR IT TO OPEN."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {RL: 3, SH: 1}, **{'from': ['left']}), B('build', 22, 60, {RL: 6, SH: 1}), B('peak', 10, 45, {RL: 5, SH: 2})]),
    W('Wave 2', [B('trickle', 8, 14, {RL: 1}), B('build', 26, 85, {RL: 6, SH: 2, SL: 1}), B('peak', 12, 65, {RL: 6, SH: 2, SL: 2})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {RL: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {RL: 6, SH: 2, SL: 2, SB: 1}),
                 B('peak', 14, 85, {RL: 6, SH: 2, SL: 2, SB: 1}, elites={SH: 1}, eliteAffixes=['regenerating'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {RL: 6, SH: 2, SL: 2, SB: 1}), B('peak', 24, 105, {RL: 6, SH: 2, SL: 2, MA: 20}, exactly={MA: 1})])])

contract(3, 'hold', 'w03_tank_farm', 'Stock Take', 170, K=0.60, ends='upload-complete', objectiveSeconds=95, hints=["A VENT THAT RATTLES HAS A WORM IN IT."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {RL: 6, SL: 1}), B('build', 20, 70, {RL: 6, SH: 1, VW: 1}), B('peak', 12, 60, {RL: 6, SL: 2, VW: 1})]),
    W('Uplink 2', [B('siege', 22, 80, dict(full)), B('build', 24, 100, dict(full)), B('peak', 14, 80, dict(full), elites={RL: 2}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {SL: 1, RL: 3}, **{'from': ['left', 'right']}), B('siege', 26, 120, dict(full)), B('peak', 14, 100, dict(full, **{BU: 2}))], 'powerup')])

contract(4, 'rush', 'w03_pipeline', 'Burst Main', 160, K=0.45, ends='everyone-in-the-pod', objectiveSeconds=145, rush=dict(gates=3, killsToOpen=[25, 35, 45], hordeEverySeconds=6),
         light=dict(name='aurora', sunColour='#9CFFD0', sunTimes=0.9, ambientTimes=1.3, weather='snow'), hints=["KILL THE MOTHER'S SACS, OR THE BROOD NEVER STOPS."], waves=[
    W('The run', [B('siege', 30, 80, {RL: 6, SL: 2}), B('siege', 30, 100, dict(full)), B('siege', 30, 120, dict(full, **{FM: 14}), exactly={FM: 1}),
                  B('siege', 30, 140, dict(full), elites={SL: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(full))], 'heavy_ammo')])

contract(5, 'nest', 'w03_loading_dock', 'Pest Control, Phase Three', 210, K=0.50, ends='last-nest-bursts', spike=True,
         nest=dict(count=4, health=800, spawnEverySeconds=5, spawn={RL: 4, SL: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=50), waves=[
    W('Wave 1', [B('trickle', 12, 16, {RL: 1}), B('build', 24, 65, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full, **{FM: 14}), exactly={FM: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {RL: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(full)),
                 B('peak', 14, 100, dict(full), elites={SH: 1, SL: 1}, eliteAffixes=['frenzied', 'armoured'])], 'powerup')])

contract(6, 'payday', 'w03_pump_station', 'Frozen Assets', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='night shift', sunColour='#7A9CE0', sunTimes=0.6, ambientTimes=0.9, fixedLightTimes=1.5, weather='snow'), waves=[
    W('Payday', [B('trickle', 75, 50, {RL: 6, SL: 1})])])

contract(7, 'salvage', 'w03_loading_dock', 'Recoverable Losses', 235, K=0.60, ends='quota-in', salvage=dict(quota=5, crates=6, carrySpeedTimes=0.8, throwMetres=5),
         light=dict(name='snowfall', sunColour='#B8D0FF', sunTimes=0.8, ambientTimes=1.2, fogTimes=2.0, weather='snow'), waves=[
    W('Wave 1', [B('trickle', 10, 16, {RL: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {SL: 1, RL: 3}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={VW: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full, **{SB: 1})), B('peak', 14, 105, dict(full, **{FM: 14}), exactly={FM: 1})], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full, **{SB: 1})), B('peak', 22, 120, dict(full), elites={SH: 1}, eliteAffixes=['volatile'])])])

contract(8, 'hunt', 'w03_whiteout_ridge', 'Cold Call', 110, K=0.50, ends='last-mark-dead', marks=4, waves=[
    W('Wave 1', [B('trickle', 12, 18, {RL: 1}), B('build', 26, 70, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 95, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full))], 'powerup')])

contract(9, 'hold', 'w03_frozen_lake', 'Thin Ice', 170, K=0.60, ends='upload-complete', spike=True, objectiveSeconds=100, hints=["DARK ICE BREAKS UNDER THREE STEPS."], waves=[
    W('Uplink 1', [B('siege', 20, 60, {RL: 6, SL: 2}), B('build', 20, 80, dict(full)), B('peak', 12, 70, dict(full))]),
    W('Uplink 2', [B('siege', 22, 90, dict(full)), B('build', 24, 110, dict(full, **{FM: 14}), exactly={FM: 1}), B('peak', 14, 90, dict(full), elites={SL: 2}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 45, {SL: 1, RL: 2}, **{'from': ['left', 'right']}), B('siege', 26, 130, dict(full)),
                   B('peak', 14, 110, dict(full, **{FM: 14}), exactly={FM: 1}, elites={SH: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(10, 'last-call', 'w03_tank_farm', 'Winter Hours', 190, K=0.45, ends='clock-then-pod', objectiveSeconds=175,
         light=dict(name='last light', sunColour='#FFB08A', sunTimes=0.9, ambientTimes=1.0, weather='snow'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 80, {RL: 6, SL: 2}), B('siege', 30, 105, dict(full)), B('siege', 30, 130, dict(full), elites={RL: 2}, eliteAffixes=['volatile']),
                        B('siege', 30, 140, dict(full, **{FM: 14}), exactly={FM: 1}), B('siege', 30, 150, dict(full), elites={SH: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 125, dict(full), elites={SL: 2}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w03_whiteout_ridge', 'Childcare Provision', 115, K=0.45, ends='boss-dead', boss=dict(kind='nanny_frost', supervisor=True, affixes=['giant', 'shielded'], arriveSeconds=6),
         light=dict(name='whiteout', sunColour='#D0E0FF', sunTimes=0.9, ambientTimes=1.4, fogTimes=3.0, weather='snow'), hints=["SHOCK STRIPS HER BUBBLE. THEN THE SACS."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {RL: 1}), B('build', 26, 70, {RL: 6, SL: 1}), B('peak', 14, 60, {RL: 6, SL: 1, SH: 1})]),
    W('Retinue 2', [B('build', 26, 85, {RL: 6, SL: 1, SH: 1}), B('peak', 14, 75, {RL: 6, SL: 2, SH: 1})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {RL: 6, SL: 2, SH: 1}), B('peak', 14, 85, {RL: 6, SL: 2, SH: 1})], 'health')])

contract(12, 'boss', 'w03_frozen_lake', 'Cold Storage', 215, K=0.45, ends='boss-dead', boss=dict(kind='permafrost', supervisor=False, affixes=[], arriveSeconds=6),
         light=dict(name='aurora', sunColour='#9CFFD0', sunTimes=0.9, ambientTimes=1.3, fixedLightTimes=1.4, weather='snow'),
         hints=["A DOOR A SIDE. BREAK ONE AND SHOOT WHAT GLOWS BEHIND IT."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {RL: 1}), B('build', 26, 55, {RL: 6, SL: 1}), B('peak', 12, 45, {RL: 6, SL: 1})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {RL: 6, SL: 2}), B('peak', 14, 60, {RL: 6, SL: 2})], 'health'),
    W('Phase 3', [B('build', 26, 75, {RL: 6, SL: 2, SH: 1}), B('peak', 14, 70, {RL: 6, SL: 2, SH: 1})], 'powerup')])


def row(c):
    head = {k: v for k, v in c.items() if k not in ('waves', 'ends', 'extract', 'firstTime')}
    keys = list(head)
    out = ['  {' + ', '.join('%s: %s' % (json.dumps(k), json.dumps(head[k])) for k in keys[:7]) + ',',
           '   ' + ', '.join('%s: %s' % (json.dumps(k), json.dumps(head[k])) for k in keys[7:10]) + ',']
    for k in keys[10:]:
        out.append('   %s: %s,' % (json.dumps(k), json.dumps(head[k])))
    out.append('   "waves": [')
    ws = []
    for w in c['waves']:
        beats = ',\n'.join('      ' + json.dumps(b) for b in w['beats'])
        ws.append('    {"name": %s, "beats": [\n%s]%s}' % (json.dumps(w['name']), beats, (',\n     "crate": ' + json.dumps(w['crate'])) if 'crate' in w else ''))
    out.append(',\n'.join(ws))
    out.append('   ],')
    tail = '   "ends": %s, "extract": %s' % (json.dumps(c['ends']), json.dumps(c['extract']))
    if 'firstTime' in c:
        tail += ',\n   "firstTime": ' + json.dumps(c['firstTime'])
    out.append(tail + '}')
    return '\n'.join(out)


s = open(P, encoding='utf-8').read()
assert '{"id": "4.1"' not in s, 'world 4 rows follow world 3: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8').write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
