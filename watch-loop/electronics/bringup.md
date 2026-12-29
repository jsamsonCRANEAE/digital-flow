# First power: testing a bare board

For a board as it comes from the factory, cut out of its frame, **before** the cell, display, motor or side spring goes on. Nothing here has been tried yet: the figures are sums from the makers' sheets. Work down the list and stop at the first fail. Do one board to the end before you start the next.

Everything named here lies in the same folder as this page: `watch_board.bin`, `print_check.pdf`, `schematic_pages.pdf`.

**You need**

- A multimeter, a magnifier, thin wires, a soldering iron.
- The programmer STLINK-V3MINIE and its USB cable. It also carries the text the board prints, so you need no other adapter.
- On your computer, the free program **STM32CubeProgrammer** from st.com.
- A bench supply with a current limit. Or two **fresh alkaline** AA cells in a holder, with a 100 ohm and a 10 ohm resistor. Not rechargeable cells: they give too little.
- A 1 kohm resistor with two wires, to empty the display supply.

## Where things are

The underside faces you, 12 o'clock up. **Sheet 5 of `print_check.pdf` is a map of every pad and part.** Sheet 4 shows which way each part faces. TP7 to TP14 also carry their names on the board.

## Empty the display supply first, every time

The display supply, TP12, **stays charged for minutes** after it was on, even with the power off. Touching the ribbon to it then can kill the display.

> Power off. Hold the 1 kohm resistor from **TP12 to TP2** for 5 seconds. Take it away. The meter from TP12 to TP2 must read **under 0.1 V**.

Do this before you plug the display in, before you unplug it, and after steps 12, 13 and 14.

## Wire the programmer

Solder thin wires, 10 to 15 cm, to the gold pads at the end of the probe. They have names printed beside them. From ST's manual UM2910, revision 5, table 3.

| Pad on the probe | Printed name | Side | To the board |
|---|---|---|---|
| 3 | TMS (this is SWDIO) | top | TP3 |
| 4 | CLK (this is SWCLK) | top | TP4 |
| 6 | GND | bottom | TP2 |
| 7 | RX | bottom | TP7, RX |
| 8 | TX | bottom | TP6, TX |
| 9 | RST | bottom | TP5 |
| 10 | VCC | bottom | TP1 |

- **RX goes to RX and TX to TX. Do not cross them.** The probe names its pads for the watch's side: ST lists its RX pad as an output and its TX pad as an input.
- VCC only *measures* the board's voltage. The probe does not power the board.
- Leave pads 1, 2 and 5 alone.
- A small 7-way plug halfway lets you take the probe off without the iron. You need that for step 15.

## With two AA cells instead of a bench supply

- **Steps 5 to 11: put the 100 ohm resistor in the plus wire.** A short can then draw 32 mA at most. The resistor also shows the current: **0.1 V across it is 1 mA**.
- **Before step 12, take out the 100 ohm and put in the 10 ohm.** From there on the board fills its display supply at about 12 mA, and behind 100 ohm it could sag to about 2 V. Behind 10 ohm it stays above 2.8 V. Here **0.01 V is 1 mA**.
- Skip step 16.

## The steps

