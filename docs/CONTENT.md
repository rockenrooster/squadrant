# SQUADRANT — Content matrix

Everything the game contains, one row a thing, with what makes that thing different from its neighbours. The planner
owns this file and the tables built from it (`design/*.json`); a coder builds the **vocabulary** (section 2) and never
adds or changes a row. Numbers are for contract index 1, a weapon at level 1 and Issue rarity, one player.

Totals: 10 worlds, 60 arenas, 50 enemy kinds, 10 supervisors, 10 bosses, 12 affixes, 64 weapons, 16 Illegal traits,
24 mods, 12 gadgets, 10 suits, 24 certifications, 32 power-ups, 16 mutators, 10 mission types, 120 contracts.

## 1. Worlds

| # | World | The place | Light and weather | Ground (four materials) | Hazards | Fauna |
|---|---|---|---|---|---|---|
| 1 | **Verdigris Basin** | A jungle clearing under a broken canopy | Late-afternoon sun in shafts, drifting spores | Damp earth, moss, mud, leaf litter; puddles | Spore pods (shot: a slowing cloud, 4 s); deep mud (−30% speed) | Skitterkind |
| 2 | **Rustwater Flats** | A salt pan full of wrecked machines | White noon sun, heat haze, a dust storm that crosses every 40 s | Cracked salt, rust sand, oil stain, plate steel | The storm (view 10 m while inside); scrap magnets that drag heroes and bullets when their lamp is on | Scrapshells |
| 3 | **Coldharbor** | A frozen fuel depot at dusk | Blue hour, aurora, work lamps, breath and steam | Packed snow, blue ice, frosted concrete, grating | Ice (traction 30%); steam vents (a jet every 6 s: 20 damage, lifts enemies); thin ice that cracks under three steps | Rimefolk |
| 4 | **The Underglow** | Fungal caverns with no sky | Dark; light comes from fungus, guns and lamps | Wet rock, mycelium mat, glow moss, black water | Darkness; puff caps (explode in a chain when lit by fire); glow pools (heal enemies standing in them) | Mycelids |
| 5 | **Tidebreak Rig** | An ocean platform in a storm, at night | Rain, lightning, sweeping searchlights, wet steel | Deck plate, grating over sea, painted helipad, rust | Waves across marked lanes every 15 s (a push and 15 damage); lightning on the tallest thing; open edges (a fall: 30 damage, back at the edge) | Tidefolk |
| 6 | **Slagworks** | A foundry that never shut down | Orange glow from below, black smoke, sparks | Fire brick, slag, steel walkway, molten channel | Lava (60 a second); conveyors (carry everything 3 m/s); crushers on a clock; flame stacks | Cinderkin and rogue plant |
| 7 | **Glasswind Canyon** | A canyon of crystal at sunset | Low red sun split into colours by the crystal, long shadows | Red sand, glass sand, crystal bed, slate | Crystals that bounce beams and bullets; gusts every 20 s that bend shots and push the light things; razor grass | Facets |
| 8 | **Greenfall City** | A megacity the plants took back | Night rain, dead neon that still flickers, headlights | Cracked asphalt, moss-eaten pavement, tram steel, shallow flood | Cars that explode when shot; live signs that fall; flooded streets (−20% speed, shocks carry through them) | The Overgrowth and old security |
| 9 | **The Brood Deep** | Inside the hive | Wet red-amber glow through membrane, heartbeat pulse | Resin, membrane, chitin plate, acid pool | Acid pools (15 a second and corroded); sphincter doors on a rhythm; ceilings that drop eggs | Skitterkind, evolved |
| 10 | **Brightacre Tower** | The client's orbital head office | White marble and gold, blue earthlight through glass, red alarm | Marble, carpet, glass floor, server grille | Laser grids on a pattern; turrets that can be turned by shooting their panel; the Atrium's low gravity; glass that shatters and vents | Corporate Security |

### 1.1 Arenas (six a world)

| World | Arenas, each with the feature that sets it apart |
|---|---|
| 1 | **The Clearing** open oval with puddles · **Root Maze** great roots make lanes · **Twin Pools** two ponds cut it into a figure of eight · **Crash Site** pod wreckage for cover and a trench · **Overhang** a cliff edge along one side · **The Nursery** egg mounds behind narrow mouths |
| 2 | **Salt Pan** wide and bare · **Wreck Row** hulls in corridors · **Crusher Yard** a car crusher on a clock · **Magnet Field** two crane magnets sweeping · **Dune Bowl** ringed by dunes the burrowers love · **Tanker Graveyard** long, for RUSH |
| 3 | **Pump Station** a grid of steam vents · **Frozen Lake** all ice, with thin patches · **Tank Farm** round tanks as pillars · **Loading Dock** containers in rows · **The Pipeline** a long HAUL route · **Whiteout Ridge** a blizzard that comes and goes |
| 4 | **Glow Garden** bright fungus islands in the dark · **The Vein** a winding tunnel · **Spore Cathedral** a vast cave with pillars · **Dripstone** a forest of stalagmites · **Mirror Pool** black water in the middle · **Deep Roots** a web of tether roots |
| 5 | **Main Deck** broad, with crates · **Helipad** round, open to the sea on every side · **Pump Hall** indoors among pipes · **Crane Deck** a load swinging overhead · **The Gangways** platforms joined by narrow bridges · **Storm Deck** waves cross three lanes |
| 6 | **Casting Floor** a grid of molten channels · **Conveyor Hall** belts in both directions · **The Crucible** a ring around a molten pit · **Slag Heaps** hills that block sight · **Rolling Mill** crushers in sequence · **Stack Row** flame stacks along the middle |
| 7 | **Prism Field** standing crystals everywhere · **The Slot** a narrow canyon · **Glass Flats** a mirror floor · **Wind Gap** the gusts are stronger and regular · **Shard Garden** crystal cover that breaks · **Echo Bowl** an amphitheatre that returns beams |
| 8 | **Crossroads** a four-way junction, a quadrant each · **The Plaza** a fountain and statues · **Parking Structure** pillars and cars · **Metro Mouth** long stairs down · **Rooftop Garden** edges all round · **Arcade Row** shop fronts and alleys |
| 9 | **The Throat** a tunnel that squeezes on the pulse · **Egg Hall** clusters on every wall · **Acid Baths** islands in acid · **The Lattice** resin bridges · **Royal Antechamber** round, four doors · **The Larder** hanging cocoons: cover that may hold scrap or teeth |
| 10 | **The Lobby** marble, desks, turrets · **Open Plan** a maze of breakable cubicles · **The Atrium** low gravity in the middle · **Server Farm** racks and laser grids · **Executive Floor** glass walls · **Boardroom** the long table |

