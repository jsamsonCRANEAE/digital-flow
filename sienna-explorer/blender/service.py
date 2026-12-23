"""How every part comes off: fasteners, tools, order. Writes web/assets/service.json.

Bolt spots come from the part's own seats (see registry.P). Parts without seats get spots found on their surface: flat, reachable
from the side the tool comes from, spread out.
Removal order is worked out by sliding each solid along its exit path and recording what it hits, plus shop rules listed here.
Bolt counts of the parts listed in TORQUE follow Toyota's repair manuals for this engine (RM917E, and RM915E for the engine in a Camry). Neither is
the Sienna's own manual. Other bolt counts, and all socket sizes not named there, are typical for a Toyota of this era.
The wheel nut torque (104 N·m, 77 ft·lbf) is from the 2003 owner's manual.

SPEC line:  part: 'group; group' | options     group: tool [size] xN direction [region]
directions are van axes (+x rear, +y passenger, +z up). R and F are square to the rear and front cylinder banks, W to the windshield, D down and forward, S up the steering column, T down it."""
import json, math, multiprocessing as mp, re, sys, time
from pathlib import Path
import numpy as np
from geo import *
import registry

for m_ in ('body', 'engine', 'chassis', 'bay', 'interior', 'spare'):
    __import__(m_)
PARTS = registry.PARTS
from chassis import CORNERS, WZ
DIR = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1), 'R': (.5, 0, .866), 'F': (-.5, 0, .866), 'W': (-.62, 0, .785), 'D': (-.62, 0, -.785), 'S': (.8376, 0, .5462), 'T': (-.8376, 0, -.5462)}
TYPE = dict(ratchet='hex', breaker='hex', impact='hex', wrench='hex', line='flare', phillips='screw', flat='clamp', hex='hex', trim='clip', pliers='clamp', snapring='', plug='', o2='', filter='', puller='', fork='', spring='', glass='', cutter='weld', prybar='', hammer='', hand='', crane='', tjack='')

# options: d = exit directions to try, needs = shop rules, flex = bends out of the way, rides = comes off with that part, bench = only once that part is on the bench,
# self = the part itself unscrews, own = the part is the fasteners, prep = fluid to drain first, warn = safety note, skip = ignore these when checking the path
S = {}


def s(ids, groups='', **o):
    for i in ids.split():
        S[i] = (groups, o)


# ---- body
s('hood', 'ratchet 12 x4 -z rear', d='+z', needs='hood_prop?')
s('hood_hinges', 'ratchet 12 x4 +z', d='+z', needs='hood fender_r fender_l')
s('hood_latch', 'ratchet 10 x3 -x', d='-x +z')
s('hood_prop', 'hand x1 +z', d='+z')
s('bumper_f', 'trim x6 +z top; phillips x6 -z; ratchet 10 x2 +x', d='-x', needs='grille')
s('bumper_f_bar', 'ratchet 12 x6 -x', d='-x')
s('bumper_r', 'trim x4 +z top; phillips x4 -z; ratchet 10 x2 +x', d='+x')
s('bumper_r_bar', 'ratchet 12 x6 +x', d='+x')
s('grille', 'trim x5 +z top', d='-x')
s('fender', 'ratchet 10 x5 +z top; ratchet 10 x2 -z', d='+y', needs='liner_f~ headlight~ bumper_f')
s('liner_f', 'trim x8 -z', d='-z', needs='wheel_f~', skip='*')
s('door_f door_s', 'ratchet 12 x4 -x; hand plug x1 -x', d='+y')
s('door_f_glass', 'ratchet 10 x2 +y bot', d='+z', rides='door_f~', needs='door_f_trim~')
s('door_f_trim door_s_trim', 'phillips x3 -y; trim x7 -y', d='-y', rides='door_f~')
S['door_s_trim'] = ('phillips x2 -y; trim x7 -y', dict(d='-y', rides='door_s~'))
s('door_s_glass', 'phillips x4 -y', d='+y', rides='door_s~', needs='door_s_trim~')
s('mirror', 'ratchet 10 x3 -y', d='+y', rides='door_f~')
s('roof', 'cutter x16 +z', d='+z', needs='headliner roof_rail_r roof_rail_l roof_bars windshield')
s('side', 'cutter x18 +y', d='+y', needs='door_f~ door_s~ fender~ quarter_glass~ quarter_trim~ taillight~ roof')
S['side_r'] = ('cutter x18 +y', dict(d='+y', needs='door_f_r door_s_r fender_r quarter_glass_r quarter_trim_r taillight_r roof fuel_door fuel_filler'))
s('fuel_door', 'phillips x2 +y', d='+y')
s('quarter_glass', 'glass x1 +y', d='+y', needs='quarter_trim~')
s('roof_rail', 'hex T30 x4 +z', d='+z', needs='roof_bars')
s('roof_bars', 'hex T30 x4 +z', d='+z')
s('cowl', 'trim x7 +z', d='+z', needs='wipers hood_seal washer_nozzles')
s('windshield', 'glass x1 -x', d='W', needs='wipers cowl rear_mirror')
s('hatch', 'ratchet 12 x4 -x top; hand plug x1 -x', d='+x', needs='hatch_struts')
s('hatch_glass', 'glass x1 +x', d='+x', rides='hatch', needs='hatch_trim')
s('hatch_trim', 'phillips x2 -x; trim x8 -x', d='-x', rides='hatch', skip='*')
s('hatch_struts', 'flat x4 +y', d='+z', skip='*')
s('headlight', 'ratchet 10 x3 +z; hand plug x2 +x', d='-x', needs='grille')
s('fog', 'phillips x2 +x; hand plug x1 +x', d='-x', skip='bumper_f', rides='bumper_f')
s('taillight', 'phillips x2 +x; hand plug x1 -x', d='+x')
s('stoplight', 'phillips x2 -x; hand plug x1 -x', d='+x -x', rides='hatch', needs='hatch_trim')
WELD = 'The shell is spot-welded. A body shop would drill or grind the welds, and nobody does this for a repair.'
s('body_shell', 'cutter x30 +z', d='+z', needs='roof side_r side_l firewall dash hood_hinges hatch hatch_struts headliner seat_belts carpet', warn=WELD)
s('floor', 'cutter x24 +z', d='+z', needs='carpet body_shell', warn=WELD)
s('rails', 'cutter x18 -z', d='-z', needs='subframe torsion_beam floor', warn=WELD)
s('wheelhouses', 'cutter x12 +z', d='+z', needs='body_shell', warn=WELD)
s('firewall', 'cutter x16 -x', d='-x +z', needs='dash dash_beam hvac booster pedals cowl windshield harness_engine wiper_motor', warn=WELD, skip='fender_r fender_l body_shell')
s('apron', 'cutter x10 +z', d='+z +y', needs='strut_f~ fender~ hood', warn=WELD)
s('rad_support', 'cutter x8 -x', d='-x', needs='radiator condenser hood_latch bumper_f_bar horns headlight_r headlight_l washer hood_prop fuse_box', skip='fender_r fender_l', warn=WELD)
s('rockers', 'cutter x14 -z', d='-z', needs='side_r side_l', warn=WELD)
s('headliner', 'trim x10 -z', d='-z', needs='visors dome rear_mirror quarter_trim_r quarter_trim_l', skip='seat_driver seat_pass seat_2l seat_2r seat_3l seat_3r steering_wheel dash')
s('hood_seal', 'hand x1 +z', flex=1, d='+z')
s('cowl_shield', 'trim x3 -x', d='-x +z')
s('washer_nozzles', 'trim x2 +z', d='+z', flex=1)
# ---- engine
s('engine_cover', 'ratchet 10 x3 -x bot', d='+z')
s('oil_cap', 'hand x1 +z', self=1, d='+z', rides='engine_cover')
s('block', 'crane x1 +z', d='+z', needs='head_r head_f crankshaft oil_pump water_pump flexplate starter alternator ac_compressor ps_pump mount_right mount_front mount_rear')
s('crankshaft', 'breaker 12pt x16 -z', d='-z', skip='block', needs='oil_pan oil_pickup oil_pump flexplate ' + ' '.join(f'rod_{i}' for i in range(1, 7)))
for i in range(1, 7):
    b, n = ('R', 'r') if i % 2 else ('F', 'f')
    s(f'piston_{i}', f'snapring x1 {b}', d=b, r=.12, needs=f'head_{n} gasket_{n}', skip=f'rod_{i} valves_{n}')
    p_, q_ = map(np.array, PARTS[f'rod_{i}']['seats'][0])                   # the cap bolts lie along the rod, which leans with the crank
    DIR[f'rod{i}'] = tuple(-np.cross((q_ - p_) / np.linalg.norm(q_ - p_), [0, 1, 0]))
    s(f'rod_{i}', f'breaker 12pt x2 rod{i}', d='-z', r=.09, needs=f'oil_pan oil_pickup piston_{i}', skip='crankshaft block')
    s(f'coil_{i}', f'ratchet 10 x1 {b}; hand plug x1 {b}', d=b, needs='plenum' if n == 'r' else 'engine_cover', r=.10, skip='firewall wiper_motor dash cowl')
    s(f'plug_{i}', f'plug 16 x1 {b}', self=1, d=b, r=.10, needs=f'coil_{i}', skip=f'dash cowl firewall wiper_motor head_{n} valve_cover_{n} cams_{n} valves_{n}')
