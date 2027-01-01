"""How every part comes off: fasteners, tools, order. Writes web/assets/service.json.

Bolt spots come from the part's own seats (see registry.P). Parts without seats get spots found on their surface: flat, reachable
from the side the tool comes from, spread out.
Removal order is worked out by sliding each solid along its exit path and recording what it hits, plus shop rules listed here.
Bolt counts of the parts listed in TORQUE follow Toyota's repair manuals for this engine (RM917E, and RM915E for the engine in a Camry). Neither is
the Sienna's own manual. Where the engine's own bolts are drawn (engine_van.py), their places, number and sizes come from there. Other bolt counts and socket sizes are typical for a Toyota of this era.
The wheel nut torque (104 N·m, 77 ft·lbf) is from the 2003 owner's manual.

SPEC line:  part: 'group; group' | options     group: tool [size] xN direction [region]
directions are van axes (+x rear, +y passenger, +z up). R and F are square to the rear and front cylinder banks, U and N up and down along the engine, which leans to the rear, W is square to the windshield,
D down and forward, S up the steering column, T down it, A, B, C, E, K and P the ways of single parts past the frame rail, the cowl and the glass. * is the way the drawn bolts of that group point, *1 those of group 1 (engine_van.py). 'nut' after a tool draws a nut in place of a bolt, 'bare' draws nothing: the part shows it."""
import json, math, multiprocessing as mp, re, sys, time
from pathlib import Path
import numpy as np
from geo import *
import registry

for m_ in ('body', 'gearbox', 'engine_van', 'chassis', 'bay', 'interior', 'spare'):
    __import__(m_)
PARTS = registry.PARTS
from chassis import CORNERS, WZ
from engine_van import ALONG, UP
DIR = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1), 'R': tuple(ALONG[1]), 'F': tuple(ALONG[-1]), 'U': tuple(UP), 'N': tuple(-UP), 'W': (-.62, 0, .785), 'D': (-.62, 0, -.785), 'S': (.8376, 0, .5462), 'T': (-.8376, 0, -.5462),
       'A': (-.174, .985, 0), 'B': (-.5, .707, -.5), 'C': (-.5, 0, -.866), 'E': (-.1, -.1, -.99), 'P': (.612, .612, .5), 'K': (-.936, 0, .351)}
TYPE = dict(ratchet='hex', breaker='hex', impact='hex', wrench='hex', line='flare', phillips='screw', flat='clamp', hex='hex', trim='clip', pliers='clamp', snapring='', plug='', o2='', filter='', puller='', fork='', spring='', glass='', cutter='weld', prybar='', hammer='', hand='', crane='', tjack='')

# hang = where a part waits, still on its last group of fasteners, when it only has to make room (Toyota ACRM033V2, chapter 33: do not disconnect the flexible hose, always support the caliper)
# options: d = exit directions to try, needs = shop rules, flex = bends out of the way, rides = comes off with that part, bench = only once that part is on the bench,
# first = (direction, metres), a short move that comes before the way out; jack = how far the jack holds the engine aside meanwhile, once its right mount is loose; both are checked like the way out,
# apart = a set of pieces that come off one by one, each by whichever of the ways d suits it; a>b there means 50 mm along a, then b,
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
s('bumper_f', 'trim x6 +z top; phillips x6 -z; ratchet 10 x2 +x', d='-x', needs='grille', skip='fender_r fender_l')      # its ends spring out over the edges of the fenders
s('bumper_f_bar', 'ratchet 12 x6 -x', d='-x')
s('bumper_r', 'trim x4 +z top; phillips x4 -z; ratchet 10 x2 +x', d='+x')
s('bumper_r_bar', 'ratchet 12 x6 +x', first=('+x', .010), d='.19,-.09,-.98', r=.25)      # back off its bolts, then down past the lip of the body
s('grille', 'trim x5 +z top', d='-x')
s('fender', 'ratchet 10 x5 +z top; ratchet 10 x2 -z', d='+y', needs='liner_f~ headlight~ bumper_f')
s('fender_r', 'ratchet 10 x5 +z top; ratchet 10 x2 -z', d='+y', needs='liner_f_r headlight_r bumper_f antenna')      # the antenna goes through the passenger's fender
s('liner_f', 'trim x8 -z', d='-z', needs='wheel_f~', r=.15, skip='bumper_f fender~ strut_f~')
s('door_f door_s', 'ratchet 12 x4 -x; hand plug x1 -x', d='+y')
s('door_f_glass', 'ratchet 10 x2 -y', d='+z', rides='door_f~', needs='door_f_trim~')
s('door_f_trim door_s_trim', 'phillips x3 -y; trim x7 -y', d='-y', rides='door_f~')
S['door_s_trim'] = ('phillips x2 -y; trim x7 -y', dict(d='-y', rides='door_s~'))
s('door_s_glass', 'phillips x4 -y', d='+y', rides='door_s~', needs='door_s_trim~')
s('mirror', 'ratchet 10 x3 -y', d='+y', rides='door_f~')
s('window_lift', 'ratchet 10 x4 -y; ratchet 10 x2 -y', d='-y', rides='door_f~', needs='door_f_trim~ door_f_glass~', skip='door_f~ door_lock~', note='Fold its arms and feed it out through the opening in the door, with the motor on it.')
s('window_motor', 'phillips x3 -y; hand plug x1 +x', d='+y', rides='window_lift~', bench=1, needs='door_f_trim~', warn='The spring on the regulator turns the toothed arm by itself once the motor is off. Clamp the arm first.')
s('door_lock', 'hex T30 x3 +x; hand plug x1 -z', d='-y', rides='door_f~', needs='door_f_trim~', skip='door_f~ window_lift~', note='Unclip the two long rods at the inside handle first, then feed the lock out through the opening in the door.')
s('speaker_f', 'phillips x3 -y; hand plug x1 +z', d='-y', rides='door_f~', needs='door_f_trim~')
s('door_lamp', 'trim x1 -y', d='-y', rides='door_f_trim~')
s('roof', 'cutter x16 +z', d='+z', needs='headliner roof_rail_r roof_rail_l roof_bars windshield')
s('side', 'cutter x18 +y', d='+y', needs='door_f~ door_s~ fender~ quarter_glass~ quarter_trim~ taillight~ roof')
S['side_l'] = ('cutter x18 -y', dict(d='-y', needs='door_f_l door_s_l fender_l quarter_glass_l quarter_trim_l taillight_l roof fuel_door fuel_filler'))
s('fuel_door', 'phillips x2 -y', d='-y')
s('quarter_glass', 'glass x1 +y', d='+y', needs='quarter_trim~')
s('roof_rail', 'hex T30 x4 +z', d='+z', needs='roof_bars')
s('roof_bars', 'hex T30 x4 +z', d='+z')
s('cowl', 'trim x7 +z', first=('K', .0855), d='+z', needs='wipers hood_seal washer_nozzles', skip='fender_r')      # out from under the glass first; its corners bend past the fenders
s('windshield', 'glass x1 -x', d='W', needs='wipers cowl rear_mirror')
s('hatch', 'ratchet 12 x4 -x top; hand plug x1 -x', d='+x', needs='hatch_struts')
s('hatch_glass', 'glass x1 +x', d='+x', rides='hatch', needs='hatch_trim')
s('hatch_trim', 'phillips x2 -x; trim x8 -x', d='-x', rides='hatch', skip='hatch_struts')
s('hatch_struts', 'flat x4 +y', d='-x', r=.10)
s('hatch_lock', 'ratchet 10 x3 -x; hand plug x1 +y', d='-x', rides='hatch', needs='hatch_trim')
s('rear_wiper', 'ratchet nut 10 x1 +x', d='+x', rides='hatch', note='Mark where the blade rests on the glass before you pull the arm off.')
s('rear_wiper_motor', 'ratchet 10 x3 -x; ratchet 10 x2 -x; hand plug x1 -z', d='-x', rides='hatch', needs='hatch_trim rear_wiper')
s('rear_nozzle', 'trim x1 +x', d='+x', flex=1, rides='hatch')
s('license_lamp', 'ratchet nut 10 x3 -x', d='+x', rides='hatch', needs='hatch_trim', note='To change a bulb, only the small Phillips screws of its lens come out.')
s('hatch_lamp', 'ratchet nut 10 x3 -x; hand plug x1 -y', d='+x', rides='hatch', needs='hatch_trim')
s('headlight', 'ratchet 10 x3 +z; hand plug x2 +x', d='-x', needs='grille turn_signal~')
s('turn_signal', 'phillips x1 +z; hand plug x1 +x', d='-.719,.695,0', note='The owner’s manual takes the lamp off with one Phillips screw to change its bulb.')
s('fog_cover', 'trim x2 +x', d='-x', rides='bumper_f')
s('antenna', 'hand x1 +z', d='+z', flex=1, needs='liner_f_r', note='Turn the pole counterclockwise and take it off first. The nut on top holds the foot; holder and cable come out from below, with the wheel liner off.')
s('taillight', 'phillips x2 +x; hand plug x1 -x', d='+x')
s('stoplight', 'phillips x2 -x; hand plug x1 -x', d='-x', rides='hatch', needs='hatch_trim')
WELD = 'The shell is spot-welded. A body shop would drill or grind the welds, and nobody does this for a repair.'
# the seams of welded sheets overlap, and the cutter opens them: skip names the sheet on the other side
s('body_shell', 'cutter x30 +z', d='+z', needs='roof side_r side_l firewall dash hood_hinges hatch hatch_struts headliner seat_belts carpet', skip='floor', warn=WELD)
s('floor', 'cutter x24 +z', d='+z', needs='carpet body_shell', skip='wheelhouses', warn=WELD)
s('rails', 'cutter x18 -z', d='-z', needs='subframe torsion_beam floor', warn=WELD)
s('wheelhouses', 'cutter x12 +z', d='+z', needs='body_shell', warn=WELD)
s('firewall', 'cutter x16 -x', d='-x +z', needs='dash dash_beam hvac booster pedals cowl windshield harness_engine wiper_motor', warn=WELD, skip='body_shell')
s('apron', 'cutter x10 +z', d='+z +y', needs='strut_f~ fender~ hood', warn=WELD)
s('rad_support', 'cutter x8 -x', first=('.75,0,-.66', .060), d='-.66,0,-.75', r=.20, needs='radiator condenser hood_latch bumper_f_bar horns headlight_r headlight_l washer hood_prop fuse_box', warn=WELD)
s('rockers', 'cutter x14 -z', d='-z', needs='side_r side_l', skip='body_shell', warn=WELD)
s('headliner', 'trim x10 -z', d='-z', r=.12, needs='visors dome rear_mirror quarter_trim_r quarter_trim_l')
s('hood_seal', 'hand x1 +z', flex=1, d='+z')
s('cowl_shield', 'trim x3 -x', d='-x +z')
s('washer_nozzles', 'trim x2 +z', d='+z', flex=1)
# ---- engine
HEAD = {'r': 'rear', 'f': 'front'}
s('engine_cover', 'ratchet 10 x3 *', d='U +z')
s('oil_cap', 'hand x1 F', self=1, d='F', rides='valve_cover_f')
s('block', 'crane x1 +z', d='+z', needs='head_r head_f crankshaft oil_pump water_pump inlet_housing knock_sensors rear_seal flexplate starter bracket_alt bracket_ps mount_front mount_rear')
s('main_caps', 'breaker 12pt x16 *; ratchet 12 x4 *; ratchet 12 x4 *', d='N', needs='oil_pan oil_pickup oil_pump flexplate rear_seal')
s('crankshaft', 'hand x1 N', d='N', needs='main_caps ' + ' '.join(f'rod_{i}' for i in range(1, 7)))
s('rear_seal', 'ratchet 10 x6 *', d='-y', r=.05, needs='flexplate oil_pan')
s('knock_sensors', 'hand bare x1 *; hand bare x1 *; ratchet 27 bare x1 *; ratchet 27 bare x1 *', self=1, d='U', needs='intake_lower inlet_housing')
s('crank_sensor', 'ratchet 10 x1 *; hand bare x1 *', d='*1', r=.05)
for i in range(1, 7):
    DIR[f'up{i}'] = tuple(-np.array(PARTS[f'rod_{i}']['ways'][0]))
    b, n = ('R', 'r') if i % 2 else ('F', 'f')
    s(f'rod_{i}', 'breaker 12pt x2 *', d=f'N * up{i} {b}', r=.08, apart=1, needs=f'oil_pan oil_pickup head_{n} gasket_{n}', note='Turn the crank until this piston stands lowest. Take the cap off below, then push rod and piston out through the top of the cylinder together.')      # the cap goes down, the rod up through its bore
    s(f'piston_{i}', f'snapring x1 {b}', d=b, r=.12, rides=f'rod_{i}', bench=1, note='It comes out with its rod. On the bench the snap rings come out and the pin is pushed through.')
    s(f'coil_{i}', 'ratchet 10 x1 *; hand bare x1 *', d=b, needs='plenum' if n == 'r' else 'engine_cover', r=.10)
    s(f'plug_{i}', f'plug 16 x1 {b}', self=1, d=b, r=.10, needs=f'coil_{i}')
