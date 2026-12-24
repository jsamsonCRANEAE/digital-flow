"""3D solid FEA of the braced soundboard: gmsh (OpenCASCADE) for geometry and mesh, CalculiX for the solve.

python fea/soundboard.py modes  <pattern> <wood> <t_mm> <workdir>    free-plate natural frequencies
python fea/soundboard.py load   <pattern> <wood> <t_mm> <workdir>    stress and movement under string tension
Also writes the B-rep as <workdir>/soundboard.step. Units: mm, N, tonne, s, MPa.
"""
import sys, os, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import gmsh
from game.core import geometry as G, woods

STRING_LOAD = 714.0      # N, light steel set at pitch (data/craft.json, high confidence)
SADDLE_H = 13.2          # string height over the top at the saddle


def make(pattern, t, step, with_bridge, size=8.0):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0)
    o = gmsh.model.occ
    pts = [o.addPoint(x, y, 0) for x, y in G.outline(96)]
    wire = o.addCurveLoop([o.addBSpline(pts + pts[:1])])
    hole = o.addCurveLoop([o.addCircle(0, G.HOLE_Y, 0, G.HOLE_R)])
    top = [(3, o.extrude([(2, o.addPlaneSurface([wire] if pattern == 'back' else [wire, hole]))], 0, 0, -t)[1][1])]
    parts, names = [top[0]], ['top']
    for k, (n, p0, p1, w, h, prof) in enumerate(G.braces(pattern)):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; nv = np.array([-d[1], d[0]])
        s = np.linspace(0, 1, 13)
        hh = G.brace_height(h, prof, s)
        a = [o.addPoint(*(p0 + d * L * u - nv * w / 2), -t) for u in (0, 1)]
        b = [o.addPoint(*(p0 + d * L * u - nv * w / 2), -t - z) for u, z in zip(s, hh)]
        ln = [o.addLine(a[0], a[1]), o.addLine(a[1], b[-1])] + [o.addLine(b[i + 1], b[i]) for i in range(len(b) - 2, -1, -1)] + [o.addLine(b[0], a[0])]
        v = o.extrude([(2, o.addPlaneSurface([o.addCurveLoop(ln)]))], nv[0] * w, nv[1] * w, 0)
        parts.append(next(x for x in v if x[0] == 3)); names.append(f'b{k}')
    if with_bridge:
        sy = G.SADDLE_Y
        parts.append((3, o.addBox(-76, sy - 17, 0, 152, 34, 9))); names.append('bridge')
        parts.append((3, o.addBox(-37, sy - 1.2, 9, 74, 2.4, SADDLE_H - 9))); names.append('saddle')
        if pattern != 'fan':
            q = [o.addPoint(x, y, -t) for x, y in G.BRIDGE_PLATE]
            v = o.extrude([(2, o.addPlaneSurface([o.addCurveLoop([o.addLine(q[i], q[(i + 1) % 4]) for i in range(4)])]))], 0, 0, -2.4)
            parts.append(next(x for x in v if x[0] == 3)); names.append('plate')
    # Laps and overlaps: earlier parts keep the shared volume
    lap = None
    if pattern == 'x':                                  # a true half-lap: one brace keeps the half next to the top, the other the half below
        lap = -t - G.braces('x')[0][4] / 2
        parts.append((2, o.addRectangle(-14, G.HOLE_Y - 82 - 14, lap, 28, 28))); names.append('cut')
    out, mp = o.fragment(parts, []) if len(parts) > 1 else (parts, [parts])
    owner = {}
    if lap:
        o.remove([f for f in mp[names.index('cut')]], recursive=False)
        for f in set(mp[1]) & set(mp[2]):
            owner[f[1]] = 'b0' if o.getCenterOfMass(3, f[1])[2] > lap else 'b1'
    for n, frag in zip(names, mp):
        for f in frag:
            if f[0] != 3:
                continue
            if n == 'plate' and owner.get(f[1], '').startswith('b'):
                continue
            owner.setdefault(f[1], n)
    o.synchronize()
    if step:
        gmsh.write(step)
    names = [n for n in names if n != 'cut']
    for n in names:
        v = [k for k, q in owner.items() if q == n]
        if v:
            gmsh.model.addPhysicalGroup(3, v, name=n)
    gmsh.option.setNumber('Mesh.MeshSizeMax', size); gmsh.option.setNumber('Mesh.MeshSizeMin', 2.4)
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0); gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0)
    gmsh.option.setNumber('Mesh.ElementOrder', 2); gmsh.option.setNumber('Mesh.HighOrderOptimize', 1); gmsh.option.setNumber('General.NumThreads', 4)
    gmsh.model.mesh.generate(3)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    X = np.zeros((int(tags.max()) + 1, 3)); X[tags.astype(int)] = xyz.reshape(-1, 3)
    els = {}
    for dim, tag in gmsh.model.getPhysicalGroups(3):
        e = []
        for v in gmsh.model.getEntitiesForPhysicalGroup(3, tag):
            ty, et, en = gmsh.model.mesh.getElements(3, v)
            e.append(np.c_[et[0], en[0].reshape(-1, 10)].astype(int))
        e = np.vstack(e)
        els[gmsh.model.getPhysicalName(3, tag)] = e[:, [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 9]]   # gmsh to Abaqus mid-edge order
    gmsh.finalize()
    return X, els


