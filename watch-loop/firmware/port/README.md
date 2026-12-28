# Hardware layer for the STM32U073KC

**None of this has ever run on hardware.** It has run on a PC against pretend parts, and the finished images have run on a pretend chip. Both follow the makers' data sheets, like the code itself, so a misreading would not show.

To load it on a desk and test the wiring, see `../release/README.md`. This page is for whoever changes the code.

| File | What it does |
|---|---|
| `chip.c` | The only file that touches chip registers: clock, sleep, SPI, I2C, ADC, flash, watchdog |
| `main.c` | The loop: sleeps, wakes, tells the core one event at a time |
| `epd.c` `knob.c` `motion.c` `motor.c` | Display, knob sensor, motion sensor, vibration motor |
| `nv.c` | Settings in the last two flash pages. The page before them is for the self-test |
| `selftest.c` | The test menu on the serial line |
| `bus.h` | What the drivers may ask of the chip. The tests answer the same calls |

## Build

You need `arm-none-eabi-gcc`, Python 3 and two public repositories, outside this one. They are not copied here.

    git clone https://github.com/STMicroelectronics/cmsis-device-u0      (used: 5fca202)
    git clone https://github.com/ARM-software/CMSIS_6                    (used: 840f74e)
    make fw ST=<path>/cmsis-device-u0 CMSIS=<path>/CMSIS_6/CMSIS/Core/Include

- `make fw` builds the image for the watch's board. `make fw BENCH=1` builds the one for the Nucleo. Both print flash, RAM and the deepest stack.
- `make port-test` runs the drivers, the loop and the self-test on the PC, about 10 seconds. `ONLY=phone` runs one test. `SHOW=1 make port-test ONLY=selftest` prints what a user would see.
- `make fw-test` runs both real images on the pretend chip and prints how long they are awake.
- `make release` fills `../release/`. `make release-check` says whether those files still match the sources.

The bench image differs in three ways. The display is left asleep instead of held in reset, because its adapter always has power. The chip dozes instead of stopping, so that USB can load the next file. It waits 5 seconds for a key instead of 1.

## Bring-up of the watch's own board

Use a bench supply at 3.0 V limited to 30 mA, not the cell. Run the self-test first. It covers most of this.

| # | Step | What you should see |
|---|---|---|
| 1 | After start, no display | Under 7 uA two minutes later, with one short blip a minute. About 5 is right: 1.4 processor, 3.5 motion sensor |
| 2 | EPD_ON | High for about 0.9 s (quick) or 2.1 s (full). The display supply takes up to 132 ms to rise, and the supply never gives more than 15 mA. Afterwards all six display pins are low |
| 3 | Display bus | 140 ms after EPD_ON: reset low 1 ms, then bytes 12, 01 C7 00 00, 11 03, at 8 MHz. BUSY high about 2 s for F7 (full) and 0.3 to 0.7 s for FF (quick) |
| 4 | Knob | Clockwise must move the menu down, or change `WAY` in `knob.c` |
| 5 | Motor | Three pulses of 120 ms with rest between them, 0.60 V rms. Try `PERIOD` 41 to 46 in the closed case and keep the strongest |
| 6 | Wrist | Wear it for a day. Tune the angles in `pose()` in `motion.c` |
| 7 | A weak cell | Lower the supply slowly while it redraws. It must reset cleanly near 1.6 V and start again |

## Confirmed in the makers' sheets, not on parts

- **Torn flash** raises the non-maskable interrupt (RM0503 3.3.2). **The watchdog** runs in Stop 2 with factory option bytes (29.3), for 131 s.
- **Reference voltage:** the first Nucleo boards have no factory value (errata ES0602 2.1.2). Without it, the voltage is right within 2.5%.
- **Brown-out:** the chip always resets at 1.64 V and works down to there (DS14548 table 24). We leave that alone. Writing option bytes can lock the chip for good if power fails (RM0503 3.4.2).
- **Motor:** 0.60 V rms at `CLAMP` 31 (TI SLOS854D, equation 7). Level 0 means rest only in the signed format (figure 26).
- **Movement wake-up while still:** 94 mg (Bosch DS000-09, page 23).
- **Knob sensor's own error:** up to 1 mT on each axis (TI SLYS045C, 5.7), twice the change a press makes. The firmware learns it during the first full turn after a reset.

## Not proven

- The lift angles, the double tap force, the press threshold, and the knob in real steel and glass.
- **Chip temperature** is only good to 5 C, because the factory values are (DS14548 table 5). The core's cold limit inherits that.
- **A phone magnet** can add up to 5 false clicks as it comes near. Beyond that, readings are ignored until it leaves.
- **Register 0x37** of the motion sensor (how steady a new pose must be) is in Bosch's driver but not in the data sheet.
- **Currents** are typical data sheet figures.
