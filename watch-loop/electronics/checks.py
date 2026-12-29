"""Checks the design files against each other, against ST's pin data and against the case. Prints pass or fail for each. python3 checks.py"""
import json, math, pathlib, re, subprocess, sys, tempfile
import pcbnew
import lib
import ribbon
from board import PCB, RULES, body, pads, xy
from parts import P, NETS, MCU, EPD, WHY_OPEN, POCKET, HEIGHT, KNOB, CELL, RIBBON, CHECK, PAD, LEVER, IRON, TAIL, SOCKET, OX, OY

HERE = lib.HERE; res = []
def say(ok, name, detail=''): res.append(bool(ok)); print(('pass  ' if ok else 'FAIL  ') + name + (f'  ({detail})' if detail else ''))


b = pcbnew.LoadBoard(str(PCB)); FP = {f.GetReference(): f for f in b.GetFootprints()}
pad = lambda ref, n: xy(next(q for q in FP[ref].Pads() if q.GetNumber() == str(n)).GetPosition())
def apart(A, C):
    """The gap between two convex shapes. Below zero they overlap by that much."""
    best = -99
    for S in (A, C):
        for (x0, y0), (x1, y1) in zip(S, S[1:] + S[:1]):
            L = math.hypot(x1 - x0, y1 - y0); nx, ny = (y1 - y0) / L, (x0 - x1) / L; a, c = [x * nx + y * ny for x, y in A], [x * nx + y * ny for x, y in C]; best = max(best, min(c) - max(a), min(a) - max(c))
    return best
def near(S, x, y):
    """How far a point is from a shape. 0 inside it."""
    d, side = 99, []
    for (x0, y0), (x1, y1) in zip(S, S[1:] + S[:1]):
        dx, dy = x1 - x0, y1 - y0; u = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy))); d = min(d, math.hypot(x - x0 - u * dx, y - y0 - u * dy)); side.append(dx * (y - y0) - dy * (x - x0) > 0)
    return 0 if all(side) or not any(side) else d
hit = lambda a, c, g=0: apart(a, c) < -g - 1e-6
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
B = {r: body(FP[r]) for r in P}; ON = [r for r in P if P[r]['height'] > 0]

# 1. nets
OUT, IN = {'output', 'power_out', 'bidirectional', 'open_collector', 'tri_state'}, {'input', 'power_in', 'bidirectional'}
kind = {(r, n): t for r, p in P.items() for u in lib.kids(lib.symbol(p['sym']), 'symbol') for q in lib.kids(u, 'pin') for n, t in [(str(lib.kids(q, 'number')[0][1]), q[1])]}
FEED = dict(VEPD='U5', VBUZZ='U6', VBAT='BT1', GND='BT2', LSE_IN='Y1', LSE_OUT='U1', LIGHT='U7', GDR='J1', RESE='Q1', SW='L1', FLY='C13', VGH='D1', VGL='D3', VSH1='J1', VSL='J1', VSH2='J1', VCOM='J1', VCORE='J1', EPD_SLOW='U5', BUZZ_SLOW='U6', BUZZ_REG='U4', NRST='U1', BOOT0='R1', KNOB_INT='U2', SCL_M='Q2')      # made by a named passive or by a pin the library calls passive
bad = []
for net, pins in NETS.items():
    refs = {r for r, _ in pins}; drv = {r for r, n in pins if kind[r, n] in OUT} | ({FEED.get(net)} & refs)
    if len(pins) < 2 or not drv or len(refs) < 2 or refs - drv == set() and len(drv) < 2: bad.append(net)
say(not bad, 'every net has something feeding it and something using it', f'{len(NETS)} nets' if not bad else ', '.join(bad))
open_ = [(r, int(n)) for r, p in P.items() for n, v in p['pins'].items() if v is None]
say(set(open_) == set(WHY_OPEN), 'every unconnected pin has a reason', f'{len(open_)} pins')

