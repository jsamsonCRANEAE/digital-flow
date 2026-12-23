# Luthier audit: Kobo build procedure and guitar CAD

Read: `docs/PROCESS.md` (54 operations), `data/craft.json`, `data/process_src.py`, `game/core/geometry.py`, `blender/guitar.py`, and the tool list in `blender/tools.py`. No project file was edited.

The tree was being edited by others while I worked: `geometry.py` gained a `'none'` brace pattern at 22:49 UTC. I re-read the file and re-ran the X-brace coordinates afterwards. The layouts are unchanged, so the figures below still hold.

**Count: 58 findings. 5 block a playable guitar, 32 harm the result, 21 are minor.** By kind: 46 definite errors, 5 school differences, 7 judgement.

**Verdict: a beginner cannot finish a playable guitar from this procedure.** Four necessary jobs are missing, the neck-angle check is placed where it cannot be done, and the CAD neck is set at the wrong angle.

## How the checks were done

- Coordinates come from running `geometry.py` and building the parts of `guitar.py` in Blender's Python module, then reading vertex positions. Axes: x across (treble +), y along the strings (0 = body edge at fret 14, tail = -495), z = 0 at the show face of the top.
- Stiffness figures come from my own static load case on the matrices in `game/core/plate.py`: 714 N acting 13.5 mm above the middle of the top, rim clamped, Sitka 11 / 0.9 GPa. It is elastic only, with no creep, and has not been validated against a real guitar. Use it to compare layouts, not as a prediction.
- **Web limit:** every outside page I tried to open was blocked in this session. Each URL below was read as a search extract, not as the opened page. Where one search returned several threads, the link is the one the extract most likely came from. A finding with no source line rests on trade knowledge or on the project's own files.
- Severity: **BLOCKS** a playable guitar / **HARMS** the result / **MINOR**. Safety items are marked DANGER as well.

---

# (a) Definite errors

## Blocks a playable guitar

### A1. BLOCKS. The neck is never joined to the body
- **Where:** Stage 9 to Stage 11. Also 9.1.
- **Wrong:** 9.1 cuts "the joint" and 9.2 trims the heel. No later operation fits, bolts or glues the neck to the body, cuts the mortise in the neck block, lines the neck up with the centreline, or glues the fretboard extension down. 11.1 then measures the scale from a neck that is not attached. The joint type (bolt-on or dovetail) is never chosen, and the CAD models a tenon with no bolts and no mortise.
- **Correction:**
  - 9.1: "Rough out the neck, fit the truss rod, cut the tenon, and cut the matching mortise in the body. Beginners: bolt-on mortise and tenon, two bolts."
  - Add after finishing: "Fit the neck. Bolt it up dry. Check the centreline: straightedges along both fretboard edges must fall the same distance either side of the centreline at the bridge, within 0.5 mm. Recheck the neck angle (A2). Tighten the bolts and glue only the fretboard extension to bare wood on the top. Clamp, wait 24 h."
- **Source:** StewMac bolt-on kits glue only under the extension; dovetails are glued on the joint too: https://www.stewmac.com/globalassets/video-and-ideas/online-resources/building-instruments/om-guitar-kit-instructions/5283.doc.0219.pdf

### A2. BLOCKS. The neck angle is set before anything exists to measure it against
- **Where:** 9.2.
- **Wrong:** The check is "straightedge along the fret plane just meets the top of the bridge". At 9.2 there is no fretboard (glued at 9.3), no frets (9.5) and no bridge (11.2). The step's own note says it decides whether the guitar can have low action. The angle is never rechecked, although the body then spends 6 days at 65-85% RH.
- **Correction:** Split it in two.
  - 9.2, rough set: "Lay the straightedge on the bare neck face so it reaches over the saddle line. The gap down to the top must be 1.5-2.0 mm. (Bridge 9.0 - fretboard 6.4 - fret 1.15 = 1.45 mm, plus up to 0.5 mm in reserve.) Gap too small: remove wood at the heel cap end, tapering to nothing at the top edge of the heel. Gap too large: remove it at the top edge, tapering to nothing at the cap. Take the same from both cheeks."
  - New operation after 9.5 and again after Stage 10: "Neck bolted up dry, bridge resting unglued on the saddle line, neck straight. A straightedge on the frets must touch the top of the bridge or clear it by no more than 0.8 mm. It must never hit the front of the bridge."
- **Source:** StewMac sets the angle with a straightedge on the frets touching the top of the bridge (Body-Built kit): https://www.stewmac.com/globalassets/video-and-ideas/online-resources/building-instruments/body-built-acoustic-guitar-kit-instructions/body-built-acoustic-guitar-kit-instructions . Headway fits the neck after its urushi finish because body and neck move during finishing: https://www.deviser.co.jp/en/feature/headway-urushi-eagle

### A3. BLOCKS. The CAD neck angle is zero, and the fret plane runs into the bridge
- **Where:** `guitar.py`: `neck()`, `FB_T`, `FRET_H`, `bridge()` (thickness 9.0), `string_z()`, `ACTION`.
- **Wrong:** The fretboard lies flat on z = 0. The fret plane is therefore 6.4 + 1.15 = 7.55 mm above the top at the bridge, but the bridge is 9.0 mm thick. The plane hits 1.45 mm **below** the bridge top, so the CAD fails the project's own check in 9.2.
  - As drawn, action at fret 12 is 2.97 mm bass and 2.52 mm treble.
  - Bringing it to the 12.4 targets leaves the saddle only 1.66 mm (bass) and **0.61 mm** (treble) above the bridge. Martin's range is 3.6-5.1 mm (`craft.json`, setup 7).
  - It gets worse with the 7.6 m dome that 5.2 asks for. On that sphere the bridge sits 3.9 mm higher than the neck edge. With this zero-angle neck and only 2 mm of saddle showing, action at fret 12 is about **3.9 mm**. With no saddle showing at all it is still 2.9 mm.
