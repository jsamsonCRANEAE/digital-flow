# Sienna Explorer

A 2003 Toyota Sienna you can walk around, open, lift, repair and take apart, built as 381 separate parts at full scale. The body shape, glass, shut lines and lights are measured in large photos of the same model, the red is matched to the owner's photo, the trim is that of a CE, and the engine bay was laid out from a photo of the same engine in a first-generation Sienna.

- **Viewer** (`web/`): walk or orbit, open the hood and doors, raise the lift and walk underneath, pull the van or engine apart, run the engine, follow five guided stories, and switch between photo, CAD, ink and blueprint styles. **Look > CAD** shows every part clean, in plain colors with crisp edges, and leaves out dirt, grain and shadows.
- **Mechanic simulator** (Wrench tab): 24 shop tools and 1,711 fasteners. Every part comes off with a tool, in an order worked out from the geometry, and goes back on. 17 jobs run from an oil filter to pulling the engine or stripping the whole van. Turn **Real shop rules** off and any tool takes off any part. Each job has two films, taking it off and putting it back, and a **job sheet** to print or save: tools to lay out, Toyota part numbers, every step off and on, and the torque of each size of bolt, or a blank line where no manual we have gives one. It also lists the gaskets to buy new with their numbers, Toyota's care notes for putting each part back, and what to measure on the way with its limits (`web/assets/notes.json`).
- **Care** (Care tab): type a fault code, and the parts it can mean light up, with the wire from sensor to engine computer. 58 codes and 39 wires, from Toyota's chart for this V6 in the Camry (RM915E) and two sources for the parts only this van has. The service log keeps what was done, when and at how many miles; at its real age the van then looks old, except for the parts you replaced. The log stays in the browser and can be saved as a file. **What is due** compares the miles and dates in the log with Toyota's own maintenance schedule for 2003 (guide 00452-02003-SMG1, 22 steps, for normal and hard use), and shows for each step where it is, its films and its page. Cards of 265 of the 316 parts carry Toyota's part number, read from a dealer catalog for the 2003 Sienna 3.0L, with the number that replaced it.
- **Fuses** (Care tab): all 54 fuses of the owner's manual in their real slots, in the drawing of each box and in the van. Mark what is dead and what still works, and the fuse that explains it comes first, because the page knows which fuse stands behind which. Tap a fuse and everything it feeds lights up. The relays have the names Toyota prints on its own drawings of the boxes. **Plugs and wires**: 45 plugs with the color, pin and end of each wire, the engine computer pin by pin, and a test with a meter. Every fault code shows the wires it means. Lights, doors and the starter circuit wait for the van's wiring manual.
- **Circuits that work** (Care tab): radiator fans, fuel pump, starter, charging, A/C clutch and ignition. Turn the key, warm up the coolant or press a button, and see the relays switch and the current run, on a diagram and through the van in the colors of the real wires. Put the meter on any pin. Break something and read what changes, or let the page hide a fault and find it. Ignition runs in slow motion with an oscilloscope. Nothing is scripted: `web/js/net.js` solves each circuit as a net of resistors, so every voltage follows from the wiring. Currents are typical for such parts, not measured.
- **Engine bench** (Engine tab): the V6 as single pieces. Take each assembly apart and put it back step by step, turn any piece by itself, and read its inspection report. Assemblies are added as they pass inspection.
- **3D build** (button on every part card, Parts tab): the part on a bench of its own. Take it apart piece by piece or do it by hand, move it to see how it works, and see what holds it on the van. All 381 parts have named pieces, and 51 mechanisms move them.
- **Factory** (a sketch, hidden for now: run `./build.sh factory`, then add `#factory` to the address; the full one comes in Unreal): the same van as 6 cm blocks, built on a moving line of eleven stations, in a hall that is modeled in full and lit in Cycles. Glide down the hall, stand at a station or ride with one van.
- **Ray tracing**: hold still and the picture is traced live on your graphics chip, bounce by bounce. Needs a strong graphics chip.
- **Blender source** (`blender/`): Python that builds every part, the workshop and the rig, and renders in Cycles.
- **Unreal project** ([`unreal/SiennaTwin`](unreal/SiennaTwin/README.md)): every part as its own solid for Unreal Engine 5.9, with scripts that import it, measure what arrived, furnish the garage and add a menu to open, raise and take apart the van. Not yet run in Unreal.
- **Films** (`blender/film.py`): a teardown and an assembly, animated in Blender and rendered in Cycles.
- **Kling shot kit** (`kling/`): matched start and end frames, prompts and a check for unwanted changes.

