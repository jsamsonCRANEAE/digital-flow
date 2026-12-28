# First power: testing a bare board

For a board as it comes from the factory, **before** the cell, display, motor or side spring goes on. Nothing here has been tried yet. The figures are sums from the makers' sheets. Work down the list and stop at the first fail.

**You need:** a bench supply with a current limit, a multimeter, an ST-LINK, a 3.3 V USB serial adapter, thin wires. The underside faces you, 12 o'clock up. Sheet 4 of `order/print_check.pdf` names the parts and sheet 1 the pads.

**Pads:** TP1 is plus (VBAT), TP2 is ground. TP3 SWDIO, TP4 SWCLK, TP5 NRST. TP6 TX, TP7 RX. TP12 display supply, TP13 SCL, TP14 SDA.

| # | Do | Good | Stop if |
|---|---|---|---|
| 1 | Look with a magnifier. Pin 1 of U1 to U6 and the diode stripes against sheet 4. J1's legs, U1's edges | Each as drawn, no solder between legs | Anything turned, missing or bridged |
| 2 | Supply off. Ohms from TP1 to TP2, plus lead on TP1. Wait 5 s | Climbs above 10 k | Under 1 k: a short. Do not power it |
| 3 | Ohms from TP12 to TP2, wait 10 s | Climbs above 10 k | Under 100: a short at C10, C11 or J1 |
| 4 | Ohms from TP1 to TP12 | Above 10 k | Under 100: U5 bridged |
| 5 | Supply at **3.00 V, limit 20 mA**. Plus to TP1, minus to TP2 | Settles under 5 mA. A new chip waits in its own loader | At the limit, or anything warm. Switch off |
| 6 | Volts, TP1 to TP2 | 2.95 to 3.05 | Lower: something draws too much |
| 7 | Volts on TP5 | Above 2.7 | Under 2: C6 or U1 |
| 8 | Volts on TP13 and TP14 | Both above 2.9 | Low: R2, R3, or a bridge at U2 or U3 |
| 9 | Volts on TP12 | Under 0.1 | Near 3: U5 turned, or R4 missing |
| 10 | ST-LINK on TP3, TP4, TP5, TP2 and its voltage pin on TP1. Connect under reset | Chip ID 0x489, 256 KB | No answer: wires first, then U1's solder |
| 11 | Load `firmware/release/watch_board.bin` at 0x08000000. Take the ST-LINK off. Power off, wait 10 s, on | A line of text on TP6 at 115200 | Silence: check TX and RX are not swapped |
| 12 | Type `t` within a second, then `1` | chip, crystal, supply, bus wires, bus, motion and light all pass. Knob passes with a magnet. **Motor and display fail: they are not there yet** | crystal: Y1, C7, C8. bus: the named part |
| 13 | Meter on TP12 when the display test starts | Rises to above 2.9 within 0.14 s and falls slowly afterwards | Stays low: U5, C9 |
| 14 | Supply current during step 13, on a scope or a fast meter | Never above 15 mA | The limit light flickers: C9 missing or wrong |
| 15 | Leave the menu, serial and ST-LINK wires off. Microamp meter in the plus wire, wait 2 minutes | Under 7 uA, about 5 expected | 10 to 100 uA: a pin left floating or a leaky capacitor. Over 1 mA: it is not asleep |
| 16 | Turn the supply down to 2.0 V and back | Keeps running | Resets: note the voltage |

**Then, in this order:** solder BT1 and the motor, repeat steps 2 and 5, run the motor test. Switch off, wait a minute, plug in the display, set the limit to 30 mA, run the display test. The cell comes last.

- **Write every reading down**, also the good ones. The second board is judged by the first.
- **Never plug or unplug the display with the power on.** The booster makes 20 V next to 3 V pins.
- With the ST-LINK on, the sleep current reads far too high. Always take it off first.