s('oil_pan', 'ratchet 12 x12 *; ratchet nut 12 x2 *; ratchet 10 x3 *; ratchet 10 x10 *; ratchet nut 10 x2 *', first=('+y', .006), d='C N', r=.08, apart=1, prep='oil', needs='front_pipe dipstick bell_cover bracket_alt', note='Two pans, one below the other. The steel one comes down first, then the aluminum one: tip it to clear the front crossmember. The two bolts into the gearbox come out too: move both pans about 6 mm toward the belts, off the bell. Toyota’s Camry manual also takes them off with the crossmember in place.')
s('oil_pickup', 'ratchet nut 10 x2 *; ratchet 10 x1 *', d='N', r=.09, needs='oil_pan')
s('oil_pump', 'ratchet 10 x6 *; ratchet 12 x2 *; ratchet 14 x1 *', d='+y', r=.05, needs='crank_sprocket crank_sensor oil_pan oil_pickup')
s('oil_filter', 'filter x1 *', self=1, d='*', r=.08, prep='oil')
s('flexplate', 'breaker 14 x8 *', d='-y', r=.15, needs='trans_case')
for n, b in (('r', 'R'), ('f', 'F')):
    mine = (1, 3, 5) if n == 'r' else (2, 4, 6)
    s(f'gasket_{n}', 'hand x1 ' + b, d=b, needs=f'head_{n}')
    s(f'head_{n}', 'breaker 12pt x8 *; hex 8 x1 *', d=b, r=.10, prep='coolant', needs=f'cams_{n} intake_lower water_outlet exhaust_manifold_{n} timing_cover_i cam_pulley_{n} ' + ' '.join(f'plug_{i}' for i in mine))
    s(f'valves_{n}', f'snapring x12 {b}', d=b, rides=f'head_{n}', bench=1)
    s(f'cams_{n}', 'ratchet 10 x20 *', d=b, needs=f'valve_cover_{n} timing_cover_i', r=.08)
    s(f'valve_cover_{n}', 'ratchet 10 x9 *', d=b, r=.08, needs=' '.join(f'coil_{i}' for i in mine) + (' plenum' if n == 'r' else ' engine_cover'))
    s(f'cam_pulley_{n}', 'breaker 19 x1 *', d='+y', r=.05, needs='timing_belt')
