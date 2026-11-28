"""The planner's working file for world 9's rows (pack A12, The Brood Deep; Opus as the planner, the owner's word of
2026-11-27): writes the Skitterkind, evolved (Hatchling, Bladeguard, Egg Cluster, Reaver, Carrier, Royal Guard), The Nurse, the
Queen-Regent and her guards into design/enemies.json and design/bosses.json (one line a row; rows of these ids already there
are replaced) and contracts 9.1 to 9.12 into design/contracts.json (replacing any rows of world 9), as w08_rows.py does.
K scales a contract's budgets.

    python -I -B tools/rows/w09_rows.py

CONTENT 3.9 and 3.11. The fauna's colours are look.json's world 9 row: body #5A1430, second #C89A6A, glow #FFB02E.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 9
SND_S = dict(idle='w09_idle', attack='w09_attack', death='death_small')
SND_M = dict(idle='w09_idle', attack='w09_big_roar', death='death_medium')
SND_L = dict(windup='w09_big_windup', attack='w09_big_roar', step='maul_step', death='death_large')

# ------------------------------------------------------------------ enemies
E = [
    dict(id='hatchling', name='Hatchling', world=9, mesh='skitter', scale=0.8, scaleJitter=[0.85, 1.1], size='small', health=10, speed=5.0, radius=0.38,
         cost=1, arrival=['burrow', 'edge'], move=dict(verb='chase', turnDegreesPerSecond=360),
         attacks=[dict(verb='bite', damage=4, range=0.8, windup=0.25, cooldown=0.9, clip='attack')],
         note='the brood the others hatch and drop: a Skitter of the deep at the deep\'s own numbers (world 1\'s Skitter, scaled to contract 100, '
              'is a 16-times Skitter; the brood here comes by the dozen)',
         sound=SND_S, hit='flesh', gooScale=0.45, scrap=2),
    dict(id='bladeguard', name='Bladeguard', world=9, mesh='bladeguard', scale=1.2, scaleJitter=[0.95, 1.05], size='medium', health=100, speed=4.8, radius=0.55,
         cost=6, arrival=['edge', 'burrow'], move=dict(verb='chase', turnDegreesPerSecond=260),
         attacks=[dict(verb='bite', damage=7, range=1.3, windup=0.35, cooldown=1.3, clip='attack', note='a slash of both blades')],
         defence=dict(verb='parry', when='hit', afterSeconds=0.6, holdSeconds=1.2, deflects=['bullet', 'slug', 'pellet', 'nail'], damageTimes=0.0, clip='special',
                      then=dict(verb='charge', metres=6.0, speed=13, damage=10, onlyIfHitWhileParrying=True, clip='attack'),
                      note='CONTENT 3.9: 0.6 s after the first hit of a burst its blades come up for 1.2 s and bullets glance off them; hit it meanwhile and it '
                           'lunges 6 m at whoever did, for 22. Fire, stop, fire; or bring something that is not a bullet (flame, blasts, arcs, beams go through)'),
         sound=SND_M, hit='armour', gooScale=0.8, scrap=24),
    dict(id='egg_cluster', name='Egg Cluster', world=9, mesh='egg_cluster', scale=1.0, scaleJitter=[0.9, 1.1], size='small', health=25, speed=0, radius=0.7, cost=4,
         arrival=['burrow'], move=dict(verb='rooted', turnDegreesPerSecond=0),
         attacks=[dict(verb='hatch', kind='hatchling', count=6, seconds=8.0, healthShare=0.4, clip='special',
                       note='six Hatchlings when its 8 s run out, the clutch beating faster as they do; broken first, nothing comes of it')],
         sound=dict(death='death_small'), hit='flesh', gooScale=1.0, scrap=8),
    dict(id='reaver', name='Reaver', world=9, mesh='reaver', scale=1.0, scaleJitter=[0.9, 1.1], size='medium', health=70, speed=4.4, radius=0.5, cost=4,
         arrival=['burrow', 'edge'], move=dict(verb='chase', turnDegreesPerSecond=300),
         attacks=[dict(verb='bite', damage=8, range=1.0, windup=0.3, cooldown=1.1, clip='attack'),
                  dict(verb='trail', seconds=6.0, width=2.0, damagePerSecond=6, status='acid', note='acid behind it for 6 s wherever it runs: heroes only, and corroding')],
         onDeath=dict(pool=dict(radius=2.0, seconds=8.0, damagePerSecond=8, status='acid', note='it bursts into acid 4 m across: kill it where you will not need to stand')),
         sound=SND_M, hit='flesh', gooScale=1.2, scrap=16),
    dict(id='carrier', name='Carrier', world=9, mesh='carrier', scale=1.3, size='large', health=220, speed=2.4, radius=1.1, cost=12,
         arrival=['edge'], move=dict(verb='fly', height=1.8, range=9.0, turnDegreesPerSecond=90,
                                     note='it hangs 9 m off the squad; to drop its brood it flies over them and lets it go behind them'),
         attacks=[dict(verb='spawn', kind='hatchling', count=4, everySeconds=5.0, behind=True, healthShare=0.4, clip='attack',
                       note='every 5 s it crosses over the squad and four Hatchlings (0.4 of one) fall 5 m behind them')],
         onDeath=dict(crash=dict(radius=3.0, damage=80, note='shot down, it falls: 80 to everything within 3 m, its own kind too. Bring it down on its friends')),
         sound=dict(idle='w09_idle', death='explosion_small'), hit='flesh', gooScale=1.6, scrap=40, shake=0.15),
    dict(id='royal_guard', name='Royal Guard', world=9, mesh='royal_guard', scale=1.0, size='large', health=600, speed=3.0, radius=1.0, hitRadius=1.4, cost=18,
         arrival=['edge'], move=dict(verb='guard', radius=6.0, wards=['egg_cluster', 'carrier', 'nurse'], turnDegreesPerSecond=120,
                                     note='within 6 m of its ward, between it and the nearest hero, its body in the way of the shots; a ward of those kinds first, '
                                          'else the costliest other enemy near it; none, and it walks at you'),
         attacks=[dict(verb='slam', damage=16, radius=3.2, trigger=3.0, windup=0.9, cooldown=2.8, telegraph=dict(kind='disc', radius=3.2), clip='windup',
                       releaseClip='attack')],
         sound=SND_L, hit='flesh', gooScale=2.0, scrap=60, shake=0.2),
    dict(id='nurse', name='The Nurse', title='Site Supervisor', world=9, mesh='carrier', scale=1.3, size='large', role='supervisor', health=300, speed=2.6, radius=1.2,
         cost=60, arrival=['edge'], healthBar=True, move=dict(verb='fly', height=1.8, range=10.0, turnDegreesPerSecond=90),
         attacks=[dict(verb='spawn', kind='hatchling', count=4, everySeconds=6.0, behind=True, healthShare=0.4, clip='attack'),
                  dict(verb='lob', damage=10, range=20, windup=0.8, cooldown=3.5, flightSeconds=1.0, telegraph=dict(kind='disc', radius=1.8),
                       pool=dict(radius=1.8, seconds=6.0, damagePerSecond=8, status='acid'), clip='attack', releaseClip='attack',
                       note='she spits acid where you stand; Vampiric, she heals by what it does')],
         onDeath=dict(crash=dict(radius=4.0, damage=100)),
         sound=dict(idle='w09_idle', windup='w09_windup', attack='w09_spit', death='explosion_large'), hit='flesh', gooScale=2.5, scrap=300, shake=0.25),
    dict(id='queens_guard', name="Queen's Guard", world=9, mesh='royal_guard', scale=0.85, size='large', role='boss-part', health=45, speed=3.2, radius=0.9,
         hitRadius=1.2, cost=0, arrival=['burrow'], move=dict(verb='guard', radius=5.0, wards=['boss'], turnDegreesPerSecond=140),
         attacks=[dict(verb='slam', damage=12, radius=3.0, trigger=2.8, windup=0.8, cooldown=2.6, telegraph=dict(kind='disc', radius=3.0), clip='windup',
                       releaseClip='attack')],
         sound=SND_L, hit='flesh', gooScale=1.6, scrap=20, shake=0.12),
    dict(id='queen_regent', name='The Queen-Regent', title='Acting Monarch', world=9, mesh='queen_regent', scale=1.0, size='large', role='boss', health=450, speed=0,
         radius=2.4, cost=150, arrival=['burrow'], healthBar=True,
         move=dict(verb='rooted', turnDegreesPerSecond=60, note='she keeps to a chamber and goes under to the next (bosses.json chambers)'),
         attacks=[dict(verb='bite', damage=18, range=2.6, windup=0.7, cooldown=2.2, clip='windup', releaseClip='attack', note='her claws sweep in front of her'),
                  dict(verb='spawn', kind='egg_cluster', count=1, everySeconds=20.0, clip='special', note='she lays a cluster beside her')],
         sound=dict(windup='w09_big_windup', attack='w09_big_roar', death='explosion_large'), hit='flesh', gooScale=5.0, scrap=1000, shake=0.5),
]

SUP = dict(id='nurse', name='The Nurse', title='Site Supervisor', world=9, contract='9.11', enemy='nurse', **{'is': 'carrier'}, affixes=['giant', 'vampiric'],
           arena='w09_the_larder', retinue='two Royal Guards that keep under her, and the contract\'s waves',
           rule=dict(note='her brood falls behind the squad every 5 s; she heals by what her acid does, and her neighbours by half of it'),
           bar=dict(name='THE NURSE', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

BOSS = dict(id='queen_regent', name='The Queen-Regent', title='Acting Monarch', world=9, contract='9.12', enemy='queen_regent', arena='w09_royal_antechamber',
            what='The hive\'s queen and her guards.', at='sites.boss.at',
            arenaRule=dict(note='four chambers, one a quadrant, each behind a sphincter door on the heart\'s beat; she keeps to one, laying clusters, then goes under to the next'),
            chambers=dict(at='sites.boss.chambers', guards=dict(kind='queens_guard', count=2), stayMaxSeconds=30.0, leaveAfterHealthShare=0.25, underSeconds=2.5,
                          note='she comes up in a chamber with her guards round her; nothing hurts her while one of them lives; she leaves after stayMaxSeconds or '
                               'leaveAfterHealthShare of her health, for the next chamber round, and her guards come up with her there'),
            weakPoint=dict(when='her chamber\'s guards are dead', what='all of her', damageTimes=1.0),
            phases=[
                dict(name='Court', belowHealthShare=1.0, chambers=dict(guards=2), loop=[dict(verb='spawn', kind='egg_cluster', clip='special')]),
                dict(name='Succession', belowHealthShare=0.66, chambers=dict(guards=2, stayMaxSeconds=26.0),
                     adds=dict(verb='spawn', every='each 10% of her health lost', everyHealthShare=0.1, kind='reaver', count=2, **{'from': 'round her'}),
                     loop=[dict(verb='spawn', kind='egg_cluster', clip='special')]),
                dict(name='Abdication', belowHealthShare=0.33, chambers=dict(guards=3, stayMaxSeconds=22.0),
                     adds=dict(verb='spawn', every='each 10% of her health lost', everyHealthShare=0.1, kind='bladeguard', count=2, **{'from': 'round her'}),
                     loop=[dict(verb='spawn', kind='egg_cluster', clip='special')])],
            bar=dict(name='THE QUEEN-REGENT', sub='ACTING MONARCH'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 9; world 10')


def load(path):
    raw = open(path, 'rb').read()
    return raw.decode('utf-8').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n')


def put_rows(path, rows, before):
    """Drops any one-line rows of these ids, then puts the rows in before the marker (the list's closing bracket)."""
    s, nl = load(path)
    ids = {r['id'] for r in rows}
    s = '\n'.join(ln for ln in s.split('\n') if not any(ln.startswith('  {"id": "%s"' % i) for i in ids))
    a = s.rindex(before) if before == '\n ]\n}' else s.index(before)
    head = s[:a].rstrip()
    head = head[:-1] if head.endswith(',') else head
    s = head + ''.join(',\n  ' + json.dumps(r) for r in rows) + s[a:]
    json.loads(s)
    open(path, 'w', encoding='utf-8', newline=nl).write(s)


put_rows(os.path.join(D, 'enemies.json'), E, '\n ]\n}')
put_rows(os.path.join(D, 'bosses.json'), [SUP], '\n ],\n "bosses"')
put_rows(os.path.join(D, 'bosses.json'), [BOSS], '\n ]\n}')
print('enemies.json: %d rows of world 9; bosses.json: the supervisor and the boss' % len(E))

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK = 'hatchling'                                       # world 9's brood (not world 1's Skitter)
BG, EC, RV, CA, RG = 'bladeguard', 'egg_cluster', 'reaver', 'carrier', 'royal_guard'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


brood = {SK: 2, EC: 1}                                 # the first: Hatchlings and the clocks on the wall
roam = {SK: 2, RV: 2, BG: 1, EC: 1}                    # (a Hatchling is world 9's fodder, as a Skitter is world 1's)
full = dict(roam, **{CA: 1})                           # the Carrier once it is known (a fifth of the budget a time)
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 2) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


