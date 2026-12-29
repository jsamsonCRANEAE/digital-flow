"""Makes watch.kicad_pcb from parts.py, placement.csv and the stored tracks in routes.json.
python3 board.py          place the parts and lay the stored tracks
python3 board.py route    place the parts, then find new tracks with route.cpp (needs g++, takes a few minutes)
KiCad x = 100 + x and y = 100 - y. F.Cu faces the display. Every part is on B.Cu, facing the clear back."""
import csv, json, math, os, subprocess, sys
import pcbnew
import boxes, lib
from parts import P, NETS, OX, OY, THICK, BODY_OFF, BOARD, MOST, TABS, PLANE_EDGE

HERE = lib.HERE
PCB, ROUTES = HERE / 'watch.kicad_pcb', HERE / 'routes.json'
LAYERS = 4                         # with two layers, 8 nets still crossed after 70 rounds
mm = pcbnew.FromMM
xy = lambda v: (v.x / 1e6 - OX, OY - v.y / 1e6)
at = lambda x, y: pcbnew.VECTOR2I(mm(round(OX + x, 4)), mm(round(OY - y, 4)))
WIDE = {'VBAT': .3, 'VEPD': .3, 'VBUZZ': .3, 'GND': .25, 'SW': .3, 'FLY': .25, 'VGH': .2, 'VGL': .2, 'RESE': .25, 'MOTOR_P': .2, 'MOTOR_N': .2}
RULES = dict(clearance=.127, track=.15, via=.45, drill=.2, edge=.25)


def places(): return {r['ref']: (float(r['x']), float(r['y']), float(r['turn'])) for r in csv.DictReader(open(HERE / 'placement.csv'))}


def project(name='watch'):
    cls = [dict(name='Default', clearance=RULES['clearance'], track_width=RULES['track'], via_diameter=RULES['via'], via_drill=RULES['drill'], bus_width=12, diff_pair_gap=.25, diff_pair_via_gap=.25, diff_pair_width=.2, line_style=0, microvia_diameter=.3, microvia_drill=.1, pcb_color='rgba(0, 0, 0, 0.000)', schematic_color='rgba(0, 0, 0, 0.000)', wire_width=6)]
    pat = []
    for w in sorted(set(WIDE.values())): cls.append({**cls[0], 'name': f'W{int(w * 100)}', 'track_width': w})
    for n, w in WIDE.items(): pat.append(dict(netclass=f'W{int(w * 100)}', pattern=n))
    r = dict(min_clearance=RULES['clearance'], min_track_width=.127, min_via_diameter=RULES['via'], min_through_hole_diameter=RULES['drill'], min_via_annular_width=.125, min_copper_edge_clearance=RULES['edge'], min_hole_clearance=.2, min_hole_to_hole=.25, min_silk_clearance=0.0, solder_mask_clearance=0.0, solder_mask_min_width=0.0, min_resolved_spokes=1, min_text_height=.6, min_text_thickness=.08)
    off = {k: 'ignore' for k in ('courtyards_overlap', 'silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'lib_footprint_issues', 'lib_footprint_mismatch', 'footprint_type_mismatch', 'text_height', 'text_thickness')}
    (HERE / f'{name}.kicad_pro').write_text(json.dumps(dict(board=dict(design_settings=dict(rules=r, rule_severities=off)), net_settings=dict(classes=cls, meta=dict(version=3), net_colors=None, netclass_assignments=None, netclass_patterns=pat), meta=dict(filename=f'{name}.kicad_pro', version=1), schematic=dict(), sheets=[], text_variables=dict()), indent=1) + '\n')


def corners():
    """The board's outline: each corner and its radius, going round."""
    o = BOARD; n, y, r = o['notch_x'], o['notch_y'], o['r']
    return [(o['left'], o['top'], r), (o['right'], o['top'], r), (o['right'], o['bottom'], r), (n, o['bottom'], r), (n, y, .5), (-n, y, .5), (-n, o['bottom'], r), (o['left'], o['bottom'], r)]


def outline(b):
    def add(s): s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(.05)); b.Add(s)
    c = corners(); n = len(c); u = lambda p, q: ((q[0] - p[0]) / math.dist(p[:2], q[:2]), (q[1] - p[1]) / math.dist(p[:2], q[:2])); ends = []
    for i, (x, y, r) in enumerate(c):
        a, z = u(c[i], c[i - 1]), u(c[i], c[(i + 1) % n]); p, q = (x + a[0] * r, y + a[1] * r), (x + z[0] * r, y + z[1] * r); m = (x + (a[0] + z[0]) * r * (1 - math.sqrt(.5)), y + (a[1] + z[1]) * r * (1 - math.sqrt(.5))); ends.append((p, q))
        s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetArcGeometry(at(*p), at(*m), at(*q)); add(s)
    for i in range(n): s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetStart(at(*ends[i][1])); s.SetEnd(at(*ends[(i + 1) % n][0])); add(s)


def outline_poly(b): p = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(p); return p


def tab_box(side, mid, wide, r, out, deep):
    """The strip of edge a tab uses, reaching out from the edge and deep into the board: x0, y0, x1, y1. The tab is wider at the board than at its narrowest, by the rounding of the slot ends."""
    h = wide / 2 + r; o = BOARD; return {'top': (mid - h, o['top'] - deep, mid + h, o['top'] + out), 'left': (o['left'] - out, mid - h, o['left'] + deep, mid + h), 'right': (o['right'] - deep, mid - h, o['right'] + out, mid + h)}[side]


def poly_box(x0, y0, x1, y1):
    p = pcbnew.SHAPE_POLY_SET(); p.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): p.Append(at(x, y))
    return p


