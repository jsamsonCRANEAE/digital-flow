"""The order of work on the van against Toyota's own, where a manual page for this engine gives it. Run: python3 -B tests/test_order.py"""
import json, os
S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web/assets/service.json'), encoding='utf-8'))
P, bad = S['parts'], []


def chain(ids):
    """Everything that comes off for these parts, in order"""
    seen = []

    def add(i):
        if i not in seen:
            for q in P[i]['needs']:
                add(q)
            seen.append(i)
    for i in ids:
        add(i)
    return sorted(seen, key=lambda k: -1 if k == 'battery_cables' else P[k]['o'])


# RM915E 14-174 and 14-175, timing belt with the engine in the car. The wheel and the two belts may change places; from the control rod on the order is Toyota's
FIRST = 'wheel_fr liner_f_r belt_alt belt_ps'.split()
THEN = 'control_rod crank_pulley timing_cover_l timing_cover_u mount_upper tensioner timing_belt'.split()
# RM917E 14-3, 14-4: from the bare belt to the water pump
PUMP = 'cam_pulley_r cam_pulley_f idler timing_cover_i water_pump'.split()
L = chain(['timing_belt'])
at = [L.index(k) if k in L else -1 for k in THEN]
if min(at) < 0 or at != sorted(at):
    bad.append(f'timing belt: {[k for k in L if k in THEN]}, Toyota: {THEN}')
bad += [f'timing belt: {k} has to come off first' for k in FIRST if k not in L or L.index(k) > L.index('timing_belt')]
more = set(L) - set(FIRST + THEN) - set('cap_fr lugs_fr overflow_hose rear_box cowl_shield'.split())          # the lug nuts, and what lies over the control rod on this van
if more:
    bad.append(f'timing belt: Toyota does not take off {sorted(more)}')
W = chain(['water_pump'])
if [k for k in W if k in PUMP][-1] != 'water_pump' or any(k not in W for k in PUMP):
    bad.append('water pump: ' + ' '.join(W))
# RM915E 19-17, ACRM033V2 19-25: the starter comes out without touching exhaust, axles or mounts
if any(k.startswith(('axle', 'mount', 'exhaust', 'front_pipe')) for k in chain(['starter'])):
    bad.append('starter: ' + ' '.join(chain(['starter'])))
print('\n'.join('FAIL ' + b for b in bad) or f'PASS the timing belt comes off in Toyota’s order, {len(L)} parts; water pump and starter as well')
raise SystemExit(bool(bad))
