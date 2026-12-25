# hari: braces 力木

Bench specification for the programmer. Player text is in `hari.json`, and the five tool ids here are its five step ids. Units are millimetres, newtons, degrees and minutes unless a line says otherwise. The core works in metres.

Marks: **S** on a page we opened. **S-snippet** only seen in a search result. **S-notes** from this project's own notes of a page opened earlier. **C** calculated, sum shown. **E** our own estimate, nothing published was found. A word in backticks after an S is a key in the `sources` of `hari.json`.
No working luthier has checked this. Every rate at which a hand tool removes wood is E, tuned so that a careful hand succeeds and a careless one fails for the real reason.

## 1. Where it sits

After the top is thicknessed to 3.4 or less, before the top bench carves. Stage 4, all six operations, plus the patch that the project now lists as 5.2. The job ends with square, glued, uncarved braces. Five tools, in this order.

| Tool | Gate | Expert minutes (E) | Then wait |
|---|---|---|---|
| `billet` 材 | none | 75 | |
| `foot` 合 | strips planed to width | 80 | |
| `lap` 組 | both X feet done | 45 | |
| `gobar` 棒 | lap fitted, top 3.4 or thinner | 130 | 1 h between X and the rest, 24 h, then the cap and 1 h |
| `backs` 背 | none, can be done in the waits | 110 | 24 h after the strip, 1 h between pairs, 24 h |

Total 440 minutes. The project's stage 4 adds up to 405 to 630 (C). Offer the waits as the other benches do, with a button that lets the clock run.

**The one path, and why**

| Question | Who does what | We choose |
|---|---|---|
| Split or sawn stock | Builders split to find the fibre, or buy sawn blanks (S `split`, S-snippet `blanks`) | Split once. It shows the fibre, and it is the best moment of the bench. A sawn blank stays possible, with an unknown slope |
| Curve the foot by plane or only in the dish | Both are done (S-snippet `flex`, `roll`) | Plane first, dish last. From flat, the dish alone needs about 345 strokes for one X leg, against 46 after planing (C, our rub law) |
| Which leg is open on top | Either works | The leg from the bass shoulder. It is brace 0 in `Data.h` |
| Cap or cloth on the X | Carruth prefers spruce, about 50 long and at most an eighth of an inch thick (S-snippet `cap`) | Spruce, 3.0 thick. We can calculate it. We found no figures for cloth |
| Cap before or after carving | The project puts it after | Before. The top of the leg is still flat and bars can stand on it. Carving never touches the 40 on each side of the crossing |
| Back strip | "Martin way": one long strip, then cut it out for the braces. Others glue braces first and fit pieces between (S-snippet, a Luthiers Forum thread the search did not name) | One line of short pieces, then cut out |

## 2. Shared model

One pointer or stick moves the tool. One `press` 0 to 1 (trigger, or the tray slider with a mouse). A stroke is trigger down to trigger up.

**Pieces.** Length from `docs/PLAN.md`, sag `L^2 / (8 R)` (C).

| Piece | Length | Width | Height, square | Sag of the foot | Dish | Bars |
|---|---|---|---|---|---|---|
| X, two legs | 434.5 | 7.9 | 15.5 | 3.10 | 7.62 m | 7 each |
| upper transverse | 250.6 | 9.5 | 16.0 | 1.03 | 7.62 m | 4 |
| tone bar 1, 2 | 242.9, 230.9 | 6.4 | 12.0, 11.0 | 0.97, 0.87 | 7.62 m | 4 each |
| finger 1, 2 | 75.0 | 6.0 | 9.0 | 0.09 | 7.62 m | 2 each |
| hole strips, two | 98 | 20 | 2.0 | bends by itself | | 2 each, caul |
| bridge plate, maple | 88 and 176 by 38 | | 2.4 | bends by itself | | 4, caul |
| cap, spruce | 50 | 7.9 | 3.0 | flat | | 2, caul |
| back 1, 2 | 248.3, 239.7 | 8.0 | 13.0 | 1.69, 1.57 | 4.57 m | 4 each |
| back 3, 4 | 318.5, 359.4 | 8.0 | 13.0 | 2.77, 3.53 | 4.57 m | 5 each |

**Work in pairs**, as a luthier does: X with X, tone with tone, back 1 with 2, back 3 with 4. Middles aligned, so both get one curve. The upper brace goes alone. The finger braces need no plane on the foot: ten strokes in the dish curve them (C). So every foot is made by the player and nothing is made five times.

**One drag, several passes.** A drag books the passes it stands for: 5 when planing to width, 3 on a foot, 1 stroke of 300 in the dish for every 300 of travel. Say so in the tray. The minutes are honest because they count passes.

**Stations.** 61 along each brace, for foot, chalk, light and glue. **Beam**: spruce 12.133 GPa along, 0.946 GPa across the grain (project wood data, with its shear correction). `EI = 12.133e9 w h^3 / 12`: X leg 29.7 N m2 at 15.5 high, 54.8 at 19 (C).

**Bed.** The solver of `Body::bed()`: a beam on a bed that pushes but never pulls, 6e8 N/m2 for the glued foot, 2 % of that on abrasive. Both numbers are the project's own (E). Section 9 has it in full.

**Hardness.** `hard(J) = (2270 / J)^0.7`, as on the binding bench (exponent E): spruce 1, rosewood 0.344.

**If the player sharpened their own irons** (`togi`): every shaving `s` below becomes `bite(s)`, and each brace's bond is multiplied by `bond(w)` of the plane. Skipped: unchanged.

**Undo.** One step back restores the state before the last stroke, free, as a teaching aid. Glue cannot be undone once it is 15 minutes old. The honest remedies are in each tool and cost minutes.

## 3. The tools

### 3.1 `billet` 材  Split the stock