def zone(b, net, layer, prio=0):
    """A copper area over the whole board, well back from the edge and further back where a tab is broken off."""
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); p = outline_poly(b); p.Inflate(-mm(PLANE_EDGE + .01), 32)
    for t in TABS: p.BooleanSubtract(poly_box(*tab_box(*t, 1, 1.0)), pcbnew.SHAPE_POLY_SET.PM_FAST)
    o = z.Outline(); o.NewOutline(); q = p.Outline(0)
    for i in range(q.PointCount()): o.Append(q.CPoint(i))
    z.SetLocalClearance(mm(.15)); z.SetMinThickness(mm(.15)); z.SetThermalReliefGap(mm(.18)); z.SetThermalReliefSpokeWidth(mm(.2)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetAssignedPriority(prio); z.SetZoneName(f'{net} {b.GetLayerName(layer)}'); b.Add(z); return z


def place():
    project(); b = pcbnew.BOARD(); b.SetCopperLayerCount(LAYERS); b.GetDesignSettings().SetBoardThickness(mm(THICK)); b.SetFileName(str(PCB)); outline(b); nets = {}
    for i, n in enumerate(sorted(NETS), 1): nets[n] = pcbnew.NETINFO_ITEM(b, n, i); b.Add(nets[n])
    pos = places()
    for ref, p in P.items():
        d, name = lib.fp_path(p['fp']); f = pcbnew.FootprintLoad(d, name); x, y, turn = pos[ref]; b.Add(f); f.SetReference(ref); f.SetValue(p['value']); f.SetFPID(pcbnew.LIB_ID(*p['fp'].split(':')))
        f.SetPosition(at(x, y)); f.Flip(at(x, y), True); f.SetOrientationDegrees(turn); f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(.6), mm(.6))); f.Reference().SetTextThickness(mm(.1)); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        f.SetAttributes(f.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM if ref.startswith('TP') else f.GetAttributes())
        while f.Models().size(): f.Models().pop_back()
        if p['height'] > 0: m = pcbnew.FP_3DMODEL(); m.m_Filename = '${KIPRJMOD}/out/boxes/' + boxes.file(ref); f.Models().push_back(m)
        for q in f.Pads():
            net = p['pins'].get(q.GetNumber())
            if net: q.SetNet(nets[net])
    return b


