"""The planner's working file for world 8's rows (pack A11, Greenfall City; Opus as the planner from this pack on, the
owner's word of 2026-11-27): writes the Overgrowth and old security, the Alpha, Topiary and its vine arm into
design/enemies.json and design/bosses.json (one line a row; rows of these ids already there are replaced) and contracts
8.1 to 8.12 into design/contracts.json (replacing any rows of world 8), as w07_rows.py does. K scales a contract's budgets.

    python -I -B tools/rows/w08_rows.py

CONTENT 3.8. The fauna's colours are look.json's world 8 row: body #27482A, second #8A8F99, glow #FF4A3A.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 8

# ------------------------------------------------------------------ enemies
E = [
    dict(id='creeper', name='Creeper', world=8, mesh='creeper', scale=1.0, scaleJitter=[0.9, 1.15], size='small', health=60, speed=0, radius=0.5, cost=3,
         arrival=['burrow'], rises='near-a-hero', move=dict(verb='rooted', turnDegreesPerSecond=240,
                                                           note='it comes up out of a crack 4 to 7 m from a hero (rises: near-a-hero), not at the edge'),
         attacks=[dict(verb='grab', damage=4, range=2.6, windup=0.5, cooldown=4.0, holdSeconds=1.6, damagePerSecond=6, telegraph=dict(kind='disc', radius=2.6),
                       clip='windup', releaseClip='attack',
                       note='a vine round a hero within reach: rooted 1.6 s at 6 a second; a dash breaks it, and so does any hit on the Creeper')],
         sound=dict(windup='spitter_windup', attack='skitter_attack', death='death_small'), hit='flesh', gooScale=0.8, scrap=10),
    dict(id='stalker', name='Stalker', world=8, mesh='stalker', scale=1.0, size='medium', health=70, speed=5.2, radius=0.45, cost=5,
         arrival=['edge', 'burrow'], move=dict(verb='flank', sideDegrees=80, turnDegreesPerSecond=300, note='it comes round to the back'),
         attacks=[dict(verb='bite', damage=15, backstabDamage=30, range=1.0, windup=0.3, cooldown=1.6, clip='attack',
                       note='30 from behind (more than 120 degrees off the hero\'s aim), 15 to the face')],
         defence=dict(verb='invisible', revealMetres=4.0, revealSeconds=1.0,
                      note='a shimmer only: it shows within 4 m of a hero, while it burns or is shocked, and for 1 s after a hit; aim help and AUTO-FIRE do not see it'),
         sound=dict(idle='skitter_idle', attack='maul_roar', death='death_medium'), hit='flesh', gooScale=0.7, scrap=18),
    dict(id='hound', name='Hound', world=8, mesh='hound', scale=1.0, scaleJitter=[0.9, 1.1], size='small', health=40, speed=6.4, radius=0.45, cost=2,
         arrival=['edge'], move=dict(verb='pack', sideDegrees=70, turnDegreesPerSecond=420, note='half a pack comes round one side, half the other'),
         attacks=[dict(verb='bite', damage=10, range=0.9, windup=0.2, cooldown=0.8, clip='attack')],
         sound=dict(idle='skitter_idle', attack='skitter_attack', death='death_small'), hit='flesh', gooScale=0.6, scrap=6),
    dict(id='hound_alpha', name='Alpha Hound', world=8, mesh='hound_alpha', scale=1.3, size='small', health=90, speed=6.4, radius=0.55, cost=4,
         arrival=['edge'], move=dict(verb='pack', sideDegrees=40, turnDegreesPerSecond=360),
         attacks=[dict(verb='bite', damage=14, range=1.0, windup=0.2, cooldown=0.9, clip='attack'),
                  dict(verb='aura', radius=14.0, enemySpeedTimes=1.5, of='hound', note='its howl: every Hound within 14 m runs half again as fast; the collar light shows which one')],
         onDeath=dict(hesitate=dict(radius=20.0, seconds=2.0, of='hound', note='kill it and the pack stops dead for 2 s')),
         sound=dict(idle='skitter_idle', attack='maul_roar', death='death_medium'), hit='flesh', gooScale=0.8, scrap=14),
    dict(id='riotbot', name='Riotbot', world=8, mesh='riotbot', scale=1.0, size='medium', health=110, speed=2.6, radius=0.7, cost=5,
         arrival=['edge'], move=dict(verb='chase', turnDegreesPerSecond=120),
         attacks=[dict(verb='bite', damage=12, range=1.3, windup=0.45, cooldown=1.4, status='stagger', stunSeconds=0.8, clip='attack', note='the baton: 0.8 s stunned')],
         defence=dict(verb='front-armour', arcDegrees=150, damageTimes=0.0, shieldHealth=200,
                      note='a riot shield: nothing from the front gets through until it has taken 200, then it is gone (blasts go round it)'),
         sound=dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='death_large'), hit='metal', hitFront='armour', gooScale=0.0, scrap=20),
    dict(id='podmortar', name='Podmortar', world=8, mesh='podmortar', scale=1.0, size='medium', health=120, speed=0, radius=0.8, cost=6,
         arrival=['burrow'], move=dict(verb='rooted', turnDegreesPerSecond=90),
         attacks=[dict(verb='lob', damage=10, range=22, windup=0.9, cooldown=4.5, flightSeconds=1.6, telegraph=dict(kind='disc', radius=1.5), sprouts='creeper',
                       shootable=True, clip='windup', releaseClip='attack',
                       note='a seed that sprouts a Creeper where it lands; shot in the air (any shot through it) it bursts harmlessly')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='death_medium'), hit='flesh', gooScale=1.2, scrap=22),
    dict(id='alpha', name='Alpha', title='Site Supervisor', world=8, mesh='hound_alpha', scale=1.7, size='large', role='supervisor', health=420, speed=6.0, radius=0.9, cost=60,
         arrival=['edge'], healthBar=True, move=dict(verb='pack', sideDegrees=30, turnDegreesPerSecond=300),
         attacks=[dict(verb='bite', damage=20, range=1.4, windup=0.25, cooldown=1.0, clip='attack'),
                  dict(verb='aura', radius=30.0, enemySpeedTimes=1.5, of='hound', note='its howl carries over the whole roof')],
         onDeath=dict(hesitate=dict(radius=40.0, seconds=3.0, of='hound')),
         sound=dict(idle='skitter_idle', attack='maul_roar', death='death_large'), hit='flesh', gooScale=1.5, scrap=300, shake=0.25),
    dict(id='vine_arm', name='Vine Arm', world=8, mesh='vine_arm', scale=1.0, size='large', role='boss-part', health=260, speed=0, radius=0.9, cost=0,
         arrival=['burrow'], move=dict(verb='rooted', turnDegreesPerSecond=120),
         attacks=[dict(verb='slam', damage=22, radius=3.6, trigger=4.0, windup=0.9, cooldown=3.0, telegraph=dict(kind='disc', radius=3.6), clip='windup', releaseClip='attack',
                       note='the whip: a red disc, then everything within 3.6 m')],
         sound=dict(windup='maul_windup', attack='maul_roar', death='death_large'), hit='flesh', gooScale=1.4, scrap=20, shake=0.15),
    dict(id='topiary', name='Topiary', title='Head of Landscaping', world=8, mesh='topiary', scale=1.0, size='large', role='boss', health=1100, speed=0, radius=3.0, cost=120,
         arrival=['burrow'], healthBar=True, move=dict(verb='rooted', turnDegreesPerSecond=40),
         attacks=[dict(verb='lob', damage=12, range=30, windup=1.0, cooldown=3.5, flightSeconds=1.8, count=3, telegraph=dict(kind='disc', radius=1.6), sprouts='creeper',
                       shootable=True, clip='windup', releaseClip='attack', note='its seed mortars: three seeds, each a Creeper where it lands unless shot down')],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.25, note='bark all round: a quarter until the heart bulb opens (design/bosses.json)'),
         sound=dict(windup='maul_windup', attack='maul_roar', death='explosion_large'), hit='flesh', gooScale=4.0, scrap=900, shake=0.5),
]

SUP = dict(id='alpha', name='Alpha', title='Site Supervisor', world=8, contract='8.11', enemy='alpha', **{'is': 'hound'}, affixes=['giant', 'frenzied'],
           arena='w08_rooftop_garden', retinue='three packs of Hounds (each with its own Alpha Hound) and the contract\'s waves',
           rule=dict(note='its howl reaches every Hound on the roof; the roof\'s edges are a fall (30, back at the edge)'),
           bar=dict(name='ALPHA', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

BOSS = dict(id='topiary', name='Topiary', title='Head of Landscaping', world=8, contract='8.12', enemy='topiary', arena='w08_the_plaza',
            what='A plant the size of an office block, rooted where the plaza\'s fountain was.', at='sites.boss.at',
            arenaRule=dict(note='six vine arms round it, each a whip; its seed mortars sprout Creepers on the square unless they are shot down'),
            arms=dict(kind='vine_arm', at='sites.boss.arms', count=6, regrowSeconds=12.0, headUpAfter=3, headUpSeconds=6.0,
                      note='three arms cut and the heart bulb opens for 6 s; then the arms grow back'),
            weakPoint=dict(when='three vine arms are down', what='the heart bulb (clip special)', damageTimes=3.0, upSeconds=6.0),
            phases=[
                dict(name='Pruning season', belowHealthShare=1.0, loop=[dict(verb='lob', count=3, clip='windup')]),
                dict(name='Overgrowth', belowHealthShare=0.7, arms=dict(regrowSeconds=9.0),
                     adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='creeper', count=4, **{'from': 'the cracks round it'}),
                     loop=[dict(verb='lob', count=4, clip='windup')]),
                dict(name='Rewilding', belowHealthShare=0.35, arms=dict(regrowSeconds=7.0),
                     adds=dict(verb='spawn', every='each 5% of its health lost', everyHealthShare=0.05, kind='hound', count=3, **{'from': 'the streets'}),
                     loop=[dict(verb='lob', count=5, clip='windup')])],
            bar=dict(name='TOPIARY', sub='HEAD OF LANDSCAPING'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 8; world 9')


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
print('enemies.json: %d rows of world 8; bosses.json: the supervisor and the boss' % len(E))

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK = 'skitter'
CR, ST, HO, HA, RB, PM = 'creeper', 'stalker', 'hound', 'hound_alpha', 'riotbot', 'podmortar'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


pack = {HO: 6, HA: 1}                                 # a pack: six Hounds and one that howls
roam = {HO: 6, HA: 1, CR: 2, ST: 1, RB: 1}            # no Podmortar where every enemy must die: it stands rooted at the edge
full = dict(roam, **{PM: 1})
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


KK = 0.30
contract(1, 'sweep', 'w08_crossroads', 'Street Cred', 230, K=0.23,
         hints=["A HOUND PACK COMES ROUND BOTH SIDES. THE ONE WITH THE COLLAR LIGHT MAKES THEM FAST.", "A CREEPER COMES UP UNDER YOU. DASH OUT OF ITS VINE."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {HO: 1}), B('build', 22, 60, dict(pack)), B('peak', 10, 45, dict(pack))]),
    W('Wave 2', [B('trickle', 8, 14, {HO: 1}), B('build', 26, 85, dict(pack, **{CR: 2})), B('peak', 12, 65, dict(pack, **{CR: 2}))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {HO: 1}, **{'from': ['left', 'right']}), B('build', 28, 100, dict(roam)), B('peak', 14, 85, dict(roam), elites={HO: 3}, eliteAffixes=['swift'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(roam)), B('peak', 24, 105, dict(roam))])])

contract(2, 'hold', 'w08_arcade_row', 'Shopfront Security', 130, K=KK, ends='upload-complete', objectiveSeconds=95,
         hints=["A RIOTBOT'S SHIELD TAKES EVERYTHING FROM THE FRONT. GO ROUND, OR BREAK IT."], waves=[
    W('Uplink 1', [B('siege', 20, 50, dict(pack)), B('build', 20, 70, dict(pack, **{RB: 1})), B('peak', 12, 60, dict(pack, **{RB: 1}))]),
    W('Uplink 2', [B('siege', 22, 80, dict(roam)), B('build', 24, 100, dict(roam)), B('peak', 14, 80, dict(roam), elites={HO: 3}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {HO: 1}, **{'from': ['up', 'down']}), B('siege', 26, 120, dict(roam)), B('peak', 14, 100, dict(roam), elites={RB: 1}, eliteAffixes=['shielded'])], 'powerup')])

contract(3, 'hunt', 'w08_parking_structure', 'Pay and Display', 115, K=KK, ends='last-mark-dead', marks=4,
         hints=["A STALKER SHOWS ONLY UP CLOSE. LISTEN, THEN TURN ROUND.", "A SHOT CAR BURNS, THEN GOES UP. STAND BACK FROM IT."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {HO: 1}), B('build', 26, 70, dict(pack, **{ST: 1})), B('peak', 12, 55, dict(pack, **{ST: 1}))]),
    W('Wave 2', [B('build', 26, 95, dict(roam)), B('peak', 14, 80, dict(roam))], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(roam)), B('peak', 14, 100, dict(roam), elites={ST: 1}, eliteAffixes=['swift'])], 'powerup')])

contract(4, 'salvage', 'w08_the_plaza', 'Public Works', 180, K=KK, ends='quota-in', salvage=dict(quota=5, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         hints=["SHOOT THE SEEDS IN THE AIR. WHERE ONE LANDS, A CREEPER COMES UP."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {HO: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {HO: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={RB: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full))], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full)), B('peak', 22, 120, dict(full), elites={HO: 3}, eliteAffixes=['volatile'])])])

contract(5, 'rush', 'w08_metro_mouth', 'Rush Hour', 172, K=0.26, ends='everyone-in-the-pod', objectiveSeconds=145, spike=True, rush=dict(gates=3, killsToOpen=[30, 40, 50], hordeEverySeconds=5),
         hints=["THE SIGNS ARE LIVE. A RED CIRCLE UNDER ONE MEANS IT IS COMING DOWN."], waves=[
    W('The run', [B('siege', 30, 90, dict(pack)), B('siege', 30, 110, dict(roam)), B('siege', 30, 130, dict(roam), elites={HO: 3}, eliteAffixes=['volatile']),
                  B('siege', 30, 140, dict(roam), elites={RB: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(roam))], 'heavy_ammo')])

contract(6, 'payday', 'w08_crossroads', 'Cash Flow', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='neon', sunTimes=0.6, ambientTimes=1.3, fixedLightTimes=1.4, weather='rain'), waves=[
    W('Payday', [B('trickle', 75, 45, {HO: 6, SK: 3})])])

contract(7, 'blackout', 'w08_parking_structure', 'Lights Out', 110, K=KK, ends='last-lamp-lit', blackout=dict(lamps=6, relightSeconds=10.0, safeMetres=6.0, heroConeMetres=9.0),
         light=dict(name='power cut', sunTimes=0.0, ambientTimes=0.5, fixedLightTimes=1.0, weather='rain'),
         hints=["RELIGHT THE LAMPS. A STALKER IN THE LIGHT CANNOT HIDE."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {HO: 1}), B('build', 22, 60, dict(pack, **{ST: 1})), B('peak', 10, 45, dict(pack, **{ST: 1}))]),
    W('Wave 2', [B('trickle', 8, 14, {HO: 1}), B('build', 26, 85, dict(roam)), B('peak', 12, 65, dict(roam))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {HO: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, dict(roam)), B('peak', 14, 85, dict(roam), elites={ST: 1}, eliteAffixes=['swift'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(roam)), B('peak', 24, 105, dict(roam))])])

contract(8, 'nest', 'w08_rooftop_garden', 'Green Roof Initiative', 215, K=0.26, ends='last-nest-bursts',
         nest=dict(count=4, health=1400, spawnEverySeconds=5, spawn={HO: 4, CR: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=70),
         hints=["THE ROOF HAS NO RAIL. MIND THE EDGE."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {HO: 1}), B('build', 24, 65, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 90, dict(roam)), B('peak', 14, 80, dict(roam))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {HO: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(roam)), B('peak', 14, 100, dict(roam), elites={RB: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(9, 'haul', 'w08_metro_mouth', 'Last Train', 175, K=KK, ends='hauler-arrives', spike=True, haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         light=dict(name='the late shift', sunTimes=0.3, ambientTimes=1.2, fixedLightTimes=1.3, weather='rain'), waves=[
    W('Leg 1', [B('trickle', 10, 18, {HO: 1}), B('build', 24, 80, dict(full)), B('peak', 12, 65, dict(full))]),
    W('Leg 2', [B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={ST: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 40, {HO: 1}, **{'from': ['left', 'right']}), B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full), elites={RB: 1}, eliteAffixes=['swift'])], 'powerup')])

contract(10, 'last-call', 'w08_arcade_row', 'Closing Time', 198, K=0.24, ends='clock-then-pod', objectiveSeconds=175,
         light=dict(name='downpour', sunTimes=0.3, ambientTimes=1.0, fogTimes=2.2, weather='rain'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, dict(pack, **{PM: 1})), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={HO: 3}, eliteAffixes=['volatile']),
                        B('siege', 30, 145, dict(full), elites={RB: 1}, eliteAffixes=['shielded']), B('siege', 30, 155, dict(full), elites={ST: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 130, dict(full), elites={HA: 1}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(11, 'boss', 'w08_rooftop_garden', 'Top Dog', 140, K=0.16, ends='boss-dead', boss=dict(kind='alpha', supervisor=True, affixes=['giant', 'frenzied'], arriveSeconds=6),
         hints=["KILL A PACK'S COLLAR LIGHT FIRST. ITS PACK STOPS DEAD."], waves=[
    W('Pack 1', [B('trickle', 10, 16, {HO: 1}), B('build', 26, 70, dict(pack)), B('peak', 14, 60, dict(pack))]),
    W('Pack 2', [B('build', 26, 85, dict(pack)), B('peak', 14, 75, dict(pack))], 'heavy_ammo'),
    W('Pack 3', [B('build', 26, 95, dict(pack, **{CR: 2})), B('peak', 14, 85, dict(pack, **{CR: 2}))], 'health')])

contract(12, 'boss', 'w08_the_plaza', 'Hostile Takeover', 250, K=0.16, ends='boss-dead', boss=dict(kind='topiary', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name='the neon dies', sunTimes=0.4, ambientTimes=1.2, fixedLightTimes=1.5, weather='rain'),
         hints=["CUT THREE VINE ARMS AND THE HEART OPENS. THEN EVERYTHING ON THE HEART."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {HO: 1}), B('build', 26, 55, dict(pack)), B('peak', 12, 45, dict(pack))], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, dict(pack, **{CR: 1})), B('peak', 14, 60, dict(pack, **{CR: 1}))], 'health'),
    W('Phase 3', [B('build', 26, 75, dict(pack, **{ST: 1})), B('peak', 14, 70, dict(pack, **{ST: 1}))], 'powerup')])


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
assert '{"id": "9.1"' not in s, 'world 9 rows follow world 8: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
