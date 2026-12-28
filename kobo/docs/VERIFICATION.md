# What has been checked, and what has not

Every number here is computed. **Nothing has been measured on a real guitar, and no human luthier or engineer has signed any of it off.** The reviews in `docs/audit_*.md` were done by AI reviewers.

## 1. The fast solver in the game against full 3D finite elements

The game finds the notes of the board with a fast plate model. The check uses solid 10-node tetrahedra (`fea/modal.py`), Sitka spruce, 2.9 mm, edges free. Notes in Hz.

| Bracing | Method | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | Average gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No braces | 3D | 28 | 40 | 60 | 82 | 90 | 100 | 140 | 176 | 180 | |
| | Game | 29 | 40 | 63 | 84 | 92 | 100 | 147 | 183 | 183 | 2.4% |
| Ladder | 3D | 46 | 54 | 110 | 161 | 228 | 234 | 308 | 316 | 410 | |
| | Game | 45 | 56 | 109 | 165 | 217 | 236 | 321 | 324 | 408 | 2.4% |
| X | 3D | 78 | 137 | 167 | 184 | 258 | 299 | 334 | 371 | 419 | |
| | Game | 78 | 142 | 173 | 190 | 279 | 315 | 364 | 394 | 463 | 5.5% |
| Fan | 3D | 44 | 64 | 75 | 110 | 137 | 180 | 240 | 256 | 289 | |
| | Game | 42 | 66 | 79 | 112 | 140 | 183 | 268 | 270 | 308 | 4.4% |

The four lowest notes, which carry the voicing decisions, agree within 4%, except one fan note at 6%. Higher notes drift up to 11% high once braces are on, probably because the fast model treats the brace joints as perfectly stiff.

Two mistakes were found and fixed on the way: the first 3D runs missed notes on the free board, and the first X joint gave the whole overlap to one brace.

## 2. String load

Pull of a light .012-.053 set, 714 N, at a saddle 13.2 mm above the top, edges glued down. Safety factor = published short-term strength / computed stress (99.5th percentile, to stay clear of mathematical corner spikes). Braces are Sitka in every row.

| Top | Bracing | mm | Bridge tilt | Belly | Top, pull | Top, squeeze | Braces, bending | Braces, worst pull across the grain |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Engelmann spruce | X | 2.9 | 0.63° | 0.56 mm | 5.1 MPa (×12.6) | 3.6 MPa (×8.6) | 8.9 MPa (×7.9) | 2.0 MPa (×1.3) |
| Ezo / Yezo spruce | X | 2.9 | 0.72° | 0.65 mm | 5.5 MPa (×12.5) | 3.8 MPa (×8.9) | 10.2 MPa (×6.9) | 2.3 MPa (×1.1) |
| Hinoki (Japanese cypress) | X | 2.9 | 0.75° | 0.68 mm | 5.4 MPa (×13.8) | 3.7 MPa (×10.5) | 10.4 MPa (×6.8) | 2.4 MPa (×1.1) |
| Honduran mahogany | X | 2.9 | 0.62° | 0.56 mm | 5.2 MPa (×15.2) | 3.6 MPa (×13.0) | 9.1 MPa (×7.7) | 2.1 MPa (×1.2) |
| Koa | X | 2.9 | 0.61° | 0.56 mm | 5.2 MPa (×16.6) | 3.6 MPa (×13.5) | 9.1 MPa (×7.8) | 2.1 MPa (×1.3) |
| European / Norway spruce | X | 2.9 | 0.71° | 0.64 mm | 5.5 MPa (×11.4) | 3.8 MPa (×9.2) | 10.1 MPa (×7.0) | 2.3 MPa (×1.1) |
| Paulownia (kiri) | X | 2.9 | 0.89° | 0.84 mm | 3.8 MPa (×9.8) | 2.5 MPa (×8.1) | 11.5 MPa (×6.1) | 2.6 MPa (×1.0) |
| Adirondack / red spruce | X | 2.9 | 0.68° | 0.61 mm | 5.8 MPa (×12.8) | 4.0 MPa (×9.5) | 9.8 MPa (×7.2) | 2.2 MPa (×1.2) |
| Sapele | X | 2.9 | 0.56° | 0.51 mm | 5.6 MPa (×18.9) | 3.9 MPa (×14.5) | 8.6 MPa (×8.2) | 2.0 MPa (×1.3) |
| Sitka spruce | X | 2.4 | 0.82° | 0.75 mm | 6.3 MPa (×11.1) | 4.5 MPa (×8.7) | 8.0 MPa (×8.8) | 2.3 MPa (×1.1) |
| Sitka spruce | X | 2.9 | 0.67° | 0.60 mm | 5.8 MPa (×12.1) | 4.1 MPa (×9.5) | 9.7 MPa (×7.2) | 2.2 MPa (×1.2) |
| Sitka spruce (finer mesh) | X | 2.9 | 0.68° | 0.62 mm | 5.7 MPa (×12.4) | 4.1 MPa (×9.4) | 6.3 MPa (×11.2) | 1.9 MPa (×1.3) |
| Sitka spruce | X | 3.3 | 0.58° | 0.51 mm | 5.3 MPa (×13.3) | 3.7 MPa (×10.3) | 9.1 MPa (×7.8) | 2.1 MPa (×1.3) |
| Western red cedar | X | 2.9 | 0.75° | 0.68 mm | 5.0 MPa (×10.4) | 3.4 MPa (×9.2) | 10.3 MPa (×6.8) | 2.4 MPa (×1.1) |
| Sitka spruce | Fan | 2.9 | 0.52° | 0.45 mm | 4.8 MPa (×14.7) | 3.0 MPa (×12.7) | 4.8 MPa (×14.7) | 0.7 MPa (×3.9) |
| Sitka spruce | Ladder | 2.9 | 1.12° | 0.74 mm | 7.5 MPa (×9.3) | 6.6 MPa (×5.9) | 5.1 MPa (×13.8) | 0.7 MPa (×3.9) |

