// What to do, in order. Stage 1 lives in bench.mjs. Later stages are filled in from the engineers' files.
import { CARTS, HAVE, METER, WIRES } from './bench.mjs';
const total = CARTS.flatMap(c => c[1]).reduce((t, i) => t + i[2] * i[3], 0);
export const LEAD = 'Start on your desk today with ready-made boards. Each stage ends in a test, and you only spend on the next one once it passes.';
export const STAGES = [
  { id: 'desk', name: 'On your desk', title: 'Stage 1. The whole watch, on your desk', lead: `Real display, real sensors, real software, no case and no custom board. About $${Math.round(total)} before post, and two or three evenings once the parts arrive.`, blocks: [
    { cols: [[{ k: 'h', t: 'Order these' }, { k: 'carts', a: CARTS.slice(0, 2) }], [{ k: 'carts', a: CARTS.slice(2) }, { k: 'h', t: 'You also need' }, { k: 'list', a: HAVE }, { k: 'p', t: METER }]] },
    { k: 'h', t: 'Wire it up' }, { k: 'p', t: 'Do this with the USB cable out. Every wire goes to the long rows of bare pins on each side of the test board, marked CN7 and CN10. The sensors join each other with plug-in cables, so there are only a few loose wires.' }, { k: 'wires', a: WIRES },
    { k: 'h', t: 'Load the software and run the self-test' }, { k: 'note', wait: true, t: '<p><b>The software files are being finished.</b> The steps appear here as soon as they pass their tests.</p>' },
    { k: 'h', t: 'Write down what you measure' }, { k: 'p', t: 'These five numbers decide whether to order the circuit board.' },
    { k: 'read', battery: true, a: [
      { id: 'quick', name: 'Energy of one quick redraw', unit: 'mJ', max: 9, how: 'In the meter’s window, drag across one redraw and read the charge in millicoulombs. Multiply by 3.3.' },
      { id: 'full', name: 'Energy of one full redraw', unit: 'mJ', max: 28, how: 'The one that flashes. Same sum.' },
      { id: 'field', name: 'Knob magnet at 6 mm', unit: 'mT', min: 2.5, max: 7, how: 'Hold the ring flat, 6 mm above the sensor chip. Then repeat with a scrap of stainless and glass in between.' },
      { id: 'press', name: 'Extra field when pressed', unit: '%', min: 7, how: 'Move the magnet 0.3 mm closer. A sheet of card is about that thick.' },
      { id: 'phones', name: 'Phones that set the time by light', unit: 'of 6', min: 5, how: 'Try six different phones, iPhone and Android, bright and dim.' },
    ] },
  ] },
];
