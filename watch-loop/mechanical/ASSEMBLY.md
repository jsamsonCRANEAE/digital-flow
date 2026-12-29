# Building the case, from flat parts to a sealed watch

For a first-time builder with a drill press, a rotary tool, hand tools and a 3D printer. **Nobody has built this yet.** Sizes come from the model, times are guesses, and glue times come from 3M's data sheet for DP420NS. Sheet numbers mean the drawings in `00_all_sheets.pdf`. This guide sits in the folder `4-steel-case` of the build pack: the cutting files are in `cut`, the printed helpers in `print-helpers`, and the plastic case in `2-print-in-plastic`.

## Read this first

- **Use only the files in this pack.** The drawings, cutting files and prints all come from one model, so they agree.
- **Two sizes are not proven.** The ring magnet was seen in one shop's listing (first4magnets.com 19263) but not opened, and a flat 1.5 mm glass has to be cut by you. Sort out the magnet before you make the knob. Start with the acrylic window.
- **Allow about 27 hours of work over two to three weeks.** Most of the waiting is glue and paint.
- **It will probably leak the first time.** That is why you test it empty.

| Cannot be undone | Can be undone |
|---|---|
| Plates glued together | The back, screws and O-ring |
| Glass glued in: it comes out broken | Display, if held by thin tape and not laminated |
| Rounded edge, drilled holes | Board, cell, motor spacer |
| Panel and ring: a blade may lift them, the paint will suffer | Knob: warm the screw with a soldering iron |

## Print it in plastic first

The folder `2-print-in-plastic` holds the whole case for a 3D printer: body in one piece (face down, with supports under the lugs), back, window frame, panel, porthole, knob and sleeve. Fit the real display, cell, knob and a paper copy of the board in it before you buy any steel. It costs little and finds the same mistakes. The steps are in stage 2 of the build book.

## Practise on scrap first

1. **Drill and tap.** Six M2 holes in 4 to 5 mm scrap stainless, 316 if you can get it. Do not touch the watch until three in a row are clean. You ordered two lug plates: the second is there for when a tap breaks.
2. **Glue.** Two scraps of stainless, prepared as in step 5. After a day, try to break them apart in a vice.
3. **Round an edge.** A stack of two scraps, 45 degree flat first.
4. **Cut glass.** Ten pieces of picture-frame glass.
5. **Paint.** Primer, colour, mark, clear on scrap stainless, from the very cans you will use: a clear coat can wrinkle another maker's colour. Leave it a week, then scratch it with a key.

## Before the plates arrive

1. **Buy one display and lay it on a print of sheet 11 and of the board.** Measure its outline, thickness and ribbon. The case assumes 31.8 x 37.32 x 1.0 and a ribbon 14.3 long, 14.0 to 14.6. If yours differs by more than 0.2 in outline, or the ribbon is outside that, stop and change the model.
2. **Order the plates.** Use `cut/order.csv`: file, material, thickness, how many, tapping. Units are millimetres. Choose no finish for all.
   - The lug plate is ordered **without** its six screw holes, two of them. The holes are 1.66 in 4.75 steel, and the cutter asks for at least half the thickness. You drill them in step 4 through the drill guide.
   - If you want to try, upload `2_body_with_lugs` and ask for M2 tapping. If the site accepts it, order one of those and one without holes.
3. **Print** the eight files in `print-helpers`. The knob in resin, the cell ring one line wide.

## Steel

**Step 1. Check every plate.** Write down each thickness, to 0.01. The outside sizes should be within 0.13. File off the tiny tabs. Pass on if:

| Plate | Accept |
|---|---|
| Window frame | at least 1.45, or the glass stands proud |
| Seal frames | 0.70 to 0.84, both the same within 0.03 |
| 4.75 and 3.18 plates | any, but write them down: step 19 needs them |

**Step 2. Make the faces flat.** Tape 220 grit to plate glass. Rub each plate in figures of eight until the whole face changes colour. Finish the back face of the lug plate with 400, then 600: the O-ring sits there.

**Step 3. Drill the strap bar holes** in the lugs, 1.2 mm, sheet 2. Lug upright in the vice, centre punch, cobalt bit, oil, about 1500 turns a minute, lift every half millimetre. Do this before gluing: a mistake then costs one plate.

**Step 4. Six screw holes in the lug plate.** Clamp the drill guide to the back face, edges level.
   - Drill 1.6 right through, about 2000 turns a minute, oil, lift every half millimetre. Drill one, push a pin through guide and plate, then the rest. A new bit every two holes.
   - Take the guide off. Tap M2 with plenty of oil: half a turn on, a quarter back. Clear the chips every two turns. If it squeaks, stop and back out.
   - A broken tap in stainless rarely comes out. That is what the second plate is for.