**What this says.** The top itself is far from breaking. Two things limit an X-braced top:

- **The X joint.** Wood there is pulled across the grain to roughly 1.9–2.4 MPa, against about 2.6 MPa for Sitka. The stress sits at a sharp inside corner, so no mesh gives one true value, but the margin is thin on every mesh tried. It is the spot where builders commonly glue a cap or a cloth patch. Our procedure had left that step out; this check is why it is now there.
- **Bridge tilt.** It passes 0.8° at 2.4 mm in Sitka. Of the two, tilt is the one that shows up long before anything breaks.

**Held for years, it gets worse.** The Wood Handbook (chapter 5) says wood under constant bending load for 10 years may carry only 60% of its short-test strength, or less. Most of that data is for bending. If the same rule holds across the grain, Sitka drops to about 1.6 MPa, below what the open X joint carries here. **So treat the patch as required, not optional.** We have not modelled the patched joint. The stress also sits at one small corner and wood relaxes, which this model does not show, so real joints may do better.

**What it leaves out.** Slow sag under load, glue-line faults, humidity swings on top of string load, runout, knots, and spread between boards of one species, which is large.

## 3. Bending a side

A strip is modelled as 121 stations by 12 layers, with heat, moisture, softening, set and cracking. Forty automatic checks pass (`sim/tests/test_bend.cpp`).

| Behaviour | Model | Published range |
|---|---|---|
| Cold strip cracks at | radius 78–101 mm, 1.0–1.35% stretch | 0.75–1% stretch, radius 35–45 times thickness |
| Hot, damp strip cracks at | radius 48–64 mm, 1.6–2.2% stretch | 1–2% stretch (Wood Handbook, chapter 19) |
| 25 N on cold wood | springs straight back | expected |
| 25 N on hot wood | keeps about 60% of the curve | no published figure found |
| Scorch, standing still | 145 s at 185 °C, 54 s at 205 °C, 12 s at 250 °C | no published figure found |

Scorch time, relaxation time, heat transfer from the iron and drying set are **our estimates**. They are marked ESTIMATE in `sim/include/kobo/Bend.h`. Bend a few scraps on a real iron and we can fit them.

## 4. Closing the box