**See and do.** Three gestures.
1. *Strike.* The billet stands on the stump, end up, ring lines clear. Drag the blade over the end, turn it with the second axis, and pull the trigger to swing. The crack runs with a sound that falls in pitch. Success: a long tearing crack, and two clean faces fall open and shine.
2. *Rip.* Drag the saw along a pencil line. One drag is one cut.
3. *Plane between rails.* Drag from end to end. Success: the plane rides on the rails and stops cutting by itself.

**State**

| Variable | Unit | Start |
|---|---|---|
| `at` where the blade stands across the 50 | 0 to 1 | from the hand |
| `phi` blade away from square to the ring lines | degrees | from the hand |
| `crack` length opened | mm | 0 of 480 |
| `drift` how far the split leaves the sawn face over 480 | mm | seed, 2 to 24 (E). It is the sawmill's slope |
| `slope` of the fibres along the foot | mm per mm | 0.002 on a split face, `drift / 480` on a sawn face |
| `w[piece]` width | mm | 10 when ripped, 12 for the upper brace |

Billet 480 long, 60 across the rings, 50 along them (E). The blade lies along the 60 and halves the 50. Each half is then ripped into five strips: 4 x 10 + 12 + 4 cuts of 1.2 = 56.8 of 60 (C). Nine strips are needed: X 2, upper 1, tone 2, back 4. The finger braces come from the ends of the tone bar strips.

**Laws**

```
energy of one swing   E = 6 press            J.  4 J is a 0.5 kg mallet at 4 m/s             C from E
crack += 0.4 E / (176.3 x 0.060)   metres    176.3 J/m2 is Cut::splitEnergy() for Sitka      C, share 0.4 E (Cut::INTO)
off  = 2 |at - 0.5| ;  gone = 0.04 off x 480 a split started off centre runs to the thin side  E (Cut::WANDER)
thin = min(at, 1 - at) x 50 - gone - 7.2 |sin phi| ;  thick = max(at, 1 - at) x 50
flat height = thin - 1.5  or  thick - 1.5    1.0 to true the split, 0.5 for the old face      E
rip:    e += (hand - e) min(1, ds / 40) ;  w = 10 - max |e|                                  E
rails:  s = 0.05 + 0.15 press ;  w = max(rail, w - 5 s) for one drag
stiffness kept at slope a:  Ekeep(a), section 9     strength kept: Cut::keeps(a)             C, S-notes `usda`
```

Four good swings split it. With timid ones of 2 J it takes seven.

**Limits**

| Value | What happens | Basis |
|---|---|---|
| flat height 19 | needed for the X legs: 15.5 + 3.1 = 18.6, and 0.4 to spare | C |
| `at` 2.5 mm off centre | thin half 19.1, thick half 26.0. Everything still fits | C |
| `at` more than 4.7 mm off centre | thin half under 15.1, too low for a back brace. Take a second billet, 10 minutes | C |
| `phi` over 10 | ring lines lean in the brace. A note, not a fault. Tests disagree on how much it matters | S-snippet `quarter` |
| `slope` 1 in 25 | 96 % of strength, 98 % of stiffness | S-notes, C |
| `slope` 1 in 10 | 81 % and 88 %. The piece goes to the finger braces | S-notes, C |
| `w` under the rail + 0.2 | saw marks stay on one side. Use the strip for something narrower | E |

**Before it is too late.** After the first blow the crack shows on the long side. If it leans toward the thin side, stop, turn the billet over, set the blade in the middle of the other end, and strike there. `gone` then counts only the length you had opened before you turned it (E). The straightedge on the old sawn face shows `drift` as a widening shadow. A plane that climbs the fibre chatters: turn the strip, nothing is lost.

**Remedy.** A strip that is too thin for the X still makes a tone bar. Wood is cheap here. Say so.

**Master.** "On the middle. Always on the middle." / "Now you see the fibre. Follow it, not the saw." / "The rails say stop. Believe them."

### 3.2 `foot` 合  Curve the foot

**See and do.** Three gestures.
1. *Plane the curve.* The pair stands in the vice, foot up, the arc in pencil on its side. Press where the pass begins and drag to the tip.
2. *Rub.* The brace stands on its outline in the dish. Where you take hold is where your two hands go, one on each side of the middle. Drag to and fro. The trigger is the weight.
3. *Light.* Let go. The lamp comes on behind the foot. Success: the chalk is gone, the hands are off, and the line of light under the foot goes out.
Then a gauge line and a plane on the top edge. When the iron meets the line, a thin feather of wood peels away along it.

**State**

| Variable | Unit | Start |
|---|---|---|
| `ex[61]` wood above the true arc, negative is below it | mm | `x^2 / (2 R)`, 3.10 at the tips of the X |
| `chalk[61]` | 0 or 1 | 1 |
| `off` how far from its own place it was rubbed | mm | 0, it snaps to the outline within 15 |
| `h` finished height | mm | set by the gauge |

**Laws**

```
plane, from x0 to the tip:  ex[|x| >= x0] -= s ,  s = 0.05 + 0.15 press     3 passes a drag, starts spread evenly from the last start to this one
plane toward the middle:    ex -= s (1 + 2 min(1, 35 |x| / R))              the iron climbs the slope and digs           E
the ideal start of pass k:  x0 = sqrt(2 R s k)    39 for the last pass of 0.1, 217 for the first                         C
rub, per 300 of travel:     ex -= 1.4e-7 p(x) 0.3     p from the bed, load P = 10 + 50 press at the two hands            C, grit rate E (Body::GRIT)
chalk goes where one stroke took over 0.0005                                                                            as Body.h
radius of the foot:         1/Rf = 1/R - 2 a          a from a parabola fitted to ex                                     C
light:                      gap = ex.max - ex - straight line through the two places it stands on                       C
bevel = w off / R           0.24 for the upper brace rubbed in the middle of the dish                                   C
height you can still reach: 19 - sag - max(0, -min ex)                                                                  C
top edge:                   saw to 1.0 above the gauge line, then 0.3 a drag. At the line the feather peels.
                            Every drag after that is lost:  h -= 0.3                                                    E
```

What the rub law teaches by itself (C, only as good as the grit rate):