**Step 5. Glue the four plates.** The most important hour of the build.
   1. Dry run first: front plate face down on glass, the printed plug standing on it, then window frame, middle plate and lug plate over the plug. Clamp. Look for gaps. **The lug plate and the middle plate have a small step in one pocket wall. Both steps go at 6 o'clock**, the side where the front has its wide chin and the knob hole.
   2. Roughen the joining faces **between the four plates** with 180 grit. **Not the back face of the lug plate:** the O-ring needs its polish. Wipe with acetone until the wipe stays white. Gloves from now on: one fingerprint can start a leak.
   3. **Plug all seven screw holes with greased headless set screws**, or glue runs into the threads.
      - Lug plate: six M2 x 4, turned in from the back until they are level with the face that gets glued.
      - Knob hole: one M2 x 2, level with the outside, so the front lies flat. Its other end stands 0.5 out inside. The printed plug has a hollow for it.
      - **Socket outwards on the knob screw**, and pack that socket with wax now. You need the key in it again in step 13, after the paint. If it faces inwards, it ends up sealed behind the window.
      - The ends are bevelled, and glue would fill the bevel. Pack each end with wax and wipe it level.
      - Grease on the thread only. Wipe the faces with acetone again. Wrap the plug in release tape or cling film.
   4. Mix the epoxy. You have 20 minutes. Spread a thin, unbroken film on one face of each joint, with no island left dry. A few grains of 0.08 mm wire keep the film from squeezing out to nothing.
   5. Stack in the same order, check the front's opening is centred on the plug, six clamps, moderate force. Wipe the pocket and the knob hole.
   6. Leave 24 hours at 21 to 25 degrees. Leave the plug in: step 6 needs it.
   7. After step 6, take the plug and the six long set screws out, and hold the case to a lamp. Leave the short one in the knob hole. Any light through a joint is a leak. Pull it apart now or live with it.

**Step 6. Glue the seal frames** to the back face, sheets 8 and 9. This is the seal, so go slowly. The front must still be flat and square: do this **before** you round it.
   1. **Measure first.** Mark eight spots on the front, two on each side, **2 mm** in from the edge (any further in and the micrometer lands on the plug), clear of the screw holes. Measure the whole stack there with the micrometer and write the eight numbers down.
   2. Lay both frames in place, dry. The inner one sits in line with the pocket walls, on the plug, which stands 0.5 out. It must not stand into the pocket: the glass and the board come in through it. The outer one sits 0.15 in from the edge. Put a 1.3 mm drill shank between them all round. Draw along their edges with a fine marker, then lift them off.
   3. **Never roughen the groove floor.** The O-ring seals on it. Cover the 1.35 mm track with 1.6 mm fine-line tape. Scuff only where the frames will sit, with 180 grit on a small flat stick. Take the tape off. Wipe with acetone.
   4. A thin film of epoxy under each frame. Set them back: the wipe took your marks off, but the plug places the inner frame and the drill shank the outer one. Cling film, a flat steel plate, clamps. **No glue in the groove:** clean it with a swab and acetone before it sets.
   5. After 24 hours, rub both frames down together, flat on glass, 400 then 600 grit. Measure the same eight spots. **New number less old number must be 0.74, and 0.70 to 0.78 at all eight.** That height is the squeeze of the seal. A caliper is not good enough for this.
   6. Look at the groove floor with the loupe. It must still shine.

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
   2. Turn it over. Open each hole with a 4.2 drill to about 1.4 deep, then with a 4.2 drill ground flat to 1.75. Set the drill press stop. The heads may be 1.72 high and must not stand out. That leaves 1.25 of plastic: enough.
   3. Tap M2 by hand, dry.
   4. Cut the captive screws to 6.0 under the head, so they stop clear of the glued joint: run a nut on first, cut, dress the end, run the nut off.
   5. Turn each screw through the plastic from the head side until its thread comes out and it hangs loose on its thin neck. **It now cannot fall out.** Undone, the screw stays with the back, as the battery rule wants. The plastic holds it by three turns of thread, so treat it gently.
   6. Screw it to the case without the O-ring. All six should start by finger. Sand its edge flush with the steel.

**Why this seals:** the O-ring runs inside all six screws, so no screw hole meets the dry side. Tighten until the plastic touches the frames, then an eighth of a turn. More does nothing but strain the plastic.

**Undoing it.** Loosen all six, **two turns at a time, in a star**, until every one is free. If you take one right out while the others are tight, its thread is forced through the thread in the plastic and strips it. If a screw ever drops out of the back, that thread is gone: make a new back.