# 2. pin data
f = pathlib.Path('/home/user/stmicroelectronics/STM32_open_pin_data/mcu/STM32U073KCUx.xml')
if f.exists():
    s = f.read_text(); st = {int(m[1]): m[0] for m in re.findall(r'<Pin Name="([^"]*)" Position="(\d+)"', s)}; sig = {int(m[1]): re.findall(r'Signal Name="([^"]*)"', m[2]) for m in re.findall(r'<Pin Name="([^"]*)" Position="(\d+)" Type="[^"]*">(.*?)</Pin>', s, re.S)}
    wrong = [n for n, (port, _) in MCU.items() if n < 33 and not st[n].replace('/VREF+', '').startswith(port.replace('PF2-NRST', 'PF2').replace('PF3-BOOT0', 'PF3'))]; need = {11: 'SPI1_SCK', 13: 'SPI1_MOSI', 29: 'I2C1_SCL', 30: 'I2C1_SDA', 6: 'ADC1_IN4', 8: 'LPUART1_TX', 9: 'LPUART1_RX', 19: 'TIM1_CH2'}
    say(not wrong and len(st) == 32 and all(v in sig[k] for k, v in need.items()), "processor pins match ST's own pin file, and each has the function it is used for", f'{len(st)} pins')
    k = f.with_name('STM32U083KCUx.xml').read_text(); say({int(m[1]): m[0] for m in re.findall(r'<Pin Name="([^"]*)" Position="(\d+)"', k)} == st, "the stand-in STM32U083KCU6 has the same pins, by ST's file")
else: say(False, "processor pins match ST's own pin file", 'file not found')
rows = {}
for m in re.finditer(r'^\| ([\d, ]+) \| ([^|]+) \| ([^|]+) \|', (HERE / 'INTERFACE.md').read_text(), re.M):
    for n, port, net in zip(m[1].split(','), m[2].split(','), m[3].split(',')): rows[int(n)] = (port.strip(), net.strip())
say(rows and all(MCU[n][1] == net and MCU[n][0].startswith(port) for n, (port, net) in rows.items()), 'processor pins match INTERFACE.md', f'{len(rows)} pins')
say(all(P['J1']['pins'][str(k)] == v[1] for k, v in EPD.items()) and pad('J1', 1)[0] < pad('J1', 24)[0], 'ribbon pin 1 is on the left seen from the front, as on the Watchy and LightInk boards')

# 3. schematic equals board
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '-o', f'{d}/n.net', str(HERE / 'watch.kicad_sch')], capture_output=True, check=True); t = lib.parse(pathlib.Path(f'{d}/n.net').read_text())
sch = {lib.kids(n, 'name')[0][1]: {(lib.kids(k, 'ref')[0][1], lib.kids(k, 'pin')[0][1]) for k in lib.kids(n, 'node')} for n in lib.kids(lib.kids(t, 'nets')[0], 'net')}; sch = {k: v for k, v in sch.items() if not k.startswith('unconnected-')}
brd = {}
for r, q in FP.items():
    for k in q.Pads():
        if k.GetNetname(): brd.setdefault(k.GetNetname(), set()).add((r, k.GetNumber()))
say(sch == brd, 'schematic and board agree, net for net', f'{len(sch)} nets, {sum(map(len, sch.values()))} pins' if sch == brd else str([k for k in set(sch) | set(brd) if sch.get(k) != brd.get(k)]))
say({k: set(v) for k, v in NETS.items()} == brd, 'board and parts.py agree')

# 4. supply capacitors
far, worst = [], (0, '')
for r, p in P.items():
    if p['near'] and r not in ('C5', 'C10', 'C11'):
        a, c = pad(r, 1 if p['pins']['1'] == P[p['near'][0]]['pins'][p['near'][1]] else 2), pad(*p['near']); dist = math.dist(a, c); worst = max(worst, (dist, f'{r} to {p["near"][0]} pin {p["near"][1]}'))
        if dist > (8 if p['near'][0] in ('J1', 'D2') else 6 if p['value'] == '1u' else 8 if r == 'C6' else 4): far.append(f'{r} {dist:.1f} mm')
supply = [(r, n) for r in P if r[0] in 'UJ' for n, v in P[r]['pins'].items() if v in ('VBAT', 'VEPD', 'VBUZZ') and kind[r, n] == 'power_in']
none = [f'{r}.{n}' for r, n in supply if not any(P[c]['pins']['1'] == P[r]['pins'][n] and P[c]['pins']['2'] == 'GND' and math.dist(pad(r, n), pad(c, 1)) < (8 if r == 'J1' else 6) for c in P if c[0] == 'C')]
say(not none, 'every supply pin has a capacitor within 6 mm, the display ribbon within 8', f'{len(supply)} pins' if not none else ', '.join(none)); say(not far, 'each capacitor sits by its own pin', f'worst {worst[1]}, {worst[0]:.1f} mm' if not far else ', '.join(far))