KK = 0.28
DARK = dict(name='the deep', sunTimes=0.6, ambientTimes=0.8, fixedLightTimes=1.2, weather='motes')
contract(1, 'nest', 'w09_egg_hall', 'Hatchery Audit', 145, K=0.125, ends='last-nest-bursts',
         nest=dict(count=4, health=150, spawnEverySeconds=8, spawn={SK: 4, EC: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=70),
         hints=["AN EGG CLUSTER HATCHES WHEN ITS BEAT RUNS OUT. BREAK IT FIRST.", "A RED CIRCLE OVERHEAD: AN EGG IS COMING DOWN."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {SK: 1}), B('build', 24, 60, dict(brood)), B('peak', 12, 50, dict(brood))]),
    W('Wave 2', [B('build', 26, 85, dict(brood, **{RV: 1})), B('peak', 14, 75, dict(brood, **{RV: 1}))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SK: 1}, **{'from': ['up', 'down']}), B('build', 26, 100, dict(roam)), B('peak', 14, 90, dict(roam), elites={RV: 1}, eliteAffixes=['swift'])],
      'powerup')])

contract(2, 'sweep', 'w09_acid_baths', 'Pool Maintenance', 225, K=0.24,
         hints=["ACID: 15 A SECOND. KEEP TO THE CAUSEWAYS.", "A REAVER'S TRAIL IS ACID, AND SO IS WHERE IT DIES."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 22, 60, {SK: 6, RV: 2}), B('peak', 10, 45, {SK: 6, RV: 2})]),
    W('Wave 2', [B('trickle', 8, 14, {SK: 1}), B('build', 26, 85, dict(brood, **{RV: 2})), B('peak', 12, 65, dict(brood, **{RV: 2}))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SK: 1}, **{'from': ['left', 'right']}), B('build', 28, 100, dict(roam)), B('peak', 14, 85, dict(roam), elites={RV: 1},
                                                                                                                   eliteAffixes=['volatile'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(roam)), B('peak', 24, 105, dict(roam))])])

