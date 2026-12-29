"""Does the case fit, seal and hold? Tolerance stacks, the seal, and a plate model of the clear back. Nothing here has been measured on a real part.
Run: python mechanical/calc.py [folder that holds watch.py]     Needs numpy and scipy. About 20 s.

Formulas
  bow of a flat plate      D = E t^3 / 12(1 - v^2);  bow = a p b^4 / D, a = 0.0054 with loose edges, 0.0017 with clamped edges for 33 x 38.5 (Timoshenko)
  O-ring push per mm       F = E d (1.25 s^1.5 + 50 s^6), s = squeeze as a share of d (Lindley, 1967)
  flat rubber ring         pressure = Ec x squeeze share, Ec = 4/3 E (1 + 0.73 S^2), S = width / (2 x thickness) when the faces grip it; about E when they slip
  magnet, screw, stretch   F = torque / (0.2 x diameter); ring stretch = path length / (pi x inside diameter) - 1
Tolerances marked m are from memory of the standards, not looked up. Measure your own parts."""
import json, math, pathlib, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
HERE = pathlib.Path(__file__).resolve().parent; CAD = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent / 'cad'; sys.path.insert(0, str(CAD))
import watch as W
g, z = W.g, W.z
PLACE = json.loads((CAD.parent / 'electronics' / 'out' / 'placement.json').read_text())                          # the board's own numbers
M1 = .00981                                                                       # N/mm2 for 1 m of water
PC, NU, RUBBER = 2350., .37, 5.5                                                  # stiffness of polycarbonate, its Poisson ratio, and of 70 Shore A nitrile. m


# ---------------------------------------------------------------- plate model: 12-number bending elements on a 1 mm grid
def element(h, D, NU=NU):
    f = lambda x, y: [[1, x, y, x * x, x * y, y * y, x ** 3, x * x * y, x * y * y, y ** 3, x ** 3 * y, x * y ** 3], [0, 1, 0, 2 * x, y, 0, 3 * x * x, 2 * x * y, y * y, 0, 3 * x * x * y, y ** 3], [0, 0, 1, 0, x, 2 * y, 0, x * x, 2 * x * y, 3 * y * y, x ** 3, 3 * x * y * y]]
    C = np.linalg.inv(np.array([r for x, y in ((0, 0), (h, 0), (h, h), (0, h)) for r in f(x, y)], float)); H = D * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]]); K, q = np.zeros((12, 12)), np.zeros(12)
    s, w = np.polynomial.legendre.leggauss(4)
    for a, wa in zip(s, w):
        for b, wb in zip(s, w):
            x, y, u = (a + 1) * h / 2, (b + 1) * h / 2, wa * wb * h * h / 4; B = np.array([[0, 0, 0, 2, 0, 0, 6 * x, 2 * y, 0, 0, 6 * x * y, 0], [0, 0, 0, 0, 0, 2, 0, 0, 2 * x, 6 * y, 0, 6 * x * y], [0, 0, 0, 0, 2, 0, 0, 4 * x, 4 * y, 0, 6 * x * x, 6 * y * y]]); K += u * B.T @ H @ B; q += u * np.array(f(x, y)[0])
    return C.T @ K @ C, C.T @ q
