"""Reads and writes KiCad text files, and draws the few symbols and footprints KiCad does not have."""
import pathlib, re, uuid
from parts import MCU, EPD

HERE = pathlib.Path(__file__).parent
KI = pathlib.Path('/usr/share/kicad')
FP_DIR = HERE / 'watch.pretty'


def uid(name): return str(uuid.uuid5(uuid.NAMESPACE_URL, 'watch-loop/' + name))      # same name, same id, so rebuilding changes nothing


class Q(str): pass                                                                    # a quoted string


def parse(s):
    stack, cur = [], []
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"|[()]|[^\s()"]+', s):
        t = m.group(0)
        if t == '(': stack.append(cur); cur = []
        elif t == ')': done = cur; cur = stack.pop(); cur.append(done)
        else: cur.append(Q(m.group(1)) if t[0] == '"' else t)
    return cur[0]


def dump(n, depth=0):
    if not isinstance(n, list): return f'"{n}"' if isinstance(n, Q) else str(n)
    return '(' + ''.join((('\n' + '  ' * (depth + 1)) if isinstance(x, list) and depth < 3 else ' ' * (i > 0)) + dump(x, depth + 1) for i, x in enumerate(n)) + ')'


def kids(n, key): return [x for x in n if isinstance(x, list) and x and x[0] == key]


# ---------------------------------------------------------------- footprints
def fp_file(name, descr, pads, lines, court, ring=None):
    x0, y0, x1, y1 = court
    out = [f'(footprint "{name}" (version 20221018) (generator watch) (layer "F.Cu") (descr "{descr}") (attr smd)',
           f'  (fp_text reference "REF**" (at 0 {y0 - .8:.2f}) (layer "F.SilkS") hide (effects (font (size 0.6 0.6) (thickness 0.1))))',
           f'  (fp_text value "{name}" (at 0 {y1 + .8:.2f}) (layer "F.Fab") hide (effects (font (size 0.6 0.6) (thickness 0.1))))']
    out += ['  (fp_text user "${REFERENCE}" (at 0 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))'] if name != 'TestPad' else []
    for layer, w, pts in lines + [('F.CrtYd', .05, ring or rect(x0, y0, x1, y1))]:
        out += [f'  (fp_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) (stroke (width {w}) (type solid)) (layer "{layer}"))' for a, b in zip(pts, pts[1:])]
    out += [f'  (pad "{n}" smd {shape} (at {x} {y}) (size {w} {h}) (layers {layers}))' for n, x, y, w, h, shape, layers in pads]
    return '\n'.join(out) + '\n)\n'


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def write_footprints():
    import math
    FP_DIR.mkdir(exist_ok=True); full = '"F.Cu" "F.Paste" "F.Mask"'; f = {}
    # Hirose catalogue FH34, Dec 2026, page 8 (pads) and drawing EDC-159714-50-08 sheet 1 (body): 0.3 x 0.8 pads, 0.4 x 0.8 end pads, 3.3 overall, mouth 0.15 past the end pads. Pins are numbered as the ribbon is.
    pads = [(i, round(5.75 - .5 * (i - 1), 3), -1.35, .3, .8, 'rect', full) for i in range(1, 25)] + [('MP1', -6.75, 1.15, .4, .8, 'rect', full), ('MP2', 6.75, 1.15, .4, .8, 'rect', full)]
    f['FH34SRJ-24S_ribbon_numbers'] = fp_file('FH34SRJ-24S_ribbon_numbers', 'Hirose FH34SRJ-24S-0.5SH(50), contacts on both faces, ribbon enters from +y', pads, [('F.Fab', .1, rect(-7, -2.10, 7, 1.70)), ('F.Fab', .1, [(-7, -1.20), (7, -1.20)]), ('F.SilkS', .15, [(-6.2, -1.95), (-7.1, -1.95), (-7.1, .5)]), ('F.SilkS', .15, [(6.2, -1.95), (7.1, -1.95), (7.1, .5)]), ('F.SilkS', .15, [(5.75, -1.95), (5.55, -2.35), (5.95, -2.35), (5.75, -1.95)])], (-7.2, -2.25, 7.2, 1.85))
    # Keystone drawing 110 rev F: pad 3.51 square, tail 3.48, spring reaches 1.68 past the pad's inner edge. The pad is longer and wider here, so that an iron can reach it.
    f['Keystone_110'] = fp_file('Keystone_110', 'Cell side spring, 3.17 high. Cell is on the -y side', [(1, 0, .3, 4.2, 4.2, 'rect', '"F.Cu" "F.Mask"')] + [('1', x, y, 1.3, 1.3, 'rect', '"F.Cu" "F.Paste"') for x in (-.85, .85) for y in (-.7, 1.0)], [('F.Fab', .1, rect(-1.755, -3.42, 1.755, 1.74)), ('F.Fab', .1, [(-1.755, -1.68), (1.755, -1.68)])], (-2.2, -3.5, 2.2, 2.5))
    # Keystone catalogue page 8: pad 3.56 x 3.96 at least, spring 9.8 long, 3.96 wide, 1.04 high.
    f['Keystone_112'] = fp_file('Keystone_112', 'Cell flat spring, 1.04 high', [(1, 0, 0, 4.0, 4.3, 'rect', '"F.Cu" "F.Mask"')] + [('1', x, y, 1.5, 1.6, 'rect', '"F.Cu" "F.Paste"') for x in (-.95, .95) for y in (-1.05, 1.05)], [('F.Fab', .1, rect(-4.9, -1.98, 4.9, 1.98)), ('F.SilkS', .15, [(-1.5, -2.45), (1.5, -2.45)]), ('F.SilkS', .15, [(-1.5, 2.45), (1.5, 2.45)])], (-5.1, -2.3, 5.1, 2.3))
    ring = [(4 * math.cos(a * math.pi / 18), 4 * math.sin(a * math.pi / 18)) for a in range(37)]
    f['VG0832013D'] = fp_file('VG0832013D', 'Vibration motor, 8 across, 3.25 high. Its two wires, 10 mm long, go to the pads beside it', [(1, 3.55, 3.55, 1.0, 1.0, 'rect', full), (2, 4.25, 1.85, 1.0, 1.0, 'rect', full)], [('F.Fab', .1, ring), ('F.SilkS', .12, ring[2:21])], (-4.1, -4.1, 4.1, 4.1), [(4.05 / 4 * a, 4.05 / 4 * c) for a, c in ring])
    f['TEMT6000X01'] = fp_file('TEMT6000X01', 'Light sensor, pads from the Vishay sheet 81579, page 4', [(1, 1.775, 0, 1.1, 1.0, 'rect', full), (3, -1.775, .55, 1.1, .8, 'rect', full), (2, -1.775, -.55, 1.1, .8, 'rect', full)], [('F.Fab', .1, rect(-2, -1, 2, 1)), ('F.SilkS', .12, [(-1.1, -1.12), (1.1, -1.12)]), ('F.SilkS', .12, [(-1.1, 1.12), (1.1, 1.12)]), ('F.SilkS', .15, [(1.45, -.95), (2.05, -.95), (1.75, -.70), (1.45, -.95)])], (-2.5, -1.2, 2.5, 1.2))
    f['TestPad'] = fp_file('TestPad', 'Bare round pad, 1 mm', [(1, 0, 0, 1.0, 1.0, 'circle', '"F.Cu" "F.Mask"')], [], (-.7, -.7, .7, .7))
    for n, t in f.items(): (FP_DIR / f'{n}.kicad_mod').write_text(t)
    (HERE / 'fp-lib-table').write_text('(fp_lib_table\n  (version 7)\n  (lib (name "watch")(type "KiCad")(uri "${KIPRJMOD}/watch.pretty")(options "")(descr ""))\n)\n')
    (HERE / 'sym-lib-table').write_text('(sym_lib_table\n  (version 7)\n  (lib (name "watch")(type "KiCad")(uri "${KIPRJMOD}/watch.kicad_sym")(options "")(descr ""))\n)\n')


