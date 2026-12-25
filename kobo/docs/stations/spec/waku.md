# waku: the rim 枠

Bench specification for the programmer. Player text is in `waku.json`. Units are millimetres, newtons, degrees and minutes unless a line says otherwise. The core works in metres.

Marks: **S** on a page we opened. **S-snippet** only seen in a search result. **C** calculated, sum shown. **E** our own estimate, nothing published was found.
No working luthier has checked this. Every rate at which a hand tool removes wood is E, tuned so that a careful hand succeeds and a careless one fails for the real reason.

## 1. Where it sits

After the sides are bent (`mage`), before the box bench. The first four tools stand before `dish`. The fifth stands after `dish` and before `clamp`: a pocket cut before the dish has the wrong depth.

| Tool | Gate | Expert minutes (E) | Then wait |
|---|---|---|---|
| `block` 受 | both sides bent | 150 | 24 h |
| `trim` 削 | blocks glued | 60 | |
| `tape` 布 | none | 30 | overnight |
| `pinch` 挟 | tapes dry, edges trimmed | 150 | 1 h between strips, overnight after the last |
| `pocket` 欠 | `dish` done, chalk gone | 75 | |

Total 465 minutes. The project says 120 to 240, 60, 120 to 240 and 60 to 90, so 360 to 630. A Japanese repair shop's table says 300, 60, 120 and 120 for blocks, trimming, linings and side supports, with machines (S-snippet, `data/craft.json`).
In `st_waku.js`: tool ids get the prefix `waku_`. Place: `[{before: 'dish', tools: [four], stage: 7, ops: [0, 1, 2]}, {before: 'clamp', tools: ['waku_pocket'], stage: 7, ops: [4]}]`. The stub has only the first half.

**The one path, and why**

| Question | Who does what | We choose |
|---|---|---|
| Grain of the blocks | John Arnold: side to side, as Martin and Gibson, because he dislikes gluing top and back to end grain. Steve Smith and Dave m2: in line with the side grain, the same thing (S `ngrain`). A forum post says Pre-War Guitars runs both blocks up and down (S-snippet) | Side to side |
| Tail block | Steve Smith uses 1/2 inch birch plywood, Dave m2 prefers plywood too (S `ngrain`). A solid D-28 block split along its grain when the guitar fell on its pin (S `endcrack`) | Mahogany 19 thick, as on the shopping list. Plywood 12 is the better answer to a fall, and the guide says so |
| Fit of the block | Rub it on paper stuck in the mould. Or trace and plane (S-snippet `sandmold`) | Paper in the mould |
| Side supports | Collings and Tacoma: wood, Tacoma before the linings, which go over them (S `collings`, `tacoma`). Carruth and Borum: cloth, and wood may itself start cracks (S-snippet `carruth`). Frank Ford: cotton in hide glue still tight in a 1946 D-28, sticky-backed strips had come loose (S `cloth`) | Cotton in hide glue, under the linings |
| Lining | Slots inward and skin on the side (Martin, S `martin`). Or slots outward, stiffer (S-snippet `lin`) | Slots inward. It bends dry, and you can saw it yourself |
| Clamps | Martin: wooden spring clothes-pegs, for generations (S `martin`) | Pegs with a rubber band |
| Pockets | Collings and Tacoma let the braces into the linings, not through the side (S). Some builders do not tuck at all (S-snippet) | Into the lining, 0.8 short of the side |

## 2. Shared model

`Body::pt[]`: 240 stations, 6.28 apart. 0 is the neck centre, 120 the tail. Half rim 753.3 (C). `s` runs from the neck line. `f` 0 top edge, 1 back edge. `K[i]` curvature, positive on the bouts, smoothed over 13 mm: 11.4 /m at the tightest bout (radius 87), -16.8 at the waist, s 314 (radius 60) (C).
Neck block covers s 0 to 34, tail block s 715 to 753.

**Slope of the dome across the edge** (C): `a[f][i] = r cos(phi) / R`, `r` from the dome centre (0, -247.5), `phi` between that line and the inward normal. Top 0.013 to 0.035, back 0.022 to 0.058, both highest at i 96. Over 8.1 mm that is up to 0.28 (top) and 0.47 (back).

**One glue law for every joint here**

```
film(p) = 0.15 - 0.07 min(1, p / 0.86)                       p in MPa
bond(g, p, t) = clamp(1 - (film(p) + g - 0.15) / 0.35) x clamp(1 - (t - 5) / 7)
```

