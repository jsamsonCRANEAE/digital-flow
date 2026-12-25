# Bridge, nut and saddle: notes from the builder

For whoever puts the stations together. Not shown to the player. No working luthier has checked any of it.

## What can be done by hand here

The bench stands in two places. The glue divides the work.

| Where | Tool | By hand | It succeeds when | It fails when |
|---|---|---|---|---|
| before `seat` | `koma_trench` 彫 | set the slot line, knife it twice, prick six crosses, drill six holes against the sway, drill the row of 21 to the flag, pare floor and walls | the 3.2 mm strip slides from end to end | a hole leans over 2 degrees, the bit skates, the floor is under 2.5 mm, the slot passes 3.5 mm |
| | `koma_wings` 翼 | file the back edge, carve both wings with chisel, file or scraper | the light under the card goes out | a stroke runs against the grain and a splinter lifts, a tip falls under 3.0 mm |
| before `wind` | `koma_ream` 錐 | push the block up in the mirror, drill on through the top and the plate, ream in circles, saw the string slots, press the pins | the collar meets the wood with its string beside it | no block: the plate chips. One turn too many: the pin rattles |
| | `koma_bonefit` 骨 | rub the saddle thin, to height and round, try it in the slot, the nut the same way, slide six marks, file six notches | the bone goes down under the thumb and stays | too thin: it leans. A hammer on a thick bone splits the bridge |
| | `koma_tuner` 留 | square six housings to the rule, drill the pilots, drive the screws in circles | the head touches | no pilot hole, or a little past contact: the screw snaps |

Still done for the player, and marked so in the guide: planing the blank to 9.4 mm and truing its front edge, striking the pin line and its spacing, sawing the back outline 1 mm outside the line, drawing the wing curve, breaking the sharp edge of the pin holes, sawing the bone blanks, laying the half pencil on the frets, and putting in the tuners with their washers and bushings.

Fidelity by hand: a good player needs about ten minutes for each visit. "The rest just like this one" copies the player's own pin or tuner, good or bad, to the others, so that the sixth is not a chore.

## Numbers

Marks: S on a page the researcher opened (the key names it in `data/stations/koma.json`), or a search snippet where the source list says so. C calculated. E our own estimate. Every constant in `sim/include/kobo/st_koma.h` carries its mark. The ones that decide the most:

- Blank 9.4 mm, 9.02 left once the foot fits the 7.62 m dome: C, 76 squared / (2 x 7620) = 0.379.
- Slot 3.2 by 5.0 by 74, front edge 18.6 mm behind the front edge at string 6 and 16.2 at string 1: C from the drawing. The saddle bench and the `seat` bench use the same line.
- Pins 28.5 mm behind the front edge, 10.8 apart: C.
- Drill speeds 2.0 and 5.0 mm a second, chips that fill the flutes in 8 mm, sway of 2.5 degrees with a memory of 1.5 seconds: E. A hand that leans against the sway drills upright 40 times out of 40 in the tests. A hand that does nothing fails about a third of the time.
- Chisel pass 0.10 mm on the floor and 0.05 on a wall; a knife line holds the edge until the push passes 0.6: E.
- Wing curve 9.4 - 5.6 ((x - 42) / 26)^1.3: C, the drawing's 9.0 to 3.8 and the 0.4 the dome takes. Bite 0.30 mm at full push, 0.06 for the file: E. A splinter lifts when a bite over 0.08 mm runs more than 1 degree against the grain: E. That downhill is the safe way is S `kblank`.
- Pin 5.588 mm under its collar, 0.0885 mm narrower for each millimetre down: S `kpin`, `kream`, then C. So 0.1 mm of hole is 1.13 mm of pin.
- Chips on the plate, 2 to 4 mm without a block: E. That an unbacked drill breaks the plate is S `kdrill`.
- Bone: 0.0053 mm a stroke on the saddle's face and 0.0118 on the nut's: C from `FILE_BONE` in `Setup.h`. The push it needs, and the 60 newtons of a thumb: E. Pliers to lift it is Frank Ford's test, S `kfit`.
- Tuner screw: 1.7 mm core, breaks at 0.19 N m, 0.08 at contact with pilot and wax: E throughout. We found no published torque.

Where the specification and the bench differ, on purpose:

- The gauge strip is 34 mm long, not 80. An 80 mm strip cannot go into a 74 mm slot. It slides along instead.
- The runout of the blank is always between 1.4 and 2.5 degrees, never near zero, so that one end always has something to see.
- The reamer's law counts dust from one whole turn to the next. Half turns and hundredths of a turn give the same hole, which the plain formula did not.
- A pilot hole that stops short gives a torque between "piloted" and "no pilot", by the depth it has.
- Weather, heat in the bone and the size of the string's ball are not modelled.
- The bench does not lock the pin holes until the glue is a day old. When the player's own bridge is not glued yet, it says so once and lends the shop's guitar.
- Jobs are named in the rank only if the player took them up. A job left to the shop passes, but it holds the rank down (`cap`): one tool of five gives at most Apprentice, three give Pupil, all five can give Master. At the first visit the rank looks at the bridge alone.