## Open it

```
cd web && python3 -m http.server 8000
```

Then go to http://localhost:8000. Opening `index.html` straight from disk will not work, because browsers block 3D files loaded that way.

## How accurate is it?

Every part carries a source, which you can see with **Look > Truth colors**.

| Source | Parts | Meaning |
|---|---|---|
| Published | 55 | At least one key size comes from a repair manual, owner's manual or parts catalog. The rest of the shape can still be by eye |
| Placed from a photo | 80 | Outline or position projected from a photo whose camera is known |
| Worked out | 38 | Calculated from published numbers |
| Estimated | 208 | Right kind of part in a plausible place, sized by eye |

Height (1,710 mm), wheelbase (2,900 mm), track widths, tire size, bore and stroke match published figures. End to end the van is 4,930 mm long, and without mirrors it is 1,865 mm wide, both as published. **Most internal parts are not measured**, so do not use this model to order or make parts.

The body photo shows the front and driver side. The passenger side mirrors it, and the rear is estimated. At 500 x 315 pixels, one pixel covers about 9 mm on the van, so traced lines are good to a few centimeters.

The engine bay photo is of another first-generation Sienna with the same V6. The position of its camera was solved first, then each component was placed until its render landed on the photo. Anything hidden in that photo is estimated.

### How the repair data was made

- `blender/service.py` finds flat, reachable spots for the bolts on each part, then slides every part along its way out and records what it hits. That gives the removal order.
- **Engine bolt counts, tightening torques and some removal steps come from Toyota's repair manuals for the same V6 in the Camry (RM917E and RM915E), not from the Sienna's own manual (RM954U).** The wheel nut torque (104 N·m, 77 ft·lbf) is from the 2003 Sienna owner's manual. Where the bolts of a part differ, each size has its own torque; `tests/test_torque.py` holds the van and the engine bench to the same number, bolt by bolt, and `tests/test_order.py` holds the timing belt job to the order of Toyota's own page. Socket sizes, and bolt counts outside the engine, are typical for a Toyota of this age and are not confirmed.
- `blender/views.py` works out where to stand for each part by casting rays from its bolts.
- `blender/wires.py` follows the harness from every plug to the engine computer and writes `web/assets/codes.json` from `data/codes.json`. The plugs stand where they are on the engine; the way between them is an estimate until the van's wiring manual has been read.
- `blender/fusebox.py` puts the slots of `data/fuses.json` into the van and draws the fuses, and `blender/fusemap.py` hands the same places to the page. `tests/test_fuses.py` checks the list (every number once, no fuse behind a weaker one, no circle) and that a fuse of the right color stands where the page points.
- `blender/live.py` holds the working circuits: pins, wires, relays, switches and faults, each with its color. It checks them against the pin tables of `data/wiring.json`, finds the way of every wire through the harness and writes `web/assets/live.json`. `web/js/live.js` shows them. `tests/net.test.mjs` tries every position of the controls with every fault: what flows into a pin flows out again, no fuse is overloaded, the fans follow Toyota's switch temperatures, and every fault shows at some pin unless the last part in the row is broken.
- The engine harness ends at each plug in single wires, with the colors and the pin order of the wiring sheets (`tail` in `blender/bay.py`).

### Checked against published sizes

`blender/specs.py` measures the finished 3D shapes, not the numbers that went into them, and compares each with a published figure. The results are on the **Parts** tab, with a link to every source. They cover the main engine sizes, engine bolt counts, brakes, wheelbase and track widths.

`blender/meets.py` stops the build when the gearbox, a pipe, a hose or a plug no longer meets the engine, or when two parts round the engine stand inside each other.

- Engine sizes are from Toyota's RM917E. It describes the Camry version of the 1MZ-FE without variable valve timing, so anything specific to the VVT-i heads is drawn by eye.
- Timing belt, brake and wheel bearing sizes are from parts catalogs, not Toyota.
- The outside shapes of castings, the engine bay parts, the suspension arms, the cabin and the body are drawn from photos, from the look of Toyota's drawings, or by eye. They look like the real parts, but they were not measured on a Sienna.

