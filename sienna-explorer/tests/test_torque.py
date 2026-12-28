"""The torques on the van's parts say the same as the engine bench, bolt by bolt. Run: python3 -B tests/test_torque.py [all]
engine_van.py names the bench bolts behind each group of fasteners of a van part (HOLD); the bench has a torque and Toyota's page for each step."""
import ast, json, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
load = lambda f: json.load(open(os.path.join(R, 'web/assets', f), encoding='utf-8'))
src = ast.parse(open(os.path.join(R, 'blender/engine_van.py'), encoding='utf-8').read())
HOLD = eval(compile(ast.Expression(next(n.value for n in src.body if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'HOLD')), 'HOLD', 'eval'), {'range': range})
S, bench = load('service.json')['parts'], {}
for a in load('lab.json')['asm']:
    for s in a['steps']:
        for i, _ in s['p']:
            if s.get('torque'):
                bench.setdefault(i, []).append((s['torque'], s.get('src', ''), s['do']))
said = lambda t: {float(x) for w in t for x in ([w] if not isinstance(w, str) else re.findall(r'[\d.]+(?= for )', w))}               # '20', or '8 for the 10 mm heads'
turn = lambda t: next((int(x) for w in t if isinstance(w, str) for x in re.findall(r'then (\d+) degrees', w)), None)
bad, same, only = [], 0, []
for k, line in HOLD.items():
    G = [g for g in S.get(k, {}).get('fx', []) if g.get('k') in ('hex', 'nut', 'lug', 'flare')]
    for g, ids in zip(G, [q for q in line.split(';') if '@' not in q]):
        tq = g.get('tq') or S[k].get('tq')
        for i in re.findall(r'[a-z_]\w*', ids.split('>')[0]):
            B = bench.get(i, [])
            if not B:
                continue
            if not tq:
                only.append(f'{k}: {i} has {B[0][0]} on the bench ({B[0][1]}), nothing on the van')
            elif not any(tq[1] in said(t) and turn(t) == (tq[2] if len(tq) > 2 else None) for t, _, _ in B):
                bad.append(f'{k}: {i} is {tq[1:]} on the van and {[t for t, _, _ in B]} on the bench ({B[0][1]})')
            else:
                same += 1
if 'all' in sys.argv:
    print('\n'.join(only))
print('\n'.join('FAIL ' + b for b in bad) or f'PASS {same} kinds of bolts have the same torque on the van and on the bench' + (f', {len(only)} only on the bench' if only else ''))
raise SystemExit(bool(bad))
