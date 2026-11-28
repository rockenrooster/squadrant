"""The planner's working file for world 5's rows: writes the Tidefolk, The Harbourmaster and Undertow into
design/enemies.json and design/bosses.json (one line a row; rows of these ids already there are replaced) and contracts
5.1 to 5.12 into design/contracts.json (replacing any rows of world 5), in the files' own layout, as w04_rows.py does.
K scales a contract's budgets.

    python -I -B tools/rows/w05_rows.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 5

# ------------------------------------------------------------------ enemies
E = [
    dict(id='deckcrab', name='Deckcrab', world=5, mesh='deckcrab', scale=1.0, scaleJitter=[0.9, 1.2], size='medium', health=70, speed=4.0, radius=0.6, cost=3,
         arrival=['burrow', 'edge'], move=dict(verb='flank', sideDegrees=70, turnDegreesPerSecond=240, note='it comes on sideways, round the aim'),
         attacks=[dict(verb='bite', damage=14, range=1.1, windup=0.3, cooldown=1.2, clip='attack')],
         defence=dict(verb='parry', whenAimedAt=True, aimConeDegrees=12, holdSeconds=1.0, damageTimes=0.1, clip='special', raiseClip='windup',
                      then=dict(verb='charge', metres=5.0, speed=11, damage=14, clip='attack'),
                      note='CONTENT 3.5: aimed at, it raises its claws for 1 s (shots from that hero do a tenth), then lunges 5 m; a second hero, or looking away, opens it'),
         sound=dict(idle='skitter_idle', attack='skitter_attack', death='death_medium'), hit='shell', hitFront='armour', gooScale=1.0, scrap=14),
    dict(id='arc_eel', name='Arc Eel', world=5, mesh='arc_eel', scale=1.0, scaleJitter=[0.9, 1.15], size='small', health=60, speed=4.8, radius=0.45, cost=3,
         arrival=['burrow', 'edge'], pack=2, move=dict(verb='flank', sideDegrees=60, turnDegreesPerSecond=300, apartMetres=8.0, note='a pair keeps 8 m apart and sweeps the line between them through a hero'),
         attacks=[dict(verb='tether', range=12.0, to='arc_eel', damagePerSecond=40, windup=0.3, cooldown=0.5, clip='attack', holdClip='attack',
                       onPartnerDeath=dict(affix='frenzied', bite=dict(damage=10, range=1.0, cooldown=0.6), clip='special'),
                       note='a dash crosses the line unhurt; one dead, the other is Frenzied and bites')],
         sound=dict(windup='spitter_windup', death='death_small'), hit='flesh', gooScale=0.8, scrap=12),
    dict(id='inker', name='Inker', world=5, mesh='inker', scale=1.0, scaleJitter=[0.9, 1.15], size='medium', health=55, speed=3.2, radius=0.6, cost=3,
         arrival=['burrow', 'edge'], move=dict(verb='keep-range', range=10, band=2.0),
         attacks=[dict(verb='lob', damage=6, range=13, windup=0.4, cooldown=3.2, flightSeconds=1.6, telegraph=dict(kind='disc', radius=1.8),
                       pool=dict(radius=1.8, seconds=5.0, damagePerSecond=0, traction=0.4), screenInk=dict(share=0.33, seconds=3.0, side='the side it came from'),
                       clip='windup', releaseClip='attack', note='the glob is slow (1.6 s in the air): hit, the player loses a third of the screen for 3 s; missed, it is a slick for 5')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='death_medium'), hit='flesh', gooScale=1.2, scrap=12),
    dict(id='gullwing', name='Gullwing', world=5, mesh='gullwing', scale=1.0, scaleJitter=[0.9, 1.1], size='medium', health=60, speed=14, radius=0.6, cost=4,
         arrival=['edge'], move=dict(verb='dive', height=2.2, awaySeconds=4.0, lineMetres=30, diveSeconds=1.5, shotOnlyInDive=True, telegraph=dict(kind='line', length=30, width=2.0, color='white'),
                                     note='off the screen 4 s, then down a white line across the deck and up again: it can be hit only in those 1.5 s'),
         attacks=[dict(verb='lob', damage=20, range=30, count=3, gapMetres=6.0, along='its line', windup=0.8, cooldown=6.0, flightSeconds=0.5, telegraph=dict(kind='disc', radius=2.0),
                       clip='attack', releaseClip='attack')],
         sound=dict(attack='spitter_spit', death='death_medium'), hit='flesh', gooScale=0.8, scrap=16),
    dict(id='barnacle', name='Barnacle', world=5, mesh='barnacle', scale=1.0, size='medium', health=90, speed=0, radius=0.6, cost=2,
         arrival=['burrow'], move=dict(verb='rooted'), grow=dict(stages=3, seconds=12.0, scales=[0.45, 0.7, 1.0], healthShares=[0.35, 0.65, 1.0]),
         attacks=[dict(verb='mine', armedAtStage=3, trigger=5.0, shards=10, damage=12, speed=14, range=9.0, windup=0.5, cooldown=3.0, telegraph=dict(kind='disc', radius=5.0),
                       clip='windup', releaseClip='attack', note='grown, a ring of ten shards when a hero is within 5 m; small, it does nothing')],
         sound=dict(windup='telegraph_ground', death='death_medium'), hit='shell', gooScale=0.8, scrap=10),
    dict(id='harbourmaster', name='The Harbourmaster', title='Site Supervisor', world=5, mesh='harbourmaster', scale=1.0, size='large', role='supervisor', health=420, speed=3.0,
         radius=1.0, cost=60, arrival=['edge'], healthBar=True, move=dict(verb='flank', sideDegrees=60, turnDegreesPerSecond=160),
         attacks=[dict(verb='charge', damage=14, range=12, width=3.0, speed=11, windup=1.1, cooldown=6.0, telegraph=dict(kind='line', length=12, width=3.0), clip='windup',
                       releaseClip='attack', stunnedAfterSeconds=1.2)],
         defence=dict(verb='front-armour', arcDegrees=120, damageTimes=0.6, note='its claws; its rule in bosses.json (the parry against whoever aims at it) replaces this'),
         sound=dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='death_large'), hit='shell', hitFront='armour', gooScale=3.0, scrap=300, shake=0.3),
    dict(id='undertow_arm', name='Tentacle', world=5, mesh='undertow_arm', scale=1.0, size='large', role='boss-part', health=300, speed=0, radius=0.8, cost=10,
         arrival=['burrow'], move=dict(verb='rooted'),
         attacks=[dict(verb='slam', damage=20, radius=3.0, windup=1.0, cooldown=4.0, trigger=6.0, telegraph=dict(kind='disc', radius=3.0), clip='windup', releaseClip='attack',
                       note='it should be a line 6 x 2.5 m toward the hero (the tentacle laid flat); a disc until a slam can be a line')],
         sound=dict(windup='maul_windup', attack='maul_roar', death='death_large'), hit='flesh', gooScale=2.0, scrap=30),
    dict(id='undertow', name='Undertow', title='Head of Offshore Accounts', world=5, mesh='undertow', scale=1.0, size='large', role='boss', health=1500, speed=0, radius=3.0, cost=120,
         arrival=['edge'], healthBar=True, move=dict(verb='rooted'),
         attacks=[dict(verb='lob', damage=16, range=30, windup=1.2, cooldown=5.0, flightSeconds=1.4, telegraph=dict(kind='disc', radius=3.5), clip='windup', releaseClip='attack')],
         defence=dict(verb='front-armour', arcDegrees=360, damageTimes=0.5, note='under the deck: half damage until its head is up (design/bosses.json); 1500 at half is 3000 to shoot through'),
         sound=dict(windup='maul_windup', attack='maul_roar', death='explosion_large'), hit='flesh', hitFront='shell', gooScale=5.0, scrap=900, shake=0.5),
]

SUP = dict(id='harbourmaster', name='The Harbourmaster', title='Site Supervisor', world=5, contract='5.11', enemy='harbourmaster', **{'is': 'deckcrab'}, affixes=['giant', 'armoured'],
           arena='w05_helipad', retinue="the contract's waves: Skitters, Deckcrabs and Arc Eels, then Gullwings",
           rule=dict(note='it parries whoever aims at it (claws up 1.5 s, a tenth damage from the front, then a charge down that aim); on the open pad its charge that ends at the edge '
                          'carries it over: it climbs back 3 s later, and those 3 s it takes double', parrySeconds=1.5, parryDamageTimes=0.1, overEdgeSeconds=3.0, overEdgeDamageTimes=2.0),
           bar=dict(name='THE HARBOURMASTER', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

T = lambda r, s: dict(kind='disc', radius=r, seconds=s)
BOSS = dict(id='undertow', name='Undertow', title='Head of Offshore Accounts', world=5, contract='5.12', enemy='undertow', arena='w05_storm_deck', what='Something under the rig.',
            at='sites.boss.at',
            arenaRule=dict(waves=dict(lanes='sites.waveLanes', everySeconds=15, note='the three lanes take a wave one after another, 5 s apart; it throws them faster as it is hurt'),
                           note='six tentacles through the deck round the moon pool; the head stays under it'),
            arms=dict(kind='undertow_arm', at='sites.boss.arms', count=6, downClip='special', regrowSeconds=14.0, headUpAfter=3, headUpSeconds=6.0,
                      note='a tentacle beaten to nothing lies on the deck (clip special) and comes back after 14 s. Three down at once brings the head up through the moon pool for 6 s; '
                           'then every tentacle stands again'),
            weakPoint=dict(when='the head is up', what='the eye in its beak (clip special)', damageTimes=2.5, upSeconds=6.0),
            phases=[
                dict(name='Soundings', belowHealthShare=1.0, loop=[
                    dict(verb='slam', by='the two tentacles nearest a hero', count=2, gapSeconds=0.8, telegraph=T(3.0, 1.0), damage=20, clip='windup'),
                    dict(verb='lob', count=2, gapSeconds=0.6, telegraph=T(3.5, 1.2), damage=18, clip='windup', note='brine from under the moon pool')]),
                dict(name='Rising water', belowHealthShare=0.7, arenaRule=dict(waves=dict(everySeconds=11)), arms=dict(regrowSeconds=11.0),
                     adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='arc_eel', count=2, **{'from': 'the moon pool'}),
                     loop=[dict(verb='slam', by='three tentacles', count=3, gapSeconds=0.7, telegraph=T(3.0, 1.0), damage=20, clip='windup'),
                           dict(verb='push', what='a wave down one lane out of turn', telegraph=dict(kind='line', length=44, width=5.0, seconds=1.5), damage=15, pushMetres=6.0),
                           dict(verb='lob', count=3, gapSeconds=0.5, telegraph=T(3.5, 1.1), damage=18, clip='windup')]),
                dict(name='All hands lost', belowHealthShare=0.35, arenaRule=dict(waves=dict(everySeconds=8)), arms=dict(regrowSeconds=9.0),
                     adds=dict(verb='spawn', every='each 5% of its health lost', everyHealthShare=0.05, kind='gullwing', count=1, **{'from': 'the storm'}),
                     loop=[dict(verb='slam', by='every standing tentacle, round the ring', count=6, gapSeconds=0.4, telegraph=T(3.0, 0.9), damage=20, clip='windup'),
                           dict(verb='push', what='two lanes at once', count=2, telegraph=dict(kind='line', length=44, width=5.0, seconds=1.3), damage=15, pushMetres=6.0),
                           dict(verb='lob', count=4, gapSeconds=0.4, telegraph=T(3.5, 1.0), damage=18, clip='windup')])],
            bar=dict(name='UNDERTOW', sub='HEAD OF OFFSHORE ACCOUNTS'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 5; world 6')


def load(path):
    raw = open(path, 'rb').read()
    return raw.decode('utf-8').replace('\r\n', '\n'), ('\r\n' if b'\r\n' in raw else '\n')


def put_rows(path, rows, before):
    """Drops any one-line rows of these ids, then puts the rows in before the marker (the list's closing bracket)."""
    s, nl = load(path)
    ids = {r['id'] for r in rows}
    keep = [ln for ln in s.split('\n') if not any(ln.startswith('  {"id": "%s"' % i) for i in ids)]
    s = '\n'.join(keep)
    a = s.rindex(before) if before == '\n ]\n}' else s.index(before)
    head = s[:a].rstrip()
    head = head[:-1] if head.endswith(',') else head
    s = head + ''.join(',\n  ' + json.dumps(r) for r in rows) + s[a:]
    json.loads(s)
    open(path, 'w', encoding='utf-8', newline=nl).write(s)


put_rows(os.path.join(D, 'enemies.json'), E, '\n ]\n}')
put_rows(os.path.join(D, 'bosses.json'), [SUP], '\n ],\n "bosses"')
put_rows(os.path.join(D, 'bosses.json'), [BOSS], '\n ]\n}')
print('enemies.json: %d rows of world 5; bosses.json: the supervisor and the boss' % len(E))

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
SK, BU, SP, GM = 'skitter', 'burster', 'sporeling', 'glowmoth'
DC, AE, IN, GW, BA = 'deckcrab', 'arc_eel', 'inker', 'gullwing', 'barnacle'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


roam = {SK: 6, DC: 2, AE: 2, IN: 1, GW: 1}          # no Barnacle where every enemy must die: the careful bot does not walk to an enemy that does not come to it (the bake stalls)
full = dict(roam, **{BA: 1})
C = []


def contract(n, typ, arena, name, par, waves, K=1.0, ends='last-enemy-dead', hints=None, **extra):
    for w in waves:
        for b in w['beats']:
            b['budget'] = int(round(b['budget'] * K))
    c = dict(id='%d.%d' % (WORLD, n), world=WORLD, number=n, index=(WORLD - 1) * 12 + n, type=typ, arena=arena, name=name, clause=CLAUSES[(n + 4) % 12], par=par,
             sweepsForStar=3, mutators=[])
    c.update(extra)
    c['waves'] = waves
    c['ends'] = ends
    c['extract'] = typ in ('last-call', 'rush')
    if hints:
        c['firstTime'] = dict(guideLines=False, hints=hints)
    C.append(c)


KK = 0.36
contract(1, 'hold', 'w05_main_deck', 'All Hands', 150, K=KK, ends='upload-complete', objectiveSeconds=95,
         hints=["AIM AT A DECKCRAB AND ITS CLAWS GO UP. LOOK AWAY, THEN BACK.", "CHEVRONS ON THE DECK: A WAVE COMES UP THAT LANE EVERY 15 SECONDS."], waves=[
    W('Uplink 1', [B('siege', 20, 50, {SK: 6, DC: 1}), B('build', 20, 70, {SK: 6, DC: 2}), B('peak', 12, 60, {SK: 6, DC: 2})]),
    W('Uplink 2', [B('siege', 22, 80, {SK: 6, DC: 2, BA: 1}), B('build', 24, 100, {SK: 6, DC: 3, BA: 1}), B('peak', 14, 80, {SK: 6, DC: 3}, elites={DC: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {SK: 1}, **{'from': ['left', 'right']}), B('siege', 26, 120, {SK: 6, DC: 3, BA: 1}), B('peak', 14, 100, {SK: 6, DC: 3, BU: 1})], 'powerup')])

contract(2, 'sweep', 'w05_pump_hall', 'Pipeline Review', 285, K=0.31, hints=["TWO EELS, ONE LINE BETWEEN THEM. DASH THROUGH IT, OR KILL BOTH TOGETHER."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 3, AE: 2}, **{'from': ['left']}), B('build', 22, 60, {SK: 6, AE: 2}), B('peak', 10, 45, {SK: 6, AE: 2, DC: 1})]),
    W('Wave 2', [B('trickle', 8, 14, {SK: 1}), B('build', 26, 85, {SK: 6, AE: 2, DC: 2}), B('peak', 12, 65, {SK: 6, AE: 2, DC: 2})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {SK: 1}, **{'from': ['up', 'down']}), B('build', 28, 100, {SK: 6, AE: 2, DC: 2, SP: 2}), B('peak', 14, 85, {SK: 6, AE: 2, DC: 2}, elites={AE: 2}, eliteAffixes=['shielded'])], 'powerup'),
    W('Wave 4', [B('build', 24, 110, {SK: 6, AE: 2, DC: 2, SP: 2}), B('peak', 24, 105, {SK: 6, AE: 2, DC: 2, BU: 1})])])

