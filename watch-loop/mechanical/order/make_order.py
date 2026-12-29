"""Turns the flat plates from cad/watch.py into files a laser cutter's website accepts, and proves each one: closed, millimetres, one layer, true size.
Run after cad/watch.py:  python mechanical/order/make_order.py [folder with the plate DXF files]"""
import csv, math, pathlib, sys
import ezdxf
from ezdxf import bbox

HERE = pathlib.Path(__file__).parent
PLATES = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / 'cad' / 'out' / 'plates'
SS4, SS6 = '304 stainless', '316 stainless'
# file, what it is, material, inch size on the menu, mm, how many for one watch, how many to buy, tapping, what to choose under finishing, longest and shortest side it must measure
JOBS = [
    ('1_back', 'Back, blank to trim', 'Polycarbonate, clear', '.118', 3.0, 1, 2, 'none', 'No finish. Leave the film on', (52, 46)),
    ('2_body_no_holes', 'Body with lugs. You drill its six screw holes through the drill guide. One is a spare', SS6, '.187', 4.75, 1, 2, 'none', 'No finish. Do not tumble: it rounds the sealing face', (62, 44)),
    ('2_body_with_lugs', 'Only if the site accepts it: the same with its six holes tapped by the cutter. Then order 1 of this and 1 without', SS6, '.187', 4.75, 0, 0, 'M2 x 0.4, all six holes', 'No finish. Do not tumble', (62, 44)),
    ('3_body', 'Body, middle plate', SS4, '.125', 3.18, 1, 1, 'none', 'No finish', (50, 44)),
    ('4_window_frame', 'Frame round the glass', SS4, '.060', 1.52, 1, 1, 'none', 'No finish', (50, 44)),
    ('5_front', 'Front', SS4, '.060', 1.52, 1, 2, 'M2 x 0.4, the one round hole', 'No finish', (50, 44)),
    ('6_panel', 'Panel with the alarm slot', SS4, '.030', .76, 1, 3, 'none', 'No finish', (13.07, 7.13)),
    ('7_porthole', 'Porthole ring', SS4, '.048', 1.22, 1, 3, 'none', 'No finish', (11, 11)),
    ('8_seal_inner', 'Seal frame, inner', SS4, '.030', .76, 1, 2, 'none', 'No finish', (40.1, 34.6)),
    ('9_seal_outer', 'Seal frame, outer', SS4, '.030', .76, 1, 2, 'none', 'No finish', (49.7, 43.7)),
    ('10_drill_jig', 'Drill guide for the six screw holes. Not part of the watch', SS4, '.125', 3.18, 1, 1, 'none', 'No finish', (50, 44)),
    ('11_window_acrylic', 'Window to practise with, instead of glass. Exact size, tough, but it scratches. Clean it with soapy water only', 'Acrylic, clear', '.063', 1.6, 1, 2, 'none', 'No finish. Leave the film on', (37.9, 32.4)),
]


def pieces(path):
    """Every line, arc and circle as (start, end, bulge), or a circle."""
    msp = ezdxf.readfile(path).modelspace(); out, rings = [], []
    for e in msp:
        k = e.dxftype()
        if k == 'LINE': out.append((e.dxf.start, e.dxf.end, 0.0))
        elif k == 'CIRCLE': rings.append((e.dxf.center.x, e.dxf.center.y, e.dxf.radius))
        elif k == 'ARC':
            sweep = math.radians((e.dxf.end_angle - e.dxf.start_angle) % 360)
            if sweep > math.radians(350): raise SystemExit(f'{path}: nearly closed arc')
            out.append((e.start_point, e.end_point, math.tan(sweep / 4)))
        else: raise SystemExit(f'{path}: cannot use a {k}')
    return [((round(a.x, 4), round(a.y, 4)), (round(b.x, 4), round(b.y, 4)), c) for a, b, c in out], rings


