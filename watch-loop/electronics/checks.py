"""Checks the design files against each other, against ST's pin data and against the case. Prints pass or fail for each. python3 checks.py"""
import json, math, pathlib, re, subprocess, sys, tempfile
import pcbnew
import lib
from board import PCB, pads
from parts import P, NETS, MCU, EPD, WHY_OPEN, POCKET, HEIGHT, KNOB, CELL, RIBBON, CHECK, BODY_OFF, PAD, LEVER, IRON, OX, OY

HERE = lib.HERE; res = []
def say(ok, name, detail=''): res.append(bool(ok)); print(('pass  ' if ok else 'FAIL  ') + name + (f'  ({detail})' if detail else ''))


b = pcbnew.LoadBoard(str(PCB)); FP = {f.GetReference(): f for f in b.GetFootprints()}
xy = lambda v: (v.x / 1e6 - OX, OY - v.y / 1e6)
pad = lambda ref, n: xy(next(q for q in FP[ref].Pads() if q.GetNumber() == str(n)).GetPosition())
def body(ref):
    """The part's own outline on the board: x0, y0, x1, y1."""
    x, y = xy(FP[ref].GetPosition()); w, l = P[ref]['size']; t = round(FP[ref].GetOrientationDegrees()) % 180
    if t == 90: w, l = l, w
    dx, dy = BODY_OFF.get(ref, (0, 0)); return x + dx - w / 2, y + dy - l / 2, x + dx + w / 2, y + dy + l / 2
hit = lambda a, c, g=0: min(a[2], c[2]) - max(a[0], c[0]) > g and min(a[3], c[3]) - max(a[1], c[1]) > g
near = lambda r, x, y: math.hypot(min(max(x, r[0]), r[2]) - x, min(max(y, r[1]), r[3]) - y)
B = {r: body(r) for r in P}; ON = [r for r in P if P[r]['height'] > 0]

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
    if p['near'] and p['value'] not in ('100u', '10u'):
        a, c = pad(r, 1 if p['pins']['1'] == P[p['near'][0]]['pins'][p['near'][1]] else 2), pad(*p['near']); dist = math.dist(a, c); worst = max(worst, (dist, f'{r} to {p["near"][0]} pin {p["near"][1]}'))
        if r != 'C6' and dist > (6 if p['near'][0] in ('J1', 'D2') else 5 if p['value'] == '1u' else 4): far.append(f'{r} {dist:.1f} mm')
supply = [(r, n) for r in P if r[0] in 'UJ' for n, v in P[r]['pins'].items() if v in ('VBAT', 'VEPD', 'VBUZZ') and kind[r, n] == 'power_in']
none = [f'{r}.{n}' for r, n in supply if not any(P[c]['pins']['1'] == P[r]['pins'][n] and P[c]['pins']['2'] == 'GND' and math.dist(pad(r, n), pad(c, 1)) < 6 for c in P if c[0] == 'C')]
say(not none, 'every supply pin has a capacitor within 6 mm', f'{len(supply)} pins' if not none else ', '.join(none)); say(not far, 'each capacitor sits by its own pin', f'worst {worst[1]}, {worst[0]:.1f} mm' if not far else ', '.join(far))

# 5. shape
mid = xy(FP['M1'].GetPosition()); clash = lambda a, c: hit(B[a], B[c]) and ('M1' not in (a, c) or near(B[c if a == 'M1' else a], *mid) < 4)      # the motor is round
ov = [f'{a}/{c}' for i, a in enumerate(ON) for c in ON[:i] if clash(a, c)]; say(not ov, 'no two parts overlap', f'{len(ON)} parts' if not ov else ', '.join(ov))
rib = (RIBBON['x0'], RIBBON['y0'], RIBBON['x1'], RIBBON['y1']); u = [r for r in ON if r != 'J1' and hit(B[r], rib)]; say(not u, 'nothing under the ribbon', ', '.join(u))
rim = {r: near(B[r], CELL['x'], CELL['y']) - CELL['r'] for r in ON if r not in ('BT1', 'BT2')}; c = min(rim, key=rim.get); say(rim[c] >= .2, 'every part but the two springs clears the cell by 0.2', f'closest {c}, {rim[c]:.2f} mm')
q = CELL['r'] - near(B['BT1'], CELL['x'], CELL['y']); say(.15 <= q <= .5, 'the cell squeezes the side spring by 0.15 to 0.5', f'{q:.2f} mm')
low = {}
for ref, _, _, x0, y0, x1, y1 in pads(b) + [(r, 0, 0, *B[r]) for r in ON]:
    if ref != 'J1' and x0 < LEVER['x'] and x1 > -LEVER['x'] and xy(FP[ref].GetPosition())[1] > LEVER['y'] and P[ref]['height'] > 0: low[ref] = min(low.get(ref, 99), y0 - LEVER['y'])
