"""Circuits that work: writes web/assets/live.json for web/js/live.js.

Each circuit is a small net: pins (n), what sits between them (e), wires (w) with the color Toyota gave them, and faults to try (f). The page solves the net like a real one (web/js/net.js),
so voltages, currents and the state of every relay follow from it and are written down nowhere.

n: pin: (x, y on the drawing, what the meter calls it, place in the van)
e: kind, name, pins ... 'when' says when a contact is closed: k = a control of the page, v = the voltage at a pin. on/off give a switch with a gap: closed above on until it falls below off, or the other way round
w: pin, pin, color, corners on the drawing. Color '' is a copper track inside a box, '?' a wire whose color is in none of our sheets
Place: 'fuse:22', 'slot:side:5', 'ecu:E8', 'ground:G100', 'wire:alternator' (the plug of that wire in codes.json), 'spot:...' (SPOT below). None: inside a box, no wire in the van ends there."""
import json
from pathlib import Path
import numpy as np
import wires as W

ROOT = Path(__file__).resolve().parents[1]
FANS, ENGINE, AC, CHARGE, TEST = range(5)
SOURCES = [dict(name='Fan circuit, posted for a 2001 Sienna', url='https://www.2carpros.com/questions/cooling-fan-not-functioning--1707955'),
           dict(name='Engine wiring, posted for a 2002 Sienna', url='https://www.2carpros.com/questions/2002-toyota-sienna-fuel-pump-relay--613297'),
           dict(name='A/C circuit, posted for a 2001 Sienna', url='https://www.2carpros.com/questions/toyota-sienna-2001-toyota-sienna-fine-relay--482586'),
           dict(name='Charging circuit, posted for a 1999 Sienna', url='https://www.2carpros.com/questions/i-am-stumped--1679323'),
           dict(name='Toyota’s tests of the switches and fan relays, posted for a 2002 Sienna', url='https://www.2carpros.com/questions/cooling-only-run-when-defrost-is-on--1632775')]
KEY = dict(k='key', name='Key', opts=['Off', 'On'], v=1)
RUN = dict(k='key', name='Key', opts=['Off', 'On', 'Engine runs'], v=1)
on = lambda k, n=1: dict(k=k, min=n)
live = lambda p, v=9: dict(v=p, min=v)

