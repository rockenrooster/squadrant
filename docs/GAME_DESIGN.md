# SQUADRANT — Game Design

Every number here is a starting value (`PLAN` 0.8). Tables of content (worlds, enemies, weapons and the rest) are in
`CONTENT.md`; this document is the rules they plug into. Distances are metres, times are seconds, the simulation runs 60
ticks a second.

## 1. The contract, start to finish

1. **Board.** Pick a contract on the CONTRACT BOARD (world, number, rank). The briefing is a work order: mission type,
   the fauna expected, mutators, the pay, par time.
2. **Kit.** Hero, primary, heavy, gadget, suit, two certifications (section 5). In co-op each seat picks its own.
3. **Drop.** The pod slams into the arena (2 s, not skippable in co-op, a tap skips it alone). The pod stays: it is the
   revive point and the way out.
4. **Work.** Waves under the mission's rule (section 7). The director (section 6) decides who comes, from where.
5. **Extract.** The objective done, the pod's beacon lights; everyone standing reaches it (or, in missions that end on
   a kill, the contract ends there).
6. **Pay stub.** Itemised pay, deductions played for laughs, stars, rank progress, then a requisition crate: one of
   three items, each player their own three.

Length: 3 to 5 minutes in world 1, 6 to 9 in world 10. A failed contract pays 25% of what was earned and no crate.

## 2. Moving and shooting

| Thing | Value | Note |
|---|---|---|
| Run | 6.0 m/s, reached in 0.08 s, stopped in 0.06 s | Snappy; suits change it ±15% |
| Dash | 7 m in 0.16 s, no damage taken for 0.22 s from its start; 2 charges, 2.4 s each | Passes through enemies, not through props |
| Aim | The right stick's direction, turned at up to 900°/s | The hero's upper body turns; the legs follow the run |
| Fire | Holding the right stick past 35% of its travel | Release to stop. AUTO-FIRE (a setting): the hero fires at the nearest enemy in range while the right stick is idle |
| Critical hit | 8% of a hero's hits do double, shown as a larger yellow number | The Bonus trait and Performance Review raise it; enemies never crit |
| Aim help | Shots bend up to 5° toward the nearest enemy inside a 12° cone | Off for beams and for weapons that say so; a setting can turn it off |
| Primary | Unlimited ammunition | Some have heat: firing fills it, full heat forces a 1.2 s vent |
| Heavy | SWAP changes to it; its ammunition comes from the squad's crates and elite drops | Empty, SWAP goes back by itself |
| Gadget | Its button; a cooldown of 8 to 25 s by gadget | Thrown or placed at the aim point, 9 m at most |
| Overtime | Its button when the meter is full (section 3.3) | The hero's own big move |
| Health | 100, no regeneration; health packs from crates and from Patch | Suits change it |
| Shield | 50, comes back at 25 a second after 4 s without a hit | Takes damage first |

Camera: 57° above the horizon, perspective, 24 m of ground across the screen at the hero's feet. It follows the hero's
own device, 2.5 m ahead toward the aim. Team-mates off screen get an arrow in their colour at the screen edge with
their health as its fill.

Controls on a phone: the left stick appears where the left thumb lands in the left 45% of the screen, the right stick
in the right 45%; four buttons in an arc over the right thumb: DASH, GADGET, SWAP, OVERTIME. Left-handed layout mirrors
it. A gamepad: sticks, right trigger fires in the stick's direction (or the stick alone fires, as on the phone), A dash,
B gadget, Y swap, X Overtime. Keyboard and mouse: WASD, the pointer aims, left button fires, Space, Q, E, F.

## 3. The Sweep, pay and Overtime

### 3.1 The rule

The ground around the squad is cut into four quadrants by two diagonal lines through the **anchor**: up, right, down
and left on the screen. The anchor is the hero when alone, the centre of the standing heroes in co-op, and the thing
being defended or escorted in HOLD and HAUL.

