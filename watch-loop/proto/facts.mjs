export { FW as fw } from '../engineer.mjs';
import { readFileSync } from 'node:fs';
const place = JSON.parse(readFileSync(new URL('../electronics/out/placement.json', import.meta.url), 'utf8')), n = Object.values(place.parts).filter(p => p.height > 0).length;
const done = readFileSync(new URL('../electronics/out/checks.txt', import.meta.url), 'utf8').match(/(\d+ of \d+) pass/)[1];
const row = (a, b) => `<div class="h" style="border-top:1px solid var(--rule);padding-top:9px;margin-bottom:9px"><span>${a}</span><b>${b}</b></div>`;
export const boardText = {
  head: 'The circuit board is drawn and routed',
  body: `${n} parts on one side of a 32 by 38 mm board, all facing the clear back. Every connection is routed on four copper layers and KiCad’s own rule check finds no faults. No board has been made.`,
  caption: 'The board as you would see it with the back off and the cell out, built from the KiCad file. The wide spring in the middle touches the coin cell. The round part is the vibration motor. Drawn in black here, but ordered in green.',
  table: row('Parts for one board', '$37') + row('Four boards, made and assembled', 'about $300') + row('Asleep, by adding typical figures', '2.5 µA') + row('Checks passed', done) + '<p class="key" style="margin-top:14px">Part prices and stock were read from the supplier on December 28, 2026, before post and duty. Two outside engineers reviewed it. The first found a battery spring that missed the cell and a coil too close to the knob sensor. The second found that the factory would have refused the order as written. All of that is fixed here.</p><figure><img src="img/back.jpg" width="1440" height="960" alt="The watch from behind, with the coin cell, motor and circuit board showing through the clear back"><figcaption>The same board in the case, through the clear back. The nylon ring keeps the cell off the steel.</figcaption></figure>',
};
