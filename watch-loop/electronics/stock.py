"""Looks up every part at JLCPCB, who fits parts from LCSC's stock: python3 stock.py   Writes stock.csv. Run it again on the day you order."""
import csv, datetime, json, re, subprocess, time
import lib
from parts import P, LCSC, SWAP

URL = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList'
AGENT = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
FILE = lib.HERE / 'stock.csv'


def look(code, tries=4):
    r = subprocess.run(['curl', '-sL', '-m', '30', '-A', AGENT, '-H', 'Content-Type: application/json', '-d', json.dumps(dict(keyword=code, currentPage=1, pageSize=5)), URL], capture_output=True, text=True).stdout
    if not r.startswith('{') and tries > 1: time.sleep(2); return look(code, tries - 1)
    c = next((x for x in json.loads(r)['data']['componentPageInfo']['list'] or [] if x['componentCode'] == code), None)
    if not c: return None
    kind = 'basic' if c['componentLibraryType'] == 'base' else 'preferred' if c['preferredComponentFlag'] else 'extended'
    return dict(model=c['componentModelEn'], maker=c['componentBrandEn'], kind=kind, stock=c['stockCount'], prices=sorted((p['startNumber'], p['productPrice']) for p in c['componentPrices']), line=line(code), least=c['leastPatchNumber'] or 0, loss=c['lossNumber'] or 0)


def line(code, tries=4):
    """Which of their assembly lines fits this part: "Economic and Standard", or "Standard Only"."""
    t = subprocess.run(['curl', '-sL', '-m', '30', '-A', AGENT, 'https://jlcpcb.com/partdetail/' + code], capture_output=True, text=True).stdout; m = re.search(r'PCBA Type(?:<[^>]*>|\s)*(Economic and Standard|Standard Only|Economic Only)', t)
    if not m and tries > 1: time.sleep(2); return line(code, tries - 1)
    return m[1] if m else 'not found'


def at(prices, n): return [p for q, p in prices if q <= n][-1] if n >= prices[0][0] else prices[0][1]


def read(): return {r['part number']: r for r in csv.DictReader(open(FILE))}


if __name__ == '__main__':
    n = {}; day = datetime.date.today().isoformat(); rows = []
    for p in P.values():
        if p['mpn']: n[p['mpn']] = n.get(p['mpn'], 0) + 1
    for mpn, count in n.items():
        c, s = look(LCSC[mpn]), SWAP.get(mpn); a = look(s[0]) if s else None
        if not c: print('NOT FOUND', mpn, LCSC[mpn]); continue
        rows.append([mpn, LCSC[mpn], c['model'], c['maker'], c['kind'], c['stock'], at(c['prices'], 5 * count), at(c['prices'], 100 * count), count, s[0] if s else '', s[1] if s else '', a['stock'] if a else '', at(a['prices'], 5 * count) if a else '', a['kind'] if a else '', day, c['line'], c['least'], c['loss']])
        print(f"{mpn:24} {LCSC[mpn]:10} {c['kind']:9} {c['line']:22} stock {c['stock']:>9}  ${rows[-1][6]:.4f} at {5 * count}, ${rows[-1][7]:.4f} at {100 * count}" + ('' if c['stock'] >= 10 * count else '   TOO FEW FOR FIVE BOARDS') + ('' if c['model'].upper().startswith(mpn.upper()) else '   name there: ' + c['model']))
    with open(FILE, 'w', newline='') as f: w = csv.writer(f, lineterminator='\n'); w.writerow(['part number', 'lcsc', 'name there', 'maker there', 'jlcpcb library', 'stock', 'usd each for 5 boards', 'usd each for 100 boards', 'per board', 'swap lcsc', 'swap', 'swap stock', 'swap usd each', 'swap library', 'seen', 'assembly line', 'least they charge', 'spares they add']); w.writerows(rows)
