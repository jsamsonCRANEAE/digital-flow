// Listening to a phone screen that flashes. Each bit is a light change in the middle (Manchester), so the average brightness does not matter.
// The page sets the speed: one light level lasts LIGHT_HALF ms. Knowing it, the watch can shrug off a late screen frame.
//   on the screen: 0xFF 0xFF 0xFF 0x2D, then the same bytes the other links use. Most significant bit first. 1 = dark then bright.
#include "watch.h"
#ifndef LIGHT_HALF
#define LIGHT_HALF 50
#endif
enum { SMOOTH = 8 };                                                                  // ms. Evens out the fast flicker of a dimmed screen
static struct { int32_t lo, hi, flt; bool lvl, have, sync, mid, live; uint32_t t, edge; uint8_t bit; uint16_t sh; } L;
void light_reset(void) { L.lo = 1 << 30; L.hi = 0; L.flt = -1; L.lvl = L.have = L.sync = L.mid = L.live = false; L.t = L.edge = 0; L.bit = 0; L.sh = 0; }
bool light_synced(void) { return L.sync; }
static void lost(void) { L.sync = L.mid = L.live = false; L.sh = 0; L.bit = 0; }
static void bit(bool b) {
  L.sh = (uint16_t)(L.sh << 1 | b);
  if (!L.sync) { if ((L.sh & 0x0FFF) == 0x0F2D || (L.sh & 0x0FFF) == 0x002D) { L.sync = true; L.bit = 0; link_reset(); } return; }
  if (++L.bit == 8) { L.bit = 0; uint8_t v = (uint8_t)L.sh; ev_t e = {.kind = EV_RX, .data = &v, .len = 1}; app_event(&e); }
}
static void edge(bool up, uint32_t gap) {
  const uint32_t h = LIGHT_HALF; if (gap * 2 < h || gap * 2 >= h * 5) { lost(); return; }
  L.live = true; if (gap * 2 >= h * 3) { L.mid = true; bit(up); } else if (L.mid) L.mid = false; else { L.mid = true; bit(up); }     // two levels since the last middle = the next middle
}
// v = brightness, any scale up to 16 bits. dt = milliseconds since the last call. Returns true while a signal is being followed.
bool light_sample(uint16_t v, uint8_t dt) {
  int32_t x = (int32_t)v << 4; L.t += dt; L.flt = L.flt < 0 ? x : L.flt + (x - L.flt) * dt / SMOOTH; x = L.flt;
  if (x < L.lo) L.lo = x; else L.lo += (x - L.lo) * dt / 400; if (x > L.hi) L.hi = x; else L.hi -= (L.hi - x) * dt / 400;          // limits drift in, so moving the watch does not blind it
  int32_t span = L.hi - L.lo, mid = L.lo + span / 2, slack = span / 6; if (span < 12 << 4) { if (L.t - L.edge > 4 * LIGHT_HALF) lost(); return false; }
  bool up = L.lvl ? x > mid - slack : x > mid + slack; if (up != L.lvl) { L.lvl = up; if (L.have) edge(up, L.t - L.edge); L.have = true; L.edge = L.t; }
  if (L.t - L.edge > 4 * LIGHT_HALF) lost();
  return L.live;
}
