# Bench wiring for the first prototype

No custom board needed. Every wire uses the same processor pin as the watch, so the same firmware runs on both.

**Boards**

| Board | Part | Price seen 2026-12-28 |
|---|---|---|
| Processor | ST NUCLEO-U083RC. The U083 is the U073 plus an encryption block | $12.97, tme.eu |
| Display | Good Display GDEY0154D67 on a DESPI-C02 adapter. **Set its sense resistor (RESE) switch to the 2.2 to 3 ohm position, not 0.47.** The label differs between versions | adapter price not found |
| Knob sensor | SparkFun SEN-23880, TMAG5273 | $7.50, digikey.com 22321102 |
| Motion sensor | SparkFun SEN-21208, BMA400, standard size (the small one has no INT2) | $10.50, sparkfun.com |
| Motor driver | Adafruit DRV2605L breakout and a VG0832013D motor | $3.62 for the motor; breakout price not looked up |
| Light sensor | SparkFun TEMT6000 breakout | not looked up |

**Wires**

| Watch net | Pin | Nucleo header | Arduino name | Goes to |
|---|---|---|---|---|
| EPD_BUSY | PB1 | CN10-24 | none | DESPI BUSY |
| EPD_RST | PB0 | CN7-34 | A3 | DESPI RES |
| EPD_DC | PA6 | CN10-13 | D12 | DESPI D/C |
| EPD_CS | PA4 | CN7-32 | A2 | DESPI CS |
| EPD_SCK | PA5 | CN10-11 | D13 | DESPI SCK |
| EPD_MOSI | PA7 | CN10-15 | D11 | DESPI SDI |
| EPD_ON | PA8 | CN10-23 | D7 | not connected; the adapter stays powered |
| SCL | PB6 | CN10-17 | D10 | SCL on all three I2C boards |
| SDA | PB7 | CN7-21 | none | SDA on all three I2C boards |
| KNOB_INT | PB4 | CN10-27 | D5 | knob sensor INT |
| MOTION_INT1 | PB5 | CN10-29 | D4 | motion sensor INT1 |
| MOTION_INT2 | PB3 | CN10-31 | D3 | motion sensor INT2 |
| BUZZ_ON | PA15 | CN7-17 | none | not connected; see below |
| LIGHT | PA0 | CN7-28 | A0 | light sensor SIG |
| LIGHT_ON | PA1 | CN7-30 | A1 | light sensor VCC |
| TX, RX | PA2, PA3 | CN10-35, CN10-37 | D1, D0 | nothing: these already reach your computer through the Nucleo's USB |
| 3.3 V | | CN6 | 3V3 | DESPI 3.3V, knob, motion, motor driver VIN |
| Ground | | | GND | every board |

**Watch out for**
- **You do not need a breadboard.** ST's manual for this board (UM3256 rev 2, table 11) gives 3.3 V on CN7-12 and CN7-16, and ground on CN7-8, 19, 20, 22 and CN10-20. The three sensor boards chain with Qwiic cables.
- **Magnet.** The knob checks need a ring magnetised across its diameter. An ordinary one fails.
- **Do not press the blue button.** It disturbs the clock crystal (ST errata 2.1.1).
- **Display supply.** The firmware waits 140 ms after switching the display on, because the watch's own switch is slow. The adapter is always powered, so the wait does nothing here. Keep it: the same firmware then suits both.
- **Do not use the Arduino SCL and SDA pins (D15, D14).** They are PB8 and PB9. The watch uses PB6 and PB7.
- **PA5 also drives the green LED** on the Nucleo. It flickers with the display clock. That is harmless.
- **The motor driver breakout has no off switch wired out.** Its enable pin is tied to its supply, and its bus pull-ups go to that supply too. Keep it powered.
- **Knob sensor address.** SparkFun's guide says 0x35, as in INTERFACE.md. Its Arduino library starts at 0x22. Scan the bus before blaming the wiring.
- **Sleep current cannot be measured here.** The breakouts have LEDs and pull-ups. It needs the real board.

**Where the pins come from**
- Nucleo headers: ST's board files in the Zephyr project, `boards/st/nucleo_u083rc/arduino_r3_connector.dtsi` and `st_morpho_connector.dtsi`. The Arduino names also match ST's Arduino core, `variant_NUCLEO_U083RC.h`. CN7 is Zephyr's left header and CN10 its right one; the pin numbers on the board should say the same.
- Pin functions: ST's `STM32U083RCTx.xml`. SPI1, I2C1, LPUART1 and the analog input are all on the same pins as on the U073.
- LED on PA5 and the USB serial link on PA2 and PA3: ST manual UM3256, seen as a search extract.
- DESPI-C02 pins and switch: Good Display's product page and manual, seen as search extracts.
- Motor driver and light sensor: Adafruit's and SparkFun's own board files on GitHub.