s('oil_pan', 'ratchet 10 x17 -z', d='-z', prep='oil', needs='front_pipe dipstick', skip='mount_rear mount_front inter_shaft trans_case subframe axle_r', note='Tip it to clear the front crossmember. Toyota’s Camry manual also takes it off with the crossmember in place.')
s('oil_pickup', 'ratchet 10 x3 -z', d='-z', r=.09, needs='oil_pan')
s('oil_pump', 'ratchet 12 x9 +y', d='+y', r=.05, needs='crank_sprocket oil_pan oil_pickup')
s('oil_filter', 'filter x1 D', self=1, d='D', prep='oil', skip='subframe')
s('flexplate', 'breaker 17 x8 -y', d='-y', r=.15, needs='trans_case', skip='starter')
for n, b in (('r', 'R'), ('f', 'F')):
    s(f'gasket_{n}', 'hand x1 ' + b, d=b, needs=f'head_{n}')
    s(f'head_{n}', f'breaker 12pt x8 {b}; hex 8 x1 {b}', d=b, r=.10, skip='firewall wiper_motor dash cowl', prep='coolant', needs=f'cams_{n} intake_lower exhaust_manifold_{n} timing_cover_i cam_pulley_{n} ' + ' '.join(f'plug_{i}' for i in ((1, 3, 5) if n == 'r' else (2, 4, 6))))
    s(f'valves_{n}', f'snapring x12 {b}', d=b, rides=f'head_{n}', bench=1)
    s(f'cams_{n}', f'ratchet 10 x20 {b}', d=b, needs=f'valve_cover_{n} cam_pulley_{n}', r=.08, skip='timing_cover_i firewall wiper_motor dash cowl')
    s(f'valve_cover_{n}', f'ratchet 10 x9 {b}', d=b, r=.08, skip='firewall wiper_motor dash cowl', needs=' '.join(f'coil_{i}' for i in ((1, 3, 5) if n == 'r' else (2, 4, 6))))
    s(f'cam_pulley_{n}', 'breaker 17 x1 +y', d='+y', r=.05, needs='timing_belt')
