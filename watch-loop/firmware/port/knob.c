// TI TMAG5273A1 under a ring magnet in the knob. Turning turns the field; pressing brings the magnet 0.3 mm closer and lifts the field by about 12%.
// Sections are of TI's sheet SLYS045C.
#include "parts.h"
enum { ADDR = 0x35, MT = KNOB_MT };                                                      // counts in 1 mT at the 40 mT range
enum { TURN = 65536, CLICKS = 24, STEP = TURN * 7 / 10 };                              // in 1/24 turn units: the next click starts 10.5 degrees out, so a click has 6 degrees of slack
enum { PRESS_ON = 61, PRESS_OFF = 36, TOO_MUCH = 225, TOO_LITTLE = 72 };              // field against its resting level, 1/1024
enum { PRESS_MIN = 40, PRESS_MAX = 2000, SETTLE_LOW = 300, SETTLE_HIGH = 3000 };      // ms
enum { WEAKEST = 25 * MT / 10 * 25 * MT / 10, STRONGEST = 7 * MT * 7 * MT, WILD = 16 * MT };                                  // our magnet gives 3.8 to 4.7 mT by calculation; a phone's more than 9 up close. The first two are squares
enum { WAY = -1 };                                                                    // seen from the front the sensor's X points to 3 o'clock and Y to 12, so clockwise makes its angle fall. Flip it if a real knob runs backwards
enum { QUICK = 1, QUIET = 5 };                                                        // 2 readings averaged, or 32, which costs 10 times the charge. So: look quickly, and look again before believing a click or a press
knob_t knob;
// The sensor adds a steady error of its own to each axis: 0.3 mT typical, 1 mT at worst (5.7). Against our 4.3 mT that swings the strength by up to 23% either way, once a turn: twice a press.
// But the points of a circle that is off centre still obey  strength squared = level + dx * x + dy * y.  So keep one point for each sixteenth of a turn, and fit those three numbers to them.
static struct {
  int32_t level, dx, dy, cx, cy, seen, part; uint16_t angle, last, have; uint8_t known; struct { int16_t x, y; int32_t q; } at[16]; bool begun, down; uint32_t since, steady; uint8_t avg, good;
} k;

static void fit(void) {                                                               // least squares, leaning towards dx = dy = 0 while only a few points are known. About 2 ms, only when a point is new or has moved
  k.known = 0; float n = 0, mx = 0, my = 0, mq = 0, xx = .02f, yy = .02f, xy = 0, xq = 0, yq = 0; const float u = 1.f / 4096;
  for (int i = 0; i < 16; i++) if (k.have >> i & 1) { n++; k.known++; mx += (float)k.at[i].x * u; my += (float)k.at[i].y * u; mq += (float)k.at[i].q * u * u; }
  mx /= n; my /= n; mq /= n;
  for (int i = 0; i < 16; i++) if (k.have >> i & 1) { float x = (float)k.at[i].x * u - mx, y = (float)k.at[i].y * u - my, q = (float)k.at[i].q * u * u - mq; xx += x * x; yy += y * y; xy += x * y; xq += x * q; yq += y * q; }
  float d = xx * yy - xy * xy, dx = (xq * yy - yq * xy) / d, dy = (yq * xx - xq * xy) / d; k.dx = (int32_t)(dx * 4096); k.dy = (int32_t)(dy * 4096); k.level = (int32_t)((mq - dx * mx - dy * my) * 4096 * 4096);
  int32_t cx = (int32_t)(mx * 4096), cy = (int32_t)(my * 4096), ex = cx - k.cx, ey = cy - k.cy;
  if (k.known == 16 && ex * ex + ey * ey > MT / 6 * MT / 6) { k.cx = cx; k.cy = cy; }    // once it has gone all the way round, the average is the error itself, so angles can be put right too. In steps, since every change costs a little of the angle
}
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
  bool wild = x > WILD || x < -WILD || y > WILD || y < -WILD || z > WILD || z < -WILD; int32_t q = wild ? 2 * STRONGEST : x * x + y * y + z * z / 3 * 2;
  if (!k.have && (q < WEAKEST || q > STRONGEST)) { knob.foreign = true; return false; }
  if (!k.have) { k.known = 0; k.level = q; k.dx = k.dy = k.cx = k.cy = 0; k.last = (uint16_t)knob_angle(x, y); }
  uint16_t a = (uint16_t)knob_angle(x - k.cx, y - k.cy); int here = a >> 12; if (!sure && !(k.have >> here & 1)) return true;
  int32_t rest = k.level + k.dx * x + k.dy * y, ours = k.level + (k.dx * k.dx + k.dy * k.dy) / 4; if (ours < WEAKEST / 4) ours = WEAKEST / 4;        // ours: the magnet's own strength, squared
  int32_t up = (q - rest) / (ours >> 9), turned = (int16_t)(uint16_t)(a - k.last); if (turned < 0) turned = -turned;
  int32_t slack = turned * 34 / 1024; if (slack > 160) slack = 160;                       // until it has gone all the way round, the level may be off by up to 33% a radian from the last lesson
  slack = slack * (16 - k.known) / 16;
  bool strong = up > PRESS_ON + slack, odd = up > TOO_MUCH + slack || up < -TOO_LITTLE - slack; if (!sure && !k.down && (strong || odd)) return true;
  if (knob.foreign || odd) {                                                          // another magnet, or the knob is off
    if (!knob.foreign) { knob.foreign = true; k.steady = now; k.seen = q; }
    k.down = false; k.good = up < PRESS_OFF && up > -TOO_LITTLE / 2 ? k.good + 1 : 0;
    if ((q - k.seen) * 2 > k.seen / 8 || (k.seen - q) * 2 > k.seen / 8) { k.steady = now; k.seen = q; }
    if (q > WEAKEST && q < STRONGEST && now - k.steady > MS(up < 0 ? SETTLE_LOW : SETTLE_HIGH)) { k.have = 0; k.level = q; k.dx = k.dy = 0; k.good = 5; }      // here to stay: learn afresh
    if (k.good < 5) return false;
    knob.foreign = false; k.begun = false; k.good = 0; return false;
  }
  if (!k.begun) { k.begun = true; k.angle = k.last = a; k.part = 0; }
  int32_t part = k.part + (int16_t)(uint16_t)(a - k.angle) * CLICKS;
  if (!sure && (part > STEP || part < -STEP)) return true;                            // before anything is changed
  k.angle = a; k.part = part;
  while (k.part > STEP) { k.part -= TURN; note(WAY); }
  while (k.part < -STEP) { k.part += TURN; note(-WAY); }
  if (k.down) {                                                                       // a press counts when it ends. A phone coming closer passes through the same strength, but does not end there
    uint32_t held = now - k.since;
    if (up < PRESS_OFF) { k.down = false; if (held >= MS(PRESS_MIN) && held < MS(PRESS_MAX)) note(0); }
    else if (held >= MS(PRESS_MAX)) { k.down = false; k.have = 0; }
  } else if (strong) { k.down = true; k.since = now; }
  else if (sure && (up < PRESS_OFF || slack)) {
    bool news = !(k.have >> here & 1) || up > 8 || up < -8; k.at[here].x = (int16_t)x; k.at[here].y = (int16_t)y; k.at[here].q = q; k.have |= (uint16_t)(1u << here); if (news) fit(); k.last = k.angle = (uint16_t)knob_angle(x - k.cx, y - k.cy);       // the lesson must not pass for a turn
  } else k.level += (q - rest) >> 6;                                                  // and the level follows slowly: 1.3 s
  return false;
}

