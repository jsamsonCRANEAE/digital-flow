# Audit of woods.json against second sources

Every figure here came from search extracts. I opened no page: wood-database.com and fpl.fs.usda.gov are both blocked in this session.

**No density, stiffness or shrinkage figure looks plainly wrong.** The items below need a second look, most important first.

| Species | In woods.json | Second source | Verdict |
|---|---|---|---|
| African blackwood | E 17.95 GPa | USDA 20.5; PROTA 12.1–20.6 | Within range, 12% below USDA |
| Paulownia | E 4.38 GPa | Test 3.49; Japanese table 4.9 | Wide spread, keep |
| Keyaki | E 10.73 GPa | Japanese tables 11.8 | 9% low |
| Engelmann spruce | E 9.44 GPa | USDA 8.96 (US-grown), 10.7 (Canadian) | Between the two |
| Ezo spruce | E 9.44 GPa | Japanese handbook 8.8; file also quotes 9.9–10.3 | Mid-range |
| Norway spruce | 405 kg/m³ | Review 430–470; Norwegian study 410 | Low end; fine for timber, light for some tonewood |
| Sapele | 665 kg/m³, E 12.35 | CIRAD 690, 13.96 | Within normal variation |
| Hinoki | 440 kg/m³ | Shrinkage and strength come from 410 kg/m³ samples | Mixed sources, label it |
| Gaboon ebony | 8.3 / 11.2% shrinkage | Sources disagree | Already noted in the file |

## Gaps
- Shrinkage is null for Ezo spruce and keyaki.
- Indian rosewood hardness is 10,440 N against USDA 14,100 N. This is unresolved.

## Checks that can be updated
- **Hard maple:** USDA E is 12.6 GPa and hardness 1,450 lbf. Both match.
- **Black walnut:** USDA E is 11.6 GPa and hardness 1,010 lbf. Both match.
- **Koa:** a 2014 review gives 609 kg/m³ and 10.85 GPa, close to the 610 and 10.37 listed.
- **Sapele shrinkage:** CIRAD gives 5.0 / 7.2%, which supports the 5.2 / 7.2% listed.

## Use with care
- `E_L_GPa` is uncorrected bending stiffness. The USDA handbook adds 10% to get true E_L before applying the elastic ratios. `elastic_ratios.json` says so; the FEA must do it.
- Only the Engelmann row of `elastic_ratios.json` was rechecked. It matches.
- Honduran mahogany's wood-database figures were not seen again. USDA (10.3 GPa) and CIRAD (10.79) support its stiffness.
