# koma: bridge and bone 駒

Bench specification for the programmer. Player text is in `koma.json`. Units here are millimetres, seconds, newtons and degrees unless a line says otherwise; the core works in metres.

Marks: **S** on a page we opened, or a search snippet where the source list says so. **C** calculated, sum shown. **E** our own estimate, not published anywhere we could find.
No working luthier has checked this. The cutting speeds are all E, tuned so that a careful hand succeeds and a careless one fails for the real reason.

## 1. Where it sits in the build

The job is split by the glue. Five tools, two visits.

| Visit | Tools | When | Gate |
|---|---|---|---|
| A, off the guitar | `trench` 彫, `wings` 翼 | before `seat` | neck angle checked |
| B, on the guitar | `ream` 錐, `bonefit` 骨, `tuner` 留 | after `glue`, before `wind` | `ream` needs `glued` and `cured() >= .95` (24 h gives .975). `bonefit` can start any time after `trench`. `tuner` needs the finish to be hard |

Why drill twice. The bridge is drilled on the bench, upright, into scrap. After gluing, those holes guide the same drill through the top and plate. Frank Ford drills his new bridge to 3/16 in first and reams after gluing (S `kmake`). On another job he glued a bridge with no holes and drilled everything in place (S `kdrill`). A beginner with a hand drill needs the guide, so we take the first way. It is also what `data/process.json` already says.

Where makers disagree on the slot: Ford and StewMac cut the saddle slot after the bridge is on the guitar, so that it can go exactly where the tuning wants it (S `kmake`, S snippet `kplunge`). The project cuts it first and then places the whole bridge from the nut by its slot. That is safe with a pinned bridge and a 3.2 mm bone, needs no router on a finished top, and the `seat` bench depends on it. Keep it.

**Still done for the player** (say so in the tray): planing the blank from 12.7 to 9.4 mm and truing its front edge; sawing the back outline 1 mm outside the line; sawing the bone blanks to rough size. Everything else is by hand. If there is time to remove one, reuse the `wings` law on the front edge.

## 2. Shared hand model

One pointer or stick `(u, v)`, one `press` 0 to 1 (trigger; with a mouse, the tray slider, as "Cut" works on the neck bench). `lean` is -1 to 1, from where on the work the hand rests, as in `Setup::sand`. Same input, same result: use the seeded generator only for the starting faults listed below. Every law is in small steps so a fast hand and a slow one cut the same.

Drawing data (C, from `blender/guitar.py`). x runs across the guitar, treble positive. Distances back are from the front edge of the bridge.

| Thing | Value | Sum |
|---|---|---|
| Front edge to slot front | 18.6 at string 6, 16.2 at string 1 | 15 + 3.6, 15 + 1.2 |
| Slot front behind the scale line | 2.4 - 2.4 x / 54 | straight line through the two E strings, 2.54 degrees |
| Slot | 74 long (x = -37 to 37), 3.2 wide, 5.0 deep | drawing |
| Pin line | 28.5 behind the front edge, x = -27, -16.2, -5.4, 5.4, 16.2, 27 | 15 + 13.5; 54 / 5 = 10.8 |
| Wood between slot and 4.8 hole | 4.3 at string 6, 6.7 at string 1 | 13.5 - 3.6 - 3.2 - 2.4; 13.5 - 1.2 - 3.2 - 2.4 |
| Depth front to back | 39.0 in the middle, 30.6 at the tips, 34.7 on average | 30 + 9 exp(-(x/45.6)^2) |
| Scoop when the foot is fitted | 0.379 in the middle, 0 at the tips | 76^2 / (2 x 7620) |
| Height before and after | 9.4, then 9.02 | 9.4 - 0.379 |

## 3. The five tools

### 3.1 `trench` 彫  Drill the bridge and cut the saddle slot

**See and do.** The blank lies clamped on scrap, seen from above, with a small side view of the drill beside its square. Three gestures, one hand:
1. *Mark.* Drag the two ends of the slot line along a rule. Tap six crosses with the awl.
2. *Drill.* Hold the trigger. The drill sways. Move the stick against the sway so the bit stays in line with its reflection in the square. Let go to lift and clear the chips.
3. *Pare.* Drag along the slot. In the middle the chisel takes the floor. Near a wall it takes that wall.

Moment of success: the 3.2 mm gauge strip drops in and slides from end to end with one soft click.

**State**

