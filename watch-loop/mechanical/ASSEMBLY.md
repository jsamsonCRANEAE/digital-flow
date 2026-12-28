# Building the case, from flat parts to a sealed watch

For a first-time builder with a drill press, a rotary tool, hand tools and a 3D printer. **Nobody has built this yet.** Sizes come from the model, times are guesses, and glue times come from 3M's data sheet for DP420NS. Sheet numbers mean `cad/drawings/`.

## Read this first

- **Work from the changed model.** The first drawing could not be built: see `rules.csv` for each reason. The drawings, order files and prints here have the changes. They are all made from `cad/watch.py`.
- **Two sizes are not proven.** The ring magnet was seen in one shop's listing (first4magnets.com 19263) but not opened, and a flat 1.5 mm glass has to be cut by you. Sort out the magnet before you make the knob. Start with the acrylic window.
- **Allow about 25 hours of work over two weeks.** Most of the waiting is glue and paint.
- **It will probably leak the first time.** That is why you test it empty.

| Cannot be undone | Can be undone |
|---|---|
| Plates glued together | The back, screws and O-ring |
| Glass glued in: it comes out broken | Display, if held by thin tape and not laminated |
| Rounded edge, drilled holes | Board, cell, motor spacer |
| Panel and ring: a blade may lift them, the paint will suffer | Knob: warm the screw with a soldering iron |

## Print it in plastic first

`print/plastic_*.stl` is the whole case for a 3D printer: body in one piece (face down), back, window frame, panel, porthole and knob. Fit the real display, cell, knob and a paper copy of the board in it before you buy any steel. It costs a few dollars and finds the same mistakes. `print/make_plastic.py` writes the files from the model.

## Practise on scrap first

1. **Drill and tap.** Six M2 holes in the spare front plate, then in the drill guide's offcut or any 4 to 5 mm stainless. Do not touch the watch until three in a row are clean.
2. **Glue.** Two scraps of stainless, prepared as in step 5. After a day, try to break them apart in a vice.
3. **Round an edge.** A stack of two scraps, 45 degree flat first.
4. **Cut glass.** Ten pieces of picture-frame glass.
5. **Paint.** Primer, colour, mark, clear on scrap. Leave it a week, then scratch it with a key.

## Before the plates arrive

1. **Buy one display and lay it on a print of sheet 11 and of the board.** Measure its outline, thickness and ribbon. The case assumes 31.8 x 37.32 x 1.0 and a ribbon 14.3 long, 14.0 to 14.6. If yours differs by more than 0.2 in outline, or the ribbon is outside that, stop and change the model.
2. **Order the plates.** Use `order/order.csv`: file, material, thickness, how many, tapping. Units are millimetres. Choose no finish for all.
   - The site may refuse the six small holes in the 4.75 plate. Its tapping chart allows M2 there, but its general rules want holes and walls of 2.4 mm. If it refuses, order the file without holes and drill them in step 4.
3. **Print** the eight files in `print/`. The knob in resin, the cell ring one line wide.

## Steel

**Step 1. Check every plate.** Write down each thickness, to 0.01. The outside sizes should be within 0.13. File off the tiny tabs. Pass on if:

| Plate | Accept |
|---|---|
| Window frame | at least 1.45, or the glass stands proud |
| Seal frames | 0.70 to 0.84, both the same within 0.03 |
| 4.75 and 3.18 plates | any, but write them down: step 19 needs them |

**Step 2. Make the faces flat.** Tape 220 grit to plate glass. Rub each plate in figures of eight until the whole face changes colour. Finish the back face of the lug plate with 400, then 600: the O-ring sits there.

**Step 3. Drill the strap bar holes** in the lugs, 1.2 mm, sheet 2. Lug upright in the vice, centre punch, cobalt bit, oil, about 1500 turns a minute, lift every half millimetre. Do this before gluing: a mistake then costs one plate.

**Step 4. Screw holes**, if the cutter did not tap them. Clamp the drill guide to the back face, edges level.
   - Drill 1.6 through. Tap M2 with plenty of oil: half a turn on, a quarter back. Clear the chips every two turns. If it squeaks, stop and back out.
   - A broken tap in stainless rarely comes out. Order a second plate now if you are unsure.

