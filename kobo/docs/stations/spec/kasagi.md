# Kasagi: the neck blank 棹

Bench specification for the programmer. Guide text for the player: `kasagi.json`.

Marks: **S** on a page we opened (or a search snippet, and then it says so). **C** calculated here from sourced or project figures, sum shown. **E** our own estimate. Lengths in mm, angles in degrees, forces in N, unless a line says otherwise. The core uses metres: divide by 1000.

Reference model used for the test values: `<scratch>/team/kasagi_tmp/ref.py` and `ref2.py` (plain Python, no dependencies). Scratch space can be cleared, so everything needed is also written out below.

## 1. The path we chose, and why

| Question | Who does what | Our choice for a beginner |
|---|---|---|
| Scarf or one piece | Traugott saws necks from 4 inch mahogany (snippet only). Quinn and most hand tool teachers scarf (S quinn) | **Scarf.** The heel is 85 deep, so a one-piece block must be 85 thick and mostly becomes waste (C). A 23 board does it all, and every cut is within reach of a 240 ryoba |
| Which way round | Seam in the head: five builders in S designs. Seam under the fretboard: two (one says the grain is then strongest at the nut) | **Seam in the head.** Rod groove and fretboard lie in one solid piece, the headplate hides the seam in front, and nothing shows where the hand slides. Honest cost: from the nut to 39 behind it the grain still crosses at 14 degrees, exactly as in a one-piece neck (C) |
| Head angle | 14 (one builder), 15 (Martin, said by another builder), 13 to 17 (Quinn), 7.5 on nylon strings (S angles, S quinn) | **14**, as the project draws it |
| Stop the slide | End blocks (S quinn). Snipped brads (S brads). Salt (Fine Woodworking readers, snippet only; one dislikes salt left in a joint). Rub joint and progressive clamping (S designs) | **Two brads, two end blocks, snug, wait, tighten.** Brads sit outside the head outline and are sawn away |
| Rod | Two-way low profile, one-way, carbon | **Two-way low profile, 14 1/4 in**, already on the shopping list. No filler strip, shallow groove |
| Joint | Inserts, hanger bolts, barrel nuts, bolt bar, dovetail | **Two threaded inserts in a hardwood dowel glued across the pull.** The shopping list already has inserts. Barrel nuts are good too, but need cross holes that meet, and in one builder's own pull-out test a plain tenon with barrel nuts broke fairly easily, and a reinforced one held (S bolts) |
| Holes | Drill press, or by hand with two squares | **By hand, from the face, scrap clamped behind** (S drill) |

Five hand tools, one gesture each:

| id | 漢字 | Name | Gesture | Moment of success | Honest way to fail |
|---|---|---|---|---|---|
| `scarf` | 斜 | Cut the head slope | long pull along a line, with a lean | one shaving over both slopes, light gone | the side you cannot see drifts |
| `splice` | 継 | Glue the head | squeeze slowly, wait, squeeze | glue beads all round, lines still meet | it skates |
| `groove` | 芯 | Rod groove | push the plough along a fence | the rod drops in flush | too deep, or too wide |
| `tenon` | 枘 | Tenon and bolts | pare and slide, then turn the key | the shoulder closes with a soft stop | too fat, or overtightened |
| `peg` | 巻 | Outline and tuner holes | hold a drill upright by two squares | the bit slips into the scrap | lean, and a torn back |

## 2. Fixed geometry (C unless marked)

Neck frame as in `Neck.h`: x from the nut toward the bridge, z up from the neck face (fretboard side).

| Name | Value | Sum or source |
|---|---|---|
| `T` blank thickness | 23.0 | `Neck.h` starts the carve at .023. Quinn uses 7/8 in = 22.2 (S quinn) |
| `WB` blank width | 86 | head is 79.5 at its widest (`guitar.py` HEAD, -39 to +40.5) + 2 x 3.25 to spare |
| Blank length | 864, say 900 | shaft 25 + 357.8 + 92.2 = 475, head 113, three heel blocks 3 x 92 = 276 |
| `A0` | 14 | `HEAD_ANGLE` |
| Run of the slope `L0 = T / tan A0` | 92.2 | 23 / 0.2493 |
| Slope length `S0 = T / sin A0` | 95.1 | 23 / 0.2419 |
| Glue area `S0 x WB` | 8176 mm² | |
| Length lost per mm planed off the slope | 4.13 | 1 / sin 14 |
| Step on the face per mm of slip | 0.242 | sin 14 |
| Head wood, headplate, total | 12.9, 1.8, 14.7 | `guitar.py`: slabs -14.5 to -1.6 to +0.2 |
| Seam on the face, under the plate | 95 from the nut line, along the head | |
| Seam on the back of the head | 43 from the nut line, along the head | x = -(23 - 12.9/cos14)/tan14 = -38.9, z = -23 |
| Seam that remains after thinning | 53 long | 12.9 / sin 14 |
| Tenon | 19 wide, 25 long, z -9 to -67 | `guitar.py`: 19 x 26 x 58 with 1 buried |
| Mortise (neutral, from waku) | 19.1 wide, 27 deep | leaves 14 of the 39.4 block for bolts |
| Bolt centres | z -24 and -54 | E, 15 and 13 from the tenon ends |
| Shoulder tilt | 1.20 degrees, 1.7 over 80 | `NECK_TILT`: dome 3.915 + 9 + .65 - 6.4 - 1.15 = 6.02 over 287.4 |
| Rod | 362 long, starts at x = 27, ends at 389 | 14.25 in (S hotrod, snippet). End is 6 past the tenon, as one Martin specialist describes (S rodlen, "about 1/4 in") |
| Rod nut end | last 54, 9.5 wide | 2 1/8 in, 1/4 + 2 x 1/16 in (S channel, snippet) |
| Tuner holes | 10.0, at 44, 86, 128 from the back of the nut | `TUNERS`, `post()` |