| X leg, 100 strokes | Foot becomes | Chalk gone after | Light in the middle | Cut below the arc |
|---|---|---|---|---|
| 30 N, hands at the quarter points | 7.73 m | 46 | 0.05 | 0.12 |
| 30 N, one hand on the middle | 8.47 m | 59 | 0.31 | 0.23 |
| 60 N on the middle | 9.54 m | 41 | 0.62 | 0.64, the leg is now too low |
| 30 N near the tips | 7.04 m | 77 | light at the tips, 0.26 | 0.28 |

**The heart of it: clean chalk is not proof.** Pressed in the middle, the leg bends, all the chalk goes, and the lamp still shines through. Only hands off tells the truth.

**Limits.** Light is drawn from a gap of 0.03 up, brighter as it grows. Up to 0.10 is good: 3 N, one finger, closes it on an X leg (C: `48 EI g / L^3`). The search gave 0.0008 to 0.05 mm for the smallest gap an eye can see against steel (S-snippet, the sources disagree), so 0.03 on an 8 wide sanded foot is E. Over 0.10 is a caution, over 0.30 a fault. X leg lower than 15.5 when `ex` went more than 0.40 below the arc.

**Before it is too late.** Planing: the pencil arc gets nearer, and each shaving is a little longer than the last. Long shavings from the first pass mean that you began too near the middle: a hump stays there and the tips go too low (case 8). Digging in: the plane jerks and the hiss breaks. Rubbing: draw the bend of the brace, magnified ten times, while the trigger is down. The player sees the leg give.

**Remedy.** Too flat or too round: rub on, hands moved out or in. A dig of 0.2 takes about 57 strokes to rub out (C). Too low: keep it, `h` is what it is, and the card says so. Or a new leg, 30 minutes.

**Master.** "Hands off. Now look." / "You are bending it. It will bend back." / "Start short. Come in slowly to the middle."

### 3.3 `lap` 組  Cut the crossing

**See and do.** Three gestures.
1. *Saw.* Two cuts in each leg, down to the gauge line. The edge of the blade rests against the knife line.
2. *Pare.* Lift the waste out in thin layers, half from each side.
3. *Slide.* Put one leg on the other and press with the trigger. It goes down as far as it wants to. Lift it out, find the shiny spot, one stroke of the file, again. Success: it goes home by hand with a soft low knock, and when you lift one leg the other comes with it.

**State**

| Variable | Unit | Start | Target |
|---|---|---|---|
| `wall[leg][2]` wood left inside the line, negative is gone past it | mm | uncut | 0 |
| `floor[0]` floor of the slot in the open leg, up from its foot | mm | 15.5 | 7.75 |
| `floor[1]` roof of the slot in the other leg, up from its foot | mm | 0 | 7.75 |
| `in` how far they have gone together | mm | 0 | 7.75 |

The slot is 7.98 long: `7.9 / sin 98` (C). Crossing 185 from the upper end, at 98 degrees (C).

**Laws**

```
saw set at e from the knife line, waste side positive:
    0 <= e < 0.5   wall = 0.15        the knife line guides it                    E
    -0.5 < e < 0   wall = -0.40       the whole kerf is on the wrong side         C, kerf 0.4 S-snippet `kerf`
    else           wall = e
depth per stroke 0.2 + 0.6 press                                                  E
pare the floor:  c = 0.1 + 1.4 press ;  floor -= c + (c > 0.5 ? 8 slope : 0)      a thick chip follows the fibre: 1 in 10 dives 0.8 over 8   C
pare a wall with the edge in the knife line:  press <= 0.4 stops at 0 ;  above: wall = -0.1 (press - 0.4) / 0.6     E
file: 0.015 a stroke                                                              E
slack[leg] = -(wall[leg][0] + wall[leg][1])
squeeze q  = min(946 (-slack) / 7.9 , 4.0) MPa,  0 if slack >= 0                  C. 4.0 is where Sitka crushes across the grain, S-notes
in = min(7.75, F / (2 mu (q0 + q1) 7.9)) ,  F = 80 press N ,  mu = 0.4            C from E
lift = max(0, floor[0] - floor[1])     the closed leg stands on the other one and its foot hangs in the air     C
```

One slot tight by 0.01 goes home with 59 N. Tight by 0.02 stops at 5.3. Tight by 0.033 crushes the wood (C). So "hand tight" is a real, narrow thing: one or two strokes of the file.

**Limits**

| Value | What happens | Basis |
|---|---|---|
| slack 0 to 0.13 | good, holds when lifted | S `fit`, a limit for tenons |
| slack 0.13 to 0.5 | rattles. Glue a shaving 0.1 thick to the wall, 5 minutes and 1 h | S-snippet `cap`, times E |
| slack over 0.5 | another leg, 30 minutes | E |
| `lift` 0.05, 0.10, 0.30 | bond of that leg 0.87, 0.80, 0.54 with seven bars | C |
| `floor[0]` 6.75 | the open leg keeps 15 % at the slot, not 20 %. A cap brings it back to 1.0 | C |

**Before it is too late.** The gauge line. Leave 0.3 and take that with light chips. When it jams, the shiny patch is on the tight wall and nowhere else, and the pitch of the slide climbs before it stops. The dry X in the dish shows a missing foot as light along one whole leg.

**Remedy.** Floor too high: pare. Too low: a slip of spruce on it, 10 minutes and 1 h. There is no mallet on this tool, on purpose.

**What a loose lap does.** We do not say that it changes the tone. Inside the finished guitar the open edge at the crossing is pulled, because the top sinks there, and a push fit cannot hold a pull. The cap does that. A loose lap costs glue, rattles, and lets the legs sit crooked.

**Master.** "One stroke. Then try again." / "Push with your fingers, not with your temper." / "Lift it. Does the other one come? Good."

### 3.4 `gobar` 棒  Glue in the go-bar deck