static bool reg(uint8_t r, uint8_t v) { return bus_i2c(ADDR, (uint8_t[]){r, v}, 2, 0, 0); }
static void wake(void) { uint8_t r = 0x0D, id; bus_i2c(ADDR, &r, 1, &id, 1); bus_us(100); }         // the first call only wakes it, 50 us, and may go unanswered
static bool look(uint8_t avg, int16_t v[3]) {                                         // asleep before and after
  wake(); bool ok = avg == k.avg || reg(0x00, (uint8_t)(0x20 | avg << 2)); k.avg = ok ? avg : 0xFF;        // with the correction for how this kind of magnet weakens with heat
  uint8_t r = 0x18 | 0x80, b[7]; ok = ok && reg(0x01, 0x00) && bus_i2c(ADDR, &r, 1, b, 1);          // standby; the top bit of a register number starts a conversion
  if (ok) { if (avg == QUIET) wait_ms(3); else bus_us(280); r = 0x12; ok = bus_i2c(ADDR, &r, 1, b, 7) && b[6] & 1; }    // 70 us to start, then 25 us x readings x 3 axes + 25 (5.11)
  reg(0x01, 0x01); if (ok) for (int i = 0; i < 3; i++) v[i] = knob.raw[i] = (int16_t)(b[2 * i] << 8 | b[2 * i + 1]);
  return ok;
}
void knob_start(void) { wake(); reg(0x01, 0x00); reg(0x02, 0x70); reg(0x03, 0x00); reg(0x08, 0x01); reg(0x01, 0x01); k.avg = 0xFF; k.begun = k.down = false; knob.n = 0; }      // three axes, 40 mT, interrupt pin off
void knob_forget(void) { k.have = 0; k.begun = k.down = knob.foreign = false; }            // as after a reset
void knob_stop(void) { wake(); reg(0x01, 0x01); }
void knob_poll(uint32_t now) {
  int16_t v[3]; bool sure = !k.begun || k.down || knob.foreign; if (!look(sure ? QUIET : QUICK, v)) return;
  if (knob_feed(v[0], v[1], v[2], now, sure) && look(QUIET, v)) knob_feed(v[0], v[1], v[2], now, true);
}
bool knob_look(int32_t uT[3], uint32_t *id) {                                         // for the self-test: one quiet reading. id: 1 = the A1 kind, 2 = the A2 kind, whose range is too wide
  wake(); uint8_t r = 0x0D, b[3]; int16_t v[3]; if (!bus_i2c(ADDR, &r, 1, b, 3)) return false;
  *id = b[1] == 0x49 && b[2] == 0x54 ? b[0] & 3 : 0; knob_start(); if (!look(QUIET, v)) return false;
  for (int i = 0; i < 3; i++) uT[i] = v[i] * 1000 / KNOB_MT;
  return true;
}
