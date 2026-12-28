"""Rebuilds everything from parts.py, placement.csv and routes.json: python3 build.py
Needs KiCad 7 (kicad-cli and the pcbnew Python module), reportlab, numpy and pdfunite. New tracks: see board.py. New prices: stock.py."""
import csv, json, math, pathlib, re, shutil, subprocess, sys, tempfile
import board, lib, order, panel, ribbon, schematic, stock
from parts import P, CELL, KNOB, HEIGHT, AXES, HALL_SPOT, PAD, SPRING, TAIL, BY_HAND

HERE, OUT = lib.HERE, lib.HERE / 'out'
SEEN = '2026-12-28'
def cli(*a): subprocess.run(['kicad-cli', *map(str, a)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def parts_list():
    """One line per part number, with the price for five boards and for a hundred, from stock.csv."""
    s, g, rows = stock.read(), {}, []; t5 = t100 = 0
    for r, p in P.items():
        if p['mpn']: g.setdefault(p['mpn'], []).append(r)
    for mpn, refs in g.items():
        p, k, n = P[refs[0]], s[mpn], len(refs); a, c = float(k['usd each for 5 boards']), float(k['usd each for 100 boards']); t5 += a * n; t100 += c * n
        rows.append([' '.join(refs), n, p['value'], p['maker'], mpn, p['fp'].split(':')[1], k['lcsc'], k['jlcpcb library'], k['stock'], f'{a:.4f}', f'{c:.4f}', f'{a * n:.2f}', f'{c * n:.2f}', k['seen'], 'by hand' if refs[0] in BY_HAND else 'factory', f"{k['swap lcsc']} {k['swap']}".strip()])
    extra = [('display', 'Good Display', 'GDEY0154D67', 12.0, 9.0, "the project's own model.mjs, mid price; not on LCSC"), ('cell', 'Murata', 'CR2450X', 2.29, 1.14, 'findchips.com, tabbed version')]
    for what, maker, mpn, a, c, where in extra: rows.append([f'({what}, not on the board)', 1, what, maker, mpn, '', '', '', '', f'{a:.4f}', f'{c:.4f}', f'{a:.2f}', f'{c:.2f}', SEEN, 'you', where])
    rows += [['TOTAL on the board'] + [''] * 10 + [f'{t5:.2f}', f'{t100:.2f}', '', '', ''], ['TOTAL with display and cell'] + [''] * 10 + [f'{t5 + sum(x[3] for x in extra):.2f}', f'{t100 + sum(x[4] for x in extra):.2f}', '', '', '']]
    with open(HERE / 'parts.csv', 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['parts', 'count', 'value', 'maker', 'part number', 'footprint', 'lcsc', 'jlcpcb library', 'lcsc stock', 'usd each for 5 boards', 'usd each for 100 boards', 'usd per board at 5', 'usd per board at 100', 'seen', 'fitted by', 'if it runs out']); w.writerows(rows)
    print(f'parts.csv: {len(g)} different parts, {sum(map(len, g.values()))} fitted, ${t5:.2f} a board for five, ${t100:.2f} for a hundred, before display and cell')


def pad(b, ref, n): v = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == n).GetPosition(); return v.x / 1e6 - board.OX, board.OY - v.y / 1e6


def along(b, ref, a, z):
    (x0, y0), (x1, y1) = pad(b, ref, a), pad(b, ref, z); d = math.hypot(x1 - x0, y1 - y0); return (x1 - x0) / d, (y1 - y0) / d


def spot(b):
    """Where the knob sensor really senses, which is not the middle of its package."""
    v = b.FindFootprintByReference('U2').GetPosition(); a, c = along(b, 'U2', '1', '3'), along(b, 'U2', '6', '1')
    return v.x / 1e6 - board.OX + a[0] * HALL_SPOT['to_pin3'] + c[0] * HALL_SPOT['to_pins123'], board.OY - v.y / 1e6 + a[1] * HALL_SPOT['to_pin3'] + c[1] * HALL_SPOT['to_pins123']


def axes(b):
    word = {(1, 0): '+x (3 o clock)', (-1, 0): '-x (9 o clock)', (0, 1): '+y (12 o clock)', (0, -1): '-y (6 o clock)'}
    return {f'{r} {P[r]["mpn"]}': {'X points to': word[tuple(round(v) for v in along(b, r, *a['X']))], 'Y points to': word[tuple(round(v) for v in along(b, r, *a['Y']))], 'Z points': a['Z'], 'sign': a['sign'], 'source': a['source']} for r, a in AXES.items()}


def placement(b):
    """Where each part sits, for the case model. Contract coordinates: x right, y up, seen from the front, z below the board's underside."""
    parts = {}
    for f in b.GetFootprints():
        r = f.GetReference(); p = P[r]; w, l = p['size']; t = round(f.GetOrientationDegrees()) % 360; c = board.body(f); x, y = (sum(v[i] for v in c) / len(c) for i in (0, 1))
        if t % 180 == 90: w, l = l, w
        lean = t % 180 if t % 90 else 0
        parts[r] = dict(part=p['mpn'] or 'bare pad ' + p['value'], x=round(x, 3), y=round(y, 3), size_x=w, size_y=l, height=p['height'], turn=t, **({'round': True} if r == 'M1' else {}), **({'lean': lean} if lean else {}))
    r = ribbon.report(); path = [[round(y, 2), round(z, 2)] for y, z in r['cases'][0]['points']]
    side = dict(note='BT1 stands at an angle. Turn a size_x by size_y box counter-clockwise by lean degrees, seen from the front, about x, y', squeeze=round(CELL['r'] - math.dist((parts['BT1']['x'], parts['BT1']['y']), (CELL['x'], CELL['y'])) + P['BT1']['size'][1] / 2, 2), degrees_below_3_o_clock=SPRING['angle'])
    tail = dict(note='middle of the 0.1 film: y, and height above the underside of the board, below zero towards the back. From flat_from to the socket it is stiffened and 0.3 thick, the extra on the board side', path_y_height=path, width=[TAIL['wide'], TAIL['narrow']], wide_for=TAIL['wide_len'], flat_from=round(r['cases'][0]['flat_from'], 2), socket_mouth=round(r['mouth'], 2), end=round(r['stop'], 2), spare=round(r['spare'], 2), loop_hangs=[round(c['lowest'], 2) for c in r['cases']])
    m = xy_of(b, 'M1'); wires = dict(note='the lump where the wires leave the motor, on its far side from the board. The wires go to the two pads', x=round(m[0], 2), y=round(m[1] + 4 + 1.1, 2), size_x=2.4, size_y=2.2, below_board=[1.25, 3.4])
    d = dict(units='mm', axes='x right, y towards 12 o clock, seen from the front, 0,0 at the middle of the pocket. Parts hang from the underside of the board, towards the clear back', board=dict(note='corners in order: x, y, radius. The notch at the bottom is for the ribbon', corners=board.corners(), thick=board.THICK), cell=dict(x=CELL['x'], y=CELL['y'], diameter=24.5, thick=5.0, gap_to_board=round(HEIGHT - CELL['thick'] - PAD, 2), pad_on_back_squeezed=PAD, smallest=dict(diameter=CELL['least'][0], thick=CELL['least'][1])), side_spring=side, ribbon=tail, motor_wires=wires, knob_axis=KNOB, knob_sensing_spot=[round(v, 2) for v in spot(b)], sensor_axes=axes(b), height_available=HEIGHT, parts=dict(sorted(parts.items())))
    (OUT / 'placement.json').write_text(json.dumps(d, indent=1).replace('[\n    [\n', '[[') + '\n')


def xy_of(b, ref): return board.xy(b.FindFootprintByReference(ref).GetPosition())


def picture():
    """The underside as you would see it with the back off, and the display side."""
    for name, layers, flip in (('underside', 'B.Cu,B.Mask,B.Fab,Edge.Cuts', ['--mirror']), ('display_side', 'F.Cu,Edge.Cuts', [])):
        cli('pcb', 'export', 'svg', '--layers', layers, *flip, '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', OUT / f'{name}.svg', board.PCB)


def pages():
    """The schematic again, one block a page, each made by the same code from the same parts."""
    with tempfile.TemporaryDirectory() as d:
        one = []
        for i in range(len(schematic.BLOCKS)): f = pathlib.Path(d) / f'{i}.kicad_sch'; schematic.build(f, i); cli('sch', 'export', 'pdf', '--exclude-drawing-sheet', '-o', f.with_suffix('.pdf'), f); one.append(f.with_suffix('.pdf'))
        subprocess.run(['pdfunite', *map(str, one), str(OUT / 'schematic_pages.pdf')], check=True)


def gerbers(pcb, name):
    """The nine drawings and the drill file, in the layers JLCPCB's page for KiCad 7 asks for. The top has no paste and no lettering on the single board."""
    g = OUT / name; shutil.rmtree(g, ignore_errors=True); g.mkdir()
    cli('pcb', 'export', 'gerbers', '--subtract-soldermask', '--layers', 'F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,B.Paste,B.SilkS,Edge.Cuts', '-o', f'{g}/', pcb); cli('pcb', 'export', 'drill', '-o', f'{g}/', pcb); return g


def main():
    OUT.mkdir(exist_ok=True); lib.write_footprints(); lib.write_symbols(); schematic.build(HERE / 'watch.kicad_sch'); b = board.finish(); parts_list(); placement(b)
    cli('sch', 'export', 'pdf', '-o', OUT / 'schematic.pdf', HERE / 'watch.kicad_sch'); cli('sch', 'export', 'svg', '-o', OUT, HERE / 'watch.kicad_sch'); (OUT / 'watch.svg').replace(OUT / 'schematic.svg'); pages()
    p = panel.make(); g, h = gerbers(board.PCB, 'gerbers'), gerbers(panel.FILE, 'gerbers_panel'); cli('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'back', '-o', OUT / 'pick_and_place.csv', board.PCB)
    parts = order.files(b, p, g, h); order.sheet(b, order.ORDER / 'print_check.pdf'); order.fabrication(b, parts, order.ORDER / 'FABRICATION.md')
    try: cli('pcb', 'export', 'step', '--force', '--subst-models', '-o', OUT / 'board.step', board.PCB)
    except subprocess.CalledProcessError: print('STEP export failed')
    picture(); print('files in', OUT, 'and', order.ORDER); r = subprocess.run([sys.executable, str(HERE / 'checks.py')], capture_output=True, text=True); print(r.stdout + r.stderr); (OUT / 'checks.txt').write_text(r.stdout); return r.returncode


if __name__ == '__main__': sys.exit(main())
