# Rosette 口輪: bench specification

Bench name `rosette`, tab kanji 輪, stage 3 of the procedure, between the seam (`join`) and thicknessing the top. Five tools: `circle` 円, `clear` 渫, `ring` 環, `inlay` 嵌, `flush` 均. The guide text is in `rosette.json`. A small Python reference of every law below, used to make the test table, is at `<scratch>/rosette_work/ref.py`.

Labels: **S** on a page we opened. **S-snip** seen only in a search extract. **C** calculated. **E** our estimate. The core works in metres and radians; this page uses mm, N, seconds and hours because that is how the job is measured. Convert at the edge.

## The path chosen, in one paragraph

The top is about 4.5 mm thick, show face planed flat. Pin in the board. Score 65.0 and 55.0 mm radius, 1.8 mm deep. Chisel the floor to 1.5 mm. Cut a walnut ring 2.0 mm thick on the same pin and shave it until ring and four 0.5 mm black strips have 0.15 to 0.30 mm of play. Glue with Titebond, strips to the walls, ring last. Next day plane it nearly flush. On the third day bring it flush and stop. Then thin the top **from the inside only**. Then cut the soundhole, on the same pin.

**Where makers disagree, and why we chose this.**

| Question | Who says what | Our choice |
|---|---|---|
| Depth | WoodyBlues 1.5 mm; Lister 1.5 at least, 2.0 for lines; Sevy 0.060 in (1.5) or half the top; LumberJocks log 1.5; Martin Custom Shop sheet 0.075 in (1.9); SHOJI 1.2; a Delcamp builder 0.7 to 1; Carruth 4/5 of the top or more (all S-snip) | 1.5 mm. It is the middle of the range and half of a 3 mm top |
| Before or after thicknessing | Several inlay first, level, then thin from the back (S-snip, Acoustic Guitar Forum 475043). Kits sell tops already thin | Before |
| Glue | Titebond with a looser fit; thinned fish glue wicked in; superglue after sealing with shellac; Duco; epoxy (Sevy) (S on Luthiers Forum p=437227 and p=671095, rest S-snip) | Titebond. It is already in the shop, it is safe, and its one vice, swelling, is worth learning |
| Ring and strips in one channel, or ring first and separate slots | Luthiers Forum p=562232 (S): most vote for gluing into the top; some glue everything in one go, some inlay the ring first, then cut slots for strips | One channel. By hand, a 1 mm slot is far harder than a 10 mm channel |
| Finish with plane or scraper | Delcamp 65878 (S-snip): block plane is flattest; another would only use a scraper | Plane, then a hard block. The scraper is offered and works if you stop early |

## Geometry and signs

- Centre: `(0, HOLE_Y)`, 147.2 mm from the body-edge line. Soundhole radius 50 (51 at most).
- Channel: `RI = 55.0`, `RO = 65.0` mm. These are the ring in `blender/guitar.py`. E as a design; sound (see "Figures checked").
- `phi`: angle from 12 o'clock (toward the neck), clockwise seen from the show face. `x = r sin(phi)`, along the grain `y = r cos(phi)`.
- `NA = 72` sectors of 5 degrees, middle at `(k + 0.5) * 5`. Floor grid `NA x 5` cells, each 2 mm wide radially.
- `dir = +1` clockwise, `-1` anticlockwise.
- At 12 and 6 the cut crosses the grain. At 3 and 9 it runs along it.
- The end of the fretboard is 56.0 mm from the hole centre (147.2 - 91.2) and 58.9 mm wide. So it hides the band only within these half angles (C: smaller of `acos(56/r)` and `asin(29.5/r)`): r 57: 10.7 deg. r 60: 21.0 deg. r 64 and 65: 27 deg. **At r = 55 to 56 it hides nothing.** The inner strips stay visible all round.

Inputs from other benches, with a default if that bench was skipped:

| Symbol | Meaning | From | Default |
|---|---|---|---|
| `edge` | sharpness of the blade, 1 good, 0.5 dull. If the sharpening bench hands over its `Edge` struct (see `togi.md`, section 6), use `edge = clamp(1 / drag, 0.5, 1)` for chisel and plane (E). The cutter blade is a throw-away blade: 1 | sharpening bench | 1 |
| `rho` | fibre slope in the plate, radians, with a sign | `Cut::runout(0)` | 0.010 E |
| `T0` | plate thickness now | `Bench::START` | 4.5 mm |

---

## Tool 1. `circle` 円: score the two walls