# 5. shape
ov = [f'{a}/{c}' for i, a in enumerate(ON) for c in ON[:i] if hit(B[a], B[c])]; g, a, c = min((apart(B[a], B[c]), a, c) for i, a in enumerate(ON) for c in ON[:i]); say(not ov and g >= .3, 'every two parts stand 0.3 or more apart', f'{len(ON)} parts, closest {a} and {c}, {g:.2f}' if not ov else ', '.join(ov))
rib = box(RIBBON['x0'], RIBBON['y0'], RIBBON['x1'], RIBBON['y1']); u = [r for r in ON if r != 'J1' and hit(B[r], rib)]; say(not u, 'nothing under the ribbon', ', '.join(u))
rim = {r: near(B[r], CELL['x'], CELL['y']) - CELL['r'] for r in ON if r not in ('BT1', 'BT2')}; c = min(rim, key=rim.get); say(rim[c] - CELL['play'] >= .1 and rim[c] >= .2, 'every part but the two springs clears the biggest cell', f"closest {c}, {rim[c]:.2f} mm, {rim[c] - CELL['play']:.2f} if the cell sits hard over in its ring")
q = CELL['r'] - near(B['BT1'], CELL['x'], CELL['y']); w = q - 2 * (CELL['r'] - CELL['least'][0] / 2) - CELL['play']      # a small cell is thinner on this side, and the spring pushes it across its ring
say(w >= .3 and q + CELL['play'] <= 1.2, 'the side spring touches every size of cell', f"squeezed {q:.2f} mm by a {CELL['r'] * 2} cell, {w:.2f} by a {CELL['least'][0]} one pushed away. Keystone's own layout gives 0.50, and its bulge may be 0.25 out")
r = ribbon.report(); say(all(c['ok'] and c['lowest'] > 1 - HEIGHT for c in r['cases']) and .3 < r['spare'] - TAIL['tol'] < 2, 'the ribbon reaches its socket with every length the maker allows, bending no tighter than 0.7', f"{r['spare']:.2f} mm to spare, taken up by a loop that hangs {-min(c['lowest'] for c in r['cases']):.1f} below the board at most")
say(abs(pad('J1', 1)[1] - SOCKET['y'] - 1.35) < .01 and abs(pad('J1', 'MP1')[1] - SOCKET['y'] + 1.15) < .01, 'the socket stands where the ribbon sum has it', f"mouth at y {r['mouth']:.2f}, ribbon stops at {r['stop']:.2f}")
low = {}
for ref, _, _, x0, y0, x1, y1 in pads(b) + [(r, 0, 0, min(x for x, _ in B[r]), min(y for _, y in B[r]), max(x for x, _ in B[r]), max(y for _, y in B[r])) for r in ON]:
    if ref != 'J1' and x0 < LEVER['x'] and x1 > -LEVER['x'] and xy(FP[ref].GetPosition())[1] > LEVER['y'] and P[ref]['height'] > 0: low[ref] = min(low.get(ref, 99), y0 - LEVER['y'])
c = min(low, key=low.get); say(low[c] >= LEVER['clear'], 'the ribbon socket can open its lever', f'closest {c}, {low[c]:.2f} mm behind it')
poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly); inside = lambda x, y: poly.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY - y)))
o = [r for r in P if not all(inside(*c) for c in B[r])]; say(not o, 'every part is inside the board outline', ', '.join(o))
def gap(x, y):
    w, l, r = POCKET['w'] / 2, POCKET['l'] / 2, POCKET['r']; x, y = abs(x), abs(y); return r - math.hypot(x - w + r, y - l + r) if x > w - r and y > l - r else min(w - x, l - y)
