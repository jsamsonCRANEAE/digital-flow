"""Cut the three fonts down to the characters the workshop uses. Run only when new Japanese text is added: python make_fonts.py FOLDER, where FOLDER holds the unpacked @fontsource packages."""
import glob, io, os, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]; out = os.path.join(HERE, 'fonts'); os.makedirs(out, exist_ok=True)
used = {ord(c) for p in [*glob.glob(HERE + '/../web/*.js'), *glob.glob(HERE + '/../web/*.html'), *glob.glob(HERE + '/../web/*.css'), *glob.glob(HERE + '/desk/*')] for c in open(p, encoding='utf8').read()}
kana = set(range(0x3000, 0x3100)); east = {c for c in used if c >= 0x2e80} | kana; west = {c for c in used if 0x20 <= c < 0x2e80} | set(range(0x20, 0x250)) | set(range(0x2010, 0x2027)) | {0x20ac, 0x2122, 0x2212, 0x00d7}
css = []; lic = []
for name, family, weights in [('klee-one', 'Klee One', [400, 600]), ('shippori-mincho', 'Shippori Mincho', [500, 700]), ('zen-kaku-gothic-new', 'Zen Kaku Gothic New', [400, 500, 700])]:
    d = glob.glob(f'{src}/fontsource-{name}-*/package')[0]; lic.append(open(d + '/LICENSE', encoding='utf8').read())
    for w in weights:
        for part, want in [('latin', west), ('latin-ext', west), ('japanese', east)]:
            f = TTFont(f'{d}/files/{name}-{part}-{w}-normal.woff2'); have = sorted(set(f.getBestCmap()) & want)
            if part == 'latin-ext': have = [c for c in have if c not in latin]
            if part == 'latin': latin = set(have)
            if not have: continue
            o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['*']; s = subset.Subsetter(o); s.populate(unicodes=have); s.subset(f); f.flavor = 'woff2'; b = io.BytesIO(); f.save(b); fn = f'{name}-{w}-{part}.woff2'; open(f'{out}/{fn}', 'wb').write(b.getvalue())
            runs = []; [runs[-1].__setitem__(1, c) if runs and c == runs[-1][1] + 1 else runs.append([c, c]) for c in have]
            css.append(f"@font-face {{ font-family: '{family}'; font-weight: {w}; font-display: block; src: url({fn}) format('woff2'); unicode-range: {', '.join(f'U+{a:X}' if a == b else f'U+{a:X}-{b:X}' for a, b in runs)}; }}")
            if part == 'japanese': miss = east - set(have) - kana; print(family, w, len(have), 'glyphs; missing', ''.join(map(chr, sorted(miss))) or 'none')
open(out + '/fonts.css', 'w').write('\n'.join(css) + '\n'); open(out + '/LICENSE.txt', 'w', encoding='utf8').write('\n\n----------------------------------------\n\n'.join(lic))