## 3. Tools

Common rules. One hand. Mouse: drag, and hold the button for pressure. Pad: left stick aims, right trigger is pressure 0..1 (`p`), a face button turns the work over or changes the job. `shopMin` counts bench minutes. Every tool keeps a stack of snapshots: **undo** restores the state before the last gesture. It is free in the sim and writes one line in the log. After a glue-up, undo is allowed until the player leaves the tool. A real bench has no undo, and the master may say so once.

---

### 3.1 `scarf` 斜: mark, saw, plane

**Sees and does.** The board stands on edge in a vice, a bevel lies next to it. (a) *Mark*: drag the second pencil line along the board; the diagonal follows. Only the ruler shows a number, not the angle; laying the bevel on the line shows light if it is wrong. (b) *Saw*: pull the ryoba. The stick leans it left or right. The kerf shows on the near edge only. A button turns the board round. (c) *Plane*: the pieces are stacked, slopes in one plane; drag from the far end to the near end. Where the drag starts and stops is where the iron cuts.

**State**

| Variable | Unit | Start |
|---|---|---|
| `L` run of the slope | mm | unset, player sets 50 to 110 |
| `d` depth of the cut along the slope | mm | 0 |
| `e[2]` kerf off the line, face 0 and face 1, + means into the good wood | mm | 0, 0 |
| `th[2]` heading of the kerf | rad | 0, 0 |
| `seen` which face you look at | 0/1 | 0 |
| `B` drift on the hidden face (seeded) | rad | uniform -0.012 to +0.012 (E) |
| `h[3][21]` height over a 190 long, 86 wide surface, three lanes | mm | from `e`, plus 0.08 saw marks (E) |

**Laws**

1. `angle = atan(T / L)` (C). 1 mm of error in `L` is 0.14 degrees.
2. One pull is about 20 s of real sawing. `dd = 3.2 * p`, `d += dd`, `shopMin += 0.33` (C: 95 mm in about 10 minutes by hand, S sawing: 9.5 mm a minute).
3. For each face `f`: `target = 0.040 * lean + (f == seen ? 0 : B * (p > .85 ? 2 : 1))`; `th[f] += (target - th[f]) * (1 - exp(-dd / 12))`; `e[f] += th[f] * dd` (E, all three constants). A deep blade is held by its own kerf, so steering answers slowly. The hidden face drifts, twice as fast under a heavy hand.
4. Turning the board: `seen ^= 1`, `shopMin += 0.5`.
5. The slope that results: extra angle `= atan((e_end - e_start) / S0)`, 0.60 degrees per mm (C).
6. Plane, one stroke on lane `l` between `u0` and `u1` (0..1): the sole is stiff and rides on the upper hull `H` of the lane, as in `Shop.h::plane`. `h = min(h, H - t - dip)` for u0 <= u <= u1, with `t` = 0.08 (E, 0.03 to 0.12 selectable). `dip` = 0.03 at an end if the weight is on the wrong end of the plane there (front as it starts, back as it leaves is right), falling to 0 over the first or last 20% (E). `shopMin += 0.15`.
7. What the hand finds: `gap` = largest distance under a straightedge pressed at the middle of the glue half (u = 0.75), over u 0.5 to 1. `lean = (mean lane 3 - mean lane 1)`, read with the square.

**Limits**

| Fault | Threshold | How the player notices in time |
|---|---|---|
| Hidden drift | `e` over 0.5 caution, over 1.5 fail (E) | turn the board; the kerf is off the pencil line; the saw pulls to one side (rumble grows on that side with `th[hidden]`) |
| Cut into the good wood | cost `4.13 * max(e)` mm of length; more than 15 eats the spare (C) | the bench shows the nut line moving when you plane |
| Wrong angle | under 13 or over 17 caution (S quinn) | the bevel shows light |
| Hump | `gap` over 0.05 caution, over 0.2 fail (E) | paper window behind the straightedge, light grows with `gap`, visible from 0.01 (same rule as `shoot`) |

Clamps can close only a little: a 23 thick piece under 1 MPa bends about 0.1 (C: 5 q L^4 / 384 E I with q = 86 N/mm, L = 95, E = 11 GPa, I = 87200 mm^4).

**Master.** "You see one line. The saw follows two." / "Turn it round every inch." / "The plane has stopped cutting in the middle. Good. Now take one long one."

**Expert time:** 50 minutes (E). The saw cut alone about 10 (S sawing).

