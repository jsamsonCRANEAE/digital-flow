"""Sculpts Grandfather Hill, the mountain behind the hollow: the long slope, its side path, the jumps, the forest round it and the land far off.
Usage: peak.py <heights of the hollow, 221 x 221 f32> <peak.dat> [preview.png]
Everything the game needs to know comes out as data (see Peak in scripts/peak.gd), so nothing has to be computed twice."""
import sys, json, gzip, numpy as np
from scipy import ndimage as nd
N, STEP, ORG, HOME, REACH = 221, .8, -88., (0., -6.), 60.
H = np.fromfile(sys.argv[1], np.float32).reshape(N, N).astype(float); out = sys.argv[2]
X0, X1, Z0, Z1 = -8., 88., -504., -56.                       # the piece of land the slope lies in
S0 = -50.                                                     # where the slope ends; s counts metres up from here
TOP = 454.
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
SHEETS = {}
def sheet(seed, k):
    if (seed, k) not in SHEETS: g = nd.gaussian_filter(np.random.default_rng([seed, k]).normal(size=(512, 512)), 6, mode='wrap'); SHEETS[seed, k] = g / g.std()
    return SHEETS[seed, k]
def noise(x, z, f, seed, octaves=3):
    o = 0; a = 1; tot = 0
    for k in range(octaves):
        g = sheet(seed, k); n = g.shape[0]; u = (x * f * 2 ** k * 8 + 100) % n; v = (z * f * 2 ** k * 8 + 50) % n
        o = o + a * nd.map_coordinates(g, [v, u], order=1, mode='grid-wrap'); tot += a; a *= .5
    return o / tot

# ------------------------------------------------------------------ the line down
grade = [(0, .00), (22, .02), (36, .13), (70, .20), (108, .22), (114, .09), (134, .09), (142, .26), (190, .27), (198, .12), (214, .12), (222, .29), (274, .30), (282, .10), (300, .10), (308, .25), (362, .27), (370, .22), (402, .24), (416, .17), (428, .03), (436, .0), (600, .0)]
sv = np.arange(0, 560, .5); gv = nd.gaussian_filter1d(np.interp(sv, *zip(*grade)), 4); pv = np.concatenate([[0], np.cumsum((gv[1:] + gv[:-1]) * .25)])
P = lambda s: np.interp(s, sv, pv)
def centre(s): w = ss(20, 70, s) * ss(430, 385, s); return 27 + w * (11.5 * np.sin((s - 26) / 25.5) + 2.5 * np.sin(s / 11.7)) + 1 * ss(60, 0, s) + 10 * ss(80, 25, s)      # out between Big Hill and the lift
def half(s): return 8.5 + 2.2 * np.sin(s / 31. + 1) + 6 * ss(44, 8, s) + 7 * ss(408, 440, s)
ca = centre(sv); dca = np.gradient(ca, sv); bend = nd.gaussian_filter1d(np.gradient(dca, sv), 10)
# the Pine Alley: leaves the run where it swings away, and comes back further down. Narrow, and quicker if you dare
AL = (172., 262.)
def alley(s): t = np.clip((s - AL[0]) / (AL[1] - AL[0]), 0, 1); return centre(AL[0]) * (1 - t) + centre(AL[1]) * t + np.sin(np.pi * t) * (-15.0) + 2.2 * np.sin(t * 17) * np.sin(np.pi * t)
# jumps: where, how far from the middle, how high, how wide, how long the ramp is
JUMPS = [(88, 0.0, 1.9, 3.4, 9.), (152, 3.0, 1.4, 2.6, 7.5), (232, -1.5, 2.5, 3.4, 10.5), (322, -3.0, 1.6, 2.6, 8.), (350, 3.0, 1.9, 2.8, 9.), (120, -3.5, 1.5, 2.4, 7.5), (262, 4.2, 2.0, 2.8, 9.), (376, -3.0, 1.5, 2.6, 7.5)]
ROLLS = [(284, .55), (291, .6), (298, .5)]
def base(x, z): # the hollow where it is the hollow; further off a mountain of its own, and hills all round
    u = np.clip((x - ORG) / STEP, 0, N - 1); v = np.clip((z - ORG) / STEP, 0, N - 1); h = nd.map_coordinates(H, [v, u], order=1)
    off = np.hypot(np.maximum(0, np.abs(x) - 88), np.maximum(0, np.abs(z) - 88)); d = np.hypot(x - HOME[0], z - HOME[1])
    hills = 14 + 9 * noise(x, z, .0016, 5) * ss(88, 260, d) + 3.2 * noise(x, z, .008, 6) + 34 * ss(420, 900, d) * (1 + .5 * noise(x, z, .0011, 9))
    s = S0 - z; back = P(np.clip(s, 0, TOP)) + 26 * ss(TOP + 4, TOP + 60, s) - 110 * ss(TOP + 60, TOP + 420, s); side = np.maximum(0, np.abs(x - 40) - 46)
    hill = (back + 1.0) * np.exp(-(side / (70 + .20 * np.clip(s, 0, 500))) ** 2) + 1.5 * noise(x, z, .012, 7)
    far = np.logaddexp(hills / 5, hill / 5) * 5
    return h + (far - h) * ss(0, 34, off)
