# togi 研ぎ: the sharpening bench

Guide text for the player: `togi.json` (5 steps, 30 actions). This file is for the programmer.
Labels: **S** on a page I opened. **S-snip** seen only in a search result, page not opened. **C** calculated, sum shown. A C can only be as good as what goes in, so where the input is a snippet the row says S-snip. **E** our own estimate, tune it freely.

**Read this first.** The order of events and the signs (burr, white line, end grain, shiny flat) are well sourced. The wear rate is anchored on one published test of a Japanese iron. Most other rates (steel removed per stroke, hammer energy, tear depth) are E. They are chosen so that the times and the feel are believable. Do not show an E figure to the player as a fact.

## 1. The bench in one minute

The player gets a neglected kanna iron and one 24 mm chisel. Five tools, five gestures:

| id | kanji | gesture | the moment of success | the honest way to fail |
|---|---|---|---|---|
| `flat` | 砥 | scrub a pencil grid off a stone | the last pencil mark in the middle goes | skip it, and the edge comes out round |
| `ura` | 裏 | peck with a small hammer, slide the blade over the anvil | the shiny line closes from corner to corner | hit the bright steel and the blade cracks |
| `hone` | 研 | long flat strokes, then feel for the burr | the thumb catches all the way across | rock it, lean on the heel, or stop too early |
| `burr` | 返 | turn over, stroke, turn over, stroke, ever lighter | the white line under the lamp goes black | press hard and the burr tears off |
| `dai` | 台 | tap, sight along the sole, tap, pull a shaving | a full-width shaving you can read through | tap too far, or crowd the chip breaker |

Suggested order: `flat`, `ura`, `hone`, `burr`, `dai`. Leave `ura` optional. The start state lets a player get away without it this time and punishes it at the second sharpening. That is how it goes in life.

The chisel needs only `hone` and `burr`. When the player has done one iron and one chisel, offer: "The small plane and the other two chisels get the same edge you just made." Copy the player's own result, faults included, and charge the shop clock. Nothing is made better than their hand made it.

Expert time: about 12 minutes for one dull iron (2 flat, 5 on the 1000, 2 on the 6000, 1 burr, 2 setting). About 5 minutes for a chisel. Tapping out adds 10 to 15. All E. `process.json` gives 60 to 180 minutes for a first time with all the tools. I found no source for that, and it is not unreasonable.

## 2. State

Keep micrometres and millimetres inside this class and convert at the door (the rest of the core is in metres).

`struct Iron`, one for the kanna iron (width 57 mm, 6.6 mm thick at the bevel) and one for the chisel (24 mm, 5.2 mm). 15 stations across the width, `x[i] = ((i+0.5)/15 - 0.5) * W`.

| state | unit | start | meaning | what the hand or eye gets |
|---|---|---|---|---|
| `w[i]` | µm | 14 (seed 12 to 16) | width of the worn, blunt strip at the edge | white line under the lamp |
| `nick[i]` | µm | 0, one station at 40 (seed 20 to 50, station 3 to 11) | depth of a chip | bright dot; a raised line on the wood |
| `cut[i]` | µm | 0 | steel taken off square to the bevel since the last finished edge | |
| `burr[i]` | µm | 0 | length of the burr | catch under the thumb |
| `side` | ±1 | +1 | which face the burr leans to, +1 is the back | |
| `scr` | µm | 1.5 | deepest scratch on the bevel | grey or bright bevel |
| `beta` | deg | 28 | bevel angle | bevel gauge |
| `round` | deg | 0 | how much steeper the bevel is at the edge than behind it | narrow highlight band |
| `camber` | µm | 0 | how far the corners lag behind the middle | shaving narrower than the iron |
| `land[i]` | mm | `0.25 + 0.9 (2x/W)²` | width of the flat behind the edge | shiny line |
| `lift[i]` | µm | 0 | how far tapping has pushed the edge toward the back, not yet rubbed flat | |
| `back` | deg | 0 | rounding of the back | shavings jam under the chip breaker |
| `cracked`, `torn` | bool | false | | click; dark line |

Bench state: `dish[2]` hollow of the 1000 and 6000 side, µm, start 60 and 60. `water` 0 to 1, start 0. Plane state: `outL`, `outR` how far each corner stands out of the sole, mm, start -0.10 and -0.08 (seed ±0.03 of skew). `gap` chip breaker to edge, mm, start 2.0.

## 3. Constants

| name | value | label | from |
|---|---|---|---|
| `BETA` | 28° | E | our choice inside 27.5 to 30° (Covington, S-snip). See section 8 |
| `BED` | 38° | S-snip | Japanese Tools Australia lists about 38°. Andrew Hunter says about 39° (S). The CAD has 38 |
| `HARD` | 2.0 mm | E | hard steel is roughly 1 to 3 mm (S-snip) |
| weld line on the bevel | 4.26 mm from the edge | C | 2.0 / sin 28° |
| bevel length, kanna | 14.06 mm | C | 6.6 / sin 28° |
| `K1000`, `K6000` | 0.25 and 0.05 µm per stroke there and back, at 30 N on the kanna | E | set so a dull iron takes about 4 to 5 min |
| chisel area factor | × 801/266 = 3.0 at the same force | C | (57 × 14.06) / (24 × 11.08). Same abrasion, smaller face |
| scratch depth | 7 and 1.5 µm | C | half the grain. Charlesworth: 8000 stone, 3 µm grain, scratches up to 1.5 µm (S). Grains 14 and 3 µm (S-snip, other brands than King) |
| edge after the 1000 stone | 0.7 µm | S-snip | Science of Sharp, a different 1000 stone |
| edge after the 6000 stone | 0.2 µm | C | same source: 0.3 at 4000, 0.15 at 8000, so 0.3 × 4000/6000 |
| `NEED` | 4 µm of steel per µm of `w` | C | Beach: the worn strip on the chip side stays under 0.004 in = 0.10 mm (S-snip). 0.10 mm × sin 28° = 48 µm at `w` = 12, so 4 |
| dull line | `w` = 12 µm | S-snip | "about 12 microns" for a smoothing plane (bladetest). Beach resharpens at 8 pixels, 8 × 1.82 = 14.6 µm |
| 1 pixel in Beach's photos | 1.82 µm | C | 6 pixels = 0.00043 in (S-snip) |
| wear in Douglas fir | 0.067 µm per metre | C | his Tsunesaburo Blue Steel iron: 9 pixels after 200 passes over 4 ft (S-snip). 9 × 1.82 / 243.8 m. Half way his readings give 0.045 to 0.060 |
| burr left over | 1.5 µm thick | S-snip | Science of Sharp, after a 1000 stone |