**See and do.** The cutter stands on its pin. Drag round the circle and the arm follows the pointer (stick: the arm points where the stick points). Wheel or trigger sets the pressure. Keys: outer or inner circle; turn the blade round. A faint band shows how deep each quarter is. At the start two short jobs: tap the pin down into the board, wipe on shellac.

**State.** Per wall `w` (outer, inner) and sector: `c` depth of score 0 mm, `scar` 0 mm (damage outside the line). One value each: `slop` of the pin 0 mm, `pinned` false, `shellac` false, `flat` true (flat side of the blade faces the wood that stays).

**Laws**, once per sector per pass. `P` = pressure, 1 = a steady hand, 0 to 2.

1. Depth: `dc = 0.40 * P * edge / sqrt(J / 2270) / (1 + c / 2.0)`. **E.** `J` is Janka hardness in N (woods.json). At P = 0.75 this gives 0.3 mm, the figure the soundhole bench already uses (`Cut::PASS`, E).
2. Which way the grain pulls. `lead = -dir * sin(2 phi)`. Positive: the fibre leads out of the circle. **C**, plain geometry of a straight grain line and a circle. It is bad when it leads into wood you keep: outer wall bad if `lead > 0`, inner wall bad if `lead < 0`. This agrees with WoodyBlues (start at top and bottom, go left and right), Lister (cut in quadrants, with the grain) and Acoustic Guitar Forum 440109 (inner edge from the outside toward the centre line), all S-snip.
3. Wander, only in a bad direction: `drift = min(1.5, 0.30 * P^2 * sin(phi)^2 * (1 - min(1, c / 0.5)) * (2 - edge))`, `scar = max(scar, drift)`. **E** for size. The shape has reasons: worst where the cut runs along the grain (a Delcamp builder found far left and right the hardest, S-snip); a deep first pass makes the blade wander (Acoustic Guitar Forum 307325, S-snip); a groove already 0.5 mm deep guides the blade.
4. Chips: `chip = 0.8 * max(0, dc - 0.5) / 0.5 * cos(phi)^2`, halved with `shellac`. `scar = max(scar, chip)`. **E.** Two or three builders seal the face against chipping (S, Luthiers Forum p=671095).
5. Wrong side of the blade: `scar = max(scar, min(0.5, c * tan(15 deg)))`. **C** from a 15 degree bevel (E) and a 0.5 mm blade (S-snip, OLFA COB-1). Bevel must face the waste (S-snip, umgf).
6. Pin: `slop += 0.010 * P * laps * (pinned ? 0.1 : 1)`. **E.** The effect is real: WoodyBlues says the hole in the soft top grows and the circles go out of round (S-snip). At the end add `slop / 2` to every `scar`.

**Limits.**

| | Good | Poor | Failed |
|---|---|---|---|
| `c`, everywhere | 1.7 to 2.0 | under 1.6: the wall will tear when you clear | over 3.0: half through the plate |
| `scar` | up to 0.10 | 0.10 to 0.25: a line you can find | over 0.5: seen across the room |
| Width between scores | 10.0 +/- 0.1 | | |

**Feel it before it is too late.** Send `tug = drift / 0.3` to the hand: the arm bows outward, the pitch of the hiss rises, the pad rumbles on one side. Drift is written into the wood only after 5 degrees of travel, so lifting at the first tug costs nothing. Moment of success: the second lap drops into the first with a click, and the line closes on itself.

**Pace.** At P = 0.5 for lap one, then 1: seven laps to 1.86 mm. Only the first two laps need quarters. After 0.5 mm the bench may let one drag go right round and count as one lap.

**Undo.** Back to before the last drag, by replaying the log, as in `cut.js`. In the real shop a wrong scratch stays. The honest rescue is a slightly wider channel and one more strip.

**Master.** "The knife is not wrong. The grain is stronger than your hand there. Come from the other side." / "Light. You are drawing the line now, not cutting it."

**Expert time:** 20 min, shellac drying not counted (E).

---

## Tool 2. `clear` 渫: lift out the waste

**See and do.** The 6 mm nomi. Drag along the channel: each stroke pushes the chisel as far as you drag. Wheel or trigger sets the bite. Hold still over a spot to read the depth gauge, `d` with an error of +/- 0.05 mm (E).

**State.** `d[72][5]` floor depth, 0 mm. `tear` per wall and sector, 0 mm.

**Laws**, per stroke of length `L` mm and bite `b` mm.

