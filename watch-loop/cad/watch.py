"""Solid model of the rugged e-ink watch. Millimetres. x right, y towards 12 o'clock, z out of the face; z = 0 on the back.
Run: python watch.py   Writes STEP, flat DXF for the laser cutter, and STL for rendering, then checks every pair of parts for overlap."""
import itertools, json, os, pathlib
import cadquery as cq
from cadquery import exporters

HERE = pathlib.Path(__file__).parent
OUT = HERE / 'out'
FONT5 = str(HERE / 'fonts' / 'BarlowSC-500.ttf')

P = dict(
    w=44.0, l=50.0, r=12.5, soft=2.6,            # outside: a pillow. soft = how far the front edge is rounded over
    back=3.0, gasket=0.76, body_a=4.75, body_b=3.18, frame=1.52, front=1.52,   # layers, from the back. gasket is now two flat steel frames, .030 inch, with an O-ring between them: they set the squeeze and stop over-tightening
    in_w=33.0, in_l=38.5, in_r=0.5,              # pocket through both body plates
    win_w=33.0, win_l=38.5, win_r=0.5, win_t=1.5, win_gap=0.3, win_c=0.7,      # window opening, the same as the pocket, so the glass goes in last, from behind; glass is 0.3 smaller a side, its corners cut off by win_c to pass the seal frame
    view=28.0, view_r=4.5,                       # square hole in the front plate, a hair wider than the picture
    port_x=57 * .135, port_y=54 * .135, port_od=11.0, port_id=8.3, port_t=1.22,                      # the porthole: a steel ring bonded on the glass, centred on dot 157, 46 of the display
    pan_r=-50 * .135, pan_t=-6 * .135, pan_c=3.2, pan_h=.76, slot_x=-76.5 * .135, slot_w=32 * .135, slot_y0=-90 * .135, slot_y1=-18 * .135,      # the panel at the lower left, and the slot cut through it, from the middle of the picture
    knob_x=12.6, knob_d=7.6, knob_h=2.9, lift=0.42, post_od=3.0,   # magnetic setting knob: turns on a post in the front plate and presses down 0.3 mm on a silicone ring; read through steel and glass
    mag_od=6.35, mag_id=3.18, mag_t=0.79,        # stock ring magnet, 1/4 x 1/8 x 1/32 inch, magnetised across its diameter
    foam=0.5, pad=0.61, foam_a=(28.0, 4.4, 8.0), foam_b=(28.0, 2.8, -13.0),      # behind the display: two strips, width, height and y of the middle. One lies by the cell's spring, one where the ribbon is pushed in. A full sheet is too stiff
    disp_w=31.8, disp_l=37.32, disp_t=1.0, active=27.0, top_border=2.4,        # Good Display GDEY0154D67, from the maker's drawing (sheet of 2020-11-23, page 7)
    sx=9.5, sy=22.4, side_x=19.5, screw=2.0, clear=2.2, tap=1.66, screw_len=6.3, neck=1.4, neck_len=4.0, head_d=4.0, head_h=1.6, head_deep=1.75, # six captive M2 screws from the back: Accu SIPA-M2-8-A4, 8 long, cut to 6.3. Heads may be 1.72 high, so their pockets are 1.75 deep. The back is tapped too, so an undone screw stays with it. 1.66 is the hole SendCutSend asks for
    ring_w=34.6, ring_l=40.1, ring_r=2.0, ring_in_r=1.1, groove=1.35, cord=1.0, ring_id=45.0, # O-ring 45 x 1 stretched round the inner frame; ring_ = outside of that frame. Its inside is the pocket: the glass and the board come in through it
    relief=0.3, relief_w=15.4,                   # the display's ribbon runs down the lower wall: the two body plates step back there, so it never rubs on steel
    lug_x0=11.1, lug_x1=16.6, lug_out=6.0, lug_bar=3.6, bar_d=1.1, strap=22.0, # lugs are part of the lower body plate
    cell_d=24.5, cell_h=5.0, cell_y=5.0,
)
g = type('G', (), P)
z = {}; h = 0.0
for k in ('back', 'gasket', 'body_a', 'body_b', 'frame', 'front'):
    z[k] = h; h += P[k]
THICK = h
VIEW_Y = g.l / 2 - (g.w - g.view) / 2 - g.view / 2           # same border on the top and both sides; the display's own connector edge hides behind the chin
CHIN_Y = -17.6                                               # where the knob sensor on the circuit board expects the knob
DISP_Y = VIEW_Y - (g.disp_l / 2 - g.top_border - g.active / 2)


