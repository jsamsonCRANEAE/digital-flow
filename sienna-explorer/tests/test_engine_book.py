"""The whole-engine order of work names only pieces that exist. Run: python3 -B tests/test_engine_book.py"""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'engine')
load = lambda u: json.load(open(os.path.join(D, u + '.json')))
e = load('engine')
book = {u: {p['id']: p for p in load(u)['pieces']} for u in e['units']}
bad = []
for way in ('take_apart', 'put_together'):
    named = {}
    for n, s in enumerate(e[way], 1):
        if s['step'] != n:
            bad.append(f'{way}: step {s["step"]} stands at place {n}')
        for unit, piece, qty in [(s['unit'], p, None) for p in s['pieces']] + [(b['unit'], b['piece'], b.get('qty')) for b in s['bolts'] + s.get('also', [])]:
            if piece not in book[unit]:
                bad.append(f'{way} {n}: {unit}/{piece} does not exist')
            elif qty and qty > book[unit][piece]['qty']:
                bad.append(f'{way} {n}: {qty} of {unit}/{piece}, the book has {book[unit][piece]["qty"]}')
            named.setdefault((unit, piece), 0)
    left = [f'{u}/{p}' for u in book for p in book[u] if (u, p) not in named]
    if left:
        bad.append(f'{way}: never handled: ' + ', '.join(left))
for u, count in e['units'].items():
    real = [len(book[u]), sum(p['qty'] for p in book[u].values())]
    if count != real:
        bad.append(f'{u}: the table says {count}, the book has {real}')
print('\n'.join(bad) or f'PASS {sum(map(len, book.values()))} kinds, {len(e["take_apart"])} steps apart, {len(e["put_together"])} together')
raise SystemExit(bool(bad))