1. Dive: `dive = min(L, 20) * tan(|rho|) * |sin(phi)| * clamp((b - 0.1) / 0.3, 0, 1)` when `dir * rho > 0`, else 0. The geometry is **C**: a split runs along the fibre, so it goes down by length times slope. The limits 20 mm and 0.1 to 0.4 mm are **E**. Define `rho > 0` as fibres that rise to the show face toward the neck on the treble half. The halves are book-matched, so on the bass half they rise toward the tail. That is why **one way round is good on both halves** (C). Acoustic Guitar Forum 440109 (S-snip) also says that the direction changes across the centre line and that you should test it where the fretboard will cover.
2. New depth in the cells under the chisel: `d = max(d, d + b + dive)`.
3. Tear at the walls, in the outer and inner cells: `tear = max(tear, min(3, 4 * max(0, d - c - 0.1)) * cos(phi)^2)`. **E** for the 4. It is zero where the wall runs along the grain, because nothing crosses it there. Fibres must be severed at the edge before you lift (S-snip).
4. Seat: `seat` = the 10th percentile of all `d`. The ring stands on the high spots. Bed under the ring per sector: `bed = clamp(1 - (mean d - seat - 0.1) / 0.2, 0, 1)`. The 0.1 mm is `Cut::GLUE_OK` (E).

**What `rho` does.** Split wood, 0.002: dive 0.04 mm, nothing. Sawn wood, 0.045: 0.90 mm in one 20 mm stroke. The person who split their bolt gets an easy channel here. Let the master say so once.

**Limits.** Good: every cell 1.4 to 1.6 mm. A pit over 1.7 mm: caution. Any cell within 1.0 mm of the back of the plate: the bench says stop. `seat` above 2.0 mm: "Too deep. A 3 mm top keeps less than 1 mm of spruce here." Remedy: glue in a thin ring of spruce, or back the place with spruce, and cut again (S-snip, Google Groups luthier forum). Game cost: 30 min and an overnight wait, `d` back to 0, `scar` kept.

**Feel.** The chip changes: with the grain it curls and breaks, against it a long splinter lifts ahead of the edge. Show the splinter 100 ms before the depth is written. Raise the pushing force and drop the pitch while `dive > 0.1`.

**Success.** The floor goes from ragged to one even tone under low light. The gauge reads the same at twelve places.

**Undo.** Last stroke.

**Master.** "One way round it combs. The other way it digs. Ask the wood once, then listen." / "The wall is cut to 1.8. The floor is 1.5. Leave that difference alone, it keeps your corners clean."

**Expert time:** 30 min (E).

---

## Tool 3. `ring` 環: make the band and fit it

**See and do.** Three short acts. (a) The same cutter on a 3 mm walnut leaf: swing the two circles. (b) The leaf is taped face down. Plane the back until the ring drops out. (c) Try and shave: lower the ring into the channel, see how it sits, shave the edge with one lap of paper, try again.

**State.** `c` for both circles 0 mm; `leaf` thickness 3.0 mm; `w` ring width 8.05 mm; `t` ring thickness 2.0 mm; `strips` 0 of 4; `broken` false.

**Laws.**

1. Cutting: tool 1 law 1, with `J` of the ring wood. Walnut 4490 N: 11 laps to 2.1 mm. Rosewood 10 440 N: about 16 to 17. Count three laps per swing and charge the clock for three. **Both rules turn round** because now the band stays: outer circle bad if `lead < 0`, inner bad if `lead > 0`; flat of the blade toward the ring (C).
2. Release: each plane pass takes the iron setting (0.05 to 0.15 mm). The ring is free when `leaf <= min(c)`, about 2.1 mm. One more pass while it is still taped brings it to 2.0. `t` is the leaf thickness at the last pass, so `h` in tool 5 starts at `t - seat`. One builder does the same with a thickness sander until the ring drops out (S, Luthiers Forum p=677052).
3. Play: `C = 10.0 - 4 * 0.508 - w`, that is `7.968 - w`. **C.** Strips are 0.020 in (0.508 mm) thick, 3/32 in high (BOM).
4. Shaving: one lap takes `0.05 * P` mm off `w` in walnut, scaled by `sqrt(4490 / J)`. **E.**
5. Breaking: across a short-grain section, `F = sigma * w * t^2 / (6 * 60 mm)`, with `sigma` = 4.8 MPa for walnut across the grain (strength.json, from the Wood Handbook). `F` = 0.42 N, about 42 g. **C.** So: lifting by one edge breaks it, and so does pressing while `C < 0` with P above 0.3. It breaks at 12 or 6 o'clock. Lifting with the card never does.
6. Strips: outer strain `t / 2r` = 0.46% at the inner wall. Cold dry wood fails at about 0.75 to 1.0% (bending_physics.json, S-snip there). One strip bends cold. Two glued together reach 0.92% and usually break. **C.**