## 2. The vocabulary (what the code knows; rows only combine these)

| Kind | Verbs |
|---|---|
| Fire patterns | single, burst(n), auto, spin-up, alternate, fan(n, angle), flat-row(n), charge-release, beam, spray(cone), lob, place, melee-arc, orbit, salvo |
| Projectiles | bullet, slug, pellet, nail(stick, stack), rocket, grenade(bounce, fuse), bomblet-line, mortar(mark, delay), flame, jet, fog, pool, arc(chain n), beam, rail(pierce all), orb(pulse), disc(bounce n), returning, seeker, foam, harpoon(pull), singularity, wall(travelling), strike(delayed line) |
| Statuses | Burn (damage over time; ignites puff caps and oil), Shock (0.3 s stun, jumps), Acid (armour off, +15% damage taken), Frost (slow a stack, frozen at six), Mark (+20% from everyone), Stagger, Pin, Shrunk, Foamed, Gilded |
| Enemy movement | chase, flank, keep-range, orbit, charge, leap, burrow, fly, dive, slide, roll, phase, rooted, pack, guard, shun-light, seek-light, flee |
| Enemy attacks | bite, spit, lob, burst, slam, beam, tether, grab, spawn, hatch, aura, heal, shield, reflect, cloud, trail, split, clone, mark, push, pull, mine |
| Enemy defences | front-armour, curl, parry, invisible, immune-while(moving), linked-regeneration, bubble |
| Hazards | cloud, slow-ground, slick, vent, thin-ice, dark, chain-explosive, heal-pool, wave-lane, lightning, edge, lava, conveyor, crusher, flame-stack, reflector, gust, exploding-prop, falling-prop, flood, acid, rhythm-door, drop-egg, laser-grid, turret, low-gravity, breakable-wall |
| Mission rules | the ten of `GAME_DESIGN` 7 and PAYDAY |

## 3. Enemies

Columns: health · speed in m/s · threat cost · how it moves and attacks · what makes it different · the answer to it.

### 3.1 Verdigris Basin: the Skitterkind

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Skitter** | 30 | 4.6 | 1 | chase, bite 8 | The baseline: comes in dozens from every side | Anything |
| **Spitter** | 60 | 3.0 | 3 | keep-range 10 m, lob 12 and a 1.5 m pool for 2 s | Makes standing still cost | Close the distance, or a long gun |
| **Burster** | 40 | 5.6 | 2 | chase, burst 30 in 3 m after a 0.5 s swell | Killed before it swells, its pop hurts enemies (60) and not you | Shoot it in the crowd |
| **Hopper** | 45 | 4.0 | 3 | leap 8 m onto the hero furthest back or weakest | Ignores your front line | Watch its shadow; dash |
| **Maul** | 900 | 3.2 | 20 | charge 14 m along a white line after 0.9 s; slam 4 m | Half damage from the front | Side-step the charge, shoot the back |

### 3.2 Rustwater Flats: the Scrapshells

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Scrapback** | 90 | 3.4 | 4 | chase, bite 12, front-armour | Its junk shield stops bullets outright (the table says 0.4 of a bullet for now: `enemies.json`) | Flank it, explosives, anything that pierces |
| **Dustdevil** | 35 | 7.0 | 2 | orbit at 6 m, then darts in for 10 | Never where you aimed (6.4 and 7 in the table while it can only chase) | Wide guns, or wait for the dart |
| **Magnetick** | 150 | 2.6 | 5 | keep-range, pull: drags a hero 3 m/s and bends bullets to itself | A living bullet sponge that ruins your aim at others | Kill it first; beams and flame ignore it |
| **Sandjaw** | 110 | 5.0 | 5 | burrow, surfaces under a hero after a 1 s ring, bite 25 | Untouchable below; stuck above for 2 s | Move off the ring, punish the 2 s |
| **Junkhurler** | 140 | 0 | 6 | rooted beyond 18 m, lobs wreckage: 30 in a 3 m red circle | Artillery from off screen | Go and get it |

### 3.3 Coldharbor: the Rimefolk

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Rimeling** | 30 | 4.4 | 1 | chase, bite 6 and a Frost stack on you (−8% speed, five at most) | A swarm that slows you into the next one | Keep them off; fire melts your stacks |
| **Shardback** | 120 | 3.0 | 5 | chase, curl: reflects bullets for 1.5 s when shot, then open for 3 s | Shooting first is the mistake | Wait for the uncurl, or do not use bullets |
| **Sledder** | 70 | 12 | 4 | slide 16 m along a white line, two bounces | Turns ice into a bowling lane | Step off the line; it is helpless at rest |
| **Ventworm** | 100 | — | 5 | burrow between steam vents; three icicles 10 each, then gone | Only exists at vents, for 2 s | Learn the vents; pre-aim |
| **Frostmother** | 600 | 1.8 | 14 | chase, spawn three Rimelings every 4 s from three back sacs | Each sac shot off stops a third of the brood | Sacs first |