def edge(x, y, w, l, r): a, b = abs(x) - (w / 2 - r), abs(y) - (l / 2 - r); return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r       # distance to a rounded box, negative inside
class Back:
    def __init__(s, t, w=44., l=50., r=12.5, h=1., E=PC, nu=NU):
        nx, ny = round(w / h), round(l / h); X, Y = np.linspace(-w / 2, w / 2, nx + 1), np.linspace(-l / 2, l / 2, ny + 1); s.x, s.y = (v.ravel() for v in np.meshgrid(X, Y)); K, s.q = element(X[1] - X[0], E * t ** 3 / 12 / (1 - nu ** 2), nu); I, J, V, s.el = [], [], [], []
        for j in range(ny):
            for i in range(nx):
                c = X[i] + h / 2, Y[j] + h / 2
                if edge(*c, w, l, r) > 0: continue
                k = j * (nx + 1) + i; d = np.array([3 * n + m for n in (k, k + 1, k + nx + 2, k + nx + 1) for m in range(3)]); s.el.append((d, *c)); I.append(np.repeat(d, 12)); J.append(np.tile(d, 12)); V.append(K.ravel())
        s.n = 3 * len(s.x); s.K = sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (s.n, s.n)); s.on = np.unique(np.concatenate(I)); s.a = np.zeros(len(s.x)); [np.add.at(s.a, d[::3] // 3, h * h / 4) for d, _, _ in s.el]
    def load(s, p, inside, screws=(), F=0):
        f = np.zeros(s.n)
        for d, x, y in s.el: f[d] -= p * s.q if inside(x, y) else 0
        for X, Y in screws: n = np.where(np.hypot(s.x - X, s.y - Y) <= 1.6)[0]; f[3 * n] -= F / len(n)
        return f
    def settle(s, f, spring):
        w = np.zeros(s.n)
        for i in range(150):
            F, k = spring(w[::3]); R = f - s.K @ w; R[::3] += F; A = s.K + sp.csr_matrix((k, (np.arange(0, s.n, 3),) * 2), (s.n, s.n)); d = np.zeros(s.n); d[s.on] = sl.spsolve(A[s.on][:, s.on].tocsc(), R[s.on]); w += d * (1 if i < 3 else .6)
            if abs(d[::3]).max() < 1e-6: break
        return w[::3]
push = lambda s, d, E=RUBBER: E * d * (1.25 * s ** 1.5 + 50 * s ** 6)
def oring(t, screws, gap, cord=g.cord * .985, F=150):
    """Least and most squeeze round the ring, percent, and how far the middle moves in, at 0, 1 and 30 m."""
    b = Back(t); iw, il, ir, cw = g.ring_w, g.ring_l, g.ring_r, g.groove; stop = ((edge(b.x, b.y, iw, il, ir) <= 0) & (edge(b.x, b.y, g.in_w, g.in_l, g.ring_in_r) >= 0)) | ((edge(b.x, b.y, iw + 2 * cw, il + 2 * cw, ir + cw) >= 0) & (edge(b.x, b.y, g.w, g.l, g.r) <= .01)); r = edge(b.x, b.y, iw + cw, il + cw, ir + cw / 2); wt = np.maximum(0, 1 - abs(r)) * (abs(r) <= .75); wt *= path(cw / 2) / wt.sum(); kc = 2e4 * b.a * stop; out = []
    def spring(w): d = np.clip((cord - gap - w) / cord, 1e-9, .6); on = cord - gap - w > 0; return np.where(on, push(d, cord), 0) * wt - kc * np.minimum(w, 0), np.where(on, RUBBER * (1.875 * d ** .5 + 300 * d ** 5) * wt, 0) + kc * (w <= 0) + 1e-9
    for m in (0, 1, 30): w = b.settle(b.load(m * M1, lambda x, y: edge(x, y, iw + cw, il + cw, ir + cw / 2) < 0, screws, F), spring); s = (cord - gap - w[wt > 0]) / cord * 100; out.append((s.min(), s.max(), -w[(abs(b.x) < .6) & (abs(b.y) < .6)].mean()))
    return out
path = lambda out: 2 * (g.ring_w + g.ring_l + 4 * out) - (8 - 2 * math.pi) * (g.ring_r + out)
def foam(e): return .062 * (e / .25) * (1 + max(0, e - .25) ** 1.5 / .2 ** 1.5)      # N/mm2 at squeeze e. Rogers gives .062 (.035 to .083) at a quarter for this foam; the curve above that is a guess
def squeeze(F, A, t):
    lo, hi = 0, .9
    for _ in range(50): m = (lo + hi) / 2; lo, hi = (lo, m) if foam(m) * A > F else (m, hi)
    return lo * t
def chain(A, cell, room, pad=math.pi * (9.5 ** 2 - 8.3 ** 2), rate=3., stop=.74):
    """Foam, board, flat spring, cell and pad are pressed in a row by the back. Returns the push and how far each soft one gives. The spring's rate and stop are guesses."""
    lo, hi = 0, 300
    for _ in range(60): F = (lo + hi) / 2; d = squeeze(F, A, .8) + squeeze(F, pad, 1.6) + min(F / rate, stop); lo, hi = (lo, F) if d > .8 + 1.04 + 1.6 + cell - room - g.foam else (F, hi)
    return F, squeeze(F, A, .8), squeeze(F, pad, 1.6), min(F / rate, stop)
def board_on_foam(strips, loads):
    """The circuit board as a plate on foam. strips = width, height, y of the middle; loads = x, y, half width, half height, newtons. Returns the board's place along the middle line and its worst bend."""
    b = Back(.8, w=32., l=38., r=.8, E=22000., nu=.15); Y = b.y - .125; f = np.zeros(b.n); a = sum(np.clip(np.minimum(b.x + .5, w / 2) - np.maximum(b.x - .5, -w / 2), 0, 1) * np.clip(np.minimum(Y + .5, y + h / 2) - np.maximum(Y - .5, y - h / 2), 0, 1) for w, h, y in strips)
    for x, y, rx, ry, F in loads: n = np.where((abs(b.x - x) <= rx) & (abs(Y - y) <= ry))[0]; f[3 * n] -= F / len(n)
    W_ = np.zeros(b.n); W_[::3] = -.15
    for _ in range(300):
        e = -W_[::3] / .8; q = np.clip(e, 0, .7); s = np.array([(foam(x + 1e-4) - foam(x)) / 1e-4 for x in q]); F = np.where(e > 0, np.array([foam(x) for x in q]) * a + np.maximum(e - .7, 0) * s * a, 0); k = np.where(e > 0, s * a / .8, 1e-6 * a); R = f - b.K @ W_; R[::3] += F
        A = b.K + sp.csr_matrix((k, (np.arange(0, b.n, 3),) * 2), (b.n, b.n)); d = np.zeros(b.n); d[b.on] = sl.spsolve(A[b.on][:, b.on].tocsc(), R[b.on]); m = abs(d[::3]).max(); W_ += d * min(1, .08 / max(m, 1e-9))
        if m < 1e-6: break
    w = W_[::3]; v = w.reshape(39, 33); at = lambda x, y: w[np.argmin(np.hypot(b.x - x, Y - y))]; return {'12 o\'clock end': at(0, 18), 'over the cell spring': at(.65, 6.3), 'socket': at(0, -8), '6 o\'clock end': at(0, -17)}, max(np.abs(np.diff(v, 2, axis=i)).max() for i in (0, 1)) * .4 * 1e6
def flat_ring(t, screws, Ec, F=150):
    """The seal as first drawn: a flat 0.5 mm ring over the whole rim. Squeeze at a corner screw and at the middle of the long side, percent."""
    b = Back(t); on = (edge(b.x, b.y, 43.7, 49.7, 12.35) <= 0) & (edge(b.x, b.y, 33.4, 38.9, 1.2) >= 0); k = Ec / .5 * b.a * on; w = b.settle(b.load(0, lambda x, y: False, screws, F), lambda w: (-k * np.minimum(w, 0), k * (w <= 0) + 1e-9)); q = lambda m: -w[m & on].min() / .5 * 100; return q(np.hypot(b.x - 14, b.y - 21.6) < 2), q((abs(b.y) < 1.1) & (b.x > 0))


# ---------------------------------------------------------------- stacks: worst = everything against you at once, likely = root of the sum of squares
def stack(name, nominal, parts, unit='mm', good=0):
    lo = nominal + sum(a for _, a, _ in parts); hi = nominal + sum(b for _, _, b in parts); mid = nominal + sum((a + b) / 2 for _, a, b in parts); r = math.sqrt(sum(((b - a) / 2) ** 2 for _, a, b in parts))
    print(f'  {name}: {nominal:.2f} by the model. Worst {lo:+.2f} to {hi:+.2f}, likely {mid - r:+.2f} to {mid + r:+.2f} {unit}'); print('      ' + '; '.join(f'{n} {a:+.2f}/{b:+.2f}' for n, a, b in parts)); return lo, hi
SHEET = {'.030 plate': .08, '.048 plate': .08, '.060 plate': .15, '.125 plate m': .25, '.187 plate m': .35}
if __name__ == '__main__':
    head = lambda t: print('\n' + t); inner = z['gasket']; board_z = z['frame'] - .05 - g.disp_t - g.foam - .8; room = board_z - inner
    head('1. Display to steel, sideways')
    cutter = [('pocket edge, laser', -.065, .065), ('plates out of line', -.10, 0), ('display outline', -.10, .10), ('where you set it', -.05, .05)]
    corner = lambda r: min(g.in_l / 2 - W.DISP_Y - g.disp_l / 2, r - math.hypot(max(0, g.disp_w / 2 - g.in_w / 2 + r), max(0, W.DISP_Y + g.disp_l / 2 - g.in_l / 2 + r)) if r > .6 else 9)
    stack('as first drawn, pocket corners R1.2', corner(1.2), cutter); stack(f'now, corners R{g.in_r}', corner(g.in_r), cutter)
    wall = min(y for y, _ in PLACE['ribbon']['path_y_height']) - .05 + g.in_l / 2; print(f'  ribbon to the lower steel wall: film middle at {wall + .05 - g.in_l / 2:.2f}, 0.1 thick, wall at {-g.in_l / 2:.2f}')
    stack('  with a straight wall', wall, cutter); stack(f'  now, wall stepped back {g.relief} over {g.relief_w} of its width', wall + g.relief, cutter)
    pic = json.loads((CAD / 'out' / 'checks.json').read_text())['room_on_the_way_in_mm']; print('  on the way in through the open back, each side at the tightest: ' + ', '.join(f'{k.replace("coin_", "")} {v}' for k, v in pic.items()) + '. Take 0.15 off for cutting and glue')
    head('2. Glass in its pocket, each side'); stack('gap', g.win_gap, [('pocket, laser', -.065, .065), ('plates out of line', -.10, 0), ('glass cut 0 to 0.2 small', 0, .10)])
    stack('glass below the top of its frame, with 0.08 of glue', g.frame + .08 - g.win_t, [('.060 plate', -.15, .15), ('glass', -.05, .05), ('glue', -.03, .05)])
    head('3. The seal'); per = path(0); s0 = 1 - g.gasket / (g.cord * .985)
    print(f'  ring stretched {100 * (per / math.pi / g.ring_id - 1):.1f}% round the inner frame; fills {100 * math.pi / 4 * (g.cord * .985) ** 2 / g.gasket / g.groove:.0f}% of the groove; pushes {push(s0, g.cord * .985):.2f} N/mm, {push(s0, g.cord * .985) * path(g.groove / 2):.0f} N in all')
    for t, lo, hi in (('frames as they come, glued', g.gasket - .08, g.gasket + .08 + .06), ('frames sanded to 0.70 to 0.78', .70, .78)): c0, c1 = (g.cord - .08) * .985, (g.cord + .08) * .985; print(f'  {t}: squeeze {100 * (1 - hi / c0):.0f} to {100 * (1 - lo / c1):.0f}% over cord 0.92 to 1.08')
    four = [(a * 14, b * 21.6) for a in (-1, 1) for b in (-1, 1)]; lone = lambda E, S: 4 / 3 * E * (1 + .73 * S * S)
    c_ = g.ring_r - math.hypot(g.in_w / 2 - g.ring_in_r - g.ring_w / 2 + g.ring_r, g.in_l / 2 - g.ring_in_r - g.ring_l / 2 + g.ring_r) - g.ring_in_r; print(f'  inner frame: {(g.ring_w - g.in_w) / 2:.2f} wide at the sides, {(g.ring_l - g.in_l) / 2:.2f} top and bottom, {c_:.2f} at the corners')
    print(f'  as first drawn: a flat 40 Shore silicone ring needs about {.2 * lone(1.5, 5.3) * 750:.0f} N for 20% squeeze if the faces grip it, {.2 * 1.5 * 750:.0f} N if greased. Four M2 screws give about 600'); a, m = flat_ring(2., four, lone(1.5, 5.3)); print(f'      plate model: {a:.0f}% at the screws, {m:.0f}% at the middle of the long sides. Below zero means it has lifted off')
    for t, sc, n in ((2., four, '2 mm back, four corner screws'), (3., four, '3 mm back, four corner screws'), (2., W.SCREWS, '2 mm back, six screws'), (g.back, W.SCREWS, f'{g.back:g} mm back, six screws, as now')):
        print(f'  O-ring, {n}: ' + '; '.join(f'{m} m {lo:.0f} to {hi:.0f}%, middle in {c:.2f}' for m, (lo, hi, c) in zip((0, 1, 30), oring(t, sc, g.gasket))))
    seat = g.head_deep; print(f'  captive screws, cut to {g.screw_len} under the head: {g.screw_len - g.neck_len:.1f} of thread in the steel; tip {z["body_b"] - seat - g.screw_len:.2f} short of the glued joint, {z["body_b"] - seat - g.screw_len - .02 - .35:.2f} with the thinnest 4.75 plate and frames sanded to 0.74. At 6.7 and 1.65 deep it was 0.16 and -0.21')
    print(f'  plastic left under a screw head: {g.back - seat:.2f}. Pulled with 200 N it sees {200 / (math.pi * g.head_d * (g.back - seat)):.0f} N/mm2 of shear; polycarbonate gives near 40 (m). It still holds {(g.back - seat) / .4:.1f} turns of thread, which is what keeps the screw captive')
    head('4. Bow of the back under water, checked by hand'); 
    for t in (2., 3.): D = PC * t ** 3 / 12 / (1 - NU ** 2); print(f'  {t:g} mm: ' + '; '.join(f'{m} m {.0017 * m * M1 * 33 ** 4 / D:.3f} (clamped) to {.0054 * m * M1 * 33 ** 4 / D:.3f} mm (loose), stress up to {6 * .062 * m * M1 * 33 ** 2 / t ** 2:.0f} N/mm2' for m in (1, 30)) + '. Polycarbonate yields near 60')
    print(f'  window glass at 30 m: {.287 * 30 * M1 * g.view ** 2 / g.win_t ** 2:.0f} N/mm2 in the middle with loose edges. Plain glass is trusted to about 40 for minutes, far less for years. Its glue sees {30 * M1 * g.view ** 2 / ((g.win_w - .6) * (g.win_l - .6) - g.view ** 2):.1f} N/mm2')
    head('5. The cell and its two springs'); print('  CR2450: 24.5 across and 5.0 thick at most. Makers allow 0.2 thinner and 0.15 to 0.3 narrower; the standard 4.6 and 24.2 (m)')
    spare = room - g.cell_h; print(f'  room under the board {room:.2f}; a 5.0 cell leaves {spare:.2f} for the flat spring (1.05 free) and the pad'); tol = [('.030 plate', -.08, .08), ('.187 plate m', -.35, .35), ('.125 plate m', -.25, .25), ('two glue lines', 0, .16), ('display and board', -.18, .18), ('foams', -.1, .1)]
    for t, r_, pad in (('as first drawn, 0.5 pad', 6.08, .5), (f'now, 1.6 soft pad', room, 1.6)):
        for cell in (5.0, 4.8, 4.6): stack(f'{t}, cell {cell}: spring and pad pressed by', 1.05 + pad + cell - r_, [(n, -b, -a) for n, a, b in tol])
    q = json.loads((CAD / 'out' / 'checks.json').read_text())['cell_springs']; print(f"  side spring, {PLACE['side_spring']['degrees_below_3_o_clock']} degrees below 3 o'clock: pressed {q['side_pressed_by_biggest']:.2f} by a 24.5 cell, {q['side_pressed_by_smallest_pushed_away']:.2f} by a 24.2 one pushed hard against the far side of its ring. Its own bulge may be 0.25 out, says Keystone")
    A = sum(w * h for w, h, _ in (g.foam_a, g.foam_b)); print(f'  foam behind the display: a full 31 x 34 sheet pushes back with {1054 * .0345:.0f} to {1054 * .0827:.0f} N at a quarter squeeze; two strips, {A:.0f} mm2, with {A * .0345:.0f} to {A * .0827:.0f}')
    for n, a in (('full sheet', 1054), ('two strips', A)): print(f'    {n}: ' + '; '.join(f'{c} cell pushed with {F:.0f} N, foam gives {d:.2f} (drawn 0.30), pad {p:.2f}' for c in (5.0, 4.6) for F, d, p, _ in (chain(a, c, room),)))
    push_, motor_ = chain(A, 5.0, room)[0], 3.
    for t, l in ((f'watch closed, {push_:.0f} N from the cell and {motor_:.0f} from the motor', [(.65, 6.3, 4.9, 2, push_), (PLACE['parts']['M1']['x'], PLACE['parts']['M1']['y'], 3.4, 3.4, motor_)]), ('pushing the ribbon in, 3 N', [(0, -13, 3, 3, 3.)]), ('closing the socket lever, 5 N', [(0, -6.9, 3, 1, 5.)])):
        r, e = board_on_foam((g.foam_a, g.foam_b), l); print(f'    board on the strips, {t}: ' + ', '.join(f'{k} {v:+.2f}' for k, v in r.items()) + f'; bent by {e:.0f} millionths. Under 500 is kind to ceramic capacitors (a rule of thumb)')
    head('6. Knob'); stack('air under the knob at rest', g.lift, [('sleeve length', -.05, .05), ('knob, printed', -.10, .10), ('coat on the front', -.08, -.03)]); stack('air left when pressed 0.3', g.lift - .3, [('sleeve length', -.05, .05), ('knob, printed', -.10, .10), ('coat on the front', -.08, -.03)])
    space = g.lift + .15; A = math.pi / 4 * ((g.mag_od - .2) ** 2 - (g.mag_id + .2) ** 2); print(f'  the ring under the magnet has {space:.2f} at rest and {space - .3:.2f} pressed. Solid silicone would need tens of newtons. 0.8 foam is squeezed {100 * (1 - space / .8):.0f}% then {100 * (1 - (space - .3) / .8):.0f}%: about {.062 * A:.0f} N at rest, a guess of {.25 * A:.0f} N pressed')
    q = math.hypot(g.knob_x - g.w / 2 + g.r, W.CHIN_Y + g.l / 2 - g.r); print(f'  edge radius at which the knob rim leaves the flat: {g.r - q - g.knob_d / 2:.2f}; it is {g.soft}. Knob axis to the sensing spot at (12.72, -17.8): {math.hypot(g.knob_x - 12.72, W.CHIN_Y + 17.8):.2f}')
    head('7. Motor to the back'); stack('gap to fill', room - PLACE['parts']['M1']['height'], [(n, a, b) for n, a, b in tol] + [('motor height', -.1, .1)]); print('  far too wide a spread for one fixed spacer: measure with putty and pick one of seven printed heights')
