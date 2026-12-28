# Flash, RAM and the deepest call chain of an image built by `make fw`. Usage: size.py build/fw
import glob, re, subprocess, sys
d = sys.argv[1]; text, data, bss = (int(v) for v in subprocess.check_output(['arm-none-eabi-size', d + '/watch.elf'], text=True).splitlines()[1].split()[:3])
own, calls = {}, {}
for f in glob.glob(d + '/*.ci'):
    s = open(f).read(); short = lambda n: n.split(':')[-1]
    for n, b in re.findall(r'node: \{ title: "([^"]+)" label: "[^"]*?(\d+) bytes', s): own[short(n)] = max(own.get(short(n), 0), int(b))
    for a, b in re.findall(r'sourcename: "([^"]+)" targetname: "([^"]+)"', s): calls.setdefault(short(a), set()).add(short(b))
loops = set()
def deep(n, seen=()):
    if n in seen: loops.add(n); return 0, []
    best = max((deep(c, seen + (n,)) for c in calls.get(n, ())), default=(0, []), key=lambda r: r[0])
    return best[0] + own.get(n, 16), [n] + best[1]                       # 16: a guess for library code, which reports nothing
m, path = deep('main'); irq = max(deep(n)[0] for n in own if n.endswith('_IRQHandler') or n == 'NMI_Handler') + 32
print(f'flash {text + data} of {250 * 1024} bytes, RAM {data + bss} of {32 * 1024}')
print(f'stack at most {m + irq} of {32 * 1024 - data - bss} free: {m} in ' + ' > '.join(path) + f', {irq} in an interrupt')
if loops: print('goes round, counted once:', ', '.join(sorted(loops)))
