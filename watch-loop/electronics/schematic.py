"""Draws watch.kicad_sch from parts.py. One A3 sheet, six blocks. Every pin gets a short wire and the name of its net."""
import lib
from lib import Q, dump, kids, uid
from parts import P, WHY_OPEN, CHECK

ROOT = uid('sheet')
BLOCKS = [('1  Processor', 12, 14, 132, 128), ('2  Cell contacts and bus pull-ups', 136, 14, 230, 60), ('3  Sensors', 136, 64, 270, 128), ('4  Vibration motor. Switched off when not in use', 274, 14, 408, 128),
          ('5  Display. The booster makes +20 V and -20 V from the cell', 12, 132, 316, 250), ('6  Test pads', 320, 132, 408, 236)]
AT = dict(C29=(244, 90), C27=(60, 172), C28=(316, 52), U1=(62, 56), C1=(24, 114), C2=(38, 114), C3=(52, 114), C4=(66, 114), C5=(80, 114), C6=(94, 114), R1=(108, 114), Y1=(112, 78), C7=(102, 92), C8=(122, 92),
          BT1=(152, 26), BT2=(152, 40), R2=(178, 40), R3=(192, 40), U2=(164, 76), C21=(192, 76), U3=(164, 106), C22=(192, 108), C23=(206, 108), U7=(234, 78), R7=(258, 90),
          U6=(300, 32), C24=(330, 30), R8=(284, 52), U4=(358, 54), C25=(384, 32), C26=(398, 32), Q2=(290, 82), Q3=(316, 82), R9=(346, 92), R10=(362, 92), M1=(390, 80),
          U5=(40, 150), C9=(72, 148), R4=(24, 172), C10=(88, 148), C11=(102, 148), C12=(116, 148), L1=(152, 152), Q1=(146, 182), R5=(176, 178), R6=(122, 182), D1=(184, 152), D2=(216, 152), D3=(216, 172), C13=(200, 192),
          C14=(136, 216), C15=(154, 216), C16=(172, 216), C17=(190, 216), C18=(208, 216), C19=(226, 216), C20=(244, 216), J1=(296, 184))