def spin(f, u, v):
    """A point given in the footprint's own x and y, in contract coordinates. True for parts on the underside."""
    x, y = xy(f.GetPosition()); a = math.radians(f.GetOrientationDegrees()); return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)


def most(f):
    """The corners of the largest a part may be, legs included."""
    r = f.GetReference(); w, l = next(v for k, v in MOST.items() if P[r]['fp'].split(':')[1].startswith(k)); dx, dy = BODY_OFF.get(r, (0, 0)); return [spin(f, dx + u, dy + v) for u, v in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))]


def body(f):
    """The corners of a part's own body, from its size in parts.py. The motor is round."""
    r = f.GetReference(); (w, l), (dx, dy) = P[r]['size'], BODY_OFF.get(r, (0, 0))
    return [spin(f, dx + u, dy + v) for u, v in ([(w / 2 * math.cos(a * math.pi / 12), w / 2 * math.sin(a * math.pi / 12)) for a in range(24)] if r == 'M1' else [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)])]


def pads(b):
    """Every pad as a plain box in contract coordinates: ref, pin, net, x0, y0, x1, y1. A pad set at an angle becomes many small boxes."""
    out = []
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNumber() or q.IsOnCopperLayer():
                if not q.IsOnLayer(pcbnew.B_Mask): continue          # paste-only helpers
                t = q.GetOrientationDegrees() % 90
                if min(t, 90 - t) > .1:
                    (cx, cy), w, h = xy(q.GetPosition()), q.GetSize().x / 1e6, q.GetSize().y / 1e6; a = math.radians(q.GetOrientationDegrees()); n = 12; e = max(w, h) / n / 2 * (abs(math.cos(a)) + abs(math.sin(a)))
                    for i in range(n):
                        for j in range(n): u, v = w * ((i + .5) / n - .5), h * ((j + .5) / n - .5); x, y = cx + u * math.cos(a) - v * math.sin(a), cy + u * math.sin(a) + v * math.cos(a); out.append((f.GetReference(), q.GetNumber(), q.GetNetname(), x - e, y - e, x + e, y + e))
                    continue
                r = q.GetBoundingBox(); out.append((f.GetReference(), q.GetNumber(), q.GetNetname(), r.GetLeft() / 1e6 - OX, OY - r.GetBottom() / 1e6, r.GetRight() / 1e6 - OX, OY - r.GetTop() / 1e6))
    return out


def route(b, rounds='160', seed='1'):
    """Find tracks with route.cpp, then widen the power tracks as far as their neighbours allow."""
    exe = HERE / 'out' / 'route'; subprocess.run(['g++', '-O3', '-std=c++17', '-o', str(exe), str(HERE / 'route.cpp')], check=True)
    poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly); o = poly.Outline(0); edge = [(o.CPoint(i).x / 1e6 - OX, OY - o.CPoint(i).y / 1e6) for i in range(o.PointCount())]
    names = sorted(NETS); plane = {'GND', 'VBAT'} if LAYERS == 4 else {'GND'}; ps = pads(b)
    x, y, _ = places()['U3']; ps += [('U3', '', '', x - .55, y - .55, x + .55, y + .55)]          # Bosch asks for no tracks or vias under the motion sensor
    text = f'{len(edge)}\n' + ''.join(f'{x:.4f} {y:.4f}\n' for x, y in edge) + f'{len(names)}\n' + ''.join(f'{n} {int(n in plane)} {WIDE.get(n, .15)}\n' for n in names) + f'{len(ps)}\n' + ''.join(f'{names.index(n) if n else -1} {x0:.4f} {y0:.4f} {x1:.4f} {y1:.4f} {2 if r == 'BT1' else int((x1 - x0) * (y1 - y0) > 6)}\n' for r, _, n, x0, y0, x1, y1 in ps)      # stitch() gives BT1 its vias
    r = subprocess.run([str(exe), rounds, seed], input=text, capture_output=True, text=True); print(r.stderr[-900:]); exe.unlink(); t = []
    for l in r.stdout.split('\n'):
        w = l.split()
        if w: t.append(['via', w[1], float(w[2]), float(w[3]), RULES['via']] if w[0] == 'via' else [w[0], w[1], *map(float, w[2:]), RULES['track']])
    ROUTES.write_text('[\n' + ',\n'.join(json.dumps(x) for x in split(widen(t, ps))) + '\n]\n'); return r.returncode


