"""The planner's working file for world 4's rows: writes contracts 4.1 to 4.12 into design/contracts.json (replacing any
rows of world 4 there), in the file's own layout, as w03_rows.py does for world 3. K scales a contract's budgets.

    python -I -B tools/rows/w04_rows.py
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
SK, BU, RL, SL, DD = 'skitter', 'burster', 'rimeling', 'sledder', 'dustdevil'
SP, LA, RO, SH, GM = 'sporeling', 'lantern', 'rootling', 'shambler', 'glowmoth'
WORLD = 4
DARK = dict(lamps=6, relightSeconds=3.0, safeMetres=6.0, heroConeMetres=9.0)


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


full = {SP: 6, LA: 1, RO: 1, GM: 2}
roam = {SP: 6, LA: 1, GM: 2}            # no Rootling where every enemy must die: the careful bot does not walk to an enemy that does not come to it (the bake stalls)
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 1) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


contract(1, 'blackout', 'w04_glow_garden', 'Lights Out', 220, K=0.40, ends='last-lamp-lit', blackout=dict(DARK),
         hints=["RELIGHT THE LAMPS. A LIT LAMP IS A SAFE CIRCLE.", "KILL A SPORELING AT YOUR FEET AND YOU FIGHT IN ITS CLOUD."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SP: 1}, **{'from': ['left']}), B('build', 22, 60, {SP: 6, GM: 1}), B('peak', 10, 45, {SP: 6, GM: 2})]),
    W('Wave 2', [B('trickle', 8, 14, {SP: 1}), B('build', 26, 85, {SP: 6, GM: 2, SK: 2}), B('peak', 12, 65, {SP: 6, GM: 2, SK: 2})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {GM: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {SP: 6, GM: 2, SK: 2}), B('peak', 14, 85, {SP: 6, GM: 2, BU: 1}, elites={SP: 2}, eliteAffixes=['swift'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {SP: 6, GM: 2, SK: 2}), B('peak', 24, 105, {SP: 6, GM: 2, BU: 1})])])

contract(2, 'sweep', 'w04_dripstone', 'Growth Targets', 225, K=0.40, hints=["ITS LIGHT MAKES YOU SOFT: +25% TO YOU WHILE YOU STAND IN IT. PICK YOUR MOMENT TO POP IT."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SP: 3, LA: 1}, **{'from': ['left']}), B('build', 22, 60, {SP: 6, LA: 1}), B('peak', 10, 45, {SP: 6, LA: 1, GM: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SP: 1}), B('build', 26, 85, {SP: 6, LA: 1, GM: 2}), B('peak', 12, 65, {SP: 6, LA: 1, GM: 2})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SP: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {SP: 6, LA: 1, GM: 2, RL: 2}), B('peak', 14, 85, {SP: 6, LA: 1, GM: 2, RL: 2}, elites={LA: 1}, eliteAffixes=['shielded'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {SP: 6, LA: 1, GM: 2, RL: 2}), B('peak', 24, 105, {SP: 6, LA: 1, GM: 2, SL: 1})])])

contract(3, 'nest', 'w04_deep_roots', 'Pest Control, Phase Four', 215, K=0.40, ends='last-nest-bursts',
         nest=dict(count=4, health=950, spawnEverySeconds=5, spawn={SP: 4, GM: 2}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=55),
         hints=["ROOTLINGS REGROW UNLESS THE ONES THEY ARE TIED TO DIE WITH THEM."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {SP: 1}), B('build', 24, 65, {SP: 6, RO: 1, GM: 1}), B('peak', 12, 55, {SP: 6, RO: 1, GM: 2})]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SP: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={RO: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(4, 'blackout', 'w04_the_vein', 'Tunnel Vision', 185, K=0.33, ends='last-lamp-lit', blackout=dict(DARK),
         hints=["IT RAISES WHAT YOU KILLED. BURN THE BODIES, OR KILL IT FIRST."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SP: 1}), B('build', 24, 70, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 90, dict(roam)), B('peak', 14, 75, dict(roam, **{SH: 16}), exactly={SH: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {GM: 1}, **{'from': ['left', 'right']}), B('build', 26, 105, dict(roam)), B('peak', 14, 95, dict(roam), elites={SP: 2}, eliteAffixes=['volatile'])], 'powerup')])

contract(5, 'hold', 'w04_mirror_pool', 'Period of Reflection', 125, K=0.40, ends='upload-complete', spike=True, objectiveSeconds=100, waves=[
    W('Uplink 1', [B('siege', 20, 60, {SP: 6, GM: 2}), B('build', 20, 80, dict(full)), B('peak', 12, 70, dict(full))]),
    W('Uplink 2', [B('siege', 22, 90, dict(full)), B('build', 24, 110, dict(full, **{SH: 16}), exactly={SH: 1}), B('peak', 14, 90, dict(full), elites={SP: 2}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 45, {GM: 1}, **{'from': ['left', 'right']}), B('siege', 26, 130, dict(full)), B('peak', 14, 110, dict(full), elites={LA: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(6, 'payday', 'w04_glow_garden', 'Low-Hanging Fruit', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='the bloom', fixedLightTimes=1.5, ambientTimes=1.4, weather='spores'), waves=[
    W('Payday', [B('trickle', 75, 45, {SP: 6, GM: 1})])])

contract(7, 'hunt', 'w04_spore_cathedral', 'Organic Growth', 110, K=0.40, ends='last-mark-dead', marks=4, waves=[
    W('Wave 1', [B('trickle', 12, 18, {SP: 1}), B('build', 26, 70, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 95, dict(roam)), B('peak', 14, 80, dict(roam))], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(roam)), B('peak', 14, 100, dict(roam))], 'powerup')])

contract(8, 'salvage', 'w04_the_vein', 'Buried Assets', 235, K=0.45, ends='quota-in', salvage=dict(quota=5, crates=4, carrySpeedTimes=0.8, throwMetres=5),
         light=dict(name='lamps out', fixedLightTimes=0.6, ambientTimes=0.8, weather='spores'), waves=[
    W('Wave 1', [B('trickle', 10, 16, {SP: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {GM: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={RO: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full, **{RL: 2})), B('peak', 14, 105, dict(full, **{SH: 16}), exactly={SH: 1})], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full, **{RL: 2})), B('peak', 22, 120, dict(full), elites={SP: 2}, eliteAffixes=['volatile'])])])

contract(9, 'blackout', 'w04_dripstone', 'Dark Pattern', 225, K=0.40, ends='last-lamp-lit', spike=True, blackout=dict(DARK, lamps=6, relightSeconds=4.0),
         light=dict(name='deep dark', fixedLightTimes=0.7, ambientTimes=0.5, weather='spores'), waves=[
    W('Wave 1', [B('trickle', 10, 18, {SP: 1}), B('build', 24, 80, dict(roam)), B('peak', 12, 65, dict(roam))]),
    W('Wave 2', [B('build', 26, 100, dict(roam)), B('peak', 14, 85, dict(roam, **{SH: 16}), exactly={SH: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {GM: 1}, **{'from': ['up', 'down']}), B('build', 26, 115, dict(roam)), B('peak', 14, 105, dict(roam), elites={LA: 1, SP: 2}, eliteAffixes=['shielded', 'swift'])], 'powerup'),
    W('Wave 4', [B('build', 24, 120, dict(roam)), B('peak', 22, 115, dict(roam, **{SH: 16}), exactly={SH: 1})])])

contract(10, 'last-call', 'w04_deep_roots', 'Root and Branch', 190, K=0.40, ends='clock-then-pod', objectiveSeconds=175,
         light=dict(name='spore fall', fixedLightTimes=1.1, ambientTimes=1.2, fogTimes=2.0, weather='spores'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 80, {SP: 6, GM: 2}), B('siege', 30, 105, dict(full)), B('siege', 30, 130, dict(full), elites={SP: 2}, eliteAffixes=['volatile']),
                        B('siege', 30, 140, dict(full, **{SH: 16}), exactly={SH: 1}), B('siege', 30, 150, dict(full), elites={LA: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 125, dict(full), elites={SP: 2}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w04_mirror_pool', 'Legacy Systems', 115, K=0.30, ends='boss-dead', boss=dict(kind='old_shambles', supervisor=True, affixes=['giant', 'regenerating'], arriveSeconds=6),
         light=dict(name='still water', fixedLightTimes=1.3, ambientTimes=1.2, wetnessAdd=0.2, weather='spores'), hints=["DO NOT LET GO OF IT: IT MENDS WHEN IT IS LEFT ALONE."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {SP: 1}), B('build', 26, 70, {SP: 6, GM: 2}), B('peak', 14, 60, {SP: 6, GM: 2})]),
    W('Retinue 2', [B('build', 26, 85, {SP: 6, GM: 2, LA: 1}), B('peak', 14, 75, {SP: 6, GM: 2, LA: 1})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {SP: 6, GM: 2, LA: 1}), B('peak', 14, 85, {SP: 6, GM: 2, LA: 1})], 'health')])

contract(12, 'boss', 'w04_spore_cathedral', 'Growth Mindset', 150, K=0.40, ends='boss-dead', boss=dict(kind='mother_cap', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name='the bloom', fixedLightTimes=1.4, ambientTimes=1.3, weather='spores'),
         hints=["FOUR ROOTS, FOUR SIDES. KILL THEM IN ONE SWEEP AND SHE OPENS."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SP: 1}), B('build', 26, 55, {SP: 6, GM: 1}), B('peak', 12, 45, {SP: 6, GM: 1})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {SP: 6, GM: 2}), B('peak', 14, 60, {SP: 6, GM: 2})], 'health'),
    W('Phase 3', [B('build', 26, 75, {SP: 6, GM: 2, LA: 1}), B('peak', 14, 70, {SP: 6, GM: 2, LA: 1})], 'powerup')])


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
assert '{"id": "5.1"' not in s, 'world 5 rows follow world 4: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8').write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
