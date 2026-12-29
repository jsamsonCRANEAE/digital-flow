"""One parts list for the whole watch. Reads the engineers' own files, so it cannot drift from them.
Run: python3 bom/make.py   Writes bom/watch_bom.xlsx (four tabs, live totals) and bom/to_buy.csv"""
import csv, json, pathlib, re, subprocess
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
HERE = pathlib.Path(__file__).parent; ROOT = HERE.parent
def rows(p):
    r = list(csv.DictReader(open(ROOT / p, newline=''))); assert all(None not in x and None not in x.values() for x in r), p + ': a row has the wrong number of columns'; return r
num = lambda s: float(re.search(r'[\d.]+', str(s)).group()) if re.search(r'\d', str(s or '')) else None
STAGES = ['1 On your desk', '2 Plastic case', '3 Your own board', '4 Steel case', '5 Finished watch']
buy = []                                                                                            # stage, item, exactly what, how many to buy, price each, seller, link, is the price seen, check this first
def add(stage, item, spec, qty, price, seller, link='', seen=False, check='', kind='Part'): buy.append([STAGES[stage - 1], kind, item, spec, qty, price, seller, link, seen if isinstance(seen, str) else 'Seen 2026-12-28' if seen else 'Guess', check])

carts, extra, plastic = json.loads(subprocess.run(['node', '--input-type=module', '-e', "import('./book/bench.mjs').then(m => console.log(JSON.stringify([m.CARTS, m.EXTRA, m.PLASTIC])))"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
for shop, items in carts:
    for key, name, qty, price, link, note, seen in items: add(1, name, note or 'As named', qty, price, shop, link, seen)
for key, name, qty, price, note in extra: add(1, name, note, qty, price, 'Any shop', '', False, 'Skip it if you own one', 'Tool' if key == 'meter' else 'Part')
for key, name, qty, price, shop, link, seen, note in plastic: add(2, name, note, qty, price, shop, link, seen)
N, FEES, BARE, POST = 4, 120.25, 45, 60                                                              # electronics/order/FABRICATION.md: two fitted panels of two boards
add(3, 'Four boards: assembly fees', 'JLCPCB Standard assembly, bottom side, 0.8 mm, two panels fitted. Files in folder 3', 1, FEES, 'JLCPCB', 'https://jlcpcb.com/help/article/pcb-assembly-price', True, 'Do the paper check first')
add(3, 'Four boards: parts they fit', 'From bom_jlc.csv, with the spares they add', 1, 117.30, 'JLCPCB / LCSC', '', True, 'Only 16 processors were left. The motion sensor is $59 of this')
add(3, 'Five bare panels, gold finish', '87 x 72 mm, 4 layers, two boards in each', 1, BARE, 'JLCPCB', '', False, 'Could be $30 to $60. Their quote page could not be read')
add(3, 'Post and duty on the boards', 'Depends on the day', 1, POST, 'JLCPCB')
add(3, 'Vibration motor for the boards', 'Vybronics VG0832013D. You solder it', N, 3.62, 'DigiKey', 'https://www.digikey.com/en/products/detail/vybronics-inc/VG0832013D/9974290', True)
add(3, 'Side spring for the cell', 'Keystone 110. You solder it', N, .27, 'DigiKey, 4499205', '', True)
add(3, 'Two AA cells in a holder, and resistors of 10, 100 and 1000 ohm', 'Safe first power without a bench supply, and to empty the display supply', 1, 7, 'Any shop', '', False, 'Skip the cells if you own a supply with a current limit. You still need the 1000 ohm', 'Tool')
add(3, 'Thin wire, flush cutters, magnifier', 'To cut the boards out and wire the programmer', 1, 18, 'Any shop', '', False, 'Skip it if you own one', 'Tool')
add(3, 'Programmer', 'STLINK-V3MINIE. It also carries the text the board prints. The test board from stage 1 can only program itself', 1, 11.74, 'DigiKey, seen on findchips.com', 'https://www.findchips.com/detail/STLINK-V3MINIE/STMicroelectronics', True, '', 'Tool')
add(3, 'Meter that reads microamps', 'For example Nordic PPK2. Skip it if you own one', 1, 107.30, 'DigiKey', 'https://www.digikey.com/en/products/detail/nordic-semiconductor-asa/NRF-PPK2/13557476', True, '', 'Tool')
CASE_SKIP = {'Ring magnet': 'bought in stage 1', 'Strap': 'bought in stage 2', 'Spring bars': 'bought in stage 2', 'Knob screw': 'in the M2 set from stage 2', 'M2 nuts': 'in the M2 set from stage 2', 'Printing resin or PETG': None}
for r in rows('mechanical/parts.csv'):
    if not num(r['needed_for_one_watch']) or r['item'] in CASE_SKIP and CASE_SKIP[r['item']]: continue
    note = '; '.join(t.strip() for t in re.split(r'[;]', r['status']) if t.strip() and not re.match(r'(guess|price (seen|a guess)|size seen|check)$', t.strip(), re.I)); note = re.sub(r'^(guess|price seen)[.,]?\s*', '', note, flags=re.I)
    add(3 if r['item'].startswith('Very soft foam') else 4, r['item'], f"{r['spec']}. Sold as: {r['pack_you_must_buy']}", 1, num(r['pack_price_usd']), r['where_seen'] if r['where_seen'] != '-' else 'Any shop', '', 'price seen' in r['status'], note)
for r in rows('mechanical/tools.csv'):
    if 'have' in r['buy_or_have'] and 'must' not in r['buy_or_have'] or '3D printer' in r['tool'] or 'optional, not needed' in r['buy_or_have']: continue                       # already owned, or paid for in stage 2
    if not num(r['price_usd_guess']): r['price_usd_guess'] = re.search(r'guess \$(\d+)', r['buy_or_have']).group(1)
    add(4, r['tool'], r['for'] or 'Case work', 1, num(r['price_usd_guess']), 'Any tool shop', '', False, 'Skip it if you own one' if 'common' in r['buy_or_have'] else ('Not optional when you spray' if 'not optional' in r['buy_or_have'] else ''), 'Tool')
add(5, 'Spare display', 'GDEY0154D67', 1, 5.98, 'Good Display shop', 'https://www.buy-lcd.com/products/154-inch-electronic-paper-display-200x200-partial-refresh-digital-price-tags-sreen-gdey0154d67', True)

wb = Workbook(); GREY = PatternFill('solid', fgColor='F3F3F3'); INPUT = Font(color='1155CC'); BOLD = Font(bold=True); wrap = Alignment(wrap_text=True, vertical='top')
def table(ws, top, head, body, widths, wraps=()):
    for c, h in enumerate(head, 1): x = ws.cell(top, c, h); x.fill = GREY; x.font = BOLD; x.alignment = wrap
    for r, line in enumerate(body, top + 1):
        for c, v in enumerate(line, 1): x = ws.cell(r, c, v); x.alignment = Alignment(wrap_text=c in wraps, vertical='top')
    for c, w in enumerate(widths): ws.column_dimensions[chr(65 + c)].width = w
    ws.auto_filter.ref = f"A{top}:{chr(64 + len(head))}{top + len(body)}"; ws.freeze_panes = ws.cell(top + 1, 1)
ws = wb.active; ws.title = 'To buy'; top = len(STAGES) + 5; last = top + len(buy)
ws['A1'] = 'Everything to buy, stage by stage'; ws['A1'].font = Font(bold=True, size=14); ws['B2'], ws['C2'] = 'Total', 'Still to buy'
for k, s in enumerate(STAGES + ['All stages']):
    r = 3 + k; ws.cell(r, 1, s); end = k == len(STAGES)
    ws.cell(r, 2, f'=SUM(B3:B{r - 1})' if end else f'=SUMIFS(G{top + 1}:G{last},B{top + 1}:B{last},A{r})'); ws.cell(r, 3, f'=SUM(C3:C{r - 1})' if end else f'=SUMIFS(G{top + 1}:G{last},B{top + 1}:B{last},A{r},A{top + 1}:A{last},"To buy")')
    for c in (1, 2, 3): ws.cell(r, c).font = BOLD if end else Font()
    for c in (2, 3): ws.cell(r, c).number_format = '$#,##0'
for c in 'BC': ws[c + '2'].font = BOLD
table(ws, top, ['Status', 'Stage', 'Item', 'Exactly what', 'How many', 'Price each', 'Cost', 'Where', 'Price', 'Check first', 'Part or tool', 'Link'],
      [['To buy', b[0], b[2], b[3], b[4], b[5], f'=E{top + 1 + i}*F{top + 1 + i}', b[6], b[8], b[9], b[1], b[7]] for i, b in enumerate(buy)], [17, 18, 30, 46, 10, 11, 11, 32, 17, 36, 12, 40], (3, 4, 8, 10))
for r in range(top + 1, last + 1):
    for c in (5, 6): ws.cell(r, c).font = INPUT
    for c in (6, 7): ws.cell(r, c).number_format = '$#,##0.00'
    if ws.cell(r, 12).value: ws.cell(r, 12).hyperlink = ws.cell(r, 12).value
dv = DataValidation(type='list', formula1='"To buy,Ordered,Got it,Have it already"'); ws.add_data_validation(dv); dv.add(f'A{top + 1}:A{last}')

board = [r for r in rows('electronics/parts.csv') if num(r['count']) and not r['parts'].startswith(('TOTAL', '('))]; bs = wb.create_sheet('Circuit board')
bs['A1'] = 'Every part on one circuit board. Prices are for a small run'; bs['A1'].font = Font(bold=True, size=14)
table(bs, 3, ['Places on the board', 'Count', 'What it is', 'Maker', 'Part number', 'LCSC number', 'In stock', 'Price each', 'Cost', 'Fitted by', 'If it runs out'],
      [[r['parts'], int(num(r['count'])), r['value'], r['maker'], r['part number'], r['lcsc'], int(num(r['lcsc stock']) or 0), num(r['usd each for 5 boards']), f'=B{4 + i}*H{4 + i}', r['fitted by'], r['if it runs out']] for i, r in enumerate(board)], [28, 8, 24, 16, 26, 14, 12, 11, 11, 12, 48], (1, 11))
n = 3 + len(board); bs.cell(n + 2, 1, 'One board').font = BOLD; bs.cell(n + 2, 9, f'=SUM(I4:I{n})').font = BOLD
for r in list(range(4, n + 1)) + [n + 2]:
    for c in (8, 9): bs.cell(r, c).number_format = '$#,##0.00'

cut = [r for r in rows('mechanical/order/order.csv') if int(r['order'])]; cs = wb.create_sheet('Cut parts'); cs['A1'] = 'Flat parts to send to a laser cutter. Sizes in millimetres'; cs['A1'].font = Font(bold=True, size=14)
table(cs, 3, ['Part', 'Order', 'For one watch', 'Material', 'Thickness, mm', 'Thickness, inch', 'Outside size', 'Tapping', 'Finish', 'File'],
      [[r['part'], int(r['order']), int(r['needed_for_one']), r['material'], float(r['thickness_mm']), float(r['menu_thickness_inch']), r['size_mm'], r['tapping'], r['finishing'], r['file']] for r in cut], [36, 8, 10, 20, 12, 12, 18, 28, 36, 44], (1, 8, 9))

os_ = wb.create_sheet('One watch'); os_['A1'] = 'What one more watch uses up, once you own the packs and tools'; os_['A1'].font = Font(bold=True, size=14); fee = (FEES + BARE + POST) / N
one = [['Circuit board, parts', "='Circuit board'!I%d" % (n + 2), 'At small-run prices'], ['Circuit board, making it', round(fee, 2), 'Fees, bare boards, post and duty, shared by four'], ['Display', 5.98, 'Shop price seen 2026-12-28'], ['Coin cell', 2.29, 'Price seen for a tabbed one']] + [['Case: ' + r['item'], num(r['share_one_watch_uses_usd']), 'Share of a pack' + ('' if 'price seen' in r['status'] else '. Price is a guess')] for r in rows('mechanical/parts.csv') if num(r['share_one_watch_uses_usd'])]
table(os_, 3, ['What', 'Cost', 'Note'], one, [40, 12, 56], (3,)); e = 3 + len(one); os_.cell(e + 2, 1, 'Parts in one watch').font = BOLD; os_.cell(e + 2, 2, f'=SUM(B4:B{e})').font = BOLD; os_.cell(e + 2, 3, 'About 27 hours of your work on the first one, not counted')
for r in list(range(4, e + 1)) + [e + 2]: os_.cell(r, 2).number_format = '$#,##0.00'
wb.save(HERE / 'watch_bom.xlsx')
with open(HERE / 'to_buy.csv', 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['stage', 'kind', 'item', 'exactly what', 'how many', 'usd each', 'where', 'link', 'price', 'check first']); w.writerows(buy)
assert all(b[4] and b[5] for b in buy), [b[2] for b in buy if not (b[4] and b[5])]
tot = {s: round(sum(b[4] * b[5] for b in buy if b[0] == s)) for s in STAGES}; print(len(buy), 'lines to buy', tot, 'all', sum(tot.values()), '|', len(board), 'kinds of part on the board |', len(cut), 'cut files')
