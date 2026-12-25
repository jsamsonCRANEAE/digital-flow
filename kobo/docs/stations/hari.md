# hari 力木: making and gluing the braces

One spruce billet, nine strips, five pairs of feet, one half-lap, a go-bar deck with 24 glass rods, and the seam strip and four braces of the back. It stands after the plane and before the top bench's own "Braces", stage 4, and lets the player do all six steps of `data/process.json` by hand. The cap over the crossing, step 5.2, is done here too, before carving. The job ends with square, glued, uncarved braces.

Labels: **S** on a page somebody opened. **S-snip** seen only in a search result. **C** calculated. **E** our own estimate.

## What is done by hand

| Tool | The hand | Success | The honest way to fail | The mend |
|---|---|---|---|---|
| `hari_billet` Split | Drag the blade to the middle, turn it by its handle, hold to raise the mallet and let go. Draw the saw along the pencil lines. Pull the plane between two rails | A long tearing crack and two clean faces. Then the plane rides on the rails and stops cutting by itself | Off the middle the split runs to the thin side. The saw leaves its line | Turn the billet over in time, or a second one. The spare strip |
| `hari_foot` Foot | Press where the pass begins and pull the plane out over the tip. Rub in the dish, hands where you press. Hands off, and the lamp comes on. Then the top edge, down to the gauge line | The line of light under the foot goes out with nobody holding it. A feather peels along the line | Pressed in the middle all chalk goes and light still shines through. Begun too near the middle a hump stays. One drag too many below the line | Hands further out and rub on. A new pair, 30 minutes |
| `hari_lap` Cross | Saw both sides on the waste side of the knife line, lift the waste in thin chips, pare the walls. Hold to push the legs together | A low knock, and when one leg is lifted the other comes with it | The saw on the wrong side takes 0.4 mm. Thick chips go below the line. It jams, or it rattles | One stroke of the file on the shiny patch. A glued shaving, a slip on the floor, another leg |
| `hari_gobar` Glue | Card, top, rehearsal. Brush, then press on a brace and let go: the rod snaps straight and hums. Slice the bead when it is rubbery. Push the plate up between the legs. The cap | A bead wells up along the whole foot, and it comes away in one string | A hand that moves while the bar lands makes it lean, and the brace slides. Over 15 degrees the bar jumps out. Too slow, and the glue skins over | Move it back within 5 minutes. Strip it and dry a day. Later a warm knife, 45 minutes |
| `hari_backs` Back | The strip under its caul. Saw both sides of a gap, pare out the piece, stand the braces, spring the bars | The chisel stops biting, the sound changes, and rosewood shines in the gap. Next day the straightedge rocks | Saw or chisel into the rosewood. Chisel before both cuts are through: the strip tears | Thin glue and a patch. The splinter glued back |

Five times the same job is no fun, so the player makes the first piece and may then say "the others the same way". The core copies the player's own faults to the others, scaled to their size, so a careless first piece makes careless others.

Dangers are named once, in the tray, where they come up: glasses at the mallet and at the first bar, face out of the line of the bars, fingertips above the foot in the dish, both hands behind the edge, the plane that cuts toward you, a respirator for rosewood.
What is drawn larger than life says so on the paper: the light 30 times too tall, the bead four times too wide, the side view of the foot. The bend of a brace under the hands is drawn ten times too large while the hand presses.

## Numbers and their basis

All of them are in `sim/include/kobo/st_hari.h`, each with its label.

| What | Value | Basis |
|---|---|---|
| Energy to open a split in Sitka | 176.3 J/m2, 0.4 of the blow goes into it | C, `Cut::splitEnergy()`; the share is E |
| Fall of the foot at the tips | X 3.10, upper 1.03, tone 0.97, back 4 3.53 mm | C, L²/8R |
| Wood that 80 grit takes | 1.4e-7 m for each N/m and metre | E, the project's own grit rate |
| A foot that is good | light up to 0.10 mm, drawn from 0.03 up | C: 3 N, one finger, closes 0.10. The 0.03 is E |
| Play in the lap | 0 to 0.13 mm | S, a limit for tenons |
| Push of one rod | 31.5 N at 585 mm of opening | C from S-snip figures for glass |
| Glue | open 4 to 6 minutes, all in 10 to 15 | S, Titebond data sheet |
| Load that makes a bead | 20 N/m | C from squeeze flow, with an E thickness |
| Bed under a glued foot | 6e8 N/m2 | E, the project's `Body::bed()` |
| Dome kept after a year at 45% | see `brace::dome` | C, but 50 mm of plate per brace is assumed. A direction, not a forecast |
| Stiffness at the crossing | bare 0.20, cap of 2 mm 0.79, 3 mm 1.0 of a whole leg | C |
| Every minute | 252 for a careful player in the test, 75 hours of drying | E |

## Where this differs from the specification, and why