- A kill **lights** the quadrant the enemy died in for **6 s**. Another kill there starts its 6 s again.
- All four lit at once is a **SWEEP**. The four go dark and the payoff of 3.2 happens.
- In co-op a quadrant remembers which seat lit it. A Sweep whose quadrants were lit by as many different seats as there
  are players (two, three or four) is **SQUARED**: the payoff doubles where 3.2 says so.
- Enemies that die to hazards or to each other light nothing. A boss lights the quadrant it stands in each time it
  loses a tenth of its health.

The HUD draws it as a ring cut in four around the wave counter, each arc in the colour of the seat that lit it, each
draining over its 6 s. On the ground, faint diagonal lines run out from the anchor for the first three contracts and
whenever a quadrant is the only one missing.

### 3.2 The payoff

| Part | Sweep | Squared |
|---|---|---|
| Shockwave from every standing hero | 6 m, 40 damage × the contract's damage scale, knock-back 4 m | 8 m, 80 |
| Pay multiplier | +1 step (×1, ×2, ×3, ×4, ×5, ×6, ×8 at most) | +2 steps |
| Overtime | +20 | +35 |
| The squad | Dash charges refilled, shields +25 | Shields full |
| Screen and sound | 0.10 s of hit-stop, a ring of light across the arena, the Sweep chord | The same, held longer, with the whole band |

The multiplier loses a step for each 15 s without a Sweep and all of it when the whole squad is down. It multiplies
scrap picked up from then on, not the contract's base pay.

### 3.3 Overtime

A meter from 0 to 100 a hero: +0.6 a kill, +2 an elite, +20 or +35 a Sweep. Full, the OVERTIME button fires the hero's
move (section 4) and empties it. It is each player's own.

### 3.4 Why it is there

It gives a horde shooter a reason to turn around. Alone, the easy play (back into a corner, shoot one way) lights two
quadrants at most; the good play is the middle of the arena. Together, the easy play (stand in a clump) wastes three
guns; the good play is a corner each. The director (section 6) feeds it: it never leaves a quadrant empty for longer
than the window in a wave's peak.

## 4. The crew

Eight heroes. A hero is a body, a passive and an Overtime; weapons are not tied to heroes. Four are open at the start;
the rest come with rank (section 8). A seat's colour (orange, blue, yellow, lime) is the seat's, not the hero's: two
players may both play Brick.