CIRCUITS = {}
CIRCUITS['fans'] = dict(
    name='Radiator fans', size=(344, 546), src=[FANS, TEST], parts=['fan_l', 'fan_r', 'thermostat'], cam=dict(on=['fan_l', 'fan_r', 'fuse_box_2', 'thermostat'], fit=1.05, dir=(.62, .55, .95)),
    say='Two fans, two speeds, three relays. Slow: the fans stand in a row and share the voltage. Fast: each gets all of it.',
    doubt='For vans without the towing package, like yours. Where the two temperature switches and the grounds sit exactly is our estimate.',
    ctl=[KEY, dict(k='temp', name='Coolant', min=20, max=110, v=80, unit='°C', f=True), dict(k='ac', name='A/C', opts=['Off', 'On'], v=0), dict(k='idle', name='Let it idle in traffic', toggle=True, v=0)],
    n=dict(a22=(30, 34, 'Fuse 22, feed side', 'fuse:22'), b22=(30, 58, 'Fuse 22, far side', 'fuse:22'), bx=(30, 88, 'Long box, where the feed from fuse 22 comes in', 'slot:side:5'), c2=(30, 110, 'Long box, the way out to the fan relays', 'slot:side:5'),
           a52=(214, 34, 'Fuse 52, feed side', 'fuse:52'), b52=(214, 58, 'Fuse 52, far side', 'fuse:52'),
           m5=(170, 100, 'Main relay, pin 5', 'slot:side:5'), m3=(170, 150, 'Main relay, pin 3', 'slot:side:5'), m1=(214, 100, 'Main relay, pin 1', 'slot:side:5'), m2=(204, 150, 'Main relay, pin 2', 'slot:side:5'), g101=(170, 166, 'Ground G101', 'ground:G101'),
           a43=(150, 198, 'Fuse 43, feed side', None), b43=(150, 222, 'Fuse 43, far side', None), a42=(300, 198, 'Fuse 42, feed side', None), b42=(300, 222, 'Fuse 42, far side', 'fuse:42'),
           f11=(96, 234, 'Fan relay No. 1, pin 1', 'slot:side:8'), f12=(96, 284, 'Fan relay No. 1, pin 2', 'slot:side:8'), f14=(150, 234, 'Fan relay No. 1, pin 4', 'slot:side:8'), f13=(142, 284, 'Fan relay No. 1, pin 3', 'slot:side:8'),
           lp=(142, 304, 'Driver’s side fan, plus', 'spot:fan_l'), lm=(142, 332, 'Driver’s side fan, minus', 'spot:fan_l'), g100=(142, 346, 'Ground G100', 'ground:G100'),
           rp=(300, 246, 'Passenger’s side fan, plus', 'spot:fan_r'), rm=(300, 274, 'Passenger’s side fan, other wire', 'spot:fan_r'),
           f23=(300, 310, 'Fan relay No. 2, pin 3', 'slot:side:2'), f21=(240, 310, 'Fan relay No. 2, pin 1', 'slot:side:2'), f22=(240, 360, 'Fan relay No. 2, pin 2', 'slot:side:2'), f24=(314, 360, 'Fan relay No. 2, pin 4', 'slot:side:2'), f25=(286, 360, 'Fan relay No. 2, pin 5', 'slot:side:2'),
           g100b=(314, 376, 'Ground G100', 'ground:G100'),
           f31=(200, 410, 'Fan relay No. 3, pin 1', 'slot:side:3'), f32=(200, 460, 'Fan relay No. 3, pin 2', 'slot:side:3'), f33=(256, 410, 'Fan relay No. 3, pin 3', 'slot:side:3'), f35=(256, 460, 'Fan relay No. 3, pin 5', 'slot:side:3'),
           p1=(96, 400, 'A/C pressure switch, one side', 'spot:pressure'), p2=(96, 424, 'A/C pressure switch, other side', 'spot:pressure'), t1=(96, 446, 'Temperature switch No. 1, one side', 'spot:ect1'), t2=(96, 470, 'Temperature switch No. 1, other side', 'spot:ect1'), g123=(96, 490, 'Ground at the firewall', 'ground:G123'),
           jc=(200, 484, 'Joint behind the dash', 'spot:jc8'), s1=(200, 498, 'Temperature switch No. 2', 'spot:ect2'), s2=(200, 522, None, None), amp=(140, 498, 'A/C control, pin 13', 'spot:ac_amp')),
    e=[dict(t='feed', id='hot', a='a52', label='Always'), dict(t='feed', id='hotkey', a='a22', label='Key on', when=[on('key')]),
       dict(t='fuse', id='F22', a='a22', b='b22', n=22), dict(t='fuse', id='F52', a='a52', b='b52', n=52), dict(t='fuse', id='F43', a='a43', b='b43', n=43), dict(t='fuse', id='F42', a='a42', b='b42', n=42),
       dict(t='relay', id='main', slot='side:5', name='Main relay', short='Main', box=(152, 100, 86, 50), coil=('m5', 'm3'), com='m2', no='m1'),
       dict(t='relay', id='fan1', slot='side:8', name='Fan relay No. 1', short='Fan 1', box=(78, 234, 90, 50), coil=('f11', 'f12'), com='f13', nc='f14'),
       dict(t='relay', id='fan2', slot='side:2', name='Fan relay No. 2', short='Fan 2', box=(222, 310, 108, 50), coil=('f21', 'f22'), com='f23', nc='f24', no='f25'),
       dict(t='relay', id='fan3', slot='side:3', name='Fan relay No. 3', short='Fan 3', box=(182, 410, 92, 50), coil=('f31', 'f32'), com='f33', no='f35'),
       dict(t='motor', id='fan_l', part='fan_l', a='lp', b='lm', ohm=.95, name='Driver’s side fan', label='Driver side', lab=(142, 367)), dict(t='motor', id='fan_r', part='fan_r', a='rp', b='rm', ohm=.95, name='Passenger’s side fan', label='Passenger side', side=-1),
       dict(t='switch', id='press', a='p1', b='p2', name='A/C pressure switch', label='Pressure'), dict(t='switch', id='ect1', a='t1', b='t2', name='Temperature switch No. 1', label='98 °C', when=[dict(k='temp', on=88, off=98)]),
       dict(t='switch', id='ect2', a='s1', b='s2', name='Temperature switch No. 2', label='94 °C', when=[dict(k='temp', on=94, off=83)]), dict(t='driver', id='amp', a='amp', name='A/C control', label='A/C', when=[on('ac'), on('key')]),
       *[dict(t='ground', id='G_' + p, a=p, name=nm) for p, nm in (('g101', 'Ground G101'), ('g100', 'Ground G100, driver’s fan'), ('g100b', 'Ground G100, fan relay No. 2'), ('g123', 'Ground at the firewall'), ('s2', None))]],
    w=[('b22', 'bx', 'RED/BLU'), ('bx', 'c2', ''), ('bx', 'm5', '', (170, 88)), ('bx', 'f11', '', (60, 88), (60, 222), (96, 222)), ('b52', 'm1', 'BLK/RED'), ('m3', 'g101', 'WHT/BLK'),
       ('m2', 'a43', '', (204, 186), (150, 186)), ('m2', 'a42', '', (204, 186), (300, 186)), ('b43', 'f14', ''), ('b42', 'rp', 'WHT'), ('rm', 'f23', 'RED'), ('f24', 'g100b', 'WHT/BLK'), ('f25', 'f33', 'WHT/RED', (286, 388), (256, 388)),
       ('f13', 'lp', 'BLU'), ('lm', 'g100', 'WHT/BLK'), ('f13', 'f35', 'BLU/RED', (142, 294), (180, 294), (180, 472), (256, 472)), ('f12', 'f22', 'BLU/BLK', (96, 374), (240, 374)), ('f12', 'p1', 'BLU/BLK'), ('p2', 't1', 'BLU/WHT'), ('t2', 'g123', 'BRN/BLK'),
       ('c2', 'f31', 'BLU/WHT', (30, 388), (200, 388)), ('f31', 'f21', 'BLU/WHT', (200, 398), (218, 398), (218, 298), (240, 298)), ('f32', 'jc', 'BLU'), ('jc', 's1', 'BLU'), ('jc', 'amp', 'BLU', (140, 484))],
    f=[dict(id='plug', hit='ect1', how='open', name='Plug off temperature switch No. 1', why='No current through the coils of relays No. 1 and 2, so both let go: full speed as soon as the key is on, even cold. So a broken wire cools too much, never too little.'),
       dict(id='f22', hit='F22', how='open', name='Fuse 22 blown', why='No relay gets current, not even the main relay. Both fans are dead, hot or cold. The owner’s manual hangs the A/C, the heater and the rear window heating on the same fuse, so look whether they are dead too.'),
       dict(id='main', hit='main', how='open', name='Main relay does not close', why='Both fan fuses are without current. The coils of the other relays still click, which fools people.'),
       dict(id='f42', hit='F42', how='open', name='Fuse 42 blown', why='The passenger’s side fan is dead. The other one still runs fast, but slow speed is gone, because then both stand in a row.'),
       dict(id='motor', hit='fan_r', how='open', name='Passenger’s side fan worn out', why='Slow speed is gone for both fans, because the current has to pass through this one. 12 volts on its plus wire and no turning means: the motor.'),
       dict(id='fan3', hit='fan3', how='open', name='Fan relay No. 3 does not close', why='Only the slow speed is missing. With the A/C on nothing turns, but at 98 °C both fans suddenly run fast.'),
       dict(id='g100', hit='G_g100', how='open', name='Ground of the driver’s side fan loose', why='About 12 volts on both wires of the fan and no turning: the current finds no way out. A test lamp to ground would light on both wires.')])

