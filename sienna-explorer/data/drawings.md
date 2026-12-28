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
- **Front frame** (51100-07010): the rear corners stand two thirds as far apart as the front ones and 125 mm further back than before; two plates behind each hold the lower arm; two pairs of upright ears carry the steering rack.
- **Lower control arms** (48068-08010): L-shaped, a long cross shaft in the front bushing, a curved leg to the upright rear one. Two bolts in front, one with a nut behind, as on the Camry of the same family (ACRM033V2 26-3 and 26-13).
- **Steering rack**: two long bolts through the ears instead of clamps and four bolts. Its pinion leans back toward the column; it leaned forward, and the shaft's lower joint would have had to bend 75 degrees.
- **Steering shaft** (45220-08011): a joint at each end, a rubber coupling, two halves that slide, a round seal in the floor. Ours had its second joint in the middle and went through the firewall higher up.
- **Stabilizer bar** (48811-AE010): 42 inches from end to end, was 49.
- **Fan shrouds** (16711-0A070, 16711-0A090): two, one behind each fan. They were one piece.
- **Power steering reservoir** (44360-08010): two nipples low on its side, a plate with three bolts on the fender wall.
- **Battery tray** (74431-08010): the plastic tray and the steel support under it are two parts now.
- **ABS unit** (44050-08050): its computer lies under block and motor.
- **High stop lamp** (81570-08010), **washer nozzles** (85381-08010, also in the photo), **gear lever** (33055-08011).
- **Heater controls**: the drawing shows the automatic kind, 55900-08050. Ours are the manual ones, 55901-08010. Which one the van has is open.
- **Hood prop**: stays. Its box, 19 x 14 inches, cannot be right: the listed 1.3 pounds, box and all, are close to a meter of such rod.
- **Transmission pan**: stays. It is scaled from Toyota's own square view (A541E 40-22) to 2 mm, which outranks the box.
- **Rear oil seal housing**: stays. Its height and width have the proportions of the drawing, and its bolts fit the block.
- **Valve body**: the drawing shows the same thing taken apart.
- **Numbers**: 12380-0A031 and 12371-0A020 are both rear mounts; 12316 is the bracket of the control rod's stay; 12315 is the upper mount bracket.

## Clearly different, to be redrawn
| Part | What Toyota draws |
|---|---|
| Front frame (51100-07010) | platform with four holes for the rear mount on the passenger half; ours stands on the driver's half |
| Rear engine mount and driveshaft bearing seat | one casting carries both |
| Upper engine mount bracket (12315) | compact casting, three holes, tab on top |
| Steering knuckle (43211) | tall arm up to the strut |
| Exhaust (17410, 17420, 17430) | Not settled. The catalog has three pieces behind the manifolds, ours are four. The drawing of the front pipe cannot be this van's: it has one inlet where the V6 needs two, and it shows a pipe with converter and muffler where the real one ships in a box 31.6 inches long and weighs 6.8 pounds. Sellers of spare parts put a converter between the front pipe and the middle muffler. The three boxes together are too short to reach the rear bumper |
| Heat shield (58327) | wide, ribbed across, with a step |
| Fuel tank (77001) | deep pan with a flange, two round openings on top. It lies across the van: some 37 inches wide, 31 long and 9.5 to 11 deep (box, and the size of a replacement tank). Ours lies lengthwise, 49 by 24 by 7. A tank this wide pushes the exhaust to one side; which side is not known |
| Fuel pump and sender | pump and sender arm are separate pieces |
| Radiator support (53201) | several pressed pieces |
| Washer tank (85315) | wide low tank with a tall neck. The engine bay photo, of another Sienna, shows a broad white jar instead, and ours follows the photo |
| Overflow hose, parking cables | other shapes than ours; the overflow hose is traced from the photo |
| Air inlet (17750) | a wide rectangular duct. Our breather hose carried its number by mistake |

## Real parts the van still lacks
Receiver tank of the air conditioning; filler tube and dipstick of the gearbox; oil cooler lines of the gearbox; rear wiper with motor and arm; license plate lamps; front turn signals as parts of their own; speakers; antenna; courtesy lamps; relays; air inlet duct; heat shields of the exhaust manifolds. Rear heater and rear air conditioning, stability control and side airbags are in the catalog too, but not every van had them.

## Same form, as far as the drawings go
Hood, bumpers, fenders, doors, grille, windshield, door glass, block, heads, head gaskets, crankshaft, camshafts, pistons, valves, oil pump, oil pump pickup, rear seal, valve covers, engine cover, intake manifold, plenum, injectors, throttle body, timing belt and covers, water pump, water outlet, starter, alternator, A/C compressor, coils, plugs, sensors, gearbox case, end case, pan and converter, flex plate, brake rotors, drums, springs, struts, radiator and condenser, radiator hoses, brake booster, steering wheel, radio, air filter and its box, jack, hood latch and prop.

## Shipping boxes
The same catalog gives the box each part ships in (`data/boxes.json`, 232 numbers). A real part must go into its box, so a part of ours that does not is too large, or is several pieces, or the box is wrong. `tests/test_boxes.py` turns every numbered part and checks. Boxes are 1 to 3 inches larger than their parts (rotor 10.8 in a box of 12.4, rim 16.3 in 18.9). They only say what is too large, never what is too small, and a few are plainly wrong (upper timing cover, right stabilizer link).