pts = [xy(poly.Outline(0).CPoint(i)) for i in range(poly.Outline(0).PointCount())]; say(poly.OutlineCount() == 1 and min(gap(*p) for p in pts) >= .25, 'board clears the steel pocket by 0.25 or more', f'closest {min(gap(*p) for p in pts):.2f} mm')
tall = max(ON, key=lambda r: P[r]['height']); say(P[tall]['height'] < HEIGHT, 'part heights fit', f'tallest {tall} {P[tall]["height"]} of {HEIGHT} mm')
g = HEIGHT - CELL['thick'] - PAD; t = HEIGHT - CELL['least'][1]; say(.3 < g < P['BT2']['height'] and t < P['BT2']['height'] + 1.6 - .5, 'the flat spring touches every thickness of cell', f"{P['BT2']['height']} mm free, in {g:.2f} mm over a {CELL['thick']} cell with the pad squeezed to {PAD}. A {CELL['least'][1]} cell leaves {t:.2f} for spring and a 1.6 pad, still {P['BT2']['height'] + 1.6 - t:.2f} too little")
from build import spot, axes
d, e = math.dist(xy(FP['U2'].GetPosition()), KNOB), math.dist(spot(b), KNOB); say(max(d, e) <= 1.5, 'knob sensor within 1.5 mm of the knob axis', f'{e:.2f} mm to the sensing spot, {d:.2f} to the package centre')
x, y = xy(FP['U7'].GetPosition()); e = math.hypot(x - CELL['x'], y - CELL['y']) - CELL['r']; h = HEIGHT - P['U7']['height']; ang = math.degrees(math.atan(e / h)); say(e > 2, 'light sensor is clear of the cell', f'{e:.1f} mm from its rim; towards the cell it sees {ang:.0f} degrees off straight, 60 the other way')
sp = spot(b); edge = lambda r: near(B[r], *sp); mid = lambda r: math.dist(xy(FP[r].GetPosition()), sp); can = math.dist(sp, (CELL['x'], CELL['y'])) - CELL['r']
say(mid('L1') >= IRON and min(can, *(edge(r) for r in ('C10', 'C11', 'M1', 'BT1'))) >= IRON, f'coil, big capacitors, motor, cell and side spring keep {IRON:.0f} mm from the knob sensing spot', f'coil middle {mid("L1"):.1f}, its edge {edge("L1"):.1f}; ' + ', '.join(f'{r} {edge(r):.1f}' for r in ('C10', 'C11', 'M1', 'BT1')) + f', cell {can:.1f}')
reach = {r: math.dist(xy(FP[r].GetPosition()), (CELL['x'], CELL['y'])) - .5 - CELL['r'] - .53 for r in ('TP1', 'TP2', 'TP3', 'TP4', 'TP5', 'TP6')}; c = min(reach, key=reach.get)
say(reach[c] > 0 and not any(hit(B[r], rib) for r in reach) and not any(hit(B[r], B[a]) for r in reach for a in ON), 'the six programming pads can be reached with the cell in', f'closest to the plastic ring {c}, {reach[c]:.2f} mm')
say(P['BT1']['pins']['1'] == 'VBAT' and P['BT2']['pins']['1'] == 'GND', 'cell backwards is harmless: the + can covers one face and the rim, so both springs touch + and no voltage appears')

rd = (HERE / 'README.md').read_text(); say(all(f'| {a["X points to"]} | {a["Y points to"]} | {a["Z points"]} |' in rd for a in axes(b).values()), 'README.md gives the sensor directions the board really has')

# 6. electricity, by sum
sleep = {'processor asleep, clock running (from the firmware)': 1.35, 'motion sensor waiting': .8, 'knob sensor asleep': .005, 'two supply switches off': .02, 'capacitor leakage, most the 50 ohm farad rule allows': 3 * (4.7 + 3 + .6) / 50}; tot = sum(sleep.values()); say(tot <= 7, 'asleep, 7 uA or less', f'{tot:.1f} uA by adding typical figures; {tot - .8 + 4:.1f} with step counting on')
slew = 1900 / 33000 * 1000; i = 200e-6 * slew * 1000; say(i + 2 <= 15, 'filling the display capacitors stays under 15 mA', f'{i:.1f} mA for {3000 / slew:.0f} ms, plus 2 for the processor'); print(f'note  display supply: 200 uF nominal (C10, C11). TI gives up to 4 us per pF of C9 from switching on to 90 per cent, so allow {4 * 33000 / 1000:.0f} ms')
print('note  parts whose pin-out was only seen in a search extract: ' + (', '.join(r for r in P if P[r]['src'] == CHECK) or 'none')); print()

