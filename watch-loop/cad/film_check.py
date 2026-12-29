# Checks the drawn frames before they are joined: python film_check.py FRAMES_DIR   Exit 1 if anything is wrong.
# Three faults it looks for: a missing or wrong-size frame, one frame that does not match its neighbours, and a part that lost its
# light and went black (this can last several frames in a row, so it is found by the jump in black, not by comparing neighbours).
import sys, os
from multiprocessing import Pool
from PIL import Image; import numpy as np
D = sys.argv[1]; FIRST, LAST = 6, 278
def rd(n):
    p = f'{D}/{n:04d}.png'
    if not os.path.exists(p): return n, None, None, None
    im = Image.open(p).convert('RGB'); s = im.reduce(max(1, im.width // 540)); return n, im.size, np.asarray(s.resize((108, 192)), float), 100 * (np.asarray(s).max(2) < 4).mean()
if __name__ == '__main__':
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as p: R = p.map(rd, range(FIRST, LAST + 1))
    gone = [r[0] for r in R if r[1] is None]; R = [r for r in R if r[1]]; size = max({r[1] for r in R}, key=[r[1] for r in R].count); wrong = [r[0] for r in R if r[1] != size]
    d = lambda i, j: np.abs(R[i][2] - R[j][2]).mean()
    odd = [R[i][0] for i in range(1, len(R) - 1) if min(d(i, i - 1), d(i, i + 1)) > max(1, 1.8 * d(i - 1, i + 1))]
    black = [(R[i][0], round(float(R[i - 1][3]), 2), round(float(R[i][3]), 2)) for i in range(1, len(R)) if abs(R[i][3] - R[i - 1][3]) > 1]
    print(len(R), 'frames', size, '| missing', gone, '| wrong size', wrong, '| odd ones out', odd, '| sudden black (frame, before %, after %)', black); sys.exit(bool(gone or wrong or odd or black))
