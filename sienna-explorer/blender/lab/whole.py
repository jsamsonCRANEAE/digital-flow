"""How the assemblies come off the complete engine: order, direction, and what each move is called.

Toyota takes a few pieces of one assembly off at different moments (the spark plugs after the intake, the crank sensor before the pump). Here every assembly
leaves once, at the moment its last piece could. The piece-by-piece order with every bolt is in data/engine/engine.json."""
from kit import V

# one entry per assembly, in the order they come off
ORDER = []
UP = {b: V(b * .5, 0, .8660) for b in (1, -1)}                                     # along the bores: rear bank, front bank


def off(id, move, do, back='', src=''):
    ORDER.append(dict(asm=id, out=[float(x) for x in move], do=do, back=back, src=src))


off('starter', (-.42, -.42, .02), 'Take off the starter.', 'Bolt the starter on.', 'RM915E 14-160')
off('alternator', (-.62, .34, .02), 'Slacken the belt and take off the alternator.', 'Fit the alternator, hang the belt on and tension it.', 'RM915E 14-161')
off('compressor', (-.62, .16, -.30), 'Unbolt the air conditioning compressor.', 'Bolt on the air conditioning compressor.', 'RM915E 14-162')
off('ps_pump', (.60, .36, .04), 'Take off the power steering pump.', 'Bolt on the power steering pump.', 'RM915E 14-163')
off('throttle', (.02, -.66, .52), 'Take the throttle body off the plenum.', 'Fit the throttle body with a new gasket.', 'RM915E 10-18')
off('intake_upper', (0, 0, .92), 'Lift off the engine cover and the plenum. They hide the rear coils.', 'Set the plenum on a new gasket.', 'RM915E 14-143, 14-144')
off('ignition', UP[1] * .74, 'Pull the six coils out of their wells and unscrew the spark plugs.', 'Screw in the plugs by hand first, then push the coils home.', 'RM915E 14-163, RM917E 14-1')
off('fuel', (0, 0, .66), 'Lift off the lower manifold with the fuel rails and injectors on it.', 'Set the lower manifold on new gaskets and tighten it in Toyota’s order.', 'RM915E 14-198')
off('exhaust', (0, 0, -.62), 'Unbolt both exhaust manifolds with their converters.', 'Fit both exhaust manifolds on new gaskets.', 'RM915E 14-164')
off('brackets', (0, .98, -.10), 'Take off the belts, mounts and accessory brackets.', 'Bolt on the brackets and mounts and hang the belts.', 'RM915E 14-156 to 14-164')
off('valve_covers', (0, 0, .56), 'Lift off both valve covers.', 'Fit both valve covers on new gaskets.', 'RM917E 14-1')
off('timing', (0, .74, 0), 'Turn the crank to its mark, take off the pulley and covers, then the tensioner and the timing belt.', 'Line up the three marks, fit the belt, then pull the tensioner’s pin.', 'RM917E 14-1 to 14-4')
off('cooling', (0, .54, .22), 'Take off the water pump, thermostat and water outlet.', 'Fit the water pump, thermostat and water outlet with new gaskets.', 'RM917E 14-4, RM915E 14-164')
off('vvt', (0, -.40, .46), 'Take off the variable timing units and their oil valves.', 'Fit the variable timing units and their oil valves.', 'RM1088E 14-7 to 14-15')
off('cams', (0, 0, .45), 'Undo the bearing caps a little at a time and lift out the four camshafts.', 'Lay in the four camshafts and pull the caps down evenly.', 'RM917E 14-4 to 14-6')
for b, t in ((1, 'r'), (-1, 'f')):
    off(f'heads_{t}', UP[b] * .34, f'Undo the head bolts from the ends toward the middle and lift off the {"rear" if b > 0 else "front"} cylinder head.', f'Set the {"rear" if b > 0 else "front"} head on a new gasket and tighten it from the middle outward.', 'RM917E 14-7, 14-17')
off('oil', (0, 0, -.42), 'Drain the oil. Take off both pans, the strainer and the filter.', 'Fit the strainer, both pans and a new filter.', 'RM917E 14-9')
off('oil_pump', (0, .34, -.04), 'Pull the oil pump off the nose of the crankshaft.', 'Slide the oil pump over the flats of the crankshaft.', 'RM917E 14-10')
for b, t in ((1, 'r'), (-1, 'f')):
    off(f'pistons_{t}', UP[b] * .21, f'Undo the rod caps and push the three {"rear" if b > 0 else "front"} pistons out through the top.', f'Squeeze the rings and slide the three {"rear" if b > 0 else "front"} pistons in, marks toward the timing belt.', 'RM917E 14-47, 14-68')
off('crank', (0, 0, -.27), 'Take off the flex plate and the four main bearing caps, then lift out the crankshaft.', 'Oil the bearings, lay the crankshaft in and tighten the caps in two rounds.', 'RM917E 14-50, 14-67')
