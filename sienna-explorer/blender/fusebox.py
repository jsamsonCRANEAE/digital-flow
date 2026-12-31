"""The four fuse boxes: where every slot sits, and the fuses and relays themselves.

data/fuses.json has the slots as Toyota's 2003 owner's manual draws them, in its own units (px right, py down). A Box puts them into the van. The drawing gives the order, the spacing and the shape; it has no scale,
so the scale is ours: 46.5 units from fuse to fuse are 8.6 mm. blender/fusemap.py writes the same places for the page, so a fuse on the page and in the van are one and the same."""
import json
from pathlib import Path
from hardware import *

DATA = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'fuses.json').read_text(encoding='utf-8'))
PAINT = {'tan': 'trim_tan', 'brown': 'rust', 'red': 'red_plastic', 'blue': 'blue', 'yellow': 'yellow', 'clear': 'white', 'green': 'green'}      # the usual colors of these fuses, by ampere


LOOK = {'dark gray': 'plastic', 'gray': 'dark_steel', 'black': 'black', 'brown-red': 'red_plastic', 'blue-violet': 'purple', 'green': 'green', 'pale green': 'pale_green'}                                    # relays, by their color in a photo of the box


class Box:
    """name: key in fuses.json. o: the van's point at drawing point z0, on the face of the board. r, d, n: the way the drawing's right, its down and the front of the board point. k: meters for one unit, right and down.
    relays: other places for the relays where the drawn ones do not fit. bend: (py, slope): above this height of the drawing the board rises by slope for every meter"""
    def __init__(s, name, z0, o, r, d, n, k, bend=None, relays=None):
        s.name, s.z0, s.o, s.k, s.bend = name, z0, np.array(o, float), np.broadcast_to(k, 2), bend
        s.r, s.d, s.n = (np.array(v, float) / np.linalg.norm(v) for v in (r, d, n))
        s.spec, s.relays = DATA['boxes'][name], relays or DATA['boxes'][name]['relays']

    def at(s, px, py, h=0.):
        up = max(0., (s.bend[0] - py) * s.k[1]) * s.bend[1] if s.bend else 0.
        return s.o + s.r * (px - s.z0[0]) * s.k[0] + s.d * (py - s.z0[1]) * s.k[1] + s.n * (h + up)

    def turn(s, py=1e9):
        """Axes of something that stands on the board: x along the drawing's right, y up the drawing, z off the board"""
        d = -s.d + (s.n * s.bend[1] if s.bend and py < s.bend[0] else 0)
        d = d / np.linalg.norm(d)
        return np.column_stack([s.r, d, np.cross(s.r, d)])

    def put(s, m, px, py, h=0.):
        return place(m, s.at(px, py, h), s.turn(py))

    def slots(s, towing=False):
        """The fuses of this box. Two slots hold a 30 or a 40 ampere fuse, by whether the van has the towing package"""
        skip = 'no towing package' if towing else 'the towing package'
        return [f for f in DATA['fuses'] if f['box'] == s.name and f.get('only') != skip]


def blade(lies=False):
    """Mini blade fuse, 10.9 x 3.8 mm, on edge across the drawing's up and down; lies: turned a quarter"""
    b = ext([(-.0044, -.0002), (.0044, -.0002), (.0044, .0036), (.00545, .0044), (.00545, .0086), (.0048, .0092), (-.0048, .0092), (-.00545, .0086), (-.00545, .0044), (-.0044, .0036)], -.0019, .0019, 'xz')
    b -= U([box((0, e * .0019, .0062), (.0058, .0010, .0036)) for e in (-1, 1)])
    p = U([box((e * .0028, 0, -.0040), (.0024, .0008, .0080)) for e in (-1, 1)])
    R = np.eye(3) if lies else rot('z', 90)
    return place(b, R=R), place(p, R=R)


