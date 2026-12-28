// Vybronics VG0832013D on a TI DRV2605L. The driver has power only while it buzzes, so it is set up afresh each time.
// Registers: Linux drivers/input/misc/drv260x.c and Adafruit_DRV2605.h. Open loop, because closed loop needs a calibration that every power cut would erase.
#include "parts.h"
enum { ADDR = 0x5A, ON_MS = 120, GAP_MS = 100 };                                       // the motor needs about 50 ms to get going
enum { PERIOD = 43,                                                                   // 98.46 us each (TI sheet, register 0x20): 236 Hz against the motor's 235. Try 41 to 46 in the real case and keep the strongest
       CLAMP = 31 };                                                                  // 5.6 V / 255 each (drv260x.c): 0.68 V peak. About 0.6 V rms, IF the driver's gaps take a fifth of each cycle. Measure it
static struct { uint8_t left; bool power, on; uint32_t at; } m;

static bool reg(uint8_t r, uint8_t v) { return bus_i2c(ADDR, (uint8_t[]){r, v}, 2, 0, 0); }
static bool wake(void) {
  m.power = true; bus_motor(true); bool there = false;                                // the switch takes a millisecond or two, the driver another 250 us (drv260x.c). An alarm must not fail on that, so ask again
  for (int i = 0; i < 5 && !there; i++) { wait_ms(4); there = reg(0x1A, 0xB6); }
  return there && reg(0x17, CLAMP) && reg(0x20, PERIOD) && reg(0x1D, 0x89) && reg(0x02, 0) && reg(0x01, 5);      // linear motor; limit; period; open loop with unsigned level; level 0; play what register 2 says
}
static void off(void) { if (m.on) reg(0x02, 0); if (m.power) bus_motor(false); m.power = m.on = false; m.left = 0; }
void motor_buzz(uint8_t pulses) { if (!pulses) { off(); return; } if (!m.left) m.at = bus_ticks(); m.left = pulses; }
bool motor_run(uint32_t now, uint32_t *next) {
  if (!m.left) return false;
  if (due(now, m.at)) {
    if (!m.power && !wake()) { off(); return false; }
    if (m.on && !--m.left) { off(); return false; }
    m.on = !m.on; if (!reg(0x02, m.on ? 0xFF : 0)) { off(); return false; }
    m.at = bus_ticks() + MS(m.on ? ON_MS : GAP_MS);
  }
  *next = m.at; return true;
}