### 3.4 The Underglow: the Mycelids

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Sporeling** | 25 | 4.2 | 1 | chase, bite 7; dies into a 3 m cloud for 4 s | Inside its cloud your view shrinks to 5 m | Kill them at range, not at your feet |
| **Lantern** | 50 | 2.0 | 3 | fly, aura: heroes in its 8 m light take +25% | The only light in the room is against you; its death flash stuns light-shunners 2 s | Decide when to pop it |
| **Rootling** | 80 | 0 | 4 | rooted, tether to Rootlings within 10 m: 30 a second across the line | Regrows fully unless its linked partners die within 3 s | Kill the set together |
| **Shambler** | 800 | 2.2 | 16 | chase, slam 4 m; every 6 s raises four dead Sporelings | Turns your kills back on | Burn the bodies, or kill it first |
| **Glowmoth** | 12 | 8.0 | 0.5 | fly in sixes, dive at whoever fired last | Punishes the loudest gun | Stop firing a beat; a fan clears them |

### 3.5 Tidebreak Rig: the Tidefolk

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Deckcrab** | 70 | 4.0 | 3 | flank sideways, bite 14; raises its claws when aimed at for 1 s, then lunges | Blocks the one who is looking at it | Look away and back; a second player |
| **Arc Eel** | 60 | 4.8 | 3 | in pairs, tether: 40 a second across the line between them | They sweep the line through you; one dead, the other frenzies | Kill both together, or jump the line with a dash |
| **Inker** | 55 | 3.2 | 3 | keep-range, spit: ink on a third of your screen for 3 s, a slick on the deck for 5 | Attacks the player, not the hero | Dodge the glob; it flies slowly |
| **Gullwing** | 60 | 14 | 4 | fly off screen, dive along a white line dropping three bombs 20 each | Can be shot only in its 1.5 s dive and climb | Shoot down the line |
| **Barnacle** | 90 | 0 | 2 | mine: grows three stages in 12 s; grown, fires a ring of shrapnel when a hero is within 5 m | Harmless if killed early, a trap if left | Clear them while they are small |

### 3.6 Slagworks: the Cinderkin and rogue plant

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Cinder** | 35 | 6.0 | 2 | chase, bite 9, trail: 2 s of flame behind it | Draws burning lines across your floor | Kill it far away |
| **Slagger** | 200 | 2.4 | 7 | chase, bite 15, split: two of 80, each into two of 25 | One enemy is seven | Explosives at the moment it splits |
| **Bellows** | 130 | 3.0 | 5 | keep-range 8 m, push 5 m in a cone, then pull | Moves you into the lava | Stand with a wall behind you, not a channel |
| **Fixer** | 45 | 5.0 | 4 | fly, heal 40 a second on the most hurt enemy, flee from heroes | Undoes your damage from behind the crowd | It is always the first target |
| **Ladler** | 160 | 1.6 | 6 | keep-range, lob: a 3 m lava pool for 8 s, three at a time | Takes the floor away piece by piece | Kill it before the third pool |

### 3.7 Glasswind Canyon: the Facets

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Shardling** | 15 | 6.0 | 1 | chase, bite 20; shatters: 10 to everything within 2 m | Hits hardest, dies easiest, hurts its own | Pop one in the pack |
| **Prism** | 100 | 2.0 | 5 | fly, reflect from its front face (turns 60° a second): bullets come back as a fan of three | Your gun is its gun | Go round it; flame, arcs and blasts are not reflected |
| **Mirage** | 80 | 3.6 | 5 | clone: two copies that die in one hit; the real one glints before a volley of five shards 8 each | You must find it | Watch for the glint; a fan finds it fast |
| **Lancer** | 70 | 2.8 | 5 | keep-range 16 m, beam 40 along a white line that tracks, then locks 0.3 s before it fires | A sniper you can see thinking | Dash in the lock |
| **Geode** | 300 | 12 | 8 | roll at a hero, immune-while rolling; after three rolls cracks open for 3 s | A boulder with a weak moment | Make it hit a wall; unload on the core |

### 3.8 Greenfall City: the Overgrowth and old security

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Creeper** | 60 | 0 | 3 | rooted, rises from cracks, grab: roots a hero 2 s | Stops you where the horde is going | A dash breaks it; a team-mate shoots the vine |
| **Stalker** | 70 | 5.2 | 5 | phase, invisible but for a shimmer, within 4 m, or in light; backstab 30 | You hear it before you see it | Light, flame, and anything that splashes |
| **Hound** | 40 (alpha 90) | 6.4 | 2 (4) | pack of four, flank from two sides; the alpha's howl is +50% speed | Kill the alpha and the rest hesitate 2 s | Find the alpha (the collar light) |
| **Riotbot** | 110 | 2.6 | 5 | in lines of three, shield (200, front), baton stun 0.8 s | A walking wall | From behind, or break the middle one and the line gaps |
| **Podmortar** | 120 | 0 | 6 | rooted, lob a seed that sprouts a Creeper where it lands | Its shots can be shot out of the air | Shoot the seeds; then walk over and end it |