s('crank_sprocket', 'puller x1 +y', d='+y', r=.05, needs='timing_belt')
s('timing_belt', 'hand x1 +y', d='+y', r=.05, skip='mount_right', needs='tensioner timing_cover_u timing_cover_l', warn='Line up the timing marks first and take a photo. Keep the crank and cams still while the belt is off.')
s('idler', 'hex 10 x1 +y', d='+y', r=.05, needs='timing_belt')
s('tensioner', 'ratchet 12 x2 +y', d='+y', r=.05, needs='timing_cover_l timing_cover_u', skip='timing_belt')
s('water_pump', 'ratchet 10 x6 +y', d='+y', r=.07, prep='coolant', needs='timing_belt')
s('timing_cover_i', 'ratchet 10 x6 +y', d='+y', r=.05, needs='cam_pulley_r cam_pulley_f idler')
s('timing_cover_u', 'ratchet 10 x6 +y', d='+y', r=.07, skip='ps_reservoir', needs='mount_right')
s('timing_cover_l', 'ratchet 10 x5 +y', d='+y', r=.05, skip='knuckle_fr', needs='crank_pulley mount_right')
s('crank_pulley', 'breaker 22 x1 +y; puller x1 +y', d='+y', r=.045, needs='belt_alt belt_ps wheel_fr liner_f_r', skip='mount_right')
s('alternator', 'ratchet 14 x1 +y bot; ratchet 12 x1 +y top; hand plug x1 +x', d='W', r=.20, needs='belt_alt battery_cables')
s('ac_compressor', 'ratchet 14 x3 -x; hand plug x1 +z', d='-z', needs='belt_alt ac_lines', prep='refrigerant', skip='subframe manifold_shield_f oil_filter')
s('ps_pump', 'ratchet 14 x2 +y', d='+y', r=.05, needs='belt_ps ps_hoses wheel_fr', prep='ps', skip='*')
s('belt_alt', 'wrench 12 x1 +y', at=[(-.399, .3847, .719)], d='+y', flex=1)
s('belt_ps', 'wrench 14 x2 +y', at=[(.173, .374, .597), (.133, .374, .5075)], d='+y', flex=1, needs='belt_alt')
s('starter', 'ratchet 14 x2 -y; wrench 12 x1 -y', d='-y', r=.06, needs='battery_cables', skip='mount_front')
s('plenum', 'hex 8 x4 +z; hand plug x1 +z', d='+z', needs='throttle_cables intake_hose engine_cover')
s('throttle_body', 'ratchet 12 x4 -y; hand plug x1 +z', d='-y +z', needs='intake_hose throttle_cables', rides='plenum')
s('intake_lower', 'ratchet 12 x11 +z', d='+z', needs='plenum fuel_rail injectors')
s('exhaust_manifold_f', 'ratchet 14 x6 -x', d='-x', r=.08, needs='manifold_shield_f front_pipe', skip='condenser')
s('exhaust_manifold_r', 'ratchet 14 x6 +x', d='+x -z', needs='manifold_shield_r front_pipe')
s('manifold_shield_f', 'ratchet 10 x2 +z', d='D', r=.25)
s('manifold_shield_r', 'ratchet 10 x3 +x', d='R', r=.27)
s('mount_right', 'breaker 14 x4 +y', d='+z +y', needs='control_rod', skip='rear_box overflow_bottle', warn='Hold the engine up with a jack and a block of wood under the pan before you undo this mount.')
s('mount_front', 'breaker 14 x3 -x; ratchet 14 x2 +z', d='W', r=.17, warn='Support the engine first.')
s('mount_rear', 'breaker 14 x3 +x; ratchet 14 x2 +z', d='R', r=.05, warn='Support the engine first.', skip='inter_shaft')
s('control_rod', 'ratchet 14 x3 +z', d='+z')
s('dipstick', 'ratchet 10 x1 -x', d='F', r=.11)
# ---- transaxle
s('trans_case', 'breaker 17 x8 -y; tjack x1 -z', d='-y', r=.12, prep='atf', needs='starter axle_l inter_shaft subframe battery_tray cruise_actuator', skip='strut_f_l lca_l apron_l stab_link_l valve_body trans_pan planetary clutches countershaft differential torque_converter', note='The gears, clutches and torque converter come out with the case. Open them up on the table.')
s('torque_converter', 'ratchet 14 x6 +y', d='+y', rides='trans_case', bench=1)
s('clutches', 'snapring x3 -y', d='-y', rides='trans_case', bench=1, needs='valve_body')
s('planetary', 'snapring x2 -y', d='-y', rides='trans_case', bench=1, needs='clutches')
s('countershaft', 'breaker 30 x1 -y', d='-y', rides='trans_case', bench=1, needs='planetary')
s('differential', 'ratchet 17 x4 +y', d='+y', rides='trans_case', bench=1, needs='torque_converter')
s('valve_body', 'ratchet 10 x10 -z', d='-z', needs='trans_pan', rides='trans_case', skip='subframe axle_l')
s('trans_pan', 'ratchet 10 x12 -z', d='-z', prep='atf', rides='trans_case', skip='subframe')
s('axle_r', 'breaker 30 x1 +y; prybar x1 -z', d='+y', needs='wheel_fr knuckle_fr hub_fr', prep='atf', skip='inter_shaft')
s('axle_l', 'breaker 30 x1 -y; prybar x1 -z', d='-y', needs='wheel_fl knuckle_fl hub_fl', prep='atf', skip='trans_case differential')
s('inter_shaft', 'ratchet 14 x2 -z; prybar x1 -z', d='+y', needs='axle_r', skip='differential trans_case')
# ---- wheels and brakes
TQ = dict(torque=[104, 77])
for c in ('fr', 'fl', 'rr', 'rl'):
    o = '+y' if c[1] == 'r' else '-y'
    i = '-y' if c[1] == 'r' else '+y'
    q = 1 if c[1] == 'r' else -1
    s('cap_' + c, f'prybar x1 {o}', d=o, at=[(CORNERS[c][0] - .051, q * (abs(CORNERS[c][1]) + .0615), WZ + .051)])
    s('lugs_' + c, f'impact 21 x5 {o}', own=1, d=o, needs='cap_' + c)
    s('wheel_' + c, f'hand x1 {o}', d=o, needs='lugs_' + c, skip='tire_' + c)
    s('tire_' + c, f'prybar x2 {o}', d=o, rides='wheel_' + c, bench=1)