contract(3, 'hold', 'w09_royal_antechamber', 'Reception Duty', 130, K=0.22, ends='upload-complete', objectiveSeconds=95,
         hints=["A BLADEGUARD TURNS BULLETS ONCE IT IS HIT. FIRE, STOP, FIRE.", "THE DOORS SHUT ON THE BEAT."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {SK: 6, BG: 1}), B('build', 20, 70, {SK: 6, BG: 1, EC: 1}), B('peak', 12, 60, {SK: 6, BG: 1, EC: 1})]),
    W('Uplink 2', [B('siege', 22, 80, dict(roam)), B('build', 24, 100, dict(roam)), B('peak', 14, 80, dict(roam), elites={BG: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {SK: 1}, **{'from': ['up', 'down']}), B('siege', 26, 120, dict(roam)), B('peak', 14, 100, dict(roam), elites={RV: 1},
                                                                                                               eliteAffixes=['shielded'])], 'powerup')])

contract(4, 'nest', 'w09_the_lattice', 'Structural Survey', 120, K=0.125, ends='last-nest-bursts',
         nest=dict(count=4, health=150, spawnEverySeconds=8, spawn={SK: 5, EC: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=70),
         hints=["A CARRIER DROPS ITS BROOD BEHIND YOU. SHOOT IT DOWN ON ITS FRIENDS.", "THE DEEP HAS NO BOTTOM. THE BRIDGES DO."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {SK: 1}), B('build', 24, 65, dict(roam)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SK: 1}, **{'from': ['left', 'right']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={BG: 1},
                                                                                                                  eliteAffixes=['regenerating'])], 'powerup')])