def cartridge(w, d, h=.0170):
    """Slow fuse in a housing with a window in its top. Returns housing and window"""
    b = rbox((0, 0, h / 2 - .0002), (w, d, h), .0011, 4) - box((0, 0, h), (w * .62, d * .52, .0040))
    return U(b, [rbox((e * (w / 2 + .0004), 0, h * .62), (.0012, d * .40, h * .34), .0005, 4) for e in (-1, 1)]), box((0, 0, h - .0018), (w * .60, d * .50, .0014))


def tall(B, w, d, h=.0225):
    return h if min(w * B.k[0], d * B.k[1]) > .017 else h * .86


def relay(w, d, h=.0225):
    return U(rbox((0, 0, .0022), (w + .0010, d + .0010, .0048), .0008, 4), rbox((0, 0, h / 2 + .0010), (w, d, h - .0020), .0015, 4), rbox((0, 0, h - .0002), (w * .66, d * .16, .0009), .0003, 4))


def fill(B, h=.0225, board=.0030, clip=None, cream=None):
    """Everything that plugs into a box: [(solid, material, what)], fuses by color, then the slow ones, the relays and the board. h: height of the large relays, board: its thickness, clip: what the board has to stay inside of, cream: (py, py) between which the board is cream-colored and holds the fuses in collars"""
    k, by, out = B.k, {}, []
    for f in B.slots():
        px, py = f['at']
        if f['type'] == 'A':
            b, p = blade(f.get('lies', False))
            by.setdefault(DATA['colors'][f"{f['amps']:g}"], []).append((B.put(b, px, py), B.put(p, px, py)))
        else:
            w, d = f['size']
            by.setdefault('slow', []).append([B.put(m, px, py) for m in cartridge(w * k[0] - .0016, d * k[1] - .0016, .0185 if f['type'] == 'C' else .0165)])
    slow = by.pop('slow', [])
    for c in PAINT:
        if c in by:
            out += [(U([q[0] for q in by[c]]), PAINT[c], c), (U([q[1] for q in by[c]]), 'steel', 'prongs')]
    if slow:
        out += [(U([q[0] for q in slow]), 'plastic', 'slow'), (U([q[1] for q in slow]), 'lens', 'window')]
    hue, bare = {}, []
    for (x, y, w, d), n in zip(B.relays, B.spec['names']):
        if n.get('empty'):                                                  # a socket without a relay
            w, d = w * k[0], d * k[1]
            bare.append(B.put(rbox((0, 0, .0020), (w, d, .0044), .0008, 4) - box((0, 0, .0030), (w - .0034, d - .0034, .0046)) - U([box((0, 0, 0), (.0072, .0018, .02)), box((0, -d * .26, 0), (.0072, .0018, .02)), box((-w * .26, d * .20, 0), (.0018, .0072, .02)), box((w * .26, d * .20, 0), (.0018, .0072, .02))]), x, y))
            continue
        hue.setdefault(n.get('look', 'gray'), []).append(B.put(relay(w * k[0] - .0014, d * k[1] - .0014, tall(B, w, d, h)), x, y))
    out += [(U(hue[c]), m, 'relay') for c, m in LOOK.items() if c in hue]
    o = np.array(B.spec['outline'], float)
    q = [((x - B.z0[0]) * k[0], -(y - B.z0[1]) * k[1]) for x, y in o]
    if B.bend:                                                              # the board comes in two: the level part and the one that rises
        y0 = -(B.bend[0] - B.z0[1]) * k[1]
        big = box((0, 0, 0), (2, 2, 2))
        flat = outline(q, .0010).extrude(board).translate([0, 0, -board - .0002])
        lo, hi = flat ^ big.translate([0, y0 - 1, 0]), flat ^ big.translate([0, y0 + 1 - .0004, 0])
        T = B.turn(-1e9)
        b = U(place(lo, B.o, B.turn()), place(hi.translate([0, -y0, 0]), B.at(B.z0[0], B.bend[0]), T))
    else:
        b = place(outline(q, .0010).extrude(board).translate([0, 0, -board - .0002]), B.o, B.turn())
    b = b if clip is None else b ^ clip
    if bare:
        b = U(b, *bare)
    more = []
    if cream:
        zone = place(box((0, -(sum(cream) / 2 - B.z0[1]) * k[1], 0), (2, abs(cream[1] - cream[0]) * k[1], .2)), B.o, B.turn())
        hold = U([B.put(rbox((0, 0, .0016), (.0140, .0062, .0036) if f.get('lies') else (.0062, .0140, .0036), .0006, 4) - box((0, 0, 0), (.0093, .0043, .02) if f.get('lies') else (.0043, .0093, .02)), *f['at']) for f in B.slots() if f['type'] == 'A' and min(cream) < f['at'][1] < max(cream)])
        slots_ = U([place(box((0, 0, 0), (.0116, .0030, .0200) if f.get('lies') else (.0030, .0116, .0200)), B.at(*f['at']), B.turn(f['at'][1])) for f in B.slots() if f['type'] == 'A'])
        more, b = [(U((b ^ zone) - slots_, hold), 'filter', 'board')], b - zone
    return out + more + [(b - U([place(box((0, 0, 0), (.0116, .0030, .0200) if f.get('lies') else (.0030, .0116, .0200)), B.at(*f['at']), B.turn(f['at'][1])) for f in B.slots() if f['type'] == 'A']), 'black', 'board')]