- **Correction:** Tilt neck, fretboard, frets, nut and truss rod together about the body edge (y = 0), with the nut end moving towards the back.
  - Top left flat, as drawn: **0.29 degrees** puts the fret plane at 9.0 mm; 0.39 degrees gives 0.5 mm in reserve.
  - 7.62 m dome modelled: **1.07 degrees**.
  - Derive `string_z()` from the tilted plane instead of the constant `ACTION`. Add a test: fret plane at `SADDLE_Y` minus bridge top is between 0 and +0.8 mm.
- **Source:** target as A2. `craft.json` joinery 3 gives 1.5-2 degrees as the usual angle.

### A4. BLOCKS. The bridge is never made, and the pin holes are never drilled
- **Where:** 11.1 to 11.3.
- **Wrong:** 11.2 glues a bridge that no operation makes: no blank, no saddle slot, no holes, no shaped wings. No operation drills the six pin holes through bridge, top and bridge plate. 11.3 then "fits the pins" with a nut file and a 6 mm chisel. Neither can drill or taper a hole, so the guitar cannot be strung. `craft.json` process 99 gives 240 min for making a bridge; the procedure dropped it.
- **Correction:** Add two operations.
  - Before Stage 10: "Make the bridge: ebony or rosewood, 152 x 39 x 9.0 mm, grain across the guitar. Drill six 4.8 mm pin holes. Shape the wings to 3.8 mm. 240 min."
  - After 11.2, 24 h later: "Clamp a hardwood backing block inside against the bridge plate. Drill 4.8 mm (3/16 in) through the bridge holes, the top and the plate. Ream each hole a little at a time to match the pin's taper until the collar sits about 1 mm proud, then press home. Cut the string slots. Tools: hand drill, 4.8 mm bit, tapered reamer (match the pin, 3 or 5 degree), slotting saw."
- **Source:** StewMac Dreadnought kit: 3/16 in bit, caul as backing block, then taper with a pin reamer: https://www.stewmac.com/globalassets/video-and-ideas/online-resources/building-instruments/dreadnought-guitar-kit-instructions/download-dreadnought-guitar-kit-instructions

### A5. BLOCKS. The headstock is never shaped or drilled for tuners
- **Where:** 9.1 and 11.3.
- **Wrong:** Nothing makes the 14 degree head joint, glues the headplate, cuts the head outline or drills six tuner holes. 11.3 "fits the tuners" into solid wood, after the finish is on. The CAD head has no holes either.
- **Correction:** Add after 9.1: "Glue the headplate. Saw and file the head outline. Drill six tuner holes from the face with a backing board: post positions from the CAD (44, 86 and 128 mm from the nut, 14 mm in from the edge), hole size from the maker's sheet for your tuners. Test-fit the tuners, then take them off. 180 min. All drilling is done before finishing."
- **Source:** `craft.json` process 101 (tuner holes and tuners, 180 min).

## Harms the result: procedure

### A6. HARMS. Voicing has no stopping limit, and the rule given points the wrong way
- **Where:** 6.3.
- **Wrong:** "Stop when each pass changes little." Stiffness goes with the cube of height, so equal shavings change the brace **more** each time as it gets lower. The signal to stop never comes. No minimum heights are given, and wood cannot be put back.
- **Correction:** "Stop at the first of these: (1) the ring mode closes; (2) the X legs are 8 mm high at the scallop; (3) the tone bars are 6 mm at their lowest. Never touch the X within 40 mm of the crossing: leave it 15.5 mm. If unsure, stop. A stiff top still makes a guitar; an over-carved one caves in."
- **Evidence:** 8 mm matches the measured D-18 (8.1 / 7.6 mm, `craft.json` bracing 6). In my load case, bridge rotation goes from 0.69 degrees at full height to 1.04 at 70% and 1.48 at 50%; with a 2.4 mm top and 50% braces it is 1.95.

### A7. HARMS. The top-thickness target lets a beginner go straight to the thin limit
- **Where:** 3.2.
- **Wrong:** "2.4-3.3 mm; thinner only if the plate is stiff" gives no number for stiff and no starting point. The project's own data has one (`craft.json` top_plate 1: 3.17 mm for a first build) and does not use it. The CAD uses 2.9.
- **Correction:** "Stop at 3.2 mm. First guitar: finish between 2.9 and 3.1 mm, even within 0.1 mm. Do not go under 2.8 mm."
- **Source:** Somogyi, 1/8 in for a first project, and a minimum stiffness must be respected or the top caves in: https://esomogyi.com/?p=1692

### A8. HARMS. The stiffness test gives a beginner no answer
- **Where:** 3.3.
- **Wrong:** "Compare with your own record of past tops." A first-time builder has none.
- **Correction:** "Rest the plate on the two rods, 400 mm apart, grain running from rod to rod. Put 1 kg at mid-span and read the dip d in mm. E (GPa) = 157,000 / (w x h x h x h x d), with w = plate width and h = thickness in mm. A 400 mm wide, 2.9 mm Sitka plate at 11 GPa dips about 1.5 mm. If it dips more than 2.0 mm at that size, stop planing."
- **Evidence:** E = F L^3 / (4 w h^3 d) with F = 9.81 N and L = 400 mm. Check: 157,000 / (400 x 24.4 x 1.46) = 11.0. The 2.0 mm stop is my judgement (E about 8 GPa).