contract(3, 'salvage', 'w05_crane_deck', 'Lost at Sea, Found on Site', 185, K=KK, ends='quota-in', salvage=dict(quota=5, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         hints=["IT SPITS AT YOU, NOT AT YOUR HERO. THE GLOB IS SLOW: STEP OUT OF ITS DISC.", "A WHITE CROSS ON THE DECK IS WHERE THE CRANE SETS DOWN."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {SK: 1}), B('build', 24, 75, {SK: 6, DC: 2, IN: 1}), B('peak', 12, 60, {SK: 6, DC: 2, IN: 2})]),
    W('Wave 2', [B('ambush', 6, 35, {SK: 1}, **{'from': ['right']}), B('build', 26, 100, {SK: 6, DC: 2, AE: 2, IN: 1, BA: 1}), B('peak', 14, 85, {SK: 6, DC: 2, AE: 2, IN: 2}, elites={IN: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, {SK: 6, DC: 2, AE: 2, IN: 1, BA: 1}), B('peak', 14, 105, {SK: 6, DC: 2, AE: 2, IN: 2})], 'powerup'),
    W('Wave 4', [B('build', 24, 125, {SK: 6, DC: 2, AE: 2, IN: 1, BA: 1}), B('peak', 22, 120, {SK: 6, DC: 2, AE: 2, IN: 2}, elites={DC: 2}, eliteAffixes=['volatile'])])])