# ---- where they are -------------------------------------------------------------------------------------------------------------
# The long box. Its lid's inner rear corner and edge and the narrow tail behind it are read from the engine bay photo. One picture cannot tell higher from further back: with its top at z .870 (give or take 15 mm) lid and tail
# are as wide as the drawing makes them, the tail clears the strut tower, and the lid stands clear of the battery.
A2 = math.radians(3.)                                                      # it follows the fender
FRONT2, IN2 = (-math.cos(A2), math.sin(A2), 0), (math.sin(A2), math.cos(A2), 0)
SIDE = Box('side', (45, 905), (-.2255, -.6445, .8380), [-v for v in IN2], FRONT2, (0, 0, 1), .185e-3, bend=(905, .135))
# The box by the radiator, in the outline that was traced from the photo (bay.py turns it into place). The drawing is not to scale: by the length of its fuses the box would be 114 mm long, by their spacing 188 mm. The photo says 162 mm
FO, FN = np.array([-.470, -.262, .7785]), np.array([-.4245, -.2735, .7750])
A1 = math.radians(6.)
_f = lambda x, y, z: FN + np.array([math.cos(A1) * x + math.sin(A1) * y, -math.sin(A1) * x + math.cos(A1) * y, z])
FRONT = Box('front', (57, -15), _f(-.4765 - FO[0], -.2700 - FO[1], .7375 - FO[2]), _f(0, -1, 0) - FN, _f(-1, 0, 0) - FN, (0, 0, 1), (.1388e-3, .1270e-3), relays=[(192, 140, 172, 190), (410, 140, 185, 190), (730, 303, 220, 195)])
# The junction block behind the dash and the single fuse further left. The manual shows where to reach in, not how deep they sit: their place in depth is estimated.
DASH = Box('dash', (590, 480), (.6880, -.5920, .7650), (0, 1, 0), (0, 0, -1), (1, 0, 0), .100e-3)
AC = Box('ac', (500, 120), (.6900, -.6920, .7300), (0, 1, 0), (0, 0, -1), (1, 0, 0), .078e-3)
BOXES = {b.name: b for b in (SIDE, FRONT, DASH, AC)}
# Four relays on the back of the junction block, toward the engine: place across and up the block and size as a public drawing of the back shows them; how far they stand out is ours
BACK = [(at, s) for at, s in (((-.5768, .7725), (.0155, .0119, .0240)), ((-.5932, .7748), (.0155, .0119, .0240)), ((-.6098, .7748), (.0155, .0119, .0240)), ((-.5944, .7421), (.0900, .0440, .0280)))]
BACK_X = .6385