### A9. HARMS. The glue instructions contradict each other
- **Where:** 2.3, 5.4, 5.5, 8.1-8.5, 11.2.
- **Wrong:** Every glue step lists the glue pot, which is for hot hide glue. Every clamp and wait time is Titebond's. No step says which glue to use. Hot hide glue has 1-2 min open time (2.3's own note), and a beginner cannot place an X-brace or 30 spool clamps in that time.
- **Correction:** Name the glue in each step. Beginner default: Titebond Original, applied cold with a brush, everything clamped within 10 min, always after a dry rehearsal. Remove the glue pot from those steps. Hot hide glue is an advanced option with its own times: clamp 2 h, cure 24 h.
- **Source:** `craft.json` process 8-14. A Franklin/Titebond expert says hide glue softens in damp air, which also rules it out before a urushi cabinet: https://luth.org/2010_0272200-zimmerman-ques/

### A10. HARMS. Braces are glued without the radius dish
- **Where:** 5.4, 5.5, 5.6.
- **Wrong:** 5.2 shapes the braces to 7.6 m and 4.6 m, but the gluing steps list only the go-bar deck. Pressing curved braces on a flat deck forces them flat and loses the dome. The two radii also need two dishes, and no radius dish is modelled in `tools.py`.
- **Correction:** Add the tool to all three: "radius dish 7.6 m (top)" for 5.4 and 5.5, "radius dish 4.6 m (back)" for 5.6. Text: "Lay the plate show face down in the dish, brace on top, go-bars every 50-75 mm."

### A11. HARMS. The linings are never notched for the brace ends
- **Where:** between 8.3 and 8.4, and before 8.5.
- **Wrong:** 8.4 expects "brace ends seated", but nothing makes the seats. With 2.5 mm brace ends the top cannot reach the rim.
- **Correction:** Add: "Dry-fit the top. Mark both X-braces and the upper transverse brace on the linings. Cut pockets 2.5 mm deep, stopping about 0.8 mm short of the side. Tone bars and finger braces are tapered to nothing before the lining, not notched. Repeat for the four back braces. 60-90 min. The plate touches the lining all round with no force."
- **Source:** StewMac OM kit (A1 link): X-braces and tall shoulder brace are notched into the linings, the smaller braces taper out. The 0.8 mm (1/32 in) gap: https://www.luthiersforum.com/forum/viewtopic.php?p=238958

### A12. HARMS. The back braces are never carved
- **Where:** 5.6 and Stage 6.
- **Wrong:** Stage 6 is "Voice the top". `craft.json` process 47 lists back-brace carving (60 min) and the procedure drops it. Square 13 mm braces with uncut ends cannot sit in the linings.
- **Correction:** Add 6.4: "Carve the back braces: round or peak the tops, taper the last 40 mm to 2.5 mm. Tools: nomi 24, small kanna. 60 min."

### A13. HARMS. The back seam has no reinforcement
- **Where:** 2.4 / 5.6, and `guitar.py` `back_strip`.
- **Wrong:** 2.4's "centre strip" is not defined. The CAD part is 6 mm wide and 0.15 mm proud on the **inside** face, so it is neither a visible inlay nor a reinforcement.
- **Correction:** Add before 5.6: "Glue a cross-grain spruce strip, 18 x 2.5 mm, over the back seam, stopping at the neck and tail blocks. Round its edges. Cut it away where each back brace crosses. Wait 24 h." CAD: x = +/-9, thickness 2.5, grain across.
- **Source:** cross-grained strip traditionally glued on the underside of the back: https://community.middlebury.edu/~sax/guitar_building/back_bracing.htm

### A14. HARMS. The soundhole edge has no reinforcement
- **Where:** 5.5 and `geometry.braces('x')`.
- **Wrong:** Beside the hole the nearest support is the X arm, whose centreline is 94 mm out, 44 mm from the hole edge. That strip carries the push of the neck block and is a common place for cracks.
- **Correction:** Add to 5.5: "Glue flat spruce strips, about 20 x 2 mm, on each side of the hole between the upper transverse brace and the X, and one below the hole. Keep them 5 mm back from the edge."
- **Source:** the StewMac 1933 OM-18 kit glues three flat soundhole strips after the tone bars: https://www.stewmac.com/globalassets/video-and-ideas/online-resources/building-instruments/1933-pre-war-om-18-acoustic-guitar-kit-instructions/1933-pre-war-om-18-acoustic-guitar-kit-instructions . Strip sizes are my own.

### A15. HARMS. Bent sides wait two days with nothing holding them
- **Where:** 7.2 and 7.3.
- **Wrong:** 7.2 ends with 48 h of waiting, and only then does 7.3 clamp the sides in the mould. Free sides spring back while they dry. The check "no springback when released" is also unrealistic: a little is normal.
- **Correction:** 7.2 wait = 0 h, and add "Clamp each side into the mould as soon as it is bent, while still warm." 7.3 wait = 48 h. Check: "Released, the side goes back into the mould with light finger pressure; gap under 2 mm. If not, touch up on the iron."
- **Source:** StewMac dries for two days **while held in shape**: https://www.stewmac.com/video-and-ideas/online-resources/learn-about-building-instruments-and-kits/bending-sides-with-a-bending-iron/

### A16. HARMS. Nothing prevents two left sides, and the taper is cut too late
- **Where:** 7.1 and 8.2.
- **Wrong:** The sides are never marked as a mirrored pair. The only profiling is after bending, when up to 19 mm must come off the neck end with a small plane.
- **Correction:** Add to 7.1: "Lay the sides as a book. Mark OUTSIDE, TOP EDGE and NECK END on both. Check that they are mirror images. Saw the back edge to taper, 84 mm at the neck to 104 mm at the tail, leaving about 4 mm to trim. Blank: at least 800 x 115 mm." (Each side is 753 mm long on the CAD outline.)

