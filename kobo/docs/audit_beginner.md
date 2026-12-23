# Would a first-time builder finish a playable steel-string guitar from PROCESS.md alone?

**No.** Read literally, 20 of the 54 operations cannot be done from the text, 25 need a guess that matters, and 9 can be done and checked as written. Several steps that every guitar needs are missing. The largest is that no step joins the neck to the body.

Audited: `/home/user/digital-flow/kobo/docs/PROCESS.md`, all 12 stages, read as a beginner with basic hand-tool experience and nothing else to refer to. The stuck / guess / OK marks are one reader's judgment, not a test with real beginners. After the walk-through I checked whether the project already holds the missing figure, so the fix can be small. "In project" below means it exists in `data/craft.json`, `game/core/geometry.py` or `blender/guitar.py` but not in the procedure.

## 1. Gaps

### 1a. Steps that are missing altogether

| # | Where | Missing step | Consequence | Smallest fix |
|---|---|---|---|---|
| M1 | 9 to 10 | **Joining the neck to the body.** 9.1 cuts "the joint", 9.2 trims the heel, and stage 10 starts finishing. No step glues or bolts it. | No guitar | Add the operation. Choose one joint; bolt-on is what forum advice suggests for a first build (section 2). |
| M2 | before 4.1 | **The drawing.** No body outline, scale length, side view, neck angle, bridge height, brace layout or headstock. The document says "outline", "scale length" and "mould" as if you had them. | Stops at 4.1 | Export one full-size dimensioned plan. Outline, 645.2 mm scale, hole centre and brace coordinates are in project. See the caution under 1d. |
| M3 | 8.1 | Cutting the neck pocket in the neck block, and boring the body for bolts if used | Neck cannot be fitted to a closed box | Add at 8.1, before the box closes |
| M4 | 7.3 to 8.1 | Trimming the bent sides to length so they meet at the blocks | Gap or overlap at both ends; outline changes | Add the step and the half-perimeter (about 753 mm from the project outline) |
| M5 | 8.3 to 8.4 | Notching the linings for the brace ends. Only hinted at by "brace ends seated". | Top will not sit down on the rim, or the ends are left loose | Add the step with a depth (2.5 mm brace ends) |
| M6 | 8.5 to 8.6 | Trimming the 3-5 mm overhang of top and back flush | Binding channel cannot be cut to an even width | Add the step |
| M7 | before 11.2 | **Making or buying the bridge**: blank, saddle slot, pin holes. 11.2 glues a bridge nobody made. | Stops at 11.2 | Buy one, and state its thickness on the plan. The model has 152 x 34 x 9 mm. |
| M8 | 9 and 11.3 | Headstock shape and angle, tuner holes, nut slot, end-pin hole. No drill appears in any tool list. | Stops at 11.3 | Add operations and a drill to the tools |
| M9 | before 2.2 | Sharpening and setting plane irons and chisels. The words "sharpen" and "whetstone" never appear, yet nine operations use the kanna. | Tear-out, no light-tight joint, wasted top | Add a stage 0 with a pass test: a full-width shaving on scrap |
| M10 | stage 0 | Making or buying the jigs: mould, radius dish, go-bar deck, shooting board, deflection jig, damp cabinet. Each just appears. | Stuck at 2.2, 3.3, 5.2, 5.4, 7.3 and 10.2 | One page per jig, or a buy list |
| M11 | stage 0 | Materials list: wood sizes, glue, truss rod, fretwire, linings, binding, tuners, strings, abrasives | Wrong or missing parts found mid-build | Bill of materials with sizes and spares |
| M12 | everywhere | **What to do when a check fails.** Every operation says "move on when"; none says what to do if you can't. | Beginner carries the error forward or gives up | One line per check: rework, replace or stop |

### 1b. The 54 operations

**STUCK** = cannot be done without inventing a number, part or method. **GUESS** = can be tried, but something that matters is left open. **OK** = can be done and checked as written.

