"""The planner's working file for world 10's rows (pack A13, Brightacre Tower; Opus as the planner, the owner's word of
2026-11-27): writes Corporate Security (Intern, Auditor, Middle Manager, Legal, HR Mech), the Vice President of People, the
Board (its four directors' pods) and its second stage, Executive Decision, into design/enemies.json and design/bosses.json
(one line a row; rows of these ids already there are replaced) and contracts 10.1 to 10.12 into design/contracts.json
(replacing any rows of world 10), as w09_rows.py does. K scales a contract's budgets.

    python -I -B tools/rows/w10_rows.py

CONTENT 3.10 and 3.11. The fauna's colours are look.json's world 10 row: body office white #F4F4F6, second gold #C8A04A,
glow alarm red #FF2E5A. Corporate Security are machines: they bleed sparks, not goo, and leave scrap.

The numbers are CONTENT's at about six tenths: world 10 is contracts 109 to 120 on the difficulty curve (health x19.7 to
x26.7, damage x3.6 to x4.1), and world 9's own rows sit at about that share of their table.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, 'design')
WORLD = 10
SND_S = dict(idle='skitter_idle', attack='skitter_attack', death='death_small')
SND_M = dict(windup='spitter_windup', attack='spitter_spit', death='death_medium')
SND_L = dict(windup='maul_windup', attack='maul_roar', step='maul_step', death='explosion_medium')

# ------------------------------------------------------------------ enemies
E = [
    dict(id='intern', name='Intern', world=10, mesh='intern', scale=1.0, scaleJitter=[0.9, 1.1], size='small', health=6, speed=6.5, radius=0.3, cost=0.5,
         arrivalGroup=12, arrival=['edge', 'burrow'], move=dict(verb='fly', height=1.1, turnDegreesPerSecond=420, path='flow',
                                                                     note='a security drone the size of a hand: they come twelve at a time and fly at you, '
                                                                          'round the walls (path: flow), over desks and partitions'),
         attacks=[dict(verb='bite', damage=1.2, range=0.5, windup=0.15, cooldown=1.1, clip='attack',
                       note='its shock touch: two taser prongs. CONTENT 3.10 says 5; 1.2 at the curve, and there are twelve')],
         note='A cloud more than a creature: fans, flame and arcs clear a dozen at once', sound=SND_S, hit='metal', gooScale=0.0, scrap=1),
    dict(id='auditor', name='Auditor', world=10, mesh='auditor', scale=1.0, size='medium', health=50, speed=0, radius=0.45, cost=6,
         arrival=['edge'], move=dict(verb='phase', perchMinMetres=9.0, perchMaxMetres=13.0, fleeHeroesMetres=5.0, perchSeconds=7.0, turnDegreesPerSecond=300,
                                     note='it never walks: it stands at a perch 9 to 13 m from its mark with a line to it, and after its beam (or a hero '
                                          'within 5 m, or 7 s) it blinks to another. Never where you last saw it'),
         attacks=[dict(verb='mark', markSeconds=5.0, range=18, width=0.4, windup=0.9, lockSeconds=0.25, cooldown=7.0,
                       telegraph=dict(kind='line', length=18, width=0.3, color='red'), clip='windup', releaseClip='attack',
                       note='a red line that follows you, then holds: the first hero on it is marked 5 s and takes 30% more from everything'),
                  dict(verb='beam', damage=10, range=18, width=0.8, windup=1.2, lockSeconds=0.3, cooldown=3.5, then='phase',
                       telegraph=dict(kind='line', length=18, width=0.8, color='white'), clip='windup', releaseClip='attack',
                       note='then the beam down a white line, and away to a new perch. Break its line of sight when tagged')],
         sound=SND_M, hit='metal', gooScale=0.0, scrap=18),
    dict(id='middle_manager', name='Middle Manager', world=10, mesh='middle_manager', scale=1.0, size='medium', health=70, speed=4.0, radius=0.6, cost=6,
         arrival=['edge'], move=dict(verb='flee', fleeHeroesMetres=7.0, turnDegreesPerSecond=240,
                                     note='it keeps behind its own (the far side of the crowd within 14 m) and backs off any hero within 7 m'),
         attacks=[dict(verb='aura', radius=7.0, enemySpeedTimes=1.4, enemyDamageTimes=1.25, of='all',
                       note='its megaphone: every other enemy within 7 m runs 40% faster and hits 25% harder. It does nothing itself')],
         sound=SND_M, hit='metal', gooScale=0.0, scrap=20),
    dict(id='legal', name='Legal', world=10, mesh='legal', scale=1.0, size='medium', health=60, speed=2.2, radius=0.6, cost=6,
         arrival=['edge'], move=dict(verb='chase', turnDegreesPerSecond=200),
         attacks=[dict(verb='bite', damage=6, range=1.0, windup=0.4, cooldown=1.4, clip='attack', note='its briefcase')],
         defence=dict(verb='bubble', radius=5.0, health=240, returnsAfterSeconds=10.0,
                      note='a dome 5 m round it that nothing fired from outside gets into (it takes the damage: 240 at the curve); shock breaks it at '
                           'once; back 10 s after. Step inside and shoot, or bring an arc'),
         sound=SND_M, hit='metal', gooScale=0.0, scrap=20),
    dict(id='hr_mech', name='HR Mech', world=10, mesh='hr_mech', scale=1.0, size='large', health=750, speed=2.0, radius=1.2, hitRadius=1.5, cost=22,
         arrival=['edge'], move=dict(verb='chase', turnDegreesPerSecond=110),
         attacks=[dict(verb='grab', damage=4, range=1.6, trigger=3.0, windup=0.7, cooldown=8.0, holdSeconds=3.0, damagePerSecond=6,
                       throw=dict(metres=6.0, damage=10), freeAfterHealthShare=0.1, telegraph=dict(kind='disc', radius=3.2), clip='windup',
                       releaseClip='attack', note='its claw: a hero within reach is held 3 s at 6 a second, carried, then thrown 6 m for 10; a tenth of its '
                                                  'health in hits on it frees them (CONTENT\'s 150 of 1400). A dash does not'),
                  dict(verb='lob', damage=8, range=20, trigger=20, windup=0.9, cooldown=5.0, flightSeconds=1.2, count=4,
                       telegraph=dict(kind='disc', radius=1.5), clip='special', releaseClip='special', note='its shoulder pod: four missiles side by side')],
         sound=SND_L, hit='metal', gooScale=0.0, scrap=70, shake=0.2),
    dict(id='vp_of_people', name='Vice President of People', title='Site Supervisor', world=10, mesh='hr_mech', scale=1.0, size='large', role='supervisor',
         health=270, speed=2.3, radius=1.3, hitRadius=1.6, cost=80, arrival=['edge'], healthBar=True, move=dict(verb='chase', turnDegreesPerSecond=130),
         attacks=[dict(verb='grab', damage=5, range=1.8, trigger=3.4, windup=0.6, cooldown=7.0, holdSeconds=2.5, damagePerSecond=8,
                       throw=dict(metres=8.0, damage=14), freeAfterHealthShare=0.06, telegraph=dict(kind='disc', radius=3.6), clip='windup',
                       releaseClip='attack', note='Giant and Phasing: it blinks 5 m at you every 4 s, and its claw is waiting'),
                  dict(verb='lob', damage=9, range=22, trigger=22, windup=0.8, cooldown=4.0, flightSeconds=1.1, count=6,
                       telegraph=dict(kind='disc', radius=1.5), clip='special', releaseClip='special')],
         sound=SND_L, hit='metal', gooScale=0.0, scrap=300, shake=0.25),
    dict(id='director', name='Director', world=10, mesh='director_pod', scale=1.0, size='large', role='boss-part', health=260, speed=0, radius=1.5, hitRadius=1.7,
         cost=0, arrival=['burrow'], openWhenLit=True, sweepHealthShare=0.2, move=dict(verb='rooted', turnDegreesPerSecond=60),
         attacks=[dict(verb='spit', count=3, spreadDegrees=30, damage=3, speed=14, range=16, windup=1.0, cooldown=3.5, clip='attack',
                       note='an objection: a fan of three')],
         note='a director in an armoured pod: shots glance off it unless the quadrant it stands in is lit, or its window is open to fire; every Sweep strikes all four for 20%',
         sound=SND_M, hit='armour', gooScale=0.0, scrap=60, shake=0.15),
    dict(id='the_board', name='The Board', title='Brightacre Holdings', world=10, mesh='the_board', scale=1.0, size='large', role='boss', health=1000, speed=0,
         radius=0.6, cost=200, arrival=['burrow'], healthBar=True,
         attacks=[dict(verb='spawn', kind='intern', count=6, everySeconds=15.0, note='the Board calls security: six Interns round the table every 15 s')],
         move=dict(verb='rooted', turnDegreesPerSecond=20,
                                                                              note='the Board in session: its logo over the table, untouchable; its health is its directors\''),
         sound=dict(death='explosion_large'), hit='shield', gooScale=0.0, scrap=0, shake=0.5),
    dict(id='executive_decision', name='Executive Decision', title="The Chairman's Escape Craft", world=10, mesh='executive_decision', scale=1.0, size='large',
         role='boss', health=520, speed=4.5, radius=1.6, hitRadius=2.0, cost=300, arrival=['burrow'], healthBar=True,
         move=dict(verb='fly', height=1.9, range=11.0, turnDegreesPerSecond=120, note='it hangs 11 m off its mark, low over the floor: low enough to shoot'),
         attacks=[dict(verb='lob', damage=9, range=26, trigger=26, windup=0.8, cooldown=4.0, flightSeconds=1.3, count=5,
                       telegraph=dict(kind='disc', radius=1.6), clip='special', releaseClip='special', note='Downsizing: five missiles side by side'),
                  dict(verb='beam', damage=20, range=30, width=1.4, windup=1.4, lockSeconds=0.35, cooldown=6.0,
                       telegraph=dict(kind='line', length=30, width=1.4, color='white'), clip='windup', releaseClip='attack',
                       note='Severance: its laser follows you, holds, fires')],
         sound=dict(windup='spitter_windup', attack='spitter_spit', death='explosion_large'), hit='metal', gooScale=0.0, scrap=1000, shake=0.5),
]

SUP = dict(id='vp_of_people', name='Vice President of People', title='Site Supervisor', world=10, contract='10.11', enemy='vp_of_people', **{'is': 'hr_mech'},
           affixes=['giant', 'phasing'], arena='w10_executive_suite', retinue='Interns in their twelves, two Auditors, and the contract\'s waves',
           rule=dict(note='it blinks 5 m at you every 4 s; whoever it holds is freed by 6% of its health in hits, so everyone shoots it then'),
           bar=dict(name='VICE PRESIDENT OF PEOPLE', sub='SITE SUPERVISOR'), pay=dict(parts=1, scrapTimes=1.0))

BOSS = dict(id='the_board', name='The Board', title='Brightacre Holdings', world=10, contract='10.12', enemy='the_board', arena='w10_boardroom',
            what="Four directors in armoured pods round the table, then the Chairman's escape craft.", at='sites.boss.at',
            arenaRule=dict(note='a pod a quadrant, at the four sides of the room: from the table each stands in its own'),
            pods=dict(kind='director', at='sites.boss.nodes', count=4,
                      note='a pod is open only while its quadrant is lit (and for the moment its window opens to fire), and each Sweep strikes all four for 20% of their health: the Sweep kills the Board'),
            weakPoint=dict(when='its quadrant is lit', what='a pod', damageTimes=1.0),
            then='executive_decision',
            phases=[
                dict(name='Quorum', belowHealthShare=1.0, adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='intern', count=6,
                                                                     **{'from': 'round the table'})),
                dict(name='Motion', belowHealthShare=0.66, adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='auditor', count=2,
                                                                      **{'from': 'round the table'})),
                dict(name='Vote', belowHealthShare=0.33, adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='legal', count=2,
                                                                    **{'from': 'round the table'}))],
            bar=dict(name='THE BOARD', sub='BRIGHTACRE HOLDINGS'), pay=dict(parts=3, scrapTimes=2.0), opens='Hazard rank on world 10; the end of the campaign')

CRAFT = dict(id='executive_decision', name='Executive Decision', title="The Chairman's Escape Craft", world=10, contract='10.12', enemy='executive_decision',
             arena='w10_boardroom', stageOf='the_board', what='The Board down, the Chairman leaves by air, and takes the tower with him.',
             arenaRule=dict(note='it uses every hazard of the tower: the laser grids from its arrival, the turrets and the windows (it shoots them out) '
                                 'from its second phase, the tower\'s gravity from its third'),
             weakPoint=dict(when='always', what='all of it', damageTimes=1.0),
             phases=[
                 dict(name='Restructuring', belowHealthShare=1.0, arenaRule=dict(note='the laser grids come on')),
                 dict(name='Downsizing', belowHealthShare=0.66, arenaRule=dict(note='the turrets wake; it shoots out the windows and the room vents'),
                      adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='auditor', count=2, **{'from': 'round it'})),
                 dict(name='Liquidation', belowHealthShare=0.33, arenaRule=dict(note='the tower\'s gravity fails: low gravity over the whole floor'),
                      adds=dict(verb='spawn', every='each 10% of its health lost', everyHealthShare=0.1, kind='intern', count=8, **{'from': 'round it'}))],
             bar=dict(name='EXECUTIVE DECISION', sub="THE CHAIRMAN'S ESCAPE CRAFT"), pay=dict(parts=0, scrapTimes=1.0))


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
put_rows(os.path.join(D, 'bosses.json'), [BOSS, CRAFT], '\n ]\n}')
print('enemies.json: %d rows of world 10; bosses.json: the supervisor, the Board and its craft' % len(E))

# the Auditor's mark: +30% damage taken for 5 s (CONTENT 3.10; tuning.json statuses.mark)
P = os.path.join(D, 'tuning.json')
s, nl = load(P)
t = json.loads(s)
if t['statuses']['mark'] != {'damageTakenTimes': 1.3, 'seconds': 5.0}:
    import re
    s, n = re.subn(r'"mark": \{[^}]*\}', '"mark": {"damageTakenTimes": 1.30, "seconds": 5.0}', s)
    assert n == 1, 'tuning.json: statuses.mark not found as one line'
    assert json.loads(s)['statuses']['mark']['damageTakenTimes'] == 1.3
    open(P, 'w', encoding='utf-8', newline=nl).write(s)
    print('tuning.json: statuses.mark is +30% for 5 s')

# ------------------------------------------------------------------ contracts
P = os.path.join(D, 'contracts.json')
CLAUSES = ["Clause 3: fauna is the contractor's problem.", "Clause 7: hazard pay is void if the hazard is survived.", "Clause 9: the client is not liable for the client.",
           "Clause 12: ammunition is billed at cost. Our cost.", "Clause 14: 'cleared' means cleared.", "Clause 16: the site is as described. The description may vary.",
           "Clause 19: remains found on site become site property.", "Clause 21: do not read clause 22.",
           "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually.", "Clause 30: overtime is mandatory and unpaid, except where it is neither.",
           "Clause 41: the pod leaves on time. You may not.", "Clause 50: thank you for choosing to have been chosen."]
IN, AU, MM, LG, HR = 'intern', 'auditor', 'middle_manager', 'legal', 'hr_mech'


def B(shape, seconds, budget, mix, **kw):
    return dict(shape=shape, seconds=seconds, budget=budget, mix=mix, **kw)


def W(name, beats, crate=None):
    w = dict(name=name, beats=beats)
    if crate:
        w['crate'] = crate
    return w


swarm = {IN: 3}                                       # the first: Interns, a dozen a draw (6 threat)
office = {IN: 3, MM: 1}                                # and their manager
corp = {IN: 3, MM: 1, AU: 1}                           # Auditors from 10.2
full = {IN: 3, MM: 1, AU: 1, LG: 1}                    # Legal from 10.3; the HR Mech comes as `exactly`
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


KK = 0.24
DIM = dict(name='night shift', sunTimes=0.45, ambientTimes=0.7, fixedLightTimes=1.3, weather='none')
contract(1, 'sweep', 'w10_lobby', 'Orientation', 160, K=0.2,
         hints=["INTERNS COME TWELVE AT A TIME. A FLAMER OR A FAN CLEARS THEM.", "A MIDDLE MANAGER MAKES THE REST FASTER. SHOOT IT FIRST."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {IN: 1}), B('build', 24, 60, dict(swarm)), B('peak', 12, 50, dict(swarm))]),
    W('Wave 2', [B('build', 26, 85, dict(office)), B('peak', 14, 75, dict(office))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {IN: 1}, **{'from': ['up', 'down']}), B('build', 26, 100, dict(office)), B('peak', 14, 90, dict(office), elites={MM: 1},
                                                                                                                eliteAffixes=['swift'])], 'powerup')])

contract(2, 'hold', 'w10_open_plan', 'Hot Desking', 110, K=0.24, ends='upload-complete', objectiveSeconds=95,
         hints=["AN AUDITOR'S RED LINE MARKS YOU: 30% MORE DAMAGE. BREAK ITS LINE OF SIGHT.", "SHOOT A TURRET'S POST AND IT WORKS FOR YOU FOR A WHILE."], waves=[
    W('Uplink 1', [B('siege', 20, 50, dict(office)), B('build', 20, 70, dict(corp)), B('peak', 12, 60, dict(corp))]),
    W('Uplink 2', [B('siege', 22, 80, dict(corp)), B('build', 24, 100, dict(corp)), B('peak', 14, 80, dict(corp), elites={AU: 1}, eliteAffixes=['swift'])], 'heavy_ammo'),
    W('Uplink 3', [B('ambush', 6, 40, {IN: 1}, **{'from': ['left', 'right']}), B('siege', 26, 120, dict(corp)), B('peak', 14, 100, dict(corp), elites={MM: 1},
                                                                                                                  eliteAffixes=['shielded'])], 'powerup')])

contract(3, 'rush', 'w10_server_floor', 'Fast Track', 140, K=0.24, ends='everyone-in-the-pod', objectiveSeconds=145,
         rush=dict(gates=3, killsToOpen=[20, 25, 30], hordeEverySeconds=5),
         hints=["LASER GRIDS RUN ON A PATTERN. DASH THROUGH THEM, OR WAIT.", "LEGAL'S DOME STOPS EVERY SHOT FROM OUTSIDE IT. STEP IN, OR USE AN ARC."], waves=[
    W('The run', [B('siege', 30, 90, dict(corp)), B('siege', 30, 110, dict(full)), B('siege', 30, 130, dict(full), elites={LG: 1}, eliteAffixes=['armoured']),
                  B('siege', 30, 140, dict(full), elites={AU: 1}, eliteAffixes=['swift']), B('peak', 25, 130, dict(full))], 'heavy_ammo')])

contract(4, 'salvage', 'w10_executive_suite', 'Asset Recovery', 85, K=0.24, ends='quota-in', salvage=dict(quota=8, crates=5, carrySpeedTimes=0.8, throwMetres=5),
         hints=["AN HR MECH HOLDS WHOEVER IT CATCHES. EVERYONE SHOOTS IT TO FREE THEM.", "GLASS BREAKS. A BROKEN WINDOW PULLS EVERYTHING OUT."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {IN: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Wave 2', [B('ambush', 6, 35, {IN: 1}, **{'from': ['right']}), B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), exactly={HR: 1})], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full))], 'powerup'),
    W('Wave 4', [B('build', 24, 125, dict(full)), B('peak', 22, 120, dict(full), elites={LG: 1}, eliteAffixes=['regenerating'])])])

contract(5, 'hunt', 'w10_atrium', 'Performance Review', 120, K=KK, ends='last-mark-dead', marks=4, spike=True,
         hints=["THE MARKED ONES WEAR A RING. THE REST ARE IN THE WAY.", "THE ATRIUM'S GRAVITY IS LOW: YOU DRIFT, AND A DASH GOES FURTHER."], waves=[
    W('Wave 1', [B('trickle', 12, 18, {IN: 1}), B('build', 26, 70, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 95, dict(full)), B('peak', 14, 80, dict(full), exactly={HR: 1})], 'heavy_ammo'),
    W('Wave 3', [B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={AU: 1}, eliteAffixes=['shielded'])], 'powerup')])

contract(6, 'payday', 'w10_lobby', 'Bonus Season', 80, ends='clock', objectiveSeconds=75, sweepsForStar=1,
         light=dict(name='the lobby after hours', sunTimes=0.7, ambientTimes=0.9, fixedLightTimes=1.5, weather='none'), waves=[
    W('Payday', [B('trickle', 75, 45, {IN: 6, MM: 1})])])

contract(7, 'blackout', 'w10_server_floor', 'Cost Cutting', 110, K=0.26, ends='last-lamp-lit',
         blackout=dict(lamps=6, relightSeconds=10.0, safeMetres=6.0, heroConeMetres=9.0),
         light=dict(name='the power is cut', sunTimes=0.1, ambientTimes=0.35, fixedLightTimes=1.0, weather='none'),
         hints=["THE POWER IS CUT. RELIGHT THE EMERGENCY LAMPS: STAND AT ONE."], waves=[
    W('Wave 1', [B('trickle', 10, 16, {IN: 1}), B('build', 22, 60, dict(corp)), B('peak', 10, 45, dict(corp))]),
    W('Wave 2', [B('trickle', 8, 14, {IN: 1}), B('build', 26, 85, dict(full)), B('peak', 12, 65, dict(full))], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 35, {IN: 1}, **{'from': ['left', 'right']}), B('build', 28, 100, dict(full)), B('peak', 14, 85, dict(full), exactly={HR: 1})],
      'powerup'),
    W('Wave 4', [B('build', 24, 110, dict(full)), B('peak', 24, 105, dict(full), elites={MM: 1}, eliteAffixes=['swift'])])])

contract(8, 'haul', 'w10_open_plan', 'Relocation', 70, K=0.24, ends='cargo-delivered', haul=dict(speed=1.5, withinMetres=5, stops=3, stopSeconds=14),
         light=DIM, hints=["THE CARGO GOES WHERE THE RING IS. THE OFFICE WILL OBJECT."], waves=[
    W('Leg 1', [B('trickle', 10, 16, {IN: 1}), B('build', 24, 75, dict(full)), B('peak', 12, 60, dict(full))]),
    W('Leg 2', [B('build', 26, 100, dict(full)), B('peak', 14, 85, dict(full), exactly={HR: 1})], 'heavy_ammo'),
    W('Leg 3', [B('ambush', 6, 35, {IN: 1}, **{'from': ['up']}), B('build', 26, 115, dict(full)), B('peak', 14, 105, dict(full))], 'powerup'),
    W('Leg 4', [B('build', 24, 125, dict(full)), B('peak', 22, 120, dict(full), elites={LG: 1}, eliteAffixes=['armoured'])])])

contract(9, 'nest', 'w10_atrium', 'Team Building', 175, K=0.13, ends='last-nest-bursts', spike=True,
         nest=dict(count=4, health=150, spawnEverySeconds=8, spawn={IN: 4, MM: 1}, armourTimes=0.25, glowArcDegrees=120, glowTurnDegreesPerSecond=70),
         hints=["A BROKEN WINDOW PULLS EVERYTHING OUT. LET IT TAKE THEM, NOT YOU."], waves=[
    W('Wave 1', [B('trickle', 12, 16, {IN: 1}), B('build', 24, 65, dict(full)), B('peak', 12, 55, dict(full))]),
    W('Wave 2', [B('build', 26, 90, dict(full)), B('peak', 14, 80, dict(full), exactly={HR: 1})], 'heavy_ammo'),
    W('Wave 3', [B('ambush', 6, 40, {IN: 1}, **{'from': ['left', 'right']}), B('build', 26, 110, dict(full)), B('peak', 14, 100, dict(full), elites={LG: 1},
                                                                                                                  eliteAffixes=['regenerating'])], 'powerup')])

contract(10, 'last-call', 'w10_executive_suite', 'Golden Parachute', 198, K=0.22, ends='clock-then-pod', objectiveSeconds=175, light=DIM,
         hints=["THE POD LANDS WHERE THE RING IS. BE IN IT."], waves=[
    W('The long wait', [B('siege', 30, 85, dict(corp)), B('siege', 30, 110, dict(full)), B('siege', 30, 135, dict(full), elites={AU: 2}, eliteAffixes=['swift']),
                        B('siege', 30, 145, dict(full), elites={LG: 1}, eliteAffixes=['shielded']), B('siege', 30, 155, dict(full), exactly={HR: 1}),
                        B('peak', 20, 130, dict(full), elites={MM: 1}, eliteAffixes=['armoured'])], 'heavy_ammo')])

contract(11, 'boss', 'w10_executive_suite', 'Restructuring', 180, K=0.16, ends='boss-dead',
         boss=dict(kind='vp_of_people', supervisor=True, affixes=['giant', 'phasing'], arriveSeconds=6),
         hints=["THE VICE PRESIDENT BLINKS AT YOU. WHEN IT HOLDS SOMEONE, EVERYONE SHOOTS IT."], waves=[
    W('Review 1', [B('trickle', 10, 16, {IN: 1}, exactly={AU: 2}), B('build', 26, 70, dict(office)), B('peak', 14, 60, dict(office))]),
    W('Review 2', [B('build', 26, 85, dict(corp)), B('peak', 14, 75, dict(corp))], 'heavy_ammo'),
    W('Review 3', [B('build', 26, 95, dict(full)), B('peak', 14, 85, dict(full))], 'health')])

contract(12, 'boss', 'w10_boardroom', 'Hostile Takeover', 360, K=0.2, ends='boss-dead',
         boss=dict(kind='the_board', supervisor=False, affixes=[], arriveSeconds=6, at='sites.boss.at', then='executive_decision'),
         light=dict(name='the boardroom', sunTimes=0.9, ambientTimes=1.0, fixedLightTimes=1.3, weather='none'),
         hints=["A DIRECTOR'S POD OPENS ONLY WHILE ITS QUADRANT IS LIT. EVERY SWEEP HITS THEM ALL.", "THEN THE CHAIRMAN LEAVES. HE TAKES THE TOWER WITH HIM."], waves=[
    W('Phase 1', [B('trickle', 14, 14, {IN: 1}), B('build', 26, 55, dict(office)), B('peak', 12, 45, dict(office))], 'heavy_ammo'),
    W('Phase 2', [B('build', 26, 65, dict(corp)), B('peak', 14, 60, dict(corp))], 'health'),
    W('Phase 3', [B('build', 26, 75, dict(full)), B('peak', 14, 70, dict(full))], 'powerup')])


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
a = s.find('\n\n  {"id": "%d.1"' % WORLD)
if a < 0:
    a = s.rindex('\n ]\n}')
s = s[:a].rstrip(',') + ''.join(',\n\n' + row(c) for c in C) + '\n ]\n}\n'
json.loads(s)
open(P, 'w', encoding='utf-8', newline=nl).write(s)
print('contracts.json: world %d, %d rows' % (WORLD, len(C)))