## 4. The tools

### 4.1 `flat`, flatten the stone

**Sees.** The stone face-on, a pencil button, a diamond plate. **Does.** Click to draw the grid, then hold and scrub. Pad: "Press {A} to draw the grid. Hold {RT} and rub the {LS} in circles." Every 400 mm of hand travel on the screen's stone counts as one rub.

**Laws.**
- `removed += 2 µm` per rub on the 1000 side, `1 µm` on the 6000 side (E).
- The hollow is a shallow bowl, so pencil is left inside the ellipse with radius fraction `ρ = sqrt(max(0, 1 - removed/dish))` of the stone's half length and half width (C, geometry of a paraboloid). Draw exactly that. It is the whole pleasure of this tool: the marks shrink to a coin, then a dot, then nothing.
- When `removed ≥ dish`: `dish = 0`. If the player stops early: `dish -= removed`.
- Water: scrubbing dry does nothing after 5 rubs (the plate clogs, E).

**Numbers to expect.** 60 µm takes 30 rubs. After 15 rubs ρ = 0.707.

**Notices a fault.** The panel lays a straightedge on the stone: light shows when `dish > 20 µm`. Warn at 40 when they start to hone: "Light under the straightedge."

**Master.** "The rim goes first. Wait for the middle." After skipping: "A hollow stone teaches the edge its own shape."

### 4.2 `ura`, tap out the back

**Sees.** The iron bevel up, seen from above. The bright hard steel and the grey iron with the weld line between them, and a small steel block under it. The inset shows the back with the shiny flat. **Does.** The hammer never moves. Drag the iron: sideways picks the place along the edge, up and down picks the distance `y` from the edge. Click is one light peck burst, wheel sets the strength. Pad: "Slide the blade with the {LS}. Tap {RT}: a light pull is a light peck." One click stands for 10 pecks and 6 s.

Strengths (energy of one peck, C from m g h with a 5 cm fall): light 115 g = 0.056 J, use 0.05. Medium 0.12. Hard 0.25 (a 375 g genno gives 0.18).

**Laws.**
- `lift[i] += 4 (E/0.05) p(y) exp(-((x - x[i])/5 mm)²)` µm per click (E). `p = 1` from the weld to 12 mm, 0.4 beyond 12 mm (near the heel the iron is thick), 0 on the hard steel.
- **Crack** if `y < 4.26 mm and E > 0.02`, or `y < 6.4 mm and E > 0.1`, or `E > 0.2` anywhere (all E). That hard steel cracks when it is struck, or when the blow is too hard or badly placed: Speetjens (S). That blows on the iron nearest the steel are dangerous too: Sawmill Creek (S-snip).
- Rubbing the back flat (use the `burr` stroke with the back down, or a "Rub the back" button here): each pass of 10 strokes turns `q = min(5, lift[i])` µm into flat: `lift -= q; land += q/20` mm. The hollow is taken to rise 20 µm per mm behind the flat (E).

**Limits.** Aim for `land` 0.5 to 1.5 mm. Above 3 mm the back is slow to work and the hollow is being used up (Covington: rub only 3 to 4 mm from the edge, S-snip). `land ≤ 0` at a station: that part of the edge ends in the hollow and cannot be sharp (`w = 15` there at the end of sharpening).

**Notices a fault.** Sound first. On good ground a dull tock. Between 4.3 and 6.4 mm a higher, glassy tick at any strength, before a medium blow would crack it. On the bright steel a clear ping. Pad: a second small pulse. Draw the hammer's shadow so the point of impact is known before the click.

**Crack.** The iron is finished as it stands. Offer undo, or: "Grind it back past the crack: 2 hours." That resets the bench (E).

**Master.** "Only the grey iron. Never the bright steel." "Many small ones." If the player starts tapping when `land ≥ 0.5` everywhere: "It does not need this today."

### 4.3 `hone`, the bevel

**Sees.** The stone lengthwise, the iron bevel down, two hands. The inset is the bevel turned to the lamp. **Does.** Hold and draw to and fro along the stone. One full drag there and back counts as 10 double strokes. The bevel sits by itself if the hand is calm. Sideways position while stroking shifts the weight to one side (`skew` -0.5 to 0.5). Wheel, or {RS} up and down, tilts the iron. Buttons: Water, 1000 / 6000, Feel the edge, Look at the edge. Pad: "Hold {RT} to press and draw the {LS} to and fro. {X} for water. {Y} to feel for the burr."

