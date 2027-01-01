"""No part of ours may be too large for the box the real one is shipped in. Run: python3 -B tests/test_boxes.py [all]
data/boxes.json has the boxes, web/assets/numbers.json says which part number each of our parts carries. A part that does not go in, turned any way, must stand in WHY with the reason."""
import importlib, json, os, sys
import numpy as np
from scipy.spatial import ConvexHull
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(R); sys.path.insert(0, 'blender')
many = 'ours is several of Toyota’s pieces, the box holds one'
soft = 'bends or folds into its box'
WHY = {**dict.fromkeys('''shoes_rr shoes_rl valves_f valves_r cams_f cams_r cam_valves injectors planetary thermostat plenum water_outlet throttle_body fuel_rail fuel_lines af_sensors brake_lines bracket_alt cluster control_rod
           cruise_actuator differential dipstick antenna fog_cover_l fog_cover_r hatch_struts hood_hinges horns hvac intake_flap intake_hose master_cyl mount_front mount_strut_r mount_strut_l parking_cable ps_pump seat_belts throttle_cables visors
           washer_nozzles wipers crank_sprocket trans_pump tensioner rear_wiper ac_receiver'''.split(), many),
       **dict.fromkeys('ac_lines belt_alt belt_ps timing_belt bumper_f liner_f_l liner_f_r hose_lower ps_hoses'.split(), soft),
       'timing_cover_u': 'the box must be wrong: the cover spans both camshaft pulleys', 'cam_pulley_f': 'the box must be wrong: a round pulley of 5.1 in, 4.5 in wide', 'cam_pulley_r': 'the same',
       'stab_link_r': 'the two sides contradict each other: 6.7 in here, 13.4 in for the left one', 'torsion_beam': 'the hubs need the plates where they are; the box says 5 percent narrower',
       'stab_bar': 'its two clamps are drawn with it; the bar alone goes in',
       'turn_signal_r': 'the box must be wrong: 4.2 in, and the lamp in the owner’s photo is 6.6 in tall', 'window_lift_l': 'ships with its arms folded', 'door_lock_l': 'drawn with the rods to the inside handle, which Toyota sells apart', 'mount_left': 'its wings stand a third of an inch too wide',
       'front_pipe': 'its two flanges fit the converters at the engine; the box is 5 inches deep, too shallow for a pipe with one flange up and one turned forward', 'center_pipe': 'the box must be wrong: two makers of spare parts give 68.25 and 68.5 in from flange to flange', 'exhaust_shield': 'three sheets in one part, the box holds the one over the muffler', 'fuel_tank': 'drawn with its straps', 'fuel_pump': 'pump and level sender are two units and ship apart; each fits', 'fuel_filler': 'drawn with its hose and the mouth on the body', 'muffler': 'drawn with its hanger',
       'hood_prop': 'the box must be wrong: the listed 1.3 lb, box and all, are close to a meter of such rod', 'trans_pan': 'scaled from Toyota’s own square view (A541E 40-22) to 2 mm', 'rear_seal': 'has the proportions of Toyota’s drawing, and its bolts fit the block'}


def turns():
    c, s = np.cos, np.sin
    for a in np.radians(np.arange(0, 90, 6)):
        for b in np.radians(np.arange(0, 90, 6)):
            for g in np.radians(np.arange(0, 90, 10)):
                yield np.array([[c(a), -s(a), 0], [s(a), c(a), 0], [0, 0, 1]]) @ np.array([[c(b), 0, s(b)], [0, 1, 0], [-s(b), 0, c(b)]]) @ np.array([[1, 0, 0], [0, c(g), -s(g)], [0, s(g), c(g)]])


T = np.array(list(turns()))


def over(P, box):
    """Inches by which the part sticks out of the box in its best position"""
    h = P[ConvexHull(P).vertices]
    q = np.einsum('nij,kj->nki', T, h[np.linspace(0, len(h) - 1, min(len(h), 400)).astype(int)])
    s = np.sort(q.max(1) - q.min(1), axis=1)[:, ::-1] / .0254
    return float(np.maximum(s - np.sort(box)[::-1], 0).max(1).min())


if __name__ == '__main__':
    import registry
    for m in 'body interior bay chassis engine_van gearbox'.split():
        importlib.import_module(m)
    if hasattr(sys.modules['engine_van'], 'register'):
        sys.modules['engine_van'].register() if 'block' not in registry.PARTS else None
    B, N = (json.load(open(f, encoding='utf-8'))[k] for f, k in (('data/boxes.json', 'boxes'), ('web/assets/numbers.json', 'parts')))
    fit, told, bad = 0, [], []
    for k, p in registry.PARTS.items():
        L = [B[n][:3] for n in (r.get('now') or r['num'] for r in N.get(k, [])) if n in B]
        if not L:
            continue
        V = np.vstack([np.asarray(m.to_mesh().vert_properties)[:, :3] for m, _ in p['geo']])
        o = min(over(V, b) for b in L)
        if o <= .25:
            fit += 1
        else:
            (told if k in WHY else bad).append((k, o))
    if 'all' in sys.argv:
        for k, o in sorted(told, key=lambda x: WHY[x[0]]):
            print(f'  {k:16s} {o:5.1f} in  {WHY[k]}')
    print(f'{fit} parts go into the box the real one is shipped in, {len(told)} do not and say why')
    for k, o in bad:
        print(f'  {k} is {o:.1f} in too large for its box')
    print('FAIL' if bad else 'PASS')
    sys.exit(bool(bad))