CIRCUITS['pump'] = dict(
    name='Fuel pump', size=(344, 470), src=[ENGINE], parts=['fuel_pump', 'ecu'], cam=dict(on=['fuse_box_2', 'ecu', 'fuel_pump'], fit=.98, dir=(-1, .22, .72)),
    say='Two relays in a row, and the computer holds the strings of both. The pump runs only while the engine turns. After a crash with a stopped engine it stops by itself.',
    doubt='The way of the wires in the van is our estimate.',
    ctl=[dict(k='key', name='Key', opts=['Off', 'On', 'Engine turns'], v=1)],
    n=dict(a8=(60, 34, 'Fuse 8, feed side', None), b8=(60, 58, 'Fuse 8, far side', 'fuse:8'), e5=(60, 100, 'Fuel injection relay, pin 5', None), e3=(68, 150, 'Fuel injection relay, pin 3', 'slot:side:7'), e1=(116, 100, 'Fuel injection relay, pin 1', 'slot:side:7'), e2=(116, 150, 'Fuel injection relay, pin 2', 'slot:side:7'), ge=(116, 166, 'Grounds G100 and G101', 'ground:G101'),
           i7=(292, 28, 'Ignition switch, pin 7', None), i6=(292, 52, 'Ignition switch, pin 6', 'spot:key'), a27=(292, 72, 'Fuse 27, feed side', 'fuse:27'), b27=(292, 96, 'Fuse 27, far side', 'fuse:27'),
           o5=(208, 200, 'Circuit opening relay, pin 5', 'slot:side:1'), o3=(216, 250, 'Circuit opening relay, pin 3', 'slot:side:1'), o2=(272, 200, 'Circuit opening relay, pin 2', 'slot:side:1'), o1=(272, 250, 'Circuit opening relay, pin 1', 'slot:side:1'), kc=(272, 308, 'Long box, joint on the way to the computer', 'slot:side:7'),
           pp=(216, 282, 'Fuel pump plug, pin 4', 'spot:fuel_pump'), pm=(216, 310, 'Fuel pump plug, pin 5', 'spot:fuel_pump'), g308=(216, 326, 'Ground at the pillar behind the driver’s door', 'ground:G308'),
           batt=(30, 402, 'Computer, E8 pin 1', 'ecu:E8'), bp=(68, 402, 'Computer, E8 pin 16', 'ecu:E8'), mrel=(150, 402, 'Computer, E8 pin 8', 'ecu:E8'), fc=(246, 402, 'Computer, E8 pin 3', 'ecu:E8'), igsw=(320, 402, 'Computer, E8 pin 2', 'ecu:E8')),
    e=[dict(t='feed', id='hot', a='a8', label='Always'), dict(t='feed', id='am2', a='i7', label='Fuse 11'), dict(t='fuse', id='F8', a='a8', b='b8', n=8), dict(t='fuse', id='F27', a='a27', b='b27', n=27), dict(t='switch', id='key', a='i7', b='i6', name='Ignition switch', label='Key', side=-1, when=[on('key')]),
       dict(t='relay', id='efi', slot='side:7', name='Fuel injection relay', short='EFI', box=(42, 100, 92, 50), coil=('e1', 'e2'), com='e3', no='e5'), dict(t='relay', id='opening', slot='side:1', name='Circuit opening relay', short='C/OPN', box=(190, 200, 100, 50), coil=('o2', 'o1'), com='o3', no='o5'),
       dict(t='motor', id='pump', part='fuel_pump', a='pp', b='pm', ohm=2.6, name='Fuel pump', label='Pump', side=-1),
       dict(t='ecu', id='ecu', box=(14, 402, 318, 58), label='Engine computer', pins=dict(batt='BATT', bp='B+', mrel='MREL', fc='FC', igsw='IGSW')),
       dict(t='driver', id='mrel', a='mrel', b='batt', name='Computer, output for the fuel injection relay', inside=True, when=[live('igsw')]), dict(t='driver', id='fc', a='fc', name='Computer, output for the circuit opening relay', inside=True, when=[on('key', 2), live('bp')]),
       *[dict(t='load', id='R_' + p, a=p, ohm=400) for p in ('igsw', 'bp')], *[dict(t='ground', id='G_' + p, a=p, name=nm) for p, nm in (('ge', 'Ground of the fuel injection relay'), ('g308', 'Ground of the pump'))]],
    w=[('b8', 'e5', ''), ('b8', 'batt', 'RED/BLK', (60, 72), (30, 72)), ('mrel', 'e1', 'YEL/GRN', (150, 86), (116, 86)), ('e2', 'ge', 'WHT/BLK'), ('e3', 'o5', 'BLK/RED', (68, 186), (208, 186)), ('e3', 'bp', 'BLK/RED'), ('i6', 'a27', 'BLK/RED'),
       ('b27', 'o2', 'BLK/ORG', (292, 112), (292, 186), (272, 186)), ('b27', 'igsw', 'BLK/ORG', (292, 112), (320, 112)), ('o1', 'kc', 'GRN/RED'), ('kc', 'fc', 'LTGRN/RED', (272, 372), (246, 372)), ('o3', 'pp', 'WHT'), ('pm', 'g308', 'WHT/BLK')],
    f=[dict(id='f8', hit='F8', how='open', name='Fuse 8 EFI blown', why='The computer has no memory current and the relay nothing to pass on. The starter turns, no pump, no spark, and the check engine light stays dark with the key on.'),
       dict(id='efi', hit='efi', how='open', name='Fuel injection relay does not close', why='12 volts on one side of its contacts, nothing on the other. Computer pin 16 is dead, so the check engine light stays dark.'),
       dict(id='opening', hit='opening', how='open', name='Circuit opening relay does not close', why='The check engine light works and the engine sparks, but there is no hum from the tank. Pin 5 has 12 volts, pin 3 has none.'),
       dict(id='crank', hit='fc', how='open', name='Computer gets no crank signal', why='The computer does not know that the engine turns, so it never pulls pin 3 to ground: you read 12 volts there while cranking instead of almost none. Look for code P0335 before you buy a pump.'),
       dict(id='pump', hit='pump', how='open', name='Pump worn out', why='12 volts on pin 4 of the pump plug while cranking, a good ground on pin 5, and still no hum: it is the pump.'),
       dict(id='g308', hit='G_g308', how='open', name='Ground of the pump rusted through', why='About 12 volts on both pins of the pump plug. That only happens when the way to ground is open. The place is at the foot of the pillar behind the driver’s door.')])