The clamps are those of `Body.h`. 0.15 is Titebond's own spread, 6 mils (S `tbsheet`). 0.86 MPa is its 125 psi for medium woods (S); that mahogany is one is E. 0.08 is the thin end of the strongest glue lines in the Wood Handbook, as the project quotes it. The straight line between them is E.

**Undo.** One step back restores the state before the last gesture, free, as a teaching aid. Glue older than 12 minutes stays unless the player steps back. Honest remedies cost minutes and are given per tool.

## 3. The tools

### 3.1 `block` 受  Glue in the two blocks

**See and do.** The mould lies flat, sides in it. Four short gestures.
1. *Spreader.* Turn the screw (rotate, or trigger). The line of light between side and mould closes.
2. *Rub.* Hold the block against the paper and rub it from side to side. Scribbled pencil fades from the edges of the face inward. Then dry: put it in and look at the light.
3. *Slot* (neck block only). Two saw lines, then pare. A 19 mm gauge strip drops in.
4. *Clamp.* Place the block with the stick, nip, look, tighten.
Success: the pencil goes everywhere at once, the block sits down with a dull knock, and an even row of beads runs down both edges.

**State**

| Variable | Unit | Start |
|---|---|---|
| `stand` side off the mould at the waist | mm | from `Strip::gap()`, at most 2; else 1.0 |
| `crown[2]` how far the middle of the face stands out | mm | 0; target 0.395 neck, 0.488 tail (C, sagitta of the outline behind 68 and 76) |
| `mw` slot width | mm | 0; target 19.1 |
| `off[2]` block off the centre line | mm | where the player puts it |
| `square` foot of the neck face out against its top, over 80 | mm | -0.5 to 0.5 by seed |
| `N[2]` clamp force | N | 0 |

**Laws**

```
spreader:  stand -= turn ;  F = 5.1 stand while it closes                        C, 48 EI x / L^3, side 2.1 x 90, L 200, E 12.3 GPa
           past contact by x:  F = 400 x ;  x > 0.5 bruise ;  x > 1.5 the side cracks       E
rub of length l at press p:
   crown += (sag - crown) 0.06 p min(l, 30) / 20  +  0.012 p max(0, l - 30) / 10            E
gap = |sag - crown| ;  crown > sag: it rocks
tighten:   N += 3000 press per bar clamp                                         S clamps: aluminium bar clamp, 680 lb
first clamp only:  off += 0.8 max(0, press - 0.3) / 0.7                          E
square:    a tap moves it by 0.1                                                 E
bond(gap, N / A, t),  A = 5474 neck, 7562 tail                                   C
```

Force for 125 psi: 4.72 kN neck, 6.52 kN tail, so 2 and 3 clamps (C). A cam clamp gives perhaps 400 N (E, no figure found): four of them press 0.29 MPa.
The gap does not close under the clamp. The side lies on the stiff mould, so force passes only where the block touches (C).

**Limits.** `gap` 0.07 or less at full pressure costs nothing. At 0.395, a flat block, `bond` is 0.07. `|off|` over 1 is a note on the card, over 5 the neck slot is no longer over the joint. `mw` under 19.0 the tenon will not enter, over 19.4 it rattles (kasagi).

**Before it is too late.** The dry block rocks with a click when `crown > sag + 0.05`. Lamp light shows from 0.05. In glue, the centre line creeps while the first clamp is still light. Rumble grows with F of the spreader.

**Remedy.** Within 5 minutes of glue: take it out, wipe, again, 10 minutes. Too round: rub on, short strokes bring it back. After the glue: saw it out, new block, 90 minutes.

**Master.** "Short strokes. Let the mould do the shaping." / "Nip. Look. Then turn." / "The clamp will not hide a bad fit."

### 3.2 `trim` 削  Plane the sides to height

**See and do.** The mould stands so that you look along the edge. A white line runs on the side. Drag along the edge; the trigger sets the bite. Long narrow curls come off. Success: the curl comes off in one piece the whole way, and the sliver of wood above the line is the same width everywhere.

**State**

| Variable | Unit | Start |
|---|---|---|
| `high[f][i]` wood above the finished line | mm | back: 5.0 plus or minus 0.4 by seed. top: 3.0 at the neck, 3.1 at s 50, 0 at 321, 3.6 at 600, 3.0 at the tail (C, `side_profile`) |
| `nick[f][i]` splinter torn below the edge | mm | 0 |