for c in ('fr', 'fl'):
    o, i = ('+y', '-y') if c[1] == 'r' else ('-y', '+y')
    s('hub_' + c, f'breaker 30 x1 {o}; puller x1 {o}', d=o, needs=f'rotor_{c}')
    s('rotor_' + c, f'hammer x2 {o}', d=o, needs=f'caliper_{c} pads_{c}')
    s('caliper_' + c, f'ratchet 14 x2 {i}; wrench 14 x1 {i}', d=o, r=.05, needs=f'wheel_{c}', prep='brake', skip=f'pads_{c} rotor_{c}')
    s('pads_' + c, f'hand x1 {o}', d=f'{o} -x', needs=f'caliper_{c}', skip=f'rotor_{c}')
    s('knuckle_' + c, f'impact 19 x2 +x top; fork x1 -z; ratchet 10 x1 +x', d=o, needs=f'hub_{c} dust_{c} tie_rod_{c[1]} lca_{c[1]}', skip='*')
    s('dust_' + c, f'ratchet 10 x3 {o}', d=o, needs=f'rotor_{c} hub_{c}')
for c in ('rr', 'rl'):
    o = '+y' if c[1] == 'r' else '-y'
    s('hub_' + c, f'breaker 14 x4 {o}', d=o, needs=f'drum_{c}')
    s('drum_' + c, f'hammer x2 {o}', d=o, needs=f'wheel_{c}', skip=f'hub_{c}')
    s('shoes_' + c, f'pliers x3 {o}', d=o, needs=f'drum_{c}', skip=f'hub_{c}')