CIRCUITS['start'] = dict(
    name='Starter', size=(344, 486), src=[ENGINE], parts=['starter', 'battery', 'starter_cable', 'battery_cables'], cam=dict(on=['starter', 'battery', 'fuse_box_2', 'ignition_switch'], fit=1.0, dir=(-.75, -.75, .85)),
    say='A thin wire asks, a thick cable acts. The key sends a small current through the gear switch to the starter relay. Only then does the big current flow.',
    doubt='From the ignition switch to the relay everything is from the sheet. What comes after the relay is in none of our sheets: the gray dashed wires follow the usual layout and wait for your wiring manual.',
    ctl=[dict(k='key', name='Key', opts=['Off', 'On', 'Start'], v=1), dict(k='gear', name='Gear lever', opts=['P', 'R', 'N', 'D'], v=0)],
    n=dict(a11=(40, 34, 'Fuse 11, feed side', None), b11=(40, 58, 'Fuse 11, far side', 'fuse:11'), i7=(40, 84, 'Ignition switch, pin 7', 'spot:key'), i8=(40, 108, 'Ignition switch, pin 8', 'spot:key'), a33=(40, 132, 'Fuse 33, feed side', 'fuse:33'), b33=(40, 156, 'Fuse 33, far side', 'fuse:33'),
           j6=(40, 178, 'Joint behind the dash', 'spot:jc6'), g5=(40, 200, 'Gear switch plug, pin 5', 'wire:gear_range'), g6=(40, 224, 'Gear switch plug, pin 6', 'wire:gear_range'), j7=(40, 252, 'Second joint behind the dash', 'spot:jc7'),
           r1=(112, 276, 'Starter relay, coil', 'slot:side:10'), r2=(112, 326, 'Starter relay, coil, ground side', 'slot:side:10'), gr=(112, 342, 'Ground of the starter relay', 'ground:G100'), r5=(168, 276, 'Starter relay, feed', 'slot:side:10'), r3=(160, 326, 'Starter relay, way out', 'slot:side:10'),
           nsw=(76, 420, 'Computer, E9 pin 20', 'ecu:E9'), sta=(30, 420, 'Computer, E8 pin 7', 'ecu:E8'),
           bp=(270, 60, 'Battery, plus', None), sb=(286, 252, 'Starter, thick cable', None), sm=(278, 302, 'Starter, behind its contacts', None), ss=(230, 252, 'Starter, thin plug', 'wire:starter'), sg=(230, 302, None, None), mm=(278, 346, None, None)),
    e=[dict(t='feed', id='hot', a='a11', label='Always'), dict(t='battery', id='battery', a='bp', name='Battery'), dict(t='fuse', id='F11', a='a11', b='b11', n=11), dict(t='switch', id='key', a='i7', b='i8', name='Ignition switch, start contact', label='Key', when=[on('key', 2)]), dict(t='fuse', id='F33', a='a33', b='b33', n=33),
       dict(t='switch', id='gear', a='g5', b='g6', name='Gear switch', label='P, N', when=[dict(k='gear', any=[0, 2])]),
       dict(t='relay', id='st', slot='side:10', name='Starter relay', short='ST', box=(94, 276, 92, 50), coil=('r1', 'r2'), com='r3', no='r5'),
       dict(t='relay', id='sol', name='Magnetic switch on the starter', short='Magnetic switch', box=(212, 252, 92, 50), coil=('ss', 'sg'), com='sm', no='sb', ohm=.6, drop=6, part='starter'),
       dict(t='motor', id='starter', part='starter', a='sm', b='mm', ohm=.055, name='Starter motor', label='Starter', side=-1),
       dict(t='ecu', id='ecu', box=(14, 420, 100, 46), label='Computer', pins=dict(sta='STA', nsw='NSW')), *[dict(t='load', id='R_' + p, a=p, ohm=4000) for p in ('sta', 'nsw')],
       *[dict(t='ground', id='G_' + p, a=p, name=nm) for p, nm in (('gr', 'Ground of the starter relay'), ('mm', None), ('sg', None))]],
    w=[('b11', 'i7', 'WHT/RED'), ('i8', 'a33', 'RED'), ('b33', 'j6', 'BLK/WHT'), ('j6', 'g5', 'BLK/WHT'), ('j6', 'nsw', 'BLK/WHT', (80, 178), (80, 400), (76, 400)), ('g6', 'j7', 'GRY'), ('j7', 'r1', 'GRY', (112, 252)), ('j7', 'sta', 'GRY', (30, 262)), ('r2', 'gr', '?'), ('bp', 'r5', '?', (270, 92), (168, 92)), ('r3', 'ss', '?', (160, 344), (198, 344), (198, 236), (230, 236)),
       ('bp', 'sb', 'CABLE', (270, 92), (286, 92))],
    f=[dict(id='gear', hit='gear', how='open', name='Gear switch worn or out of line', why='Dead silence in P. Try N: if it cranks there, the switch or its cable is out of line. Pin 5 has battery voltage while you hold the key, pin 6 has none.'),
       dict(id='f33', hit='F33', how='open', name='Fuse 33 blown', why='The lights stay bright and nothing clicks. This little 5 amp fuse sits behind the coin box in the dash.'),
       dict(id='st', hit='st', how='open', name='Starter relay does not close', why='The relay clicks, but the starter gets no call. The thin plug on the starter reads nothing while you hold the key at start.'),
       dict(id='sol', hit='sol', how='open', name='Contacts inside the starter worn', why='One loud click and no turning, sometimes only on the tenth try. The thin plug reads battery voltage, so the starter gets its call and does not answer. New copper contacts often cure it.'),
       dict(id='bat', hit='battery', how='weak', name='Battery nearly empty', why='The meter still reads 12 volts with everything off. Under load it collapses: that is why a battery is tested while cranking.')])

