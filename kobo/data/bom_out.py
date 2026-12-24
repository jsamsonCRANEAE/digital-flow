"""Shopping list: shopping/garage_and_first_guitar.xlsx and docs/BOM.md from data/bom.json. Totals in the sheet are live formulas."""
import json, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); B = json.load(open(f'{R}/data/bom.json'))
F = lambda **k: Font(name='Arial', size=k.pop('size', 10), **k); INK = PatternFill('solid', fgColor='1C2847'); PALE = PatternFill('solid', fgColor='EEF0F7'); YEL = PatternFill('solid', fgColor='FFFF00'); thin = Border(bottom=Side(style='hair', color='B8BCCB'))
wb = Workbook(); S = wb.active; S.title = 'Summary'; M = wb.create_sheet('Shopping list'); H = wb.create_sheet('Shops'); N = wb.create_sheet('Notes')
cols = ['Buy? (Y/N)', 'For', 'Group', 'Item', 'Spec', 'Qty', 'Low each ($)', 'High each ($)', 'Low line ($)', 'High line ($)', 'Seller', 'Local or online', 'Link', 'Price date', 'Note']
rows = [('Guitar', x) for x in B['materials']] + [('Tool' if x['needed'] != 'make' else 'Jig you make', x) for x in B['tools']]
buy = lambda k, x: 'Y' if x['in_totals'] and x['needed'] in ('essential', 'make') and x.get('tier') not in ('premium', 'kit') else 'N'
M.append(cols)
for i, (k, x) in enumerate(rows, 2):
    M.append([buy(k, x), k, x['group'], x['item'], x['spec'], x['qty'], x['unit_price_low'], x['unit_price_high'], f'=IF(A{i}="Y",F{i}*G{i},0)', f'=IF(A{i}="Y",F{i}*H{i},0)', x['vendor'], x['where'], x['url'], x['listing_date'], x['note']])
last = len(rows) + 1
for c in M[1]: c.font = F(bold=True, color='FFFFFF'); c.fill = INK; c.alignment = Alignment(wrap_text=True, vertical='center')
for r in M.iter_rows(min_row=2, max_row=last):
    for c in r: c.font = F(); c.alignment = Alignment(wrap_text=c.column in (4, 5, 11, 15), vertical='top'); c.border = thin
    r[0].fill = YEL; r[0].font = F(bold=True, color='0000FF'); r[0].alignment = Alignment(horizontal='center', vertical='top')
    for c in r[5:8]: c.font = F(color='0000FF')
    for c in r[6:10]: c.number_format = '$#,##0.00;($#,##0.00);-'
    if r[12].value: r[12].hyperlink = r[12].value; r[12].font = F(color='0563C1', underline='single'); r[12].value = r[12].value.split('/')[2].replace('www.', '')
for c, w in zip('ABCDEFGHIJKLMNO', (9, 12, 18, 34, 40, 6, 11, 11, 12, 12, 30, 11, 22, 16, 60)): M.column_dimensions[c].width = w
M.freeze_panes = 'E2'; M.auto_filter.ref = f'A1:O{last}'; dv = DataValidation(type='list', formula1='"Y,N"', allow_blank=False); M.add_data_validation(dv); dv.add(f'A2:A{last}')
S['A1'] = 'First guitar and garage setup, Seattle'; S['A1'].font = F(bold=True, size=16)
S['A2'] = 'Sapele guitar, as listed. Change Y to N on the Shopping list for anything you already own, and these totals follow.'
S['A3'] = f"Prices are web search extracts gathered {B['asof']}, not opened product pages. Check each one in the cart."
S['A5'], S['B5'] = 'Sales tax rate', B['tax_rate']; S['C5'] = 'Seattle rate to 31 Dec 2026. Change to 10.66% for purchases from 1 Jan 2027.'
S.append([]); S.append(['', 'Low', 'High', 'Middle']); names = [('The guitar itself', 'Guitar'), ('Tools and safety gear', 'Tool'), ('Jigs you make', 'Jig you make')]
for i, (n, k) in enumerate(names, 8): S.append([n] + [f"=SUMIFS('Shopping list'!{c}$2:{c}${last},'Shopping list'!$B$2:$B${last},\"{k}\")" for c in 'IJ'] + [f'=AVERAGE(B{i}:C{i})'])
S.append(['Before tax'] + [f'=SUM({c}8:{c}10)' for c in 'BCD']); S.append(['Sales tax'] + [f'={c}11*$B$5' for c in 'BCD']); S.append(['Total'] + [f'={c}11+{c}12' for c in 'BCD'])
S['A15'] = 'How to use this'; S['A16'] = 'Yellow cells are the ones to edit. Y counts the line, N leaves it out.'; S['A17'] = 'Rows start as Y for the cheaper sapele build. For Indian rosewood, set the premium rows to Y and their sapele twins to N.'
S['A18'] = 'Totals here are before any savings from gear you own. Blue numbers are typed-in prices; black numbers are formulas.'
for r in S.iter_rows(min_row=2, max_row=18):
    for c in r: c.font = F(bold=c.row in (7, 11, 13, 15) or None, color='0000FF' if c.coordinate == 'B5' else '008000' if c.row in (8, 9, 10) and c.column in (2, 3) else '000000')
