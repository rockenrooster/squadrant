"""The planner's working file for world 6's rows: writes the Cinderkin, the Shift Boss and The Foreman into
design/enemies.json and design/bosses.json (one line a row; rows of these ids already there are replaced) and contracts
6.1 to 6.12 into design/contracts.json (replacing any rows of world 6), as w05_rows.py does. K scales a contract's budgets.

    python -I -B tools/rows/w06_rows.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 6
T = lambda r, s: dict(kind='disc', radius=r, seconds=s)

# ------------------------------------------------------------------ enemies
E = [
    dict(id='cinder', name='Cinder', world=6, mesh='cinder', scale=1.0, scaleJitter=[0.85, 1.2], size='small', health=35, speed=6.0, radius=0.4, cost=2,
         arrival=['burrow', 'edge'], move=dict(verb='chase', turnDegreesPerSecond=300),
         attacks=[dict(verb='bite', damage=9, range=0.9, windup=0.25, cooldown=1.0, clip='attack'),
                  dict(verb='trail', seconds=2.0, width=1.0, damagePerSecond=12, status='burn', note='2 s of flame on the floor behind it wherever it runs: heroes only')],
         sound=dict(idle='skitter_idle', attack='skitter_attack', death='death_small'), hit='flesh', gooScale=0.5, scrap=8),
    dict(id='slagger', name='Slagger', world=6, mesh='slagger', scale=1.0, scaleJitter=[0.95, 1.1], size='medium', health=200, speed=2.4, radius=1.0, cost=7,
         arrival=['burrow', 'edge'], move=dict(verb='chase', turnDegreesPerSecond=140),
         attacks=[dict(verb='bite', damage=15, range=1.5, windup=0.4, cooldown=1.4, clip='attack'),
                  dict(verb='split', on='death', into=2, generations=2, healths=[80, 25], scales=[0.65, 0.4], speeds=[3.2, 4.4], damages=[10, 6], clip='special', seconds=0.4,
                       note='dead, it swells 0.4 s (clip special) and comes apart into two of 80, each of those into two of 25: seven in all; an explosion in those 0.4 s hits what comes out')],
         sound=dict(attack='maul_roar', step='maul_step', death='death_medium'), hit='shell', gooScale=1.6, scrap=20),
    dict(id='bellows', name='Bellows', world=6, mesh='bellows', scale=1.0, size='medium', health=130, speed=3.0, radius=0.8, cost=5,
         arrival=['burrow', 'edge'], move=dict(verb='keep-range', range=8, band=1.5),
         attacks=[dict(verb='push', metres=5.0, coneDegrees=50, range=9.0, damage=4, windup=0.6, cooldown=4.5, telegraph=dict(kind='line', length=9, width=4.0),
                       clip='windup', releaseClip='attack', overLowBlockers=True, note='a hero it blows over a channel lip is in the molten metal: 60 a second until out'),
                  dict(verb='pull', metres=4.0, range=10.0, seconds=1.0, afterPushSeconds=1.2, clip='special', note='then it draws the same cone back in')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='death_medium'), hit='metal', gooScale=1.0, scrap=18),
    dict(id='fixer', name='Fixer', world=6, mesh='fixer', scale=1.0, size='small', health=45, speed=5.0, radius=0.45, cost=4,
         arrival=['edge', 'burrow'], move=dict(verb='fly', height=1.8, turnDegreesPerSecond=260, target='most-hurt-enemy', fleeHeroesMetres=8.0,
                                               note='it keeps to the most hurt enemy and away from heroes: behind the crowd'),
         attacks=[dict(verb='heal', perSecond=40, range=6.0, target='most-hurt-enemy', clip='attack', holdClip='attack', beam=dict(color='#FF5A14'))],
         sound=dict(death='explosion_small'), hit='metal', gooScale=0.4, scrap=14),
    dict(id='ladler', name='Ladler', world=6, mesh='ladler', scale=1.0, size='medium', health=160, speed=1.6, radius=0.9, cost=6,
         arrival=['edge', 'burrow'], move=dict(verb='keep-range', range=12, band=2.0),
         attacks=[dict(verb='lob', damage=14, range=15, windup=0.7, cooldown=2.4, flightSeconds=1.2, telegraph=dict(kind='disc', radius=1.5),
                       pool=dict(radius=1.5, seconds=8.0, damagePerSecond=30), maxPools=3, clip='windup', releaseClip='attack',
                       note='CONTENT 3.6: a 3 m pool of molten metal for 8 s, three at a time (its fourth puts out its first). 30 a second, not the floor\'s 60, while the bot cannot see pools')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', step='maul_step', death='death_medium'), hit='metal', gooScale=1.2, scrap=20),
    dict(id='shift_boss', name='Shift Boss', title='Site Supervisor', world=6, mesh='shift_boss', scale=1.0, size='large', role='supervisor', health=600, speed=2.4,
         radius=1.3, cost=60, arrival=['edge'], healthBar=True, move=dict(verb='chase', turnDegreesPerSecond=120),
         attacks=[dict(verb='bite', damage=10, range=1.9, windup=0.6, cooldown=2.4, clip='attack'),
                  dict(verb='split', on='death', into=4, generations=3, healths=[260, 90, 30], scales=[0.6, 0.4, 0.27], speeds=[2.8, 3.6, 4.6], damages=[12, 8, 5],
                       clip='special', seconds=0.6, note='CONTENT 3.11: four ways, three times; its rule in bosses.json has the numbers')],
         sound=dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='death_large'), hit='shell', gooScale=3.0, scrap=300, shake=0.3),
    dict(id='foreman', name='The Foreman', title='Head of Plant Operations', world=6, mesh='foreman', scale=1.0, size='large', role='boss', health=1350, speed=3.0, radius=2.2,
         cost=120, arrival=['edge'], healthBar=True, move=dict(verb='orbit', along='sites.boss.rail', range=22, band=3.0, turnDegreesPerSecond=60,
                                                               note='it runs on its rail round the outside of the arena and never leaves it'),
         attacks=[dict(verb='lob', damage=14, range=28, windup=1.4, cooldown=5.0, flightSeconds=1.5, telegraph=dict(kind='disc', radius=3.0),
                       pool=dict(radius=2.0, seconds=5.0, damagePerSecond=12), clip='windup', releaseClip='attack', note='its ladle, poured from the boom'),
                  dict(verb='pull', metres=6.0, range=16.0, windup=1.0, cooldown=9.0, telegraph=dict(kind='ring', radius=2.0), clip='idle', note='the magnet: it drags one hero toward the rail')],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.5, note='plate all round: half damage until its own ladle has poured on it (design/bosses.json)'),
         sound=dict(windup='maul_windup', attack='maul_roar', death='explosion_large'), hit='metal', hitFront='armour', gooScale=4.0, scrap=900, shake=0.5),
]

SUP = dict(id='shift_boss', name='Shift Boss', title='Site Supervisor', world=6, contract='6.11', enemy='shift_boss', **{'is': 'slagger'}, affixes=['giant', 'volatile'],
           arena='w06_stack_row', retinue="its own pieces (four, then sixteen, then sixty-four of them at most) and the contract's waves",
           rule=dict(note='dead, it splits four ways, three times; every piece is Volatile. A piece that dies in a lit flame stack or in molten metal does not split',
                     splitInto=4, generations=3, pieceCap=24, noSplitIn=['flame-stack', 'lava']),
           bar=dict(name='SHIFT BOSS', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

BOSS = dict(id='foreman', name='The Foreman', title='Head of Plant Operations', world=6, contract='6.12', enemy='foreman', arena='w06_crucible',
            what='A crane on a rail round the arena.', at='sites.boss.at',
            arenaRule=dict(rail='sites.boss.rail', railSpeed=3.0, note='it runs the rail both ways and stops to work; the ring floor loses ground to its pools'),
            ladle=dict(bone='ladle', when='its boom is out over the floor (clip windup, 1.2 s) and while it pours', healthShare=0.05, stunSeconds=4.0, selfDamageShare=0.06,
                       note='shoot the ladle while it is overhead: at 5% of its health in hits the ladle tips on the cab (clip special, 4 s) and it takes 6% of its health'),
            weakPoint=dict(when='its own ladle has poured on it', what='the cab', damageTimes=2.5, stunSeconds=4.0),
            phases=[
                dict(name='Day shift', belowHealthShare=1.0, loop=[
                    dict(verb='orbit', seconds=4.0, clip='run'),
                    dict(verb='lob', count=2, gapSeconds=0.8, telegraph=T(3.0, 1.2), damage=20, pool=dict(radius=2.5, seconds=6.0, damagePerSecond=30), clip='windup'),
                    dict(verb='pull', what='the magnet', telegraph=dict(kind='ring', radius=2.0, seconds=1.0), metres=6.0, clip='idle')]),
                dict(name='Overtime', belowHealthShare=0.7, arenaRule=dict(railSpeed=4.5),
                     adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='cinder', count=4, **{'from': 'the furnaces'}),
                     loop=[dict(verb='orbit', seconds=3.0, clip='run'),
                           dict(verb='lob', count=3, gapSeconds=0.7, telegraph=T(3.0, 1.1), damage=20, pool=dict(radius=2.5, seconds=8.0, damagePerSecond=30), clip='windup'),
                           dict(verb='pull', what='the magnet, then a ladle where it sets the hero down', telegraph=dict(kind='ring', radius=2.0, seconds=0.9), metres=8.0, clip='idle')]),
                dict(name='Meltdown', belowHealthShare=0.35, arenaRule=dict(railSpeed=6.0, pitGrowsMetres=2.0),
                     adds=dict(verb='spawn', every='each 5% of its health lost', everyHealthShare=0.05, kind='fixer', count=1, **{'from': 'the furnaces'}),
                     loop=[dict(verb='orbit', seconds=2.0, clip='run'),
                           dict(verb='lob', count=4, gapSeconds=0.5, telegraph=T(3.0, 1.0), damage=20, pool=dict(radius=2.5, seconds=10.0, damagePerSecond=30), clip='windup'),
                           dict(verb='pull', count=2, telegraph=dict(kind='ring', radius=2.0, seconds=0.8), metres=8.0, clip='idle')])],
            bar=dict(name='THE FOREMAN', sub='HEAD OF PLANT OPERATIONS'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 6; world 7')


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
print('enemies.json: %d rows of world 6; bosses.json: the supervisor and the boss' % len(E))

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK, BU, DC = 'skitter', 'burster', 'deckcrab'
CI, SL, BE, FX, LA = 'cinder', 'slagger', 'bellows', 'fixer', 'ladler'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


roam = {SK: 5, CI: 4, SL: 1, BE: 1, FX: 1}          # no Ladler where every enemy must die: it walks at 1.6 and stands 12 m off (the careful bot waits for it)
full = dict(roam, **{LA: 1})
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 7) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


KK = 0.34
contract(1, 'rush', 'w06_conveyor_hall', 'Continuous Improvement', 172, K=KK, ends='everyone-in-the-pod', objectiveSeconds=145, rush=dict(gates=3, killsToOpen=[25, 35, 45], hordeEverySeconds=6),
         hints=["A CINDER LEAVES FIRE WHERE IT RAN. KILL IT BEFORE IT REACHES YOU.", "THE BELTS CARRY EVERYTHING. LOOK WHERE THEY END."], waves=[
    W('The run', [B('siege', 30, 80, {SK: 5, CI: 3}), B('siege', 30, 100, {SK: 5, CI: 4}), B('siege', 30, 120, {SK: 5, CI: 4, SL: 1}),
                  B('siege', 30, 130, {SK: 5, CI: 4, SL: 1}, elites={CI: 2}, eliteAffixes=['swift']), B('peak', 25, 120, {SK: 5, CI: 4, SL: 1})], 'heavy_ammo')])

contract(2, 'hold', 'w06_casting_floor', 'Mould Breakers', 150, K=KK, ends='upload-complete', objectiveSeconds=95,
         hints=["ONE SLAGGER IS SEVEN. BLOW IT UP AS IT COMES APART.", "THE BRIGHT CHANNELS ARE MOLTEN: 60 A SECOND."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {SK: 5, CI: 3}), B('build', 20, 70, {SK: 5, CI: 3, SL: 1}), B('peak', 12, 60, {SK: 5, CI: 4, SL: 1})]),
    W('Uplink 2', [B('siege', 22, 80, {SK: 5, CI: 4, SL: 1}), B('build', 24, 100, {SK: 5, CI: 4, SL: 2}), B('peak', 14, 80, {SK: 5, CI: 4, SL: 1}, elites={CI: 2}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {CI: 1}, **{'from': ['left', 'right']}), B('siege', 26, 120, {SK: 5, CI: 4, SL: 2}), B('peak', 14, 100, {SK: 5, CI: 4, SL: 1, BU: 1})], 'powerup')])

contract(3, 'salvage', 'w06_slag_heaps', 'Waste Not', 240, K=KK, ends='quota-in', salvage=dict(quota=5, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         hints=["A BELLOWS BLOWS YOU FIVE METRES, THEN PULLS. KEEP A WALL AT YOUR BACK, NOT A CHANNEL."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 24, 75, {SK: 5, CI: 4, BE: 1}), B('peak', 12, 60, {SK: 5, CI: 4, BE: 1})]),
    W('Wave 2', [B('ambush', 6, 35, {CI: 1}, **{'from': ['right']}), B('build', 26, 100, {SK: 5, CI: 4, SL: 1, BE: 1}), B('peak', 14, 85, {SK: 5, CI: 4, SL: 1, BE: 1}, elites={BE: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, {SK: 5, CI: 4, SL: 1, BE: 1}), B('peak', 14, 105, {SK: 5, CI: 4, SL: 1, BE: 1})], 'powerup'),
    W('Wave 4', [B('build', 24, 125, {SK: 5, CI: 4, SL: 1, BE: 1}), B('peak', 22, 120, {SK: 5, CI: 4, SL: 1, BE: 1}, elites={CI: 2}, eliteAffixes=['volatile'])])])

contract(4, 'sweep', 'w06_crucible', 'Melting Pot', 245, K=0.24, hints=["THE FIXER MENDS WHATEVER YOU HURT. IT IS ALWAYS THE FIRST TARGET."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 3, FX: 1}, **{'from': ['left']}), B('build', 22, 60, {SK: 5, CI: 3, FX: 1}), B('peak', 10, 45, {SK: 5, CI: 4, FX: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SK: 1}), B('build', 26, 85, dict(roam)), B('peak', 12, 65, dict(roam))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {CI: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, dict(roam)), B('peak', 14, 85, dict(roam), elites={FX: 1}, eliteAffixes=['shielded'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(roam)), B('peak', 24, 105, dict(roam, **{DC: 1}))])])

contract(5, 'haul', 'w06_rolling_mill', 'Through the Mill', 170, K=KK, ends='hauler-arrives', spike=True, haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         hints=["A LADLER TAKES THE FLOOR AWAY, THREE POOLS AT A TIME. KILL IT BEFORE THE THIRD.", "A RED BOX ON THE FLOOR: A HAMMER IS COMING DOWN."], waves=[
    W('Leg 1', [B('trickle', 10, 18, {SK: 1}), B('build', 24, 80, dict(full)), B('peak', 12, 65, dict(full))]),
    W('Leg 2', [B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={LA: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 40, {CI: 1}, **{'from': ['left', 'right']}), B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full), elites={CI: 2}, eliteAffixes=['swift'])], 'powerup')])

contract(6, 'payday', 'w06_casting_floor', 'Hot Money', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='the pour', fixedLightTimes=1.5, ambientTimes=1.3, weather='embers'), waves=[
    W('Payday', [B('trickle', 75, 45, {SK: 5, CI: 2})])])

contract(7, 'nest', 'w06_slag_heaps', 'Pest Control, Phase Six', 215, K=0.26, ends='last-nest-bursts',
         nest=dict(count=4, health=1250, spawnEverySeconds=5, spawn={SK: 3, CI: 2}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=65),
         light=dict(name='smoke', fixedLightTimes=0.8, ambientTimes=0.8, fogTimes=2.5, weather='embers'), waves=[
    W('Wave 1', [B('trickle', 12, 16, {SK: 1}), B('build', 24, 65, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {CI: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={SL: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(8, 'hunt', 'w06_conveyor_hall', 'Line Managers', 110, K=KK, ends='last-mark-dead', marks=4,
         light=dict(name='night shift', fixedLightTimes=0.7, ambientTimes=0.8, weather='embers'), waves=[
    W('Wave 1', [B('trickle', 12, 18, {SK: 1}), B('build', 26, 70, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 95, dict(roam)), B('peak', 14, 80, dict(roam), elites={SL: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(roam)), B('peak', 14, 100, dict(roam), elites={BE: 1}, eliteAffixes=['volatile'])], 'powerup')])

contract(9, 'rush', 'w06_rolling_mill', 'Crunch Time', 175, K=0.28, ends='everyone-in-the-pod', objectiveSeconds=145, spike=True, rush=dict(gates=3, killsToOpen=[30, 40, 50], hordeEverySeconds=5),
         light=dict(name='full production', fixedLightTimes=1.4, ambientTimes=1.2, weather='embers'), waves=[
    W('The run', [B('siege', 30, 90, {SK: 5, CI: 4, SL: 1}), B('siege', 30, 110, dict(roam)), B('siege', 30, 130, dict(roam), elites={CI: 2}, eliteAffixes=['volatile']),
                  B('siege', 30, 140, dict(roam), elites={SL: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(roam))], 'heavy_ammo')])

contract(10, 'last-call', 'w06_stack_row', 'Burn Rate', 198, K=0.30, ends='clock-then-pod', objectiveSeconds=175,
         hints=["A RED RING ROUND A STACK: IT IS ABOUT TO LIGHT. THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, {SK: 5, CI: 4, SL: 1}), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={CI: 2}, eliteAffixes=['volatile']),
                        B('siege', 30, 145, dict(full), elites={FX: 1}, eliteAffixes=['shielded']), B('siege', 30, 155, dict(full), elites={LA: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 130, dict(full), elites={SL: 1}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w06_stack_row', 'Performance Review', 200, K=0.16, ends='boss-dead', boss=dict(kind='shift_boss', supervisor=True, affixes=['giant', 'volatile'], arriveSeconds=6),
         light=dict(name='clocking off', fixedLightTimes=1.3, ambientTimes=1.2, weather='embers'), hints=["IT COMES APART FOUR WAYS, THREE TIMES. KILL IT IN THE FLAMES AND NOTHING COMES OUT."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {SK: 1}), B('build', 26, 70, {SK: 5, CI: 3}), B('peak', 14, 60, {SK: 5, CI: 3})]),
    W('Retinue 2', [B('build', 26, 85, {SK: 5, CI: 3, FX: 1}), B('peak', 14, 75, {SK: 5, CI: 3, FX: 1})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {SK: 5, CI: 4, FX: 1}), B('peak', 14, 85, {SK: 5, CI: 4, FX: 1})], 'health')])

contract(12, 'boss', 'w06_crucible', 'Constructive Dismissal', 225, K=0.16, ends='boss-dead', boss=dict(kind='foreman', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name='meltdown', fixedLightTimes=1.4, ambientTimes=1.3, weather='embers'),
         hints=["SHOOT ITS LADLE WHILE IT HANGS OVER THE FLOOR. IT POURS ON ITSELF."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SK: 1}), B('build', 26, 55, {SK: 5, CI: 2}), B('peak', 12, 45, {SK: 5, CI: 2})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {SK: 5, CI: 3}), B('peak', 14, 60, {SK: 5, CI: 3})], 'health'),
    W('Phase 3', [B('build', 26, 75, {SK: 5, CI: 3, BE: 1}), B('peak', 14, 70, {SK: 5, CI: 3, BE: 1})], 'powerup')])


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
assert '{"id": "7.1"' not in s, 'world 7 rows follow world 6: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
