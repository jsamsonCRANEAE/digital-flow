"""Rebuilds everything from parts.py, placement.csv and routes.json: python3 build.py
Needs KiCad 7 (kicad-cli and the pcbnew Python module). New tracks: see board.py."""
import csv, json, math, pathlib, re, shutil, subprocess, sys
import board, lib, schematic
from parts import P, CELL, KNOB, HEIGHT, CHECK, LAND, AXES, HALL_SPOT, BODY_OFF, PAD

HERE, OUT = lib.HERE, lib.HERE / 'out'
SEEN = '2026-12-28'
def cli(*a): subprocess.run(['kicad-cli', *map(str, a)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def parts_list():
    """One line per part number. Prices are single snapshots in US dollars."""
    g = {}
    for r, p in P.items():
        if p['mpn']: g.setdefault((p['maker'], p['mpn']), []).append(r)
    rows, t1, t100, guess = [], 0, 0, 0
    for (maker, mpn), refs in g.items():
        p = P[refs[0]]; a, c, where = p['price']; n = len(refs); t1 += a * n; t100 += c * n; guess += where == 'guess'
        rows.append([' '.join(refs), n, p['value'], maker, mpn, p['fp'].split(':')[1], f'{a:.3f}', f'{c:.3f}', f'{a * n:.2f}', f'{c * n:.2f}', 'my guess, not looked up' if where == 'guess' else where, '' if where == 'guess' else SEEN, '; '.join(x for x in (p['src'] if p['src'] == CHECK else '', LAND if LAND in p['note'] else '', 'part number from memory, check it exists' if where == 'guess' else '') if x)])
    extra = [('display', 'Good Display', 'GDEY0154D67', 12.0, 9.0, "the project's own model.mjs, mid price; price at 100 is a guess"), ('cell', 'Murata', 'CR2450X', 2.29, 1.14, 'findchips.com, tabbed version; the price at 100 is the lowest listed')]
    for what, maker, mpn, a, c, where in extra: rows.append([f'({what}, not on the board)', 1, what, maker, mpn, '', f'{a:.3f}', f'{c:.3f}', f'{a:.2f}', f'{c:.2f}', where, SEEN, '']);
    e1, e100 = sum(x[3] for x in extra), sum(x[4] for x in extra)
    rows += [['TOTAL on the board', '', '', '', '', '', '', '', f'{t1:.2f}', f'{t100:.2f}', '', '', ''], ['TOTAL with display and cell', '', '', '', '', '', '', '', f'{t1 + e1:.2f}', f'{t100 + e100:.2f}', '', '', '']]
    with open(HERE / 'parts.csv', 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['parts', 'count', 'value', 'maker', 'part number', 'footprint', 'usd each at 1', 'usd each at 100', 'usd per board at 1', 'usd per board at 100', 'price seen at', 'seen', 'still to check']); w.writerows(rows)
    print(f'parts.csv: {len(g)} different parts, {sum(map(len, g.values()))} fitted, ${t1:.2f} a board at 1, ${t100:.2f} at 100, before display and cell. {guess} prices are guesses')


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
        r = f.GetReference(); p = P[r]; v = f.GetPosition(); w, l = p['size']; t = round(f.GetOrientationDegrees()) % 360
        if t % 180: w, l = l, w
        ox, oy = BODY_OFF.get(r, (0, 0)); parts[r] = dict(part=p['mpn'] or 'bare pad ' + p['value'], x=round(v.x / 1e6 - board.OX + ox, 3), y=round(board.OY - v.y / 1e6 + oy, 3), size_x=w, size_y=l, height=p['height'], turn=t, **({'round': True} if r == 'M1' else {}))
    d = dict(units='mm', axes='x right, y towards 12 o clock, seen from the front, 0,0 at the middle of the pocket. Parts hang from the underside of the board, towards the clear back', board=dict(outline='32 x 36.3 centred on 0, 0.55, corners r 1.8; lower right corner carried down to y -18.95 for x 10.3 to 16, corner r 1.5', thick=board.THICK), cell=dict(x=CELL['x'], y=CELL['y'], diameter=24.5, thick=5.0, gap_to_board=round(HEIGHT - CELL['thick'] - PAD, 2), pad_on_back_squeezed=PAD), knob_axis=KNOB, knob_sensing_spot=[round(v, 2) for v in spot(b)], sensor_axes=axes(b), height_available=HEIGHT, parts=dict(sorted(parts.items())))
    (OUT / 'placement.json').write_text(json.dumps(d, indent=1) + '\n')


def picture():
    """The underside as you would see it with the back off, and the display side."""
    for name, layers, flip in (('underside', 'B.Cu,B.Mask,B.Fab,Edge.Cuts', ['--mirror']), ('display_side', 'F.Cu,Edge.Cuts', [])):
        cli('pcb', 'export', 'svg', '--layers', layers, *flip, '--page-size-mode', '2', '--exclude-drawing-sheet', '-o', OUT / f'{name}.svg', board.PCB)


def main():
    OUT.mkdir(exist_ok=True); lib.write_footprints(); lib.write_symbols(); schematic.build(HERE / 'watch.kicad_sch'); b = board.finish(); parts_list(); placement(b)
    cli('sch', 'export', 'pdf', '-o', OUT / 'schematic.pdf', HERE / 'watch.kicad_sch'); cli('sch', 'export', 'svg', '-o', OUT, HERE / 'watch.kicad_sch'); (OUT / 'watch.svg').replace(OUT / 'schematic.svg')
    g = OUT / 'gerbers'; shutil.rmtree(g, ignore_errors=True); g.mkdir(); cu = ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'] if board.LAYERS == 4 else ['F.Cu', 'B.Cu']
    cli('pcb', 'export', 'gerbers', '--layers', ','.join(cu + ['F.Mask', 'B.Mask', 'B.Paste', 'B.SilkS', 'Edge.Cuts']), '-o', f'{g}/', board.PCB); cli('pcb', 'export', 'drill', '-o', f'{g}/', board.PCB)
    cli('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'back', '-o', OUT / 'pick_and_place.csv', board.PCB)
    try: cli('pcb', 'export', 'step', '--force', '--subst-models', '-o', OUT / 'board.step', board.PCB)
    except subprocess.CalledProcessError: print('STEP export failed')
    picture(); print('files in', OUT); return subprocess.run([sys.executable, str(HERE / 'checks.py')]).returncode


if __name__ == '__main__': sys.exit(main())