CIRCUITS['charge'] = dict(
    name='Charging', size=(344, 470), src=[CHARGE], parts=['alternator', 'battery', 'cluster', 'battery_cables'], cam=dict(on=['alternator', 'battery', 'cluster'], fit=1.0, dir=(-.95, -.45, .85)),
    say='With the engine off the battery feeds the van. Once the alternator turns, it feeds the van and fills the battery. The red battery lamp hangs between the two and goes out when both ends have the same voltage.',
    doubt='From the sheet of a 1999 Sienna. The colors in a 2003 may differ.',
    ctl=[RUN, dict(k='load', name='Lights, blower, rear window', toggle=True, v=0)],
    n=dict(bp=(50, 70, 'Battery, plus', 'spot:plus'), a52=(120, 70, 'Fuse 52, feed side', 'fuse:52'), b52=(120, 94, 'Fuse 52, far side', 'fuse:52'), ab=(120, 330, 'Alternator, thick terminal B', 'wire:alternator'),
           a6=(178, 70, 'Fuse 6, feed side', 'fuse:6'), b6=(178, 94, 'Fuse 6, far side', 'fuse:6'), as_=(178, 330, 'Alternator plug, pin 3', 'wire:alternator'),
           i7=(236, 56, 'Ignition switch, pin 7', None), i6=(236, 80, 'Ignition switch, pin 6', 'spot:key'), a27=(236, 112, 'Fuse 27, feed side', 'fuse:27'), b27=(236, 136, 'Fuse 27, far side', 'fuse:27'), l1=(236, 186, 'Battery lamp, feed side', 'spot:cluster'), l2=(236, 214, 'Battery lamp, alternator side', 'spot:cluster'), al=(236, 330, 'Alternator plug, pin 1', 'wire:alternator'),
           i2=(300, 56, 'Ignition switch, pin 2', None), i4=(300, 80, 'Ignition switch, pin 4', 'spot:key'), a23=(300, 112, 'Fuse 23, feed side', 'fuse:23'), b23=(300, 136, 'Fuse 23, far side', 'fuse:23'), ai=(300, 330, 'Alternator plug, pin 2', 'wire:alternator'),
           u1=(50, 170, None, None), u2=(50, 198, None, None)),
    e=[dict(t='battery', id='battery', a='bp', name='Battery'), dict(t='feed', id='am2', a='i7', label='Fuse 11'), dict(t='feed', id='am1', a='i2', label='Fuse 51'), dict(t='fuse', id='F52', a='a52', b='b52', n=52), dict(t='fuse', id='F6', a='a6', b='b6', n=6), dict(t='fuse', id='F27', a='a27', b='b27', n=27), dict(t='fuse', id='F23', a='a23', b='b23', n=23),
       dict(t='switch', id='key', a='i7', b='i6', name='Ignition switch', label='Key', side=-1, when=[on('key')]), dict(t='switch', id='key2', a='i2', b='i4', name='Ignition switch', label='', when=[on('key')]),
       dict(t='lamp', id='lamp', part='cluster', a='l1', b='l2', ohm=60, name='Battery lamp in the cluster', label='Lamp', side=1), dict(t='lamp', id='use', a='u1', b='u2', ohm=.55, name='Lights, blower, rear window', label='Loads', side=1, when=[on('load')], color='#ffd98a'),
       dict(t='alternator', id='gen', box=(94, 330, 232, 76), label='Alternator', part='alternator', b='ab', ig='ai', l='al', s='as_', pins=dict(ab='B', as_='S', al='L', ai='IG'), when=[on('key', 2)]),
       dict(t='ground', id='G_u2', a='u2', name=None)],
    w=[('bp', 'a52', 'BLK/BLU', (50, 52), (120, 52)), ('bp', 'a6', 'WHT', (50, 40), (178, 40)), ('b52', 'ab', 'BLK/GRN'), ('b6', 'as_', 'BLK'), ('i6', 'a27', 'BLK/RED'), ('b27', 'l1', 'BLK'), ('l2', 'al', 'YEL'), ('i4', 'a23', 'BLK/YEL'), ('b23', 'ai', 'RED/BLU'), ('b52', 'u1', '?', (120, 146), (50, 146))],
    f=[dict(id='belt', hit='gen', how='open', name='Belt off, or alternator does not charge', why='The lamp stays on with the engine running and the battery reads under 13 volts. The van drives on until the battery is empty.'),
       dict(id='bulb', hit='lamp', how='open', name='Battery lamp burnt out', why='The lamp must come on with the key at On before you start. If it does not, a dead alternator would never tell you.'),
       dict(id='f23', hit='F23', how='open', name='Fuse 23 blown', why='The regulator in the alternator gets no current and does not wake up. The owner’s manual hangs the gauges and the power windows on the same fuse, so they act up as well.'),
       dict(id='bat', hit='battery', how='weak', name='Battery worn out', why='Charging looks perfect at 14 volts. Then stop the engine and switch the lights on: the voltage falls fast.')])

