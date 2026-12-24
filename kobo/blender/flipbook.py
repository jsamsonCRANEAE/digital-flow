"""Pack the frames of each cutting step into one sprite sheet, 4 across, and four stills for docs/cutting. flipbook.py <frames dir> <web/steps dir>"""
import sys, os, glob, re
from PIL import Image
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); books = {}
for f in sorted(glob.glob(f'{src}/*.jpg')): books.setdefault(re.match(r'(.+)_\d+$', os.path.basename(f)[:-4]).group(1), []).append(f)
for name, fs in books.items():
    im = [Image.open(f).convert('RGB') for f in fs]; w, h = im[0].size; sheet = Image.new('RGB', (4 * w, -(-len(im) // 4) * h))
    for i, m in enumerate(im): sheet.paste(m, (i % 4 * w, i // 4 * h))
    sheet.save(f'{out}/{name}.webp', quality=74, method=5); print(name, len(im), sheet.size, os.path.getsize(f'{out}/{name}.webp') // 1024, 'KB')
    q = [im[round(k * (len(im) - 1) / 3)] for k in range(4)]; still = Image.new('RGB', (2 * w + 6, 2 * h + 6), 'white'); d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'cutting'); os.makedirs(d, exist_ok=True)
    for i, m in enumerate(q): still.paste(m, (i % 2 * (w + 6), i // 2 * (h + 6)))
    still.save(f'{d}/{name}.jpg', quality=82, optimize=True)