**See and do.** Four gestures, in three rounds.
1. *Read the air*, lay the sheet of card on the grit, then the top, show face down.
2. *Spring a bar.* Take a rod, press the trigger to bow it, set its foot on the brace, let go. It snaps straight against the lid and hums. Success: a bead of glue wells up along both sides, unbroken.
3. *Slice the bead* when it has turned to rubber. It comes away in one string.
4. *Drop the plate in* between the legs. It slides toward the crossing until both edges touch.

| Round | Pieces | Bars | Then |
|---|---|---|---|
| 1 | X | 14 | 1 h |
| 2 | bridge plate, upper brace, tone bars, finger braces, hole strips | 4 + 4 + 8 + 4 + 4 = 24, all you own | 24 h |
| 3 | cap on the open slot | 2 with a caul | 1 h |

**State**

| Variable | Unit | Start |
|---|---|---|
| `rh` | % | the shop's, from the top bench |
| `dry` was every bar set once without glue | yes, no | no |
| `clock[piece]` since the brush touched it | min | |
| `bars[piece]` = {place, minute, lean} | mm, min, degrees | none |
| `slid[piece]` sideways off its line | mm | 0 |
| `bead` age on the X, or sliced | min | |
| `spare` room each side of the bridge plate | mm | -1.0, it is cut too big |

**Laws**

```
force of a bar  F = 27.7 x 1.12 (1 + s/2 + 0.35 s^2) ,  s = 1 - opening / 609.6      31.6 N at 585, 33.9 at 508. Use 31.5 for all      C, glass 41.4 GPa S-snippet `rod`, end factor E
bow at the middle = (2 / pi) sqrt(s) 609.6                                           78 at 585                                        C
gap along the foot = max(ex) - ex , plus lift away from the slot for the closed leg
film = what the bed solver leaves open + bevel / 2 + (load >= 20 N/m ? 0.05 : 0.25)                                                   C, 20 N/m from squeeze flow at an E thickness of glue
bond = mean of clamp(1 - (film - 0.15) / 0.35)                                       0.15 is the project's glue law, S-notes
       x clamp(1 - (first bar - 5) / 2) x clamp(1 - (last bar - 10) / 5)             open 4 to 6, in all 10 to 15 minutes             S `tb`
one bar takes 10 s if `dry`, else 20 s ;  the brush takes 1.0 min for the X, 0.3 for any other piece                                  E
lean over 3 degrees:   slid += 0.4 (lean - 3) / n    n = bars standing on that piece, this one too                                    E
lean over 15 degrees:  the bar jumps out, a dent 0.3 deep on top of the brace                                                         E
bead: 0.72 fat at 7.9 wide where the load is over 20 N/m, none where it is not                                                        C
bead rubbery from 20 to 40 min: 2 min to slice. Later 6 min. Not at all: the plate stands on it, gap 0.7                              E
plate:  each plane stroke gives 0.1 a side ;  if spare < 0 it stops  -spare / 0.755  short of its place                               C, sin 49
```

| Bars on a true X foot | Share pressed | Bond |
|---|---|---|
| 3 | 0.41 | 0.83 |
| 5 | 0.90 | 0.97 |
| 6 or 7 | 1.00 | 1.00 |
| 7 on a foot never curved | 0.34 | 0.75, and the gap that remains is only 0.06 |

**The trap to show.** Seven bars pull a flat foot down until it looks shut. The bead even comes, near the bars. Then the bars go, and half of the dome goes with them. A third of the bead is the only warning, so draw it honestly.

**What the dome becomes** (C, worked for a guitar that lives at 45 %):

```
1/R = 1/R0 - keep (1/R0 - 1/Rf) - C (emc(rh) - emc(45))       top: R0 7.62, keep 0.479, C 0.0490.   back: R0 4.57, keep 0.638, C 0.0426
```

`keep` is the braces' own share of the stiffness of brace and plate together. `C` is the plate's shrinkage across the brace, 4.3 % for spruce and 2.6 % for rosewood from wet to bone dry. Taking 50 of plate as working with each brace is the project's assumption. With 30 or 120 instead, `C` of the top runs from 0.040 to 0.062. Treat the result as a direction, not a forecast.

| Glued at | Top, true feet | Back, true feet |
|---|---|---|
| 40 % | 5.9 m | 4.0 m |
| 45 % | 7.6 | 4.6 |
| 50 % | 10.8 | 5.4 |
| 60 % | flat | 8.9 |
| 45 %, feet never curved | 14.6 | 12.6 |

**Limits.** 40 to 50 %, as the project says. Taylor builds near 50 % (S `taylor`). Under 40: a caution, too much dome later. Last bar after 10 minutes: weaker. After 15: nothing holds. `slid` over 0.5 you see the pencil line, over 1.0 is a caution. Bond under 0.9 a caution, under 0.5 a fault. Bond of the last 40 at any end under 0.5: that end will lift (E).

**Before it is too late.** The bead is the instrument. Draw it as each bar lands, only where the foot is pressed. A gap in the bead means add a bar there now. The clock is a bowl of glue that slowly loses its shine, not a number.

**Remedy.** Under 5 minutes: take the bars off and move the brace back, free. Up to 15: strip it, wipe, dry a day. Later: warm knife, 45 minutes a brace, and the foot must be done again (E).

**Cap.** Stiffness of the open leg at the slot, brace and top together, against a whole brace (C): bare 0.20, cap of 1 mm 0.50, 2 mm 0.79, 2.5 mm 0.94, 3 mm 1.09. If the closed leg stands proud by `lift`, plane it flush first, or the cap rocks: `capBond = clamp(1 - (lift - 0.15) / 0.35)`.

**Master.** "First without glue. All of them." / "Upright. The first one pushes hardest." / "Look at the bead. It tells you everything."

### 3.5 `backs` 背  Brace the back

**See and do.** Four gestures.
1. *Lay the strip*: five short pieces along the seam, a caul, a bar every 60. Put the joins where the braces will stand, and they vanish.
2. *Saw* down both sides of each brace, through the strip.
3. *Chisel out* the piece between. Success: the chisel stops biting, the sound changes from a crunch to a dry scrape, and dark rosewood shines in the gap.
4. *Stand the braces* and spring the bars, as before. Next day the straightedge rocks on the outside.