| Hero | Trade | Passive | Overtime (8 s unless said) | Opens |
|---|---|---|---|---|
| **Brick** | Breacher | Shield 80 instead of 50; dash knocks small enemies down | **Lockdown**: a wall of four shield panels 6 m wide where he aims; shots pass out, nothing passes in; 600 health a panel | Start |
| **Volt** | Line tech | Every eighth kill arcs 30 damage to two enemies within 5 m | **Live Wire**: lightning jumps from her to every enemy within 9 m four times a second, 25 each, chaining once | Start |
| **Ember** | Burner | Enemies she sets alight burn 50% longer; her dash leaves 1.5 s of flame | **Backdraft**: a ring of fire walks out from her to 10 m and back, 60 a second inside it | Start |
| **Boomer** | Demolition | Explosions she causes are 25% wider; she takes none of her own | **Site Clearance**: six strikes fall along the aim line over 2 s, 300 each, 4 m | Start |
| **Patch** | Field medic | Revives in half the time; health packs she picks up also heal team-mates within 8 m for half | **Triage**: a 7 m field for 8 s: 12 health a second, and a hero who would die inside it stands at 1 health instead, once each | Rank 6 |
| **Dozer** | Rigger | Her gadgets recharge 30% faster and last 30% longer | **Overbuild**: a heavy turret (the squad's biggest gun in the pack, level-matched) for 14 s | Rank 14 |
| **Spook** | Scout | The first shot after 2 s of not firing does triple damage | **Dead Air**: 6 s unseen by every enemy, +30% speed, with a decoy left where he stood that they attack | Rank 22 |
| **Lucky** | Temp | Power-ups last 40% longer; one pick in ten gives a second random one | **Bonus Round**: three random power-ups at once | Rank 30 |

## 5. The kit

| Slot | What | Count (`CONTENT`) |
|---|---|---|
| Primary | Unlimited ammunition; the gun of the right stick | 64 weapons in 9 families share the two weapon slots; each says which slot it fits |
| Heavy | Limited ammunition; the SWAP gun | |
| Gadget | A cooldown tool: grenades, mines, turrets, decoys, fields | 12 |
| Suit | Health, shield, speed and one rule | 10 |
| Certifications | Two passive perks (the second slot at rank 18) | 24 |

**Rarity** of a weapon, with what it changes:

| Rarity | Colour | Mod slots | Damage against the same level |
|---|---|---|---|
| Issue | Grey | 0 | ×1.00 |
| Shop | Green | 1 | ×1.08 |
| Custom | Blue | 2 | ×1.16 |
| Prototype | Purple | 3 | ×1.25 |
| Illegal | Gold | 3, and a rule of its own (`CONTENT` 4, the last column) | ×1.35 |

**Level** 1 to 10, bought with scrap: +12% damage a level (compounding, ×2.77 at 10). **Mods** (24 kinds) drop from
elites and crates, fit any weapon with a free slot and can be moved for a fee. A weapon's behaviour comes from its row
in the weapon table and never from its level: a level makes a number bigger, a mod adds a verb.

## 6. The director

A contract's waves are a script (`CONTENT` 9) of **beats**. A beat is a budget of threat points, a mix of enemy kinds
with weights, the spawners allowed, a length and a shape:

| Shape | Threat over the beat | Used for |
|---|---|---|
| Trickle | Flat and low | The first seconds, breathers |
| Build | Rising | Most beats |
| Peak | High, with the elites | A wave's end |
| Ambush | All at once, from one or two quadrants | Surprise; never twice running |
| Siege | Flat and high, long | HOLD, LAST CALL |

Rules the director keeps whatever the script says:

- Alive at once: at most 150 on the High tier's cap, 110 on Medium, 80 on Low (`TECH_SPEC` 5.9); the budget it could not
  spend on bodies it spends on tougher ones (an elite in place of five), so the tiers play the same fight.
- No enemy appears within 9 m of a hero or on screen without its arrival effect (a burrow mound, a pod, a door, a dive).
- In a Build or a Peak no quadrant stays empty of enemies for longer than 5 s (section 3.4).
- After a Peak, 4 s with no spawn; a crate drops in it one time in two.
- Enemies in view are counted by each device for its own tier; the script is the same on every device (it is the
  host's in co-op).

**Elites**: an enemy kind with one or two **affixes** (`CONTENT` 3.12: Armoured, Volatile, Swift and nine more), 4 times
the health, a crown mark, a named health bar. An elite always drops scrap ×10 and has one chance in three of a mod.

**Telegraph language**, the same for every enemy and hazard: a **red ground shape** is where damage will land, filling
from its centre over the wind-up; a **white line** is a charge or a beam's path; a **pulsing ring** is a blast that
follows its target. Nothing does more than 20 damage without one.

## 7. Mission types

| Type | The job | Ends when | What makes it play differently |
|---|---|---|---|
| **SWEEP** | Clear every wave | The last enemy of the last wave dies | The plain fight; Sweeps come easiest |
| **HOLD** | Keep the beacon alive while it uploads | The upload reaches 100% (it stops while an enemy touches the beacon) | The anchor is the beacon: quadrants do not follow the squad. Some enemies go for the beacon, not for you |
| **HAUL** | Walk the hauler along its rail to the pod | The hauler arrives | It moves only with a hero within 5 m; the arena scrolls past; ambushes at its stops |
| **HUNT** | Kill the marked elites | The last mark dies | A big arena, marks far apart, a timer that adds roamers the longer it takes |
| **NEST** | Destroy the nests | The last nest bursts | Nests spawn until dead and are armoured except from the side that is glowing, which turns |
| **SALVAGE** | Carry crates to the pod | The quota is in | A carried crate: no heavy, no dash, 80% speed. Hand it on, or throw it 5 m |
| **BLACKOUT** | Relight the lamps | The last lamp is lit | Dark: heroes carry a cone of light, guns light the room, lit lamps hold a safe circle; some enemies shun light, some hunt it |
| **RUSH** | Reach the pod at the far end | Everyone standing is in the pod's ring | A long arena with gates that open on a kill count; the horde behind does not stop |
| **LAST CALL** | Stay alive until the pod returns | The clock runs out | One long Siege that keeps rising; the pod lands at a random marked site with 20 s of warning |
| **BOSS** | Kill it | It dies | One of ten (`CONTENT` 3.11): phases at 70% and 35%, its own arena rule |

A world's twelve contracts: nine of the eight non-boss types above in an order that never repeats a type twice running,
one **PAYDAY** (a short bonus arena of crates and fragile, fast, harmless scrap-carriers; contract 6), the world's
**supervisor** (its named elite with a retinue, a HUNT or NEST built around it; contract 11) and its **boss** (contract 12).

**Mutators** (`CONTENT` 8) change a contract's rules: none on Standard rank, one on Hazard, two on Hellpay, and the Daily
Contract always has two.

## 8. Co-op

As RAVEFORM (`PLAN` D4). The rules of play:

| Thing | Rule |
|---|---|
| Seats | 1 to 4; the host is seat 1; a seat's colour is fixed: orange, blue, yellow, lime |
| Joining | In the lobby only. A room is found on the Wi-Fi by its beacon (apps), in the site's room list (browser), or by its four-symbol code |
| The host leaves | The contract ends for everyone with the pay earned so far |
| A client drops | Their hero goes down where it stood and can be revived if they rejoin from the pause; after 60 s it leaves and the scaling falls |
| Pause | Anyone can pause; the room pauses for all, shown with who paused |
| Scaling | Threat budget ×1, ×1.7, ×2.3, ×2.8 for 1 to 4 players; boss and elite health ×1, ×1.8, ×2.5, ×3.1; crates ×1, ×1.5, ×2, ×2.5 |
| Friendly fire | None. A team-mate's explosion pushes you 1 m and does nothing else |
| Scrap, mods, crates' contents | Each player's own: everyone sees and collects their own copy of every drop |
| Power-ups | The squad's: one hero touches it, every standing hero has it |
| Health and ammunition crates | The squad's: opened by one, a pack or a magazine pops out for each hero |
| Down | At 0 health a hero is down: crawls at 1.2 m/s, cannot act, bleeds out in 25 s |
| Revive | A standing hero inside the downed one's ring for 2.5 s (not while firing a heavy). Revived at 40 health with 1 s of no damage |
| Bled out | Returns by pod at the next breather (section 6) with 60 health, while anyone stands |
| All down | The contract fails |
| Alone | Two **insurance claims** a contract: a self-revive after 2 s down, with a 5 m knock-back |
| The Sweep | One for the squad (section 3) |
| Kit | Every seat brings its own; a hero may be picked twice |
| Progress | A finished contract counts for every player who had it unlocked, or it was the host's next; pay is each player's own |
| Pings | Tap the mini-compass: "here", "help", "boss weak point" marks for 4 s in the seat's colour |

## 9. Economy, ranks and difficulty

**Scrap** is the money: kills, crates, contract pay. **Parts** are rare: elites, supervisors, bosses, three-star clears; they
buy mod slots moved, Illegal weapons' rules re-rolled and the last five weapon levels. **Rank** 1 to 50 comes from pay
earned, never spent: it opens heroes, the second certification slot, gadgets and suits (`CONTENT` 10).

| Cost | Scrap |
|---|---|
| Weapon level L to L+1 | 120 × 1.6^(L−1) (120, 192, 307 … 5,150 for the tenth), plus 1 Part from level 6 |
| A shop weapon of the world just cleared | 800 × world number, Shop rarity |
| Moving a mod | 100 × the weapon's level |
| A contract's base pay | 300 × (1 + 0.08 × contract index), × 1.5 Hazard, × 2.2 Hellpay |

**Stars**, three a contract and rank: finished; nobody bled out; at least the Sweeps asked for (2 in world 1, rising to
6). Stars open the next world (20 of a world's 36 Standard stars are never needed: 14 open the next) and pay Parts.

**Difficulty.** Contract index d runs 1 to 120. Enemy health and damage scale by `1.028^(d−1)` (×26.7 at the end) and
`1.012^(d−1)` (×4.1). A player who levels the two guns they use keeps pace with health exactly; mods, rarities and skill
are the margin. One contract in eight is a **spike**: +15% budget and an extra elite. Hazard adds 35% to health and
budget, Hellpay 80%, and Hellpay's last world is meant to be barely possible for four good players.

The **bake** (`TECH_SPEC` 10.3) plays every contract with bots before it ships: the careful bot must finish Standard
within 0.8 to 1.3 of par with no bleed-out up to world 6 and at most one after; the novice bot must finish world 1 and
must fail by world 5 without upgrades. A contract outside its window is the planner's to retune.

**Other modes.** OVERTIME: endless beats on any cleared world, the budget up 6% a beat, best wave kept. DAILY CONTRACT:
one generated contract a day from the date's seed, two mutators, the same for everyone, best pay kept.

## 10. Screens

| Screen | Holds | Comes from |
|---|---|---|
| Notice | First run: the game's network use (the update check, co-op) and the flashing warning | LIGHTWELL's |
| Title | The logo, PLAY, CO-OP, CREW, LOCKER, settings, the update pill | New skin on LIGHTWELL's |
| Contract board | World tabs along the top, a grid of twelve work orders with stars and rank chips | GLOWTIDE's level selector, grown |
| Briefing | The work order; the squad's kits; GO | New |
| Locker | Weapons by family, level-up, mods; gadgets; suits; certifications | New |
| Crew | The eight heroes on a turntable, their trade, passive, Overtime | New |
| Co-op | HOST, the rooms heard, the code pad, an address; the lobby's four seats | RAVEFORM's, re-skinned |
| HUD | Squad plates, the Sweep ring with the wave count, the boss or objective bar, pay and multiplier, sticks and four buttons, weapon and ammunition | New (`ART_DIRECTION` 8) |
| Pause | Resume, settings, quit; in co-op who paused | LIGHTWELL's |
| Pay stub | Itemised pay, stars, rank bar | New |
| Requisition | Three crates, pick one | New |
| Settings | Controls (stick size, left-handed, auto-fire, aim help), look (tier, shake, reduce flashing), sound, text size | LIGHTWELL's, extended |

Rules for every screen: readable at arm's length (no text under 12 dp), no paragraph longer than two lines, every
control at least 48 dp with a pressed state that changes fill, outline and size, one accent colour a screen plus the
four seat colours, the same back gesture everywhere, and it passes the layout lint at every frame size of `TECH_SPEC`
10.2.

## 11. Feel

| Moment | Screen | Sound | Hand |
|---|---|---|---|
| A primary shot | Muzzle light for 2 frames, the gun kicks back 4 cm, a casing | The gun's layers | A tick on every fourth shot |
| A hit | A spark or splash in the enemy's colour, the enemy flashes white for 2 frames and is pushed | The hit's layer | — |
| A kill | The body comes apart into its parts, goo on the ground for good | The squelch, pitched by size | — |
| An elite's death | 0.06 s hit-stop, a burst of scrap, shake 0.2 | A low thump under the squelch | Short |
| An explosion | A light of 8 m for 0.25 s, shake by distance, scorch for good, smoke that stays 2 s | Crack, body, tail | Medium |
| A Sweep | 3.2's row | The Sweep chord | Long |
| A hero hit | The screen edge in the seat's colour, red when on health | A dull hit; alarm under 30 health | Short |
| A hero down | Grey scale at the edges for that player only | The band drops to drums | Double |

Shake is a setting (100%, 50%, off). Reduce-flashing caps any full-screen brightness change at 10% a frame and turns
hit-stop flashes off (`TECH_SPEC` 10.2's audit checks it).

## 12. Words

Short, dry, in the voice of a company that will not pay you. Work orders have a "clause" line; pay stubs have a
deduction ("Ammunition: billed to employee", "Hazard pay: void, clause 7"). Bosses have job titles. Loading tips are
safety notices. `CONTENT` 11 has the lists; a coder never writes copy.
