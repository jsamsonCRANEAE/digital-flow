import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from game.core import plate as P, geometry as G


def square(a=1.0):
    n = 40
    t = np.linspace(0, a, n, endpoint=False)
    z, o = np.zeros(n), np.full(n, a)
    return np.vstack([np.c_[t, z], np.c_[o, t], np.c_[a - t, o], np.c_[z, a - t]])


ISO = dict(E_L=7e10, E_R=7e10, G_LR=7e10 / 2.6, nu_LR=.3, rho=2700)


def lam(rim=0, rot=0, h=.005):
    f, _ = P.solve(P.Basis(square(), order=12), ISO, h, rim=rim, rim_rot=rot)
    D = 7e10 * h ** 3 / 12 / .91
    return 2 * np.pi * f * np.sqrt(2700 * h / D)


def test_free_square_plate_matches_leissa():
    # Leissa, NASA SP-160: completely free square plate, nu = 0.3
    assert np.allclose(lam()[:3], [13.49, 19.79, 24.43], rtol=.015)


def test_simply_supported_square_plate_is_exact():
    assert np.allclose(lam(rim=1e9)[:4], np.pi ** 2 * np.array([2, 5, 5, 8]), rtol=.02)


def test_outline_is_symmetric_and_sized():
    o = G.outline(480)
    assert abs(np.ptp(o[:, 0]) - 383) < 3 and abs(np.ptp(o[:, 1]) - 495) < 1.5
    assert np.allclose(o[1:240, 0], -o[241:, 0][::-1], atol=.3)


def test_twelfth_fret_halves_the_string():
    assert abs(G.fret_y(12) - G.SCALE / 2) < 1e-9
