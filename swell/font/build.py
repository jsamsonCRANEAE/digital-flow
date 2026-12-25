"""Prepares Swell's typeface and puts it into the page.

    pip install fonttools brotli
    python build.py [reddit-sans-latin-wght-normal.woff2]     # without a file it fetches the pinned release from npm

The letters are Reddit Sans (SIL Open Font License 1.1, see OFL.txt), chosen in a blind comparison of 35
open typefaces set in the real interface; ../RESEARCH.md has the results. Changes made here:
the weight axis is cut to 400-700, digits are all one width so counters never shift, and the sharp and flat
signs, which the original lacks, are drawn to match. A changed font must not trade on the original's name,
so this one is called Swell Text.
"""
import base64
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.varLib.instancer import instantiateVariableFont

HERE = os.path.dirname(os.path.abspath(__file__))
RELEASE = '@fontsource-variable/reddit-sans@5.3.1'
FILE = 'package/files/reddit-sans-latin-wght-normal.woff2'
LIGHT, HEAVY = 400, 700


def fetch():
    d = tempfile.mkdtemp()
    subprocess.run(['npm', 'pack', RELEASE, '--silent'], cwd=d, check=True, stdout=subprocess.DEVNULL)
    with tarfile.open(os.path.join(d, os.listdir(d)[0])) as t:
        with open(os.path.join(d, 'in.woff2'), 'wb') as f:
            f.write(t.extractfile(FILE).read())
    return os.path.join(d, 'in.woff2')


def sharp(k):
    """k runs from 0 (light) to 1 (heavy). Thin uprights, full-weight bars that rise to the right."""
    pen, v, h, W = TTGlyphPen(None), 104 + 52 * k, 168 + 74 * k, 1000
    for x, y in ((330, 0), (670, 150)):
        box(pen, [(x - v / 2, y - 60), (x - v / 2, y + 1384), (x + v / 2, y + 1384), (x + v / 2, y - 60)])
    for y in (505, 969):
        a, b, r = 110, 890, 84
        box(pen, [(a, y - r - h / 2), (a, y - r + h / 2), (b, y + r + h / 2), (b, y + r - h / 2)])
    return pen, W


def flat(k):
    """An upright and half a leaf: the bowl thins towards the point where it meets the foot."""
    pen, v = TTGlyphPen(None), 132 + 66 * k
    x, r, s = 150, 760 + 16 * k, 176 + 78 * k
    box(pen, [(x, 0), (x, 1540), (x + v, 1540), (x + v, 0)])
    pen.moveTo((x, 0))
    pen.lineTo((x, 170 + 30 * k))
    pen.lineTo((x + v, 230 + 34 * k))
    pen.qCurveTo((r - s - 34, 440), (r - s, 640))
    pen.qCurveTo((r - s, 800 - 26 * k), (440 - 26 * k, 800 - 26 * k))
    pen.qCurveTo((340, 800 - 26 * k), (x + v, 690 - 20 * k))
    pen.lineTo((x + v, 858 + 26 * k))
    pen.qCurveTo((360, 940 + 20 * k), (478, 940 + 20 * k))
    pen.qCurveTo((r, 940 + 20 * k), (r, 660))
    pen.qCurveTo((r, 380), (x + v, 78))
    pen.closePath()
    return pen, 850


def box(pen, pts):
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()


def add(font, char, name, draw):
    out = []
    for k in (0, 1):
        pen, width = draw(k)
        g = pen.glyph(round=round)
        out.append((g, width))
    (a, wa), (b, wb) = out
    a.flags[0] |= flagOverlapSimple
    font.setGlyphOrder(font.getGlyphOrder() + [name])
    font['glyf'].glyphs[name] = a
    font['glyf'].glyphOrder = font.getGlyphOrder()
    a.recalcBounds(font['glyf'])
    font['hmtx'].metrics[name] = (wa, a.xMin)
    moves = [(q[0] - p[0], q[1] - p[1]) for p, q in zip(a.coordinates, b.coordinates)]
    font['gvar'].variations[name] = [TupleVariation({'wght': (0, 1, 1)}, moves + [(0, 0), (wb - wa, 0), (0, 0), (0, 0)])]
    for t in font['cmap'].tables:
        if t.isUnicode():
            t.cmap[ord(char)] = name


def main():
    font = instantiateVariableFont(TTFont(sys.argv[1] if len(sys.argv) > 1 else fetch(), recalcTimestamp=False), {'wght': (LIGHT, LIGHT, HEAVY)})
    buf = io.BytesIO()           # saving and reading back tidies up what the narrower axis left behind
    font.save(buf)
    font = TTFont(io.BytesIO(buf.getvalue()), recalcTimestamp=False)
    # digits of one width take the place of the ordinary ones
    tab = next(r.Feature for r in font['GSUB'].table.FeatureList.FeatureRecord if r.FeatureTag == 'tnum')
    same = {}
    for i in tab.LookupListIndex:
        for st in font['GSUB'].table.LookupList.Lookup[i].SubTable:
            same.update(getattr(st, 'ExtSubTable', st).mapping)
    for t in font['cmap'].tables:
        for c in range(48, 58):
            if c in t.cmap:
                t.cmap[c] = same.get(t.cmap[c], t.cmap[c])
    opt = Options()
    opt.layout_features = ['kern', 'mark', 'mkmk', 'ccmp', 'locl']
    opt.name_IDs = ['*']
    opt.notdef_outline = True
    cut = Subsetter(opt)
    cut.populate(unicodes=[c for c in font.getBestCmap() if c >= 32])
    cut.subset(font)
    if 'HVAR' in font:           # widths then come from the outlines, which also cover the two new signs
        del font['HVAR']
    add(font, '\u266f', 'musicsharp', sharp)
    add(font, '\u266d', 'musicflat', flat)
    name = font['name']
    was = name.getDebugName(0)
    for i, s in {0: was + '. Changes for Swell: weight range, digit widths, sharp and flat signs.', 1: 'Swell Text', 3: 'Swell Text 1.0', 4: 'Swell Text', 6: 'SwellText', 16: 'Swell Text', 25: 'SwellText'}.items():
        name.removeNames(nameID=i)
        name.setName(s, i, 3, 1, 0x409)
    font.flavor = 'woff2'
    out = os.path.join(HERE, 'SwellText.woff2')
    font.save(out)
    data = base64.b64encode(open(out, 'rb').read()).decode()
    page = os.environ.get('PAGE') or os.path.join(HERE, '..', 'index.html')
    s = open(page, encoding='utf-8').read()
    s, n = re.subn(r'@font-face\{font-family:[^;]+;font-weight:[^;]+;src:url\(data:font/woff2;base64,[^)]*\)[^}]*\}',
                   f'@font-face{{font-family:"Swell Text";font-weight:{LIGHT} {HEAVY};src:url(data:font/woff2;base64,{data}) format("woff2")}}', s)
    assert n == 1, 'no font to replace in the page'
    open(page, 'w', encoding='utf-8').write(s)
    print(f'{os.path.getsize(out) / 1024:.1f} KB, {len(font.getBestCmap())} characters')


if __name__ == '__main__':
    main()