**Laws**, once per station crossed, `b = 0.05 + 0.25 press` (E).

```
M = max of high within 75 mm either way                 the 150 mm sole rides on the tops       C
after = min(high, M - b)
slope[f][i] = angle of the line against the grain       back: up to 3.98 at i 34, top 1.08      C
if the line rises along the travel:
    tear = 4 max(0, b - 0.1) min(1, slope / 4) ;  nick = max(nick, tear - after)                E
```

Down the line: back edge from the tail to i 8, then either way. Top edge from i 51 to both ends (C).
Twenty shavings of 0.25 take 5 mm. While `high > 1.2` let one stroke count for four and book 0.15 minutes for each. Honest if the minutes are.

**Limits.** Target 0.2 to 0.5. Under 0 the whole edge has to follow: `Body` sands until the chalk is gone, so the lowest spot sets the height. `max - min` over 0.5 is a wave the dish needs long for. Today's box bench starts with waves of 1.4 to 1.8 (its own seeds, checked).

**Before it is too late.** Uphill the hiss turns to a crackle, and a pale line runs ahead of the plane in the waste. Rumble rises with `tear / high`. Under 1 mm the white line glows a little, and the master says how much is left once.

**Remedy.** Nick: glue it down, 5 minutes and an hour. Below the line: none. Lower the rest.

**Master.** "Down the slope. Always down." / "The line is right. Your eye is wrong." / "Leave me a hair for the dish."

### 3.3 `tape` 布  Cloth against cracks

**See and do.** Looking into the rim. Lay the soaked strip on its mark, press the thumb down and push outward. Bubbles run ahead of the thumb and pop out at the end. Success: the last bubble leaves and the weave of the cloth stands out, dark and even.

**State**, for each of six strips per side:

| Variable | Unit | Start |
|---|---|---|
| `at` place | mm along s | marks at 110, 225, 325, 440, 555, 635 |
| `soak` | 0 to 1 | 0 |
| `air[2]` air left in each half | 0 to 1 | 1 |
| `clock` since it left the glue | min | 0 |

**Laws** (all E)

```
in the glue:            soak += 0.25 per second
thumb outward over a share u of one half:    air -= 0.7 u press       while clock < 1.5
thumb inward:           air of that half += 0.3 u       it is pushed back under the middle
holds = soak > 0.9 and both air < 0.15 and both ends within 1 of the edge
run = longest clear stretch between strips that hold, or blocks ;  a strip is 18 wide       C
```

Marks are at least 15 clear of every brace end, so the chisel never meets cloth (C: ends at s 144, 163, 207, 270, 414, 508, 527).
Six strips: `run` 97. Without the fifth: 177. None: 681 (C).

**Before it is too late.** A blister is a pale moving patch. The glue goes from wet to matt over 90 seconds, and the thumb begins to drag.

**Remedy.** Damp warm rag, take it off, again: 4 minutes.

**Master.** "From the middle. Send the air out." / "A crack is lazy. It stops at the first cloth."

### 3.4 `pinch` 挟  Linings and clothes-pegs

**See and do.** Two gestures.
1. *Slot.* Four strips lie side by side in the mitre box. Pull the saw. At the stop the sound goes soft; let go there. After twelve clean slots, hold one up and bend it.
2. *Pinch.* The glued strip hangs on the side. Set its height with the stick against the card, squeeze the trigger, a peg bites. Go on along the edge. A clock runs.
Success: each peg shuts with a wooden click, and the light behind the strip goes out from peg to peg.

**State**

| Variable | Unit | Start |
|---|---|---|
| `web` skin left under the slots, mean | mm | 6; target 0.4 |
| `thin` thinnest of them | mm | |
| `set` how far it was damped and bent beforehand | 0 or 0.5 | 0 |
| `pegs[]` place, minute | mm, min | none |
| `up[f][i]` lining above the edge of the side | mm | from the hand; target 0.75 |
| `gap[f][i]`, `hold[f][i]` | mm, 0 to 1 | from the laws |

Pitch 6.35, slot 1.2 (`Cut::KERF`, the ryoba on the bench), block 5.15, width 6, height 15.

**Laws**

