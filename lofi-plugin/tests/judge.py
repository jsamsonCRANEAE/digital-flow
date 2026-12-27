"""Does a change to the engine keep the sound, and what does it do to the CPU?

    python tests/judge.py guitar.wav [--ref GIT_REV] [--windows "wine"]

Builds the engine twice, from GIT_REV (default HEAD) and from the working tree, plays the recording through every
factory preset with both, and reports how far the sound moved and how the CPU load compares. Runs take turns, so
whatever else the machine is doing hits both. With --windows it also times the Windows builds through the given
command, which matters: the Windows runtime's maths can be ten times slower than Linux's.

The rule for a pass: keep a change only if it does what it was meant to and nothing else moved.
Presets with a Bowed Pad pick splice points by comparing near-equal candidates, so an inaudible nudge to the input
moves them too. Their own reaction to such a nudge is printed as the yardstick.
Needs numpy and soundfile.
"""
import argparse, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = ["-std=c++17", "-O3", "-DNDEBUG", "-fno-math-errno"]


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit("%s\n%s" % (" ".join(cmd), (r.stderr or r.stdout)[-2000:]))
    return r.stdout


def play(prog, wav, preset, out):
    text = run([*prog, wav, out, f"preset={preset}", "tail=0"])
    return float(re.search(r"cpu ([\d.]+)%", text)[1])


def moved(a, b):
    n = min(len(a), len(b))
    return -10 * np.log10(((a[:n] - b[:n]) ** 2).mean() / ((a[:n] ** 2).mean() + 1e-20) + 1e-15)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("wav")
    p.add_argument("--ref", default="HEAD")
    p.add_argument("--windows", default="", help="command that runs a Windows program, for example wine")
    p.add_argument("--rounds", type=int, default=7)
    a = p.parse_args()
    presets = len(re.findall(r'^    \{"[^"]+", +\d+, \{', open(f"{ROOT}/src/Params.hpp").read(), re.M))
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(f"{t}/before")
        top = run(["git", "-C", ROOT, "rev-parse", "--show-toplevel"]).strip()
        rel = os.path.relpath(ROOT, top)
        tar = subprocess.run(["git", "-C", top, "archive", a.ref, f"{rel}/src/dsp", f"{rel}/src/Params.hpp", f"{rel}/tests"], capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", f"{t}/before"], input=tar, check=True)
        src = dict(old=f"{t}/before/{rel}", new=ROOT)
        for k, d in src.items():
            run(["g++", *FLAGS, "-o", f"{t}/{k}", f"{d}/tests/render.cpp"])
            if a.windows:
                run(["x86_64-w64-mingw32-g++-posix", *FLAGS, "-static", "-s", "-o", f"{t}/{k}.exe", f"{d}/tests/render.cpp"])
        x, sr = sf.read(a.wav, always_2d=True)
        wav, nudged, out = f"{t}/in.wav", f"{t}/nudged.wav", f"{t}/out.wav"
        sf.write(wav, x[:12 * sr], sr, subtype="FLOAT")
        sf.write(nudged, x[:12 * sr] * (1 + 3e-7 * np.random.default_rng(3).standard_normal(x[:12 * sr].shape)), sr, subtype="FLOAT")
        bad = 0
        for i in range(presets):
            play([f"{t}/old"], wav, i, out); old = sf.read(out)[0]
            play([f"{t}/new"], wav, i, out); new = sf.read(out)[0]
            play([f"{t}/old"], nudged, i, out); jitter = moved(old, sf.read(out)[0])
            d = moved(old, new)
            ok = d > min(90, jitter - 12)
            bad += not ok
            print(f"preset {i:2d}: moved {d:4.0f} dB below the signal (an inaudible nudge: {jitter:.0f}) {'' if ok else '  <-- CHANGED'}")
        for name, cmd in (("Linux", lambda k: [f"{t}/{k}"]), ("Windows", lambda k: [*a.windows.split(), f"{t}/{k}.exe"])):
            if name == "Windows" and not a.windows:
                continue
            q = [(play(cmd("old"), wav, 6, out), play(cmd("new"), wav, 6, out)) for _ in range(a.rounds)]
            o, n = min(v[0] for v in q), min(v[1] for v in q)
            print(f"{name} CPU, Rockman Standard: {o:.2f} % -> {n:.2f} % ({100 * (n / o - 1):+.0f} %)")
        print("sound unchanged" if not bad else f"{bad} preset(s) changed")
        return bad != 0


if __name__ == "__main__":
    sys.exit(main())