**Laws**, for `n` double strokes on stone `g` with force `P` (10 to 60 N, 30 normal), stroke rate `v` (double strokes per second, 1 is normal), hand tilt `A`:
- `e = A - beta`, and 0 if `|e| ≤ 0.5°`: a wide bevel seats itself. `e += max(0, v - 1.5)`: haste rocks the blade 1° for every extra stroke per second (E).
- `dh = K_g (P/30) n`, times 0.3 if `water < 0.2` (E. That a dry stone clogs is Odate, S). `water -= 0.02` per double stroke.
- If `e < -0.5` (weight on the heel): nothing is cut at the edge, and `beta -= 0.01 dh` degrees. No burr will ever come. (Covington, S-snip; the rate is E.)
- Else at each station `d = dh (1 + skew · 2x/W)`: `cut += d`, `land -= d/(1000 sin beta)` mm (C, geometry).
- `need[i] = 4 w[i] + sin(beta) nick[i]` µm (C).
- On the 1000: `burr = clamp(2 (cut - need), 0, 200)` µm. On the 6000 the same rule with a ceiling of 40, and a longer burr shrinks: `burr = 40 + (burr - 40) exp(-dh/5)` (E. "Hundreds of microns" after a 1000 stone is S-snip).
- Scratches: on the 1000 `scr = 7`. On the 6000 `scr = max(1.5, scr - dh)`.
- `round += (max(0, e) - round) min(1, dh/20)`. `camber += (0.25 dish - camber) min(1, dh/20)`: the bevel remembers the last 20 µm of steel (E).
- Stone: `dish += D_g n (P/30) (1 - 0.8 spread)`, `D` = 0.30 and 0.10 µm, `spread` = share of the stone's length used over the last 5 drags (E).

**Feel the edge.** The thumb is drawn from the back out over the edge. It never moves along it, and the bench offers no way to do that. Rumble and a tick at every station with `burr ≥ 10 µm`. Success: all 15 stations. Show it as a faint line that lights up under the thumb, station by station.

**Look at the edge.** Lamp from behind the player. Edge brightness per station `clamp((w - 1)/11, 0, 1)`, plus a spark at each nick over 5 µm. The bevel's highlight covers the whole bevel at `round = 0` and narrows to a band as `round` grows: width fraction `1/(1 + 4 round)` (E. The sign itself is Speetjens, S).

**Numbers to expect.** With `w = 14`: burr everywhere except the nick after 260 double strokes, at a 40 µm nick after 320. Scratches gone after 110 on the 6000.

**Fails.** Leaving the 1000 early: `cut < need`, no burr, and the finished edge keeps `(need - cut)/4` of wear. Rocking: `round > 1.5°` costs clearance and life. Bevel under 26°: say it will chip. Over 31°: little room is left under the edge.

**Master.** No burr after 400 strokes with the weight on the heel: "You are polishing the soft iron. Fingers forward." Moving to the 6000 without a burr: "Did your thumb find anything?"

### 4.4 `burr`, turn it off

**Sees.** The 6000 stone. The iron, back down or bevel down. **Does.** Click to turn the blade over. Hold and draw for one pass (10 light double strokes). Force follows the wheel, or the depth of {RT}, 3 to 40 N, and is shown as a bar that should get shorter each time. Pad: "{A} turns the blade over. Stroke with the {LS}. Lighter each time."

**Laws.**
- A pass on the side where the burr lies: `burr *= 0.35`, `side = -side`. A pass on the other side changes nothing (E).
- `P > 20 N` while `burr > 20 µm`: it tears off. `torn = true`.
- Back down with the blade lifted more than 0.5°: `back = max(back, lift angle)`. A flat pass repairs 0.1° (E).
- Dry stone: no effect.

**Finish** (when the player lifts the blade off for good or picks `dai`): at each station
- `apex = 0.7 (scr/7)^0.813` µm (C, through 0.7 at 7 and 0.2 at 1.5).
- `w = max(apex, min(w, (need - cut)/4))`. If `burr > 1` or `torn`: `w = max(w, 1.5)`. If `land ≤ 0`: `w = max(w, 15)`.
- `nick = max(0, min(nick, max(0, need - cut)/sin beta))`. Then `cut = burr = 0`.

**Test on pine end grain.** `w < 1`: whole shaving, shiny face. 1 to 3: shaving breaks, face dull. Over 3: dust, crushed fibres (thresholds E; the test is S, two threads). Also offer the arm-hair test as a trap: it passes up to `w = 5`, and the master says: "A dull razor does that too." (S for the doubt, E for the 5.)

**Master.** "Lighter." "If you press, it tears." When the line is black: "Nothing to see. That is how it should look."

### 4.5 `dai`, set the iron

**Sees.** The plane upside down against the window, the camera looking along the sole: a hairline of iron, drawn 20 times too tall (say so on screen). Below it a clamped stick of spruce. **Does.** Click the iron's head left, middle or right; the back end of the body left or right; or the chip breaker. Wheel is light or firm (`q` = 1 or 3). Then drag to pull a shaving. Pad: "{LS} chooses where to tap, {RT} taps. {Y} turns the plane and pulls a shaving."

**Laws** (all E).
- Head at `s` in -1 to 1: `d = 0.02 q`. `outL += d clamp(1 - s, 0, 1)`, `outR += d clamp(1 + s, 0, 1)`.
- Back end of the body: near corner `-= 0.035 q`, far corner `-= 0.025 q`.
- Chip breaker: `gap -= 0.15 q`, and `outL, outR += 0.004 q`. It drags the iron along (S-snip: that this happens). `gap ≤ 0`: it has run over the edge. `gap = 0`, `w = max(w, 3)` everywhere, back to the stone.
- Shaving at station i: `t[i] = 1000 (mean out + (outR - outL)/2 · 2x/W) - camber (2x/W)²` µm, then through `bite` below. Width is the share of stations that cut. We take the shaving to be as thick as the iron stands out. That holds only for a well-kept sole.