```
saw:     web -= 0.9 press per pull until 0.4 ;  then web -= 0.06 max(0, press - 0.5) / 0.5      E
strain   = web (pitch / R) / (2 (slot + 2 web))                  the skin bends over the slot and a little beyond   C, the "+ 2 web" is E
breaks if strain > 0.0125 dry, 0.0275 damp                       dry: Strip::breakStrain. damp: see below
closes up at R = pitch (6 - web) / slot = 30                     our tightest bout is 87, so never       C
EI       = 10.06e9 x 0.015 x web^3 / 12 x pitch / (slot + 2 web)         N m2, web in m       C, E of mahogany from woods.json
gap      = beam forced from straight to K (1 - set) on a one-sided bed of 1e8 N/m2, each peg 20 N on one node, free ends
g        = gap + 5.15^2 |K| / 8000                               flat blocks on a curved wall, 0.04 to 0.06      C
hold     = bond(g, p, t),  p = 20 / (5.15 x 15) = 0.26 MPa within 3.2 of a peg, else 0 ;  t of the nearest peg
creep    : a peg put on before minute 1 pulls up down by 0.2 round it                            E
```

Peg force 20 N, with a rubber band 35, is E. We found no measurement fit to quote. So a peg presses 38 to 66 psi where the glue maker asks for 125 (C). It works because the strip follows the wall.
Check of the law on a real shop: skin 0.381, block 6.86, slot 1.52, bends to 1 inch when wetted (S `dentil`). Our closing radius for it is 28.5, near enough. Its strain is 0.0275, which is where our damp limit comes from.

| Skin | Strain at the waist | Dry | Damp |
|---|---|---|---|
| 0.4 | 1.07 % | holds | holds |
| 0.52 | 1.25 % | the limit | holds |
| 0.8 | 1.52 % | breaks | holds |
| under 0.15 | | falls apart in the hand (E) | |

| Pegs on one strip, s 41 to 710 | Skin | Worst gap | Mean hold |
|---|---|---|---|
| 28, one every 25 | 0.4 | 0.08 | 0.93 |
| 14, one every 52 | 0.4 | 0.38 at the waist | 0.83 |
| 10, one every 74 | 0.4 | 0.97 at the waist | 0.74 |
| 28 | 1.5 | 1.14 at the end | 0.87 |
| 28, less the two at the waist | 0.4 | 1.31 | 0.85 |
| 28, less the two at the ends | 0.4 | 2.82 | 0.87 |

All C, from the laws above at minute 3. The lesson is honest: the ends and the waist first, then the rest.
Four strips have 428 slots. After the twelfth good one let each pull count for eight more, with the mean and the scatter of his own twelve, and book 12 seconds a slot (E).

**Limits.** One strip at a time: 28 pegs at 7 seconds and 0.6 to spread make 3.9 minutes. Two strips would be over the open time of 4 to 6 (S `tbsheet`). `up` from 0.5 to 1.0 is good. Under 0.3 on the top or 0.5 on the back the inner edge may never meet the plate (C, section 2). Over 1.5 only costs time in the dish.

**Before it is too late.** The skin whitens and creaks at 85 % of its limit. Light behind the strip shows any gap over 0.10. Beads of glue come only where the gap is under 0.15.

**Remedy.** A snapped skin: butt it and peg both sides, 1 minute, no harm. A dry gap: thin glue and a peg, 5 minutes and an hour, gap becomes 0.10. Set too low: glue a strip on and plane, 25 minutes.

**Master.** "Ends. Waist. Then the rest." / "Listen. The stop is talking to you." / "A little proud. The dish only takes away."

### 3.5 `pocket` 欠  Pockets for the braces

**See and do.** After the dish. The plate lies on the rim and lifts off again, leaving two pencil lines at each brace end. Saw down both lines, then push the chisel from the inside toward the side. Lay the plate on and tap. Success: the plate drops the last bit with one soft clap, and the light under the edge goes out all round.

**State**, for each of 14 ends, 6 top and 8 back:

| Variable | Unit | Start |
|---|---|---|
| `stub` height of the brace end | mm | 2.5, or what `hari` carved |
| `cut` depth of the two saw lines | mm | 0 |
| `dep` depth of the floor | mm | 0 |
| `wall` lining left in front of the side | mm | 6; target 0.8 |
| `torn` neighbour block broken out | mm | 0 |

**Laws** (E unless marked)

