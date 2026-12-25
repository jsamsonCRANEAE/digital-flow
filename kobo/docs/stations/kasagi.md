# The neck blank: notes from the builder

For whoever puts the stations together. Not shown to the player.

## What is done by hand here

| Tool | By hand | By button | The moment it works | How it fails, and the mend |
|---|---|---|---|---|
| `kasagi_scarf` 斜 Scarf | Drag the second line. Saw to and fro, lean sideways to steer. Pull the plane down the two slopes | Strike the lines, turn the board, lay the pieces together, straightedge | No light under the straightedge | The side you cannot see drifts. Turn often. Plane it out, which costs length, or take a fresh board |
| `kasagi_splice` 継 Glue | Brush the slope. Turn the clamp handle round and round. Tap the heel blocks round. Plane the back of the head | Brads, stop blocks, a dry squeeze, wait a minute, leave it for the night, stack the heel, saw off the waste, headplate | Full pressure and the pencil lines still meet. Later, the seam walks across the back of the head | It skates. Let go and set it back within six minutes, or cut it apart |
| `kasagi_groove` 芯 Rod | Tap the pocket. Pull the plough. Widen the nut end | Depth stop, drop the rod in, silicone, tap the neck | The rod drops in flush with one dull knock | Too shallow, too deep, too wide, or it stops at its nut end. A strip glued in, and cut again |
| `kasagi_tenon` ほぞ Tenon | Four saw cuts. Pare the cheeks. Draw the neck into the slot. Turn the key | Dowel, inserts, turn the work, a shaving, a wider washer | It slides home under 60 N. The shoulder closes and the key stiffens at about 1 N m | It sticks. Driven, it splits the block. Overtightened, the washer sinks, or the thread strips |
| `kasagi_peg` 巻 Pegs | Follow the outline with the turning saw. File. Prick six marks. Drill, holding the bit against two squares | Scrap behind, how hard to press, look at the back, plug, glue a splinter | Through into the scrap with no jump | It leans, or tears the back. Plug it, or glue the splinter down |

The five tools can be done in any order. What is not made yet is shown as the shop's own work (14 degrees, a tight seam, the head thinned), and the check for it stays open.

## Numbers

All of them are in `sim/include/kobo/st_kasagi.h`, each with S, C or E and its sum. The pages are in `data/stations/kasagi.json`. The ones that decide how the bench plays:

- 14 degrees, S. The slope is 92.2 along the board and 95.1 along itself, C: 23 / tan 14, 23 / sin 14.
- One pull of the saw is 20 s of real sawing, 3.2 mm, C. Steering, hidden drift (up to 0.012 rad, double under a heavy hand) and the 12 mm over which a deep blade answers, E.
- The clamps press on faces 14 degrees off the seam, so tan 14 = 0.249 of the squeeze pushes along it, C. Friction of wet glue 0.10, rising by 0.25 with a time of 4 minutes, E, set on the maker's open time (S).
- Pressure wanted 0.86 MPa, S: 7.0 kN on 8176 mm², C. Three clamps give 9.1 kN, S.
- The seam's margin: 8.48 MPa (S, USDA) over 1.47 MPa from the strings (C). A good joint: 5.8.
- Wood behind the rod at fret 1: 14.6 less the depth of the groove, C from `Neck::depthGoal`.
- Push to slide the tenon in: 15 + 1750 N for each millimetre short of 0.10 of room, E. Preload 630 N for each newton metre, C with a nut factor of 0.25 (E). Crush at 2.6, strip at 2.9 without a dowel and 5.5 with one: C from a borrowed lag screw formula, so treat them as E.
- A splinter: 40 x (feed - 0.12 mm a turn) in the last 1.5 mm with nothing behind, E.

### Where we left the specification, and why

- **The plane.** The specification planes one lane at a time. The kanna in the CAD cuts 57 wide, so a stroke between two lanes takes both, and it rides on the higher one. A hump stays however often you plane over it, because the sole rides over it. The bench says so: short strokes in the middle first, then long ones. That is the same rule as on the shooting board.
- **The ends of a stroke.** With the bare upper hull of the specification, one low edge kept the plane hanging for ever: the hull bends down to the edge and the sole followed it. A real sole does not. As the iron starts, the sole in front lies on the wood, and as it leaves, the sole behind does. So within 29 of an end (E) the sole keeps its line. "High in the middle" now means exactly this: light that long strokes would never remove, in the lane that shows the most. Whoever does what the master says is through in about 7 strokes with the iron at 0.12, about 11 at 0.08, at worst 43 at 0.05 (60 boards tried in the core)
- **Where the saw starts.** On the bench the board stands in the vice and leans 14 degrees, so that the cut is plumb and starts at the thin end of the long piece. The guide describes the board on its edge, as the hand tool guide has it. The cut and its two lines are the same.
- **The angle.** Because of that start, a cut that ends inside the good wood makes the angle smaller, not larger: 0.60 degrees for each millimetre, with the sign turned.
- **The rod.** Its height is 9.5 to 9.8 from one blank to the next, E. Otherwise "measure the rod, not the drawing" would be an empty phrase.
- **Drilling time.** One second here is six on a real bench.
- **The way out by glueing.** A torn back is glued, pressed down and scraped to at most 0.8 mm, E.

