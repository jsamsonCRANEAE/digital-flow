"""No dents in the hood: python -B tests/test_hood.py [body.pkl]
Between the creases a pressed hood bulges or is flat, it is nowhere hollow. The finished mesh is laid on a grid, freed of facets, and bent the wrong way nowhere by more than a sag of a tenth of a
millimeter over 6 cm, about what a hand feels on the metal. The crease has to be one calm line as well."""
import pickle, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from geo import solid

SPAN, SAG = .06, .00012
f = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '--dent' else ROOT / 'blender' / 'cache' / 'body.pkl'
v, t, n, _ = next(p for p in pickle.load(open(f, 'rb')) if p['id'] == 'hood')['meshes'][0]
v, n = np.asarray(v, float), np.asarray(n, float).reshape(-1, 3, 3)
up = n[:, :, 2].min(1) > .15                                                    # the side that shows
i, j = np.unique(np.asarray(t)[up], return_index=True)
c, m = v[i], n[up].reshape(-1, 3)[j]
# a ledge on the inside, under the front edge, faces up as well: such points lie well below what their neighbors and the way these face say
_, k = cKDTree(c[:, :2]).query(c[:, :2], k=17)
k = k[:, 1:]
say = c[k, 2] - (m[k, :2] * (c[:, None, :2] - c[k, :2])).sum(2) / np.maximum(m[k, 2], .15)
c = c[c[:, 2] - np.median(say, 1) > -.0015]
gx, gy = np.arange(-.80, .12, .003), np.arange(-.60, .6001, .003)
X, Y = np.meshgrid(gx, gy, indexing='ij')
# several points of the mesh can lie over each other at the rim: the upper one counts
c = c[np.argsort(-c[:, 2])]
_, i = np.unique(np.round(c[:, :2] / .0004), axis=0, return_index=True)
Z = LinearNDInterpolator(c[i, :2], c[i, 2])(X, Y)
ok = np.isfinite(Z)
z = np.where(ok, Z, 0)
w = gaussian_filter(ok.astype(float), 3)
S = gaussian_filter(z, 3) / np.maximum(w, 1e-6)
sure = w > .999
if '--dent' in sys.argv:                                                        # does the test see one? A round dent, .5 mm deep and 8 cm wide
    S = S - .0005 * np.exp(-((X + .40)**2 + (Y - .15)**2) / (2 * .02**2))
k = int(SPAN / 2 / .003)
bad, worst = np.zeros(X.shape, bool), 0.
inner = np.abs(Y) < np.interp(X, (-.76, -.72, -.66, -.50, -.30, .12), (.33, .385, .405, .455, .515, .515))         # well inside the creases
for dx, dy in ((k, 0), (0, k), (round(k * .7), round(k * .7)), (round(k * .7), -round(k * .7))):
    a, b = np.roll(S, (dx, dy), (0, 1)), np.roll(S, (-dx, -dy), (0, 1))
    good = sure & np.roll(sure, (dx, dy), (0, 1)) & np.roll(sure, (-dx, -dy), (0, 1)) & inner
    good[:k] = good[-k:] = good[:, :k] = good[:, -k:] = False
    sag = np.where(good, (a + b) / 2 - S, -1)                                       # above zero: the sheet hangs through between two points 6 cm apart
    worst = max(worst, sag.max())
    bad |= sag > SAG
at = [f'x {X[q]:.2f} y {Y[q]:.2f}' for q in zip(*np.nonzero(bad))][::max(1, bad.sum() // 6)]
print(f'hollow by at most {max(worst, 0) * 1000:.2f} mm over {SPAN * 100:.0f} cm, {bad.sum() * 9e-2:.0f} cm2 of the middle beyond {SAG * 1000:.2f} mm', at)
assert not bad.any(), 'the hood has a dent'
print('ok')
