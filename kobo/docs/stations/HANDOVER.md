# What each hand bench hands to the older ones

Read through `kit.carry('<id>.<name>', neutral)`. A bench you skip, leave to the shop or have not finished gives the neutral value, and then nothing at all changes. `sim/tests/test_handover.cpp`, `test_neck.cpp` and `test_setup.cpp` hold both halves of that promise: neutral values give the same numbers to the last bit, your own work moves them in the right direction.

| From | What is read | Where it acts |
|---|---|---|
| togi | `iron`, `chisel` | Every shaving of the plane and the chisel on the top, seam, sides, braces and heel. Under 0.6 the mentor sends you back to the stone |
| rosette | `left`, `beta`, `own`, `wood`, `wall`, `slop`, `ri` | Top: spruce left under the ring while you thin the inside, stiffness of the band if strips are loose, the pull across the grain in a dry winter. Hole: spruce left between hole and ring. Shellac: a rosewood ring bleeds colour |
| hari | `b` (height, bond, slide), `stiff`, `soft`, `rh`, `domeTop`, `domeBack`, `crown`, `back` | Braces on the top and in the back, humidity at gluing, radius of both domes, line of the neck at the saddle, fit of the bridge |
| waku | `edge`, `lining`, `hold`, `propTop`, `propBack`, `pocket`, `square`, `mw`, `stand` | Box: the edges you dish, how much of the lining the plate meets, brace ends that prop it up. Neck: line at the saddle. Neck blank: width of the slot its tenon must fit. Binding: extra lip at the waist |
| heri | `bound`, `holdTop`, `holdBack`, `flaw`, `saddle` | The binding shows on every bench with the body. Box: glue width the ledge left. Shellac: gaps and splits that still show. Neck: line at the saddle |
| kasagi | `gap0`, `side0`, `rodDeep`, `rodW`, `rodLoose`, `boltTq`, `scarfSF` | Neck: how the joint sits, how much wood lies over the rod. Strings: a weak seam behind the head keeps them off, loose bolts let the neck tip |
| koma | `blank`, `spring`, `slotW`, `boneT`, `crown`, `stand`, `notch`, `pinUp`, `chip`, `held`, `holes` | Last bench: string height, tuning, buzz, settling. Holes not finished or pins that stand up keep the strings off |

The glue width of the lining follows the same law as every other gap at the rim (`Body::meets`), not the geometry alone that `rim::wide` in `st_waku.h` gives: a glue line of 0.15 mm still holds.

## Told, but not used, and why

- `togi.bond`, `chiselBond`: how much strength a worn edge costs a seam is not known. The brace bench uses it as our estimate. The seam of the top does not.
- `togi.drag`, `nick`, `out`, `gap`: feel and marks only.
- `rosette.step`, `line`, `rest`: under a tenth of a millimetre in finished work. `rosette.s`: the wood scraped off the show face is the same few hundredths.
- `hari.nick`, `heri.loss`, `heri.gap`, `heri.width`, `waku.off`, `waku.run`, `kasagi.headDeg`, `post`, `tear`, `koma.slant`, `koma.mark`: known on their own bench, not drawn elsewhere yet.
- Nothing here claims a change of tone from a rosette, a binding or a kind of glue. We found no measurement of one.