# ---- suspension and steering
s('strut_f', 'impact 19 x2 +x bot; ratchet 14 x3 +z top on:mount_strut~', d='-z', needs='wheel_f~ stab_link~', skip='*')
s('mount_strut', 'spring x1 +y; impact 17 x1 +z top', d='+z', rides='strut_f~', bench=1, warn='The spring holds enough force to kill. Compress it before you touch the top nut.')
s('spring_f', 'hand x1 +y', d='+z', rides='strut_f~', bench=1, needs='mount_strut~')
s('lca', 'breaker 17 x3 -z; fork x1 -z', d='-z', needs='wheel_f~', skip='knuckle_f~')
s('stab_bar', 'ratchet 14 x4 +z', d='-z', skip='subframe', needs='stab_link_r stab_link_l')
s('stab_link', 'ratchet 14 x2 +y', d='+x', skip='*', needs='wheel_f~')
s('steering_rack', 'breaker 17 x4 +x', d='+x', needs='tie_rod_r tie_rod_l inter_steer ps_hoses', prep='ps', skip='catalyst subframe')
s('tie_rod', 'wrench 17 x1 -z; fork x1 -z; pliers x2 -z', d='+y', needs='wheel_f~', skip='*')
s('subframe', 'breaker 19 x6 -z; tjack x1 -z', d='-z', needs='lca_r lca_l stab_bar steering_rack mount_front mount_rear front_pipe')
s('torsion_beam', 'breaker 17 x4 -z; tjack x1 -z', d='-z', needs='shock_r_r shock_r_l spring_r_r spring_r_l hub_rr hub_rl shoes_rr shoes_rl', skip='fuel_tank muffler canister')
s('spring_r', 'hand x1 +y', d='+y', needs='shock_r~', skip='*')
s('shock_r', 'breaker 17 x2 +y', d='+y', needs='wheel_r~', skip='*')
s('inter_steer', 'ratchet 12 x2 +y', d='+x', skip='*')
# ---- brakes
s('brake_lines', 'line 10 x8 -z', d='-z', flex=1, prep='brake')
s('parking_cable', 'ratchet 10 x6 -z', d='-z', flex=1)
s('booster', 'ratchet 12 x4 +x', d='-x', needs='master_cyl', skip='firewall wipers apron_l')
s('master_cyl', 'line 10 x2 -y; ratchet 12 x2 -x; hand plug x1 +z', d='-x +z', prep='brake', skip='booster cowl')
s('abs', 'line 10 x6 +z; ratchet 10 x2 -x; hand plug x1 +z', d='-x +z', prep='brake')
# ---- exhaust and fuel
s('front_pipe', 'ratchet 14 x6 -z; o2 22 x1 -z', d='-z', needs='o2_sensors', skip='subframe mount_front steering_rack')
s('o2_sensors', 'o2 22 x2 +z; hand plug x2 +z', d='-z', skip='*')
s('catalyst', 'ratchet 14 x4 -z', d='-z')
s('center_pipe', 'ratchet 14 x4 -z', d='-z')
s('muffler', 'ratchet 14 x2 -z; prybar x3 -z', d='-z', needs='center_pipe?', skip='torsion_beam')
s('exhaust_shield', 'ratchet 10 x8 -z', d='-z', skip='carpet rails')
s('fuel_tank', 'ratchet 14 x4 -z; tjack x1 -z', d='-z', prep='fuel', skip='fuel_pump fuel_filler')
s('fuel_pump', 'ratchet 8 x8 +z', d='+z', rides='fuel_tank', bench=1)
s('fuel_filler', 'pliers x2 +y; ratchet 10 x3 +y', d='+y -z', needs='wheel_rr', skip='*', prep='fuel')
s('fuel_lines', 'line 14 x4 -z', d='-z', flex=1, prep='fuel')
s('fuel_rail', 'ratchet 12 x4 +z', d='+z', prep='fuel', needs='plenum')
s('injectors', 'hand plug x6 +z', d='+z', needs='fuel_rail')
s('canister', 'ratchet 10 x3 -z; pliers x2 -z', d='-z')
# ---- cooling
s('radiator', 'pliers x2 -z', d='+z', prep='coolant', needs='radiator_mounts hose_upper hose_lower fan_shroud', skip='rad_support condenser')
s('radiator_mounts', 'ratchet 12 x2 +z', d='+z')
s('condenser', 'ratchet 10 x4 -x', d='+z -x', needs='ac_lines', prep='refrigerant', skip='rad_support')
s('fan_shroud', 'ratchet 10 x4 +x; hand plug x2 +x', d='+z', needs='hose_upper', skip='fuse_box radiator')
s('fan', 'ratchet 10 x1 +x', d='+x', rides='fan_shroud', bench=1)
s('water_outlet', 'ratchet 12 x3 +z', d='+z', prep='coolant', needs='hose_upper overflow_hose')
s('radiator_cap', 'hand x1 +z', self=1, d='+z', rides='water_outlet', warn='Never open it hot. The coolant is under pressure and scalds.')
s('hose_upper', 'hand x2 +z', d='+z -x', flex=1, prep='coolant', needs='hose_clamps')
s('hose_lower', 'hand x2 +z', d='-z +z', flex=1, prep='coolant', needs='hose_clamps')
s('hose_clamps', 'flat x4 +z', d='+z', flex=1, prep='coolant')
s('thermostat', 'ratchet 10 x3 -x', d='-y', r=.08, prep='coolant', needs='hose_lower', skip='battery cruise_actuator')
s('heater_hoses', 'pliers x4 +z', d='+z', flex=1, prep='coolant')
s('bypass_hose overflow_hose', 'pliers x2 +z', d='+z', flex=1)
s('overflow_bottle', 'ratchet 10 x1 +z', d='+z', needs='overflow_hose')
s('overflow', 'ratchet 10 x2 +z', d='+z')
s('washer', 'ratchet 10 x2 +z; hand plug x1 +y', d='+z -z +x', needs='overflow?', skip='rad_support')
s('ps_reservoir', 'ratchet 10 x2 +z; pliers x2 -z', d='+z', needs='ps_boot', prep='ps')
s('ps_boot', 'flat x1 +z', d='+z')
s('ps_hoses', 'line 17 x2 +z; pliers x2 +z', d='+z', flex=1, prep='ps')
s('ac_lines', 'ratchet 10 x5 +z', d='+z', flex=1, prep='refrigerant')
# ---- air and electrical
s('airbox', 'ratchet 10 x3 +z; hand plug x1 +z', d='+z', needs='intake_hose breather_hose', skip='cowl')
s('air_filter', 'hand x4 +z', d='+z', rides='airbox', skip='*', note='Four clips hold the lid. Lift it and the filter pulls out.')
s('intake_hose', 'flat x2 +z; hand plug x1 +z', d='+z', flex=1)
s('breather_hose', 'pliers x2 +z', d='+z', flex=1)
s('resonator', 'ratchet 10 x2 +z', d='+z -x', skip='cowl')
s('rear_box', 'ratchet 10 x1 +z; hand plug x2 +z', d='+z')
s('battery', 'hand x1 +z', d='+z', needs='battery_cables battery_clamp')
s('battery_clamp', 'ratchet 10 x2 +z', d='+z', needs='battery_cables')
s('battery_tray', 'ratchet 12 x4 +z', d='+z', needs='battery')
s('battery_cables', 'wrench 10 x2 +z top', d='+z', flex=1, warn='Negative cable first, positive second. Fit them in the opposite order.')
s('fuse_box fuse_box_2', 'ratchet 10 x2 +z; hand plug x2 +z', d='+z', needs='battery_cables')
s('fuses', 'pliers x4 +z', d='+z', rides='fuse_box', skip='fuse_box')
s('cruise_actuator', 'ratchet 10 x3 +z; hand plug x1 +z', d='+z', needs='throttle_cables')
s('throttle_cables', 'wrench 12 x2 +z', d='+z', flex=1)
s('ecu', 'ratchet 10 x2 +x; hand plug x4 -z', d='-z +x', needs='glovebox battery_cables', skip='*')
s('harness_engine', 'hand plug x14 +z; ratchet 10 x2 +z', d='+z', flex=1, needs='battery_cables')
s('harness_body', 'hand plug x16 +z', d='+z', flex=1, needs='battery_cables carpet')
s('horns', 'ratchet 10 x2 -x; hand plug x2 -x', d='-x')
s('wiper_motor', 'ratchet 10 x4 +z; hand plug x1 +z', d='+z', needs='cowl', skip='*')
s('wipers', 'ratchet 14 x2 +z', d='+z')
# ---- interior
SRS = 'Airbag. Disconnect the battery and give the system time to discharge before you touch it. Carry it facing away from you.'
seats = 'seat_driver seat_pass seat_2l seat_2r seat_3l seat_3r'
s(seats, 'ratchet 14 x4 +z bot', d='+z', r=.12, skip='carpet floor roof headliner column steering_wheel airbag_d seat_belts body_shell')
s('carpet', 'trim x8 +z', d='+z', flex=1, needs=seats + ' console')
s('quarter_trim', 'trim x9 -y; phillips x3 -y', d='-y', needs='seat_belts seat_2r seat_2l seat_3r seat_3l', skip='*')
s('dash', 'ratchet 10 x6 +x; phillips x6 +x', d='+x', needs='cluster radio climate glovebox airbag_p steering_wheel shifter console', skip='carpet floor seat_driver seat_pass column pedals dash_beam')
s('dash_beam', 'ratchet 12 x8 +x', d='+x +z', needs='dash column', skip='body_shell floor hvac')
s('cluster', 'phillips x4 +x; hand plug x2 +x', d='+x', skip='steering_wheel column airbag_d')
s('radio', 'ratchet 10 x4 +x; hand plug x1 +x', d='+x', skip='shifter seat_pass')
s('climate', 'phillips x4 +x', d='+x', needs='radio', skip='shifter')
s('glovebox', 'phillips x4 +x', d='+x', skip='seat_pass')
s('hvac', 'ratchet 10 x6 +x; pliers x2 -x', d='+x', needs='dash dash_beam heater_hoses ac_lines ecu', prep='refrigerant')
s('airbag_p', 'ratchet 10 x4 +x; hand plug x1 +x', d='+x +z', needs='battery_cables glovebox', skip='dash', warn=SRS)
s('airbag_d', 'hex T30 x2 S; hand plug x1 T', d='+x', needs='battery_cables', warn=SRS)
s('console', 'phillips x4 +x', d='+x')
s('steering_wheel', 'breaker 19 x1 +x; puller x1 +x', d='+x', needs='airbag_d', skip='column cluster')
s('column', 'ratchet 12 x4 +x; hand plug x2 +x', d='+x', needs='steering_wheel inter_steer cluster shifter', skip='dash dash_beam seat_driver')
s('shifter', 'phillips x3 +x; wrench 12 x1 +x', d='+x', r=.12, skip='steering_wheel column airbag_d')
s('pedals', 'ratchet 12 x4 +x', d='+x', skip='*')
s('seat_belts', 'hex T50 x3 +y; hex T50 x3 -y', d='+z', flex=1)
s('rear_mirror', 'hex T20 x1 +x', d='+x')
s('visors', 'phillips x4 -z', d='-z')
s('dome', 'phillips x5 -z', d='-z', skip='*')
s('jack', 'hand x1 +y', d='+x +z', skip='quarter_trim_l')
s('spare', 'breaker 21 x1 -z', d='-z')
s('spare_carrier', 'ratchet 14 x2 -z', d='-z', needs='spare')

