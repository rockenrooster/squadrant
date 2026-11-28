"""The planner's working file for world 7's rows: writes the Facets, The Gem, Facet and its mirror pillar into
design/enemies.json and design/bosses.json (one line a row; rows of these ids already there are replaced) and contracts
7.1 to 7.12 into design/contracts.json (replacing any rows of world 7), as w06_rows.py does. K scales a contract's budgets.

    python -I -B tools/rows/w07_rows.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 7
T = lambda r, s: dict(kind='disc', radius=r, seconds=s)
SHOTS = ['bullet', 'slug', 'pellet', 'nail', 'beam', 'rail']

# ------------------------------------------------------------------ enemies
E = [
    dict(id='shardling', name='Shardling', world=7, mesh='shardling', scale=1.0, scaleJitter=[0.85, 1.2], size='small', health=15, speed=6.0, radius=0.35, cost=1,
         arrival=['burrow', 'edge'], move=dict(verb='chase', turnDegreesPerSecond=360),
         attacks=[dict(verb='bite', damage=14, range=0.8, windup=0.3, cooldown=1.2, clip='attack', note='CONTENT 3.7 says 20; 14 while the bot cannot pop one in the pack')],
         onDeath=dict(shatter=dict(radius=2.0, damage=10, hits='everything', note='it shatters: 10 to everything within 2 m, its own kind and heroes alike (a chain through a pack)')),
         sound=dict(idle='skitter_idle', attack='skitter_attack', death='death_small'), hit='shell', gooScale=0.3, scrap=4),
    dict(id='prism', name='Prism', world=7, mesh='prism', scale=1.0, size='medium', health=100, speed=2.0, radius=0.6, cost=5,
         arrival=['edge', 'burrow'], move=dict(verb='fly', height=1.5, turnDegreesPerSecond=60),
         attacks=[dict(verb='reflect', arcDegrees=120, reflects=SHOTS, returns=dict(count=3, spreadDegrees=24, damageShare=0.35), clip='attack',
                       note='a shot that meets its front face comes back as a fan of three; it turns only 60 degrees a second, so go round it. Flame, arcs and blasts are not sent back')],
         sound=dict(attack='spitter_spit', death='death_medium'), hit='shell', gooScale=0.6, scrap=18),
    dict(id='mirage', name='Mirage', world=7, mesh='mirage', scale=1.0, size='medium', health=80, speed=3.6, radius=0.5, cost=5,
         arrival=['burrow', 'edge'], move=dict(verb='keep-range', range=9, band=2.0),
         attacks=[dict(verb='spit', damage=8, count=5, spreadDegrees=30, range=13, speed=14, windup=0.5, cooldown=3.2, clip='special', releaseClip='attack',
                       note='the glint (clip special, 0.5 s) is on the real one alone, then five shards'),
                  dict(verb='clone', count=2, cloneHealth=1, everySeconds=10.0, cloneDamageShare=0.0, note='two copies that die in one hit and whose shards do nothing; they move and fire as it does, without the glint')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='death_medium'), hit='shell', gooScale=0.6, scrap=18),
    dict(id='lancer', name='Lancer', world=7, mesh='lancer', scale=1.0, size='medium', health=70, speed=2.8, radius=0.6, cost=5,
         arrival=['edge', 'burrow'], move=dict(verb='keep-range', range=16, band=2.0),
         attacks=[dict(verb='beam', damage=40, range=30, width=0.5, windup=1.5, lockSeconds=0.3, cooldown=4.0, telegraph=dict(kind='line', length=30, width=0.5, color='white'),
                       clip='windup', releaseClip='attack', reflectsOffCrystal=True, note='a white line that follows its target for 1.2 s, stands still for 0.3 s, then the beam: a dash in the lock is the answer')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='death_medium'), hit='shell', gooScale=0.6, scrap=18),
    dict(id='geode', name='Geode', world=7, mesh='geode', scale=1.0, size='large', health=300, speed=2.0, radius=1.1, cost=8,
         arrival=['edge'], move=dict(verb='roll', speed=12, turnDegreesPerSecond=40, note='it only rolls: 2.0 is it settling between rolls'),
         attacks=[dict(verb='charge', damage=22, range=22, width=2.4, speed=12, windup=0.5, cooldown=1.2, telegraph=dict(kind='line', length=22, width=2.4), clip='windup',
                       releaseClip='attack', rolls=3, thenOpenSeconds=3.0, openClip='special', wallStunSeconds=3.0, stunnedAfterSeconds=1.0,
                       note='three rolls, then it cracks open for 3 s (clip special); a roll that ends in a wall or a crystal cracks it at once')],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.25, openDamageTimes=2.0,
                      note='CONTENT 3.7: immune while rolling. A quarter damage until immune-while has code (a kind that cannot be hurt and is never opened would stall the bake); open, its core takes double'),
         sound=dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='death_large'), hit='shell', hitFront='armour', gooScale=1.6, scrap=30, shake=0.2),
    dict(id='the_gem', name='The Gem', title='Site Supervisor', world=7, mesh='the_gem', scale=1.0, size='large', role='supervisor', health=520, speed=2.0, radius=1.4, cost=60,
         arrival=['edge'], healthBar=True, move=dict(verb='roll', speed=12, turnDegreesPerSecond=35),
         attacks=[dict(verb='charge', damage=18, range=24, width=3.2, speed=12, windup=0.9, cooldown=4.5, telegraph=dict(kind='line', length=24, width=3.2), clip='windup',
                       releaseClip='attack', rolls=3, thenOpenSeconds=3.0, openClip='special', wallStunSeconds=3.0, stunnedAfterSeconds=1.5)],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.5, openDamageTimes=2.0, note='its shell; open, the core takes double'),
         sound=dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='death_large'), hit='shell', hitFront='armour', gooScale=3.0, scrap=300, shake=0.3),
    dict(id='mirror_pillar', name='Mirror Pillar', world=7, mesh='mirror_pillar', scale=1.0, size='large', role='boss-part', health=100000, speed=0, radius=1.0, cost=0,
         arrival=['burrow'], move=dict(verb='rooted'), attacks=[], turn=dict(degrees=45, perDamage=30, clip='special', seconds=0.27, note='it cannot be killed: every 30 damage turns its mirror an eighth, clockwise'),
         sound=dict(death='death_medium'), hit='shell', gooScale=0.0, scrap=0),
    dict(id='facet', name='Facet', title='Director of Optics', world=7, mesh='facet', scale=1.0, size='large', role='boss', health=1150, speed=0, radius=1.6, cost=120,
         arrival=['edge'], healthBar=True, move=dict(verb='rooted', turnDegreesPerSecond=20),
         attacks=[dict(verb='beam', damage=18, damagePerSecond=18, range=44, width=1.0, windup=1.2, cooldown=0.5, endless=True, sweepDegreesPerSecond=16, bounces=6,
                       telegraph=dict(kind='line', length=44, width=1.0, color='white'), clip='windup', holdClip='attack', note='one beam that never stops: it turns after a hero at 20 degrees a second and leaves each mirror at the mirror angle'),
                  dict(verb='spit', damage=8, count=5, spreadDegrees=40, range=20, speed=12, windup=0.8, cooldown=4.0, clip='windup', note='its orbiting shards')],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.5, note='all crystal: half damage until its own beam has found its eye (design/bosses.json)'),
         sound=dict(windup='maul_windup', attack='maul_roar', death='explosion_large'), hit='shell', hitFront='armour', gooScale=2.0, scrap=900, shake=0.5),
]

SUP = dict(id='the_gem', name='The Gem', title='Site Supervisor', world=7, contract='7.11', enemy='the_gem', **{'is': 'geode'}, affixes=['giant', 'splitting'],
           arena='w07_glass_flats', retinue="its two halves when it dies (Splitting: two Geodes at 0.6) and the contract's waves",
           rule=dict(note='on the open flats there is no wall to crack it on: only the four crystals and the slate, and after its third roll. A roll that ends in a crystal breaks that crystal for good',
                     breaksCrystals=True, openSeconds=3.0, openDamageTimes=2.0),
           bar=dict(name='THE GEM', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

BOSS = dict(id='facet', name='Facet', title='Director of Optics', world=7, contract='7.12', enemy='facet', arena='w07_echo_bowl', what='A crystal that fires one endless beam.',
            at='sites.boss.at',
            arenaRule=dict(note='the beam is always on. The bowl returns it: seven mirror pillars round the floor, each turned an eighth by 30 damage', beamDamagePerSecond=18),
            mirrors=dict(kind='mirror_pillar', at='sites.boss.mirrors', count=7, turnDegrees=45, damageToTurn=30, bounces=6,
                         note='shoot the pillars round until the beam, off one or more of them, comes back to Facet'),
            weakPoint=dict(when='its own beam lands on it', what='the eye (clip special)', damageTimes=2.5, stunSeconds=5.0, selfDamageShare=0.06,
                           note='struck, it takes 6% of its health, the beam stops and it is open for 5 s; then every pillar turns to a new facing'),
            phases=[
                dict(name='First light', belowHealthShare=1.0, loop=[
                    dict(verb='beam', sweepDegreesPerSecond=16, clip='attack'),
                    dict(verb='spit', count=5, spreadDegrees=40, damage=8, clip='windup')]),
                dict(name='Refraction', belowHealthShare=0.7, arenaRule=dict(beams=2, note='the beam splits in two, 60 degrees apart'),
                     adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='shardling', count=6, **{'from': 'the bed it stands in'}),
                     loop=[dict(verb='beam', sweepDegreesPerSecond=20, clip='attack'), dict(verb='spit', count=7, spreadDegrees=60, damage=8, clip='windup')]),
                dict(name='Total internal reflection', belowHealthShare=0.35, arenaRule=dict(beams=3, pillarsTurnEverySeconds=12),
                     adds=dict(verb='spawn', every='each 5% of its health lost', everyHealthShare=0.05, kind='prism', count=1, **{'from': 'the rim'}),
                     loop=[dict(verb='beam', sweepDegreesPerSecond=24, clip='attack'), dict(verb='spit', count=9, spreadDegrees=90, damage=8, clip='windup')])],
            bar=dict(name='FACET', sub='DIRECTOR OF OPTICS'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 7; world 8')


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
print('enemies.json: %d rows of world 7; bosses.json: the supervisor and the boss' % len(E))

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK, CI = 'skitter', 'cinder'
SH, PR, MI, LA, GE = 'shardling', 'prism', 'mirage', 'lancer', 'geode'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


roam = {SH: 8, PR: 1, MI: 1, GE: 1}                  # no Lancer where every enemy must die: it stands 16 m off (the careful bot waits for it)
full = dict(roam, **{LA: 1})
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 10) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


KK = 0.30
contract(1, 'hunt', 'w07_prism_field', 'Bright Prospects', 110, K=KK, ends='last-mark-dead', marks=4,
         hints=["A SHARDLING BREAKS ON EVERYTHING NEAR IT. POP ONE IN THE PACK.", "CRYSTAL SENDS A SHOT BACK. MIND WHERE YOURS GO."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {SH: 1}), B('build', 26, 70, {SH: 8, SK: 2}), B('peak', 12, 55, {SH: 8, SK: 2})]),
    W('Wave 2', [B('build', 26, 95, {SH: 8, SK: 2, PR: 1}), B('peak', 14, 80, {SH: 8, SK: 2, PR: 1})], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, {SH: 8, SK: 2, PR: 1}), B('peak', 14, 100, {SH: 8, PR: 1}, elites={SH: 3}, eliteAffixes=['swift'])], 'powerup')])

contract(2, 'sweep', 'w07_shard_garden', 'Glass Ceiling', 240, K=0.27, hints=["A PRISM'S FACE SENDS YOUR BULLETS BACK AS THREE. IT TURNS SLOWLY: GO ROUND."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SH: 3, PR: 1}, **{'from': ['left']}), B('build', 22, 60, {SH: 8, PR: 1}), B('peak', 10, 45, {SH: 8, PR: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SH: 1}), B('build', 26, 85, {SH: 8, PR: 1, MI: 1}), B('peak', 12, 65, {SH: 8, PR: 1, MI: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SH: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {SH: 8, PR: 1, MI: 1, CI: 2}), B('peak', 14, 85, {SH: 8, PR: 1, MI: 1}, elites={PR: 1}, eliteAffixes=['shielded'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {SH: 8, PR: 1, MI: 1, CI: 2}), B('peak', 24, 105, {SH: 8, PR: 1, MI: 1})])])

contract(3, 'blackout', 'w07_glass_flats', 'Blue Sky Thinking', 100, K=KK, ends='last-lamp-lit', blackout=dict(lamps=6, relightSeconds=10.0, safeMetres=6.0, heroConeMetres=9.0),
         light=dict(name='after sunset', sunTimes=0.12, ambientTimes=0.6, fixedLightTimes=1.2, weather='glitter'),
         hints=["THREE MIRAGES, ONE REAL. THE REAL ONE GLINTS BEFORE IT FIRES."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SH: 1}), B('build', 22, 60, {SH: 8, MI: 1}), B('peak', 10, 45, {SH: 8, MI: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SH: 1}), B('build', 26, 85, {SH: 8, MI: 1, PR: 1}), B('peak', 12, 65, {SH: 8, MI: 1, PR: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SH: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, dict(full)), B('peak', 14, 85, dict(full), elites={MI: 1}, eliteAffixes=['swift'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(full)), B('peak', 24, 105, dict(full))])])

contract(4, 'hold', 'w07_wind_gap', 'Headwinds', 128, K=KK, ends='upload-complete', objectiveSeconds=95,
         hints=["A WHITE LINE FOLLOWS YOU, THEN STOPS. DASH WHEN IT STOPS.", "THE WIND BENDS EVERY SHOT. STAND BEHIND A FIN."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {SH: 8, LA: 1}), B('build', 20, 70, {SH: 8, LA: 1, PR: 1}), B('peak', 12, 60, {SH: 8, LA: 1, PR: 1})]),
    W('Uplink 2', [B('siege', 22, 80, dict(full)), B('build', 24, 100, dict(full)), B('peak', 14, 80, dict(full), elites={SH: 3}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {SH: 1}, **{'from': ['left', 'right']}), B('siege', 26, 120, dict(full)), B('peak', 14, 100, dict(full), elites={LA: 1}, eliteAffixes=['shielded'])], 'powerup')])

contract(5, 'rush', 'w07_the_slot', 'Narrow Margins', 172, K=0.26, ends='everyone-in-the-pod', objectiveSeconds=145, spike=True, rush=dict(gates=3, killsToOpen=[30, 40, 50], hordeEverySeconds=5),
         hints=["A GEODE CANNOT BE HURT WHILE IT ROLLS. THREE ROLLS, OR ONE WALL, AND IT OPENS."], waves=[
    W('The run', [B('siege', 30, 90, {SH: 8, MI: 1}), B('siege', 30, 110, dict(roam)), B('siege', 30, 130, dict(roam), elites={SH: 3}, eliteAffixes=['volatile']),
                  B('siege', 30, 140, dict(roam), elites={GE: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(roam))], 'heavy_ammo')])

contract(6, 'payday', 'w07_prism_field', 'Crystal Clear', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='last light', sunColour='#FFB49A', sunTimes=0.8, ambientTimes=1.2, weather='glitter'), waves=[
    W('Payday', [B('trickle', 75, 45, {SH: 8, SK: 3})])])

contract(7, 'salvage', 'w07_shard_garden', 'Fragile Goods', 180, K=KK, ends='quota-in', salvage=dict(quota=5, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         light=dict(name='high wind', sunTimes=0.9, ambientTimes=1.1, fogTimes=2.5, weather='glitter'), waves=[
    W('Wave 1', [B('trickle', 10, 16, {SH: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {SH: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={MI: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full))], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full)), B('peak', 22, 120, dict(full), elites={SH: 3}, eliteAffixes=['volatile'])])])

contract(8, 'nest', 'w07_echo_bowl', 'Pest Control, Phase Seven', 215, K=0.26, ends='last-nest-bursts',
         nest=dict(count=4, health=1400, spawnEverySeconds=5, spawn={SH: 5, MI: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=70), waves=[
    W('Wave 1', [B('trickle', 12, 16, {SH: 1}), B('build', 24, 65, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SH: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={PR: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(9, 'haul', 'w07_the_slot', 'Supply Chain', 175, K=KK, ends='hauler-arrives', spike=True, haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         light=dict(name='blue hour', sunColour='#8A9CFF', sunTimes=0.5, ambientTimes=1.5, weather='glitter'), waves=[
    W('Leg 1', [B('trickle', 10, 18, {SH: 1}), B('build', 24, 80, dict(full)), B('peak', 12, 65, dict(full))]),
    W('Leg 2', [B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={LA: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 40, {SH: 1}, **{'from': ['left', 'right']}), B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full), elites={GE: 1}, eliteAffixes=['swift'])], 'powerup')])

contract(10, 'last-call', 'w07_wind_gap', 'Second Wind', 198, K=0.28, ends='clock-then-pod', objectiveSeconds=175,
         light=dict(name='the gale', sunTimes=0.8, ambientTimes=1.0, fogTimes=3.0, weather='glitter'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, {SH: 8, MI: 1, PR: 1}), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={SH: 3}, eliteAffixes=['volatile']),
                        B('siege', 30, 145, dict(full), elites={LA: 1}, eliteAffixes=['shielded']), B('siege', 30, 155, dict(full), elites={MI: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 130, dict(full), elites={GE: 1}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w07_glass_flats', 'Polished Performance', 200, K=0.16, ends='boss-dead', boss=dict(kind='the_gem', supervisor=True, affixes=['giant', 'splitting'], arriveSeconds=6),
         hints=["NOTHING TO BREAK IT ON BUT FOUR CRYSTALS. LEAD IT INTO ONE."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {SH: 1}), B('build', 26, 70, {SH: 8, SK: 2}), B('peak', 14, 60, {SH: 8, SK: 2})]),
    W('Retinue 2', [B('build', 26, 85, {SH: 8, SK: 2, MI: 1}), B('peak', 14, 75, {SH: 8, SK: 2, MI: 1})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {SH: 8, MI: 1, PR: 1}), B('peak', 14, 85, {SH: 8, MI: 1, PR: 1})], 'health')])

contract(12, 'boss', 'w07_echo_bowl', 'Smoke and Mirrors', 250, K=0.16, ends='boss-dead', boss=dict(kind='facet', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name='the last of the sun', sunColour='#FFA890', sunTimes=0.7, ambientTimes=1.3, fixedLightTimes=1.5, weather='glitter'),
         hints=["ITS BEAM NEVER STOPS. SHOOT THE MIRRORS ROUND UNTIL IT COMES BACK ON ITSELF."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SH: 1}), B('build', 26, 55, {SH: 8, SK: 2}), B('peak', 12, 45, {SH: 8, SK: 2})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {SH: 8, SK: 2}), B('peak', 14, 60, {SH: 8, SK: 2})], 'health'),
    W('Phase 3', [B('build', 26, 75, {SH: 8, MI: 1}), B('peak', 14, 70, {SH: 8, MI: 1})], 'powerup')])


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
assert '{"id": "8.1"' not in s, 'world 8 rows follow world 7: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
