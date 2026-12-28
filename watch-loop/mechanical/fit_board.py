"""Can the board be put in, with the display's short ribbon? A side view down the middle of the watch, case lying on its face.
y runs towards 12 o'clock. u runs up, towards the open back, from the film where it leaves the glass. A calculation, not a test.
Run: python mechanical/fit_board.py [folder that holds watch.py]     About a minute.

The film is taken as the shortest curve that never bends tighter than 0.7 mm (a Dubins curve), led round the board's edge where the straight way is blocked.
Ribbon to spare = the length that may bend, less that curve. Below zero: it does not reach, or it pulls."""
import json, math, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; CAD = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and __name__ == '__main__' else HERE.parent / 'cad'
P = json.loads((CAD.parent / 'electronics' / 'out' / 'placement.json').read_text()); RB = P['ribbon']; B = P['board']['corners']; M = P['parts']['M1']; T = P['parts']['BT1']; WL = P['motor_wires']
GLASS = RB['path_y_height'][0]; HU = GLASS[1]; OPEN = HU + P['height_available']                                # board's underside, and the plane of the case back
LENGTH, STIFF, TOL, STIFF_TOL, R = 14.3, 6.0, .3, .5, .7                                                       # the display maker's drawing, page 7. R: tightest bend allowed
STOP, MOUTH, FILM = RB['end'], RB['socket_mouth'], -RB['path_y_height'][-1][1]; NOTCH = min(y for x, y, _ in B if abs(x) < 8 and y > -18); LOW = min(c[1] for c in B); HIGH = max(c[1] for c in B)
WALL, RELIEF, THICK, FOAM = 19.25, 19.55, P['board']['thick'], .8                                                # the steel; the step for the ribbon; the board; the foam before anything presses on it
TALL = [(LOW, -THICK), (LOW, 0), (HIGH, -THICK), (HIGH, 0), (M['y'] - M['size_y'] / 2, M['height']), (M['y'] + M['size_y'] / 2, M['height']), (WL['y'] + WL['size_y'] / 2, M['height']), (T['y'] + 3, T['height'])]


def curves(p, a, q, b, r=R):
    dx, dy = (q[0] - p[0]) / r, (q[1] - p[1]) / r; D = math.hypot(dx, dy); th = math.atan2(dy, dx); m = lambda x: x % (2 * math.pi); al, be = m(a - th), m(b - th); sa, ca, sb, cb = math.sin(al), math.cos(al), math.sin(be), math.cos(be); c = math.cos(al - be); out = []
    if (v := 2 + D * D - 2 * c + 2 * D * (sa - sb)) >= 0: t = math.atan2(cb - ca, D + sa - sb); out.append(((m(t - al), math.sqrt(v), m(be - t)), (1, 0, 1)))
    if (v := 2 + D * D - 2 * c + 2 * D * (sb - sa)) >= 0: t = math.atan2(ca - cb, D - sa + sb); out.append(((m(al - t), math.sqrt(v), m(t - be)), (-1, 0, -1)))
    if (v := -2 + D * D + 2 * c + 2 * D * (sa + sb)) >= 0: k = math.sqrt(v); t = math.atan2(-ca - cb, D + sa + sb) - math.atan2(-2, k); out.append(((m(t - al), k, m(t - be)), (1, 0, -1)))
    if (v := -2 + D * D + 2 * c - 2 * D * (sa + sb)) >= 0: k = math.sqrt(v); t = math.atan2(ca + cb, D - sa - sb) - math.atan2(2, k); out.append(((m(al - t), k, m(be - t)), (-1, 0, 1)))
    return sorted((sum(s) * r, s, k) for s, k in out)
def points(p, a, s, k, r=R, n=12):
    x, y = p; out = [p]
    for L, t in zip(s, k):
        for _ in range(n):
            d = L * r / n
            if t: x += r * (math.sin(a + t * d / r) - math.sin(a)) / t; y -= r * (math.cos(a + t * d / r) - math.cos(a)) / t; a += t * d / r
            else: x += d * math.cos(a); y += d * math.sin(a)
            out.append((x, y))
    return out
