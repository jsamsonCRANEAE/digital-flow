# Porcelain and copper: the art for Quiet mode

Early electrical wiring ran over porcelain knobs, so Quiet mode takes its look from the trade itself: white glaze,
cobalt brushwork, bare copper and raked sand. Everything is modelled in code and rendered with Cycles in Blender.

| Scene | What it shows | When DryRun plays it |
|---|---|---|
| `breath.py` | A copper hoop opens on the sand around one porcelain knob, raking rings as it goes, and closes again | The breathing guide |
| `switch.py` | A porcelain and copper knife switch closes | Switching the mains on or off |
| `current.py` | A glow travels along a copper wire from one porcelain knob to the next | Every dry-run test passed |
| `mend.py` | A broken knob lifts from the sand and comes together, and copper runs along its cracks | A dry-run test failed |
| `skin.py` | Material spheres and raked sand, baked for the live 3D panel | The Quiet look in the panel view |

`kit.py` holds the shared materials, light, render settings and command line. `style_frame.py` is the reference picture.

    python3.13 -m venv env && env/bin/pip install bpy==5.3.1 pillow
    ART_OUT=/tmp/art env/bin/python breath.py --sheet     # six quick drafts
    ART_OUT=/tmp/art env/bin/python breath.py --final     # every frame
    ART_OUT=/tmp/art python3 encode.py                    # frames to video in ../public/quiet

Rules every scene keeps:

- Same room: `K.reset(); K.sky(); K.sun()`, with the camera high enough that sand fills the frame. No horizon.
- 960 x 540, still camera, nothing abrupt. The subject sits in the middle 40 % of the width, because phones crop the sides.
- Leave the bottom quarter calm. Words go there.
- No text, logos or people in the picture.

## Hand skills: the Workbench films

These show how a step looks when it is done right, close up and cut open where the part that matters is hidden. Cut faces are red, as in a workshop manual.

| Scene | What it shows | Stills |
|---|---|---|
| `rail.py` | A slotted rail laid on its marks and screwed down | |
| `snap.py` | A part hooked over the top edge of the rail, swung down and latched, seen in section | |
| `punch.py` | A knockout punch drawn through the sheet by its screw, then the edge deburred | A 22 mm button in five holes: 16, 22.5, 25 and 30 mm, and one left with a burr |
| `strip.py` | Insulation cut round and drawn off, every strand whole | |
| `clamp.py` | Wire into a rising-cage screw terminal, tightened, in section | Eleven strip lengths by three torques |
| `gland.py` | A cable through a cord grip, the dome nut closing the rubber on the jacket, in section | Right, loose, and jacket too short |

`hand.py` holds the shared studio, tools, threads and stranded wire. Films are rendered on every second frame of a 24 a second clock and play at 12.

    ART_OUT=/tmp/art python3 encode.py how                # films and stills to ../public/how