STEPS = (.01, .02, .035, .055, .08, .115, .16, .22, .30)
IGNORE = {'harness_engine', 'harness_body', 'brake_lines', 'parking_cable', 'fuel_lines', 'hood_seal'}


def spec(pid):
    """Find a part's line; left parts mirror the right-hand line."""
    if pid in S:
        return S[pid][0], dict(S[pid][1]), 0
    b, side = pid[:-2], pid[-1]
    assert b in S and side in 'rl', f'no service line for {pid}'
    g, o = S[b]
    o = dict(o)
    for k in ('needs', 'skip', 'rides'):
        if k in o:
            o[k] = re.sub(r'(\w+)~', lambda m: m[1] + side if m[1].endswith(('wheel_f', 'knuckle_f', 'wheel_r')) else f'{m[1]}_{side}', o[k])
    g = re.sub(r'on:(\w+)~', lambda m: f'on:{m[1]}_{side}', g)
    return g, o, side == 'l'


def flipdir(t, f):
    return {'+y': '-y', '-y': '+y'}.get(t, t) if f else t


def solid_of(p):
    return U([m for m, _ in PARTS[p]['geo']])


def depth_spots(pid, d, n, region, taken=()):
    """n flat, reachable spots on a part, seen from direction d. Falls back to less flat ground when a part is all curves."""
    from scipy.ndimage import maximum_filter, minimum_filter
    d = np.array(d, float) / np.linalg.norm(d)
    vs = [arrays(m) for m, _ in PARTS[pid]['geo']]
    tri = np.concatenate([v[f] for v, f in vs])
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ar = np.linalg.norm(nrm, axis=1)
    keep = (nrm @ d) > .55 * ar + 1e-14
    tri, ar = tri[keep], ar[keep]
    if not len(tri):
        return []
    span = np.ptp(tri.reshape(-1, 3), axis=0).max()
    cell = float(np.clip(span / 260, .0018, .008))
    rng = np.random.default_rng(7)
    N = int(min(500000, max(4000, ar.sum() / 2 / cell ** 2 * 5)))
    pick = rng.choice(len(tri), N, p=ar / ar.sum())
    a, b = rng.random(N), rng.random(N)
    k = a + b > 1
    a[k], b[k] = 1 - a[k], 1 - b[k]
    t = tri[pick]
    P = t[:, 0] + a[:, None] * (t[:, 1] - t[:, 0]) + b[:, None] * (t[:, 2] - t[:, 0])
    u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    q = np.stack([P @ u, P @ w], 1)
    lo = q.min(0) - 3 * cell
    ij = np.floor((q - lo) / cell).astype(int)
    sh = ij.max(0) + 4
    H = np.full(sh, -1e3)
    np.maximum.at(H, (ij[:, 0], ij[:, 1]), P @ d)
    r = max(1, int(round(.0055 / cell)))
    size = 2 * r + 1
    dev = maximum_filter(H, size) - minimum_filter(H, size)
    for tol in (.0015, .004, .010, .03, 9e9):
        ok = (dev < tol) & (H > -100) if tol < 1 else H > -100
        if ok.sum() >= n * 3:
            break
    I = np.argwhere(ok)
    C = (I + .5) * cell + lo
    X = C[:, :1] * u + C[:, 1:] * w + H[ok][:, None] * d
    if region:
        ax, sg = {'top': (2, 1), 'bot': (2, -1), 'front': (0, -1), 'rear': (0, 1)}[region]
        v = X[:, ax] * sg
        for f in (.12, .3, 1):
            m = v >= v.max() - f * (np.ptp(X[:, ax]) + 1e-9)
            if m.sum() >= n * 3:
                break
        X = X[m]
    c = X.mean(0)
    out = []
    ref = [np.array(t) for t in taken]
    if n == 1 and not ref:
        # a single fastener sits at the middle of the part, or as near to it as there is flat ground
        out.append(X[np.linalg.norm(X - (P.max(0) + P.min(0)) / 2, axis=1).argmin()])
    while len(out) < n:
        if not out and not ref:
            out.append(X[np.linalg.norm(X - c, axis=1).argmax()])
            continue
        D = np.min([np.linalg.norm(X - o, axis=1) for o in out + ref], axis=0)
        i = D.argmax()
        if D[i] < .006:
            break
        out.append(X[i])
    # run the tool around the part instead of zig-zagging
    ang = lambda x: math.atan2((x - c) @ w, (x - c) @ u)
    return sorted(out, key=ang)


def components(pid, n):
    """Centres of the n separate pieces of a part that is itself a set of fasteners."""
    ps = [m for g, _ in PARTS[pid]['geo'] for m in g.decompose()]
    cs = np.array([(np.array(m.bounding_box())[:3] + np.array(m.bounding_box())[3:]) / 2 for m in ps])
    out = []
    for c in cs:
        if not any(np.linalg.norm(c[[0, 2]] - o[[0, 2]]) < .02 for o in out):
            out.append(c)
    return out[:n]


