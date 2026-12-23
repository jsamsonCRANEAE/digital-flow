"""The reference frame: every material in one picture. Other scenes should look as if they were shot in the same room."""
import kit as K
import numpy as np

K.reset()
K.sky(); K.sun()
g = K.Ground(x=(-6, 6), y=(-3.4, 6.5), step=0.025)
stones = [(-1.7, 0.6, 0.62, 1.1), (0.9, 1.9, 0.42, 0.75), (2.7, 0.2, 0.34, 0.6)]
h = np.zeros_like(g.X); w = np.zeros_like(g.X)
for x, y, r, _ in stones:
    d = np.hypot(g.X - x, g.Y - y); near = 1 / (1 + np.exp((d - r - 1.1) / 0.05)); h = np.where(near > w, np.sin((d - r) * 2 * np.pi / 0.22) * near, h); w = np.maximum(w, near)
h = (h + (1 - w) * np.sin(g.Y * 2 * np.pi / 0.22)) * 0.030
g.set(h)
obs = []
for x, y, r, t in stones:
    o = K.knob(f'k{x}', r, t); o.location = (x, y, -0.02); obs.append(o)
path = K.smooth_path([(-7, 1.6, 0.6), (-4, 1.25, 0.42), (-1.75, 1.02, 0.52), (-0.4, 1.45, 0.34), (0.88, 2.18, 0.35), (2.0, 1.1, 0.2), (2.72, 0.44, 0.28), (4.4, 0.9, 0.3), (8, 1.8, 0.7)])
m = K.flow(); K.set_flow(m, 0.42); K.tube('wire', path, 0.045, m)
K.camera((0.4, -6.6, 5.0), (0.35, 0.75, 0.15), 50, 2.8, (-0.4, 0.9, 0.4))
K.still(K.arg('--out', K.OUT + '/style.png'))
if '--time' in __import__('sys').argv: K.set_flow(m, 0.5); g.set(h * 1.01); K.still(K.OUT + '/style2.png')
