// The rules of the watch: when to draw, when to ring, when to sleep.
#include "watch.h"
#include <string.h>
app_t app;
static alarm_t before_edit;

// ---- limits that a bench test should confirm ----
enum { DAY = 86400, UI_S = 20, PHONE_S = 90, RING_S = 60, SNOOZE_S = 9 * 60, MAX_SNOOZE = 3, QUICK_PER_FULL = 5, FULL_ON_TICK = 3 };
enum { COLD_ON = 15, COLD_OFF = 40, HOT_ON = 490, HOT_OFF = 450 };                   // tenths of a degree. The panel is rated 0 to 50 C
enum { CELL_LOW = 2650, CELL_LAST = 2500, CELL_DEAD = 2350 };                         // mV under load
enum { PER_DAY = 547, TOKEN_DAY = PER_DAY * 1000 };                                   // redraws a day that spend 1,000,000 in 5 years

static uint32_t soon(uint32_t a, uint32_t b) { return !a ? b : !b ? a : a < b ? a : b; }
static uint8_t wrapu(int v, int n) { return (uint8_t)(((v % n) + n) % n); }

// ---- alarms ----
uint32_t alarm_next(const alarm_t *a, uint32_t now) {
  if (!a->on) return 0;
  uint32_t day = now - now % DAY, at = a->h * 3600u + a->mi * 60u;
  for (int i = 0; i < 9; i++, day += DAY) { uint32_t t = day + at; cal_t c; if (t <= now || (a->rang && t <= a->rang)) continue; cal_from(t, &c); if (!a->days || (a->days >> c.wd & 1)) return t; }
  return 0;
}
uint32_t app_next_alarm(uint32_t now, int8_t *which) {
  uint32_t best = 0; for (int8_t i = 0; i < N_ALARMS; i++) { uint32_t t = alarm_next(&app.set.alarm[i], now); if (t && (!best || t < best)) { best = t; if (which) *which = i; } } return best;
}
static void plan_alarm(void) { app.ring_at = app_next_alarm(hal_now(), 0); }
static uint32_t dst_next(uint32_t now) { uint32_t t = 0; for (int i = 0; i < N_DST; i++) if (app.set.dst[i].at > now) t = soon(t, app.set.dst[i].at); return t; }

// ---- drawing within the panel's means ----
static void earn(void) {
  uint32_t now = hal_now(), dt = now > app.tokens_at ? now - app.tokens_at : 0; if (dt > 3 * DAY) dt = 3 * DAY; app.tokens_at = now;
  app.tokens += (int32_t)((uint64_t)dt * TOKEN_DAY / DAY); if (app.tokens > 3 * TOKEN_DAY) app.tokens = 3 * TOKEN_DAY;
}
static bool interactive(void) { return app.screen >= SC_MENU && app.screen <= SC_RING; }
static void show(bool full) {
  if (app.partials >= QUICK_PER_FULL) full = true;                                    // the maker asks for a full redraw after five quick ones
  draw_screen(); app.dirty = !hal_panel(app.fb, full); hal_panel_off(); if (app.dirty) { app.partials = QUICK_PER_FULL; return; }
  if (full) { app.partials = 0; app.n_full++; app.set.fulls++; } else { app.partials++; app.n_part++; app.set.redraws++; }
  app.tokens -= 1000; if (app.tokens < -3 * TOKEN_DAY) app.tokens = -3 * TOKEN_DAY;
  uint32_t now = hal_now(), gap = app.tokens > TOKEN_DAY ? 5 : app.tokens > 0 ? 10 : 30; app.shown_min = now / 60; app.last_draw = now; app.next_tick = (now / 60 + gap) * 60;   // a heavy glancer gets fewer idle redraws
}
static void home(bool full) { app.screen = app.worn ? SC_FACE : SC_REST; app.ui_until = 0; if (app.link) { app.link = false; hal_link(false); } show(full); }
static void open_(screen_t s, uint8_t secs) { bool first = !interactive(); app.screen = s; app.ui_until = hal_now() + secs; show(first && app.partials >= FULL_ON_TICK); }
static void message(const char *t, const char *b) { strncpy(app.note_title, t, sizeof app.note_title - 1); strncpy(app.note_body, b, sizeof app.note_body - 1); app.screen = SC_NOTE; app.ui_until = hal_now() + 3600; if (!app.locked) show(false); }

