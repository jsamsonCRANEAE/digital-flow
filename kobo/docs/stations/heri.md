# heri 縁: binding

The closed box becomes a bound box: trim the plates flush, let in the end graft, cut the ledges, bend five strips of maple and bind with them, scrape it level. It stands before the neck joint (`before: 'set'`, stage 7) and lets the player do step 7 of `data/process.json` by hand.

Labels: **S** on a page somebody opened. **S-snip** seen only in a search result. **C** calculated. **E** our own estimate. No working luthier has checked this bench.

## What is done by hand

| Tool | The hand | Success | The honest way to fail | The mend |
|---|---|---|---|---|
| `heri_lip` 払 Flush | Drag the chisel along the edge, along the pencil arrows. The box turns under the hand. A slider sets the chip | Nothing left to cut, and the chisel only glides | Go against an arrow: a pale line runs ahead, the hiss turns to a crackle, and 12 mm later the split is in the guitar. Or a thick chip on a thin lip: it digs into the side | Undo. Or thin glue, tape and a night: it shows at 0.3 of its size |
| `heri_graft` 楔 Wedge | Saw two lines, pare the floor to the pale block, push the wedge in and look at the light, rub its tight end on a block, push again. Next day level it | A dull knock, and no light on either side | A crooked first pull, a high floor that rocks, glue over a line of light, levelling after an hour | Plane the wedge. New wedge. Saw it out 2 mm wider |
| `heri_ledge` 決 Ledge | Measure the strip, set the gauge, knife the line, lift the step, knife the side, pare the ledge until the lining shows pale | Pale all round | A chip deeper than the knife line: it breaks past it. A hard first pull: the line wanders. A gauge set too deep | Glue the splinter back. Veneer the wall |
| `heri_cord` 締 Bind | Hold the strips on the iron and pull when they give. Dry them in the ledge. Rehearse the tape, spread the glue, tape again against the clock, throw turns of cord | It falls in by itself, no light, and the cord hums | Cold or underbent maple breaks. Late tape does not hold. Cord at a slant slides off | New pack. Take it off within 5 minutes. Dust and glue in the gap |
| `heri_scrape` 面 Scrape | To and fro along the strip. Where the hand is across the edge decides how far the scraper leans | The bite turns into a glide, the pencil line is still there | The hand drifts onto the spruce, or goes on after it is level: the line fades, then a hollow | None for wood that is gone. The bench says so |

The player works one half of the rim, from the neck to the tail. The other half gets the same strokes, good or bad, and the clock counts both. The paper shows the edge at the hand cut across, drawn from the core's own rows.
One sweep of the knife counts as 5 pulls on the top and 10 on the side, and one pass of the scraper as 3 strokes. The minutes are booked for all of them.
"Leave it to the apprentice" does one job carefully. The rank then stops at Pupil, or at Apprentice when more than two jobs were given away.
The bench says each danger once: both hands behind the edge, the body tied down, the bare blade of the gauge, the iron, the dust.

## Numbers and their basis

All of them are in `sim/include/kobo/st_heri.h`, each with its label. The ones that matter most:

| What | Value | Basis |
|---|---|---|
| Lip left by the saw | 4.0 mm, in waves from 3.4 to 4.6 | S-snip about 3; the project says 3 to 5; the waves are E |
| Which way is safe | from wide to narrow, eight runs of 204, 105, 191 and 253 mm | C. It agrees with StewMac's four climb cuts (S-snip) |
| How far a split runs | 6 x chip x sin(2 x angle) in spruce, 3 x in rosewood, less what is left of the lip | E |
| Hidden later | 3.1 mm on the top, 2.0 on the back | C |
| Slot and wedge | 20 to 14 mm over 99.5. 0.1 mm planed off is 1.7 mm of travel | E for the size, C for the travel |
| A joint levelled too soon sinks | 0.053 mm after 1 h, 0.003 after 24 h | E. That it happens, and about 24 h: S, Titebond |
| Knife | 0.24 mm a pull at 8 N in spruce, 0.08 in rosewood | E |
| Ledge and step | 6.0 x 2.0 and 1.2 x 3.1 mm | the project's plan |
| Strip | 2.03 mm, more or less 0.05 | BOM; the spread is E |
| Coldest curve maple stands | 82 mm radius; the waist is 61 | C |
| Pull of tape and cord | 10 and 30 N | E |
| Glue open, in all | 5 and 12 minutes | S, Titebond: 4 to 6, and 10 to 15 |
| Cord holds within | 16.7 degrees of square | C from a friction of 0.3, which is E. The rule: S-snip |
| Scraper | 0.02 mm of maple a firm stroke, spruce 2.84 times as fast | E, and C from the hardness |
| A bound guitar, everything by hand | about 430 minutes in the test, plus 4 days of waiting | E. The project says 300 to 420. Alan Carruth says a couple of days for the chisel work alone (S) |