S['B5'].number_format = '0.00%'; S['B5'].fill = YEL
for r in range(8, 14):
    for c in 'BCD': S[f'{c}{r}'].number_format = '$#,##0;($#,##0);-'
for c in 'ABCD': S[f'{c}7'].fill = INK; S[f'{c}7'].font = F(bold=True, color='FFFFFF'); S[f'{c}13'].fill = PALE; S[f'{c}7'].alignment = Alignment(horizontal='left' if c == 'A' else 'right')
S.column_dimensions['A'].width = 30
for c in 'BCD': S.column_dimensions[c].width = 14
H.append(['Shop', 'Area', 'Address', 'Phone', 'What for', 'Hours', 'Walk in?', 'Evidence it is open', 'Link', 'Note'])
for x in B['shops']: H.append([x['name'], x['city'], x['address'], x['phone'], x['stocks'], x['hours'], 'Yes' if x['walk_in'] else 'No', x['evidence'], x['url'], x['note']])
for c in H[1]: c.font = F(bold=True, color='FFFFFF'); c.fill = INK
for r in H.iter_rows(min_row=2):
    for c in r: c.font = F(); c.alignment = Alignment(wrap_text=True, vertical='top'); c.border = thin
for c, w in zip('ABCDEFGHIJ', (28, 20, 28, 14, 48, 24, 9, 34, 34, 40)): H.column_dimensions[c].width = w
H.freeze_panes = 'B2'; N['A1'] = 'Where these numbers come from'; N['A1'].font = F(bold=True, size=14)
for k, v in B['notes'].items():
    for t in (v if isinstance(v, list) else [v]): N.append([k.replace('_', ' ').capitalize(), t])
N.append(['Tax source', str(B['tax_source'])]); N.column_dimensions['A'].width = 24; N.column_dimensions['B'].width = 110
for r in N.iter_rows(min_row=2):
    for c in r: c.font = F(); c.alignment = Alignment(wrap_text=True, vertical='top')
S.sheet_view.showGridLines = H.sheet_view.showGridLines = N.sheet_view.showGridLines = False
M.page_setup.orientation = 'landscape'; M.page_setup.fitToWidth = 1; M.page_setup.fitToHeight = 0; M.sheet_properties.pageSetUpPr.fitToPage = True; M.print_title_rows = '1:1'
os.makedirs(f'{R}/shopping', exist_ok=True); wb.save(f'{R}/shopping/garage_and_first_guitar.xlsx')
T = B['totals']; m = lambda k: T[k]; d = lambda v: f'${v:,.0f}'
L = ['# Shopping list and cost, Seattle', '', f"Gathered {B['asof']}. Prices are **web search extracts, not opened product pages**; most have no date. Check each in the cart. Tax is {B['tax_rate'] * 100:.2f}% for Seattle (10.66% from 1 January 2027).", '', '| After tax | Low | Middle | High |', '|---|---:|---:|---:|']
for k, n in (('materials_budget', 'Parts and wood, sapele guitar'), ('materials_premium', 'Parts and wood, Indian rosewood guitar'), ('essential_tools', 'Tools for the garage'), ('shop_made_jigs', 'Jigs you make yourself'), ('first_guitar_budget', '**First guitar, sapele, everything**'), ('first_guitar_premium', '**First guitar, rosewood, everything**')):
    if k in T: L.append(f"| {n} | {d(m(k)['after_tax_low'])} | {d(m(k)['after_tax_mid'])} | {d(m(k)['after_tax_high'])} |")
L += ['', 'The workbook `shopping/garage_and_first_guitar.xlsx` recalculates when you mark what you already own.', '', '## Shops', '', '| Shop | Where | For | Open? |', '|---|---|---|---|'] + [f"| [{x['name']}]({x['url']}) | {x['address']}, {x['city']}. {x['phone']} | {x['stocks']} | {x['evidence']}. {x['note']} |" for x in B['shops']]
for t, k in (('Wood and parts', 'materials'), ('Tools', 'tools')):
    L += ['', f'## {t}', '', '| Item | Spec | Qty | Each | Seller | |', '|---|---|---:|---:|---|---|']
    for x in B[k]: L.append(f"| {x['item']} | {x['spec']} | {x['qty']} | {'$%.2f' % x['unit_price_low'] + ('' if x['unit_price_low'] == x['unit_price_high'] else '–%.2f' % x['unit_price_high'])} | " + (f"[{x['vendor']}]({x['url']})" if x['url'] else x['vendor'] or 'our estimate') + f" | {x['needed']}{'' if x['in_totals'] else ', not in total'} |")
L += ['', B['notes']['cutting_your_own']]
open(f'{R}/docs/BOM.md', 'w').write('\n'.join(L) + '\n')
