// Bosch BMA400. It watches the wrist by itself and raises a line; the processor sleeps.
// Registers and codes: boschsensortec/BMA400_SensorAPI, bma400_defs.h and the set_... functions in bma400.c.
#include "parts.h"
enum { ADDR = 0x14, G = 512 };                                                        // counts in 1 g at the 4 g range
static bool still, taps, look;                                                        // look: the face is turned to the eyes

static bool put(uint8_t r, uint8_t v) { return bus_i2c(ADDR, (uint8_t[]){r, v}, 2, 0, 0); }
static bool get(uint8_t r, uint8_t *p, size_t n) { return bus_i2c(ADDR, &r, 1, p, n); }
static bool table(const uint8_t (*t)[2], size_t n) { bool ok = true; while (n--) { ok = put((*t)[0], (*t)[1]) && ok; t++; } return ok; }
#define TABLE(t) table(t, sizeof t / 2)

static const uint8_t SETUP[][2] = {
  {0x1A, 0x49}, {0x1B, 0x00},                                                         // 4 g, least averaging, 200 readings a second (taps need that rate)
  {0x35, 0xF4}, {0x36, 40}, {0x37, 10}, {0x38, 10},                                   // turned: 320 mg away from the last pose, steady within 80 mg for 100 ms
  {0x4A, 0xFC}, {0x4B, 0x01}, {0x4C, 6}, {0x4D, 60000 >> 8}, {0x4E, 60000 & 255},     // still: all axes within 48 mg of their slow average for 60000 readings at 100 a second = 10 minutes
  {0x57, 0x03}, {0x58, 0x02},                                                         // tap along the axis through the glass, middling force, second tap within 300 ms
  {0x2F, 0xE5}, {0x30, 3},                                                            // while still: any axis moves for 2 readings. UNCONFIRMED: Bosch's header gives no unit for 0x30; 8 of 12 bits would make it 94 mg
  {0x21, 0x0B}, {0x22, 0x00}, {0x23, 0x40}, {0x24, 0x22},                             // moves on INT1, taps on INT2, both push-pull and high when raised
};
static bool apply(void) {                                                             // asleep but watching (0.8 uA) while the watch lies still, otherwise fully on
  bool nap = still && !taps, ok = put(0x1F, 0) && put(0x20, 0x80);                    // interrupts off while things change; they stay raised until read
  ok = put(0x2D, nap ? 0x02 : 0) && put(0x19, nap ? 0x01 : 0x02) && ok;
  return put(0x1F, nap ? 0 : still ? 0x02 : 0x0A) && put(0x20, taps ? 0x88 : 0x80) && ok;
}
bool motion_start(void) {
  uint8_t id = 0; still = taps = look = false; if (!get(0x00, &id, 1) || id != 0x90) return false;
  if (!put(0x7E, 0xB6)) return false;
  wait_ms(6); return TABLE(SETUP) && apply();
}
void motion_taps(bool on) { if (taps != on) { taps = on; apply(); } }

// The part sits on the underside of the board, so its z axis points at the wrist. ASSUMED: its y axis points to 12 o'clock.
// INTERFACE.md does not say; fix the signs here if a watch lying face up does not read x 0, y 0, z +512.
static bool pose(void) {
  uint8_t b[6]; if (!get(0x04, b, 6)) return look;
  int v[3]; for (int i = 0; i < 3; i++) { v[i] = (b[2 * i] | b[2 * i + 1] << 8) & 0xFFF; if (v[i] > 2047) v[i] -= 4096; }
  int x = -v[0], y = v[1], z = -v[2], ax = x < 0 ? -x : x;                             // 1 g on the axis that points up. x is along the forearm
  return look ? z > G * 35 / 100 && ax < G * 65 / 100 && y > -G / 2 : z > G / 2 && ax < G / 2 && y > -G * 35 / 100;       // face up, forearm level, not tipped away. Looser once there
}
uint32_t motion_read(bool shaken) {                                                   // shaken = by our own motor, which must not pass for a finger or a hand
  uint8_t s[3]; uint32_t m = 0; if (!get(0x0E, s, 3)) return 0;
  if (s[1] & 0x08 && taps && !shaken) m |= M_TAP;
  if (s[0] & 0x02) { bool was = look; look = pose(); if (look && !was) m |= M_LIFT; }
  if (still && ((s[0] & 0x01 && !shaken) || s[0] & 0x02)) { m |= M_MOVE; still = false; apply(); }
  else if (s[0] & 0x01) apply();                                                      // shaken awake by the motor: back to its nap
  if (s[0] & 0x08 && !still) { m |= M_STILL; still = true; look = false; apply(); }
  return m;
}