### 3.9 The Brood Deep: the Skitterkind, evolved

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Hatchling** | 10 | 5.0 | 1 | chase, bite 4 | The brood the others hatch and drop: world 9's Skitter, at the deep's own numbers | Sweep them; break the clusters before they hatch |
| **Bladeguard** | 140 | 4.8 | 6 | chase, parry: deflects bullets 0.6 s after the first hit of a burst, then lunges 6 m for 22 | Punishes holding the trigger | Fire, stop, fire; or do not use bullets |
| **Egg Cluster** | 60 | 0 | 3 | hatch: six Skitters after 8 s, pulsing faster as it nears | A clock on the wall | Break it before the last pulse |
| **Reaver** | 90 | 4.4 | 4 | chase, bite 14, trail: acid for 6 s; dies into a 4 m pool | The floor it crosses is lost for a while | Kill it where you will not need to stand |
| **Carrier** | 350 | 2.4 | 12 | fly, drops four Skitters behind the squad every 5 s | Shot down, it crashes for 80 in 3 m on anything | Bring it down on its friends |
| **Royal Guard** | 1000 | 3.0 | 18 | guard within 6 m of its ward, blocks shots with its body, slam | Never leaves what it protects | Pull the ward's attention elsewhere, or go through it |

### 3.10 Brightacre Tower: Corporate Security

| Enemy | Health | Speed | Cost | Moves, attacks | Different because | Answer |
|---|---|---|---|---|---|---|
| **Intern** | 10 | 7.0 | 0.4 | fly in twelves, shock touch 5 | A cloud more than a creature | Fans, flame, arcs |
| **Auditor** | 80 | — | 6 | mark a hero (+30% damage taken 5 s), beam 45, then phase to a new perch | Never where you last saw it | Break line of sight when tagged |
| **Middle Manager** | 120 | 4.0 | 6 | flee behind others, aura 7 m: +40% speed and +25% damage to the rest | Makes every other enemy worse and does nothing itself | Always the first target |
| **Legal** | 100 | 2.2 | 6 | bubble 5 m (400): nothing fired from outside gets in | You must walk into the crowd to shoot it | Step inside, or break the bubble with shock |
| **HR Mech** | 1400 | 2.0 | 22 | grab: holds a hero 3 s at 20 a second, then throws; missiles | Takes a player out of the fight | 150 damage to the arm frees them |

### 3.11 Supervisors and bosses

A **supervisor** is a world's named elite (contract 11): a giant of one kind with two fixed affixes and a retinue.

| World | Supervisor | Is | Affixes |
|---|---|---|---|
| 1 | **Mauler Prime**, Site Supervisor | Maul | Giant, Commanding |
| 2 | **The Repo Man** | Sandjaw | Giant, Swift |
| 3 | **Nanny Frost** | Frostmother | Giant, Shielded |
| 4 | **Old Shambles** | Shambler | Giant, Regenerating |
| 5 | **The Harbourmaster** | Deckcrab | Giant, Armoured |
| 6 | **Shift Boss** | Slagger (splits four ways, three times) | Giant, Volatile |
| 7 | **The Gem** | Geode | Giant, Splitting |
| 8 | **Alpha** | Hound, with three packs | Giant, Frenzied |
| 9 | **The Nurse** | Carrier | Giant, Vampiric |
| 10 | **Vice President of People** | HR Mech | Giant, Phasing |

| World | Boss, title | What it is | Its arena's rule | How it is beaten |
|---|---|---|---|---|
| 1 | **Goremaw**, Regional Apex Predator | A burrowing maw the size of the pod | It surfaces under red circles; soft ground everywhere | A missed lunge leaves it stuck 3 s with its mouth open. Phase 2 charges in lanes; phase 3 its wounds drop Skitters |
| 2 | **The Hoarder**, Senior Asset Manager | A hermit thing in a shipping container | Junk piles around the arena | Break the container; exposed, it runs for a new shell: destroy the piles first |
| 3 | **Permafrost**, Head of Cold Storage | An ice colossus | It freezes lanes of floor into slides | An armour plate a quadrant; the core shows behind a broken plate |
| 4 | **The Mother Cap**, Chief Growth Officer | A rooted giant mushroom in the dark | Spore rain, four root nodes, one a quadrant | Kill the four nodes inside one window (a Sweep) to stun it and open the gills |
| 5 | **Undertow**, Offshore Accounts | Something under the rig | Six tentacles through the deck, waves across it | Three tentacles down brings the head up for 6 s |
| 6 | **The Foreman**, Plant Operations | A crane mech on a rail round the arena | Molten ladles dropped, a magnet that grabs | Shoot its ladle while it is overhead and it pours on itself |
| 7 | **Facet**, Director of Optics | A crystal that fires one endless beam | Mirror pillars that bounce the beam | Shoot the pillars round until the beam finds Facet |
| 8 | **Topiary**, Head of Landscaping | A plant the size of an office block | Vine lanes, seed mortars | Cut three vine arms and the heart bulb opens |
| 9 | **The Queen-Regent**, Acting Monarch | The hive's queen and her guards | Four chambers, one a quadrant; she moves between them laying clusters | She can be hurt only while her guards in that chamber are dead |
| 10 | **The Board**, Brightacre Holdings | Four directors in armoured pods round the table, then the Chairman's escape craft | A pod a quadrant | A pod is open only while its quadrant is lit: the Sweep kills the Board. Then the craft, **Executive Decision**, which uses every hazard of the tower |

### 3.12 Elite affixes

| Affix | Does | Answer |
|---|---|---|
| Armoured | Half damage from the front | Flank, Acid |
| Volatile | Explodes 4 m on death | Kill it at range, or among its own |
| Swift | +50% speed; side-steps when aimed at for 1 s | Wide guns |
| Regenerating | 3% a second after 3 s unhurt | Do not let go |
| Splitting | Dies into three ordinary ones | Save a blast |
| Shielded | A bubble worth 30% of its health that returns | Shock strips it |
| Magnetic | Bends bullets and drags scrap to itself | Beams, flame, blasts |
| Frenzied | Attacks twice as fast under half health | Finish it fast |
| Vampiric | Heals by the damage it does; heals its neighbours | Do not get hit; isolate it |
| Giant | 1.6 times the size, twice the health, cannot be pushed, gains a slam | Space |
| Phasing | Blinks 5 m every 4 s | Area weapons |
| Commanding | Ordinary enemies within 8 m: +30% speed and damage | It first |

