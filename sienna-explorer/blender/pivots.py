"""Where the van's moving parts turn and what runs where, for the "How it works" views of the page: writes web/assets/joints.json.

Everything is read from the files that draw the parts, so a mechanism on the page moves about the very pivots that were drawn. Paths of hoses, pipes and cables are caught while they are being swept.
Van meters: x rearward from the front axle, y to the passenger's side, z up."""
import importlib, json, subprocess, sys, time
from pathlib import Path
import numpy as np
import geo

ROOT = Path(__file__).resolve().parents[1]
swept, real = [], geo.pipe


def pipe(pts, r, *a, **k):
    swept.append((sys._getframe(1).f_globals['__name__'], np.asarray(pts, float), float(np.max(r)), k.get('smooth', a[2] if len(a) > 2 else True)))
    return real(pts, r, *a, **k)


geo.pipe = pipe


def slim(p, tol=.002):
    """Fewer points for the same path"""
    keep, todo = {0, len(p) - 1}, [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        q = p[a + 1:b] - p[a]
        t = np.clip(q @ d / max(d @ d, 1e-12), 0, 1)
        e = np.linalg.norm(q - np.outer(t, d), axis=1)
        i = int(e.argmax())
        if e[i] > tol:
            i += a + 1
            keep.add(i)
            todo += [(a, i), (i, b)]
    return p[sorted(keep)]


PIPED = '''brake_lines parking_cable fuel_lines hose_upper hose_lower heater_hoses throttle_hoses slim_hose overflow_hose ac_lines ps_hoses cooler_lines breather_hose intake_hose battery_cables starter_cable throttle_cables
    front_pipe center_pipe muffler fuel_filler atf_tube shifter hvac rear_nozzle harness_body steering_rack stab_bar'''.split()


def main():
    t = time.time()
    m = {k: importlib.import_module(k) for k in 'body interior gearbox engine_van chassis bay spare'.split()}
    from registry import PARTS
    import front
    bo, it, gb, ev, ch, ba, sp = m.values()
    van = lambda x, z, d: gb.van(gb.Q(x, z, d))
    up, over = lambda q: np.asarray(q, float) + [0, 0, ba.WUP], lambda q: np.asarray(q, float) * [1, -1, 1]      # the wiper linkage was lifted, the back wiper is drawn as its mirror image
    lo_ = front.DOWN
    J = dict(
        wiper=dict(crank=up([ba.GX, ba.GY, 1.0328]), a=up(ba.PA), b=up(ba.PB), ja=up(ba.ja), jb=up(ba.jb), jc=up(ba.jc), tips=[ba.wl[1], ba.wr[1]]),
        rear_wiper=dict(shaft=over(bo.wq), axis=-over(bo.wF[:, 2]), motor=over(bo.in_(0, 0, .09)), motor_axis=-over(bo.wmF[:, 2]), crank=over(bo.crankp), lever=over(bo.leverp), nozzle=bo.nq, nozzle_out=bo.nF[:, 2], glass=[bo.on_hatch(y, 1.25)[0] for y in (-.3, 0, .3)]),
        window=dict(pivot=bo.dp(*bo.RP, .04), mid=bo.dp(*bo.MID, .03), top1=bo.dp(*bo.TOP1, .0165), top2=bo.dp(*bo.TOP2, .0165), low=bo.dp(*bo.LOW, .04), motor=bo.dp(*bo.RM_, .04)),
        lock=dict(claw=bo.dp(1.5560, bo.LOCK[1] - .0040, .0255), loop=bo.dp(1.5560, bo.LOCK[1], .0410), handle=bo.dp(.7350, .925, .0746)),
        hatch=dict(pivot=front.HATCH_HINGE), hood=dict(claw=[bo.LX - .0045, .0165, .7315 - lo_], pawl=[bo.LX - .0045, -.0205, .7270 - lo_], catch=[bo.LX - .0045, .0345, .7330 - lo_]),
        pedal=dict(brake=it.BP, gas=it.GP, rod=[.499, it.BP[1], .795], park=[it.QP[0], it.QY, it.QP[2]], pawl=[.4300, it.QY, .8390], sweep=it.V(.541, -.388, .553), gas_pad=[.555, -.245, .545]),
        column=dict(wheel=it.SCW, axis=it.sd, joint=front.COL, shaft=front.SHAFT, low=front.LOWJ, pinion=front.T0, tower=front.TOWER),
        shifter=dict(a=it.arc_((.031, .012, -.232)), b=it.arc_((.031, .012, -.146)), end=it.swv),
        rack=dict(eye=ch.RK, tie=ch.TE), strut=dict(low=ch.low, top=ch.top, axis=ch.d, ball=ch.BJ, front=ch.AF, rear=ch.AR, link0=ch.LK0, link1=ch.LK1, bar=[ch.SBX, 0, .2975]),
        rear=dict(pivot=[2.60, 0, .330], shock0=ch.SH0, shock1=ch.SH1, spring0=[2.79, .545, .3622], spring1=[2.79, .545, .575]),
        wheel={k: [x, y, ch.WZ] for k, (x, y, s) in ch.CORNERS.items()}, hub=ch.HO,
        gears=dict(top=van(*gb.CK, 200), counter=van(*gb.KS, 200), diff=van(*gb.DF, 99), axis=gb.WAY @ gb.V(0, 1, 0), teeth=dict(front=[39, 71], rear=[37, 85], over=[27, 75], counter=[gb.ND, gb.NV], final=[gb.NR, gb.NG])),
        rod=[list(p) for p in gb.ROD_EYES],
        jack=dict(mid=[it.JX, it.JY, it.JZ], links=[[list(p), list(q)] for p, q, *_ in it.LK]),
        fan=[[ba.FX_, s * .1755, float(ba.fz_) - lo_] for s in (-1, 1)], abs=ba.ab(0, 0, 0), booster=ba.bv(0), master=[ba.mv(.0), ba.mv(.137)])
    # parts that were moved after they were drawn: their center lines go with them
    after = {'fuel_filler': over, 'muffler': over, 'center_pipe': lambda p: np.where((p[:, :1] > ch.OVER), p * [1, -1, 1], p), **{k: front.droop for k in ('hose_upper', 'hose_lower', 'cooler_lines', 'ac_lines')}}
    paths, solids = {}, {}
    for pid in PIPED:
        V = np.vstack([np.asarray(q.to_mesh().vert_properties)[:, :3] for q, _ in PARTS[pid]['geo']])
        lo, hi, got = V.min(0) - .003, V.max(0) + .003, []
        from scipy.spatial import cKDTree
        T = cKDTree(V)
        for mod, p, r, smooth in swept:
            if mod not in (PARTS[pid]['mod'], 'geo') and not (pid in ('brake_lines',) and mod == 'chassis') or len(p) < 2:
                continue
            p = after.get(pid, lambda v: v)(p)
            if (p.min(0) < lo).any() or (p.max(0) > hi).any() or np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < .06:
                continue
            q = geo.catmull(p, 6) if smooth and len(p) > 2 else p
            if np.median(T.query(p)[0]) > r * 1.5 + .010:                              # straight runs keep few points, the bends keep theirs
                continue
            q = slim(q)
            if not any(len(g) == len(q) and np.abs(g - q).max() < .004 for g in got):
                got.append(q)
        paths[pid] = sorted(got, key=lambda q: -np.linalg.norm(np.diff(q, axis=0), axis=1).sum())
    num = lambda x: [num(q) for q in x] if isinstance(x, (list, tuple, np.ndarray)) else {k: num(q) for k, q in x.items()} if isinstance(x, dict) else round(float(x), 4)
    J['paths'] = paths
    # the timing belt runs over 211 teeth. The bench has files of the same names as this folder, so it is asked in a Python of its own. Bench coordinates
    ask = "import sys, json; sys.path[:0] = ['blender/lab', 'blender']; import timing as t; print('@' + json.dumps([[float(x) - .107, float(t.BY0 + .016 - .067), float(z) + .470] for x, z in t.SPOTS]))"
    J['belt'] = json.loads(next(q for q in subprocess.run([sys.executable, '-B', '-c', ask], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines() if q[0] == '@')[1:])
    (ROOT / 'web' / 'assets' / 'joints.json').write_text(json.dumps(num(J), separators=(',', ':')) + '\n')
    for k, L in paths.items():
        print(f'{k:16s}', ' '.join(f'{np.linalg.norm(np.diff(q, axis=0), axis=1).sum():.2f}' for q in L[:12]))
    print(f'{len(swept)} sweeps seen, {time.time() - t:.0f} s')


if __name__ == '__main__':
    main()