## Where this differs from the specification, and why

- **A split waits two stations.** The law is the specification's, but a crack first runs 12 mm in the waste before it turns into the guitar (`GRACE`, E). Without that the warning and the damage come in the same instant when the chip is thick.
- **A flush place cannot be dug into.** Where the lip is under 0.02 mm the chisel rides on the side whatever the chip. Otherwise every new run would begin with a dent.
- **On the side the grain does not run at the plate's angle.** The table's `wander` uses the angle between the rim and the top's grain. The side's own grain runs along the rim, so there the core uses a runout of 10 degrees (E).
- **A chip of 0.2 mm or less stops at the knife line by itself** (E). That is what a paring cut is for.
- **The blade stands 1.5 mm out of the gauge on the top and 2.4 on the side**, so the knife alone cannot spoil the step.
- **A chisel and a knife cut one way only**, the way the stroke began. Going back, the blade is lifted. Back by less than 19 mm counts as a trembling hand and takes no second chip (E). Only the scraper cuts to and fro.
- **The box turns by itself under the hand, but never past the narrow place.** Who goes on against the grain has to push.
- **Chatter begins after 12 strokes one way, not 8**, because one pass counts as three.
- The purfling stands 0.35 mm proud like the binding. The BOM strip is 2.38 mm tall and would stand 1.2 mm above its step. Paring it down is in the guide and booked with the gluing, not a gesture.
- Table row 12 is held to 0.008 instead of 0.005, because the specification rounds the angle. Row 19 is held to 20 % instead of 15.

## What the old benches should read

Through `carry('heri.<name>', neutral)`. `results()` is null until both plates are bound, and then the neutral values hold.

| Name | Neutral | Meaning | Who should read it, and what changes |
|---|---|---|---|
| `bound` | false | The binding is on, by your own hands | The guitar's card, and the finished model: it could leave its own binding away |
| `saddle` | 0 | mm. How far a strip left proud at the neck moves the line of the neck at the saddle. 0.1 mm at the top edge is 0.36 mm there | Neck bench, `Neck::gap0`: `gap0 += saddle / 1000` |
| `holdTop`, `holdBack` | 1 (31 numbers each, or none) | Share of the edge's glue width that the ledge has left, every fourth station from the neck (0) to the tail (120) | Box voice, `Plate::rimAt[i]`: multiply station `i` and its mirror `240 - i`. It is 1 at a ledge of 2.0 mm or less, so expect 1 from careful work |
| `flaw` | 0 (31 numbers, or none) | What will still be seen on the top beside the binding, 0 to 1: splits, tears, gaps over 0.2 mm | Finish, `Setup::flaw`: start the edge cells nearest to the station at this value |
| `loss` | 0 | mm. Deepest wood scraped off the top beside the binding | The plate thickness of the edge cells, less this. Under a tenth of 2.9 mm, so no audible change |
| `gap`, `width`, `split` | 0 | mm. Widest gap, unevenness of the binding, deepest split still open | The guitar's card |
| `packs` | 1 | Packs of maple used | The card, and the cost |
| `min`, `hours` | 0 | Hands on the work, and waiting | The card |

Do not claim that binding changes the tone. No measurement of one was found.

`data/process.json`, step 7, for whoever owns it: it is five jobs in one line. It leaves out the knife before the chisel, the dry fit, the cord, and the day's wait before scraping. Say "from wide to narrow" where it says "downhill to the grain".
`blender/guitar.py` draws purfling on the back too. This path cuts a step in the top only, which is also all that the BOM's pack of six is enough for.
`docs/BOM.md` has no cotton cord, no steel strap and no wood for the end graft that we could find. It lists curly maple with one spare: curly maple breaks easily (S). Straight-grained maple is the wiser buy.

## Not done, or not known

- The bevel on the inner corner of the strip, the file, the hair dryer and peeling the tape are only in the guide.
- The strips' ends are not mitred at the tail. They meet there without a visible joint.
- The router is only in the guide. The bench is for the knife.
- Dents, splits and tears on the back are counted, but `flaw` speaks of the top only.
- Unknown, and nowhere claimed as fact: a published taper for an end graft, how far a split runs for a given chip, what a scraper takes in a stroke, the real pull of tape and cord, how proud a wooden strip should stand.
- No Japanese page on binding a guitar by hand was found. The kanji of the tools are our own choice. A Japanese reader should check them.

## Tests

`sim/tests/test_heri.cpp` holds the 27 rows of the specification's table and more: a whole guitar by a careful hand, always scraping one way, tools out of turn, the apprentice's work, undo, and a save cut off at many places.
`scratchpad/team/bin/play_heri.js` plays the bench by mouse, one finger and controller.
