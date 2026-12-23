# Sienna Explorer

A 2003 Toyota Sienna you can walk around, open, lift and take apart, built as 264 separate parts at full scale. The body shape, glass, two-tone paint, lights and wheels were matched to the owner's photo.

- **Viewer** (`web/`): walk or orbit, open the hood and doors, raise the lift and walk underneath, pull the van or engine apart, run the engine, follow five guided stories, and switch between photo, ink and blueprint styles.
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
| Published | 6 | The key size comes from a published specification |
| Traced from the photo | 26 | Outline projected from the owner's photo onto the body |
| Worked out | 18 | Calculated from published numbers |
| Estimated | 214 | Right kind of part in a plausible place, sized by eye |

Length (4,930 mm), width (1,865 mm), height (1,710 mm), wheelbase (2,900 mm), track widths, tire size, bore and stroke match published figures. **Most internal parts are not measured**, so do not use this model to order or make parts.

The photo shows the front and driver side. The passenger side mirrors it, and the rear is estimated. At 500 x 315 pixels, one pixel covers about 9 mm on the van, so traced lines are good to a few centimeters.

### Make it more accurate

1. Measure a part and enter it on the **Parts** tab.
2. Press **Copy my measurements** and paste the result into `data/measurements.json`.
3. Run `./build.sh`. The part is resized and turns green in Truth colors.

## Rebuild

```
pip install -r blender/requirements.txt     # Python 3.13
./build.sh                                  # geometry, about a minute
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
- Bore, stroke, firing order: [Wikipedia, Toyota MZ engine](https://en.wikipedia.org/wiki/Toyota_MZ_engine)

Sources disagree on whether this engine is an interference design and on the timing belt interval, and the viewer says so. Torque values are left out: use the Toyota repair manual.

This is a personal project, not connected with Toyota or Kling. Third-party code and fonts in `web/vendor` keep their own licenses (three.js: MIT, Barlow: SIL OFL 1.1).