def fp_path(name):
    lib, fp = name.split(':'); return (str(FP_DIR) if lib == 'watch' else str(KI / 'footprints' / f'{lib}.pretty')), fp


# ---------------------------------------------------------------- symbols
def box(name, ref, left, right, w=20.32, descr=''):
    """A plain block. left and right are lists of (pin number, name, type); None leaves a gap."""
    rows = max(len(left), len(right)); h = (rows + 1) * 2.54; top = round(rows * 1.27 / 1.27) * 1.27; pins = []
    for side, lst in ((-1, left), (1, right)):
        for i, p in enumerate(lst):
            if not p: continue
            y = top - i * 2.54 - (0 if rows % 2 else 0); pins.append(f'(pin {p[2]} line (at {side * (w / 2 + 2.54):.2f} {y:.2f} {0 if side < 0 else 180}) (length 2.54) (name "{p[1]}" (effects (font (size 1.27 1.27)))) (number "{p[0]}" (effects (font (size 1.27 1.27)))))')
    y1, y0 = top + 2.54, top - rows * 2.54
    return parse(f'''(symbol "{name}" (in_bom yes) (on_board yes) (property "Reference" "{ref}" (at 0 {y1 + 1.27:.2f} 0) (effects (font (size 1.27 1.27)))) (property "Value" "{name}" (at 0 {y0 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide)) (property "ki_description" "{descr}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
      (symbol "{name}_0_1" (rectangle (start {-w / 2:.2f} {y1:.2f}) (end {w / 2:.2f} {y0:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "{name}_1_1" {' '.join(pins)}))''')