## 4. Weapons

Slot P = primary (unlimited), H = heavy (ammunition in brackets). The last column is the trait an Illegal copy gains
(section 4.10).

### 4.1 Autos (9)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Timecard** | P | auto, 8 a second × 13 | The starter rifle: no heat, no surprises | Bonus |
| **Nine-to-Five** | P | burst of 3, three bursts a second × 12 | Tight and accurate at any range | Double-Entry |
| **Rivet Rifle** | P | auto, 5 a second × 22 slugs | Each slug shoves a small enemy back half a metre | Kickback |
| **Paper Jam** | P | auto, 14 a second × 7, 8° spread, 12 m | A close-range hose; overheats | Overclocked |
| **Twin Stamps** | P | alternate, 7 a second × 14 | 20% faster while you are moving | Backdated |
| **Staple Gun** | P | auto, 10 a second × 9 nails | Nails stick; the fifth in one enemy bursts for 40 | Severance |
| **Red Tape** | P | auto, 6 a second × 14 | Every hit Marks for 3 s: the whole squad hits it harder | Whistleblower |
| **The Accountant** | H (600) | spin-up 0.8 s to 30 a second × 11 | The minigun: slows you 20% and empties rooms | Overpaid |
| **Overhead** | H (120) | auto, 6 a second × 45, each a 1.2 m blast | A four-barrel cannon; every round explodes | Unlicensed |

### 4.2 Scatters (7)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Paper Shredder** | P | fan of 8 × 9 over 22°, 1.6 a second | The plain shotgun | Kickback |
| **Open Door Policy** | P | fan of 5 × 20 over 8°, one a second | Throws what it hits 3 m; opens breakable walls | Loophole |
| **Double Booking** | P | two shots of 10 × 10 back to back, then 0.9 s | All its damage in a blink | Double-Entry |
| **Confetti Cannon** | P | auto fan of 5 × 7 over 30°, 4 a second | Pellets bounce once | Liability |
| **Wide Net** | P | flat-row of 7 × 12, 2 a second | A wall of pellets side by side, not a cone | Loophole |
| **Bulk Order** | H (40) | fan of 12 × 12, 3 a second | Four barrels and a drum | Overpaid |
| **Clearance Sale** | H (24) | a shell that bursts at 8 m into 20 shards × 8 over 5 m | The crowd behind the front row | Unlicensed |

### 4.3 Launchers (8)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Thumper** | P | lob, 1.5 a second × 55, 2.2 m, one bounce | The only launcher with endless rounds | Severance |
| **Sticky Note** | P | 2 a second, sticks, 40 in 2 m after 1 s or at three stuck | You choose where the blast will be | Bonus |
| **Final Notice** | H (16) | rocket × 180, 3.5 m, 1.2 a second | The plain rocket | Kickback |
| **Pink Slip** | H (12) | salvo of four seekers × 60, 2 m | Finds its own targets | Double-Entry |
| **Golden Parachute** | H (8) | mortar: mark a spot to 14 m, 320 in 5 m after 0.8 s | Over walls and crowds | Golden |
| **Carpet Sample** | H (10) | bomblet-line: six × 70 along the aim | Clears a lane, not a spot | Overpaid |
| **Exit Strategy** | H (10) | rocket × 220, 4 m; throws you 3 m backwards | A dodge with a blast on the end | Backdated |
| **Hostile Takeover** | H (4) | one orb crawling at 6 m/s: 80 a second within 3 m, then 500 | The slowest shot and the largest | Unlicensed |

### 4.4 Burners (7)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Leaf Blower** | P | spray, 9 m, 24°: 90 a second and Burn | The flamethrower | Off-the-Books |
| **Pressure Washer** | P | jet, 14 m: 70 a second and Acid; pushes the small | Strips armour for the squad | Loophole |
| **Freezer Burn** | P | fog, 8 m: 50 a second and Frost; six stacks freeze 1.5 s | Stops a charge dead | Hazard Pay |
| **Fumigator** | P | puffs that hang 3 s, 35 a second each | Builds a wall of cloud to stand behind | Team Player |
| **Weld Torch** | P | jet, 4 m: 220 a second, ignores armour | The shortest reach, the highest damage | Overclocked |
| **Space Heater** | H (14) | lob: a 4 m burning pool, 40 a second for 6 s | Denies ground | Severance |
| **Slash and Burn** | H (6) | wall of fire 8 m wide that walks 14 m | One shot, one lane | Unlicensed |

### 4.5 Arcs (8)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Jumper Cables** | P | arc to the nearest in a 10 m cone, chains 3: 75 a second shared | Needs no aim | Liability |
| **Arc Welder** | P | beam, 16 m: 95 a second, +50% after 2 s on one target | The boss gun | Overclocked |
| **Surge Protector** | P | orbs at 8 m/s, 1.5 a second: 32 a second to all within 3 m for 2.5 s | Slow damage that keeps walking | Double-Entry |
| **Static Cling** | P | charges while silent (five at most); each shot a fork × 30 a charge | Rewards not firing | Backdated |
| **Tripwire** | P | place: two anchors, a line between them 60 a second for 4 s, three lines | You draw the trap | Loophole |
| **Circuit Breaker** | H (10) | bolt × 150; everything within 6 m stunned 2 s | The panic button | Whistleblower |
| **Power Lunch** | H (6) | a 5 m storm where you aim, 200 a second for 3 s | A place nothing survives | Overpaid |
| **Blackout** | H (8) | cone pulse × 100: shields, bubbles, auras and shots in the air gone for 4 s | Turns special enemies ordinary | Kickback |

