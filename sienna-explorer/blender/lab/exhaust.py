"""Exhaust manifolds with their converters, gaskets, stay and air-fuel sensors. Everything on a head is drawn square on to its flange, as on NCF209E EG-64: X right, Y up along the bore, Z out of the head (joints.EXFR). Straight down is then (0, -.866, +.5)."""
import shared as EN
import joints as J
from kit import *
from fittings import *
from joints import EXFR, EXPORT, EXR, EXSTUD
from core import mesh_up, spin_, tap, zeroed
thread, screwbolt, hexnut = light.thread, light.screwbolt, light.hexnut

asm('exhaust', 'Exhaust manifolds and converters', 'Each manifold gathers the hot exhaust of three cylinders and leads it straight into a converter, which turns the harmful gases into harmless ones. A sensor ahead of each converter tells the engine computer whether the mix is rich or lean.',
    note='Both manifolds, gaskets and stay follow Toyota’s drawings for this engine in the 2002 Camry (NCF209E EG-64, RM915E 14-155); how far the front one stands off the head follows the engine bay photo, of another Sienna with this engine. That the van has these manifolds rests on parts lists alone: they name a left manifold with converter and a right manifold for the Sienna, but no Toyota page at hand shows them. The Camry has a heat shield over the front log, held by two tabs. It is left out: the photo shows the log bare and no tab where Toyota draws the upper one. Whether the owner’s van has one is open. Toyota prints no outside sizes: all are scaled from the drawings, with the places of the studs as the scale, and the other depths are by eye. The Camry’s pad for the exhaust gas pipe is left out. Toyota shows no shield and no stay on the rear manifold.')

F = lambda b, p: (EXFR[b] @ [*p, 1])[:3]                                            # from the flange's frame to the engine
D = lambda b, v: EXFR[b][:3, :3] @ np.asarray(v, float)
inv = np.linalg.inv


