// Words for the prototype page. Numbers come from the models; see build.mjs.
export const SCOPE = [
  ['Hardware', [
    ['Done, on paper', ['Parts chosen by the loop', 'Schematic, board layout and parts list', 'Case model with the new parts inside']],
    ['First prototype', ['Bench rig on a ready-made board', 'Four of your own boards', 'A working watch in plastic, worn for 30 days', 'The same watch in steel, if you still want it']],
    ['Final product', ['Second board with the faults fixed', 'Battery door and emissions tests passed', 'A sheet with each watch: its own water, drop and battery results']]]],
  ['Software', [
    ['Done, in simulation', ['Clock, six alarms, snooze, timer, messages', 'Clock changes set years ahead', 'Phone link by light, and the page that sends it', 'Safe screens for cold, heat and a flat cell']],
    ['First prototype', ['The same code on the real chip', 'Knob, wrist-lift and motor tuned by hand', 'Battery use logged on the watch']],
    ['Final product', ['A second face, and a day plan sent from the phone', 'Updates through pads under the back', 'Later, if buyers pay for it: a Bluetooth model with live alerts']]]],
  ['Integration', [
    ['Done, on paper', ['One page that fixes every pin, position and limit', 'Twelve requirements, each with its proof', 'A schedule that allows for failed gates']],
    ['First prototype', ['Real display and glass sealed in real steel', 'Knob read through metal, light read through the back', 'Energy per redraw measured, model corrected']],
    ['Final product', ['A test jig that checks a board in minutes', 'Every watch soaked, chilled and logged before posting', 'Safety paperwork and a repair plan']]]],
];
export const LINKS = r => [
  ['Light from a phone screen', 'Time, zone, alarms, messages. Any phone, nothing to install', 'usd:light', 'mo:light', ['First product', 'ok']],
  ['Tap on an NFC tag', 'The same, but iPhones need your app', 'usd:nfc', 'mo:nfc', 'Try on the bench'],
  ['Bluetooth, when asked', 'Time by itself on iPhone. The rest needs an app', 'usd:sync', 'mo:sync', 'Second model'],
  ['Bluetooth, always on', 'Also live calls and messages', 'usd:always', 'mo:always', 'Only if buyers pay for it'],
];
export const RISKS = (lost, worst) => [
  ['The display drinks more than its maker says.', 'At three times the maker’s figure the battery lasts about ' + worst + ' months. Measure one redraw in week one. The answer, if bad, is fewer idle redraws.'],
  ['Half strength does not wake you.', 'I found no trustworthy figure for how strong is enough. Wear the motor for a week before the board is ordered. Full strength is a software change, and costs about ' + lost + ' months of battery.'],
  ['The knob is hard to read through steel.', 'The field is strong enough on paper. A phone’s magnet can swamp it, so the software ignores readings that make no sense. Test through the real plate first.'],
  ['The glass breaks.', 'No maker gives a drop figure. The desk kit has a second display so you can drop one before you promise a watch to anyone.'],
  ['Labs cost more than the watches earn.', 'That is why nothing in the first six stages depends on selling one.'],
  ['The first board is wrong.', 'Most are. Before ordering, print the board on paper at full size and lay the real display, socket and battery springs on it. The plan still allows an even chance of a second try, and pays for a full second run.'],
];
export const SOURCES = [
  ['ST pin data', 'https://github.com/STMicroelectronics/STM32_open_pin_data'], ['ST chip headers', 'https://github.com/STMicroelectronics/cmsis-device-u0'], ['Display sheet', 'https://files.seeedstudio.com/wiki/Other_Display/154-epaper/GDEY0154D67.pdf'], ['Display driver sheet', 'https://cdn.shopify.com/s/files/1/0264/7629/files/SSD1681.pdf'], ['Display timings', 'https://github.com/ZinggJM/GxEPD2'],
  ['Bluetooth fees', 'https://www.bluetooth.com/fee-schedule/'], ['FCC, who is exempt', 'https://www.law.cornell.edu/cfr/text/47/15.103'], ['FCC, taking orders early', 'https://www.law.cornell.edu/cfr/text/47/2.803'], ['Battery rule', 'https://www.law.cornell.edu/cfr/text/16/1263.3'], ['Lab prices', 'https://markready.io/learn/sdoc-vs-certification'],
  ['Bluetooth current', 'https://wiki.st.com/stm32mcu/wiki/Connectivity:STM32WB0_Power_Consumption_Measurement'], ['Light from a screen, 1994', 'https://en.wikipedia.org/wiki/Timex_Datalink'], ['Safari and Bluetooth', 'https://caniuse.com/web-bluetooth'], ['Apple’s app fee', 'https://developer.apple.com/programs/enroll/'],
  ['Ring magnet', 'https://www.first4magnets.com/us/product/n42-neodymium-diametrically-magnetised-ring-magnet-1-4-in-od-x-1-8-in-id-x-1-32-in-thick-19263'], ['Knob sensor board', 'https://www.sparkfun.com/sparkfun-linear-3d-hall-effect-sensor-tmag5273-qwiic.html'], ['Motion sensor board', 'https://www.sparkfun.com/sparkfun-triple-axis-accelerometer-breakout-bma400-qwiic.html'], ['Motor driver board', 'https://www.electronics123.com/shop/ada-2305-adafruit-drv2605l-haptic-motor-controller-stemma-qt-qwiic-11860'], ['Light sensor board', 'https://www.sparkfun.com/sparkfun-ambient-light-sensor-breakout-temt6000.html'], ['Display adapter', 'https://www.buy-lcd.com/products/development-kit-connection-adapter-board-for-eaper-display-demo-kit'], ['Power meter', 'https://www.adafruit.com/product/5048'],
];
