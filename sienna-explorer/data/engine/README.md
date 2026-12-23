# Engine book: 1MZ-FE, one file per assembly

Facts only, in our own words, each with its source. `src` is a manual page such as `RM917E 14-58`, or a web address.

```
{ "id": "pistons", "name": "Pistons and rods",
  "applies": "which version of the engine the pages describe, and what differs on the 2003 Sienna (VVT-i)",
  "pieces": [ { "id": "ring_top", "name": "Top compression ring", "toyota": "No. 1 compression ring", "qty": 6,
                "sizes": [ { "label": "End gap", "value": "0.25-0.35", "unit": "mm", "kind": "standard|limit|nominal", "src": "RM917E 14-58" } ],
                "material": "", "about": "what it does, one plain sentence", "look": "shape details a modeler needs, from the drawings", "src": "" } ],
  "take_apart":   [ { "do": "one action in plain words", "pieces": ["ring_top"], "tool": "ring expander", "care": "", "src": "" } ],
  "put_together": [ { "do": "", "pieces": [], "tool": "", "torque": { "nm": 18, "then": "+90 deg" }, "order": "tightening order in words", "seal": "", "care": "", "src": "" } ],
  "checks": [ { "what": "", "how": "", "standard": "", "limit": "", "unit": "mm", "src": "" } ],
  "drawings": [ "RM917E 14-47" ],
  "doubts": [ "anything not confirmed, or where sources disagree" ] }
```