def shape(x, z):
    b = base(x, z); s = S0 - z; c = centre(np.clip(s, 0, TOP)); w = half(s); q = x - c; a = np.abs(q); g = np.interp(s, sv, bend)
    small = .16 * noise(x, z, .05, 8) * ss(30, 60, s) * ss(430, 400, s)
    run = P(np.clip(s, 0, TOP)) + small + (lambda b: np.where(b > 0, b, b * .25))(np.clip(q, -14, 14) * -g * 6.5) * ss(30, 60, s)                                       # leans into the bend
    out_ = np.maximum(0, a - w); run = run + 2.5 * (1 - np.exp(-(out_ / 5.5) ** 2)) + .10 * np.maximum(0, out_ - 6)               # a gully: it leads you back by itself
    for js, jq, jh, jw, jl in JUMPS:
        t = (js + jl - s) / jl; up = np.where((t > 0) & (t <= 1), jh * t * t * (2.0 - t), 0) + np.where((t > 1) & (t < 1.13), jh * (1 - (t - 1) / .13), 0)      # s falls as you ride down
        run = run + up * ss(jw + 1.0, jw, np.abs(q - jq))
    for rs, rh in ROLLS: run = run + rh * np.exp(-((s - rs) / 1.7) ** 2) * ss(w + 1, w - 3, a)
    ta = np.clip((s - AL[0]) / (AL[1] - AL[0]), 0, 1); qa = np.abs(x - alley(s)); ins = ss(AL[0] - 1, AL[0] + 8, s) * ss(AL[1] + 1, AL[1] - 8, s)
    lane = P(np.clip(s, 0, TOP)) + .9 * np.sin(s / 6.5) * .35 * np.sin(np.pi * ta) + 1.6 * (1 - np.exp(-(np.maximum(0, qa - 2.6) / 2.6) ** 2))
    k = ss(6.5, 2.6, qa) * ins * ss(w - 1, w + 2, a); run = run * (1 - k) + lane * k
    # how far the land belongs to the run: all of it between the trees, and then it turns into the forest floor
    m = ss(w + 26, w + 7, a) * ss(-22, -2, s) * ss(TOP + 30, TOP + 8, s); m = np.maximum(m, ss(9, 4, qa) * ins)
    h = b + (np.minimum(run, run * .0 + np.maximum(run, b * .0 + run)) - b) * m
    # the yard in front of the lift, and the lane it goes up in
    yard = np.maximum(np.abs(x - 42) - 17, np.abs(z + 42) - 9); ky = ss(9, 0, yard); h = h * (1 - ky) + (.02 * np.maximum(0, x - 40)) * ky
    lx = LB[0] + (LT[0] - LB[0]) * np.clip((z - LB[1]) / (LT[1] - LB[1]), 0, 1); kl = ss(7, 2.5, np.abs(x - lx)) * ss(LB[1] + 4, LB[1] - 8, z) * ss(TOP + 6, TOP - 6, s); fl = np.maximum(P(np.clip(s, 0, TOP)) + 1.2 * ss(40, 90, s), 0) * ss(0, 30, s)
    h = h * (1 - kl * .8) + np.minimum(h, fl + 2.5) * kl * .8
    # up at the top: a broad terrace from the lift to the start, tilted just enough that you slide there by yourself
    ter = np.maximum(np.maximum(20 - x, x - LT[0] - 7), np.maximum(422 - s, s - 451)); kt = ss(10, 0, ter) * ss(0, 9, x - c - 6); h = h * (1 - kt) + (P(430.) + .055 * np.maximum(0, x - c - 8) - .9 * ss(440, 422, s) * ss(40, 20, x - c)) * kt
    # Big Hill was here first: it keeps its shape, and the run leans against its side
    old = ss(29, 19, x) * ss(-112, -76, z); return h * (1 - old) + b * old
