"""Did the video model change the van?  python check_drift.py clip.mp4 start.png end.png

Compares the first and last frames of a generated clip with the Cycles frames it was given. It needs ffmpeg, numpy, pillow
and scikit-image. The limits were set on clips from the viewer, not on
real Kling output, so expect to adjust them. A pass only covers those two frames, so still watch the middle of the clip for extra or melted parts.
"""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

W, H = 640, 360


def grab(clip, last):
    out = Path(tempfile.mkdtemp()) / 'f.png'
    seek = ['-sseof', '-0.2'] if last else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *seek, '-i', clip, *(['-update', '1'] if last else ['-frames:v', '1']), str(out)], check=True)
    return Image.open(out)


def small(im):
    return np.asarray(im.convert('RGB').resize((W, H), Image.LANCZOS), 'f4') / 255


def compare(a, b):
    s, m = structural_similarity(a.mean(2), b.mean(2), data_range=1, full=True)
    cells = [(m[y:y + 60, x:x + 80].mean(), x, y) for y in range(0, H, 60) for x in range(0, W, 80)]
    return s, float(np.abs(a.mean((0, 1)) - b.mean((0, 1))).max()), min(cells)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    clip, bad = sys.argv[1], False
    if subprocess.run(["ffprobe", "-v", "error", clip], capture_output=True).returncode:
        sys.exit(f"{clip} is not a readable video")
    for name, last, ref in (('first', False, sys.argv[2]), ('last', True, sys.argv[3])):
        s, tint, (worst, x, y) = compare(small(grab(clip, last)), small(Image.open(ref)))
        ok = s > .80 and worst > .65 and tint < .06
        bad |= not ok
        print(f'{name:5} frame  shape match {s:.2f}  color shift {tint:.3f}  weakest area {worst:.2f} at {x * 100 // W}% across, {y * 100 // H}% down  {"ok" if ok else "LOOK AGAIN"}')
    sys.exit(bad)
