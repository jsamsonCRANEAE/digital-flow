"""Does the display's ribbon reach its socket? python3 ribbon.py
A side view: y towards 12 o'clock, z out of the face, 0 at the board's underside.
The ribbon leaves the glass edge flat, turns down between the glass and the steel wall, turns under the board and enters the socket flat.
Its last 6 mm is stiff and must stay flat, so all the bending happens before that. Lengths are the maker's: GDEY0154D67 sheet, page 7.
The shape is drawn with arcs and straight lines: a tight bend at the wall, a wide bend at the bottom, and a gentle return to flat."""
import math
import numpy as np
from parts import TAIL, SOCKET, HEIGHT

WALL_GAP, R1, R2 = .10, .70, 1.10                    # ribbon to steel; the bend at the glass; the bends under the board
STOP = SOCKET['y'] - SOCKET['mouth'] + SOCKET['stop']      # y where the ribbon's end meets the socket's stop
Z_IN = -SOCKET['slot'] - TAIL['thick'] + TAIL['film'] / 2      # middle of the film inside the socket. The film is on the side away from the board


def pieces(h, a, s):
    """Arcs and lines from the glass: (kind, size, turn). h = straight drop, a = how steeply it climbs back, s = length of the climb."""
    y0 = TAIL['glass'][0]; out = y0 - (TAIL['wall'] + WALL_GAP + TAIL['film'] / 2) - R1
    return [('line', max(out, 0)), ('arc', R1, math.pi / 2), ('line', h), ('arc', R2, math.pi / 2 + a), ('line', s), ('arc', R2, -a)]


def walk(p, step=None):
    """Follow the pieces from the glass edge. Gives the end point, or every point when step is set."""
    y, z = TAIL['glass']; t = math.pi; pts = [(y, z)]
    for k in p:
        L = k[1] if k[0] == 'line' else k[1] * abs(k[2]); n = max(1, math.ceil(L / step)) if step else 1; w = 0 if k[0] == 'line' else (k[2] / L if L else 0)
        for _ in range(n):
            d = L / n; y += d * math.cos(t + w * d / 2) * (math.sin(w * d / 2) / (w * d / 2) if w else 1); z += d * math.sin(t + w * d / 2) * (math.sin(w * d / 2) / (w * d / 2) if w else 1); t += w * d; pts.append((y, z))
    return pts if step else pts[-1]


def size(p): return sum(k[1] if k[0] == 'line' else k[1] * abs(k[2]) for k in p)


def shape(length=TAIL['length'], stiff=TAIL['stiff'], stop=STOP):
    """Solve for the drop and the climb that use up the bendable length exactly."""
    free, y1 = length - stiff, stop - stiff; x = np.array([1.5, .5, .8])
    def miss(x): p = pieces(*x); y, z = walk(p); return np.array([y - y1, z - Z_IN, size(p) - free])
    for _ in range(80):
        e = miss(x)
        if abs(e).max() < 1e-9: break
        J = np.array([(miss(x + np.eye(3)[i] * 1e-6) - e) / 1e-6 for i in range(3)]).T; x = x - np.clip(np.linalg.solve(J, e), -.4, .4)
    ok = abs(miss(x)).max() < 1e-6 and min(x) >= 0; return ok, pieces(*x), x


def tight(stop=STOP):
    """Ribbon left over if it were pulled as short as the bends allow: how much the loop has to take up."""
    drop = TAIL['glass'][1] - Z_IN; q = pieces(0, 0, 0)[0][1]; y = TAIL['glass'][0] - q - R1 + R1      # two quarter bends of R1 and a straight drop
    return TAIL['length'] - (q + math.pi * R1 + drop - 2 * R1 + (stop - y))


def report():
    out = dict(stop=STOP, mouth=SOCKET['y'] - SOCKET['mouth'], spare=tight(), z_socket=Z_IN, cases=[])
    for name, L, S in (('as drawn', TAIL['length'], TAIL['stiff']), ('shortest ribbon, longest stiffener', TAIL['length'] - TAIL['tol'], TAIL['stiff'] + TAIL['stiff_tol']), ('longest ribbon, shortest stiffener', TAIL['length'] + TAIL['tol'], TAIL['stiff'] - TAIL['stiff_tol'])):
        ok, p, x = shape(L, S); w = walk(p, .1) if ok else [(0, 0)]; out['cases'].append(dict(name=name, ok=ok, lowest=min(z for _, z in w), flat_from=STOP - S, points=w + [(STOP, Z_IN)]))
    return out


if __name__ == '__main__':
    r = report(); print(f"socket mouth at y {r['mouth']:.2f}, ribbon stops at {r['stop']:.2f}, film runs {-r['z_socket']:.2f} below the board; {r['spare']:.2f} mm more ribbon than the shortest way needs, plus or minus {TAIL['tol']}")
    for c in r['cases']: print(f"{c['name']}: {'fits' if c['ok'] else 'DOES NOT FIT'}, tightest bend {R1} mm, loop hangs {-c['lowest']:.2f} below the board, {HEIGHT + c['lowest']:.2f} above the back, flat from y {c['flat_from']:.2f}")
    print([(round(float(y), 2), round(float(z), 2)) for y, z in r['cases'][0]['points'][::6]])
