// Guided tours. Positions are in van coordinates: x rearward, y to the passenger side, z up, metres.
const pistons = [1, 2, 3, 4, 5, 6].map(n => 'piston_' + n), rods = [1, 2, 3, 4, 5, 6].map(n => 'rod_' + n);
const plugs = [1, 2, 3, 4, 5, 6].map(n => 'plug_' + n), coils = [1, 2, 3, 4, 5, 6].map(n => 'coil_' + n);
const TOP = ['timing_belt', 'cam_pulley_r', 'cam_pulley_f', 'crank_sprocket', 'idler', 'tensioner', 'water_pump'];
const RIGHT = [.18, 1, .28];

// rest: what happens to parts a step does not name. solid = unchanged, shell = body outline only, engine = outline plus the engine
export const STORIES = [
  {
    id: 'belt', title: 'Change the timing belt', lead: 'Eleven steps, from battery cable to second hand turn. Each part comes off in order and goes back on.',
    base: { hood: 1, lift: .75 }, rest: 'bay',
    steps: [
      { t: 'Disconnect the battery', p: 'Start with a cold engine. Take the negative cable off first, so nothing can crank or short while your hands are near the belts.', hot: ['battery', 'battery_cables'], jobs: { battery_cables: [0, 0, .16] }, view: { ids: ['battery'], dir: [-.8, -.7, .9], fit: 2.6 } },
      { t: 'Take off the right front wheel', p: 'The belt end of this engine faces the passenger-side wheel. With the wheel and liner out of the way you can reach it from the side.', hot: ['tire_fr', 'wheel_fr', 'liner_f_r'], jobs: { cap_fr: [0, 1.42, 0], lugs_fr: [0, 1.25, 0], wheel_fr: [0, .95, 0], tire_fr: [0, .95, 0], liner_f_r: [-.5, .75, .25] }, view: { ids: ['tire_fr', 'timing_cover_l'], dir: [-.75, 1, .35], fit: 1.15 } },
      { t: 'Slip off the drive belts', p: 'The outer belt turns the alternator and air conditioning and comes off first. The inner one turns the power steering pump. Sketch the routing before they come off.', hot: ['belt_alt', 'belt_ps'], jobs: { belt_alt: [0, .50, 0], belt_ps: [0, .42, 0] }, view: { ids: ['belt_alt', 'belt_ps'], dir: RIGHT, fit: 1.5 } },
      { t: 'Take off the control rod', p: 'On top, at the belt end, a rod with two rubber bushings keeps the engine from rocking. It comes off together with its stay, and the panel under the cowl has to go first. Put a jack and a block of wood under the oil pan before you undo it.', hot: ['control_rod'], jobs: { cowl_shield: [-.45, 0, .38], control_rod: [0, .34, .50] }, view: { ids: ['control_rod', 'timing_cover_u'], dir: [-.3, 1, .5], fit: 1.5 } },
      { t: 'Remove the crank pulley', p: 'Its bolt is very tight. The usual tools are a pulley holder and a long breaker bar.', hot: ['crank_pulley'], jobs: { crank_pulley: [0, .46, 0] }, view: { ids: ['crank_pulley', 'timing_cover_l'], dir: [.25, 1, .1], fit: 1.5 } },
      { t: 'Take off the covers and the bracket behind them', p: 'Two plastic covers keep dirt and oil off the timing belt, the lower one first. Oil behind them points to a leaking seal, so look before you clean. Then the upper engine mount bracket comes off, which crosses in front of the belt.', hot: ['timing_cover_u', 'timing_cover_l', 'mount_upper'], jobs: { timing_cover_u: [0, .52, .20], timing_cover_l: [0, .52, -.12], mount_upper: [0, .46, .42] }, view: { ids: TOP, dir: RIGHT, fit: 1.35 } },
      { t: 'Line up the timing marks', p: 'Turn the crank by hand until its sprocket mark meets the mark on the oil pump body, and each cam pulley mark meets its own. Take a photo. This is your reference for the rest of the job.', hot: ['crank_sprocket', 'cam_pulley_r', 'cam_pulley_f'], view: { ids: TOP, dir: [.05, 1, .1], fit: 1.15 } },
      { t: 'Release the tensioner and slide the belt off', p: 'Undo the hydraulic tensioner evenly, then ease the belt off. Do not turn the cams or crank while it is off.', hot: ['tensioner', 'timing_belt'], jobs: { tensioner: [0, .26, -.10], timing_belt: [0, .40, 0] }, view: { ids: TOP, dir: [.3, 1, .3], fit: 1.45 } },
      { t: 'Check the water pump and idler', p: 'The timing belt also drives the water pump, so parts makers suggest replacing both together. Spin the idler by hand: it should be silent and smooth.', hot: ['water_pump', 'idler'], jobs: { water_pump: [0, .30, 0], idler: [0, .22, 0] }, view: { ids: TOP, dir: [-.25, 1, .15], fit: 1.35 } },
      { t: 'Fit the new belt and turn it twice', p: 'Route it over the crank sprocket, water pump, front cam, second idler, rear cam, then first idler. Fit the reset tensioner and pull its pin. Turn the crank two full turns by hand, then check every mark again. If one is off by a tooth, start this step over.', hot: ['timing_belt'], back: ['tensioner', 'timing_belt', 'water_pump', 'idler'], view: { ids: TOP, dir: RIGHT, fit: 1.25 } },
      { t: 'Put it all back', p: 'Reverse the order. Take torque values and the final sequence from the Toyota repair manual, not from this page. Many sources quote 90,000 miles for this belt, but they do not all agree, so go by your maintenance booklet.', job: 'belt', back: 'all', view: { ids: ['tire_fr', 'timing_cover_u', 'fender_r'], dir: [-.7, 1, .4], fit: 1.25 }, rest: 'solid' }
    ]
  },
  {
    id: 'energy', title: 'Follow the energy', lead: 'From the key in your hand to the road under the front tires, one link at a time.',
    base: { hood: 0, lift: 0 }, rest: 'shell',
    steps: [
      { t: 'You turn the key', p: 'A twist of the wrist closes a switch on the steering column. That is all the energy you add.', hot: ['ignition_switch', 'column'], show: ['steering_wheel', 'cluster', 'dash_beam', 'stalk_light', 'stalk_wiper'], view: { ids: ['column', 'steering_wheel'], dir: [1, -.5, .5], fit: 1.7 } },
      { t: 'The battery wakes the starter', p: 'Lead and acid give up electrons. For about a second, the starter draws more current than everything else in the van put together.', hot: ['battery', 'battery_cables', 'starter'], show: ['trans_case', 'block'], view: { ids: ['battery', 'starter'], dir: [-1, -.6, .7], fit: 1.3 } },
      { t: 'The starter spins the crank', p: 'A small gear pushes into the toothed rim of the flexplate and turns the whole engine.', hot: ['starter', 'flexplate'], show: ['crankshaft', ...pistons, ...rods], view: { ids: ['flexplate', 'crankshaft'], dir: [-.7, -.9, .35], fit: 1.35 }, run: true },
      { t: 'Air and fuel arrive', p: 'Air comes through the filter and throttle. Fuel comes the length of the van from the tank, and the injectors mist it into the ports.', hot: ['fuel_pump', 'fuel_lines', 'fuel_rail', 'injectors'], show: ['fuel_tank', 'resonator', 'airbox', 'intake_hose', 'throttle_body', 'plenum', 'intake_lower'], view: { ids: ['fuel_tank', 'plenum'], dir: [-.4, -1, .75], fit: .95 } },
      { t: 'One spark', p: 'Each cylinder has its own coil. It turns 12 volts into the thousands needed to jump the plug gap.', hot: ['coil_2', 'plug_2'], show: ['head_f', 'valves_f', 'cams_f', 'piston_2', 'rod_2'], view: { ids: ['coil_2', 'plug_2', 'piston_2'], dir: [-1, -.5, .3], fit: 1.6 } },
      { t: 'The burn pushes a piston', p: 'Orange is the power stroke, gray is exhaust, blue is intake and violet is compression. At any moment about two of the six cylinders are pushing.', show: ['crankshaft', ...pistons, ...rods, ...plugs, 'cams_r', 'cams_f', 'valves_r', 'valves_f'], view: { ids: [...pistons, 'crankshaft'], dir: [-.75, .8, .45], fit: 1.25 }, run: true },
      { t: 'Fluid carries the push', p: 'The torque converter has no solid link at low speed. The engine throws fluid at a turbine, which is why you can stop at a light in Drive.', hot: ['torque_converter'], show: ['flexplate', 'crankshaft', 'planetary', 'clutches'], view: { ids: ['torque_converter', 'flexplate'], dir: [-.8, -.8, .4], fit: 1.7 }, run: true },
      { t: 'Gears trade speed for force', p: 'Clutches grab different parts of the planetary gears to make four forward ratios and reverse.', hot: ['planetary', 'clutches', 'countershaft'], show: ['torque_converter', 'valve_body'], view: { ids: ['planetary', 'clutches', 'countershaft'], dir: [-.7, -.8, .5], fit: 1.4 } },
      { t: 'The differential splits it', p: 'In a turn, the outer wheel travels further. The differential lets each side turn at its own speed.', hot: ['differential'], show: ['countershaft', 'axle_r', 'axle_l', 'inter_shaft'], view: { ids: ['differential', 'inter_shaft'], dir: [-.9, -.5, .5], fit: 1.5 } },
      { t: 'Axles reach the wheels', p: 'Jointed shafts keep driving while the front wheels steer and bounce.', hot: ['axle_r', 'axle_l', 'inter_shaft'], show: ['hub_fr', 'hub_fl', 'knuckle_fr', 'knuckle_fl', 'differential', 'lca_r', 'lca_l'], view: { ids: ['axle_r', 'axle_l'], dir: [-1, -.35, .45], fit: 1.05 } },
      { t: 'Two patches of rubber', p: 'Every link in this chain ends at two front contact patches, each about the size of your hand. That is why tires matter more than horsepower.', hot: ['tire_fr', 'tire_fl'], show: ['wheel_fr', 'wheel_fl'], view: { ids: ['tire_fr', 'tire_fl'], dir: [-1, -.75, .3], fit: 1.05 } }
    ]
  },
  {
    id: 'engine', title: 'Inside the engine', lead: 'Take the 3.0 liter V6 apart, then watch it run.',
    base: { hood: 0, lift: 0 }, rest: 'engine',
    steps: [
      { t: 'The V6 on its own', p: 'Six cylinders in two banks, 60 degrees apart. It sits sideways: one bank faces the grille and the other faces the cabin.', view: { ids: ['block', 'plenum', 'oil_pan'], dir: [-1, .75, .45], fit: 1.25 } },
      { t: 'Pulled apart', p: 'Bore and stroke are 87.5 by 83 mm, from published figures. Most other sizes here are estimates, which the Truth colors on the Look tab will show you.', set: { engine: 1 }, view: { ids: ['block', 'plenum', 'oil_pan', 'crank_pulley', 'valve_cover_f', 'valve_cover_r'], dir: [-1, .8, .4], fit: .86 } },
      { t: 'Watch it breathe', p: 'Orange pushes, gray clears out, blue draws in, violet squeezes. The cams turn once for every two turns of the crank.', show: ['crankshaft', ...pistons, ...rods, ...plugs, 'cams_r', 'cams_f', 'valves_r', 'valves_f', ...TOP], rest: 'shell', view: { ids: [...pistons, 'crankshaft', 'cams_r', 'cams_f'], dir: [-.8, .85, .4], fit: 1.2 }, run: true },
      { t: 'One belt keeps the peace', p: 'The toothed belt ties the cams to the crank. If it slips, valves and pistons lose their rhythm. Sources disagree on whether they can hit each other in this engine, so treat the belt as if they can.', hot: ['timing_belt'], show: [...TOP, 'crankshaft', ...pistons, ...rods, 'cams_r', 'cams_f'], rest: 'shell', view: { ids: TOP, dir: [-.2, 1, .2], fit: 1.25 }, run: true }
    ]
  },
  {
    id: 'heat', title: 'Where the heat goes', lead: 'Only part of the fuel turns the wheels. This is how the rest leaves.',
    base: { hood: 0, lift: 0 }, rest: 'shell',
    steps: [
      { t: 'The pump pushes coolant', p: 'The timing belt spins the water pump, which sends coolant into the block.', hot: ['water_pump'], show: ['block', 'timing_belt', 'crank_sprocket'], view: { ids: ['water_pump', 'block'], dir: [-.6, 1, .35], fit: 1.3 } },
      { t: 'It soaks up heat', p: 'Coolant passes around the cylinders, then up through the heads, where the burn is hottest.', hot: ['head_r', 'head_f'], show: ['block', 'gasket_r', 'gasket_f'], view: { ids: ['head_r', 'head_f', 'block'], dir: [-.9, .7, .5], fit: 1.25 } },
      { t: 'The thermostat decides', p: 'Cold engine: it stays shut so the engine warms up. Hot engine: it opens the road to the radiator.', hot: ['thermostat'], show: ['hose_upper', 'hose_lower', 'block'], view: { ids: ['thermostat', 'hose_lower'], dir: [-.7, -.8, .5], fit: 1.5 } },
      { t: 'The radiator lets it go', p: 'Thin tubes and fins hand the heat to passing air. When you are standing still, two fans do the work.', hot: ['radiator', 'fan_l', 'fan_r'], show: ['hose_upper', 'hose_lower', 'fan_shroud', 'fan_shroud_2', 'condenser', 'overflow'], view: { ids: ['radiator'], dir: [1, -.6, .6], fit: 1.3 }, run: true },
      { t: 'Some of it warms you', p: 'A side branch runs to a small radiator behind the dash. Your cabin heat is recycled engine heat, which is why it takes a few minutes in winter.', hot: ['heater_hoses', 'hvac'], show: ['dash_beam', 'block'], view: { ids: ['heater_hoses', 'hvac'], dir: [.2, -1, .7], fit: 1.25 } }
    ]
  },
  {
    id: 'stop', title: 'How it stops', lead: 'Your foot, multiplied, at four corners.',
    base: { hood: 0, lift: .9 }, rest: 'shell',
    steps: [
      { t: 'You press the pedal', p: 'The pedal is a lever. It multiplies your push before anything else happens.', hot: ['pedals'], show: ['booster', 'master_cyl'], view: { ids: ['pedals', 'booster'], dir: [.9, -.8, .5], fit: 1.5 } },
      { t: 'Vacuum helps', p: 'The booster uses engine vacuum to add force. With the engine off you get only a few easy presses.', hot: ['booster'], show: ['master_cyl', 'pedals', 'plenum'], view: { ids: ['booster', 'master_cyl'], dir: [-.8, -.7, .7], fit: 1.6 } },
      { t: 'Fluid carries it', p: 'The master cylinder turns force into pressure, and thin steel lines carry it to every wheel. Fluid does not squash, so the push arrives at once.', hot: ['master_cyl', 'brake_lines'], show: ['abs', 'booster'], view: { ids: ['brake_lines'], dir: [-.5, -1, .8], fit: .95 } },
      { t: 'Front discs do most of the work', p: 'The van leans forward as it slows, so the front tires carry more weight. Calipers squeeze pads against each disc.', hot: ['caliper_fl', 'pads_fl', 'rotor_fl'], show: ['hub_fl', 'knuckle_fl', 'strut_f_l'], view: { ids: ['rotor_fl', 'caliper_fl'], dir: [-.55, -1, .3], fit: 1.6 } },
      { t: 'Rear drums finish it', p: 'Curved shoes press outward inside a drum. The parking brake pulls the same shoes with a cable.', hot: ['shoes_rl', 'parking_cable'], show: ['hub_rl', 'torsion_beam'], view: { ids: ['shoes_rl'], dir: [.4, -1, .3], fit: 2.0 } }
    ]
  }
];

export const VIEWS = {
  overview: { label: 'Whole van', from: [-4.95, -2.75, 1.75], to: [1.1, 0, .70], orbit: true },
  front: { label: 'Front', from: [-3.5, -1.9, 1.62], to: [.2, -.1, .75] },
  bay: { label: 'Engine bay', from: [-1.30, .16, 1.72], to: [-.22, .02, .80], set: { hood: 1, lift: 0, explode: 0 } },
  seat: { label: 'Driver seat', from: [1.42, -.40, 1.20], to: [-1.0, -.28, .98], sit: 1.20, set: { lift: 0, explode: 0 } },
  under: { label: 'Under the van', from: [-1.0, .42, 1.62], to: [1.7, -.02, 2.16], set: { lift: 1.75, explode: 0 } },
  rear: { label: 'Rear', from: [6.1, -1.3, 1.62], to: [3.2, 0, .85], set: { explode: 0 } }
};