s('cam_valves', 'ratchet 10 x1 *; ratchet 10 x1 *; ratchet 10 x1 *; ratchet 10 x1 *; hand bare x1 *; hand bare x1 *; hand bare x1 *; hand bare x1 *', d='U * *1 *2 *3 *4 *5 *6 *7', apart=1, r=.06, needs='plenum')
s('crank_sprocket', 'ratchet 10 x1 *; puller x1 +y', d='+y', r=.05, needs='timing_belt')
s('timing_belt', 'hand x1 +y', d='+y', r=.05, needs='tensioner timing_cover_u timing_cover_l mount_upper', warn='Line up the timing marks first and take a photo. Keep the crank and cams still while the belt is off.')
s('idler', 'hex 10 x1 *', d='+y', r=.05, needs='timing_belt')
s('tensioner', 'ratchet 12 x2 *; hex 10 x1 *', d='+y', r=.05, needs='timing_cover_l timing_cover_u mount_upper', skip='ps_pump bracket_ps')      # passes the slotted plate of the pump at an angle
s('water_pump', 'ratchet 10 x4 *; ratchet nut 10 x2 *', d='+y', r=.07, prep='coolant', needs='timing_belt timing_cover_i')
s('timing_cover_i', 'ratchet 10 x6 *; ratchet 12 x2 *', d='+y', r=.05, needs='cam_pulley_r cam_pulley_f idler')
s('timing_cover_u', 'ratchet 10 x5 *', d='+y', r=.07, needs='control_rod timing_cover_l')
s('timing_cover_l', 'ratchet 10 x2 *', d='+y', r=.05, needs='crank_pulley')
s('crank_pulley', 'breaker 22 x1 *; puller x1 +y', first=('+y', .030), d='C', r=.115, needs='belt_alt belt_ps wheel_fr liner_f_r', note='The frame rail leaves 48 mm in front of the pulley, and it needs 28 to come off the shaft. Then it goes down past the rail.')
s('alternator', 'ratchet 14 x1 *; ratchet 12 x1 *; hand bare x1 *', d='-.61,.2,.77 W', r=.20, needs='belt_alt battery_cables', note='Set the belt first. Then Toyota tightens the 14 mm pivot bolt, and the 12 mm lock bolt last.')
s('bracket_alt', 'ratchet nut 14 x3 *; ratchet nut 14 x2 *; ratchet 12 x1 *; ratchet 10 x1 *; ratchet 12 x2 *', d='-x +y>-x', r=.12, apart=1, needs='alternator ac_compressor')
s('ac_compressor', 'ratchet 12 x2 *; ratchet 12 x1 *; ratchet 12 x1 *; ratchet nut 12 x1 *; hand bare x1 *', d='-x C F', r=.12, needs='belt_alt ac_lines', prep='refrigerant')
s('ps_pump', 'ratchet 14 x1 *; ratchet 14 x1 *; hand bare x1 *', d='+x', r=.06, needs='belt_ps ps_hoses wheel_fr', prep='ps')
s('bracket_ps', 'ratchet 14 x2 *; ratchet 14 x1 *; ratchet 14 x1 *', d='+x +y', r=.12, needs='ps_pump')
s('belt_alt', 'wrench 12 bare x1 *', d='+y', flex=1)
s('belt_ps', 'wrench 14 bare x2 +y', at=[p for g in (0, 1) for p in PARTS['ps_pump']['seats'][g]], d='+y', flex=1, needs='belt_alt')
s('starter', 'hand bare x1 *; ratchet 14 x2 *', d='-y', r=.045, needs='battery_support cruise_actuator')      # ACRM033, 19-25: battery with tray, cruise control actuator, the starter's connector, its two bolts; it comes out with its cable
s('starter_cable', 'wrench 12 bare x1 *', d='-y', flex=1, bench=1, rides='starter', note='The nut sits on the side toward the engine. Toyota takes the starter out first and undoes it then.')
s('plenum', 'hex 8 x2 *; ratchet nut 14 x2 *; ratchet 12 x1 *; ratchet 12 x1 *; ratchet 14 x1 *; ratchet 14 x1 *', first=('U', .035), d='P', r=.12, needs='throttle_cables throttle_hoses intake_hose engine_cover')
s('intake_flap', 'ratchet nut 10 x4 *; hand bare x1 *', d='*', r=.12, rides='plenum')
s('throttle_body', 'ratchet 12 x2 *; ratchet nut 12 x2 *; hand bare x1 *; hand bare x1 *', d='* +z', needs='intake_hose throttle_cables throttle_hoses', rides='plenum')
s('intake_lower', 'ratchet 12 x9 *; ratchet nut 12 x2 *', d='U', r=.16, apart=1, needs='plenum fuel_rail injectors')
s('exhaust_manifold_f', 'ratchet nut 14 x6 *; ratchet nut 14 x1 *; ratchet 14 x1 *', d='* -x', r=.08, needs='front_pipe af_sensors')
s('exhaust_manifold_r', 'ratchet nut 14 x6 *', first=('*', .022), d='E', r=.22, needs='front_pipe af_sensors ps_pump', note='Off its studs, then straight down between the engine and the steering rack.')
s('af_sensors', 'hand bare x1 *; hand bare x1 *; o2 22 x1 *; o2 22 x1 *', d='U * *1 *2 *3', apart=1, r=.06, self=1)
s('mount_upper', 'ratchet nut 12 x1 *; ratchet nut 12 x1 *; ratchet 12 x1 *', d='+y', r=.085, needs='control_rod belt_alt timing_cover_u timing_cover_l', skip='alternator', note='The fork of the alternator’s bracket sits behind the head of the pivot bolt. Slacken that bolt a few turns, as for the belt, and the fork slides out.')
s('mount_front', 'breaker 14 x2 *; breaker 17 x1 *; breaker 14 x2 *', d='W', r=.045, warn='Support the engine first.', note='The big bolt on top gets the 87 N·m. The two bolts into the frame take 52 N·m (38 ft·lbf).')
s('mount_damper', 'ratchet 14 x2 *; ratchet 12 x2 *', d='-x +z', r=.10)
s('mount_rear', 'breaker 14 x2 *; ratchet 14 x2 *', d='0,-.5,.87', r=.05, warn='Support the engine first.')
s('control_rod', 'ratchet 14 x1 *; breaker 14 x3 *; ratchet 14 x2 *', d='+z', r=.12, needs='cowl_shield overflow_hose', note='Lift it about 100 mm, bring it 80 mm forward, then take it up.')
s('dipstick', 'ratchet 10 x1 *', d='F', r=.11)
# ---- transaxle
s('mount_left', 'breaker 14 x2 *; breaker 14 x2 *; breaker 14 x3 *; breaker nut 17 x2 *', first=('0,-.6,.8', .030), jack=(0, 0, .030), d='-.95,-.3,0', r=.10, warn='Lift the gearbox about 30 mm with a jack and a block of wood, so that the studs come up out of the frame.')
s('bell_cover', 'ratchet 10 x2 *', d='*1', needs='front_pipe')
s('shaft_bracket', 'breaker 14 x3 *', d='*', r=.055, needs='inter_shaft')
s('trans_case', 'breaker 17 x5 -y; breaker 17 x1 +y; breaker 14 x2 +y; tjack x1 -z', d='-y', jack=(0, .024, 0), r=.012, prep='atf', needs='cooler_lines atf_tube starter bell_cover axle_l inter_shaft subframe mount_left mount_front mount_rear mount_damper battery_support cruise_actuator', note='The gears, clutches and torque converter come out with the case. It has to come 36 mm off the dowels of the engine, and the left frame rail leaves only 12. So push the engine 24 mm toward the passenger side on its jack first. Open the gears up on the table.')
s('torque_converter', 'ratchet 14 x6 +y', d='+y', rides='trans_case', bench=1)
s('clutches', 'snapring x3 *', d='+y', rides='trans_case', bench=1, needs='trans_pump valve_body')
s('planetary', 'hand x1 +y', d='+y', rides='trans_case', bench=1, needs='clutches', note='The piston of the first and reverse brake comes out last. Toyota pushes it out with compressed air through its oil channel.')
s('countershaft', 'breaker 30 x1 -y', d='-y', rides='trans_case', bench=1, needs='overdrive planetary differential')
s('differential', 'hand x1 +x', d='+x', rides='trans_case', bench=1, needs='diff_carrier')
s('valve_body', 'ratchet 10 x10 *', d='-z', needs='trans_pan', rides='trans_case')
s('atf_tube', 'ratchet 12 x1 *', d='+z U -.2,.2,.96', prep='atf')
s('cooler_lines', 'pliers x4 *; line 17 bare x1 *; line 17 bare x1 *', d='-x -z', flex=1, prep='atf')
s('trans_pan', 'ratchet 10 x17 *', first=('-1,0,-.1', .030), d='-z', prep='atf', rides='trans_case')
s('trans_upper_cover', 'ratchet 10 x9 *', d='*', rides='trans_case', bench=1, note='Eight bolts take 9.8 N·m. The ninth, bolt A in Toyota’s drawing, takes 19.6 N·m.')
s('trans_end_case', 'ratchet 12 x12 -y', d='-y', rides='trans_case', bench=1)
s('overdrive', 'snapring x1 -y', d='-y', rides='trans_case', bench=1, needs='trans_end_case')
s('trans_pump', 'ratchet 12 x7 *', d='+y', rides='trans_case', bench=1, needs='torque_converter', note='Toyota pulls it out of the case with a special puller.')
s('diff_retainer_r', 'ratchet 12 x5 +y', d='+y', r=.10, rides='trans_case', bench=1)
s('diff_retainer_l', 'ratchet 12 x6 -y', d='-y', r=.10, rides='trans_case', bench=1)
s('diff_carrier', 'ratchet 14 x10 *', d='+x', rides='trans_case', bench=1, needs='diff_retainer_r diff_retainer_l')
s('axle_r', 'breaker 30 x1 +y; prybar x1 -z', d='+y', r=.115, needs='wheel_fr knuckle_fr hub_fr', prep='atf', note='Pull the inner joint apart first, then swing the shaft back past the engine mount.')
s('axle_l', 'breaker 30 x1 -y; prybar x1 -z', d='-y', r=.08, needs='wheel_fl knuckle_fl hub_fl', prep='atf', note='Pull the inner joint about 80 mm out of the gearbox, then swing the shaft back past the engine mount.')
s('inter_shaft', 'ratchet 14 x1 *; snapring x1 *; prybar x1 -z', d='+y', r=.115, needs='axle_r', note='Pull it out of the bearing bracket, then swing its outer end back past the engine mount.')
# ---- wheels and brakes
TQ = dict(torque=[104, 77])
for c in ('fr', 'fl', 'rr', 'rl'):
    o = '+y' if c[1] == 'r' else '-y'
    i = '-y' if c[1] == 'r' else '+y'
    q = 1 if c[1] == 'r' else -1
    s('cap_' + c, f'prybar x1 {o}', d=o, at=[(CORNERS[c][0] - .144, q * (abs(CORNERS[c][1]) + .0940), WZ + .144)], note='Pry gently at the edge with the flat end of the wheel wrench: the plastic breaks when it is cold. Going back on, its cutout goes over the valve.')
    s('lugs_' + c, f'impact 21 x5 {o}', own=1, d=o, needs='cap_' + c)
    s('wheel_' + c, f'hand x1 {o}', d=o, needs='lugs_' + c)
    s('tire_' + c, f'prybar x2 {o}', d=o, rides='wheel_' + c, bench=1)