// ---- ringing ----
static void leave_edit(void) { if (app.screen == SC_ALARM) app.set.alarm[app.pick] = before_edit; }
static void ring(int8_t which) { leave_edit(); if (app.link) { app.link = false; hal_link(false); } app.ring_alarm = which; app.ring_left = RING_S; app.screen = SC_RING; if (!app.locked) show(false); hal_buzz(3); app.n_buzz += 3; }
static void ring_done(void) { hal_buzz(0); app.ring_left = 0; app.snoozes = 0; app.snooze_at = 0; if (app.ring_alarm >= 0) store_save(&app.set); plan_alarm(); }
static void snooze(void) { hal_buzz(0); app.ring_left = 0; app.snoozes++; app.snooze_at = hal_now() + SNOOZE_S; app.screen = SC_FACE; if (!app.locked) home(false); }
static void due(void) {
  uint32_t now = hal_now(); if (app.ring_left || app.dead) return;
  if (app.ring_at && now >= app.ring_at) {
    int8_t which = -1; uint32_t t = app.ring_at;
    for (int8_t i = 0; i < N_ALARMS; i++) { alarm_t *a = &app.set.alarm[i]; if (alarm_next(a, t - 1) == t) { if (which < 0) which = i; a->rang = t; if (!a->days) a->on = 0; } }      // two set for one minute ring once
    if (app.screen == SC_ALARM && which >= 0) before_edit.rang = app.set.alarm[app.pick].rang;
    plan_alarm(); app.snooze_at = 0; app.snoozes = 0; if (which >= 0) { ring(which); return; }
  }
  if (app.snooze_at && now >= app.snooze_at) { app.snooze_at = 0; ring(app.ring_alarm); return; }
  if (app.timer_at && now >= app.timer_at) { app.timer_at = 0; ring(-1); }
}
static void ringing(void) {
  if (app.ring_left > 2) { app.ring_left = (uint8_t)(app.ring_left - 2); hal_buzz(3); app.n_buzz += 3; return; }
  if (app.ring_alarm >= 0 && app.snoozes < MAX_SNOOZE) { snooze(); return; }
  bool t = app.ring_alarm < 0; ring_done(); message(t ? "TIMER ENDED" : "MISSED ALARM", t ? "YOUR TIMER FINISHED" : "IT RANG FOUR TIMES");
}

// ---- the clock itself ----
static void shift(uint32_t before) {                                                 // waits count real time, so they move with the clock
  uint32_t now = hal_now(), d = now - before; if (app.timer_at) app.timer_at += d; if (app.snooze_at) app.snooze_at += d; if (app.ui_until) app.ui_until += d;
  app.tokens_at = now; app.last_check = 0; app.next_tick = now; plan_alarm();
}
void app_clock_changed(uint32_t before) {
  uint32_t now = hal_now(); bool jump = now > before + 1800 || before > now + 1800; if (jump) for (int i = 0; i < N_ALARMS; i++) if (app.set.alarm[i].rang > now) app.set.alarm[i].rang = 0;
  shift(before);
}
static void dst(void) {
  uint32_t now = hal_now(); for (int i = 0; i < N_DST; i++) { dst_t *d = &app.set.dst[i]; if (!d->at || d->at > now) continue; int32_t s = d->minutes * 60; d->at = 0; if (s) {
      uint32_t t = (uint32_t)((int64_t)now + s), skipped = s > 0 ? app_next_alarm(now, 0) : 0; hal_set_time(t); shift(now);
      if (skipped && skipped <= t) app.ring_at = skipped;                              // an alarm inside the lost hour rings straight away
      store_save(&app.set); } }
}

