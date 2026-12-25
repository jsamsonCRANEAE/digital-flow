"""Flipbooks: every step of cutting the top and the sides, rendered in Cycles at true scale from the shared geometry.
cutting.py <out dir> <step|all> [frame|all] [samples] [width]     then  python blender/flipbook.py <out dir> packs web/steps/*.webp

Each step is a function of time u, 0 to 1, that poses real parts. All lengths are millimetres."""
import sys, os
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from lib import *
import tools, workshop
from game.core import geometry as G

Z = workshop.BENCH_Z
FRAMES = 16
_t0 = {}
ease = lambda a: (lambda v: v * v * (3 - 2 * v))(min(1., max(0., a)))
part = lambda u, a, b: min(1., max(0., (u - a) / (b - a)))              # how far u is through the stretch a..b


def deform(o, f):
    """Reshape a mesh from its first pose with f(points in mm) -> points in mm."""
    me = o.data
    if o.name not in _t0:
        c = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', c); _t0[o.name] = c.reshape(-1, 3) / MM
    me.vertices.foreach_set('co', (f(_t0[o.name].copy()) * MM).astype('f4').ravel()); me.update()


def bars(name, w, l, t, material, loc=(0, 0, 0), n=(1, 24), uvoff=(0, 0), mirror=False):
    """A board w (x) by l (y) by t (z, up from 0) with enough vertices to bend or gap."""
    bm = bmesh.new(); xs, ys = np.linspace(0, w, n[0] + 1), np.linspace(0, l, n[1] + 1)
    g = [[[bm.verts.new((x, y, z)) for y in ys] for x in xs] for z in (0, t)]
    for k in (0, 1):
        for i in range(n[0]):
            for j in range(n[1]):
                q = (g[k][i][j], g[k][i + 1][j], g[k][i + 1][j + 1], g[k][i][j + 1]); bm.faces.new(q if k else q[::-1])
    for i in range(n[0]):
        for j in (0, n[1]): bm.faces.new((g[0][i][j], g[0][i + 1][j], g[1][i + 1][j], g[1][i][j]))
    for j in range(n[1]):
        for i in (0, n[0]): bm.faces.new((g[0][i][j], g[0][i][j + 1], g[1][i][j + 1], g[1][i][j]))
    o = finish(name, bm, material, 30, 'y'); uv_wood(o, 'y', uvoff, mirror); move(o, loc); return o


