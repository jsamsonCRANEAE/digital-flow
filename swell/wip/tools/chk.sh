#!/bin/bash
# syntax check of a page's script: chk.sh page.html
python3 - "$1" <<'P'
import sys,subprocess,tempfile,os
s=open(sys.argv[1],encoding='utf8').read();i=s.rindex('<script>')+8
f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False);f.write('\n'*s.count('\n',0,i)+s[i:s.rindex('</script>')]);f.close()
r=subprocess.run(['node','--check',f.name],capture_output=True,text=True);print('syntax ok' if r.returncode==0 else r.stderr[:1500].replace(f.name,sys.argv[1]));os.unlink(f.name);sys.exit(r.returncode)
P
