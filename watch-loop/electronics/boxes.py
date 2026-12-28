"""A plain block for each kind of part, at the maker's outside size, so that the STEP file and KiCad's 3D view show where parts stand. KiCad's own part models are not installed here.
Each file is a STEP solid made by hand: a flat outline pushed up to the part's height."""
import math
import lib
from parts import P, BODY_OFF

DIR = lib.HERE / 'out' / 'boxes'


def prism(pts, h, name):
    """STEP text of an upright solid on a flat outline. pts go round counter-clockwise, seen from above."""
    e, n = [], len(pts)
    def add(t): e.append(t); return f'#{len(e)}'
    num = lambda v: f'{v:.5f}'.rstrip('0') if '.' in f'{v:.5f}' else f'{v:.1f}'
    p3 = lambda x, y, z: add(f"CARTESIAN_POINT('',({num(x)},{num(y)},{num(z)}))"); d3 = lambda x, y, z: add(f"DIRECTION('',({num(x)},{num(y)},{num(z)}))")
    low, up = [p3(x, y, 0) for x, y in pts], [p3(x, y, h) for x, y in pts]; vl, vu = [add(f"VERTEX_POINT('',{p})") for p in low], [add(f"VERTEX_POINT('',{p})") for p in up]
    def edge(a, b, pa, d, L): v = add(f"VECTOR('',{d3(*d)},{num(L)})"); return add(f"EDGE_CURVE('',{a},{b},{add(f'LINE({chr(39)}{chr(39)},{pa},{v})')},.T.)")
    bot, top, side = [], [], []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]; L = math.hypot(x1 - x0, y1 - y0); d = ((x1 - x0) / L, (y1 - y0) / L, 0); j = (i + 1) % n; bot.append(edge(vl[i], vl[j], low[i], d, L)); top.append(edge(vu[i], vu[j], up[i], d, L)); side.append(edge(vl[i], vu[i], low[i], (0, 0, 1), h))
    go = lambda ed, way: add(f"ORIENTED_EDGE('',*,*,{ed},{way})")
    def face(loop, at_, normal, ref): a = add(f"AXIS2_PLACEMENT_3D('',{at_},{d3(*normal)},{d3(*ref)})"); pl = add(f"PLANE('',{a})"); l = add(f"EDGE_LOOP('',({','.join(loop)}))"); b = add(f"FACE_OUTER_BOUND('',{l},.T.)"); return add(f"ADVANCED_FACE('',({b}),{pl},.T.)")
    faces = [face([go(x, '.F.') for x in reversed(bot)], low[0], (0, 0, -1), (1, 0, 0)), face([go(x, '.T.') for x in top], up[0], (0, 0, 1), (1, 0, 0))]
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]; L = math.hypot(x1 - x0, y1 - y0); u = ((x1 - x0) / L, (y1 - y0) / L); faces.append(face([go(bot[i], '.T.'), go(side[(i + 1) % n], '.T.'), go(top[i], '.F.'), go(side[i], '.F.')], low[i], (u[1], -u[0], 0), (u[0], u[1], 0)))
    solid = add(f"MANIFOLD_SOLID_BREP('{name}',{add(f'CLOSED_SHELL({chr(39)}{chr(39)},({chr(44).join(faces)}))')})"); o = add(f"AXIS2_PLACEMENT_3D('',{p3(0, 0, 0)},{d3(0, 0, 1)},{d3(1, 0, 0)})")
    mm = add('(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))'); rad = add('(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))'); sr = add('(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())'); un = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),{mm},'distance_accuracy_value','')")
    ctx = add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({un}))GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr}))REPRESENTATION_CONTEXT('',''))"); shape = add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',({o},{solid}),{ctx})")
    app = add("APPLICATION_CONTEXT('automotive_design')"); add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})"); pc = add(f"PRODUCT_CONTEXT('',{app},'mechanical')"); pr = add(f"PRODUCT('{name}','{name}','',({pc}))"); add(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({pr}))")
    fo = add(f"PRODUCT_DEFINITION_FORMATION('','',{pr})"); dc = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')"); pd = add(f"PRODUCT_DEFINITION('design','',{fo},{dc})"); ps = add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})"); add(f'SHAPE_DEFINITION_REPRESENTATION({ps},{shape})')
    return "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('plain block'),'2;1');\nFILE_NAME('" + name + "','2026-12-28T00:00:00',(''),(''),'','boxes.py','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n" + ''.join(f'#{i}={t};\n' for i, t in enumerate(e, 1)) + 'ENDSEC;\nEND-ISO-10303-21;\n'


def shape(ref):
    """The outline of a part's body in its footprint's own x and y, y up."""
    (w, l), (dx, dy) = P[ref]['size'], BODY_OFF.get(ref, (0, 0)); return [(w / 2 * math.cos(a * math.pi / 16), w / 2 * math.sin(a * math.pi / 16)) for a in range(32)] if ref == 'M1' else [(dx - w / 2, -dy - l / 2), (dx + w / 2, -dy - l / 2), (dx + w / 2, -dy + l / 2), (dx - w / 2, -dy + l / 2)]


def file(ref): p = P[ref]; return (p['mpn'] or ref).replace('(', '_').replace(')', '').replace('/', '_') + '.step'


def write():
    DIR.mkdir(parents=True, exist_ok=True); [f.unlink() for f in DIR.glob('*.step')]
    for r, p in P.items():
        if p['height'] > 0: (DIR / file(r)).write_text(prism(shape(r), p['height'], p['mpn']))
