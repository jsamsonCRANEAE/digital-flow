# What hardware, firmware and case agree on

One page. If a line here changes, the board, the firmware and the CAD all change with it.

## Chip and pins

STM32U073KCU6 (UFQFPN32, 256 KB flash, 40 KB RAM). The STM32U083KCU6 fits the same pads and is the stand-in when the first is out of stock. Pin numbers come from ST's own `STM32_open_pin_data`. The STM32U031K8 has the same pin-out.

| Pin | Port | Net | Use |
|---|---|---|---|
| 2, 3 | PC14, PC15 | LSE_IN, LSE_OUT | 32.768 kHz crystal |
| 4 | PF2 | NRST | Reset pad |
| 6 | PA0 | LIGHT | Light sensor, analog in |
| 7 | PA1 | LIGHT_ON | Powers the light sensor |
| 8 | PA2 | TX | Serial out: test pads, room for a radio later |
| 9 | PA3 | RX | Serial in: same |
| 10 | PA4 | EPD_CS | Display select |
| 11 | PA5 | EPD_SCK | Display clock, SPI1 |
| 12 | PA6 | EPD_DC | Display data or command |
| 13 | PA7 | EPD_MOSI | Display data, SPI1 |
| 14 | PB0 | EPD_RST | Display reset |
| 15 | PB1 | EPD_BUSY | Display busy, high while working |
| 18 | PA8 | EPD_ON | Display supply switch, high = on |
| 19 | PA9 | PIEZO | Pads only: sounder, first version not fitted |
| 20 | PA10 | SPARE1 | Test pad |
| 21 | PA11 | RADIO_ON | Pad for a later radio |
| 22 | PA12 | RADIO_IRQ | Pad for a later radio |
| 23, 24 | PA13, PA14 | SWDIO, SWCLK | Programming pads |
| 25 | PA15 | BUZZ_ON | Motor driver supply switch, high = on |
| 26 | PB3 | MOTION_INT2 | Motion sensor, second interrupt |
| 27 | PB4 | KNOB_INT | Knob sensor interrupt. Needs the chip's own pull-up. Not used yet: the firmware polls |
| 28 | PB5 | MOTION_INT1 | Motion sensor, first interrupt |
| 29, 30 | PB6, PB7 | SCL, SDA | I2C1: motion, knob, motor driver |
| 31 | PF3 | BOOT0 | Pulled low |

## Parts the firmware talks to

| Part | Job | Bus address, 7 bit |
|---|---|---|
| Good Display GDEY0154D67, SSD1681 driver | Display, 200 x 200 | SPI1, up to 20 MHz writing |
| TI TMAG5273A1 | Knob turn and press | 0x35 |
| Bosch BMA400 | Wrist lift, taps, stillness | 0x14 |
| TI DRV2605L | Vibration motor, Vybronics VG0832013D | 0x5A, only while BUZZ_ON is high |
| Vishay TEMT6000X01 | Phone link by light, through the clear back | analog |

The I2C pull-ups go to a supply that stays on. The motor driver must not drag the bus down while its power is off.

## Shape, millimetres. x right and y towards 12 o'clock, seen from the front

- Pocket in the steel: 33.0 x 38.5, corners r 0.5, centred on 0, 0. The 6 o'clock wall of both body plates steps back 0.3 over the middle 15.4, so the ribbon does not rub. Every part goes on the board's underside, facing the clear back.
- Board: 32 x 37.65 x 0.8, with a notch at the bottom for the ribbon. The corners are in `out/placement.json`, `board.corners`.
- Knob axis: x = 12.6, y = -17.6. The sensor's centre must be within 1.5 mm of it.
- Display ribbon: 12.5 wide, centred on x = 0, 14.3 long (maker's drawing, page 7), wraps the bottom edge, hangs in a loop up to 2.2 below the board and ends in a 24-pin socket at y = -8.85. The path is in `ribbon.path_y_height`. No parts under it. Lay a real one on `order/print_check.pdf`, sheet 3, before ordering boards.
- Height under the board: 6.34, with 0.5 foam behind the display.
- Cell: CR2450, 24.5 across, 5.0 thick, centred on 0.65, 6.3. The smallest allowed for is 24.2 across and 4.6 thick; that figure is not confirmed from a maker's sheet. It drops in from the back and leaves the same way. A soft pad on the back, 0.61 when squeezed, pushes it onto the flat - spring. A side spring 38 degrees below 3 o'clock touches the rim for +. A nylon ring keeps the can, which is +, off the steel.
- The light sensor must not be hidden by the cell.
- No coil or other iron within 9 mm of the knob sensor.
- The motor sits on the board. A hard spacer with a rubber face presses it to the back, so the wrist feels it and the foam does not soak it up.
- Which way the sensors face, seen from the front. Knob sensor: X to 3 o'clock, Y to 12, Z to the display. Motion sensor: X to 9 o'clock, Y to 12, Z to the back. From the makers' own figures. On the bench, an axis pointing at the sky should read +1 g.
- `out/placement.json` holds every part's position. The case model reads it.

## Windows over the display

Steel sits on the glass over part of the picture, so the software must keep out of its way. Display dots, 0 to 199, from the top left. One dot is 0.135 mm.

| Window | Where | Shows |
|---|---|---|
| Porthole | Ring centred on 157, 46. Opening 8.3 mm, ring 11.0 mm across, so dots 31 to 41 from the centre are hidden | The moon, and a dot for each hour |
| Amber slot | Panel covers everything left of dot 50 and below dot 106. The slot through it is 32 dots wide, centred on x = 23.5, from y = 118 to 190 | The next alarm |
| Open area | The rest | The month at the top left; the time and all menus from x = 52, y = 104 |

The test `windows_stay_clear` in `firmware/test/test.c` fails if any screen draws under the steel. The sizes are in `cad/watch.py` (`port_`, `pan_`, `slot_`).

## Limits

- Nothing pulls more than 15 mA from the cell. The capacitors on the display supply (200 uF) carry the start-up peak. They take up to 132 ms to fill, so wait 140 ms before talking to the display.
- The motor at full strength would pull about 44 mA. The firmware holds it near 0.6 V.
- Everything asleep: 7 uA or less, with the motion sensor on.