**Step 5. Glue the four plates.** The most important hour of the build.
   1. Dry run first: front plate face down on glass, the printed plug standing on it, then window frame, middle plate and lug plate over the plug. Clamp. Look for gaps. **The lug plate and the middle plate have a small step in one pocket wall. Both steps go at 6 o'clock**, the side where the front has its wide chin and the knob hole.
   2. Roughen every joining face with 180 grit. Wipe with acetone until the wipe stays white. Gloves from now on: one fingerprint can start a leak.
   3. Wrap the plug in release tape or cling film. Turn a greased M2 screw into the knob hole, flush, so no glue enters.
   4. Mix the epoxy. You have 20 minutes. Spread a thin, unbroken film on one face of each joint, with no island left dry. A few grains of 0.08 mm wire keep the film from squeezing out to nothing.
   5. Stack in the same order, check the front's opening is centred on the plug, six clamps, moderate force. Wipe the pocket and the knob hole.
   6. Leave 24 hours at 21 to 25 degrees. Leave the plug in: step 6 needs it.
   7. After step 6, take the plug out and hold the case to a lamp. Any light through a joint is a leak. Pull it apart now or live with it.

**Step 6. Glue the seal frames** to the back face, sheets 8 and 9. Inner one in line with the pocket walls: the glass and the board come in through it later, so it must not stand into the pocket anywhere. The printed plug stands 0.5 out of the pocket and holds it true. Outer one 0.15 in from the edge. Put a drill shank of 1.3 mm between them all round to set the groove. Lay cling film and a flat steel plate on top, and clamp. **No glue in the groove.** After 24 hours, rub both frames together on 400 then 600 grit until a caliper reads **0.74 above the steel, 0.70 to 0.78 all round**. That height is the squeeze of the seal.

**Step 7. Sides flush.** File, then 120 and 220 grit on a block, until no nail can feel a joint.

**Step 8. Round the front edge**, sheet 14. Two to three hours.
   1. Paint the edge with marker. Scribe a line 1.52 in from the edge on the face. The other limit is the glue line under the front plate.
   2. Case on the printed 45 degree ramp, file held level. Stop at both lines.
   3. Two smaller flats, then a strip of 120 cloth pulled over the edge like a shoe shine, then 220 and 400.
   4. Check with the printed gauge at 12 places, corners first. No light should show.
   - The radius is 2.6. Up to 2.7 the knob still sits on flat steel. The window is safe up to 5.

## The clear back

**Step 9.** Sheet 1. Leave the film on as long as you can.
   1. Clamp the blank to the drill guide, inside face against it. Drill 1.6, slowly, no oil. Lift often: it melts.
   2. Turn it over. Open each hole with a 4.2 drill to about 1.4 deep, then with a 4.2 drill ground flat to 1.65. Set the drill press stop.
   3. Tap M2 by hand, dry.
   4. Cut the captive screws to 6.7 under the head: run a nut on first, cut, dress the end, run the nut off.
   5. Turn each screw through the plastic from the head side until its thread comes out and it hangs loose on its thin neck. **It now cannot fall out.** Undone, the screw stays with the back, as the battery rule wants.
   6. Screw it to the case without the O-ring. All six should start by finger. Sand its edge flush with the steel.

**Why this seals:** the O-ring runs inside all six screws, so no screw hole meets the dry side. Tighten until the plastic touches the frames, then an eighth of a turn. More does nothing but strain the plastic.

## Finish

**Step 10. Coat.** The epoxy in the case softens when hot: 3M's sheet shows most of its strength gone at 120 degrees. So no powder coat and no oven-cured coat. Use a cold-cure two-part spray.
   1. Mask the pocket, the back face with its frames, the screw holes, the lug holes and the **underside of the front plate round the opening**. The glass needs bare steel.
   2. Roughen with 320. Acetone, then alcohol. New gloves.
   3. Two-part primer for stainless. Two light coats, 15 minutes apart. Then colour: RAL 7044 is my nearest match to the pictures. Two or three light coats. The panel and the ring at the same time, lying on tape, backs masked.
   4. After a day, put on the marks and the number: waterslide decal, or have a laser engraver cut them through the paint and rub in black enamel.
   5. Matt two-part clear. Then **leave it a week** before you handle it hard.
   - **The hardener harms your lungs.** Outdoors, respirator with organic vapour filters, goggles, gloves.

