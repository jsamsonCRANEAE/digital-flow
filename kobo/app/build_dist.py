"""Gather what the Windows app shows: the same workshop as web/, plus the curtain, the shelf and the fonts, so it runs with no internet."""
import os, re, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.join(HERE, '..', 'web'); OUT = os.path.join(HERE, 'dist')
shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(WEB, OUT)
shutil.copytree(os.path.join(HERE, 'fonts'), os.path.join(OUT, 'fonts'))
for f in os.listdir(os.path.join(HERE, 'desk')): shutil.copy(os.path.join(HERE, 'desk', f), OUT)
p = os.path.join(OUT, 'index.html'); s = open(p, encoding='utf8').read()
def swap(pattern, new):
    global s; s, n = re.subn(pattern, new, s, flags=re.S); assert n == 1, pattern
swap(r'<meta name="claude:search"[^>]*>\n', '')
swap(r'<link rel="stylesheet" href="https://fonts\.googleapis[^>]*>', '<link rel="stylesheet" href="fonts/fonts.css">')
swap(r'<link rel="stylesheet" href="style\.css">', '<link rel="stylesheet" href="style.css">\n<link rel="stylesheet" href="desk.css">')
swap(r'<script type="module" src="bench\.js"></script>', '<script type="module" src="desk.js"></script>\n<script type="module" src="bench.js"></script>')
open(p, 'w', encoding='utf8').write(s)
assert not re.search(r'(src|href)="https?:', s), 'the app must not load anything from the internet'
print('dist', sum(os.path.getsize(os.path.join(d, f)) for d, _, F in os.walk(OUT) for f in F) // 1024, 'KB')