The rim is 240 springs on a radius dish, the glue line is a strip of plate on a bed that can push but not pull, and the closed body is the top, the back and the air in the soundhole moving together (`sim/include/kobo/Body.h`, tests in `test_body.cpp`).

| Check | Model | Compared with |
|---|---|---|
| Point load on a glued edge | 3.36 µm | 3.31 µm, Hetényi's textbook formula |
| Rosewood back, lowest four notes, edge held | 135, 209, 242, 362 Hz | 140, 203, 245, 343 Hz, 3D elements |
| Arched back, edge half held | 174 Hz | 139 Hz free to spread, 186 Hz fully held, 3D elements |
| Air note of the closed box | 96 Hz | no measured figure we could confirm |

How bumpy a hand-trimmed edge is, how fast the dish cuts, clamp force, how long the glue stays open and how firmly the rim holds an arched back are **our estimates**. The air note is what the physics predicts; we have not compared it with a real guitar.

With the back free to move, the closed box has several peaks between 160 and 270 Hz and the back carries more than half the motion in each. That is why the bench reports the top's own note with the back held still: 236 Hz bare, 214 Hz with the bridge on. How strongly a real back joins in is uncertain, so trust the direction of a change more than the number.

## 5. The neck and frets

Fret slots, heel, carved section, hammering, levelling, bow under string pull, tuning and buzz are in `sim/include/kobo/Neck.h`, tests in `test_neck.cpp`.

| Check | Model | By hand |
|---|---|---|
| Stiffness of a square neck | 688 N m² | 688 N m² |
| Bow under 714 N | 0.21 mm | 0.22 mm, constant-moment formula |
| Setback of the saddle, first and sixth string | 2.4 and 5.9 mm | inside the drawn saddle slot, 1.2 to 4.4 and 3.6 to 6.8 mm |
| Worst note up to fret 14 on six good necks | 1.1 to 1.5 cents | stage 12 asks for 2 cents at fret 12 |
| Slot 0.2 mm out of place | 0.6 cents at fret 1, 1.7 at fret 20 | rises toward the body, as it should |

Truss rod strength, how far a hammer blow drives the wire, saw wander, the cores of the wound strings and how firmly a string is held at its ends are **our estimates**. The bench strings the guitar early so you can hear the neck. A real shop does that only after the finish.

An independent AI luthier review of both benches found ten faults on 24 December 2026, among them slots too shallow for a rounded board, missing brace pockets and no warning on the truss rod. All ten are fixed, and most now have a test. It was not a human luthier.

## 6. Cutting the wood

Splitting, resawing, shooting and pressing the seam, the outline, the soundhole and the pair of sides are in `sim/include/kobo/Cut.h`, tests in `test_cut.cpp`. The method, with its sources, is in `docs/CUTTING.md`.

| Behaviour | Model | Compare with |
|---|---|---|
| Work to split spruce along a ray | 176 J/m² | from the Wood Handbook's toughness for red spruce. It lists none for Sitka |
| Bending strength when fibres slope 1 in 25, 1 in 10 | 96%, 81% | Wood Handbook table 5-12, used directly |
| Stiffness across the top, rings 10° off upright | 60% | standard formula with Wood Handbook ratios |
| Saw path, board turned at each corner | drifts about 0.5 mm | no published figure found |
| Same, sawn from one side only | drifts 4 mm or more | the reason hand sawyers turn the board |
| Stroke left across a 210 mm board | about 90 mm | geometry of a 300 mm blade. So about 1,500 strokes for a top, not the 600 first given |
| Squeeze from a 6 mm strip under the seam | 0.21 MPa, a rough guess | thin-line formula, less half for tacks that lean. With leaves 4.5 mm thick and perfectly upright tacks, geometry gives none. The cited source uses 6 mm and tells you to test it dry, so the guide does too |
| Straight side taper, 84 to 104 mm | 4.5 mm too shallow near the waist | geometry. A builder on the Luthiers Forum says the same in words |

Mallet energy, saw speed, how far a hidden saw drifts, how far fibres lift and how deep one turn of the cutter goes are **our estimates**, marked ESTIMATE in the code. The earlier procedure told you to taper the sides in a straight line. That was wrong for a domed back, and it is fixed.

