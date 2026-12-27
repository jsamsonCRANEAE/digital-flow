// Every change the loop may try. "catch" is what it costs you apart from money. None of them touches a locked item.
export const MOVES = [
  { id: 'cap',     name: 'Limit the spindle drive to 930 W in its settings', set: { capW: 930 }, catch: 'None for the test part, whose heaviest cut needs far less' },
  { id: 'k08',     name: 'Fit a 0.8 kW spindle', set: { spindle: 'k08' }, catch: 'Half the torque, a softer nose and new clamps' },
  { id: 'spring',  name: 'Repeat each finishing pass', set: { spring: true }, catch: 'A few more minutes a part' },
  { id: 'gauge',   name: 'Gauge the bearing bore and re-cut it', set: { gauge: true }, catch: 'Needs a bore gauge, which is not in the parts cost' },
  { id: 'direct',  name: 'Buy rails and ballscrews direct from import sellers', set: { motion: 'direct' }, catch: 'More backlash is likely, weeks of shipping, and no easy returns' },
  { id: 'thin',    name: 'Use 1/4 in wall tube in place of 3/8 in', set: { wall: 6.35 }, catch: 'Too thin to tap, so every bolt needs a nut plate, and the crash tests must be rerun' },
  { id: 'grblhal', name: 'Use a grblHAL board in place of the LinuxCNC card', set: { board: 'grblhal' }, catch: 'Weaker backlash correction and no built-in cutter radius correction' },
  { id: 'angle',   name: 'Frame the guard in drilled steel angle', set: { guardFrame: 'angle' }, catch: 'About 60 more holes to drill, and painting' },
  { id: 'stand',   name: 'Bolt up your own steel stand', set: { stand: 'bolted' }, catch: 'Must still be rated for 500 kg, so its design needs checking' },
  { id: 'shortY',  name: 'Shorten Y travel to 200 mm', set: { travelY: 200 }, catch: 'Smaller parts' },
  { id: 'narrowX', name: 'Narrow X travel to 350 mm', set: { travelX: 350 }, catch: 'Smaller parts, and a tighter fit round the Y screw' },
  { id: 'wide',    name: 'Rough with a 0.8 mm stepover', set: { ae: 0.8 }, catch: 'Closer to chatter' },
  { id: 'light',   name: 'Rough with a 0.4 mm stepover', set: { ae: 0.4 }, catch: 'Slower' },
  { id: 'slow',    name: 'Feed 0.03 mm a tooth in place of 0.04', set: { fz: 0.03 }, catch: 'Slower, and thin chips wear the cutter sooner' },
  { id: 'shallow', name: 'Rough 4 mm deep', set: { ap: 4 }, catch: 'Slower' },
];