| Op | Status | Gap | Consequence | Smallest fix |
|---|---|---|---|---|
| **1 Wood** | | | | |
| 1.1 Shop air | GUESS | How to hold 45% is not said, nor how to check a hygrometer | Joints glued at an unknown moisture; cracks months later | Name a humidifier/dehumidifier and a salt-test check |
| 1.2 End grain | GUESS | "Runout" undefined; no picture | Weak or hard-to-plane top bought | One photo each: good, bad, runout |
| 1.3 Density and tap | GUESS | "Node" and "antinode" undefined. No accept figure, only "recorded" | Time spent, no decision made | Give a density range, or tell beginners to skip it |
| 1.4 Sticker | OK | "Sticker" undefined, but the weight check is objective | Small | Define the word |
| **2 Bookmatch** | | | | |
| 2.1 Open leaves | OK | None that matters | - | - |
| 2.2 Plane edges | GUESS | Shooting board and kanna set-up unexplained | Seam opens later, often in the first dry season | M9, plus a sketch of the board |
| 2.3 Glue seam | GUESS | Two glues are named, neither chosen. How to wedge a thin plate without buckling it is not shown. | Weak or stepped seam | Name one glue; draw the wedge set-up |
| 2.4 Back | GUESS | Centre-strip width, wood and grain direction missing | Cosmetic, or a weak joint | Three dimensions |
| **3 Thickness** | | | | |
| 3.1 Flatten face | GUESS | "Finely set" has no value; what to do about tear-out is not said. No straightedge in the tool list. | Torn top, or thinned below target while chasing it | Shaving thickness, plus scraper as fallback |
| 3.2 Top thickness | GUESS | 2.4-3.3 mm is a 27% range: about 2.6 times in stiffness by the document's own cube rule. "Only if stiff" cannot be judged by a first-timer. | **Too thin: top bellies or sinks under strings, about 9 weeks later.** Too thick: quiet guitar. | Give one number. `craft.json` already has 3.17 mm for a first build. |
| 3.3 Deflection | STUCK | "Compare with your own record of past tops". A first-timer has none. | No check on 3.2 | Drop it for beginners, or give a pass band from tested tops |
| 3.4 Back and sides | OK | Numbers and check given | A side planed thin in one spot cracks at 7.2 | Suggest buying sides at thickness |
| **4 Rosette, outline** | | | | |
| 4.1 Mark out | STUCK | **No outline, scale length, hole centre or compensation. The nut it measures from does not exist yet.** | Everything after inherits the error; bridge ends up in the wrong place | M2 |
| 4.2 Rosette | STUCK | Diameter, width and depth missing. How to cut a circular channel with a 6 mm chisel is not said. | Cut through the top, or a visible gap | Buy or make a circle cutter; give three dimensions |
| 4.3 Soundhole | GUESS | Diameter given; centre is not | Hole meets a brace or the fretboard end | M2 |
| 4.4 Outline | OK | Fine once a line exists | - | - |
| **5 Bracing** | | | | |
| 5.1 Brace stock | STUCK | No width, height, length or count | Under- or over-built top | Cut list. X braces 7.9 x 15.5 mm are in project. |
| 5.2 Radius | GUESS | Radius dish not explained. Which braces get which radius is only implied. | Flat or uneven dome | Dish source or a template |
| 5.3 X lap | STUCK | **X angle and crossing point missing.** Which leg is notched from which side is not said. | Weak spot under the bridge; seen after stringing | Brace plan. 98 degrees and coordinates are in project. |
| 5.4 Glue X | GUESS | Go-bar deck unexplained. "Or slightly drier" has no figure. | **Damp-glued braces: dome drops next winter** | Diagram; state a limit (`craft.json` has about 35%, low confidence) |
| 5.5 Plate, bars | STUCK | Size, position, grain and count of all of them missing | Bridge plate misses the pins; found at 11.3 | Brace plan |
| 5.6 Back braces | STUCK | Count, size and positions missing | Back flattens or cracks | Brace plan |
| **6 Voicing** | | | | |
| 6.1 Rough profile | GUESS | "Rough profile" has no shape. Only the 2.5 mm ends are given. | Over-carving cannot be undone | Side-view drawing with minimum heights |
| 6.2 Sand pattern | STUCK | Node positions, frequency, loudspeaker set-up and "ring mode" all undefined | Cannot start | Skip for a first build, or add a picture and about 250 Hz start point (low confidence) |
| 6.3 Shave and tap | GUESS | No target and no floor: "stop when each pass changes little" | **The one step where doing more is worse.** Weak top shows after stringing. | "First build: stop at the drawn profile" |
| **7 Sides** | | | | |
| 7.1 Mark bends | STUCK | Strip length and width, waist position and mould missing | Waist bent in the wrong place; side wasted | Template from the plan |
| 7.2 Bend | GUESS | No soak time, pressure, speed, or sign that the wood is ready or about to crack. No spare strip or practice piece. | Cracked side, or a hidden crack that opens later | Bend two scrap strips first; buy a spare; or buy bent sides |
| 7.3 Mould | STUCK | Mould never made. "No springback" is an all-or-nothing check. | Body shape drifts | M10; give an allowed gap in mm |
| **8 Box** | | | | |
| 8.1 Blocks | STUCK | Size, grain and curve missing. How the neck joint sits in the block is not said. | Weak or crooked neck joint | M2, M3 |
| 8.2 Dome the rim | GUESS | Two depths given. Which dish goes on which edge, and the original strip width, are not. | Body too shallow, or top forced down | Name the dish per face |
| 8.3 Linings | GUESS | "Side supports" undefined; lining size and flush height missing | Weak glue line around the rim | Drawing |
| 8.4 Glue top | GUESS | No centreline alignment to the blocks. No dry-run instruction. | **Top glued off-line: strings run off the neck at 11.3** | Locating pins and a timed dry run |
| 8.5 Glue back | GUESS | Does not say this is the last chance to fix anything inside | Loose braces sealed in | A stop-and-inspect list first |
| 8.6 Binding | STUCK | "Rout", but no router or cutter listed: only a 6 mm chisel, scraper and rope. Depth, height and how to bend binding missing. | Edge torn, or cut through into the lining | Channel size (2 x 6 mm in project), one named tool, or no binding on a first build |
| **9 Neck** | | | | |
| 9.1 Rough neck | STUCK | Blank size, joint type, rod type, slot depth, head angle missing | Rod slot too deep: back of neck cracks after carving | Buy a shaped neck, or full drawings |
| 9.2 Neck angle | STUCK | **Checks a straightedge on the "fret plane" against the "top of the bridge". The fretboard comes at 9.3, frets at 9.5, bridge at 11.2.** No angle or bridge height given. | The document says this one check decides the action, and it cannot be made here. Found at 12.4, about 9 weeks later, when only a neck reset fixes it. | Move after 9.3; use dummy bridge and fret-height shims; give the height at the bridge in mm |
| 9.3 Fretboard | STUCK | "The formula" is not given. No scale length, slot width or radius. No measuring tool listed, but 0.1 mm is required. | Notes out of tune in ways nothing later can fix | Print the 20 fret distances, or buy a slotted board |
| 9.4 Carve neck | STUCK | No thickness or width; no warning about the rod underneath | Carve into the rod slot | Section drawings at frets 1 and 10 |
| 9.5 Frets | GUESS | Fretwire size missing. Levelling and crowning need tools not listed. Method is in `craft.json`, not here. | Buzzing; loose frets | Tool names plus the five-line method |
| **10 Finish** | | | | |
| 10.1 Prepare | GUESS | Filler not named. The mask line depends on a bridge position not yet set. | Finish left under the bridge | Name products; mark position first |
| 10.2 Urushi | STUCK | **The step says use urushi; its own safety note says beginners should not.** No shellac or oil instruction follows. | Serious skin reaction, or no finish at all | Write the shellac step; move urushi to an appendix |
| 10.3 Return to 45% | GUESS | Only makes sense after urushi. "Slowly" has no rate. | A glued box taken to 65-85% RH then dried, after stage 1 said hold 45% "for the whole build" | Remove for shellac |
| 10.4 Polish | GUESS | "Level" with a tampo only; no abrasive or grit | Rub-through | Grit list |
| **11 Bridge** | | | | |
| 11.1 Locate bridge | STUCK | No scale length, and "setback" does not say from where. | Each 1 mm error along the strings moves the 12th fret about 2.7 cents; the stated limit is 2 | A single figure: nut to saddle, each side, plus a drawing |
| 11.2 Glue bridge | STUCK | Bridge does not exist (M7). How to reach a clamp through the hole is not said. | Bridge lifts under load | M7, plus a clamp drawing |
| 11.3 Fit parts | STUCK | Four jobs on one line. String spacing, hole sizes, nut blank, tuner drilling missing. | Strings too near the board edge | Split into four operations |
| 11.4 String up | GUESS | No string gauge, target notes or stages. The 714 N figure assumes a light set that is not named. | Heavier strings overload the top | "Light .012-.053", notes, three tension stages |
| **12 Set-up** | | | | |
| 12.1 Tune | OK | Room limit here is 45-55%, stage 1 says 40-50% | Small | One range |
| 12.2 Relief | GUESS | Which way to turn is not said, nor how to measure with those tools | Rod over-tightened | Direction, sketch, a limit on turns |
| 12.3 High frets | GUESS | "Level" with only a rocker, which finds but does not cut | Stuck, or frets over-filed | Same as 9.5 |
| 12.4 Action | OK | Clear number and 2:1 rule. No branch if the saddle runs out. | This is where 9.2 surfaces | "If saddle is under 3.6 mm: stop, neck angle" |
| 12.5 Nut slots | OK | Gives the two outer strings only | Small | Six values |
| 12.6 Intonation | OK | Direction given. No limit on how far the crown can move. | Small, unless 11.1 was wrong | State the limit |
| 12.7 Recheck | OK | No branch for failure | - | M12 |

