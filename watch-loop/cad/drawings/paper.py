"""Drawing kit: Letter sheets in real millimetres, dimensions, leaders, title block, section cuts and an exploded view. Used by make.py."""
import math, pathlib, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, numpy as np
from matplotlib.patches import PathPatch, Rectangle, Circle, FancyArrowPatch
from matplotlib.path import Path
plt.rcParams.update({'font.family': 'DejaVu Sans', 'pdf.fonttype': 42, 'hatch.linewidth': .35})
IN = 25.4; FINE, THICK, INK = .35, .95, '#111111'


class Sheet:
    def __init__(s, no, title, scale, material, qty, finish, rev, tall=False):
        s.W, s.H = (8.5 * IN, 11 * IN) if tall else (11 * IN, 8.5 * IN); s.fig = plt.figure(figsize=(s.W / IN, s.H / IN)); s.ax = s.fig.add_axes([0, 0, 1, 1]); s.ax.set_xlim(0, s.W); s.ax.set_ylim(0, s.H); s.ax.axis('off'); s.words = []; s.no, s.title = no, title
        s.ax.add_patch(Rectangle((9, 9), s.W - 18, s.H - 18, fill=False, lw=.8, ec=INK)); x0 = s.W - 9 - 100; h = 36
        s.ax.add_patch(Rectangle((x0, 9), 100, h, fill=False, lw=.8, ec=INK))
        for y in (9 + 25, 9 + 16.5, 9 + 8): s.line(x0, y, s.W - 9, y)
        s.line(x0 + 80, 34, x0 + 80, 45); s.line(x0 + 48, 9, x0 + 48, 17)
        s.text(x0 + 2.5, 39.5, title, 11.5, weight='bold'); s.text(x0 + 90, 39.5, f'{no}', 16, weight='bold', ha='center')
        s.text(x0 + 2.5, 29.8, 'Material  ' + material, 7.6); s.text(x0 + 2.5, 21.2, 'Finish  ' + finish, 7.6); s.text(x0 + 2.5, 13, f'For one watch  {qty}', 7.6); s.text(x0 + 50.5, 13, f'Scale {scale} on Letter at 100%', 7.6)
        s.text(11.5, 14, rev, 6.2, color='#555555')
    def line(s, x0, y0, x1, y1, lw=FINE, **k): s.ax.plot([x0, x1], [y0, y1], color=k.pop('color', INK), lw=lw, solid_capstyle='butt', **k)
    def text(s, x, y, t, size=7.5, ha='left', va='center', clear=False, **k):
        o = s.ax.text(x, y, t, fontsize=size, ha=ha, va=va, color=k.pop('color', INK), zorder=9, bbox=dict(fc='white', ec='none', pad=.8) if clear else None, **k); s.words.append(o); return o
    def notes(s, x, y, rows, size=7.4, step=4.3, head='Notes'):
        if head: s.text(x, y, head, size + 1.2, weight='bold'); y -= step + 1
        for r in rows:
            s.text(x, y, r, size, va='top'); y -= step * (r.count('\n') + 1) + .9
        return y
    def view(s, x, y, k): return View(s, x, y, k)
    def save(s, folder):
        s.fig.canvas.draw(); r = s.fig.canvas.get_renderer(); bb = [(o, o.get_window_extent(r)) for o in s.words if o.get_text().strip()]; clash = []
        for i, (a, A) in enumerate(bb):
            if A.x0 < 9 / IN * s.fig.dpi or A.x1 > (s.W - 9) / IN * s.fig.dpi or A.y0 < 9 / IN * s.fig.dpi or A.y1 > (s.H - 9) / IN * s.fig.dpi: clash.append(('outside the frame', a.get_text()[:50]))
            for b, B in bb[i + 1:]:
                if A.x0 < B.x1 - .5 and B.x0 < A.x1 - .5 and A.y0 < B.y1 - .5 and B.y0 < A.y1 - .5: clash.append((a.get_text()[:40], b.get_text()[:40]))
        p = pathlib.Path(folder) / f"{s.no:02d}_{s.title.lower().replace(' ', '_').replace(',', '')}.pdf"; s.fig.savefig(p, metadata={'CreationDate': None}); return p, clash