| Variable | Unit | Start |
|---|---|---|
| `slotAt[2]` slot front behind the front edge at strings 6 and 1 | mm | 18.6 + 0.8, 16.2 + 0.8 (off by seed, to be dragged on) |
| `pinAt[6]` error of each prick, x and y | mm | where the player tapped |
| `pinZ[6]`, `pinLean[6]` | mm, degrees | 0, 0 |
| `floor[37]` depth of slot, one cell per 2 mm | mm | 0 |
| `web[37]` wood still standing between drill holes | bool | true |
| `wallF[37]`, `wallB[37]` wood left on each wall, negative is overcut | mm | 0.10, 0.10 after drilling with the 3.0 bit |
| `knifed` share of both lines scored | 0 to 1 | 0 |
| `pack` chips in the flutes | 0 to 1 | 0 |

**Laws**
- Feed: `dz = F press (1 - .7 pack) dt`, `F` = 2.0 mm/s for the 4.8 bit, 5.0 for the 3.0 bit (E; game time, about eight times faster than a hand). In closed form from a clean bit: `z = (8/.7)(1 - exp(-.7 F press t / 8))` (C).
- Chips: `pack += dz / 8`, at most 1. Lifting the bit sets it to 0 (E; that chips from hard rosewood and ebony pack cutters is S snippet `kchips`).
- Sway: `lean` wanders with sigma 2.5 degrees and a 1.5 s memory, larger by `1 + pack`. The stick subtracts from it. Lean of the hole is the average of `lean` over depth, with weight 1 for the first 3 mm and .25 below that, because the hole then holds the bit (E).
- Offset at the exit: `9.4 tan(lean)`; 3 degrees is 0.49 mm, and 0.75 mm after 14.3 mm (C).
- No prick: the bit skates 0.5 mm in a seeded direction before it bites. Pricked: 0.1 (E).
- Stop: with the flag on, `z <= 4.8` for the 3.0 bit. Without it the bit goes on (C).
- Row: 21 holes, pitch (74 - 3) / 20 = 3.55 mm, so 0.55 mm webs (C). A press above .4 with the chisel clears the webs under it.
- Floor pass: `floor += .10 press`. Wall pass: `wall -= .05 press |side|` (E).
- Unscored wall: every pass adds a random `N(0, .04)` to the wall. Scored: none, and the edge holds the chisel at `wall = 0` until `press > .6` (E).
- Width `W(u) = 3.2 - wallF - wallB`. Wood under the slot: `9.4 - .379 - floor` (C).

**Limits**

| Fault | Threshold | What it means |
|---|---|---|
| Hole leans | over 2 degrees | comes out 0.5 mm off after 14.3 mm (C); the string sits crooked |
| Pin off its cross | over 0.5 mm | visible, and uneven strings (E) |
| Slot narrow | W under 3.15 anywhere | gauge stops there |
| Slot wide | over 3.25 rattles, over 3.5 no common blank fills it | 9/64 in blank is 3.57 mm (S snippet `kbone`) |
| Slot shallow | under 4.5 (half of 9.0) | saddle levers the slot front off (S `kcrack`; the half is S snippet `kdepth`) |
| Slot deep | under 2.5 left below | thinner than any builder we found (S snippet `kdepth`: 2.5 to 3.2) |
| Floor uneven | over 0.10 | saddle rocks (E) |

**Noticed in time.** The reflection of the bit bends away from the bit before the hole is 3 mm deep. The feed slows and the note drops when chips pack. The gauge strip shows the narrow place: it stops there. Over the flag, the tape brushes the chips away.

**Undo.** The Undo button gives back the last stroke, as on the other benches. The honest repairs: plug a pin hole with the same wood (24 h wait, 20 min); a wide slot is kept and `bonefit` cuts thicker bone; a deep slot means a new blank (shop time and a day).

**Master.** "Count the spaces, not the pins. Five." / "The bit is hot. Lift it." / "A wide slot is not the end. The bone will follow it."

**Expert time.** 60 min (E). The project allows 45 to 240 min for the whole bridge.

### 3.2 `wings` 翼  Carve the wings

**See and do.** The bridge from the front, wood lines visible, the pencil curve drawn on it. Drag along the wing: the stroke cuts everything it passes, and the trigger sets the bite. The same gesture first rounds the back edge, seen from above (same law, one row of cells, target `15 + 9 exp(-(x/45.6)^2)` behind the scale line, start 1 mm outside it).

Moment of success: the card template lands on the curve and the light under it goes out, on both ends.

**State**

| Variable | Unit | Start |
|---|---|---|
| `h[2][17]` height at x = 36, 38.5 ... 76 | mm | 9.4 |
| `torn[2][17]` depth of a splinter pit | mm | 0 |
| `runout` how far the fibres dive toward the treble tip; the bass tip has the opposite sign | degrees | seeded, -2.5 to 2.5 |