contract(5, 'blackout', 'w09_the_throat', 'Gut Feeling', 130, K=0.26, ends='last-lamp-lit', spike=True,
         blackout=dict(lamps=6, relightSeconds=10.0, safeMetres=6.0, heroConeMetres=9.0),
         light=dict(name='the glow fails', sunTimes=0.0, ambientTimes=0.5, fixedLightTimes=1.0, weather='motes'),
         hints=["A ROYAL GUARD NEVER LEAVES WHAT IT GUARDS. KILL THE WARD, OR GO THROUGH IT."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 22, 60, dict(roam)), B('peak', 10, 45, dict(roam), exactly={RG: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SK: 1}), B('build', 26, 85, dict(full)), B('peak', 12, 65, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SK: 1}, **{'from': ['left', 'right']}), B('build', 28, 100, dict(full)), B('peak', 14, 85, dict(full), exactly={RG: 1})],
      'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(full)), B('peak', 24, 105, dict(full), elites={BG: 1}, eliteAffixes=['swift'])])])

contract(6, 'payday', 'w09_acid_baths', 'Liquid Assets', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='acid light', sunTimes=0.8, ambientTimes=1.2, fixedLightTimes=1.4, weather='motes'), waves=[
    W('Payday', [B('trickle', 75, 45, {SK: 8, RV: 1})])])

