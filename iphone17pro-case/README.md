# Retro metal case for iPhone 17 Pro

A boxy, lightly chamfered case in two 7075-T6 halves, held by four A286 socket head screws, with a lens cover that slides down off the cameras.

| Lens cover shut | Lens cover open |
|---|---|
| ![Lens cover shut](renders/hero.png) | ![Lens cover open](renders/open.png) |

| | |
|---|---|
| Size | 78 × 156 × 12.35 mm; 16.8 mm at the shut lens cover, which is 80.7 mm wide |
| Weight | about 93 g, calculated, without the phone |
| Screws | 2 × NAS1352N04-8 (top), 2 × NAS1352N04-5 (bottom), into 4-40 locking helical inserts |
| Side buttons | 7075-T6, each with a 0.5 mm silicone pad behind it |
| Lens cover | 1.2 mm plate, 42.2 mm of travel, clicks at both ends |
| Air over the lens glass, cover shut | 0.92 mm |

## Read this before ordering metal

**Apple's drawing marks most of this shape as a no-metal zone.** About two thirds of the outer metal lies inside zones that Apple reserves for the antennas. Expect weaker signal. How much weaker is unknown until it is measured, so do the foil test in step 2 first.

**The strength results are estimates.** They cover one part and one load each, and nothing has been built. Have someone qualified check the design before use.

## Side buttons

![Section through a side button](renders/button_section.png)

Each button is a T-shaped piece of 7075. The wide base is trapped between the two halves, so it needs no glue or clip. A silicone pad on the back presses the phone's own button, and keeps metal off the phone.

Camera Control stays an open cut-out. It senses touch, and Apple's guidelines say that even a plastic cap over it makes it fail.

## Order of work

1. Print every part in plastic and check the fit on the real phone.
2. Cover that print in foil tape where the metal will be, and compare signal with and without it.
3. Only then order the metal from `cad/retro-case.step`.
4. Paint it, wear it back by hand, and assemble.

The full steps, supplies and part downloads are in the Build it tab of the 3D model.

## Files

- `cad/retro-case.step`: all the parts, assembled, in millimetres. It includes a stand-in for the phone.
- `stl/`: one mesh for each part. The bolts and buttons are at their own origins, and the rest are in place.
- `blender/render_case.py`: builds the materials, damage and lights, then renders in Cycles.
- `blender/retro_case.blend`: the same scene, saved with the lens cover shut.

```
blender -b -P blender/render_case.py -- open out.png 1200 1500 64
```

Views: `hero`, `open`, `buttons`, `exploded`, `front`, `detail`. Set `CLEAN=1` to leave out the cut-in knocks and gouges.

The damage exists only in the render. The CAD stays clean, because each knock removes metal that the strength estimates count on.