GLYPH = {'0': '01110 10001 10011 10101 11001 10001 01110', '1': '00100 01100 00100 00100 00100 00100 01110'}      # plain 5 x 7 dots


def dots(text, x, y, p):
    """Centres of a dot-matrix number, left edge at x, centred on y, p between dots."""
    return [(x + (i * 6 + c) * p, y + (3 - r_) * p) for i, ch in enumerate(text) for r_, row in enumerate(GLYPH[ch].split()) for c, v in enumerate(row) if v == '1']


def outline(corners, t, z0):
    """A flat part from its square corners, each x, y and radius, in order round the edge."""
    k, pts = len(corners), []
    for i, (x, y, r) in enumerate(corners):
        u = [((X - x) / m, (Y - y) / m) for X, Y, _ in (corners[i - 1], corners[(i + 1) % k]) for m in [((X - x) ** 2 + (Y - y) ** 2) ** .5]]; f = 1 - .5 ** .5
        pts.append(((x + u[0][0] * r, y + u[0][1] * r), (x + (u[0][0] + u[1][0]) * r * f, y + (u[0][1] + u[1][1]) * r * f), (x + u[1][0] * r, y + u[1][1] * r)))
    w = cq.Workplane('XY', origin=(0, 0, z0)).moveTo(*pts[0][0])
    for i, (a, m, b) in enumerate(pts): w = (w.lineTo(*a) if i else w).threePointArc(m, b)
    return w.close().extrude(t)


def plate(w, l, r, t, z0):
    return cq.Workplane('XY', origin=(0, 0, z0)).rect(w, l).extrude(t).edges('|Z').fillet(r)


def hole(w, l, r, t, z0, y=0):
    return cq.Workplane('XY', origin=(0, y, z0 - 1)).rect(w, l).extrude(t + 2).edges('|Z').fillet(r)


def pocket(t, z0):
    """The hole through a body plate, with the step for the ribbon at 6 o'clock."""
    d = g.relief + 2; return hole(g.in_w, g.in_l, g.in_r, t, z0).union(cq.Workplane('XY', origin=(0, -g.in_l / 2 - g.relief + d / 2, z0 - 1)).rect(g.relief_w, d).extrude(t + 2).edges('|Z and <Y').fillet(g.in_r - .1))


SCREWS = [(sx * g.sx, sy * g.sy) for sx in (-1, 1) for sy in (-1, 1)] + [(-g.side_x, 0), (g.side_x, 0)]


def screw_holes(body, d, t, z0):
    return body.cut(cq.Workplane('XY', origin=(0, 0, z0 - 1)).pushPoints(SCREWS).circle(d / 2).extrude(t + 2))


def inserts(gap=.12, soft=0.0):
    """Two small pieces of 0.76 and 1.1 mm steel that sit on the glass inside the opening: the panel with its slot, and the porthole ring."""
    z0 = z['front'] + .02; v = g.view / 2; P_ = lambda t, z1: cq.Workplane('XY', origin=(0, VIEW_Y, z1))
    pan = P_(0, z0).rect(2 * (v - gap), 2 * (v - gap)).extrude(g.pan_h).edges('|Z').fillet(g.view_r - gap)
    pan = pan.intersect(cq.Workplane('XY', origin=((g.pan_r - v - 5) / 2, VIEW_Y + (g.pan_t - v - 5) / 2, z0)).rect(g.pan_r + v + 5, g.pan_t + v + 5).extrude(g.pan_h).edges('|Z').fillet(g.pan_c))
    h = g.slot_y1 - g.slot_y0; pan = pan.cut(cq.Workplane('XY', origin=(g.slot_x, VIEW_Y + (g.slot_y0 + g.slot_y1) / 2, z0 - 1)).slot2D(h, g.slot_w, 90).extrude(9))
    ring = cq.Workplane('XY', origin=(g.port_x, VIEW_Y + g.port_y, z0)).circle(g.port_od / 2).circle(g.port_id / 2).extrude(g.port_t)
    if soft: pan = pan.faces('>Z').edges().fillet(soft); ring = ring.faces('>Z').edges().fillet(.34)
    return {'panel': pan, 'porthole': ring}