### How the 3D build is made

- `data/pieces.txt` names the pieces of each part and says what each one does. `blender/pieces.py` finds them in the solid model and stops if a piece has no name or a name has no piece. 83 parts of the engine use the pieces of the engine bench.
- `blender/pivots.py` reads hinges, ball joints, gear axles and pipe runs from the same files that draw the parts, so nothing turns about a point that was typed in twice.
- `web/js/works/` holds the 50 mechanisms, `web/js/works.js` says how one is written. The motion follows from pivots and lengths: a rod never stretches, a ball never leaves its socket, and the gears give the known ratios. The test `works` measures that on the finished picture.
- What is typical, assumed or only hinted at is said in a note under each mechanism.
- Flowing things are drawn as streams inside their pipes (`Rig.flow`), parts around the mechanism as clean shells (`Rig.dress`), and the part you came from keeps its own color with an amber edge.

### The engine bench and its inspection

The engine on the **Engine** tab is a separate, finer model (`blender/lab/`), with every piece as its own part. It has 686 different pieces in 26 assemblies, 1,723 with their copies. The engine in the van is made from the same pieces: `blender/engine_van.py` puts them in place with `data/engine/in_van.json`, joins them into 85 parts and thins them out. One lifting hook stays on the bench: it is a workshop part. The cables and hoses of the throttle body, cut short on the bench, are drawn in full in the van.

- **The book** (`data/engine/`): 483 kinds of pieces in 21 groups, with count, size, torque, order and the page each came from. The Sienna's own manual has not been read yet (see below), so it joins the 2002 Camry 1MZ-FE (RM917E, RM915E, NCF209E) with the 3.3-liter 3MZ-FE for variable valve timing (RM1088E, DR012N).
- **The inspection** (`data/engine/audit/`): a second AI agent that did not build the parts measures each finished shape and compares it with the manual pages. **No licensed engineer or Toyota technician has checked this model.**
- A piece is marked **right** when every published size on it was measured and fits, **to be corrected** when something is off, and **unconfirmed** when its main sizes are published nowhere. Many pieces are unconfirmed: a caliper on the real part is the only cure.
- Each report carries a mark of the shape that was measured. If the shape changes later, the page says so instead of showing the old numbers.
- `labtool.py check` looks for pieces that overlap, sit in solid metal or hit something on the way out; `labtool.py fit` does the same between assemblies.

The first inspection of the pistons found rod bolts sitting in solid steel, front-bank pistons facing the wrong way and rods that missed the crankshaft. All three had passed the automatic checks of that day. They are corrected, and both checks now look for them.

### The Sienna's own manual

Toyota's manual for this van is **RM954U, "2003 Toyota Sienna Repair Manual"**, in two volumes. RM954U2 is Volume 2: engine mechanical, emission control, fuel injection, cooling, lubrication, ignition, starting, charging, transmission, chassis, body and electrical. Service specifications are in Volume 1. None of its pages are in this project yet; every figure from the Camry and 3MZ-FE manuals should be checked against it.