**Limits on `C`.**

| `C`, mm | What it feels like | What it means |
|---|---|---|
| below 0 | will not enter, springs up | shave |
| 0 to 0.10 | enters with a squeak | jams within a minute once wet |
| 0.15 to 0.30 | drops in, slides a hair, ticks when you shake the board | right |
| 0.35 to 0.50 | rattles | dark glue lines |
| over 0.50 | | add a strip (`C` falls by 0.508) or cut a new ring |

Support: James Orr about 0.010 in (0.25 mm) to get everything in; LaurieW 0.020 in overall (0.600 against 0.580) felt loose (S, Luthiers Forum p=437227). Mottola leaves a little under one purfling thickness, but in a rosette of many lines (S-snip).

**Success.** Two moments: the ring falls out of its board into the hand, and the try where it drops home by its own weight with a soft wooden tick.

**Undo.** Last swing, pass or shave. A broken ring can also be used: `broken` costs one check in the grade unless the break lies within 21 degrees of 12 o'clock.

**Master.** "Dry, it must feel too loose. Trust that." / "Forty grams breaks it. Lift it like a leaf."

**Expert time:** 40 min (E).

---

## Tool 4. `inlay` 嵌: the race against the water

**See and do.** Brush glue round the channel (drag). Lay outer strips, inner strips, ring (one press each at the right place). Paper, then hold the block down. Then go-bars. A rehearsal without glue is offered first.

**State.** `clock` seconds since the first wet touch; `wet` per sector, share covered with glue; `placed` 0 to 5; `paper` false; `down` how far the ring has gone in; `rehearsed` false.

**Laws.**

1. Swelling: `S(clock) = 0.20 * (1 - exp(-clock / 60))` mm across the whole band. The 0.20 is **C on an E**: a 0.5 mm maple strip taken from 8% moisture to saturation swells `0.508 * 9.9% * 20 / 28` = 0.036 mm, four strips make 0.144; ring edges and spruce walls, wetted 0.3 mm deep (E), add about 0.05. The 60 s is **E**, held by Brian Forbes, who lets it sit a minute "for maximum expansion" (S, p=437227), and by a warning that channels can puff up "in an instant" (S-snip).
2. Interference `i = max(0, S - C)`. Force to press the ring down: `F = 11.3 kN per mm * i`. **C on E**: wet wood across the grain 0.5 GPa (E), 10 mm wide, wall area 1131 mm2 (C), friction 0.2 (E). A person leaning on a block gives 400 N (E), so the ring stops when `i > 0.035` mm.
3. Time left before it jams: `t = -60 * ln(1 - (C + 0.035) / 0.20)`. `C` 0: 12 s. 0.05: 33 s. 0.10: 68 s. 0.15: 157 s. 0.165 and more: never.
4. Pace: each of the five pieces takes 15 s if rehearsed, 25 s if not. The brush takes 20 s. **E.** So a rehearsed player needs about 95 s and an unrehearsed one 145 s.
5. Skin: after 300 s the bond falls, `skin = clamp(1 - (clock - 300) / 300, 0, 1)`. The maker's open assembly time is 4 to 6 min and total 10 to 15 min at 21 C and 50% (S, Titebond).
6. Pressure: `hold = min(1, load / 800 N)`. **E.** For the record: Titebond asks for 100 to 150 psi on softwood (S). Over the 3770 mm2 of this ring 100 psi would be 2.6 kN (C). We found no rosette maker who says how hard they press.
7. Bond per sector: `beta = wet * bed * skin * hold`, and 0 for the whole ring if it jammed.
8. Glue line that will show when dry: `line = max(0, C - 0.10) / 2 + scar + tear`. Half the swelling is taken to stay, since the glue sets while the wood is wide (E). If the ring jammed, `proud` grows by the share it did not go down.

**Limits.** `line` to 0.10 good, 0.25 visible, above that poor. `beta` 0.95 good, under 0.7 the ring can work loose.

**Feel.** This is the one place with a clock, so do not draw a clock. Let the ring's sinking slow under the hand, let the squeak rise as `F` climbs, and let beads of glue appear along each line. Paper forgotten: the block stays stuck, 20 min to free it with heat, no other harm.

**If it jams.** Pull everything, wipe, dry for a day, shave the ring (S-snip supports pulling it early; the day is E). Hammering with `F > 1500 N` cracks the floor: `beta = 0` there and a crack that the top bench must show.