### A17. HARMS. The side heights include the plates
- **Where:** 8.2.
- **Wrong:** 86 mm and 105 mm are the depths of the finished body, including a 2.9 mm top and 2.6 mm back. Trimming the sides to those numbers makes a body 91.5 / 110.5 mm deep, too deep for the 85 mm heel. The CAD blocks are 80.5 and 99.5 mm, which confirms the right numbers.
- **Correction:** "Trim the sides to 80.5 mm at the neck and 99.5 mm at the tail, before plates."

### A18. HARMS. The linings are never levelled to the dish
- **Where:** after 8.3.
- **Wrong:** The rim is fitted to the dish at 8.2, then linings are glued on at 8.3 and never brought down to the same curve. The top would sit on lining corners.
- **Correction:** Add: "Chalk the linings. Sand rim and linings together in the 7.6 m dish (top edge) and the 4.6 m dish (back edge) until the chalk is gone all round. 60 min."

### A19. HARMS. The overhang is never trimmed, and the binding step cannot be done as written
- **Where:** 8.6 (and 4.4).
- **Wrong:** 4.4 leaves the plates 3-5 mm oversize. Nothing trims them flush before 8.6 cuts ledges measured from the side. "Rout" is listed with a 6 mm chisel. The wooden binding is never bent. The seam at the tail has no end graft.
- **Correction:** Before 8.6 add: "Trim top and back flush with the sides, cutting downhill to the grain. Wait at least 24 h after the back is glued. Let in the end graft at the tail. Bend the binding strips on the iron to the outline." 8.6 tools: purfling cutter or router with bearing, 6 mm chisel, scraper, tape. Ledge: 6.0 mm high x 2.0 mm deep, purfling step 1.2 mm high x 3.1 mm deep.
- **Source:** the OM-18 kit has about 1/8 in of overhang that is trimmed later (A14 link).

### A20. HARMS. The soundboard marking step uses a point that does not exist yet
- **Where:** 4.1.
- **Wrong:** "Saddle line one scale length plus compensation from the nut." There is no nut or neck in Stage 4. The show face is also scraped later, so marks there are lost.
- **Correction:** "On the inside face, in pencil: centreline; body edge line (fret 14); soundhole centre **147.2 mm** from it; saddle scale line **287.4 mm** from it. Check: 287.4 = 645.2 / 2^(14/12). These lines place the braces and bridge plate only. The bridge itself is located at 11.1."

### A21. HARMS. The bridge area is masked before the bridge is located
- **Where:** 10.1 and 11.1.
- **Wrong:** 10.1 masks the bridge area; 11.1 locates the bridge. A mask in the wrong place leaves bare wood showing or finish under the bridge. The two steps also disagree: if the area is masked, there is no finish to scrape.
- **Correction:** Add before 10.1: "With the neck bolted up dry, locate the bridge as in 11.1. Pin it with two 1.5 mm pins through the saddle slot and trace it. Mask **1 mm inside** the line. Mask the fretboard extension area and the neck joint too." 11.1: "Refit on the pins, recheck the measurement, cut the finish along the bridge edge, scrape the last 1 mm."
- **Source:** luthiers mask slightly inside the footprint and index with brads: https://luthiersforum.com/forum/viewtopic.php?p=682663 ; mask template: https://liutaiomottola.com/PrevPubs/BridgeMask/bridgeMask.htm

### A22. HARMS. The saddle setback does not say what is being measured, and the CAD disagrees
- **Where:** 11.1 and `guitar.py` `compensation()` / `saddle`.
- **Wrong:** 1.6 mm treble / 4.0 mm bass is StewMac's setting for the **front edge of a 2.4 mm slot**, so its slot centre is 2.8 / 5.2 mm. The document drops that detail. The CAD saddle is 3.2 mm thick with its front edge at **-0.1 mm** treble (ahead of the scale line) and 3.0 mm bass. A builder following one will not match the other.
- **Correction:** 11.1: "3.2 mm saddle slot: front edge 1.2 mm behind the scale line at the first string and 3.6 mm at the sixth (slot centre 2.8 and 5.2 mm)." CAD: model one straight slanted slot with those edges and move only the crown to the per-string values. All six `compensation()` values (1.5-4.6) then fall within the slot.
- **Source:** https://www.stewmac.com/video-and-ideas/online-resources/learn-about-guitar-bridge-and-tailpiece-installation-and-repair/finding-saddle-location-with-the-saddlematic/

### A23. HARMS. The bridge is never fitted to the domed top or centred on the strings
- **Where:** 11.1, 11.2.
- **Wrong:** On a 7.62 m dome, a flat 152 mm bridge stands 0.38 mm off the top at each wing. 11.2's check ("no gap at the wings") would then be met by clamping the top flat. 11.1 checks scale length and squareness but not sideways position.
- **Correction:** 11.1: "Tape 80 grit to the top over the bridge position and sand the bridge underside to fit; 0.05 mm feeler must not enter anywhere. Lay straightedges along both fretboard edges: the outer pin holes must be equally spaced inside them within 0.5 mm." 11.2 tools: three deep-reach clamps and an inside caul that clears the X-braces.
- **Source:** fitting on the top with sandpaper: https://luthiersforum.com/forum/viewtopic.php?p=694550 ; centring with straightedges: StewMac Dreadnought kit (A4 link).

