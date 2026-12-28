export { FW as fw } from '../engineer.mjs';
import { readFileSync } from 'node:fs';
const place = JSON.parse(readFileSync(new URL('../electronics/out/placement.json', import.meta.url), 'utf8')), n = Object.values(place.parts).filter(p => p.height > 0).length;
const done = readFileSync(new URL('../electronics/out/checks.txt', import.meta.url), 'utf8').match(/(\d+ of \d+) pass/)[1];
const row = (a, b) => `<div class="h" style="border-top:1px solid var(--rule);padding-top:9px;margin-bottom:9px"><span>${a}</span><b>${b}</b></div>`;
export const boardText = {
  head: 'The circuit board is drawn and routed',
  body: `${n} parts on one side of a 32 by 36 mm board, all facing the clear back. Every connection is routed on four copper layers and KiCad’s own rule check finds no faults. No board has been made.`,
  caption: 'The board as you would see it with the back off and the cell out, built from the KiCad file. The wide spring in the middle touches the coin cell. The round part is the vibration motor.',
  table: row('Parts for one board', '$24') + row('Five boards, made and assembled', 'about $355') + row('Asleep, by adding typical figures', '2.5 µA') + row('Checks passed', done) + '<p class="key" style="margin-top:14px">Both costs are estimates, and 11 of the part prices are guesses. The pads for the ribbon socket, coil, motor and battery springs came from search results. Check them against the makers’ drawings before ordering. An outside review of the first layout found that the battery spring missed the cell and a coil sat too close to the knob sensor. Both are fixed here.</p><figure><img src="img/back.jpg" width="1440" height="960" loading="lazy" alt="The watch from behind, with the coin cell, motor and circuit board showing through the clear back"><figcaption>The same board in the case, through the clear back. The nylon ring keeps the cell off the steel.</figcaption></figure>',
};
