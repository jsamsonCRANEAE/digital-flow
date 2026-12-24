# The Georgetown plant in late 2002: build sheet

This is the plan for the factory in Unreal. It copies the plant that built the 2003 Sienna: Toyota Motor Manufacturing, Kentucky, in Georgetown. Every fact and its source is in `plant.json`. The building shapes are in `shell.json`.

**Words used here.** *Documented*: a source says it. *Worked out*: it follows from measurements or sources, with the reason written down. *Designed*: not public, so it is made to fit what is known, and the model says so.

## The building: 1:1

The outer walls, roof levels, rooftop units and fans come from Kentucky's laser scan. The model matches the scan within 10 cm on 77 percent of the roof and within 30 cm on 93 percent. Walls can be off by about half a metre.

| Building | Floor area | Roof height | Highest part |
|---|---|---|---|
| Stamping (tall south part of 100 and 100A) | 67,300 m² | 18.0 m | 18.0 m |
| Body weld (100 and 100A) | 97,900 m² | 10.7 m | 12.6 m |
| Paint 2 (2000) | 58,400 m² | 11.4 m | 20.5 m |
| Assembly 2 (3000) | 92,800 m² | 10.3 m | 10.3 m |
| Powertrain (800) | 108,400 m² | 9.3 m | 15.3 m |
| Plastics (400 and 400A) | 44,800 m² | 11.5 m | 21.1 m |
| Assembly 1 (300) | 110,200 m² | 10.4 m | 15.2 m |
| Paint 1 of 2002 | 59,800 m² | 11.3 m | 20.4 m |

Heights are above the ground beside the building, to the top of the roof. The clear height inside is lower and not published.

- Leave out the two south warehouses. They are not in the August 2002 satellite picture.
- Leave out the third line (2014) and the rebuilt Paint 1 (2016).
- Assembly 1 and Paint 1 had white roofs in August 2002. All others were grey.
- Columns along Assembly 2 stand every 19.58 m. The spacing across the hall is designed.
- Still to model from the scan: the water spheres, tanks and pipe bridges.

## The van's way through the plant

1. **Stamping.** Presses in the tall hall. Press sizes and count for 2002 are designed.
2. **Body weld.** Use the older flexible body line: three pallets per body, holding both sides and the roof from outside, 50 pallets going round. That the 2003 Sienna still ran on it is worked out, not stated by a source.
3. **Paint 2.** Documented steps:
   1. Phosphate: degrease, rinse, dip.
   2. Electrodeposition: dip tank, rinses, dry sanding, oven.
   3. Metal finishing.
   4. Sealer by robot and by hand, then underbody coating and an oven. The sealer nozzle sprays a flat fan with air.
   5. Primer booth and oven. Solvent-based.
   6. Sanding and wiping by hand. The sanding machine from 1994 stands switched off.
   7. Masking, including the two-tone booth for a red over tan van.
   8. Staging area. A magnetic plate under each dolly is read, and a computer sends the body down one of four tracks.
   9. Colour, water-based: 150 seconds for a Sienna, on two of three lines, at 72 percent humidity. Then clear coat and oven.
   10. Inspection, blackout, cavity wax, and a repair deck.
4. **Assembly 2.** Trim, chassis and final work with a body about every 58 seconds. Then the documented tests: functional, toe and steering, roller, brake, emissions and underbody.

## The look inside

A press photo from 11 August 1997 shows a Sienna on the line: grey tread-plate deck, green centre strip, tube lights in long rows, round white air ducts, light roof trusses and yellow guards. It is a guide for the look only. The photo is not copied into the project.

## Not public, so designed

- The number, spacing and tasks of the stations
- Exact robot, press and conveyor positions
- Inner walls, offices and walkways
- Columns across the halls and the clear height

## Style

The van, its parts and the machines are made of fine 1 cm blocks. The building, light, floors and weather stay realistic. All vans are red over tan.

## Light and surface

`data/look/REALISM.md` lists twelve named techniques and where each one goes. Three belong to the plant more than to the garage:

- **Water caustics**: moving ripples of light over the dip tanks of the paint shop and under the water leak test. The garage has no water, so the technique starts here.
- **Volumetric fog**: weld smoke and sun through the roof lights, thin enough that no part is hidden.
- **Emissive bloom**: weld sparks and oven openings only.
