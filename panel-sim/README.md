# DryRun: 3D control-panel simulator

Lay out an industrial control panel, wire it terminal to terminal, write the logic, then power it up and try to break it, before anyone picks up a screwdriver.

It is for control engineers, panel builders, test engineers and people learning the trade. It covers NI CompactRIO with C Series modules, AutomationDirect CLICK PLCs, solid state relays, contactors, safety relays, breakers, fuses, power supplies, terminal blocks, operators, sensors and loads.

**A clean result here is not approval to energise.** It does not replace inspection, a risk assessment, or testing by a qualified person.

## Run it

```
npm install
npm run dev       # http://localhost:5173
npm run build     # dist/index.html, one self-contained file that opens without a server
npm test
```

## What you can do

| Job | Where |
|---|---|
| Place parts, drag them on the rail, wire by clicking two terminals | 3D view, Select and Wire |
| Measure volts and ohms with leads on real terminals | Meter |
| See voltage, current or temperature on every wire | Volts, Amps, Heat |
| Edit ladder logic or LabVIEW-style dataflow while it runs | Logic |
| Press buttons, trip breakers, force I/O | Operate, or click them in 3D |
| Record any signal, export CSV | Scope |
| Check 47 wiring, rating and layout rules | Design check |
| Run scripted pass/fail tests, or record one by operating the panel | Dry-run tests |
| Break every part in turn and see if the E-stop still works | Faults |
| Practise troubleshooting on a hidden fault | Faults |
| Ring out every wire, check which load each output drives | Wiring |
| Export parts list, wire list, I/O list and an HTML test report | Wiring, Parts list, Dry-run tests |

Five starting projects: a cRIO heater zone with an SSR, a three-phase conveyor starter with a CLICK PLC, a pressure test stand, a deliberately broken panel, and an almost empty one.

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

`GET http://localhost:8503/map` lists every address. In LabVIEW, use any Modbus client library or HTTP VIs. Without a bridge connection the page needs no network at all. The bridge listens only on your own computer; `npm run bridge -- --host 0.0.0.0` opens it to the network, and Modbus has no password, so do that only on a network you trust. Expect tens of milliseconds of delay: good for sequence and interlock testing, not for tuning fast loops.

## How the simulation works

- **Circuit.** Nodal analysis of every terminal, wire and part each millisecond, solved separately for DC and for the mains frequency (as RMS phasors), with switch states iterated until they settle. Wire resistance comes from gauge and the length of the 3D route.
- **Parts.** SSRs have leakage, on-state drop, zero-cross turn-on, heat, and fail shorted when they overheat. Coils have inductance and kick back. Contacts arc, wear and weld. Breakers and fuses trip on time and current. Supplies limit. Motors draw starting current and lose phases. Inputs have thresholds and destruction limits.
- **Sensors.** Thermocouples use the NIST ITS-90 polynomials with cold-junction compensation; Pt100 uses IEC 60751; 4-20 mA loops have compliance limits.
- **Heat.** The enclosure settles at the temperature where its painted-steel surface, at 5.5 W/m²K, sheds the heat inside.

### What it does not model

- Waveforms within a mains cycle: harmonics, EMC, noise, bounce and the exact firing angle of an SSR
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

Part data lives in `src/catalog/`. To add a part, copy a similar entry, change its numbers, and set `prov` and `src` honestly.

## Layout

```
src/engine/    circuit solver, part models, design review, test runner, fault sweep
src/logic/     ladder, dataflow and expression runtimes
src/catalog/   parts
src/projects/  example panels and their tests
src/scene/     3D geometry, wire routing, rendering
src/ui/        application
bridge/        Modbus TCP and HTTP bridge
tests/         closed-form circuit checks, example projects, fault sweep, bridge
```
