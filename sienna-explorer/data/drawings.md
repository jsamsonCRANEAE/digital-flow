# Our parts beside Toyota's own drawings

On December 28, 2026 every van part with a number was laid beside the line drawing of that number in the parts catalog for the 2003 Sienna 3.0L (toyotapartsdeal.com, one drawing for each number, 271 drawings for 265 parts), seen from the same side. The drawings have no scale. They are not in this repository and must not be; this file only says in words what they show. Judged by eye.

## Corrected the same day
- **Engine mounts**: the van has a front mount, a cradle on the gearbox side, a rear mount, the control rod and a damper. No rubber mount and no carrying bracket under the belt end. Mount kits for the Sienna of 1998 to 2003 hold the same.
- **Gearbox mount** (12372-0A020): pressed cradle, rubber cone, plate with two wings.
- **Engine damper** (12307-20021): was missing.
- **Passenger airbag** (73970-08010): one piece with its lid, so it comes out through the top of the dash.
- **Strut mounts** (48603-08010, 48609-08010): a cup with a tall hub and three studs near the rim, at most 5.3 inches across. Ours was 6.6. The strut tower now has a hole for the hub and three for the studs instead of one large opening.
- **Rear axle beam** (42110-08010): round trailing arms, large hub plates, a sheet that ties arm and beam together. The proportions of the drawing agree with ours within about 8 percent.
- **Charcoal canister** (77740-08042): an upright block with its valves and hose ports on top.
- **Parking brake pedal** (46200-08020): was missing, with the cable from it to the floor.
- **Numbers**: 12380-0A031 and 12371-0A020 are both rear mounts; 12316 is the bracket of the control rod's stay; 12315 is the upper mount bracket.

## Clearly different, to be redrawn
| Part | What Toyota draws |
|---|---|
| Front frame (51100-07010) | rear corners much closer together than the front ones; steering rack in two pairs of upright ears; platform with four holes for the rear mount on the passenger half |
| Rear engine mount and driveshaft bearing seat | one casting carries both |
| Upper engine mount bracket (12315) | compact casting, three holes, tab on top |
| Front stabilizer bar (48811) | at most 44 inches from end to end; ours has 49 |
| Lower control arm (48068, 48069) | wide L with a long front bushing across the arm and an upright rear bushing at the end of a curved leg |
| Steering knuckle (43211) | tall arm up to the strut |
| Exhaust (17410, 17420, 17430) | Not settled. The catalog has three pieces behind the manifolds, ours are four. The drawing of the front pipe cannot be this van's: it has one inlet where the V6 needs two, and it shows a pipe with converter and muffler where the real one ships in a box 31.6 inches long and weighs 6.8 pounds. Sellers of spare parts put a converter between the front pipe and the middle muffler. The three boxes together are too short to reach the rear bumper |
| Heat shield (58327) | wide, ribbed across, with a step |
| Fuel tank (77001) | deep pan with a flange, two round openings on top. It lies across the van: some 37 inches wide, 31 long and 9.5 to 11 deep (box, and the size of a replacement tank). Ours lies lengthwise, 49 by 24 by 7. A tank this wide pushes the exhaust to one side; which side is not known |
| Fuel pump and sender | pump and sender arm are separate pieces |
| Cooling fan shrouds (16711) | two separate shrouds, one behind each fan |
| Radiator support (53201) | several pressed pieces |
| Battery tray and clamp | plain shallow tray; a flat bar with two wide feet |
| Washer tank (85315) | wide low tank with a tall neck |
| Washer nozzles, high stop lamp, steering shaft, gear lever, heater controls, overflow hose, parking cables, ABS unit, valve body | other shapes than ours |
| Air inlet (17750) | a wide rectangular duct. Our breather hose carried its number by mistake |

## Real parts the van still lacks
Receiver tank of the air conditioning; filler tube and dipstick of the gearbox; oil cooler lines of the gearbox; rear wiper with motor and arm; license plate lamps; front turn signals as parts of their own; speakers; antenna; courtesy lamps; relays; air inlet duct; heat shields of the exhaust manifolds. Rear heater and rear air conditioning, stability control and side airbags are in the catalog too, but not every van had them.

## Same form, as far as the drawings go
Hood, bumpers, fenders, doors, grille, windshield, door glass, block, heads, head gaskets, crankshaft, camshafts, pistons, valves, oil pump, oil pump pickup, rear seal, valve covers, engine cover, intake manifold, plenum, injectors, throttle body, timing belt and covers, water pump, water outlet, starter, alternator, A/C compressor, coils, plugs, sensors, gearbox case, end case, pan and converter, flex plate, brake rotors, drums, springs, struts, radiator and condenser, radiator hoses, brake booster, steering wheel, radio, air filter and its box, jack, hood latch and prop.

## Shipping boxes
The same catalog gives the box each part ships in (`data/boxes.json`, 232 numbers). A real part must go into its box, so a part of ours that does not is too large, or is several pieces, or the box is wrong. `tests/test_boxes.py` turns every numbered part and checks. Boxes are 1 to 3 inches larger than their parts (rotor 10.8 in a box of 12.4, rim 16.3 in 18.9). They only say what is too large, never what is too small, and a few are plainly wrong (upper timing cover, right stabilizer link).