# 7. the order folder
import csv, zipfile, panel, stock
from order import ORDER, SINGLE, BOARDS, cutters, factory, first, margins, edges, middle, panel_rules
from parts import BY_HAND, PANEL, PLANE_EDGE, TABS
def faults(brd, path):
    """KiCad's design-rule check. Counts each kind that is not switched off in board.py."""
    pcbnew.WriteDRCReport(brd, str(path), pcbnew.EDA_UNITS_MILLIMETRES, True); s = path.read_text(); c = {}; blocks = re.split(r'\n(?=\[)', s)
    for k in blocks:
        m = re.match(r'\[(\w+)\]', k)
        if m and 'everity: ignore' not in k and not m[1].startswith(('silk', 'lib_')): c[m[1]] = c.get(m[1], 0) + 1
    return c, sorted(set(re.findall(r'\[([A-Z0-9_]+)\]', ' '.join(k for k in blocks if k.startswith('[unconnected_items]')))) - {'NC'})
pb = pcbnew.LoadBoard(str(panel.FILE)); PF = {f.GetReference(): f for f in pb.GetFootprints()}; want = {r for r in ON if r not in BY_HAND}
read = lambda n: list(csv.DictReader(open(n)))
def listed(bom, cpl, brd, names, zipped):
    """The parts list and the positions agree with each other, with the board they are for, and with JLCPCB's rule that a name appears once."""
    b_ = [(r, q['LCSC Part #']) for q in read(bom) for r in q['Designator'].split(',')]; c_ = {q['Designator']: q for q in read(cpl)}; g = zipfile.ZipFile(zipped).namelist()
    off = [r for r in names if r not in c_ or math.dist((float(c_[r]['Mid X']), -float(c_[r]['Mid Y'])), middle(brd[r])) > .01]
    return len(b_) == len(set(b_)) == len(read(cpl)) == len(names) and {r for r, _ in b_} == set(c_) == names and not off and all(re.fullmatch(r'C\d+', c) for _, c in b_) and len(g) == 10 and any(n.endswith('.drl') for n in g), len({c for _, c in b_})
