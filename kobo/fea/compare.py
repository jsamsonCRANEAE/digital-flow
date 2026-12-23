"""Fast in-game plate solver against 3D FEA, every brace pattern. python fea/compare.py  (after fea/modal.py has filled data/fea)"""
import sys, os, json
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R)
import numpy as np
from game.core import geometry as G, plate as P, woods
w = woods.elastic('sitka_spruce')
for pat in ('none', 'ladder', 'x', 'fan'):
    try: fea = json.load(open(f'{R}/data/fea/modes_{pat}.json'))['freq']
    except Exception: continue
    b = [(np.array(p) / 1e3, np.array(q) / 1e3, wd / 1e3, G.brace_height(h, pr, (np.arange(60) + .5) / 60) / 1e3, w['E_L'], w['rho']) for _, p, q, wd, h, pr in G.braces(pat)]
    r = P.solve(P.guitar_basis(), w, .0029, b, n=9)[0]; e = 100 * (r / np.array(fea) - 1)
    print(f'{pat:7s} FEA   ', *[f'{v:6.1f}' for v in fea]); print(f'{"":7s} fast  ', *[f'{v:6.1f}' for v in r]); print(f'{"":7s} % off ', *[f'{v:6.1f}' for v in e], f'  mean {np.mean(np.abs(e)):.1f}')