// ---- keeping the panel and the cell honest ----
static bool environment(void) {                                                      // false = nothing more to do
  uint32_t now = hal_now(); if (app.dead) return false;
  if (now - app.last_check >= 3600 || !app.last_check) { app.last_check = now; uint16_t mv = hal_cell_mv(); if (mv < CELL_DEAD) mv = hal_cell_mv(); if (mv < CELL_DEAD) { app.dead = true; app.cell_low = 3; hal_buzz(0); app.ring_left = 0; if (app.link) { app.link = false; hal_link(false); } app.screen = SC_CELL; show(true); store_save(&app.set); return false; } app.cell_low = mv < CELL_LAST ? 2 : mv < CELL_LOW ? 1 : 0; }
  int16_t t = hal_temp();
  if (!app.locked && (t <= COLD_ON || t >= HOT_ON)) { if (app.screen != SC_RING) leave_edit(); screen_t was = app.screen; app.screen = SC_COLD; show(true); app.locked = true; app.ui_until = 0; if (was == SC_RING) app.screen = SC_RING; }
  else if (app.locked && t >= COLD_OFF && t <= HOT_OFF) { app.locked = false; app.partials = QUICK_PER_FULL; if (app.screen == SC_RING) show(true); else home(true); }
  return true;
}

// ---- knob and press ----
static void turn(int n) {
  alarm_t *a = &app.set.alarm[app.pick < N_ALARMS ? app.pick : 0]; app.ui_until = hal_now() + UI_S;
  switch (app.screen) {
  case SC_RING: if (app.ring_alarm >= 0) snooze(); else { ring_done(); home(false); } return;
  case SC_MENU: app.pick = wrapu(app.pick + n, 6); break;
  case SC_ALARMS: app.pick = wrapu(app.pick + n, N_ALARMS + 1); break;
  case SC_ALARM: if (app.field == 0) { a->h = wrapu(a->h + n, 24); a->on = 1; } else if (app.field == 1) { a->mi = wrapu(a->mi + n, 60); a->on = 1; }
    else if (app.field == 2) { static const uint8_t D[] = {0, 0x1F, 0x60, 0x7F}; int k = 0; for (int i = 0; i < 4; i++) if (D[i] == a->days) k = i; a->days = D[wrapu(k + n, 4)]; } else if (app.field == 3) a->on ^= n & 1; break;
  case SC_TIMER: if (!app.timer_at) { int v = app.timer_min + (n > 3 || n < -3 ? n * 5 : n); app.timer_min = (uint16_t)(v < 0 ? 0 : v > 599 ? 599 : v); } break;
  case SC_CLOCK: { cal_t *c = &app.edit; if (app.field == 0) c->h = wrapu(c->h + n, 24); else if (app.field == 1) c->mi = wrapu(c->mi + n, 60); else if (app.field == 2) { int y = c->y + n; c->y = (uint16_t)(y < 2026 ? 2026 : y > 2099 ? 2099 : y); } else if (app.field == 3) c->mo = (uint8_t)(wrapu(c->mo - 1 + n, 12) + 1); else if (app.field == 4) c->d = (uint8_t)(wrapu(c->d - 1 + n, cal_days(c->y, c->mo)) + 1); if (c->d > cal_days(c->y, c->mo)) c->d = cal_days(c->y, c->mo); break; }
  case SC_PHONE: case SC_ABOUT: case SC_NOTE: return;
  default: app.pick = 0; open_(SC_MENU, UI_S); return;
  }
  show(false);
}
static void press(void) {
  uint32_t now = hal_now(); app.ui_until = now + UI_S;
  switch (app.screen) {
  case SC_RING: ring_done(); home(false); return;
  case SC_MENU: { uint8_t p = app.pick; app.pick = 0; app.field = 0; if (p == 0) open_(SC_ALARMS, UI_S); else if (p == 1) { app.timer_min = 5; open_(SC_TIMER, UI_S); } else if (p == 2) { link_reset(); light_reset(); app.got = 0; app.link = true; hal_link(true); app.n_link_s += PHONE_S; open_(SC_PHONE, PHONE_S); } else if (p == 3) { cal_from(now, &app.edit); if (app.edit.y < 2026) app.edit.y = 2026; open_(SC_CLOCK, UI_S * 3); } else if (p == 4) { open_(SC_ABOUT, UI_S); } else home(false); return; }
  case SC_ALARMS: if (app.pick >= N_ALARMS) { app.pick = 0; open_(SC_MENU, UI_S); } else { before_edit = app.set.alarm[app.pick]; app.field = 0; open_(SC_ALARM, UI_S * 2); } return;
  case SC_ALARM: if (app.field < 4) { app.field++; break; } app.set.alarm[app.pick].rang = 0; before_edit = app.set.alarm[app.pick]; store_save(&app.set); plan_alarm(); open_(SC_ALARMS, UI_S); return;
  case SC_TIMER: if (app.timer_at) app.timer_at = 0; else if (app.timer_min) app.timer_at = now + app.timer_min * 60u; home(false); return;
  case SC_CLOCK: if (app.field < 5) { app.field++; app.ui_until = now + UI_S * 3; break; } { uint32_t t = cal_to(app.edit.y, app.edit.mo, app.edit.d, app.edit.h, app.edit.mi, 0); hal_set_time(t); app.set.last_sync = 0; app_clock_changed(now); store_save(&app.set); home(true); } return;
  case SC_PHONE: case SC_ABOUT: case SC_NOTE: home(false); return;
  default: return;                                                                    // a press on the face does nothing, so knocks do nothing
  }
  show(false);
}

