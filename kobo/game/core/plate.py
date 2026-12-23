"""Vibration of a braced soundboard.

Rayleigh-Ritz on a thin orthotropic plate, grain along y, Legendre polynomial basis. Free edges come naturally;
gluing the plate to the sides is a stiff spring along the rim. Each brace adds bending stiffness, twisting stiffness and
mass along its line. Cross-checked against 3D solid FEA in fea/soundboard.py (see docs/VERIFICATION.md).
Assumptions, stated so they can be argued with: thin-plate theory, no shear or rotary inertia, and a brace borrows a
50 mm strip of plate when its neutral axis is found.
"""
import numpy as np
from . import geometry as G

STRIP = 0.050
G_BRACE = 0.0625       # shear modulus of a spruce brace over its E_L, mean of G_LR and G_LT for Sitka


def _legendre(n, x):
    """P_k(x) and its first two derivatives for k = 0..n."""
    P, D, S = (np.zeros((n + 1,) + x.shape) for _ in range(3))
    P[0] = 1
    if n:
        P[1], D[1] = x, 1
    for k in range(1, n):
        P[k + 1] = ((2 * k + 1) * x * P[k] - k * P[k - 1]) / (k + 1)
        D[k + 1] = D[k - 1] + (2 * k + 1) * P[k]
        S[k + 1] = S[k - 1] + (2 * k + 1) * D[k]
    return P, D, S


class Basis:
    def __init__(self, poly_m, order=13, hole=None):
        self.poly = poly_m
        lo, hi = poly_m.min(0), poly_m.max(0)
        self.c, self.s = (lo + hi) / 2, (hi - lo) / 2
        self.ij = [(i, j) for i in range(order + 1) for j in range(order + 1 - i)]
        self.order = order
        nx, ny = 96, 124
        gx = (np.arange(nx) + .5) / nx * 2 - 1
        gy = (np.arange(ny) + .5) / ny * 2 - 1
        X, Y = [a.ravel() for a in np.meshgrid(gx, gy)]
        px, py = X * self.s[0] + self.c[0], Y * self.s[1] + self.c[1]
        k = G.inside(px, py, poly_m)
        if hole:
            k &= np.hypot(px - hole[0], py - hole[1]) > hole[2]
        self.px, self.py = px[k], py[k]
        self.dA = 4 * self.s[0] * self.s[1] / (nx * ny)
        f = self.at(self.px, self.py)
        a = self.dA
        self.M0 = f['w'] @ f['w'].T * a
        self.Kxx = f['xx'] @ f['xx'].T * a
        c = f['xx'] @ f['yy'].T * a
        self.Kxy = c + c.T
        self.Kyy = f['yy'] @ f['yy'].T * a
        self.Ktt = 4 * f['xy'] @ f['xy'].T * a
        self.W = f['w']
        self.vol = self.W.sum(1) * a               # volume displaced by each basis function
        e = np.roll(poly_m, -1, 0) - poly_m
        L = np.linalg.norm(e, axis=1)
        mid = poly_m + e / 2
        fr = self.at(mid[:, 0], mid[:, 1])
        n = np.c_[e[:, 1], -e[:, 0]] / L[:, None]
        slope = fr['x'] * n[:, 0] + fr['y'] * n[:, 1]
        self.Rim, self.RimRot = (fr['w'] * L) @ fr['w'].T, (slope * L) @ slope.T

    def at(self, x, y):
        sx, sy = self.s
        P, D, S = _legendre(self.order, (np.asarray(x) - self.c[0]) / sx)
        Q, E, T = _legendre(self.order, (np.asarray(y) - self.c[1]) / sy)
        i, j = np.array(self.ij).T
        return dict(w=P[i] * Q[j], x=D[i] * Q[j] / sx, y=P[i] * E[j] / sy, xx=S[i] * Q[j] / sx ** 2, yy=P[i] * T[j] / sy ** 2, xy=D[i] * E[j] / (sx * sy))


_cache = {}


def guitar_basis():
    if 'g' not in _cache:
        _cache['g'] = Basis(G.outline(240) / 1000, hole=(0, G.HOLE_Y / 1000, G.HOLE_R / 1000))
    return _cache['g']