**Success.** Width ≥ 54 of 57 mm, mean 30 to 50 µm, left and right within 10 µm, `gap` 0.2 to 0.5, no line on the wood. See-through finishing shavings are 0.025 to 0.05 mm (S-snip).

**Faults the player can read.**

| what they see | why | state |
|---|---|---|
| thick on one side, nothing on the other | skewed | `|outL - outR| > 0.03` |
| shaving with a slot, raised line on the wood | nick | `nick > 5` |
| narrower than the iron | camber or skew | width below 50 |
| concertina | chip breaker too close | `gap < 0.12` |
| shavings pack under the chip breaker | rounded back or a gap | `back > 0.5` |
| dust, a hiss with no body | dull or set too fine | `bite = 0` |

The sole itself is not worked on this bench. Say so in the guide's note if there is room. A kanna's sole touches in strips with 0.2 to 0.5 mm of hollow between them (Covington, S-snip), and Swensson checks it last of all (S).

**Master.** First clean shaving: "Listen to that." Tapping deeper with a dull iron: "Deeper is not sharper."

## 5. What an edge does: the four functions every bench reads

All take `w` in µm and lengths in µm or m as written.

- **`bite(t, w)`**: what an iron set to `t` really takes. `tmin = 5 + 3 w`. `bite = t · clamp((t/tmin - 1)/0.5, 0, 1)` (E). It fits two sourced points: a fresh edge takes contest shavings of 9 µm (Kenney, S), and at Beach's limit of 14.6 µm a 0.05 mm shaving fails.
- **`drag(w) = 1 + w/12`**, effort compared with a perfect edge (E). That effort rises early is S-snip: in the Japanese study it began at about 10 m.
- **`tear(t, w, gap, a) = 2 a t (1 + w/12) c(gap)`** µm deep, `c = clamp((gap - 0.1)/0.7, 0.1, 1)` with `gap` in mm, `a` = 0 with the grain to 1 against it (E). Sourced in direction only: with the chip breaker at 0.1 mm tear-out nearly stops (WoodCentral, S-snip), and at 1/16 in, 1.6 mm, a test in mahogany still tore badly (S-snip).
- **`bond(w) = 1 - 0.3 clamp((w - 12)/12, 0, 1)`**, strength of a glue face cut by this edge (E). That dull knives crush the cells and break their walls right at the glue line is S-snip (Pinus radiata). **How much strength is lost: unknown.** I found no figure. Keep the effect mild, say "weaker" and never a percentage.

**Wear.** `w[i] += k · c1 · c2 · c3 · L`, `L` in metres, only at the stations that cut.
- `k = 0.067 sqrt(J/2760) D` µm/m, `J` the Janka hardness in N from `woods.json`, 2760 for Douglas fir (S). The square root is E. `D = 1.5` for ebony, 1 otherwise (E).
- `c1 = 1 + 0.5 clamp((0.4 - gap)/0.3, 0, 1)`: a close chip breaker wears the iron faster (E; the study says 8, 6 and 2 µm deep at 0.1 mm, 0.2 mm and none, S-snip, but on the other face).
- `c2 = (10/clear)^1.41`, `clear = 38 - beta - round`, not below 3 (C from Old Chips, S-snip: 2268 shavings at 17°, 1226 at 11°. ln(2268/1226)/ln(17/11) = 1.41. The same source saw no gain above about 14°, so do not extend this upward).
- `c3 = 3` in end grain (E).

| wood | Janka N | k µm/m | last 0.02 mm shaving weakens after | 0.02 mm stops | dull (12 µm) after |
|---|---|---|---|---|---|
| Sitka spruce | 2270 | 0.061 | 46 m | 79 m | 194 m |
| Honduran mahogany | 4020 | 0.081 | 35 m | 59 m | 146 m |
| hard maple | 6450 | 0.102 | 27 m | 47 m | 115 m |
| East Indian rosewood | 10440 | 0.130 | 21 m | 37 m | 91 m |
| Gaboon ebony | 13700 | 0.224 | 13 m | 21 m | 53 m |

The order is sourced: ebony "dulling effect on cutters", Douglas fir "moderate blunting", rosewood sometimes carries "chalk-like deposits" that dull steel fast, spruce "easy to work" (all Wood Database, S). The spacing between them is E. One check: a forum test in maple got about 1230 ft (375 m) from an O1 iron before it quit (S-snip). Ours is dull for fine work after 115 m, and a 0.1 mm shaving stops after 307 m (`tmin` = 100 at `w` = 31.7, C). Same order, a little cautious.

Rosewood surprise (optional, E): every 10 m, one chance in five of `w += 2` and a 5 µm nick at one station. Message: "Chalk in the rosewood."

## 6. What carries forward

Export one small struct per tool: `Edge { bool own; double w, nick, nickAt, camber, clear, gap, out; }`, held next to the guitar, saved with it, and handed to each bench.

**Neutral value, exactly today's simulator:** `own = false`. Then `bite(t) = t`, width = the full iron, `drag = 1`, `tear = 0`, `bond = 1`, wear never accumulates, and no nick lines. Do this with an early return, not with a small `w`, so that every existing test stays bit for bit the same. Label it in the interface: "Working with borrowed, ready-sharpened tools."