**Laws**
- Goal: `g(x) = 9.4 - 5.6 clamp((|x| - 42)/26, 0, 1)^1.3` (C: the drawing's 9.0 to 3.8 curve, plus the 0.4 the dome takes).
- Bite per stroke: `b = .30 press^2` (E). Full press is a chisel, .45 is a file at 0.06, .2 is a scraper at 0.012. One law, one trigger.
- Every cell between the start and end of the stroke loses `b`, ramped in over the first 4 mm.
- With or against the grain: `a = s - r` going outward, `-(s - r)` going inward, where `s` is the slope of the goal at x (up to 15 degrees) and `r` the runout toward that tip. If `a < -1` and `b > .08`: `torn = min(1.5, 2 b)` (E). That downhill is the safe way is S `kblank`: Ford turns the blank round so nothing tears.
- A pit counts until `h` has come down past it.

**Limits**

| Fault | Threshold |
|---|---|
| Curve off the template | over 0.3 anywhere (E) |
| Tips differ | over 0.3 (E) |
| Tip thin | warn under 3.5, fail under 3.0 (E; 3.05 and 2.4 have been measured on real bridges, S snippets `kwing`, `k69`) |
| Shoulder cut inward | height at x = 40 under 9.2: the end of the slot loses its wall (E) |
| Bridge thin at the pins | under 6.4: cracks from hole to hole (S `kcrack`) |

**Noticed in time.** Against the grain the sound turns from a hiss to a crackle and the pad stutters one cell before the splinter lifts. The pencil line goes thin before it goes away. The calipers in the tray always show both tips.

**Undo.** Undo gives back a stroke. The honest repair for a small pit is to carry on down past it, or press the splinter back with glue (30 min). A tip under 3.0 is a new blank.

**Master.** "Downhill. Always downhill." / "Look at the lines on that end. Come in from the tip." / "Now the other one, the same."

**Expert time.** 45 min (E).

### 3.3 `ream` 錐  Drill through and ream the pin holes

**See and do.** Split view: the bridge above, and what the mirror shows below. Three gestures:
1. *Block.* Push the hardwood block up against the plate until the light between them goes out. Clamp.
2. *Drill.* Hold the trigger, stay in line with the hole, ease off when the note rises near the far side.
3. *Ream and slot.* Draw circles clockwise. One circle is one turn. Lift to brush. Tap the pin to try it. Then pull the slot saw down the side facing the saddle.

Moment of success: the thumb presses the pin and the collar meets the wood with a dull click. Six times.

**State**

| Variable | Unit | Start |
|---|---|---|
| `gap` block to plate | mm | 3 |
| `through[6]` | bool | false |
| `chip[6]` radius of wood missing round the hole on the plate | mm | 0 |
| `D[6]` hole diameter at the top of the bridge | mm | 4.8 |
| `pack` | 0 to 1 | 0 |
| `slot[6]` depth of the string slot | mm | 0 |
| `pressed[6]` | bool | false |

**Laws**
- Pins from the parts list: 5 degree taper, 5.588 mm (0.220 in) below the collar (S snippets `kpin`, `kream`). Taper `k = (.312 - .135)/2 = .0885` mm of width per mm of depth, which is 5.07 degrees (C).
- Pin stands `s = (5.588 + max(0, d - slot) - D) / .0885`, with `d` the string diameter when a string is in, 0 when not (C). This one line is the whole game: 0.1 mm of hole is 1.13 mm of pin, and 0.1 mm of missing slot lifts it just as far.
- Turn of the reamer: `D += .08 press (1 - pack)`, then `pack += .3 press`. Brushing sets `pack` to 0. Turning backwards cuts nothing (E). From 4.8 to 5.50 takes about 14 turns, brushed every two.
- Breaking through: `chip = gap > .3 ? min(4, 2 + 2 press) : .3 press`, with `press` taken over the last 0.5 mm (E; that an unbacked drill chips the plate is S `kdrill`).
- Slot saw: `slot += .15 press` per pull. Blade 0.7 mm for strings 1 to 3 and 1.3 mm for 4 to 6 (S snippet `kslots`). String 6 is 1.35 mm, so it needs a little rocking (S `kslotsaw`).
- Slot goal: string and 0.1 mm more: 1.45, 1.17, 0.91, 0.71, 0.51, 0.41 mm (C; .053 to .012 in). Then slotted and solid pins both fit.
- Pressing home: allowed when `s <= 1.5` with the string in; then `s = 0`. Above that the thumb will not do it and the master says why.
- The cone only reaches 8.9 mm down (5.588 - 4.8) / .0885, about the bridge itself. In the top and plate the hole stays 4.8 (C).

**Limits**

| Fault | Threshold |
|---|---|
| Before pressing | good 0.5 to 1.5 proud; ideal 1.0 (E; two makers' "just proud" is in `docs/SETUP.md`, but that page now sits behind a bot check and we could not reread it) |
| Loose | `s < 0`: collar sits, shank rattles. Thicker pin, or plug and ream again |
| Plate chip | over 1.0 noted, over 2.0 the ball has no seat (E) |
| Slot too deep | over the string by 1.0: leaves under 3 mm to the saddle slot at string 6 (E) |
| Pins cause cracks | **not modelled.** Ford calls that a common misconception and blames a thin bridge or worn plate (S `kcrack`) |

**Noticed in time.** The pin itself is the gauge: it can be tried after any turn, and it is drawn beside a 1 mm mark. Packed flutes squeal and turn easily. The note of the drill rises 1 mm before the far side.

**Undo.** Undo gives back the last turn or pull. Honest repairs: plug one hole (24 h, 20 min); a hardwood patch 3/32 in thick over the plate (S `kcrack`; 24 h, 90 min, E).

**Master.** "Is your other hand out of the guitar?" / "Slowly now. The last turn does more than you think." / "The pin holds nothing up. The ball does, against the plate."

**Expert time.** 60 min (E; the project says 60 to 90).

### 3.4 `bonefit` 骨  Make the saddle and the nut

**See and do.** Bone on paper on a flat plate. Rub it back and forth: where you hold it is where it wears. Turn it to the bridge and push. Do that until it goes. Then the nut the same way, and six pencil marks along its edge that you slide until the gaps look even.

Moment of success: the bone goes down slowly under the thumb and stays when the guitar is turned over.

**State**

| Variable | Unit | Start |
|---|---|---|
| `t[2]` saddle thickness at the bass and treble end | mm | 3.57, 3.57 (9/64 in, S snippet `kbone`) |
| `round` how much of the top is one clean crown | 0 to 1 | 0 |
| `stand[2]` bone above the bridge at strings 6 and 1 | mm | 6.3, 5.9 (rough), rubbed to the line |
| `tn[2]` nut thickness | mm | 5.2, 5.2 |
| `mark[6]` string centres from the bass edge of the nut | mm | outer two where the player puts them; inner four at even centres |
| `notch[6]` bottom of each notch above the fret plane | mm | 1.5 |

**Laws**
- One stroke on 150 grit: saddle face `t -= .0053 n press (1 +- .7 lean)`, nut face `.0118` (C from `FILE_BONE`: .02 mm on a foot of 74 x 3.2 mm, times the ratio of the areas: 237/888 and 237/400). About 73 strokes from 3.57 to 3.18.
- Play at each end: `c = W - t`, with `W` the slot width there.
- Push needed: `F = 4 + 1200 max(0, .02 - c)` N. A thumb has 60 N (E). So it goes in from `c = -.027` up.
- Fit: `c <= .05` pliers to lift it (this is Ford's test, S `kfit`); to .10 fingers lift it; over .10 it is loose (E).
- If the player knocks it in with a hammer at `c < -.027`: the bridge splits along the slot. Ford warns of exactly that (S `kfit`).
- Lean when the strings pull: `atan(c / 5.0)`. Crown behind the slot front: `t/2 - h c / 5.0`, with `h` the bone standing out (C, geometry of a loose tongue in a groove). At c = 0.2, h = 4.5: 2.3 degrees and the crown moves 0.28 mm toward the nut, 0.75 cents at fret 12.
- Top: `round += .1` per stroke with 220 grit; it must reach .9 (E).
- Even gaps: `gap[j] = mark[j+1] - mark[j] - (d[j] + d[j+1]) / 2`. Ford spaces gaps, not centres (S `knut2`). For .012 to .053 strings and 3.25 mm edges every gap is 6.86 mm (C).
- Notch: `FILE_NUT`, .012 mm a stroke, as in the last bench.

**Limits**

| Fault | Threshold |
|---|---|
| Too thin | `c > .10`: new blank, 30 min. The blank is cheap. Say so |
| Goes in at one end only | `abs(t[0] - t[1]) > .05` |
| Uneven strings | gaps differ by over 0.3 (E) |
| Outer string too near the edge | centre under 2.5 from the edge (E) |
| Notch below the pencil line | under 0.2 above the fret plane: `fillNut` later |
| Saddle too tall for the slot | more bone out than in, once the action is set (E rule from S `kcrack`, `ksad`) |

**Noticed in time.** The push force is shown by how far the bone goes in and by the trigger rumble. The calipers give both ends. Light under the nut shows where it rides high.

**Undo.** Undo gives back a stroke. A new blank is the honest repair.

**Master.** "Fit the bone to the slot. Never the slot to the bone." / "Tight enough for pliers, loose enough for your thumb." / "Leave it tall. You will be glad of it."

**Expert time.** 90 min for both (E).

### 3.5 `tuner` 留  Fit the tuners

**See and do.** The back of the headstock, buttons along a rule. Drag round a housing to square it. Tap the awl. Hold the trigger to drill the pilot to the tape. Then draw circles to drive the screw: the rumble grows with the load. Stop when the head touches.

Moment of success: three buttons in one straight line, and each screw stops with a small, solid thump.

**State**

| Variable | Unit | Start |
|---|---|---|
| `ang[6]` housing off square | degrees | seeded, -8 to 8 |
| `pilot[6]` | mm, 0 to 8 | 0 |
| `waxed` | bool | false |
| `turned[6]` depth of the screw | mm | 0 |
| `state[6]` open, held, stripped, snapped | | open |

**Laws** (all E: we found no published torque for these screws)
- 8 mm screw, 1 mm to the turn, 1.7 mm core.
- Torque `T = a min(z, 8) + .8 max(0, z - 8)` N m, `a` = .010 piloted and waxed, .016 piloted and dry, .045 with no pilot.
- It snaps at `T = .19`: pi d^3 tau / 16 with d = 1.7 mm and tau = 200 MPa gives .193 (C from two E values).
- So the player has 0.14 of a turn past contact with wax, 0.08 without, and never gets there with no pilot: it breaks 4.2 mm in.
- That such screws break, and that a pilot hole and wax prevent it, is S snippet `kwax`; that the stump comes out with a hollow bit is S snippet `kscrew`.

**Limits.** Square within 1 degree (E). Snapped: 45 min to bore out, plug and drill again (E).

**Noticed in time.** The rumble is `T / .19`. A dry screw squeaks.

**Undo.** Undo gives back the last turn. A snapped screw can be repaired, not undone, when the bench is graded.

**Master.** "The nut in front holds the tuner. The screw only stops it turning." / "Stop when it touches."

**Expert time.** 30 min (E; the 180 min in `craft.json` includes making the holes, which `kasagi` does).

## 4. Grade

1. Slot on its line: both ends within 0.25 mm of 18.6 and 16.2, and 3.15 to 3.25 mm wide
2. Slot 5.0 to 5.3 mm deep and flat to 0.10
3. All six holes on their crosses and within 2 degrees of upright
4. Wings within 0.3 mm of the curve, and of each other, with no pits
5. Plate whole: no chip over 1 mm
6. Six pins home with their strings in, none loose
7. Saddle and nut fit: play up to 0.05 mm, string gaps equal to 0.3 mm
8. Six tuners square and held

## 5. What carries forward

Give the last bench one small struct. `made` false means the player skipped this bench, and then every line below must give exactly today's numbers.

| Field | Neutral | Where it acts in `Setup.h` | How |
|---|---|---|---|
| `blank` height before fitting | not used while `made` is false | `lay()`, `const double over = k.saddleGap() - Neck::NEED` | `tall = made ? blank - under[NB/2] : .009; over = k.saddleGap() - Neck::NEED - (tall - .009)`. A 9.0 mm blank ends at 8.62 and drops the action at fret 12 by 0.19 mm for the same bone (C) |
| `wingMean` mean height from x = 42 to 76, foot fitted | 6.05 mm | `pressed()`, `EI` | multiply `EI` by `(wingMean / .00605)^3`. Tips at 3.0, 5.0 and uncarved give 0.79, 1.38 and 3.30. A stiff wing that is forced down keeps more pull on its glue. A bridge carved exactly to the line gives 6.08 mm, factor 1.01 |
| `slant` slot front, string 6 minus string 1 | 2.4 mm | drawing only | the last bench measures at the slot, so tuning is safe, but the bridge must be drawn turned by `(slant - 2.4) / 54` rad: 0.5 mm of error shows as 0.7 mm at each tip |
| `boneT[2]`, `slotW[2]` | 3.2, 3.2 | constructor and `newBone()`, `crown[i] = 1.6e-3`; `fileCrown()`, limits 0.4 and 2.8 | start at `t/2 - bone_(i) c / slotD`; limits become `.4` and `t - .4`, both moved by the same `- bone_(i) c / slotD` |
| `stand[2]` | 5.6, 5.2 | constructor and `bone[0]`, `bone[1]` | start heights. **Also replace the literals in `pull()`**, `(.0056 - .0004 * i / 5. - bone_(i))`, by the start heights, or a taller saddle will change the string tension by itself |
| `notch[6]` | today's seeded `.52 + .05 u - .045 i` | constructor, `nut[i]` | start heights of the slots over the fret plane. Clamp 0.2 to 1.5 |
| `mark[6]` | even centres, 7.6 apart, 3.25 from the edge | drawing; advice | strings drawn where the player put them. Edge under 2.5: "string 6 slips off the board" |
| `pinUp[6]`, `chip[6]` | 0, 0 | `SLACK` in the constructor and `replaceString()` | `loose[i] = SLACK (1 + .5 pinUp + .25 chip)`, both in mm (E): the ball beds into broken wood for longer. `pinUp > 3`: the string pops out below pitch; send the player back to `ream` |
| `held[6]` tuners | true | `settle()`, `loose[i] *= exp(-h/14)` | not held: `loose[i]` never falls below `.3 SLACK` (E), so the string keeps going flat |
| `holes` | true | `turn()` | no holes, no strings |

`Body::addBridge` takes a list of 60 heights, so the player's real wings can be passed there if the body is ever played again after this bench. Neutral: the curve it has now.

Text to change when this ships: in `data/setup_src.py`, steps 12 and 13 of `glue` and step 1 of `wind` are marked `off=True`. They are now done here. Point to this bench.

## 6. Test cases

Computed with a small reference model of the laws above. Millimetres unless stated.

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | `drill(pin, press .8, 3 s)`, bit clean | depth 3.92 mm, packed 0.49 | 0.03 |
| 2 | the same press for 2 s, lifted clear, three times over | depth 8.37 mm | 0.05 |
| 3 | `drill(slot, press 1, 3 s)` with the stop set at 4.8, and with no stop | 4.80 and 8.35 mm | 0.03 |
| 4 | hole leaned 3 degrees for its first 3 mm, then upright to 9.4 mm | lean 1.96 degrees; exit off by 0.32 mm | 0.05; 0.03 |
| 5 | slot 5.0 deep, and 6.6 deep, blank 9.4, foot fitted | 4.02 and 2.42 mm of floor left; the second warns | 0.02 |
| 6 | walls left 0.10 and 0.10; walls overcut 0.10 and 0.05 | slot 3.00 mm (gauge will not go in) and 3.35 mm (gauge rattles) | 0.001 |
| 7 | `slot_front(x)` at x = -37, -27, 27, 37 | 4.04, 3.60, 1.20, 0.76 mm behind the scale line | 0.005 |
| 8 | `goal(x)` at 42, 50, 60, 68, 76 | 9.40, 8.19, 5.93, 3.80, 3.80 mm | 0.01 |
| 9 | one stroke at press 1, .7, .45, .2 | 0.300, 0.147, 0.061, 0.012 mm | 0.001 |
| 10 | press .7 at x = 55: toward the tip, then away from it, no runout | tear 0.00 and 0.29 mm | 0.01 |
| 11 | at x = 72, fibres diving 2 degrees toward the tip: press .7 outward, press .4 outward, press .7 inward | tear 0.29, 0.00, 0.00 mm | 0.01 |
| 12 | `ream(4.8, 3 turns, press 1)`, reamer clean | hole 4.968 mm, packed 0.9 | 0.002 |
| 13 | pin tried in a hole of 4.80, 5.50, 5.60 mm, no string | stands 8.90, 0.99, -0.14 mm (the last is loose) | 0.02 |
| 14 | string 6 beside the pin, hole 5.50, slot 0, 1.25, 1.45 mm deep | stands 16.2, 2.08, 0.99 mm | 0.05 |
| 15 | break through at press .8: block 3 mm away, then tight | chip 3.60 and 0.24 mm | 0.01 |
| 16 | bone 3.57 mm: 73 level strokes; 40 strokes leaning half toward the treble end | 3.183 mm both ends; 3.432 and 3.284 mm | 0.002 |
| 17 | push at play +0.03, 0, -0.02, -0.05 mm | 4, 28, 52, 88 N; the last is over the 60 N a thumb has | 1 |
| 18 | crown for bone 3.2, 3.0, 2.4 mm in a 3.2 slot, 4.5 mm standing, 5 deep | 1.60, 1.32, 0.48 mm; lean 0, 2.3, 9.1 degrees | 0.01; 0.1 |
| 19 | `even()` for the .012 set, edge 3.25, nut 44.5 | marks 3.25, 11.31, 19.11, 26.68, 34.04, 41.25; every gap 6.86 mm | 0.02 |
| 20 | six marks at even 7.6 mm centres | gaps 6.39, 6.66, 6.89, 7.09, 7.24; spread 0.85 mm, fails the 0.3 mm check | 0.02 |
| 21 | screw torque at contact: waxed and piloted, dry and piloted, no pilot | 0.080, 0.128 N m; the third snaps at 4.2 mm | 0.002; 0.1 |
| 22 | turns past contact until the screw snaps: waxed, dry | 0.14 and 0.08 turn | 0.01 |
| 23 | carry: neutral kit into the last bench | every reading of `Setup::lay`, `pull` and `grade` equal to today, to the last bit | 0 |
| 24 | carry: blank 9.0 instead of 9.4, foot fitted, same bone | bridge 8.62 mm high; action at fret 12, string 6, falls 0.19 mm | 0.01 |
| 25 | carry: wing tips 3.0, 3.8, 5.0 mm and never carved (9.0) | spring factor 0.79, 1.00, 1.38, 3.30 | 0.02 |

Also test: the same drag cut into 1 step or 20 gives the same `h`, `floor` and `t` within 0.5%; and a full good run of all five tools reaches level 4 in the grade.

## 7. Sizes for CAD

**New hand tools.** Existing generators in `blender/tools.py` cover chisels (`_nomi(w)`), scraper, kiridashi knife, kebiki, square, calipers, bridge clamp and nut file. Sizes marked E are for looks only.

| Tool | Size |
|---|---|
| `nomi_3` | call `_nomi(3)`; its neck is wider than its edge, which is right for a mortise chisel |
| Hand drill (egg-beater) | 300 long, 95 mm gear wheel, 10 mm chuck (E) |
| Bits | 4.8 x 90 and 3.0 x 60, brad point, with a red tape flag 4.8 mm above the tip of the 3.0 bit (E) |
| Awl, kiri | square point 3 mm tapering over 30, round wood shaft 9 x 230 (E) |
| Gauge strip | brass, 80 x 12 x 3.2 |
| Half-round file | 200 blade, 20 wide (E) |
| Card template | 40 x 15, edge cut to `g(x)` |
| Pin reamer | cone 7.9 down to 3.4 over 51 (S snippet `kream`), six flutes, 100 mm cross handle (E) |
| Slot saw | thin blade 0.7 x 8 x 60 in a 90 mm mahogany handle, teeth cut on the pull (S `kslotsaw`; sizes E) |
| Backing block | hardwood 70 x 28 x 20. Centred 9 mm behind the scale line it covers all six holes and stays on the plate: 282.4 to 310.4 from the body edge, plate 273.4 to 311.4, pins at 300.9 (C) |
| Half pencil | round pencil filed to half its thickness for 40 mm |
| Sanding plate | stone or glass 300 x 200 x 12 with a sheet clipped on |

**Parts, by stage.**
- Bridge blank 152 x 41 x 9.4, then drilled, slotted, outlined, winged. Same outline as now.
- Saddle blank 108 x 11.9 x 3.57 (S snippet `kbone`), then 74 long, ends rounded to 1.6 radius, top on a 406 mm radius: 0.90 higher in the middle than at the E strings (C: 27^2 / 812).
- Nut blank 45 x 10 x 5.2, then 44.5 x 4.6.
- Pin: 5.59 below the collar, narrowing .0885 per mm, 16 long, head as drawn.
- Tuner screw 8 long, 1.7 core, 2.4 thread, 4 head (E). Hex bushing and washer in front.

**Three things to correct in the CAD.**
1. The pins are 5.0 mm at the seat and narrow by 1.6 over 16 mm (5.7 degrees). Real 5 degree pins are 5.6 there. Draw the finished hole 5.5 at the top and 4.8 below, not 5.1 straight.
2. The nut is 2.0 mm above the board across its whole width. With Ford's rule (wound strings stick out a third, plain ones not at all) the finished top is about 2.6 at string 6 and 1.85 at string 1 (C: 1.15 fret + .52 + 2/3 of 1.346; 1.15 + .295 + .305 + .1).
3. `slot_front` in the saddle loft is held level beyond the outer strings by `np.clip`, so the ends of the slot bend by 0.44 mm. A saw or chisel cuts one straight line: use `2.4 - 2.4 x / 54` over the full 74 mm.

## 8. Hazards

- **Wood dust.** Ebony and rosewood are listed as irritants and sensitisers (S `ktox`, `kebony`, `krose`). Hardwood dust can cause cancer, mainly of the nose, and Britain's limit is 3 mg per cubic metre over 8 hours (S snippet `khse`). Respirator FFP3 or P100, vacuum, no dry sweeping.
- **Bone dust.** We found only forum posts and one blog. No limit, no study of small shops. Treat it like hardwood dust. Damp paper helps, but the slurry must be wiped up before it dries.
- **Drill inside the guitar.** The hand that holds the block is under the bit. Clamp the block. This is the one line the master should always say.
- **Chisel in a 3 mm slot.** It slips along ebony without warning. Both hands behind the edge, work clamped.
- **Rosewood across borders.** Indian rosewood is on CITES Appendix II (S `krose`).

## 9. Figures already in the project

| Figure | Verdict |
|---|---|
| Bridge 152 x 34 x 9 | **Unclear.** 152 and 9.0 are right (Martin bridges are 6 in long, S `kblank`; one ready-made bridge is 9.5 thick, S snippet). 34 is the average depth. The drawing is 39.0 in the middle and 30.6 at the tips, so a blank must be at least 41 deep. `audit_luthier.md` says 39, `process.json` gives no depth. State all three |
| Blank thickness | **Missing.** `process.json` says make it 9.0. Fitting the foot then takes 0.38 out of the middle and leaves 8.62. Make the blank 9.4 |
| Bone saddle blank in `BOM.md`, 3/32 in | **Wrong.** 2.4 mm in a 3.2 slot leaves 0.8 of play: it leans 9 degrees and sounds about 3 cents sharp. Buy the 9/64 in (3.6 mm) blank, StewMac item 6031-V (S snippet `kbone`), and rub it down |
| Slot 3.2 x 5.0 | Confirmed as sensible. 56% of the height; builders say half to two thirds (S snippets) |
| 4.0 mm left under the slot | Confirmed: 9.02 - 5.0. One builder leaves 2.5 to 3.2 |
| Wings to 3.8 | Safe side. Others 3.05, and 2.4 to 3.0 measured on old Martins (S snippets) |
| Pin spacing 10.8, spread 54 | Confirmed: 2 1/8 in. Ford's page misprints it as 2-18"; StewMac lists the same (S snippet) |
| Drill 4.8 mm, backing scrap | Confirmed on Ford's page |
| Pin collar 1 mm proud | **Not confirmed.** Fits the arithmetic (0.09 mm of hole), but the page behind it now shows a bot check |
| Nut strings 7.6 apart | An average: 38 / 5. Ford makes the gaps equal instead, which gives 8.1, 7.8, 7.6, 7.4, 7.2 |
| Saddle 3.6 to 5.1 above the bridge | Agrees with Ford's "about 3/16 in" (4.8) |
| Body bench bridge density 1040 | Agrees: 955 for ebony plus bone and pins |
| Bone dust: respirator or damp paper | Sensible. No official source found |
| Grover 102 tuner holes | **Unknown.** Ford says typically 3/8 in for Rotomatics (S `krot`). StewMac lists 10 mm for the smaller 205 (S snippet). We found no maker's sheet for the 102. The `kasagi` spec found listings of 9.9 and 10 mm and drills 10, so this bench takes 10. A player should still measure |

## 10. What we could not find

- Any measured strength of a bridge that splits at the slot. Our simple sum gives a very low stress for a snug saddle (about 0.4 MPa at the root of the front wall, C: 714 (1 - cos 34.5) = 126 N forward, 9.5 mm above the floor, on a wall 16 thick and 74 long), so real failures must come from loose saddles, flaws or a bridge that has come unglued. The bench therefore uses fit and depth rules, not a stress.
- How fast ebony and bone wear on paper or under a hand reamer. All E.
- A torque figure for tuner screws or bushings.
- A builder's page that shows a saddle slot cut entirely by hand. Our way is StewMac's row of plunges done with a hand drill and a 3 mm chisel. Try it on scrap first.
- Japanese pages on making a steel-string bridge by hand. Searches found shop repairs and general chisel guides only.
- Several Luthiers Forum and Martin forum figures came from search summaries of many threads. The page named is our best match, not a page we read.

## 11. Sources

Opened (raw text checked for the first nine): Frank Ford, frets.com: making a bridge; bridge blanks; cracked bridges; drilling a glued bridge; slot saw; looking at saddles; making a saddle 1 and 2; making a nut 1, 2 and 3; nut spacing rule; pin slotter; string ramps; ivory bridge; bridge plate 1 and 3; bridge mill 1 and 2; tuner bushings; changing tuners. The Wood Database: gaboon ebony, Indian rosewood, wood dust. Fine Woodworking's page on bridge pins opened but its content is for members only, so nothing is taken from it.

Snippet only: StewMac (slot cutting, bridge, bone saddles, reamer, chamfer tool, pin hole slots, broken screw, Mini Rotomatics), Luthiers Forum, Unofficial Martin Guitar Forum, Vintage Martin, Health and Safety Executive, TalkBass, Amplified Parts. Addresses are in `koma.json`.
