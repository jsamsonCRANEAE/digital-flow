# DryRun: 3D simulator for control panels and test labs

Three workspaces in one page, switched at the top left:

- **Panel**: lay out an industrial control panel, wire it terminal to terminal, write the logic, then power it up and try to break it, before anyone picks up a screwdriver.
- **Lab**: arrange chambers, shakers, test racks and benches on a 3D floor, describe how your products move through them, and find out what limits output before you buy, hire or move anything.
- **Workbench**: build a panel by hand in first person, from an empty plate to a live test. Try each step, then see the difference between what you did and how it should be.

It is for control engineers, panel builders, test engineers and people learning the trade. It covers NI CompactRIO with C Series modules, AutomationDirect CLICK PLCs, solid state relays, contactors, safety relays, breakers, fuses, power supplies, terminal blocks, operators, sensors and loads.

**A clean result here is not approval to energise.** It does not replace inspection, a risk assessment, or testing by a qualified person.

## Run it

```
npm install
npm run dev       # http://localhost:5173
npm run build     # dist/index.html opens without a server; keep dist/quiet and dist/how beside it for the films
                  # the Physics tab needs dist/phys beside it and any web server: a browser will not load an engine from a file
npm test
```

### As a Windows program

DryRun can also be a program with its own window, with no browser and no internet. There are two files, and either will do:

- `DryRun-Setup-1.0.0.exe` installs it, with a Start menu entry. Choose "only for me" and it should need no administrator rights.
- `DryRun-1.0.0.exe` is the whole program in one file. Double-click it. It unpacks itself first, so it starts more slowly.

Build them yourself with:

```
npm install && npm run build
cd desktop && npm install && npm run build     # the files land in desktop/out
```

What the program adds:

- **Files.** Everything you save goes to `DryRun` in your Documents, and nothing is ever written over: a second copy gets a number. With a controller in hand, Open shows a list of that folder.
- **Outside code.** Operate > External code has a **Start the link** button in place of `npm run bridge`.
- **The physics engine** is inside, so nothing is downloaded.
- F11 or Alt+Enter fills the screen.

The files are not signed, so Windows warns about an unknown publisher the first time. A managed work computer may refuse them. The page inside can reach only that one folder and the link you start; every other network request is refused.

**Checked on a real Windows machine.** Every push that touches the program runs `desktop/check/windows.mjs` on GitHub: it builds both files, clicks through the installer, uses DryRun with a virtual game controller (steer, save, open, the Modbus link, the engine, the hangar, vibration, full screen), opens the single file, and uninstalls. That machine runs Windows Server 2025 and has no graphics card. It cannot show the unknown-publisher warning, how a managed work computer reacts, a controller held in the hand, or Bluetooth. Its results and pictures are open to anyone who can see this repository.

## Game controller

Pair the controller in your computer's Bluetooth settings, open DryRun, and press any button. The first press only wakes it. The bar at the foot always shows what each button does right now, with your controller's own names for them. The mouse and keyboard keep working; touch either and the pointer goes away.

| Button (Xbox names) | Panel and Lab | Workbench |
|---|---|---|
| Left stick | Move the pointer. Press it in for slow and fine | Walk |
| Right stick | Turn the view, or scroll. Press it in to slide instead of turn | Look around |
| A | Press. Hold to drag | Take, place, hold to turn a screw |
| B | Back | Put down |
| X | Next tool, or turn the machine | Other driver |
| Y | Look closer | Lean in or stand back |
| D-pad | Jump to the next thing in that direction | Lean closer or away, move along the bench |
| LB, RB | Tab before, tab after | Step before, step after |
| LT, RT | Zoom, or page | LT leans closer. RT tightens: the harder you pull, the faster it turns, so ease off near the click |
| View | Between the 3D view and the panels | Job sheet |
| Menu | Quick menu: workspaces, mains, pause, undo, views, settings | The same |

Boxes that take text or numbers open a keyboard or number pad you can work from the controller. At the Workbench the controller shakes harder as the screw gets tighter, where the browser and controller allow it. Xbox, PlayStation and Nintendo layouts are known by name. Any other controller is asked once to show where its buttons are, and remembered. Speed, dead zone and shaking are under Quick menu > Controller.

If the controller goes out of range, whatever it was holding is let go at once.

**What it does not do**