## Finish

**Step 10. Coat.** Three ordinary one-part sprays: primer for bare stainless, colour, matt clear.

**It is softer than a car finish and will wear at the edges.** On this watch that is fine: it will look used, not broken. The steel underneath does not rust in normal wear.

   - **No two-part spray at home.** Its hardener (isocyanate) harms the lungs, and paper filters or plain vapour cartridges are not enough for it.
   - **No heat.** The glue in the case goes soft: 3M's sheet shows most of its strength gone at 120 degrees. So no powder coat, no oven, no heat gun.
   - **Harder finish:** take the bare case to a car body shop. Ask for two-part primer, colour and matt clear, **dried cold, never in the bake oven**. Hand it over masked.

   1. **Keep both windows and the clear back out of the room.** Spray solvents and acetone craze acrylic and polycarbonate. Neither is in the case yet, so this is easy. The cured epoxy takes a wipe of acetone and thin coats well. Do not soak it.
   2. Mask the pocket, the back face with its frames and groove, the screw holes, the lug holes and the **underside of the front plate round the opening**. The glass needs bare steel. The set screw in the knob hole stays in and keeps paint off the thread.
   3. Roughen with 320. Acetone, then alcohol, on the steel only. New gloves.
   4. **Outdoors, no wind, over 15 degrees, no flame near.** Goggles, gloves, and a mask made for paint spray: organic vapour cartridges with P95 or P100 filters in front.
   5. Primer: two thin coats, as the can says. Then two or three thin coats of colour. RAL 7044 is my nearest match to the pictures. Gloss or matt does not matter, the clear decides. Spray the panel and the ring at the same time, lying on tape, backs masked. Thin coats: a wet one runs, and holds solvent against the glue lines.
   6. **Wait 48 hours**, or whatever the colour can says. Many one-part paints take another coat within an hour or after two days, and wrinkle in between. Then the marks and the number: waterslide decal, or have a laser engraver cut them through the paint and rub in black enamel.
   7. Clear: two mist coats first, or it lifts the decal. Then two thin coats. **Leave it a week** before you handle it hard.

## Window

**Step 11. Cut the glass** to 32.4 x 37.9, sheet 11, or use the acrylic for the first watch. One firm score, snap, grind the edges on the wet diamond plate. Wear goggles. It must drop through the seal frame and the pocket with paper to spare. Grind 0.6 to 0.8 off each corner, or the glass will not pass the seal frame.
   - **Acrylic: soapy water only.** Alcohol, acetone and glass cleaner can craze it, above all at its laser-cut edges.

**Step 12. Amber and border**, both on the **back** of the glass, where nothing can scratch them.
   1. Hold the amber tape on a lit display. If one layer looks too pale, Tamiya clear orange and yellow, sprayed thin through a stencil, is the other way, on glass only. Two layers of tape are too thick.
   2. Lay the tape patch wet with a drop of soapy water, push the water out, dry overnight.
   3. Mask a 27.3 square, spray two thin coats of warm light grey, peel while soft. On acrylic, brush on water-based paint instead: spray solvents craze it.

**Step 13. Glue the glass in from behind.**
   1. Case face down on two blocks, so you can see the opening from below. Phone camera underneath.
   2. Turn the set screw in the knob hole out until its inner end is level with the inside face, or the glass will rock on it.
   3. Clean the bare steel with alcohol on a swab, and keep it off the fresh paint: it can dull it. Clean the front rim of the window: alcohol for glass, soapy water for acrylic. Fingerprints here leak.
   4. Epoxy on the glass, a thin line 1 mm outside the opening, all round, closed. Extra behind the knob hole.
   5. Lower it on a suction cup. Press until the line joins up all round, seen from the front. Wipe the opening within 15 minutes: a dry swab first, then soapy water. Alcohol only on glass and only where it cannot touch paint.
   6. Run a second line of glue into the gap round its edge, from behind. That is your spare seal.
   7. 24 hours. Then take the set screw out of the knob hole.

**Step 14. Panel and ring.** The printed jig holds both places. It is 0.6 thick, thinner than the parts, so it can come out again.
   1. Rub candle wax or paste wax on the jig, all over. Put it in the opening with a tab of tape on it to lift it by.
   2. Backs of the parts sanded with 220 and bare. Clean the backs with alcohol, not the painted faces. Clean the window: alcohol for glass, soapy water for acrylic.
   3. A thin smear of the black epoxy, put on with a toothpick, 0.5 mm in from every edge. Less than you think: what squeezes out shows for ever.
   4. Drop them in and press each one flat with a fingertip. **Lift the jig straight out.** Wipe round them with a dry swab.
   5. A small rubber pad on each part, then a weight of 50 to 100 g on each pad. The pads must touch only the parts. 24 hours, case level.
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