- Toyota's [Technical Information System](https://techinfo.toyota.com/techInfoPortal/appmanager/t3/ti?_pageLabel=ti_whats_tis&_nfpb=true) has it online. Its [2003 contents chart](https://techinfo.toyota.com/techInfoPortal/staticcontent/en/techinfo/html/prelogin/xmastree/html/en/index.en.2003.TOYOTA.html) also lists the Sienna's transaxle manual, wiring diagrams and New Car Features. Pages may be printed for personal use, not republished, so keep them out of this repository.
- Printed copies: [Volume 2](https://www.factoryrepairmanuals.com/2003-toyota-sienna-factory-shop-repair-service-manual-original-volume-2-of-2/), [both volumes](https://www.faxonautoliterature.com/2003-Toyota-Sienna-Repair-Shop-Manual-Original).

### What to measure on the real van

No page on hand settles these. Each one settles several parts at once.

| Measure | Settles |
|---|---|
| Label on the starter: part number | Which of two starter types the van has |
| Alternator seen from the pulley end (a photo), and the outside diameter of its pulley | Which of two Toyota units the van has: 59 or 65 mm pulley, about 134 or 124 mm body, and where the mounting ears sit |
| Throttle opening behind the air hose, and the distance between the two top bolts | Throttle body and its joint to the plenum |
| One front coil pulled out: a photo from the side with a ruler beside it, the part number printed on it, the thickness of its stem, and the top of the tube it came from | Coil head (its height and its tilted socket come from the 3.3-liter engine), plug tubes, wells and cover seals |
| Which extras the van has: roof rack, power windows, locks and mirrors, cruise control, dark rear glass, bench or two chairs in the second row | The owner says it is a CE without towing package and without VSC (December 31, 2026), and asked for a factory CE. What every CE had is drawn. These came only with an Extra Value Package, so they stay as in the owner's photo until the owner lists them |
| Front of the engine: a metal shield over the front exhaust manifold, or none (a photo) | Whether this van has the heat shield. The engine bay photo, of another Sienna, shows none, so the model has none |
| With the timing cover and water pump exposed: is there a stud end with a nut at the hole behind the pump's arm? | Three or four long studs; Toyota's own pages disagree |
| With the transmission off: number of teeth on the ring gear | Flex plate, starter pinion and where the starter sits |
| One fuel injector out: its length end to end, and the length of one bolt of the fuel rail | Size of all six injectors (the drawings give 77 mm, give or take 3), rail height |
| Photo from above of the transmission end of the intake manifold, engine cover off | Where the fuel pipe is clamped, and what is screwed into the coolant passage beside it |
| Exhaust manifold gasket 17173-20010: center to center of the outer two holes | Exhaust ports, manifolds and studs (now taken as 193 mm, from Toyota's drawings) |

Work on a cold engine, with the battery disconnected for the starter and alternator.

Known faults of the van model, with cause and cure, are listed in `data/to_fix.txt`.

### Make it more accurate

1. Measure a part and enter it on the **Parts** tab.
2. Press **Copy my measurements** and paste the result into `data/measurements.json`.
3. Run `./build.sh`. The part is resized and turns green in Truth colors.

## Rebuild

```
pip install -r blender/requirements.txt     # Python 3.13
python graph.py                             # what is out of date, and which file made it so
python graph.py build                       # rebuild only that, up to the page's files and the zip for Unreal; four minutes from nothing on four cores
python graph.py check                       # build, then every check whose files have changed
python graph.py next                        # the work list: what the model still guesses, biggest first, and what would settle it
./build.sh                                  # the same geometry without the graph
./build.sh views                            # also works out where to stand for each part
./build.sh room                             # also re-bakes the workshop light
./build.sh lab                              # also rebuilds the engine bench
./build.sh factory                          # also rebuilds the factory van and hall
python blender/render.py stills             # Cycles frames for the Kling kit
python blender/render.py blend sienna.blend # rigged scene to open in Blender
node kling/capture.js blueprint             # motion clips from the viewer
node kling/capture.js --film reel           # a film of the Stories, Wrench or Care tab as a video file; how films are made is in data/look/FILM.md
node tests/viewer.test.js                   # both need Playwright; add desktop, panels, engine, factory, care, fuses, live, film or phone to run one group
python blender/export_unreal.py             # the package for Unreal, from the finished van and bench
python3 -B tests/test_unreal.py             # checks that package and its editor scripts without Unreal
python3 -B tests/test_play.py             # hands-on repair in Unreal: all 17 jobs by the rules, then with keys, mouse and rays; add shop or walk for one half
python tests/reach.py                      # can every part be seen and reached when its turn comes (Blender's Python)
python3 -B tests/test_look.py               # are the Unreal materials wired right; with DXC=dxc also Microsoft's shader compiler
node tests/net.test.mjs                     # do the working circuits obey Kirchhoff, Toyota's temperatures and their own texts
node tests/surface.test.js                  # do page and Unreal compute the same grain, dust and rust (needs DXC)
python blender/preview_unreal.py scene OUT  # ray-traced preview of the Unreal garage; see the top of the file
python3 -B tests/test_engine_book.py         # checks that the order of work names every engine piece
```

In the `.blend`, select the `CONTROLS` empty. Its custom properties (`explode`, `hood`, `hatch`, `doors`, `slides`, `lift`) drive the whole van and can be keyframed.

## The factory

`blender/voxels.py` fills the finished van with 6 cm blocks and sorts them into the loads a line would fit: shell, doors, cabin, engine, glass, seats, wheels and so on. `blender/hall.py` models one bay of the building, with its steel frame, lamps, ducts, pipes and racks, and bakes the light in Cycles. The page repeats that bay down the line.

Everything on the line follows from one clock (`web/js/factory.js`), so it can be slowed, stopped or joined at any moment. The tests check that no part ever jumps, that vans never touch, that robots reach what they hold, and that the whole scene is drawn in fewer than 90 draw calls.

**The real plant.** The full factory copies the plant that built this van: Toyota's in Georgetown, Kentucky, as it stood in late 2002. `data/factory/shell.json` holds its walls, roofs, rooftop units and fans, measured from Kentucky's public laser scan. `data/factory/plant.json` lists what is known about the shops, each fact with its source and marked documented, worked out or estimated. `data/factory/BUILD_SHEET.md` turns that into a plan and names what is not public. `python blender/plant.py OUT.png` draws the plant, `blender/plant_scan` holds the scripts that measured it, and `python3 -B tests/test_plant.py` checks the data.

**The garage** is a design, not a copy of a real shop: one quiet palette of graphite, warm white and wood, so that the van is the only strong color, a dark ceiling with long light lines for clean reflections in the paint, and furniture at real sizes. `blender/garage.py` draws it for the page, the ray tracer, the films and Unreal; `blender/bake.py` bakes its light; `LIGHT` in `web/js/world.js` holds the same strengths.

**The body's shape** is measured, not modeled by eye. `data/body_shape.json` holds a smooth surface and some forty lines on it (shut lines, windows, lamps, grooves), and says which photos they come from: [front and passenger side](https://upload.wikimedia.org/wikipedia/commons/9/9a/2001_Toyota_Sienna_LE_front_3.30.19.jpg) and [back and driver side](https://upload.wikimedia.org/wikipedia/commons/f/ff/2001_Toyota_Sienna_LE_rear_3.30.19.jpg) of a 2001 van with the same body, and the [2003 brochure](https://pictures.dealer.com/kengarffhamertoyota/03_sienna.pdf). How it was done:

- The three cameras were recovered from features that show in two pictures, or on both sides of one picture. The only scale is the published wheelbase, 2,900 mm.
- Edges seen in two pictures give points in space; the outline against the background limits the rest. The surface was fitted to 186 points and 95 outline points: about 4 mm off the points and 5 mm off the outlines on average. Hood, glass and sides are kept free of waves, which costs a millimeter or two of that; stripes mirrored in the surface show whether it worked. The page gets the surface's exact directions for paint and glass (`blender/pack.py`), so lamps mirror as clean lines.
- Checks: the two photos, taken from opposite sides, give the same door and window lines within a few millimeters. A license plate comes out as 303 by 156 mm (12 by 6 inches are 305 by 152). The van's length came out as 4,915 mm; the published 4,930 mm is kept.
- The fender ahead of the front wheel had no matching points and came out about 40 mm too narrow. It now follows the lip of the wheel opening, which lies on a known circle, so that one photo is enough: 3 mm off on average in the front photo (28 points), 14 mm in the rear one, which shows only 4 points of it at a grazing angle.
- **The trim is a CE.** Toyota's [2003 brochure](https://pictures.dealer.com/kengarffhamertoyota/03_sienna.pdf) says what every CE had: 15-inch steel wheels with full covers, a pole antenna on the fender, no fog lights, no tachometer, and neither mirrors nor cladding in the color of the van. Shapes and places come from the two photos of a 2001 LE above, which shares all of this but the tachometer. Both cameras are known, so the wheel cover is straightened to a true front view (four wheels, twenty repeats of its pattern laid over each other; the nut circle comes out at 116 mm, and it is 114.3), and the antenna is found from two sides (81 cm long, leaning back 12 degrees and in 5). The cover is 42621-AE020 in Toyota's own drawing, which agrees with the photos to a few millimeters ([also listed here](https://www.hubcaphaven.com/p/167/h61112-toyota-sienna-oem-hubcap-15-inch-42621ae020.html)). The gray of the panels was compared with the silver paint beside it; the catalog sells them in one gray for every paint color. The steel wheel's 14 holes are counted in Toyota's drawing. `blender/wheels.py` draws wheel and cover.
- Both bumper covers are drawn as formulas of their own (`molded` and `skinned` in `blender/body.py`), finer than the rest of the body and with their own exact directions for reflections. Measured in the photos: where they end at the wheels, the groove, the openings, the slanted ribs and their depth, the corner beside the hatch, the step pad. By eye: how round the edges are, the depth behind the ribs, the thickness of the plastic. The fog lamp's form follows Toyota's drawing of 81210-08010.
- The hood has a crease on either side, from the corners at the windshield to the seam above the grille; Toyota's drawing of hood 53301-08020 shows it as a double line. Both creases are visible in the front photo, so one photo gives their place in space: one calm curve fits both sides to 0.4 pixels, about 0.3 mm, and the crease as drawn stays within 1 mm of it. `blender/hood_form.py` draws the hood on its own from these lines: the middle is spanned evenly between the center line and the crease, with curves that can only bulge, never dip; the side panel is the calmest sheet between crease band, lamp and fender. `tests/test_hood.py` lays the finished mesh on a grid and fails if the middle sags by more than 0.12 mm over 6 cm.
- Between crease and fender the hood bulges and then rolls down at the gap; the cross-section (`shoulder` in `data/body_shape.json`) was fitted to three things at once: the far outline of the van in the front photo, the far outline in the brochure photo, and the gap between hood and fender, seen in both. The outlines come out within 2 to 4 pixels (up to 8 at the ends) and within 1 pixel, the gap within 5 and 1. The two sides of the van do not agree better than about 9 mm in height there, which is the limit of these photos. The opening round the headlight is wider than the glass toward the grille, by up to 16 mm, as in the front photo.
- Not measured on the hood: how much the middle bulges near the front (carried on from farther back) and how steeply the narrow band beside the crease falls (taken as 38 degrees, 54 at the nose); its height is read from the photo. The rear edge is checked in two photos from the front, not from above.
- Headlight and turn signal: outline, seam, amber reflector, ribs and the 34 mm bulb shield are measured in the same photo. The curve of the mirror bowl is worked out so that it fits between them, the amber cover over the bulb is by eye.
- Grille, emblems and lettering are read from the same photos, flattened to a straight-on view through the recovered cameras. The opening is 754 mm wide with two painted bars 32 to 35 mm high; four fins stand behind them at 76 and 227 mm on either side of the middle. Toyota's mark is 106 by 67 mm in front and 93 by 58 mm on the hatch, TOYOTA is 107 mm long, SIENNA 197 mm. Edges are good to a few millimeters. By eye: how round bars and strokes are, and the dark plate behind the fins, which stands in for the shade there. The letters are redrawn as beveled strokes, not copied from Toyota's typeface.
- Real differences between the two sides are kept: on the driver's side the slot of the sliding door runs 70 mm higher, over the fuel door.
- Not certain: how high the body stands on its springs, some 15 mm either way. The rails of the roof rack come out 25 mm higher in the photos than the published height of 1,710 mm allows; the model keeps the published figure.

The photos themselves are not part of this project, only numbers read from them.

**Realism, by name.** `data/look/REALISM.md` lists twelve light and surface techniques, what each does, and where it is used: the page, the Unreal garage or the factory. In the page they live in `web/js/real.js` (floor mirror, ceiling light blocked by the van, haze) and `web/js/world.js` (surfaces). No effect may hide a part or change its size or place.

**The look for the full factory in Unreal** (owner's choice): the van, its inner parts and the machines in very subtle blocks, inside a realistic building. The garage workshop stays fully realistic. `python blender/blocks.py look OUT.png 0.01` draws one station with blocks of 1 cm; the last number sets the size.

The stations follow the usual order in a car plant: pressing, welding, paint, assembly, testing. They are not a survey of the plant that built this van, and the machines are drawn freely.

## The two films

`blender/film.py` animates and renders both films from the same parts, bolts and tools the simulator uses. No AI video is involved.

- **Teardown** (21 seconds): a wheel, caliper and rotor come off, then a coil and spark plug. The engine is craned out, its timing belt comes off, and the whole van comes apart.
- **Assembly** (30 seconds): crankshaft, rods and pistons, then heads and cams, timing belt, accessories, front brake, wheel nuts to torque, and the van goes back together.

```
cd blender
python film.py --clip teardown --board                                    # quick storyboard
python film.py --clip teardown --spp 4 --out ../film                      # every frame; run again to pick up where it stopped
python film.py --clip teardown --out ../film --encode ../teardown.mp4     # join the frames
python film.py --shot crane --blend crane.blend                           # one shot as a Blender file, to change by hand
```

Times are compressed and some steps are skipped, so do not use the films as a repair procedure.

## Sources

- Size, wheelbase, tires, fuel capacity: [TrueDelta](https://www.truedelta.com/Toyota-Sienna/specs-275-2003)
- Track widths, ground clearance: [The Car Connection](https://www.thecarconnection.com/specifications/toyota_sienna_2003)
- Wheel nut torque, snap-on wheel covers, mast antenna, gauges without tachometer, oil and coolant capacity: [2003 Sienna owner's manual](https://assets.sia.toyota.com/publications/en/om-s/OM45410U/pdf/OM45410U.pdf)
- Wheel bolt circle, 5 × 114.3 mm: [Wheel-Sizes](https://wheel-sizes.com/bolt-pattern/toyota/sienna/2003/)
- Radiator size: [Mishimoto](https://www.mishimoto.com/2001-2003-toyota-sienna-replacement-radiator.html)
- Fuses, their slots and what they feed: [2003 Sienna owner's manual](https://assets.sia.toyota.com/publications/en/om-s/OM45410U/pdf/OM45410U.pdf), pages 289 and 326 to 328
- Engine wiring, fan circuit, relays behind the dash and exhaust, from pictures posted for the 2001 to 2003 Sienna: [engine](https://www.2carpros.com/questions/ecu-knock-sensor-wires), [fans](https://www.2carpros.com/questions/cooling-fan-not-functioning), [relays](https://www.2carpros.com/questions/toyota-sienna-2001-toyota-sienna-fine-relay), [exhaust](https://www.2carpros.com/questions/2003-toyota-sienna-exhaust-system)
- Relay boxes, front hub, timing belt, charging and wheel sensors, from pictures posted for the Sienna of 1999 to 2002: [relays](https://www.2carpros.com/questions/toyota-sienna-2001-toyota-sienna-power-locks-and-interior-lights--478499), [hub](https://www.2carpros.com/questions/ball-joints-control-arms--1657098), [timing belt](https://www.2carpros.com/questions/air-cond-quit-overheated-leaks--1703615), [charging](https://www.2carpros.com/questions/i-am-stumped--1679323), [wheel sensors](https://www.2carpros.com/questions/humming-sound-83178674--1651229)
- Photo of the open fuse box: [FuseAndRelay.com](https://fuseandrelay.com/toyota/sienna-1g.html); the same drawings redrawn: [fuse-box.info](https://fuse-box.info/toyota/toyota-sienna-xl10-1998-2003-fuses)
- Bore, stroke, firing order: [Wikipedia, Toyota MZ engine](https://en.wikipedia.org/wiki/Toyota_MZ_engine)
- Engine service sizes, bolt counts, torques: Toyota RM917E and RM915E, [copies on GitLab](https://gitlab.com/ToyotaManuals/camryjun2004)
- Connecting rod sizes: Toyota RM1088E, [copy on GitLab](https://gitlab.com/ToyotaManuals/Kluger200308)
- Timing belt: [Febi 173348](https://partsfinder.bilsteingroup.com/article/febi/173348)
- Front rotor: [Advics A6F060](https://www.partcatalog.com/products/advics-a6f060-disc-brake-rotor-front)
- Rear drum: [Brembo listing](https://www.vividracing.com/brembo-premium-equivalent-brake-drum-for-toyota-sienna-19982003-250mm-grey-cast-iron-p-154914870.html)
- Front wheel bearing: [SKF FW153](https://www.partcatalog.com/products/skf-fw153-wheel-bearing)

Sources disagree on whether this engine is an interference design and on the timing belt interval, and the viewer says so. Torque values are shown for study. Check them against the manual for your own van before you tighten anything.

This is a personal project, not connected with Toyota or Kling. Third-party code and fonts in `web/vendor` keep their own licenses (three.js, three-gpu-pathtracer, three-mesh-bvh: MIT; Barlow: SIL OFL 1.1).
