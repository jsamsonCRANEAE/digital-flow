// Prices as [low, likely, high] in dollars. L = from a listing found, E = estimate. Set before the first run.
export const FIXED = {
  epoxy: [40, 60, 90, 'E leveling epoxy'], stock: [25, 40, 60, 'E flat bar, angle, spacers'], screws: [80, 120, 180, 'E all fasteners'], finish: [30, 45, 70, 'E paint, caps, plugs'], feet: [15, 25, 40, 'E four leveling feet'],
  collets: [25, 40, 60, 'E ER20 collets'], cables: [70, 110, 170, 'E cable chain, shielded cable, home sensors'],
};
export const OPTIONS = {
  frame: {
    laser: { name: 'Tube cut and holed by a laser shop', cost: { tube: [260, 380, 560, 'E no published price'], plates: [200, 320, 480, 'E laser cut, about 50 holes tapped at $3'] }, tools: [110, 170, 260] },
    home: { name: 'Tube sawn by the supplier, drilled and tapped at home', cost: { tube: [180, 250, 350, 'L scaled by weight from $25 a foot for 6 x 6 x 1/4 in'], plates: [110, 170, 260, 'E laser cut, tapped at home'] }, tools: [260, 390, 560] },
    column: { name: 'Single 6 in column on a bed, cut and holed by a laser shop', column: true, cost: { tube: [150, 230, 340, 'E 6.5 ft of 6 x 6 x 1/4 in at $25 a foot, plus cutting'], plates: [130, 210, 320, 'E laser cut and tapped, no bridge or back plate'] }, tools: [110, 170, 260] },
    column4: { name: 'Single 4 in column on a bed, cut and holed by a laser shop', column: true, four: true, cost: { tube: [110, 165, 250, 'E by weight, about $16 a foot plus cutting'], plates: [130, 210, 320, 'E laser cut and tapped'] }, tools: [110, 170, 260] },
    columnHome: { name: 'Single 6 in column on a bed, drilled and tapped at home', column: true, cost: { tube: [130, 190, 270, 'L 6.5 ft at about $25 a foot, plus sawing'], plates: [80, 130, 200, 'E laser cut, tapped at home'] }, tools: [260, 390, 560] },
  },
  alu: { thick: { name: '3/4 in moving plates, 1 in table', cost: { alu: [270, 370, 540, 'L plate at $116 to $285 a sheet, E cutting and tapping'] }, joint: 1 }, thin: { name: '1/2 in moving plates, 3/4 in table', cost: { alu: [215, 290, 430, 'L 1/2 in 12 x 24 in plate at $115.32 to $285.05, E table, cutting and tapping'] }, joint: 0.8 } },
  rails: { shop: { name: 'Rails from US shops', cost: { rails: [270, 420, 600, 'L $100 to $258 a set'] } }, direct: { name: 'Rails from marketplace sellers', cost: { rails: [140, 165, 330, 'L $45.99 and $51.99 a set'] } } },
  screws: { shop: { name: 'Ballscrews from US shops', cost: { ballscrews: [135, 250, 450, 'E'] }, backlash: [0.004, 0.01, 0.02] }, direct: { name: 'Ballscrews from marketplace sellers', cost: { ballscrews: [95, 145, 300, 'L $31.26 to $48.40 a set, one at $150'] }, backlash: [0.006, 0.015, 0.03] } },
  motors: { separate: { name: 'Closed-loop kits bought singly', cost: { motors: [330, 386, 520, 'L $72.78 each plus brake motor and supplies'] } }, open: { name: '3-axis basic set, as on the Taig', cost: { motors: [190, 246, 400, 'L $195 set plus $51.13 brake motor'] } }, set: { name: '3-axis closed-loop set with supply', cost: { motors: [256, 310, 430, 'L $256 set plus $51.13 brake motor'] } } },
  spindle: {
    fast15: { name: '1.5 kW 24,000 rpm spindle only', cost: { spindle: [300, 400, 800, 'L $374.88 to $799.99'] }, W: 1500, top: 24000, low: 0.6, amps: 1500, job: 'k15', collet: 0.276 },
    belt: { name: 'ER20 belt spindle, 750 W, 110 V', cost: { spindle: [249, 280, 440, 'L $248.58 with motor'] }, W: 750, top: 6500, low: 2.39, amps: 750, job: 'belt', collet: 0.5 },
    beltFast: { name: 'ER20 belt spindle plus a bolt-on 0.8 kW 24,000 rpm spindle', cost: { spindle: [249, 280, 440, 'L $248.58 with motor'], fast: [180, 235, 350, 'L $106.97 spindle, E drive and pump'] }, W: 750, top: 24000, low: 2.39, amps: 800, job: 'k08', collet: 0.5 },
    beltRouter: { name: 'ER20 belt spindle plus a bolt-on trim router', cost: { spindle: [249, 280, 440, 'L $248.58 with motor'], fast: [139, 159, 228, 'L Makita RT0701C'], mount: [20, 35, 60, 'E clamp for the router'] }, W: 750, top: 30000, low: 2.39, amps: 780, job: 'router', collet: 0.5 },
    beltSmall: { name: 'ER20 belt spindle plus a small 500 W 12,000 rpm spindle', cost: { spindle: [249, 280, 440, 'L $248.58 with motor'], fast: [59, 98, 179, 'L $89 to $111 kits with clamp and speed control'] }, W: 750, top: 12000, low: 2.39, amps: 750, job: 'belt', collet: 0.5 },
    bt30: { name: 'BT30 spindle with quick tool change', cost: { spindle: [440, 455, 560, 'L $440 and $452'], air: [90, 130, 200, 'E small air compressor'] }, W: 750, top: 5000, low: 2.39, amps: 750, job: 'belt', collet: 0.5 },
  },
  board: { linuxcnc: { name: 'LinuxCNC card', cost: { board: [150, 170, 220, 'L $150'] } }, grblhal: { name: 'grblHAL board', cost: { board: [58, 65, 125, 'L $27.99 plus $31.50'] } } },
  panel: { full: { name: 'Full cabinet with safety relay', cost: { panel: [330, 455, 700, 'E'] } }, simple: { name: 'Small box with emergency stop contactor, fuses and filter', cost: { panel: [130, 210, 330, 'E'] } } },
  bridge: { low: { name: '4 in rail plate', rail: 80, cost: {} }, tall: { name: '6 in rail plate on the 4 in bridge', rail: 120, cost: { railplate: [10, 20, 35, 'E'] } } },
  extras: { none: { name: 'Single finishing pass', cost: {} }, care: { name: 'Second finishing pass, bore gauged and re-cut', cost: {}, care: true } },
};