contract(4, 'rush', 'w05_gangways', 'Bridging Finance', 165, K=0.28, ends='everyone-in-the-pod', objectiveSeconds=145, rush=dict(gates=3, killsToOpen=[25, 35, 45], hordeEverySeconds=6),
         hints=["A WHITE LINE ACROSS THE DECK: A GULLWING IS COMING DOWN IT. SHOOT ALONG THE LINE."], waves=[
    W('The run', [B('siege', 30, 80, {SK: 6, DC: 2}), B('siege', 30, 100, {SK: 6, DC: 2, GW: 1}), B('siege', 30, 120, {SK: 6, DC: 2, AE: 2, GW: 1}),
                  B('siege', 30, 130, dict(roam), elites={DC: 1}, eliteAffixes=['swift']), B('peak', 25, 120, dict(roam))], 'heavy_ammo')])

contract(5, 'hunt', 'w05_helipad', 'Headhunting', 110, K=KK, ends='last-mark-dead', marks=4, spike=True,
         hints=["SMALL, A BARNACLE IS NOTHING. GROWN, IT IS A MINE. CLEAR THEM EARLY.", "NO RAIL HERE: OVER THE EDGE IS 30 AND A CLIMB BACK."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {SK: 1}), B('build', 26, 70, dict(roam)), B('peak', 12, 55, dict(roam))]),
    W('Wave 2', [B('build', 26, 95, dict(roam)), B('peak', 14, 80, dict(roam), elites={DC: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(roam)), B('peak', 14, 100, dict(roam), elites={GW: 1}, eliteAffixes=['volatile'])], 'powerup')])

