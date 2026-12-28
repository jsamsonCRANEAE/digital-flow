# Load and test the watch on your desk

These files have never run on real parts. If something fails, the file may be wrong, not your wiring. Say what you saw.

| File | For |
|---|---|
| `watch_bench.bin` | The NUCLEO-U083RC board with separate sensor boards |
| `watch_board.bin` | The watch's own circuit board |

The `.hex` files hold the same thing, for other programming tools. `BUILD.txt` says what they were built from.

## 1. Load it

1. Wire the parts as the build book shows, stage 1. Then plug the Nucleo into your computer with a USB cable that carries data.
2. A drive called **NOD_U083RC** appears. Drag `watch_bench.bin` onto it.
3. The drive vanishes and comes back. The file is not there any more: that is normal.
4. If `FAIL.TXT` appears instead, press the black button, then drag the file again straight away.

The watch's own board has no USB. Load `watch_board.bin` at address 0x08000000 through its SWD and NRST pads, using an ST-LINK and STM32CubeProgrammer, set to "connect under reset". The very first time, take the power off and on again afterwards.

## 2. Open a terminal

1. In Chrome or Edge on a computer, open **googlechromelabs.github.io/serial-terminal**. There is nothing to install.
2. Set Baudrate **115200**, Data bits 8, Parity none, Stop bits 1. Leave flow control and echo off.
3. Click Connect and pick the one with **STLink** or **ST-Link** in its name.

PuTTY works too: type Serial, the COM number, speed 115200. On the watch's own board, use a 3.3 V USB serial adapter on the TX, RX and GND pads.

## 3. Run the self-test

1. Tape the magnet flat, about 6 mm above the knob sensor chip. The test reads it once, straight away.
2. Press the **black** button. You see `Watch Loop, bench image ...`.
3. Type **t** within 5 seconds (1 second on the watch's own board). You can also hold t down while you press the button.
4. Type **1**. Do what each line asks. It takes about 2 minutes.
5. Copy the whole text and send it back, also if everything passed.

It never touches the settings. Do not press the blue button: it disturbs the clock crystal.

## 4. What a FAIL usually means

| Line | Likely cause. Check this first |
|---|---|
| crystal | It did not start. Press the black button and run it again |
| supply | Weak USB port or a short. On a coin cell: the cell is nearly empty |
| bus wires | No 3.3 V on the sensor boards, or SCL (PB6, CN10-17) or SDA (PB7, CN7-21) is loose. **Not** the pins marked SCL and SDA |
| bus | A missing part: its 3.3 V or GND wire. All missing: SCL and SDA are swapped |
| motion self-test, which way is up | The sensor moved. Hold it still and run again |
| motion wires | INT1 (PB5, CN10-29) or INT2 (PB3, CN10-31) |
| magnet | Bring a magnet close until it shows about 4 mT. It must be magnetised across, not through |
| knob turn, knob press | Turn the magnet above the sensor like a knob, then move it a little closer for a moment |
| motor | Motor leads on the driver board. If you feel three buzzes, ignore this line |
| light sensor | Signal wire (PA0, CN7-28) or its power (PA1, CN7-30). Or you did not cover it |
| light message | The phone screen was too far away or too dim. Skip it with any key |
| display: never got busy | CS (PA4), RES (PB0), D/C (PA6), SCK (PA5), SDI (PA7), BUSY (PB1), or the ribbon is not fully in |
| display: stayed busy | The adapter's RESE switch: not at 0.47. Or the ribbon is crooked |
| sleep | A debugger is still connected. Unplug USB, plug it in again, and do not open a debugger |

## 5. Measure the display's energy (the number we need first)

1. Put a current meter in the wire between 3.3 V and the display adapter only. It should average over at least 30 seconds.
2. Type **6** and note the resting current. Press any key.
3. Type **5**. After the first full redraw it makes a quick one every 3 seconds. Note the average current.
4. Energy of one quick redraw in mJ = (average - resting, in mA) x 3.3 x 3. We expect 1 to 5 mJ, so 0.1 to 0.5 mA.

Loading a new file while the watch sleeps may fail. Press the black button first.