- In a browser it cannot open a file from your computer: browsers want a real click for that. The Windows program can.
- It was tested with virtual controllers, one of them plugged in to a real Windows machine as a PlayStation controller, but never with one held in the hand or over Bluetooth. How stick speed and shaking feel is for you to judge.
- **It is not a safety device.** Never use a wireless controller as the stop button, or for any safety job, on a real machine.

## What you can do in Panel

| Job | Where |
|---|---|
| Describe a job and get a designed panel: parts, box, layout, wiring, starter program, tests | Design |
| Backplate and door drawing with hole positions, as SVG or DXF | Layout drawing |
| What to order, in whole packs, with dated prices | Order list |
| Place parts, drag them on the rail, wire by clicking two terminals | 3D view, Select and Wire |
| Measure volts and ohms with leads on real terminals | Meter |
| See voltage, current or temperature on every wire | Volts, Amps, Heat |
| Edit ladder logic or LabVIEW-style dataflow while it runs | Logic |
| Press buttons, trip breakers, force I/O | Operate, or click them in 3D |
| Record any signal, export CSV | Scope |
| Check 48 wiring, rating and layout rules | Design check |
| Run scripted pass/fail tests, or record one by operating the panel | Dry-run tests |
| Break every part in turn and see if the E-stop still works | Faults |
| Practise troubleshooting on a hidden fault | Faults |
| Ring out every wire, check which load each output drives | Wiring |
| Export order list, wire list, I/O list and an HTML test report | Order list, Wiring, Dry-run tests |
| Print a build sheet: cut and strip for every wire, torque for every screw, boxes to initial | Build and measure, Wiring |
| Type in what the real panel measured, beside what the model said | Build and measure |

Six starting projects: the small first panel from the Workbench, a cRIO heater zone with an SSR, a three-phase conveyor starter with a CLICK PLC, a pressure test stand, a deliberately broken panel, and an almost empty one.

### Design a panel from a brief

Say what the panel runs (motors, heaters, valves, sensors), what it is fed from, how hot the room gets and how much room to leave. The designer then:

1. **Picks each part** by rule and by price: breakers, contactors, overloads, solid state relays, the 24 V supply, the disconnect, and CLICK or CompactRIO. It shows every candidate with the reason it passed or failed. You can overrule any choice that passes.
2. **Tries 18 enclosures**, cheapest first, for fit, depth, door clearance, the free air each maker asks for round its parts, spare rail and temperature. Hotter boxes need bigger relays and supplies, so it repeats until parts and temperature agree.
3. **Wires and programs it**: fused 24 V branches, a safety relay that cuts power without help from software, feedback from every contactor, and a starter program with start, stop, faults and heat control. Your sequence goes on top.
4. **Writes the tests**: power-up, start and stop, stops against stuck outputs, a welded contactor, tripped overloads, a shorted SSR, broken sensors, swapped wires.

It covers 120 V single-phase, 208Y/120 V and 480Y/277 V three-phase supplies, motors to 15 hp, heater zones to 24 A, and one safety relay's worth of contactors and valves. It refuses anything beyond that and says why. Drives, servo axes, fans and coolers are not covered.

`tests/design` checks it: four sample jobs run through every test, and 32 random briefs through the design check.

**Prices** come from AutomationDirect's own price sheets, with the date of each; ten, mostly CompactRIO, came from web searches and are marked. They are a budget, not a quote.

**Assumptions to check:** terminal temperature limits; contactor auxiliaries that stay open when a main contact welds (ask Fuji for the mirror-contact statement); and heater tuning, which suits the simulated zone only.

### Build it, then measure it

**The build sheet** is one HTML file to print. It lists every wire with its size, colour, strip length at each end and length to cut; every screw with its torque and the document that figure came from; checks with the power off; the readings to take with it on; and the job's own tests by hand. There are boxes for your driver's setting, your readings, initials, and a second person to check. Figures that are usual for the size, and not the maker's own, are marked. If the design check has faults, the sheet opens with them and says not to build yet.

**The Build and measure tab** takes those readings back under the same numbers, M1 onwards.