### A24. HARMS. The fretboard is never trued before fretting, and the slot saw is wrong
- **Where:** 9.3 to 9.5.
- **Wrong:** After gluing and 20 days' rest the board will have moved, but 9.5 goes straight to frets. The dozuki blade is modelled 0.4 mm thick, while the CAD slot is 0.58 mm and the fret tang 0.54 mm. Tangs forced into tight slots bow the neck backwards. 9.5 also lists no levelling, crowning or fret-end files and no nippers.
- **Correction:** 9.3: "Cut slots 0.55-0.58 mm wide (0.022-0.023 in), 1.8 mm deep below the curved surface. Try a fret in a scrap slot." Add before 9.5: "Set the truss rod neutral. Sand the board with the 406 mm (16 in) block until a straightedge shows no light. Recheck slot depth." 9.5 tools: add levelling beam, crowning file, fret-end file, nippers.
- **Source:** common slot widths .018-.023 in, tight frets cause back bow: https://www.luthiersforum.com/forum/viewtopic.php?p=600310

### A25. HARMS, DANGER. The main finish path is the one it tells beginners not to use
- **Where:** 10.2, 10.3.
- **Wrong:** The step is urushi. Its safety line says beginners should use shellac or hard-wax oil, but no such procedure exists. The warning names no gloves, sleeves, ventilation or first aid. The damp cabinet also harms a finished box: at 75% RH the wood heads from 8.4% to about 14% moisture. If a 383 mm quartered Sitka top got there unrestrained it would swell about 3.5 mm. The braces and sides hold it back, so the load goes into the glue joints and dome.
- **Correction:** Make shellac the default: "Seal with thin shellac. Fill pores on back, sides and neck only, never the spruce. Build 6-10 thin sessions over 3-5 days at 40-50% RH. Cure 14-28 days." Put urushi behind an explicit advanced choice with nitrile gloves, long sleeves, no bare skin, no visitors, stop at the first rash; no hide-glue joints; interior sealed or soundhole closed; and the neck angle set after curing (A2).
- **Source:** glue joints and neck angles go bad in damp guitars: https://www.taylorguitars.com/support/maintenance/symptoms-wet-guitar ; hide glue: A9; cure time: `craft.json` process 94. Moisture figures: USDA equilibrium formula plus the project's 4.3% radial shrinkage.

### A26. HARMS, DANGER. Fire risk from the recommended alternatives
- **Where:** 10.2 safety line.
- **Wrong:** It recommends hard-wax oil and shellac with no fire warning. Cloths wet with drying oil heat themselves and can ignite hours later. Shellac is dissolved in alcohol.
- **Correction:** "Oil cloths can catch fire by themselves. Spread each one flat outdoors until hard, or sink it in water in a lidded metal can. Never leave one crumpled. Shellac: no flame, no hot bending iron, open window."
- **Source:** US National Park Service: https://nps.gov/articles/fire-prevention-52-spontaneous-combustion.htm ; Fire and Emergency NZ: https://www.fireandemergency.nz/assets/Documents/Heads-up/Heads-Up-023-Hazards-of-Linseed-Oil.pdf . These cover drying oils in general; I did not find a brand's hard-wax oil data sheet.

### A27. HARMS. The tools listed cannot do the work
- **Where:** all stages.
- **Wrong:** No step anywhere lists a drill, bits, circle cutter, purfling cutter, tapered reamer, crowning or levelling file, nippers, sandpaper, glue brush or iron thermometer. A chisel is given for the round rosette channel, a nut file for shaping bone, an action gauge for removing saddle material.
- **Correction:** Add those tools, and assign: circle cutter to 4.2 and 4.3; drill to 4.3, A4 and A5; thermometer to 7.2; 80-400 grit on a flat plate to 12.4; files to 9.5 and 12.3; crown file to 12.6. Also model loupe, radius dish, shooting board, scale, wedges, small kanna, sand and tone generator, which the procedure uses but `tools.py` lacks.

### A28. HARMS. Fret levelling is placed in the middle of the setup, and nothing after it is redone
- **Where:** 12.3.
- **Wrong:** Levelling means taking the strings off and straightening the neck, which cancels 12.1 and 12.2. The next step measures action as if nothing had changed.
- **Correction:** "Only if a fret rocks: slacken and remove the strings, straighten the neck, level and crown that fret, restring, then repeat 12.1 and 12.2 before going on."

## Harms the result: CAD and geometry

### A29. HARMS. The sides are drawn outside the body
- **Where:** `guitar.py` `sides()`, line `I = P + N * T_SIDE * -1`.
- **Wrong:** N already points inward; the -1 flips it. The sides stand 2.1 mm **outside** the top, back and binding (measured: side x = 193.6, top 191.5, tail -497.1 against -495.0). The linings start 2.1 mm inside the outline, so there is a 2.1 mm gap between side and lining and no glue surface. The sides also run to the outer face of the back.
- **Correction:** `I = P + N * T_SIDE`, and end the sides at `-(h - T_BACK)`. That gives 80.5 / 99.5 mm (A17). Add a test: no side vertex lies outside the outline.

### A30. HARMS. The bridge plate runs through the X-braces
- **Where:** `guitar.py` `bridge_plate`.
- **Wrong:** The plate's front corners are at x = +/-62, y = -273.4. There, each X leg covers x = 44.9 to 56.9. The plate passes right through both legs and out the other side: 184 mm2 of overlap on each. A beginner would cut the X-brace to make it fit, close to its most loaded point. At the rear it does the opposite, stopping 10.6 mm short of the leg.
- **Correction:** Make the ends parallel to the legs: front corners **+/-44 at y = -273.4**, rear corners **+/-88 at y = -311.4**. Bevel the ends if tucking them up to 2.5 mm under the leg.
- **Source:** Martin plates are trapezoids with ends cut to tuck into the braces: https://vintagemartin.com/bridgeplates.html ; the StewMac OM kit bevels the ends at 45 degrees (A1 link).

