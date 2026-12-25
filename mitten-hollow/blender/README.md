# Motion

Every movement in the game is key-framed here, sampled 60 times a second and saved to `../baked/moves.json`.
Nothing in this folder ships with the game (`.gdignore`).

```sh
B=/path/to/python-with-bpy                # pip install bpy pillow (Blender 5.x as a Python module)
$B build.py                               # key poses -> F-curves -> planted boots -> ../baked/moves.json (3 s)
python3 check.py [clip ...]               # measures the result against the real meshes (numpy, scipy)
$B sheet.py OUT_DIR [clip | dog/clip]     # contact sheets in Cycles; `all` makes sheet_all.png, `walk+throw` shows a mix
$B reel.py OUT_DIR frames                 # the review film, about 25 minutes on 3 cores
$B reel.py OUT_DIR movie                  # joins the frames into reel.mp4 (ffmpeg)
```

| File | What |
|---|---|
| `clips_kid.py`, `clips_dog.py`, `clips_cat.py`, `clips_uni.py` | The animation itself: key poses per clip, with the notation explained at the top |
| `core.py` | Turns keys into Blender F-curves (Bezier, cyclic for loops), solves the boots, samples |
| `stage.py` | Puppets built from the game's own voxel meshes, snow and light |
| `rig.json.gz`, `make_rig.py` | "You", Biscuit and the sled, packed from the game's `rig.json` export |

## Changing a clip

Edit its keys, run `build.py`, then `check.py`, then look at `sheet.py`. A key list reads `[when, value, when, value, ...]`.

Boots are one piece, so a bent knee is faked by lifting the hip into the coat (`lly`, `lry`). You never key that lift: key the
leg angle against the ground (`lw`, `rw`) and the height of the sole (`lc`, `rc`), or plant the boot at a spot (`lpx`, `lpz`),
and `core.py` solves the rest. Walks take their stance keys from `stance()`, which rolls the boot from heel to toe at the speed
the ground passes, so nothing slides.

The left boot lands at phase 0, the right at 0.5: the game stamps footprints and plays steps there.
