"""Makes the order folder: what JLCPCB asks for, a sheet to print at full size, and FABRICATION.md. Called by build.py.
Limits and fees were read from JLCPCB's own pages on the day in READ."""
import csv, math, re, zipfile
import pcbnew
import board, lib, panel, ribbon, stock
from parts import P, LCSC, SWAP, BY_HAND, CELL, HEIGHT, KNOB, PANEL, PLANE_EDGE, POCKET, RIBBON, SOCKET, TABS, TAIL, THICK

ORDER, READ = lib.HERE / 'order', '2026-12-28'
SINGLE = ORDER / 'single_board'                       # the same board without its frame, for another factory
PANELS, BOARDS = 2, 4                                 # the fewest panels their Standard line fits, and the watches that makes
# How far JLCPCB's own drawing of each package is turned from KiCad's. Its drawings cannot be opened from here, so these are the usual values for the package. Their preview has the last word.
TURN = {'UFQFPN-32': 270, 'SOT-23-6': 270, 'VSSOP-10': 270, 'Kionix_LGA-12': 270, 'SOT-323': 180}
SURE = {'UFQFPN-32': "JLCPCB's name for this package ends in BL: pin 1 bottom left"}


def factory():
    """The parts the factory fits, by part number: (refs, LCSC number, stock line, stand-in or not)."""
    s, g = stock.read(), {}
    for r, p in P.items():
        if p['mpn'] and r not in BY_HAND: g.setdefault(p['mpn'], []).append(r)
    out = []
    for mpn, refs in g.items():
        k = s[mpn]; few = int(k['stock']) < 2 * BOARDS * len(refs); use = few and k['swap lcsc'] and int(k['swap stock']) >= BOARDS * len(refs)
        out.append(dict(mpn=mpn, refs=refs, code=k['swap lcsc'] if use else k['lcsc'], name=k['swap'].split('.')[0] if use else mpn, price=float(k['swap usd each'] if use else k['usd each for 5 boards']), later=float(k['usd each for 100 boards']), kind=k['swap library'] if use else k['jlcpcb library'], stock=int(k['swap stock'] if use else k['stock']), swapped=use))
    return out


