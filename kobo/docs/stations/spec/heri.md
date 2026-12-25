# heri: binding 縁

Bench specification for the programmer. Player text is in `heri.json`. Units are millimetres, newtons, degrees and minutes unless a line says otherwise. The core works in metres.

Marks: **S** on a page we opened. **S-snippet** only seen in a search result. **C** calculated, sum shown. **E** our own estimate, nothing published was found.
No working luthier has checked this. Every rate at which a hand tool removes wood is E, tuned so that a careful hand succeeds and a careless one fails for the real reason.

## 1. Where it sits

After the box is closed, before the neck is fitted. Five tools, in this order.

| Tool | Gate | Expert minutes (E) | Then wait |
|---|---|---|---|
| `lip` 払 | both plates glued, 24 h | 40 | |
| `graft` 楔 | none | 60 | 24 h before it is levelled |
| `ledge` 決 | `lip` within 0.3 all round, graft levelled | 150 | |
| `cord` 締 | ledges cut | 110 | 12 h after the dry fit, 8 h between plates |
| `scrape` 面 | 24 h after the last glue | 60 | |

Total 420 minutes. The project says 300 to 420, so we sit at its slow end. Alan Carruth says a couple of days for the chisel work alone (S `byhand`). Offer the waits as the other benches do, with a button that lets the clock run.

**The one path, and why**

| Question | Who does what | We choose |
|---|---|---|
| Knife or router | Carruth and Colin S cut by hand, Colin S finds it little slower once set-up is counted. Charles Fox and most kit builders use routers guided by the sides (S `byhand`, `fox`) | Knife. A router fails in a second. Two builders on the tear-out page lost or nearly lost a top (S `torn`) |
| Which ledge first | Carruth: purfling, then binding. Colin S: binding, then purfling (S `byhand`) | Purfling first. The outer edge stays whole for the gauge |
| Glue | Many run thin superglue into a dry fit (S `fox`, S-snippet `caglue`). Others use Titebond | Titebond. Superglue stains bare spruce, stings the lungs, and gives a beginner no second try |
| Fit of the depth | Some leave the strip proud and scrape it back. Others cut 0.010 inch deep and scrape the sides down (S-snippet `level`) | Strip 0.05 to 0.10 proud |
| Bend before or after the ledge | Both are done | After. The strip is then fitted to its real ledge |
| End graft | Fox and Eubanks level it before the ledges (S `fox`, S-snippet `butt`) | The same. A taper, because it closes its own gap |

## 2. Shared model

240 stations round the rim, as `Body::pt[]`. Station 0 is the neck centre, 120 the tail. Spacing 6.28 mm, half rim 753.3 mm (C). `f` is 0 for the top, 1 for the back.

One pointer or stick moves the tool along the rim. One `press` 0 to 1 (trigger, or the tray slider with a mouse). Everything the hand does is a stroke: trigger down to trigger up.

**Angle to the grain.** `alpha[i]` is the angle between the rim tangent and the grain, 0 to 90. The grain runs neck to tail.
**Uphill.** `up = |x| grows along the travel` (C). Cutting from wide to narrow is always safe. Eight safe runs on each plate, four per half:

| Run | From | To | Length |
|---|---|---|---|
| 1 | upper bout widest, s 204 | neck, s 0 | 204 |
| 2 | upper bout widest, s 204 | waist, s 309 | 105 |
| 3 | lower bout widest, s 500 | waist, s 309 | 191 |
| 4 | lower bout widest, s 500 | tail, s 753 | 253 |

Tangent-to-grain angle at some stations (C): 24 at i 25, 5 at i 50, 32 at i 56, 1 at i 80, 32 at i 89, 69 at i 100, 90 at 0 and 120.