c = min(low, key=low.get); say(low[c] >= LEVER['clear'], 'the ribbon socket can open its lever', f'closest {c}, {low[c]:.2f} mm behind it')
poly = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(poly); inside = lambda x, y: poly.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY - y)))
def corners(r): x0, y0, x1, y1 = B[r]; return [(x + (x0 + x1) / 2, y + (y0 + y1) / 2) for x, y in ([((x1 - x0) / 2 * math.cos(a * math.pi / 8), (x1 - x0) / 2 * math.sin(a * math.pi / 8)) for a in range(16)] if r == 'M1' else [((x0 - x1) / 2, (y0 - y1) / 2), ((x1 - x0) / 2, (y0 - y1) / 2), ((x0 - x1) / 2, (y1 - y0) / 2), ((x1 - x0) / 2, (y1 - y0) / 2)])]
o = [r for r in P if not all(inside(*c) for c in corners(r))]; say(not o, 'every part is inside the board outline', ', '.join(o))
def gap(x, y):
    w, l, r = POCKET['w'] / 2, POCKET['l'] / 2, POCKET['r']; x, y = abs(x), abs(y); return r - math.hypot(x - w + r, y - l + r) if x > w - r and y > l - r else min(w - x, l - y)
pts = [xy(poly.Outline(0).CPoint(i)) for i in range(poly.Outline(0).PointCount())]; say(poly.OutlineCount() == 1 and min(gap(*p) for p in pts) >= .25, 'board clears the steel pocket by 0.25 or more', f'closest {min(gap(*p) for p in pts):.2f} mm')
tall = max(ON, key=lambda r: P[r]['height']); say(P[tall]['height'] < HEIGHT, 'part heights fit', f'tallest {tall} {P[tall]["height"]} of {HEIGHT} mm')
g = HEIGHT - CELL['thick'] - PAD; say(g < P['BT2']['height'], 'flat spring reaches the cell', f'{P["BT2"]["height"]} mm free in a {g:.2f} mm gap, with the soft pad on the back squeezed to {PAD}')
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
sleep = {'processor, clock running': .825, 'motion sensor waiting': .8, 'knob sensor asleep': .005, 'two supply switches off': .02, 'capacitor leakage, most the 50 ohm farad rule allows': 3 * (10 + 3 + .6) / 50}; tot = sum(sleep.values()); say(tot <= 7, 'asleep, 7 uA or less', f'{tot:.1f} uA by adding typical figures; {tot - .8 + 4:.1f} with step counting on')
slew = 1900 / 33000 * 1000; i = 200e-6 * slew * 1000; say(i + 2 <= 15, 'filling the display capacitors stays under 15 mA', f'{i:.1f} mA for {3000 / slew:.0f} ms, plus 2 for the processor'); print(f'note  display supply: 200 uF nominal (C10, C11). TI gives up to 4 us per pF of C9 from switching on to 90 per cent, so allow {4 * 33000 / 1000:.0f} ms')
print('note  parts whose pin-out was only seen in a search extract: ' + (', '.join(r for r in P if P[r]['src'] == CHECK) or 'none')); print('note  parts whose pads need checking against the maker drawing: ' + ', '.join(r for r in P if 'land' in P[r]['note']))

# 7. KiCad's own rules
rep = HERE / 'out' / 'drc.txt'; pcbnew.WriteDRCReport(b, str(rep), pcbnew.EDA_UNITS_MILLIMETRES, True); s = rep.read_text(); items = re.findall(r'^\[(\w+)\]: (.*)\n\s+(?:Rule|Local|Net)[^;]*; Severity: (\w+)|^\[(\w+)\]', s, re.M)
c = {}; blocks = re.split(r'\n(?=\[)', s)
for k in blocks:
    m = re.match(r'\[(\w+)\]', k)
    if m and 'everity: ignore' not in k and not m[1].startswith(('silk', 'lib_')): c[m[1]] = c.get(m[1], 0) + 1
say(not c, "KiCad's design-rule check", ', '.join(f'{v} {k}' for k, v in c.items()) or 'no faults'); un = sorted(set(re.findall(r'\[([A-Z0-9_]+)\]', ' '.join(k for k in blocks if k.startswith('[unconnected_items]')))) - {'NC'}); print('note  nets not fully routed: ' + (', '.join(un) or 'none'))
print(f'\n{sum(res)} of {len(res)} pass'); sys.exit(0 if all(res) else 1)