for c in ('fr', 'fl'):
    o, i = ('+y', '-y') if c[1] == 'r' else ('-y', '+y')
    s('hub_' + c, f'breaker 30 x1 {o}; puller x1 {o}', d=o, needs=f'rotor_{c}')
    s('rotor_' + c, f'hammer x2 {o}', d=o, needs=f'caliper_{c} pads_{c}')
    s('caliper_' + c, f'ratchet 14 x2 {i}; wrench 14 x1 {i}', d='-x', r=.10, needs=f'wheel_{c}', prep='brake', hang=(-.07, -.06 if c[1] == 'r' else .06, .16),
      note='For work behind it, leave the hose on and hang the caliper from a wire. It must never hang by its hose.')
    s('pads_' + c, f'hand x1 {o}', d='-.95,0,-.3', r=.10, needs=f'caliper_{c}')
    s('knuckle_' + c, f'impact 19 x2 +x top', d=o, needs=f'hub_{c} dust_{c} tie_rod_{c[1]} ball_joint_{c[1]} abs_sensor_{c[1]}')
    s('dust_' + c, f'ratchet 10 x3 {o}', d=o, needs=f'rotor_{c} hub_{c}')
for c in ('rr', 'rl'):
    o = '+y' if c[1] == 'r' else '-y'
    s('hub_' + c, f'breaker 14 x4 {o}', d=o, needs=f'drum_{c}')
    s('drum_' + c, f'hammer x2 {o}', d=o, needs=f'wheel_{c}')
    s('shoes_' + c, f'pliers x3 {o}', d=o, needs=f'drum_{c}', skip=f'hub_{c}')
# ---- suspension and steering
s('strut_f', 'impact 19 x2 +x bot; ratchet 14 x3 +z top on:mount_strut~', first=('-z', .032), d='.56,.24,-.79', r=.15, needs='wheel_f~ stab_link~', skip='knuckle_f~ hub_f~ rotor_f~ caliper_f~ dust_f~ pads_f~ axle~', note='Lower it until its three studs are out of the tower, then swing the knuckle out of its bracket.')
s('mount_strut', 'spring x1 +y; impact 17 x1 +z top', d='+z', rides='strut_f~', bench=1, warn='The spring holds enough force to kill. Compress it before you touch the top nut.')
s('spring_f', 'hand x1 +y', d='+z', rides='strut_f~', bench=1, needs='mount_strut~')
s('ball_joint', 'wrench 22 x1 +z; fork x1 +z', d='-z', needs='lca~', skip='knuckle_f~', note='Pull the cotter pin first. The new one goes in after the nut is tight.')
s('abs_sensor', 'ratchet 10 x1 -y; ratchet 12 x1 +z; hand plug x1 -y', d='+y .5,.8,0 +x', r=.05, needs='wheel_f~', skip='knuckle_f~ strut_f~', flex=1)
s('lca', 'breaker nut 17 x2 *; breaker 17 x1 *; breaker 19 x2 *; breaker 19 x1 *', first=('-z', .032), d='+y', needs='wheel_f~ stab_link~', skip='knuckle_f~ hub_f~ dust_f~ rotor_f~ caliper_f~ pads_f~ ball_joint~', note='With the two nuts and the bolt out, push the arm down off the studs of the ball joint. Swing the knuckle out, then slide the arm out from between the frame’s two plates. On the Camry of the same family Toyota takes the engine out first, to reach the two front bolts (ACRM033V2 26-13).')
s('stab_bar', 'ratchet 14 x4 +z', first=('0,-.72,.69', .020), d='.95,-.27,-.15', r=.20, needs='stab_link_r stab_link_l')
s('stab_link', 'ratchet 14 x2 +y', first=('-y', .030), d='-x +z +x -.7,0,.7 -.7,0,-.7 .7,0,-.7 -z', r=.10, needs='wheel_f~')
s('steering_rack', 'breaker 17 x2 +x', first=('+z', .038), d='+y -y +x .6,0,.8 .8,0,.6 +z', r=.22, needs='tie_rod_r tie_rod_l inter_steer ps_hoses', prep='ps')
s('tie_rod', 'wrench 17 x1 -z; fork x1 -z; pliers x2 -z', d='.35,.92,.15', r=.10, skip='knuckle_f~', needs='wheel_f~')
s('subframe', 'breaker 19 x6 -z; tjack x1 -z', d='-z', needs='lca_r lca_l stab_bar steering_rack mount_front mount_rear mount_left mount_damper front_pipe')
s('torsion_beam', 'breaker 17 x4 -z; tjack x1 -z', d='-z', needs='shock_r_r shock_r_l spring_r_r spring_r_l hub_rr hub_rl shoes_rr shoes_rl')
s('spring_r', 'hand x1 +y', d='+y', r=.10, needs='shock_r~', skip='torsion_beam rails fuel_filler')
s('shock_r', 'breaker 17 x1 +y; ratchet 14 x1 +z', first=('-z', .075), d='.56,.24,-.79', r=.15, needs='wheel_r~')
s('inter_steer', 'ratchet 12 x2 +y', d='+x', r=.08, skip='column firewall floor')
# ---- brakes
s('brake_lines', 'line 10 x8 -z', d='-z', flex=1, prep='brake')
s('parking_cable', 'ratchet 10 x6 -z', d='-z', flex=1)
s('booster', 'ratchet 12 x4 +x', d='-.68,.70,-.21', r=.20, needs='master_cyl')
s('master_cyl', 'line 10 x2 -y; ratchet 12 x2 -x; hand plug x1 +z', d='-x +z', prep='brake')
s('abs', 'line 10 x6 +z; ratchet 10 x2 +z; hand plug x1 +y', d='-x +z', prep='brake')
# ---- exhaust and fuel
s('front_pipe', 'ratchet nut 14 x2 *; ratchet nut 14 x2 *; ratchet 14 x2 *; ratchet 14 x2 *', d='-z', note='Take new nuts and new gaskets at the manifolds and a new ring in the ball joint: Toyota marks all of them as not reusable.')
s('o2_sensors', 'ratchet nut 10 x2 *; hand plug x1 *', d='*', r=.03, note='It sits on two studs, with a gasket that has to be new.')
s('catalyst', 'prybar x2 -z', d='-z', needs='front_pipe center_pipe o2_sensors', note='On the real van the two spring bolts in front and the two flange bolts behind are enough. Here its neighbors carry those bolts, so they come off first.')
s('center_pipe', 'ratchet 14 x2 *; prybar x2 *; ratchet 12 x2 *', d='-z', needs='muffler', skip='torsion_beam', note='Its rear pipe passes over the axle beam: lower the muffler first, then thread the pipe out toward the front.')
s('muffler', 'ratchet 14 x2 *; prybar x1 *', d='-z')
s('exhaust_shield', 'ratchet nut 10 x11 -z', d='-z')
s('fuel_tank', 'ratchet 14 x4 -z; tjack x1 -z', d='-z', prep='fuel', skip='fuel_filler')
s('fuel_pump', 'ratchet 8 x8 +z; phillips x5 +z', d='+z', rides='fuel_tank', bench=1)
s('fuel_filler', 'pliers x2 -y; ratchet 10 x3 -y', d='-z -y', needs='wheel_rl', skip='quarter_trim_l fuel_tank wheelhouses torsion_beam body_shell', prep='fuel')
s('fuel_lines', 'line 14 x4 -z', d='-z', flex=1, prep='fuel')
s('fuel_rail', 'ratchet 10 x2 *; ratchet 10 x2 *; ratchet 12 x1 *', d='U', r=.18, prep='fuel', needs='plenum')
s('injectors', 'hand bare x3 *; hand bare x3 *', d='U', r=.10, needs='fuel_rail')
s('canister', 'ratchet 10 x2 +y; pliers x2 +z', d='-z')
# ---- cooling
s('radiator', 'pliers x2 -z', d='+z', prep='coolant', needs='radiator_mounts hose_upper hose_lower fan_shroud fan_shroud_2 cooler_lines')
s('radiator_mounts', 'ratchet 12 x2 +z', d='+z')
s('condenser', 'ratchet 10 x4 -x', d='-.09,.21,-.97', r=.20, needs='ac_lines', prep='refrigerant')
for k, f in (('fan_shroud', 'fan_l'), ('fan_shroud_2', 'fan_r')):
    s(k, 'ratchet 10 x2 +x; hand plug x1 +x', d='.18,.2,.96 .18,-.2,.96 +z', r=.25, needs='hose_upper', skip='radiator', note='Two bolts at the top. Lift it, so that its two pegs come out of the loops on the lower tank.')
    s(f, 'ratchet 10 x1 +x', d='+x', rides=k, bench=1)