| later step | today | change when `own` |
|---|---|---|
| `Cut::shoot` (seam) | takes `iron` | use `bite(iron)`. After each pass wear by `L = s1 - s0`, only at the 3 stations nearest the board, because the folded pair is 9 mm wide and that part of the iron does all the work. When it takes nothing, tell the two causes apart: `bite = 0` says "The iron skates. It is too dull for a shaving this fine." Otherwise keep today's message about the sole riding on the ends |
| `Cut::press` (glue) | `bond = ok/NE` | multiply by `bond(w)` as it was at the last stroke. Two fresh passes with a sharp iron cure it |
| `Cut::planeSide` (rosewood) | `cut` | `bite`, wear in rosewood |
| `Bench::plane` (thickness) | `c = min(cut, 2e-4)`, width 57 mm | `c = bite(c)`, width from the last shaving, wear in spruce. If the player split a bolt, `a = min(1, |runout|/0.1)` (E), and `a = 0` when they plane with the slope. Keep the deepest `tear` per cell. It must be planed or sanded away before the finish, so it costs thickness. A nick leaves a ridge `min(nick, c)` high |
| hari: gluing and carving braces | `Bench::carve(cut)` | `bite(cut)` with the chisel's edge, wear `2 × reach` per stroke. `bond(w)` on the foot of each brace |
| `Neck::pare` (heel, end grain) | 0.05 mm a pass | `0.05 · bite(50, w)/50`, wear with `c3 = 3` |
| `Neck::carve` (mahogany) | `cut` | `bite`, wear in mahogany |
| `Neck::trueBoard` and kasagi: ebony board | nothing to feel | shavings of 30 µm stay full until `w` = 5 (21 m) and stop at 8.3 (36 m), which is some 80 strokes along a 0.46 m board. So the player sharpens during this job |
| waku, heri, koma | new benches | same four functions. `bond` on blocks, linings and headplate |
| every bench | | `drag` drives rumble and sound. Above 1.4 the hiss loses its body, above 2 it is a dull scrape |

**Back to the stone.** Put a small button beside every plane and chisel. It opens this bench with the current iron. A touch-up at `w ≤ 1` needs only the 6000 (4 µm of steel, 80 double strokes, 1.3 min). At `w = 3` it is already 240 strokes, and the 1000 is quicker. So little and often wins without a rule that says so. Phil Evans gives the same advice: hone "religiously", grind "judiciously" (S).

**Typical load** (C): planing one leaf of a top from 4.5 to 2.9 mm in 0.05 mm shavings is 61 m without overlap, 121 m with half overlap. Both leaves are 242 m. So one sharpening in the middle of the job and a touch-up before the seam is about right.

## 7. Undo and warnings

Undo works as on the other benches: every stroke, tap, peck or button is one logged event, and undo replays without the last one. Real steel has no undo, so the panel names the real remedy beside it (crack: grind back; tapped too deep: strike the body; rounded bevel: back to the 1000). Seeded values must come from the seed, so that a replay gives the same iron.

Warn before it is too late, in this order: sound, then picture, then one line of text. Examples: glassy tick before the crack. Highlight band narrowing before the bevel is round. `land < 0.2`: "The flat behind the edge is nearly gone. Tap it out next time." `gap < 0.25`: the chip breaker's tap changes pitch.

## 8. Where makers disagree, and what we chose