def pd(p, s):
    """Distance from a point to a line piece."""
    (ax, ay), (bx, by) = s; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy; u = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L)) if L else 0; return math.hypot(p[0] - ax - u * dx, p[1] - ay - u * dy)


def split(t):
    """Cut a track where another of its net ends on it, so that KiCad sees the joint."""
    ends = {(k[0], k[1], *e) for k in t if k[0] != 'via' for e in (tuple(k[2:4]), tuple(k[4:6]))}; out = []
    for k in t:
        if k[0] == 'via': out.append(k); continue
        a, z = k[2:4], k[4:6]; on = sorted((math.dist(a, e[2:]), list(e[2:])) for e in ends if e[:2] == (k[0], k[1]) and list(e[2:]) not in (a, z) and pd(e[2:], (a, z)) < .002); p = [a] + [e for _, e in on] + [z]
        out += [[k[0], k[1], *u, *v, k[6]] for u, v in zip(p, p[1:])]
    return out


def widen(t, ps):
    def seg(a, c): return (a[2:4], a[4:6])
    def cross(s, q): f = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); return f(*s, q[0]) * f(*s, q[1]) < 0 and f(*q, s[0]) * f(*q, s[1]) < 0
    def ss(s, q): return 0 if cross(s, q) else min(pd(s[0], q), pd(s[1], q), pd(q[0], s), pd(q[1], s))
    for k in t:
        if k[0] == 'via' or WIDE.get(k[1], 0) <= k[6]: continue
        s, room = (k[2:4], k[4:6]), 9.0
        for q in t:
            if q[1] == k[1] or q is k: continue
            if q[0] == 'via': room = min(room, pd(q[2:4], s) - q[4] / 2)
            elif q[0] == k[0]: room = min(room, ss(s, (q[2:4], q[4:6])) - q[6] / 2)
        if k[0] == 'B.Cu':
            for _, _, n, x0, y0, x1, y1 in ps:
                if n != k[1]: c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; room = min(room, 0 if x0 < s[0][0] < x1 and y0 < s[0][1] < y1 else min(ss(s, (c[i], c[i - 1])) for i in range(4)))
        k[6] = round(max(k[6], min(WIDE[k[1]], math.floor((2 * (room - RULES['clearance'] - .003)) * 100) / 100)), 3)
    return t


def tracks(b, all_):
    for t in all_:
        if t[0] == 'via': v = pcbnew.PCB_VIA(b); v.SetPosition(at(*t[2:4])); v.SetWidth(mm(t[4])); v.SetDrill(mm(RULES['drill'])); v.SetNet(b.FindNet(t[1])); b.Add(v)
        else: k = pcbnew.PCB_TRACK(b); k.SetLayer(b.GetLayerID(t[0])); k.SetStart(at(*t[2:4])); k.SetEnd(at(*t[4:6])); k.SetWidth(mm(t[6])); k.SetNet(b.FindNet(t[1])); b.Add(k)


