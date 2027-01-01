"""The large outer sheets have exactly the openings they should have. A thin sheet cut from a fine grid can get pinholes that no picture shows until light falls through them.
Counted are the openings that go right through a solid (its genus): python -B tests/test_holes.py"""
import pickle, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from geo import solid

WANT = {'hood': (0, 'a closed sheet'), 'bumper_f': (6, 'the air intake, parted by five ribs'), 'bumper_r': (0, 'a closed cover'), 'grille': (3, 'two halves of the middle gap and the lower gap; the upper one is open to the hood'),
        'fender_r': (1, 'the hole of the antenna'), 'fender_l': (0, 'a closed sheet')}
parts = {p['id']: p for p in pickle.load(open(ROOT / 'blender' / 'cache' / 'body.pkl', 'rb'))}
bad = []
for n, (g, why) in WANT.items():
    v, t, _, kind = parts[n]['meshes'][0]
    m = solid(v, t)
    got = m.genus(), len(m.decompose())
    print(f'{n:10s} {got[0]} openings, {got[1]} body: {why}')
    if got != (g, 1):
        bad.append(f'{n}: {got[0]} openings in {got[1]} bodies, expected {g} in one ({why})')
assert not bad, '\n'.join(bad)
print('ok')