- **The billet's own drift costs wood.** The specification draws a drift of up to 24 mm and does not take it off the halves. A half with 24 mm of drift could not hold an X leg at all. Here a billet drifts 1 to 7 mm, and half of that comes off each half. The slope of bought blanks keeps the range 1 in 240 to 1 in 20.
- **Strips for the X, the upper brace and back braces 3 and 4 come from the thick half**, because they need 18.6 and 16.5 mm. The thin half gives the rest and a spare, and 15.1 mm is enough for it.
- **A knife line has a width** (0.002 to 0.012 mm of wood on each wall, E). Without it two perfect walls would slide together at once, and the file, the heart of the tool, would never be needed.
- **No slider for the lean of a bar.** The hand decides it: 4 mm of movement while the bar lands are free, then 0.45 degrees for each millimetre (E).
- **A sweep of the hand counts for four in the dish**, one drag of the plane is three passes on a foot and five between rails. The tray says so, and the minutes count passes.
- **The bead is drawn from the load that the bed solver finds**, station by station. Nothing else decides where it shows.
- The tool ids of section 3 became `hari_billet`, `hari_foot`, `hari_lap`, `hari_gobar`, `hari_backs`.
- "Mean light in the middle" of table rows 9 to 12 comes out 0.04, 0.30, 0.61 and 0.26 here. Their tolerance is 0.03.

## What the old benches should read

`results()` is null until the X and the whole second round are glued in. Then it holds the names below, and `carry('hari.<name>', neutral)` gives them. The five top-bench items need new code there. None of it is written, because those files are shared.

| Name | Neutral | Meaning | Who should read it, and what changes |
|---|---|---|---|
| `b[i].h` | 15.5, 15.5, 16, 12, 11, 9, 9, 2, 2, 13, 13, 13, 13 | Height as glued, mm. 0 to 8 as in `Data.h`, 9 to 12 the back braces | `Bench::brace`: `Vec(60, h)` in place of `b.h`, and `blank`. `Body::backPlate()` for 9 to 12 |
| `b[i].bond` | 1 | Share of the foot that holds, 0 to 1 | A new `Brace::bond`: `EI = own + bond x (rest)` in `Plate.h`, where the rest is the two terms that join brace and plate |
| `b[i].dx` | 0 | How far it slid off its line, mm | `Brace::x0` to `y1`: both ends square to the brace |
| `stiff`, `slope` | 1, 0.002 | Stiffness kept at the slope of the fibres | `Brace::E = 12.133e9 x stiff` |
| `soft` | 1 | Stiffness of the open leg at the crossing against a whole leg | Brace 0, station 25 of 60 only |
| `cap`, `capBond` | 0, 0 | Thickness and hold of the cap. 0 means none | Setup and the guitar's card: no cap is a warning about strength over years, not a change of tone. If it is there, take step 5.2 off the list of the carving stage |
| `rh` | the shop's air | % when the top was glued | `Bench::gluedRH`. `Ageing` and the mentor read that already |
| `domeTop` | 7.62 | m, once it lives at 45% | `Body::archOf(top, 7.62)` and `Setup::DOME` |
| `domeBack` | 4.57 | The same for the back | `Body::archOf(back, 4.57)` |
| `crown` | 0 | mm that the saddle lies lower | `Neck::gap0 += crown` |
| `nick` | 0 | Deepest cut in the rosewood, mm | The guitar's card, over 0.5 |
| `back` | 0 | 1 when the back is braced too | Before that, the back's values are neutral |
| `min` | 0 | Minutes spent here | `Bench::brace()` should book 0 instead of 120 minutes and 24 hours when `carry.by('hari')` is `'you'` |

This bench reads two things itself: `togi.iron` (every shaving is that much thinner) and `togi.bond` (every foot planed with that iron holds that much less).

`data/process.json`, for whoever owns it: step 4.3 "Loose: make another leg" is strict; up to 0.5 mm a glued shaving will do (E). Step 5.2 "about 2 mm thick" should be 3 mm and stand before carving (C). Step 4.4 could say "aim for 45%".
`docs/BOM.md`: no billet to split, no chalk, sliding bevel, card sheet or cauls. `blender/tools.py` has an oak lath as a go-bar and a dish of 634 mm; this bench has the glass rods and the 610 mm dish of the BOM. The kanji for the tools are our own choice and should be read by a Japanese speaker.
`Body.h` holds a clamp against its own patch of open glue, `1 - (t - 5) / 7`. Here the first bar puts the whole foot down, so the rule is gentler between 5 and 10 minutes. Somebody should decide on one.

## Not done, or not known

- The back braces are not carved here or anywhere (step 5.4). `Body::backPlate()` starts with them already carved.
- Rows 33 and 34 of the test table (nothing changes for a player who skips this bench, and the pitch with a half bonded X) need the old benches to read the results. Here `results()` is null, and no shared file was touched.
- The X is not rubbed in the dish a second time as one piece. The legs of a good lap stand as they were.
- The two halves of the back are drawn with the wood that is chosen for the sides.
- Unknown, and nowhere claimed: how fast 80 grit cuts a brace, how far a blow opens dry spruce, the friction of wet glue under a leaning bar, how much of the calculated loss of dome creeps back, the strength of a cloth patch, whether upright rings make a brace stiffer.
- No luthier has tried this bench yet.

## Tests

`sim/tests/test_hari.cpp` holds rows 1 to 32 of the table and more: small and large steps, a whole careful build, careless ones, nonsense in a save, a save cut off at every place, and 60 random hands.
`scratchpad/team/bin/play_hari.js` plays the bench by mouse, one finger and controller. `PART` chooses the piece: `billet foot lap glue plate glue2 backs gap chop backs2 fail1 fail2 fail3 save undo pad1 pad2 pad3`.