**Undo.** To before the glue. Undo inside the glue-up is the point where a real shop has none; say so once and allow it.

**Master.** "Once more without glue. Then you will not have to think." / "It has stopped. Do not hit it. Take it out while it is wet."

**Expert time:** 15 min, then three days of waiting (Titebond).

---

## Tool 5. `flush` 均: bring it level

**See and do.** Choose plane, scraper, hard block or soft pad. Drag over the ring. A calendar button: next day, third day. A "close your eyes" button: the screen dims and dragging across the ring gives the step as one short rumble or tick, silent under 0.01 mm.

**State.** Per sector: `h` height of the ring above the spruce, start 0.88 mm where only strips stand, 0.50 where the ring does; one value 0.88 is enough. `s` spruce lost from the show face, 0 mm. `hours` since gluing. `iron` 0.05 mm.

**Laws.**

1. Plane, one pass: `s += max(0, iron - h)`, `h = max(0, h - iron)`. The sole rides on the hard ring (**C**, a rigid flat sole).
2. Anything that gives: the tool presses into the spruce by `g` mm: scraper 0.025, hard block 0.008, finger or soft pad 0.120 (**E**). Rate on the ring `r` per stroke: scraper 0.010 mm, paper 0.003 (**E**). Hardness ratio `H = J_ring / J_spruce`: walnut 1.98, rosewood 4.60 (**C** from woods.json; "wears in proportion to 1/Janka" is **E**). Share of the pressure that reaches the spruce: `u = clamp(1 - h / g, 0, 1)`. Per stroke `dh = -r * ((1 - u) - H * u)`, `ds = r * H * u`. Closed form for `h < g`, with `h1 = g * H / (1 + H)`, `k = r (1 + H) / g`: `h(n) = h1 + (h0 - h1) e^(-k n)`, `s(n) = s0 + r H (n (1 - h1/g) - (h0 - h1)/g * (1 - e^(-k n))/k)`. Above `g` it is a straight `-r` per stroke.
   **What this gives for free:** scraping never gets flush. It settles at `h1` (walnut 0.017, rosewood 0.021 mm) while the spruce goes on sinking 0.007 mm per stroke. A soft pad settles at 0.08 to 0.10. That is the real builder's fault: paper takes off more soundboard than rosette (S-snip, Delcamp 65878).
3. Damp: the ring stands high by `m = 0.08 * exp(-hours / 16)` mm that will go away. The 0.08 is **C**: Titebond's least spread is 6 mils (0.15 mm) wet and 46% solids (S), so 0.082 mm of water soaks in, and wood below saturation swells by about the volume of water it takes up. The 16 h is **E**. Final step `h_end = h - m(hours when last cut)`. It reproduces the argument among makers: after 3 h 0.066 mm, after 24 h 0.018 mm (felt, only just), after 72 h 0.001 mm. Titebond itself says to let the work dry "for several days" before planing or sanding (S), though the same page also says 24 h to cure before machining. Forum figures run from one day to two weeks (S, Fine Woodworking).
4. Breaking a strip: plane across the ring with `iron > 0.10` while `h > 0.2`: a notch of 0.3 mm below the surface in that sector (**E**).
5. What is left: `left = seat - s`.

**Limits.** Good: `|h_end| <= 0.02` in every sector, `s <= 0.15`, `left >= 1.0`. Caution: `left < 0.6`. Failed: `left <= 0.2`, the strips break up and vanish.

**Feel.** Pitch: ring alone is high and dry, spruce is soft and low. The change of sound tells the player that the plane has touched spruce. Low light shows a ditch as a dark crescent when `s` differs by 0.05 mm within 10 mm.

**Success.** Eyes closed, the finger finds nothing. Then the lamp, and the band shines in one piece with the face.

**Undo.** Last stroke. Days cannot be undone unless the work done after them is.

**Master.** "It is flush today. The glue is still wet, so it will not be flush on Sunday." / "Put the scraper down. You are digging spruce now." / "Enough. From here you work from the other side."

**Expert time:** 25 min in two visits (E). Whole bench 130 min, inside the 60 to 180 of `process.json`.

---

## Grade

Each needs all before it, as in the other benches: 1. Both circles true, no scar over 0.25 mm. 2. Floor 1.4 to 1.6 mm. 3. Ring home and bonded all round, `beta >= 0.95`. 4. No line over 0.10 mm. 5. No step over 0.02 mm once dry. 6. Not more than 0.15 mm off the show face.

## What carries forward