def stitch(b):
    """Extra vias under the cell springs (away from their solder) and the processor, wherever they clear everything else."""
    t = json.loads(ROUTES.read_text()); ps = pads(b); new = []
    for ref, net, pts in (('BT1', 'VBAT', [(dx, 2.1) for dx in (-1.7, -1.02, -.34, .34, 1.02, 1.7)] + [(dx, .15) for dx in (-1.8, -1.2, -.6, 0, .6, 1.2, 1.8)] + [(0, dy) for dy in (-1.4, -.8, .75, 1.35)]), ('BT2', 'GND', [(0, 0), (0, 1.5), (0, -1.5), (.95, 0), (-.95, 0), (1.7, 0), (-1.7, 0)]), ('U1', 'GND', [(dx, dy) for dx in (-1.2, -.4, .4, 1.2) for dy in (-1.2, -.4, .4, 1.2)])):
        x0, y0, t0 = places()[ref]; n = 0; c, s = math.cos(math.radians(t0)), math.sin(math.radians(t0))
        for dx, dy in pts:
            p = (x0 + dx * c - dy * s, y0 + dx * s + dy * c); ok = n < 7
            for q in t + new:
                d = math.dist(p, q[2:4]) if q[0] == 'via' else pd(p, (q[2:4], q[4:6])); own = q[1] == net
                if (q[0] == 'via' and d < (.5 if own else .6)) or (q[0] != 'via' and not own and d < .225 + q[6] / 2 + .14): ok = False
            if ok: new.append(['via', net, round(p[0], 3), round(p[1], 3), RULES['via']]); n += 1
    return new


def stack(path):
    """KiCad's STEP export takes the thickness from a layer list, which pcbnew cannot write. Without one it draws 1.6 mm. The split between layers is only a picture: JLCPCB uses its own."""
    d = round((THICK - 2 * .01 - 2 * .035 - 2 * .0175 - 2 * .1), 4); L = lambda n, t, k='', extra='': f'(layer "{n}" (type "{t}"){f" (thickness {k})" if k else ""}{extra})'; fr = ' (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02)'
    rows = [L('F.SilkS', 'Top Silk Screen'), L('F.Paste', 'Top Solder Paste'), L('F.Mask', 'Top Solder Mask', .01), L('F.Cu', 'copper', .035), L('dielectric 1', 'prepreg', .1, fr), L('In1.Cu', 'copper', .0175), L('dielectric 2', 'core', d, fr), L('In2.Cu', 'copper', .0175), L('dielectric 3', 'prepreg', .1, fr), L('B.Cu', 'copper', .035), L('B.Mask', 'Bottom Solder Mask', .01), L('B.Paste', 'Bottom Solder Paste'), L('B.SilkS', 'Bottom Silk Screen'), '(copper_finish "ENIG")', '(dielectric_constraints no)']
    t = path.read_text(); i = t.index('(setup'); assert '(stackup' not in t; path.write_text(t[:i] + '(setup\n    (stackup\n      ' + '\n      '.join(rows) + '\n    )' + t[i + len('(setup'):])


def letter(b, t, x, y, size=1.0, turn=0):
    k = pcbnew.PCB_TEXT(b); k.SetText(t); k.SetPosition(at(x, y)); k.SetLayer(pcbnew.B_SilkS); k.SetMirrored(True); k.SetTextSize(pcbnew.VECTOR2I(mm(size * .85), mm(size))); k.SetTextThickness(mm(.15)); k.SetTextAngle(pcbnew.EDA_ANGLE(turn, pcbnew.DEGREES_T)); b.Add(k); return k


