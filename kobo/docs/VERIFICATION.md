# What has been checked, and what has not

Every number here is computed. **Nothing has been measured on a real guitar, and no human luthier or engineer has signed any of it off.** The reviews in `docs/audit_*.md` were done by AI reviewers.

## 1. The fast solver in the game against full 3D finite elements

The game finds the notes of the board with a fast plate model. The check uses solid 10-node tetrahedra (`fea/modal.py`), Sitka spruce, 2.9 mm, edges free. Notes in Hz.

| Bracing | Method | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | Average gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| No braces | 3D | 28 | 40 | 60 | 82 | 90 | 100 | 140 | 176 | 180 | |
| | Game | 29 | 40 | 63 | 84 | 92 | 100 | 147 | 183 | 183 | 2.4% |
| Ladder | 3D | 46 | 54 | 110 | 161 | 228 | 234 | 308 | 316 | 410 | |
| | Game | 45 | 56 | 109 | 165 | 217 | 236 | 321 | 324 | 408 | 2.4% |
| X | 3D | 78 | 137 | 167 | 184 | 258 | 299 | 334 | 371 | 419 | |
| | Game | 78 | 142 | 173 | 190 | 279 | 315 | 364 | 394 | 463 | 5.5% |
| Fan | 3D | 44 | 64 | 75 | 110 | 137 | 180 | 240 | 256 | 289 | |
| | Game | 42 | 66 | 79 | 112 | 140 | 183 | 268 | 270 | 308 | 4.4% |

The four lowest notes, which carry the voicing decisions, agree within 4%, except one fan note at 6%. Higher notes drift up to 11% high once braces are on, probably because the fast model treats the brace joints as perfectly stiff.

Two mistakes were found and fixed on the way: the first 3D runs missed notes on the free board, and the first X joint gave the whole overlap to one brace.

## 2. String load

Medium pull: 714 N at a saddle 13.2 mm above the top, edges glued down. Safety factor = published short-term strength / computed stress (99.5th percentile, to stay clear of mathematical corner spikes). Braces are Sitka in every row.

| Top | Bracing | mm | Bridge tilt | Belly | Top, pull | Top, squeeze | Braces, bending | Braces, worst pull across the grain |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Engelmann spruce | X | 2.9 | 0.63° | 0.56 mm | 5.1 MPa (×12.3) | 3.6 MPa (×8.6) | 8.9 MPa (×7.9) | 2.0 MPa (×1.3) |
| Ezo / Yezo spruce | X | 2.9 | 0.72° | 0.65 mm | 5.5 MPa (×12.5) | 3.8 MPa (×8.9) | 10.2 MPa (×6.9) | 2.3 MPa (×1.1) |
| Hinoki (Japanese cypress) | X | 2.9 | 0.75° | 0.68 mm | 5.4 MPa (×13.8) | 3.7 MPa (×10.5) | 10.4 MPa (×6.8) | 2.4 MPa (×1.1) |
| Honduran mahogany | X | 2.9 | 0.62° | 0.56 mm | 5.2 MPa (×15.2) | 3.6 MPa (×13.0) | 9.1 MPa (×7.7) | 2.1 MPa (×1.2) |
| Koa | X | 2.9 | 0.61° | 0.56 mm | 5.2 MPa (×16.6) | 3.6 MPa (×13.5) | 9.1 MPa (×7.8) | 2.1 MPa (×1.3) |
| European / Norway spruce | X | 2.9 | 0.71° | 0.64 mm | 5.5 MPa (×11.4) | 3.8 MPa (×9.2) | 10.1 MPa (×7.0) | 2.3 MPa (×1.1) |
| Paulownia (kiri) | X | 2.9 | 0.89° | 0.84 mm | 3.8 MPa (×9.8) | 2.5 MPa (×8.1) | 11.5 MPa (×6.1) | 2.6 MPa (×1.0) |
| Adirondack / red spruce | X | 2.9 | 0.68° | 0.61 mm | 5.8 MPa (×11.5) | 4.0 MPa (×9.5) | 9.8 MPa (×7.2) | 2.2 MPa (×1.2) |
| Sapele | X | 2.9 | 0.56° | 0.51 mm | 5.6 MPa (×18.9) | 3.9 MPa (×14.5) | 8.6 MPa (×8.2) | 2.0 MPa (×1.3) |
| Sitka spruce | X | 2.4 | 0.82° | 0.75 mm | 6.3 MPa (×11.1) | 4.5 MPa (×8.7) | 8.0 MPa (×8.8) | 2.3 MPa (×1.1) |
| Sitka spruce | X | 2.9 | 0.67° | 0.60 mm | 5.8 MPa (×12.1) | 4.1 MPa (×9.5) | 9.7 MPa (×7.2) | 2.2 MPa (×1.2) |
| Sitka spruce (finer mesh) | X | 2.9 | 0.68° | 0.62 mm | 5.7 MPa (×12.4) | 4.1 MPa (×9.4) | 6.3 MPa (×11.2) | 1.9 MPa (×1.3) |
| Sitka spruce | X | 3.3 | 0.58° | 0.51 mm | 5.3 MPa (×13.3) | 3.7 MPa (×10.3) | 9.1 MPa (×7.8) | 2.1 MPa (×1.3) |
| Western red cedar | X | 2.9 | 0.75° | 0.68 mm | 5.0 MPa (×10.4) | 3.4 MPa (×9.2) | 10.3 MPa (×6.8) | 2.4 MPa (×1.1) |
| Sitka spruce | Fan | 2.9 | 0.52° | 0.45 mm | 4.8 MPa (×14.7) | 3.0 MPa (×12.7) | 4.8 MPa (×14.7) | 0.7 MPa (×3.9) |
| Sitka spruce | Ladder | 2.9 | 1.12° | 0.74 mm | 7.5 MPa (×9.3) | 6.6 MPa (×5.9) | 5.1 MPa (×13.8) | 0.7 MPa (×3.9) |

