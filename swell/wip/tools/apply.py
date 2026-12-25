#!/usr/bin/env python3
"""apply.py IN.html OUT.html feature_dir [feature_dir ...]
Each feature_dir holds patch.json: a list of {"old": str, "new": str, "why": str}. Every old must occur exactly once in the page as it is at that moment.
Replacements are inside lines, so features that touch different parts of one long line still combine."""
import sys,json
s=open(sys.argv[1],encoding='utf8').read();bad=0
for d in sys.argv[3:]:
    for i,p in enumerate(json.load(open(d+'/patch.json',encoding='utf8'))):
        n=s.count(p['old'])
        if n!=1: bad+=1;print(f'{d} patch {i}: found {n} times: {p["old"][:110]!r}');continue
        s=s.replace(p['old'],p['new'])
open(sys.argv[2],'w',encoding='utf8').write(s);print('wrote',sys.argv[2],round(len(s.encode())/1e6,3),'MB,',bad,'failed');sys.exit(bool(bad))