contract(7, 'hunt', 'w09_egg_hall', 'Head Count', 120, K=KK, ends='last-mark-dead', marks=4, light=DARK,
         hints=["THE MARKED ONES WEAR A RING. THE REST ARE IN THE WAY."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {SK: 1}), B('build', 26, 70, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 95, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={BG: 1}, eliteAffixes=['shielded'])], 'powerup')])

contract(8, 'rush', 'w09_the_throat', 'Peristalsis', 150, K=0.1875, ends='everyone-in-the-pod', objectiveSeconds=145,
         rush=dict(gates=3, killsToOpen=[20, 25, 30], hordeEverySeconds=5),
         hints=["THE THROAT SQUEEZES ON THE BEAT. GO THROUGH WHILE IT IS OPEN."], waves=[
    W('The run', [B('siege', 30, 90, dict(brood)), B('siege', 30, 110, dict(roam)), B('siege', 30, 130, dict(roam), elites={RV: 1}, eliteAffixes=['volatile']),
                  B('siege', 30, 140, dict(full), elites={BG: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(full))], 'heavy_ammo')])

contract(9, 'salvage', 'w09_the_larder', 'Inventory', 75, K=0.26, ends='quota-in', spike=True,
         salvage=dict(quota=8, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         hints=["A COCOON MAY HOLD SCRAP. OR TEETH."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {SK: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), exactly={RG: 1})], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full))], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full)), B('peak', 22, 120, dict(full), elites={RV: 2}, eliteAffixes=['volatile'])])])

contract(10, 'last-call', 'w09_the_lattice', 'Last Orders', 198, K=0.23, ends='clock-then-pod', objectiveSeconds=175, light=DARK,
         hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, dict(roam)), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={RV: 2}, eliteAffixes=['volatile']),
                        B('siege', 30, 145, dict(full), elites={BG: 1}, eliteAffixes=['shielded']), B('siege', 30, 155, dict(full), exactly={RG: 1}),
                        B('peak', 20, 130, dict(full), elites={BG: 1}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w09_the_larder', 'Night Shift', 150, K=0.16, ends='boss-dead', boss=dict(kind='nurse', supervisor=True, affixes=['giant', 'vampiric'], arriveSeconds=6),
         hints=["THE NURSE HEALS BY WHAT SHE HITS. DO NOT STAND IN HER ACID."], waves=[
    W('Ward 1', [B('trickle', 10, 16, {SK: 1}, exactly={RG: 2}), B('build', 26, 70, dict(brood)), B('peak', 14, 60, dict(brood))]),
    W('Ward 2', [B('build', 26, 85, dict(roam)), B('peak', 14, 75, dict(roam))], 'heavy_ammo'),
    W('Ward 3', [B('build', 26, 95, dict(roam)), B('peak', 14, 85, dict(roam))], 'health')])

contract(12, 'boss', 'w09_royal_antechamber', 'Succession Plan', 260, K=0.15, ends='boss-dead',
         boss=dict(kind='queen_regent', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name='the court', sunTimes=0.8, ambientTimes=1.1, fixedLightTimes=1.4, weather='motes'),
         hints=["NOTHING HURTS HER WHILE A GUARD OF HERS STANDS IN HER CHAMBER. THEM FIRST."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SK: 1}), B('build', 26, 55, dict(brood)), B('peak', 12, 45, dict(brood))], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, dict(brood, **{RV: 1})), B('peak', 14, 60, dict(brood, **{RV: 1}))], 'health'),
    W('Phase 3', [B('build', 26, 75, dict(roam)), B('peak', 14, 70, dict(roam))], 'powerup')])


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


s, nl = load(P)
assert '{"id": "10.1"' not in s, 'world 10 rows follow world 9: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
