// What to do, in order. Stage 1 lives in bench.mjs. Later stages are filled in from the engineers' files.
import { CARTS, HAVE, METER, WIRES } from './bench.mjs';
const total = CARTS.flatMap(c => c[1]).reduce((t, i) => t + i[2] * i[3], 0);
export const LEAD = 'Start on your desk today with ready-made boards. Each stage ends in a test, and you only spend on the next one once it passes.';
export const STAGES = [
  { id: 'desk', name: 'On your desk', title: 'Stage 1. The whole watch, on your desk', lead: `Real display, real sensors, real software, no case and no custom board. About $${Math.round(total)} before post, and two or three evenings once the parts arrive.`, blocks: [
    { cols: [[{ k: 'h', t: 'Order these' }, { k: 'carts', a: CARTS.slice(0, 2) }], [{ k: 'carts', a: CARTS.slice(2) }, { k: 'h', t: 'You also need' }, { k: 'list', a: HAVE }, { k: 'p', t: METER }]] },
    { k: 'h', t: 'Wire it up' }, { k: 'p', t: 'Do this with the USB cable out. Every wire goes to the long rows of bare pins on each side of the test board, marked CN7 and CN10. The sensors join each other with plug-in cables, so there are only a few loose wires.' }, { k: 'wires', a: WIRES },
    { k: 'h', t: 'Load the software and run the self-test' }, { k: 'p', t: 'You need the file <b>watch_bench.bin</b>, which I sent you in our chat. It has passed every test on a pretend chip and has never run on a real one, so if something fails, the file may be wrong and not your wiring.' },
    { k: 'steps', a: [
      ['load', 'Load the software', 'Plug the test board into your computer. A drive called NOD_U083RC appears. Drag watch_bench.bin onto it.', 'the drive vanishes and comes back without the file. That is normal.', 'a file called FAIL.TXT appears. Press the black button and drag it again straight away.'],
      ['term', 'Open a terminal', 'In Chrome or Edge on a computer, open <a href="https://googlechromelabs.github.io/serial-terminal/">this serial terminal</a>. Set the speed to 115200, leave the rest alone, press Connect and pick the entry with STLink in its name.', 'nothing yet.'],
      ['hello', 'Press the black button', 'Leave the blue one alone: it disturbs the clock crystal.', 'a line starting &ldquo;Watch Loop, bench image&rdquo;, then the watch face on the display.'],
      ['test', 'Run the self-test', 'Press the black button again and type <b>t</b> within 5 seconds, then <b>1</b>. Do what each line asks. It takes about 2 minutes.', '22 checks, each saying PASS or FAIL.'],
      ['send', 'Copy the whole text and send it to me', 'Do this even if everything passed. The numbers in it tune the real watch.'],
      ['wear', 'Use it for an evening', 'Set an alarm with the magnet as the knob. On the watch turn to PHONE and press, then open <a href="https://claude.ai/artifact/C5A9LMsoyr3XYrG1B4Vraw">the phone page</a> on your phone and hold its square 1 or 2 cm over the light sensor.', 'the alarm buzzes on time.'],
    ] },
    { k: 'h', t: 'If a check fails' }, { k: 'table', head: ['It says', 'Check this first'], rows: [
      ['crystal', 'It did not start. Press the black button and run it again'], ['supply', 'A weak USB port, or a short'], ['bus wires', 'Power to the sensor boards, or the blue or yellow wire is loose'], ['bus', 'One part missing: its cable. All missing: blue and yellow are swapped'], ['motion wires', 'INT1 or INT2'], ['magnet', 'Bring it closer until it shows about 4 mT. It must be magnetised across'], ['knob turn, knob press', 'Turn the magnet above the sensor like a knob, then move it a little closer for a moment'], ['motor', 'The two leads you soldered. If you felt three buzzes, ignore this'], ['light sensor', 'Its signal or power wire, or it was not covered when asked'], ['light message', 'The phone was too far away or too dim. Skip it with any key'], ['display: never got busy', 'One of the six picture wires, or the ribbon is not fully in'], ['display: stayed busy', 'The adapter&rsquo;s switch: not at 0.47. Or the ribbon is crooked'], ['sleep', 'Unplug USB, plug it in again, and run it once more'],
    ] },
    { k: 'h', t: 'Write down what you measure' }, { k: 'p', t: 'These four numbers decide whether to order the circuit board.' },
    { k: 'read', battery: true, a: [
      { id: 'quick', name: 'Energy of one quick redraw', unit: 'mJ', max: 9, how: 'Put a multimeter, set to milliamps and averaging, in the red wire of the display adapter. In the self-test menu type 6 and note the resting current. Press a key and type 5: it redraws every 3 seconds. Take the average current minus the resting one, in milliamps, and multiply by 9.9.' },
      { id: 'field', name: 'Knob magnet at 6 mm', unit: 'mT', min: 2.5, max: 7, how: 'The self-test shows it live. Hold the ring flat, 6 mm above the sensor chip. Then repeat with a scrap of stainless and glass in between.' },
      { id: 'press', name: 'Extra field when pressed', unit: '%', min: 7, how: 'Move the magnet 0.3 mm closer. A sheet of card is about that thick.' },
      { id: 'phones', name: 'Phones that set the time by light', unit: 'of 6', min: 5, how: 'Use <a href="https://claude.ai/artifact/C5A9LMsoyr3XYrG1B4Vraw">the phone page</a>. It is private to you, so to try friends’ phones, share it from its menu or sign in on them. Mix iPhone and Android, bright and dim.' },
    ] },
  ] },
];