**State**

| Variable | Unit | Start | Target |
|---|---|---|---|
| `cut[4][2]` saw depth | mm | 0 | 2.5 |
| `crumb[4]` strip left on the floor | mm | 2.5 | 0 |
| `nick[4]` deepest mark in the rosewood | mm | 0 | under 0.3 |
| `room[4]` gap less brace width | mm | from the knife lines | 0 to 0.3 |

**Laws**

```
saw:     d = 0.1 + 0.3 press in spruce, x 0.344 once it is in rosewood ;  what goes past 2.5 is nick
chisel:  c = 0.1 + 0.9 press ;  crumb -= c ;  if c > crumb:  nick = max(nick, 0.344 (c - crumb))
chisel before both saw cuts are through:  the strip tears 3 beside the gap                                                            E
crumb lifts the middle of the brace over 18 of its length ;  bond from the bed solver, as in gobar
room < 0:  the brace sits on the strip, crumb counts as 2.5
```

| Crumb left under back brace 4, five bars | Bond |
|---|---|
| 0 | 1.00 |
| 0.1 | 0.77 |
| 0.3 | 0.48, a hand's breadth hangs in the air |
| brace on top of the strip, 2.5 | 0.10 |

**Limits.** The back is 2.6 thick. `nick` to 0.3 hides under the brace, over 0.5 beside a brace can start a crack (E). Light under a brace over 0.10 is a caution, as for the top. Straightedge of 300 on the outside next day: 2.5 of air under each end when it rocks on the middle, 1.3 if it was glued at 60 % (C: `150^2 / 2R`). The top gives 1.5.

**Before it is too late.** The rosewood is 4.6 times as hard as the spruce (S `janka`, `sitka`: 10440 against 2270 N). Rumble rises to its full height at the first touch of it. In the saw cut the dust turns from cream to purple brown.

**Remedy.** Torn strip: glue the piece back, 5 minutes. Nick beside a brace: thin glue and a small spruce patch, 10 minutes and 1 h.

**Master.** "Listen. That was rosewood. Stop." / "Two braces, then a rest. Four is a race." / "A crumb is a mountain, down here."

## 4. What carries forward

Keep one struct next to the guitar and save it with it:
`Made { bool own; double rh, rhBack, footTop, footBack; struct { double h, bond, slope, dx; } b[13]; double cap, capBond, floor; }`

**Neutral: `own = false`.** Then `Bench::brace()` and `Body::backPlate()` run exactly the lines they run today. Use an early return, so that every existing test stays bit for bit the same.

| Result | Where | Exactly how | Neutral |
|---|---|---|---|
| Height `h` | `Bench::brace`, `Brace::h` and `blank` | `Vec(60, h)` in place of `b.h`. Carving goes on from there | 15.5, 16, 12, 11, 9, 13 |
| Sideways slip `slid` | `Brace::x0` to `y1` | move both ends square to the brace | 0 |
| Fibre `slope` | `Brace::E` | `12.133e9 x Ekeep(slope)` | 12.133e9 |
| `bond` | new `Brace::bond = 1`, one line in `Plate.h` | `EI = own + bond x (rest)`, where `own = E w h^3 / 12` and the rest is the two terms that join brace and plate | 1 |
| Cap and slot | new `Brace::soft`, empty | brace 0 only, station 25 of 60: `EI x min(1, bare + (capped - bare) capBond)` with `bare` and `capped` from the table in 3.4 | empty, counts as 1 |
| Air at gluing | `Bench::gluedRH` | set it from `rh`. The mentor, the grade and `Ageing` already read it | the shop's air at the click |
| Dome of the top | `Body::archOf(top, 7.62)`, `Setup::DOME` | use `dome(0, rh, footTop)` instead of 7.62, as a member with that default | 7.62 |
| Dome of the back | `Body::archOf(back, 4.57)` | `dome(1, rhBack, footBack)` | 4.57 |
| Lower crown at the saddle | neck bench, `Neck::gap0` | `gap0 += 12.9 (1/7.62 - 1/R)` in mm, kept within 1.5 (C: `160.6^2 / 2`, half the width of the body there). 0.50 at R 10.8, 0.81 at 14.6 | 0 |
| Back braces | `Body::backPlate()` | same four fields as the top | today's |
| Minutes | `Bench::brace` | book 0 instead of 120 minutes and 24 h, because this bench has booked its own | 120 + 24 h |
| No cap, `capBond` under 0.5, loose end, `nick`, `slid`, spares, minutes | the guitar's card and the mentor | print them | dashes |

**What it is worth in sound.** I ran a scratch copy of `Plate.h` and `Body.h` with these changes (C, Sitka 2.9, tapered ends, rosewood back 2.6, good rim):

| Change | Third note, free plate | Main note, top on the rim | Top note, closed box |
|---|---|---|---|
| none | 176.5 Hz | 179.4 | 231.7 |
| X bond 0.9 | 175.7 | 177.5 | 230.4 |
| X bond 0.5 | 171.8 | 169.2 | 224.9 |
| all top bonds 0.5 | 167.6 | 164.5 | 222.1 |
| X only 14.5 high | 174.1 | 174.9 | 229.1 |
| X slope 1 in 10 | 174.1 | 176.5 | 229.7 |
| slot with no cap | 176.4 | 178.9 | 231.3 |
| top dome 10.8 / 14.6 | 176.5 | 175.3 / 173.4 | 229.1 / 228.0 |

**An honest result.** Leaving out the cap hardly changes a note. It is about strength: the project's stress run puts wood at the open X at 1.9 to 2.4 MPa across the grain, against about 2.6 for Sitka, and held for years perhaps 1.6. So a missing cap is a warning on the card, not a change of tone. Do not invent a sound for it.