def card(name, w):
    m = 1e-6
    return (f'*MATERIAL,NAME={name}\n*ELASTIC,TYPE=ENGINEERING CONSTANTS\n{w["E_L"]*m:.6g},{w["E_R"]*m:.6g},{w["E_T"]*m:.6g},{w["nu_LR"]},{w["nu_LT"]},{w["nu_RT"]},{w["G_LR"]*m:.6g},{w["G_LT"]*m:.6g}\n{w["G_RT"]*m:.6g}\n'
            f'*DENSITY\n{w["rho"]*1e-12:.6g}\n')


def deck(path, X, els, pattern, wood, t, mode, brace_wood='sitka_spruce', bridge_wood='gaboon_ebony', plate_wood='hard_maple'):
    used = np.unique(np.concatenate([e[:, 1:].ravel() for e in els.values()]))
    with open(path + '.inp', 'w') as f:
        f.write('*NODE,NSET=NALL\n'); [f.write(f'{n},{X[n,0]:.6f},{X[n,1]:.6f},{X[n,2]:.6f}\n') for n in used]
        for n, e in els.items():
            f.write(f'*ELEMENT,TYPE=C3D10,ELSET={n.upper()}\n'); [f.write(','.join(map(str, r)) + '\n') for r in e]
        f.write(card('TOPW', woods.elastic(wood)) + card('BRACEW', woods.elastic(brace_wood)) + card('BRIDGEW', woods.elastic(bridge_wood)) + card('PLATEW', woods.elastic(plate_wood)))
        f.write('*MATERIAL,NAME=BONE\n*ELASTIC\n15000,0.3\n*DENSITY\n1.9e-9\n')
        # local axes: 1 = along the grain, 2 = radial
        f.write('*ORIENTATION,NAME=OTOP\n0,1,0,1,0,0\n*ORIENTATION,NAME=OCROSS\n1,0,0,0,1,0\n')
        f.write('*SOLID SECTION,ELSET=TOP,MATERIAL=TOPW,ORIENTATION=OTOP\n')
        for k, (_, p0, p1, *_r) in enumerate(G.braces(pattern)):
            if f'b{k}' in els:
                d = np.subtract(p1, p0) / np.linalg.norm(np.subtract(p1, p0))
                f.write(f'*ORIENTATION,NAME=OB{k}\n{d[0]:.6f},{d[1]:.6f},0,{-d[1]:.6f},{d[0]:.6f},0\n*SOLID SECTION,ELSET=B{k},MATERIAL=BRACEW,ORIENTATION=OB{k}\n')
        if 'bridge' in els:
            f.write('*SOLID SECTION,ELSET=BRIDGE,MATERIAL=BRIDGEW,ORIENTATION=OCROSS\n*SOLID SECTION,ELSET=SADDLE,MATERIAL=BONE\n' + ('*SOLID SECTION,ELSET=PLATE,MATERIAL=PLATEW,ORIENTATION=OCROSS\n' if 'plate' in els else ''))
        if mode == 'modes':
            # Twelve very soft springs keep the free board from drifting off, so the solver finds every bending mode. They sit near 4 Hz.
            o = G.outline(12); tn = np.unique(els['top'][:, 1:]); hold = sorted({int(tn[np.argmin(np.hypot(*(X[tn, :2] - p).T))]) for p in o}); e = 10 ** 7
            for d in (1, 2, 3):
                f.write(f'*ELEMENT,TYPE=SPRING1,ELSET=SOFT{d}\n' + ''.join(f'{e + 100 * d + i},{n}\n' for i, n in enumerate(hold)) + f'*SPRING,ELSET=SOFT{d}\n{d}\n0.01\n')
            f.write('*STEP\n*FREQUENCY,SOLVER=ARPACK\n24\n*NODE FILE\nU\n*END STEP\n')
        else:
            tn = np.unique(els['top'][:, 1:])
            o = G.outline(720)
            rim = [n for n in tn if np.min(np.hypot(*(o - X[n, :2]).T)) < .35]
            f.write('*NSET,NSET=RIM\n' + ''.join(f'{n}\n' for n in rim) + '*BOUNDARY\nRIM,1,3\n')
            s = np.unique(els['saddle'][:, 1:]); s = s[X[s, 2] > SADDLE_H - 1e-3]
            f.write('*STEP\n*STATIC\n*CLOAD\n' + ''.join(f'{n},2,{STRING_LOAD/len(s):.6g}\n' for n in s))
            f.write('*NODE PRINT,NSET=NALL\nU\n')
            for n in els:
                if n != 'saddle':
                    f.write(f'*EL PRINT,ELSET={n.upper()},GLOBAL=NO\nS\n')
            f.write('*END STEP\n')
    return used


