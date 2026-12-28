// The loop: sleeps, wakes, and hands the core one event at a time. Also the calls the core makes (core/hal.h), except the clock, which chip.c answers itself.
#include "parts.h"
#include "watch.h"
enum { POLL_MS = 20, ARMED_S = 10, HELD_S = 90, TAPS_S = 5, SLOW_MS = 500, SHAKE_MS = 150 };       // HELD: while a menu is open or it rings
static struct { bool on, knob, wrist, link, buzz, stir; uint32_t pend, moved, lifted, poll, buzz_at, shook, wake; } s;

// ---- jobs that also run while the core waits for the display. They note what happened; only loop() tells the core ----
static bool within(uint32_t now, uint32_t *t, uint32_t span) { uint32_t d = now - *t; if (d > 1u << 30) { d = 1u << 30; *t = now - d; } return d < span; }       // keeps old times old when the ticks wrap
static uint32_t jobs(void) {                                                          // returns when it wants to run again
  static bool busy; uint32_t now = bus_ticks(), next = now + 60 * 1024; if (bus_flags() & F_MOTION) s.stir = true;
  if (busy || !s.on) return next;                                                            // the knob is waiting for its sensor
  busy = true;
  if (s.stir) for (int i = (s.stir = false); i < 4; i++) {
    uint32_t m = motion_read(s.buzz || within(now, &s.shook, MS(SHAKE_MS))); if (m & M_MOVE) s.pend &= ~(uint32_t)M_STILL;
    s.pend |= m; if (!bus_moved()) break;                                             // raised again since we looked? look again
  }
  if (s.pend & (M_LIFT | M_MOVE)) { s.moved = now; if (s.pend & M_LIFT) s.lifted = now; }
  bool held = app.ring_left || (app.screen >= SC_MENU && app.screen <= SC_RING), want = (!app.locked || app.ring_left) && within(now, &s.moved, (held ? HELD_S : ARMED_S) * 1024u);
  if (!s.wrist) want = true;                                             // no motion sensor: look at the knob all day, slowly once it rests
  if (s.wrist) motion_taps((app.ring_left || within(now, &s.lifted, TAPS_S * 1024u)));        // costs the motion sensor about 4 uA, so only while a tap can count
  if (want && !s.knob) { knob_start(); s.poll = now; } else if (!want && s.knob) knob_stop();
  s.knob = want;
  if (s.knob) {
    if (due(now, s.poll)) { knob_poll(now); bool rests = !s.wrist && !within(now, &s.moved, ARMED_S * 1024u); s.poll = now + MS(rests ? SLOW_MS : POLL_MS); if (knob.moved) { knob.moved = false; s.moved = now; s.poll = now + MS(POLL_MS); } }
    if (due(next, s.poll)) next = s.poll;
  }
  if (s.buzz) { s.buzz = motor_run(now, &s.buzz_at); if (!s.buzz) s.shook = now; else if (due(next, s.buzz_at)) next = s.buzz_at; }
  busy = false; return s.stir ? now : next;
}
static void nap(uint32_t until) { uint32_t now = bus_ticks(); if (!due(now, until)) bus_sleep(until - now); }
void wait_ms(uint32_t ms) { uint32_t at = bus_ticks() + MS(ms); while (!due(bus_ticks(), at)) { uint32_t n = jobs(); nap(due(at, n) ? n : at); } }
int32_t wait_panel(uint32_t limit) {
  uint32_t from = bus_ticks(), at = from + MS(limit); for (;;) {
    uint32_t n = jobs();                                                              // clears the flags first, so an edge after the next line still ends the nap
    if (!bus_busy()) return (int32_t)((bus_ticks() - from) * 1000 / 1024);
    if (due(bus_ticks(), at)) return -1;
    nap(due(at, n) ? n : at);
  }
}

// ---- what the core asks for ----
void hal_wake_at(uint32_t t) { s.wake = t; bus_alarm(t); }
int16_t hal_temp(void) { return bus_temp(); }
uint16_t hal_cell_mv(void) { return bus_cell_mv(); }
bool hal_panel(const uint8_t *fb, bool full) { while (s.buzz) nap(jobs()); return epd_draw(fb, full); }       // never the motor and the display at once: together they come close to 15 mA
void hal_panel_off(void) { epd_off(); }
void hal_buzz(uint8_t n) { motor_buzz(n); s.buzz = n != 0; if (n) s.buzz_at = s.moved = bus_ticks(); else s.shook = bus_ticks(); }        // whoever is called may want to turn or press
bool hal_nv_read(uint8_t slot, void *p, size_t n) { return nv_read(slot, p, n); }
bool hal_nv_write(uint8_t slot, const void *p, size_t n) { return nv_write(slot, p, n); }
void hal_link(bool on) { s.link = on; bus_link(on); }
void hal_tx(const uint8_t *p, size_t n) { bus_tx(p, n); }

// ---- the loop ----
static void tell(ev_kind kind, int steps, const uint8_t *p, uint8_t n) {
  ev_t e = {.kind = kind, .steps = (int8_t)(steps > 100 ? 100 : steps < -100 ? -100 : steps), .data = p, .len = n}; bus_fast(true); app_event(&e); bus_fast(false);
}
static bool take(uint32_t bit) { bool had = s.pend & bit; s.pend &= ~bit; return had; }
static bool one(void) {                                                               // one event, or false if there is none
  uint8_t b[20], n = 0; uint16_t v; int d; uint32_t now = bus_ticks();
  if (take(M_MOVE)) { tell(EV_MOVE, 0, 0, 0); return true; }
  if (take(M_LIFT)) { tell(EV_LIFT, 0, 0, 0); return true; }
  if (take(M_TAP)) { if (within(now, &s.lifted, TAPS_S * 1024u) || app.ring_left) { s.moved = now; tell(EV_PRESS, 0, 0, 0); } return true; }
  if (knob_next(&d)) { tell(d ? EV_TURN : EV_PRESS, d, 0, 0); return true; }
  if (take(M_STILL)) { tell(EV_STILL, 0, 0, 0); return true; }
  if (s.wake && hal_now() >= s.wake) { s.wake = 0; tell(EV_WAKE, 0, 0, 0); if (!s.wrist) s.wrist = motion_start(); return true; }
  for (int i = 0; i < 32 && s.link && bus_light(&v); i++) { light_sample(v, 2); n = 1; }     // it calls app_event itself when a byte is complete
  if (n) return true;
  while (s.link && n < sizeof b && bus_rx(&b[n])) n++;
  if (n) tell(EV_RX, 0, b, n);
  return n != 0;
}
void loop(void) {
  bus_dog(); uint32_t next = jobs(); if (one()) return;
  uint32_t left = s.wake - hal_now(), at = bus_ticks() + (left + 1) * 1024; if (s.wake && left < 60 && due(next, at)) next = at;                      // should the alarm ever fail to strike, we are a second late at most
  nap(next);
}
void begin(void) { s.on = true; s.moved = bus_ticks(); s.lifted = s.shook = s.moved - TAPS_S * 1024u; s.wrist = motion_start(); bus_fast(true); app_start(); bus_fast(false); }