contract(6, 'payday', 'w05_storm_deck', 'Liquid Assets', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1, waves=[
    W('Payday', [B('trickle', 75, 45, {SK: 6, DC: 1})])])

contract(7, 'haul', 'w05_main_deck', 'Freight Forward', 190, K=KK, ends='hauler-arrives', haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         light=dict(name='squall', fixedLightTimes=0.8, ambientTimes=0.8, fogTimes=2.0, weather='rain'), waves=[
    W('Leg 1', [B('trickle', 10, 18, {SK: 1}), B('build', 24, 80, dict(full)), B('peak', 12, 65, dict(full))]),
    W('Leg 2', [B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), elites={IN: 1}, eliteAffixes=['shielded'])], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 40, {GW: 1}, **{'from': ['left', 'right']}), B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full), elites={DC: 2}, eliteAffixes=['swift'])], 'powerup')])

contract(8, 'nest', 'w05_pump_hall', 'Pest Control, Phase Five', 215, K=0.32, ends='last-nest-bursts',
         nest=dict(count=4, health=1100, spawnEverySeconds=5, spawn={SK: 4, DC: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=60),
         light=dict(name='emergency lighting', fixedLightTimes=0.6, ambientTimes=0.7, weather='rain'), waves=[
    W('Wave 1', [B('trickle', 12, 16, {SK: 1}), B('build', 24, 65, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {SK: 1}, **{'from': ['up', 'down']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={AE: 2}, eliteAffixes=['regenerating'])], 'powerup')])

contract(9, 'last-call', 'w05_gangways', 'Abandon Ship (Pending Approval)', 190, K=KK, ends='clock-then-pod', objectiveSeconds=175, spike=True,
         light=dict(name='the eye of it', fixedLightTimes=1.3, ambientTimes=1.5, weather='rain'), hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, {SK: 6, DC: 2, AE: 2}), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={DC: 2}, eliteAffixes=['volatile']),
                        B('siege', 30, 145, dict(full), elites={GW: 1}, eliteAffixes=['swift']), B('siege', 30, 155, dict(full), elites={IN: 1}, eliteAffixes=['regenerating']),
                        B('peak', 20, 130, dict(full), elites={DC: 2}, eliteAffixes=['swift'])], 'heavy_ammo')])

