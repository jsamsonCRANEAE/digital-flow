# Does the wood matter? Evidence notes

Read from search extracts; the papers could not be opened directly in this session.

## Backs and sides: blind tests

**Carcagno, Bucknall, Woodhouse, Fritz and Plack, JASA 144(6), 3533-3547 (2018).** Fylde Guitars built six steel-string guitars to one design with Sitka tops. Only the back and side wood changed: Brazilian rosewood, Indian rosewood, mahogany, maple, sapele, walnut.

- 52 guitarists played them wearing welder's goggles. Overall quality ratings were very similar; estimated differences were about 0.02-6.2% of the scale, none credibly different from zero.
- 31 guitarists took an ABX test and could not easily tell the guitars apart by sound or feel.
- Bridge admittance differed slightly, mostly from build variation rather than wood. The Brazilian guitar sat mid-range on every measure.
- Limits: six guitars, one maker, one model, solid woods only, minutes of playing. Test-retest correlation was low, so individual preferences may be hidden.

The authors say the back wood has a "marginal" effect, not none. The press release's "negligible" is stronger than the paper.
https://eprints.lancs.ac.uk/id/eprint/129434/1/JASA_03561_R1.pdf
https://pubs.aip.org/asa/jasa/article/144/6/3533/994108/

**Leonardo Guitar Research Project.** Fifteen matched classical guitars, tropical and non-tropical. Blind preference split about 50:50; sighted preference was about 75:25 for tropical. The project promotes non-tropical woods, and I found no peer-reviewed analysis.
https://sites.google.com/site/leonardoguitarresearch/

**For the simulator:** let back species change looks, weight, working and price a lot, and sound only slightly.

## Tops: why sqrt(E/rho^3)

Thin each candidate top until its modes fall at the same frequencies. Thickness then scales as sqrt(rho/E), so a stiff, light wood reaches the target with less mass. Put that thickness into the bridge-admittance formula and loudness scales with sqrt(E/rho^3), which equals sound speed divided by density (c/rho). Density counts far more than stiffness.
https://euphonics.org/5-2-1-merit-index-for-soundboard-material-selection/

Computed from woods.json, in m4/(kg s):

| Top | c/rho |
|---|---|
| Paulownia | 14.1 |
| Engelmann | 12.9 |
| Western red cedar | 12.3 |
| Norway spruce | 12.1 |
| Sitka | 12.0 |
| Ezo | 11.7 |
| Red spruce | 11.4 |
| Hinoki | 10.2 |
| Mahogany | 7.0 |
| Indian rosewood | 4.4 |

Cautions:

- Balsa wins on this index but is too fragile. Strength and dent resistance also matter.
- The index ignores damping and cross-grain stiffness.
- The species gaps are small. Trevor Gore argues that variation within a species makes choosing by species name less important than measuring each board and thicknessing to suit.
https://goreguitars.com.au/wp/wp-content/uploads/2021/existing/POMA_paper.pdf
https://goreguitars.com.au/innovation/