## What the old benches should read

`carry('kasagi.<name>', neutral)`. A name is there only once its own part is finished; otherwise the neutral value comes back and nothing changes. Lengths are in metres, `headDeg`, leans in degrees, `headYaw` in radians, `boltTq` in newton metres.

| Name | Neutral | There when | Which bench, and what changes |
|---|---|---|---|
| `rodDeep` | .01015 | the rod is in | `Neck::ROD_DEEP` becomes a member. It moves the depth at which `carve` breaks through (`rodDeep + .0006`) and the channel in `stiffness`. A good groove gives .0095 to .0099. The text "Only about 4 mm of wood covers the rod" should print the real figure |
| `rodW` | .0056 | the rod is in | width of the channel in `stiffness` |
| `rodLoose` | 0 | the rod is in | over .0003: a rattle on strings 6 and 5 in `play` and in Setup. Advice: silicone in the groove. No effect on pitch or bow |
| `gap0` | the random draw in `Neck` | four cuts sawn | replace `Neck::gap0` with it. Shoulders on the line give .00175 |
| `side0` | the random draw in `Neck` | four cuts sawn | replace `Neck::side0` with it. The sign is checked against `sideways()`: paring the proud side brings the neck back to the middle |
| `boltTq` | 1.0 | the key has turned | Setup: under 0.19 the neck tips. Take `Kasagi::dropFor(boltTq)` (1.6 mm at 0, nothing from 0.19 up) from `saddleGap()` once the strings are at pitch. Advice: snug the bolts, then measure again |
| `scarfSF` | 5.8 | the seam has had its night | Setup `wind`: under 1.6 the seam opens within a week at full pitch, under 1 at once. Warn before the first string |
| `headDeg` | 14 | the seam has had its night | drawing only, and one note from the master. No buzz from it between 7.5 and 17 degrees |
| `headYaw`, `step` | 0, 0 | the seam has had its night | drawing only |
| `heelWrong` | 0 | the heel is glued | how many heel blocks run the wrong way: strokes against them tear in `set` and `shape`, or one line from the master |
| `post` | six times [0, 0, 0, 0] | six holes drilled | each is [off across, off along, lean across, lean along]: move `DATA.posts` by the first two |
| `clearA` | .00216 | six holes drilled | how far the A string passes the windings on the low E post. Under .0015 a note, under 0 the strings rub and string 5 keeps going off pitch |
| `tear`, `tunerLean` | 0, 0 | six holes drilled | mentor only |

The other way: when `waku` tells how wide its mortise is, call `own.x.kasagi_mortise(mm)` from `kit.carry` in `enter`. It is there, and nothing calls it yet. The neutral slot is 19.1.

### Found on the way, for shared files

1. `guitar.py` draws the rod 392 x 5.6 x 9.5. The rod on the shopping list is 362 x 6.35 x 9.5 and starts 27 from the nut. `kasagi_rod` has that size.
2. The slot in the top and in the neck block is 6.4 wide. The nut end of that rod is 9.5 wide over its last 54, which reach 31 into the body. Make it at least 10 there.
3. The neck blank on the shopping list is one block of about 4 x 3 x 24 inches. This bench needs a board of 23 x 90 x 900, a 6.35 grooving plane or plough, a 6 chisel, a 4 mm key and a 12.7 maple dowel.

4. On a phone a note from the master lies over the work until "I see" is touched. That is the shell's way on every bench. It is felt most while drilling and chiselling.
5. "The shop did this for you" stays on the slip until the tool's whole job is done, also while the player is half way through. It reads a little wrong at the saw. The line comes from the shell.

## Not done, not known

- Set by button, not by hand: planing the board to 23, sawing the back of the head down, stacking the heel, drilling for the dowel and the inserts, sawing the shaft to 60 wide, trimming the top and bottom of the tenon, shaping the headplate.
- After a glue-up, Undo still works after you leave the tool. The specification wanted it to end there. Say if you want that back.
- The two bolts are turned as one. The apprentice turns the other two clamps with you.
- The tuners are not tried in the holes. The CAD of the tuners belongs to another bench.
- No page gave a torque for neck bolts, a pull-out strength for an insert in mahogany, or the friction of wet glue. Ours are estimates.
- Not modelled on purpose: moisture in the seam, the weight of the head, the sound of different joints.
- No luthier has tried this bench yet.