Hand over `{done, left[72], beta[72], line[72], step[72], s[72], slop, ringWood}`. With `done = false` nothing below runs and every number stays what it is today.

| Later bench | Change | Neutral |
|---|---|---|
| `top`, thickness | Start each cell at `4.5 - s`. Measured by the caliper as usual | `s = 0` |
| `top`, planing the inside | `under = cell thickness - left` in the band. Caution under 1.2 mm (E; builders who leave about half the top keep 1.4 to 1.6). Fail under 0.5 mm: "You planed through into the ring." Carruth leaves a fifth of the top, about 0.6 mm (S-snip), so do not fail earlier | not checked |
| `top`, stiffness | In cells 55 to 65 mm from the centre use `h_eff = T * cbrt(beta + (1 - beta) * (1 - left/T)^3)` for stiffness only, not for the caliper (C) | `beta = 1`, `h_eff = T` |
| `top`, mass | Ring instead of spruce: walnut +1.0 g, rosewood +2.3 g at 1.4 mm (C). Too small to hear; add it to the scale reading if easy | 0 g |
| `cut`, `hole` | Same pin. Wood between hole and channel `= 55 - R - slop/2 - scar(inner)`. Under 3 mm: caution. For a hole the outer-wall rule applies: from top and bottom toward the sides (C) | 4 to 5 mm |
| ageing | Multiply the stress across the grain by `1 / (1 - (1 - beta) * left / T)`, mean `beta` in the worst sector. A loose ring leaves only the floor to carry the pull (C). Bonded: 1. Quite loose: 1.9 | 1 |
| `neck` / `box`, fretboard end | It is glued over the ring at the top. A step over 0.05 mm there holds the fretboard end up by the same amount; take it off with the block first | 0 |
| `last`, sanding to 320 | Takes a little more off (0.05 mm, E). If `left` is under 0.2 mm the strips go | not checked |
| `last`, `coat` | Lines over 0.10 mm show as thin dark marks under shellac. A rosewood ring gives colour to the spruce when alcohol touches it, so the first wipe follows the ring round and does not cross it. Walnut: we have no source that says how much it bleeds | no mark |
| all benches, picture | Draw the ring the player made. The CAD ring (pearl and waves) stays for a player who skipped | today's CAD |

**An honest result about sound.** I ran `Plate.h` with Sitka at 3.0 mm and the band changed from fully bonded to fully loose. The first three notes of the free plate moved from 29.9, 41.7, 64.8 Hz to 29.4, 41.1, 63.0 Hz. With X braces, the box peaks moved from 108.7 and 229.4 Hz to 108.5 and 229.5 Hz. So a rosette, good or bad, does not change this guitar's voice in any way the bench should boast about. It changes how it looks and where it may crack. Do not give the player a sound reward here.

## Test cases for a C++ unit test

`phi` in degrees, `edge` 1, lengths in mm unless stated.

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | cut, spruce, c 0, P 1 | dc 0.400 | 0.001 |
| 2 | cut, spruce, c 1.0, P 1 | dc 0.267 | 0.001 |
| 3 | cut, walnut 4490 N, c 0, P 1 | dc 0.284 | 0.001 |
| 4 | laps to 1.8 in spruce, first at P 0.5, rest P 1 | 7 laps, c 1.862 | 0.005 |
| 5 | outer wall, phi 60, clockwise / anticlockwise | good / bad | exact |
| 6 | inner wall, phi 60, clockwise / anticlockwise | bad / good | exact |
| 7 | outer wall, phi 240 clockwise; phi 120 anticlockwise | good; good | exact |
| 8 | drift, outer, phi 87.5, anticlockwise, c 0, P 1 / P 2 | 0.299 / 1.198 | 0.002 |
| 9 | same, c 0.5, P 1 | 0 | 1e-6 |
| 10 | chip, dc 0.8, phi 2.5 / 87.5 | 0.479 / 0.001 | 0.002 |
| 11 | blade wrong way round, c 1.8 / 1.0 | 0.482 / 0.268 | 0.002 |
| 12 | pin, 14 laps at P 1, loose / in the board | 0.140 / 0.014 | 0.001 |
| 13 | dive, b 0.4, L 20, phi 87.5, rho 0.045, against / with | 0.900 / 0 | 0.002 |
| 14 | same, rho 0.002, against | 0.040 | 0.001 |
| 15 | tear, floor 1.5, score 1.0, phi 2.5 / 87.5 | 1.597 / 0.003 | 0.005 |
| 16 | tear, floor 1.5, score 1.8 | 0 | 1e-6 |
| 17 | play, w 7.80 / 8.05 | 0.168 / -0.082 | 0.001 |
| 18 | force that breaks a walnut ring, w 7.8, t 2.0 | 0.416 N | 0.002 N |
| 19 | swelling at 60 s / 120 s | 0.126 / 0.173 | 0.001 |
| 20 | time to jam, C 0.05 / 0.10 / 0.15 / 0.20 | 33.4 / 67.8 / 157 s / never | 1 s |
| 21 | glue line, no scar, C 0.168 / 0.30 / 0.50 | 0.034 / 0.100 / 0.200 | 0.001 |
| 22 | plane, h 0.50, iron 0.05; then h 0.02, iron 0.05 | h 0.45, s 0; h 0, s +0.03 | 1e-6 |
| 23 | scraper, walnut, h 0.05, 20 strokes | h 0.0166, s 0.111 | 0.001 |
| 24 | hard block, walnut, h 0.05, 20 strokes | h 0.0053, s 0.010 | 0.001 |
| 25 | soft pad, rosewood, h 0.05, 60 strokes | h 0.099, s 0.188 | 0.002 |
| 26 | damp at 3 / 24 / 72 h | 0.066 / 0.018 / 0.001 | 0.001 |
| 27 | h_eff, T 3.0, left 1.4, beta 1 / 0.5 / 0 | 3.000 / 2.496 / 1.600 | 0.002 |
| 28 | stress factor, T 3.0, left 1.4, beta 1 / 0.5 / 0 | 1.000 / 1.304 / 1.875 | 0.002 |
| 29 | bench skipped | every number of the top, hole, ageing and finish benches as before | exact |