Stage 12 is the best stage: five of its seven operations work as written, because each has a number, a tool and a direction.

### 1c. Mistakes that surface late

Waiting time is summed from the document.

| Mistake | Made at | First visible | Waiting in between | Recoverable by a beginner? |
|---|---|---|---|---|
| Neck angle | 9.2 | 12.4 | 63.5 days | Poorly. 0.5 mm at the bottom of the heel moves the fret plane about 1.7 mm at the bridge, more than Martin's whole 3.6-5.1 mm saddle range. |
| Top too thin, or braces over-carved | 3.2, 6.3 | 11.4, or months later | 66.5 days or more | No |
| Bad X lap | 5.3 | 11.4 | 65.5 days | No |
| Braces glued too damp | 5.4 | Next dry season | Months | No |
| Top glued off-centre | 8.4 | 11.3 | Weeks | No |
| Wrong scale or hole position | 4.1 | 12.6 | 73.5 days | No |
| Fret slot errors | 9.3 | 12.6 | 63.5 days | Only by replacing the board |
| Bridge misplaced | 11.1 | 12.6 | 8 days | Partly, within the saddle's width |

The heel and cents figures are my arithmetic from the project geometry (86 mm body depth at the neck, 287.4 mm from neck joint to saddle, 645.2 mm scale).