def seal_frames():
    """Two flat frames of .030 inch steel. The O-ring stretches round the inner one; the outer one keeps the back from tipping. Water pushes the ring against the inner frame."""
    z0, t, gr = z['gasket'], g.gasket, g.groove; box = lambda w, l, r: plate(w, l, r, t, z0)
    inner = box(g.ring_w, g.ring_l, g.ring_r).cut(hole(g.in_w, g.in_l, g.ring_in_r, t, z0))
    outer = box(g.w - .3, g.l - .3, g.r - .15).cut(hole(g.ring_w + 2 * gr, g.ring_l + 2 * gr, g.ring_r + gr, t, z0))
    for x, y in SCREWS:                                       # an open notch for each screw: there is no room for a wall between it and the ring
        dx, dy = (0, 1.6 if y > 0 else -1.6) if y else (1.6 if x > 0 else -1.6, 0)
        cut = cq.Workplane('XY', origin=(x, y, z0 - 1)); outer = outer.cut(cut.circle(g.clear / 2).extrude(t + 2)).cut(cut.center(-dx / 2, -dy / 2).rect(abs(dx) or g.clear, abs(dy) or g.clear).extrude(t + 2))
    return {'seal_inner': inner, 'gasket': outer}


def flat_plates(ease=0.0):
    """The five plates as cut from sheet: no edge breaks, no engraving, no countersinks. ease rounds the lugs by hand."""
    p = {'1_back': plate(g.w + 2, g.l + 2, g.r + 1, g.back, z['back'])}                                        # a blank, 1 mm big all round and without holes: a router cannot cut 1.6 mm holes. Trim it to the steel
    a = plate(g.w, g.l, g.r, g.body_a, z['body_a'])
    for sx in (-1, 1):
        for sy in (-1, 1):                                    # a lug that flows out of the case: tapered, rounded tip
            e = g.l / 2; tip = e + g.lug_out; pts = [(sx * x, sy * y) for x, y in ((g.lug_x0, e - 3), (g.lug_x0, tip), (g.lug_x1 - .5, tip), (g.lug_x1 + 1.0, e - 3))]
            lug = cq.Workplane('XY', origin=(0, 0, z['body_a'])).polyline(pts).close().extrude(g.body_a); near = lambda x: cq.selectors.BoxSelector((sx * x - .3, sy * tip - .3, -99), (sx * x + .3, sy * tip + .3, 99), boundingbox=False)
            lug = lug.edges('|Z').edges(near(g.lug_x0)).fillet(1.2).edges('|Z').edges(near(g.lug_x1 - .5)).fillet(2.6)
            a = a.union(lug.faces('<Z or >Z').edges().chamfer(ease) if ease else lug)
    p['2_body_with_lugs'] = screw_holes(a.cut(pocket(g.body_a, z['body_a'])), g.tap, g.body_a, z['body_a'])
    p['3_body'] = plate(g.w, g.l, g.r, g.body_b, z['body_b']).cut(pocket(g.body_b, z['body_b']))
    p['4_window_frame'] = plate(g.w, g.l, g.r, g.frame, z['frame']).cut(hole(g.win_w, g.win_l, g.win_r, g.frame, z['frame']))
    p['5_front'] = plate(g.w, g.l, g.r, g.front, z['front']).cut(hole(g.view, g.view, g.view_r, g.front, z['front'], VIEW_Y)).cut(cq.Workplane('XY', origin=(g.knob_x, CHIN_Y, z['front'] - 1)).circle(g.tap / 2).extrude(9))      # tapped M2 by the cutter, for the knob
    return p


def finished(p):
    """Hand work after cutting: bond the front four, sand the sides flush, round the edges, drill the lugs, countersink and mark the back."""
    q = dict(p); big = 2 * g.w
    top = cq.selectors.BoxSelector((-big, -big, THICK - .01), (big, big, THICK + .01))
    f = plate(g.w, g.l, g.r, g.front, z['front']).cut(hole(g.view, g.view, g.view_r, g.front, z['front'], VIEW_Y))
    v = g.view / 2 + .05; f = f.edges(cq.selectors.BoxSelector((-v, VIEW_Y - v, THICK - .01), (v, VIEW_Y + v, THICK + .01))).fillet(.7)
    f = f.cut(cq.Workplane('XY', origin=(g.knob_x, CHIN_Y, z['front'] - 1)).circle(g.tap / 2).extrude(9))                                  # tapped M2, closed from behind by the bonded glass
    for i in range(11):
        t = 225 - i * 27; f = f.cut(cq.Workplane('XY', origin=(g.knob_x, CHIN_Y, THICK - .08)).transformed(rotate=(0, 0, t)).center(4.36, 0).rect(.42 if i % 5 else .62, .16).extrude(1))
    q['5_front'] = f.cut(cq.Workplane('XY', origin=(0, 0, THICK - .08)).pushPoints(dots('0001', -g.view / 2 + 2.7, CHIN_Y, .37)).circle(.15).extrude(1))
    bars = cq.Workplane('YZ', origin=(-g.w, 0, 0)).pushPoints([(s * (g.l / 2 + g.lug_bar), z['body_a'] + g.body_a / 2) for s in (-1, 1)]).circle(g.bar_d / 2 + .05).extrude(2 * g.w)
    a = flat_plates(.4)['2_body_with_lugs']
    q['2_body_with_lugs'] = a.cut(bars)
    pillow = plate(g.w, g.l, g.r, THICK - z['body_b'], z['body_b']).faces('>Z').edges().fillet(g.soft)            # the bonded front is sanded or milled to one soft shape
    for n in ('3_body', '4_window_frame', '5_front'): q[n] = q[n].intersect(pillow)
    b = plate(g.w, g.l, g.r, g.back, z['back']).edges(cq.selectors.BoxSelector((-big, -big, -.01), (big, big, .01))).fillet(.35); b = screw_holes(b, g.tap, g.back, z['back'])
    for x, y in SCREWS: b = b.cut(cq.Workplane('XY', origin=(x, y, 0)).circle(g.head_d / 2 + .1).extrude(g.head_deep))                       # flat-bottomed: a cone would split the plastic
    q['1_back'] = b
    return q