Second use of the same gesture: after the glue-up, saw and plane the back of the head from 23 to 12.9. State `headT`, start 23, each stroke 0.15 after one saw cut that leaves 1.5. Stop at 12.9. The seam comes to the surface 43 behind the nut line as the plane reaches it: a line of a different colour walks across the wood. A lovely thing to see, and a free check of the glue.

---

### 3.2 `splice` 継: glue without sliding

**Why it slides (this is the lesson).** The clamps press on the two outer faces of the head and neck. Those faces are parallel to each other and lie 14 degrees off the glue seam. So a clamp force `F` also pushes along the seam with `F tan 14 = 0.249 F` (C). Dry wood on dry wood holds that: friction tables give 0.25 to 0.5 (snippet only, engineering tables). Wet glue does not. That is why the dry rehearsal feels safe and the real one skates. Builders describe exactly this (S designs: "really wants to slide").

**Sees and does.** Two pencil lines cross the seam. The hand sets the piece down (stick places it; with brads it clicks into place). The glue brush covers the slope. Then the trigger is the clamp screw. The clock runs. The lines drift apart while you watch, if you squeeze too soon. Squeeze-out beads show where pressure is.

**State**

| Variable | Unit | Start |
|---|---|---|
| `t` time since the glue went on | bench minutes | 0 (1 second of play = 15 s) |
| `spread` share of the slope covered | 0..1 | 0 |
| `F` clamp force, all clamps | kN | 0, max 9.1 with three bar clamps |
| `u` slip along the slope, `yaw` | mm, mrad | 0, 0 |
| `brads` | 0..2 | 0 |
| `block` end stops set | bool | false |
| `tFull` time when pressure reached 0.86 MPa | min | none |

**Laws**