## Window

**Step 11. Cut the glass** to 32.4 x 37.9, sheet 11, or use the acrylic for the first watch. One firm score, snap, grind the edges on the wet diamond plate. Wear goggles. It must drop through the seal frame and the pocket with paper to spare. Take 0.3 off each corner.

**Step 12. Amber and border**, both on the **back** of the glass, where nothing can scratch them.
   1. Hold the amber tape on a lit display. If one layer looks too pale, Tamiya clear orange and yellow, sprayed thin through a stencil, is the other way. Two layers of tape are too thick.
   2. Lay the tape patch wet with a drop of soapy water, push the water out, dry overnight.
   3. Mask a 27.3 square, spray two thin coats of warm light grey, peel while soft.

**Step 13. Glue the glass in from behind.**
   1. Case face down on two blocks, so you can see the opening from below. Phone camera underneath.
   2. Clean the steel and the front rim of the glass with alcohol. Fingerprints here leak.
   3. Epoxy on the glass, a thin line 1 mm outside the opening, all round, closed. Extra behind the knob hole.
   4. Lower it on a suction cup. Press until the line joins up all round, seen from the front. Wipe the opening with a swab and alcohol within 15 minutes.
   5. Run a second line of glue into the gap round its edge, from behind. That is your spare seal.
   6. 24 hours. Then take the greased screw out of the knob hole.

**Step 14. Panel and ring.** Put the printed jig in the opening; it holds both places.
   1. Backs sanded with 220 and bare. Alcohol on both and on the glass.
   2. A thin smear of the black epoxy, put on with a toothpick, 0.5 mm in from every edge. Less than you think: what squeezes out shows for ever.
   3. Drop them in, a coin on each, wipe with a dry swab, then one with a little alcohol. 24 hours.
   - **Will they stay on in a drop?** The ring weighs 0.4 g and has 41 mm2 of glue. At 3,000 g, a guess for a hard 1 m drop, it pulls with 12 N. Glue at a poor 5 N/mm2 holds 200 N. And both sit below the front, so a flat floor cannot hit them. A bad clean is the danger, not the shock.
   - Loctite AA 3494 and a UV lamp from behind can set the ring in a minute or so. Not the panel: the amber tape behind it blocks UV.

## Knob

**Step 15.** Sheet 12. No shop sells one that takes the magnet, so make it.
   - **Print it** in resin, 0.05 layers, top side up. Sand, prime, spray orange, dot of white paint.
   - **Or turn it** without a lathe. Drill a 3.1 hole in an 8 mm rod of acetal or aluminium. Bolt it on an M3 screw in the drill press chuck. File it to 7.6 while it spins, then 240 and 600 grit. Cut to 2.9 long. Make the magnet pocket with a 6.4 flat-ended drill, 0.95 deep, and the screw pocket with a 4.3, 1.45 from the bottom.
   - **Sleeve:** cut the brass tube, push it through the printed holder and sand it flush. 1.88 long, within 0.05. It sets the height of the knob.
   - **Foam ring:** punch or cut it 6.1 x 3.4 from the 0.8 foam. Solid silicone is far too stiff for a 0.3 mm press.
   - Glue the magnet in with a drop of epoxy. Put foam ring, knob and sleeve on the case. Screw cut to 3.2, medium threadlocker on the thread only. It must not reach the glass. Leave a day.
   - It should turn freely, sink when pressed, and come back by itself.

## Leak test, empty

**Step 16. Do not skip this.** The display costs more than the case.
   1. Clean the groove, both frames and the plastic with a lint-free wipe. Look with the loupe. **One hair or one grain across the O-ring is a leak.**
   2. Wipe the O-ring with the thinnest film of silicone grease: shiny, not white. Stretch it round the inner frame. No twist.
   3. Dot a coffee filter with washable marker, fold it, put it in. Close the six screws in a star pattern, a little at a time.
   4. Look through the clear back: you should see the O-ring pressed to an even dark band all the way round. A pale spot is a leak.
   5. Put the closed case in a bowl of hand-hot water for ten minutes. A row of bubbles shows the exact place.
   6. Then a night under 30 cm of water. Dry the outside, open it. Any ink that ran means it leaked.
   7. Only when that is dry: 3 bar in a pressure tester, still empty. At 3 bar the back bows in about 0.13 to 0.3 mm. Plain glass is near its limit there, so do not go higher.

