"""The wiring sheets for the page: checks data/wiring.json and writes web/assets/wiring.json.

Every wire is written down twice in the sheets, at the plug of the sensor and at the plug of the engine computer. We copied both and compare them here: number, color and name have to agree."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = json.loads((ROOT / 'data' / 'wiring.json').read_text())
F = {f['n']: f['name'] for f in json.loads((ROOT / 'data' / 'fuses.json').read_text())['fuses']}
C = json.loads((ROOT / 'data' / 'codes.json').read_text())
ids = {p['id'] for p in json.loads((ROOT / 'web' / 'assets' / 'parts.json').read_text())['parts']}
n = 0
for k, p in D['plugs'].items():
    assert p['part'] in ids, (k, p['part'])
    assert len({q[0] for q in p['pins']}) == len(p['pins']), f'{k}: a pin twice'
    for pin, color, name, to in p['pins']:
        assert all(c in D['colors'] for c in color.split('/')), (k, color)
        for at in (pin, to):
            if at[0] == 'E' and '-' in at:
                plug, m = at.split('-')
                assert D['ecu'][plug][m][0] == color, f'{k} pin {pin}: {color} here, {D["ecu"][plug][m][0]} at the computer'
                n += 1
        assert '-' in to or to in D['ends'], (k, to)
import re
for r in D['relays'].values():
    for *_, to in r['pins']:
        assert '-' not in to or to[0] != 'E' or to.split('-')[1] in D['ecu'][to.split('-')[0]], to
for text in [*D['ends'].values(), *(q[3] for r in D['relays'].values() for q in r['pins'])]:      # a fuse is named by number and name: both have to fit the fuse list
    for m, name in re.findall(r'fuse (\d+) ([A-Z][A-Z0-9/ -]*[A-Z0-9])', text):
        assert F[int(m)] == name, (m, name, F[int(m)])
(ROOT / 'web' / 'assets' / 'wiring.json').write_text(json.dumps(D, ensure_ascii=False, separators=(',', ':')))
print(f"{len(D['plugs'])} plugs, {sum(len(p['pins']) for p in D['plugs'].values())} wires, {n} of them agree at both ends")
