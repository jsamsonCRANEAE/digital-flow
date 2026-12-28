// TI TMAG5273A1 under a ring magnet in the knob. Turning turns the field; pressing brings the magnet 0.3 mm closer and lifts the field by about 12%.
// Registers, start-up and conversion times: Zephyr drivers/sensor/ti/tmag5273/tmag5273.h and Linux drivers/iio/magnetometer/tmag5273.c.
#include "parts.h"
enum { ADDR = 0x35, MT = 819 };                                                       // counts in 1 mT at the 40 mT range
enum { TURN = 65536, CLICKS = 24, STEP = TURN * 7 / 10 };                              // in 1/24 turn units: the next click starts 10.5 degrees out, so a click has 6 degrees of slack
enum { PRESS_ON = 60, PRESS_OFF = 35, TOO_MUCH = 220, TOO_LITTLE = 70 };              // field against its resting level, thousandths
enum { PRESS_MIN = 40, PRESS_MAX = 2000, SETTLE_LOW = 300, SETTLE_HIGH = 3000 };      // ms
enum { WEAKEST = 25 * MT / 10, STRONGEST = 7 * MT };                                  // our magnet gives 3.8 to 4.7 mT by calculation; a phone's more than 9 up close
enum { WAY = 1 };                                                                     // -1 if turning clockwise moves the menu up. ASSUMED: seen from the front, the sensor's angle grows clockwise, because the board carries it on its back
enum { QUICK = 1, QUIET = 5 };                                                        // 2 readings averaged, or 32, which costs 14 times the charge. So: look quickly, and look again before believing a click or a press
knob_t knob;
static struct { int32_t rest, seen; int32_t part; uint16_t angle; bool begun, down; uint32_t since, steady; uint8_t avg, good; } k;

static uint32_t root(uint32_t v) { uint32_t r = 0, b = 1u << 30; while (b > v) b >>= 2; for (; b; b >>= 2) if (v >= r + b) { v -= r + b; r = (r >> 1) + b; } else r >>= 1; return r; }
int32_t knob_angle(int32_t x, int32_t y) {                                            // within a quarter of a degree, with one division
  int32_t ax = x < 0 ? -x : x, ay = y < 0 ? -y : y, hi = ax > ay ? ax : ay, lo = ax > ay ? ay : ax; if (!hi) return 0;
  int32_t r = (int32_t)(((uint32_t)lo << 15) / (uint32_t)hi), a = (r * 8192 + ((r * (32768 - r)) >> 15) * 2847) >> 15;
  if (ay > ax) a = TURN / 4 - a;
  if (x < 0) a = TURN / 2 - a;
  return (y < 0 ? TURN - a : a) & (TURN - 1);
}
static void note(int d) {                                                             // clicks in a row are one entry; a press between them keeps its place
  knob.moved = true; int16_t *last = knob.n ? &knob.q[knob.n - 1] : 0;
  if (d && last && *last) { *last = (int16_t)(*last + d); if (!*last) knob.n--; } else if (knob.n < 8) knob.q[knob.n++] = (int16_t)d;
}
bool knob_next(int *clicks) { if (!knob.n) return false; *clicks = knob.q[0]; knob.n--; for (int i = 0; i < knob.n; i++) knob.q[i] = knob.q[i + 1]; return true; }
bool knob_feed(int32_t x, int32_t y, int32_t z, uint32_t now, bool sure) {
  // Off centre, the field rises and falls twice a turn: 4.4% at 1.2 mm, a third of a press. For a tiny magnet, two thirds of z squared cancels that exactly; for our ring 1.5% is left.
  int32_t f = (int32_t)root((uint32_t)(x * x) + (uint32_t)(y * y) + (uint32_t)(z * z) / 3 * 2);
  if (!k.rest) { if (f < WEAKEST || f > STRONGEST) { knob.foreign = true; return false; } k.rest = f << 8; }
  int32_t rest = k.rest >> 8, up = (f - rest) * 1000 / rest;
  if (!sure && !k.down && (up > PRESS_ON || up < -TOO_LITTLE)) return true;
  if (knob.foreign || up > TOO_MUCH || up < -TOO_LITTLE) {                            // another magnet, or the knob is off
    if (!knob.foreign) { knob.foreign = true; k.steady = now; k.seen = f; }
    k.down = false; k.good = up < PRESS_OFF && up > -TOO_LITTLE / 2 ? k.good + 1 : 0;
    if ((f - k.seen) * 33 > k.seen || (k.seen - f) * 33 > k.seen) { k.steady = now; k.seen = f; }
    if (f > WEAKEST && f < STRONGEST && now - k.steady > MS(up < 0 ? SETTLE_LOW : SETTLE_HIGH)) { k.rest = f << 8; k.good = 5; }      // the new level is here to stay
    if (k.good < 5) return false;
    knob.foreign = false; k.begun = false; k.good = 0; return false;
  }
  uint16_t a = (uint16_t)knob_angle(x, y); if (!k.begun) { k.begun = true; k.angle = a; k.part = 0; }
  int32_t part = k.part + (int16_t)(uint16_t)(a - k.angle) * CLICKS;
  if (!sure && (part > STEP || part < -STEP)) return true;                            // before anything is changed
  k.angle = a; k.part = part;
  while (k.part > STEP) { k.part -= TURN; note(WAY); }
  while (k.part < -STEP) { k.part += TURN; note(-WAY); }
  if (k.down) {                                                                       // a press counts when it ends. A phone coming closer passes through the same strength, but does not end there
    uint32_t held = now - k.since;
    if (up < PRESS_OFF) { k.down = false; if (held >= MS(PRESS_MIN) && held < MS(PRESS_MAX)) note(0); }
    else if (held >= MS(PRESS_MAX)) { k.down = false; k.rest = f << 8; }
  } else if (up > PRESS_ON) { k.down = true; k.since = now; }
  else k.rest += ((f << 8) - k.rest) >> 6;                                            // the resting level follows slowly: 1.3 s
  return false;
}