s('water_outlet', 'ratchet 12 x2 *; ratchet nut 12 x2 *; hand bare x1 *', d='* +z', prep='coolant', needs='hose_upper overflow_hose bypass_hose')
s('radiator_cap', 'hand x1 U', self=1, d='U', rides='water_outlet', warn='Never open it hot. The coolant is under pressure and scalds.')
s('hose_upper', 'hand x2 +z', d='+z -x', flex=1, prep='coolant', needs='hose_clamps')
s('hose_lower', 'hand x2 +z', d='-z +z', flex=1, prep='coolant', needs='hose_clamps')
s('hose_clamps', 'flat x4 +z', d='+z', flex=1, prep='coolant')
s('thermostat', 'ratchet nut 10 x3 *; ratchet 12 x1 *', d='-y -x', r=.08, prep='coolant', needs='hose_lower')
s('inlet_housing', 'ratchet 10 x8 *; ratchet nut 10 x2 *', d='-y', r=.18, needs='head_r head_f thermostat bypass_hose')
s('heater_hoses', 'pliers x4 +z', d='+z', flex=1, prep='coolant')
s('bypass_hose slim_hose overflow_hose', 'pliers x2 +z', d='+z', flex=1)
s('overflow_bottle', 'ratchet 10 x1 +z', d='+z', needs='overflow_hose')
s('overflow', 'ratchet 10 x2 +z', d='+z')
s('washer', 'ratchet 10 x2 +z; hand plug x1 +y', first=('+x', .005), d='-.58,-.82,0', r=.20, needs='overflow?')
s('rear_washer_pump', 'phillips x2 +x; hand plug x1 +z', d='+x', rides='washer')
s('ps_reservoir', 'ratchet 10 x3 -y; pliers x1 +z', d='+z -y', needs='ps_boot', prep='ps', skip='ps_hoses')
s('ps_boot', 'flat x1 +z', d='+z')
s('ps_hoses', 'line 17 x1 +z; wrench 24 bare x1 *; pliers x2 +z', d='+z', flex=1, prep='ps')
s('ac_lines', 'ratchet 10 x3 +z; ratchet nut 10 x1 *; ratchet nut 10 x1 *; wrench 17 bare x2 +z', d='+z', flex=1, prep='refrigerant')
s('ac_receiver', 'ratchet 10 x2 +z', d='.7,-.2,.7', needs='ac_lines', prep='refrigerant', note='Close both openings at once. The drying agent inside takes up water from the air.')
# ---- air and electrical
s('airbox', 'ratchet 10 x3 +z', d='+z', needs='intake_hose breather_hose')
s('air_inlet', 'ratchet 10 x1 +z', d='+z -.3,0,.95')
s('air_filter', 'hand x4 +z', d='-.25,0,.97', rides='airbox', note='Four clips hold the lid. Lift it and the filter pulls out.')
s('intake_hose', 'flat x2 +z; hand plug x1 +z', d='+z', flex=1)
s('breather_hose', 'pliers x2 +z', d='+z', flex=1)
s('resonator', 'ratchet 10 x2 +z', d='+z -x')
s('rear_box', 'ratchet 10 x1 +z; hand plug x2 +z', d='+z')
s('battery', 'hand x1 +z', d='+z', needs='battery_cables battery_clamp')
s('battery_clamp', 'ratchet 10 x2 +z', d='+z', needs='battery_cables')
s('battery_tray', 'hand x1 +z', d='+z', needs='battery')
s('battery_support', 'ratchet 12 x4 +z', d='+z', needs='battery_tray')
s('battery_cables', 'wrench 10 x2 +z top; wrench 10 nut x1 +z', d='+z', flex=1, warn='Negative cable first, positive second. Fit them in the opposite order.')
FUSE = 'Ignition off first. A new fuse has the same amperes as the old one, never more.'
s('fuse_lid fuse_lid_2', 'hand x1 +z', d='+z')
s('fuse_box', 'ratchet 10 x2 +z; hand plug x2 +z', d='+z', needs='battery_cables fuse_lid')
s('fuse_box_2', 'ratchet 10 x2 +z; hand plug x2 -x', d='+z', needs='battery_cables fuse_lid_2')
s('fuses', 'pliers x4 +z', d='+z', rides='fuse_box', needs='fuse_lid', warn=FUSE)
s('fuses_2', 'pliers x4 +z', d='+z', rides='fuse_box_2', needs='fuse_lid_2', warn=FUSE)
s('coin_box', 'hand x1 +x', d='+x', r=.15, rides='dash')
s('fuses_3', 'pliers x4 +x', d='+x', r=.10, rides='junction_dash', needs='coin_box', skip='dash coin_box', warn=FUSE, note='One by one, through the opening of the small box.')
s('junction_dash', 'ratchet 10 x2 +x; hand plug x4 -x', d='+x', r=.15, rides='dash_beam', needs='dash battery_cables')
s('relays_dash', 'pliers x4 -x', d='-x', rides='junction_dash', bench=1, note='They plug into the back of the block, so the block has to come out first.')
s('ac_fuse', 'ratchet 10 x1 +x', d='+x', r=.15, rides='dash_beam', needs='dash')
s('dimmer mirror_switch', 'trim x1 +x', d='.99,0,-.12', rides='dash')
s('hazard_switch clock', 'trim x1 +z', d='.537,0,.843', rides='dash')
s('flasher', 'ratchet 10 x1 +x; hand plug x1 -z', d='.6,0,-.8 +x', r=.12)
s('relay_holders', 'phillips x2 +y; hand plug x2 -z', d='+y', r=.12)
s('switch_row', 'trim x1 +x', d='+x', r=.15, rides='console')
s('outlets', 'trim x2 +x', d='+x', r=.15, rides='console')
s('obd_plug', 'phillips x2 -z', d='-z .2,0,-.98', rides='dash')
s('stalk_light', 'phillips x2 +x; hand plug x1 +x', d='S', r=.20, rides='column', needs='steering_wheel', skip='column', note='The two covers round the column come off first, with three screws from below.')
s('stalk_wiper', 'phillips x2 +x; hand plug x1 +x', d='S', r=.20, rides='column', needs='steering_wheel', skip='column shifter', note='The two covers round the column come off first, with three screws from below.')
s('ignition_switch', 'phillips x2 -y; hand plug x1 -y', d='-y', rides='column', bench=1, skip='column stalk_light', note='It is only the electric half. The key lock stays where it is.')
s('stop_switch', 'wrench 14 x1 +x; hand plug x1 +z', d='+x', rides='pedals', bench=1, note='Set it so that the lights come on as soon as you touch the pedal, and go out when you let go.')
s('parking_switch', 'phillips x1 -y; hand plug x1 +z', d='-y', rides='parking_pedal', bench=1)
s('window_switches', 'phillips x2 +z', d='+z', r=.06, rides='door_f_trim_l', skip='door_f_l')
s('window_switch_r', 'phillips x2 +z', d='+z', r=.06, rides='door_f_trim_r', skip='door_f_r')
s('door_switch', 'phillips x1 -x; hand plug x1 -x', d='-x')
s('slide_switch', 'phillips x1 +x; hand plug x1 +x', d='+x')
s('slide_contact', 'phillips x2 +x; hand plug x1 +x', d='+x')
s('slide_pins', 'phillips x2 -x', d='-x', r=.10, rides='door_s~')
s('cruise_actuator', 'ratchet 10 x3 +z; hand plug x1 +z', d='+z', needs='throttle_cables battery_support')      # its foot lies under the tray (ACRM033, 19-22)
s('throttle_cables', 'wrench 17 bare x1 *; wrench 17 bare x1 *', d='+z', flex=1)
s('throttle_hoses', 'pliers x6 *', d='-y', flex=1, needs='intake_hose throttle_cables', prep='coolant')
s('ecu', 'ratchet 10 x2 +x; hand plug x4 -z', d='-z', r=.15, needs='glovebox battery_cables')
s('harness_engine', 'hand plug x37 +z; ratchet 10 x2 +z', d='+z', flex=1, needs='battery_cables')
s('harness_body', 'hand plug x16 +z', d='+z', flex=1, needs='battery_cables carpet')
s('horns', 'ratchet 10 x2 -x; hand plug x2 -x', d='-x')
s('wiper_motor', 'ratchet 10 x4 +z; hand plug x1 +z', d='-x', r=.15, needs='cowl')
s('wipers', 'ratchet 14 x2 +z', d='+z')
# ---- interior
SRS = 'Airbag. Disconnect the battery and give the system time to discharge before you touch it. Carry it facing away from you.'
seats = 'seat_driver seat_pass seat_2l seat_2r seat_3l seat_3r'
s(seats, 'ratchet 14 x4 +z bot', d='+z', r=.12)
S['seat_driver'] = (S['seat_driver'][0], dict(d='-y', r=.12))      # clear of the steering wheel, out through its door
s('carpet', 'trim x8 +z', d='+z', flex=1, needs=seats + ' console')
s('speaker_r', 'phillips x4 -y; hand plug x1 +x; phillips x3 -y', d='-y', needs='quarter_trim~')
s('quarter_trim', 'trim x9 -y; phillips x3 -y', d='-y', r=.08, skip='headliner fuel_filler', needs='seat_belts seat_2r seat_2l seat_3r seat_3l')
s('dash', 'ratchet 10 x6 +x; phillips x6 +x', d='+x', r=.10, needs='cluster radio climate glovebox airbag_p steering_wheel shifter console column')
s('dash_beam', 'ratchet 12 x8 +x', d='.94,.05,.33', r=.20, needs='dash column')
s('cluster', 'phillips x4 +x; hand plug x2 +x', d='+x', skip='steering_wheel column airbag_d')
s('radio', 'ratchet 10 x4 +x; hand plug x1 +x', d='.985,0,.17', r=.17)
s('climate', 'phillips x4 +x', d='+x', r=.15)
s('glovebox', 'phillips x4 +x', d='+x', r=.06, skip='seat_pass')
s('hvac', 'ratchet 10 x6 +x; pliers x2 -x', d='+x', needs='dash dash_beam heater_hoses ac_lines ecu', prep='refrigerant')
s('airbag_p', 'ratchet 10 x4 +x; hand plug x1 +x', d='+z', r=.16, needs='battery_cables glovebox', warn=SRS)
s('airbag_d', 'hex T30 x2 S; hand plug x1 T', d='+x', needs='battery_cables', warn=SRS)
s('console', 'phillips x4 +x', d='+x', r=.15, needs='radio', skip='seat_pass seat_driver')
s('aux_box', 'hand x1 +x', d='+x', r=.15, rides='console')
s('ashtray', 'hand x1 +x', d='+x', r=.12, rides='console')
s('steering_wheel', 'breaker 19 x1 +x; puller x1 +x', d='+x', r=.10, needs='airbag_d', skip='column')
s('column', 'ratchet 12 x4 +x; hand plug x2 +x', d='+x', r=.20, needs='steering_wheel inter_steer cluster shifter')
s('shifter', 'phillips x3 +x; wrench 12 x1 +x', first=('-.92,-.2,.35', .015), d='-.44,.35,-.83', r=.10, skip='column')
s('parking_pedal', 'ratchet 12 x3 +x', d='.32,.3,-.9', r=.15)
s('pedals', 'ratchet 12 x4 +x', first=('.3,.95,.11', .015), d='.32,-.72,-.61', r=.15)
s('seat_belts', 'hex T50 x3 +y; hex T50 x3 -y', d='+z', flex=1)
s('rear_mirror', 'hex T20 x1 +x', d='+x')
s('visors', 'phillips x4 -z', d='-z')
s('dome', 'phillips x5 -z', d='-z')
s('jack', 'hand x1 +y', d='+x +z')
s('spare', 'breaker 21 x1 -z', d='-z', skip='spare_carrier')      # the plate of the carrier tips and goes through the hub hole
s('spare_carrier', 'ratchet 14 x2 -z', d='-z', needs='spare')