### A31. HARMS. The main brace ends stop short of the linings
- **Where:** `geometry.braces()`, the 8 mm and 9 mm insets.
- **Wrong:** The linings' inner face is 8.1 mm in from the outline. X-braces end 8.0 mm in; the transverse and ladder braces end 7.5-9.0 mm in. None is held by the rim, so the load at each end goes into a 2.9 mm top. The finger braces are the opposite: their outer ends are **1.4 mm** from the outline, inside the 2.1 mm side.
- **Correction:** End the X, transverse and ladder braces 3.0 mm in from the outline (0.9 mm clear of the side), 2.5 mm high, in notched linings. Finger braces: start on the X leg at (+/-48, cy - 36) and end at (+/-120, cy - 15), about 10 mm inside the outline. End height: `brace_height` gives 2.17 mm at an X end against the 2.5 mm in 6.1; use a floor of 2.5 mm.

### A32. HARMS. The CAD top and back are flat, but the procedure builds domes
- **Where:** `guitar.py` `plates()`, `brace_set()`, `bridge()`.
- **Wrong:** The dome is about 2.4 mm across the lower bout at 7.62 m. Without it the CAD cannot give the right neck angle, bridge underside, side profile or string height.
- **Correction:** Raise the top as a 7620 mm radius sphere and the back as 4570 mm, flattening the top under the fretboard extension to the neck angle. Curve the brace undersides, bridge plate and bridge base to match. Add that flattening to the procedure at the dry fit.

### A33. HARMS. The saddle slot is too shallow and the pin holes too large
- **Where:** `guitar.py` `bridge()`, `saddle`, `pin_*`.
- **Wrong:**
  - The slot is 3.0 mm deep in a 9.0 mm bridge (33%), with up to 3.4 mm of saddle above it. The saddle can lean and split the slot.
  - The holes are 6.2 mm in diameter; the pin shank is 5.0 mm at the seat. The pins would be loose.
  - At the two E pins only 2.8 mm of ebony is left behind the hole, along the grain line where bridges crack.
- **Correction:** Slot depth 5.0 mm (saddle bottom z = 4.0). Holes 4.8 mm, tapered to the pin; draw them 5.1 mm at the face. Widen the belly, `.42` to `.60`, which leaves about 5.3 mm behind the E pins.
- **Source:** builders quote slots of half to two thirds of the bridge height: https://luthiersforum.com/forum/viewtopic.php?p=729155

### A34. HARMS. The truss rod passes through solid parts
- **Where:** `guitar.py` `truss_rod`, `neck_block`, `geometry` upper transverse brace.
- **Wrong:** The rod runs to y = -66.2, z = -0.65 to -10.15. It goes through the top, the neck block (to y = -42) and the transverse brace (centre y = -52), and none of them has a slot. Notching the brace that deep leaves 8.75 of its 16 mm where it resists the neck.
- **Correction:** Shorten the rod from 420 to 392 mm so that it ends at y = -38, inside the neck block. Slot the top and neck block for it. Drill one 8 mm access hole through the transverse brace for the key and leave the wood above and below. Add to 9.1: "Check the key reaches the rod through the soundhole before closing the box."

## Minor

### A35. MINOR. Most times are not for "a practised hand builder"
- **Where:** page header; 4.3, 7.2, 8.1, 8.3, 9.1.
- **Wrong:** Many figures come from one repair shop's table that `craft.json` describes as **low skill with nearly all power tools**. Result: 2 hours to cut a soundhole and 5-12 hours to bend two sides. Experienced builders quote about 9-12 min a side on the pipe, and leaving the wood on the iron longer dries and scorches it.
- **Correction:** Header: "Times are for a careful first or second build." 4.3: 15-40 min. 7.2: 60-150 min for the pair including practice strips. Then recompute the totals with the operations added here.
- **Source:** https://www.mimf.com/phpbb/viewtopic.php?p=8710 . No timed source found for the soundhole; 15-40 min is my judgement.

### A36. MINOR. Runout cannot be seen on the end grain
- **Where:** 1.2.
- **Wrong:** End grain shows ring angle only. A loupe cannot measure 10 degrees either.
- **Correction:** "Read ring angle on the end grain with a bevel gauge. Read runout on a split edge offcut: the split should stay within 3 mm over 300 mm of the sawn face."

### A37. MINOR. Density is recorded before the wood has dried
- **Where:** 1.3 and 1.4.
- **Correction:** Swap them. Give the scale test a number: "weight change under 0.5% over 3 days". Include the neck, fretboard, bridge and brace stock.

### A38. MINOR. An ink line on the soundboard
- **Where:** 4.1, sumitsubo.
- **Wrong:** The ink soaks into spruce and shows under a clear finish.
- **Correction:** Use the sumitsubo only for rough stock. Mark plates with a sharp pencil and straightedge.

### A39. MINOR. The soundhole saw has nowhere to start, and tears out
- **Where:** 4.3.
- **Correction:** "Score both faces with a circle cutter on a 6 mm centre pin, cut halfway from each side, and finish with sandpaper on a drum. If you use the mawashibiki, drill a 6 mm start hole and stay 2 mm inside the line."

### A40. MINOR. The X lap is not under the bridge
- **Where:** 5.3 "a hinge under the bridge".
- **Wrong:** The crossing is at y = -229.2, 43 mm in front of the bridge's front edge.
- **Correction:** "A loose lap is a hinge between the soundhole and the bridge, where the top is pushed down hardest."

### A41. MINOR. The slot tolerance cannot be measured with the listed tools
- **Where:** 9.3, "within 0.1 mm".
- **Wrong:** Fret 20 is 442 mm from the nut. The caliper reaches about 150 mm, and only a saw and a radius block are listed. The tolerance is also tighter than needed: 0.2 mm is 0.6 cents at fret 1 and 1.7 cents at fret 20.
- **Correction:** "Within 0.2 mm, always measured from the nut, with a 600 mm steel rule and loupe, or a slotting template."
- **Source:** https://bearmeadow.com/build/methods/fretboard/html/fret-accuracy.html