**What this says.** The top itself is far from breaking. Two things limit an X-braced top:

- **The X joint.** Wood there is pulled across the grain to roughly 1.9–2.4 MPa, against about 2.6 MPa for Sitka. The stress sits at a sharp inside corner, so no mesh gives one true value, but the margin is thin on every mesh tried. It is the spot where builders commonly glue a cap or a cloth patch. Our procedure had left that step out; this check is why it is now there.
- **Bridge tilt.** It passes 0.8° at 2.4 mm in Sitka. Of the two, tilt is the one that shows up long before anything breaks.

**What it leaves out.** Creep: wood under steady load for decades holds only part of its short-term strength, and the sag grows. Also glue-line faults, humidity swings on top of string load, runout, knots, and spread between boards of one species, which is large.

## 3. Bending a side

A strip is modelled as 121 stations by 12 layers, with heat, moisture, softening, set and cracking. Forty automatic checks pass (`sim/tests/test_bend.cpp`).

| Behaviour | Model | Published range |
|---|---|---|
| Cold strip cracks at | radius 78–101 mm, 1.0–1.35% stretch | 0.75–1% stretch, radius 35–45 times thickness |
| Hot, damp strip cracks at | radius 48–64 mm, 1.6–2.2% stretch | 1.5–2% stretch |
| 25 N on cold wood | springs straight back | expected |
| 25 N on hot wood | keeps about 60% of the curve | no published figure found |
| Scorch, standing still | 145 s at 185 °C, 54 s at 205 °C, 12 s at 250 °C | no published figure found |

Scorch time, relaxation time, heat transfer from the iron and drying set are **our estimates**. They are marked ESTIMATE in `sim/include/kobo/Bend.h`. Bend a few scraps on a real iron and we can fit them.

## 4. The wood figures

26 of the 95 strength values have no published figure we could find, so they are left empty and shown as such. All sourced figures were read as search extracts because the source sites are blocked from this workspace. They need opening and checking at the source.

## 5. Would a beginner succeed?

With the first procedure, **no**: 20 of its 54 steps could not be done as written. The rewritten one (`docs/PROCESS.md`, 66 steps) fixes each of those, but nobody has built a guitar from it. The honest test is a person at a bench, with a luthier checking at the three points the procedure names.