```
saw:    cut += 0.3 press per stroke
pare:   c = 0.1 + 0.7 press ;  x = dep + c - cut ;  dep += c ;  torn += 1.5 x if x > 0.05
        each push goes 1 mm further in.  press > 0.6: it jumps, wall -= 4 (press - 0.6)
wall < 0:  the chisel is through the side by -wall
prop = max(0, stub - dep)      holds the plate up            C
air  = max(0, dep - stub)      the brace end hangs           C
```

**Limits.** Prop on a flat rim, from `Body::press` as it stands (C, run):

| `prop` at one end | Plate off the rim by hand | With 28 clamps |
|---|---|---|
| 0.1 | nothing over 0.15 | nothing over 0.15 |
| 0.3 | 0.30, over 214 mm of edge | 0.24, over 19 mm |
| 1.0 | 1.0, over 377 mm | 0.85, over 57 mm |
| 2.5, no pocket | 2.5, over 440 mm | 2.25, over 82 mm, 95 % held |

`air` up to 0.15 is only a glue line. Over that the end hangs. `prop` 0.1 or less is good.
Through the side: the hole lies within 2.5 of the edge, and the binding ledge takes 6.0 by 2.0 of the 2.1. It vanishes if the player binds the guitar (C).

**Before it is too late.** The rumble steps down when the chisel frees a chip between the saw lines, and does not when it goes below them. Near the side the sound gets higher and thinner, because only the thin wall is left. Chalk from the brace shows on a floor that is still high.

**Remedy.** Too deep: glue in a shaving, 6 minutes and an hour, `air` becomes 0. Torn: glue it back, 5 minutes and an hour.

**Master.** "The brace is the ruler." / "Saw first. The saw tells the chisel where to stop." / "It should fall home. Never push it."

## 4. What carries forward

| Result | Where | Exactly how | Neutral |
|---|---|---|---|
| `high + max(0, up)` | box, `Body::side[f].e` before the dish | `e[i] = high[f][i] + max(0, up[f][i])` instead of the seeded waves. Do **not** subtract the lowest value: `fit().drop` then gives the true depth by itself. One of them can be negative | the seeded edge, as today |
| Lining too low, or not glued | box, `Plate::rimAt[i]` | when the plate is glued, `wide = clamp((up + high - e) / a, 2.1, 8.1)` with `e` the sanded edge. Multiply by `clamp((wide - max(d, 2.0)) / 6.1, 0, 1) x min(1, hold / 0.85)`, where `d` is the ledge of heri. This is heri's own factor, widened. **Use one of the two, not both** | wide 8.1, hold 1, factor 1 |
| `prop` for each brace end | box, `Body::press` and `mentor` | add `prop[k]` in place of `STUB` at that end. `pocket` is true when all are 0.1 or less | the button `cutPockets`, prop 0 |
| Pockets cut here | box, `shopMin` | do not charge the 38 minutes of `cutPockets` again | 38 per plate |
| `torn`, `air` over 0.15, `run` | card | print them. No effect on sound: we found no measurement of one | dashes |
| `square` | neck bench, `Neck::gap0` | `gap0 -= 3.59 square`, that is 287.4 / 80 (C). Minus, the opposite of heri, whose strip stands proud at the top. 0.3 becomes 1.08 lower at the saddle. Positive sign: foot of the neck face stands out | 0 |
| `mw` slot width | kasagi, tenon | passed as `mw` | 19.1, and 27 deep from the outside of the side |
| `stand` left at the waist when the linings are dry | heri, `over[f][i]` | add `stand cos^2(pi (s - 314) / 240)` within 120 of the waist: the side is further in, so the lip is wider (E shape) | 0 |
| `bond` of the blocks | gate | under 0.6 the master sends the player back. The strings pull 714 N over 5474 mm2, only 0.13 MPa (C), so a poor joint fails by peeling and years, not at once. We have no law for that and do not pretend to | 1 |

Depth and pitch: 1 mm less depth raises the air note by 0.54 % (C, `helmholtz(volume())`), about 0.8 Hz of our 141. Do not claim a change of tone from lining, cloth or blocks.

