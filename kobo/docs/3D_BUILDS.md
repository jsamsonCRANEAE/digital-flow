# The guitar in 3D Builds

The workshop teaches the hands. This model is for the parts: the same guitar as editable solid CAD in Claude's own **3D Builds**, where you can take it apart, measure it, change a size, load it and export it.

The live page belongs to the person who made it and opens only for them. Everything it is made of is here, in `cad/3d-builds/`.

| File | What it is |
|---|---|
| `project/*.part.txt`, `*.asm.txt` | The model as text (the language is called Partdown). 132 pieces, 2.14 kg by volume and density. Main sizes are named and can be changed. |
| `project/build_it.tab.txt` | 104 steps of hand work with shopping list, tools and cutting plans, from `PROCESS.md` and `BOM.md` |
| `project/try_it.tab.txt` | The finished guitar on a stand, to strum and to tune |
| `project/*.test.txt` | Stress tests: string pull on the bridge, and the head in a fall |
| `kobo_om_guitar.step.zip` | The whole guitar as STEP, in mm, for FreeCAD, Fusion, SolidWorks and others |
| `bridge.step` | The bridge alone, which `fea/bridge.py` reads |
| `load-list.md` | What the guitar has to bear in real life, written down before the parts were drawn |

Body axes in the part files: x across with the treble side positive, y along the strings with 0 at the neck joint and -495 at the tail, z out of the soundboard. `main.asm` stands the guitar upright.

## What it is good for

- **Seeing what you cannot see in a real guitar.** Hide the top, cut it in half, pull it apart.
- **Finding what does not go together.** Planning the assembly step by step showed that a hex-head neck bolt cannot be reached past the upper brace. The model now has button-head screws for a 5/32 inch key, and the shopping list says so.
- **Asking "what if".** Change the bridge, the braces or a wood, and test again.

## What is known about its strength

No guitar has been built from this outline, and no luthier or engineer has checked the model.

| Part | Asked for | Result |
|---|---|---|
| Bridge, in the page's own solver | 2 | **0.72, does not pass.** This solver treats wood like metal, the same in every direction. |
| Bridge, with its grain (`fea/bridge.py`) | 2 | **1.1 beside the strings, does not pass.** 1.4 to 1.6 at the weakest place elsewhere. |
| Neck at pitch, as one solid piece of mahogany | 2 | **1.6, does not pass.** Measured against 46.7 MPa, where damage can start, not 79.3 MPa, where it breaks. |
| Head hit in a fall, 800 N | none, an extreme case | Past its limit at about a fifth of that blow, just behind the nut |

**How to read the bridge.** Both counts are the pull across the grain, held for ten years at pitch, against 6 MPa. That strength is **our estimate** from other dense hardwoods, because we found no published figure for ebony. Right beside a string the wood is pressed on an edge about a millimetre wide, and no calculation of this kind gives one true number there. So the bridge is unproven, not condemned. A test on scrap would settle more than another calculation: a strip of the same ebony cut *across* the grain, 5 mm thick and 20 mm wide, on supports 50 mm apart, should carry about 40 N (4 kg) in the middle if our 6 MPa is right. *(3 F L / 2 b h²)* Wear eye protection, it snaps.

Not tested: the braced top in this model (the study of the top is in `VERIFICATION.md`, section 2), glue lines, dry winter air, the hold of the inserts.

## Where it differs from the workshop's own drawings

The model follows the written procedure where the two disagree. In the workshop's Blender models:

- the back braces are drawn in mahogany; the procedure says spruce
- the pin holes are 5.1 mm; the procedure says 4.8
- each tuner is one piece with the washer on the front, which could not pass through the head
- the curve of the heel stops short of its cap
- the neck bolts have a tall head, which takes a 3/16 inch key; the model has button heads

None of these changes how a bench plays. They are for the next rebuild of the pictures.

Guessed sizes, marked `rough:` in the files: the width of the cotton tapes on the sides, the 46 mm cap over the X, and the shank of the strap pin.