for i in range(14): AT[f'TP{i + 1}'] = (332 + 20 * (i % 4), 150 + 22 * (i // 4))
NOTES = [(16, 242, 'EPD_ON high: C9 slows the switch, so C10 and C11 fill at about 12 mA. Full supply comes within 126 ms. Wait 140 ms before talking to the display.\\nWith EPD_ON low, hold every EPD_ line low or floating, or the display is fed through its signal pins.'),
         (278, 122, 'Q2 and Q3 let the bus reach the motor driver only while VBUZZ is on.\\nKeep the drive near 0.6 V rms: full drive would pull about 44 mA from the cell.'),
         (140, 56, 'Cell in backwards: both contacts touch the + can, so nothing flows.')]
# What each block does, for the readable copy with one block a page
SAY = ['The brain. It sleeps nearly all the time, with only its clock running off the small crystal Y1, and wakes for the minute, a turn of the knob or a tap. The capacitors keep its supply steady; TP3 to TP5 load its program.',
       'Two springs carry the coin cell: BT1 presses on its rim for plus, BT2 on its small face for minus. R2 and R3 hold the two-wire bus up when nobody is talking.',
       'U2 feels the magnet in the knob, through steel and glass. U3 feels wrist movement and taps. U7 reads light flashed from a phone; it only gets power while LIGHT_ON is high.',
       'A small motor for silent alarms, with its own driver U4. U6 cuts its power completely when it is not in use, and Q2 and Q3 then cut it off the bus.',
       'The e-ink display draws nothing between pictures. For a new one, U5 slowly fills C10 and C11, which then feed the bursts that L1, Q1 and the diodes need to make plus and minus 20 V. The cell never sees those bursts.',
       'Bare gold or tin pads for a meter or a programmer. TP1 to TP6 can be reached with the cell in; the others lie under it.']
g = lambda v: round(round(v / 1.27) * 1.27, 2)
eff = lambda just='', size=1.27: ['effects', ['font', ['size', size, size]]] + ([['justify'] + just.split()] if just else [])
hide = ['effects', ['font', ['size', 1.27, 1.27]], 'hide']


def build(path, page=None):
    """The whole schematic on one sheet or, with page, one block of it on a sheet of its own size."""
    used, body, n = {}, [], 0
    name, bx0, by0, bx1, by1 = BLOCKS[page] if page is not None else ('', 0, 0, 0, 0); mx, my = (g(8 - bx0), g(26 - by0)) if name else (0, 0); on = lambda x, y: not name or (bx0 <= x <= bx1 and by0 <= y <= by1)
    def place(sym, ref, x, y, value, props, pinlist, ref_at, val_at, just=''):
        used[sym] = lib.symbol(sym); hidden = ref.startswith('#')
        node = ['symbol', ['lib_id', Q(sym)], ['at', x, y, 0], ['unit', 1], ['in_bom', 'no' if hidden or ref.startswith('TP') else 'yes'], ['on_board', 'yes'], ['dnp', 'no'], ['uuid', uid(ref)],
                ['property', Q('Reference'), Q(ref), ['at', *ref_at, 0], hide if hidden else eff(just)], ['property', Q('Value'), Q(value), ['at', *val_at, 0], eff(just, 1.0)]]
        node += [['property', Q(k), Q(v), ['at', x, y, 0], hide] for k, v in props.items()] + [['pin', Q(p), ['uuid', uid(f'{ref}.{p}')]] for p in pinlist]
        body.append(node + [['instances', ['project', Q('watch'), ['path', Q('/' + ROOT), ['reference', Q(ref)], ['unit', 1]]]]])
    for ref, p in P.items():
        if not on(*AT[ref]): continue
        x, y = g(AT[ref][0] + mx), g(AT[ref][1] + my); pn = lib.pins(p['sym']); xs, ys = [v[0] for v in pn.values()], [v[1] for v in pn.values()]; tall = len(pn) == 2 and abs(xs[0] - xs[1]) < .1
        if tall: ra, va, j = (g(x + 2.54), y - 1.27), (g(x + 2.54), y + 1.27), 'left'
        elif ref[0] == 'Q': ra, va, j = (x + 5.08, y - 1.27), (x + 5.08, y + 1.27), 'left'
        elif ref.startswith('TP'): ra, va, j = (x + 2.54, y - 3.81), (x + 2.54, y - 1.27), 'left'
        else: top, bot = max(ys), min(ys); ra, va, j = (x - (7.62 if any(v[2] in (90, 270) for v in pn.values()) else 0), round(y - top - (2.54 if any(v[2] in (90, 270) for v in pn.values()) else 5.08), 2)), (x + (11.43 if any(v[2] == 90 for v in pn.values()) else 0), round(y - bot + (0 if any(v[2] == 90 for v in pn.values()) else 5.08), 2)), ''
        note = '; '.join(t for t in (p['src'] if p['src'] in (CHECK,) else '', p['note']) if t)
        place(p['sym'], ref, x, y, p['value'], {'Footprint': p['fp'], 'Datasheet': '', 'Maker': p['maker'], 'Part number': p['mpn'], 'Note': note}, list(p['pins']), ra, va, j)
        assert set(pn) == set(p['pins']) or ref == 'J1' and set(pn) == set(p['pins']), (ref, set(pn) ^ set(p['pins']))
        done = {}
        for pin, net in p['pins'].items():
            px, py, a = pn[pin]; X, Y = round(x + px, 2), round(y - py, 2)
            if (X, Y) in done: assert done[X, Y] == net; continue
            done[X, Y] = net
            if not net: assert (ref, int(pin)) in WHY_OPEN; body.append(['no_connect', ['at', X, Y], ['uuid', uid(f'{ref}.{pin}.nc')]]); continue
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(a)]; L = 2.54; ex, ey = round(X + dx * L, 2), round(Y + dy * L, 2)
            body.append(['wire', ['pts', ['xy', X, Y], ['xy', ex, ey]], ['stroke', ['width', 0], ['type', 'default']], ['uuid', uid(f'{ref}.{pin}.w')]])
            if net == 'GND' and dy == 1: n += 1; place('power:GND', f'#PWR{n:03d}', ex, ey, 'GND', {'Footprint': '', 'Datasheet': ''}, ['1'], (ex, ey + 6.35), (ex, ey + 3.81))
            else: rot = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[dx, dy]; body.append(['global_label', Q(net), ['shape', 'passive'], ['at', ex, ey, rot], eff('right' if rot in (180, 270) else 'left', 1.0), ['uuid', uid(f'{ref}.{pin}.l')]])
    for t, x0, y0, x1, y1 in BLOCKS:
        if not on(x0, y0) or not on(x1, y1): continue
        x0, y0, x1, y1 = x0 + mx, y0 + my, x1 + mx, y1 + my
        body.append(['rectangle', ['start', x0, y0], ['end', x1, y1], ['stroke', ['width', .15], ['type', 'default']], ['fill', ['type', 'none']], ['uuid', uid('b' + t)]]); body.append(['text', Q(t), ['at', x0 + 2, y0 + 4, 0], eff('left bottom', 2.0), ['uuid', uid('t' + t)]])
    if name:
        lines, w = [''], int((bx1 - bx0 + 4) / 1.45)
        for word in SAY[page].split(): lines = lines + [word] if len(lines[-1]) + len(word) + 1 > w else lines[:-1] + [(lines[-1] + ' ' + word).strip()]
        body.append(['text', Q('\\n'.join(lines)), ['at', 8, 21, 0], eff('left bottom', 1.7), ['uuid', uid('say' + name)]])
    for x, y, t in NOTES:
        if on(x, y): body.append(['text', Q(t), ['at', x + mx, y + my, 0], eff('left bottom', 1.3), ['uuid', uid('n' + t)]])
    libs = ['lib_symbols'] + list(used.values())
    head = ['kicad_sch', ['version', 20230121], ['generator', 'watch'], ['uuid', ROOT], ['paper', Q('User'), round(bx1 - bx0 + 16, 2), round(by1 - by0 + 34, 2)] if name else ['paper', Q('A3')], ['title_block', ['title', Q('Rugged e-ink watch, main board')], ['rev', Q('B')], ['comment', 1, Q('Drawn by schematic.py from parts.py. Not built or tested.')]], libs] + body + [['sheet_instances', ['path', Q('/'), ['page', Q('1')]]]]
    path.write_text(dump(head) + '\n')


if __name__ == '__main__': build(lib.HERE / 'watch.kicad_sch')