def ribbon(r, under):
    """The display's ribbon along the path the board engineer worked out: 0.1 film, wide near the glass, stiffened where it enters the socket."""
    p = [tuple(a) for i, a in enumerate(r['path_y_height']) if not i or a != r['path_y_height'][i - 1]]; far, k = 0, 0; body = None
    side = lambda q, o: [(y - o * (B[1] - A[1]) / m, h + o * (B[0] - A[0]) / m) for i, (y, h) in enumerate(q) for A, B in [(q[max(0, i - 1)], q[min(len(q) - 1, i + 1)])] for m in [((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2) ** .5]]
    while far < r['wide_for']: far += ((p[k + 1][0] - p[k][0]) ** 2 + (p[k + 1][1] - p[k][1]) ** 2) ** .5; k += 1
    flat = r['flat_from']; tail = [a for a in p if a[0] >= flat - .001 and a[1] <= -.5]
    for q, wide, a, b in ((p[:k + 1], r['width'][0], .05, -.05), (p[k:], r['width'][1], .05, -.05), (tail, r['width'][1], .25, .04)):      # the stiffener is on the side towards the board
        o = cq.Workplane('YZ', origin=(-wide / 2, 0, under)).polyline(side(q, a) + side(q, b)[::-1]).close().extrude(wide); body = o if body is None else body.union(o)
    return body


def contents():
    c = {}
    gap = g.win_gap
    c.update(seal_frames()); m_, mr = g.groove / 2, g.cord * .985
    ring = lambda o, zz, t: cq.Workplane('XY', origin=(0, 0, zz)).rect(g.ring_w + 2 * o, g.ring_l + 2 * o).extrude(t).edges('|Z').fillet(g.ring_r + o); wide = 3.1416 / 4 * mr * mr / g.gasket
    c['oring'] = ring(.01 + wide, z['gasket'] + .001, g.gasket - .002).cut(ring(.01, z['gasket'] - 1, 3))                          # squeezed flat: same area as the round cord
    sheet = lambda w, l, t, z0: cq.Workplane('XY', origin=(0, 0, z0)).rect(w, l).extrude(t).edges('|Z').chamfer(g.win_c)
    c['window'] = sheet(g.win_w - 2 * gap, g.win_l - 2 * gap, g.win_t - .03, z['frame'] + .04).faces('>Z or <Z').edges().chamfer(0.12)
    top = z['frame'] - .05; c.update(inserts(soft=.22))
    c['mask'] = sheet(g.win_w - 2 * gap - .3, g.win_l - 2 * gap - .3, .03, z['frame'] + .006).cut(hole(g.active + .3, g.active + .3, .3, .03, z['frame'] + .006, VIEW_Y))
    kz, K = THICK + g.lift, lambda zz: cq.Workplane('XY', origin=(g.knob_x, CHIN_Y, zz)); ro, ri = g.mag_od / 2 + .04, g.post_od / 2 + .05
    k = K(kz).circle(g.knob_d / 2).extrude(g.knob_h).faces('>Z').edges().fillet(.45)
    k = k.cut(K(kz + .4).polarArray(g.knob_d / 2 + .16, 0, 360, 32).circle(.30).extrude(g.knob_h - 1.0))
    k = k.cut(K(THICK - 1).circle(ri).extrude(9)).cut(K(kz + 1.45).circle(g.head_d / 2 + .15).extrude(9))
    a = 225 - 27 * 4; import math as m_; dx, dy = 2.72 * m_.cos(m_.radians(a)), 2.72 * m_.sin(m_.radians(a)); at = lambda zz: cq.Workplane('XY', origin=(g.knob_x + dx, CHIN_Y + dy, zz))
    k = k.cut(at(kz + g.knob_h - .13).circle(.31).extrude(1)); c['knob_dot'] = at(kz + g.knob_h - .12).circle(.29).extrude(.2)
    c['knob'] = k.cut(K(kz - .01).circle(ro).circle(ri).extrude(.95 + .01))
    c['knob_magnet'] = K(kz + .15).circle(g.mag_od / 2).circle(g.mag_id / 2).extrude(g.mag_t)
    c['knob_spring'] = K(THICK + .02).circle(g.mag_od / 2 - .1).circle(g.mag_id / 2 + .1).extrude(g.lift + .11)          # soft silicone ring, 0.55 thick at rest
    c['knob_post'] = K(z['front'] + .17).circle(g.tap / 2 - .001).extrude(3.4).union(K(kz + 1.47).circle(g.head_d / 2).extrude(g.head_h).faces('>Z').edges().fillet(.4)).cut(K(kz + 1.9).rect(1.6, .4).extrude(3)).cut(K(kz + 1.9).rect(.4, 1.6).extrude(3))      # stock M2 pan head screw, cut to 3.24 under the head
    c['knob_sleeve'] = K(THICK + .005).circle(g.post_od / 2).circle(1.05).extrude(g.lift + 1.46)                                   # 3.0 x 0.45 metal tube, 1.88 long: the knob turns on it and it sets the height
    c['display'] = cq.Workplane('XY', origin=(0, DISP_Y, top - g.disp_t)).rect(g.disp_w, g.disp_l).extrude(g.disp_t - .02)
    c['display_picture'] = cq.Workplane('XY', origin=(0, VIEW_Y, top - .02)).rect(g.active, g.active).extrude(.02)
    fz = top - g.disp_t - g.foam
    c['cushion'] = cq.Workplane(obj=cq.Compound.makeCompound([cq.Workplane('XY', origin=(0, y, fz)).rect(w, l).extrude(g.foam).val() for w, l, y in (g.foam_a, g.foam_b)]))
    d = json.loads((HERE.parent / 'electronics' / 'out' / 'placement.json').read_text()); cx, cy = d['cell']['x'], d['cell']['y']      # the same file the circuit board is drawn from
    pz = fz - d['board']['thick']; c['board'] = outline(d['board']['corners'], d['board']['thick'], pz)
    cz = z['gasket'] + g.pad                                                                                          # the soft pad on the back pushes the cell against the flat spring
    c['coin_cell'] = cq.Workplane('XY', origin=(cx, cy, cz)).circle(g.cell_d / 2).extrude(g.cell_h).edges().fillet(.35)
    c['cell_pad'] = cq.Workplane('XY', origin=(cx, cy, z['gasket'] + .01)).circle(9.5).circle(8.3).extrude(g.pad - .02)
    ring = cq.Workplane('XY', origin=(cx, cy, z['body_a'] + .1)).circle(g.cell_d / 2 + .53).circle(g.cell_d / 2 + .08).extrude(pz - z['body_a'] - .2)
    for n, q in d['parts'].items():
        if q['height'] <= 0: continue
        h = min(q['height'], pz - cz - g.cell_h - .01) if n == 'BT2' else q['height']                                  # the flat spring, squeezed
        b0 = cq.Workplane('XY', origin=(q['x'], q['y'], pz - h)); c['pcb_' + n] = b0.circle(q['size_x'] / 2).extrude(h) if q.get('round') else b0.rect(q['size_x'], q['size_y']).extrude(h).rotate((q['x'], q['y'], 0), (q['x'], q['y'], 1), q.get('lean', 0))
        if n == 'BT1': c['pcb_BT1'] = c['pcb_BT1'].cut(cq.Workplane('XY', origin=(cx, cy, 0)).circle(g.cell_d / 2 + .005).extrude(20))      # the side spring, pushed back by the cell
        if (q['x'] - cx) ** 2 + (q['y'] - cy) ** 2 < 17 ** 2 and n not in ('BT1', 'BT2'): ring = ring.cut(cq.Workplane('XY', origin=(q['x'], q['y'], pz - q['height'] - .15)).rect(q['size_x'] + .3, q['size_y'] + .3).extrude(9))
    side = -d['side_spring']['degrees_below_3_o_clock']; ring = ring.cut(cq.Workplane('XY', origin=(cx + 13, cy, 0)).rect(3.4, d['parts']['BT1']['size_x'] + .8).extrude(20).rotate((cx, cy, 0), (cx, cy, 1), side)); c['cell_ring'] = cq.Workplane(obj=max(ring.solids().vals(), key=lambda v: v.Volume()))      # keeps the can, which is +, off the steel. Open where the side spring touches
    m = d['parts']['M1']; c['motor_mount'] = cq.Workplane('XY', origin=(m['x'], m['y'], z['gasket'] + .01)).circle(3.4).extrude(pz - m['height'] - z['gasket'] - .02)      # hard spacer with a rubber face: presses the motor to the back, so the wrist feels it
    w = d['motor_wires']; lo, hi = w['below_board']; c['motor_wires'] = cq.Workplane('XY', origin=(w['x'], w['y'], pz - hi)).rect(w['size_x'], w['size_y']).extrude(hi - lo)
    c['flex'] = ribbon(d['ribbon'], pz).cut(c['pcb_J1']).cut(c['display'])
    s = None
    for x, y in SCREWS:
        q = lambda zz: cq.Workplane('XY', origin=(x, y, zz)); lo = g.head_deep - .01                                    # a stock captive screw: flat-bottomed head, thin neck, then thread
        b = q(lo - g.head_h).circle(g.head_d / 2).extrude(g.head_h).faces('<Z').edges().fillet(.4).union(q(lo - .1).circle(g.neck / 2).extrude(g.neck_len + .2)).union(q(lo + g.neck_len).circle(g.tap / 2 - .001).extrude(g.screw_len - g.neck_len)).cut(q(-1).rect(1.9, .45).extrude(2.0)).cut(q(-1).rect(.45, 1.9).extrude(2.0))
        s = b if s is None else s.union(b)
    c['screws'] = s
    b = None
    for sy in (-1, 1):
        y, zc = sy * (g.l / 2 + g.lug_bar), z['body_a'] + g.body_a / 2
        e = cq.Workplane('YZ', origin=(-12.5, y, zc)).circle(g.bar_d / 2).extrude(25.0).union(cq.Workplane('YZ', origin=(-10.9, y, zc)).circle(.89).extrude(21.8))
        b = e if b is None else b.union(e)
    c['spring_bars'] = b
    return c


COLOURS = {'1_back': (.85, .9, .92, .35), 'mask': (.8, .8, .76), 'panel': (.6, .59, .56), 'porthole': (.6, .59, .56), 'knob': (1, .27, .03), 'window': (.75, .9, .92, .35), 'display': (.8, .8, .76), 'display_picture': (.86, .85, .8), 'board': (.04, .3, .33), 'cushion': (.12, .12, .12), 'gasket': (.6, .6, .58), 'seal_inner': (.6, .6, .58), 'oring': (.05, .05, .05), 'knob_sleeve': (.8, .65, .3), 'motor_wires': (.6, .6, .6), 'coin_cell': (.85, .85, .83), 'flex': (.75, .45, .12)}
DENSITY = {'1_back': 1.2, 'knob': 2.7, 'knob_dot': 1.2, 'mask': 1.2, 'window': 2.5, 'display': 2.4, 'board': 1.9, 'cushion': .4, 'oring': 1.2, 'cell_pad': .5, 'knob_sleeve': 8.5, 'cell_ring': 1.1, 'motor_mount': 1.2, 'flex': 1.4, 'coin_cell': 2.7}      # g/cm3, everything else is steel at 7.9 or a chip at 2


def check(parts):
    rep = {'bad_solids': [n for n, s in parts.items() if not s.val().isValid()], 'overlaps': [], 'mass_g': 0}
    for (a, A), (b, B) in itertools.combinations(parts.items(), 2):
        ba, bb = A.val().BoundingBox(), B.val().BoundingBox()
        if ba.xmin > bb.xmax or bb.xmin > ba.xmax or ba.ymin > bb.ymax or bb.ymin > ba.ymax or ba.zmin > bb.zmax or bb.zmin > ba.zmax: continue
        v = A.val().intersect(B.val()).Volume()
        if v > 1e-4: rep['overlaps'].append([a, b, round(v, 4)])
    for n, s in parts.items():
        steel = (n[0].isdigit() and n != '1_back') or n in ('panel', 'porthole', 'screws', 'spring_bars', 'knob_post', 'knob_magnet', 'gasket', 'seal_inner'); rep['mass_g'] += s.val().Volume() / 1000 * (7.9 if steel else DENSITY.get(n, 2.0))
    d = lambda a, b: round(parts[a].val().distance(parts[b].val()), 3)
    rep['clearance_mm'] = {'display to steel': min(d('display', '3_body'), d('display', '2_body_with_lugs')), 'window to frame': d('window', '4_window_frame'), 'cell to back plate': d('coin_cell', '1_back'), 'motor to back plate': d('pcb_M1', '1_back'), 'knob sensor to body': min(d('pcb_U2', '2_body_with_lugs'), d('pcb_U2', '3_body')), 'cell to body': d('coin_cell', '2_body_with_lugs'), 'ribbon to steel': min(d('flex', n) for n in ('2_body_with_lugs', '3_body', 'seal_inner')), 'ribbon to cell ring': d('flex', 'cell_ring'), 'ribbon to motor': d('flex', 'pcb_M1'), 'ribbon to motor spacer': d('flex', 'motor_mount'), 'ribbon to back': d('flex', '1_back'), 'board to body': d('board', '3_body'), 'motor to body': min(d('pcb_M1', '2_body_with_lugs'), d('pcb_M1', '3_body')), 'motor wires to body': min(d('motor_wires', n) for n in ('2_body_with_lugs', '3_body')), 'side spring to body': min(d('pcb_BT1', '2_body_with_lugs'), d('pcb_BT1', '3_body')), 'cell to ribbon socket': d('coin_cell', 'pcb_J1')}
    way = {}                                                  # can it be put in at all? Push each part's outline straight out through the open back and see what it meets
    for n, corner, steel in (('window', -g.win_c, ('4_window_frame', '3_body', '2_body_with_lugs', 'seal_inner')), ('display', 0, ('3_body', '2_body_with_lugs', 'seal_inner')), ('board', .8, ('3_body', '2_body_with_lugs', 'seal_inner')), ('coin_cell', g.cell_d / 2 - .01, ('2_body_with_lugs', 'seal_inner'))):
        b = parts[n].val().BoundingBox(); path = cq.Workplane('XY', origin=((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, -5)).rect(b.xlen, b.ylen).extrude(5 + b.zmax - .05); path = path.edges('|Z').fillet(corner) if corner > 0 else path.edges('|Z').chamfer(-corner) if corner else path; way[n] = min(round(path.val().distance(parts[m].val()), 2) for m in steel)
    rep['room_on_the_way_in_mm'] = way
    rep['thinnest_wall_mm'] = {'screw to pocket': round(min(g.sy - g.in_l / 2, g.side_x - g.in_w / 2) - g.tap / 2, 2), 'seal between pocket and screw': round(min(g.sy - g.in_l / 2, g.side_x - g.in_w / 2) - 1.1, 2), 'screw head to outside': round(min(g.l / 2 - g.sy, g.w / 2 - g.side_x) - g.head_d / 2 - .1, 2), 'pocket corner to outside': round(g.r - ((g.in_w / 2 - g.in_r - g.w / 2 + g.r) ** 2 + (g.in_l / 2 - g.in_r - g.l / 2 + g.r) ** 2) ** .5 - g.in_r, 2), 'window opening to outside': round((g.w - g.win_w) / 2, 2)}
    under = z['frame'] - .05 - g.disp_t - g.foam - .8; rep['magnet_to_sensor_mm'] = round(THICK + g.lift + .15 - under, 2); f = lambda R, a, b: b / (R * R + b * b) ** .5 - a / (R * R + a * a) ** .5; B = lambda gap: round(1320 / 4 * (f(g.mag_od / 2, gap, gap + g.mag_t) - f(g.mag_id / 2, gap, gap + g.mag_t)), 2); gap = rep['magnet_to_sensor_mm'] + .4; rep['knob_field_mT'] = {'at_rest': B(gap), 'pressed': B(gap - .3)}; rep['height_under_board_mm'] = round(under - g.back, 2)
    q = json.loads((HERE.parent / 'electronics' / 'out' / 'placement.json').read_text()); e, k, u = q['parts']['BT1'], q['cell'], q['side_spring']['degrees_below_3_o_clock'] * 3.14159265 / 180; import math
    dx, dy = e['x'] - k['x'], e['y'] - k['y']; face = dx * math.cos(u) - dy * math.sin(u) - e['size_y'] / 2; off = dx * math.sin(u) + dy * math.cos(u); play = .08; small = k['smallest']      # face = how far the spring's free face stands from the cell's middle
    rep['cell_springs'] = {'side_pressed_by_biggest': round(k['diameter'] / 2 - face, 2), 'side_pressed_by_smallest_pushed_away': round(small['diameter'] / 2 - face - ((k['diameter'] - small['diameter']) / 2 + play), 2), 'side_spring_off_the_radius': round(abs(off), 2), 'flat_gap_under_thickest': round(rep['height_under_board_mm'] - g.pad - k['thick'], 2), 'flat_and_pad_pressed_by_thinnest': round(q['parts']['BT2']['height'] + 1.6 - (rep['height_under_board_mm'] - small['thick']), 2)}
    rep['thread_in_steel_mm'] = round(g.screw_len - g.neck_len, 2); rep['screw_tip_to_plate_b_mm'] = round(z['body_b'] - g.head_deep - g.screw_len, 2); rep['plastic_under_screw_head_mm'] = round(g.back - g.head_deep, 2)
    per = 2 * (g.ring_w + g.ring_l) - (8 - 2 * 3.1416) * g.ring_r; rep['oring'] = {'stretch_percent': round(100 * (per / 3.1416 / g.ring_id - 1), 1), 'squeeze_percent': round(100 * (1 - g.gasket / (g.cord * .985)), 1), 'groove_fill_percent': round(100 * 3.1416 / 4 * (g.cord * .985) ** 2 / g.gasket / g.groove)}
    rep['size_mm'] = {'wide': g.w, 'long': g.l, 'across_lugs': g.l + 2 * g.lug_out, 'thick': round(THICK, 2), 'thick_at_knob': round(THICK + .12 + g.knob_h, 2)}; rep['borders_mm'] = {'top': round(g.l / 2 - VIEW_Y - g.view / 2, 2), 'side': round((g.w - g.view) / 2, 2), 'chin': round(g.l / 2 + VIEW_Y - g.view / 2, 2)}
    rep['mass_g'] = round(rep['mass_g'], 1)
    return rep


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True); (OUT / 'plates').mkdir(exist_ok=True); (OUT / 'stl').mkdir(exist_ok=True)
    for old in (OUT / 'plates').glob('*.dxf'): old.unlink()                                                                     # so a plate of last week's thickness is never sent out
    flat = flat_plates(); parts = {**finished(flat), **contents()}
    for n, s in flat.items(): exporters.export(s.faces('<Z'), str(OUT / 'plates' / f'{n}_{[g.back, g.body_a, g.body_b, g.frame, g.front][int(n[0]) - 1]}mm.dxf'))
    for n, q in {**inserts(), **seal_frames()}.items(): exporters.export(q.faces('<Z'), str(OUT / 'plates' / f'{dict(panel=6, porthole=7, seal_inner=8, gasket=9)[n]}_{dict(gasket="seal_outer").get(n, n)}_{dict(panel=g.pan_h, porthole=g.port_t, seal_inner=g.gasket, gasket=g.gasket)[n]}mm.dxf'))
    asm = cq.Assembly(name='eink_watch')
    for n, s in parts.items():
        c = COLOURS.get(n, (.66, .67, .66) if n[0].isdigit() or n in ('screws', 'spring_bars') else (.1, .1, .1)); asm.add(s, name=n, color=cq.Color(*c))
        exporters.export(s, str(OUT / 'stl' / f'{n}.stl'), tolerance=.008, angularTolerance=.08)
    bonded = cq.Workplane(obj=parts['2_body_with_lugs'].val().fuse(parts['3_body'].val(), parts['4_window_frame'].val(), parts['5_front'].val()))       # the four front plates as one piece, for pictures of the finished watch
    exporters.export(bonded, str(OUT / 'stl' / 'bonded_body.stl'), tolerance=.008, angularTolerance=.08)
    asm.export(str(OUT / 'eink_watch.step'))
    rep = check(parts); (OUT / 'checks.json').write_text(json.dumps(rep, indent=1)); print(json.dumps(rep, indent=1))
    assert not rep['bad_solids'], rep['bad_solids']; assert not rep['overlaps'], rep['overlaps']; assert min(rep['clearance_mm'].values()) >= 0.05; assert rep['clearance_mm']['ribbon to steel'] >= .3; assert min(rep['room_on_the_way_in_mm'].values()) >= .19; assert rep['screw_tip_to_plate_b_mm'] >= .4 and rep['plastic_under_screw_head_mm'] >= 1.2; k = rep['cell_springs']; assert k['side_pressed_by_smallest_pushed_away'] >= .2 and k['side_pressed_by_biggest'] <= 1.2 and k['side_spring_off_the_radius'] < .1 and .3 < k['flat_gap_under_thickest'] < 1.0 and k['flat_and_pad_pressed_by_thinnest'] >= .5; assert rep['thinnest_wall_mm']['seal between pocket and screw'] >= 1; assert min(rep['thinnest_wall_mm'].values()) >= 0.4; assert abs(rep['borders_mm']['top'] - rep['borders_mm']['side']) < .01