- **The day counts.** Type the supply voltage and the room temperature you had and the model is run again for them, so a high supply is not mistaken for an error. A supply more than 12 % away from the drawing gets a warning to stop instead.
- **A gap has to be bigger than your meter.** A reading is called "agrees" or "differs" only if that would still be true with the instrument at the end of its range. Otherwise it is "too close to call". The starting accuracy figures are round numbers, not your meter's. Change them.
- **Some wires have no length on the sheet.** They are the ones to compare. Told the length, you would cut to it, and the model would look right every time.
- **What it can learn.** Three or more wire lengths give a correction to the route. The box temperature gives how well the box really cools. Press "Use" and both go into this design, its checks and order list, and the next panel you design. The table keeps showing the first prediction, because a reading that set a figure cannot also prove it.
- **A small panel makes too little heat to test.** The first panel gives off about 6 W, and its box should warm by under 2 °C. The page says when a reading could not settle the matter, and how much known heat to add so that it can. A box also needs hours, not one hour: the page works out how long.

What it does not do: a match says the model was right about these numbers on this day. It does not say the panel is safe. The cooling figure stands for a box of the same sort in the same sort of place, and it soaks up any error in the heat, so read the supply current as well. It has been tested against made-up readings from a second simulation with different figures hidden in it, and not yet against a real panel.

### Physics: join machines to the panel

Open the **Physics** tab and load the engine (about 31 MB, once). The panel then drives real machines instead of numbers that stand in for them.

- **Machines.** A belt conveyor, a pump with its pipe and tank, an air cylinder, a pressure vessel and a heated block. They are picked from the parts in your panel, and every figure can be changed. They stand on the floor beside the bench and move only as the physics says. Try the example "Belt, pump and air cylinder".
- **Both ways.** Every 5 ms the motor's torque, the valve's opening and the heater's watts go to the machine. Speed, position, pressure and temperature come back to the motor and the sensors. A jammed belt really stalls its motor, and the overload really trips.
- **Dry-run tests with them.** The panel's own tests run with the machines joined. Tests that set a machine's sensors by hand are left out, and the button says so. If a machine cannot start, the test does not pass.
- **Waveforms.** What happens inside a mains cycle: a solid state relay waiting for zero, the kick of a coil with and without a suppressor, the inrush of a power supply, and a motor starting. These run beside the page and need a browser with relaxed SIMD, such as current Chrome or Edge.
- **Your own model.** Type a Modelica model and run it. It may use the parts in `src/phys/lib.mo`. The Modelica Standard Library is not included.

