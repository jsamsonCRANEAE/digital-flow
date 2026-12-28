# Hardware layer for the STM32U073KC

**None of this has ever run on hardware.** It has run on a PC against pretend parts, and the finished image has run on a pretend chip. Both were written from the same documents as the code, so a wrong document or a misreading would not show.

| File | What it does |
|---|---|
| `chip.c` | The only file that touches chip registers: clock, sleep, SPI, I2C, ADC, flash, watchdog |
| `main.c` | The loop: sleeps, wakes, tells the core one event at a time |
| `epd.c` `knob.c` `motion.c` `motor.c` | Display, knob sensor, motion sensor, vibration motor |
| `nv.c` | Settings in the last two flash pages |
| `bus.h` | What the drivers may ask of the chip. The tests answer the same calls |

## Build

You need `arm-none-eabi-gcc`, Python 3 and two public repositories, outside this one. They are not copied here.

    git clone https://github.com/STMicroelectronics/cmsis-device-u0      (used: 5fca202)
    git clone https://github.com/ARM-software/CMSIS_6
    make fw ST=<path>/cmsis-device-u0 CMSIS=<path>/CMSIS_6/CMSIS/Core/Include

This writes `build/fw/watch.elf` and `watch.bin`, and prints flash, RAM and the deepest stack.

- `make port-test` runs the drivers and the loop on the PC, about 10 seconds. `ONLY=phone` runs one test.
- `make fw-test` runs the real image on the pretend chip and prints how long it is awake.
- `make fw DEBUG=1` keeps the debugger connected during sleep. It uses far more current.

## Flash

The watch is almost always in Stop 2, where a debugger cannot connect. Connect under reset, with the NRST pad wired:

    STM32_Programmer_CLI -c port=SWD mode=UR -w build/fw/watch.bin 0x08000000 -v -rst

The first start sets the brown-out level to about 2.0 V in the option bytes and resets once. That is normal. It needs at least 2.7 V.

## Bring-up, in this order

Use a bench supply at 3.0 V limited to 30 mA, not the cell. The Nucleo wiring in `electronics/bench.md` works for steps 2 and 4 to 9. It cannot show sleep current or supply switching.

| # | Step | What you should see |
|---|---|---|
| 1 | Power on, no display | No short. Under 7 uA two minutes later, with one short blip a minute. More than 10 uA: suspect a floating pin or a part left on |
| 2 | Crystal | The blips stay 60 s apart against a phone clock. If not, the crystal did not start and the chip fell back to its own oscillator |
| 3 | EPD_ON | High for about 0.8 s (quick) or 2 s (full). The display supply rises over about 60 ms, and the supply never gives more than 15 mA. Afterwards all six display pins are low |
| 4 | Display bus | 140 ms after EPD_ON: reset low 1 ms, then bytes 12, 01 C7 00 00, 11 03, at 8 MHz. BUSY high about 1.9 s for F7 (full) and 0.5 to 0.7 s for FF (quick). First picture: SET THE TIME |
| 5 | I2C bus | At start: address 14, register 00 answers 90. Address 35 ignores the first call of each look and answers 0.1 ms later. Address 5A answers only while BUZZ_ON is high |
| 6 | Motion sensor | Face up on the table, the read of registers 04 to 09 must mean x 0, y 0, z -512. Fix the signs in `pose()` in `motion.c` until a lift works on the wrist |
| 7 | Knob | 50 looks a second for 10 s after a lift. Clockwise must move the menu down, or change `WAY` in `knob.c`. One full turn is 24 steps. Then try presses, and a phone held close |
| 8 | Motor | Three pulses of 120 ms. Measure the drive: aim for 0.6 V rms (`CLAMP`). Try `PERIOD` 41 to 46 and keep the strongest. Under 15 mA from the supply |
| 9 | Phone link | Open PHONE. At 115200 baud, send A5 01 00 3E 2E to RX. A5 02 10 and 18 more bytes come back, with the cell in millivolts in bytes 10 and 11, low byte first. Then try the light page |
| 10 | Temperature | Within 3 C of the room after an hour asleep |
| 11 | Settings | Change an alarm, press reset: it is still there, and so is the time |
| 12 | A weak cell | Lower the supply slowly while it redraws. It must reset cleanly near 2.0 V and start again |

## Not proven

- **Wrist lift.** The directions of the motion sensor on the board are assumed. The angles in `pose()` are guesses to be tuned on real wrists.
- **Movement wake-up while lying still.** Bosch's header gives no unit for its threshold (register 30). We expect about 0.1 g.
- **Motor strength.** The frequency step (98.46 us) and voltage scale (5.6 V / 255) are from sources. The link from there to 0.6 V rms is not.
- **Knob in real steel and glass.** The tests use a calculated magnet: 4.3 mT, and 12% more when pressed 0.3 mm.
- **A phone magnet** can add up to 3 false clicks as it comes near. Beyond that, readings are ignored until it leaves.
- **Torn flash.** We expect a non-maskable interrupt, as on ST's sister chips. ST's U0 files show the flag but not which interrupt it raises.
- **The watchdog in Stop 2.** It runs there with factory option bytes. If those were changed, it only guards the time awake.
- **Sleep and wake currents** come from data sheet figures quoted in the electronics research, not from measurement.

## Where the registers come from

- Chip: ST's `stm32u073xx.h` above and `stm32u0xx-hal-driver` (ebaa194). Pin functions: ST's `STM32_open_pin_data`.
- Display: SSD1681 sheet rev 0.13 and `GxEPD2_154_GDEY0154D67.cpp` (ZinggJM/GxEPD2).
- Knob: `tmag5273.h` in Zephyr and `tmag5273.c` in Linux.
- Motion: `bma400_defs.h` and `bma400.c` in boschsensortec/BMA400_SensorAPI.
- Motor: `drv260x.c` in Linux and Adafruit_DRV2605_Library. TI's sheet, seen as a search extract, for register 20.