**Grade**, in this order, with `rank()`: both X feet show no light over 0.10 with hands off. Lap slack 0 to 0.13 and `lift` under 0.10. Glued at 40 to 50 %. Every bond on the top at least 0.9. Cap at least 2.5 thick with `capBond` 0.9. Back braces on bare rosewood, bond at least 0.9, `nick` under 0.3.

## 5. Test cases for the core

Bed cases: 61 stations, bars from 20 inside one end to 20 inside the other, evenly spaced, 31.5 N. Rub cases start from `ex = 0.15 + 0.12 sin(2 pi x / 110 + 1) + 0.10 (x / 217.25)^2`, x from the middle, leg 7.9 x 19.

| # | Input | Expected | Tolerance |
|---|---|---|---|
| 1 | billet: swings of 4 J / 2 J / 6 J to split 480 | 4 / 7 / 3 | exact |
| 2 | billet: `at` 0.45, `phi` 0 | flat height 19.08 and 26.00 | 0.02 |
| 3 | billet: `at` 0.40 / 0.50 | thin half 14.66 / 23.50 | 0.02 |
| 4 | `Ekeep` at 1 in 25 / 1 in 10 | 0.979 / 0.882 | 0.002 |
| 5 | rails: w 8.1, rail 7.9, one drag at press 0.33 | 7.9, and a second drag takes nothing | exact |
| 6 | sag: X / upper / back 4 | 3.097 / 1.030 / 3.533 | 0.005 |
| 7 | foot: 31 passes of 0.1 at `sqrt(2 R s k)`, X | `ex` from 0 to 0.098 | 0.005 |
| 8 | foot: 31 passes of 0.1, all begun 100 from the middle | hump 0.58 at 94, hollow -2.43 at 101 | 0.03 |
| 9 | rub: 30 N at the quarter points | chalk gone at stroke 46, foot 7.73 m after 100 | 2 strokes, 0.05 m |
| 10 | rub: 30 N on the middle | chalk gone at 59, foot 8.47 m after 100, light 0.31 | 2, 0.1, 0.03 |
| 11 | rub: 60 N on the middle, 100 strokes | foot 9.54 m, 0.64 below the arc, height left 15.27 | 0.2, 0.05, 0.05 |
| 12 | rub: 30 N at 0.8 of the half length, 100 strokes | foot 7.04 m, light at the tips | 0.1 |
| 13 | upper brace rubbed 195.5 from its place | bevel 0.244, bond with 4 bars 0.938 | 0.003, 0.01 |
| 14 | lap: one slot tight by 0.01 / 0.02 / 0.05, 80 N | in 7.75 / 5.28 / 3.17 | 0.03 |
| 15 | lap: both slots tight by 0.01, 80 N | 5.28 | 0.03 |
| 16 | lap: saw at +0.2 / -0.2 on one wall | wall 0.15 / -0.40, slack from that wall -0.15 / 0.40 | exact |
| 17 | lap: chip 0.8 with slope 1 in 10 / chip 0.3 | floor down 1.60 / 0.30 | 0.001 |
| 18 | lap: floors 8.05 and 7.75 | lift 0.30, bond of the closed leg 0.542 | 0.01 |
| 19 | true X foot, 3 / 5 / 6 bars | bond 0.830 / 0.972 / 1.000 | 0.01 |
| 20 | flat X foot (gap 3.10 in the middle), 7 bars | gap 0.058, bond 0.753 | 0.01 |
| 21 | hollow 0.3 deep, 80 long, 50 from the middle, 7 bars | gap 0.289, bond 0.883 | 0.01 |
| 22 | true foot, first bar 6 min and last 8 / first 3 and last 12 / last 15 | 0.50 / 0.60 / 0 | 0.005 |
| 23 | cap 3 x 7.9 x 50, two bars, bare / with a 10 caul | 0.863 / 1.000 | 0.01 |
| 24 | bar at 585 / 508 of opening | 31.6 / 33.9 N, bow 78 / 158 | 0.2, 1 |
| 25 | first bar leaning 8 / third bar leaning 8 / 2 | slid 2.0 / 0.67 / 0 | 0.01 |
| 26 | dome top: 45 % true / 50 % true / 45 % flat foot | 7.62 / 10.77 / 14.63 m | 0.03 |
| 27 | dome back: 40 / 50 / 60 % | 3.98 / 5.39 / 8.93 m | 0.03 |
| 28 | stiffness at the slot: no cap / 2 / 3 / 3 with `capBond` 0.5 | 0.203 / 0.790 / 1 / 0.645 | 0.005 |
| 29 | plate `spare` -1.0 / -0.3 / 0.4 | 1.32 / 0.40 / 0 short of its place | 0.01 |
| 30 | backs: crumb 0.2, chip 0.5 | crumb 0, nick 0.103 | 0.002 |
| 31 | backs: crumb 0.1 / 0.3 / 2.5 under brace 4, 5 bars | bond 0.767 / 0.484 / 0.100 | 0.01 |
| 32 | crown: R 7.62 / 10.77 / 14.63 | `gap0` + 0 / 0.495 / 0.811 | 0.003 |
| 33 | neutral player: `own = false` | every number of `test_sim` and `test_body` as today | exact |
| 34 | X bond 0.5, plates as in section 4 | 169.2 Hz on the rim, was 179.4 | 0.5 |

In 28, `soft` is capped at 1, so a 3 mm cap gives 1 and not 1.09. In 28 with half a bond: 0.203 + (1.087 - 0.203) x 0.5.

## 6. Parts and tools for CAD

Shapes are E, from general knowledge of these tools, except where marked.

