"""Checks an illustrated guide: python data/check_guide.py data/stations/togi.json   The format is that of data/setup.json, see docs/STATIONS.md. sim/build_web.py and pytest run the same checks."""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def check(g, where=''):
    bad = []; say = lambda *a: bad.append(' '.join(str(x) for x in (where, *a)))
    for k in ('steps', 'sources', 'note'):
        if k not in g: say('has no', k); return bad
    for k, v in g['sources'].items():
        if len(v) != 2 or not v[1].startswith('https://'): say('source', k, 'must be [name, https address]')
    for q in g['steps']:
        need = {'id', 'name', 'kanji', 'lead', 'books', 'tools', 'method', 'numbers', 'wrong', 'care'} - set(q)
        if need: say('step', q.get('id'), 'has no', ', '.join(sorted(need))); continue
        for r in q['method']:
            if not {'do', 'why', 'check', 'b', 's'} <= set(r): say(q['id'], 'method needs do, why, check, b and s:', r.get('do', r))
        for r in q['numbers']:
            if not {'k', 'v', 'b', 's'} <= set(r): say(q['id'], 'number needs k, v, b and s:', r)
        for r in q['wrong']:
            if not {'see', 'fix'} <= set(r): say(q['id'], 'wrong needs see and fix:', r)
        for r in q['method'] + q['numbers'] + q['wrong']:
            if r.get('b', 'E') not in ('S', 'C', 'E'): say(q['id'], 'b must be S, C or E:', r)
            if r.get('b') == 'S' and not r.get('s'): say(q['id'], 'is marked S and names no source:', r.get('do') or r.get('k'))
            for k in r.get('s') or []:
                if k not in g['sources']: say(q['id'], 'names a source that is not listed:', k)
        for b in q['books']:
            if not {'img', 'cap'} <= set(b): say(q['id'], 'picture needs img and cap'); continue
            if not os.path.exists(f'{R}/web/steps/{b["img"]}.webp'): say(q['id'], 'picture is missing: web/steps/' + b['img'] + '.webp')
    if '—' in json.dumps(g, ensure_ascii=False): say('has an em dash; use a full stop or a comma')
    return bad


if __name__ == '__main__':
    for p in sys.argv[1:]:
        g = json.load(open(p, encoding='utf8')); bad = check(g, os.path.basename(p)); M = [r for q in g['steps'] for r in q.get('method', []) + q.get('numbers', [])]
        print('\n'.join(bad) or f'{os.path.basename(p)}: {len(g["steps"])} steps, {len(M)} actions and numbers, ' + ', '.join(f'{sum(r["b"] == b for r in M)} {n}' for b, n in (('S', 'sourced'), ('C', 'calculated'), ('E', 'our estimate'))))
        if bad: sys.exit(1)