STEPS = (.01, .02, .03, .04, .055, .07, .085, .10, .12, .14, .16, .19, .22, .26, .30)
GEARS = 'trans_case trans_pan valve_body bell_cover shaft_bracket trans_end_case trans_upper_cover diff_carrier diff_retainer_r diff_retainer_l'.split()                          # what a jack under the engine lifts with it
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
            o[k] = re.sub(r'(\w+)~', lambda m: m[1] + side if m[1].endswith(('wheel_f', 'knuckle_f', 'wheel_r', 'rotor_f', 'caliper_f', 'pads_f', 'hub_f', 'dust_f')) else f'{m[1]}_{side}', o[k])
    g = re.sub(r'on:(\w+)~', lambda m: f'on:{m[1]}_{side}', g)
    return g, o, side == 'l'


def star(pid, t, gi=0):
    """* or *2: the way the drawn bolts of this group, or of group 2, point"""
    k = f'{pid}{t[1:] or gi}'
    DIR[k] = PARTS[pid]['ways'][int(t[1:] or gi)]
    return k


def flipdir(t, f):
    """The name of a direction, mirrored for a left part. 'x,y,z' is a direction of its own."""
    if ',' in t:
        x, y, z = map(float, t.split(','))
        t = f'{x:g},{-y if f else y:g},{z:g}'
        DIR[t] = tuple(np.array(list(map(float, t.split(',')))) / math.hypot(x, y, z))
        return t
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
        size, n, dr, region, on, kind = '', 1, '+z', None, pid, TYPE.get(tool, '')
        for t in w:
            if re.fullmatch(r'x\d+', t):
                n = int(t[1:])
            elif t in DIR:
                dr = flipdir(t, flip)
            elif t in ('top', 'bot', 'front', 'rear'):
                region = t
            elif t.startswith('on:'):
                on = t[3:]
            elif t[0] == '*':
                dr = star(pid, t, gi)
            elif t in ('plug', 'nut', 'bare'):
                kind = t.replace('bare', '')
            else:
                size = t
        d = np.array(DIR[dr], float)
        if o.get('at'):
            pts = [np.array(a) * [1, -1 if flip else 1, 1] for a in o['at']]
        elif gi in PARTS[pid]['seats']:
            pts = [np.array(a) for a in PARTS[pid]['seats'][gi]]
            assert len(pts) == n or 'ways' not in PARTS[pid], f'{pid}: {grp} has {len(pts)} drawn'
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


