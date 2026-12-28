#include "fake.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifndef STEPS
#define STEPS 400000
#define GARBAGE 60000
#endif
static int fails, checks; static const char *what;
#define T(name) static void name(void)
#define CHECK(c) do { checks++; if (!(c)) { fails++; printf("  FAIL %s, line %d: %s\n", what, __LINE__, #c); } } while (0)
#define MON cal_to(2027, 1, 4, 6, 0, 0)                 // Monday 4 January 2027, 06:00
static void alarm_set(int i, int h, int m, int days) { alarm_t a = {.h = (uint8_t)h, .mi = (uint8_t)m, .days = (uint8_t)days, .on = 1}; app_set_alarm((uint8_t)i, &a); ev(EV_WAKE, 0); }
static void menu(int item) { ev(EV_TURN, 1); if (item) ev(EV_TURN, item); ev(EV_PRESS, 0); }
static void at(int h, int m) { cal_t c; cal_from(hal_now(), &c); uint32_t t = cal_to(c.y, c.mo, c.d, (uint8_t)h, (uint8_t)m, 0); if (t <= hal_now()) t += 86400; pass(t - F.watch + .5); }

T(calendar) {
  for (time_t t = 946684800; t < 4102444800; t += 86400 * 3 + 12347) { struct tm g; gmtime_r(&t, &g); cal_t c; cal_from((uint32_t)(t - 946684800), &c); if (c.y != g.tm_year + 1900 || c.mo != g.tm_mon + 1 || c.d != g.tm_mday || c.h != g.tm_hour || c.mi != g.tm_min || c.s != g.tm_sec || c.wd != (g.tm_wday + 6) % 7 || cal_to(c.y, c.mo, c.d, c.h, c.mi, c.s) != (uint32_t)(t - 946684800)) { CHECK(!"date differs from the C library"); return; } } checks++;
}
T(weekday_alarm) {
  fake_reset(MON); alarm_set(0, 7, 0, 0x1F); int rung = 0; for (int d = 0; d < 14; d++) { int b = F.buzz; at(7, 0); cal_t c; cal_from(hal_now(), &c); bool r = app.ring_left > 0; CHECK(r == (c.wd < 5)); if (r) { rung++; CHECK(F.buzz > b); CHECK(app.screen == SC_RING); ev(EV_PRESS, 0); CHECK(app.screen == SC_FACE && !app.ring_left); } } CHECK(rung == 10);
}
T(once_alarm_turns_off) { fake_reset(MON); alarm_set(2, 6, 30, 0); at(6, 30); CHECK(app.ring_left); ev(EV_PRESS, 0); CHECK(!app.set.alarm[2].on); pass(2 * 86400); CHECK(!app.ring_left); }
T(alarm_exact) { fake_reset(MON); alarm_set(0, 9, 41, 0x7F); pass(cal_to(2027, 1, 4, 9, 40, 59) - F.watch); CHECK(!app.ring_left); pass(1.5); CHECK(app.ring_left); }
T(snooze_then_missed) {
  fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); ev(EV_TURN, 1); CHECK(!app.ring_left && app.snooze_at); pass(9 * 60 + 1); CHECK(app.ring_left); pass(3 * 3600); CHECK(!app.ring_left && !app.snooze_at); CHECK(F.last_screen == SC_NOTE || app.screen == SC_FACE);
  fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); int b = F.buzz; pass(40 * 60); CHECK(app.screen == SC_NOTE); CHECK(shows("MISSED", 2, 1, 0, 0)); CHECK(F.buzz - b > 200); at(7, 0); CHECK(app.ring_left);
}
T(two_alarms_one_minute) { fake_reset(MON); alarm_set(0, 7, 0, 0); alarm_set(1, 7, 0, 0); at(7, 0); CHECK(app.ring_left); ev(EV_PRESS, 0); CHECK(!app.ring_left && !app.set.alarm[0].on && !app.set.alarm[1].on); }
T(alarm_and_timer_together) { fake_reset(MON + 3300); alarm_set(0, 7, 0, 0x7F); menu(1); CHECK(app.screen == SC_TIMER); CHECK(app.timer_min == 5); ev(EV_PRESS, 0); CHECK(app.timer_at == MON + 3600); pass(301); CHECK(app.ring_left && app.ring_alarm == 0); ev(EV_PRESS, 0); pass(2); CHECK(app.ring_left && app.ring_alarm == -1); ev(EV_PRESS, 0); pass(5); CHECK(!app.ring_left); }
T(timer_ignores_clock_change) { fake_reset(MON); menu(1); ev(EV_TURN, 5); ev(EV_PRESS, 0); uint32_t n = hal_now(); pass(60); uint32_t b = hal_now(); hal_set_time(n + 7200); app_clock_changed(b); ev(EV_WAKE, 0); CHECK(app.timer_min == 30); pass(29 * 60 - 3); CHECK(!app.ring_left); pass(5); CHECK(app.ring_left && app.ring_alarm == -1); }
T(spring_forward) {
  uint32_t two = cal_to(2027, 3, 14, 2, 0, 0); fake_reset(two - 3600); alarm_set(0, 2, 30, 0x7F); app.set.dst[0] = (dst_t){.at = two, .minutes = 60}; ev(EV_WAKE, 0); pass(3601); cal_t c; cal_from(hal_now(), &c); CHECK(c.h == 3); CHECK(app.ring_left); ev(EV_PRESS, 0); pass(84600 - 2); CHECK(!app.ring_left); pass(3); CHECK(app.ring_left);
}
T(autumn_back) {
  uint32_t two = cal_to(2027, 11, 7, 2, 0, 0); fake_reset(two - 3600); alarm_set(0, 1, 30, 0x7F); app.set.dst[0] = (dst_t){.at = two, .minutes = -60}; ev(EV_WAKE, 0); pass(1801); CHECK(app.ring_left); ev(EV_PRESS, 0); pass(1800); cal_t c; cal_from(hal_now(), &c); CHECK(c.h == 1 && c.mi < 2); pass(3700); CHECK(!app.ring_left); cal_from(hal_now(), &c); CHECK(c.h == 2); at(1, 30); CHECK(app.ring_left);
}
T(clock_set_back_keeps_alarms) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); ev(EV_PRESS, 0); uint32_t b = hal_now(); hal_set_time(b - 20 * 86400u); app_clock_changed(b); ev(EV_WAKE, 0); at(7, 0); CHECK(app.ring_left); }
T(face_is_true_on_a_lift) { fake_reset(MON); srand(3); for (int i = 0; i < 4000; i++) { pass(rand() % 900); ev(EV_LIFT, 0); if (app.screen == SC_FACE) CHECK(F.last_draw_min == hal_now() / 60); } }
T(rest_hides_the_time) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); ev(EV_STILL, 0); CHECK(app.screen == SC_REST); CHECK(shows("RESTING", 2, 1, 0, 0) && shows("07", 2, 1, 0, 0) && shows("00", 2, 1, 0, 0)); int n = F.quick + F.full; pass(3000); CHECK(F.quick + F.full == n); ev(EV_LIFT, 0); CHECK(app.screen == SC_FACE && F.last_draw_min == hal_now() / 60); }
T(never_six_quick_redraws) { fake_reset(MON); srand(5); for (int i = 0; i < 20000; i++) { pass(rand() % 400); ev((ev_kind)(rand() % 6), rand() % 5 - 2); } CHECK(F.worst_run <= 5); }
T(cold) {
  fake_reset(MON); alarm_set(0, 7, 0, 0x7F); F.temp = 14; pass(700); CHECK(app.locked && F.last_screen == SC_COLD); CHECK(shows("TOO COLD", 3, 1, 0, 0)); F.temp = -150; int n = F.quick + F.full, b = F.buzz; ev(EV_LIFT, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); at(7, 0); CHECK(F.buzz > b); CHECK(app.ring_left); ev(EV_PRESS, 0); CHECK(!app.ring_left); pass(5000); CHECK(F.quick + F.full == n); CHECK(F.cold_draws == 0); F.temp = 100; pass(700); CHECK(!app.locked && app.screen == SC_FACE && F.last_draw_min >= hal_now() / 60 - 10);
  F.temp = 495; pass(700); CHECK(app.locked && shows("TOO HOT", 3, 1, 0, 0));
}
T(cold_alarm_snooze) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); F.temp = -50; pass(700); at(7, 0); CHECK(app.ring_left); ev(EV_TURN, 1); CHECK(!app.ring_left && app.snooze_at); pass(541); CHECK(app.ring_left); ev(EV_PRESS, 0); F.temp = 200; pass(700); CHECK(app.screen == SC_FACE && !app.locked); }
T(flat_cell) { fake_reset(MON); F.mv = 2600; pass(3700); CHECK(app.cell_low == 1); F.mv = 2300; pass(4000); CHECK(app.dead && shows("CHANGE", 4, 1, 0, 0)); int n = F.quick + F.full; ev(EV_LIFT, 0); ev(EV_TURN, 2); alarm_set(0, 7, 0, 0x7F); int b = F.buzz; pass(864000); CHECK(F.quick + F.full == n); CHECK(F.buzz > b + 500); F.mv = 2950; pass(3700); CHECK(!app.dead && app.screen == SC_FACE); }
T(power_cut_while_saving) {
  int kept = 0, moved = 0; for (int cut = 0; cut < 420; cut++) { fake_reset(MON); app.set.alarm[1] = (alarm_t){.h = 5, .mi = 55, .on = 1, .days = 1}; CHECK(store_save(&app.set)); app.set.alarm[1].h = 9; F.cut = cut; (void)store_save(&app.set); F.cut = -1; app_start(); int h = app.set.alarm[1].h; CHECK(app.set.alarm[1].mi == 55 && (h == 5 || h == 9)); if (h == 5) kept++; else moved++; } CHECK(kept > 0 && moved > 0);
}
T(garbage_flash) { srand(9); for (int i = 0; i < 300; i++) { fake_reset(MON); for (int s = 0; s < 2; s++) for (int k = 0; k < 1024; k++) F.nv[s][k] = (uint8_t)rand(); app_start(); CHECK(app.set.alarm[0].h == 7 && !app.set.alarm[0].on); } }
static void phone(void) { menu(2); CHECK(app.screen == SC_PHONE && F.link); F.ntx = 0; }
T(phone_sets_things) {
  uint8_t f[128], p[80]; fake_reset(MON); uint32_t t = MON + 12345; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); size_t n = msg(f, MSG_TIME, p, 4); rx(f, n); CHECK(hal_now() < MON + 5);                       // ignored: the phone screen is not open
  phone(); rx(f, n); CHECK(hal_now() == t); CHECK(F.ntx == 6 && F.tx[1] == MSG_ACK && F.tx[3] == MSG_TIME);
  uint8_t a[] = {3, 6, 45, 0x1F, 1, 'G', 'Y', 'M'}; F.ntx = 0; rx(f, msg(f, MSG_ALARM, a, sizeof a)); CHECK(app.set.alarm[3].h == 6 && !strcmp(app.set.alarm[3].label, "GYM")); at(6, 45); CHECK(app.ring_left && app.ring_alarm == 3 && shows("GYM", 3, 0, 0, 0)); ev(EV_PRESS, 0);
  phone(); uint8_t bad[] = {3, 25, 45, 0x1F, 1}; rx(f, msg(f, MSG_ALARM, bad, 5)); CHECK(F.tx[1] == MSG_ERR && app.set.alarm[3].h == 6);
  F.ntx = 0; n = msg(f, MSG_ALARM, a, sizeof a); f[5] ^= 1; rx(f, n); CHECK(F.tx[1] == MSG_ERR && app.set.alarm[3].h == 6);
  F.ntx = 0; rx(f, msg(f, MSG_HELLO, p, 0)); CHECK(F.ntx == 21 && F.tx[1] == MSG_STATUS && F.tx[3] == FW_VERSION);
  memcpy(p, "\5HELLOTHE QUICK BROWN FOX JUMPS", 31); rx(f, msg(f, MSG_NOTE, p, 31)); CHECK(app.screen == SC_NOTE && shows("HELLO", 2, 1, 0, 0) && shows("THE QUICK", 2, 1, 0, 0) && shows("BROWN FOX", 2, 1, 0, 0) && shows("JUMPS", 2, 1, 0, 0) && !F.link);
  ev(EV_PRESS, 0); CHECK(app.screen == SC_FACE); phone(); pass(200); CHECK(!F.link && app.screen == SC_FACE);
}
T(learns_its_own_drift) {
  for (int ppm = -60; ppm <= 60; ppm += 20) { fake_reset(MON); F.ppm = ppm; double err = 0; for (int k = 0; k < 4; k++) { pass(30 * 86400.0); phone(); double truth = MON + F.real; err = F.watch - truth; uint32_t t = (uint32_t)(truth + .5); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); ev(EV_PRESS, 0); } CHECK(err < 3 && err > -3); CHECK(abs(F.trim + ppm * 10) < 15); }
}
T(time_zone_is_not_drift) { fake_reset(MON); for (int k = 0; k < 3; k++) { pass(20 * 86400.0); phone(); uint32_t t = (uint32_t)(MON + F.real + .5) + (k == 1 ? 9u * 3600u : 0); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); ev(EV_PRESS, 0); } CHECK(abs(app.set.trim) < 15); }
T(phone_garbage) { fake_reset(MON); srand(11); uint8_t f[140], p[100]; for (int i = 0; i < GARBAGE; i++) { if (!app.link && app.screen != SC_RING && !app.locked) { ev(EV_WAKE, 0); while (app.screen != SC_FACE) { ev(EV_PRESS, 0); pass(400); } menu(2); } int n = rand() % 97; for (int k = 0; k < n; k++) p[k] = (uint8_t)rand(); size_t z = msg(f, (uint8_t)(rand() % 10), p, (uint8_t)(n > 95 ? 95 : n)); if (rand() % 4 == 0) f[rand() % (int)z] ^= (uint8_t)(1 << rand() % 8); rx(f, z); for (int a = 0; a < N_ALARMS; a++) if (app.set.alarm[a].h > 23 || app.set.alarm[a].mi > 59) { CHECK(!"bad alarm accepted"); return; } } checks++; }
T(panel_unplugged) { fake_reset(MON); F.panel_ok = false; pass(700); ev(EV_LIFT, 0); CHECK(app.dirty); F.panel_ok = true; pass(700); CHECK(!app.dirty && F.last_screen == SC_FACE); }
T(set_clock_by_knob) { fake_reset(0); CHECK(app.screen == SC_MENU && shows("SET THE", 2, 1, 0, 0) && shows("TIME", 2, 1, 0, 0)); ev(EV_TURN, 1); pass(60); CHECK(app.screen == SC_MENU); ev(EV_TURN, 1); ev(EV_PRESS, 0); CHECK(app.screen == SC_CLOCK); ev(EV_TURN, 3); ev(EV_PRESS, 0); ev(EV_TURN, -5); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, -1); ev(EV_PRESS, 0); ev(EV_PRESS, 0); cal_t c; cal_from(hal_now(), &c); CHECK(c.y == 2028 && c.mo == 2 && c.d == 29 && c.h == 15 && c.mi == 55); CHECK(app.screen == SC_FACE); }
T(edit_left_alone_is_undone) { fake_reset(MON); menu(0); ev(EV_PRESS, 0); CHECK(app.screen == SC_ALARM); ev(EV_TURN, 4); CHECK(app.draft.h == 11 && app.set.alarm[0].h == 7); pass(60); CHECK(app.screen == SC_FACE && app.set.alarm[0].h == 7 && !app.set.alarm[0].on); }
T(alarm_by_knob) { fake_reset(MON); menu(0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, 6); ev(EV_PRESS, 0); ev(EV_TURN, 20); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_PRESS, 0); ev(EV_PRESS, 0); CHECK(app.screen == SC_ALARMS); alarm_t a = app.set.alarm[1]; CHECK(a.on && a.h == 6 && a.mi == 20 && a.days == 0x1F); pass(1201); CHECK(app.ring_left); app_start(); CHECK(app.set.alarm[1].h == 6); }
T(years_of_random_use) {
  fake_reset(MON); srand(21); int drops = 0; for (int i = 0; i < STEPS; i++) { int r = rand() % 100; if (r < 55) pass(rand() % 7200); else if (r < 57) { F.temp = rand() % 700 - 150; drops += F.temp < 0; } else ev((ev_kind)(rand() % 6), rand() % 9 - 4); CHECK(app.dead || F.wake > 0); CHECK(app.pick <= N_ALARMS && app.set.alarm[0].h < 24 && app.edit.mo <= 12); if (fails > 5) return; } CHECK(F.cold_draws <= drops);                // at most one drawing per sudden plunge, the one that hides the time CHECK(F.worst_run <= 5);
}
// ---- one test for each fault the outside review found ----
static int heard(double s) {                                // counts rings, stopping each one. Hops from one wake-up to the next
  int n = 0; double end = F.real + s; bool was = app.ring_left;
  while (F.real < end) { double d = F.wake > F.watch ? F.wake - F.watch + .01 : .01; pass(d < end - F.real ? d : end - F.real); if (!was && app.ring_left) { n++; pass(1); ev(EV_PRESS, 0); } was = app.ring_left; }
  return n;
}
T(timer_ending_just_before_an_alarm) { fake_reset(MON + 3200); alarm_set(0, 7, 0, 0x7F); app.timer_at = MON + 3570; ev(EV_WAKE, 0); pass(372); CHECK(app.ring_left && app.ring_alarm == -1); pass(40); ev(EV_PRESS, 0); pass(3); CHECK(app.ring_left && app.ring_alarm == 0); }
T(sync_across_the_alarm_minute) { for (int d = -12; d <= 12; d++) for (int off = -8; off <= 8; off += 4) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); int b = F.buzz; pass(3600 + d - 20); ev(EV_TURN, 1); ev(EV_TURN, 2); ev(EV_PRESS, 0); int n = heard(20); if (app.link) { uint32_t t = hal_now() + (uint32_t)off; uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); uint8_t a[] = {0, 7, 0, 0x7F, 1}; rx(f, msg(f, MSG_ALARM, a, 5)); if (app.ring_left) { n++; ev(EV_PRESS, 0); } } n += heard(120); CHECK(n == 1); CHECK(F.buzz > b); } }
T(snooze_survives_other_rings) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); alarm_set(1, 7, 5, 0x7F); at(7, 0); ev(EV_TURN, 1); CHECK(app.snooze_at == MON + 3600 + 540); at(7, 5); CHECK(app.ring_left && app.ring_alarm == 1); ev(EV_PRESS, 0); at(7, 9); CHECK(app.ring_left && app.ring_alarm == 0); }
T(reset_near_an_alarm) { for (int d = -3; d <= 3; d++) { fake_reset(MON); alarm_set(0, 7, 0, 0); at(7, 0); if (d < 0) { fake_reset(MON); alarm_set(0, 7, 0, 0); pass(3600 + d); F.wake = 0; F.watch += 4; F.real += 4; } else pass(d); app_start(); CHECK(heard(60) == 1); CHECK(!app.set.alarm[0].on); app_start(); CHECK(heard(7200) == 0); } fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); ev(EV_TURN, 1); pass(60); app_start(); CHECK(heard(30) == 1); }
T(moving_arm_does_not_silence_it) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); int b = F.buzz; for (int i = 0; i < 50; i++) { pass(1); ev(EV_LIFT, 0); } CHECK(F.buzz - b > 60); }
T(clock_set_past_a_change) { uint32_t two = cal_to(2027, 3, 14, 2, 0, 0); fake_reset(two - 86400); app.set.dst[0] = (dst_t){.at = two, .minutes = 60}; uint32_t b = hal_now(); hal_set_time(cal_to(2027, 4, 1, 12, 0, 0)); app_clock_changed(b); ev(EV_WAKE, 0); pass(10); cal_t c; cal_from(hal_now(), &c); CHECK(c.h == 12); }
T(every_alarm_in_the_lost_hour) { uint32_t two = cal_to(2027, 3, 14, 2, 0, 0); fake_reset(two - 3600); alarm_set(0, 2, 0, 0x7F); alarm_set(1, 2, 15, 0x7F); alarm_set(2, 2, 45, 0x7F); app.set.dst[0] = (dst_t){.at = two, .minutes = 60}; ev(EV_WAKE, 0); CHECK(heard(3700) == 3); CHECK(heard(3600 * 20) == 0); }
T(never_shows_an_unset_time) { fake_reset(0); for (int i = 0; i < 300; i++) { ev((ev_kind)(i % 6), 1); pass(i * 7 % 50); CHECK(app.screen != SC_FACE && app.screen != SC_REST); if (!app_unset()) fake_reset(0); } }
T(one_bad_cell_reading) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); pass(100); F.mv = 2200; ev(EV_WAKE, 0); app.last_check = 0; ev(EV_WAKE, 0); F.mv = 2950; at(7, 0); CHECK(app.ring_left && !app.dead); }
T(alarm_due_while_editing) { fake_reset(MON + 3570); alarm_set(0, 7, 0, 0); menu(0); ev(EV_PRESS, 0); CHECK(app.screen == SC_ALARM); ev(EV_TURN, 2); pass(31); CHECK(app.ring_left); ev(EV_PRESS, 0); CHECK(!app.set.alarm[0].on && app.set.alarm[0].h == 7); CHECK(heard(2 * 86400) == 0); }
T(alarm_set_for_a_minute_ago) { fake_reset(MON); pass(600); alarm_set(0, 6, 5, 0x7F); CHECK(heard(3600) == 0); at(6, 5); CHECK(app.ring_left); }
T(time_zone_change_starts_afresh) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); uint32_t b = hal_now(); hal_set_time(b + 3 * 3600); app_clock_changed(b); ev(EV_WAKE, 0); CHECK(heard(3600) == 0); at(7, 0); CHECK(app.ring_left); ev(EV_PRESS, 0); b = hal_now(); hal_set_time(b - 30 * 60 - 60); app_clock_changed(b); ev(EV_WAKE, 0); pass(60); CHECK(!app.ring_left); }
T(cold_closes_the_phone_link) { fake_reset(MON); phone(); F.temp = -50; pass(5); ev(EV_WAKE, 0); CHECK(app.locked && !F.link && !app.link); }
T(cold_keeps_a_missed_alarm) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); pass(2400); CHECK(app.screen == SC_NOTE); F.temp = -20; pass(700); F.temp = 200; pass(700); CHECK(app.screen == SC_NOTE && shows("MISSED", 2, 1, 0, 0)); }
T(cold_timer_stops) { fake_reset(MON); menu(1); ev(EV_PRESS, 0); F.temp = -20; pass(301); CHECK(app.ring_left && app.locked); ev(EV_TURN, 1); CHECK(heard(3600) == 0); }
T(resting_in_the_cold_draws_nothing) { fake_reset(MON); ev(EV_STILL, 0); int n = F.quick + F.full; F.temp = -100; pass(90000); CHECK(F.quick + F.full == n && F.cold_draws == 0); }
T(dead_panel_is_not_hammered) { fake_reset(MON); F.panel_ok = false; ev(EV_LIFT, 0); uint32_t n = app.n_wake; pass(86400); CHECK(app.n_wake - n < 400); }
T(switching_off_ends_the_snooze) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); ev(EV_TURN, 1); alarm_t a = app.set.alarm[0]; a.on = 0; app_set_alarm(0, &a); CHECK(heard(3600) == 0); }
T(note_stays_an_hour) { fake_reset(MON); phone(); uint8_t f[80]; rx(f, msg(f, MSG_NOTE, (const uint8_t *)"\2HIBUY MILK", 11)); pass(1800); CHECK(app.screen == SC_NOTE); pass(2000); CHECK(app.screen == SC_FACE); }
T(long_gap_does_not_mislead_the_trim) { fake_reset(MON); F.ppm = 20; pass(1); phone(); uint32_t t = hal_now(); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); ev(EV_PRESS, 0); pass(300 * 86400.0); phone(); t = (uint32_t)(MON + F.real); for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); CHECK(app.set.trim == 0); }
T(moon_matches_known_dates) {                                // eclipses: at a solar one the moon is new, at a lunar one full
  static const struct { int y, m, d, h, full; } E[] = {{2017, 8, 21, 18, 0}, {2024, 4, 8, 18, 0}, {2026, 8, 12, 18, 0}, {2027, 8, 2, 10, 0}, {2022, 11, 8, 11, 1}, {2025, 3, 14, 7, 1}, {2045, 8, 12, 18, 0}};
  for (size_t i = 0; i < sizeof E / sizeof *E; i++) { int a = moon_age(cal_to((uint16_t)E[i].y, (uint8_t)E[i].m, (uint8_t)E[i].d, (uint8_t)E[i].h, 0, 0)), off = E[i].full ? a - 500 : a > 500 ? a - 1000 : a; CHECK(off > -26 && off < 26); }
}
T(windows_stay_clear) {                                      // nothing that must be read may sit under the steel: the ring round the porthole, or the panel round the pill
  for (int pass_ = 0; pass_ < 40; pass_++) { fake_reset(MON + pass_ * 1000003u); alarm_set(0, (pass_ * 7) % 24, (pass_ * 13) % 60, 0x7F); if (app.ring_left) ev(EV_PRESS, 0); for (int s = SC_FACE; s <= SC_FAULT; s++) { app.screen = (screen_t)s; app.pick = (uint8_t)(pass_ % 7 % (s == SC_ALARM ? 6 : 7)); app.field = (uint8_t)(pass_ % 6); app.ring_alarm = (int8_t)(pass_ % 7 - 1); app.edit.y = 2027; app.edit.mo = 12; app.edit.d = 28; app.timer_min = 599; app.snooze_at = 0; app.got = (uint8_t)(pass_ % 2 ? 0xBF : 0); draw_screen(); long bad = 0;
      for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { bool ink = !(app.fb[y * 25 + x / 8] >> (7 - x % 8) & 1); if (!ink) continue; int dx = x - 157, dy = y - 46, d = dx * dx + dy * dy; bool ring_ = d > 37 * 37 && d < 41 * 41, panel = x < 50 && y > 106, slot = x >= 11 && x <= 36 && y >= 121 && y <= 187; if (ring_ || (panel && !slot)) bad++; } CHECK(!bad); } }
}
T(press_shows_the_time) { fake_reset(MON); pass(180); CHECK(F.last_draw_min != hal_now() / 60); ev(EV_PRESS, 0); CHECK(F.last_draw_min == hal_now() / 60); }
T(same_settings_spare_the_flash) { fake_reset(MON); alarm_t a = {.h = 6, .mi = 1, .on = 1, .days = 1}; app_set_alarm(3, &a); uint8_t k[2][1024]; memcpy(k, F.nv, sizeof k); for (int i = 0; i < 9; i++) app_set_alarm(3, &a); CHECK(!memcmp(k, F.nv, sizeof k)); }
int main(int argc, char **argv) {
  struct { const char *n; void (*f)(void); } L[] = {
#define R(x) {#x, x}
    R(calendar), R(weekday_alarm), R(once_alarm_turns_off), R(alarm_exact), R(snooze_then_missed), R(two_alarms_one_minute), R(alarm_and_timer_together), R(timer_ignores_clock_change), R(spring_forward), R(autumn_back), R(clock_set_back_keeps_alarms), R(face_is_true_on_a_lift), R(rest_hides_the_time), R(never_six_quick_redraws), R(cold), R(cold_alarm_snooze), R(flat_cell), R(power_cut_while_saving), R(garbage_flash), R(phone_sets_things), R(learns_its_own_drift), R(time_zone_is_not_drift), R(phone_garbage), R(panel_unplugged), R(set_clock_by_knob), R(edit_left_alone_is_undone), R(alarm_by_knob), R(timer_ending_just_before_an_alarm), R(sync_across_the_alarm_minute), R(snooze_survives_other_rings), R(reset_near_an_alarm), R(moving_arm_does_not_silence_it), R(clock_set_past_a_change), R(every_alarm_in_the_lost_hour), R(never_shows_an_unset_time), R(one_bad_cell_reading), R(alarm_due_while_editing), R(alarm_set_for_a_minute_ago), R(time_zone_change_starts_afresh), R(cold_closes_the_phone_link), R(cold_keeps_a_missed_alarm), R(cold_timer_stops), R(resting_in_the_cold_draws_nothing), R(dead_panel_is_not_hammered), R(switching_off_ends_the_snooze), R(note_stays_an_hour), R(long_gap_does_not_mislead_the_trim), R(moon_matches_known_dates), R(windows_stay_clear), R(press_shows_the_time), R(same_settings_spare_the_flash), R(years_of_random_use)};
  int n = 0; for (size_t i = 0; i < sizeof L / sizeof *L; i++) { bool lengthy = !strcmp(L[i].n, "years_of_random_use"); if (argc > 1 && (!strcmp(argv[1], "short") ? lengthy : strcmp(argv[1], L[i].n))) continue; what = L[i].n; int f0 = fails; L[i].f(); n++; printf("%s %s\n", fails == f0 ? "ok  " : "FAIL", what); }
  printf("%d tests, %d checks, %d failed\n", n, checks, fails); return fails != 0;
}