**Wood constants** (from the project's wood data): Janka spruce 2270 N, hard maple 6450 N, E. Indian rosewood 10440 N. `hard(J) = (2270/J)^0.7` (E exponent): spruce 1, maple 0.48, rosewood 0.34.

**Undo.** One step back restores the state before the last stroke, free, as a teaching aid. What you glued cannot be undone after 12 minutes. The honest remedies are in each tool and cost minutes.

## 3. The tools

### 3.1 `lip` 払  Trim the plates flush

**See and do.** The box lies in a cradle, seen along its edge. Drag along the rim; the chisel follows and a shaving lifts. Trigger sets the bite. A small arrow of light on the plate shows the grain, no more. Success: the lip is gone and the chisel glides with no resistance and a soft hiss.

**State**

| Variable | Unit | Start |
|---|---|---|
| `over[f][i]` lip outside the side, negative is a dent in the side | mm | what the player sawed, else 4.0 |
| `split[f][i]` split inside the side line | mm | 0 |

**Laws**, once per station crossed. `b = 0.1 + 1.9 press` mm (E).

```
if over <= 0.3 and b <= 0.3:  after = max(0, over - b)        flat back guides on the side
else if b > over:             after = -0.3 (b - over)         the chisel lifts off its back and digs in
else:                         after = over - b
left = max(0, after)
if up:          split = max(split, C b sin(2 alpha) - left)   C = 6 spruce, 3 rosewood
if alpha > 60:  split = max(split, 1.0 b - left)              end grain breaks away
```

All constants E. The direction rule is C, and it agrees with the four climb cuts StewMac tells router users to make first (S-snippet `bit`).

**Limits.** `split` up to 3.1 on the top or 2.0 on the back is cut away later. More stays in the guitar. `over < -0.10` is a dent you will see. `|over| > 0.05` can be felt with a nail.

**Before it is too late.** Uphill, a pale line runs ahead of the edge in the lip, one station at a time, and the sound drops from a hiss to a crackle. The split is still in the waste while `C b sin(2 alpha) < left`. Let go there and nothing is lost. Rumble rises with `C b sin(2 alpha) / left`.

**Remedy.** Glue and tape the split: 5 minutes and 12 h, then it counts as 0.3 of itself on the finish (E).

**Master.** "Wide to narrow. Always." / "You heard that? Turn round." / "Let the side guide you now."

### 3.2 `graft` 楔  Let in the end graft

**See and do.** Tail end up. Two saw strokes along lines (drag down, keep the reflection of the box straight in the blade), then pare the floor, then push the wedge in with the trigger and look at the light. Plane one end of the wedge, push again. Success: a dull knock, and the light at both edges goes out.

**State**

| Variable | Unit | Start |
|---|---|---|
| `slot[2]` slot width at the top edge and at the back edge | mm | 0; target 20, 14 |
| `off[2]` centre of the slot away from the centre line | mm | from the marking |
| `floorHigh` highest spot left on the floor | mm | 2.1 |
| `wedge[2]` wedge width at the same two heights when just entered | mm | 20.4, 14.4 |
| `drop` how far it slid | mm | 0 |

The wedge is cut 5 mm long at the wide end (E).

**Laws.** Side depth at the tail 99.5. Taper `tau = 6 / 99.5 = 0.0603` (C).

```
a = (slot[0] - wedge[0]) / tau ;  c = (slot[1] - wedge[1]) / tau
drop = min(a, c)                         negative: it still stands high, plane it
gapTop = (a - drop) tau ;  gapBack = (c - drop) tau      shared by the two edges
```

- Saw lean of `e` degrees opens `99.5 tan(e)` at one end: 0.2 degrees gives 0.35 mm (C).
- Planing one end by `w` changes that `wedge[]` by `w`. One light stroke 0.05 mm (E). 0.1 mm off both ends is 1.66 mm of travel (C).
- `floorHigh > 0.1`: the wedge rocks. While it rocks `gapTop` and `gapBack` cannot go below `floorHigh` (E).
- Paring past the block line is allowed to 0.5 mm. Deeper only costs glue thickness.

**Limits.** Total gap at an end 0.10 or less is invisible, over 0.20 is a line you see (E). `drop > 11` means it is short even after the ledge takes 6 mm from the wide end: new wedge, 12 minutes.

**Before it is too late.** Light under the lamp from 0.05 mm up, at the open end only. Tight end shows a shiny rub mark on the wedge.

**Remedy.** Dry, everything can be taken out again. After glue, saw it out and go 2 mm wider.

**Levelling too soon.** `sink = 0.06 exp(-h / 8)` mm, `h` hours since glue (E). At 1 h 0.053, at 24 h 0.003. Titebond describes the fault and asks about 24 h before machining (S `tbask`).

**Master.** "Plane the wedge, not the guitar." / "The light tells you which end."

### 3.3 `ledge` 決  Cut the ledges

**See and do.** Two gestures.
1. *Knife.* Pull the gauge round the rim. Trigger is the force. The line darkens as it deepens.
2. *Pare.* Drag the chisel along the line. Trigger is the chip. Chips jump free when they meet the knife line.
Success: dark rosewood gives way to a clean pale stripe of lining, and an offcut laid in clicks home.

**State**

| Variable | Unit | Start | Target |
|---|---|---|---|
| `dSet` gauge setting for the depth into the side | mm | 2.10 | strip less 0.05 to 0.10 |
| `kTop[i]` knife depth at 3.1 in, on the top | mm | 0 | 1.2 |
| `kSide[f][i]` knife depth at 6.0 down, on the side | mm | 0 | 2.0 |
| `wander[f][i]` how far the line left its place | mm | 0 | < 0.05 |
| `shelf[i]` purfling shelf, top only | mm | 0 | 1.2 |
| `d[f][i]` ledge into the side | mm | 0 | 1.95 |
| `tearTop[f][i]`, `tearSide[f][i]` damage past the line | mm | 0 | 0 |
| `chip[f][i]` waste left in the corner | mm | 0.3 | < 0.05 |

The binding strip itself is `tb = 2.03`, plus or minus 0.05 by seed, and the player measures it with the calipers.

**Laws**

```
knife, F = 4 + 21 press (N):   depth per pass = 0.030 F hard(J)                 E
first pass only (depth < 0.15): wander += 0.04 (F / 10)^2 sin(2 alpha)          E
pare the side by b:   x = d + b - kSide ;   d += b ;      tearSide += 1.5 x  if x > 0.05     E
pare the shelf by b:  x = shelf + b - kTop ; shelf += b ;
                      tearTop += 0.5 x + (up ? 6 x sin(2 alpha) : 0)  if x > 0.05            E
depth reached = dSet - |over|       the fence rides on the lip or bridges the dent           C
```

So at 8 N one pass is 0.24 mm deep in spruce and 0.082 in rosewood: 5 passes for the shelf, 25 for the full 2.0 on the side. **Do not make the player pull 25 whole laps.** Let the depth in the side alternate: knife 0.3, pare 0.3. Or let one lap count for 4 passes and book the minutes. Either is honest if the minutes are.

Order on the side: a second line on the shelf at `dSet` bounds the inner wall. If the player skips it, `wander` for that wall is 0.2 (E).

**Limits**

| Value | What happens | Basis |
|---|---|---|
| `d` 1.90 | the lining glows through the last 0.2 mm of rosewood | C, side is 2.1 |
| `d` 2.10 | through the side, into the lining. Intended by Carruth, harmless | S `byhand` |
| `d > tb` | strip sits below the side by `d - tb` | C |
| `d > 3.2` | too little lining left. One builder's limit, 1/8 inch | S-snippet `deep` |
| `shelf > 1.7` | less than 1.2 of the 2.9 mm top is left over the glue | C |
| `tearTop > 0.10` | visible after finishing | E |

**Before it is too late.** The colour of the side. The feel: rumble steps down when a chip reaches the knife line, and does not when it runs past. An offcut can be laid in anywhere at any time and shows `tb - d` as a shadow.

**Remedy.** Tear on the top: glue the splinter back, 5 minutes and 12 h, visible damage x 0.3 (E). Ledge too deep: veneer on the wall, 15 minutes, `d -= 0.5`.

**If a router is ever added.** It must be guided by the side. A base flat on the plate leans with the dome: `error = 6 tan(tilt)`. Tilt of the top 0.7 to 2.0 degrees, of the back 0.6 to 5.3 (C, radii 7620 and 4570, side taper 80.5 to 99.5). Worst 0.21 mm on the top, 0.56 mm on the back at the neck. Builders report the same: a 2 degree wedge for the top and 4 for the back as a compromise (S-snippet `wedge`).

**Master.** "First the knife. Then the chisel." / "Light. The first line decides." / "Pale all round. Good. Stop."

### 3.4 `cord` 締  Bend the strips and bind

**See and do.** Three gestures.
1. *Bend* the taped band on the iron, exactly the gesture of the `bend` bench.
2. *Tape.* The glued strip lies in the ledge. Drag a tape across the edge and pull; the trigger is the pull. A clock runs.
3. *Cord.* Throw a turn from one edge to another. Success: it bites and hums. At a slant it slides and falls off.

**Bending.** Reuse `Strip(wood, 0.00203, 0.03175)`: five strips side by side. Scale the force slider by `b t^3 / (0.11 x 0.0021^3) = 0.26` (C). Use `strap = true` once the player has fitted the strap. Run of the class with a careful hand (C, our simulation, only as good as its estimates):

| Hard maple | Worst curvature error | Stretch used | Scorch | Minutes | Pulled into the ledge |
|---|---|---|---|---|---|
| no strap, 165 C | 1.9 /m | 88 % | 0.31 | 54 | cracks while drying |
| no strap, 180 C | 1.3 /m | 88 % | 0.63 | 43 | holds, 99 % |
| strap, 180 C | 0.8 /m | 5 % | 0.87 | 58 | holds, 20 % |
| no strap, waist only 60 % bent | 6.1 /m | 75 % | | | cracks |
| not bent at all, no strap | 16.5 /m | | | | cracks |

At 200 C a single maple strip reached scorch 2.1, which is burnt. Flat maple 2.03 thick breaks cold at 82 mm radius. The waist is 61 mm (C). StewMac gives 177 to 204 C for the iron (S-snippet `iron`).

**State for gluing**, per half ledge: `err[121]` = strip curvature less wall curvature (from `Strip`, 1/m), `tie[]` = {station, minute, pull, kind}, `gap[121]`, `bond[121]`, `clock`.

**Laws**
- Gap: a beam pressed on a one-sided bed, the solver of `Body::bed()`. Stiffness `EI = 0.0667 N m2` for one strip (C). Bed 1e8 N/m2 (E). Tie load on the edge `sqrt(2) P` (C, a band turning a right-angle corner). Tape `P = 10` at full trigger, cord `P = 30` (E). Add any `chip` left in the corner as a bump.
- Tapes every 40 mm need 19 per half (C). 7 seconds each (E).
- Bond, the same law as `Body.h`: `clamp(1 - (gap - 0.15)/0.35) x clamp(1 - (t - 5)/7)`. Titebond: 4 to 6 minutes open, 10 to 15 in all (S `tbsheet`).
- Cord holds if the angle between the cord and the square to the edge is under `atan(0.3) = 16.7` degrees at both ends (C from an E friction of 0.3). The rule itself is S-snippet `rope`. Every station has at least one partner that holds (C, all 240 checked). Straight across works at the waist (5 degrees) and the widest places (1 to 2). It fails at i 89 (32) and i 56 (32): go diagonally.

| Curvature error at the waist | Tape 40 apart | Cord 40 apart | Tape 25 apart | Tape 80 apart |
|---|---|---|---|---|
| 1 /m | 0.02 | 0.02 | 0.01 | 0.06 |
| 3 /m | 0.09 | 0.07 | 0.04 | 0.10 |
| 5 /m | 0.18 | 0.13 | 0.09 | 0.59 |
| 6.6 /m | 0.27 | 0.19 | 0.14 | 1.22 |

Gap in mm (C). The lesson is honest: ties close a small error, only the iron closes a big one.

**Limits.** Gap 0.10 or less good, over 0.15 weakens the glue, over 0.20 is seen (E, first two from the project's glue law). Last tie after 6 minutes: starved. After 12: no bond.

**Before it is too late.** Dry fit first: the lamp shows every gap over 0.10 with no clock running. While gluing, squeeze-out appears only where the gap is under 0.15. The strip creaks at 85 % of its breaking stretch.

**Remedy.** Before 5 minutes: take it off, wipe, start again, 8 minutes. After: the gap stays; fill it with dust and glue, visible at half its size (E).

**Master.** "It should fall in by itself." / "Waist first." / "The cord goes square, or it goes nowhere."

### 3.5 `scrape` 面  Scrape it level

**See and do.** Low light along the edge. Push the scraper; trigger is pressure, the stick across the edge is lean. White curls come from the maple. A pencil line lies on the spruce. Success: the bite turns into a glide, and the shadow line beside the binding goes out.

**State**

| Variable | Unit | Start |
|---|---|---|
| `pTop[f][i]` strip above the plate | mm | 0.35 (C, 6.35 - 6.0) |
| `pSide[f][i]` strip out from the side | mm | `tb - d`, negative if below |
| `lossTop[f][i]`, `lossSide[f][i]` plate or side scraped away | mm | 0 |
| `heat` scraper | C above the room | 0 |

**Laws**, per firm stroke, `c = 0.02 press` mm of maple (E):

```
r = max(0, c - p) ;  p = max(0, p - c)
loss += r (3.1 / 30) 2.84  +  c 2.84 max(0, lean - 0.2) / 0.8
```

2.84 is 6450 / 2270, maple against spruce (C, taking wear as inverse to hardness, E). 3.1 / 30 is the share of a 30 mm wide cut that lies on the edge strip (C). For the side use rosewood: 6450 / 10440 = 0.62.
Strokes at one angle: after 8 without a change of skew add a ripple of 0.01 mm per stroke, 12 mm long (E).
Pencil: fades as `exp(-loss / 0.02)` (E).
Visible width of the binding `w[i] = min(tb, d[i])` (C). Scraped before 24 h: add `sink` as in the graft.

**Limits.** `lossTop` over 0.10 is a warning, over 0.20 a fault. Purfling is gone at 1.2. `max(w) - min(w)` over 0.20 is seen as a pinched binding (E). One experienced builder calls this the most common fault on first guitars (S-snippet `level`).

**Before it is too late.** The line fades first, at a loss of 0.02. The curls turn from white to cream when spruce joins in. Rumble falls by half at `p = 0`.

**Remedy.** None for wood that is gone. Blend it over 80 mm so that it cannot be seen.

**Master.** "Now it glides. Stop." / "Feel it with your thumb, not with your hope."

## 4. What carries forward

| Result | Where | Exactly how | Neutral |
|---|---|---|---|
| Strip left proud at the neck end, `pt` top and `pb` back, stations 0 and 239 to 5 mm out | neck bench, `Neck::gap0` | `gap0 += (pt - pb) x TO_SADDLE / HEEL_H`, that is 3.59 times (C: 0.2874 / 0.080). 0.1 mm at the top becomes 0.36 mm at the saddle | 0 |
| Ledge depth `d` | box voice, `Plate::rimAt[i]` | multiply by `clamp((8.1 - d) / 6.1, 0, 1)`. 8.1 is side 2.1 plus lining 6.0 (C). That stiffness follows glue width is E | 1, at `d <= 2.0` |
| Tears, gaps over 0.2 and unmended splits on the top | finish, `Setup::flaw` of the nearest edge cells | start at `min(1, size in mm)` (E) | 0 |
| `lossTop` | plate thickness of edge cells | subtract it. It is under a tenth of the 2.9, so expect no audible change | 0 |
| Mass | body | none. Strips weigh 26 g, the wood cut away 27 g (C) | 0 |
| Widest gap, `max(w) - min(w)`, splits left, spares used, minutes | the guitar's card | print them | dashes |

A player who skips the bench gets every neutral value, and the guitar plays exactly as it does today.
Do not claim a change of tone from binding. We found no measurement of one.

## 5. Test cases for the core

Stations as in section 2. Beam cases: 121 nodes 6.2775 mm apart, free ends, strip curvature error `-e` between s 270 and 360, ties at `sp/2, 3sp/2 ...` rounded to the nearest node.

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | lip: i 89, travel to the tail / to the waist | downhill / uphill | exact |
| 2 | lip: i 58 travelling to the waist / to the lower bout | downhill / uphill | exact |
| 3 | lip: i 89, spruce, over 2, bite 1, uphill | over 1, split 4.36 | 0.1 |
| 4 | the same, downhill | over 1, split 0 | exact |
| 5 | the same uphill in rosewood | split 1.68 | 0.1 |
| 6 | lip: over 0.2, bite 1.0, downhill | over -0.24 | 0.01 |
| 7 | lip: over 0.2, bite 0.3, downhill | over 0, split 0 | 0.001 |
| 8 | graft: slot 20.35 / 14, wedge 20 / 14 | drop 0, gaps 0.35 / 0 | 0.01 |
| 9 | then plane the narrow end to 13.65 | drop 5.80, gaps 0 / 0 | 0.05 |
| 10 | graft: slot 20 / 14, wedge 19.9 / 13.9 | drop 1.66 | 0.02 |
| 11 | knife 8 N, one pass, spruce / rosewood | 0.240 / 0.082 | 0.002 |
| 12 | knife first pass at i 89 with 8 N / 25 N | wander 0.023 / 0.223 | 0.005 |
| 13 | pare side: d 1.0, chip 0.4, knife 1.5 | d 1.4, tear 0 | exact |
| 14 | pare side: d 1.0, chip 0.8, knife 1.2 | d 1.8, tear 0.90 | 0.01 |
| 15 | shelf 0.6, chip 0.6, knife 0.9, i 89, uphill / downhill | tear 1.76 / 0.15 | 0.03 |
| 16 | beam: e 0, tape every 40 | gap under 0.01 | |
| 17 | beam: e 3, tape every 40 | 0.094 | 15 % |
| 18 | beam: e 6.6, tape 40 / cord 40 / tape 25 | 0.271 / 0.193 / 0.145 | 15 % |
| 19 | beam: e 0, chip 0.3 at node 50, tape 40 | 0.243 | 15 % |
| 20 | bond: gap 0.27 at 3 min / gap 0 at 8 min / gap 0.5 | 0.657 / 0.571 / 0 | 0.005 |
| 21 | cord: i 50 to 190 / i 89 to 151 | 5 holds / 32 slips | 1 degree |
| 22 | `Strip` maple 2.03 x 31.75, no strap, never heated, `mould(12)` | cracked | exact |
| 23 | scrape: p 0.35, no lean, 18 strokes / 43 strokes | p 0, loss 0.003 / 0.150 | 0.005 |
| 24 | scrape: p 0.35, lean 0.6, 5 strokes | p 0.25, loss 0.142 | 0.005 |
| 25 | sink after 1 h / 24 h | 0.053 / 0.003 | 0.001 |
| 26 | neutral player: factor at d 2.0 / 2.5 / 3.2 | 1 / 0.918 / 0.803 | 0.002 |
| 27 | neck: 0.1 proud at the top only | `gap0` + 0.359 | 0.002 |

The reference model that gave these numbers is `<scratch>/heri/ref.py` with `tests.py`, `final.py` and `cases.py` beside it. It is scratch and will vanish.

## 6. Parts and tools for CAD

Shapes are E, from general knowledge of these tools, except where marked.

| Thing | Size |
|---|---|
| Chisel, flat back | blade 24 x 120 x 4, bevel 25 degrees, handle 25 dia x 130 |
| 6 mm chisel | exists as `nomi_6` |
| Purfling cutter | brass body 60 x 22 x 14, handle 100, fence a half-round nose 12 radius below the blade so that it can follow the waist of 61 radius, blade 6 x 1 x 40 with one bevel toward the fence, thumbscrew 10 dia |
| End graft wedge | 20 to 14 wide over 99.5, blank 104.5 long, 2.3 thick (E) |
| Saw guide block | 60 x 40 x 100, one face square |
| Binding strip | 2.03 x 6.35 x 851 (project BOM). Pack of five in one band 2.03 x 31.75 |
| Purfling strip | 0.51 x 2.38 x 800 (project BOM) |
| Strap | spring steel 0.2 x 35 x 850 |
| Tape | 19 wide, 90 long, brown |
| Cord | cotton, 4 dia, 20 m |
| Card scraper | 150 x 62 x 0.8 |
| Cradle | two padded saddles 80 wide, 300 apart |
| Cross-section to draw | side 2.1, lining 6 x 15, top 2.9, ledge 6.0 x 2.0, shelf 1.2 out to 3.1, strip proud 0.35 up and 0.08 out |

## 7. Hazards to show

- Chisel: both hands behind the edge, body of the guitar tied down.
- Purfling cutter: a bare blade pulled toward you.
- Iron at 180 C: gloves, damp cloth. It stays hot for half an hour (E).
- Dust: spruce, maple, E. Indian rosewood, mahogany and ebony are all listed as sensitisers, and repeated exposure increases the reaction (S `allergy`).
- Superglue, if used: vapour, and it bonds skin. S-snippet, a health department page on woodworking.
- Router, if used: never trap the bit in a climb cut, body clamped, both hands on the tool, many light passes (S `climb`).
- Scraper: hot under the thumbs, sharp corners.

## 8. Figures already in the project

| Figure | Verdict |
|---|---|
| Overhang 3 to 5 mm | Fine. Two published builds leave about 3 mm (S `steel`, S-snippet `om18`) |
| "Cutting downhill to the grain" | Right. Say it plainly: from wide to narrow |
| Ledge 2.0 deep in a 2.1 side | Right. It ends at the lining, which is where Carruth stops |
| Ledge 6.0 high | A choice. StewMac calls 5.6 mm the limit for a traditional look (S-snippet). Keep 6.0 with 6.35 strips |
| Purfling step 1.2 x 3.1 | Fits two threads of 0.51 in 1.1 mm. Not one, and not laid flat |
| BOM purfling 2.38 tall | Stands 1.2 mm above its step. It must be pared off or ripped first. Say so |
| BOM pack of 6 purflings | Enough for the top only (4 needed, C). On top and back you need 8 |
| CAD draws purfling on the back | **Disagrees** with this path and with the pack of 6. Remove it from `blender/guitar.py`, or buy a second pack and cut a shelf in the back too |
| BOM curly maple, one spare | **Weak.** Curly maple breaks easily (S `pipe`). Use straight-grained maple, or plane curly to 1.8 mm, or buy more spares |
| BOM note "light scrape after routing" for the .080 strip | Fine for a router. By hand, set the gauge to the strip |
| Glue 24 h | Right (S `tbask`) |
| Step 7.8 as one step of 300 to 420 min | Time plausible, but it is five jobs. It leaves out: knife before chisel, level the graft first, dry fit, cord, a day's wait before scraping |
| BOM | No cotton cord, strap or graft wood found in step 7.8's tool list. Check the BOM for them |
| "You may leave the binding out and round the edges" | Could not confirm with a source. It is plausible, and worth keeping |

**Unknown, so do not present as fact:** a published taper for an end graft; how far a split runs for a given chip; how much a scraper takes per stroke; the real pull of binding tape or cord; how much proud is best for a wood strip (one forum page says a few thousandths of an inch). No Japanese page on binding a guitar by hand was found. The kanji for the tools are our own choice and should be read by a Japanese speaker.