def fasten(pid):
    g, o, flip = spec(pid)
    out, taken = [], []
    for gi, grp in enumerate(filter(None, (x.strip() for x in g.split(';')))):
        w = grp.split()
        tool = w.pop(0)
        size, n, dr, region, on, kind = '', 1, '+z', None, pid, TYPE[tool]
        for t in w:
            if re.fullmatch(r'x\d+', t):
                n = int(t[1:])
            elif t in DIR:
                dr = flipdir(t, flip)
            elif t in ('top', 'bot', 'front', 'rear'):
                region = t
            elif t.startswith('on:'):
                on = t[3:]
            elif t == 'plug':
                kind = 'plug'
            else:
                size = t
        d = np.array(DIR[dr], float)
        if o.get('at'):
            pts = [np.array(a) * [1, -1 if flip else 1, 1] for a in o['at']]
        elif gi in PARTS[pid]['seats']:
            pts = [np.array(a) for a in PARTS[pid]['seats'][gi]]
        elif o.get('own'):
            low = min(np.dot(v, d) for v in np.asarray(solid_of(pid).to_mesh().vert_properties)[:, :3])
            pts = [c + d * (low + .0084 - np.dot(c, d)) for c in components(pid, n)]     # the nut's seat: its cone starts 8.4 mm below
            kind = 'lug'
        else:
            pts = depth_spots(on, d, n, region, taken)
        taken += pts
        org = np.array(PARTS[pid].get('pivot') or (np.array(solid_of(pid).bounding_box())[:3] + np.array(solid_of(pid).bounding_box())[3:]) / 2)
        out.append(dict(t=tool, **({'s': size} if size else {}), **({'k': kind} if kind else {}), d=[round(float(x), 4) for x in d], p=[[round(float(x), 4) for x in p - org] for p in pts]))
    return pid, out


def sweep(job):
    pid, dr = job
    d = np.array(DIR[dr], float)
    A, hit = G[pid], {}
    a = BB[pid]
    for t in STEPS:
        if t > R_[pid] + 1e-6:
            break
        mv = A.translate(tuple(d * t))
        b = a + np.tile(d * t, 2)
        for q in G:
            if q == pid or q in hit or q in IGNORE:
                continue
            c = BB[q]
            if (b[:3] < c[3:] - .001).all() and (c[:3] < b[3:] - .001).all():
                key = (pid, q) if pid < q else (q, pid)
                if key not in REST:
                    REST[key] = (G[pid] ^ G[q]).volume()
                v = (mv ^ G[q]).volume() - REST[key]
                if v > 1.5e-6:
                    hit[q] = round(v * 1e6, 1)
    return pid, dr, hit


G = {k: solid_of(k).simplify(.0008) for k in PARTS}
BB = {k: np.array(g.bounding_box()) for k, g in G.items()}
REST = {}
R_ = {k: spec(k)[1].get('r', .30) for k in PARTS}


def plan():
    sp = {k: spec(k) for k in PARTS}
    W = lambda t: [x for x in (t or '').split() if not x.endswith('?')]
    for k, (g, o, f) in sp.items():
        for q in W(o.get('needs')) + W(o.get('rides')) + [x for x in W(o.get('skip')) if x != '*']:
            assert q in PARTS, f'{k}: unknown part {q}'
    dirs = {k: [flipdir(x, f) for x in o['d'].split()] for k, (g, o, f) in sp.items()}
    jobs = [(k, d) for k, (g, o, f) in sp.items() if not o.get('flex') and not o.get('bench') and o.get('skip') != '*' for d in dirs[k]]
    with mp.get_context('fork').Pool(4) as pool:
        B = {(k, d): h for k, d, h in pool.imap_unordered(sweep, jobs, chunksize=4)}
        fx = dict(pool.imap_unordered(fasten, list(PARTS), chunksize=4))
    host = {k: o.get('rides') for k, (g, o, f) in sp.items()}
    hinged = {k for k in PARTS if PARTS[k].get('hinge')}
    opts = {}
    for k, (g, o, f) in sp.items():
        A = set(W(o.get('needs')))
        if o.get('bench'):
            A.add(host[k])
        for d in dirs[k]:
            h = set(B.get((k, d), {}))
            h -= set(W(o.get('skip')))
            h = {q for q in h if not sp[q][1].get('flex')}                       # hoses, belts and wires bend aside
            h = {q for q in h if PARTS[q].get('hinge') == PARTS[k].get('hinge')} if k in hinged else h - hinged      # doors and hood stand open
            h = {host[q] or q for q in h if host[q] != k} - {k, host[k]}         # a part that comes off with another counts as that one
            opts.setdefault(k, []).append((d, A | h, h - A))
    done, order, clos, pick = set(), [], {}, {}
    while len(done) < len(PARTS):
        best = None
        for k, L in opts.items():
            if k in done:
                continue
            for d, need, _ in L:
                if need <= done:
                    c = set().union(need, *(clos[q] for q in need)) if need else set()
                    if best is None or len(c) < best[0]:
                        best = (len(c), k, d, need, c)
        if best is None:                            # a ring of parts that hold each other: give up the smallest geometric hold
            k, d, need, miss = min(((k, d, need, (need - done) & geo) for k, L in opts.items() if k not in done for d, need, geo in L if (need - done) <= geo), key=lambda x: sum(B[x[0], x[1]].get(q, 1e9) for q in x[3]), default=(None,) * 4)
            assert k, 'rules form a loop: ' + str({k: [sorted(n - done) for _, n, _ in L] for k, L in opts.items() if k not in done})
            print('  loosened', k, 'past', sorted(miss), [B[k, d].get(q) for q in miss])
            need = need - miss
            best = (0, k, d, need, set().union(need, *(clos[q] for q in need)) if need else set())
        _, k, d, need, c = best
        done.add(k), order.append(k)
        clos[k], pick[k] = c, (d, need)
    out = {}
    for n, k in enumerate(order):
        g, o, f = sp[k]
        d, need = pick[k]
        near = {q for q in need if not any(q in clos[w] for w in need if w != q)}       # list only the last thing in the way
        e = dict(o=n, fx=fx[k], d=[round(float(x), 4) for x in DIR[d]], needs=sorted(near, key=order.index))
        if 'r' in o:
            e['r'] = o['r']
        for a in ('rides', 'prep', 'warn', 'note'):
            if o.get(a):
                e[a] = o[a]
        for a in ('self', 'own', 'flex', 'bench'):
            if o.get(a):
                e[a] = 1
        if k in TORQUE:
            e['tq'] = TORQUE[k]
        out[k] = e
    return out, clos