### 4.6 Longs (6)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Exit Interview** | P | rail × 150, 0.9 a second, 30 m, through everything | Line them up | Bonus |
| **Performance Review** | P | single × 45, 3 a second; double against elites and the Marked | The elite hunter | Whistleblower |
| **Fine Print** | P | auto needles, 6 a second × 10; ten stuck burst for 150 | Slow to start, then it pays | Double-Entry |
| **Long Weekend** | P | charge-release up to 1.2 s: 40 to 260; skewers up to three | A bolt that pins them to each other | Kickback |
| **Bottom Line** | H (8) | charge 1 s, then a 1 m wide beam × 600 through everything | The whole lane | Severance |
| **Audit** | H (5) | strike: paint a line; 1 s later twelve hits × 60 along it | An air strike you draw | Golden |

### 4.7 Tools (6)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Jackhammer** | P | melee-arc 3 m, 5 a second × 30, Stagger | You take 30% less while it runs | Kickback |
| **Chain of Command** | P | melee-arc 2.5 m, 260 a second | A chainsaw: +10% speed revving, 2 health a kill | Embezzler |
| **Wrecking Ball** | P | orbit at 4 m, spin-up: 120 a hit and a shove | Protects every side at once | Overclocked |
| **Team Builder** | P | slam 4 m × 140, one a second, 0.6 s stun | A sledgehammer for the middle of the crowd | Team Player |
| **Hole Punch** | P | a 5 m lunge that hits everything passed × 120, 1.2 a second | The weapon is the dodge | Backdated |
| **Belt Sander** | P | melee-arc 2 m, 150 a second; blocks shots from the front 120° | A shield that bites | Hazard Pay |

### 4.8 Oddjobs (8)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Downsizer** | P | beam; 1.5 s on one enemy makes it Shrunk: half size, half damage, dies to a dash | Makes big problems small | Team Player |
| **Boomerang Budget** | P | two returning discs to 12 m, 45 a pass | Hits going and coming | Liability |
| **Swarm Intelligence** | P | three seekers a second × 20 | Each picks its own target | Double-Entry |
| **Bubble Wrap** | P | foam: the small stuck 3 s, the big slowed; a popped bubble is 60 in 2 m | Set them up, knock them down | Severance |
| **Lost and Found** | P | harpoon × 60: pulls the small to you, you to the big | Movement and murder | Kickback |
| **Pinball Clause** | P | orbs × 25 that bounce six times between enemies and walls | Loves a corridor | Liability |
| **Water Cooler** | H (6) | singularity: pulls within 7 m for 2.5 s, then 250 | Gathers them for a team-mate | Unlicensed |
| **Golden Handshake** | H (6) | Gilded: an enemy up to an elite becomes a gold statue that bursts for 150 in 3 m and five times its scrap | The pay rise | Golden |

### 4.9 Sidearms (5)

| Weapon | Slot | Fires | Different because | Illegal |
|---|---|---|---|---|
| **Stapler** | P | single, 4 a second × 16 | The starter pistol | Bonus |
| **Letter Opener** | P | knives, 3 a second × 28, through one; +50% from behind | Quiet: does not draw Glowmoths or wake nests | Loophole |
| **Flare for the Dramatic** | P | flare × 20, Burn, lights 6 m for 6 s | A lamp in BLACKOUT; light-seekers go to the flare | Whistleblower |
| **Coffee Break** | P | darts, 5 a second: 8 health to a team-mate, 12 and a slow to an enemy | The only gun that heals | Team Player |
| **Petty Cash** | P | auto coins, 5 a second × 10; +1% damage for each 100 scrap earned this contract, to double | Gets rich, gets dangerous | Golden |

### 4.10 Illegal traits (16)

| Trait | Does |
|---|---|
| Bonus | 15% of hits do double |
| Double-Entry | Every fourth shot fires twice |
| Kickback | Three times the shove, and a Stagger |
| Overclocked | Rate climbs 5% a second of holding the trigger, to +50% |
| Backdated | A dash makes the next 1.5 s of fire do +40% |
| Severance | A kill splashes 30% of the hit to enemies within 2 m |
| Whistleblower | Hits Mark for 3 s |
| Overpaid | A kill gives back heat or 2% of a heavy's ammunition |
| Unlicensed | Kills explode for 40 in 2 m |
| Loophole | Pierces two more |
| Liability | Shots jump once to a second enemy within 4 m |
| Off-the-Books | No heat |
| Hazard Pay | +1% damage for each 1% of health you are missing |
| Team Player | Team-mates within 6 m fire 10% faster while you fire |
| Embezzler | A kill is +3 shield |
| Golden | Kills drop 30% more scrap |

## 5. Mods (24)

| Group | Mods |
|---|---|
| Element | **Incendiary** (Burn) · **Live Rounds** (Shock, one jump) · **Corrosive** (Acid) · **Chilled** (Frost) |
| Ballistic | **Ricochet** (one bounce) · **Piercing** (one more) · **Split** (two at 60% after 6 m) · **Homing** (bends 15°) · **Hollow Point** (+25% to the unarmoured) · **Armour-Piercing** (half of armour ignored) · **Long Barrel** (+30% range and speed) · **Wide Choke** (+25% spread, +20% damage) |
| On a kill | **Chain Reaction** (30 in 1.5 m) · **Scavenger** (+15% scrap) · **Leech** (+1 shield) · **Adrenaline** (+2% rate for 4 s, ten stacks) |
| Stance | **Momentum** (+20% moving) · **Entrenched** (+25% after 1 s still) · **Quick Swap** (the first shot after a swap doubles) · **Overcharge** (every fifth shot × 2.5) |
| Handling | **Heat Sink** (−30% heat) · **Extended Mag** (+40% heavy ammunition) · **Featherweight** (+6% run speed) · **Tracer** (hits Mark for 1 s) |