### 1d. Problems across the whole document

- **Tool names.** Kanna, nomi, ryoba, dozuki, mawashibiki, sashigane, sumitsubo, kiridashi, hake and tampo are never translated. A beginner with Western tools cannot shop from this list. A one-line glossary fixes it.
- **Times.** 94-132 hours is stated for a practised builder. No beginner time is given.
- **Sourcing.** The document says its figures come from search extracts, not opened pages. That is honest, and it means nobody has checked them yet.
- **Caution on exporting the plan.** The outline is described in code as "an original small-body outline". I found no record that a guitar has been built from it. The modelled top is flat, while the procedure calls for a 7.6 m dome, about 2.4 mm of rise across the lower bout. The side view, and so the neck angle, cannot be trusted until that is reconciled.
- **The workshop itself.** At the time of this audit the repository holds the shape, wood and plate-vibration code plus Blender models. There is no walk-around workshop to train in yet, so this verdict concerns the procedure and the plan for the tool.

## 2. Evidence

**Limit:** page fetching was blocked in this session (`app.aws.org`, `pmc.ncbi.nlm.nih.gov` and `www.marcadams.com` were refused, so I stopped trying others). Everything below was read as search extracts, not full pages. Open the links before quoting them.

### Completion and success rates

- **First-time guitar build completion rate: not found.** Neither forums, kit sellers nor schools turned up a figure.
- **Share of first guitars that are playable: not found.**
- Only anecdotes exist. A forum builder says people underestimate the project, bog down and never complete their guitar; it appeared among the results for https://luthiersforum.com/forum/viewtopic.php?t=47028 and I could not confirm the exact post. A 2009 Woodcraft class kit sat unfinished for years: https://acousticguitarcabin.boards.net/thread/863/woodcraft-guitar-kit-build-repair
- One hobbyist reports four guitars lost to a top crack, warped sides, dehydration and a drop: https://www.acousticguitarforum.com/forums/showthread.php?t=529891
- Weak proxy only: across online courses, median completion was 12.6% (range 0.7-52.1%), lower for longer courses. That measures unsupervised study, not craft: https://oro.open.ac.uk/43566