class View:
    """A drawing placed at x, y on the sheet, k times life size. All numbers passed in are real millimetres; off is millimetres of paper."""
    def __init__(s, sh, x, y, k): s.s, s.x, s.y, s.k = sh, x, y, k
    def P(s, x, y): return s.x + s.k * x, s.y + s.k * y
    def loop(s, pts, lw=THICK, fill=None, hatch=None, ls='-', ec=INK, z=2): s.many([pts], lw, fill, hatch, ls, ec, z)
    def many(s, loops, lw=THICK, fill=None, hatch=None, ls='-', ec=INK, z=2):
        v, c = [], []
        for p in loops: q = [s.P(*a) for a in p]; v += q + [q[0]]; c += [Path.MOVETO] + [Path.LINETO] * (len(q) - 1) + [Path.CLOSEPOLY]
        s.s.ax.add_patch(PathPatch(Path(v, c), fill=fill is not None, fc=fill or 'none', ec=ec, lw=lw, hatch=hatch, ls=ls, zorder=z))
    def dxf(s, pieces, lw=THICK, fill='#eef0f1'):
        outlines, circles = pieces; big = [flat(p) for p in outlines] + [[(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 90)[:-1]] for x, y, r in circles]
        area = lambda p: abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) / 2; big.sort(key=area, reverse=True); s.loop(big[0], 0, fill)
        for p in big[1:]: s.loop(p, 0, 'white')
        for p in big: s.loop(p, lw)
    def centre(s, x, y, r): px, py = s.P(x, y); d = r * s.k + 1.8; s.s.line(px - d, py, px + d, py, .3, dashes=(8, 2, 2, 2)); s.s.line(px, py - d, px, py + d, .3, dashes=(8, 2, 2, 2))
    def axis(s, x0, y0, x1, y1): a, b = s.P(x0, y0), s.P(x1, y1); s.s.line(*a, *b, .3, dashes=(12, 3, 2, 3), color='#666666')
    def _arrow(s, a, b): s.s.ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=5.2, lw=FINE, color=INK, shrinkA=0, shrinkB=0, zorder=6))
    def across(s, x0, x1, y0, y1, off, label, side=0):
        """Level dimension between x0 and x1. y0, y1 = where the features are. off = paper mm above (or below, if negative) the higher one."""
        (a, ya), (b, yb) = s.P(x0, y0), s.P(x1, y1); Y = (max(ya, yb) if off > 0 else min(ya, yb)) + off; g = 1 if off > 0 else -1
        s.s.line(a, ya + g, a, Y + g); s.s.line(b, yb + g, b, Y + g)
        if b - a > 9: s._arrow(((a + b) / 2, Y), (a, Y)); s._arrow(((a + b) / 2, Y), (b, Y))
        else: s._arrow((a - 5, Y), (a, Y)); s._arrow((b + 5, Y), (b, Y)); s.s.line(a, Y, b, Y)
        wide = len(label) * 1.62 + 2; tight = b - a < wide + 5
        if tight: side = side or 1; X = b + 6 if side > 0 else a - 6; s.s.text(X, Y, label, 7.6, 'left' if side > 0 else 'right', clear=True)
        else: s.s.text((a + b) / 2, Y, label, 7.6, 'center', clear=True)
    def up(s, y0, y1, x0, x1, off, label, side=0):
        (xa, a), (xb, b) = s.P(x0, y0), s.P(x1, y1); X = (max(xa, xb) if off > 0 else min(xa, xb)) + off; g = 1 if off > 0 else -1
        s.s.line(xa + g, a, X + g, a); s.s.line(xb + g, b, X + g, b)
        if b - a > 9: s._arrow((X, (a + b) / 2), (X, a)); s._arrow((X, (a + b) / 2), (X, b))
        else: s._arrow((X, a - 5), (X, a)); s._arrow((X, b + 5), (X, b)); s.s.line(X, a, X, b)
        if b - a < 11: s.s.text(X + (2 if off > 0 else -2), (a + b) / 2 if side == 0 else (b + 6 if side > 0 else a - 6), label, 7.6, 'left' if off > 0 else 'right', clear=True)
        else: s.s.text(X, (a + b) / 2, label, 7.6, 'center', clear=True, rotation=90)
    def point(s, x, y, dx, dy, label, ha=None):
        """Arrow to x, y from a label dx, dy paper mm away."""
        p = s.P(x, y); q = (p[0] + dx, p[1] + dy); e = 3 if dx >= 0 else -3; s._arrow((q[0], q[1]), p); s.s.line(q[0], q[1], q[0] + e, q[1]); s.s.text(q[0] + e * 1.35, q[1], label, 7.6, ha or ('left' if dx >= 0 else 'right'), clear=True)