An AI reviewer in the role of a luthier then checked the guide against its sources and raised 15 points. We checked them and changed the text for all of them. The ones that would have cost someone wood or skin: the second row of tacks goes in while the seam is raised, not before; boards are dried before they are planed to 12 mm; the free hand stays away from both edges of a double-edged saw; side lengths start at a pencilled neck line, not at the end of the wood; and the sides now carry 5 mm to spare instead of 2 mm. **No working luthier has checked it yet.** Three pages it wanted to re-read refused to open, so the plane-stroke advice, the 3 to 4 mm rough sides and the trim to the dish rest on our earlier reading alone.

We found no page that describes how guitar plates were traditionally resawn by hand in Japan or Spain, how to hold a top while sawing its outline, or cutting the soundhole from both faces. The guide says so where it matters.

## 7. The finish and the setup

The bridge, shellac, glue joint, stringing and setup are in `sim/include/kobo/Setup.h`, tests in `test_setup.cpp`. The method, with its sources, is in `docs/SETUP.md`.

| Behaviour | Model | Compare with |
|---|---|---|
| Pull of the strings, sixth to first | 111, 129, 133, 134, 104, 104 N | [D'Addario's chart](https://www.daddario.com/products/ej16-phosphor-bronze-acoustic-guitar-strings-light-12-53) for this set, opened. The two plain strings are worked out from the steel and land on it |
| Steel stress in the first string at pitch | 1420 MPa | by hand: density × (2 × length × pitch)² |
| Flat bridge on a 7.6 m dome | 0.38 mm off at the tips | by hand: 76² / (2 × 7620) |
| One millimetre of bridge | 2.7 cents at fret 12 | by hand: 1200 × log2(1 + 1/645) |
| Bone off the saddle | half of it arrives at fret 12 | geometry, and the usual 2 to 1 rule |
| Eight sessions of shellac | 53 thousandths of a millimetre, 7.8 g | builders report 0.05 to 0.08 mm. Laying it on is our estimate |
| Glued bridge, clean and fitted | holds 3.7 times the strings today, 2.2 for years | the Wood Handbook's 60% for ten years is used. The strength of the joint itself is our estimate |
| Glued on full shellac | comes off | a builder on the Luthiers Forum lost two bridges to a film too thin to see |
| Tuned once through from a tone low, then again | the sixth string ends 24 cents flat, then 1 | we found no published figure |
| A quarter turn of the truss rod | 0.06 mm less bow | one [guide](https://guitarstringlab.com/posts/beginners-step-by-step-guide-to-adjusting-truss-rod-neck-relief/) says "a few thousandths of an inch". We found no measurement |

How fast sandpaper and files cut, how the pad lays and tears the film, how fast shellac hardens, how much strings and wood settle in the first week, and how far the bridge tips under load are **our estimates**. The bench polishes the top only. An AI reviewer in the role of a luthier raised 18 points on 25 December 2026, and all 18 are answered in the text or the physics. The worst: the first draft never said when the neck goes on or how the pin holes are made, sanded the top after the bridge was fitted to it, and named a hard block that would cut through the film. The guide now marks 16 real steps that the bench does for you. The review also found the truss rod too weak and a bridge tolerance that allowed string 6 to run out of saddle. Eleven of the guide's sources would only open as search snippets, and the guide labels each one. **No working luthier has checked it.**

## 8. The wood figures

On 24 December 2026 we opened the sources and compared them figure by figure:

- **Density, stiffness, hardness, shrinkage:** 17 of 19 woods match [The Wood Database](https://www.wood-database.com/). Ezo spruce and hinoki have no page there and stay unconfirmed.
- **Strength:** 52 values matched the USDA [Wood Handbook](https://research.fs.usda.gov/treesearch/62200) (FPL-GTR-282) or The Wood Database, 3 were corrected and 1 gap was filled (red spruce splits at 2.4 MPa across the grain). 14 values still rest on search extracts, and 25 of 95 have no published figure we could find, so they are left empty.
- **Bending:** the handbook says steamed wood "can be stretched only 1% to 2%". Our hot strips crack at 1.6–2.2%.
- **Setup targets:** a Martin [service sheet](https://www.martinguitar.com/on/demandware.static/-/Library-Sites-MartinSharedLibrary/default/dwafd01159/SC-Service-Kit-2024.pdf) confirms relief, action and saddle height. It is written for their SC series.

Boards of one species vary a lot, so even a confirmed average is only a starting point. Weigh and flex your own board.

## 9. Would a beginner succeed?

With the first procedure, **no**: 20 of its 54 steps could not be done as written. The rewritten one (`docs/PROCESS.md`, 74 steps) fixes each of those, but nobody has built a guitar from it. The honest test is a person at a bench, with a luthier checking at the three points the procedure names.

## 10. The game controller

A simulated controller operated all 32 tools on the five older benches, and each one changed the work or its reading as it should. It also covered PlayStation button names, a controller with unusual button numbering, a browser that blocks controllers, and handing over to the mouse and back. **No physical controller has been tried.** Shaking and the D-pad depend on the browser and the controller; "Teach it my buttons" on the controller page fixes odd numbering.

## 11. The Windows program

`app/test/windows_test.py` installs the finished setup on a Windows machine at GitHub and uses it with a virtual controller that is plugged in at the driver, so Windows treats it as a real device. It checks that setup needs no administrator, that the workshop fills the screen, that Windows and the program see the controller, that the controller chooses from the menu and planes a top, that shaking reaches the controller, that each stroke is on disk, that the screen stays awake, that the controller rests while another window is in front, that it notices a controller going to sleep, that a guitar file opens by double-click, that closing saves, and that uninstalling leaves the guitars.

Not covered:

- **Any physical controller, and the Bluetooth link itself.** The virtual one was a PlayStation 4 pad over a virtual cable. An Xbox pad could not be tried there: that server edition of Windows lacks the Xbox driver that desktop Windows has.
- **A graphics card.** The test machines have none and draw only 2 to 9 pictures a second at the lightest setting. When a picture takes longer than a quick press, the press can be missed, so the test measures the pace before each press and holds the button longer there. The close views of the new benches are the slowest: about 3 pictures a second on those machines. With a graphics card this should not happen, but we have not measured one.
- **Desktop Windows 10 and 11.** The machine runs Windows Server. Fetching WebView2 when it is missing has not been tried either, because it was already there.
- **A signature.** The program is not signed, so Windows warns before the first run.

## 12. The picture

Sixteen drawing techniques make the wood, metal, light and air look real (`web/picture.js`, `web/water.js`; in the workshop: timeline, *How the picture is made*). The first twelve are the list in [this video's description](https://www.youtube.com/shorts/QrL8yWt7HMM); weathering, clear coat, depth of field and colour grading are our own. **They change only the drawing.** Switching each one off and on again brought back the identical picture, and thickness, weight and stiffness stayed the same.

- They are drawn to look right, not measured. Fibres, tarnish and worn handles come from calculated noise, not from photographs of a species. Study real wood for its look.
- The bright lines beside the glass of water are calculated from the bending of light in water (1.331 to 1.343 from red to violet). The thin glass wall is left out.
- The film curve works on brightness only, so wood keeps its hue.
- With the thickness colours on, the shimmer and the fibres are turned down, so the colours can be read.
- **Speed on a graphics card has not been measured.** We had only software drawing, at about 1.5 pictures a second with everything on. There the workshop left techniques out by itself, as it should.

## 13. The seven hand benches

Sharpening, rosette, braces, rim, binding, neck blank, and bridge with bone and tuners. Each has its own core with its own tests (`sim/tests/test_<bench>.cpp`), and `test_handover.cpp` holds what they pass to the older benches (`docs/stations/HANDOVER.md`). Five AI reviewers who had not built them then went over all seven, each with one question. **No working luthier, sharpener or engineer has.**

What the reviews changed:

- **The luthier** found every single job well taught, and the guitar impossible to finish: the neck joint fell between the benches. The rod key ran into a brace, the blocks were cut to finished height and could not meet the domed plates, no step opened the body for tenon and rod, the dowel was drilled into the steel of the rod, and the tenon was measured from nowhere. All of it is now in the steps. We checked the sums ourselves: the rod ends 31 mm inside the body, a flat block would stand 1.2 and 1.9 mm short of the domes at the neck, and the top stands 0.6 mm above the line of the neck where the fretboard ends.
- **The physics** reviewer recalculated the main laws independently and found them right, with ten faults at the edges: glue that held without a clamp, a chisel that could never be sharpened again, a cracked iron handed on as sharp, the taper of the back left out of the slope of its edge. Each is fixed and has its own test.
- **The source** checker took the 221 claims marked as sourced: 127 confirmed by opening the page, 42 more in a search extract, 9 only partly on the page, 5 contradicted, 38 not to be reached from here. The contradicted ones are corrected or now say that they are our estimate.
- **The interaction** reviewer reached all 35 new tools and every button by mouse, by one finger on a phone and by a simulated controller. Notes covered the reading they spoke of, warnings covered the work on a phone, and the same thing had three names. All but one of the 18 points are answered.
- **The complete beginner** found where a first-timer is lost: a stroke that misses the tool turned the view for good, no stage button led to the new benches, the honing page put fingertips on the wrong face, and red buttons invited them on too early. They played one bench to the end and the others in part. All but two small ones of the 24 points are answered, most with the words they proposed.

After the changes all 152 play-throughs of the seven benches were run again: 78 by mouse, 46 by finger on a phone, 28 by simulated controller, and the 45 controller checks on the older benches. That run still found three faults, and each was fixed and played again: a welcome card that opened over the work, a picture that slid under the finger, and a controller hand that settled on the wrong string while the picture was still moving. Long strokes in these runs are sent by a script, and each part starts from a prepared guitar. Nobody has played all twelve benches through by hand in one sitting.

Known and not hidden:

- Still open from the reviews: small lettering in two drawings of the neck blank bench; pale reflections on a wet flat stone that look like pencil marks; a note about the first side of the stone that stays when it is turned; and a rosette planed right through does not thin the top at the next bench.
- On the neck blank bench the slope of the head starts at the nut line, so that the picture stays simple. On real wood it starts 5 mm further, and the nut stands on that flat. The steps say so.
- The shop does by itself: opening the body for the neck, flattening the top under the end of the fretboard, the hole for the strap pin, the sole of the plane, sawing out the back of the head.
- How fast tools take wood, how far a split runs, how hard a hand presses: our estimates, marked E, and nobody has measured them.

## 14. The solid model and the bridge by itself

The guitar also exists as an editable solid model (`docs/3D_BUILDS.md`). The program's exact check finds no two of its 132 parts in the same place. Its bridge was then solved alone, with the real slot, pin holes and string notches (`fea/bridge.py`): ebony with its grain across the guitar, glued to the movement of the X-braced Sitka top, pulled by six strings with 708 N.

Largest pull across the grain, averaged over a ball of 1 mm radius, and the margin after ten years at pitch (6 MPa, of which 60% is left):

| Place | Saddle fits snugly | Saddle fits loosely |
|---|---|---|
| Beside a string, at the edge of its notch | 3.2 MPa, ×1.1 | 3.2 MPa, ×1.1 |
| Glue line, back edge and wing tips | 2.3 MPa, ×1.6 | 2.2 MPa, ×1.6 |
| Saddle slot | 2.0 MPa, ×1.8 | 2.6 MPa, ×1.4 |
| Along the pin holes | 1.8 MPa, ×2.1 | 1.5 MPa, ×2.4 |

- A finer mesh (121,000 parts in place of 92,000) moves these by 4% or less, except in the saddle slot, where the place of the peak changes and it reads 1.5 MPa.
- **We asked for a margin of 2 and do not have it.** The strength of ebony across its grain is our estimate, and beside the strings the true value cannot be had this way. Break a strip of the real wood before trusting either number.
- "Snugly" and "loosely" are a turning pair of 480 and 700 N on the walls of the slot. Both are our estimate. A loose saddle costs margin: it is one more reason to fit the bone well.