def loops(segs, tol=.002):
    """Joins the pieces end to end. Stops if any outline does not close."""
    near = lambda a, b: math.dist(a, b) < tol; segs = list(segs); done = []
    while segs:
        a, b, c = segs.pop(); start, pts = a, [(*a, c)]
        while not near(b, start):
            for i, (p, q, k) in enumerate(segs):
                if near(p, b): segs.pop(i); pts.append((*p, k)); b = q; break
                if near(q, b): segs.pop(i); pts.append((*q, -k)); b = p; break
            else: raise SystemExit(f'outline does not close at {b}')
        done.append(pts)
    return done


def write(name, outlines, circles):
    doc = ezdxf.new('R2010', setup=False); doc.header['$INSUNITS'] = 4; doc.header['$MEASUREMENT'] = 1; m = doc.modelspace()      # 4 = millimetres. Everything is on layer 0
    for pts in outlines: m.add_lwpolyline(pts, format='xyb', close=True)
    for x, y, r in circles: m.add_circle((x, y), r)
    doc.saveas(HERE / name)


def prove(name, want):
    doc = ezdxf.readfile(HERE / name); m = doc.modelspace(); bad = list(doc.audit().errors); kinds = {e.dxftype() for e in m}
    e = bbox.extents(m, fast=False).size; size = sorted((e.x, e.y), reverse=True); holes = sorted({round(2 * c.dxf.radius, 2) for c in m.query('CIRCLE')})
    ok = not bad and kinds <= {'LWPOLYLINE', 'CIRCLE'} and all(p.closed for p in m.query('LWPOLYLINE')) and doc.header['$INSUNITS'] == 4 and {x.dxf.layer for x in m} == {'0'} and all(abs(a - b) < .02 for a, b in zip(size, want))
    return ok, f'{size[1]:.2f} x {size[0]:.2f}', len(m), holes


if __name__ == '__main__':
    src = {n: p if (p := PLATES / f'{n}_{mm}mm.dxf').exists() else None for n, _, _, _, mm, *_ in JOBS if n not in ('2_body_no_holes', '10_drill_jig', '11_window_acrylic')}       # by exact thickness, so an old file is never picked up
    if missing := [n for n, p in src.items() if not p]: raise SystemExit(f'{PLATES} has no {missing}. Run cad/watch.py first')
    for old in HERE.glob('*.dxf'): old.unlink()
    shape = {n: (lambda s, c: (loops(s), c))(*pieces(p)) for n, p in src.items()}
    shape['2_body_no_holes'] = (shape['2_body_with_lugs'][0], []); shape['10_drill_jig'] = (shape['3_body'][0], shape['2_body_with_lugs'][1])
    inner = min(shape['4_window_frame'][0], key=lambda q: max(p[0] for p in q)); x, y = max(p[0] for p in inner) - .3, max(p[1] for p in inner) - .3; c, k = .7, 0; shape['11_window_acrylic'] = ([[(-x + c, -y, 0), (x - c, -y, k), (x, -y + c, 0), (x, y - c, k), (x - c, y, 0), (-x + c, y, k), (-x, y - c, 0), (-x, -y + c, k)]], [])       # the pocket less 0.3 a side, corners cut off 0.7 so it passes the seal frame
    rows, good = [], True
    for n, what, mat, inch, mm, need, buy, tap, fin, want in JOBS:
        f = f"{n}_{mat.split(',')[0].replace(' ', '_').lower()}_{mm}mm.dxf"; write(f, *shape[n]); ok, size, count, holes = prove(f, want); good &= ok
        rows.append(dict(file=f, part=what, material=mat, menu_thickness_inch=inch, thickness_mm=mm, size_mm=size, needed_for_one=need, order=buy, tapping=tap, finishing=fin, round_holes_mm=' '.join(map(str, holes)) or 'none', outlines=count, checked='pass' if ok else 'FAIL'))
        print('pass' if ok else 'FAIL', f, size, holes)
    with open(HERE / 'order.csv', 'w', newline='') as fh: w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
    assert good