### A42. MINOR. The fretboard edges are bent at fret 14
- **Where:** `guitar.py` `fb_w()`, `FB_END_W = 57.6`.
- **Wrong:** The board widens 0.032 mm per mm up to fret 14 and 0.018 after it.
- **Correction:** `FB_END_W = 58.9`, which is a straight line from 44.5 through 56.0.

### A43. MINOR. The saddle is bone, not wood
- **Where:** 12.4, "taking wood off the bottom of the saddle".
- **Correction:** "Slacken the strings, take the saddle out and sand its bottom flat on 120 grit. Mark a pencil line first and stop short of it."

### A44. MINOR, DANGER. Safety lines are missing on most hazardous operations
- **Where:** only 3.4, 7.2, 10.2 and 11.4 carry one.
- **Correction:**
  - 5.4-5.6: "Go-bars are springs. Wear eye protection; keep your face out of line."
  - 7.2: "Mains iron and wet wood: use a protected (GFCI/RCD) socket and dry hands."
  - 4.2, 8.6, 9.3: "Rosewood, ebony and shell dust: extraction and respirator."
  - 11.3, 12.4, 12.5: "Bone dust: respirator, or sand wet."
  - 9.1, 9.2: "Clamp the work. Both hands behind the chisel edge."
  - 9.5: "Cut fret ends fly. Eye protection."

### A45. MINOR. The fingernail test marks the guitar
- **Where:** 10.3.
- **Correction:** "Finish a scrap at the same time and test that."

### A46. MINOR. The A string almost touches the low E tuner post
- **Where:** `guitar.py` `TUNERS`.
- **Wrong:** The A string passes 4.94 mm from the E post centre. The E windings take 4.07 mm and the A string's radius 0.53 mm, which leaves 0.34 mm.
- **Correction:** Set the two E posts 2 mm further out (`hw - 12`) and check the clearance is at least 1.5 mm.

---

# (b) Legitimate differences between schools

These are choices, not errors. Say so in the text, so a beginner does not read them as rules.