## 6. Gadgets, suits, certifications

**Gadgets (12)**, cooldown in seconds:

| Gadget | Cd | Does |
|---|---|---|
| Frag Grenade | 8 | 120 in 4 m after one bounce |
| Sticky Charge | 10 | Sticks to what it hits, 200 in 3 m after 1.5 s |
| Bait Canister | 16 | Enemies within 10 m gather on it for 4 s; then 100 in 4 m |
| Sentry Gun | 20 | A turret for 12 s: your primary at 60% |
| Shock Mines | 14 | Three mines: 80 and a 1.5 s stun |
| Foam Wall | 15 | A 5 m barrier for 6 s; shots pass out |
| Med Station | 22 | A 4 m ring for 6 s: 10 health a second |
| Ammo Drop | 25 | Heavy ammunition for every hero, a third of a load |
| Flashbang Flare | 12 | 2.5 s stun in 6 m and 8 s of light |
| Tether Stakes | 14 | Two stakes, an electric line between them for 8 s, 50 a second |
| Orbital Ping | 18 | Mark a spot: 400 in 5 m after 1.5 s |
| Spring Plate | 9 | A pad for 10 s: throws a hero 10 m where they aim; throws enemies up, stunned 1 s |

**Suits (10):**

| Suit | Health / shield / speed | Rule |
|---|---|---|
| Standard Issue | 100 / 50 / 100% | — |
| Hi-Vis | 100 / 70 / 100% | Enemies choose you first |
| Ballistic Apron | 140 / 50 / 92% | — |
| Running Late | 80 / 50 / 115% | Three dash charges |
| Lead Lined | 100 / 50 / 100% | No Burn, Frost, Acid or Shock on you; shield returns after 6 s, not 4 |
| Reflective Vest | 100 / 40 / 100% | 30% of projectile damage goes back to the shooter |
| Insulated | 100 / 60 / 100% | A broken shield bursts: 60 in 4 m and Shock |
| Hazmat | 110 / 50 / 100% | Clouds, pools and ink do nothing; health packs +50% |
| Exo Frame | 110 / 50 / 96% | Carrying costs nothing; heavies do not slow you; tools +25% |
| Golden Tie | 100 / 25 / 100% | +25% scrap |

**Certifications (24):** First Aid (packs +50%) · Forklift (heavy ammunition +30%) · Night Shift (a wider light cone,
+15% damage in the dark) · Overtime Pay (Overtime fills 20% faster) · Union Rep (you revive 30% faster, the revived
get a full shield) · Safety First (the first killing blow a contract leaves you at 1 with 2 s safe) · Time and a Half
(the multiplier falls half as fast) · Quick Hands (instant swap, gadgets −15%) · Steel Toes (your dash does 40 and
shoves) · Ladder Safety (mud, ice, slicks and flood do not slow you) · Fire Warden (no Burn on you, yours +20%) ·
Electrician (Shock jumps once more) · Chemist (your pools last twice as long) · Refrigeration (the frozen shatter for
60 in 2 m) · Demolition Licence (blasts 15% wider) · Marksman (+20% beyond 12 m) · Close Quarters (+20% within 5 m) ·
Scrapper (scrap comes from twice as far, +10%) · Second Wind (one more insurance claim alone; in co-op you crawl twice
as fast and bleed 10 s longer) · Team Lead (team-mates within 6 m +8% damage) · Lone Wolf (+15% with nobody within 10 m)
· Sweeper (quadrants you light last 8 s) · Hazard Trained (hazards do half) · Collector (power-ups last 25% longer).

## 7. Power-ups (32)

Dropped by elites, crates and the director's breathers; the squad's (`GAME_DESIGN` 8). 10 s unless said.

| Group | Power-ups |
|---|---|
| Guns | **Double Time** (rate × 2) · **Big Iron** (damage × 2) · **Scatterbrain** (every shot a fan of three) · **Hot Lead** (all shots Burn) · **Live Current** (all shots chain) · **Acid Wash** (all shots corrode) · **Deep Freeze** (all shots Frost) · **Pierce Order** (all shots pierce) · **Ricochet Memo** (all shots bounce twice) · **Seeker** (all shots home) · **Giant Rounds** (twice the size, +50%, shove) · **Bottomless** (heavies cost nothing) |
| Body | **Bubble** (absorbs 300, 8 s) · **Coffee** (+40% speed, dash returns at once) · **Thorns** (attackers take triple back) · **Ghost** (unseen and unblocked, 6 s) · **Medkit** (60 health, now) · **Rebar** (−60% damage taken) · **Giant** (1.6 times the size, small enemies die underfoot, 8 s) |
| Squad | **Nuke** (everything ordinary on screen dies; elites lose half) · **Time Clock** (enemies at 35% speed, 6 s) · **Magnet** (all scrap flies in, doubled) · **Turret Drop** (a sentry a hero, 12 s) · **Air Support** (a strafing run on the densest crowd every 2 s) · **Decoy Squad** (four holograms draw the horde, 8 s) · **Shockwave** (a 3 s stun, now) · **Minefield** (ten mines round each hero) · **Drone Buddy** (a gun drone orbits each hero, 15 s) · **Gold Rush** (triple scrap) · **Sweep Assist** (lit quadrants do not drain) · **Overtime Now** (every meter full) · **Mystery Box** (two of the above) |

## 8. Mutators (16)