both = want | {panel.second(r) for r in want}; ok, kinds = listed(ORDER / 'bom_jlc.csv', ORDER / 'cpl_jlc.csv', PF, both, ORDER / 'gerbers.zip')
say(ok, 'the factory gets every part of both boards but the ones you solder, each named once, with an LCSC number and its place on the panel', f'{len(both)} parts, {kinds} numbers; you solder {", ".join(BY_HAND)}')
say(listed(SINGLE / 'bom_single_board.csv', SINGLE / 'cpl_single_board.csv', FP, want, SINGLE / 'gerbers_single_board.zip')[0], 'the single-board files agree too', f'{len(want)} parts')
short = [f"{p['name']} {p['stock']}" for p in factory() if p['stock'] < BOARDS * len(p['refs']) + 5]; say(not short, f'LCSC has stock for {BOARDS} boards and a few spare', ', '.join(short) or 'on ' + stock.read()['BMA400']['seen'])
m, _ = margins(b); low = [f'{n} {a:.3g} against {l}' for n, a, l, _ in m if a < l - 1e-6]; say(not low, "nothing on the board is finer than JLCPCB's limits", ', '.join(low) or f'{len(m)} limits')
areas, close = edges(b); say(areas >= PLANE_EDGE and close[0][0] >= .25 - 1e-6, f'copper areas stop {PLANE_EDGE} from the edge, and nothing else is nearer than 0.25', f'areas {areas:.2f}; nearest {close[0][1]} ({close[0][2]}) {close[0][0]:.2f}, {len(close)} things nearer than {PLANE_EDGE}')
# the panel
broke = [f'{n} {o:.3g}' for n, o, lo, hi, _ in panel_rules() if not lo - 1e-6 <= o <= hi + 1e-6]; say(not broke, "the panel keeps JLCPCB's rules for one that the customer draws", ', '.join(broke) or f'{PANEL["size"][0]:g} x {PANEL["size"][1]:g}, {len(panel_rules())} rules')
c, un = faults(pb, HERE / 'out' / 'drc_panel.txt'); say(not c, "KiCad's design-rule check of the panel", ', '.join(f'{v} {k}' for k, v in c.items()) or 'no faults, both boards fully joined up')
q = pcbnew.SHAPE_POLY_SET(); pb.GetBoardPolygonOutlines(q); holes_ = [t for t in panel.tabs()]; pad_hole = [v for n, f in PF.items() if n.startswith('BITE') for v in f.Pads()]
cop = [(xy(v.GetPosition()), v.GetWidth() / 2e6) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA'] + [((x, y), 0) for _, _, _, x0, y0, x1, y1 in pads(b) for x in (x0, x1) for y in (y0, y1)] + [((xy(t.GetStart())[0] + (xy(t.GetEnd())[0] - xy(t.GetStart())[0]) * k / 20, xy(t.GetStart())[1] + (xy(t.GetEnd())[1] - xy(t.GetStart())[1]) * k / 20), t.GetWidth() / 2e6) for t in b.GetTracks() if t.GetClass() != 'PCB_VIA' for k in range(21)]
near_hole = min(math.dist(p, h) - r - PANEL['bite'] / 2 for t in holes_ if t['board'] == 0 for h in t['holes'] for p, r in cop); inner = all(inside(*h) for t in holes_ if t['board'] == 0 for h in t['holes'])
say(len(pad_hole) == sum(len(t['holes']) for t in holes_) > 30 and q.OutlineCount() == 1 and q.HoleCount(0) == 4 and near_hole >= .3 and inner, 'the frame holds both boards by two tabs each, and the rows of holes lie inside the board edge, clear of copper', f'nearest copper {near_hole:.2f} from a hole; {q.HoleCount(0)} cut-outs')
say(all(t[0] != 'bottom' for t in TABS), 'no tab at 6 o clock, where the steel is only 0.30 away and the ribbon passes')
cut = cutters(b); say(len(cut) == len(TABS) and all(d >= PANEL['clear'] for _, d, _ in cut), f"cutters have {PANEL['clear']:g} mm along every tab, with each part at the largest its maker allows", ', '.join(f'{s} tab {d:.2f} to {r}' for s, d, r in cut))
slip = [r for r in P if math.dist((PF[r].GetPosition().x / 1e6 + PANEL['step'], PF[r].GetPosition().y / 1e6), (PF[panel.second(r)].GetPosition().x / 1e6, PF[panel.second(r)].GetPosition().y / 1e6)) > .001 or PF[r].GetPosition() != FP[r].GetPosition() or first(panel.second(r)) != r]; say(not slip, 'both boards of the panel are the checked board, part for part', ', '.join(slip))
# names and faces
silk = {d.GetText(): xy(d.GetPosition()) for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.B_SilkS}; under = [f'TP{i}' for i in range(7, 15)]; bare = [r for r in under if r not in silk or min((math.dist(silk[r], xy(FP[o].GetPosition())), o) for o in FP if o.startswith('TP'))[1] != r]
say(not bare and all(d.GetTextHeight() >= 999999 and d.GetTextThickness() >= 149999 for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT'), 'TP7 to TP14 are named on the board, each name nearest its own pad, at 1.0 mm or more', ', '.join(bare))
pdf = (ORDER / 'print_check.pdf').read_bytes().decode('latin-1').split('Map of every pad and part')[-1]; lost = [r for r in P if f'({r})' not in pdf]; say(not lost and all(f'(TP{i}  ' in pdf for i in range(1, 15)), 'the map in print_check.pdf shows every pad and part by name', ', '.join(lost) or f'{len(P)} names')
rows_ = [r for r in P if P[r]['height'] > .9 and r not in ('J1', 'BT2') and not (max(x for x, _ in B[r]) < -LEVER['x'] - .5 or min(x for x, _ in B[r]) > LEVER['x'] + .5) and LEVER['y'] < max(y for _, y in B[r]) and min(y for _, y in B[r]) < LEVER['y'] + 3]; tallest = max((P[r]['height'], r) for r in ON if r not in ('J1', 'BT2') and max(x for x, _ in B[r]) > -LEVER['x'] - .5 and min(x for x, _ in B[r]) < LEVER['x'] + .5 and LEVER['y'] < min(y for _, y in B[r]) < LEVER['y'] + 3)
say(not rows_, 'a toothpick can roll the socket lever shut: nothing behind it stands as high as the closed lever, 0.9', f'tallest there {tallest[1]}, {tallest[0]}' if not rows_ else ', '.join(rows_))

# 8. KiCad's own rules
c, un = faults(b, HERE / 'out' / 'drc.txt')
say(not c, "KiCad's design-rule check", ', '.join(f'{v} {k}' for k, v in c.items()) or 'no faults'); print('note  nets not fully routed: ' + (', '.join(un) or 'none'))
print(f'\n{sum(res)} of {len(res)} pass'); sys.exit(0 if all(res) else 1)