contract(10, 'hold', 'w05_crane_deck', 'Heavy Lifting', 155, K=KK, ends='upload-complete', objectiveSeconds=100,
         light=dict(name='searchlights', fixedLightTimes=1.5, ambientTimes=1.1, weather='rain'), waves=[
    W('Uplink 1', [B('siege', 20, 65, dict(full)), B('build', 20, 85, dict(full)), B('peak', 12, 75, dict(full))]),
    W('Uplink 2', [B('siege', 22, 95, dict(full)), B('build', 24, 115, dict(full)), B('peak', 14, 95, dict(full), elites={DC: 2}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 45, {GW: 1}, **{'from': ['left', 'right']}), B('siege', 26, 135, dict(full)), B('peak', 14, 115, dict(full), elites={IN: 1}, eliteAffixes=['regenerating'])], 'powerup')])

contract(11, 'boss', 'w05_helipad', 'Harbour Dues', 190, K=0.18, ends='boss-dead', boss=dict(kind='harbourmaster', supervisor=True, affixes=['giant', 'armoured'], arriveSeconds=6),
         light=dict(name='landing lights', fixedLightTimes=1.4, ambientTimes=1.2, wetnessAdd=0.2, weather='rain'), hints=["IT BLOCKS WHOEVER AIMS AT IT. GET BEHIND IT, OR LET IT CHARGE THE EDGE."], waves=[
    W('Retinue 1', [B('trickle', 10, 16, {SK: 1}), B('build', 26, 70, {SK: 6, DC: 1}), B('peak', 14, 60, {SK: 6, DC: 1})]),
    W('Retinue 2', [B('build', 26, 85, {SK: 6, DC: 1, AE: 2}), B('peak', 14, 75, {SK: 6, DC: 1, AE: 2})], 'heavy_ammo'),
    W('Retinue 3', [B('build', 26, 95, {SK: 6, DC: 1, AE: 2, GW: 1}), B('peak', 14, 85, {SK: 6, DC: 1, AE: 2, GW: 1})], 'health')])

contract(12, 'boss', 'w05_storm_deck', 'Deep Pockets', 190, K=0.28, ends='boss-dead', boss=dict(kind='undertow', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at'),
         light=dict(name="the storm's height", fixedLightTimes=1.3, ambientTimes=1.3, wetnessAdd=0.2, weather='rain'),
         hints=["SIX ARMS THROUGH THE DECK. PUT THREE DOWN AND THE HEAD COMES UP."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {SK: 1}), B('build', 26, 55, {SK: 6, DC: 1}), B('peak', 12, 45, {SK: 6, DC: 1})], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, {SK: 6, DC: 1, AE: 2}), B('peak', 14, 60, {SK: 6, DC: 1, AE: 2})], 'health'),
    W('Phase 3', [B('build', 26, 75, {SK: 6, DC: 2, AE: 2}), B('peak', 14, 70, {SK: 6, DC: 2, AE: 2})], 'powerup')])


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
assert '{"id": "6.1"' not in s, 'world 6 rows follow world 5: this script would cut them off'
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
