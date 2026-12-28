# Watch business loop

A model of a small business selling rugged e-ink watches in weathered steel cases, run through the same kind of
design loop as the benchtop mill: fixed goals, one change at a time, and a change stays only if it helps without
failing a goal already met. Nothing here has been built or tested yet.

- `model.mjs`: every price, hour and guess, with its range and source; the money sums; battery and display life
- `loop.mjs`: the changes it may try. Run `node loop.mjs`
- `mill/case.mjs`: the case and its layers, and whether the planned mill can cut it. Run `node mill/case.mjs`
- `mill/physics.mjs`: cutting physics copied unchanged from the mill twin page
- `content.mjs`: scored ideas, price comparison, 14-day plan and sources
- `cad/watch.py`: the solid model. Writes STEP, flat DXF plates and STL, and checks that every part fits
- `cad/textures.py`: the 200 x 200 clock face, printed bezel, board artwork and surfaces
- `cad/render.py`: the Blender Cycles pictures, and the model for Unreal
- `cad/unreal/`: true-size model and a scene script for Unreal Engine 5. The script has not been run yet
- `build.mjs`: runs both loops and writes `page/index.html`

Tests: `node --test`. Needs Node 22 and nothing else.

To rebuild the pictures (Python 3.13, about 30 minutes on four cores):

    pip install bpy cadquery pillow numpy scipy
    cd cad && python watch.py && python textures.py && python render.py hero 1920 56 out/renders/hero.png

Before sending the plates out: the four 1.6 mm tapping holes in the 4.75 mm plate are probably too small to laser, so ask the
cutter, or drill them. The front plate also needs one M1.6 hole tapped for the knob. `1_back` is clear polycarbonate, the other four are stainless. How far the picture sits from the
display's edge is an estimate until checked against the maker's drawing.

Inputs tagged S were read in search results or datasheets on 2026-12-28. Inputs tagged A are guesses.
To update the plan, change a number in `model.mjs` and run `node build.mjs`.
The first version, a mechanical watch, is in this folder's git history.