LB, LT = (55., -45.), (64., -488.)                              # the lift: where it starts and where it ends
xs = X0 + STEP * np.arange(int(round((X1 - X0) / STEP)) + 1); zs = Z0 + STEP * np.arange(int(round((Z1 - Z0) / STEP)) + 1)
gx, gz = np.meshgrid(xs, zs); H2 = shape(gx, gz)
hx = ORG + STEP * np.arange(N); ax, az = np.meshgrid(hx, hx); new = shape(ax, az); keep = ss(X0 - 2, X0 + 10, ax) * ss(-22, -30, az); HN = H + (new - H) * keep
# the two meet on shared points: the strip they have in common is the same land
j0 = int(round((Z1 - -88) / STEP)); i0 = int(round((X0 - ORG) / STEP)); H2[-j0 - 1:, :] = HN[:j0 + 1, i0:i0 + len(xs)]
for k in range(1, 9): w = 1 - k / 9; H2[-j0 - 1 - k, :] += (HN[0, i0:i0 + len(xs)] - H2[-j0 - 1 - k, :]) * w * .6      # and no step where the second one goes on alone

def at(x, z): # as the game will read it
    f = lambda A, x0, z0: nd.map_coordinates(A, [(np.atleast_1d(z) - z0) / STEP, (np.atleast_1d(x) - x0) / STEP], order=1, mode='nearest')
    return np.where(np.atleast_1d(z) < -72, f(H2, X0, Z0), f(HN, ORG, ORG))