| Thing | Size |
|---|---|
| Billet | 480 x 60 x 50, ring lines run along the 50, about 1.5 apart |
| Wooden mallet | head 60 dia x 110, handle 280, 0.5 kg |
| Splitting blade | `nata` exists. Edge at least 65 long, to cross the 60 |
| Rails | pairs of hard maple 500 x 25, heights 7.9, 9.5, 8.0, 6.4, 6.0 |
| Kanna, small kanna | `kanna` exists, iron 57. Two strips 19 high fit under it side by side |
| Rough strip | 445 x 19 x 10, X after planing 445 x 19 x 7.9 |
| Arc templates | plywood 460 x 40 x 3, radius 7620 and 4570 |
| Dish, top and back | 610 dia (project BOM, 24 inch), 14 thick in the middle, rim higher by 6.1 and 10.2 (C: `305^2 / 2R`). The CAD has 634 |
| Card sheet over the grit | 600 dia x 1, one radial cut |
| Lamp | small oil lamp or a shaded bulb, flame level with the dish |
| Sliding bevel | stock 120, blade 180, set at 98 degrees |
| Dozuki | exists. Kerf 0.4 |
| Lap, both legs | slot 7.98 long, 7.75 deep, 185.0 from the upper end |
| Fine file | 150 x 12 x 3 |
| Go-bar | glass rod 4.75 dia x 609.6, rubber tip 9 dia x 12 at each end. 24 of them (project BOM). At 585 it bows 78 at the middle. Draw the bow as half a sine wave |
| Go-bar deck | exists: 616 clear. With dish 14.4, top 2.9 and leg 15.5 the opening is 583 (C), right for these rods |
| Cauls | spruce 10 thick: 20 x 98, 38 x 150, 8 x 50, 18 x 430 in lengths of 110 |
| Bridge plate | corners in `docs/PLAN.md`, 2.4 thick. It clears each leg by 0.37 to 0.56 (C) |
| Cap | 50 x 7.9 x 3.0, grain along the brace, ends bevelled over 8 |
| Back strip | 18 x 2.5, five pieces, 42 to 473 from the neck end, joined at 62, 170, 300 and 410. Grain runs across the back |
| Bead | quarter round, 0.72 at a 7.9 foot, 0.79 at 9.5, 0.64 at 6.4 (C) |
| Glue brush | exists |

## 7. Hazards to show

- **Go-bars.** Each holds about 0.8 J (C: 31.6 N x 24.6 mm). If all of it went into the rod, 22 g, it would leave at about 8 m/s (C, glass at 2000 kg/m3 E). Glasses from the first bar to the last, face out of line, a hand round each when it comes off. Glasses stay on while any bar is up, also for looking at the bead.
- 24 bars lift the lid with 756 N (C). The deck's nuts must be tight. A light lid needs its rods, not a weight.
- Sawing glass rod: tape round the cut, gloves and a respirator. The dust is glass.
- Splitting: billet on a stump or in a vice, never between the feet, free hand off, glasses.
- Pull saw and pull plane cut toward you. Clamp the work, body out of the path.
- Chisel: both hands behind the edge. The lap tempts you to hold the leg in the hand. Do not.
- Dish: it takes skin as fast as wood. Fingertips above the foot.
- Dust: spruce and rosewood are both listed as sensitisers (S-notes, project wood data and the binding bench). Respirator for rosewood.
- For the wood: the dish is lined with grit, and the top lies in it show face down. Without the card sheet the show face is scratched. In the simulator the top cannot be laid down before the sheet is there.

## 8. Figures already in the project

| Figure | Verdict |
|---|---|
| Domes 7.62 and 4.57 m | A choice. They match the 25 and 15 foot dishes in the BOM. StewMac's kit uses 8.5 and 6.1 (S-snippet `kit`) |
| 4.1 "rings run vertically, no runout" | Right. Add the order: split across the ring lines first, then rip along them |
| BOM: three blanks 19 x 2 x 3/4 inch | Enough, if the brace stands along the 2 inch side: four strips a blank, nine needed (C). Laid the other way, 19.05 leaves only 0.4 for truing both faces of an X leg |
| BOM: no billet to split | **Missing.** The BOM note names one at 8 dollars, size not shown. Add it, or say that sawn blanks have an unknown slope |
| 4.2 kanna and dish, 45 to 90 min | Plausible (E). We take 80 |
| 4.3 "Hand-tight, flush at the crossing" | Right, and now it has numbers: slack 0 to 0.13 |
| 4.3 "Loose: make another leg" | A little strict. Up to 0.5 a glued shaving will do (E) |
| 4.4 bars every 50 to 75, 10 minutes, wait 1 h | Right. Seven bars stand 66 apart. Titebond asks for 30 to 60 minutes in clamps (S `tbfaq`) |
| 4.4 40 to 50 % | Kept. By our sum the two ends of that window give domes of 5.9 and 10.8 m. **Aim for 45** |
| 4.5 cut the plate to the braces, 24 h | Right |
| 4.6 strip 18 x 2.5 | Plausible. Carruth makes his "as thin as I can", 6 to 7 wider than any inlay on each side (S, Luthiers Forum, p=644550) |
| 5.2 cap "about 2 mm thick", after carving | **Change.** 2 mm gives back 0.79 of the stiffness, 3 mm all of it (C). Glue it before carving. Then 5.2 leaves the list of the carving stage |
| 5.2 cotton cloth, 40 square | Could not confirm. We found no figures |
| 5.4 carve the back braces | The simulator's `Body::backPlate()` starts with them already carved: 3.6 at the ends. No bench lets the player do it. Offer it on the carving bench |
| CAD `go_bar`: oak lath 598 long, 24 bow | **Disagrees** with the BOM, which has glass rods. At 598 a rod must bow 54, at 583 it bows 80 (C) |
| CAD dish 634, BOM 610 | Small mismatch. The dish also hangs 37 over each side of the 560 base. It stands, but looks wrong |
| `Body.h` glue law `1 - (t - 5) / 7` for each clamp | Stricter than ours between 5 and 10 minutes. There every clamp covers its own bit of open glue. Here the first bar puts the whole foot down. Keep both, or use ours for both. The architect should decide |
| `Bench::brace()` 120 min | Low for a hand builder. Ours is 330 for the top alone, billet included |
| BOM | No chalk, sliding bevel, hacksaw or card sheet found. Spruce for the strip, cap and cauls comes from the top's offcuts |

