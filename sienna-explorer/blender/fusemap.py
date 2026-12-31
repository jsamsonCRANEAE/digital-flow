"""Writes web/assets/fuses.json: data/fuses.json with the place of every fuse in the van, so that the page can point at one.

p: the middle of the fuse or relay, a: the ways its drawing's right, its drawing's up and its front point, s: its size along these. All in van meters."""
import json
from pathlib import Path
import numpy as np
from fusebox import *

if __name__ == '__main__':
    out = json.loads(json.dumps(dict(DATA, fuses=[])))
    for f in DATA['fuses']:
        B = BOXES[f['box']]
        if f['type'] == 'A':
            s = (.0109, .0038, .0092) if f.get('lies') else (.0038, .0109, .0092)
        else:
            s = (f['size'][0] * B.k[0] - .0016, f['size'][1] * B.k[1] - .0016, .0185 if f['type'] == 'C' else .0165)
        out['fuses'].append(dict(f, p=[round(float(x), 4) for x in B.at(*f['at'], s[2] / 2)], a=[[round(float(x), 4) for x in v] for v in B.turn(f['at'][1]).T], s=[round(x, 4) for x in s]))
    row = lambda v: [round(float(x), 4) for x in v]
    for k, b in out['boxes'].items():
        B = BOXES[k]
        b['n'] = [round(float(x), 3) for x in B.n]
        for n, (x, y, w, d) in zip(b['names'], B.relays):
            h = tall(B, w, d, .0210 if k == 'dash' else .0190 if k == 'ac' else .0225)
            n.update(p=row(B.at(x, y, h / 2)), a=[row(v) for v in B.turn(y).T], s=row((w * B.k[0] - .0014, d * B.k[1] - .0014, h)))
    for n in out['apart']:                                                                  # a relay in a box of its own: the box is what the page points at
        q = next(p for p in json.loads((Path(__file__).resolve().parents[1] / 'web' / 'assets' / 'parts.json').read_text())['parts'] if p['id'] == n['part'])
        n.update(p=row(np.array(q['origin']) + (0, 0, q['size'][2] * .30)), a=[[1, 0, 0], [0, 1, 0], [0, 0, 1]], s=[.050, .080, .020])
    for n, ((y, z), (w, d, h)) in zip(out['back'], BACK):
        n.update(p=row((BACK_X - h / 2, y, z)), a=[[0, -1, 0], [0, 0, 1], [-1, 0, 0]], s=[w, d, h])
    q = Path(__file__).resolve().parents[1] / 'web' / 'assets' / 'fuses.json'
    q.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(out['fuses']), 'fuses,', q.stat().st_size, 'bytes')