### Common first-build failures

No source ranks these by frequency. Each is documented by example.

| Failure | Evidence | Link |
|---|---|---|
| Neck angle | First-time OM builder: strings hit the high frets; neck over-set. Cause and fix took a full forum diagnosis. | http://www.luthiersforum.com/forum/viewtopic.php?t=50114 |
| Neck angle, truss rod | Builder's guitars 2 and 3 had slightly too little angle; others had the rod crack through the back of the neck | https://www.mimf.com/phpbb/viewtopic.php?t=161 |
| Humidity cracks | Minnesota builder: guitars made in summer cracked badly in winter, tops and backs | https://www.mimf.com/phpbb/viewtopic.php?t=161 |
| Cracked sides | Repeated threads; blamed mostly on wood not hot enough. Advice: practise on scrap. | https://umgf.com/help-bending-wood-t184282.html ; https://www.luthiersforum.com/forum/viewtopic.php?p=629815 |
| Intonation | First acoustic: strings 4-6 sharp at the 12th fret after the bridge was glued; another first builder misread the bridge measurement | https://www.luthiersforum.com/forum/viewtopic.php?p=680349 ; https://www.mimf.com/phpbb/viewtopic.php?p=50771 |
| No full-size plan | One builder calls it the biggest mistake of their career, made on their first scratch build | https://www.luthiersforum.com/forum/viewtopic.php?p=479765 |
| Top collapse on first builds | **No first-build case found.** General advice only: a thin top needs taller braces. | https://luthiersforum.com/forum/viewtopic.php?p=670264 |

### How courses and kits get beginners through

| Route | Length | What is done for the student | Link |
|---|---|---|---|
| Marc Adams / Ressler | 7 days | Instructor-led; listing says everyone leaves with a strung, playable guitar. Prepared parts not stated. | https://www.marcadams.com/workshop/make-acoustic-guitar-john-ressler/ |
| Cumpiano, one-to-one | 2 weeks | Dimensioned plates and partly shaped parts. One student's neck blank, truss rod and side bending were done before arrival. Cumpiano still warns two weeks may not be realistic for everyone. | https://www.cumpiano.com/learn-from-william ; https://www.cumpiano.com/driscoll |
| North House | 9 days | "Prepared wood"; all materials and parts supplied | https://northhouse.org/course-session/build-your-own-guitar-1-14-2017 |
| Phoenix Guitar Co. | about 15 Saturdays | Tops pre-glued; two instructors; students bend sides on a machine | https://www.premierguitar.com/gear/weekend-warrior-luthiery-part-1 |
| West Dean | 9 days | Says one course is typically **not** enough to finish; some need more than two | https://www.westdean.ac.uk/short-courses/smi37704-musical-instrument-making-classical-or-steel-strung-acoustic-guitars |
| Merton College | 30 weeks, 1 day a week | No experience needed | https://www.merton.ac.uk/merton-college/musical-instrument-making-and-repair/guitar-making-and-design-beginner |
| Totnes | 12 weeks full-time | Up to five students; open to beginners (directory listing) | https://www.mapquest.com/gb/england/viking-nu-798425370 |
| StewMac dreadnought kit | 60-80 h quoted for kits by Woodcraft | Bent sides, carved neck, slotted board, soundhole and rosette channel cut, bracing pattern, full-size blueprint, body forms, 36-page book, DVD | https://www.stewmac.com/kits-and-projects/instrument-kits/acoustic-guitar-kits/stewmac-dreadnought-acoustic-guitar-kit/ ; https://www.woodcraft.com/blogs/luthiery/a-guitar-from-a-kit-the-perfect-start |

Even with those parts made, reviewers rate the Martin kit "Difficult": https://guitarworld.com/features/best-diy-guitar-kits. Forum advice is to choose a bolt-on neck first: https://luthiersforum.com/forum/viewtopic.php?p=657258. Cumpiano's newsletter reportedly tells beginners to buy sides already thicknessed and practise on cheaper wood (old.cumpiano.com; exact issue not confirmed).

**Pattern:** the kit, and the courses that describe their preparation, take away several of the operations this audit marks STUCK. The courses also put an expert in the room. PROCESS.md does neither.

### Does simulator training transfer to hand skill?