**Unknown, so do not present as fact:** how fast 80 grit cuts a brace, how much a mallet blow opens a dry billet, the friction of wet glue under a leaning bar, how much of the calculated dome loss creeps back over the years, the strength of a cloth patch, and whether upright rings make a brace stiffer. We could not open the go-bar deck page at liutaiomottola.com or Middlebury's page on back bracing (outside the allowed network), and StewMac refused the request (403). No Japanese page on gluing braces by hand was found beyond a search extract from Yamaha. The kanji for the tools are our own choice and should be read by a Japanese speaker.

**Read for this specification, beyond the guide's own list:** Luthiers Forum on back seam strips, viewtopic.php?p=644550 (opened). Luthiers Forum on parts that slide on wet glue, viewtopic.php?p=617091 (opened: builders stop it with cut-off staples or a drill bit left in as a pin, on head plates and fretboards. Nobody there mentions braces, so we did not add pins).

## 9. Reference code

Python, complete for the laws that need more than one line. It produced the bed, rub, dome and slot rows of the test table. SI units.

```python
import math, numpy as np
N, SEAT, EL, ER = 61, 6e8, 12.133e9, .946e9                       # stations per brace; N/m2
clamp = lambda v, a=0., b=1.: max(a, min(b, v))

def bed(e, F, EI, L, k0=SEAT):                                    # beam on a bed that can push but not pull. e: gap profile, m. Returns deflection and load N/m
    h = L / (N - 1); w = np.full(N, h); w[0] = w[-1] = h / 2; B = np.zeros((N, N)); on = np.ones(N, bool)
    for i in range(1, N - 1): v = np.zeros(N); v[i-1:i+2] = 1, -2, 1; B += EI / h**3 * np.outer(v, v)
    for _ in range(60):
        k = np.where(on, k0, 0) * w; z = np.linalg.solve(B + np.diag(k + 1e-9 * k0 * h), F + k * e); new = z > e
        if (new == on).all(): break
        on = new
    return z, np.maximum(np.where(on, k0 * (z - e), 0), 0)
def points(xs, P, L):
    f = np.zeros(N); h = L / (N - 1)
    for c in xs: t = (c + L / 2) / h; j = min(max(int(t), 0), N - 2); f[j] += P * (1 - t + j); f[j+1] += P * (t - j)
    return f
def bond(gap, bars, L, EI, t_open=2, t_all=5, P=31.5, bevel=0):   # metres, minutes. Returns widest gap mm, share pressed, bond 0 to 1
    if not len(bars): return gap.max() * 1e3, 0., 0.
    z, p = bed(gap, points(bars, P, L), EI, L); r = np.maximum(0, gap - z); film = r + bevel / 2 + np.where(p >= 20, .05e-3, .25e-3)
    b = np.clip(1 - (film - .15e-3) / .35e-3, 0, 1).mean() * clamp(1 - (t_open - 5) / 2) * clamp(1 - (t_all - 10) / 5)
    return r.max() * 1e3, (p >= 20).mean(), b
spread = lambda n, L: np.linspace(-L / 2 + .02, L / 2 - .02, n)   # n bars, the last ones 20 mm from the ends

def rub(ex, hands, P, L, EI, travel=.3):                          # one stroke in the dish. ex: wood above the true arc, m. hands: place from -1 to 1
    x = np.linspace(-L / 2, L / 2, N); f = np.zeros(N)
    for u in hands: q = np.exp(-((x - u * L / 2) / .05)**2); f += P / len(hands) * q / q.sum()
    return 1.4e-7 * bed(ex.max() - ex, f, EI, L, .02 * SEAT)[1] * travel       # metres of wood taken at each station; chalk goes where it is over 5e-7
def radius(ex, L, R): x = np.linspace(-L / 2, L / 2, N); return 1 / (1 / R - 2 * np.polyfit(x, ex, 2)[0])

def emc(rh, T=21.):                                               # already in Shop.h
    h = rh / 100; W = 349 + 1.29*T + .0135*T*T; K = .805 + .000736*T - .00000273*T*T; a = 6.27 - .00938*T - .000303*T*T; b = 1.91 + .0407*T - .000293*T*T
    return 1800 / W * (K*h / (1 - K*h) + (a*K*h + 2*a*b*K*K*h*h) / (1 + a*K*h + a*b*K*K*h*h))
def dome(back, rh, foot=None):                                    # radius in metres once the guitar lives at 45 %
    R, keep, C = (4.57, .638, .04261) if back else (7.62, .479, .04895); k = 1/R - keep * (1/R - 1/(foot or R)) - C * (emc(rh) - emc(45)); return 1 / max(k, .005)
def Ekeep(slope):                                                 # stiffness left when the fibres slope 1 in 1/slope. Sitka: 12.133, 0.522, 0.740 GPa, Poisson 0.467
    a = math.atan(slope); c, s = math.cos(a)**2, math.sin(a)**2; return 1 / 12.133 / (c*c / 12.133 + s*s / .5217 + s*c * (1 / .7401 - 2 * .467 / 12.133))
def slot(floor, cap, H=15.5):                                     # stiffness of the open leg at the crossing, mm, brace and 50 mm of 2.9 mm top together, against a whole leg
    a = math.radians(49.01); tx, ty = math.sin(a), math.cos(a); Ep = ER * tx**4 + EL * ty**4 + (4 * .7765e9 + 2 * .372 * ER) * tx*tx * ty*ty
    def EI(l):
        A = sum(E * b * (q - p) for E, b, p, q in l); z = sum(E * b * (q*q - p*p) / 2 for E, b, p, q in l) / A
        return sum(E * b * ((q - p)**3 / 12 + (q - p) * ((p + q) / 2 - z)**2) for E, b, p, q in l)
    top = (Ep, 50, -2.9, 0); return EI([top, (EL, 7.9, 0, floor)] + ([(EL, 7.9, H, H + cap)] if cap else [])) / EI([top, (EL, 7.9, 0, H)])
```
