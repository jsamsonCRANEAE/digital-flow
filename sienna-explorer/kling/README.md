# Kling shot kit

Kling supplies atmosphere: weather, dust, light, camera feel. Blender supplies every part. The rule for each shot is that **Kling never invents a part**, so each one starts and ends on a Cycles frame, or follows a clip from the model.

You need your own Kling account. The films in the viewer are made from the model, not with Kling.

## Shots

Upload the start and end frame, paste the prompt, then run a cheap draft before paying for 1080p.

| # | Start frame | End frame | Length | What Kling adds |
|---|---|---|---|---|
| 1 | `frames/explode_a.jpg` | `frames/explode_b.jpg` | 5 s | Slow drift, dust in the light |
| 2 | `frames/lift_a.jpg` | `frames/lift_b.jpg` | 5 s | Weight, hydraulic settle |
| 3 | `frames/hood_a.jpg` | `frames/hood_b.jpg` | 5 s | Hand-held push, warm work light |
| 4 | `frames/hero.jpg` | none | 5 to 10 s | Rain on the windows, evening light |
| 5 | `frames/open.jpg` | none | 5 s | Slow arc, morning sun through the windows |

### 1. Apart

> Locked-off workshop shot. The red minivan with gray lower panels separates into its real parts, which glide straight outward along clean lines and stop, floating. Rigid metal and plastic. No part bends, melts, splits or appears from nowhere. Dust drifts through soft ceiling light. Very slow drift to the left. Photorealistic, 35 mm lens, natural contrast.

### 2. Up

> A red minivan with gray lower panels rises smoothly and vertically on a blue two-post lift. The posts and arms stay fixed to the floor. The wheels hang slightly as the weight comes off. The van settles with one small bounce. Fixed camera. Photorealistic workshop, soft overhead light.

### 3. Hood

> The hood of a red minivan opens in one smooth motion, hinged at the windshield, and shows the engine. The engine does not change or move. Slight hand-held push toward the engine bay. Warm work light. Photorealistic.

### 4. Evening

> A red minivan with gray lower panels parked in a quiet workshop at dusk. Rain runs down the high windows. The ceiling lights flicker on one row at a time and slide as reflections across the hood. The van does not move. Slow push in. Photorealistic, calm.

### 5. Morning

> A red minivan with gray lower panels with its doors, hood and hatch open in a bright workshop. Morning sun moves slowly across the floor. Camera arcs gently to the right. Nothing on the van moves. Photorealistic.

**Negative prompt for all five:** extra wheels, extra doors, changed grille, changed badge, melted metal, bent panels, text, watermark, people, warped lift posts, flicker, cartoon

## Keep it honest

1. Run `python check_drift.py clip.mp4 frames/lift_a.jpg frames/lift_b.jpg`. It compares the first and last frames with the ones you supplied. For shots 4 and 5, give the start frame twice and ignore the last-frame result.
2. Watch the middle at quarter speed. Count the wheels, the windows and the slots in the grille. The checker cannot see the middle, and its limits were set on viewer clips, not on real Kling output.
3. If shot 1 melts, the two frames are too far apart. Render a halfway frame (`python ../blender/render.py stills` with `explode=.5` added to `STILLS`) and make two shorter clips.
4. If parts still drift, give Kling a motion reference and ask it to restyle that. `node capture.js lift engine blueprint` makes three, in `captures/`.

Kling's length, resolution and reference limits change between versions, so check them in the app. Third-party listings I read put reference videos at 3 to 10 seconds in mp4 or mov. I could not confirm that in Kling's own documentation.

## Make more motion references

`node capture.js lift engine blueprint` records clips from the viewer at exact timing. Add your own to `SHOTS` at the top of `capture.js`: a camera path, a target and what moves. Check the framing first with `--look`.

## Put a clip in the viewer

```
./add_clip.sh lift_kling.mp4 "Up on the lift" "Kling, from Cycles frames"
```

It shows up at the bottom of the Stories tab.