def unit(*v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


RU = lambda u, v, z=0.: V((u - 486.5) / 2681, (276 - v) / 2681, z)                  # from the pixels of the drawing, rear manifold
LU2 = lambda u, v: ((u - 312.5) / 6216, (365.5 - v) / 6180)                         # front manifold, from the enlarged picture
GX, FT = .0010, .0034                                                               # thickness of the gasket and of the pressed flange
NS = GX + FT                                                                        # seat of the nuts
SHELL_, RCAN = .0018, .0517                                                         # sheet of the converter, its radius
_c = lambda x, y, r, n=32: CS.circle(r, n).translate([float(x), float(y)])
JR = m3.JoinType.Round

# ---- pressed flange: one shape for both banks ---------------------------------------------------------------------
_px = lambda q: [tuple(RU(u, v)[:2]) for u, v in q]
ED = _px([(580, 135), (540, 135), (512, 148), (497, 162), (460, 168), (425, 182), (395, 212), (377, 245), (368, 275), (368, 362), (392, 362), (400, 380), (426, 394), (445, 388), (458, 381), (545, 381), (700, 381), (750, 418), (830, 418), (830, 393), (850, 383), (859, 355), (908, 355), (908, 418), (960, 418), (985, 403), (1030, 400), (1070, 380),
          (1100, 345), (1112, 300), (1120, 192), (1097, 192), (1096, 175), (1080, 160), (945, 160), (905, 185), (878, 185), (780, 135), (703, 135), (703, 158), (682, 166), (671, 200), (580, 200)])
RIMS = [_px(q) for q in ([(580, 190), (580, 135), (540, 135), (512, 148), (497, 162), (460, 168), (425, 182), (395, 212), (377, 245), (368, 275), (368, 362)], [(703, 150), (703, 135), (780, 135), (878, 185), (905, 185), (945, 160), (1076, 160)],
                         [(1105, 192), (1120, 192), (1112, 300), (1100, 345), (1070, 380), (1030, 400), (985, 403), (960, 418), (908, 418), (908, 398)], [(830, 404), (830, 418), (750, 418), (700, 381), (545, 381), (462, 381)])]      # where the edge is folded up into a rib; the third, round the last lug, stands lower: on the rear bank the steering pump's housing bolt swings past it (height by eye)
OUTL = CS.batch_boolean([CS([ED if CS([ED]).area() > 0 else ED[::-1]])] + [_c(x, y, .0121) for x, y in EXSTUD] + [_c(x, 0, .0240, 48) for x in EXPORT], m3.OpType.Add).offset(.004, JR, 2., 24).offset(-.007, JR, 2., 24).offset(.003, JR, 2., 24)
poly = lambda cs, e=5e-5: max(cs.simplify(e).to_polygons(), key=len)
rib = lambda q: CS.batch_boolean([CS.batch_hull([_c(*a, .0027, 14), _c(*b, .0027, 14)]) for a, b in zip(q, q[1:])], m3.OpType.Add) ^ OUTL
FLANGE = join(splate(poly(OUTL), GX - .0010, NS, 'xy', .0009), [splate(poly(rib(q)), GX - .0010, h, 'xy', .0009) for q, h in zip(RIMS, (.0110, .0110, .0085, .0110))], k=.0026)
SEAM = [sring((x, 0, NS + .0004), (0, 0, 1), .0218, .0022) for x in EXPORT]        # welds round the three pipes
WALL = .0021


def drawn(cs, prof):
    """An outline pulled up along prof, (height, how far the outline grows there): clean rows of points for rounded edges and fillets."""
    n, P, N = len(prof) - 1, [], []
    for q in cs.to_polygons():
        e = np.roll(q, -1, 0) - q
        e = np.column_stack([e[:, 1], -e[:, 0]]) / np.linalg.norm(e, axis=1)[:, None]
        a = np.roll(e, 1, 0)
        P, N = P + [q], N + [(a + e) / np.maximum(1 + np.einsum('ij,ij->i', a, e), .5)[:, None]]
    P, N, prof = np.vstack(P), np.vstack(N), np.array(prof)

    def f(v):
        v = np.asarray(v, float)
        i, k = np.rint(v[:, 2]).astype(int), np.argmin(((v[:, None, :2] - P[None]) ** 2).sum(2), 1)
        return np.column_stack([P[k] + N[k] * prof[i, 1:], prof[i, 0]])
    return cs.extrude(n, n - 1).warp_batch(f)


def rimmed(r=.0008, k=.0016):
    """The pressed flange with exact edges: plate and folded rims, k the bend at their foot, r the edges."""
    c = np.linspace(0, np.pi / 2, 5)
    top = lambda h: [(GX, 0), *zip(h - r + r * np.sin(c), r * np.cos(c) - r)]
    out = [drawn(OUTL.simplify(2e-5), top(NS))]
    for q, h in zip(RIMS, (.0110, .0110, .0085, .0110)):
        b = rib(q).offset(-.0010, JR, 2., 24).offset(.0010, JR, 2., 24).simplify(2e-5)
        free = CS.square([.6, .6], True) - CS.batch_boolean([CS.batch_hull([_c(*u, .0027, 24), _c(*w, .0027, 24)]) for u, w in zip(q, q[1:])], m3.OpType.Add).offset(.0020, JR, 2., 24).offset(-.0020, JR, 2., 24).simplify(2e-5)
        away = drawn(free, [*zip(NS + k - k * np.cos(c), k * np.sin(c) - k), *zip(h - r + r * np.sin(c), r - r * np.cos(c)), (h + .002, r)])
        out.append((drawn(OUTL.simplify(2e-5), top(h)) - away) ^ b.offset(k + .0002, JR, 2., 24).extrude(.02))
    return U(out)


melt = lambda log, pipes: join(join(log, pipes[:-1], k=.006), pipes[-1], k=.011)       # the last pipe is the neck, with a wide fillet to the log


def pressed(paths, more=(), k=.006, log=None):
    """Flange, pipes and welds as one hollow sheet part. paths: (points, radii) of the pipes; the last one runs on into the converter. log: a wide pressing they open into, outside and inside."""
    pipes = [stube(p, r, 5) for p, r in paths]
    full = melt(log[0], pipes) if log else join(join(FLANGE, pipes, k=k), SEAM, list(more), k=.0022)
    bore = []
    for i, (p, r) in enumerate(paths):
        p, r = [V(*q) for q in p], [q - WALL for q in r]
        if abs(p[0][2]) < 1e-9:
            p, r = [p[0] - V(0, 0, .012)] + p, [r[0]] + r
        if i == len(paths) - 1:
            p, r = p + [p[-1] + unit(*(p[-1] - p[-2])) * .030], r + [r[-1]]
        bore.append(stube(p, r, 5))
    m = EN.thin(cast(cut(full, melt(log[1], bore) if log else join(bore, k=k), k=0), h=.0011 if log else .0014, tol=.00006 if log else .00012), 15000 if log else 13000).trim_by_plane([0, 0, 1], GX)
    if log:                                                                         # flange and welds are too fine for the grid of the casting
        m += U(rimmed(), [oring(.0218, .0022, n=72, k=12).translate([x, 0, NS + .0004]) for x in EXPORT])
    return m - U([cyl((x, 0, -.01), (x, 0, NS + .004), EXR - .0008, n=44) for x in EXPORT], [cyl((x, y, -.01), (x, y, .02), .0055, n=24) for x, y in EXSTUD], [cyl((x, y, NS), (x, y, .0140), .0112, n=28) for x, y in EXSTUD])


def can(C, d, rn, end, n=72, dome=None):
    """Converter housing from the dome down: a dome stamping over a rolled tube, axis d from C, where the dome reaches full width. rn is the neck, end where the tube stops. dome: other profiles for a closed dome, outside and inside."""
    P = [(rn + .0004, -.0366), (rn + .0022, -.0340), (rn + .0067, -.0284), (.0439, -.0165), (.0494, -.0055), (.0525, .0070), (.0536, .0190), (.0536, .0287)]
    Q = [(rn + .0004, -.0348), (rn + .0012, -.0323), (rn + .0053, -.0269), (.0422, -.0150), (.0476, -.0040), (.0507, .0075), (.0518, .0190), (.0518, .0287)]
    P, Q = dome or (P, Q)
    m = U(turn(P + Q[::-1], n=n), turn([(RCAN - SHELL_, .0120), (RCAN, .0120), (RCAN, end), (RCAN - SHELL_, end)], n=n), turn([(.0507, .0115), (.0520, .0115), (.0520, .0140), (.0507, .0140)], n=n),
          oring(.0525, .0013, n=n, k=8).translate([0, 0, .0278]), [] if dome else [oring(rn + .0010, .0018, n=48, k=8).translate([0, 0, -.0380])])
    return put(m, xf(C, z=d))


def outlet(C, d, end, path, radii, Fc, a, long, ears, thick=.0100, body=.0389):
    """Lower cone with the pipe flange: a cup that slips over the converter tube, a bent cone and a two-hole flange. Fc is where the flange starts, a the way the gas flows, long the direction of its long side."""
    T, top = xf(C, z=d), V(*C) + d * (end + .0035)
    q, r = [top - d * .012, *[V(*p) for p in path], V(*Fc) + a * .004], [RCAN + .0010, *radii]
    sh = cut(stube(q, r, 6), stube([*q, q[-1] + a * .02], [x - .0019 for x in r] + [r[-1] - .0019], 6), k=0)
    m = EN.thin(cast(sh, h=.0014, tol=.00012), 5200).trim_by_plane(d.tolist(), float(d @ top)).trim_by_plane((-a).tolist(), float(-a @ (V(*Fc) + a * .003)))
    m += put(turn([(RCAN + .0002, end - .0062), (RCAN + .0019, end - .0062), (RCAN + .0022, end - .0040), (RCAN + .0022, end + .0030), (RCAN + .0012, end + .0052), (RCAN - .0045, end + .0056), (RCAN - .0045, end + .0032), (RCAN - .0012, end + .0008), (RCAN + .0002, end + .0004)], n=72), T)
    rp = radii[-1]
    fl = bar(CS.batch_hull([_c(0, 0, body, 48), _c(ears, 0, .0138), _c(-ears, 0, .0138)]), 0, thick, .0008, .0010)
    fl -= U(cyl((0, 0, -.01), (0, 0, .02), rp - .0019, n=48), turn([(0, thick - .0030), (rp + .0052, thick - .0030), (rp + .0052, thick + .001), (0, thick + .001)], n=48))      # the ring gasket of the front pipe lies in the step
    return m, fl + oring(rp + .0008, .0024, n=48, k=8).translate([0, 0, -.0026]), xf(Fc, z=a, x=long)


def sheet_tab(p, q, w, up, t=.0022):
    """Strip of sheet from p to q, w wide, up is its normal."""
    p, q = V(*p), V(*q)
    return put(bar(rr(np.linalg.norm(q - p), w, .0030), -t / 2, t / 2), xf((p + q) / 2, z=up, x=q - p))


SOCKET = lambda deep: cyl((0, 0, -deep), (0, 0, .001), .0082, n=28) + tap(.018, .0120, p=.0015) + turn([(0, -.0012), (.0090, -.0012), (.0101, .0003), (0, .0003)], n=28)      # M18 x 1.5 for the sensor
FACES = [box((.0965, 0, GX), (.40, .20, .0004))] + [cyl((x, y, NS - .0002), (x, y, NS + .0010), .0111, n=24) for x, y in EXSTUD]
def two(m, k=.78):
    m = max(EN.thin(m, int(m.num_tri() * k)).decompose(), key=lambda c: c.volume())      # before it is divided, so that the two finishes still meet; crumbs left over inside from joining the tubes go
    return [(m - U(FACES), 'steel'), (m ^ U(FACES), 'machined')]



# ---- rear manifold ----------------------------------------------------------------------------------------------------
# The converter hangs straight down: the ellipses of its edges on the drawing are half as high as wide, just what a plumb can shows from square on to the 30 degree flange.
# No page shows how far it stands off the head. The right driveshaft runs past the front of it in the van, so it stands just far enough for 11 mm of air between the two.
RC1, RC2 = V(.0453, -.0761, .1215), V(.0572, -.1793, .1811)
RD, REND, RNECK = unit(*(RC2 - RC1)), .1080, .0279                                   # axis, length of the tube from RC1, neck
SR, SRD = V(.0521, .0199, .0560), unit(0, .978, .208)                               # seat of the sensor and the way it points
PR = [([(0, 0, 0), (0, 0, .0165), (.0110, -.0018, .0331), (.0329, -.0078, .0506), (.0476, -.0229, .0778)], [.0207, .0207, .0216, .0229, .0247]),
      ([(.1931, 0, 0), (.1931, 0, .0174), (.1821, -.0005, .0339), (.1464, -.0009, .0440), (.0961, -.0046, .0512), (.0641, -.0128, .0602), (.0512, -.0256, .0798)], [.0207, .0207, .0216, .0218, .0224, .0240, .0261]),
      ([(.1037, 0, 0), (.1037, 0, .0183), (.0961, -.0046, .0390), (.0732, -.0110, .0545), (.0549, -.0229, .0778), tuple(RC1 - RD * .0384), tuple(RC1 - RD * .0274)], [.0207, .0207, .0216, .0229, .0261, RNECK, RNECK])]
mr = pressed(PR, [scyl(SR - SRD * .0300, SR + SRD * .0004, .0150, .0138, e=.0010)])
up_ = lambda p, h=.01: cyl(p - V(0, h, 0), p + V(0, h, 0), .0033, n=20)
mr = U(mr, can(RC1, RD, RNECK, REND), sheet_tab(RU(352, 306, .0641), RU(500, 306, .0531), .0200, (0, 1, 0)) - up_(RU(376, 306, .062)), sheet_tab(RU(938, 302, .0549), RU(1024, 302, .0586), .0200, (0, 1, 0)) - up_(RU(1000, 302, .058)))
mr -= U(cyl(SR, SR + SRD * .02, .0160, n=36), put(SOCKET(.036), xf(SR, z=SRD, x=(1, 0, 0))))

RF, RA = V(.0767, -.2580, .1661), unit(.270, -.832, -.485)
RL = unit(*(V(.951, .309, 0) - RA * (V(.951, .309, 0) @ RA)))
cr, fr_, TFR = outlet(RC1, RD, REND, [(.0588, -.1890, .1869), (.0651, -.2072, .1899), (.0690, -.2297, .1828), (.0721, -.2439, .1744), tuple(RF)], [.0471, .0329, .0275, .0240, .0265, .0265], RF, RA, RL, .0467)
fr_ = fr_ - U([cyl((s * .0467, 0, -.02), (s * .0467, 0, .02), .0054, n=20) for s in (-1, 1)]) + U([put(hexnut(.010, af=.0140, h=.0080, n=14), xf((s * .0467, 0, 0), z=(0, 0, -1))) for s in (-1, 1)])      # nuts welded on for the front pipe
cone_r = [(cr + put(fr_, TFR), 'steel')]

# ---- front manifold: a log that runs to the transmission end and turns down -----------------------------------------
LD = unit(-.0305, -.1188, .0261)
LC1, LEND, LNECK = V(.2069, -.0882, .1116) - LD * .0287, .1464, .0240
SL, SLD = V(.2608, -.0705, .1107), unit(.905, .277, .100)
# The log is two pressed half shells with a seam lip all round, as on EG-64 (the double line along its middle) and 14-155. LIP is the outer edge of that lip seen along the bore, X and Z: how far it stands off the head is read from the engine bay photo (another Sienna with this engine).
LIP = [((-.0235, .0050), (-.0256, .0220), (-.0257, .0340), (-.0229, .0438), (-.0184, .0526), (-.0126, .0614), (-.0045, .0707), (.0051, .0793), (.0165, .0859), (.0292, .0911), (.0440, .0948), (.0610, .0976), (.0790, .1005), (.0960, .1037), (.1130, .1080), (.1350, .1135), (.1560, .1155), (.1760, .1155), (.1950, .1115), (.2090, .1010), (.2180, .0870), (.2215, .0700), (.2217, .0480), (.2212, .0270), (.2180, .0050)),
       ((.1682, .0050), (.1678, .0160), (.1621, .0255), (.1557, .0298), (.1484, .0311), (.1408, .0303), (.1340, .0258), (.1289, .0160), (.1285, .0050)), ((.0789, .0050), (.0784, .0150), (.0705, .0252), (.0635, .0294), (.0560, .0311), (.0475, .0313), (.0393, .0297), (.0308, .0254), (.0247, .0150), (.0240, .0050))]
LIPW, LIPH, EDGE = .0030, .0030, .0213                                              # how far the lip stands out, half its height, and the rounding of the shells
half = lambda x: np.interp(x, [0, .17], [.0209, .0230])                             # half the height of the log
_lip = np.vstack([catmull(q, 6) for q in LIP])
PLAN = max((CS([_lip]) if CS([_lip]).area() > 0 else CS([_lip[::-1]])).offset(-LIPW - EDGE, JR, 2., 48).simplify(4e-5).to_polygons(), key=len)
SEAMX, SEAMY = zip(*[LU2(u, v) for u, v in ((960, 365), (1060, 376), (1200, 405), (1300, 444), (1400, 500), (1450, 552), (1480, 605))])      # where the seam runs in front


front = lambda x: np.interp(x, SEAMX, SEAMY, left=0.)


def pressing(t=0.):
    """The log without its runners: the plan with rounded edges. Toward the outlet the seam sinks in front, so the upper shell gets a wide shoulder there and the lower one runs flat. t: how far inside, for the hollow."""
    g = splate(PLAN, -1, 1, 'xz', 0.)

    def f(p):
        x, y, z = p.T
        d, h = g(p * [1, 0, 1]), half(x)
        w = np.clip((z - .050) / .050, 0, 1)
        m = np.maximum(front(x), -.0160) * w * w * (3 - 2 * w)                      # height of the seam
        r = np.where(y > m, h - m, h + m)                                           # height of the shell above or below it
        return np.hypot(np.maximum(d - EDGE + r, 0), y - m) - r + t
    q = np.array(PLAN)
    return SD(f, [q[:, 0].min() - .024, -.024, q[:, 1].min() - .024], [q[:, 0].max() + .024, .024, q[:, 1].max() + .024])


def seam_lip(body, path, w=LIPH, h=LIPW, r=.0010, k=.0018, end=.0036, soft=.0040):
    """Lip along the line where the two shells meet, as a strip with rows of points of its own: path runs near the shell, w is half its height, h how far it stands out, r its edges, k the bend at its foot. Both ends are round and sink into the shell over `end`; soft evens out the way it points."""
    H, a, c = np.eye(3) * 2e-4, np.linspace(0, np.pi / 2, 5), np.linspace(0, .70, 5)
    slope = lambda p: np.column_stack([body(p + e) - body(p - e) for e in H]) / 4e-4

    def on(p):
        for _ in range(4):
            g = slope(p)
            p = p - (body(p) / np.einsum('ij,ij->i', g, g))[:, None] * g
        return p
    p = on(catmull(path, 10))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    e = end * (1 - np.cos(np.linspace(0, np.pi / 2, 10)))
    t = np.r_[e, np.linspace(end, s[-1] - end, int(s[-1] / .0020))[1:-1], s[-1] - e[::-1]]
    p = on(np.column_stack([np.interp(t, s, q) for q in p.T]))
    T = np.gradient(p, t, axis=0)
    N = slope(p)
    N = np.exp(-((t[:, None] - t[None]) / soft) ** 2) @ (N * np.gradient(t)[:, None])          # turns smoothly through the hollow by the neck
    N -= np.einsum('ij,ij->i', N, T)[:, None] * T / np.einsum('ij,ij->i', T, T)[:, None]
    N /= np.linalg.norm(N, axis=1)[:, None]
    B = np.cross(N, T / np.linalg.norm(T, axis=1)[:, None])
    foot = np.column_stack([w + k * (1 - np.cos(c)), k * (1 - np.sin(c))])          # across, and out from the shell
    foot = np.vstack([foot, foot[-1] + (foot[-1] - foot[-2]) * (foot[-1, 1] + .0004) / (foot[-2, 1] - foot[-1, 1])])
    q = np.vstack([np.column_stack([w - r + r * np.sin(a), h - r + r * np.cos(a)]), foot])
    q = np.vstack([q[::-1] * [-1, 1], q])
    lift = np.sqrt(1 - (1 - np.minimum(np.minimum(t, t[-1] - t) / end, 1)) ** 2)
    n, m = len(t), len(q)
    out = -.0004 + np.outer(lift, q[:, 1] + .0004)
    v = (p[:, None] + B[:, None] * (q[None, :, :1] * np.maximum(lift, .06)[:, None, None])).reshape(-1, 3)
    M_ = np.repeat(N, m, 0)
    for _ in range(5):
        v = v + M_ * (out.ravel() - body(v))[:, None]
    v = v.reshape(n, m, 3)
    v = np.concatenate([v, v[:, -1:] - N[:, None] * .0009, v[:, :1] - N[:, None] * .0009], 1)
    m += 2
    i = np.arange(n * m).reshape(n, m)
    j = np.roll(i, -1, 1)
    f = np.concatenate([np.stack([i[:-1], i[1:], j[1:]], -1).reshape(-1, 3), np.stack([i[:-1], j[1:], j[:-1]], -1).reshape(-1, 3)])
    lid = np.array([(m - 1, 0, m - 2)] + [(m - 2, x, x + 1) for x in range(0, m - 3)])
    f = np.vstack([f, lid, lid[:, ::-1] + (n - 1) * m])
    g = solid(v.reshape(-1, 3), f)
    return g if g.volume() > 0 else solid(v.reshape(-1, 3), f[:, ::-1])


LINES = [[(-.0248, 0, .0160), *[(x, front(x), z) for x, z in LIP[0][1:16]], (.1560, -.0112, .1150), (.1700, -.0150, .1140), (.1800, -.0165, .1125), (.1890, -.0190, .1125), (.1948, -.0243, .1140), (.1960, -.0290, .1155), (.1960, -.0350, .1165)],      # round the front, then down the left of the neck
         [(.2200, 0, .0160), (.2212, 0, .0270), (.2217, 0, .0480), (.2215, 0, .0580), (.2215, -.0073, .0777), (.2240, -.0230, .0850), (.2255, -.0375, .0850)],      # down behind the neck, where the photo loses it
         *[[(x, 0, z) for x, z in [(q[0][0], .0160), *[c for c in q[1:-1] if c[1] > .0180], (q[-1][0], .0160)]] for q in LIP[1:]]]      # the two gaps
PL_ = [([(0, 0, 0), (0, 0, .0170), (.0002, 0, .0290), (.0026, 0, .0405), (.0124, 0, .0535), (.0268, 0, .0645)], [.0207, .0207, .0210, .0210, .0200, .0180]),
       ([(.1037, 0, 0), (.1037, 0, .0200), (.1037, 0, .0400), (.1037, 0, .0620)], [.0207, .0207, .0210, .0180]),
       ([(.1931, 0, 0), (.1931, 0, .0238), (.1945, 0, .0476), (.1965, 0, .0700)], [.0207, .0207, .0213, .0200]),
       ([(.1850, 0, .0780), (.1985, -.0060, .0850), (.2070, -.0260, .0950), (.2098, -.0439, .1020), (.2105, -.0586, .1084)], [.0195, .0215, .0219, .0230, LNECK])]
PN, PD = V(.2098, -.0439, .1020), unit(.0007, -.0160, .0070)                       # where the neck enters the converter, and its direction: 9 mm beside the converter's axis, collar 43 mm below the ports (NCF209E EG-64)
DO = [(0, -.0156), (.0275, -.0139), (.0366, -.0084), (.0458, .0007), (.0513, .0083), (.0536, .0160), (.0536, .0287)]      # its dome is lower than the rear one, outside and inside
DI = [(0, -.0138), (.0269, -.0122), (.0354, -.0070), (.0444, .0019), (.0497, .0094), (.0518, .0168), (.0518, .0287)]
room = put(turn(DI, n=72), xf(LC1, z=LD))
ml = U(pressed(PL_, log=(pressing(), pressing(WALL))) - room, can(LC1, LD, LNECK, LEND, dome=(DO, DI)) - cyl(PN, PN + PD * .03, LNECK - WALL, n=48), put(cyl((0, 0, -.0140), (0, 0, .0003), .0142, .0138, 36), xf(SL, z=SLD)))
ml += U(put(oring(LNECK + .0008, .0026, n=72, k=12), xf(PN, z=PD)), [seam_lip(melt(pressing(), [stube(p, r, 5) for p, r in PL_]), q) for q in LINES])
ml -= U(cyl(SL, SL + SLD * .02, .0160, n=36), put(SOCKET(.0275), xf(SL, z=SLD, x=(0, 0, 1))))

LF, LA = V(.1785, -.2671, .1319), unit(-.064, -.938, -.341)
LL = unit(*(V(.998, -.068, 0) - LA * (V(.998, -.068, 0) @ LA)))
cl, fl_, TFL = outlet(LC1, LD, LEND, [(.1810, -.2132, .1391), (.1771, -.2278, .1400), (.1786, -.2434, .1386), (.1783, -.2553, .1359), tuple(LF)], [.0452, .0357, .0295, .0242, .0256, .0256], LF, LA, LL, .0387, body=.0366)
fl_ -= U([cyl((s * .0387, 0, -.01), (s * .0387, 0, .005), .0043, n=16) for s in (-1, 1)])
SX = -.0783                                                                         # stud of the stay, along the flange's long side from its middle
arm = CS.batch_hull([_c(SX - .0060, 0, .0135), _c(-.0366, 0, .0137)]).extrude(.0042).translate([0, 0, .0010]) + M.batch_hull([box((SX + .0020, .0125, .0060), (.0200, .0022, .0098)), box((-.0412, .0140, .0060), (.0040, .0022, .0098))])      # with a rib along one side
cone_l = [(cl + put(U(fl_, arm), TFL), 'steel')]
SB_ = TFL @ xf((SX, 0, .0010), z=(0, 0, -1), x=(1, 0, 0))                           # where the stay sits on the arm, +z along the stud
cone_l.append((put(turn([(0, -.0060), (.0078, -.0060), (.0078, -.0043), (.0050, -.0043), (.0050, .0026), (0, .0026)], n=28) + thread(.010, .00125, .0016, .0240, 20), SB_), 'dark_steel'))
cone_l[0] = (cone_l[0][0] - cone_l[1][0], 'steel')

# ---- both manifolds ------------------------------------------------------------------------------------------------------
TM = {b: EXFR[b] @ xf((.0965, -.055, .055)) for b in (1, -1)}
back = lambda g, b, T: [(put(m, inv(T) @ EXFR[b]), t) for m, t in g]                # from the flange's frame to the piece's own
OZ = {b: D(b, (0, 0, 1)) for b in (1, -1)}
AX = {1: D(1, RD), -1: D(-1, LD)}
OFF = {1: OZ[1] * .1400 + V(0, 0, .010), -1: OZ[-1] * .1500 + V(0, 0, .010)}
TC = {1: EXFR[1] @ xf(RC1 + RD * REND, z=RD), -1: EXFR[-1] @ xf(LC1 + LD * LEND, z=LD)}
HOW = 'Shape scaled from Toyota’s view square on to the flange (NCF209E EG-64, RM915E 14-155). How far it stands off the head is on no page and by eye: far enough for the right driveshaft, which runs past the front of the converter in the van, to have 11 mm of air.'
L('manifold_rh', 'Rear exhaust manifold with converter housing', 'exhaust', back(two(mr), 1, TM[1]), [TM[1]], out=OFF[1] + V(0, 0, .020), via=[OFF[1]], fits='af_shell', fn='Gathers the exhaust of cylinders 1, 3 and 5 and leads it down into its converter.',
  note=HOW + ' Toyota also draws a small two-hole flange on this manifold, where some engines take exhaust for the intake (EGR). Whether the van’s engine has that is open, so it is left out. The two loose tabs are in the drawing; nothing is bolted to them on the pages for this engine. The lower cone is welded on in reality and only drawn as its own piece so you can look inside.')
L('manifold_lh', 'Front exhaust manifold with converter housing', 'exhaust', back(two(ml, 1), -1, TM[-1]), [TM[-1]], out=OFF[-1] + V(0, 0, .020), via=[OFF[-1]], fits='af_shell', fn='Gathers the exhaust of cylinders 2, 4 and 6 in one log, which turns down into its converter at the transmission end.',
  note='Two pressed half shells with a seam lip all round. Height, seam and outlet are scaled from Toyota’s view square on to the flange (NCF209E EG-64). How deep the log is and how far it stands off the head are read from the engine bay photo, of another Sienna with this engine: the front edge of the lip about 95 to 110 mm from the head, the gaps between the pipes 31 mm, give or take 5 mm. The lip rounds off early at the end toward the belt side; there the photo is good to about 8 mm. The Camry in RM915E 14-155 has the same gaps and the same early round, but its front edge stands about 15 mm closer to the head. The front edge next to the outlet is hidden in the photo and by eye, like the sheet and the lip; the lip there runs up to 6 mm outside the seam in Toyota’s view. A straight 14 mm socket does not fit past the seam to the lower right nut, just as in Toyota’s view: it takes a joint or a ring wrench. The lower cone is welded on in reality and only drawn as its own piece so you can look inside.')
L('cone_rh', 'Rear converter outlet', 'exhaust', back(slim(cone_r, .8, 5000), 1, TC[1]), [TC[1]], out=OFF[1] + AX[1] * .2100, via=[OFF[1]], fits='manifold_rh', book='exhaust/manifold_rh', fn='Narrows the converter to the flange of the front pipe.', note='Scaled from NCF209E EG-64: strongly bent, opening forward under the engine. How far it stands off the head is by eye. The front pipe bolts on with 62 N·m (RM915E 15-9).')
L('cone_lh', 'Front converter outlet', 'exhaust', back([(m - U([put(stepped(xf((s * .0387, 0, .0100)), .010, .0120, EXFR[-1] @ TFL), TFL) for s in (-1, 1)]), t) for m, t in slim(cone_l, .8, 5000)], -1, TC[-1]), [TC[-1]], out=OFF[-1] + AX[-1] * .2100, via=[OFF[-1]], fits='manifold_lh', book='exhaust/manifold_lh', fn='Narrows the converter to the flange of the front pipe. The arm with the stud takes the stay.', note='Scaled from NCF209E EG-64. Depth by eye. The front pipe bolts on with 62 N·m (RM915E 15-9).')

# converter core: foil, flat and corrugated in turn, wound into a roll inside its own steel sleeve
RB, HB, FW_ = RCAN - SHELL_ - .0002, .0824, .00042
LAY = np.linspace(.0036, RB - .0014, 13)
band_ = lambda c: c.offset(FW_ / 2, m3.JoinType.Miter, 4., 8) - c.offset(-FW_ / 2, m3.JoinType.Miter, 4., 8)
foil = [band_(CS.circle(float(r), int(24 + r * 1100))) for r in LAY]
for r0, r1 in zip(LAY, LAY[1:]):                                                    # the waves between one flat layer and the next
    k = max(int(round(2 * math.pi * (r0 + r1) / 2 / .0062)), 6)
    a_ = np.arange(2 * k) * math.pi / k
    q = np.where(np.arange(2 * k) % 2, r1, r0)
    foil.append(band_(CS([list(zip(q * np.cos(a_), q * np.sin(a_)))])))
core_ = (CS.batch_boolean(foil, m3.OpType.Add) ^ CS.circle(RB, 80)).simplify(1e-5).extrude(HB - .0080).translate([0, 0, .0040])
mat_ = (CS.circle(RB + .00025, 72) - CS.circle(RB - .0014, 72)).extrude(HB)                 # same corners as the can, so no gas slips past
KP = [EXFR[1] @ xf(RC1 + RD * .0200, z=RD), EXFR[-1] @ xf(LC1 + LD * .0393, z=LD)]
L('catalyst_core', 'Converter core', 'exhaust', [(core_ - mat_, 'steel'), (mat_, 'dark_steel')], KP, out=[OFF[b] + AX[b] * .1050 for b in (1, -1)], via=[[OFF[1], OFF[-1]]], fits='manifold_rh manifold_lh', fn='Exhaust passes through its channels. A thin coat of precious metal on the walls sets off the cleaning reaction.',
  note='A roll of thin metal foil: Toyota calls it an ultra thin-wall, high-cell metal converter on the 2002 Camry (NCF209E EG-64). The core never comes out of a real one. Its channels are drawn several times too wide so you can see them, and its size is by eye.')

# ---- gaskets --------------------------------------------------------------------------------------------------------------
sA, sB, sC, sD_, sE, sF = EXSTUD                                                    # upper middle, lower right of middle, lower right, upper left, lower left, upper right
hull = CS.batch_hull
lobe = lambda p, x, y, r=.0103, q=.0211: hull([_c(*p, r, 24), _c(x, y, q)])
go = CS.batch_boolean([_c(x, 0, EXR + .0071, 48) for x in EXPORT] + [lobe(sA, EXPORT[1], .004), lobe(sB, EXPORT[1], -.004), lobe(sC, EXPORT[2], -.004), lobe(sF, EXPORT[2], .006, .0090, .0201), lobe(sD_, EXPORT[0], .004), lobe(sE, EXPORT[0], -.006, .0090, .0201),
                       hull([_c(sA[0], .0311, .0078, 24), _c(sD_[0], .0311, .0078, 24)]), hull([_c(sB[0], -.0311, .0078, 24), _c(sC[0], -.0311, .0078, 24)])], m3.OpType.Add).offset(-.0070, JR, 2., 24).offset(.0140, JR, 2., 24).offset(-.0070, JR, 2., 24).simplify(9e-5)
gh = CS.batch_boolean([_c(x, 0, EXR, 48) for x in EXPORT] + [_c(x, y, .0056, 24) for x, y in EXSTUD], m3.OpType.Add)
ply, mid = go - gh, (go.offset(-.0004, JR, 2., 16) - gh.offset(.0004, JR, 2., 16)).simplify(5e-5)
gk = U(ply.extrude(.00026).translate([0, 0, .00008]), mid.extrude(.00036).translate([0, 0, .00032]), ply.extrude(.00026).translate([0, 0, .00066]))
gk += U([turn([(EXR + .0024, .0002), (EXR + .0032, .00002), (EXR + .0044, .00002), (EXR + .0052, .0002), (EXR + .0052, .0008), (EXR + .0044, GX - .00002), (EXR + .0032, GX - .00002), (EXR + .0024, .0008)], (x, 0, 0), n=48) for x in EXPORT])      # pressed bead round each port
xt = (sA[0] + EXPORT[1]) / 2 + .0040
clip = U([rbox((xt + q, .0371, .00050), (.0032, .0101, .00080), .0002, 6) for q in (-.0052, 0, .0052)], rbox((xt, .0320, .00050), (.0170, .0040, .00080), .0002, 6))
GT_ = xf((.0965, 0, 0))
for b, i, nm, g in ((1, 'gasket_rh', 'Rear', gk), (-1, 'gasket_lh', 'Front', gk + clip)):
    T = EXFR[b] @ GT_
    L(i, f'{nm} exhaust manifold gasket', 'exhaust', back([(g, 'gasket')], b, T), [T], out=OZ[b] * .0480, src='der', fn='Seals three ports against hot exhaust. New each time.',
      note='Outline and holes scaled from RM915E 14-155 and NCF209E EG-64: the ports are not evenly spaced, the middle one stands 7 mm off center. No page prints a size. The scale comes from Toyota’s pictures that show the studs next to parts of known place: with 193 mm between the outer ports, and the port nearest the first cylinder of the bank right over it, all of them are met within 4 mm along the engine (RM915E 14-162 and 14-166, RM917E 14-35, and the engine bay photo, of another Sienna with this engine). In height they differ by 7 mm: the upper studs stand 46 to 53 mm under the top face of the head, here 52. The same scale holds for every piece of the exhaust. Thickness by eye.' + (' The small folded tongues at its upper edge are in the drawing.' if b < 0 else ''))

NUTG = hexnut(.010, af=.0140, h=.0100, n=14, flange=False) + (turn([(0, 0), (.0104, 0), (.0104, .0014), (.0086, .0028), (0, .0028)], n=32) - cyl((0, 0, -.01), (0, 0, .02), .0053, n=20))
NUTS = [(b, d, n) for b, d in ((1, .1750), (-1, .1850)) for n in range(6)]
aside = lambda b, n: D(-1, (-.0060, -.0060, 0)) if (b, n) == (-1, 2) else V(0, 0, 0)      # the seam of the front log passes close over the lower right stud: once free of it, that nut goes round
L('manifold_nut', 'Exhaust manifold nut', 'exhaust', [(NUTG, 'dark_steel')], [EXFR[b] @ xf((x, y, NS)) for b in (1, -1) for x, y in EXSTUD], out=[OZ[b] * d + V(0, 0, .030) for b, d, n in NUTS], via=[[OZ[b] * .0300 for b, d, n in NUTS], [OZ[b] * .0400 + aside(b, n) for b, d, n in NUTS], [OZ[b] * d + aside(b, n) for b, d, n in NUTS]], thread=(.010, .00125, .0100), fn='Six to a manifold, on studs in the head.',
  note='Published: six each, 49 N·m, 14 mm socket (RM915E 14-164, 14-166). The thread, M10 with 1.25 mm pitch, is worked out from that; the rest is by eye.')

# ---- stay -------------------------------------------------------------------------------------------------------------------
B0 = V(*J.STAYB['p'])                                                               # tapped boss on the block, facing the front of the van
SW = EXFR[-1] @ SB_
sp, sn = SW[:3, 3] + SW[:3, 2] * .00003, SW[:3, 2]                                                       # seat on the arm, and along the stud
t_ = .0030
e_ = unit(*np.cross(sn, V(0, 1, 0)))
e_ = e_ if e_[2] > 0 else -e_                                                       # along the plate, up and back toward the block
across = unit(*np.cross(e_, sn)) * (1 if np.cross(e_, sn)[1] > 0 else -1)                # across the plate, level with the seat
dot = lambda p, w, d=V(0, 1, 0): [ball(V(*p) + d * s * (w / 2 - t_ / 2), t_ / 2, 10) for s in (-1, 1)]
low_, bend = sp + sn * (t_ / 2 + .0002) + e_ * .0220, V(B0[0] - t_ / 2, (B0[1] + sp[1]) / 2, B0[2] - .0200)
st = M.batch_hull([cyl(sp, sp + sn * t_, .0145, n=32), *dot(low_, .0290, across)]) + M.batch_hull(dot(low_, .0290, across) + dot(bend, .0290)) + M.batch_hull(dot(bend, .0290) + [cyl(B0 - V(t_, 0, 0), B0, .0140, n=32)])
for s in (-1, 1):                                                                   # sides folded up into a shallow box
    q = [low_ + across * s * .0130, bend + V(0, s * .0130, 0)]
    st += M.batch_hull([ball(p, t_ / 2, 10) for p in q] + [ball(p + V(-.0090, 0, .0040), .0013, 10) for p in q])
st -= U(cyl(sp - sn * .02, sp + sn * .02, .0054, n=24), cyl(sp + sn * t_, sp + sn * .03, .0118, n=28), cyl(B0 + V(.02, 0, 0), B0 - V(.02, 0, 0), .0054, n=24), cyl(B0 - V(t_, 0, 0), B0 - V(.03, 0, 0), .0124, n=28))
TW = xf((B0 + sp) / 2)
STO = sn * .0280 + V(-.045, 0, 0)
L('stay_lh', 'Front manifold stay', 'exhaust', [(put(st, inv(TW)), 'dark_steel')], [TW], out=STO, via=[sn * .0280], fn='Props the lower end of the front converter on the engine, so its weight does not hang on the studs.',
  note='Simplified: Toyota’s stay is a pressed box with the same two holes (RM915E 14-155). The boss on the block is in Toyota’s left view of the block (RM917E 14-62); that the stay goes to this one, and its size, are by eye. The manual is not of one mind: its steps bolt the stay to the engine (RM915E 14-164, 14-166), which is followed here, while its torque table names the transaxle (RM915E 03-18).')
L('stay_bolt_ex', 'Stay bolt', 'exhaust', [(screwbolt(.010, .0220, threaded=.0190, n=20), 'dark_steel')], [xf(B0 - V(t_, 0, 0), z=(-1, 0, 0), x=(0, 0, 1))], out=STO + V(-.040, 0, 0), via=[V(-.040, 0, 0)], thread=(.010, .00125, .0180), fits='block', book='exhaust/stay_bolt', fn='Holds the stay on the block.', note='Published torque 34 N·m (RM915E 14-166). Size by eye.')
L('stay_nut', 'Stay nut', 'exhaust', same='manifold_nut', at=[xf(sp + sn * t_, z=sn) @ spin_(math.radians(195))], out=STO + sn * .0300, via=[sn * .0400], thread=(.010, .00125, .0100), fn='Holds the stay on the stud of the converter.', note='Published torque 34 N·m (RM915E 14-166). Size by eye.')

# ---- air-fuel sensor: drawn once, +z along its axis with the seat of its gasket at zero ------------------------------------------
SEN = [EXFR[1] @ xf(SR, z=SRD, x=(1, 0, 0)), EXFR[-1] @ xf(SL, z=SLD, x=(0, 0, 1))]
sou = [T[:3, 2] for T in SEN]
OS = [s * .0700 for s in sou]
A_ = lambda id, nm, geo, d, **k: L(id, nm, 'exhaust', geo, SEN, out=[o + s * d for o, s in zip(OS, sou)], via=[OS], book='exhaust/af_sensor', **k)
gt = .0018                                                                          # crush ring
QUAD = [math.pi / 4 + k * math.pi / 2 for k in range(4)]
sh_ = U(cyl((0, 0, gt + .0030), (0, 0, gt + .0125), .022 / math.sqrt(3), n=6) ^ turn([(0, gt), (.0129, gt + .0020), (.0129, gt + .0108), (.0112, gt + .0125), (0, gt + .0125)], n=36), turn([(0, gt), (.0112, gt), (.0122, gt + .0008), (.0122, gt + .0024), (.0112, gt + .0034), (0, gt + .0034)], n=40),
        zeroed(thread(.018, .0015, -.0085, gt - .0002, 20), .018, .0015), turn([(0, -.0120), (.0071, -.0120), (.0076, -.0114), (.0076, -.0080), (.0079, -.0078), (.0079, gt + .0010), (0, gt + .0010)], n=32), turn([(0, gt + .0120), (.0098, gt + .0120), (.0098, .0190), (.0090, .0200), (0, .0200)], n=36))
sh_ -= turn([(0, -.02), (.0062, -.02), (.0062, -.0050), (.0074, -.0030), (.0074, .0090), (.0084, .0105), (.0084, .03), (0, .03)], n=32) + turn([(0, -.0121), (.0062, -.0121), (.0062, -.0119), (.00703, -.01103), (.00703, -.00977), (0, -.00977)], n=36)      # hollow, with a groove that holds the rim of the outer cover
A_('af_shell', 'Air-fuel sensor body', [(sh_, 'steel')], 0., thread=(.018, .0015, .0080), fits='af_cover_outer af_cover_inner af_element af_sleeve af_gasket', fn='Screws into the manifold and holds everything else.',
   note='That a sensor sits ahead of each converter is from Toyota (NCF209E EG-64). Its inside follows sensors of this kind in general, sizes by eye. No torque was found for these two; Toyota gives 44 N·m for the oxygen sensors in the front pipe (RM915E 15-9).')
A_('af_gasket', 'Air-fuel sensor gasket', [(washer(.0092, .0116, gt, crush=True, n=36), 'steel')], -.0220, fits='af_shell', fn='Crushes flat and seals the sensor in its boss.', note='By eye.')


def tip(r, z0, z1, w, rows, k, hr):
    """Closed tube with holes: a cage over the sensing tip."""
    m = turn([(r - w, z1), (r + .0009, z1), (r + .0009, z1 - .0012), (r, z1 - .0020), (r, z0 + .0010), (r - .0010, z0), (0, z0), (0, z0 + w), (r - w - .0006, z0 + w), (r - w, z0 + .0012)], n=36)
    return m - U([cyl((0, 0, z), ((r + .002) * math.cos(a), (r + .002) * math.sin(a), z), hr, n=10) for j, z in enumerate(rows) for a in (np.arange(k) + .5 * (j % 2)) * 2 * np.pi / k], cyl((0, 0, z0 - .002), (0, 0, z0 + .002), hr * 1.2, n=12))


A_('af_cover_outer', 'Outer tip cover', [(tip(.0061, -.0270, -.0098, .0004, (-.0225, -.0160), 6, .0011), 'steel')], -.0610, fits='af_shell', fn='Lets exhaust in through small holes but keeps the hot stream and water drops off the tip.', note='By eye.')
A_('af_cover_inner', 'Inner tip cover', [(tip(.0047, -.0250, -.0100, .0004, (-.0195, -.0140), 6, .0009), 'steel')], -.0440, fits='af_shell', fn='A second cage. Its holes are turned against those of the outer one, so the gas has to go round a corner.', note='By eye.')
el = turn([(0, -.0225), (.0014, -.0223), (.0023, -.0214), (.0026, -.0200), (.0033, -.0060), (.0060, -.0040), (.0072, -.0020), (.0072, .0060), (.0046, .0085), (.0042, .0220), (.0025, .0220), (.0022, -.0190), (.0014, -.0204), (0, -.0208)], n=36)
A_('af_element', 'Sensing element', [(el, 'ceramic'), (turn([(.0025, -.0198), (.00275, -.0198), (.00318, -.0110), (.0029, -.0110)], n=36) - el, 'dark_steel')], .0450, fits='af_shell af_heater', fn='A thimble of special ceramic, exhaust outside and clean air inside. The current it lets through shows how much oxygen is left.', note='By eye.')
A_('af_heater', 'Heater rod', [(turn([(0, -.0188), (.0013, -.0186), (.0016, -.0180), (.0016, .0300), (0, .0300)], n=20), 'white'), (U([cyl((s * .0009, 0, .0296), (s * .0009, 0, .0360), .0004, n=8) for s in (-1, 1)]), 'steel')], .0980, fits='af_element af_insulator', fn='Brings the ceramic to working heat within seconds after a cold start.', note='By eye.')
# across: the sleeve measures 10.1 mm on the rear manifold and 12.8 on the front one, the collar and ring over its foot 14.0 and 16.2, the end of the grommet 7.7 and 9.5, the lead 5.3 and 5.1 (NCF209E EG-64, scaled on the studs)
ins = turn([(.0050, .0095), (.0080, .0106), (.0080, .0145), (.0076, .0149), (.0076, .0203), (.0069, .0223), (.0069, .0258), (.0053, .0276), (.0053, .0392), (.0047, .0400), (.0020, .0400), (.0020, .0240), (.0050, .0235)], n=36) - U([cyl((.0037 * math.cos(a), .0037 * math.sin(a), .0245), (.0037 * math.cos(a), .0037 * math.sin(a), .05), .0010, n=10) for a in QUAD])
A_('af_insulator', 'Insulator', [(ins, 'white')], .1250, fits='af_shell', fn='Keeps the four contacts apart and away from the metal.', note='By eye, made to fit the sleeve.')
q_ = [(.0083, .0150), (.0083, .0206), (.0076, .0226), (.0076, .0261), (.0060, .0279), (.0060, .0480), (.0056, .0485), (.0056, .0505), (.0060, .0510), (.0060, .0562)]
slv = turn(q_ + [(r - .0005, z) for r, z in q_[::-1]], n=40) - U([cyl((0, 0, .0460), (.012 * math.cos(a), .012 * math.sin(a), .0460), .0009, n=10) for a in np.arange(4) * math.pi / 2])
A_('af_sleeve', 'Sensor sleeve', [(slv, 'steel')], .1620, fits='af_shell af_grommet', fn='Covers the contacts. The small holes let in the clean air the sensor compares with.', note='12 mm across. Toyota’s drawing of the two manifolds shows it once 10 and once 13 mm wide (NCF209E EG-64); a size is not printed. The wider foot under the collar of the body follows it roughly, the rest is by eye.')
wv = [(.0032 * math.cos(a), .0032 * math.sin(a)) for a in QUAD]
core_ = lambda x, y, r: pipe([(x * 1.16, y * 1.16, .0400), (x, y, .0480), (x, y, .0520), (x * .5, y * .5, .0575), (x * .5, y * .5, .0630)], r, 10, 4)      # one of the four wires, from its contact into the lead
A_('af_grommet', 'Sensor grommet', [(turn([(0, .0512), (.0050, .0512), (.0054, .0520), (.0054, .0560), (.0043, .0568), (.0043, .0602), (.0038, .0608), (0, .0608)], n=32) - U([core_(x, y, .00105) for x, y in wv], cyl((0, 0, .0572), (0, 0, .07), .00262, n=24)), 'rubber')], .1950, fits='af_sleeve af_lead', fn='Squeezed in the sleeve. It keeps water out where the wires leave.', note='Its end is 8.6 mm across, the middle between 7.7 and 9.5 mm on Toyota’s two drawings (NCF209E EG-64). The part inside the sleeve is by eye.')
lp = [(0, 0, .0573), (0, 0, .0900), (0, .0060, .1100), (0, .0240, .1260), (0, .0480, .1300), (0, .0700, .1240)]
hs, pn = socket_(4, .0170, .0140, back=.0060, deep=.0120, wall=.0014, rows=2, r=.0025)
end_ = xf(V(0, .0690, .1243) + unit(0, .965, -.26) * .0180, z=unit(0, .965, -.26), x=unit(0, .26, .965))
A_('af_lead', 'Sensor lead and plug', [(U([core_(x, y, .0009) for x, y in wv]), 'loom'), (pipe(lp, .0026, 16, 5), 'black'), (put(hs, end_), 'black'), (put(pn, end_), 'steel')], .2250, fits='af_grommet af_insulator', fn='Four wires: two for the signal, two for the heater. The plug joins the engine’s harness.',
   note='5.2 mm thick, scaled from NCF209E EG-64. The rest is by eye; the short lead with a square plug is in Toyota’s drawing (RM915E 14-155).')

# ---- order -----------------------------------------------------------------------------------------------------------------------
S_ = lambda *a, **k: step('exhaust', *a, **k)
AF = ['af_shell', 'af_gasket', 'af_cover_outer', 'af_cover_inner', 'af_element', 'af_heater', 'af_insulator', 'af_sleeve', 'af_grommet', 'af_lead']
mesh_up(__name__, only='manifold_nut stay_bolt_ex')      # the angle of the sensors matters, so their holes follow them
S_(AF, 'Unplug both air-fuel sensors and unscrew them. Here each one also opens to show its inside; a real sensor is crimped shut.', back='Screw both sensors in and plug them in.', tool='22 mm sensor socket', care='The exhaust must be cold. Do not drop a sensor: its ceramic breaks.', src='RM915E 14-159')
S_([('manifold_nut', range(6))], 'Undo the six nuts of the rear manifold a little at a time.', back='Tighten the six nuts in several rounds: upper middle, the two at the lower right, upper left, lower left, upper right.', tool='14 mm socket', torque=(49, ''), src='RM915E 14-164, 14-166')
S_(['manifold_rh', 'cone_rh', ('catalyst_core', [0])], 'Draw the rear manifold off its studs. Its converter is part of it; here it opens to show the core.', back='Slide the rear manifold on its studs.', care='Heavy: hold it with both hands.', src='RM915E 14-164')
S_(['gasket_rh'], 'Take off the rear gasket.', back='Hang a new gasket on the studs.', src='RM915E 14-164')
S_(['stay_nut', 'stay_bolt_ex'], 'Undo the nut and the bolt of the front manifold’s stay.', back='Tighten the nut and the bolt of the stay.', tool='14 mm socket', torque=(34, ''), src='RM915E 14-164, 14-166')
S_(['stay_lh'], 'Take the stay off its stud.', back='Hang the stay on its stud.', src='RM915E 14-164')
S_([('manifold_nut', range(6, 12))], 'Undo the six nuts of the front manifold a little at a time.', back='Tighten the six nuts evenly, in several rounds.', tool='14 mm socket', torque=(49, ''), src='RM915E 14-164, 14-166')
S_(['manifold_lh', 'cone_lh', ('catalyst_core', [1])], 'Draw the front manifold off its studs. Here it opens to show the core.', back='Slide the front manifold on its studs.', care='Heavy: hold it with both hands.', src='RM915E 14-164')
S_(['gasket_lh'], 'Take off the front gasket.', back='Hang a new gasket on the studs.', src='RM915E 14-164')


def moves(say=print):
    """Follow the exhaust from every port through the core to the outlet. Returns what does not work."""
    bad = []
    for b, k, man, cone, gsk, nm in ((1, 0, 'manifold_rh', 'cone_rh', 'gasket_rh', 'rear'), (-1, 1, 'manifold_lh', 'cone_lh', 'gasket_lh', 'front')):
        I = inv(EXFR[b])
        own = lambda i, n=0: put(stands(i)[n], I)
        core, shut = own('catalyst_core', k), put(cyl((0, 0, .0400), (0, 0, .0410), RB + .0004, n=72), I @ KP[k])
        (C, d, end), (Fc, a, body), (S, sd) = ((RC1, RD, REND), (RF, RA, .0265), (SR, SRD)) if b > 0 else ((LC1, LD, LEND), (LF, LA, .0256), (SL, SLD))
        lids = [box((.0965, 0, .0004), (.40, .20, .0004)), cyl(V(*Fc) + a * .0040, V(*Fc) + a * .0050, body + .0010, n=48), cyl(S - sd * .0020, S - sd * .0010, .0096, n=28),      # head, front pipe, sensor
                put(turn([(RCAN - .0020, end - .0020), (RCAN + .0021, end - .0020), (RCAN + .0021, end + .0020), (RCAN - .0020, end + .0020)], n=72), xf(C, z=d))]      # the weld between housing and cone, which are one part in reality
        metal = [own(man), own(cone), *[own(gsk).translate([0, 0, s * 8e-5]) for s in (-1, 1)], *lids]      # the gasket is pressed into both faces
        bb = np.array(U(metal).bounding_box())
        lo, hi = bb[:3] - .004, bb[3:] + .004
        ports, out_, tip_ = [V(x, 0, .0100) for x in EXPORT], V(*Fc) + a * .0015, S - sd * .0285
        r_ = rooms(U(*metal, core), lo, hi)
        way = [r_.of(p) for p in ports]
        if None in way or len(set(way)) > 1 or r_.of(out_) != way[0]:
            bad.append(f'{nm}: exhaust does not get from every port through the core to the outlet: {way}, {r_.of(out_)}')
        if way[0] == r_.of(lo + .001):
            bad.append(f'{nm}: exhaust gets out into the open')
        if r_.of(tip_) != way[0]:
            bad.append(f'{nm}: the tip of the sensor does not stand in the gas')
        r_ = rooms(U(*metal, core, shut), lo, hi)
        if r_.of(ports[0]) == r_.of(out_):
            bad.append(f'{nm}: gas slips past the core')
        say(f'  {nm}: three ports, the core and the outlet are one passage of {sum(m.volume() for m in [r_.parts[r_.of(ports[0])], r_.parts[r_.of(out_)]]) * 1e6:.0f} cm3 besides the core')
    return bad


if __name__ == '__main__':
    print('\n'.join(moves()) or 'works')
