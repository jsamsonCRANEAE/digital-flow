"""Makes the order folder: what JLCPCB asks for, a sheet to print at full size, and FABRICATION.md. Called by build.py.
Limits and fees were read from JLCPCB's own pages on the day in READ."""
import csv, math, re, zipfile
import pcbnew
import board, lib, ribbon, stock
from parts import P, LCSC, SWAP, BY_HAND, CELL, HEIGHT, KNOB, POCKET, RIBBON, SOCKET, TAIL, THICK

ORDER, READ, BOARDS = lib.HERE / 'order', '2026-12-28', 5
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


def files(b, gerbers):
    ORDER.mkdir(exist_ok=True); parts = factory(); fitted = {r for p in parts for r in p['refs']}
    with zipfile.ZipFile(ORDER / 'gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(gerbers.iterdir()):
            if f.suffix != '.gbrjob': z.writestr(zipfile.ZipInfo(f.name, (2026, 1, 1, 0, 0, 0)), f.read_bytes())
    with open(ORDER / 'bom_jlc.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for p in parts: w.writerow([p['name'] if p['swapped'] or P[p['refs'][0]]['value'] in p['name'] else f"{P[p['refs'][0]]['value']} {p['name']}", ','.join(p['refs']), P[p['refs'][0]]['fp'].split(':')[1], p['code']])
    with open(ORDER / 'cpl_jlc.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for q in sorted(b.GetFootprints(), key=lambda q: list(P).index(q.GetReference())):
            r = q.GetReference()
            if r not in fitted: continue
            bx = [v.GetBoundingBox() for v in q.Pads() if v.GetNumber()]; x = (min(v.GetLeft() for v in bx) + max(v.GetRight() for v in bx)) / 2e6; y = (min(v.GetTop() for v in bx) + max(v.GetBottom() for v in bx)) / 2e6
            w.writerow([r, f'{x:.4f}', f'{-y:.4f}', 'Bottom', f'{rotation(q):.0f}'])
    return parts


def rotation(q):
    """Seen from the underside, counter-clockwise, from JLCPCB's own drawing of the package."""
    name = P[q.GetReference()]['fp'].split(':')[1]; add = next((v for k, v in TURN.items() if name.startswith(k)), 0); return (180 - q.GetOrientationDegrees() + add) % 360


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


def margins(b):
    m, R = measure(b), board.RULES; hole = (m['via'] - m['drill']) / 2
    rows = [('Track width', m['track'], .09, 'multilayer, 1 oz'), ('Gap between tracks', R['clearance'], .09, 'multilayer, 1 oz'), ('Via hole', m['drill'], .15, 'they prefer 0.2 or more, and so do we'), ('Via size', m['via'], .25, '0.2 holes in a via under 0.45 cost extra; ours are 0.45'), ('Ring of copper round a via hole', hole, .05, 'their via row: 0.1 more than the hole across, 0.15 preferred'), ('Via hole to track', hole + R['clearance'], .2, ''),
            ('Via hole to copper on inner layers', hole + .15, .2, ''), ('Hole to hole', m['holes'], .2, ''), ('Pads of different nets', m['pads'], .15, ''), ('Smallest pad side', m['pad'], .25, 'the motion sensor'), ('Solder mask bar between pads', m['pads'], .10, 'green'), ('Copper to board edge', R['edge'], .2, 'routed edge'), ('Line width of lettering', .15, .15, ''), ('Board thickness', THICK, .4, '')]
    return rows, m


def joints(refs): return sum(len({k for k, v in P[r]['pins'].items()}) for r in refs)


def price(parts, rate=lambda p: p['price']):
    """Both kinds of assembly for five boards, without the bare boards, post or tax. Fees from the PCBA price page."""
    n = BOARDS; j = joints([r for p in parts for r in p['refs']]) * n; goods = sum(rate(p) * len(p['refs']) for p in parts) * n; ext = sum(p['kind'] == 'extended' for p in parts); xray = 2 * n * 1.64 if 2 * n <= 10 else 2 * n * .82
    return dict(joints=j, goods=goods, extended=ext, kinds=len(parts), xray=xray, economic=8.18 + 1.53 + 3.07 * ext + .0016 * j + xray + .45, standard=25.56 + 8.21 + 1.53 * len(parts) + .0016 * j + xray + .45 + .5 + 16.42)


# ---------------------------------------------------------------- the sheet to print at full size
def sheet(b, path):
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    c = canvas.Canvas(str(path), pagesize=(210 * mm, 297 * mm), invariant=1); c.setTitle('Watch main board, print check'); INK, STEEL, RED, BLUE, GREEN, SOFT = (.1, .1, .1), (.45, .45, .45), (.8, .15, .1), (.1, .3, .75), (.05, .5, .3), (.75, .75, .75)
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
    def head(t, n): text(15, 283, t, 15, font='Helvetica-Bold'); text(195, 283, f'sheet {n} of 4', 8, STEEL, 'right'); text(15, 277.5, 'Print at 100 per cent, never "fit to page". Then measure the ruler: it must read 50 mm both ways.', 9, RED)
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
    head('Where pin 1 must be in JLCPCB\'s preview', 4); v = View(105, 170, 4.6, -1); v.shape(edge, GREEN, .8)
    for r, q in fp.items():
        if P[r]['height'] <= 0: continue
        hot = r[0] in 'UQDJ' or r in ('BT1', 'M1'); v.shape(body[r], INK if hot else SOFT, .5 if hot else .3, (.96, .96, .9) if hot and r not in BY_HAND else None)
        if hot: v.say(x_(body[r]), y_(body[r]), r, 7)
        elif P[r]['size'][0] >= 1.6: v.say(x_(body[r]), y_(body[r]), r, 4.5, STEEL)
        if r[0] in 'UQDJ':
            for w in q.Pads():
                if w.GetNumber() and w.GetNumber() != '33':
                    bb = w.GetBoundingBox(); (x0, y1), (x1, y0) = board.xy(bb.GetOrigin()), board.xy(bb.GetEnd()); one = w.GetNumber() == '1'; v.shape([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], RED if one else STEEL, .3, (.9, .1, .1) if one else None)
    text(105, 268, 'The bottom side, as their preview shows it. Red is pin 1; on a diode it is the end with the stripe. Not to scale.', 9, STEEL, 'mid')
    para(15, 70, ['Compare part by part. If a part is turned in their preview, click it and turn it there until its dot matches the red pad here.', 'U1: dot at the red corner. U2, U5, U6: six legs, pin 1 as shown. U3: 12 pads, the dot is tiny, so zoom in. U4: ten legs.', 'J1: the mouth looks to 6 o\'clock, down in this picture. Its legs are on the cell side.', 'D1, D2, D3: the stripe sits on the red pad. Q1, Q2, Q3: one leg alone on its side.', 'BT1 and M1 are yours to solder. They must not appear in the preview.', 'Tick "Confirm parts placement" when you order, and send them this sheet if they ask.']); c.showPage(); c.save()


# ---------------------------------------------------------------- the page to read before ordering
HAND = {'M1': ('Vybronics VG0832013D motor', 3.62, 'digikey.com 9974290, seen 2026-12-28 in a search extract. LCSC C17335304 has none'), 'BT1': ('Keystone 110 side spring', .27, 'digikey.com 4499205, same day. LCSC C238075 had 10')}


def fabrication(b, parts, path):
    rows, m = margins(b); e = price(parts); hand = sum(v[1] for v in HAND.values()) * BOARDS; swapped = [p for p in parts if p['swapped']]; dear = max(parts, key=lambda p: p['price'])
    w, h = (max(c[i] for c in board.corners()) - min(c[i] for c in board.corners()) for i in (0, 1)); t = [f'''# Ordering five boards from JLCPCB

Made by `build.py` on the numbers in `stock.csv` ({stock.read()['BMA400']['seen']}). **No board from these files has ever been made.** Do the paper check first, every time.

## Before you order

1. Print `print_check.pdf` at 100 per cent. Lay a real display, cell, socket, spring and motor on it. Sheet 3 is the one that matters most.
2. Run `python3 stock.py` and then `python3 build.py`. That refreshes stock and prices, and swaps in the stand-in for anything that has run out.

## Upload

| Where they ask | File |
|---|---|
| Gerber file | `gerbers.zip`, drill file inside |
| BOM | `bom_jlc.csv` |
| CPL, or pick and place | `cpl_jlc.csv` |

## What to click

| Setting | Choose |
|---|---|
| Material, layers | FR-4, **4** |
| Size | Filled in for you: {w:.0f} x {h:.2f} mm |
| Different designs, delivery | 1, single board. For Standard assembly let them add the panel and rails |
| Quantity | 5 |
| **Thickness** | **0.8 mm**. The case is drawn for it. See "Two ways" below |
| Colour | Green |
| Surface finish | ENIG with Standard assembly. Lead-free HASL with Economic: it is all they offer there |
| Copper | 1 oz outside, 0.5 oz inside |
| Smallest via | 0.2 mm hole, 0.45 mm via |
| Via covering | Tented |
| Mark on board | Remove, or "specify a place" |
| Assembly | On. **Side: bottom** |
| Confirm parts placement | **Yes** ($0.45). They wait for your answer before soldering |

## Two ways to have it assembled

Their [assembly page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) lists which boards the cheap line takes. I read it as: four layers only at 1.0 mm or more, green, HASL. The layer column did not load here, so the order page has the last word.

| | Standard, 0.8 mm | Economic, 1.0 mm |
|---|---|---|
| Fits the case as drawn | Yes | Only if the case gives up 0.2 mm: the cell's gap to the board goes from 0.73 to 0.53. The flat spring is 1.04 free, so it still works |
| Smallest piece | 70 x 70 with rails, so a panel of four boards. They can make it | One board |
| Fewest you can have fitted | 2 panels | 2 boards |
| Assembly fees for five | ${e['standard']:.0f} | ${e['economic']:.0f} |

Both use the same files. **I would take the Economic way** for the first boards, and have only two of the five fitted: the first one always teaches something. The case must be told first. A 1.0 board also puts the knob sensor 0.2 further from its magnet, about a tenth less field.

## Limits and margins

Their limits, read on {READ} from [their page](https://jlcpcb.com/capabilities/pcb-capabilities). Lengths in mm.

| What | This board | Their limit | Margin | Note |
|---|---|---|---|---|''']
    t += [f'| {n} | {a:.3g} | {l:.3g} | {a - l:+.2f} | {k} |' for n, a, l, k in rows]
    t += [f'''
The motion sensor's pads and the lettering sit on the limit, not under it. Everything else has room. {m['vias']} vias.

## Price for five

| Item | US dollars | From |
|---|---|---|
| Assembly fees, Standard (Economic) | {e['standard']:.2f} ({e['economic']:.2f}) | [Their fee table](https://jlcpcb.com/help/article/pcb-assembly-price), read {READ}: set-up, stencil, {e['kinds']} kinds of part of which {e['extended']} "extended", {e['joints']} joints, X-ray of U1 and U3, placement check. Standard also has fixtures and packing |
| Parts they fit | {e['goods']:.2f} | LCSC prices in `stock.csv` |
| Parts you solder: motor, side spring | {hand:.2f} | DigiKey |
| Bare boards | about 8, and about 18 more for ENIG | **Not read by me.** Their quote page is blocked here; figures quoted by another site |
| **Together** | **about {e['standard'] + e['goods'] + hand + 26:.0f}** (about {e['economic'] + e['goods'] + hand + 8:.0f} the Economic way) | before post, duty, displays and cells |

**{dear['mpn']} is the dear one:** ${dear['price']:.2f} each here, ${dear['price'] * BOARDS:.0f} of the sum above. DigiKey listed it at about $2.20. Their "Global Sourcing" can order it from DigiKey or Mouser for you before you place the assembly order: compare.
''']
    if swapped: t += ['**Stand-ins in this order**, because LCSC had too few:'] + [f"- {', '.join(p['refs'])}: {p['name']} ({p['code']}, {p['stock']} in stock) instead of {p['mpn']}. {SWAP[p['mpn']][1].split('. ', 1)[-1]}." for p in swapped] + ['']
    t += ['## Not fitted by the factory', '', '| Part | Why | Buy |', '|---|---|---|'] + [f'| {r} {HAND[r][0]} | {BY_HAND[r].capitalize()} | {HAND[r][2]} |' for r in BY_HAND] + ['', 'TP1 to TP14 are bare pads. If the site lists them, choose "do not place".', '''
## Check in their preview

Open the bottom side and hold sheet 4 of `print_check.pdf` next to it. **The turn of each part in `cpl_jlc.csv` is my best guess.** Their own drawings of the parts could not be opened from here. A wrong turn is easy to see and to correct there, and ruins the board if missed.

| Part | Must be |
|---|---|''']
    fp = {q.GetReference(): q for q in b.GetFootprints()}; body = lambda r: [sum(v[i] for v in board.body(fp[r])) / 4 for i in (0, 1)]
    def side(r):
        x, y = board.xy(next(q for q in fp[r].Pads() if q.GetNumber() == '1').GetPosition()); X, Y = body(r); dx, dy = -(x - X), y - Y; v = 'top' if dy > .3 else 'bottom' if dy < -.3 else ''; k = 'right' if dx > .3 else 'left' if dx < -.3 else ''; return ' '.join(z for z in (v, k) if z)
    for r in ('U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7'): t += [f"| {r} {P[r]['mpn']} | Pin 1 at the {side(r)}, board upright, 12 o'clock up |"]
    t += ["| J1 socket | Mouth towards 6 o'clock, down. The row of 24 legs on the upper side |"] + [f'| {r} diode | Stripe at the {side(r)} |' for r in ('D1', 'D2', 'D3')] + [f'| {r} transistor | Leg 1 at the {side(r)} |' for r in ('Q1', 'Q2', 'Q3')]
    t += ['| BT2 flat spring | Its long way from left to right |', '| Everything else | Either way round is right |', '', '"Left" and "right" are as you see the underside.']
    path.write_text('\n'.join(t) + '\n')
