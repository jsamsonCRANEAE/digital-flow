"""The folder of plans and guides that goes with the app: drawings, parts list, and the written guides as pages any browser opens. Needs the markdown package."""
import os, re, shutil, markdown
HERE = os.path.dirname(os.path.abspath(__file__)); K = os.path.join(HERE, '..'); OUT = os.path.join(HERE, 'plans')
shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
for a, b in [('soundboard.svg', 'Soundboard, full size.svg'), ('soundboard.dxf', 'Soundboard, full size.dxf'), ('side_template.svg', 'Side template, full size.svg'), ('side_template.dxf', 'Side template, full size.dxf')]: shutil.copy(f'{K}/plan/{a}', f'{OUT}/{b}')
shutil.copy(f'{K}/shopping/garage_and_first_guitar.xlsx', f'{OUT}/Parts, tools and prices.xlsx')
CSS = 'body{font:17px/1.6 "Segoe UI",sans-serif;color:#1b1916;background:#fbf8f0;max-width:52rem;margin:2.5rem auto;padding:0 1.2rem}h1,h2,h3{font-family:Georgia,serif;line-height:1.25;color:#1c2847}h2{margin-top:2.4rem;border-top:2px solid #c9341f;padding-top:.7rem}img{max-width:100%;height:auto}table{border-collapse:collapse;display:block;overflow-x:auto}th,td{border-top:1px solid #cbbf9f;padding:.4rem .9rem .4rem 0;text-align:left;vertical-align:top}a{color:#8f2010}code{background:#efe6d0;padding:0 .25em}@media print{body{margin:0;max-width:none}}'
G = {'PROCESS.md': 'How to build it', 'CUTTING.md': 'Cutting the top and sides', 'SETUP.md': 'Finish and setup', 'BOM.md': 'What it costs', 'VERIFICATION.md': 'What has been checked'}
for md, title in G.items():
    s = open(f'{K}/docs/{md}', encoding='utf8').read()
    for m, t in G.items(): s = re.sub(rf'\]\((?:\./)?{m}', f']({t}.html'.replace(' ', '%20'), s)
    h = markdown.markdown(s, extensions=['tables', 'fenced_code', 'sane_lists', 'toc'])
    for src in set(re.findall(r'<img[^>]*src="([^"]+)"', h)):
        f = f'{K}/docs/{src}'; assert os.path.isfile(f), src; os.makedirs(f'{OUT}/pictures', exist_ok=True); n = src.replace('/', '_'); shutil.copy(f, f'{OUT}/pictures/{n}'); h = h.replace(f'src="{src}"', f'src="pictures/{n}"')
    loose = sorted({x for x in re.findall(r'href="([^"#]+)', h) if not x.startswith('http') and not x.endswith('.html')}); print(title, len(h) // 1024, 'KB', 'links to files not included:' if loose else '', *loose)
    h = re.sub(r'<a href="(?!https?:|#|[^"]*\.html)[^"]*">(.*?)</a>', r'\1', h)
    open(f'{OUT}/{title}.html', 'w', encoding='utf8').write(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{title}</title><style>{CSS}</style><body>{h}</body></html>')
open(f'{OUT}/Licences.txt', 'w', encoding='utf8').write('Kobo Workshop uses:\n\nthree.js (MIT licence)\n\n' + open(f'{K}/web/vendor/LICENSE.txt', encoding='utf8').read() + '\n\nTauri, wry, tao and other Rust libraries (MIT or Apache 2.0 licences), https://tauri.app\n\nFonts: Klee One, Shippori Mincho, Zen Kaku Gothic New (SIL Open Font License 1.1)\n\n' + open(f'{HERE}/fonts/LICENSE.txt', encoding='utf8').read())
# The uninstaller takes away exactly the files the installer put there, one by one, and leaves anything you added yourself
W = [os.path.relpath(os.path.join(d, f), OUT).replace('/', '\\') for d, _, F in os.walk(OUT) for f in F]
open(f'{HERE}/installer/plans.nsh', 'w').write('!macro PLANS_AWAY\n' + ''.join(f'  Delete "$INSTDIR\\Plans\\{w}"\n' for w in sorted(W)) + '  RMDir "$INSTDIR\\Plans\\pictures"\n  RMDir "$INSTDIR\\Plans"\n!macroend\n')