def files(b, p, gerbers, panel_gerbers):
    """The panel's files, which are the ones to order from, and the single board's."""
    parts = factory(); SINGLE.mkdir(parents=True, exist_ok=True)
    for zipped, src in ((ORDER / 'gerbers.zip', panel_gerbers), (SINGLE / 'gerbers_single_board.zip', gerbers)):
        with zipfile.ZipFile(zipped, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in sorted(src.iterdir()):
                if f.suffix != '.gbrjob': z.writestr(zipfile.ZipInfo(f.name, (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
    both = lambda refs: refs + [panel.second(r) for r in refs]
    for bom, cpl, brd, name in ((ORDER / 'bom_jlc.csv', ORDER / 'cpl_jlc.csv', p, both), (SINGLE / 'bom_single_board.csv', SINGLE / 'cpl_single_board.csv', b, list)):
        with open(bom, 'w', newline='') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
            for q in parts: v = P[q['refs'][0]]['value']; w.writerow([q['name'] if q['swapped'] or v in q['name'] else f"{v} {q['name']}", ','.join(name(q['refs'])), P[q['refs'][0]]['fp'].split(':')[1], q['code']])
        with open(cpl, 'w', newline='') as f:
            w = csv.writer(f, lineterminator='\n'); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
            for r in name([r for q in parts for r in q['refs']]):
                q = brd.FindFootprintByReference(r); x, y = middle(q); w.writerow([r, f'{x:.4f}', f'{-y:.4f}', 'Bottom', f'{rotation(q):.0f}'])
    return parts


def middle(q):
    """The middle of a part's pads, on KiCad's page: that is where their machine aims."""
    bx = [v.GetBoundingBox() for v in q.Pads() if v.GetNumber()]; return (min(v.GetLeft() for v in bx) + max(v.GetRight() for v in bx)) / 2e6, (min(v.GetTop() for v in bx) + max(v.GetBottom() for v in bx)) / 2e6


def first(ref):
    """The part on the first board that a part on the second board repeats. C201 is C1 again."""
    m = re.fullmatch(r'([A-Z]+)(\d+)', ref); return ref if int(m[2]) <= PANEL['add'] else f"{m[1]}{int(m[2]) - PANEL['add']}"


def rotation(q):
    """Seen from the underside, counter-clockwise, from JLCPCB's own drawing of the package."""
    name = P[first(q.GetReference())]['fp'].split(':')[1]; add = next((v for k, v in TURN.items() if name.startswith(k)), 0); return (180 - q.GetOrientationDegrees() + add) % 360


# ---------------------------------------------------------------- limits and price
def measure(b):
    """What the finished board really has, in millimetres."""
    tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']; via = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']; at = [(board.xy(v.GetPosition()), v.GetDrill() / 1e6) for v in via]; ps = [(q, q.GetBoundingBox()) for f in b.GetFootprints() for q in f.Pads() if q.GetNumber() and q.IsOnLayer(pcbnew.B_Mask) and q.GetOrientationDegrees() % 90 < .01]
    ball = lambda q: q.GetShape() == pcbnew.PAD_SHAPE_CIRCLE
    def between(p, a, q, c):
        if ball(p) and ball(q): return math.dist(board.xy(p.GetPosition()), board.xy(q.GetPosition())) - (a.GetWidth() + c.GetWidth()) / 2e6
        return math.hypot(max(a.GetLeft() - c.GetRight(), c.GetLeft() - a.GetRight(), 0), max(a.GetTop() - c.GetBottom(), c.GetTop() - a.GetBottom(), 0)) / 1e6
    gap = min(between(p, a, q, c) for i, (p, a) in enumerate(ps) for q, c in ps[:i] if p.GetNetCode() != q.GetNetCode())
    return dict(track=min(t.GetWidth() for t in tr) / 1e6, drill=min(d for _, d in at), via=min(v.GetWidth() for v in via) / 1e6, holes=min(math.dist(p, q) - (d + e) / 2 for i, (p, d) in enumerate(at) for q, e in at[:i]), pads=gap, pad=min(min(q.GetSize().x, q.GetSize().y) for q, _ in ps) / 1e6, vias=len(via))


def edges(b):
    """How near copper comes to the board's edge: the areas, then every pad, track and via nearer than they are. The nearest of each net on each layer."""
    keep_ = board.outline_poly(b); o = keep_.Outline(0); e = [board.xy(o.CPoint(i)) for i in range(o.PointCount())]; gap = lambda p: min(board.pd(p, (e[i - 1], e[i])) for i in range(len(e))); near = {}
    def keep(d, what): near[what] = min(near.get(what, 9), d)
    for t in b.GetTracks():
        r = t.GetWidth() / 2e6
        if t.GetClass() == 'PCB_VIA': keep(gap(board.xy(t.GetPosition())) - r, ('via', t.GetNetname()))
        else: a, c = board.xy(t.GetStart()), board.xy(t.GetEnd()); keep(min(gap((a[0] + (c[0] - a[0]) * k / 16, a[1] + (c[1] - a[1]) * k / 16)) for k in range(17)) - r, (f'track on {t.GetLayerName()}', t.GetNetname()))
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.IsOnLayer(pcbnew.B_Mask): w = q.GetEffectivePolygon(); p = w.Outline(0); keep(min(gap(board.xy(p.CPoint(i))) for i in range(p.PointCount())), (f'pad of {f.GetReference()}', q.GetNetname()))
    areas = 9
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        p = z.GetFilledPolysList(z.GetLayer())
        for i in range(p.OutlineCount()): q = p.Outline(i); areas = min(areas, *(gap(board.xy(q.CPoint(k))) for k in range(q.PointCount())))
    return areas, sorted((round(d, 3), *w) for w, d in near.items() if d < PLANE_EDGE - .01)


def spacing(b):
    """The least room round the two chips whose joints cannot be seen: they advise 1.0 there."""
    c = {q.GetReference(): board.body(q) for q in b.GetFootprints()}; far = lambda A, C: min(min(board.pd(p, (S[i - 1], S[i])) for i in range(len(S))) for S, T in ((A, C), (C, A)) for p in T)
    return min((far(c[u], c[r]), u, r) for u in ('U1', 'U3') for r in c if r != u and P[r]['height'] > 0)


def margins(b):
    m, R = measure(b), board.RULES; hole = (m['via'] - m['drill']) / 2; areas, near = edges(b)
    rows = [('Track width', m['track'], .09, 'multilayer, 1 oz'), ('Gap between tracks', R['clearance'], .09, 'multilayer, 1 oz'), ('Via hole', m['drill'], .15, 'they prefer 0.2 or more, and so do we'), ('Via size', m['via'], .25, '0.2 holes in a via under 0.45 cost extra; ours are 0.45'), ('Ring of copper round a via hole', hole, .05, 'their via row: 0.1 more than the hole across, 0.15 preferred'), ('Via hole to track', hole + R['clearance'], .2, ''),
            ('Via hole to copper on inner layers', hole + .15, .2, ''), ('Hole to hole', m['holes'], .2, ''), ('Pads of different nets', m['pads'], .15, ''), ('Smallest pad side', m['pad'], .25, 'the motion sensor'), ('Solder mask bar between pads', m['pads'], .10, 'green'), ('Copper areas to board edge', areas, .2, 'routed edge'), ('Nearest track, pad or via to board edge', near[0][0], .2, f'{near[0][1]}, {near[0][2]}'), ('Height of lettering', 1.0, 1.0, ''), ('Line width of lettering', .15, .15, ''), ('Board thickness', THICK, .4, '')]
    return rows, m


def panel_rules():
    """Their rules for a panel that the customer draws, and ours: what, ours, least, most, where it says so."""
    t = panel.tabs(); page, line = 'limits page, "Mouse bites Panel"', 'assembly page'; o = (PANEL['pitch'] - PANEL['bite'])
    return [('Panel, short side', min(PANEL['size']), 70, 250, line), ('Panel, long side', max(PANEL['size']), 70, 250, line), ('Between boards', PANEL['gap'], 1.6, 2.0, page), ('Rails, the one between the boards too', min(panel.RAIL.values()), 5, 99, page), ('Tab at its narrowest', min(t[2] for t in TABS), 5, 99, page), ('Small holes, across', PANEL['bite'], .5, .8, page), ('Small holes, between', o, .2, .3, page),
            ('Tooling holes, across', PANEL['tool'], 2, 2, page), ('Round marks, across', PANEL['mark'], 1, 1, page), ('Round marks, from the panel edge', PANEL['mark_at'], 3.85, 3.85, page), ('Different designs in the panel', 1, 1, 10, 'ordering instructions, 14')]


def cutters(b):
    """For each tab, the part that comes nearest to its row of holes: that is where the cutters go. Parts at the largest their makers allow, legs included. Not the ones you solder later."""
    out = []
    for t in panel.tabs():
        if t['board']: continue
        d = lambda r, h: 0 if inside(r, h) else min(board.pd(h, (r[i - 1], r[i])) for i in range(4))
        def inside(r, h): s = [(r[i][0] - r[i - 1][0]) * (h[1] - r[i - 1][1]) - (r[i][1] - r[i - 1][1]) * (h[0] - r[i - 1][0]) > 0 for i in range(4)]; return all(s) or not any(s)
        out.append((t['side'], *min((min(d(board.most(q), h) for h in t['holes']) - PANEL['bite'] / 2, q.GetReference()) for q in b.GetFootprints() if P[q.GetReference()]['height'] > 0 and q.GetReference() not in BY_HAND)))
    return out


def joints(refs): return sum(len({k for k, v in P[r]['pins'].items()}) for r in refs)


def price(parts):
    """What two panels cost, line by line: what, dollars, how sure. Fees from the PCBA price page, Standard column."""
    j = joints([r for p in parts for r in p['refs']]) * BOARDS; s = stock.read(); goods = 0
    for p in parts: k = s[p['mpn']]; goods += p['price'] * max(len(p['refs']) * BOARDS + int(k['spares they add']), int(k['least they charge']))
    read = 'read'; rows = [('Set-up, one side', 25.56, read), ('Stencil', 8.21, read), (f"Loading {len(parts)} kinds of part at 1.53", 1.53 * len(parts), read), (f'{j} solder joints at 0.0016', .0016 * j, read), (f'X-ray of U1 and U3, {2 * BOARDS} at 1.64', 1.64 * 2 * BOARDS, read), ('You confirm the placement', .45, read), ('Packing', .5, read), ('Two fixtures', 16.42, 'read, but their page does not say if every order needs them'), ('Handling fee', 14.93, 'read. By their wording it is only for orders that the Economic line could also build, and it cannot build this one. Counted here to be safe')]
    hand = sum(v[1] for v in HAND.values()) * BOARDS
    return dict(rows=rows, fees=sum(r[1] for r in rows), goods=goods, hand=hand, bare=45.0, joints=j, total=sum(r[1] for r in rows) + goods + hand + 45.0)


# ---------------------------------------------------------------- the sheet to print at full size
def sheet(b, path):
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    c = canvas.Canvas(str(path), pagesize=(210 * mm, 297 * mm), invariant=1, pageCompression=0); c.setTitle('Watch main board, print check'); INK, STEEL, RED, BLUE, GREEN, SOFT = (.1, .1, .1), (.45, .45, .45), (.8, .15, .1), (.1, .3, .75), (.05, .5, .3), (.75, .75, .75)
    fp = {r: b.FindFootprintByReference(r) for r in P}; body = {r: board.body(q) for r, q in fp.items()}; R = ribbon.report(); J = body['J1']; mouth, stop = R['mouth'], R['stop']; flat = R['cases'][0]['flat_from']
    poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly); o = poly.Outline(0); edge = [board.xy(o.CPoint(i)) for i in range(o.PointCount())]
    def text(x, y, t, size=8, ink=INK, how='left', font='Helvetica'): c.setFillColorRGB(*ink); c.setFont(font, size); (c.drawString if how == 'left' else c.drawCentredString if how == 'mid' else c.drawRightString)(x * mm, y * mm, t)
    def para(x, y, lines, size=9, gap=4.4):
        for i, t in enumerate(lines): text(x, y - i * gap, t, size)
    def ruler(x, y, up=False):
        c.setStrokeColorRGB(*INK); c.setLineWidth(.25)
        for i in range(51):
            h = 4 if i % 10 == 0 else 2.8 if i % 5 == 0 else 1.8
            (c.line((x - h) * mm, (y + i) * mm, x * mm, (y + i) * mm) if up else c.line((x + i) * mm, y * mm, (x + i) * mm, (y + h) * mm))
            if i % 10 == 0: text(x - 7.5 if up else x + i, y + i - 1 if up else y + 4.8, str(i), 6.5, INK, 'mid')
        c.line(x * mm, y * mm, (x if up else x + 50) * mm, (y + 50 if up else y) * mm)
    class View:
        def __init__(s, x, y, k, m): s.x, s.y, s.k, s.m = x, y, k, m                      # m = -1 looks from the back
        def at(s, p): return (s.x + s.m * p[0] * s.k) * mm, (s.y + p[1] * s.k) * mm
        def shape(s, pts, ink, w=.4, fill=None, dash=()):
            q = c.beginPath(); q.moveTo(*s.at(pts[0])); [q.lineTo(*s.at(p)) for p in pts[1:]]; q.close(); c.setStrokeColorRGB(*ink); c.setLineWidth(w); c.setDash(*([list(dash)] if dash else [[]]))
            if fill: c.setFillColorRGB(*fill)
            c.drawPath(q, stroke=1, fill=1 if fill else 0); c.setDash([])
        def ring(s, x, y, r, ink, w=.4, dash=()): X, Y = s.at((x, y)); c.setStrokeColorRGB(*ink); c.setLineWidth(w); c.setDash(*([list(dash)] if dash else [[]])); c.circle(X, Y, r * s.k * mm, stroke=1, fill=0); c.setDash([])
        def say(s, x, y, t, size=7, ink=INK): X, Y = s.at((x, y)); c.setFillColorRGB(*ink); c.setFont('Helvetica', size); c.drawCentredString(X, Y - size * .35, t)
        def draw(s, names):
            box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            p, l = POCKET['w'] / 2, POCKET['l'] / 2; s.shape(box(-p, -l, p, l), STEEL, .6); s.shape(edge, GREEN, .7)
            wide, slim = TAIL['wide'] / 2, TAIL['narrow'] / 2; s.shape([(-wide, -19.1), (wide, -19.1), (wide, -17.9), (slim, -17.2), (slim, stop), (-slim, stop), (-slim, -17.2), (-wide, -17.9)], RED, .5, (1, .93, .9)); s.shape(box(-slim, flat, slim, flat + .01), RED, .3, dash=(2, 1.5))
            for r in ('J1', 'BT1', 'BT2', 'M1', 'U7', 'U2', 'L1', 'U1'): s.shape(body[r], BLUE if r in ('J1', 'BT1', 'BT2', 'M1') else SOFT, .5)
            s.shape(box(-7, mouth, 7, mouth + .01), BLUE, .9); s.ring(CELL['x'], CELL['y'], CELL['r'], INK, .7); m = fp['M1']; x, y = board.xy(m.GetPosition()); s.shape(box(x - 1.2, y + 4, x + 1.2, y + 6.2), BLUE, .3, dash=(2, 1.5))
            for r in fp:
                if r.startswith('TP') and int(r[2:]) <= 6: s.ring(*board.xy(fp[r].GetPosition()), .5, GREEN, .4)
                if r in ('BT1', 'M1', 'J1'):
                    for q in fp[r].Pads():
                        if not q.IsOnLayer(pcbnew.B_Mask): continue
                        a = math.radians(q.GetOrientationDegrees()); (X, Y), w, h = board.xy(q.GetPosition()), q.GetSize().x / 2e6, q.GetSize().y / 2e6; s.shape([(X + u * math.cos(a) - v * math.sin(a), Y + u * math.sin(a) + v * math.cos(a)) for u, v in ((-w, -h), (w, -h), (w, h), (-w, h))], GREEN, .2)
            kx, ky = KNOB; s.shape([(kx - 1.5, ky), (kx + 1.5, ky)], RED, .4); s.shape([(kx, ky - 1.5), (kx, ky + 1.5)], RED, .4)
            if names:
                for (x, y), t in (((CELL['x'], 13), 'cell CR2450, + towards you'), ((CELL['x'], CELL['y']), 'BT2, flat spring, minus'), ((0, -8.2), 'J1, display socket'), ((0, -12), 'ribbon, last 6 mm stiff'), ((0, -15.7), 'ribbon hangs in a loop here'), ((x_(body['M1']), y_(body['M1'])), 'M1 motor'), ((x_(body['BT1']), y_(body['BT1'])), 'BT1 +'), ((x_(body['U7']), y_(body['U7'])), 'light'), ((x_(body['U1']), y_(body['U1'])), 'U1'), ((x_(body['L1']), y_(body['L1'])), 'L1'), ((kx, ky - .1), 'knob axis')): s.say(x, y, t, 6.5)
                for r in fp:
                    if r.startswith('TP') and int(r[2:]) <= 6: X, Y = board.xy(fp[r].GetPosition()); s.say(X, Y - 1.0, r, 5, GREEN)
                s.say(-5.75, -10.6, '1', 7, RED); s.say(5.75, -10.6, '24', 7, RED)
    x_, y_ = (lambda p: sum(v[0] for v in p) / len(p)), (lambda p: sum(v[1] for v in p) / len(p))
    def head(t, n): text(15, 283, t, 15, font='Helvetica-Bold'); text(195, 283, f'sheet {n} of 5', 8, STEEL, 'right'); text(15, 277.5, 'Print at 100 per cent, never "fit to page". Then measure the ruler: it must read 50 mm both ways.' if n < 4 else 'For reading, at any size. This sheet is not to scale.', 9, RED if n < 4 else STEEL)
    # 1 and 2: the board from both sides
    for n, m, t, lines in ((1, -1, 'The underside, as you see it with the back off', ['Lay these on the small drawing:', '- a real cell on the black circle. It may cover nothing but BT2 and the tips of BT1.', '- the real socket on J1, mouth towards 6 o\'clock (down). Its 24 legs and 2 end tabs must fall on the green boxes.', '- the real side spring on BT1, bulge towards the cell. Its tail must lie inside the green box.', '- the motor on M1. Its wires come out at the dashed box, on the side away from the board, and end at the two boxes beside it.']), (2, 1, 'The same board, seen through from the front', ['This one is mirrored. Use it with the display in your hand, picture towards you:', '- put the glass on the grey box of sheet 3 first and read the ribbon there.', '- 12 o\'clock is up on every sheet. Ribbon contact 1 is on your left here, and on your right on sheet 1.', '- the knob is at the lower right here, under the red cross.'])):
        head(t, n); v = View(62, 228, 1, m); v.draw(False); ruler(100, 204); ruler(100, 204, True); text(125, 200, 'full size, 1 : 1', 8, STEEL, 'mid'); para(15, 193, lines); big = View(105, 95, 4, m); big.draw(True); text(105, 12, 'four times full size, only for the names. Grey: steel pocket. Green: board and pads. Red: ribbon and knob axis. Blue: parts you fit or check by hand.', 8, STEEL, 'mid'); c.showPage()
    # 3: the display itself and the fold
    head('The display and its ribbon', 3); v = View(50, 238, 1, 1); w, l = 15.9, 18.66; top = l; v.shape([(-w, -l), (w, -l), (w, l), (-w, l)], INK, .5, (.95, .95, .95)); v.shape([(-13.5, l - 2.4 - 27), (13.5, l - 2.4 - 27), (13.5, l - 2.4), (-13.5, l - 2.4)], STEEL, .4)
    a, s = TAIL['wide'] / 2, TAIL['narrow'] / 2; L = TAIL['length']; v.shape([(-a, -l), (a, -l), (a, -l - 3.9), (s, -l - 4.9), (s, -l - L), (-s, -l - L), (-s, -l - 4.9), (-a, -l - 3.9)], RED, .5, (1, .93, .9))
    for i in range(24): v.shape([(-5.75 + .5 * i - .15, -l - L), (-5.75 + .5 * i + .15, -l - L), (-5.75 + .5 * i + .15, -l - L + 3.7), (-5.75 + .5 * i - .15, -l - L + 3.7)], RED, .15)
    v.shape([(-s, -l - L + 6), (s, -l - L + 6)], RED, .4, dash=(2, 1.5)); v.say(0, 3, 'picture 27 x 27', 7); v.say(-5.75, -l - L - 1.8, '1', 7, RED); v.say(5.75, -l - L - 1.8, '24', 7, RED); ruler(82, 212); ruler(82, 212, True)
    para(138, 258, ['Lay the real display here, picture', 'towards you, ribbon down.', '', '1  Glass 31.8 x 37.32, picture', '    2.4 from the top and the sides', '2  Ribbon end 14.3 from the glass', '    edge. 14.0 to 14.6 is allowed', '3  Ribbon end 12.5 wide, in the middle', '4  Bare contacts face you', '5  Contact 1 on the left'])
    text(15, 192, 'If any of the five differs, do not order the board. Send a photo of the display on this sheet with the ruler in view.', 10, RED, font='Helvetica-Bold')
    k = 9; ox, oy = 205, 92; at = lambda y, z: ((ox + y * k + 25) * mm, (oy + z * k + 30) * mm)      # side view, 9 : 1
    def poly_(pts, ink, w=.6, close=False, fill=None):
        q = c.beginPath(); q.moveTo(*at(*pts[0])); [q.lineTo(*at(*p)) for p in pts[1:]]; c.setStrokeColorRGB(*ink); c.setLineWidth(w); q.close() if close else None; c.setFillColorRGB(*fill) if fill else None; c.drawPath(q, stroke=1, fill=1 if fill else 0)
    box = lambda y0, z0, y1, z1, ink, fill: poly_([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], ink, .4, True, fill); note = lambda y, z, t, how='left', ink=INK: (lambda p: text(p[0] / mm, p[1] / mm, t, 7.5, ink, how))(at(y, z))
    box(-20.3, -5.2, TAIL['wall'], 3.0, STEEL, (.88, .88, .88)); box(-17.6, 0, -5.0, .8, GREEN, (.86, .94, .88)); box(TAIL['glass'][0], 1.3, -5.0, 1.8, INK, (.95, .95, .95)); box(-15.92, 1.8, -5.0, 2.3, INK, (.95, .95, .95)); box(mouth, -1.0, mouth + 2.9, 0, BLUE, (.9, .93, 1)); box(mouth + 2.9, -.9, mouth + 3.8, -.3, BLUE, (.9, .93, 1)); box(CELL['y'] - CELL['r'], -5.2, -5.0, -(HEIGHT - 5.61), INK, (.95, .95, .95))
    pts = R['cases'][0]['points']; poly_([p for p in pts if p[0] < stop - .01] + [(stop, R['z_socket'])], RED, 2.0); box(flat, -.55, stop, -.35, RED, (1, .8, .75))
    for q in R['cases'][1:]: poly_(q['points'], RED, .3)
    note(-20.2, 2.4, 'steel'); note(-10, .25, 'board'); note(-10, 1.4, 'display glass'); note(mouth + .3, -.95, 'socket'); note(-5.0, -3, 'cell', 'right'); note(-15.2, -2.6, f"ribbon: {-R['cases'][0]['lowest']:.1f} mm below the board at most, {R['spare']:.1f} mm longer than it must be", 'left', RED); note(-14.4, -1.5, 'stiff part', 'left', RED)
    text(15, 178, 'The fold, seen from the 3 o\'clock side, nine times full size. Thin lines: the shortest and the longest ribbon the maker allows.', 9); para(15, 62, ['The ribbon leaves the glass, turns down between glass and steel, turns under the board and goes 1.3 mm into the socket.', 'It must not be pulled tight: let it hang in this loop. The last 6 mm is stiff and must stay flat.', 'One strip of thin tape across the stiff part holds it to the board.', f"The tightest bend is {ribbon.R1} mm, set by the gap between glass and steel. Bend it once, gently, and do not work it back and forth."]); c.showPage()
    # 4: pin 1
    head('Which way each part must face', 4); v = View(105, 170, 4.6, -1); v.shape(edge, GREEN, .8)
    for r, q in fp.items():
        if P[r]['height'] <= 0: continue
        hot = r[0] in 'UQDJ' or r in ('BT1', 'M1'); v.shape(body[r], INK if hot else SOFT, .5 if hot else .3, (.96, .96, .9) if hot and r not in BY_HAND else None)
        if hot: v.say(x_(body[r]), y_(body[r]), r, 7)
        elif P[r]['size'][0] >= 1.6: v.say(x_(body[r]), y_(body[r]), r, 4.5, STEEL)
        if r[0] in 'UQDJ':
            for w in q.Pads():
                if w.GetNumber() and w.GetNumber() != '33':
                    bb = w.GetBoundingBox(); (x0, y1), (x1, y0) = board.xy(bb.GetOrigin()), board.xy(bb.GetEnd()); one = w.GetNumber() == '1'; v.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], RED if one else STEEL, .3, (.9, .1, .1) if one else None)
    text(105, 268, 'The bottom side of one board, 12 o\'clock up. Red is pin 1; on a diode it is the end with the stripe.', 9, STEEL, 'mid')
    para(15, 70, ['Compare this with the parts placement file that JLCPCB sends you after you order, on both boards of the panel.', 'The picture on the order page may show parts turned, and does not count. They go by the marks printed on the board.', 'U1: dot at the red corner. U2, U5, U6: six legs, pin 1 as shown. U3: 12 pads, the dot is tiny, so zoom in. U4: ten legs.', 'J1: the mouth looks to 6 o\'clock, down in this picture. Its legs are on the cell side.', 'D1, D2, D3: the stripe sits on the red pad. Q1, Q2, Q3: one leg alone on its side.', 'BT1 and M1 are yours to solder. They must not appear.', 'The second board of the panel has the same parts with 200 added: U1 there is U201.']); c.showPage()
    # 5: the map
    head('Map of every pad and part', 5); v = View(105, 178, 4.6, -1); v.shape(edge, GREEN, .8); seek = ('C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'R2', 'R3', 'R4', 'U5', 'Y1')
    text(105, 268, 'The underside, 12 o\'clock up. Green: test pads. Yellow: parts that bringup.md may send you to.', 9, STEEL, 'mid'); v.ring(CELL['x'], CELL['y'], CELL['r'], SOFT, .4, (2, 2))
    for r, q in sorted(fp.items(), key=lambda t: t[0].startswith('TP')):
        X, Y = v.at((x_(body[r]), y_(body[r])))
        if r.startswith('TP'): x, y = board.xy(q.GetPosition()); c.setFillColorRGB(.8, .95, .85); c.setStrokeColorRGB(*GREEN); c.setLineWidth(.7); X, Y = v.at((x, y)); c.circle(X, Y, 2.35 * mm, stroke=1, fill=1); c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold', 5.2); c.drawCentredString(X, Y - 1.8, r); continue
        v.shape(body[r], INK if r in seek else STEEL, .6 if r in seek else .3, (1, .92, .45) if r in seek else (.97, .97, .97)); w, l = (max(p[i] for p in body[r]) - min(p[i] for p in body[r]) for i in (0, 1)); size = 5 if min(w, l) < .7 else 6 if min(w, l) < 1.5 else 8
        c.saveState(); c.translate(X, Y); c.rotate(90 if l > w * 1.2 and r not in ('BT1', 'M1') else 0); c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold' if r in seek else 'Helvetica', size); c.drawCentredString(0, -size * .35, r); c.restoreState()
    use = {'VBAT': 'plus, from the supply or cell', 'GND': 'minus', 'SWDIO': 'program', 'SWCLK': 'program', 'NRST': 'reset', 'TX': 'text out of the watch', 'RX': 'text into the watch', 'PIEZO': 'spare: sounder', 'SPARE1': 'spare', 'RADIO_ON': 'spare: radio', 'RADIO_IRQ': 'spare: radio', 'VEPD': 'display supply', 'SCL': 'sensor bus', 'SDA': 'sensor bus'}
    for i in range(14): r = f'TP{i + 1}'; text(15 + 65 * (i // 5), 80 - 5 * (i % 5), f"{r}  {P[r]['value']}: {use[P[r]['value']]}", 8.5)
    para(15, 52, ['TP1 to TP6 stay in reach with the cell in. TP7 to TP14 lie under it, inside the dashed ring, and carry their names on the board.', 'TP1 to TP6 have no room for a name beside them, so find them here.', 'TP12 stays charged for minutes after the display supply was on.', 'Empty it into TP2 through 1 kohm before you touch the display\'s ribbon.'], 9); c.showPage(); c.save()


# ---------------------------------------------------------------- the page to read before ordering
HAND = {'M1': ('Vybronics VG0832013D motor', 3.62, 'digikey.com 9974290, seen 2026-12-28 in a search extract. LCSC C17335304 has none'), 'BT1': ('Keystone 110 side spring', .27, 'digikey.com 4499205, same day. LCSC C238075 had 10')}




def fabrication(b, parts, path):
    rows, m = margins(b); e = price(parts); swapped = [p for p in parts if p['swapped']]; dear = max(parts, key=lambda p: p['price']); s = stock.read(); day = s['BMA400']['seen']; W, H = PANEL['size']; areas, near = edges(b); q, u, r = spacing(b); bma = s['BMA400']
    slow = [f"{', '.join(p['refs'])} {p['name']}" for p in parts if s[p['mpn']]['assembly line'] == 'Standard Only']; n = lambda v: f'{v:.3g}'; one = {p['refs'][0]: p for p in parts}['U1']
    t = [f"""# Ordering the circuit boards from JLCPCB

You order **five panels and have two of them fitted with parts**. A panel is a frame with two boards in it. That makes **four working boards**, and six bare ones left over. Two fitted panels is the fewest they accept.

**No board from these files has ever been made.** Stock and prices are from {day}.

## Before you order

1. Print `print_check.pdf` at 100 per cent. Lay a real display, cell, socket, spring and motor on it. Sheet 3 matters most.
2. Have the desk watch working first.
3. On the order page, look at the stock of the two scarce parts: U1 ({one['code']}, {one['stock']} left on {day}) and U3 (C437655, {bma['stock']} left). If U1 has run out, its twin is C22445363, STM32U073KCU6, or have them order either one through "Global Sourcing". Any other part that is short: stop, and ask.

## Files to upload, all in this folder

| Where they ask | File |
|---|---|
| Gerber file | `gerbers.zip`: the whole panel, drill holes included |
| BOM | `bom_jlc.csv` |
| CPL | `cpl_jlc.csv` |

The second board's parts have 200 added to their numbers: C1 there is C201. Their rules want every name once.

## What to click

I could not open the order page itself, so its words may differ a little.

| Setting | Choose |
|---|---|
| Material, layers | FR-4, **4** |
| Size | **{W:g} x {H:g} mm**. That is the panel |
| Quantity | **5** |
| Different designs | 1 |
| Delivery format | **Panel by Customer**, 2 columns, 1 row, no V-cut. Not "Panel by JLCPCB" |
| **Thickness** | **{THICK} mm** |
| Colour | Green |
| Surface finish | ENIG (gold) |
| Copper | 1 oz outside, 0.5 oz inside |
| Smallest via | 0.2 mm hole, 0.45 mm across |
| Via covering | Tented |
| Outline tolerance | Precision, 0.1 mm, if they offer it for this size. The steel is only 0.3 from the board at 6 o'clock |
| Mark on the board | Order number at a specified place. The panel has JLCJLCJLCJLC on its frame for it |
| Assembly | On. Type **Standard**. Side **bottom**. Quantity **2** |
| Edge rails, fiducials, tooling holes | Ours: "added by customer" |
| Remark | "The top side has no parts. Please support the whole panel from below when printing paste." Each board hangs by two tabs, so one corner is free |
| Confirm parts placement | **Yes, and do not confirm automatically**. Otherwise it goes ahead by itself after 72 hours |
| How to pay | "Review Before Payment" if they offer it: they check the files and fix the price first |

It has to be Standard: {' and '.join(slow)} cannot go through their Economic line ("Standard Only" on its part page).

## After you order: check the placement

They e-mail you when the **parts placement file** is ready. That file is what gets built. The picture on the order page is not, and may show parts turned. They go by the marks printed on the board, which are right. Open the bottom side next to sheet 4 of `print_check.pdf` and look at **both boards**.

| Part | Must be |
|---|---|"""]
    fp = {q.GetReference(): q for q in b.GetFootprints()}; mid = lambda r: [sum(v[i] for v in board.body(fp[r])) / 4 for i in (0, 1)]
    def side(r):
        x, y = board.xy(next(q for q in fp[r].Pads() if q.GetNumber() == '1').GetPosition()); X, Y = mid(r); dx, dy = -(x - X), y - Y; v = 'top' if dy > .3 else 'bottom' if dy < -.3 else ''; k = 'right' if dx > .3 else 'left' if dx < -.3 else ''; return ' '.join(z for z in (v, k) if z)
    name = {p['refs'][0]: p['name'] for p in parts}; name['U6'] = name['U5']
    for k in ('U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7'): t += [f"| {k} {name[k]} | Pin 1 at the {side(k)}, 12 o'clock up |"]
    t += ["| J1 display socket | Mouth towards 6 o'clock, down. The row of 24 legs on the upper side |"] + [f'| {k} diode | Stripe at the {side(k)} |' for k in ('D1', 'D2', 'D3')] + [f'| {k} transistor | Leg 1 at the {side(k)} |' for k in ('Q1', 'Q2', 'Q3')]
    t += ['| BT2 flat spring | Its long way from left to right |', '| Everything else | Either way round is right |', '| BT1, M1, BT201, M201 and the round pads | Not there. BT1 and M1 are yours to solder |', '', 'Left and right are as you see the underside. If one is wrong, answer "No, modification needed", name the part and say how it must face.', '', f"""## When the panels arrive

Two tabs hold each board: **one at 12 o'clock, and one at the lower right as you see the underside**, where the motor will sit. Support the board and cut each tab with **flush cutters**, along its row of small holes. Never bend or snap them: a bent board cracks the small capacitors. No part is within {min(c[1] for c in cutters(b)):.1f} mm of a row of holes, so the cutters have room; the nearest is {min(cutters(b), key=lambda c: c[1])[2]}. Cut before you solder the motor on. Then trim the stubs. The holes lie {PANEL['inset']} mm inside the board's edge, so what is left stays inside the outline. No tab is at the 6 o'clock edge or the ribbon notch. If a stub still sticks out, file it along the edge, not across. Wear a dust mask: the dust is glass.

## What it costs

| Item | US dollars | How sure |
|---|---|---|"""]
    t += [f'| {a} | {v:.2f} | {k.capitalize() if k == "read" else k[0].upper() + k[1:]} |' for a, v, k in e['rows']]
    t += [f"| **Fees together** | **{e['fees']:.2f}** | [Their fee table](https://jlcpcb.com/help/article/pcb-assembly-price), Standard column, {READ} |", f"| Parts they fit, for four boards | {e['goods']:.2f} | Read: their stock list, {day}, with the spares they add |", f"| Motor and side spring, four of each | {e['hand']:.2f} | Seen in a search extract from DigiKey, not on the page itself |", f"| Five bare panels, four layers, gold | {e['bare']:.0f} | **A guess, 30 to 60.** Their price page does not open here |", f"| **Four boards** | **about {e['total']:.0f}** | Before post, duty, displays and cells |", '',
          f"**{dear['mpn']} is the dear one:** {dear['price']:.2f} each, {dear['price'] * BOARDS:.0f} of the sum. DigiKey had it at about 2.20. Their \"Global Sourcing\" can order it from there before you place this order: compare.", '']
    if swapped: t += [f"**Stand-in:** {', '.join(p['refs'])} is {p['name']} ({p['code']}) because LCSC had only {s[p['mpn']]['stock']} of {p['mpn']}. {SWAP[p['mpn']][1].split('. ', 1)[-1]}. The program runs on both." for p in swapped] + ['']
    t += ['## You solder these yourself', '', '| Part | Why | Buy |', '|---|---|---|'] + [f'| {r} {HAND[r][0]} | {BY_HAND[r].capitalize()} | {HAND[r][2]} |' for r in BY_HAND]
    t += ['', '## The panel against their rules', '', f'Lengths in mm. The panel is ours, not theirs, so nothing is left to a default. Nothing on their pages forbids it.', '', '| What | Ours | Their rule | Where |', '|---|---|---|---|'] + [f"| {a} | {n(o)} | {n(lo) if lo == hi else f'{n(lo)} to {n(hi)}' if hi < 99 else f'{n(lo)} or more'} | {w} |" for a, o, lo, hi, w in panel_rules()]
    t += ['', 'No V-cut anywhere. Pages: [limits](https://jlcpcb.com/capabilities/pcb-capabilities), [assembly](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), [ordering](https://jlcpcb.com/help/article/instructions-for-ordering), all read ' + READ + '.', '', '## The board against their limits', '', '| What | This board | Their limit | Margin | Note |', '|---|---|---|---|---|'] + [f'| {a} | {n(v)} | {n(l)} | {v - l:+.2f} | {k} |' for a, v, l, k in rows]
    t += ['', f"The motion sensor's pads and the lettering sit on the limit, not under it. {m['vias']} vias a board. They advise 1.0 round chips with hidden joints, for easy repair; {r} is {q:.2f} from {u}. That is advice, not a limit.", '', f'Copper areas stop {areas:.2f} from the edge on every layer, and 1.0 or more at the tabs. These tracks, pads and vias are nearer than {PLANE_EDGE}: ' + '; '.join(f'{w} ({v}) {d:.2f}' for d, w, v in near) + '.']
    path.write_text('\n'.join(t) + '\n')