## 5. Test cases for the core

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | sagitta of the outline behind 68 at the neck, 76 at the tail | 0.395, 0.488 | 0.01 |
| 2 | rub neck block from 0: 20 full strokes of 20 | crown 0.280 | 0.003 |
| 3 | the same: 34 strokes | crown 0.347, gap under 0.05 | 0.003 |
| 4 | 40 full strokes of 50 | crown 0.646, it rocks | 0.005 |
| 5 | neck block gap 0.05, 6050 N, minute 3 / 9 | bond 1.00 / 0.43 | 0.005 |
| 6 | the same gap, 800 N, minute 3 | film 0.138, bond 0.891 | 0.003 |
| 7 | flat neck block, gap 0.395, 6050 N, minute 3 | 0.071 | 0.005 |
| 8 | plane: high 5.0 / 4.6 / 4.9 under a top of 5.0, bite 0.25 | 4.75 / 4.60 / 4.75 | exact |
| 9 | back edge i 30, bite 0.3, toward the tail / the neck | tear 0.77 / 0 | 0.03 |
| 10 | back edge i 80, bite 0.3, toward the tail; bite 0.1 | tear 0.10; 0 | 0.02 |
| 11 | depth between the lines at s 0, 309, 753 | 80.5, 96.4, 99.5 | 0.1 |
| 12 | tapes: all six / without 555 / none | run 97 / 177 / 681 | 1 |
| 13 | lining strain at R 59.5, skin 0.4 / 0.8 | 0.0107 / 0.0152 | 0.0002 |
| 14 | the same, dry / dry / damp with 0.8 | holds / breaks / holds | exact |
| 15 | skin 0.381, pitch 8.382, slot 1.524, R 25.4 | 0.0275 | 0.0002 |
| 16 | beam: 28 pegs from s 41 to 710, skin 0.4, 217 nodes from s 36 to 715 | worst 0.078, hold 0.93 | 15 %, 0.02 |
| 17 | 14 pegs over the same length | worst 0.38 at s 319, hold 0.83 | 15 %, 0.02 |
| 18 | 28 pegs less the two between 300 and 340 | worst 1.31 | 15 % |
| 19 | 28 pegs, all at minute 8 | hold 0.53 | 0.02 |
| 20 | dome slope at i 96, top / back | 0.0349 / 0.0582 | 0.0005 |
| 21 | wide: high 0.3, e 0.2, slope 0.0582, up 0.75 / 0.2 / 0 | 8.1 / 5.15 / 2.1, factor 1 / 0.517 / 0.016 | 0.01 |
| 22 | pocket: dep 1.0, cut 1.5, chip 0.4 / dep 1.0, cut 1.2, chip 0.8 | 1.4, torn 0 / 1.8, torn 0.90 | 0.01 |
| 23 | flat rim, prop 0.3 at i 33, 0 clamps / 28 clamps | worst 0.298 / 0.237 | 0.01 |
| 24 | `square` 0.3 | `gap0` + 1.08 | 0.01 |
| 25 | neutral player: `Body(3)` with no waku result | same edge, volume and voice as today | exact |

The reference model is `<scratch>/waku/` (`ref.py`, `laws.py`, `cases2.py`, `prop.cpp`). It is scratch and will vanish.

## 6. Parts and tools for CAD

Shapes are E, from general knowledge of these tools, except where marked.

| Thing | Size |
|---|---|
| Neck block | 68 x 39.4 x 80.5, face with 0.39 of crown, **grain across the guitar**. Slot 19.1 x 24.4 deep, open at the top, 65 down. Rod groove 10 x 7.8 on through. Two 7 mm holes, 21.1 and 51.1 down |
| Tail block | 76 x 19.4 x 99.5, crown 0.49, grain across |
| Lining, four strips of 679 | 6 wide, 15 high at the side, 5 inside. Slots 1.2 every 6.35, skin 0.4 against the side, **grain along the strip**. 107 slots each |
| Cloth strip | 18 x side depth less 1 at each end, 0.3 thick, plain weave showing, 12 pieces |
| Clothes-peg | wood, 75 x 10 x 12 closed, wire spring, red rubber band round the jaws, opens 14. It must clear 2.1 + 6 = 8.1 |
| Mould | two halves, 60 high, walls 45, bolted at neck and tail, inside is the outline of PLAN.md, windows for clamp jaws at both blocks |
| Spreader | threaded rod 8 with a hand nut, two cork-faced wooden pads cut to the waist, 100 high |
| Bar clamp | jaw reach 80, bar 300 |
| Small plane | sole 150 x 45, blade 36 |
| Mitre box | 260 x 60, slot for the ryoba, a hardwood stop strip 0.4 above the floor, a pin 6.35 from the slot for even spacing |
| Bank card | 85.6 x 54 x 0.76 (standard card size, from general knowledge) |
| Glue pot | jar in a water bath, thermometer |
| Chisels | 6 and 12 exist as `nomi_6`, `nomi_12` |