CIRCUITS['ac'] = dict(
    name='A/C compressor clutch', size=(344, 436), src=[AC], parts=['ac_compressor', 'rear_box', 'ecu', 'ac_receiver'], cam=dict(on=['ac_compressor', 'rear_box', 'ecu', 'ac_receiver'], fit=1.1, dir=(-.70, .85, .75)),
    say='The compressor turns only while its clutch gets current. The button on the dash only asks. The engine computer decides, and the pressure in the A/C lines has a say too.',
    doubt='From the sheet for automatic air conditioning. A CE has the manual controls, so the wires at the dash differ.',
    ctl=[RUN | dict(v=2), dict(k='ac', name='A/C', opts=['Off', 'On'], v=1), dict(k='gas', name='Refrigerant', opts=['Too low', 'Right', 'Too high'], v=1)],
    n=dict(a22=(70, 34, 'Fuse 22, feed side', None), b22=(70, 58, 'Fuse 22, far side', 'fuse:22'), c3=(70, 110, 'Clutch relay, pin 3', 'slot:apart:0'), c4=(78, 160, 'Clutch relay, pin 4', 'slot:apart:0'), c1=(134, 110, 'Clutch relay, pin 1', 'slot:apart:0'), c2=(134, 160, 'Clutch relay, pin 2', 'slot:apart:0'),
           k1=(78, 214, 'Clutch of the compressor', 'wire:compressor'), k2=(78, 242, None, None),
           s1=(252, 110, 'Pressure switch, pin 1', 'spot:pressure'), s4=(252, 134, 'Pressure switch, pin 4', 'spot:pressure'), co=(252, 206, 'A/C control on the dash', 'spot:ac_panel'), mg=(170, 360, 'Computer, E9 pin 6', 'ecu:E9')),
    e=[dict(t='feed', id='hot', a='a22', label='Key on', when=[on('key')]), dict(t='fuse', id='F22', a='a22', b='b22', n=22), dict(t='relay', id='clutch', slot='apart:0', name='Relay of the A/C clutch', short='A/C', box=(52, 110, 100, 50), coil=('c1', 'c2'), com='c4', no='c3'),
       dict(t='motor', id='comp', part='ac_compressor', a='k1', b='k2', ohm=3.6, name='Clutch of the compressor', label='Clutch', side=-1), dict(t='switch', id='press', a='s1', b='s4', name='Pressure switch', label='Pressure', when=[dict(k='gas', any=[1])]),
       dict(t='ecu', id='panel', box=(206, 206, 122, 44), label='A/C control', pins=dict(co='')), dict(t='load', id='R_co', a='co', ohm=900),
       dict(t='ecu', id='ecu', box=(120, 360, 208, 58), label='Engine computer', pins=dict(mg='ACMG')), dict(t='driver', id='mg', a='mg', name='Computer, output for the clutch relay', inside=True, when=[on('ac'), on('key', 2), live('co')]),
       dict(t='asks', id='ask', a=(292, 250), b=(292, 360), label='asks', when=[on('ac'), live('co')]), dict(t='ground', id='G_k2', a='k2', name=None)],
    w=[('b22', 'c3', 'RED/BLU'), ('c3', 'c1', 'RED/BLU', (70, 94), (134, 94)), ('c1', 's1', 'RED/BLU', (134, 82), (252, 82)), ('s4', 'co', 'BLU/ORG'), ('c4', 'k1', 'GRY'), ('c2', 'mg', 'RED/WHT', (134, 300), (170, 300))],
    f=[dict(id='f22', hit='F22', how='open', name='Fuse 22 blown', why='No clutch, and the radiator fans are dead as well, because their relays hang on the same fuse. Two faults at once, one fuse.'),
       dict(id='relay', hit='clutch', how='open', name='Clutch relay does not close', why='Pin 3 has 12 volts, pin 4 has none, and the relay box sits in the engine bay by the windshield. Swap it with the horn relay to try: the catalog lists the same number for both.'),
       dict(id='coil', hit='comp', how='open', name='Coil of the clutch burnt', why='12 volts on the gray wire at the compressor and no click. The clutch can be changed without opening the A/C lines.'),
       dict(id='ecu', hit='mg', how='open', name='Computer does not allow it', why='12 volts stay on pin 2 of the relay, although the button is on and the pressure is right. The relay is fine then. Read the fault codes before you buy parts.')])

# Six coils, each with its own switch inside. The page turns the crankshaft and says whose turn it is: igt = the coil that charges, ans = the one that has just fired
X = [34 + 48 * i for i in range(6)]
IGT = ['BLU/RED', 'GRN/RED', 'WHT/RED', 'BLK/RED', 'BLU/WHT', 'GRN/BLK']
turn = lambda k, i: dict(k=k, any=[i])
CIRCUITS['spark'] = dict(
    name='Ignition', size=(344, 290), src=[ENGINE], clock=True, eps=.003, parts=['ecu', 'crank_sensor', *[f'coil_{i}' for i in range(1, 7)]], cam=dict(on=['coil_1', 'coil_2', 'coil_5', 'coil_6', 'ecu'], fit=1.12, dir=(-.55, -.35, 1.05)),
    say='Every spark plug has its own coil, and every coil its own thin wire from the computer. The computer lifts the wire to 5 volts, the coil charges. It lets go, and the spark jumps. Then the coil answers.',
    doubt='In slow motion. How long a coil charges and where the gap of the crankshaft wheel stands to cylinder 1 are drawn by eye. The 34 teeth, the firing order, pins and colors are from the books and sheets.',
    ctl=[dict(k='key', name='Key', opts=['Off', 'On', 'Engine runs'], v=2), dict(k='pace', name='Picture', opts=['Stop', 'Slow', 'Faster'], v=1)],
    n={**{f'e{i + 1}': (x, 66, f'Computer, E12 pin {11 + i}', 'ecu:E12') for i, x in enumerate(X)}, 'ef': (322, 66, 'Computer, E12 pin 25', 'ecu:E12'), 'jf': (322, 118, 'Joint of the answer wires', 'spot:jcoil'),
       **{f'c{i + 1}': (x, 150, f'Coil {i + 1}, pin 3', f'wire:coil_{i + 1}') for i, x in enumerate(X)}, **{f'f{i + 1}': (x + 17, 150, f'Coil {i + 1}, pin 2', f'wire:coil_{i + 1}') for i, x in enumerate(X)},
       **{f'g{i + 1}': (x, 204, f'Coil {i + 1}, pin 4', f'wire:coil_{i + 1}') for i, x in enumerate(X)}, **{f'b{i + 1}': (x + 17, 204, f'Coil {i + 1}, pin 1', f'wire:coil_{i + 1}') for i, x in enumerate(X)},
       'jb': (322, 230, 'Joint of the feed', 'spot:jcoil'), 'i6': (322, 258, 'Ignition switch, pin 6', 'spot:key'), 'g121': (16, 262, 'Ground G121 at the intake chamber', 'ground:G121')},
    e=[dict(t='feed', id='hot', a='i6', label='Key on', under=True, when=[on('key')]), dict(t='ecu', id='ecu', box=(12, 14, 322, 52), label='Engine computer', up=True, pins={**{f'e{i}': f'IGT{i}' for i in range(1, 7)}, 'ef': 'IGF'}),
       *[dict(t='signal', id=f'igt{i}', a=f'e{i}', volt=5, ohm=20, name=f'Computer, call for coil {i}', when=[on('key', 2), turn('igt', i)]) for i in range(1, 7)], dict(t='signal', id='pull', a='ef', volt=5, ohm=1000, name='Computer, answer line', when=[on('key')]),
       dict(t='sense', id='crank', part='crank_sensor', name='Crankshaft sensor'),
       *[dict(t='coilpack', id=f'coil_{i}', part=f'coil_{i}', n=i, box=(X[i - 1] - 12, 150, 41, 54), igt=f'c{i}', igf=f'f{i}', gnd=f'g{i}', b=f'b{i}', ohm=1.4, name=f'Ignition coil {i}') for i in range(1, 7)], dict(t='ground', id='G_g121', a='g121', name='Ground of the coils')],
    w=[*[(f'e{i}', f'c{i}', IGT[i - 1]) for i in range(1, 7)], *[(f'f{i}', 'jf', 'BLK', (X[i - 1] + 17, 118)) for i in range(1, 7)], ('jf', 'ef', 'BLK'), *[('jb', f'b{i}', 'BLK/WHT', (X[i - 1] + 17, 230)) for i in range(1, 7)], ('i6', 'jb', 'BLK/RED'),
       *[(f'g{i}', 'g121', 'WHT/BLK', (X[i - 1], 246), (16, 246)) for i in range(1, 7)]],
    f=[dict(id='coil3', hit='coil_3', how='open', look=dict(ans=3), name='Coil 3 dead', why='Cylinder 3 is called like the others, but nothing answers. The computer writes P1310, coil 3 circuit, and soon P0303, misfire. Swap coil 3 with coil 1 on the same bank: if the code moves to P1300, it is the coil.'),
       dict(id='igf', hit='jf>ef', how='open', look=dict(ans=1), name='Answer wire to the computer broken', why='All six coils fire, and the computer hears none of them. Six codes at once, P1300 to P1325, mean the wire they share, not six bad coils.'),
       dict(id='crank', hit='crank', how='open', look=dict(igt=1), name='Crankshaft sensor silent', why='The computer does not know where the pistons are, so it calls no coil at all. 12 volts wait at every coil and no plug sparks. Code P0335.'),
       dict(id='gnd', hit='G_g121', how='open', look=dict(igt=1), name='Ground of the coils loose', why='All coils lose their minus. They are called and cannot charge. The pin that should read nearly 0 volts floats.')])