**The engine** is [Rumoca](https://github.com/CogniPilot/rumoca) 0.11.1, a Modelica compiler and solver from CogniPilot, under the Apache 2.0 licence. Modelica is an open language for systems that mix electrical, mechanical, fluid and thermal parts. The equations of the machines are ours.

**How it was checked**

- *Against paper.* The filling of a vessel, choked flow, the force of a cylinder beside its maker's table, where a pump curve meets a pipe, heat balance, and more (`tests/phys/exact.test.ts`). A valve shut at once raises the pressure by what Joukowsky found, less the damping.
- *Against another engine.* All nine models were run in OpenModelica 1.27.2, which shares no code with Rumoca. They agree within 0.2 % of each signal's range (`tests/phys/agree.test.ts`).
- *Against the panel.* The power the motor gives is the power the machine takes, within 0.5 %.

It has **not** been checked against a real machine.

**Two changes to the engine.** It comes with an editor's language server and code writers. The functions this app does not call are taken out, which brings it from 55 MB to 31 (`scripts/phys-assets.mjs`); what stays is not altered, and the tests run on the very file that ships. Also, Rumoca makes 20 or so small modules for each machine, and each declares a page of memory of its own. Chrome refuses more after about 120. Here they share one page as they are loaded (`src/phys/lean.ts`). The tests spoil that page before every call and want the same answers to the last bit.

**What it does not do**

- No bending, stress, wear or fatigue, and no parts that collide. It is not finite elements or a flow field: each machine is a handful of equations.
- Water is one phase: no cavitation and no air in the pipe. All of the pipe's give sits at its end, so the height of a water hammer is right and its ringing is not (2/π of the real pitch).
- Many starting figures are usual ones and not from a maker, such as the pump's curve, belt friction and heat loss. Each machine says which. Put in your own.
- A motor's torque in the machines is averaged over the cycle. The swing at 60 Hz shows only in Waveforms.
- Rumoca is young. Of 13 models tried from the Modelica Standard Library it ran 7, and not all of those agreed on every signal. The nine used here are checked one by one.

## What you can do in Workbench

You stand at the bench. Nobody tells you the answer first: you try, and then a card puts yours beside the right one, line by line, with the reason and the source. "Look it up" shows the figures before you try, and "See how it is done" plays a short film of the skill.

| Step | What you do | What it is compared with |
|---|---|---|
| Choose parts | Take each part off a shelf of believable wrong ones | The design check, run on the job with your part in it |
| Rail and duct | Cut the rail and fix rails and ducts at the heights you choose | The drawing, the size of the plate, and the room each part needs |
| Mount parts | Snap parts on the rail | The drawing, and the clearance each maker asks for |
| Punch holes | Mark, punch and deburr the door and the floor of the box | Hole size, position, burrs, and what sits behind the door |
| Put it together | Bolt the plate in, fit and tighten the buttons | Which hole, and the most torque the maker allows |
| Wire the panel | Choose size and colour, strip, crimp or not, pick the screw, hold to tighten | The drawing, the maker's strip length and torque, and the breaker or fuse feeding that wire |
| Field wires | Bring cables in through cord grips and land them | Jacket length, dome-nut torque, and the same wire checks |
| Power up | Ring it out, run the job's tests, switch it on and press the buttons | Your joints, exactly as you left them |

There is a small first job, a larger one with a stop circuit, and whatever design is open in Panel. "Open what I built in Panel" takes your build, mistakes included, to the full simulator. Work is saved in the browser as you go. Everything can be done by mouse, touch or keyboard alone.

Two things it is built to show. A joint stripped 3 mm or more too short is treated as open, so the panel does not run. A loose screw is treated as added resistance, and on the first job every test still passes with every screw loose. A working panel is not proof of good work.

### Where the figures come from

Strip lengths and torques are the makers' own where the maker prints them, with the document and page named on the card. Where only a torque or only a ceiling is printed, the card says so. The rest are marked as usual for that size of screw. These were looked for and not found, so nothing here teaches a number for them: a tolerance on the 22.5 mm hole, a pilot hole size for the punch, and how UL 508A wants a door bonded.

These limits are this tool's own judgement: below 80 % of the least torque counts as loose, above 135 % of the most counts as damage, 3 mm short counts as open, and a loose joint adds 1.5 ohms. A real loose joint can be better or worse than that and changes with time.

### What the Workbench does not do

- Teach your hands. Holding a button is not feeling a screw bite. Practise on scrap with a real torque driver
- Drill, tap, cut rail or cut duct: those are done for you
- Check bend radius, duct fill, wire dressing or labels
- Cover every terminal. The films show one common kind. Yours may be a spring clamp, and its own sheet decides
- Stand in for lockout, a qualified person, or your site's rules

## Quiet mode

Panel building is slow, attentive work, and most wiring mistakes are attention mistakes. Quiet mode (the Quiet menu in the top bar) puts a calmer room around it. The look comes from the trade's own past, when wiring ran over porcelain knobs: white glaze, cobalt brushwork, bare copper and raked sand. The films, reflections and sand were modelled in code and rendered with Blender's Cycles; the scenes are in [art](art/README.md).

| Moment | What happens |
|---|---|
| Settling in | A copper ring opens and closes on the sand at six breaths a minute (or five, or seven), for one, three or five minutes |
| Building | The live panel wears glaze, cobalt and copper. Wire colours, labels, lamps and safety red, yellow, orange and green keep their real colours |
| Switching the mains on | An open knife switch and four questions, one at a time, in the order 29 CFR 1910.333(b)(2)(v) puts them. The mains comes on when the blade is home. Switching off is never delayed, and neither is a recording |
| Run all, passed | Current travels along a copper wire, with a question about what the tests did not ask |
| Run all, failed | A broken knob is mended with copper, beside the name of the failing test and step |

Esc leaves any of these. If your system asks for reduced motion, stills replace the films. Quiet mode is a practice aid and an aesthetic choice: it is not a safety procedure, and it makes no health claim.

## Ray tracing and room light

**Ray trace** (top right of the 3D view, in Panel and Lab) follows light rays bounce by bounce. While you move, build or watch things move, you see the quick picture; once the view has been still for a quarter of a second the traced one takes over and sharpens, up to 400 passes. In the Lab it pauses playback first, because people walking about would never let the picture settle. It shows in the Real view with the Select tool.

Beside it is the light in the room, which changes both pictures:

| Light | What it is |
|---|---|
| Workshop | Ceiling lights all round and a wide main light, so shadows are soft |
| Daylight | A clear sky and a sun of the real width (half a degree), so shadows are sharp near an edge and blur with distance |
| Lights out | Almost nothing but the panel's own lamps, screens and exit signs, with the exposure opened up as a camera would |
| Your lamps (Lab only) | The lamps in the project with their measured light, and nothing else. White paper under 500 lux looks white |

It runs on the graphics card through WebGL 2, with no plug-in. Speed depends on the card: a laptop takes longer to settle than a workstation, and the page stays usable either way. If the browser cannot do it, the button says so and nothing else changes.

**How it is checked.** `node tests/light/check.cjs` (needs Playwright) compares raw light values, before any smoothing, with answers from outside this code. A white ball in an evenly lit white room must send back all the light that reaches it: the matt, mirror and clear-coated balls return 99.9 % or more. A scene with a sun, sky, lamp, matt box and rough metal ball is compared with Blender Cycles: at 128 passes the total light agrees within 0.5 %, and blocks of the picture differ by 0.4 % on average.

**What it does not do.** Except under Your lamps, brightness is set to look right, so do not judge light levels by it; the Light tab gives lux. Clear covers do not bend light. Very bright bounced light is capped to keep speckle down, which loses a little of it. A smoothing step hides the noise in early passes and fades out as the noise does.

## What you can do in Lab

| Job | Where |
|---|---|
| Add TestEquity, Sigma Systems and Unholtz-Dickie equipment, racks and benches, or a custom box | Library on the left |
| Drag to move, R to turn, arrow keys to nudge, Ctrl+D to copy | 3D view |
| Watch two weeks of work play out: people, units, signal lamps | Real, How busy, Routes, Clearances |
| Describe each test step: load, hook-up, run time, who stays, pass rate. Paste measured times | Process |
| Output, time in the lab, where the time goes, who and what is busy | Results |
| Try about 30 changes against the same weeks of luck, or stack the best ones into a plan | Improve |
| Find the most the lab can finish, and how long units take on the way there | Limit |
| Air and unit temperature, ramp the chamber really manages, shaker force and stroke | Test physics |
| Clearances, exits, doors, power, cooling, floor load, nitrogen and oxygen; shorter walks | Layout check |
| Lux at each bench from the lamp makers' test files, checked against your light meter, with fixes compared | Light |
| Save versions and compare them side by side | Compare |

### A whole hangar or warehouse

A room can be up to 200 by 200 m and 40 m high, with doors up to 120 m wide. Open the sample **Aerospace hangar, wing line and test cell** to see one: 72 by 48 m, with a light jet, wing jigs under a crane, a fuselage cradle, an autoclave, a paint booth, pallet racks, a forklift, and the screening lab in one corner.

What changes at that size:

- **Overhead cranes** cover floor without taking it. The check finds anything too tall to pass over (3 in to spare, OSHA 1910.179(b)(6)(i)), lifts beyond the rating, and a crane that does not fit under the roof. Use a crane as a station in a route and its queue counts.
- **The way out** is measured from the farthest open spot. Past 61 m you are told, with the figures from the International Building Code as state codes quote them.
- **The forklift** must have a way to every pallet rack: the truck's width and 3 ft.
- **Light** starts from high bays. In the sample they give about 750 lux on a clear flat top (the middle value over the floor, 0.9 m up) but only 320 to 360 on a wing standing upright in its jig, because the light comes from straight above. The sample is left that way on purpose: the Light tab shows it as one error and five warnings, and can work out the lamps to fix it.
- **Walking** becomes real money: distances come from the actual route round everything on the floor.

Read with care: hangar equipment sizes are typical, not a maker's, except the jet, whose size was read through web search. One person does each step, so a lift that takes a crew of three is counted as one. Forklift and crane moves take a person's walking time. Every object is a box to the walking map, so nobody is sent under a wing. Hangar fire protection, fuel, paint vapour, crane runways and rack posts are not checked. Above 10,000 m² the walking grid gets coarser, up to 0.2 m, so check a tight aisle by hand there.

Start with **Check against your lab** on the right: type in what the lab really finishes a week. If the model disagrees, fix the model before you trust its advice.

The sample labs use real equipment with **made-up times, yields and staffing**. Their conclusions are not about your lab.

### How the lab simulation works

- **Flow.** Every arrival, hook-up, run, failure, repair and walk is an event with an exact time; nothing is averaged. People and machines are both needed for attended work. Nights and weekends count: a chamber runs on alone, a half-loaded one waits for morning.
- **Answers with a range.** Each figure is the average of 10 independent 12-week runs after a 4-week warm-up, with a 95 % range. Changes are compared on the same arrivals, times and failures. A change whose effect is no bigger than chance is reported as "no clear effect".
- **Chambers.** Air, chamber walls and product are lumped heat masses, with the compressor's published live-load curve or a nitrogen supply behind them. So a heavier load ramps slower, and soak time follows the unit rather than the air.
- **Shakers.** Force is moving weight times g rms. Stroke and speed come from integrating the spectrum.
- **Oxygen.** Room air is treated as well mixed, for steady use and for a whole dewar spilling.
- **Checked against** textbook queueing results (M/M/1, M/D/1, M/M/3), Little's law and machine availability. The TestEquity chambers are fitted to the transition times in TestEquity's manuals. Starting from 85 °C the 1027C repeats the published pull-down with an 80 lb load within 12 %, and an empty one within 17 %. Pull-down of an empty chamber from room temperature is the weakest match, up to 30 % off.

### Light at each bench

The **Light** tab works out the lux where people work: on top of benches, and on the front of machines that are loaded or read from the front. Six lamps come with the app as the maker's own IES files, unchanged; load your own lamp's `.ies` file for the light you really have.

- **How.** Straight light is taken from the measured candela in each direction, with long lamps cut into short pieces and shadows cast by the equipment, which is modelled as boxes. Then light is bounced between the walls, ceiling, floor and equipment until it settles.
- **Your meter settles it.** Two numbers in any such sum are guesses: how much light surfaces send back, and how much of it age and dirt have taken (80 % is assumed to be left). Type in meter readings and the tab works out the second one for your room, and names a bench that does not fit the rest.
- **Fixes** are tried in full, not estimated: a lamp over each dark bench, a brighter ceiling, or both, with watts and energy for your hours.

How it is checked:

| Against | Result |
|---|---|
| Exact answers (`tests/lux.test.ts`) | Point, line and square lamps, closed rooms, shadows |
| The makers' reports (`tests/lux-maker.test.ts`) | Total light within 0.6 %. Share of light that reaches the work in an empty room, 48 cases: 2 % higher here on average, 7 % at most |
| Radiance, from Lawrence Berkeley National Laboratory (`tests/light/radiance.py`) | The first sample lab, 14 places and 21 lamps: within 2.2 % at every place. Four small rooms: within 5.4 % everywhere, most within 2 %. The app makes no use of Radiance; its answers are stored for the test |

**Read with care.** The six files say the maker scaled them from a lab test, which is common for a family of lamps but is not a test of that exact model. Light levels for each kind of work come from standards that are sold, so they were read from pages that quote them, and EN 12464-1:2011 has been replaced by a 2021 edition: confirm yours. Daylight, glare, flicker and colour are not covered. The project's machines and layout are boxes, so expect more error deep under a shelf than on an open bench.

### What the lab does not model

- Breaks, holidays, skills within a role, urgent jobs jumping the queue, and people sharing one task
- Temperature differences inside a load, fixture and slip-table resonance, and rate limits a chamber controller adds
- Building and fire code, permits, noise, slab vibration, rigging. The oxygen figures are a warning, not a formal assessment

TestEquity figures and Unholtz-Dickie force, armature, stroke and load support were read from the makers' own documents. Sigma M10 and M170 figures were read through web search. Shaker footprints, body weights, amplifier details and all breakdown rates are typical values: Unholtz-Dickie publishes them only in password-protected bulletins. Each item says what is what. Replace them with the figures for your machines.

## Connect real control code

DryRun does not open or run `.vi` files or CLICK projects. The Logic tab is its own ladder and dataflow engine. To test your actual code against the simulated panel, use the bridge:

```
npm run bridge
```

Then open **Operate > External code > Connect**. The bridge serves Modbus TCP on port 5020 and JSON over HTTP on port 8503.

| Modbus table | Holds |
|---|---|
| Discrete inputs | Digital inputs the controller reads |
| Input registers | Analog inputs, float32 in two registers, high word first |
| Coils | Digital outputs. Writing one forces it |
| Holding registers | Analog outputs and front-panel values, float32 |

`GET http://localhost:8503/map` lists every address. In LabVIEW, use any Modbus client library or HTTP VIs. Without a bridge connection the page needs no network at all. In the Windows program, press **Start the link** there instead. The bridge listens only on your own computer; `npm run bridge -- --host 0.0.0.0` opens it to the network, and Modbus has no password, so do that only on a network you trust. Expect tens of milliseconds of delay: good for sequence and interlock testing, not for tuning fast loops.

## How the panel simulation works

- **Circuit.** Nodal analysis of every terminal, wire and part each millisecond, solved separately for DC and for the mains frequency (as RMS phasors), with switch states iterated until they settle. Wire resistance comes from gauge and the length of the 3D route.
- **Parts.** SSRs have leakage, on-state drop, zero-cross turn-on, heat, and fail shorted when they overheat. Coils have inductance and kick back. Contacts arc, wear and weld. Breakers and fuses trip on time and current. Supplies limit. Motors draw starting current and lose phases. Inputs have thresholds and destruction limits.
- **Sensors.** Thermocouples use the NIST ITS-90 polynomials with cold-junction compensation; Pt100 uses IEC 60751; 4-20 mA loops have compliance limits.
- **Heat.** The enclosure settles at the temperature where its painted-steel surface, at 5.5 W/m²K, sheds the heat inside. A measured figure replaces the 5.5 once you have one.

### What it does not model

- In the panel itself, waveforms within a mains cycle. Four of them can be worked out in the Physics tab. EMC, noise and contact bounce are not modelled anywhere
- Short-circuit current rating (SCCR), arc flash, or selective coordination between breakers
- Creepage, clearance, wire bending space and duct fill
- Listing or certification: UL 508A, IEC 61439, ISO 13849, IEC 62061
- Hazardous locations
- FPGA timing on a CompactRIO. "FPGA" loops run at the period you set, 1 ms at best

The fault sweep breaks one thing at a time. It does not calculate a performance level and does not look at combinations.

## Where the part data comes from

Every part shows its status in the inspector and the parts list:

- **Datasheet**: ratings were read from the maker's document linked on the part. Anything the document does not give is named in the part's note.
- **Read through web search**: ratings were quoted by a search of the maker's or a seller's page, but the page itself was not opened. Confirm them at the link.
- **Typical values**: numbers are typical for that class of part. Check them before you rely on a margin.

### The check of every part

The catalogue was compared with the makers' drawings and data sheets: ratings, sizes, terminal numbers and order, torque, wire range. 151 of the 155 parts have a record of it, 1,803 values in all. 544 things were changed, over 147 parts. 188 points stay open, mostly because no document gives the figure. The inspector shows all of this for each part.

- 149 parts come from a maker's document. 1 is your site's own supply. 4 stand for a class of part, have no document, and say so.
- 1 part, the Crydom D1D40 relay, could not be checked: its document could not be opened. It is marked.
- The worst of what was wrong is put right: a motor switch used as the panel's main disconnect, a feeder looped past the wires its terminals may hold, wrong terminal numbers on contactors, relays and stop buttons, overloads that tripped 30 to 45 % late, and a power supply that lost output from the wrong temperature.

The documents were read once, by an AI, and no person has gone over them again. So read the figure your design rests on yourself, at the link on the part. A check like this also cannot find an error in the sheet, or a part changed since.

Part data lives in `src/catalog/`, lab equipment in `src/lab/catalog.ts`. To add a part, copy a similar entry, change its numbers, and set `prov` and `src` honestly.

## Layout

```
src/engine/    circuit solver, part models, design review, test runner, fault sweep
src/logic/     ladder, dataflow and expression runtimes
src/catalog/   parts
src/projects/  example panels and their tests
src/scene/     3D geometry, wire routing, rendering
src/lab/       lab floor, flow simulation, chamber and shaker physics, checks, improvement studies
src/ui/        panel application and shared pieces
src/lux/       lamp files, light in a room, lux at each bench
src/rt/        ray tracing: scene gathering, shader, engine, room light
src/phys/      machines, waveforms, the Modelica library and the engine's loading
src/build/     build sheet, what each reading should be, measured beside predicted
src/bench/     Workbench: the shop in first person, the job, the comparison, makers' joint figures
src/quiet/     Quiet mode: the porcelain look, films and pauses
art/           Blender scenes for Quiet mode and for the Workbench films
bridge/        Modbus TCP and HTTP bridge
src/pad/       game controller: reading it, the pointer, keyboard and quick menu
desktop/       the Windows program round the page
tests/         closed-form circuit, queueing and physics checks, OpenModelica reference runs, example projects, fault sweep, bridge
```