**Step 17. Display.** Do the bench part of step 18 first. Stick the two foam strips to the back of the display with the thin tape. Blow the inside clean. Peel the film off the display. Thin tape on the painted border only. Lower the display from behind, 0.35 mm from the top wall and level at the sides, using two strips of card. Press. Look from the front before you take your hands away.

**Step 18. Foam and board**, sheet 17. The display's ribbon is only 14.3 mm long, so the order matters. **Plug it in last, with the board already lying in the case.**

*On the bench, before step 17:*

> **Every time before you plug the display in or out:** power off, then hold a 1 kohm resistor from TP12 to TP2 for 5 seconds. The meter between them must read under 0.1 V. That supply stays charged for minutes and can kill the display.

   1. Solder the motor and the side spring to the board. Plug the display in, lever closed, and run its test.
   2. With it plugged in, draw a fine pen line across the ribbon along the edge of the socket. That line tells you later when it is fully in.
   3. Learn the lever here. It is 0.75 mm high and rolls away from the ribbon. Push at its middle, never at one end, never past upright. The socket is rated for 20 goes.
   4. Unplug it. Curl the soft part of the ribbon round a 3 mm drill shank, the way it will bend. Leave the last 6 mm flat: it is stiff.

*In the case, face down, display fixed, no cell and no cell ring:*
   5. The two foam strips are already stuck to the back of the display, sheet 13: 28 x 4.4 where the cell's spring pushes, 28 x 2.8 where you will push the ribbon in. A full sheet of foam is too stiff and keeps the board from settling. The ribbon stands straight up by the 6 o'clock wall, about 6 mm out of the case.
   6. Lower the board flat, parts towards you, with the ribbon coming up through the notch. It has 0.5 to spare left and right, 0.3 at 6 o'clock.
   7. Lay a strip of card 0.3 thick on the board in front of the socket. Fold the ribbon over on to it.
   8. Lever up. Press the ribbon's end lightly with a pencil eraser and slide it towards 12 into the socket, 1.3 mm, until the pen line meets the socket's edge on both sides. There is 3.7 mm of slack while you do this, so nothing should pull.
   9. Take the card out. Roll the lever down with the side of a wooden toothpick laid along it. It clicks.
   10. Leave the spare ribbon in its loop, about 2 mm high. Do not press it flat and do not pull it tight. It should not touch the wall: the step there gives it 0.38 on paper, 0.06 at worst.
   11. Power it from the bench and look at the picture **before** you go on.

   - Do not plug it in first and swing the board down after. It can be done on paper, but half way there is only 0.5 mm of slack, 0.2 with a short ribbon, and a tug tears the display's tracks.
   - Do it twice in the printed plastic case first. This is the fiddliest step of the build.

**Step 19. Motor spacer.** The motor is at the lower left, seen from the front. From the back it is on your lower right. Keep the spacer off the lump where its wires leave. The gap is 2.9 on paper but can be anything from 1.9 to 4.2, because the plates vary. Put a ball of putty on the motor, screw the back on, open it and measure the putty. Fit the printed spacer that is 0.35 less, with a disc of 0.5 silicone on it, taped to the back.

**Step 20. Cell.**

> **First disconnect the supply and unsolder every wire. Wick TP1 to TP7 flat.** A supply left connected would charge the cell, and a lithium coin cell must never be charged: it can burst. TP7 also lies under the cell, with only 0.7 of room.

Stick the cell ring on the board now, not earlier: it covers the ribbon's socket. Its gap goes over the side spring. Seen from the back, that is at the lower left, 38 degrees below 9 o'clock. Cell in with + towards you: slide it against the spring first, then press it down. Two layers of foam ring on the clear back. With the back off and a finger on the cell, a meter on test pads 1 and 2 should read 3 V. Then close the back, shake the watch and tap it: it must not restart. Try the smallest cell you can buy: makers allow 0.2 thinner, the standard 0.4 thinner and 0.3 narrower.

**Step 21. Close.** New O-ring, film of grease, loupe, star pattern. Repeat the bowl of warm water. Then the night under water.

**Step 22. Strap.** Spring bars in, tug hard.

## Every time you open it

Dry it first. Undo the six screws two turns at a time, in a star, never one right out on its own. New O-ring, they cost cents. Wipe the groove and the plastic band. Never let grease reach the foam or the glass. Keep the cell away from children, and never leave the back off.