def names(b):
    """Letters the test pads, and the small parts that bringup.md sends you to, next to each and clear of everything else. A name further than 0.8 away would point at the wrong thing, so those are left to the map on sheet 5 of print_check.pdf. 1.0 high with 0.15 lines is JLCPCB's smallest."""
    box = lambda r, m=0: (r.GetLeft() / 1e6 - OX - m, OY - r.GetBottom() / 1e6 - m, r.GetRight() / 1e6 - OX + m, OY - r.GetTop() / 1e6 + m); over = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
    busy = [(x0 - .15, y0 - .15, x1 + .15, y1 + .15) for _, _, _, x0, y0, x1, y1 in pads(b)] + [box(d.GetBoundingBox(), .1) for d in b.GetDrawings() if d.GetLayer() == pcbnew.B_SilkS]; fp = {f.GetReference(): f for f in b.GetFootprints()}
    for r, f in fp.items():
        if P[r]['height'] > 0 and r != 'BT1': c = body(f); busy.append((min(x for x, _ in c), min(y for _, y in c), max(x for x, _ in c), max(y for _, y in c)))
        busy += [box(g.GetBoundingBox(), .1) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.B_SilkS]
    room = outline_poly(b); room.Inflate(-mm(.35), 16); inside = lambda q: all(room.Contains(at(x, y)) for x in (q[0], q[2]) for y in (q[1], q[3])); left = []; spots = {r: xy(f.GetPosition()) for r, f in fp.items()}
    for r in [f'TP{i}' for i in range(1, 15)] + ['C6', 'C9', 'R2', 'R3', 'R4']:
        X, Y = spots[r]; best = None; k = letter(b, r, 0, 0); sign = {'TP1': '+', 'TP2': '-'}.get(r, '')
        for word, turn in [(w, a) for w in ([r + sign, r[2:] + sign, r[2:]] if r[:2] == 'TP' else [r]) for a in (0, 90)]:
            if best and best[5] != word: break                    # a longer name found room
            k.SetText(word); k.SetTextAngle(pcbnew.EDA_ANGLE(turn, pcbnew.DEGREES_T))
            for i in range(-34, 35):
                for j in range(-34, 35):
                    x, y = X + i * .1, Y + j * .1; k.SetPosition(at(x, y)); q = box(k.GetBoundingBox()); near = math.hypot(max(q[0] - X, X - q[2], 0), max(q[1] - Y, Y - q[3], 0)); cost = near + .15 * math.hypot(i, j) * .1 + (.3 if turn else 0)
                    if near > .8 or best and cost >= best[0] or not inside(q) or any(over(q, z) for z in busy): continue
                    if any(math.hypot(max(q[0] - u, u - q[2], 0), max(q[1] - v, v - q[3], 0)) < near + .25 for o, (u, v) in spots.items() if o != r and o[:2] == r[:2] and (o.startswith('TP') or P[o]['height'] > 0)): continue
                    best = (cost, x, y, turn, q, word)
        if best is None: b.Remove(k); left.append(r); continue
        k.SetText(best[5]); k.SetPosition(at(best[1], best[2])); k.SetTextAngle(pcbnew.EDA_ANGLE(best[3], pcbnew.DEGREES_T)); busy.append(tuple(v + m for v, m in zip(best[4], (-.15, -.15, .15, .15))))
    return left


def finish():
    boxes.write()
    b = place(); tracks(b, json.loads(ROUTES.read_text()) + stitch(b))
    zone(b, 'GND', pcbnew.F_Cu); zone(b, 'GND', pcbnew.B_Cu)
    if LAYERS == 4: zone(b, 'GND', pcbnew.In1_Cu); zone(b, 'VBAT', pcbnew.In2_Cu)
    k = pcbnew.ZONE(b); k.SetIsRuleArea(True); k.SetLayer(pcbnew.B_Cu); k.SetDoNotAllowCopperPour(True); k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False); k.SetZoneName('bare under the motion sensor'); o = k.Outline(); o.NewOutline(); X, Y, _ = places()['U3']      # Bosch, BMA400 sheet page 117
    for dx, dy in ((-.55, -.55), (.55, -.55), (.55, .55), (-.55, .55)): o.Append(at(X + dx, Y + dy))
    b.Add(k)
    letter(b, 'NOT BUILT OR TESTED', .65, 9.6); letter(b, 'WATCH B', .65, 11.0); left = names(b)
    if left: print('no room beside', ', '.join(left), 'for a name: see the map')
    pcbnew.SaveBoard(str(PCB), b, True); stack(PCB); b = pcbnew.LoadBoard(str(PCB)); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(str(PCB), b, True); return b


if __name__ == '__main__':
    (HERE / 'out').mkdir(exist_ok=True); lib.write_footprints(); lib.write_symbols()
    if 'route' in sys.argv: route(place(), *sys.argv[2:4])
    finish()