# Tightening torque in N·m, then extra degrees where Toyota gives them. 'eng': repair manual for the 1MZ-FE engine, RM917E. 'cam': the same engine in a Camry, RM915E. 'om': the Sienna's owner's manual.
TORQUE = {k: v for ids, v in {
    'lugs_fr lugs_fl lugs_rr lugs_rl': ('om', 104), 'head_r head_f': ('eng', 54, 90), 'crankshaft': ('eng', 22, 90), 'rod_1 rod_2 rod_3 rod_4 rod_5 rod_6': ('eng', 25, 90),
    'cams_r cams_f': ('eng', 16), 'cam_pulley_r cam_pulley_f': ('eng', 125), 'crank_pulley': ('eng', 215), 'idler': ('eng', 34), 'tensioner': ('eng', 27), 'valve_cover_r valve_cover_f': ('eng', 8),
    'timing_cover_u timing_cover_l timing_cover_i': ('eng', 8.5), 'water_pump': ('eng', 8), 'oil_pickup': ('eng', 8), 'plug_1 plug_2 plug_3 plug_4 plug_5 plug_6': ('eng', 18),
    'coil_1 coil_2 coil_3 coil_4 coil_5 coil_6': ('cam', 8), 'flexplate': ('cam', 83), 'plenum': ('cam', 43), 'intake_lower': ('cam', 15), 'exhaust_manifold_r exhaust_manifold_f': ('cam', 49),
    'starter': ('cam', 42), 'ac_compressor': ('cam', 25), 'ps_pump': ('cam', 43)}.items() for k in ids.split()}


ENGINE_FIRST = (-.18, 0, 0)      # the plenum sits under the cowl, so the engine eases forward into the radiator's space before it goes up
ENGINE_OUT = 'hood resonator battery_tray airbox air_filter radiator hose_lower heater_hoses harness_engine throttle_cables fuel_lines overflow_hose bypass_hose alternator ac_compressor ps_pump axle_r axle_l inter_shaft front_pipe mount_right mount_front mount_rear cruise_actuator'.split()
JOBS = [
    ('oil', 'Change the oil filter', ['oil_filter']), ('brakes', 'Front brake pads, both sides', ['pads_fr', 'pads_fl']), ('rotor', 'Front brake rotors', ['rotor_fr', 'rotor_fl']), ('battery', 'Battery', ['battery']),
    ('air', 'Engine air filter', ['air_filter']), ('plugs', 'All six spark plugs', [f'plug_{i}' for i in range(1, 7)]), ('alt', 'Alternator', ['alternator']), ('starter', 'Starter', ['starter']),
    ('radiator', 'Radiator', ['radiator']), ('strut', 'Right front strut and spring', ['strut_f_r', 'mount_strut_r', 'spring_f_r']), ('belt', 'Timing belt and water pump', ['timing_belt', 'water_pump']),
    ('axle', 'Right front axle', ['axle_r']), ('pump', 'Fuel pump', ['fuel_pump']), ('head', 'Front cylinder head', ['head_f']), ('engine', 'Pull the engine and transaxle', ['@engine']), ('trans', 'Transaxle', ['trans_case']), ('all', 'Strip the whole van', ['*'])]


def assembly():
    """Engine, transaxle and everything still bolted to them, lifted out as one."""
    ids = [k for k, p in PARTS.items() if p['mod'] == 'engine' and k not in ENGINE_OUT and k != 'mount_right']
    ids += ['oil_filter', 'water_outlet', 'radiator_cap', 'thermostat'] if 'thermostat' in PARTS else []
    return sorted(set(ids) & set(PARTS))


if __name__ == '__main__':
    t = time.time()
    out, clos = plan()
    asm = assembly()
    gone = set(ENGINE_OUT).union(*(clos[k] for k in ENGINE_OUT)) | {k for k in PARTS if PARTS[k].get('hinge')}
    whole = U([G[k] for k in asm if k not in gone])
    rest = [k for k in PARTS if k not in gone and k not in asm and k not in IGNORE - {'hood_seal'} and PARTS[k]['mod'] in ('body', 'bay', 'chassis') and out[k].get('rides') not in gone]
    hits = {}
    for f, h in [(f, 0) for f in (.25, .5, .75, 1)] + [(1, h / 100) for h in range(3, 90, 6)]:
        for k in rest:
            v = (whole.translate((ENGINE_FIRST[0] * f, 0, h)) ^ G[k]).volume() * 1e6
            if v > 3:
                hits[k] = max(hits.get(k, 0), round(v))
    print('engine lift still touches', hits)
    import tools
    meta = {k: dict(name=v['name'], use=v['use'], home=[round(c, 4) for c in v['home']], rot=v['rot'], kind=v['kind']) for k, v in tools.T.items()}
    views = Path(__file__).parent / 'views.json'
    if views.exists():
        for k, v in json.loads(views.read_text()).items():
            if k in out:
                out[k].update(v)
    assert all('v' in e for e in out.values()), 'run views.py: ' + str([k for k in out if 'v' not in out[k]])
    P_ = Path(__file__).resolve().parent.parent / 'web' / 'assets' / 'service.json'
    P_.write_text(json.dumps(dict(jobs=[dict(id=a, name=b, parts=c) for a, b, c in JOBS], engine=dict(needs=ENGINE_OUT, first=ENGINE_FIRST, parts=[k for k in asm if k not in gone]), tools=meta, tables=dict(at=tools.TABLES, size=tools.TABLE), parts=out), separators=(',', ':'), ensure_ascii=False).replace('},"', '},\n"'))
    n = sum(len(f['p']) for e in out.values() for f in e['fx'])
    used = {}
    for e in out.values():
        for f in e['fx']:
            used[f['t']] = used.get(f['t'], 0) + len(f['p'])
    print(len(out), 'parts,', n, 'fasteners,', round(time.time() - t), 's;', used)
    if '-v' in sys.argv:
        for k, e in out.items():
            print(f"{k:20s} {len(clos[k]):3d}  {e['d']}  needs {e['needs']}")