# ------------------------------------------------------------------ what stands where
r = np.random.default_rng(3); trees = []; cell = {}
def free(x, z, gap):
    i, j = int(x // 4), int(z // 4); return all((x - a) ** 2 + (z - b) ** 2 > gap * gap for di in (-1, 0, 1) for dj in (-1, 0, 1) for a, b in cell.get((i + di, j + dj), ()))
cx = r.uniform(X0 + 1, X1 - 1, 60000); cz = r.uniform(Z0 + 2, -52, 60000); s = S0 - cz; w = half(s); a = np.abs(cx - centre(np.clip(s, 0, TOP))); qa = np.where((s > AL[0] - 6) & (s < AL[1] + 6), np.abs(cx - alley(s)), 99.)
lx = LB[0] + (LT[0] - LB[0]) * np.clip((cz - LB[1]) / (LT[1] - LB[1]), 0, 1); edge = (a < w + 9) | (qa < 7); dice = r.random((60000, 4))
no = (np.hypot(cx, cz + 6) < 63) | (a < w + 3.2) | (qa < 3.9) | (np.abs(cx - lx) < 4.2) | ((s > 414) & (cx > 6) & (cx < LT[0] + 9) & (s < TOP + 3)) | ((s < 26) & (cx < 64)) | (~edge & (dice[:, 0] < .25))
for n in np.flatnonzero(~no):
    x, z, e = float(cx[n]), float(cz[n]), edge[n]
    if not free(x, z, 2.9 if e else 4.0 + 1.5 * dice[n, 1]): continue
    cell.setdefault((int(x // 4), int(z // 4)), []).append((x, z)); trees.append((x, z, (.9 + .6 * dice[n, 2]) if e else 1.0 + dice[n, 2], int(dice[n, 3] * 4), dice[n, 1]))
trees = np.array(trees, np.float32)
# flags: pairs down the line, closer where it is steep
gates = []; s = 402.
while s > 40:
    if all(abs(s - j[0]) > 9 or abs(j[1]) > 2 for j in JUMPS) and not 281 < s < 301:
        q = float(np.clip(5.2 * np.sin(s * .11 + 1.0), -half(s) + 4, half(s) - 4)); gates.append((s, float(centre(s) + q)))
    s -= 21.
lamps = [(float(s_), float(centre(s_) + sd * (half(s_) + 2.2))) for s_, sd in zip(np.arange(30, 440, 26.), [1, -1] * 20)]
towers = [(float(LB[0] + (LT[0] - LB[0]) * t), float(LB[1] + (LT[1] - LB[1]) * t)) for t in np.linspace(0, 1, 15)[1:-1]]
line = [[float(q), float(centre(q)), float(half(q)), float(P(q))] for q in np.arange(0, TOP + 1, 2.)]
# far land: 6 m cells all round, left out where there is something finer
FX, FZ, FS = (-420., 510.), (-900., 420.), 6.
fx = np.arange(FX[0], FX[1], FS); fz = np.arange(FZ[0], FZ[1], FS); qx, qz = np.meshgrid(fx + FS / 2, fz + FS / 2); F = base(qx, qz)
hole = ((np.abs(qx) < 88) & (np.abs(qz) < 88)) | ((qx > X0) & (qx < X1) & (qz > Z0) & (qz < 0)); F[hole] = np.nan
x = r.uniform(-300, 380, 26000); z = r.uniform(-700, 300, 26000); d = np.hypot(x, z + 6); dm = np.where(z < 0, np.maximum(0, np.abs(x - 40) - 48), 999)
ok = ~(((np.abs(x) < 90) & (np.abs(z) < 90)) | ((x > X0 - 1) & (x < X1 + 1) & (z > Z0 - 1) & (z < 0))) & (r.random(26000) < np.exp(-np.minimum(np.where(z > -88, d - 88, 999), dm) / 90.) * .9 + .06); x, z = x[ok], z[ok]
wood = np.stack([x, z, r.uniform(1.3, 2.4, len(x)), r.integers(0, 4, len(x)).astype(float), base(x, z), r.random(len(x))], 1)
parts = {'h': H2, 'home': HN, 'trees': trees, 'far': F, 'wood': wood}
info = {'nx': len(xs), 'nz': len(zs), 'top': TOP, 'line': line, 'alley': [[float(q), float(alley(q))] for q in np.arange(AL[0], AL[1] + 1, 2.)], 'slope': float(P(TOP) / TOP),
  'jumps': [[j[0], float(centre(j[0]) + j[1]), j[2], j[3], j[4]] for j in JUMPS], 'gates': gates, 'lamps': lamps, 'towers': towers, 'lift': [*LB, *LT], 'far': [FX[0], FZ[0], FS, len(fx), len(fz)], 'parts': [[k, int(v.size)] for k, v in parts.items()]}
j_ = json.dumps(info).encode(); raw = len(j_).to_bytes(4, 'little') + j_ + b''.join(v.astype('<f4').tobytes() for v in parts.values()); open(out, 'wb').write(gzip.compress(raw, 9, mtime=0))
print(f'mountain: {P(TOP):.0f} m high, {np.sum(np.hypot(np.diff(ca[sv <= TOP]), .5)):.0f} m of run, {len(trees)} pines, {len(wood)} far off, {len(gates)} gates, {len(lamps)} lanterns')
if len(sys.argv) > 3: # from above, lit from the north-west
    from PIL import Image, ImageDraw
    px = np.arange(-40, 110, .5); pz = np.arange(-540, -20, .5); u, v = np.meshgrid(px, pz); h = np.where((u >= X0) & (u <= X1) & (v <= -56) & (v >= Z0), nd.map_coordinates(H2, [(v - Z0) / STEP, (u - X0) / STEP], order=1, mode='nearest'), np.where(v > -88, nd.map_coordinates(HN, [(v - ORG) / STEP, (u - ORG) / STEP], order=1, mode='nearest'), base(u, v)))
    gy, gxx = np.gradient(h, .5); sh = np.clip(.62 - .55 * gxx - .35 * (gy + .19), 0, 1); im = np.stack([sh * 235, sh * 240, sh * 250], -1); lv = (np.floor(h / 4) != np.floor(np.roll(h, 1, 0) / 4)); im[lv] *= .82
    im = Image.fromarray(im.astype(np.uint8)); d = ImageDraw.Draw(im); q = lambda x, z: ((x + 40) * 2, (z + 540) * 2)
    for t in trees: x, y = q(t[0], t[1]); d.ellipse([x - 1.6, y - 1.6, x + 1.6, y + 1.6], fill=(40, 90, 70))
    for g in gates: x, y = q(g[1], S0 - g[0]); d.line([x - 5, y, x + 5, y], fill=(210, 60, 60), width=1)
    d.line([q(*LB), q(*LT)], fill=(60, 60, 90)); im.rotate(90, expand=True).save(sys.argv[3])
