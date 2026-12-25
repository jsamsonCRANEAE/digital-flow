# Twelve techniques that make it look real

Source: a 47-second video by ali.builds.things on Instagram (reel DhVKMwOzeMP, watched on December 24, 2026). It shows one desert race and adds one technique at a time.
The lesson behind it: "make it realistic" is not an instruction. Name the exact effect, say what it should do to the picture, add one at a time, and compare before and after.

The list is the video's. What we do with each one is ours. A reference model has one rule the race does not have: **no effect may hide a part or change its color, size or place.**

| Technique | What it does | Web page | Unreal garage | Unreal factory |
|---|---|---|---|---|
| Procedural noise | breaks up flat color | had it on the van; now also on walls, benches, cabinets, hoist and floor | same formula as a material function | concrete, steel, dust on ledges |
| Normal mapping | cuts fine bumps by light alone | had it (casting grain, plastic, rubber); now also plaster and painted steel | the same grain sizes in millimeters | block edges stay clean, building gets full grain |
| Roughness map | separates chrome from rust | had it; now the floor's shine varies too | same | painted, bare and oily steel differ |
| Ambient occlusion | darkens gaps | had it for corners; new: the van keeps the ceiling lamps out of the engine bay and from under itself | Lumen does this itself | same |
| Soft directional shadows | puts things on the ground | had it; new: the shadow gets softer as the hoist goes up | Virtual Shadow Maps with the lamps' real size | skylights and lamp rows |
| Subsurface scattering | light through thin material | new: coolant and washer bottles, power steering reservoir, tail lights, turn signals | two-sided shading for the same materials; window glass with the thin translucent model | masking film, plastic bins, gloves |
| Planar reflection | the scene a second time in the floor | new: sealed shop floor, blurred by its roughness and by distance | Lumen reflections | wet floor at the leak test, polished aisles |
| Water caustics | ripples of light under water | **left out**: there is no water in the garage | left out | dip tanks of the paint shop and the water leak test |
| Fresnel rim light | bright edges where you look along a surface | the paint had it; new: the selected part glows along its edges and keeps its own color in the middle | same for the wrench mode | same |
| Volumetric fog | shows the air | new, very faint, only around lamps and windows | Exponential Height Fog with volumetric fog, very low | weld smoke, sun through the roof lights |
| Emissive bloom | bright things glow | new, faint, only for lamps, windows and hard glints | bloom in the post process volume | weld sparks, oven openings |
| ACES filmic tone mapping | balances bright and dark | new: half ACES, half AgX. ACES alone turned black plastic parts in the engine bay into one black area | the default tone curve is ACES-like; check the engine bay against the page | same |

Rules for us
- Phones, touch screens and windows up to 820 pixels wide get the plain picture with the new tone curve. A computer that cannot keep up drops the floor mirror first, then some resolution, then the corner shadows.
- The engine bench gets only the new tone curve. The CAD, ink and blueprint styles get none of the garage light. They are for reading shapes.
- The ray-traced picture stays the judge: where the fast picture and the ray-traced one disagree, the fast one is wrong.

## Paint shop: what is in and what is not (December 25, 2026)

"In" means: written in the Unreal scripts, and seen in the ray-traced preview with and without it (`OFF=<name>` in front of `blender/preview_paint.py draw`). None of it has been seen in Unreal itself yet.

| Technique | State | Where, and what the pair of pictures showed |
|---|---|---|
| Procedural noise | in | a shade per 1 cm block; concrete with joints, steel, dust on ledges. Subtle, most of all on the floor |
| Normal mapping | in | edges of the blocks, wall sheets, roof ribs. Seen from two steps away, hardly from ten |
| Roughness map | in | block by block; worn paint on the walkways |
| Ambient occlusion | Unreal only | Lumen does it. The ray tracer always has it, so there is no pair |
| Soft directional shadows | in | 900 rows of lamps, each as large as its tubes. As points, they give hard shadows and dark corners |
| Subsurface scattering | in | masking film and overalls let light through |
| Planar reflection | in | wet floor along the rinses and the wet sanding line |
| Water caustics | in | ripples of light on the walls of the clear baths. The garage has no water, so this is their first place |
| Fresnel rim light | in, corrected | edges of what you look at. The first two versions turned a whole body blue, because blocks have edges everywhere. Now bodies never glow, machines only faintly, and a test holds it there |
| Volumetric fog | Unreal only | haze in the hall, steam over the two warm baths. The preview does not draw air |
| Emissive bloom | Unreal only | tubes and oven walls glow through the post process volume |
| ACES filmic tone mapping | in | same curve as the garage |

What the preview found besides: the booths had tubes but no light of their own; ovens, tracks and trusses were turned inside out and would have been invisible in Unreal. Both are fixed, and `tests/test_solids.py` guards the second.