| question | who says what | we choose |
|---|---|---|
| Bevel angle | Covington 27.5 to 30° (S-snip). Niwaki about 25°, 28 to 30° for hard wood (S-snip). fine-tools.com 30° for soft and up to 35° for hard wood (S-snip). Speetjens 25° for novices on chisels (S). Katz-Moses 25° with a 30° tip (S) | 28°, one flat bevel, all tools. It leaves 10° under the edge in a 38° bed. Thinner chips, steeper rubs |
| Second small bevel | Common in the West (Katz-Moses, S). Fox wants a flat bevel, never hollow ground (S) | none. The wide flat bevel is the beginner's guide |
| Lifting the back with a ruler | Puchalski does it on Western irons with a ruler up to 0.020 in (S) | no. On a kanna it takes away the flat that the chip breaker sits on (E) |
| Tap out or just rub the back | Hunter, Speetjens and Covington tap. Speetjens allows rubbing if you are not comfortable (S) | teach tapping, and offer rubbing as the safe way |
| Chip breaker | 0.5 to 1 mm, 0.2 to 0.3 for wild grain (Fred's DIY Plans, S-snip). 0.1 to 0.2 mm in the Japanese study (S-snip). 3/32 in, about 2.4 mm (Popular Woodworking, S-snip) | 0.4, and 0.2 for wild grain. A setting of 0.1 stalls a dull iron (WPlane, S-snip) and wears a sharp one |
| Soak the stones | Charlesworth: coarse ones yes, 4000 and finer no (S). Advice from a review and from buyers of the King runs from 3 to 30 min (S-snip) | 1000 side under water, 6000 side only splashed |
| Does a finer last stone make the edge last | Beach: after 100 passes the wear was the same from 15, 5 and 0.5 micron finishes, but finer cut easier and cleaner (S-snip) | the model does the same: a 1000 edge starts at 0.7 instead of 0.2 µm and wears at the same rate |

## 9. Test cases

`fresh(w)` means an iron with `w` everywhere, no nick, `beta = 28`. Dish 0, `P = 30`, `v = 1`, `spread = 0.8`, wet, unless said otherwise. All from the reference code in section 13.

| # | input | expected | tolerance |
|---|---|---|---|
| 1 | dish 60, 1000 side, 30 rubs; and after 15 | flat; ρ = 0.707 | 1 rub; 0.005 |
| 2 | `fresh(14)`, 200 strokes on the 1000 | cut 50.0 µm, burr 0 everywhere | 0.1 |
| 3 | 60 more | burr 18.0 µm | 0.2 |
| 4 | `fresh(14)` with a 40 µm nick at station 11, 260 strokes | burr 18.0, and 0 at the nick | 0.2 |
| 5 | 60 more | burr 48.0, and 10.4 at the nick; dish 34.6 µm | 0.2 |
| 6 | `fresh(14)`, hand tilt 26°, 300 strokes | burr 0 everywhere, `beta` 27.25° | 0.02 |
| 7 | `fresh(14)`, `v = 2.5`, 260 strokes | round 1.0°, clearance 9.0° | 0.02 |
| 8 | #3, then 110 strokes on the 6000 | scratches 1.5 µm, burr 29.0 | 0.2 |
| 9 | #8, then 4 passes: back, bevel, back, bevel; finish | burr 10.2, 3.6, 1.2, 0.4; `w` = 0.200 | 0.1; 0.005 |
| 10 | #3, 5 alternating passes, no 6000 | `w` = 0.70, `tmin` = 7.1 µm | 0.01 |
| 11 | #8, one pass on the back at 25 N; finish | torn, `w` = 1.5 | exact |
| 12 | #3, three passes all on the back | burr 6.3 (only the first counts) | 0.1 |
| 13 | `fresh(14)`, 120 strokes on the 1000, 110 on the 6000, finish | `w` = 5.13: still dull | 0.05 |
| 14 | dish 200 on the 1000, 260 strokes | camber 50 µm, dish 228 | 0.5 |
| 15 | #14's camber, `w` = 0.2, iron out 0.05 and then 0.02 mm | width 57 and 34.2 mm | one station, 3.8 mm |
| 16 | `fresh(0.2)`, 50 m of Sitka, gap 0.4 | `w` 3.24, `tmin` 14.7, `bite(20)` 14.4, `bite(50)` 50 | 1% |
| 17 | same with gap 0.1; same with `beta` 30° | `w` 4.76; 4.36 | 1% |
| 18 | `fresh(0.2)`, 50 m of ebony | `w` 11.4, `bite(50)` 27.6, drag 1.95 | 1% |
| 19 | peck at x 0, y 9 mm, 0.05 J | lift at the middle 4.0 µm, whole | 0.01 |
| 20 | peck at y 3 mm, 0.05 J; y 9 mm, 0.25 J; y 5.5 mm, 0.12 J | cracked, each time | exact |
| 21 | 4 rounds of light pecks at x = -20, -15 ... 20, y 9; then 10 passes on the back | middle flat grows from 0.25 to 1.67 mm, lift 0 | 0.02 |
| 22 | start iron, keep it dull and do 240 strokes on the 1000 each time | the middle flat is gone after 2; `w` there = 15 at finish | exact |
| 23 | out -0.10 / -0.08, 6 light taps in the middle, 1 at the left | 0.04 / 0.04 mm | 0.001 |
| 24 | #23, chip breaker 3 firm and 2 light from 2.0 mm | gap 0.35, out 0.084 / 0.084 | 0.001 |
| 25 | #24, 1 light tap on the left of the body | 0.049 / 0.059 mm | 0.001 |
| 26 | `tear(50, 0.2, 0.4, 1)`; `(50, 12, 0.4, 1)`; `(50, 0.2, 2, 1)`; `(50, 12, 0.4, 0)` | 43.6; 85.7; 101.7; 0 µm | 0.1 |
| 27 | `bond(12)`, `bond(18)`, `bond(30)` | 1, 0.85, 0.70 | exact |
| 28 | `own = false`: a whole run of `test_cut` and `test_sim` | same numbers as today | bit for bit |

## 10. CAD, millimetres

| part | size | label |
|---|---|---|
| kanna iron | 57 wide, 104 long, 7 thick, 6.6 at the bevel | project CAD |
| its bevel | 14.1 long at 28°, one flat face, weld line 4.3 from the edge, bright below and grey above | C |
| hollow in the back | oval, 4 in from the sides and 0.3 deep. The flat behind the edge starts 0.25 wide in the middle and 1.15 at the corners | E |
| chip breaker | 54 × 72 × 4.5, tip bevelled 50 to 80° over about 0.5, two bent ears at the top | size from the project CAD, angle S-snip, rest E |
| chisel, 24 mm | bevel 11.1 long at 28° on 5.2 of thickness | C |
| waterstone 1000/6000 | 207 × 66 × 34, brown and cream halves of 17 (King KDS) | S-snip, split and colours E |
| diamond plate | 250 × 100 × 10, black grit face | E (Puchalski: larger than the stone, S) |
| small hammer | square head 12 × 12 × 100, one end narrowed to 5 × 12, 113 g. Handle 260 | E, mass C |
| setting hammer (genno) | round head Ø 27 × 84, 378 g. Handle 330 | C, to match the BOM's 300 to 375 g |
| anvil block | 100 × 60 × 40, one long edge rounded to 3, 1.9 kg | E, mass C |
| bowl, lamp, pine block | Ø 180 × 70; a low shaded lamp; 120 × 60 × 20 | E |

The close-up iron needs its own model with a real bevel and hollow. The present kanna is right for the hand but has a plain box for an edge. The chisel in `blender/tools.py` has its bevel drawn as a thin box turned 14°, which reads as a much thinner edge than 28°. I judged that from the code and did not render it.

## 11. Hazards

- The edge. Never along it with a finger. Wet hands slip. Two fingertips press behind the edge, so nothing may hang over it.
- Hard steel can chip when it is struck: safety glasses for tapping (on the BOM already).
- Never a dry grinder on a laminated blade: it burns the edge (Speetjens, S).
- An iron that stands out of the sole cuts whoever feels for it. Look along the sole. Lay the plane on its side (S).
- Wet stones are heavy and slide. They shatter if they freeze (Charlesworth, S).
- Oil keeps rust away and spoils glue and finish. Wipe the edge before it touches spruce. Wash black slurry off your hands (E).
- First aid, common knowledge and not from a source: press on a cut, and see a doctor if it gapes, if the fingertip is numb, or if the finger will not bend.

## 12. Figures already in the project

| where | figure | verdict |
|---|---|---|
| `process.json` op 0 | 1000, then 6000 stone | **Confirmed.** Katz-Moses: about 1000, then 6000 or 8000 is "probably plenty" (S). Speetjens works from 800 to 8000 (S) |
| same | "back to the 1000 stone until you feel a burr along the whole edge" | **Confirmed** (Speetjens, Katz-Moses, S) |
| same | "full-width, see-through shaving from spruce" | **Confirmed.** 0.025 to 0.05 mm (S-snip) |
| same | "Most first-build tear-out is a dull edge." | **Could not confirm "most".** Grain direction and the chip breaker matter as much in what I read. Suggest: "A dull edge skates, crushes the spruce and makes tear-out worse." |
| same | hazard "Keep both hands behind the cutting edge" | Right for planing and paring. **Does not fit sharpening**, where fingertips press on the bevel close behind the edge. Suggest adding: "Never run a finger along the edge." |
| same | tools: whetstone, kanna, chisel | **Incomplete.** Needs a flattening plate, a lamp, a small hammer and a steel block |
| same | 60 to 180 min | **No source found.** Believable for a first time with all tools |
| `docs/BOM.md` | King 1000/6000, 8 × 2 × 1 in | **Problem.** 2 in is 50.8 mm. The iron in the CAD and in `Bench::plane` is 57 mm wide and does not fit across it. Either name a wider stone (King's KDS is listed at 66 mm, S-snip), or skew the iron |
| `docs/BOM.md` | kanna Kanehide 50 mm | **Does not match** the 57 mm iron in the CAD and in the simulator. One of them should change |
| `docs/BOM.md` | genno 300 to 375 g | **Right for setting the iron** (about 300 g, S-snip). **Too heavy for tapping out.** Add a light tack hammer |
| `docs/BOM.md` | (missing) | Diamond or other flattening plate, light hammer, steel block, oil |
| `cutting.json` shoot | 0.05, then 0.02 mm shavings | **Consistent** with 0.025 to 0.05 (S-snip). 0.02 needs a really fresh edge |
| `cutting.json` shoot | "Sharpen, close the mouth of the plane, or plane from the other end" | **Fine.** Add: "or move the chip breaker closer" |
| `blender/tools.py` | iron bedded at 38° | **Confirmed**, 38 to 39° |
| `woods.json` | Sitka 2270 N, 425 kg/m³; rosewood 10440, 855; ebony 13700, 955 | **Confirmed** on The Wood Database |

**Unknown.** How much glue strength a dull hand plane costs in spruce. Wear of a plane iron in rosewood or ebony, in any unit. The hammer energy that cracks a kanna blade. Real force on a stone and steel removed per stroke. How hollow the King stone gets per sharpening.

## 13. Reference code

Python, plain and complete for the laws above. It produced the test table.

```python
import math
N, K, D, GRAIN = 15, {1000: .25, 6000: .05}, {1000: .30, 6000: .10}, {1000: 14., 6000: 3.}
sin = lambda d: math.sin(math.radians(d))
clamp = lambda x, a, b: max(a, min(b, x))
JANKA = dict(sitka=(2270, 1), mahogany=(4020, 1), maple=(6450, 1), rosewood=(10440, 1), ebony=(13700, 1.5))

class Iron:
    def __init__(s, w=14., nick=40., W=57., area=1.):
        s.W, s.area, s.beta, s.round, s.camber, s.scr, s.side, s.back = W, area, 28., 0., 0., 1.5, 1, 0.   # area: 3.0 for the 24 mm chisel
        s.x = [((i + .5) / N - .5) * W for i in range(N)]; s.w = [w] * N; s.nick = [0.] * N; s.nick[11] = nick
        s.cut, s.burr, s.lift = [0.] * N, [0.] * N, [0.] * N; s.land = [.25 + .9 * (2 * x / W) ** 2 for x in s.x]; s.torn = s.cracked = False
    def need(s, i): return 4 * s.w[i] + sin(s.beta) * s.nick[i]
    def hone(s, dish, g, n, P=30., tilt=None, skew=0., v=1., spread=.8, wet=True):          # n strokes there and back on stone g
        e = (s.beta if tilt is None else tilt) - s.beta; e = (0 if abs(e) <= .5 else e) + max(0, v - 1.5)
        dh = K[g] * s.area * P / 30 * n * (1 if wet else .3); s.round += (max(0, e) - s.round) * min(1, dh / 20)
        s.camber += (.25 * dish[g] - s.camber) * min(1, dh / 20); dish[g] += D[g] * n * P / 30 * (1 - .8 * spread)
        if e < -.5: s.beta -= .01 * dh; return                                             # weight on the heel: the edge is never touched
        for i in range(N):
            d = dh * (1 + skew * 2 * s.x[i] / s.W); s.cut[i] += d; s.land[i] -= d / 1000 / sin(s.beta); over = 2 * (s.cut[i] - s.need(i))
            if g == 1000: s.burr[i] = clamp(over, 0, 200)
            else: b = max(s.burr[i], clamp(over, 0, 40)); s.burr[i] = 40 + (b - 40) * math.exp(-dh / 5) if b > 40 else b
        s.scr = 7. if g == 1000 else max(1.5, s.scr - dh)
    def turn(s, face, P=8., raised=0.):                                                    # ten light strokes. face 1: back down, -1: bevel down
        if P > 20 and max(s.burr) > 20: s.torn = True; s.burr = [0.] * N
        elif face == s.side: s.burr = [b * .35 for b in s.burr]; s.side = -s.side
        if face == 1:
            s.back = max(s.back, raised) if raised > .5 else max(0, s.back - .1)
            for i in range(N): q = min(5., s.lift[i]); s.lift[i] -= q; s.land[i] += q / 20
    def finish(s):
        apex = .7 * (s.scr / 7) ** .813
        for i in range(N):
            left = max(0, s.need(i) - s.cut[i]); w = max(apex, min(s.w[i], left / 4))
            if s.burr[i] > 1 or s.torn: w = max(w, 1.5)
            if s.land[i] <= 0: w = max(w, 15.)
            s.nick[i] = max(0, min(s.nick[i], left / sin(s.beta))); s.w[i] = w; s.cut[i] = s.burr[i] = 0.
        s.torn = False; s.side = 1
    def peck(s, x, y, E):                                                                  # one click, ten pecks, y mm from the edge along the bevel
        weld = 2 / sin(s.beta)
        if (y < weld and E > .02) or (y < 1.5 * weld and E > .1) or E > .2: s.cracked = True; return
        p = 0 if y < weld else 1 if y <= 12 else .4
        for i in range(N): s.lift[i] += 4 * E / .05 * p * math.exp(-((x - s.x[i]) / 5) ** 2)
    def wear(s, wood, L, gap=.4, end=False):                                               # L metres
        J, d = JANKA[wood]; clear = max(3, 38 - s.beta - s.round)
        k = .067 * math.sqrt(J / 2760) * d * (1 + .5 * clamp((.4 - gap) / .3, 0, 1)) * (10 / clear) ** 1.41 * (3 if end else 1); s.w = [w + k * L for w in s.w]
    def shaving(s, outL, outR):                                                            # returns width mm, mean thickness um
        c = [bite(max(0, 1000 * ((outL + outR) / 2 + (outR - outL) / 2 * 2 * x / s.W) - s.camber * (2 * x / s.W) ** 2), w) for x, w in zip(s.x, s.w)]
        n = sum(t > 0 for t in c); return s.W * n / N, sum(c) / max(1, n)

tmin = lambda w: 5 + 3 * w
bite = lambda t, w: t * clamp((t / tmin(w) - 1) / .5, 0, 1)
drag = lambda w: 1 + w / 12
bond = lambda w: 1 - .3 * clamp((w - 12) / 12, 0, 1)
tear = lambda t, w, gap, a: 2 * a * t * (1 + w / 12) * clamp((gap - .1) / .7, .1, 1)

class Dai:                                                                                 # mm. q is 1 for a light tap, 3 for a firm one
    def __init__(s): s.L, s.R, s.gap = -.10, -.08, 2.0
    def head(s, at, q=1): d = .02 * q; s.L += d * clamp(1 - at, 0, 1); s.R += d * clamp(1 + at, 0, 1)
    def tail(s, side, q=1): s.L -= (.035 if side < 0 else .025) * q; s.R -= (.025 if side < 0 else .035) * q
    def cap(s, q=1): s.gap = max(0, s.gap - .15 * q); s.L += .004 * q; s.R += .004 * q     # gap 0: it ran over the edge, so w = max(w, 3)
```

## 14. What I read

Opened, 25 pages. Fine Woodworking, 13 articles: Odate on Japanese blades, Speetjens on tuning a chisel, Fox on setting up a chisel, Hunter on tapping out and on Japanese planes, Swensson on tuning a plane, Charlesworth on waterstones, Puchalski on flattening stones and on getting sharp fast, Evans on freehand sharpening, Rogowski on tear-out, Kenney on a 9 micron shaving, Starr on jointing by hand. Fine Woodworking, 5 reader threads: testing an edge (two), a plane that will not cut maple, small chips, a stuck Japanese iron. Katz-Moses Tools on sharpening a chisel. The Wood Database on Sitka spruce, Douglas fir, East Indian rosewood and Gaboon ebony. Wikipedia on the Japanese plane and on sharpening stones.

**Not opened.** This session's network allows only a fixed list of hosts. These did not resolve, so everything from them is S-snip: covingtonandsons.com, scienceofsharp.com, planetuning.infillplane.com and bladetest.infillplane.com, nagasaki-u.repo.nii.ac.jp, dictum.com, www.popularwoodworking.com. core.ac.uk answered 403. The Luthiers Forum showed a bot check, and I left it there. Brent Beach's pages, Old Chips, Wood Review and the shops were only ever seen as search results. **No Japanese-language page could be read.** The Japanese search results (school of education papers from Nagasaki and Oita, Hokkaido forest products reports) look worth reading if those hosts are allowed later, above all for the chip breaker and the wear of plane irons.

Several Fine Woodworking articles are cut off by a membership wall after the first page. Odate, Swensson, Hunter, Charlesworth, Fox and Puchalski are cited only for what was visible.
