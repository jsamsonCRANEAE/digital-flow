"""Writes web/assets/fuses.json: data/fuses.json with the place of every fuse in the van, so that the page can point at one.

p: the middle of the fuse, a: the ways its drawing's right, its drawing's up and its front point, s: its size along these. All in van meters."""
import json
from fusebox import *

if __name__ == '__main__':
    out = dict(DATA, fuses=[])
    for f in DATA['fuses']:
        B = BOXES[f['box']]
        if f['type'] == 'A':
            s = (.0109, .0038, .0092) if f.get('lies') else (.0038, .0109, .0092)
        else:
            s = (f['size'][0] * B.k[0] - .0016, f['size'][1] * B.k[1] - .0016, .0185 if f['type'] == 'C' else .0165)
        out['fuses'].append(dict(f, p=[round(float(x), 4) for x in B.at(*f['at'], s[2] / 2)], a=[[round(float(x), 4) for x in v] for v in B.turn(f['at'][1]).T], s=[round(x, 4) for x in s]))
    for k, b in out['boxes'].items():
        b['n'] = [round(float(x), 3) for x in BOXES[k].n]
    q = Path(__file__).resolve().parents[1] / 'web' / 'assets' / 'fuses.json'
    q.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(len(out['fuses']), 'fuses,', q.stat().st_size, 'bytes')
