"""The fuses: is the list whole, does the chain of supply make sense, and does the fuse in the van stand where the page points? Run: python3 -B tests/test_fuses.py"""
import json, pickle
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D, W, PARTS = (json.loads((ROOT / f).read_text(encoding='utf-8')) for f in ('data/fuses.json', 'web/assets/fuses.json', 'web/assets/parts.json'))
have, bad = {p['id'] for p in PARTS['parts']}, []
F = {f['n']: f for f in D['fuses']}
say = lambda ok, t: ok or bad.append(t)

# Toyota's list has 54 numbers, three of them spares; types A, B and C
say(sorted(F) == list(range(1, 55)) and len(D['fuses']) == 54, 'the numbers 1 to 54, each once')
say([n for n, f in F.items() if f['name'] == 'SPARE'] == [3, 4, 5], 'three spares')
say(all((f['type'] == 'A') == (n < 40) and (f['type'] == 'C') == (n > 51) for n, f in F.items()), 'types')
for n, f in F.items():
    say(f['type'] != 'A' or f"{f['amps']:g}" in D['colors'], f'{n}: no color for {f["amps"]} A')
    say(f['name'] == 'SPARE' or f['feeds'] or f['behind'], f'{n} feeds nothing')
    say(all(c in D['circuits'] for c in f['feeds']), f'{n}: unknown circuit')
for k, c in D['circuits'].items():
    say(set(c['parts']) <= have, f'{k}: parts that do not exist: {set(c["parts"]) - have}')
    say(any(k in f['feeds'] for f in F.values()), f'{k}: no fuse feeds it')
for k, b in D['boxes'].items():
    say({b['part'], b['fuses'], b.get('lid', b['part'])} <= have, f'box {k}: part missing')

# who stands behind whom: one parent at most, no circle, and never a bigger fuse behind a smaller one
over = {}
for n, f in F.items():
    for q in f['behind']:
        say(q not in over, f'{q} stands behind {over.get(q)} and {n}')
        over[q] = n
        say(F[q]['amps'] <= f['amps'], f'{q} ({F[q]["amps"]} A) behind the weaker {n} ({f["amps"]} A)')
for n in F:
    seen, k = {n}, n
    while k in over:
        k = over[k]
        say(k not in seen, f'circle at {n}')
        if k in seen:
            break
        seen.add(k)

# two fuses never share a place, but for the pairs that a van has either with or without the towing package
for k in D['boxes']:
    L = [f for f in D['fuses'] if f['box'] == k]
    for i, a in enumerate(L):
        for b in L[i + 1:]:
            d = np.hypot(*(np.array(a['at']) - b['at']))
            say(d > 40 or (d == 0 and {a.get('only'), b.get('only')} == {'the towing package', 'no towing package'}), f"{a['n']} and {b['n']} stand {d:.0f} apart")

# the van: at the place the page points to stands a body of the right color, as large as it says
MAT = {'tan': 'trim_tan', 'brown': 'rust', 'red': 'red_plastic', 'blue': 'blue', 'yellow': 'yellow', 'clear': 'white', 'green': 'green'}
M = {p['id']: p for m in ('bay', 'interior') for p in pickle.loads((ROOT / f'blender/cache/{m}.pkl').read_bytes())}
far = 0.
for f in W['fuses']:
    if f.get('only') == 'the towing package' or f['name'] == '':
        continue
    want = MAT[D['colors'][f"{f['amps']:g}"]] if f['type'] == 'A' else 'plastic'
    q = np.concatenate([np.asarray(m[0], float) for m in M[D['boxes'][f['box']]['fuses']]['meshes'] if want in [x for x in m if isinstance(x, str)]] or [np.zeros((0, 3))])
    u = (q - f['p']) @ np.array(f['a']).T
    q = u[(abs(u) < np.array(f['s']) / 2 + .0008).all(1)]
    if len(q) < 8:
        bad.append(f"{f['n']}: no {want} fuse where the page points")
        continue
    far = max(far, np.abs((q.max(0) + q.min(0)) / 2).max())
# relays: one name for each gray square, parts that exist, and in the van a body of the right color in its place
LOOK = {'dark gray': 'plastic', 'gray': 'dark_steel', 'black': 'black', 'brown-red': 'red_plastic', 'blue-violet': 'purple', 'green': 'green', 'pale green': 'pale_green'}
nr = 0
for k, b in W['boxes'].items():
    say(len(b['names']) == len(b['relays']), f'box {k}: {len(b["relays"])} squares, {len(b["names"])} names')
    for r in b['names']:
        say(set(r.get('parts', [])) <= have and set(r.get('c', [])) <= set(D['circuits']) and r['sure'] in ('photo', 'list', 'sheet', 'toyota', 'older', 'open'), f'relay {r["name"]}')
        q = np.concatenate([np.asarray(m[0], float) for m in M[D['boxes'][k]['fuses']]['meshes'] if LOOK[r.get('look', 'gray')] in [x for x in m if isinstance(x, str)]] or [np.zeros((0, 3))])
        u = (q - r['p']) @ np.array(r['a']).T
        u = u[(abs(u) < np.array(r['s']) / 2 + .0012).all(1)]
        if r.get('empty'):
            say(not (u[:, 2] > 0).any(), f'relay {r["name"]} ({k}): the slot should be empty')                 # its socket stays, no body above it
            continue
        say(len(u) > 7 and np.abs((u.max(0) + u.min(0)) / 2).max() < .0025, f'relay {r["name"]} ({k}): not where the page points')
        nr += 1
say(len(W['back']) == 4 and all('p' in r and set(r.get('parts', [])) <= have for r in W['back']), 'the four relays on the back')
say(far < .0015, f'a fuse stands {far * 1000:.1f} mm beside its mark')
print('\n'.join('FAIL ' + b for b in bad) or f'PASS 54 fuses, {len(D["circuits"])} circuits, {len(over)} fuses stand behind another; {nr} relays and blocks; every fuse in the van within {far * 1000:.1f} mm of its mark')
raise SystemExit(bool(bad))