| Mutator | Rule |
|---|---|
| Short Staffed | Half the enemies, each worth two |
| Pest Season | Twice the small ones, at half health |
| Big Game | No small ones: brutes and elites only |
| Hostile Workplace | Every enemy has an affix |
| Micromanagement | Elites arrive with four linked guards and cannot be hurt while a guard lives |
| Volatile Stock | Everything explodes when it dies, and it hurts its own |
| Glass Ceiling | Damage × 2.5, both ways |
| Budget Cuts | No heavy ammunition; primaries +25% |
| Casual Friday | Sidearms and tools only; pay × 2 |
| Open Bar | Power-ups twice as often; enemies 25% faster |
| Night Audit | Dark, as BLACKOUT, whatever the mission |
| Fog of Work | View 9 m |
| Low Gravity | Shoves × 3, dashes 10 m, bodies fly |
| Buddy System | +40% damage within 6 m of a team-mate (alone: of the pod) |
| Rush Hour | The contract must end inside 0.7 of par; pay × 1.5 |
| Performance Bonus | The Sweep window is 4 s, its payoff doubled |

## 9. The campaign: 120 contracts

SW Sweep · HO Hold · HA Haul · HU Hunt · NE Nest · SA Salvage · BL Blackout · RU Rush · LC Last Call · PD Payday ·
SV the supervisor · BO the boss. A bold column is a spike (`GAME_DESIGN` 9).

| World | 1 | 2 | 3 | 4 | **5** | 6 | 7 | 8 | **9** | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 Verdigris Basin | SW | HO | SW | NE | **SA** | PD | HA | HU | **SW** | LC | SV | BO |
| 2 Rustwater Flats | SW | RU | HO | HU | **SA** | PD | NE | HA | **RU** | LC | SV | BO |
| 3 Coldharbor | HA | SW | HO | RU | **NE** | PD | SA | HU | **HO** | LC | SV | BO |
| 4 The Underglow | BL | SW | NE | BL | **HO** | PD | HU | SA | **BL** | LC | SV | BO |
| 5 Tidebreak Rig | HO | SW | SA | RU | **HU** | PD | HA | NE | **LC** | HO | SV | BO |
| 6 Slagworks | RU | HO | SA | SW | **HA** | PD | NE | HU | **RU** | LC | SV | BO |
| 7 Glasswind Canyon | HU | SW | BL | HO | **RU** | PD | SA | NE | **HA** | LC | SV | BO |
| 8 Greenfall City | SW | HA | HU | BL | **SA** | PD | RU | HO | **NE** | LC | SV | BO |
| 9 The Brood Deep | NE | SW | HO | NE | **BL** | PD | HU | RU | **SA** | LC | SV | BO |
| 10 Brightacre Tower | SW | HO | RU | SA | **HU** | PD | BL | HA | **NE** | LC | SV | BO |

A world's first four contracts bring in its five enemy kinds one or two at a time (world 1's first, 1.1, shows all
five once as the opening act; 1.2 to 1.4 then teach them); from the second world on, the
director's mix also draws up to 30% of its budget from earlier worlds' kinds that suit the mission. Arenas: each of a
world's six is used twice in its twelve contracts, never for the same mission type, with a different time of day or
weather the second time. Each contract's beats are data (`design/contracts.json`), written by the planner in P7 and P8
and proven by the bake.

## 10. Rank (1 to 50)

| Rank | Opens |
|---|---|
| 1 | Brick, Volt, Ember, Boomer; Frag Grenade, Sentry Gun, Med Station; Standard Issue; First Aid, Forklift, Scrapper, Close Quarters |
| 2 to 5 | Shock Mines (3), Hi-Vis (4), OVERTIME mode and Sticky Charge (5); a certification at each even rank from here to 40 |
| 6 | **Patch** |
| 7 to 13 | Ballistic Apron (7), Bait Canister and the DAILY CONTRACT (8), Foam Wall (10), Running Late (11), Ammo Drop (12) |
| 14 | **Dozer** |
| 15 to 21 | Lead Lined (15), Flashbang Flare (16), **the second certification slot (18)**, Reflective Vest (19), Tether Stakes (20) |
| 22 | **Spook** |
| 23 to 29 | Insulated (23), Orbital Ping (24), Hazmat (27), Spring Plate (28) |
| 30 | **Lucky** |
| 31 to 50 | Exo Frame (31), Golden Tie (35); from 40, each rank is a Part and a paint job for the suit |

Hazard rank opens on a world when its boss is beaten on Standard; Hellpay when beaten on Hazard.

## 11. Words

**Clauses** (one a work order): "Clause 3: fauna is the contractor's problem." · "Clause 7: hazard pay is void if the
hazard is survived." · "Clause 9: the client is not liable for the client." · "Clause 12: ammunition is billed at
cost. Our cost." · "Clause 14: 'cleared' means cleared." · "Clause 16: the site is as described. The description may vary." · "Clause 19: remains found on site become site property." ·
"Clause 21: do not read clause 22." · "Clause 27: supervisors are fauna. Fauna are not supervisors. Usually." · "Clause 30: overtime is mandatory and unpaid, except where it is neither." ·
"Clause 41: the pod leaves on time. You may not." · "Clause 50: thank you for choosing to have been chosen."

**Deductions** (one or two a pay stub, never more than 3% of pay): Ammunition, billed to employee · Pod fuel
surcharge · Uniform cleaning (biological) · Noise complaint · Unscheduled demolition · Team-building levy · Late fee
(you were on time) · Wellness programme · Breakage: one planet, minor · Insurance excess · Stapler, missing ·
Administrative sorrow.

**Safety notices** (loading tips): "Lift with your legs. Shoot with your arms." · "A quadrant left dark is a quadrant
left alive." · "Four corners, four colours. Pick one and hold it." · "If it glows, it explodes or it pays. Shoot it
either way." · "The red shape on the floor is not a suggestion." · "Dash through them, not away from them." · "Your
heavy is not a retirement plan. Spend it." · "Revive first. Gloat second." · "The pod does not wait. Neither does the
invoice." · "Report all injuries to someone who cares."