def slide(A, n, pid, d, first=None):
    """What solid A, body n of a part or all of it, runs into on its way out along d: {part: cm3}"""
    a, f, off, hit = np.array(A.bounding_box()), FIRST.get(pid) if first is None else first, np.array(spec(pid)[1].get('jack', (0, 0, 0)), float), {}
    for u in ([f * k for k in (.25, .5, .75, 1)] if f is not None else []) + [d * t + (0 if f is None else f) for t in [*(t for t in STEPS if t < R_[pid] - .004), R_[pid]]]:
        mv = A.translate(tuple(map(float, u)))
        b = a + np.tile(u, 2)
        on = mv.translate(tuple(map(float, -off))) if off.any() else mv                  # as the engine sees it while the jack holds it aside
        for q in G:
            if q == pid or q in hit or q in IGNORE:
                continue
            m, h = (on, b - np.tile(off, 2)) if PARTS[q]['mod'] == 'engine_van' or q in GEARS else (mv, b)
            c = BB[q]
            if (h[:3] < c[3:] - .001).all() and (c[:3] < h[3:] - .001).all():
                if (pid, n, q) not in REST:
                    REST[pid, n, q] = (A ^ G[q]).volume()
                v = (m ^ G[q]).volume() - REST[pid, n, q]
                if v > 1.5e-6:
                    hit[q] = round(v * 1e6, 1)
    return hit


def sweep(job):
    pid, dr = job
    o = spec(pid)[1]
    if not o.get('apart'):
        return pid, dr, slide(G[pid], 0, pid, np.array(DIR[dr], float))
    out = {}                                                                             # pieces that come off one after the other: each takes the way that suits it best
    for n, (m, _) in enumerate(PARTS[pid]['geo']):
        ways = [(None, star(pid, x) if x[0] == '*' else flipdir(x, spec(pid)[2])) if '>' not in x else (np.array(DIR[x.split('>')[0]], float) * .050, x.split('>')[1]) for x in o['d'].split()]
        hits = [{q: v for q, v in slide(m, n, pid, np.array(DIR[x], float), a).items() if q not in (o.get('needs') or '').split() and not spec(q)[1].get('flex') and spec(q)[1].get('rides') != pid} for a, x in ways]
        out.update(min(hits, key=lambda h: sum(h.values())))
    return pid, dr, out


G = {k: solid_of(k).simplify(.0008) for k in PARTS}
BB = {k: np.array(g.bounding_box()) for k, g in G.items()}
REST = {}
R_ = {k: spec(k)[1].get('r', .30) for k in PARTS}
FIRST = {k: np.array(DIR[star(k, o['first'][0]) if o['first'][0][0] == '*' else flipdir(o['first'][0], f)], float) * o['first'][1] for k in PARTS for _, o, f in [spec(k)] if o.get('first')}        # a short move that comes before the way out


def plan():
    sp = {k: spec(k) for k in PARTS}
    W = lambda t: [x for x in (t or '').split() if not x.endswith('?')]
    for k, (g, o, f) in sp.items():
        for q in W(o.get('needs')) + W(o.get('rides')) + [x for x in W(o.get('skip')) if x != '*']:
            assert q in PARTS, f'{k}: unknown part {q}'
    dirs = {k: [star(k, x) if x[0] == '*' else flipdir(x, f) for x in o['d'].split()[:1 if o.get('apart') else None]] for k, (g, o, f) in sp.items()}
    jobs = [(k, d) for k, (g, o, f) in sp.items() if not o.get('flex') and not o.get('bench') and o.get('skip') != '*' for d in dirs[k]]
    with mp.get_context('fork').Pool(4) as pool:
        B = {(k, d): h for k, d, h in pool.imap_unordered(sweep, jobs, chunksize=4)}
        fx = dict(pool.imap_unordered(fasten, list(PARTS), chunksize=4))
    host = {k: o.get('rides') for k, (g, o, f) in sp.items()}
    chain = {k: [k] for k in sp}                                                 # a part, what it rides on, what that rides on
    for c in chain.values():
        while host[c[-1]]:
            c.append(host[c[-1]])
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
            h = {host[q] or q for q in h if k not in chain[q]} - {k, host[k]}         # a part that comes off with another counts as that one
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
        if 'hang' in o:
            e['hang'] = o['hang']
        for a in ('rides', 'prep', 'warn', 'note'):
            if o.get(a):
                e[a] = o[a]
        if k in FIRST:
            e['first'] = [round(float(x), 4) for x in FIRST[k]]
        for a in ('self', 'own', 'flex', 'bench'):
            if o.get(a):
                e[a] = 1
        if k in TORQUE:
            e['tq'] = TORQUE[k]
        elif k in TORQUES:
            assert len(TORQUES[k]) == sum(g.get('k') in BOLT for g in e['fx']), k
            for g, tq in zip([g for g in e['fx'] if g.get('k') in BOLT], TORQUES[k]):
                if tq:
                    g['tq'] = tq
        out[k] = e
    return out, clos


# Tightening torque in N·m, then extra degrees where Toyota gives them. 'eng': repair manual for the 1MZ-FE engine, RM917E. 'cam': the same engine in a Camry, RM915E. 'sis': the 3.3 liter sister of this engine, RM1088E. 'aus': the Australian Camry with this engine and gearbox, ACRM033V2. 'sie': Toyota's workshop sheets for the Sienna of 2001 to 2003: exhaust, front hub, timing belt (data/drawings.md). 'box': the gearbox A541E, Toyota's repair manual for the Australian Camry of August 2002. 'om': the Sienna's owner's manual.
TORQUE = {k: v for ids, v in {
    'lugs_fr lugs_fl lugs_rr lugs_rl': ('om', 104), 'mount_upper': ('sie', 28), 'rod_1 rod_2 rod_3 rod_4 rod_5 rod_6': ('eng', 25, 90),
    'cams_r cams_f': ('eng', 16), 'cam_pulley_r cam_pulley_f': ('sie', 125), 'crank_pulley': ('sie', 215), 'idler': ('sie', 43), 'valve_cover_r valve_cover_f': ('eng', 8),
    'timing_cover_u timing_cover_l': ('sie', 8.5), 'ball_joint_r ball_joint_l': ('sie', 123), 'tie_rod_r tie_rod_l': ('sie', 49), 'hub_fr hub_fl': ('sie', 294), 'dust_fr dust_fl': ('sie', 8.3), 'knuckle_fr knuckle_fl': ('sie', 210), 'wipers': ('sie', 20), 'crank_sprocket': ('eng', 8), 'water_pump rear_seal crank_sensor dipstick': ('eng', 8), 'cam_valves': ('sis', 8), 'intake_flap': ('cam', 15), 'oil_pickup': ('eng', 8), 'plug_1 plug_2 plug_3 plug_4 plug_5 plug_6': ('eng', 18),
    'coil_1 coil_2 coil_3 coil_4 coil_5 coil_6': ('cam', 8), 'flexplate': ('cam', 83), 'intake_lower': ('cam', 15), 'exhaust_manifold_r': ('cam', 49),
    'starter': ('cam', 42), 'starter_cable': ('cam', 9.8), 'ps_pump': ('cam', 43), 'knock_sensors': ('cam', 39), 'inlet_housing': ('cam', 8), 'throttle_body': ('cam', 20), 'water_outlet': ('cam', 15),
    'shaft_bracket': ('cam', 64), 'bell_cover': ('cam', 7.8), 'trans_pan': ('box', 4.9), 'trans_upper_cover': ('box', 9.8), 'trans_end_case': ('box', 25), 'diff_carrier': ('box', 39), 'diff_retainer_r diff_retainer_l': ('box', 19), 'trans_pump': ('box', 22), 'countershaft': ('box', 280), 'valve_body': ('cam', 10.8), 'torque_converter': ('cam', 41),
    'inter_shaft': ('cam', 32), 'axle_r axle_l': ('sie', 294)}.items() for k in ids.split()}