def ccx(path):
    env = dict(os.environ, OMP_NUM_THREADS='4', CCX_NPROC_STIFFNESS='4')
    r = subprocess.run(['ccx', '-i', os.path.basename(path)], cwd=os.path.dirname(path), env=env, capture_output=True, text=True)
    if 'Job finished' not in r.stdout:
        raise RuntimeError(r.stdout[-1500:])


def read_modes(path):
    out = []
    for l in open(path + '.dat'):
        p = l.split()
        if len(p) == 5 and p[0].isdigit():
            out.append(float(p[3]))
        if 'P A R T I C I P' in l:
            break
    return np.array(out)


def read_load(path, X):
    U, S, cur, sec = {}, {}, None, None
    for l in open(path + '.dat'):
        if l.startswith(' displacements'):
            sec = 'u'; continue
        if l.startswith(' stresses'):
            sec = 's'; cur = l.split('set ')[1].split()[0]; S[cur] = []; continue
        p = l.split()
        if sec == 'u' and len(p) == 4:
            U[int(p[0])] = [float(q) for q in p[1:]]
        elif sec == 's' and len(p) >= 8:
            S[cur].append([float(q) for q in p[:8]])
    return U, {k: np.array(v) for k, v in S.items()}


def run(mode, pattern, wood, t, work, size=8.0):
    os.makedirs(work, exist_ok=True)
    path = f'{work}/{mode}_{pattern}_{wood}_{t}'
    X, els = make(pattern, t, f'{work}/soundboard_{pattern}.step', mode == 'load', size)
    used = deck(path, X, els, pattern, wood, t, mode)
    ccx(path)
    n = sum(map(len, els.values()))
    if mode == 'modes':
        f = read_modes(path)
        return dict(pattern=pattern, wood=wood, t=t, elements=n, nodes=len(used), freq=[round(x, 1) for x in f if x > 12][:9])
    U, S = read_load(path, X)
    ids = np.array(list(U)); u = np.array([U[i] for i in ids]); P = X[ids]
    b = (np.abs(P[:, 2]) < 1e-3) & (np.abs(P[:, 0]) < 60)
    fr = b & (np.abs(P[:, 1] - (G.SADDLE_Y + 17)) < .5); bk = b & (np.abs(P[:, 1] - (G.SADDLE_Y - 17)) < .5)
    rot = np.degrees((u[bk, 2].mean() - u[fr, 2].mean()) / 34)
    top = b | ((np.abs(P[:, 2]) < 1e-3))
    r = dict(pattern=pattern, wood=wood, t=t, elements=n, nodes=len(used), bridge_rotation_deg=round(float(rot), 2), belly_up_mm=round(float(u[top, 2].max()), 2), dip_mm=round(float(u[top, 2].min()), 2), stress={})
    for k, s in S.items():
        q = lambda c, sign: float(np.percentile(sign * s[:, 2 + c], 99.5))       # 99.5th percentile, clear of corner singularities
        r['stress'][k.lower()] = dict(tension_L=round(q(0, 1), 2), comp_L=round(q(0, -1), 2), tension_R=round(q(1, 1), 2), tension_T=round(q(2, 1), 2), shear_LR=round(max(q(3, 1), q(3, -1)), 2), shear_LT=round(max(q(4, 1), q(4, -1)), 2))
    return r


if __name__ == '__main__':
    m, pat, w, t, d = sys.argv[1:6]
    print(json.dumps(run(m, pat, w, float(t), d, float(sys.argv[6]) if len(sys.argv) > 6 else 8.0)))
