# Sienna Explorer

A 2003 Toyota Sienna you can walk around, open, lift, repair and take apart, built as 291 separate parts at full scale. The body shape, glass, two-tone paint, lights and wheels were matched to the owner's photo, and the engine bay was laid out from a photo of the same engine in a first-generation Sienna.

- **Viewer** (`web/`): walk or orbit, open the hood and doors, raise the lift and walk underneath, pull the van or engine apart, run the engine, follow five guided stories, and switch between photo, ink and blueprint styles.
- **Mechanic simulator** (Wrench tab): 24 shop tools and 1,287 fasteners. Every part comes off with a tool, in an order worked out from the geometry, and goes back on. 17 jobs run from an oil filter to pulling the engine or stripping the whole van. Turn **Real shop rules** off and any tool takes off any part.
- **Ray tracing**: hold still and the picture is traced live on your graphics chip, bounce by bounce. Needs a strong graphics chip.
- **Blender source** (`blender/`): Python that builds every part, the workshop and the rig, and renders in Cycles.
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
| Published | 12 | The key size comes from a published specification |
| Placed from a photo | 70 | Outline or position projected from one of the two photos |
| Worked out | 22 | Calculated from published numbers |
| Estimated | 187 | Right kind of part in a plausible place, sized by eye |

Length (4,930 mm), width (1,865 mm), height (1,710 mm), wheelbase (2,900 mm), track widths, tire size, bore and stroke match published figures. **Most internal parts are not measured**, so do not use this model to order or make parts.

The body photo shows the front and driver side. The passenger side mirrors it, and the rear is estimated. At 500 x 315 pixels, one pixel covers about 9 mm on the van, so traced lines are good to a few centimeters.

The engine bay photo is of another first-generation Sienna with the same V6. The position of its camera was solved first, then each component was placed until its render landed on the photo. Anything hidden in that photo is estimated.

### How the repair data was made

- `blender/service.py` finds flat, reachable spots for the bolts on each part, then slides every part along its way out and records what it hits. That gives the removal order.
- **Socket sizes and bolt counts are typical for a Toyota of this age. They were not checked against the repair manual.** The wheel nut torque (104 N·m, 77 ft·lbf) is from the 2003 owner's manual.
- `blender/views.py` works out where to stand for each part by casting rays from its bolts.

### Make it more accurate

1. Measure a part and enter it on the **Parts** tab.
2. Press **Copy my measurements** and paste the result into `data/measurements.json`.
3. Run `./build.sh`. The part is resized and turns green in Truth colors.

## Rebuild

```
pip install -r blender/requirements.txt     # Python 3.13
./build.sh                                  # geometry and removal order, about two minutes
./build.sh views                            # also works out where to stand for each part
./build.sh room                             # also re-bakes the workshop light
python blender/render.py stills             # Cycles frames for the Kling kit
python blender/render.py blend sienna.blend # rigged scene to open in Blender
node kling/capture.js blueprint             # motion clips from the viewer
node tests/viewer.test.js                   # both need Playwright
```

In the `.blend`, select the `CONTROLS` empty. Its custom properties (`explode`, `hood`, `hatch`, `doors`, `slides`, `lift`) drive the whole van and can be keyframed.

## Sources

- Size, wheelbase, tires, fuel capacity: [TrueDelta](https://www.truedelta.com/Toyota-Sienna/specs-275-2003)
- Track widths, ground clearance: [The Car Connection](https://www.thecarconnection.com/specifications/toyota_sienna_2003)
- Wheel nut torque, snap-on center caps, oil and coolant capacity: [2003 Sienna owner's manual](https://assets.sia.toyota.com/publications/en/om-s/OM45410U/pdf/OM45410U.pdf)
- Wheel bolt circle, 5 × 114.3 mm: [Wheel-Sizes](https://wheel-sizes.com/bolt-pattern/toyota/sienna/2003/)
- Radiator size: [Mishimoto](https://www.mishimoto.com/2001-2003-toyota-sienna-replacement-radiator.html)
- Fuse box positions: [AutoGenius](https://www.autogenius.info/toyota-sienna-first-generation-mk1-xl10-2001-2003-fuse-box-diagram/)
- Bore, stroke, firing order: [Wikipedia, Toyota MZ engine](https://en.wikipedia.org/wiki/Toyota_MZ_engine)

Sources disagree on whether this engine is an interference design and on the timing belt interval, and the viewer says so. Apart from the wheel nuts, torque values are left out: use the Toyota repair manual.

This is a personal project, not connected with Toyota or Kling. Third-party code and fonts in `web/vendor` keep their own licenses (three.js, three-gpu-pathtracer, three-mesh-bvh: MIT; Barlow: SIL OFL 1.1).
