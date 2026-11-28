"""The planner's working file for world 2's rows: writes contracts 2.1 to 2.12 into design/contracts.json (replacing any
rows of world 2 there), in the file's own layout. The JSON is the source; this is how its numbers were tuned against
the bake (K scales a contract's budgets).

    python -I -B tools/rows/w02_rows.py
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
SK, SP, BU, HO, MA = 'skitter', 'spitter', 'burster', 'hopper', 'maul'
SB, DD, MT, SJ, JH = 'scrapback', 'dustdevil', 'magnetick', 'sandjaw', 'junkhurler'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


full = {SK: 4, SB: 2, DD: 3, MT: 1, SJ: 2}
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='2.%d' % n, world=2, number=n, index=12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 4) % 12], par=par, sweepsForStar=2, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


contract(1, 'sweep', 'w02_salt_pan', 'Salvage Rights', 215, K=0.65, hints=["THE DOOR STOPS BULLETS. GO ROUND IT."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 3, SB: 1}, **{'from': ['left']}), B('build', 22, 60, {SK: 5, SB: 2}), B('peak', 10, 45, {SK: 4, SB: 2})]),
    W('Wave 2', [B('trickle', 8, 14, {DD: 1}), B('build', 26, 85, {SK: 4, SB: 2, DD: 3}), B('peak', 12, 65, {SB: 2, DD: 3, BU: 2})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {DD: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {SK: 4, SB: 3, DD: 3, SP: 1}),
                 B('peak', 14, 85, {SK: 4, SB: 3, DD: 3, SP: 1}, elites={SB: 1}, eliteAffixes=['regenerating'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {SK: 5, SB: 3, DD: 3, SP: 1}), B('peak', 24, 105, {SK: 5, SB: 3, DD: 3, MA: 20}, exactly={MA: 1})])])

contract(2, 'rush', 'w02_tanker_graveyard', 'Critical Path', 155, K=0.45, ends='everyone-in-the-pod', objectiveSeconds=140,
         rush=dict(gates=3, killsToOpen=[25, 35, 45], hordeEverySeconds=6), hints=["A GATE OPENS ON KILLS. WHAT IS BEHIND YOU DOES NOT STOP."], waves=[
    W('The run', [B('siege', 30, 80, {SK: 5, DD: 4}), B('siege', 30, 100, {SK: 4, DD: 4, SB: 2}), B('siege', 30, 120, {SK: 4, DD: 4, SB: 2, BU: 2}),
                  B('siege', 30, 140, {SK: 4, DD: 4, SB: 2, BU: 2}, elites={DD: 1}, eliteAffixes=['swift']), B('peak', 25, 130, {SK: 5, DD: 4, SB: 3})], 'heavy_ammo')])

contract(3, 'hold', 'w02_crusher_yard', 'Hold Music', 180, K=0.60, ends='upload-complete', objectiveSeconds=95, hints=["THE ONE WITH THE MAGNET EATS YOUR BULLETS. KILL IT FIRST."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {SK: 6, SB: 1}), B('build', 20, 70, {SK: 5, SB: 2, MT: 1}), B('peak', 12, 60, {SK: 4, DD: 3, MT: 1})]),
    W('Uplink 2', [B('siege', 22, 80, {SK: 5, SB: 2, DD: 2, MT: 1}), B('build', 24, 100, {SK: 5, SB: 2, DD: 2, MT: 1}),
                   B('peak', 14, 80, {SK: 5, SB: 2, DD: 3, MT: 1}, elites={SB: 1}, eliteAffixes=['armoured'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {DD: 1}, **{'from': ['left', 'right']}), B('siege', 26, 120, {SK: 5, SB: 2, DD: 3, MT: 2}),
                   B('peak', 14, 100, {SK: 5, SB: 2, DD: 3, MT: 2, BU: 2})], 'powerup')])

contract(4, 'hunt', 'w02_dune_bowl', 'Headcount', 110, K=0.62, ends='last-mark-dead', marks=4, hints=["A RING ON THE SAND: SOMETHING IS COMING UP UNDER IT."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {SK: 3, SJ: 1}), B('build', 26, 70, {SK: 5, DD: 2, SJ: 1}), B('peak', 12, 55, {SK: 5, DD: 2, SJ: 1, JH: 1})]),
    W('Wave 2', [B('build', 26, 95, {SK: 4, SB: 2, DD: 2, SJ: 2, JH: 1}), B('peak', 14, 80, {SK: 4, SB: 2, DD: 2, SJ: 2, JH: 1})], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, {SK: 4, SB: 2, DD: 3, SJ: 3, JH: 1}), B('peak', 14, 100, {SK: 4, SB: 2, DD: 3, SJ: 3, JH: 1})], 'powerup')])

contract(5, 'salvage', 'w02_wreck_row', 'Write-Off', 235, K=0.65, ends='quota-in', spike=True, salvage=dict(quota=5, crates=6, carrySpeedTimes=0.8, throwMetres=5), waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 45, {DD: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full, **{JH: 1})),
                 B('peak', 14, 85, dict(full), elites={DD: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full, **{JH: 1})), B('peak', 14, 105, dict(full), elites={SB: 1, SJ: 1}, eliteAffixes=['volatile', 'armoured'])], 'powerup'),
    W('Wave 4', [B('ambush', 6, 50, {SK: 3, DD: 2}, **{'from': ['up', 'left']}), B('build', 24, 130, dict(full, **{JH: 1})),
                 B('peak', 22, 125, dict(full, **{MA: 20}), exactly={MA: 1})])])

contract(6, 'payday', 'w02_salt_pan', 'Loose Change', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='dust front', sunColour='#FFE2B0', sunTimes=0.7, ambientTimes=1.1, fogTimes=2.5, weather='dust'), waves=[
    W('Payday', [B('trickle', 75, 60, {SK: 5, DD: 2})])])

contract(7, 'nest', 'w02_dune_bowl', 'Pest Control, Phase Two', 205, K=0.65, ends='last-nest-bursts',
         nest=dict(count=4, health=650, spawnEverySeconds=5, spawn={SK: 3, SJ: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=45),
         light=dict(name='dusk', sunColour='#FFB07A', sunTimes=0.6, ambientTimes=0.85, weather='dust'), waves=[
    W('Wave 1', [B('trickle', 12, 16, {SK: 1}), B('build', 24, 60, {SK: 5, SJ: 2, DD: 2}), B('peak', 12, 50, {SK: 5, SJ: 2, SB: 2})]),
    W('Wave 2', [B('build', 26, 85, dict(full)), B('peak', 14, 75, dict(full, **{JH: 1}))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SJ: 1}, **{'from': ['up', 'down']}), B('build', 26, 105, dict(full, **{JH: 1})),
                 B('peak', 14, 95, dict(full), elites={SJ: 1}, eliteAffixes=['frenzied'])], 'powerup')])

contract(8, 'haul', 'w02_wreck_row', 'Goods in Transit', 220, K=0.65, ends='hauler-arrives', haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         light=dict(name='storm front', sunColour='#E8D8C0', sunTimes=0.55, ambientTimes=1.15, fogTimes=2.0, weather='dust'), waves=[
    W('Leg 1', [B('trickle', 10, 18, {SK: 1}), B('build', 24, 80, dict(full)), B('peak', 12, 65, dict(full))]),
    W('Leg 2', [B('ambush', 6, 30, {DD: 1, SK: 3}, **{'from': ['up']}), B('build', 26, 105, dict(full, **{JH: 1})),
                B('peak', 14, 90, dict(full), elites={MT: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 35, {SJ: 1, SK: 4}, **{'from': ['down', 'right']}), B('build', 26, 120, dict(full, **{JH: 1})),
                B('peak', 16, 110, dict(full, **{MA: 20}), exactly={MA: 1})], 'powerup')])

contract(9, 'rush', 'w02_magnet_field', 'Fast Track', 165, K=0.55, ends='everyone-in-the-pod', spike=True, objectiveSeconds=150,
         rush=dict(gates=3, killsToOpen=[30, 40, 55], hordeEverySeconds=5), waves=[
    W('The run', [B('siege', 30, 90, {SK: 5, DD: 3, MT: 1}), B('siege', 30, 115, {SK: 4, DD: 3, SB: 2, MT: 1}), B('siege', 30, 140, dict(full)),
                  B('siege', 30, 160, dict(full), elites={MT: 1}, eliteAffixes=['magnetic']), B('peak', 30, 150, dict(full, **{MA: 20}), exactly={MA: 1})], 'heavy_ammo')])

contract(10, 'last-call', 'w02_tanker_graveyard', 'Close of Business', 185, K=0.42, ends='clock-then-pod', objectiveSeconds=170,
         light=dict(name='sunset', sunColour='#FF9A5A', sunTimes=0.65, ambientTimes=0.8, weather='dust'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 80, {SK: 6, DD: 3, SB: 1}), B('siege', 30, 105, dict(full)), B('siege', 30, 130, dict(full), elites={DD: 1}, eliteAffixes=['volatile']),
                        B('siege', 30, 140, dict(full, **{JH: 1})), B('siege', 30, 150, dict(full), elites={SB: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 125, dict(full), elites={DD: 2}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w02_magnet_field', 'Repossession', 110, K=0.50, ends='boss-dead', boss=dict(kind='repo_man', supervisor=True, affixes=['giant', 'swift'], arriveSeconds=6),
         light=dict(name='haze', sunColour='#FFF0D0', sunTimes=0.8, ambientTimes=1.2, fogTimes=1.8, weather='dust'), hints=["IT COMES UP UNDER WHOEVER STANDS APART. STAND TOGETHER."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {SK: 1}), B('build', 26, 70, {SK: 5, DD: 3, SB: 1}), B('peak', 14, 60, {SK: 5, DD: 3, SB: 1})]),
    W('Retinue 2', [B('build', 26, 85, {SK: 5, DD: 3, SB: 2, SJ: 1}), B('peak', 14, 75, {SK: 5, DD: 3, SB: 2, SJ: 1})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {SK: 5, DD: 3, SB: 2, SJ: 1}), B('peak', 14, 85, {SK: 5, DD: 3, SB: 2, SJ: 1})], 'health')])

contract(12, 'boss', 'w02_crusher_yard', 'Asset Management', 185, K=0.50, ends='boss-dead', boss=dict(kind='hoarder', supervisor=False, affixes=[], arriveSeconds=6),
         light=dict(name='floodlights', sunColour='#8AA4D8', sunTimes=0.3, ambientTimes=0.7, fixedLightTimes=2.0, weather='dust'),
         hints=["BREAK THE BOX. THEN BREAK THE PILES BEFORE IT FINDS ANOTHER."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SK: 1}), B('build', 26, 55, {SK: 5, DD: 3}), B('peak', 12, 45, {SK: 5, DD: 3})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {SK: 5, DD: 3, SB: 2}), B('peak', 14, 60, {SK: 5, DD: 3, SB: 2})], 'health'),
    W('Phase 3', [B('build', 26, 75, {SK: 5, DD: 3, SB: 2, SJ: 1}), B('peak', 14, 70, {SK: 5, DD: 3, SB: 2, SJ: 1})], 'powerup')])


def row(c):
    """One contract in the file's layout: a line a field group, a line a beat."""
    head = {k: v for k, v in c.items() if k not in ('waves', 'ends', 'extract', 'firstTime')}
    keys = list(head)
    line1 = ', '.join('%s: %s' % (json.dumps(k), json.dumps(head[k])) for k in keys[:7])
    line2 = ', '.join('%s: %s' % (json.dumps(k), json.dumps(head[k])) for k in keys[7:10])
    out = ['  {' + line1 + ',', '   ' + line2 + ',']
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
assert '{"id": "3.1"' not in s, 'world 3 rows follow world 2: this script would cut them off (edit the JSON, or cut and re-add them)'
a = s.find('\n\n  {"id": "2.1"')
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8').write(s)
print('contracts.json: world 2, %d rows' % len(C))