// ---- one event at a time ----
static void sleep_(void) {
  uint32_t now = hal_now(), w = 0; if (app.dead) { hal_wake_at(0); return; }
  if (app.ring_left) w = now + 2; w = soon(w, app.ring_at); w = soon(w, app.timer_at); w = soon(w, app.snooze_at); w = soon(w, dst_next(now)); w = soon(w, app.ui_until);
  if (app.locked) w = soon(w, now + 600); else if (app.screen == SC_FACE) w = soon(w, app.next_tick);
  w = soon(w, now - now % DAY + DAY); if (w <= now) w = now + 1; hal_wake_at(w);                 // midnight: new date, and counters saved
}
void app_start(void) {
  memset(&app, 0, sizeof app); if (!store_load(&app.set)) { memset(&app.set, 0, sizeof app.set); app.set.alarm[0] = (alarm_t){.h = 7, .days = 0x1F, .label = "WAKE UP"}; }
  app.set.resets++; hal_trim(app.set.trim); app.worn = true; app.tokens = 2 * TOKEN_DAY; app.tokens_at = hal_now(); app.partials = QUICK_PER_FULL; app.last_check = 0; plan_alarm();
  if (environment()) { if (hal_now() < cal_to(2026, 12, 1, 0, 0, 0)) { cal_from(cal_to(2027, 1, 1, 12, 0, 0), &app.edit); app.field = 0; app.screen = SC_CLOCK; app.ui_until = 0; if (!app.locked) show(true); } else if (!app.locked) home(true); }
  sleep_();
}
void app_event(const ev_t *e) {
  app.n_wake++; earn(); dst(); if (!environment()) { sleep_(); return; }
  uint32_t now = hal_now(); bool was = app.ring_left != 0; due(); bool fresh = !was && app.ring_left;
  switch (e->kind) {
  case EV_WAKE: if (app.ring_left && !fresh) ringing(); break;
  case EV_TURN: if (app.ring_left && !fresh && app.locked) snooze(); else if (!app.locked && !fresh && e->steps) turn(e->steps); break;
  case EV_PRESS: if (app.ring_left && !fresh && app.locked) { ring_done(); app.screen = SC_FACE; } else if (!app.locked && !fresh) press(); break;
  case EV_LIFT: case EV_MOVE: { bool woke = !app.worn; app.worn = true; if (!app.locked && (app.screen == SC_REST || (app.screen == SC_FACE && (woke || app.shown_min != now / 60)))) home(false); break; }
  case EV_STILL: app.worn = false; if (!app.locked && app.screen == SC_FACE) home(true); break;
  case EV_RX: if (app.link) link_rx(e->data, e->len); break;
  }
  now = hal_now();
  if (app.ui_until && now >= app.ui_until && !app.ring_left) { leave_edit(); if (!app.locked) home(false); else app.ui_until = 0; }
  if (!app.locked && !app.ring_left && app.screen == SC_FACE && (app.dirty || now >= app.next_tick)) show(app.partials >= FULL_ON_TICK);
  if (!app.locked && app.dirty && !app.ring_left) show(app.partials >= FULL_ON_TICK);
  if (now / DAY != app.last_draw / DAY && !app.ring_left) { store_save(&app.set); if (!app.locked && app.screen == SC_REST) show(true); else app.last_draw = now; }
  sleep_();
}