## 7. Hazards to show

- Chisel toward a thin wall: never a hand behind it. The commonest slip on this bench (E).
- Screw clamps: 3 kN on a finger breaks it. Fingers out before the last turns.
- Hot glue at 65 C and the water round it scald.
- Sawing small strips: hold them with a block, not with fingers.
- Dust: mahogany and rosewood are sensitisers (project's wood data, source not reopened). MDF dust from making the mould too. Respirator.
- The bent side under the spreader: too many turns and it cracks with a snap. Eyes away.

## 8. Figures already in the project

| Figure | Verdict |
|---|---|
| Depth of the sides 80.5, 96.4, 99.5 and "do not plane straight" | Right. Straight would be 7.9 too shallow at the waist (C) |
| Spare of 5 mm on the back edge | Reasonable. The project notes 3 to 6 from one forum. Not checked again |
| Step 7.1 tools: cam clamp | **Too weak.** The glue maker's pressure needs 4.7 and 6.5 kN. Use screw bar clamps. The six small quick-release clamps on the BOM will do only if you use most of them: a Quick-Grip gave 470 lb in one magazine's test (S `clamps`), so 3 for the neck block and 4 for the tail, and small ones are likely weaker |
| Step 7.3 "linings and side supports", in that order | **Wrong way round.** Tacoma glues the supports first and the linings over them (S). Builders warn of cracks that run round the end of a short support (S-snippet) |
| Step 7.3 tool: spool clamp | Use clothes-pegs. A spool clamp will not reach over an open rim well |
| BOM: 24 spring clamps for linings | **Too few.** One strip takes 28 |
| BOM: no mould spreader, cotton tape, clothes-pegs or glue pot found | Add them. The liquid hide glue there is a different product from the hot glue Frank Ford used, and we found nothing on it with cloth |
| BOM: 8 lining strips | Fine for bought ones. About 2.7 m are used (C) |
| CAD neck block 68 x 39.4, tail 76 x 19.4 | Plausible. StewMac sells 70 x 33 and blanks 25 thick for tails (S-snippet). Grain across is right |
| CAD lining 6 x 15 | Right size. A Martin measured 6.2 wide on a forum (S-snippet) |
| CAD lining grain, `uv='z'` | **Wrong.** The grain must run along the strip, or the skin snaps at the first bend |
| CAD lining: starts 38 from the centre | Leaves 4 mm of bare side beside the 68 mm neck block. Begin at 34 at the neck |
| CAD lining pitch 5.0 | Finer than the usual quarter inch (S `kerfglos`). Use 6.35 |
| Back braces end 9 inside the outline (`geometry.py`) | **They do not reach the lining**, whose inner face is at 8.1. Step 7.5 cuts pockets for them. End them at 3.0 like the X |
| Pockets 2.5 deep, 0.8 short of the side | Right as a target (S-snippet for the 0.8). But measure the brace: depth is its height, not a number |
| Truss rod slot 6.4 wide in block and top | Too narrow at the nut end, as kasagi found. 10 wide |
| Blocks 120 to 240, trim 60, linings 120 to 240, pockets 60 to 90 minutes | Plausible. Only shop tables with machines to compare |
| Wait of 12 h on blocks | Titebond asks 24 h before load (S-snippet, also in heri). Use 24 |

**Unknown, so do not present as fact:** the grip of a clothes-peg or a cam clamp; how far a splinter runs in a side; how proud builders really leave a lining (one page says only "slightly proud", S-snippet); how much a block moves with the seasons in this very joint; how much stiffness a lining adds; whether cloth or wood stops cracks better, which the forums argue about.
**An idea to check first:** Japanese lacquer workers glue hemp cloth over the weak places of a wooden core (`nunokise` 布着せ). It would suit the `tape` tool. We saw it only in a search summary, so it is not in the guide.

**Not opened.** This session's network allows a fixed list of hosts. search.luth.org (an article on this very question, the grain of a neck block), luthiersforum.com without www and community.middlebury.edu did not resolve. Two pages of www.luthiersforum.com answered with a check for robots; we left them and opened no more there. Two Fine Woodworking articles were behind a paywall. Search summaries did not always say which thread a sentence came from: sources marked "likeliest thread" in `waku.json` need a human eye before the link is shown. Pages were read through a tool that summarises them. The kanji are our own choice and should be read by a Japanese speaker.
