// Stage 1 of the build book: the watch on a desk, from ready-made boards. Prices are listings seen on 2026-12-28.
// Stock and prices checked 2026-12-29. SparkFun, First4Magnets, Adafruit and the display maker's shop were opened. DigiKey turns away automated reading, so its figures are from search results.
const DK = 'Search result, check it', LIVE = 'Seen 2026-12-29';
export const CARTS = [
  ['Good Display shop (buy-lcd.com)', [
    ['despi', 'Display with adapter: pick the option "with Adapter Board"', 1, 10.25, 'https://www.buy-lcd.com/products/154-inch-electronic-paper-display-200x200-partial-refresh-digital-price-tags-sreen-gdey0154d67', 'GDEY0154D67 and DESPI-C02. Ships from China, so order this first', LIVE],
    ['epd', 'A second display: same page, option "EPD Ony"', 1, 4.46, 'https://www.buy-lcd.com/products/154-inch-electronic-paper-display-200x200-partial-refresh-digital-price-tags-sreen-gdey0154d67', 'The shop spells it that way. The glass is 1 mm thick, so have a spare', LIVE],
  ]],
  ['DigiKey', [
    ['nucleo', 'Test computer board, NUCLEO-U083RC', 1, 13.57, 'https://www.digikey.com/en/products/detail/stmicroelectronics/NUCLEO-U083RC/22470458', 'Stands in for the watch chip', DK],
    ['drv', 'Motor driver board, Adafruit 2305', 1, 7.95, 'https://digikey.com/product-detail/en/adafruit-industries-llc/2305/1528-1346-ND/5356831', '', DK],
    ['lra', 'Vibration motor, VG0832013D', 1, 3.62, 'https://www.digikey.com/en/products/detail/vybronics-inc/VG0832013D/9974290', 'The same one the watch uses', DK],
    ['tmag', 'Knob sensor board, SparkFun 23880', 1, 7.50, 'https://www.digikey.com/en/products/detail/sparkfun-electronics/23880/22321102', 'Not the mini one. On backorder at SparkFun itself', DK],
    ['cableA', 'Plug-to-socket cable, Adafruit 4397', 1, .95, 'https://www.digikey.com/en/products/detail/adafruit-industries-llc/4397/10824270', 'From the test board to the first sensor. DigiKey also has SparkFun CAB-17261, which does the same job', DK],
  ]],
  ['SparkFun', [
    ['bma', 'Motion sensor board, SEN-21208', 1, 8.95, 'https://www.sparkfun.com/sparkfun-triple-axis-accelerometer-breakout-bma400-qwiic.html', 'Not the micro one: it lacks a pin you need', LIVE],
    ['temt', 'Light sensor board, BOB-08688', 1, 4.95, 'https://www.sparkfun.com/products/8688', '', LIVE],
    ['cableB', 'Plug-to-plug cable, 50 mm, PRT-17260', 2, 1.50, 'https://www.sparkfun.com/flexible-qwiic-cable-50mm.html', 'Sensor to sensor. The 100 mm one is on backorder', LIVE],
  ]],
  ['First4Magnets', [
    ['mag', 'Ring magnets, 1/4 x 1/8 x 1/32 inch, magnetised across, pack of 10', 1, 4.22, 'https://www.first4magnets.com/us/product/n42-neodymium-diametrically-magnetised-ring-magnet-1-4-in-od-x-1-8-in-id-x-1-32-in-thick-19263', 'It must say diametrically magnetised. An ordinary ring will not work', LIVE],
  ]],
];
// Small things nobody lists and everybody lacks. Prices are guesses. [box, name, how many, price, note]
export const EXTRA = [
  ['jump', 'Jumper wires with a socket at each end, pack of 20 or more', 1, 5, 'You use 13. No breadboard needed'],
  ['pins', 'Pin header, one strip', 1, 2, 'Solder it to any board that comes without pins. Two loose pins also join your meter to a jumper'],
  ['meter', 'Multimeter that averages milliamps', 1, 45, 'Often a button marked MIN MAX AVG. It must show hundredths of a milliamp. Skip it if you own one'],
];
export const HAVE = ['Soldering iron and thin solder', 'USB-C cable that carries data', 'A computer and a phone', 'Tape and a wooden stick or pencil, to hold the magnet'];
// Stage 2, the printed case. [box, name, how many, price, shop, link, price seen?, note]
export const PLASTIC = [
  ['print', 'The case, printed: seven files', 1, 25, 'Your printer, a friend, or a print service', '', false, 'Resin is best, above all for the knob'],
  ['cells', 'CR2450 coin cells', 4, 2.29, 'Any shop', '', false, 'A known brand. Never a rechargeable LIR2450: its voltage is too high'],
  ['m2', 'Small M2 screw set: stainless, pan head, with 4 and 6 mm lengths and nuts', 1, 9, 'Any shop', '', false, 'Six M2 x 6 close the back and one M2 x 4 holds the knob. The steel watch uses the short ones too'],
  ['bits', 'Drill bits 1.2 and 1.6 mm, ordinary ones', 1, 6, 'Any shop', '', false, 'To clean out printed holes by hand'],
  ['bars', 'Spring bars, 22 mm, Island Watch SB-02', 1, 2.95, 'Long Island Watch', '', true, 'A pair'],
  ['strap', 'Strap, 22 mm, perforated tropical style', 1, 19.99, 'reach.dog', '', true, 'Ask for grey. It moves to the steel watch later'],
];
// Every pin below was checked against ST's manual for this board, UM3256 rev 2, table 11.
// what plugs into what. [module, note, [[pad on the module, Arduino name on the test board, connector-pin, colour, why]]]
export const WIRES = [
  ['Display adapter', 'Set its small switch to the 2.2 or 3 ohm side, not 0.47. Lift the latch, slide the ribbon in straight with the picture side of the display facing up, and close the latch.', [
    ['3.3V', '3V3', 'CN7-12', 'red', 'Power'], ['GND', 'GND', 'CN7-8', 'ground', 'Ground'], ['SDI', 'D11', 'CN10-15', 'teal', 'Picture data'], ['SCK', 'D13', 'CN10-11', 'teal', 'Clock'], ['CS', 'A2', 'CN7-32', 'teal', 'Select'], ['D/C', 'D12', 'CN10-13', 'teal', 'Data or command'], ['RES', 'A3', 'CN7-34', 'teal', 'Reset'], ['BUSY', 'none', 'CN10-24', 'teal', 'Says when it is still drawing'],
  ]],
  ['Knob sensor', 'Plug the cable with four loose sockets into this board first. Its four sockets go to the test board.', [
    ['Red wire', '3V3', 'CN7-16', 'red', 'Power'], ['Black wire', 'GND', 'CN7-20', 'ground', 'Ground'], ['Blue wire', 'none', 'CN7-21', 'amber', 'Bus data'], ['Yellow wire', 'D10', 'CN10-17', 'amber', 'Bus clock'],
  ]],
  ['Motion sensor', 'Join it to the knob sensor with a 50 mm cable. Solder two wires to its interrupt holes.', [
    ['Plug-in cable', 'knob sensor', '', 'cable', 'Power and bus'], ['INT1', 'D4', 'CN10-29', 'amber', 'Wrist lift'], ['INT2', 'D3', 'CN10-31', 'amber', 'Movement'],
  ]],
  ['Motor driver', 'Join it to the motion sensor with the other 50 mm cable. Solder the motor’s two leads to its + and − pads, either way round, and tape the motor to something heavy.', [
    ['Plug-in cable', 'motion sensor', '', 'cable', 'Power and bus'],
  ]],
  ['Light sensor', 'Solder three pins or wires to it. Face it up.', [
    ['VCC', 'A1', 'CN7-30', 'red', 'Switched on only while it listens'], ['GND', 'GND', 'CN7-22', 'ground', 'Ground'], ['SIG', 'A0', 'CN7-28', 'teal', 'Brightness'],
  ]],
];