- **B1. MINOR. Action targets (12.4).** 2.0-2.3 / 1.4-1.65 mm is Martin's sheet for the SC stage models: https://www.martinguitar.com/on/demandware.static/-/Library-Sites-MartinSharedLibrary/default/dwafd01159/SC-Service-Kit-2024.pdf . Older Martin figures are 2.4 mm bass / 1.6 mm treble, with maximums of 2.8 / 2.0 (https://umgf.com/martin-factory-action-2-3-t102639-s20.html). Correction: "First build: bass 2.2-2.8 mm, treble 1.5-2.0 mm."
- **B2. MINOR. Which side the tone bars start from.** The CAD runs them from the bass side down to the treble side. Extracts describe the treble leg as the usual start on Martins; others say either is used (https://www.luthiersforum.com/forum/viewtopic.php?p=690214). Correction: keep it if intended, but label it.
- **B3. MINOR. Neck rest of 480 h (9.4).** It rests on one forum post and is 20 of the 83 waiting days. Many builders allow 2-14 days. Correction: "at least 7 days, then straight within 0.1 mm over the fretboard length".
- **B4. MINOR. Relief 0.08-0.20 mm (12.2).** Martin is tight; StewMac allows 0.10-0.30 mm. Correction: "0.10-0.25 mm for a first build".
- **B5. MINOR. Locating the bridge "not from the body" (11.1).** StewMac's kit places the saddle centre 11 3/8 in (289 mm) from the neck end of the body, then checks from the nut. Correction: use both. The two should agree within 1 mm; if they do not, something moved.
- **No change needed:**
  - Dome radii (25/15 ft or 28/20 ft).
  - Closing the top before the back.
  - Waist first or bouts first.
  - Fretting before or after finishing.
  - Nut slots after action.
  - X angle of 98 degrees, inside the 90-100 range.
  - Scalloped or tapered braces.
  - Equal string centres rather than equal gaps.
  - A straight line of bridge pins.

---

# (c) My judgement

### C1. HARMS. Put the rosette in before final thicknessing
- **Where:** Stage 3 and 4.2.
- **Why:** 3.2 finishes the thickness, then 4.2 levels the rosette by scraping the show face, thinning the top around the hole after it was measured. The CAD inlay is only 0.6 mm deep, so it is easy to scrape through.
- **Correction:** Order: flatten the show face; cut the channel 1.5 mm deep; inlay; level after 24 h; **then** thin from the inside to the final figure; then cut the soundhole. Build logs found in search follow this order (for example https://woodfordinstruments.blogspot.com/2010/08/making-inlayed-rosette-part-1.html), but kits supply tops already at thickness, so it is not an absolute rule.

### C2. HARMS. The ladder layout wastes a brace and leaves the bridge unsupported
- **Where:** `geometry.braces('ladder')`.
- **Why:** "Below hole" (y = -213.2) and "above bridge" (-235.4) are only 22 mm apart. Then there is nothing for 130 mm, with the bridge in that gap. In my load case the bridge rotates 1.57 degrees, against 0.69 for the X.
- **Correction:** Replace the two bridge braces with three: `sy + 26` (h 13), `sy - 34` (h 15), `sy - 100` (h 13). That gives 1.29 degrees, and the belly drops from 1.60 to 1.12 mm. Offer it only with extra-light strings, and say it is a vintage layout that tends to belly.
- **Note:** builders quote about 2 degrees as normal for a responsive guitar, second-hand from Trevor Gore (https://www.luthiersforum.com/forum/viewtopic.php?p=712133). 1.57 before creep is not a failure, but there is little margin.

### C3. HARMS. Do not offer fan bracing under steel strings to a beginner
- **Where:** `geometry.braces('fan')` with the 714 N load.
- **Why:** General guides say fan bracing cannot take steel tension (https://guitarspace.org/?p=20296). Against that, Martin did sell fan-braced steel-string guitars from 1916 (`craft.json` bracing 14), and **my own load case does not show this layout failing**: 0.53 degrees, lower than the X. So this is caution, not proof. Two things are definite: five of the seven fans run straight through the shared bridge plate (about 1,140 mm2 of overlap), and no published steel-string plan was found that supports these sizes.
- **Correction:** Tie the fan pattern to nylon strings (about 370 N), or mark it experimental. Leave the bridge plate out of that pattern, or notch it.

### C4. MINOR. The tone bars float
- **Where:** `geometry.braces('x')`, tone bars 1 and 2.
- **Why:** Bar 1 starts at x = -22, about 46 mm from the nearest X leg, and its first few millimetres lie on top of the bridge plate (23 mm2 overlap). Bar 2 also touches neither leg. StewMac tucks the upper ends into 45 degree notches in the X (A1 link). In my load case, tying them to the leg does **not** make the top stiffer (0.76 against 0.69 degrees), so the reason is a sound joint and no overlap, not strength.
- **Correction:** Bar 1 from (100, sy - 35) to (-120, sy - 138); bar 2 from (150, sy - 79) to (-60, sy - 175). Both start on the inner face of the treble leg and clear the corrected bridge plate.

### C5. MINOR. The upper X arms are scalloped too
- **Where:** `brace_height()`, "scalloped".
- **Why:** The formula is the same at both ends, so the arms beside the soundhole are also cut to 8.5 mm. I would scallop only the lower legs and leave the upper arms full height with a plain taper, because they resist the neck. I found no source that settles it.
- **Correction:** Apply the scallop term only for t beyond the crossing (t = 0.42) on the X legs.

### C6. MINOR. Add a glue-up rehearsal and practice strips
- **Where:** 2.3, 5.4, 7.2, 8.4, 8.5, 11.2.
- **Correction:** Add "Dry-clamp everything first, with every clamp set out" to each glue step, and "Bend two scrap strips before the real sides" to 7.2.

### C7. MINOR. Final polishing can cut through wiped urushi
- **Where:** 10.4.
- **Why:** The project's data gives urushi as about a quarter of a normal coat, and Headway quotes about 0.05 mm. Three to five wiped coats leave very little to level.
- **Correction:** "Shellac: level lightly with 1000-2000 grit. Wiped urushi: do not level; polish only."

---

# Bridge, soundhole, X and fretboard: computed positions

| Check | Result | Verdict |
|---|---|---|
| Body edge to scale line at saddle | 287.4 mm | Right for 645.2 mm and a fret-14 joint |
| Soundhole centre / edges | 147.2 / 97.2 to 197.2 mm from body edge | Fine |
| Fretboard end to soundhole edge | 91.2 to 97.2: 6.0 mm clear | Fine. It covers 9 mm of the rosette ring, as usual |
| X crossing to soundhole edge | 32 mm (1.26 in) | Fine: between Martin's 1 and 1 7/8 in |
| X crossing to saddle line | 58 mm | Fine |
| X legs under the bridge | Centreline x = 49.7 at the front edge; leaves the wing at x = 76, y = -295 | Fine: the legs carry the wings |
| X arm to soundhole edge | 7.9 mm clear | Fine |
| Pin line (y = -300.9) on the plate (-273.4 to -311.4) | On the plate, 10.5 mm from its rear edge | Fine |
| Bridge plate to X legs | Overlap 184 mm2 each | **Fail, A30** |
| Tone bar 1 to bridge plate | Overlap 23 mm2 | **Fail, C4** |
| Brace ends to linings | Not supported | **Fail, A31** |
| Fret plane to bridge top | -1.45 mm | **Fail, A3** |

**Also sound:**
- Body 383 / 242 / 285 x 495 mm, 86-105 mm deep: OM size.
- X 7.9 x 15.5 mm, for light strings on this body.
- Nut 44.5 mm, 38.0 mm string spread at the nut, 54.0 at the saddle.
- Neck 21.0 mm thick at the first fret and 23.4 at the tenth, fretboard included.
- Fret positions. Light-set gauges and 714 N total (quoted for a 25.5 in scale, so about 708 N here).
- Carving the braces **before** closing the box, and gluing the bridge **after** finishing.

# Corrected order

1. Shop air, dry the wood, **then** weigh, tap and select.
2. Join top and back.
3. Flatten show face, inlay rosette, level it, thin from the inside, stiffness test, soundhole, outline.
4. Brace top in the 7.6 m dish: X, bridge plate, transverse, tone bars, finger braces, soundhole strips. Seam strip, then back braces, in the 4.6 m dish.
5. Carve top braces to the limits in A6. Carve back braces.
6. Mark sides as a pair, taper, bend, straight into the mould, 48 h.
7. Blocks, trim to 80.5 / 99.5, linings, sand in the dishes, notch linings.
8. Top on, back on, trim flush, end graft, purfling and binding.
9. Neck blank, rod, head shaped and drilled, tenon and mortise, rough angle on the bare neck.
10. Fretboard slotted and glued, neck carved, rest, true the board, fret.
11. Make the bridge. Bolt the neck up dry. Check angle and centreline. Locate the bridge, trace, mask.
12. Finish and cure.
13. Bolt up again, recheck the angle, fix the neck, glue the extension.
14. Fit and glue the bridge, wait 24 h, drill and ream pin holes.
15. Tuners, nut, saddle, strings, settle, calibrate.