| Where it leaked | What to do |
|---|---|
| Between two screws at the back | hair, twisted ring, or frames too high: sand them to 0.72 |
| Round the glass or the knob hole | dry well, run thin epoxy in from behind |
| Out of the side, at a joint | thin epoxy, pulled in by a vacuum bag or a gentle suck through the open back. If it leaks again, start a new case |

## Electronics

**Step 17. Display.** Do the bench part of step 18 first. Blow the inside clean. Peel the film off the display. Thin tape on the painted border only. Lower the display from behind, 0.35 mm from the top wall and level at the sides, using two strips of card. Press. Look from the front before you take your hands away.

**Step 18. Foam and board**, sheet 17. The display's ribbon is only 14.3 mm long, so the order matters. **Plug it in last, with the board already lying in the case.**

*On the bench, before step 17:*
   1. Solder the motor and the side spring to the board. Plug the display in, lever closed, and run its test.
   2. With it plugged in, draw a fine pen line across the ribbon along the edge of the socket. That line tells you later when it is fully in.
   3. Learn the lever here. It is 0.75 mm high and rolls away from the ribbon. Push at its middle, never at one end, never past upright. The socket is rated for 20 goes.
   4. Unplug it. Curl the soft part of the ribbon round a 3 mm drill shank, the way it will bend. Leave the last 6 mm flat: it is stiff.

*In the case, face down, display fixed, no cell and no cell ring:*
   5. Foam sheet in. The ribbon stands straight up by the 6 o'clock wall, about 6 mm out of the case.
   6. Lower the board flat, parts towards you, with the ribbon coming up through the notch. It has 0.5 to spare left and right, 0.3 at 6 o'clock.
   7. Lay a strip of card 0.3 thick on the board in front of the socket. Fold the ribbon over on to it.
   8. Lever up. Press the ribbon's end lightly with a pencil eraser and slide it towards 12 into the socket, 1.3 mm, until the pen line meets the socket's edge on both sides. There is 3.7 mm of slack while you do this, so nothing should pull.
   9. Take the card out. Roll the lever down with the side of a wooden toothpick laid along it. It clicks.
   10. Leave the spare ribbon in its loop, about 2 mm high. Do not press it flat and do not pull it tight. It should not touch the wall: the step there gives it 0.38 on paper, 0.06 at worst.
   11. Power it from the bench and look at the picture **before** you go on.

   - Do not plug it in first and swing the board down after. It can be done on paper, but half way there is only 0.5 mm of slack, 0.2 with a short ribbon, and a tug tears the display's tracks.
   - Do it twice in the printed plastic case first. This is the fiddliest step of the build.

**Step 19. Motor spacer.** The motor is at the lower left, seen from the front. From the back it is on your lower right. Keep the spacer off the lump where its wires leave. The gap is 2.9 on paper but can be anything from 1.9 to 4.2, because the plates vary. Put a ball of putty on the motor, screw the back on, open it and measure the putty. Fit the printed spacer that is 0.35 less, with a disc of 0.5 silicone on it, taped to the back.

**Step 20. Cell.** Stick the cell ring on the board now, not earlier: it covers the ribbon's socket. Its gap goes over the side spring. Seen from the back, that is at the lower left, 38 degrees below 9 o'clock. Cell in with + towards you: slide it against the spring first, then press it down. Two layers of foam ring on the clear back. With the back off and a finger on the cell, a meter on test pads 1 and 2 should read 3 V. Then close the back, shake the watch and tap it: it must not restart. Try the smallest cell you can buy: makers allow 0.2 thinner, the standard 0.4 thinner and 0.3 narrower.

**Step 21. Close.** New O-ring, film of grease, loupe, star pattern. Repeat the bowl of warm water. Then the night under water.

**Step 22. Strap.** Spring bars in, tug hard.

## Every time you open it

Dry it first. New O-ring, they cost cents. Wipe the groove and the plastic band. Never let grease reach the foam or the glass. Keep the cell away from children, and never leave the back off.