def place(th, Y, U, b, c): return Y + b * math.cos(th) - c * math.sin(th), U + b * math.sin(th) + c * math.cos(th)      # a point of the board: b along it, c out from its parts side
def room(th, Y, U):
    g = 9
    for b, c in TALL:
        y, u = place(th, Y, U, b, c)
        if u < OPEN: g = min(g, y + WALL, WALL - y)
        g = min(g, u - (HU - 1.3 + FOAM))
    return g
def film(th, Y, U, start, free):
    a, b_ = math.cos(th), math.sin(th); q = place(th, Y, U, start, FILM); glass = (GLASS[0], 0.)
    def ok(pts):
        for y, u in pts:
            b, c = (y - Y) * a + (u - U) * b_, -(y - Y) * b_ + (u - U) * a
            if u < OPEN and y - .05 < -RELIEF or u < -.3: return False
            if (c if b > NOTCH and c > -THICK / 2 else -THICK - c if b > NOTCH else math.hypot(b - NOTCH, max(0, c, -THICK - c))) < .05: return False
        return True
    for L, s, k in curves(glass, math.pi, q, th):
        if L <= free and ok(w := points(glass, math.pi, s, k)): return L, w
    top = None
    for wb in (NOTCH, NOTCH - .4, NOTCH - .8):
        for wc in (.1, .35, .6):
            for h in (th, th + .6, th + 1.2):
                w = place(th, Y, U, wb, wc)
                for L1, s1, k1 in curves(glass, math.pi, w, h)[:2]:
                    for L2, s2, k2 in curves(w, h, q, th)[:1]:
                        if L1 + L2 <= free and (not top or L1 + L2 < top[0]) and ok(x := points(glass, math.pi, s1, k1) + points(w, h, s2, k2)): top = L1 + L2, x
    return top
def spare(deg, out, length=LENGTH, stiff=STIFF, step=.25):
    """The best place to hold the board at this angle: ribbon to spare, and the board's place. out = how far the ribbon's end still is from its stop."""
    th, free, top = math.radians(deg), length - stiff, None
    for Y in np.arange(-19, 2, step):
        for U in np.arange(-1, 24, step):
            if room(th, Y, U) >= .05 and (r := film(th, Y, U, STOP - stiff - out, free)) and (not top or free - r[0] > top[0]): top = free - r[0], Y, U, r[1]
    return top


if __name__ == '__main__':
    up = LENGTH - (math.pi / 2 - 1) * R - OPEN                                                                        # the film turns up at the wall, then stands straight
    print(f'The ribbon is {LENGTH} long; its last {STIFF:g} is stiff. The case is {OPEN:.1f} deep from the film to the back, so with the display in place {up:.1f} of it stands out of the case.')
    need = OPEN + (STOP - LOW) + (math.pi / 2 - 1) * R
    print(f'1. Display in the case, board outside it, plugged in: it would take {need:.1f} of ribbon. NOT POSSIBLE, {need - LENGTH:.1f} short.')
    print('2. Display in the case, board stood on its edge in the pocket, plugged in, then folded down. Ribbon to spare at each angle, held in the best place:')
    for t, L, S in (('as drawn', LENGTH, STIFF), ('shortest ribbon allowed', LENGTH - TOL, STIFF + STIFF_TOL)): print(f'     {t}: ' + ', '.join(f'{d} deg {r[0]:.1f}' if (r := spare(d, 0, L, S)) else f'{d} deg none' for d in (90, 75, 60, 45, 30, 15)))
    print('     Possible, but it hangs on half a millimetre half way down.')
    print('3. Display in, board lying in place, ribbon folded over and pushed in last. Ribbon to spare while its end is still 0.3 in front of the socket:')
    for t, L, S in (('as drawn', LENGTH, STIFF), ('shortest ribbon allowed', LENGTH - TOL, STIFF + STIFF_TOL)): r = spare(1, STOP - MOUTH + .3, L, S); print(f'     {t}: {r[0]:.1f}')
    print(f'     The socket is then {OPEN - HU - 1:.1f} below the back of the case and {MOUTH + WALL:.1f} from the wall. Its open lever stands 0.75 above it (Hirose drawing EDC-159714-50-08) and rolls away from the ribbon. Nothing covers it until the cell ring goes in.')