def flat(pts, step=.05):
    """An outline with arcs (x, y, bulge) as plain points."""
    out = []
    for (x, y, b), (X, Y, _) in zip(pts, pts[1:] + pts[:1]):
        out.append((x, y))
        if abs(b) > 1e-9:
            t = 4 * math.atan(b); c = math.dist((x, y), (X, Y)); r = c / 2 / math.sin(abs(t) / 2); d = r * math.cos(t / 2) * (1 if b > 0 else -1); mx, my = (x + X) / 2, (y + Y) / 2; cx, cy = mx - (Y - y) / c * d, my + (X - x) / c * d; a = math.atan2(y - cy, x - cx); n = max(3, int(abs(t) * r / step) + 2)
            out += [(cx + r * math.cos(a + t * i / n), cy + r * math.sin(a + t * i / n)) for i in range(1, n)]
    return out


def cut(solid, plane, at):
    """Outlines of a solid where a plane meets it. plane 'x' or 'y'. Returns [(outer, [holes])] in (across, up)."""
    import cadquery as cq
    w = cq.Workplane('YZ', origin=(at, 0, 0)) if plane == 'x' else cq.Workplane('XZ', origin=(0, at, 0)); f = w.rect(200, 200).extrude(.002).val(); r = solid.val().intersect(f); out = []
    ax = (lambda v: (v.y, v.z)) if plane == 'x' else (lambda v: (v.x, v.z))
    for face in r.Faces():
        n = face.normalAt()
        if abs(n.x if plane == 'x' else n.y) < .99 or abs((face.Center().x if plane == 'x' else face.Center().y) - at) > .0005: continue
        ring = lambda wire: [ax(p) for e in ordered(wire) for p in e]
        out.append((ring(face.outerWire()), [ring(i) for i in face.innerWires()]))
    return out


def ordered(wire):
    """Edges of a wire as runs of points, end to end."""
    runs = [[e.positionAt(t) for t in (np.linspace(0, 1, max(12, int(e.Length() * 5))) if e.geomType() != 'LINE' else (0, 1))] for e in wire.Edges()]; path = [runs.pop(0)]; d = lambda a, b: (a - b).Length
    while runs:
        end = path[-1][-1]; i, r = min(((i, r) for i, r in enumerate(runs)), key=lambda q: min(d(q[1][0], end), d(q[1][-1], end))); runs.pop(i); path.append(r if d(r[0], end) <= d(r[-1], end) else r[::-1])
    return [p[:-1] for p in path]