static bool reg(uint8_t r, uint8_t v) { return bus_i2c(ADDR, (uint8_t[]){r, v}, 2, 0, 0); }
static void wake(void) { uint8_t r = 0x0D, id; bus_i2c(ADDR, &r, 1, &id, 1); bus_us(100); }         // the first call only wakes it, 50 us, and may go unanswered
static bool look(uint8_t avg, int16_t v[3]) {                                         // asleep before and after
  wake(); bool ok = avg == k.avg || reg(0x00, (uint8_t)(0x20 | avg << 2)); k.avg = ok ? avg : 0xFF;        // with the correction for how this kind of magnet weakens with heat
  uint8_t r = 0x18 | 0x80, b[7]; ok = ok && reg(0x01, 0x00) && bus_i2c(ADDR, &r, 1, b, 1);          // standby; the top bit of a register number starts a conversion
  if (ok) { if (avg == QUIET) wait_ms(3); else bus_us(210); r = 0x12; ok = bus_i2c(ADDR, &r, 1, b, 7) && b[6] & 1; }    // 25 us x readings x 3 axes + 25
  reg(0x01, 0x01); if (ok) for (int i = 0; i < 3; i++) v[i] = (int16_t)(b[2 * i] << 8 | b[2 * i + 1]);
  return ok;
}
void knob_start(void) { wake(); reg(0x01, 0x00); reg(0x02, 0x70); reg(0x03, 0x00); reg(0x08, 0x01); reg(0x01, 0x01); k.avg = 0xFF; k.begun = k.down = false; knob.n = 0; }      // three axes, 40 mT, interrupt pin off
void knob_stop(void) { wake(); reg(0x01, 0x01); }
void knob_poll(uint32_t now) {
  int16_t v[3]; bool sure = !k.begun || k.down || knob.foreign; if (!look(sure ? QUIET : QUICK, v)) return;
  if (knob_feed(v[0], v[1], v[2], now, sure) && look(QUIET, v)) knob_feed(v[0], v[1], v[2], now, true);
}