# Parts whose bolts differ: one torque for each group of bolts, in the order of the part's line above. None: not on any page we have.
# RM917E 03-6; RM915E 03-8, 03-17 to 03-24, 03-28, 03-45, 14-153, 14-168, 17-19
TORQUES = {k: [q and (src, *(q if isinstance(q, tuple) else (q,))) for q in v] for k, src, v in [
    ('alternator', 'cam', [58, 18]), ('bracket_alt', 'cam', [58, 43, 18, 8, 25]), ('bracket_ps', 'cam', [32, 32, 43]), ('ac_compressor', 'cam', [25, 25, 25, 26]), ('plenum', 'cam', [43, 43, 20, 20, 39, 39]),
    ('fuel_rail', 'cam', [10, 10, 20]), ('exhaust_manifold_f', 'cam', [49, 34, 34]), ('thermostat', 'cam', [8, 20]), ('mount_front', 'cam', [64, 87, 52]), ('mount_damper', 'aus', [48, None]),
    ('control_rod', 'cam', [64, 64, None]), ('trans_case', 'cam', [64, 64, 37]), ('front_pipe', 'sie', [62, 62, 33, 43]), ('center_pipe', 'sie', [56, 19]), ('muffler', 'sie', [43]),
    ('head_r', 'eng', [(54, 90), 19]), ('head_f', 'eng', [(54, 90), 19]), ('main_caps', 'eng', [(22, 90), 27, 27]), ('oil_pump', 'eng', [8, 20, 43]), ('oil_pan', 'eng', [20, 20, 8, 8, 8]),
    ('timing_cover_i', 'eng', [8.5, 28]), ('tensioner', 'sie', [27, 34]), *((f'lca_{q}', 'sie', [127, 127, 206, 206]) for q in 'rl'), *((f'caliper_f{q}', 'sie', [107, None]) for q in 'rl'), *((f'strut_f_{q}', 'sie', [210, None]) for q in 'rl'), *((f'abs_sensor_{q}', 'sie', [7.8, 29]) for q in 'rl')]}
BOLT = 'hex', 'nut', 'lug', 'flare'
assert not set(TORQUE) & set(TORQUES)


# Engine, gearbox and front frame come down together (RM915E 14-156 to 14-163, 2002 Camry, same engine): what has to be loose first, what comes along, and how far down it goes before it can move forward under the bumper
ENGINE_OUT = 'battery_support airbox air_filter resonator intake_hose breather_hose hose_upper hose_lower heater_hoses overflow_hose slim_hose bypass_hose harness_engine throttle_cables throttle_hoses cooler_lines cruise_actuator fuel_lines ps_hoses ac_lines belt_alt belt_ps alternator ac_compressor starter axle_r axle_l inter_shaft front_pipe control_rod lca_r lca_l tie_rod_r tie_rod_l stab_link_r stab_link_l inter_steer'.split()
ENGINE_FIRST = (0, -.010, 0)                                                            # the steering pump needs this to pass the right frame rail
ENGINE_WITH, ENGINE_FREE, ENGINE_DOWN = 'subframe steering_rack stab_bar mount_left mount_front mount_rear mount_damper'.split(), ['subframe'], .80
JOBS = [
    ('oil', 'Change the oil filter', ['oil_filter']), ('brakes', 'Front brake pads, both sides', ['pads_fr', 'pads_fl']), ('rotor', 'Front brake rotors', ['rotor_fr', 'rotor_fl']), ('battery', 'Battery', ['battery']),
    ('air', 'Engine air filter', ['air_filter']), ('plugs', 'All six spark plugs', [f'plug_{i}' for i in range(1, 7)]), ('alt', 'Alternator', ['alternator']), ('starter', 'Starter', ['starter']),
    ('radiator', 'Radiator', ['radiator']), ('strut', 'Right front strut and spring', ['strut_f_r', 'mount_strut_r', 'spring_f_r']), ('belt', 'Timing belt and water pump', ['timing_belt', 'water_pump']),
    ('axle', 'Right front axle', ['axle_r']), ('pump', 'Fuel pump', ['fuel_pump']), ('head', 'Front cylinder head', ['head_f']), ('engine', 'Lower the engine and gearbox out', ['@engine']), ('trans', 'Transaxle', ['trans_case']), ('all', 'Strip the whole van', ['*'])]


def assembly():
    """Engine, transaxle, the front frame under them and everything still bolted to them, taken out as one."""
    ids = [k for k, p in PARTS.items() if p['mod'] in ('gearbox', 'engine_van') and k not in ENGINE_OUT] + ENGINE_WITH
    return sorted(set(ids) & set(PARTS))


if __name__ == '__main__':
    t = time.time()
    out, clos = plan()
    asm = assembly()
    gone = set(ENGINE_OUT).union(*(clos[k] for k in ENGINE_OUT)) | {k for k in PARTS if PARTS[k].get('hinge')}
    whole = U([G[k] for k in asm if k not in gone])
    box_ = np.array(whole.bounding_box())
    rest = [k for k in PARTS if k not in gone and k not in asm and k not in IGNORE - {'hood_seal'} and PARTS[k]['mod'] in ('body', 'bay', 'chassis') and out[k].get('rides') not in gone]
    hits = {}
    for x, h in [(0, 0)] + [(0, h / 1000) for h in (5, 10, 20, 35, 50, 70, 90, 120)] + [(0, h / 100) for h in range(16, 80, 4)] + [(x / 10, ENGINE_DOWN) for x in range(0, 16, 2)]:
        u = tuple(map(float, np.array(ENGINE_FIRST) - (x, 0, h)))
        b = box_ + np.tile(u, 2)
        for k in rest:
            if (b[:3] >= BB[k][3:]).any() or (BB[k][:3] >= b[3:]).any():
                continue
            v = (whole.translate(u) ^ G[k]).volume() * 1e6
            if v > .05:
                hits[k] = max(hits.get(k, 0), round(v, 1))
    print('engine on its way down touches', hits)
    import tools
    meta = {k: dict(name=v['name'], use=v['use'], home=[round(c, 4) for c in v['home']], rot=v['rot'], kind=v['kind']) for k, v in tools.T.items()}
    views = Path(__file__).parent / 'views.json'
    if views.exists():
        for k, v in json.loads(views.read_text()).items():
            if k in out:
                out[k].update(v)
    P_ = Path(__file__).resolve().parent.parent / 'web' / 'assets' / 'service.json'
    P_.write_text(json.dumps(dict(jobs=[dict(id=a, name=b, parts=c) for a, b, c in JOBS], engine=dict(needs=ENGINE_OUT, free=ENGINE_FREE, first=ENGINE_FIRST, down=ENGINE_DOWN, parts=[k for k in asm if k not in gone]), tools=meta, tables=dict(at=tools.TABLES, size=tools.TABLE), parts=out), separators=(',', ':'), ensure_ascii=False).replace('},"', '},\n"'))
    assert all('v' in e for e in out.values()), 'new parts without a view, run views.py and then this again: ' + str([k for k in out if 'v' not in out[k]])      # after the file is written: views.py reads it
    n = sum(len(f['p']) for e in out.values() for f in e['fx'])
    used = {}
    for e in out.values():
        for f in e['fx']:
            used[f['t']] = used.get(f['t'], 0) + len(f['p'])
    print(len(out), 'parts,', n, 'fasteners,', round(time.time() - t), 's;', used)
    if '-v' in sys.argv:
        for k, e in out.items():
            print(f"{k:20s} {len(clos[k]):3d}  {e['d']}  needs {e['needs']}")