| # | Do | Good | Stop if |
|---|---|---|---|
| 1 | Look with a magnifier. Pin 1 of U1 to U6 and the diode stripes against sheet 4. J1's legs, U1's edges | Each as drawn, no solder between legs | Anything turned, missing or bridged |
| 2 | No power. Ohms from TP1 to TP2, plus lead on TP1. Wait 5 s | Climbs above 10 k | Under 1 k: a short. Do not power it |
| 3 | No power. Ohms from TP12 to TP2, wait 10 s | Climbs above 10 k | Under 100: a short at C10, C11 or J1 |
| 4 | No power. Ohms from TP1 to TP12 | Above 10 k | Under 100: U5 bridged |
| 5 | Supply at **3.00 V, limit 20 mA**. Plus to TP1, minus to TP2. *AA: through 100 ohm* | Settles under 5 mA. A new chip waits in its own loader. *AA: under 0.5 V across the resistor* | At the limit, or anything warm. *AA: over 1 V across the resistor.* Switch off |
| 6 | Volts, TP1 to TP2 | 2.95 to 3.05. *AA: 2.5 to 3.2* | Lower: something draws too much |
| 7 | Volts on TP5 | Within 0.3 of TP1 | Under 2: C6 or U1 |
| 8 | Volts on TP13 and TP14 | Both within 0.1 of TP1 | Low: R2, R3, or a bridge at U2 or U3 |
| 9 | Volts on TP12 | Under 0.1 | Near TP1: U5 turned, or R4 missing |
| 10 | Wire the programmer. Board power on, **then** its USB. In STM32CubeProgrammer choose ST-LINK, port SWD, mode **Under reset**. Click Connect | Device ID 0x489, flash 256 KB | No answer: wires first, then U1's solder |
| 11 | Open `watch_board.bin`, address **0x08000000**, Download. Then Disconnect. Power off for 10 s | "File download complete" | An error: go back to step 6 and measure while it loads |
| 12 | *AA: now change to the 10 ohm.* Open a serial terminal on the probe's port, 115200 baud, 8 data bits, no parity. Hold the **t** key while you switch the board on. Then type **1** | chip, crystal, supply, bus wires, bus, motion and light all pass. Knob passes with a magnet. **Motor and display fail: they are not there yet** | Silence: RX and TX swapped. crystal: Y1, C7, C8. bus: the part it names |
| 13 | Meter on TP12 while the display test of step 12 starts. Type 1 again if you missed it | Jumps to within 0.2 of TP1 by the next reading or two, and sinks slowly afterwards, over minutes | Stays under 1 V: U5, C9 |
| 14 | Current during step 13. Only with a scope across the 10 ohm resistor. No scope: skip it, and watch that a bench supply never shows its limit light | Never above 15 mA, which is 0.15 V across 10 ohm | More, or the limit light flickers: C9 missing or wrong |
| 15 | Power off. Take **all** the programmer's wires off. Microamp meter in the plus wire, with a wire across the meter. Power on, wait 2 minutes, lift the wire and read at once | Under 7 uA, about 5 expected | 10 to 100 uA: a pin left floating or a leaky capacitor. Over 1 mA: it is not asleep |
| 16 | Turn the supply down to 2.0 V and back | Keeps running | Resets: note the voltage |

A bench supply that has no limit is no safer than bare cells. Use the 100 ohm resistor with it too.

## Then, in this order

1. **Solder BT1 and the motor**, with no power on the board. Then:
   - Repeat step 2 only: ohms from TP1 to TP2 must climb above 10 k again.
   - Do **not** go back to the 100 ohm resistor. The board now holds its program and fills its display supply at every start. Behind 100 ohm that looks like a fault, about 1 V across the resistor, when all is well.
   - Power it through the **10 ohm resistor, or from the bench supply at 3.0 V with the limit at 30 mA**. At the start you may see up to 0.15 V across the 10 ohm for a moment (15 mA). Within a few seconds it must fall under 0.05 V (5 mA), and TP1 must read 2.8 V or more. If it stays above 0.2 V, or anything gets warm, switch off.
   - Wire the programmer up again and run the motor test: hold **t** while you switch on, then type **4**. You should feel three short buzzes, and the line "motor" says PASS.
2. **Try the display on the bench.** Power off and empty TP12. Slide the ribbon in, contacts and lever as on sheet 3, and roll the lever shut. Supply at 3.0 V with the limit at 30 mA, or the AA cells with the 10 ohm. Run the display test.
3. While it is plugged in, draw a fine pen line on the ribbon along the socket's edge. Power off, **empty TP12 again**, then unplug it. The socket is rated for only 20 goes, so do not practise more than you need.
4. **Into the case.** Follow sheet 17, "Putting the board in", from the folder `2-print-in-plastic`. The display goes in first, then the board with its parts up, and **the ribbon is plugged in last, with the board already lying in the case**. Empty TP12 just before. Nothing behind the socket is taller than the closed lever, so a toothpick can roll it over.
5. Test it once more, from the bench supply or through the 10 ohm.

> ## STOP. Before the cell goes anywhere near the board
>
> **1. Disconnect the supply. 2. Unsolder every wire. 3. Wick TP1 to TP7 flat.**
>
> - **A supply left on TP1 and TP2 would charge the coin cell. A lithium coin cell must never be charged: it can burst or burn.**
> - TP7 lies *under* the cell, with only about 0.7 mm of room. A lump of solder or a wire end there presses on the cell and can short it.
>
> Look along the board: nothing on TP1 to TP7 may stand higher than the pads round it. TP12 to TP14 lie under the cell too: if you soldered anything there, wick them as well.

6. Only now the plastic ring round the cell, and then the cell, + towards you. From here on the cell is the only power. **Never connect a supply to a board with a cell in it.**

- **Write every reading down**, also the good ones. The next board is judged by this one.
- **Never plug or unplug the display with the power on**, or with TP12 above 0.1 V. The booster makes 20 V next to 3 V pins.
- With the programmer on, the sleep current reads far too high. Always take it off first.