1. Friction: `mu(t) = 0.10 + 0.25 * (1 - exp(-t / 4))` (E; the 4 minutes sit on the maker's open time of 4 to 6 minutes, S tb).
2. Hold: `H = 0.115 * brads + (block ? 5 : 0)` kN. Brad: bearing 32 MPa x 1.2 x 3 mm = 115 N (E, sum shown). Block: E.
3. `X = F * (tan(A) - mu) - H`. If `X > 0`: `u += 3.2 * X * dt` mm, dt in minutes (E). `yaw += 0.3 * X * aim * dt`, with `aim` -1..1 the clamp's distance from the centreline (E).
   Consequences (C): two brads on fresh glue hold up to 1.54 kN. After 3.64 minutes `mu` passes tan 14 and nothing slides any more, however hard you squeeze.
4. Pressure `P = F / 8176 mm²`. The maker asks for 125 to 175 psi, 0.86 to 1.21 MPa, for medium woods (S tb): 7.0 to 9.9 kN (C). One aluminium bar clamp gives 680 lb = 3.0 kN, and hands differ by a factor of two (S clamps). Three clamps: 9.1 kN.
5. Quality of the joint `k = qt * qg * spread`.
   `qt` = 1 if `tFull` <= 10; falls to 0.8 at 15; then 0.05 less per minute, floor 0.3 (E, around the maker's 10 to 15 minutes in all, S tb). If full pressure never comes: `0.8 * min(1, P / 0.86)`.
   `qg = max(0.2, 1 - max(0, gap - 0.05) / 0.3)` (E).
6. Safety under the strings: `SF = 8.48 * k / 1.47`. 8.48 MPa is the shear strength of mahogany (`strength.json`, USDA). 1.47 MPa (C): 714 N x 15.75 mm lever at the nut = 11.2 N m, over a section 50 x 14.7 gives 6.2 MPa in bending, times sin 14 cos 14. Good joint: `SF` = 5.8.
7. Cure: clamps off after 30 to 60 minutes if nothing stresses the joint, no load for 24 hours (S tbq). `k` counts in full only after 24 h; at 1 h use 0.5 (E).

**Limits**

| Fault | Threshold | How the player notices in time |
|---|---|---|
| Slip | `u` over 0.5 caution, over 3 start again (E) | the pencil lines part; a slow stick-slip rumble; undo or lift while `t` < 6 |
| Head to one side | 1 mrad = 0.19 at the end of the head (C); over 3 mm eats the spare width | sight down the string line |
| Starved or late | `SF` under 4 caution, under 2 fail (E) | no beads on one side, or the glue has gone matt before the clamps are on |
| Strings on before 24 h | the seam creeps | the calendar |

The heel stack uses the same squeeze with no slope, so it does not slide: three blocks 23 thick make 92 with the neck, 85 is needed. The only choice is the arrow for the grain. One arrow reversed: in `carve` and `set`, strokes against that block tear (or, if that is too much work, one line from the master). The headplate is the third squeeze: a flat block, tape so that it does not stick, wedge angle zero.

**Master.** "It moved. Stop. Squeezing harder makes it worse." / "Snug. Now wait. Listen to the rain for four minutes."

**Expert time:** 70 minutes of hands for the three glue-ups (E), and one night each for the head and the headplate (`process.json` waits 12 h).

---

### 3.3 `groove` 芯: the truss rod

**Sees and does.** The neck lies face up. First chop the pocket at the nut end (short taps with the trigger, chisel upright). Then push or pull the grooving plane along the neck; sideways stick keeps the fence against the edge. Curls come up. At any time, drop the rod in and lay the straightedge over it.

**State**

| Variable | Unit | Start |
|---|---|---|
| `g[24]` depth, stations from x = 27 to 383 | mm | 0 |
| `w[24]` width | mm | 6.35 |
| `stop` depth stop | mm | 9.5, player sets it |
| `nutW` width over the last 54 | mm | 6.35, must reach 9.5 |
| `rodH`, `rodW` measured from the rod | mm | 9.5, 6.35 (S hotrod, snippet) |
| `bed` silicone in the groove | bool | false |

**Laws**

1. One drag is three real passes: `g = min(stop, g + 0.75 * p)` over the length covered; `shopMin += 1` (E; iron set 0.25). Not possible in the first 45 until the chisel has opened them: each chop `g += 1.0 * p`, `shopMin += 0.6` (E).
2. Fence: if the sideways push away from the fence `s > 0.35`: `w += 0.15 * (s - 0.35)` (E).
3. Seat: `proud = max(0, rodH - min g)`; `low = max(0, max g - rodH)`; side play `= max(w) - rodW`.
4. Wood behind the rod after carving: `14.6 - g` at fret 1, `17.0 - g` at fret 10 (C, from `Neck::depthGoal`).
5. Looseness `rodLoose = max(low, side play)`; with `bed`, looseness up to 0.5 counts as 0 (E; the method is S bed).

**Limits**

| Fault | Threshold | How the player notices in time |
|---|---|---|
| Rod stands proud | `proud` over 0 | the straightedge rocks on it |
| Low | over 0.3 caution (E) | light under the straightedge |
| Too deep | less than 4 mm left at fret 1 (`g` over 10.6) caution, less than 2.5 (`g` over 12.1) fail (E). One real neck broke with under 1 mm left (S burst, snippet) | the curls change sound; the calliper; a bar on the edge of the neck shows the wood left |
| Too wide | side play over 0.3 (E) | the rod clicks when you tap the back |
| Nut end will not go in | `nutW` < 9.5 | it stops 54 short |

What depth does **not** do: change the bow. We ran `Neck.h` with the groove at 9.5, 10.15 and 12.0: bow under the strings 0.211, 0.211 and 0.214, stiffness at mid neck 452, 449 and 440 N m² (C). Say this. It is a surprise and it is true.

**Master.** "Measure the rod, not the drawing." / "There are five millimetres behind it. Remember that when you carve."

**Expert time:** 70 minutes (E).

---

### 3.4 `tenon` 枘: saw, pare, bolt

**Sees and does.** The heel stands up in the vice. Saw the shoulders, then the cheeks, with the saw rules of 3.1 on a 25 deep cut. Pare the cheeks with short pushes. Slide the neck into the block with the stick: the push comes back as rumble. Then the key: turn the trigger slowly. The handle turns freely, meets the shoulder, and stiffens.

**State**

| Variable | Unit | Start |
|---|---|---|
| `tw` tenon width | mm | 19.8 as sawn |
| `mw` mortise width | mm | 19.1, or from waku |
| `sh[4]` wood standing proud of the shoulder line: top left, top right, heel left, heel right | mm | from the saw, about 0.1 to 0.6 |
| `dowel` | bool | false |
| `insLean` insert out of square | deg | from the drill |
| `Tq` torque on each bolt | N m | 0 |
| `strip`, `crush`, `split` | bool | false |

**Laws**

1. Paring: 0.05 per pass per cheek (same `PARE` as `Neck.h`), `shopMin += 0.5`.
2. Fit: `c = mw - tw`. Push to slide it in: `15 + 1750 * max(0, 0.10 - c)` N (E). Below 60 N it slides by hand, so `c` >= 0.075.
3. Swing while the bolts are loose: `c / 25 * 287.4`: 0.1 of play is 1.1 at the saddle line (C).
4. Bolt: preload `N = Tq / (0.25 * 0.00635)` N (standard screw formula; K = 0.25 is E, 0.2 to 0.3 is usual). 1 N m gives 630 N. The key turns freely until the shoulder closes, then `Tq` rises 1 N m in the next 0.1 turn (E).
5. What the strings ask: 714 N, 10.75 above the neck face at the joint, 7.7 N m about the top edge of the body. Shared by depth: `F = M z / (z1² + z2²)`: 119 N on the lower bolt, 53 N on the upper (C). A builder says the same in words (S bolts: "There really isn't a lot of mechanical force").
6. What ruins it:
   - insert in bare end grain strips at 2.9 N m. (C from the lag screw formula, 125.4 G^1.5 D^0.75 L with 3/4 for end grain, snippet only; G .50, D 9.5, L 12.7 gives 2.3 kN; K 0.2.) An insert is not a lag screw, so treat the number as E.
   - in a maple dowel: 5.5 N m by the same sum.
   - a 19 washer starts to crush the block at 2.6 N m (C: 8.3 MPa x 245 mm² = 2.0 kN; 8.3 is a low-confidence figure in `strength.json`).
   3 N m is only 50 N on the long arm of a key. Hands can do that without noticing.
7. Bolts too loose: if `N` < 119, the joint opens by `0.3 * (1 - N / 119)` at the lower bolt (E), the neck tips by that over 54, the fret plane drops at the bridge by 287.4 times the tilt and the action at fret 12 grows by half of it. No torque at all: 1.6 and 0.8 (C).

**Limits**

| Fault | Threshold | How the player notices in time |
|---|---|---|
| Too fat | push over 60 N; at `c` < -0.10 the block splits if driven (E) | rumble climbs while the tenon stands still; two shiny marks on the cheeks show where it rubs |
| Too thin | `c` over 0.30 (E) | it rocks. Glue a shaving on each cheek |
| No dowel | strips from 2.9 N m | the key gets heavier, then suddenly lighter |
| Overtight | caution at 2.0, crush at 2.6, strip with dowel at 5.5 | the washer sinks and leaves a ring; the master speaks at 2.0 |
| Loose | under 0.8 caution, under 0.2 fail | feeler gauge goes in under the shoulder |
| Insert leans | over 1.7 degrees (C: 0.79 play in an 8 mm hole over 26) | the bolt will not start by finger |

**Master.** "Slide, do not drive." / "Thumb and finger. That is enough for a guitar." / (after stripping) "The wood gave way, not the bolt. Dowel, glue, tomorrow."

**Expert time:** 290 minutes with the dowel and the inserts (E, the rest of the 480 in `process.json`).

---

### 3.5 `peg` 巻: outline and six holes

**Sees and does.** Outline first, with the turning saw (the gesture of `rim`, no new law: stay 1 outside, then file). Then the drill: the stick holds it upright, the trigger turns and presses. Two small squares stand beside the bit, one seen from the front and one from the side. The tip wanders like a real hand.

**State (per hole)**

| Variable | Unit | Start |
|---|---|---|
| `px, py` centre off its mark | mm | 0 with an awl dimple, plus noise 0.15; without 0.8 (E) |
| `z` depth | mm | 0, wood is 14.7 |
| `tx, ty` lean | deg | 0, drifts with noise 0.4 per second (E) |
| `backed` scrap clamped tight | bool | false |
| `tear` splinter at the back | mm | 0 |

**Laws**

1. Feed `f = 0.05 + 0.35 * p` mm per turn, 1.5 turns a second, `z += f * turns` (E).
2. Lean: `tx` moves toward 6 degrees x stick, but only the first 4 mm of depth can change it; after that the hole guides the bit (E). Exit shift `14.7 * tan(lean)` = 0.26 per degree; gap under a 12.8 washer `12.8 * tan(lean)` = 0.22 per degree (C).
3. Breaking through: when less than 1.5 is left, `f` > 0.12 and not `backed`: `tear = 40 * (f - 0.12)` (E). With backing: 0 (S drill: the scrap supports the fibres).
4. The other way (S drill): when the tip just shows, stop, turn over, finish from the back. The tip shows with about 2 left (E).
5. At the two holes nearest the nut the seam runs out at the back: the layer there is 0 to 2.5 thick across the hole (C). Double `tear` for those two if `SF` of the seam is under 4 (E).

**Limits:** lean over 1.5 caution, over 3 fail (E). Place over 0.5 caution, over 1.5 fail (E). `tear` over 1 caution, over 4 shows beyond the tuner body (E). Wood to the edge under 4 caution (one builder's figure for maple is 4 to 5, S edge).

**How the player notices:** the bit leaves the square before it leaves the mark; the shavings turn from black (headplate) to red (mahogany); a pencil dot shows through the light just before the tip does.

**Master.** "Look at the squares, not at the hole." / "Almost through. Now press less."

**Expert time:** 180 minutes with outline and tuner test (`process.json`).

---

Hands in all: 50 + 70 + 70 + 290 + 180 = 660 minutes, the low end of the two steps in `process.json` (480 + 180).

## 4. What carries forward

New struct, all fields neutral by default. **Neutral means byte for byte what the simulator does today.**

| Field | Neutral | From | Where it goes and how |
|---|---|---|---|
| `rodDeep` | .01015 | `max(g)` | `Neck::ROD_DEEP` becomes a member. It moves the depth at which `carve` breaks through (`rodDeep + .0006`) and the channel in `stiffness`. A good groove gives .0095 to .0098 and leaves the carver 0.4 to 0.6 more. Text in `mentor` ("Only about 4 mm of wood covers the rod") should print the real figure |
| `rodW` | .0056 | `max(w)` | width of the channel in `stiffness` |
| `rodLoose` | 0 | law 3.3.5 | over .0003: a rattle on strings 6 and 5 in `play` and in Setup, unless bedded. Advice: the rubber cement cure. No effect on pitch or bow |
| `gap0` | today's random draw, -0.4 ± 0.5 mm | shoulders | `gap0 = .00175 + ((top left + top right) - (heel left + heel right)) / 2 * TO_SADDLE / HEEL_H`. Shoulders cut on the line give 1.75. The heel end 0.6 proud gives -0.4: today's average |
| `side0` | today's random draw, ± 1.6 ± 0.6 mm | shoulders | `side0 = ((sh right) - (sh left)) * TO_SADDLE / CHEEKS`, each side the mean of its two corners. 0.23 of difference gives 1.6. Check the sign against `sideways()` with a unit test |
| `boltTq` | 1.0 | `Tq` | Setup: subtract the drop of law 3.4.7 from `saddleGap()` once the strings are at pitch. Creak when picked up. Advice: snug the bolts, then measure again |
| `scarfSF` | 5.8 | law 3.2.6 | Setup `wind`: at full pitch, `SF` < 1.6 opens the seam within a week (wood carries about 60% for years, S usda in `setup.json`), `SF` < 1 at once. Never surprise the player: `mentor` warns on this bench and before the first string |
| `headDeg` | 14 | `angle` | bend of the strings over the nut. At 14: 15.1, 14.6, 14.4 degrees for the three posts; at 10: 11.5, 10.8, 10.6; at 7.5: 9.3, 8.5, 8.2 (C). One builder calls 5 enough (S angles), so no buzz from this over the whole range. Only the drawing and one note from the master |
| `headYaw`, `step` | 0, 0 | `yaw`, `u` | drawing only, after the outline is recentred |
| `post[6]` offsets and lean | 0 | `px, py, tx, ty` | `DATA.posts`. Clearance between the A string and the windings on the low E post: `2.16 - 0.997 * (mm the E post sits too far in)`. Under 1.5 a note, under 0 the strings rub: string 5 keeps going off pitch in Setup |
| `tear`, `tunerLean` | 0, 0 | peg | grade and mentor only |

A player who skips this bench gets the neutral struct, the existing random heel, and nothing changes.

Not modelled on purpose: moisture in the seam, the weight of the head, the sound of different joints. We found no measurement that supports a number.

## 5. Test cases

Tolerance is absolute unless marked %.

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | `angle(L = 92.2)` | 14.01 deg | 0.05 |
| 2 | `angle(57)`, `angle(80)`, `angle(100)` | 21.97, 16.04, 12.95 | 0.05 |
| 3 | Saw, B = +0.012, p = 0.7, no turn, no lean, until d >= 95.07 | `d` 96.3, seen face 0.00, hidden face 1.02 | 0.05 |
| 4 | As 3 with B = -0.012 | hidden face -1.02 | 0.05 |
| 5 | As 3 with p = 1.0 | hidden face 2.05, 9.9 min | 0.1, 0.4 |
| 6 | As 3, board turned every 24 mm, lean corrects what is seen (`lean = clamp(-(e * 0.10 + th) / 0.04, -1, 1)`) | both faces under 0.15 | bound |
| 7 | Plane a flat surface, 10 full strokes, t = 0.08, right pressure | lowered by 0.80, `gap` 0.00 | 0.005 |
| 8 | As 7 but weight left on the front as the plane leaves | far end 0.30 lower, `gap` 0.30 | 0.02 |
| 9 | Surface hollow by 0.30, full strokes | `gap` under 0.02 after 4 strokes | 1 stroke |
| 10 | Splice, no brads, no blocks, F = 8 t up to 8 kN | slip 4.25, step 1.03 | 5% |
| 11 | As 10 with two brads | slip 2.04 | 5% |
| 12 | As 10 with end blocks, or with wedge blocks (angle 0) | slip 0 | exact |
| 13 | Two brads, F = 1.2 for 4 min, then +4 kN a minute to 8 | slip 0, `tFull` 5.5, `k` 1.0, `SF` 5.8 | 0.1 |
| 14 | Two brads on fresh glue: largest F with no slip at t = 0 | 1.54 kN | 0.02 |
| 15 | Time at which nothing slides at 14 deg | 3.64 min | 0.05 |
| 16 | Two brads, one clamp, F = 3.02 from minute 4 | P 0.37 MPa, `k` 0.34, `SF` 2.0 | 0.05 |
| 17 | Full pressure only at minute 18 | `k` 0.65, `SF` 3.8 | 0.05 |
| 18 | As 13 with `gap` 0.20 | `k` 0.50, `SF` 2.9 | 0.05 |
| 19 | Groove 9.5, 10.5, 12.0: wood left at fret 1 | 5.1, 4.1, 2.6 | 0.01 |
| 20 | Groove by 0.9 pressure to a stop of 9.5 | 15 drags, never below 9.5 | exact |
| 21 | `Neck` with `rodDeep` .0095 and .0120, carved on the line | bow difference under 0.005; carve breaks through 2.5 mm deeper with the first | 0.1 |
| 22 | Tenon `c` = 0.10, 0.00, -0.05: push | 15, 190, 278 N | 1 |
| 23 | Torque 1.0, preload | 630 N | 1% |
| 24 | Torque 0, 0.1, 0.2: drop at the saddle line | 1.60, 0.75, 0.00 | 0.03 |
| 25 | Torque 3.0 without dowel; with dowel | strips; holds, but the washer crushes | exact |
| 26 | Shoulders on the line; heel end 0.6 proud | `gap0` 1.75; -0.41 | 0.01 |
| 27 | One side of the shoulder 0.2 proud | abs(`side0`) 1.37 | 0.01 |
| 28 | Drill, f = 0.30, 1 mm left, no backing; backed; f = 0.10 | tear 7.2; 0; 0 | 0.05 |
| 29 | Lean 1, 2, 3 deg | exit shift 0.26, 0.51, 0.77 | 0.01 |
| 30 | E post 0, 0.5, 1.0 too far in | A string clearance 2.16, 1.66, 1.16 | 0.02 |
| 31 | Neutral struct, seeds 1 to 40 | `Neck` and `Setup` results identical to today | exact |

## 6. Grade (six checks)

1. Head 14 ± 1 degrees and no light under the slope (`gap` <= 0.05).
2. Seam tight and straight: `SF` >= 4, slip <= 0.5, head within 1 of the centreline.
3. Rod flush to 0.3 low, turns both ways, no rattle, at least 4 of wood left at fret 1.
4. Tenon slides by hand (push <= 60 N) and does not rock (`c` <= 0.30). Doweled.
5. Bolts between 0.8 and 1.5 N m, nothing crushed, shoulders closed.
6. Six holes: lean <= 1.5, place <= 0.5, clean at the back.

Do **not** grade the neck angle here. That is the job of `set` on the next bench. Saw the shoulder a hair proud and let that bench pare it. A master who saws it perfectly arrives there with nothing to do, and that is a fine reward.

## 7. Parts and tools for CAD

Already modelled and usable: `ryoba`, `dozuki`, `kanna`, `nomi_*`, `mawashibiki`, `kiridashi`, `kebiki`, `genno`, `sashigane`, `straightedge`, `scraper`, `digital_caliper`, `allen_key`.

New (sizes E unless marked):

| Part | Size |
|---|---|
| Board, marked and in two states (whole, cut) | 900 x 86 x 23 |
| Short piece and long piece, slope 95.1 | from section 2 |
| Heel blocks, 3 | 92 x 60 x 23, arrow in pencil |
| Sliding bevel, jiyūgane 自由矩 | stock 110 x 18 x 10, blade 130 x 16 x 1.5, brass screw |
| Bar clamp | bar 300 x 25 x 6, jaw reach 80, screw 12 thick, wooden handle |
| End block, 2 | 90 x 40 x 40 |
| Brads, 2 | 1.2 thick, 3 standing proud |
| Grooving plane, kikai jakuri 機械決り | body 240 x 45 x 40 oak, iron 6.35, fence of steel, brass depth screw. Real ones run 3 to 15 wide and about 12 deep (S jakuri, snippet) |
| Truss rod | 362 x 6.35 x 9.5, nut end 54 x 9.5 x 9.5 (its height: unknown, measure one), 4 mm hex socket |
| Threaded insert, 2 | 9.5 thick, 12.7 long, 1/4-20 inside |
| Bolt, 2 | 1/4-20 x 38, socket head 9.5 across, 6.35 high |
| Washer, 2 | 19 across, 7 hole, 1.5 thick |
| Dowel | 12.7 x 60 maple, glue groove 1.5 |
| Brace, kuriko 繰子 | sweep 200, length 330, wooden head |
| Brad-point bits | 3 and 10, 120 long, centre tip 2 |
| Awl, kiri 錐 | 3 tip, 200 handle |
| Two small squares | 75 x 50 |
| Neck states | shaft with groove, heel stack rough, heel with tenon, head rough, head shaped, head drilled |

## 8. Hazards

- Saw and plane: clamp the work, both hands behind the edge. The feather end of the slope cuts skin.
- Clamps at 3 kN each throw loose blocks. Rehearse dry.
- Drilling: a grabbing 10 bit turns the whole neck. Two clamps. Glasses.
- Chisel in the groove: it can leave the end of the groove. No hand in front.
- Dust: mahogany, rosewood and ebony irritate and can sensitise. Respirator, extraction, nothing blown about.
- A steel brad left in the path of a plane or a saw breaks an edge and can throw a chip.
- The glue maker writes that this glue is not for structural or load-bearing use (S tb). Guitar makers use it for this joint all the same, and the calculated load is a sixth of what the wood carries. Tell the player to keep a guitar out of a hot car: at 150 °F overnight the maker's own test falls from 3600 to 1600 psi (S tb).

## 9. Figures already in the project

**Confirmed**

| Figure | By |
|---|---|
| Head angle 14 | one builder uses 14, Martin 15 by another's account, Quinn 13 to 17 (S angles, S quinn) |
| Tenon 19 x 25 x 58, heel 18 longer | forum survey: mostly 3/4 in wide, 15 mm to 1 in long, stopping about 1/2 to 3/4 in short of the heel (S survey) |
| Two bolts, no glue on the tenon | S bolts, S dowel ("2 1/4 20 bolts will do very well") |
| Tuner hole 10, post 6 | Grover 102 listings: 25/64 in or 10 mm, post 6 mm (snippets only) |
| 21.0 thick at fret 1 with the board | one builder's standard is .825 in = 20.96 (S bed) |
| Hole centres 12 and 14 from the edge | 7 and 9 of wood left, more than the 4 to 5 one builder accepts in maple (S edge) |
| A string clears the low E post by at least 1.5 | 2.16 (C) |
| 0.1 at the heel end = 0.36 over the bridge | C, matches the existing test |
| Rod end near the body joint, reached through the soundhole | S rodend, S rodlen |

**Wrong or in conflict**

1. **The rod in the CAD is not the rod on the shopping list.** `guitar.py` draws 392 x 5.6 x 9.5. The BOM rod is 14 1/4 in = 362 and needs a channel 6.35 x 9.5 (snippets only). 5.6 (7/32 in) belongs to StewMac's standard rod, which needs 11.1 of depth, not 9.5 (snippet only). Draw 362 x 6.35 x 9.5 from x = 27 to 389.
2. **The slot in the top is too narrow** for that rod's nut end: `guitar.py` line 80 cuts 6.4 wide, the nut end is 9.5 wide over its last 54, which reaches 31 into the body. Make it at least 10 wide there. The slot in the neck block (6.4) needs the same. For the waku and box benches. The fretboard hides it.
3. **`ROD_DEEP` 10.15** is 0.6 deeper than the BOM rod needs. Harmless as a neutral, but the text "about 4 mm" is 5.1 with a good groove.
4. **The neck blank on the shopping list does not fit.** It is one piece, "about 4 x 3 x 23-24 in". Three inches is 76 and the head is 79.5 wide, so it would need ears glued on. It is also the wrong shape for a scarf. For this bench: a board 23 x 90 x 900 (0.87 board feet, C). Price: unknown.
5. **The BOM cuts the rod slot with a trim router.** By hand it is a grooving plane or plough with a 6.35 iron, and a 6 chisel. Add one of them, a 4 mm key, and a 12.7 maple dowel.
6. Two forms of the angle: StewMac's 1.5 to 2 degrees (snippet, in `craft.json`) and our 1.20. Both can be right. Ours follows from this dome and this bridge.
7. The scarf guide we learned from prints 2.5 in of run on 7/8 in wood. That is 19.3 degrees, not the 15 in its text (C). We use 92 on 23. Do not copy its numbers.

**Could not confirm**

- How hard to turn neck bolts. No page gave a torque. 0.8 to 1.5 N m is ours.
- Pull-out strength of a threaded insert in mahogany. Only a borrowed lag screw formula.
- Friction of wet glue. We found no figure. 0.10 is ours, chosen so that fresh glue slides and four-minute glue holds.
- Greatest head thickness for a Grover 102. The listings give a post 28 long and bushings of 10 to 14.6, and they disagree. Hold one against 14.7 mm of wood.
- Height and depth of the nut end of the low-profile rod. StewMac mentions reaming to 7/16 or 3/8 in on two pages (snippets). Measure the rod.
- `ROD_NM` = 9 per turn stays an estimate. Nothing we read measures it.
- Strength of wood at 14 degrees to the grain. With Hankinson's formula (S, Wikipedia) and a cross-grain share of 4 to 10% (E) it is 25 to 65% of straight wood. The spread is too wide for the game to use, so only the shear on the seam is used.

## 10. Open questions for the architect

- Who cuts the mortise? The written step puts it here. We suggest waku cuts it (width and depth carry in as `mw`), and this bench fits the tenon to it.
- Do tasks with borrowed gestures (heel stack, headplate, thinning the head, outline) get their own moment, or run as a second and third use of `splice`, `scarf` and `peg`? We suggest the second: the player does them by hand, and no new physics is needed.
- `kasagi.json` holds the two keys that were asked for. `setup.json` has a third, `note`. If the generator needs one: "Steps marked as ours are our own estimate. Pages marked snippet only are ones we could read only as a search result. No working luthier has checked this page, so try each step on scrap first."

## 11. Sources

Opened: the pages in `kasagi.json` not marked "snippet only", plus these: [Wikipedia, Hankinson's equation](https://en.wikipedia.org/wiki/Hankinson's_equation), [Luthiers Forum, barrel nuts and reinforcement](https://www.luthiersforum.com/forum/viewtopic.php?p=639600), [the same, pull-out test](https://www.luthiersforum.com/forum/viewtopic.php?p=605686), [bits for tuner holes](https://www.luthiersforum.com/forum/viewtopic.php?t=21391), [cutting truss rod slots](https://www.luthiersforum.com/forum/viewtopic.php?t=4868), [grain of the neck block](https://www.luthiersforum.com/forum/viewtopic.php?t=25948), [Hill Guitar on rod adjustment](https://www.hillguitar.com/post/tech-notes-truss-road-adjustment).

Snippets only, used in the text above: Engineers Edge on lag screw withdrawal, engineering tables for wood friction, StewMac on neck joints (tenon 5/8 in, mortise 3/4 in deep), Frets.com on Jeff Traugott.

We read the scarf guide and the drilling guide directly. All other pages came through a tool that summarises them: the figures quoted here were in those summaries and were not checked against the raw page by eye. Not reachable from here: cumpiano.com (the best hand method for a scarf and for the barrel nut joint), madinter.com, frets.com without www, lutherie.net with www. Those hosts have to be allowed in this environment's network settings before anyone can read them.
