"""Checks on the CAD guitar itself. Needs Blender's Python module (pip install bpy)."""
import sys, os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path[:0] = [R, R + '/blender']
import numpy as np, pytest
bpy = pytest.importorskip('bpy')
import guitar as K
from game.core import geometry as G


@pytest.fixture(scope='module')
def world():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K.build(patterns=('x',)); K.assemble()
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        e = o.evaluated_get(dg); m = e.to_mesh(); c = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', c)
        M = np.array(e.matrix_world); out[o.name] = (c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000; e.to_mesh_clear()
    return out


def test_fret_plane_lands_just_over_the_bridge(world):
    f = [world[f'fret_{k:02d}'] for k in (1, 14)]; p = [c[np.argmax(c[:, 2])] for c in f]
    z = p[0][2] + (p[1][2] - p[0][2]) * (p[0][1] - G.SADDLE_Y) / (p[0][1] - p[1][1])
    assert 0 <= z - world['bridge'][:, 2].max() <= .8


def test_saddle_height_and_action(world):
    b = world['bridge'][:, 2].max(); s = world['saddle']
    for x in (-27, 27):
        assert 2.5 < s[np.abs(s[:, 0] - x) < 2][:, 2].max() - b < 5.1
    fr = world['fret_12']
    for i, want in ((1, 2.4), (6, 1.7)):
        c = world[f'string_{i}']; y = fr[:, 1].mean(); near = c[np.abs(c[:, 1] - y) < 6]; x = near[:, 0].mean()
        assert abs(near[:, 2].min() - fr[np.abs(fr[:, 0] - x) < 3][:, 2].max() - want) < .15


def test_sides_stay_inside_the_outline(world):
    for n in ('side_L', 'side_R'):
        c = world[n]; assert abs(c[:, 0]).max() <= 191.9 and c[:, 1].min() >= -G.LENGTH - .3 and c[:, 1].max() < .4


def test_bridge_plate_clears_the_braces():
    p = np.array(G.BRIDGE_PLATE); g = np.stack(np.meshgrid(np.arange(-90, 90, .5), np.arange(-315, -270, .5)), -1).reshape(-1, 2)
    plate = G.inside(g[:, 0], g[:, 1], p); hit = np.zeros(len(g), bool)
    for n, a, b, w, h, _ in G.braces('x'):
        a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); q = g - a; t = q @ d
        hit |= (np.abs(q @ [-d[1], d[0]]) < w / 2) & (t > 0) & (t < np.linalg.norm(b - a))
    assert (plate & hit).sum() * .25 < 12                      # square mm; the ends may just kiss the X


def test_brace_ends_reach_the_lining(world):
    o = G.outline(720)
    for p in ('x', 'ladder'):
        for n, a, b, *_ in G.braces(p):
            if n.startswith(('X', 'upper', 'above', 'below', 'under')):
                for e in (a, b): assert 1.9 < np.min(np.hypot(*(o - e).T)) < 5
    assert float(G.brace_height(15.5, 'lower', 0.)) == G.END_H


def test_strings_clear_the_other_posts(world):
    for i in range(6):
        for j in range(6):
            if i == j: continue
            px, py = K.post(j); c = world[f'string_{i + 1}']; q = np.array(K.tilt(K.head_pt(px, py, 4)))
            assert np.min(np.hypot(c[:, 0] - q[0], c[:, 1] - q[1])) > 3 + 1.0


def test_side_template_fits_the_domed_back():
    P = G.side_profile(754); s, top, done, saw = P.T
    straight = np.interp(s, (0, s[-1]), (84, 104)); assert 4 < (done - straight).max() < 5          # the old straight taper was this much too shallow
    assert abs(done[0] - top[0] - (G.DEPTH_NECK - G.T_TOP - G.T_BACK)) < .1 and abs(done[-1] - top[-1] - (G.DEPTH_TAIL - G.T_TOP - G.T_BACK)) < .1
    assert np.allclose(saw - done, G.SIDE_SPARE) and top.min() >= 0