| Finding | Link |
|---|---|
| **Yes, with a purpose-built simulator.** Surgery: 16 residents; VR-trained made 1.19 errors per case against 7.38, and dissected 29% faster. | https://pubmed.ncbi.nlm.nih.gov/12368674/ |
| **As a supplement.** Cochrane: 8 trials, 109 trainees; faster and better operating with VR added; effect on patients unknown. | https://www.cochrane.org/CD006575 |
| **When trained to a set pass level.** Review found skills carry over to real procedures when a proficiency level is required. | https://digital.library.adelaide.edu.au/dspace/handle/2440/90789 |
| **Mixed with real practice.** Welding, 22 people: half VR, half real training did better than traditional training across four weld types (as reported in an extract). | https://app.aws.org/wj/supplement/wj201107_s136.pdf |
| **Not alone for hard tasks.** Welding: fully virtual matched mixed training on easy and medium welds; at the hardest level VR alone was no longer enough. | https://dr.lib.iastate.edu/entities/publication/2ad3d45a-8a52-4a13-8dd4-f74aaf97f1d2 |
| **Touch matters.** Bone drilling: with force feedback, overshoot 7.6 mm; without it, 13.6 mm. | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9661648/ |
| **Screen games can teach what to do.** Residents with one hour on a game handled equipment faults better in surgery. The exact trial link was not confirmed; it appeared in results with https://link.springer.com/doi/10.1007/s00464-017-5456-6 | see left |
| **Transfer of complex skills from virtual to real is still an open question** in a 2019 review. | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6798491/ |
| **Hand-tool trades:** a Purdue thesis reports VR trainees were faster with fewer mistakes. I could not confirm whether the test used real tools. | https://hammer.purdue.edu/articles/thesis/Applied_Virtual_Reality_Training_for_Scalable_Skill_Acquisition_in_Hand_Tool_Focused_Trades/22677583 |
| **Woodworking or guitar making, simulator to real wood: not found.** | - |

The positive results come from simulators whose controls copy the real tool, usually alongside real practice. A first-person workshop on mouse and keyboard has neither, so it cannot claim them.

## 3. Verdict

**Relying on this procedure alone, a first-time builder would not finish a playable steel-string guitar.** They would stop for good at 4.1 without a drawing. Given a drawing, the next hard stops are the neck angle (9.2), the unattached neck and the missing bridge.

**What the tool can make a beginner succeed at** (once the errors are fixed; my judgment, supported by the evidence that simulation teaches sequence and decisions):

- Knowing the order of work, and why each wait matters.
- Holding humidity steady and refusing to glue when it is wrong.
- Reading a measurement and deciding pass or fail.
- Seeing what a bad decision does weeks later, at no cost. This is the simulator's real strength, because section 1c is exactly what a beginner cannot learn on one guitar.
- Final set-up: stage 12 nearly works today.

**What it cannot do:**

- Teach the hands: a sharp iron, a light-tight edge, the give of a side about to crack, a heel trimmed by tenths of a millimetre. No evidence was found that a screen simulator teaches these.
- See the user's real workpiece. It cannot tell them their own joint is bad.
- Promise a success rate. None has been published, for this or any other method.

**Minimum additions that would change the verdict, in order:**

1. **A full-size dimensioned plan** of one design, with side view, dome, neck angle and bridge height. A luthier should build from it once before a beginner does.
2. **Fix the procedure:** add M1-M12, move the neck-angle check after the fretboard, replace urushi with shellac, use one humidity range.
3. **A beginner route with bought parts:** bent sides plus a spare, slotted board, shaped bolt-on neck with rod, finished bridge, ready mould. This removes or shrinks 7.1-7.3, 9.1, 9.3, 9.4 and 11.2.
4. **Practice gates on scrap** with a pass mark before each step that cannot be undone: plane set-up, X lap, bending, binding, fretting.
5. **Three stops for a human to check the real work:** before the back goes on, before the neck is fixed, before full string tension. A luthier in person is best; photos and measurements sent to one are the minimum.
6. **A test with real first-timers.** Give three to five of them the revised version and record where they stop. Until then "a beginner can build a guitar with this" is a hope, not a finding.

With 1-5 in place, finishing a playable guitar becomes a reasonable expectation, because the result would resemble a good kit with a checked plan. That is a judgment, not a measured rate. With 1 and 2 only, building from raw wood alone, the neck angle, the sides and the top stay likely places to fail, and I would not tell a beginner to rely on it.