def seamed(o):
    """Split a mirrored plate along its centre joint, so no triangle averages the grain of both halves."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(1, 0, 0), dist=1e-7); bm.to_mesh(o.data); bm.free(); uv_wood(o, 'y', (0, 0), True); return o


def line(name, pts, w=.7, m='ink'):
    return sweep(name, pts, w, m, 6)


def ghost(name, poly, m, alpha):
    """A flat translucent patch in the x-y plane."""
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, 0)) for x, y in poly]); o = finish(name, bm, 'ink', 0, None)
    k = bpy.data.materials.new(name); k.use_nodes = True; b = k.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = srgb(m); b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = 1; o.data.materials.clear(); o.data.materials.append(k); return o


def frame(o, loc, ax, ay, az=None):
    """Place o at loc (mm) with its x and y axes along ax and ay."""
    ax, ay = Vector(ax).normalized(), Vector(ay).normalized(); az = ax.cross(ay).normalized(); ay = az.cross(ax)
    o.matrix_world = Matrix.Translation(Vector(loc) * MM) @ Matrix((ax, ay, az)).transposed().to_4x4()
    return o


def look(eye, at, lens=50, f=4.5):
    s = bpy.context.scene; c = s.camera; c.location = Vector(eye) * MM; d = (Vector(at) - Vector(eye)) * MM; c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens; c.data.dof.use_dof = True; c.data.dof.focus_distance = d.length; c.data.dof.aperture_fstop = f


# ---------- the steps ----------
def split():
    """Halve the bolt with the nata, then halve the half."""
    x0, y0, z0 = 0, -520, 330; H, W, T = 560, 210, 54
    cyl('block', 190, z0, (0, y0, z0 / 2), 'wood:keyaki', 6, segs=64)
    hs = []
    for s in (-1, 1):
        o = bars(f'half{s}', W, H, T / 2, 'wood:sitka', n=(1, 40)); o.data.transform(Matrix.Rotation(math.radians(90), 4, 'X')); o.data.transform(Matrix.Translation(Vector((-W / 2, T / 2 if s > 0 else 0, 0)) * MM)); move(o, (0, y0, z0)); uv_wood(o, 'z', (30, 0)); hs.append((s, o))
    n, k = tools.nata(), tools.kizuchi()
    look((560, y0 - 780, 1330), (30, y0, 760), 44)
    def pose(u):
        c = 0 if u < .25 else .97 * part(u, .25, .8) ** .8; tip = H * (1 - c); fall = ease(part(u, .86, 1)); opn = 11 * part(u, .25, .8) ** .7
        for s, o in hs:
            def bend(p, s=s):
                a = np.clip((p[:, 2] - tip) / max(1, H - tip), 0, 1) if c else 0 * p[:, 2]; p[:, 1] += s * (opn * a ** 1.6 + (fall * 95 * (p[:, 2] / H))); p[:, 2] -= fall * 6 * p[:, 2] / H; return p
            deform(o, bend)
        beat = (u * FRAMES) % 2 < 1; d = min(30, 40 * part(u, .16, .5)); move(n, (0, y0, z0 + H + (60 * (1 - ease(part(u, 0, .14)))) - (d if u > .16 else 0)), (0, 0, 0))
        hit = z0 + H + 46 - (d if u > .16 else 0) + (0 if (u > .14 and beat and u < .84) else 95); move(k, (-52, y0 + 10, hit), (0 if beat else 14, 0, -28)); k.location.x = -.052
    return pose


def gauge():
    """Score the centre line round all four edges, and draw the V that puts the leaves back in order."""
    y0 = 330; o = bars('board', 210, 560, 12, 'wood:sitka', n=(1, 1)); o.data.transform(Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Identity(4)); o.data.transform(Matrix.Rotation(math.radians(90), 4, 'Z')); uv_wood(o, 'x', (0, 0))
    bpy.context.view_layer.update(); P = np.array([v.co for v in o.data.vertices]); o.data.transform(Matrix.Translation(-Vector((P.min(0) + P.max(0)) / 2))); top = Z + 95; move(o, (0, y0, top - 105))
    for s in (-1, 1): box('jaw', (420, 46, 90), (0, y0 + s * (6 + 24), Z + 20), 'wood:oak', 5, uv='x')
    k = tools.kebiki(); ln = box('line', (1, .55, .3), (0, 0, 0), 'ink', 0); v = [line('v1', [(60, y0 - 6, top + .1), (95, y0 + 6, top + .1)], .55, 'ink'), line('v2', [(130, y0 - 6, top + .1), (95, y0 + 6, top + .1)], .55, 'ink')]
    look((330, y0 - 420, top + 260), (40, y0, top - 20), 62, 5.6)
    def pose(u):
        w = ease(part(u, .08, .8)); x = 250 - 440 * w; frame(k, (x, y0, top), (1, 0, 0), (0, 1, 0)); k.location.z += .001 if u < .85 else .06; ln.scale = (max(1, (270 - x)), 1, 1); ln.location = Vector(((270 + x) / 2, y0, top + .1)) * MM
        for q in v: q.hide_render = u < .84
    return pose


def _saw(o, near, deep, end_up, a, stroke, W=210):
    """Lay the 300 mm ryoba in the cut: handle low, teeth along a 45 degree line that meets your edge at depth a."""
    d = Vector((0, 1, 1)).normalized(); n = Vector((0, 1, -1)).normalized(); return d, n


def resaw():
    """Saw from the corner, turn the board, saw from the other corner. Both ends of the teeth always run on a line you can see."""
    W, H, T = 210, 560, 12; x0, y0 = 0, 250; z1 = Z + 440; piv = Vector((x0, y0, 0))
    root = bpy.data.objects.new('root', None); bpy.context.scene.collection.objects.link(root); root.location = piv * MM
    leaves = []
    for s in (-1, 1):
        o = bars(f'leaf{s}', W, H, T / 2 - .6, 'wood:sitka', n=(1, 30)); m = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); o.data.transform(m); o.data.transform(Matrix.Translation(Vector((.6 if s > 0 else -(T / 2), -W / 2, z1 - H)) * MM)); uv_wood(o, 'z', (20, 0)); o.parent = root; leaves.append((s, o))
    for s in (-1, 1): j = box('jaw', (46, 300, 100), (s * (T / 2 + 23), 0, Z + 48), 'wood:oak', 5, uv='y'); j.parent = root
    pen = [line('p1', [(T / 2 + .1, -W / 2, z1 - W), (T / 2 + .1, W / 2, z1)], .5), line('p2', [(T / 2 + .1, W / 2, z1 - W), (T / 2 + .1, -W / 2, z1)], .5), line('p3', [(-T / 2 - .1, -W / 2, z1 - W), (-T / 2 - .1, W / 2, z1)], .5), line('p4', [(-T / 2 - .1, W / 2, z1 - W), (-T / 2 - .1, -W / 2, z1)], .5)]
    for q in pen: q.parent = root
    sh = [ghost('done%d' % i, [(0, 0), (1, 0), (0, 1)], '6b2a12', .3) for i in range(4)]
    kf = [box('kerf%d' % i, (1.4, .4, 1), (0, 0, 0), 'ink', 0) for i in range(2)]; w = box('wedge', (5, 34, 60), (0, 0, 0), 'wood:oak', .5, uv='z'); w.parent = root; w.hide_render = True
    s_ = tools.ryoba_300(); look((680, y0 - 700, Z + 760), (20, y0, Z + 270), 48, 6.3)
    def pose(u):
        # three spells: near corner, turned, turned back
        k = 0 if u < .36 else 1 if u < .7 else 2; r = part(u, *((0, .33), (.4, .66), (.74, 1))[k]); turn = [0, 180, 360][k] + (180 * ease(part(u, .66 if k else .32, .74 if k else .42)) if False else 0)
        root.rotation_euler = (0, 0, math.radians(-52 + turn)); root.location = piv * MM
        a = [W * r, W * (r * 1.0), W + W * r][k]
        Rz = Matrix.Rotation(math.radians(-52), 3, 'Z'); d, n = Rz @ Vector((0, 1, 1)).normalized(), Rz @ Vector((0, 1, -1)).normalized(); near = Rz @ Vector((0, -W / 2, 0)) + piv + Vector((0, 0, z1 - a)); st = (-1) ** int(round(u * (FRAMES - 1))) * 32
        frame(s_, near - 48.5 * n + d * (-70 + st), n, d)
        dn = [(a, 0), (W, a), (a, W)][k] if k != 1 else (W, a)                               # depth sawn at body edge -W/2 and at +W/2, in the board's own axes
        lo, hi = (a, 0) if k == 0 else (W, a) if k == 1 else (a, W)
        for i, o in enumerate(sh):
            side = 1 if i < 2 else -1; first = i % 2 == 0; A = lo if first else hi; me = o.data
            # triangle under your corner: depth A at one edge falling to zero toward the other at 45 degrees
            e = -1 if first else 1; reach = min(W, A); drop = A - reach; q = [(e * W / 2, 0), (e * W / 2, -A), (e * W / 2 - e * reach, -drop)]
            co = [(side * (T / 2 + .25), y, z1 + z) for y, z in q]; me.vertices.foreach_set('co', (np.array(co) * MM).astype('f4').ravel()); me.update(); o.parent = root; o.hide_render = A < 2
        for i, (o, A) in enumerate(zip(kf, (lo, hi))): o.parent = root; o.scale = (1, 1, max(1, A)); o.location = Vector((0, (-1 if i == 0 else 1) * (W / 2 + .1), z1 - A / 2)) * MM; o.hide_render = A < 2
        op = 3.5 * part(u, .72, 1); w.hide_render = u < .73; w.location = Vector((0, W / 2 - 24, z1 + 14)) * MM; tip = z1 - max(20, min(lo, hi))
        for s, o in leaves: deform(o, lambda p, s=s: np.c_[p[:, 0] + s * op * np.clip((p[:, 2] - tip) / max(40, z1 - tip), 0, 1) ** 1.5, p[:, 1:]])
    return pose


def book():
    """Open the two leaves like a book. The figure mirrors across the seam."""
    a = bars('A', 205, 540, 4.7, 'wood:sitka', (0, 60, Z + 1), n=(1, 1), uvoff=(12, 0)); b = bars('B', 205, 540, 4.7, 'wood:sitka', n=(1, 1), uvoff=(12, 0)); b.data.transform(Matrix.Translation(Vector((0, 0, 0))))
    marks = [line('m', [(60, 0, 0), (0, 40, 0)], .9), line('n', [(-60, 0, 0), (0, 40, 0)], .9)]
    for q in marks: q.hide_render = True
    look((-130, -430, Z + 700), (0, 300, Z + 30), 46, 5.6)
    def pose(u):
        t = ease(part(u, .1, .9)) * math.pi; piv = Vector((0, 60, Z + 1 + 4.7)); b.matrix_world = Matrix.Translation(piv * MM) @ Matrix.Rotation(-t, 4, 'Y') @ Matrix.Translation(Vector((0, 0, 0)))
        if t > 3.1: b.location.z = (Z + 1 + 4.7) * MM
    return pose


def _kanna_on_side(k, x, y, z):
    """Sole against a vertical edge facing +x."""
    frame(k, (x, y, z + 38), (0, 0, -1), (0, 1, 0)); return k            # its body lies out over the lower board, away from the leaves


def shoot():
    """Both leaves folded together on the shooting board; the plane lies on its side and is pulled toward you."""
    y0 = 350; sb = tools.shooting_board(); move(sb, (0, y0, Z)); a = bars('A', 205, 540, 4.7, 'wood:sitka', (-202, y0 - 270, Z + 36), n=(1, 1)); b = bars('B', 205, 540, 4.7, 'wood:sitka', (-202, y0 - 270, Z + 40.8), n=(1, 1), uvoff=(3, 0))
    hold = box('hold', (60, 380, 22), (-120, y0, Z + 57), 'wood:oak', 3, uv='y'); k = tools.kanna(); look((430, y0 - 720, Z + 520), (10, y0 - 10, Z + 30), 52, 5.6); cs = []
    for i in range(4): c = workshop.curl((0, 0, 0), 2.2 + .4 * i, 5 + i, 9, (0, 0, 0), i); cs.append(c)
    def pose(u):
        w = (u * 2) % 1 if u < .999 else 1; y = y0 + 300 - 560 * ease(w); _kanna_on_side(k, 3.4, y, Z + 18)
        for i, c in enumerate(cs):
            live = u > .18 * i + .1; c.hide_render = not live; move(c, (42 + 9 * i, y - 6 if i == 3 and u < .95 else y0 - 40 - 70 * i, Z + 30 + 6 * i), (90, 20 * i, 40 * i))
    return pose


def light_test():
    """Hold the closed joint against the window. Light means a gap. The gap is drawn eight times life size."""
    x0, y0, z0 = -1130, 1500, 1000; a = bars('A', 205, 540, 4.7, 'wood:sitka', n=(1, 60)); b = bars('B', 205, 540, 4.7, 'wood:sitka', n=(1, 60)); up = Matrix.Rotation(math.radians(90), 4, 'X')
    for s, o in ((1, a), (-1, b)): o.data.transform(Matrix.Scale(s, 4, (1, 0, 0))); o.data.transform(up); o.data.transform(Matrix.Translation(Vector((0, y0, z0)) * MM)); uv_wood(o, 'z', (12, 0), True); o.location.x = x0 * MM; o.data.flip_normals() if s < 0 else None
    # paper lit by the sun, close behind the leaves, and an exposure set for the window: the leaves fall into shade and any gap glows
    m = bpy.data.materials.new('sunlit paper'); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, .86, .62, 1); e.inputs[1].default_value = 26; n.links.new(e.outputs[0], n.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    lit = box('lit', (404, 1, 536), (x0, y0 + 14, z0 + 270), 'washi', 0); lit.data.materials.clear(); lit.data.materials.append(m); bpy.context.scene.view_settings.exposure -= 1.5
    look((x0 + 70, 560, z0 + 330), (x0, y0, z0 + 268), 60, 8)
    def pose(u):
        g = 2.6 * (1 - ease(part(u, .1, .9)))
        def f(p, s): t = (p[:, 2] - z0) / 540; h = g * (4 * t * (1 - t)) * (.8 + .2 * np.sin(9 * t)); p[:, 0] += s * np.where(np.abs(p[:, 0]) < 1, h / 1 * 1.0, 0); return p
        deform(a, lambda p: f(p, 1)); deform(b, lambda p: f(p, -1))
    return pose


def press():
    """The raised strip makes a low tent between two rows of tacks. Pressed flat, it squeezes the seam."""
    y0 = 340; box('bed', (520, 620, 20), (0, y0, Z + 10), 'wood:hinoki', 1.5, uv='y'); z = Z + 20; box('paper', (150, 600, .4), (0, y0, z + .3), 'washi', 0); up = 26
    a = bars('A', 200, 540, 4.7, 'wood:sitka', n=(1, 1), uvoff=(12, 0)); b = bars('B', 200, 540, 4.7, 'wood:sitka', n=(1, 1), uvoff=(12, 0)); b.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); b.data.flip_normals()
    for s in (-1, 1):
        for k in range(12): cyl('tack', 1.1, 17, (s * 201.5, y0 - 255 + k * 46, z + 8), 'steel', .3); cyl('hd', 3, 1.4, (s * 201.5, y0 - 255 + k * 46, z + 17), 'steel', .4)
    st = box('strip', (14, 640, 6), (0, 0, 0), 'wood:oak', .6, uv='y'); cap = box('caul', (46, 600, 30), (0, 0, 0), 'wood:oak', 2.5, uv='y'); wt = [join(f'wt{i}', [cyl('w', 40, 62, (0, 0, 31), 'iron', 4), cyl('k', 9, 16, (0, 0, 70), 'iron', 3)]) for i in range(3)]; gl = box('glue', (2.4, 540, .7), (0, y0, 0), 'glue', .2)
    p2 = box('paper2', (90, 600, .4), (0, 0, 0), 'washi', 0); look((330, -640, Z + 520), (0, y0 - 30, Z + 30), 47, 6.3)
    def pose(u):
        out = ease(part(u, .28, .45)); dn = ease(part(u, .45, .6)); rise = 6 * 3 * (1 - dn)                        # drawn three times as tall as life so it can be seen
        q = math.asin(rise / 200)
        for s, o in ((1, a), (-1, b)): o.matrix_world = Matrix.Translation(Vector((s * 200 * math.cos(q) * 0, y0 - 270, z + .8)) * MM) @ Matrix.Translation(Vector((0, 0, rise)) * MM) @ Matrix.Rotation(s * q, 4, 'Y')
        move(st, (0, y0 - 420 * out, z + rise / 2)); st.scale.z = max(.05, rise / 6) if out < 1 else .05; st.hide_render = out >= 1; gl.location.z = (z + 5.6 + rise) * MM - 0; gl.hide_render = not .16 < u < .62; gl.location.x = 0
        c = ease(part(u, .62, .76)); p2.hide_render = cap.hide_render = u < .62; move(cap, (0, y0, z + 21.5 + 130 * (1 - c))); move(p2, (0, y0, z + 6))
        for i, o in enumerate(wt): v = ease(part(u, .74 + .06 * i, .86 + .06 * i)); o.hide_render = v <= 0; move(o, (0, y0 - 190 + 190 * i, z + 36.5 + 150 * (1 - v)))
    return pose


def outline():
    """Saw 4 mm outside the line. The saw stands still in the notch of a board, handle below so each pull presses the plate down; the plate is fed and turned."""
    o = G.outline(360); keep = o + 4 * _normal(o); stock = np.array([(-203, 24), (203, 24), (203, -519), (-203, -519)], float); ay, th = -78, 20; z = Z + th
    slab('pin', [(-345, -205), (-46, -205), (-1.6, ay), (1.6, ay), (46, -205), (270, -205), (270, 290), (-345, 290)], Z, z, 'wood:hinoki', bevel=1, uv='x')
    for q in (30, 235): join('clamp%d' % q, [cyl('c', 15, 46, (-315, q, z + 23), 'iron', 3), cyl('t', 5, 60, (-315, q, z + 60), 'steel', 1, rot=(90, 0, 0))])   # on the side the plate never swings over
    good = seamed(slab('good', keep, 0, 3.1, 'wood:sitka', mirror=True)); bad = seamed(slab('bad', stock, 0, 3.1, 'wood:sitka', holes=[keep + .5 * _normal(keep)], mirror=True))
    pl = line('pencil', np.r_[np.c_[o, np.full(len(o), 3.2)][::3], [(*o[0], 3.2)]], .6, 'ink'); s = tools.mawashibiki(); d0 = keep[1] - keep[0]; d0 /= np.linalg.norm(d0); q = np.linspace(0, 1, 14)[:-1, None]; e0 = np.array([-d0[0] * 95, 24.]); m0 = keep[0] - d0 * 45
    path = np.r_[(1 - q) ** 2 * e0 + 2 * q * (1 - q) * m0 + q * q * keep[0], keep, keep[:1]]; kf = {}; n = len(path); at = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; at /= at[-1]
    look((430, -800, Z + 470), (10, -20, Z - 20), 42, 8)
    def pose(u):
        i = int(np.searchsorted(at, .015 + .985 * part(u, 0, .85))); i = min(n - 1, i); p = path[i]; t = path[min(n - 1, i + 3)] - path[max(0, i - 3)]; g = math.pi / 2 - math.atan2(t[1], t[0])
        M = Matrix.Translation(Vector((0, ay, z + .1)) * MM) @ Matrix.Rotation(g, 4, 'Z') @ Matrix.Translation(Vector((-p[0], -p[1], 0)) * MM)
        if 'k' in kf: bpy.data.objects.remove(kf.pop('k'))
        kf['k'] = sweep('kerf', np.c_[path[:i + 1], np.full(i + 1, 2.9)], .8, 'ink', 6)
        for q in (good, bad, pl, kf['k']): q.matrix_world = M
        st = (-1) ** int(round(u * (FRAMES - 1))) * 28; frame(s, (0, ay - 4, z - 108 + st), (0, 1, 0), (0, 0, 1)); s.hide_render = u > .87; d = ease(part(u, .87, 1)); bad.matrix_world = Matrix.Translation(Vector((-150 * d, -60 * d, 70 * d)) * MM) @ M @ Matrix.Rotation(-.25 * d, 4, 'Y'); kf['k'].hide_render = u > .87
    return pose


def _normal(p):
    t = np.roll(p, -1, 0) - np.roll(p, 1, 0); n = np.c_[t[:, 1], -t[:, 0]] / np.linalg.norm(t, axis=1)[:, None]; c = p - p.mean(0)
    return n if np.sum(n * c) > 0 else -n


def hole():
    """Score one face, turn the plate over on the same pin hole, finish from the other face."""
    y0 = 560; z = Z + 20; box('bed', (520, 640, 18), (0, 300, Z + 9), 'wood:hinoki', 1.5, uv='y'); h = circle(51, 96, (0, G.HOLE_Y)); o = G.outline(360); keep = o + 4 * _normal(o)
    root = bpy.data.objects.new('hr', None); bpy.context.scene.collection.objects.link(root); root.location = Vector((0, y0 + G.HOLE_Y, z)) * MM
    top = slab('top', keep, -1.55, 1.55, 'wood:sitka', holes=[h * 1.0 + 0], mirror=True); plug = slab('plug', circle(50.3, 96, (0, G.HOLE_Y)), -1.55, 1.55, 'wood:sitka', holes=[circle(3.1, 24, (0, G.HOLE_Y))], mirror=True)
    ros = [slab('r1', circle(65, 120, (0, G.HOLE_Y)), 1.5, 1.58, 'wood:ebony', holes=[circle(63.8, 120, (0, G.HOLE_Y))]), slab('r2', circle(63.8, 120, (0, G.HOLE_Y)), 1.5, 1.57, 'pearl', holes=[circle(57, 120, (0, G.HOLE_Y))]), slab('r3', circle(57, 120, (0, G.HOLE_Y)), 1.5, 1.58, 'wood:ebony', holes=[circle(55.8, 120, (0, G.HOLE_Y))])]
    fill = slab('web', circle(51.2, 96, (0, G.HOLE_Y)), -1.2, 1.2, 'wood:sitka', holes=[circle(50, 96, (0, G.HOLE_Y))], mirror=True)
    for q in (top, plug, fill): seamed(q)
    for q in (top, plug, fill, *ros): q.data.transform(Matrix.Translation(Vector((0, -G.HOLE_Y, 0)) * MM)); q.parent = root
    c = tools.hole_cutter(); look((190, y0 + G.HOLE_Y - 560, Z + 470), (0, y0 + G.HOLE_Y, Z + 25), 52, 6.3)
    def pose(u):
        fl = ease(part(u, .42, .58)); root.rotation_euler = (0, math.pi * fl, 0); root.location.z = (z + 1.6 + 215 * math.sin(math.pi * fl)) * MM; on = u < .4 or .6 < u < .86; c.hide_render = not on; a = 9.2 * (u if u < .5 else u - .6) * 2.1; move(c, (0, y0 + G.HOLE_Y, z + 3.4), (0, 0, math.degrees(a) - 40)); done = u > .86; fill.hide_render = done; v = ease(part(u, .86, 1)); plug.location = (0, 0, 0); plug.location = Vector((40 * v, -60 * v, -120 * v)) * MM; plug.rotation_euler = (.5 * v, .3 * v, .5 * v)
    return pose


def pair():
    """Two leaves from one board, still in order. Open them like a book: that is a left and a right. Two alike would be two lefts."""
    P = G.side_profile(61); L = P[-1, 0]; y0 = 330; a = bars('A', 125, 800, 3.4, 'wood:rosewood', n=(1, 1), uvoff=(40, 0)); b = bars('B', 125, 800, 3.4, 'wood:rosewood', n=(1, 1), uvoff=(40, 0)); R = Matrix.Rotation(math.radians(90), 4, 'Z')
    for q in (a, b): q.data.transform(Matrix.Translation(Vector((0, -400, 0)) * MM)); q.data.transform(R)
    def chalk(sx, n):
        w = P[:, 0] - L / 2; e = line(n, np.c_[-w, P[:, 3], np.full(61, 3.5)], .9, 'plastic_white'); t = line(n + 't', [(400, 1.2, 3.5), (-400, 1.2, 3.5)], .7, 'vermilion'); v = [line(n + 'v', [(300, 1, 3.5), (330, 30, 3.5), (360, 1, 3.5)], .9, 'plastic_white')]
        return join(n, [e, t] + v)
    ca, cb = chalk(1, 'ca'), chalk(-1, 'cb'); look((-120, -620, Z + 640), (0, y0, Z), 44, 5.6)
    def pose(u):
        t = ease(part(u, .08, .72)) * math.pi; a.matrix_world = Matrix.Translation(Vector((0, y0, Z + 1)) * MM); ca.matrix_world = a.matrix_world.copy(); b.matrix_world = Matrix.Translation(Vector((0, y0, Z + 1 + 3.5)) * MM) @ Matrix.Rotation(t, 4, 'X')
        cb.matrix_world = a.matrix_world.copy() @ Matrix.Diagonal((1, -1, 1, 1)); cb.hide_render = u < .8; ca.hide_render = u < .5
        if t > 3.1: b.location.z = (Z + 1 + 3.4) * MM
    return pose


def side_saw():
    """Saw the back edge to the curved line in a few straight cuts, from the wide tail toward the narrow neck. The top edge stays straight.
    The line hangs just past the front of the bench, so the saw meets nothing but the sides."""
    P = G.side_profile(61); L = P[-1, 0]; y0 = -74; z = Z + 30; box('bed', (900, 190, 28), (0, 67, Z + 14), 'wood:hinoki', 1.5, uv='x'); x = lambda s: L / 2 - s; keep = np.array([(x(s), 125 - d) for s, d in zip(P[:, 0], P[:, 3])]); full = [(400, 125), (-400, 125), (-400, 125 - P[-1, 3]), *keep[::-1], (400, 125 - P[0, 3])]
    good = slab('good', full, 0, 6.8, 'wood:rosewood', uv='x'); wl = [(-400, 0), (400, 0), (400, 125 - P[0, 3] - 1.2), *[(a, b - 1.2) for a, b in keep], (-400, 125 - P[-1, 3] - 1.2)]; bad = slab('bad', wl, 0, 6.8, 'wood:rosewood', uv='x')
    for q in (good, bad): move(q, (0, y0, z))
    ln = line('l', np.c_[keep[:, 0], keep[:, 1] + .6, np.full(61, 6.9)], .8, 'plastic_white'); move(ln, (0, y0, z)); tape = [box('tape', (18, 130, .5), (q, y0 + 62, z + 7), 'washi', 0) for q in (300, 0, -300)]; hold = [box('h', (90, 40, 26), (q, y0 + 100, z + 20), 'wood:oak', 3) for q in (-190, 190)]
    s = tools.ryoba_300(); kf = {}; look((-420, -560, Z + 520), (-30, y0 + 50, Z + 20), 46, 6.3)
    def pose(u):
        f = part(u, 0, .84); i = 60 - int(f * 60); p = keep[i] + [0, -.6]; j = min(60, i + 2); t = keep[max(0, i - 2)] - keep[j]; t = t / np.linalg.norm(t)
        if 'k' in kf: bpy.data.objects.remove(kf.pop('k'))
        if i < 58: q = keep[i:][:, :]; kf['k'] = sweep('kerf', np.r_[np.c_[q[:, 0], q[:, 1] - .6, np.full(len(q), 6.6)], [(-400, q[-1, 1] - .6, 6.6)]], .8, 'ink', 6); move(kf['k'], (0, y0, z))
        st = (-1) ** int(round(u * (FRAMES - 1))) * 30; d = Vector((t[0] * .62, t[1] * .62, .78)).normalized(); n = Vector((t[0], t[1], 0)) - d * (Vector((t[0], t[1], 0)).dot(d)); n.normalize()
        # blade stands up out of the work, leaning back; it is pulled down and toward the body
        frame(s, Vector((p[0], y0 + p[1], z + 4)) - n * 48 - d * (120 + st), n, d); s.hide_render = u > .86; e = ease(part(u, .86, 1)); bad.location = Vector((0, y0 - 70 * e, z - 190 * e)) * MM; bad.rotation_euler = (.6 * e, 0, 0)
    return pose


def bend():
    """Why the edge is curved: bent round the outline, the sawn edge lands on the dome of the back."""
    import guitar
    P = G.side_profile(121); n = 121; h = lambda b: guitar.side_curve(b, n); s = P[:, 0]; bm = bmesh.new(); V = [[bm.verts.new((s[i], j, k)) for j, k in ((0, 0), (0, -1), (2.1, -1), (2.1, 0))] for i in range(n)]
    for i in range(n - 1):
        for j in range(4): bm.faces.new((V[i][j], V[i][(j + 1) % 4], V[i + 1][(j + 1) % 4], V[i + 1][j]))
    bm.faces.new(V[0]); bm.faces.new(V[-1][::-1]); o = finish('strip', bm, 'wood:rosewood', 60, None); me = o.data; lay = me.uv_layers.new(name='grain')
    for l in me.loops: i, j = divmod(l.vertex_index, 4); lay.data[l.index].uv = ((P[i, 3] if j in (1, 2) else 0) / 256 + .1, s[i] / 512)
    me.vertices.foreach_get
    red = {}; y0 = 470; look((-420, -520, Z + 640), (20, y0 - 250, Z + 40), 42, 7)
    def pose(u):
        b = ease(part(u, .05, .95)); Q = h(b); tg = np.gradient(Q, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; N = np.c_[tg[:, 1], -tg[:, 0]]; I = Q + N * 2.1; out = np.zeros((n * 4, 3)); c = Q.mean(0) * (1 - b) + np.array([70, -250]) * b
        up = lambda i: P[i, 2]
        for i in range(n):
            for j, (q, d) in enumerate(((Q, 0), (Q, 1), (I, 1), (I, 0))): out[i * 4 + j] = (q[i, 0] - c[0], q[i, 1] - c[1], P[i, 1] * 0 if not d else up(i))
        me.vertices.foreach_set('co', (out * MM).astype('f4').ravel()); me.update(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50)); move(o, (0, y0 - 250, Z + 1))
        if 'r' in red: bpy.data.objects.remove(red.pop('r'))
        red['r'] = sweep('red', out[1::4] + [0, 0, .4], 1.3, 'vermilion', 6); move(red['r'], (0, y0 - 250, Z + 1))
    return pose


STEPS = [split, gauge, resaw, book, shoot, light_test, press, outline, hole, pair, side_saw, bend]


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True); workshop.room(); workshop.light(); s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.use_denoising = True; s.cycles.max_bounces = 5; s.cycles.adaptive_threshold = .05; s.cycles.sample_clamp_indirect = 5; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .55
    c = bpy.data.objects.new('eye', bpy.data.cameras.new('eye')); s.collection.objects.link(c); s.camera = c
    k = bpy.data.lights.new('key', 'AREA'); k.size = .9; k.energy = 26; k.color = (1, .93, .84); o = bpy.data.objects.new('key', k); s.collection.objects.link(o); o.location = (-1.1, -1.0, 2.1); o.rotation_euler = (Vector((0, .3, .85)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    collection('Step'); return s


def main():
    out, which = sys.argv[1:3]; fr = sys.argv[3] if len(sys.argv) > 3 else 'all'; spp = int(sys.argv[4]) if len(sys.argv) > 4 else 32; W = int(sys.argv[5]) if len(sys.argv) > 5 else 720; os.makedirs(out, exist_ok=True)
    for fn in STEPS:
        if which != 'all' and fn.__name__ not in which.split(','): continue
        s = stage(); _t0.clear(); s.cycles.samples = spp; s.render.resolution_x, s.render.resolution_y = W, W * 5 // 8; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 94; pose = fn()
        for f in (range(FRAMES) if fr == 'all' else [int(v) for v in fr.split(',')]): pose(f / (FRAMES - 1)); bpy.context.view_layer.update(); s.render.filepath = f'{out}/{fn.__name__}_{f:02d}.jpg'; bpy.ops.render.render(write_still=True)


if __name__ == '__main__': main()
