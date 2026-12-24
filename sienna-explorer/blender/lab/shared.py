"""What the modules of the bench share: where the crankshaft stands, the way of the two banks, the timing belt's pitch line, and two small tools. No pieces here."""
from geo import *

SHIFT = np.array([.068, -.067, .045])                                               # where the crank's own frame stands on the bench; core.py uses the part along y
XC, ZC = -.175 + SHIFT[0], .425 + SHIFT[2]                                          # crankshaft centreline on the bench
S30, C30 = .5, math.sqrt(3) / 2
bank_of = lambda n: 1 if n % 2 else -1                                              # +1 rear bank (1-3-5), -1 front bank (2-4-6)
A = lambda b: V(b * S30, 0, C30)                                                    # along the bore, away from the crank
O = lambda b: V(b * C30, 0, -S30)                                                   # toward the exhaust side
PSI = {n: math.radians(30 * bank_of(n) + 120 * (n - 1)) for n in range(1, 7)}   # crankpin angle at rest; engine turns toward -psi
PITCH = .008                                                                # timing belt, tooth to tooth
RCR, RCAM, BACK = 24 * PITCH / 2 / math.pi, 48 * PITCH / 2 / math.pi, .0017         # pitch radii of its pulleys, and how far the belt's back stands off its pitch line


def bk(b, s, t, y):
    """A point of bank b: s up the bore from the crank, t out toward the exhaust, y along the crank."""
    return V(XC, y, ZC) + A(b) * s + O(b) * t


def belt_line(circles, n=5):
    """Pitch line of the belt as points, and its length."""
    p = belt_path(circles, seg=.02 / n)
    d = np.linalg.norm(np.roll(p, -1, 0) - p, axis=1)
    return p[d > 1e-9], d.sum()


def teeth_on(circle, spots):
    """Angle that lines a pulley's grooves up with the belt teeth lying on it."""
    x, z, r = circle[:3]
    on = [p for p in spots if abs(math.hypot(p[0] - x, p[1] - z) - r) < 2e-5]
    k = 2 * math.pi / round(2 * math.pi * r / PITCH)
    return math.atan2(on[len(on) // 2][1] - z, on[len(on) // 2][0] - x) % k, k


def thin(m, n):
    """The same surface with about n triangles, so flat areas of a casting cost little."""
    import bpy
    v, f = arrays(m)
    if len(f) <= n:
        return m
    me = bpy.data.meshes.new('thin')
    me.from_pydata(v.tolist(), [], f.tolist())
    ob = bpy.data.objects.new('thin', me)
    bpy.context.scene.collection.objects.link(ob)
    ob.modifiers.new('d', 'DECIMATE').ratio = n / len(f)
    q = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    q.calc_loop_triangles()
    v, f = np.array([p.co[:] for p in q.vertices]), np.array([t.vertices[:] for t in q.loop_triangles])
    bpy.data.objects.remove(ob)
    for x in (me, q):
        bpy.data.meshes.remove(x)
    return solid(v, f)


def sheet(P, t):
    """Pressed sheet: a grid of points (rows, columns, xyz) given a thickness."""
    P = np.asarray(P, float)
    n = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
    Q = P + n / np.linalg.norm(n, axis=2)[..., None] * t
    k, m = P.shape[:2]
    g = lambda i, j, s: (i * m + j) + s * k * m
    f = [q for i in range(k - 1) for j in range(m - 1) for s in (0, 1) for q in (lambda a, b, c, d: ((a, b, c), (a, c, d)) if s else ((a, c, b), (a, d, c)))(g(i, j, s), g(i + 1, j, s), g(i + 1, j + 1, s), g(i, j + 1, s))]
    rim = [(i, 0) for i in range(k)] + [(k - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(k - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
    f += [q for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]) for q in ((g(a, b, 0), g(c, d, 0), g(c, d, 1)), (g(a, b, 0), g(c, d, 1), g(a, b, 1)))]
    v = np.vstack([P.reshape(-1, 3), Q.reshape(-1, 3)])
    s = solid(v, np.array(f))
    return s if s.volume() > 0 else solid(v, np.array(f)[:, ::-1])