A good run, end to end: score 1.86, floor 1.50, five shaves from 8.05 to 7.80, play 0.168, never jams, line 0.034, plane to flush, two passes at 0.03, ten strokes of the block, `s` 0.083, last cut at 72 h, step 0.004, `left` 1.42, 1.58 mm of spruce under it in a 3.0 mm top.

## Hand tools and parts for CAD (mm)

| Part | Size | From |
|---|---|---|
| Circle cutter | Pin 6.0 dia x 40, steel. Arm 86 x 15 x 9 brass, as `tools.hole_cutter`. The blade block must **slide**, 45 to 70 mm from the pin, with a clamp screw and a fine screw M4 (0.7 mm a turn). Today it is fixed at 51 | S-snip 1/4 in pin; rest E |
| Blade | 0.5 thick, 9 wide, 24.5 long, one-sided bevel, stands out 2.0 below the arm. Today's CAD blade is 1.1 thick | S-snip OLFA; 2.0 S-snip Lister |
| Board under the top | 400 x 400 x 24, 6 mm hole 15 deep in the middle | E |
| Chisel | existing `nomi_6` | |
| Depth gauge | brass foot 40 x 8 x 6, rod 2 dia | E |
| Channel | annulus 110 to 130 dia, 1.5 deep, score 0.3 deeper at each wall | this page |
| Walnut leaf | 160 x 160 x 3.0. Ring 7.8 x 2.0, radius 56.1 to 63.9 | C |
| Strips | 0.51 x 2.4, black maple. Lengths 347, 350, 404, 407. One 800 mm strip gives one inner and one outer | C |
| Pressing block | 150 x 150 x 12, clear acrylic so the ring stays in sight (Sevy uses plexiglass, S-snip) | E |
| Paper | waxed, 180 x 180 | E |
| Small plane | sole 100 x 40, iron 28 | E |
| Scraper | 120 x 60 x 0.8 | E |
| Hard block | 90 x 45 x 25 | E |

New kanji to check in the page font: 円 渫 環 嵌 均 輪. 渫う (sarau), to clear the bottom of a hole, is the word in 底渫鑿, the bottom-cleaning chisel (S-snip, JAANUS).

## Hazards

- The cutter blade and the chisel. Clamp the top, both hands behind the edge, free hand outside the circle.
- Dust. The Wood Database lists walnut, maple, spruce, rosewood, ebony and western red cedar as irritant and sensitiser (S). Respirator and vacuum when sanding or scraping; a paper mask is "better than nothing" (S, same site).
- Shell, if anyone chooses it. A lung disease from mollusc shell dust is recorded (S, Wikipedia). In a study of 26 shell sawyers 6 had it (S-snip, European Respiratory Journal 1997). Wet work, respirator, or buy it cut.
- Superglue: fumes, skin, and stains on bare spruce (S and S-snip). Not on our path.
- Solvents that others use to free a taped ring (naphtha, acetone) burn. Our path lifts it with a card.
- Go-bars can fly out. Eyes.

