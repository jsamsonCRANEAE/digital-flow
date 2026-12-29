// What to do, in order. Stage 1 lives in bench.mjs. Later stages are filled in from the engineers' files.
import { CARTS, EXTRA, HAVE, PLASTIC, WIRES } from './bench.mjs';
const SHOPS = [...CARTS, ['Any shop, prices are guesses', EXTRA.map(([a, b, c, d, e]) => [a, b, c, d, '', e])]], total = CARTS.flatMap(c => c[1]).reduce((t, i) => t + i[2] * i[3], 0);
export const LEAD = 'Start on your desk today with ready-made boards. Each stage ends in a test, and you only spend on the next one once it passes.';
export const STAGES = [
  { id: 'desk', name: 'On your desk', title: 'Stage 1. The whole watch, on your desk', lead: `Real display, real sensors, real software, no case and no custom board. About $${Math.round(total)} before post, plus wires and a meter if you own none, and two or three evenings once the parts arrive.`, blocks: [
    { cols: [[{ k: 'h', t: 'Order these' }, { k: 'carts', a: SHOPS.slice(0, 2) }], [{ k: 'carts', a: SHOPS.slice(2) }, { k: 'h', t: 'You also need' }, { k: 'list', a: HAVE }]] },
    { k: 'h', t: 'Wire it up' }, { k: 'p', t: 'Do this with the USB cable out. Every wire goes to the long rows of bare pins on each side of the test board, marked CN7 and CN10. The sensors join each other with plug-in cables, so there are only a few loose wires.' }, { k: 'wires', a: WIRES },
    { k: 'h', t: 'Load the software and run the self-test' }, { k: 'p', t: 'You need the file <b>watch_bench.bin</b>, in folder 1 of the build pack. It has passed every test on a pretend chip and has never run on a real one, so if something fails, the file may be wrong and not your wiring.' },
    { k: 'steps', a: [
      ['load', 'Load the software', 'Plug the test board into your computer. A drive called NOD_U083RC appears. Drag watch_bench.bin onto it.', 'the drive vanishes and comes back without the file. That is normal.', 'a file called FAIL.TXT appears. Press the black button and drag it again straight away.'],
      ['term', 'Open a terminal', 'In Chrome or Edge on a computer, open <a href="https://googlechromelabs.github.io/serial-terminal/">this serial terminal</a>. Set the speed to 115200, leave the rest alone, press Connect and pick the entry with STLink in its name.', 'nothing yet.'],
      ['hello', 'Press the black button', 'Leave the blue one alone: it disturbs the clock crystal.', 'a line starting &ldquo;Watch Loop, bench image&rdquo;, then the watch face on the display.'],
      ['test', 'Run the self-test', 'First tape the magnet flat, about 6 mm above the chip on the knob sensor board: a pencil is about that thick. Then press the black button and type <b>t</b> within 5 seconds, then <b>1</b>. Do what each line asks. It takes about 2 minutes.', '22 checks, each saying PASS or FAIL.'],
      ['send', 'Copy the whole text and send it to me', 'Do this even if everything passed. The numbers in it tune the real watch.'],
      ['wear', 'Use it for an evening', 'Set an alarm with the magnet as the knob. On the watch turn to PHONE and press, then open <a href="https://claude.ai/artifact/C5A9LMsoyr3XYrG1B4Vraw">the phone page</a> on your phone and hold its square 1 or 2 cm over the light sensor.', 'the alarm buzzes on time.'],
    ] },
    { k: 'h', t: 'If a check fails' }, { k: 'table', head: ['It says', 'Check this first'], rows: [
      ['crystal', 'It did not start. Press the black button and run it again'], ['supply', 'A weak USB port, or a short'], ['bus wires', 'Power to the sensor boards, or the blue or yellow wire is loose'], ['bus', 'One part missing: its cable. All missing: blue and yellow are swapped'], ['motion wires', 'INT1 or INT2'], ['magnet', 'Bring it closer until it shows about 4 mT. It must be magnetised across'], ['knob turn, knob press', 'Turn the magnet above the sensor like a knob, then move it a little closer for a moment'], ['motor', 'The two leads you soldered. If you felt three buzzes, ignore this'], ['light sensor', 'Its signal or power wire, or it was not covered when asked'], ['light message', 'The phone was too far away or too dim. Skip it with any key'], ['display: never got busy', 'One of the six picture wires, or the ribbon is not fully in'], ['display: stayed busy', 'The adapter&rsquo;s switch: not at 0.47. Or the ribbon is crooked'], ['sleep', 'Unplug USB, plug it in again, and run it once more'],
    ] },
    { k: 'h', t: 'Write down what you measure' }, { k: 'p', t: 'These four numbers decide whether to order the circuit board.' },
    { k: 'read', battery: true, a: [
      { id: 'quick', name: 'Energy of one quick redraw', unit: 'mJ', max: 9, how: 'Pull the red wire off the display adapter, push a loose header pin into its socket, and put your multimeter between that pin and the adapter’s 3.3V pin. Set it to milliamps and averaging. In the self-test menu type 6 and note the resting current. Press a key and type 5: it redraws every 3 seconds. Take the average current minus the resting one, in milliamps, and multiply by 9.9.' },
      { id: 'field', name: 'Knob magnet at 6 mm', unit: 'mT', min: 2.5, max: 7, how: 'The self-test shows it live. Hold the ring flat, 6 mm above the sensor chip. Then repeat with a scrap of stainless and glass in between.' },
      { id: 'press', name: 'Extra field when pressed', unit: '%', min: 7, how: 'Move the magnet 0.3 mm closer. A sheet of card is about that thick.' },
      { id: 'phones', name: 'Phones that set the time by light', unit: 'of 6', min: 5, how: 'Use <a href="https://claude.ai/artifact/C5A9LMsoyr3XYrG1B4Vraw">the phone page</a>. It is private to you, so to try friends’ phones, share it from its menu or sign in on them. Mix iPhone and Android, bright and dim.' },
    ] },
  ] },
  { id: 'plastic', name: 'Plastic case', title: 'Stage 2. The case, in plastic', lead: `Print the whole case before you buy any steel. About $${Math.round(PLASTIC.reduce((t, i) => t + i[2] * i[3], 0))} with a strap and screws, and it finds the same mistakes.`, blocks: [
    { cols: [[{ k: 'h', t: 'Get these' }, { k: 'carts', a: [['Prices are partly guesses', PLASTIC.map(([a, b, c, d, , , , h]) => ['pl-' + a, b, c, d, '', h])]] }], [{ k: 'h', t: 'You also need' }, { k: 'list', a: ['The display, motor, magnet and knob sensor from stage 1', 'A flat piece of clear film from any packaging', 'Super glue and tape', 'Card 0.8 mm thick, or a cereal box doubled up', 'Thin soft foam, 0.5 mm, or four sheets of paper'] }]] },
    { k: 'h', t: 'Print' }, { k: 'steps', a: [
      ['pl-print', 'Print the seven files in folder 2', 'The body prints face down, with <b>supports on, from the bed only</b>: the four lugs hang in the air. Print the knob and sleeve in resin if you can, because the knob’s skirt is thinner than one line of a 0.4 mm nozzle. Resin at 0.05 mm layers, PETG at 0.12.', 'a body 44 by 62 mm.'],
      ['pl-clean', 'Clean out the holes', 'Turn a 1.6 bit by hand in the six body holes and the knob hole, and a 1.2 bit in the lugs. The holes in the back are wider on purpose.', 'an M2 screw cuts its own thread in the body and drops straight through the back.'],
      ['pl-film', 'Make the window', 'Cut clear film to 32 by 37 mm and glue it over the front of the window frame. Cut the film away over the small hole at the lower right, so the knob screw has room. Drop the frame in from behind, film first. Now glue the panel and the porthole ring to the film.', 'both sit level, with the alarm slot at the lower left.'],
    ] },
    { k: 'h', t: 'Fit the real parts' }, { k: 'steps', a: [
      ['pl-display', 'Slide the display in from behind', 'The picture should sit level in the opening, with an even pale border.', 'about 0.6 mm of air at each side.', 'the glass touches the wall anywhere. Do not force it: measure the display and tell me.'],
      ['pl-ribbon', 'Fold the ribbon round a card board', 'Print sheet 1 of the board check at 100%, glue the small drawing to 0.8 mm card and cut it out, ribbon notch included. Lay it on the display with the foam between, and fold the ribbon over as sheet 17 shows.', 'the ribbon passes the socket’s mouth and reaches at least 1.3 mm in, with a little left to hang in a loop.', 'it does not reach, or has to be pulled. The socket must move before you order boards.'],
      ['pl-cell', 'Drop in a coin cell and the motor, and close it', 'Six M2 x 6 screws. Stop when the back touches: plastic threads strip easily.', 'the back lies flat with nothing pressing on it.'],
      ['pl-knob', 'Fit the knob', 'Magnet in the knob with a dot of glue, then sleeve, knob and an M2 x 4 screw. A ring of soft foam under the knob gives it a press. Hold the sensor board behind the display and watch the self-test count clicks.', '24 clicks a turn, and it sinks about 0.3 mm when pressed.'],
      ['pl-wear', 'Wear it for a day, weighted', 'Pack it with coins or steel washers and tape more to the outside, about 90 g in all, because the steel one weighs about 110 g without its strap. It is 14.7 mm thick, 18 at the knob and 62 across the lugs, and the lugs do not curve down. Under a cuff, on a bike, at a desk.', '', 'it is too big for you. Changing plastic is cheap, and changing steel is not.'],
    ] },
  ] },
  { id: 'board', name: 'Your own board', title: 'Stage 3. Your own board, and a working watch', lead: 'Four boards, made and mostly assembled by a factory, about $300 before post and duty. One goes into the plastic case, and you wear it for 30 days.', blocks: [
    { k: 'note', t: '<p><b>Why paper first.</b> The ribbon has 1.5 mm to spare and nobody has folded a real one yet. A sheet of paper finds that out for nothing. A wrong board costs about $300 and three weeks.</p>' },
    { k: 'h', t: 'Before you order' }, { k: 'steps', a: [
      ['bo-desk', 'Finish stages 1 and 2', 'Every self-test passed, and the plastic case fits.', '', 'any test still fails. The board copies the same circuit, faults included.'],
      ['bo-paper', 'Print the check sheets at 100%', 'They are in <code>print_check.pdf</code>, folder 3, five pages. Measure the printed ruler.', '50 mm both ways.', 'the ruler is off. Turn off "fit to page".'],
      ['bo-lay', 'Lay the real parts on them', 'Display and ribbon on sheet 3. Cell and motor on sheet 1.', 'ribbon end 14.0 to 14.6 mm from the glass, contact 1 on the left.', 'any of the five notes on sheet 3 differs. Send me a photo with the ruler in view.'],
      ['bo-stock', 'Look at the stock', 'On 28 December 2026 only 16 of the processor (C22459164) and 220 of the motion sensor (C437655) were left.', '', 'either is gone. Tell me before you order anything else.'],
    ] },
    { k: 'h', t: 'Order at JLCPCB' }, { k: 'p', t: 'You order five panels and have two of them fitted with parts. Each panel holds two boards, so you get four working ones. Two is the fewest they fit. The full list of settings is in <b>FABRICATION.md</b>.' }, { k: 'table', head: ['They ask', 'You choose'], rows: [
      ['Gerber file', '<code>gerbers.zip</code>'], ['Size', '87 x 72 mm, that is the panel'], ['Layers', '4'], ['Quantity', '5'], ['Delivery format', 'Panel by Customer, 2 columns, 1 row'], ['Thickness', '0.8 mm'], ['Surface finish', 'ENIG'], ['Assembly', 'On, Standard, bottom side, quantity 2'], ['BOM', '<code>bom_jlc.csv</code>'], ['CPL', '<code>cpl_jlc.csv</code>'], ['Confirm parts placement', 'Yes, and not automatically'],
    ] },
    { k: 'steps', a: [
      ['bo-hand', 'Buy the rest', 'Four VG0832013D motors and four Keystone 110 springs. The programmer STLINK-V3MINIE, because the board from stage 1 can only program itself. A microamp meter if you own none. Two AA cells in a holder with 100 ohm, 10 ohm and 1000 ohm resistors, or a bench supply with a current limit. And a sheet of very soft foam, 0.8 mm, about $20, for the pads.'],
      ['bo-pay', 'Read the total before you pay', 'I expect about $280 plus post and duty. I could not read their quote page.', '', 'it is over $400. Ask me first.'],
      ['bo-turn', 'Check which way each part faces', 'They e-mail you a placement file after you order. Hold sheet 4 next to it and check both boards. The picture on the order page does not count.', 'every red corner in the same place.', 'one is turned. Answer "No, modification needed" and say which.'],
    ] },
    { k: 'h', t: 'When they arrive' }, { k: 'p', t: 'This is the short form. <b>bringup.md</b> in folder 3 has all 16 steps with a limit for each. Do one board to the end before you start the next.' }, { k: 'steps', a: [
      ['bo-cut', 'Cut the boards out', 'Flush cutters, one tab at a time. File any stub along the edge.', '', 'you are about to snap or bend it. That cracks the small parts.'],
      ['bo-look', 'Look, then measure with no power', 'Magnifier first. Then ohms between pads 1 and 2.', 'it climbs above 10,000 ohms within five seconds.', 'under 1,000 ohms. That is a short. Do not power it.'],
      ['bo-power', 'First power', '3 volts with a 20 mA limit, or two AA cells through the 100 ohm resistor. Plus to pad 1, minus to pad 2.', 'under 5 mA, or under half a volt across the resistor.', 'it hits the limit or anything gets warm.'],
      ['bo-load', 'Load the watch software', 'Solder thin wires from the programmer as bringup.md shows. Free program: STM32CubeProgrammer. File: <code>watch_board.bin</code>. Then power off for ten seconds.', '&ldquo;File download complete&rdquo;.'],
      ['bo-test', 'Run the self-test', 'With AA cells, change to the 10 ohm resistor now. Hold the <b>t</b> key while you switch the board on, then type <b>1</b>.', 'everything passes but the motor and the display, which are not fitted yet.', 'nothing appears. The two text wires, pads 6 and 7, are swapped.'],
      ['bo-sleep', 'Measure it asleep', 'Take every programmer wire off. Wait two minutes.'],
      ['bo-empty', 'Empty the display supply, every time', 'Before you plug the display in or out: power off, then hold the 1000 ohm resistor from pad 12 to pad 2 for five seconds.', 'under 0.1 V between them.', 'you skipped this. That supply stays charged for minutes and can kill the display.'],
      ['bo-rest', 'Add the spring, motor and display', 'Solder the spring and the motor, repeat the ohms check, empty the supply, then plug in the display.', 'the watch face.'],
    ] },
    { k: 'read', a: [
      { id: 'bsleep', name: 'Current asleep', unit: 'µA', max: 7, how: 'Microamp meter in the plus wire. About 5 expected.' },
      { id: 'bpeak', name: 'Highest current while drawing', unit: 'mA', max: 15, how: 'Only if you have a scope: across the 10 ohm resistor, 0.15 V is 15 mA. Otherwise leave it empty.' },
    ] },
    { k: 'h', t: 'Now wear it, in plastic' }, { k: 'p', t: 'Your board, display and coin cell go into the plastic case. That is a complete working watch for a fraction of the price of the steel one.' },
    { k: 'note', t: '<p><b>Keep it away from children.</b> The plastic back has ordinary screws that can fall out, and a swallowed coin cell can kill within hours. If you ever suspect it, get emergency help at once. The plastic watch is not waterproof either.</p>' },
    { k: 'steps', a: [
      ['we-print', 'Print the cell ring and the motor spacers', 'They are in folder 2, with sheet 13 to show where they go. Cut the foam pads from sheet 13 too.'],
      ['we-board', 'Board in, then the ribbon last', 'Follow sheet 17. Empty the display supply first, as above.', 'the watch face, powered from the bench.'],
      ['we-wires', 'Take every wire off', 'Disconnect the supply, unsolder all wires, and wick pads 1 to 7 flat.', '', 'a supply is still connected. It would charge the coin cell, and a lithium coin cell must never be charged: it can burst.'],
      ['we-close', 'Cell in, back on', 'Press putty on the motor and close the back once to find the right spacer. Then cell ring, cell with + towards you, two layers of soft foam on the back, six M2 x 6 screws.', 'it does not restart when you tap it.'],
      ['we-light', 'Cover the small hole in the back with clear tape', 'The phone sets the watch by light, and a printed back is not clear. Hold the phone page over that hole.', 'the right time and your alarm.'],
      ['we-wear', 'Wear it for 30 days', 'Use its alarm every morning, with a second alarm as backup for the first week. Write down every wrong time and every missed buzz.', 'none of either.'],
    ] },
    { k: 'h', t: 'After 30 days' }, { k: 'read', a: [
      { id: 'missed', name: 'Missed alarms', unit: 'count', max: 0, how: 'One is too many.' }, { id: 'wrong', name: 'Wrong times seen', unit: 'count', max: 0, how: 'Look at your phone whenever you doubt it.' }, { id: 'drift', name: 'Seconds gained or lost in 30 days', unit: 'seconds', min: -10, max: 10, how: 'After it has been set by phone twice, a week or more apart, it learns its own error.' },
    ] },
    { k: 'h', t: 'Steel, or not?' }, { k: 'table', head: ['Ask', 'Steel makes sense if'], rows: [
      ['Did you reach for it?', 'You wore it on most days without telling yourself to'], ['Did it do its job?', 'No missed alarm, no wrong time'], ['Did strangers want it?', 'Five people you do not know asked where to buy one. &ldquo;Nice watch&rdquo; does not count'],
    ] },
    { k: 'p', t: 'The first two are enough to build a steel one for yourself. The third is the start of a business. US rules let you build up to five for your own use with no radio test, as long as none is offered for sale: <a href="https://www.law.cornell.edu/cfr/text/47/15.23">47 CFR 15.23</a>.' },
  ] },
  { id: 'steel', name: 'Steel case', title: 'Stage 4. The steel case, empty', lead: 'Only if you still want to wear it after 30 days. About 27 hours of work over two or three weeks, with long waits for glue and paint. You seal it with nothing inside first, because a first try will probably leak.', blocks: [
    { k: 'note', t: '<p><b>What it costs.</b> One watch uses about $125 of case parts, but glue, paint, screws and O-rings come in packs. Expect about $570 the first time and up to $470 of tools if you own none. Later watches need far less.</p>' },
    { cols: [[{ k: 'h', t: 'Cut parts' }, { k: 'csv', src: 'order' }], [{ k: 'h', t: 'Everything else' }, { k: 'csv', src: 'parts' }]] },
    { k: 'h', t: 'Tools' }, { k: 'csv', src: 'tools' },
    { k: 'h', t: 'Build it' }, { k: 'p', t: 'This is the short form. The full guide, <b>ASSEMBLY.md</b>, and 17 drawings are in the build pack. Read the whole guide once before you start.' },
    { k: 'steps', a: [
      ['st-practise', 'Practise on scrap', 'Drill and tap M2 in stainless until three in a row are clean. Glue two scraps and try to break them. Round an edge. Paint a scrap with all three cans and scratch it a week later.'],
      ['st-check', 'Measure every plate and flatten the faces', 'Write down each thickness. Rub each face on 220 grit taped to glass, and take the back of the lug plate to 600.', 'an even colour all over.'],
      ['st-holes', 'Drill and tap the lug plate', 'The riskiest step, so you ordered two plates. Six screw holes through the drill guide, then the strap-bar holes. Cobalt bits, plenty of oil, before any gluing.', 'an M2 screw turns in by finger in all six.', 'the tap squeaks. Stop and back it out: a broken tap in stainless rarely comes out.'],
      ['st-glue', 'Plug the holes, then glue the four plates', 'Turn a greased set screw into all seven screw holes first, its end packed with wax, or glue will fill them and the back will never close. Roughen, wipe with acetone until the wipe stays white, gloves on. Stack on the printed plug and clamp for 24 hours.', 'no light through any joint against a lamp.', 'you see light. Pull it apart now.'],
      ['st-frames', 'Glue the two seal frames', 'Mask the groove floor: it stays polished. Keep 1.3 mm between the frames all round, with no glue in the groove. Then sand both together, checking with a micrometer at eight marked spots.', '0.74 mm above the steel, between 0.70 and 0.78 all the way round. That height is your seal.'],
      ['st-edge', 'Round the front edge', 'Two to three hours with a file on the printed ramp, then cloth strip. Check with the printed gauge at 12 places.'],
      ['st-back', 'Make the clear back', 'Drill through the guide, slowly. Turn each captive screw through until it hangs loose on its thin neck.', 'six screws that cannot fall out.'],
      ['st-paint', 'Paint', 'One-part primer, colour, marks, matt clear. Wait two days between colour and clear, or it can wrinkle. It will wear at the edges, which suits this watch. For a harder finish have a car body shop spray it, cold cure only: heat softens the glue. Leave it a week.', '', 'you have no paint mask. Outdoors, mask with organic vapour and P95 filters, goggles, gloves. Never spray two-part paint at home: its hardener gets past an ordinary mask.'],
      ['st-window', 'Fit the window', 'Use the acrylic one for your first watch. Amber tape and pale border go on the back of it. Clean acrylic with soapy water only: alcohol can craze it. Glue it in from behind, one unbroken line.'],
      ['st-inserts', 'Glue on the panel and the porthole', 'Wax the printed jig so it does not stick. It holds both in place while you set them, then lift it out. Less glue than you think.'],
      ['st-knob', 'Fit the knob', 'Brass sleeve 1.88 mm long, foam ring, magnet, screw with a little threadlocker.', 'it turns, sinks when pressed, and comes back.'],
      ['st-leak1', 'Leak test, warm water', 'Coffee filter with washable marker inside. Clean groove, thin grease on the O-ring, screws in a star pattern, two turns at a time, both closing and opening. Ten minutes in a bowl of hand-hot water.', 'an even dark band of O-ring through the clear back, and no bubbles.', 'a row of bubbles. It shows you the exact place.'],
      ['st-leak2', 'Leak test, overnight', 'A night under 30 cm of water. Dry the outside before you open it.', 'dry paper, no run ink.'],
      ['st-leak3', 'Leak test, 3 bar', 'In a dry pressure tester, still empty.', 'dry again. Only now may the electronics go in.', 'you are tempted to go higher. The glass is near its limit at 3 bar.'],
    ] },
  ] },
  { id: 'watch', name: 'Finished watch', title: 'Stage 5. Your watch', lead: 'Move the board and display you have worn for a month into the tested case.', blocks: [
    { k: 'steps', a: [
      ['fw-display', 'Display in', 'Blow out the dust, thin tape on the painted border only, lower it from behind on two strips of card.'],
      ['fw-out', 'Take the watch out of the plastic case', 'Cell out first, always. Then empty the display supply, open the lever and slide the ribbon out.', '', 'you have opened that lever 20 times. That is all it is rated for.'],
      ['fw-board', 'Board in, then the ribbon last', 'Follow sheet 17. Empty the display supply once more. Foam, then the board parts up, with the ribbon coming up through the notch. Fold it over, slide it into the socket until the pen line meets the edge, and roll the lever down with a toothpick.', 'a loose loop of ribbon. Power it from the bench and check the picture before you go on.', 'you are tempted to plug it in first and swing the board down. There is almost no slack that way, and a tug tears it.'],
      ['fw-spacer', 'Choose the motor spacer', 'Press a ball of putty on the motor, close the back, open it and measure. Fit the printed spacer that is 0.35 mm less.'],
      ['fw-wires', 'Take every wire off', 'Disconnect the supply, unsolder all wires, and wick pads 1 to 7 flat.', 'bare, flat pads. Pad 7 lies right under the cell.', 'a supply is still connected. It would charge the coin cell, and a lithium coin cell must never be charged: it can burst.'],
      ['fw-cell', 'Cell in', 'Nylon ring first, open side to the spring. The + side faces you.', '3 V on test pads 1 and 2 with the back off.', 'it restarts when you tap it. The cell is not held firmly.'],
      ['fw-close', 'Close it', 'New O-ring, thin grease, look for hairs with a loupe, star pattern. Repeat both water tests.'],
      ['fw-drop', 'Before you promise one to anyone, drop one', 'One metre onto a wooden floor, on its face, its edge and its back, with the spare display inside. No maker gives a drop figure for this glass.', 'it still draws a clean face.'],
      ['fw-wear', 'Wear it for a week before you trust it near water', 'Look through the clear back every evening.', 'no mist and no drops inside.'],
    ] },
  ] },
];