## What the old benches should read

`results()` is null until something is made, and each part is left out until that part is made, so `carry('koma.<name>', neutral)` gives the neutral value by itself. All lengths are in metres. With neutral values every reading must stay as it is today, to the last bit.

| Name | Neutral | Where, in `Setup.h` | What changes |
|---|---|---|---|
| `koma.blank` | 0 for "not made" | `lay()`, `over` | When made: `tall = blank - under[NB/2]`, `over = saddleGap() - Neck::NEED - (tall - .009)`. The bench always gives .0094, so the finished bridge is 9.02 mm |
| `koma.wingMean`, `koma.spring` | .00605, 1 | `pressed()`, `EI` | multiply `EI` by `spring`, which is `(wingMean / .00605)^3` worked out in the core. Carved to the line it is 1.01 |
| `koma.slant` | .0024 | drawing only | the bridge must be drawn turned by `(slant - .0024) / .054` radians, because the tuning is measured at the slot |
| `koma.slotW[2]`, `koma.boneT[2]` | .0032, .0032 | constructor, `newBone()`, `fileCrown()` | play `c = slotW - boneT` at each end; limits of the crown become `.4e-3` and `t - .4e-3`, both less `bone_(i) c / .005` |
| `koma.crown[6]` | .0016 | constructor, `newBone()`, `crown[i]` | the crown behind the front of the slot, with the lean of a loose bone already taken off |
| `koma.stand[2]` | .0056, .0052 | constructor, `bone[0]`, `bone[1]` | start heights. Also replace the literals in `pull()`, `(.0056 - .0004 * i / 5. - bone_(i))`, by the start heights, or a taller saddle changes the tension by itself |
| `koma.notch[6]` | today's seeded `.52 + .05 u - .045 i` mm | constructor, `nut[i]` | start height of each nut slot over the fret plane, already kept between .2 and 1.5 mm |
| `koma.mark[6]` | even centres, 7.6 mm apart, 3.25 from the bass edge | drawing, advice | middle of each string from the bass edge of the nut. Under 2.5 mm from an edge: the string slips off the board |
| `koma.pinUp[6]`, `koma.chip[6]` | 0, 0 | `SLACK` in the constructor and `replaceString()` | `loose[i] = SLACK (1 + .5 pinUp + .25 chip)` with both in mm, E. `pinUp` over .003: the string pops out below pitch, so send the player back to `koma_ream` |
| `koma.held[6]` | true | `settle()` | a tuner that is not held: `loose[i]` never falls below `.3 SLACK`, E |
| `koma.holes` | true | `turn()` | false means the player began to drill and has not finished. No holes, no strings: send them back to `koma_ream` |

The strings must also be drawn from `mark` when it is there. `Body::addBridge` takes 60 heights, so the player's real wings can go there.

Text to change in `data/setup_src.py`: steps 12 and 13 of `glue` and step 1 of `wind` are marked `off=True`. They are done here now.

`data/process.json`, stage 9 step 0, says to make the bridge 9.0 mm thick. The blank must be 9.4, because fitting the foot takes 0.38 out of the middle. `docs/BOM.md` lists a 3/32 inch saddle blank: that is 2.4 mm in a 3.2 slot. It should be 9/64 inch (3.6 mm).

The page also puts the player's own bridge on the guitar at the neck bench and the last bench (`elsewhere`), in place of the CAD one, once it is made.

## How it is proved

- `sim/tests/test_koma.cpp`: the test table of the specification, rows 1 to 22 and 25, and more: empty, half done, overdone, undo, a save cut off at every length. Rows 23 and 24 belong to the last bench. They can be run only when `Setup.h` reads the results above.
- A play test drives every tool with a mouse at 1280 x 800, with one finger at 390 x 844 and with a simulated controller, to a good result and to a failure, with undo, save and reload. A real controller and a real phone have not been tried.
- The paper still says "The shop did this for you" while the player is part-way, because the shell asks only whether a result exists. A line such as "Yours is not finished yet" would be truer. That is in `web/bench.js`, `shopLine`.

## Not done, not known

- The three corrections to `blender/guitar.py` in the specification (pins, nut height, straight slot) are not made: it is a shared file. Our own pins, nut and slot are right.
- No published strength for a bridge that splits at the slot, no torque for tuner screws, no speed for ebony or bone on paper. All E.
- Cutting a saddle slot by hand with a row of holes and a 3 mm chisel: we found no builder's page that shows it from start to end.
- Grover's own sheet for the 102 tuner was not found. The hole is taken as 10 mm.
- The ends of the saddle are drawn round but not rounded by hand. The bevel round the pin holes is not modelled.
