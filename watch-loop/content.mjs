// Words and judgement calls for the page. Scores follow the venture engine's order:
// speed, cash, your edge, need, reach, 12-month pull, no conflict with work, repeatable, physical, hard to copy, margin
export const IDEAS = [
  ['Rugged e-ink watch: no radio, no charger, sold with its test results', [3, 4, 5, 3, 4, 4, 3, 5, 4, 5, 3], 'Go, by reservation', 'Hardware, firmware and test data together. The hardest one here to copy'],
  ['Same case and window as a kit, for people who build e-ink gadgets', [4, 4, 4, 3, 4, 3, 4, 4, 5, 3, 3], 'Second product', 'Reuses the plates and the seal you will already have proved'],
  ['One-piece milled case', [1, 1, 4, 3, 3, 3, 5, 3, 3, 4, 3], 'Once the mill runs', 'Fewer joints to leak than stacked plate'],
  ['Weathered mechanical watch', [3, 3, 3, 3, 4, 3, 5, 4, 4, 3, 4], 'Fallback', 'Clears about $161 at $395 on paper, but anyone can buy the same movement'],
  ['Sealed case for the Watchy e-ink kit', [4, 4, 4, 3, 3, 1, 5, 3, 5, 3, 1], 'Not now', 'Its metal cases sold for $35 to $45, and two shops have dropped the kit'],
  ['E-ink watch with Bluetooth', [1, 1, 3, 3, 4, 4, 5, 4, 3, 2, 2], 'No', 'Straight into a $225 Pebble, with a $12,000 listing fee first'],
  ['Rugged e-ink panel for field equipment', [2, 3, 5, 3, 2, 3, 2, 4, 4, 5, 4], 'No', 'Too close to your day job'],
];
export const DAYS = [
  ['Day 1', 'Order the display, its adapter and the STM32U083 board. Send the five plate files to the laser cutter. Send your employer the question below.'],
  ['Days 2 and 3', 'Finish six scraps of stainless six ways and photograph them in the same light.'],
  ['Days 4 and 5', 'Get a clock face running on the display. Measure the energy of one quick redraw and one full one.'],
  ['Day 6', 'Show five people who wear watches the scraps and the face. Ask which they would wear, then stay quiet.'],
  ['Day 7', 'Post a photo and that same question in two groups, after reading their selling rules. First public test.', 1],
  ['Days 8 and 9', 'Plates land. Weather them, bond the front, seal the display inside.'],
  ['Day 10', 'Drop it 1 m onto wood: left side, glass, right side. Film every drop, including a bad one.'],
  ['Day 11', 'Leave it under water overnight with dry paper inside. Then chill it until the display stops, and write down the temperature.'],
  ['Day 12', 'Post the drop film. Open ten numbered reservations at $NEED with a small refundable deposit, an honest ship date and the FCC notice.', 1],
  ['Day 13', 'Answer every reply. Ask ten people what would stop them buying.'],
  ['Day 14', 'Count paid reservations and decide.', 1],
];
export const LADDER = [
  ['Watchy, bare e-ink kit', 59, 69], ['Pebble Round 2', 199, 199], ['Pebble Time 2, steel', 225, 225], ['This watch, at the loop pick', 295, 295, 1], ['This watch, at the price it needs', 'need', 'need', 1], ['Full-metal G-Shock, used', 271, 390], ['Full-metal G-Shock, new', 527, 600],
];
export const SOURCES = [
  ['Good Display panel sheet', 'https://evelta.com/content/datasheets/496-GDEY0154D67.pdf'], ['SSD1681 display driver sheet', 'https://cdn.shopify.com/s/files/1/0264/7629/files/SSD1681.pdf'], ['STM32U073 pin data', 'https://github.com/STMicroelectronics/STM32_open_pin_data'], ['Bluetooth fees', 'https://www.bluetooth.com/fee-schedule/'], ['Watchy campaign', 'https://www.crowdsupply.com/sqfmi/watchy'], ['Watchy on water', 'https://github.com/sqfmi/Watchy/issues/95'], ['Watchy metal cases', 'https://shop.sqfmi.com/collections/watchy/case'], ['Watchy at The Pi Hut', 'https://thepihut.com/products/sqfmi-watchy'],
  ['Pebble Time 2 price', 'https://idevice.com/smart-watches/pebble-time-2/roadmap'], ['Pebble Time 2 review', 'https://gizmodo.com/pebble-time-2-review-the-most-joyful-smartwatch-ive-ever-worn-2000804346'], ['Pebble Round 2', 'https://cumbernauld-media.com/pebble-time-2-core-devices-rebble-app-store/'], ['G-Shock new', 'https://watchcompared.com/watch/casio/casio-g-shock-full-metal-gmw-b5000d-1'], ['G-Shock retail', 'https://www.safajewelers.com/products/gmwb5000mb-1'], ['G-Shock used', 'https://www.watchpatrol.net/discover/brands/casio/gmw-b5000-full-metal/'],
  ['Laser-cut stainless', 'https://sendcutsend.com/materials/stainless-steel/'], ['Display price', 'https://robotshop.com/products/154-e-paper-module-200x200'], ['Glass price', 'https://www.esslinger.com/watch-mineral-glass-crystals-curved-rectangular-1-5mm-thickness-for-cutting/'], ['Board cost example', 'https://www.eevblog.com/forum/manufacture/jlc-tarriffs-etc-to-us/'], ['CR2450', 'https://energy.panasonic.com/dam/master/pdf/en/datasheet/lithium/CR2450_Datasheet_EN.pdf'], ['Redraw energy', 'https://www.displaymodule.com/blogs/knowledge/best-display-for-battery-devices-e-paper-pmoled-low-power-lcds'],
  ['Shock-resistant watches', 'https://en.wikipedia.org/wiki/Shock-resistant_watch'], ['Bonding e-paper', 'https://www.ien.eu/article/optical-bonding-of-e-paper-displays/'], ['Stainless cutting force', 'https://www.mmc-carbide.com/in/technical_information/formula/tec_milling_power_formula'], ['Brass cutting force', 'https://iscar.com/Catalogs/publication-2023/english-1/Aluminum_Machining_catalog_2023/flipview-Aluminum_Machining_catalog_2023/files/basic-html/page161.html'], ['Etsy fees', 'https://checkoutpage.com/blog/etsy-fees'],
];