## Figures already in the project

| Figure | Where | Verdict |
|---|---|---|
| Channel 1.5 mm deep | process.json, stage 3 | **Confirmed**, all S-snip: four makers at about 1.5, range 0.7 to 1.9 |
| Pin 6 mm | same | **Confirmed** as reasonable: 1/4 in is 6.35 mm; others 3/16 in, 3/8 in and 10 mm (S-snip) |
| Rosette before final thickness | same, audit C1 | **Confirmed** as common practice. Not the only way |
| Wait 24 h, then level | process.json, craft.json | **Correct it.** 24 h is enough to touch it. Titebond says several days before planing or sanding. Use 24 h for the first planing and 72 h for the last |
| Tools: circle cutter, 6 mm chisel, scraper | process.json | **Add** a small plane, hard block, depth gauge, ring stock and strips. A scraper alone digs a ditch |
| 60 to 180 min | process.json, marked S | Plausible. The one figure behind it is 120 min in a shop that uses power tools, and it is an extract. Our hand path is 130 min, E |
| Hole 100 to 102 mm, clear of the rosette | process.json | **Confirmed** by arithmetic: 4 to 5 mm of spruce stays |
| Rosette 110 to 130 mm across | guitar.py | Plausible. Sets on sale run 108.7 to 146 and 115 to 138 mm (S-snip) |
| Inlay 0.6 mm deep | guitar.py | **Wrong for this procedure.** Make it 1.4 after levelling |
| Pearl ring with 36 waves | guitar.py | Not what this bench makes. Show the player's walnut ring |
| Herringbone rosette, 5-3/4 in across | bom.json | **Does not fit.** That is 146 mm; our channel ends at 130. Buy a walnut leaf 160 x 160 x 3 and two purfling strips instead |
| Six black maple strips, "four needed" | bom.json | Enough. Four for the binding, two for this ring |
| Fretboard covers 9 mm of the ring | audit_luthier.md | **Right on the centreline only**, and only from radius 56 out. The innermost 1 mm shows |
| One light turn 0.3 mm | Cut.h, E | Kept. No source found |

## Not known

- How hard makers press a rosette, the swelling of a strip in wet Titebond over time, the give of a scraper: no measurements found. All E.
- We found no page that gives a least thickness of spruce under a rosette. One Delcamp luthier's "at least 1.5 mm" is the depth of the rosette itself, not what lies under it.
- Whether walnut bleeds under shellac, and how much.
- The hardness of shell on the Janka scale. Do not simulate levelling a shell ring until someone finds it.
- Which way the fibres dive in the player's own two halves is only as good as `Cut::runout`.

## Sources

Opened: [Luthiers Forum 437227](https://www.luthiersforum.com/forum/viewtopic.php?p=437227) (play, swelling), [671095](https://www.luthiersforum.com/forum/viewtopic.php?p=671095) (strips, shellac, waiting), [677052](https://www.luthiersforum.com/forum/viewtopic.php?p=677052) (cutting rings), [562232](https://www.luthiersforum.com/forum/viewtopic.php?p=562232) (ring and strips, order), [Titebond Original](https://www.titebond.com/print/product/d4d28015-603f-4dfc-a7d9-f684acc71207), [Titebond on use](https://www.titebond.com/resources/use/glues), [Fine Woodworking forum](https://www.finewoodworking.com/forum/glue-problems), [Wood Database allergies](https://www.wood-database.com/wood-articles/wood-allergies-and-toxicity/) and [dust](https://www.wood-database.com/wood-articles/wood-dust-safety/), [Wikipedia, hypersensitivity pneumonitis](https://en.wikipedia.org/wiki/Hypersensitivity_pneumonitis). Also opened, little used: two pages of frets.com, the frets.com index, Wikipedia on nacre, a circle-cutter patent, lutherie.net, guitarsint.com.

Snippets only, never opened: James Lister, WoodyBlues, SHOJI, Jon Sevy, Liutaio Mottola, LumberJocks, MIMF, Delcamp, Acoustic Guitar Forum, umgf, two Google Groups threads, Luthiers Forum 46821, the Reverb build sheet, JAANUS, the finger study, the 1997 lung study. The network of this session blocks most of these sites. After four pages the Luthiers Forum began to show a visitor check, so we stopped there and did not try again. **Before release, a person should open Lister, WoodyBlues and Sevy and check the three sentences that rest on them:** the 1.5 mm depth, cutting in quarters, and the depth of the score below the floor.
