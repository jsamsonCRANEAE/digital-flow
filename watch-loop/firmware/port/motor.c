// Vybronics VG0832013D on a TI DRV2605L. The driver has power only while it buzzes, so it is set up afresh each time.
// Sections are of TI's sheet SLOS854D. Open loop, because closed loop needs a calibration that every power cut would erase.
#include "parts.h"
enum { ADDR = 0x5A, ON_MS = 120, GAP_MS = 100 };                                       // the motor takes up to 50 ms to get to half strength
enum { PERIOD = 43,                                                                   // 98.46 us each (8.6.26): 236 Hz against the motor's 235 +-5. Try 41 to 46 in the real case and keep the strongest
       CLAMP = 31 };                                                                  // 21.32 mV x 31 x sqrt(1 - 235 x 0.0008) = 0.60 V rms (8.5.2.1, equation 7), of the 1.8 the motor can take
enum { DRIVE = 0x7F, REST = 0 };                                                      // signed levels. In the unsigned form 0 is not rest but full drive backwards (figure 26)
static struct { uint8_t left; bool power, on; uint32_t at; } m;

static bool reg(uint8_t r, uint8_t v) { return bus_i2c(ADDR, (uint8_t[]){r, v}, 2, 0, 0); }
static bool wake(void) {
  m.power = true; bus_motor(true); bool there = false;                                // the switch takes a millisecond or two, the driver another 250 us (drv260x.c). An alarm must not fail on that, so ask again
  for (int i = 0; i < 5 && !there; i++) { wait_ms(4); there = reg(0x1A, 0xB6); }
  return there && reg(0x17, CLAMP) && reg(0x20, PERIOD) && reg(0x1D, 0x81) && reg(0x02, REST) && reg(0x01, 5);      // linear motor; limit; period; open loop with signed level; at rest; play what register 2 says
}
static void off(void) { if (m.power) { reg(0x02, REST); reg(0x01, 0x40); bus_motor(false); }       // standby first: on the bench the driver keeps its power
  m.power = m.on = false; m.left = 0; }
void motor_buzz(uint8_t pulses) { if (!pulses) { off(); return; } if (!m.left) m.at = bus_ticks(); m.left = pulses; }
bool motor_run(uint32_t now, uint32_t *next) {
  if (!m.left) return false;
  if (due(now, m.at)) {
    if (!m.power && !wake()) { off(); return false; }
    if (m.on && !--m.left) { off(); return false; }
    m.on = !m.on; if (!reg(0x02, m.on ? DRIVE : REST)) { off(); return false; }
    m.at = bus_ticks() + MS(m.on ? ON_MS : GAP_MS);
  }
  *next = m.at; return true;
}
uint32_t motor_check(void) {                                                          // the driver's own test of the motor (8.3.2.6)
  uint8_t r = 0, st = 0, go = 1; uint32_t v = 0; if (wake() && bus_i2c(ADDR, &r, 1, &st, 1)) {
    v = MOTOR_THERE | (st >> 5 == 7 ? MOTOR_RIGHT_CHIP : 0); if (reg(0x01, 6) && reg(0x0C, 1)) for (int i = 0; i < 200 && go & 1; i++) { wait_ms(10); r = 0x0C; if (!bus_i2c(ADDR, &r, 1, &go, 1)) break; }
    r = 0; if (!(go & 1) && bus_i2c(ADDR, &r, 1, &st, 1) && !(st & 0x0B)) v |= MOTOR_FITTED;
  }
  m.power = true; off(); return v;
}