def picture(parts, size, dpi=300, turn=28, tilt=33):
    """Line drawing of many solids with hidden lines removed. parts = {name: (solid, lift, shade)}. Returns image, mm on paper per model mm, and where each part shows."""
    a, b = math.radians(turn), math.radians(tilt); R = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a) * math.sin(b), math.cos(a) * math.sin(b), math.cos(b)], [math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)]])
    mesh = []
    for i, (n, (o, lift, shade)) in enumerate(parts.items()): v, t = o.val().tessellate(.04, .25); V = np.array([(p.x, p.y, p.z + lift) for p in v]) @ R.T; mesh.append((i, V, np.array(t), shade))
    lo = np.min([m[1][:, :2].min(0) for m in mesh], 0); hi = np.max([m[1][:, :2].max(0) for m in mesh], 0); k = min(size[0] / (hi[0] - lo[0]), size[1] / (hi[1] - lo[1])) * .985; px = k * dpi / IN; w, h = int((hi[0] - lo[0]) * px) + 8, int((hi[1] - lo[1]) * px) + 8
    Z = np.full((h, w), -1e9); ID = np.full((h, w), -1); N = np.zeros((h, w, 3)); L = np.array([-.35, .45, .82])
    for i, V, T, shade in mesh:
        X = (V[:, 0] - lo[0]) * px + 4; Y = (V[:, 1] - lo[1]) * px + 4; D = V[:, 2]; A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; nn = np.cross(B - A, C - A); ln = np.linalg.norm(nn, axis=1); keep = (nn[:, 2] > 1e-9) & (ln > 1e-12)
        for (p, q, r), nv in zip(T[keep], nn[keep] / ln[keep, None]):
            x0, x1 = int(max(0, math.floor(min(X[p], X[q], X[r])))), int(min(w - 1, math.ceil(max(X[p], X[q], X[r])))); y0, y1 = int(max(0, math.floor(min(Y[p], Y[q], Y[r])))), int(min(h - 1, math.ceil(max(Y[p], Y[q], Y[r]))))
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); den = (Y[q] - Y[r]) * (X[p] - X[r]) + (X[r] - X[q]) * (Y[p] - Y[r])
            if abs(den) < 1e-9: continue
            u = ((Y[q] - Y[r]) * (gx - X[r]) + (X[r] - X[q]) * (gy - Y[r])) / den; v = ((Y[r] - Y[p]) * (gx - X[r]) + (X[p] - X[r]) * (gy - Y[r])) / den; s = 1 - u - v; m = (u >= -1e-3) & (v >= -1e-3) & (s >= -1e-3); z = u * D[p] + v * D[q] + s * D[r]; win = Z[y0:y1 + 1, x0:x1 + 1]; m &= z > win
            win[m] = z[m]; ID[y0:y1 + 1, x0:x1 + 1][m] = i; N[y0:y1 + 1, x0:x1 + 1][m] = nv
    img = np.ones((h, w, 3)); shades = [np.array(m[3]) for m in mesh]
    for i, c in enumerate(shades): m = ID == i; img[m] = np.clip(c * (.72 + .3 * np.clip(N[m] @ L, 0, 1))[:, None], 0, 1)
    e = np.zeros((h, w), bool)
    for ax in (0, 1):
        d = np.diff(ID, axis=ax) != 0; dn = np.sum(np.take(N, range(1, N.shape[ax]), ax) * np.take(N, range(0, N.shape[ax] - 1), ax), 2) < .88; dz = np.abs(np.diff(Z, axis=ax)) > 1.2; j = d | ((dn | dz) & (np.take(ID, range(1, ID.shape[ax]), ax) >= 0))
        if ax == 0: e[1:] |= j; e[:-1] |= j
        else: e[:, 1:] |= j; e[:, :-1] |= j
    img[e] = .07; seen = {}
    for i, n in enumerate(parts):
        ys, xs = np.where(ID == i)
        if len(xs): seen[n] = (xs / dpi * IN, ys / dpi * IN)
    return img[::-1], w / dpi * IN, h / dpi * IN, seen