def custom_symbols():
    typ = lambda n: 'power_in' if n in ('VDD', 'VDDA', 'VSS', 'EP') else 'bidirectional'
    m = [(k, v[0] if k != 33 else 'EP (VSS)', typ(v[0])) for k, v in MCU.items()]; by = {k: x for k, *_ in m for x in m if x[0] == k}
    left = [by[i] for i in (1, 17, 5)] + [None] + [by[i] for i in (2, 3)] + [None] + [by[i] for i in (4, 31)] + [None] + [by[i] for i in (23, 24)] + [None] + [by[i] for i in (8, 9, 20, 19, 21, 22)] + [None] + [by[i] for i in (16, 32, 33)]
    right = [by[i] for i in (10, 11, 12, 13, 14, 15, 18)] + [None] + [by[i] for i in (29, 30, 27, 28, 26)] + [None] + [by[i] for i in (25,)] + [None] + [by[i] for i in (6, 7)]
    e = [(k, v[0], 'power_in' if v[0] in ('VCI', 'VDDIO', 'VSS') else 'passive') for k, v in EPD.items()] + [('MP1', 'shell', 'passive'), ('MP2', 'shell', 'passive')]
    I, B, W, O, N, X = 'input', 'bidirectional', 'power_in', 'open_collector', 'no_connect', 'passive'
    return {'STM32U073KC': box('STM32U073KC', 'U', left, right, 30.48, 'Processor, pins from ST open pin data'), 'GDEY0154D67': box('GDEY0154D67', 'J', e, [], 15.24, 'Display ribbon, pins as numbered on the ribbon'),
            'TMAG5273A1': box('TMAG5273A1', 'U', [(4, 'VCC', W), (1, 'SCL', I), (6, 'SDA', B)], [(5, 'INT', O), (3, 'TEST', X), (2, 'GND', W)], 20.32, 'Knob sensor'),
            'BMA400': box('BMA400', 'U', [(7, 'VDD', W), (3, 'VDDIO', W), (10, 'CSB', I), (12, 'SCX', I), (2, 'SDX', B), (1, 'SDO', I)], [(5, 'INT1', 'output'), (6, 'INT2', 'output'), (4, 'NC', N), (11, 'NC', N), (8, 'GNDIO', W), (9, 'GND', W)], 20.32, 'Motion sensor'),
            'TEMT6000X01': box('TEMT6000X01', 'U', [(1, 'C', X), (3, 'NC', N)], [(2, 'E', X)], 12.7, 'Light sensor'), 'Contact_Plus': box('Contact_Plus', 'BT', [], [(1, 'cell +', 'power_out')], 12.7), 'Contact_Minus': box('Contact_Minus', 'BT', [], [(1, 'cell -', 'power_out')], 12.7),
            'Motor': box('Motor', 'M', [(1, '1', X), (2, '2', X)], [], 10.16)}


_cache = {}


def symbol(name):
    """A symbol as a list, with any parent symbol folded in, named lib:part as a schematic wants it."""
    if name in _cache: return _cache[name]
    lib, part = name.split(':')
    if lib == 'watch': s = custom_symbols()[part]
    else:
        if lib not in _cache: _cache[lib] = {x[1]: x for x in kids(parse((KI / 'symbols' / f'{lib}.kicad_sym').read_text()), 'symbol')}
        s = _cache[lib][part]; up = kids(s, 'extends')
        if up:
            base = _cache[lib][up[0][1]]; own = {p[1]: p for p in kids(s, 'property')}
            s = ['symbol', Q(part)] + [own.pop(x[1], x) if isinstance(x, list) and x[0] == 'property' else (['symbol', Q(x[1].replace(base[1], part, 1))] + x[2:] if isinstance(x, list) and x[0] == 'symbol' else x) for x in base[2:]] + list(own.values())
    s = ['symbol', Q(name)] + s[2:]; _cache[name] = s; return s


def pins(name):
    """pin number -> (x, y, angle), y up, as the symbol is drawn."""
    return {str(kids(p, 'number')[0][1]): tuple(float(v) for v in kids(p, 'at')[0][1:4]) for u in kids(symbol(name), 'symbol') for p in kids(u, 'pin')}


def write_symbols():
    (HERE / 'watch.kicad_sym').write_text('(kicad_symbol_lib (version 20220914) (generator watch)\n  ' + '\n  '.join(dump(s, 1) for s in custom_symbols().values()) + '\n)\n')
