"""The plant's shapes and facts hold together. Run: python3 -B tests/test_plant.py"""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'factory')
shell, plant = (json.load(open(os.path.join(D, f))) for f in ('shell.json', 'plant.json'))
ok = bad = 0


def check(name, good, note=''):
    global ok, bad
    ok, bad = ok + bool(good), bad + (not good)
    print(('PASS ' if good else 'FAIL ') + name + (f'  ({note})' if note else ''))


def area(r):
    return abs(sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))) / 2


S = shell['shapes']
sq = sum(p[0] == q[0] or p[1] == q[1] for s in S for p, q in zip(s['poly'], s['poly'][1:] + s['poly'][:1]))
n = sum(len(s['poly']) for s in S)
check('every wall is square to the plant', sq == n, f'{sq} of {n}')
off = [round(1 - (area(s['poly']) - sum(map(area, s['holes']))) / s['area'], 3) for s in S]
check('stored areas match the outlines', max(map(abs, off)) < .05, f'worst {max(map(abs, off)):.1%}')
check('roofs are between 3 and 40 m above ground', all(3 < s['above_ground'] < 40 for s in S), f"{min(s['above_ground'] for s in S)} to {max(s['above_ground'] for s in S)}")
main = sum(b['floor_area_m2'] for b in shell['buildings'].values())
total = sum(s['area'] for s in S) * 10.7639 / 1e6
check('total roof is near the published floor area', 7 < total < 8.6, f'{total:.2f} million sq ft against 8.1 million published in 2017')
check('the nine main buildings are named', len(shell['buildings']) == 9 and main > 5e5, f'{main} m2')
F = plant['facts']
check('every fact has a known class', all(f['cls'] in ('documented', 'worked out', 'estimated') for f in F), str(len(F)))
check('documented and worked out facts name a source', all(f['src'] for f in F if f['cls'] != 'estimated'))
check('worked out facts give the reason', all(f.get('why') for f in F if f['cls'] == 'worked out'))
check('every source is listed with an address', all(s in plant['sources'] for f in F for s in f['src']) and all(s.get('url', '').startswith('https://') for s in plant['sources'].values()))
check('building tables agree', plant['buildings'] == shell['buildings'])
print(f'{ok} passed, {bad} failed')
raise SystemExit(bad > 0)