# Where a wire ends in the van when it is not a plug or a fuse we already know. All of these are places by eye, near what the sheets say about them
SPOT = dict(jcoil=(.300, .190, .790), plus=(-.300, -.345, .806), fan_l=(-.540, -.150, .500), fan_r=(-.540, .200, .500), pressure=(-.700, .425, .640), ect1=(-.255, -.120, .690), ect2=(-.235, -.150, .660), jc8=(.560, .420, .640), jc6=(.600, .050, .860), jc7=(.600, .090, .860), ac_amp=(.540, .560, .820), ac_panel=(.745, .020, .860), key=(.743, -.416, .795), cluster=(.800, -.335, .899), fuel_pump=(2.080, -.330, .385))
GROUND = dict(G100=(-.560, -.700, .720), G101=(-.560, .700, .740), G123=(.250, .560, .760), G308=(1.560, -.780, .480), G121=(.110, -.030, .800))
LINKS = [[(.327, .200, .800), (.400, .380, .770), (.480, .540, .710), (.500, .600, .700)], [(.327, .200, .800), (.390, .240, .825), (.435, .280, .840)],      # through the grommet to the computer and to the dash
         [(-.150, -.690, .795), (.080, -.715, .790), (.300, -.720, .770), (.405, -.700, .660)], [(-.150, -.690, .795), (-.240, -.690, .795), (-.380, -.690, .790)], [(-.380, -.690, .790), (-.480, -.640, .740), (-.560, -.470, .680)],      # out of the long box to the dash, and forward to the lamps
         [(.415, -.680, .800), (.560, -.640, .800), (.660, -.600, .780)], [(.415, .680, .800), (.470, .640, .760), (.500, .600, .700)], [(-.218, .497, .728), (-.120, .510, .800), (-.075, .490, .870)], [(-.075, .490, .870), (.080, .560, .850), (.260, .620, .790), (.405, .700, .660)], [(-.690, .500, .690), (-.640, .600, .720), (-.560, .665, .700)],
         [(-.728, -.150, .722), (-.640, -.150, .640), (-.560, -.150, .560)], [(-.728, .200, .722), (-.640, .200, .640), (-.560, .200, .560)], [(2.2, -.788, .445), (2.18, -.560, .420), (2.080, -.330, .400)]]


def place(at, codes, F, pin):
    """A point in the van for a pin: (point, by eye?)"""
    kind, _, k = at.partition(':')
    if kind == 'spot':
        return np.array(SPOT[k]), True
    if kind == 'ground':
        return np.array(GROUND[k]), True
    if kind == 'ecu':
        return np.array([.517, .548 + .025 * (int(k[1:]) - 8), .666]), False
    if kind == 'wire':
        return np.array(codes['wires'][k][0]), k in codes['guess']
    if kind == 'fuse':
        f = next(x for x in F['fuses'] if x['n'] == int(k))
        return np.array(f['p']) - np.array(f['a'][2]) * .022, False
    if kind == 'slot':
        b, i = k.split(':')
        r = (F['apart'] if b == 'apart' else F['boxes'][b]['names'])[int(i)]
        a = np.array(r.get('a', np.eye(3)), float)
        q = [(0, 0), (-.007, 0), (.007, 0), (0, .007), (0, -.007), (.006, .006)][int(pin[-1]) if pin[-1].isdigit() and int(pin[-1]) < 6 else 0]
        return np.array(r['p']) - a[2] * .024 + a[0] * q[0] + a[1] * q[1], False
    raise ValueError(at)


def net():
    import bay
    from geo import catmull
    P, E = W.graph([W.even(catmull(np.array(q, float), 10)) for q in [*[q for q, *_ in bay.hr], *[q for L in bay.leads.values() for q in L], *bay.body_runs, *LINKS]])
    seen, todo = {0}, [0]                                                                   # only what hangs together with the main trunk
    while todo:
        for j in E.get(todo.pop(), []):
            if j not in seen:
                seen.add(j)
                todo.append(j)
    far = np.ones(len(P), bool)
    far[list(seen)] = False
    return P, E, far