def eigh_general(K, M):
    L = np.linalg.cholesky(M)
    A = np.linalg.solve(L, np.linalg.solve(L, K).T)
    lam, v = np.linalg.eigh((A + A.T) / 2)
    return lam, np.linalg.solve(L.T, v)


def solve(basis, wood, h, braces=(), rim=0.0, rim_rot=0.0, n=12, point_mass=()):
    """wood: E_L, E_R, G_LR in Pa, nu_LR, rho. h in m. braces: (p0, p1, width, heights array, E, rho) in m.

    Returns natural frequencies in Hz (rigid-body motion dropped) and mode vectors scaled to unit modal mass.
    """
    nu_rl = wood['nu_LR'] * wood['E_R'] / wood['E_L']
    d = h ** 3 / 12 / (1 - wood['nu_LR'] * nu_rl)
    K = wood['E_R'] * d * basis.Kxx + wood['nu_LR'] * wood['E_R'] * d * basis.Kxy + wood['E_L'] * d * basis.Kyy + wood['G_LR'] * h ** 3 / 12 * basis.Ktt
    M = wood['rho'] * h * basis.M0
    for p0, p1, b, hs, E, rho in braces:
        p0, p1, hs = np.asarray(p0), np.asarray(p1), np.asarray(hs)
        L = np.linalg.norm(p1 - p0)
        t = (np.arange(len(hs)) + .5) / len(hs)
        q = p0 + (p1 - p0) * t[:, None]
        f = basis.at(q[:, 0], q[:, 1])
        tx, ty = (p1 - p0) / L
        curv = tx * tx * f['xx'] + 2 * tx * ty * f['xy'] + ty * ty * f['yy']
        Ep = wood['E_R'] * tx ** 4 + wood['E_L'] * ty ** 4 + (4 * wood['G_LR'] + 2 * wood['nu_LR'] * wood['E_R']) * (tx * ty) ** 2
        Ab, Ap = E * b * hs, Ep * STRIP * h
        z = Ab * (hs + h) / 2 / (Ab + Ap)          # neutral axis, up from the plate's mid-surface
        EI = E * b * hs ** 3 / 12 + Ab * ((hs + h) / 2 - z) ** 2 + Ap * z ** 2
        ds = L / len(hs)
        K = K + (curv * EI * ds) @ curv.T
        # Twist. For ladder bracing this triples the plate's own resistance; leaving it out halves the lowest mode.
        twist = tx * ty * (f['yy'] - f['xx']) + (tx * tx - ty * ty) * f['xy']
        a_, b_ = np.maximum(b, hs), np.minimum(b, hs)
        J = a_ * b_ ** 3 * (1 / 3 - .21 * b_ / a_ * (1 - (b_ / a_) ** 4 / 12))
        K = K + (twist * G_BRACE * E * J * ds) @ twist.T
        M = M + (f['w'] * rho * b * hs * ds) @ f['w'].T
    for x, y, m in point_mass:
        f = basis.at(np.array([x]), np.array([y]))['w']
        M = M + m * f @ f.T
    if rim:
        K = K + rim * basis.Rim + rim_rot * basis.RimRot
    lam, v = eigh_general(K, M)
    s = 0 if rim else 3
    return np.sqrt(np.clip(lam[s:s + n], 0, None)) / (2 * np.pi), v[:, s:s + n]


def helmholtz_pair(basis, f_top, v_top, volume, hole_r=G.HOLE_R / 1000, thickness=0.003, rho=1.2, c=343.0):
    """Couple the lowest top mode to the air in the hole. Returns the A0 and T(1,1) frequencies of the closed box."""
    S = np.pi * hole_r ** 2
    ma = rho * S * (thickness + 1.7 * hole_r)
    Ap = v_top @ basis.vol                         # unit modal mass, so this is area per sqrt(kg)
    k = rho * c * c / volume
    A = np.array([[(2 * np.pi * f_top) ** 2 + k * Ap ** 2, k * Ap * S / np.sqrt(ma)], [k * Ap * S / np.sqrt(ma), k * S * S / ma]])
    return np.sqrt(np.linalg.eigvalsh(A)) / (2 * np.pi)