def smooth(q, n=3):
    q = np.asarray(q, float)
    for _ in range(n):
        q = np.vstack([q[:1], (q[:-2] + q[1:-1] * 2 + q[2:]) / 4, q[-1:]])
    return q


def route(P, E, far, a, b):
    """From one pin into the harness, along it, and out to the other pin. Short wires inside one box go straight"""
    d = float(np.linalg.norm(a - b))
    i, j = (int((np.linalg.norm(P - x, axis=1) + 9. * far).argmin()) for x in (a, b))
    if d < .20 or i == j:
        m = (a + b) / 2 - np.array([0, 0, min(.03, d * .25)])
        return W.even([a, m, b])
    w = W.way(P, E, i, j)
    if w is None:
        raise ValueError(f'no way from {a} to {b}')
    return smooth(np.vstack([a, *W.even([a, P[i]])[1:-1], P[w], *W.even([P[j], b])[1:-1], b]), 4)


if __name__ == '__main__':
    A = ROOT / 'web' / 'assets'
    codes, F, wiring = (json.loads((A / f).read_text()) for f in ('codes.json', 'fuses.json', 'wiring.json'))
    ids = {p['id'] for p in json.loads((A / 'parts.json').read_text())['parts']}
    J = json.loads((A / 'joints.json').read_text())['paths']
    relays = {r['slot']: r for r in wiring['relays'].values()}
    ecu = wiring['ecu']
    P, E, lost = net()
    out, seen, far = {}, 0, []
    for key, c in CIRCUITS.items():
        N, el = c['n'], {e['id']: e for e in c['e']}
        assert len(el) == len(c['e']), f'{key}: a name twice'
        need = lambda p, who: p in N or (_ for _ in ()).throw(AssertionError(f'{key}: {who} hangs on {p}, which does not exist'))
        for e in c['e']:
            for r in ('a', 'b', 'com', 'no', 'nc', 'ig', 'l', 's', 'igt', 'igf', 'gnd'):
                if isinstance(e.get(r), str):
                    need(e[r], e['id'])
            for p in e.get('coil', ()):
                need(p, e['id'])
            for q in e.get('when', ()):
                assert q.get('v', None) in (None, *N) and q.get('k', c['ctl'][0]['k']) in [*[x['k'] for x in c['ctl']], *(('igt', 'ans') if c.get('clock') else ())], (key, e['id'], q)
            assert e.get('part') is None or e['part'] in ids, (key, e['id'])
        assert all(p in ids for p in [*c['parts'], *c['cam']['on']]), key
        for f in c['f']:                                                                    # 'pin>pin' is a wire
            if '>' in f['hit']:
                f['hit'] = 'w%d' % next(i for i, w in enumerate(c['w']) if '>'.join(w[:2]) == f['hit'])
            assert f['hit'] in el or f['hit'][1:].isdigit(), (key, f['id'])
        # every color against the pin tables of the relays and of the computer
        used = {}
        for a, b, col, *_ in c['w']:
            need(a, 'a wire'), need(b, 'a wire')
            for p in (a, b):
                if col not in ('', '?'):
                    used.setdefault(p, set()).add(col)
        for e in c['e']:
            if e['t'] == 'relay' and e.get('slot') in relays:
                pins = {q[0]: q for q in relays[e['slot']]['pins']}
                for r, kinds in (('com', ('out', 'common')), ('no', ('in', 'out', 'rest or work')), ('nc', ('in', 'rest or work', 'rest'))):
                    if e.get(r):
                        n = N[e[r]][2].split('pin ')[1]
                        assert pins[n][2] in kinds, f"{key}, {e['id']}: pin {n} is {pins[n][2]} in wiring.json"
                for p in (*e['coil'], *(e[r] for r in ('com', 'no', 'nc') if e.get(r))):
                    n = N[p][2].split('pin ')[1]
                    col = pins[n][1]
                    assert not col or p not in used or col in used[p], f"{key}, {e['id']} pin {n}: {used[p]} here, {col} in wiring.json"
                    seen += bool(col and p in used)
        for p, (x, y, name, at) in N.items():
            if name and name.startswith('Coil '):                                              # and against the plug of the coil
                i, n = name[5], name[-1]
                assert next(q[1] for q in wiring['plugs'][f'coil_{i}']['pins'] if q[0] == n) in used[p], f'{key}: {name}'
                seen += 1
            if name and name.startswith('Computer, E'):
                k, n = name[10:].split(' pin ')
                assert ecu[k][n][0] in used[p], f'{key}: {name} is {ecu[k][n][0]}, here {used[p]}'
                seen += 1
        wires = []
        for i, (a, b, col, *via) in enumerate(c['w']):
            w = dict(id=f'w{i}', a=a, b=b, c=col, **(dict(v=[list(q) for q in via]) if via else {}))
            pa, pb = N[a][3], N[b][3]
            if col not in ('', 'CABLE') and pa and pb and pa != pb:
                (qa, ga), (qb, gb) = place(pa, codes, F, a), place(pb, codes, F, b)
                q = route(P, E, lost, qa, qb)
                keep = np.unique(np.concatenate([[0], np.arange(1, len(q) - 1, 3), [len(q) - 1]]))
                w['p'] = [[round(float(x), 4) for x in v] for v in q[keep]]
                far.append((float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum()), key, a, b))
            if col == 'CABLE':                                                              # the cable itself is a part of the van: the current follows its middle
                w['p'] = [[round(float(x), 4) for x in v] for v in J['starter_cable'][0]]
            wires.append(w)
        out[key] = dict({k: v for k, v in c.items() if k not in ('n', 'w', 'f', 'e')}, n={p: [q[0], q[1], *([q[2]] if q[2] else [])] for p, q in N.items()}, e=c['e'], w=wires, f=c['f'])
    (A / 'live.json').write_text(json.dumps(dict(sources=SOURCES, circuits=out), ensure_ascii=False, separators=(',', ':')))
    print(len(out), 'circuits,', sum(len(c['w']) for c in out.values()), 'wires,', len(far), 'of them in the van, longest', '{:.1f} m {} {} {}'.format(*max(far)), '|', seen, 'pins agree with the pin tables')
