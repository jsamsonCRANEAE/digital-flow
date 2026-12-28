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
static void alarm_set(int i, int h, int m, int days) { app.set.alarm[i] = (alarm_t){.h = (uint8_t)h, .mi = (uint8_t)m, .days = (uint8_t)days, .on = 1}; app_clock_changed(hal_now()); ev(EV_WAKE, 0); }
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
  fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); int b = F.buzz; pass(40 * 60); CHECK(app.screen == SC_NOTE); CHECK(shows("MISSED ALARM", 2, 1, 0, 0)); CHECK(F.buzz - b > 200); at(7, 0); CHECK(app.ring_left);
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
T(clock_set_back_keeps_alarms) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); at(7, 0); ev(EV_PRESS, 0); uint32_t b = hal_now(); hal_set_time(b - 40 * 86400u); app_clock_changed(b); ev(EV_WAKE, 0); at(7, 0); CHECK(app.ring_left); }
T(face_is_true_on_a_lift) { fake_reset(MON); srand(3); for (int i = 0; i < 4000; i++) { pass(rand() % 900); ev(EV_LIFT, 0); if (app.screen == SC_FACE) CHECK(F.last_draw_min == hal_now() / 60); } }
T(rest_hides_the_time) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); ev(EV_STILL, 0); CHECK(app.screen == SC_REST); CHECK(shows("RESTING", 2, 1, 0, 0) && shows("07:00", 3, 1, 0, 0)); int n = F.quick + F.full; pass(3000); CHECK(F.quick + F.full == n); ev(EV_LIFT, 0); CHECK(app.screen == SC_FACE && F.last_draw_min == hal_now() / 60); }
T(never_six_quick_redraws) { fake_reset(MON); srand(5); for (int i = 0; i < 20000; i++) { pass(rand() % 400); ev((ev_kind)(rand() % 6), rand() % 5 - 2); } CHECK(F.worst_run <= 5); }
T(cold) {
  fake_reset(MON); alarm_set(0, 7, 0, 0x7F); F.temp = 14; pass(700); CHECK(app.locked && F.last_screen == SC_COLD); CHECK(shows("TOO COLD", 3, 1, 0, 0)); F.temp = -150; int n = F.quick + F.full, b = F.buzz; ev(EV_LIFT, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); at(7, 0); CHECK(F.buzz > b); CHECK(app.ring_left); ev(EV_PRESS, 0); CHECK(!app.ring_left); pass(5000); CHECK(F.quick + F.full == n); CHECK(F.cold_draws == 0); F.temp = 100; pass(700); CHECK(!app.locked && app.screen == SC_FACE && F.last_draw_min >= hal_now() / 60 - 10);
  F.temp = 495; pass(700); CHECK(app.locked && shows("TOO HOT", 3, 1, 0, 0));
}
T(cold_alarm_snooze) { fake_reset(MON); alarm_set(0, 7, 0, 0x7F); F.temp = -50; pass(700); at(7, 0); CHECK(app.ring_left); ev(EV_TURN, 1); CHECK(!app.ring_left && app.snooze_at); pass(541); CHECK(app.ring_left); ev(EV_PRESS, 0); F.temp = 200; pass(700); CHECK(app.screen == SC_FACE && !app.locked); }
T(flat_cell) { fake_reset(MON); F.mv = 2600; pass(3700); CHECK(app.cell_low == 1); F.mv = 2300; pass(4000); CHECK(app.dead && shows("CHANGE", 4, 1, 0, 0)); int n = F.quick + F.full; ev(EV_LIFT, 0); ev(EV_TURN, 2); pass(864000); CHECK(F.quick + F.full == n); CHECK(F.wake == 0); F.mv = 2950; app_start(); CHECK(app.screen == SC_FACE); }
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
  memcpy(p, "\5HELLOTHE QUICK BROWN FOX JUMPS", 31); rx(f, msg(f, MSG_NOTE, p, 31)); CHECK(app.screen == SC_NOTE && shows("HELLO", 2, 1, 0, 0) && shows("THE QUICK BROWN", 2, 1, 0, 0) && shows("FOX JUMPS", 2, 1, 0, 0) && !F.link);
  ev(EV_PRESS, 0); CHECK(app.screen == SC_FACE); phone(); pass(200); CHECK(!F.link && app.screen == SC_FACE);
}
T(learns_its_own_drift) {
  for (int ppm = -60; ppm <= 60; ppm += 20) { fake_reset(MON); F.ppm = ppm; double err = 0; for (int k = 0; k < 4; k++) { pass(30 * 86400.0); phone(); double truth = MON + F.real; err = F.watch - truth; uint32_t t = (uint32_t)(truth + .5); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); ev(EV_PRESS, 0); } CHECK(err < 3 && err > -3); CHECK(abs(F.trim + ppm * 10) < 15); }
}
T(time_zone_is_not_drift) { fake_reset(MON); for (int k = 0; k < 3; k++) { pass(20 * 86400.0); phone(); uint32_t t = (uint32_t)(MON + F.real + .5) + (k == 1 ? 9u * 3600u : 0); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(t >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); ev(EV_PRESS, 0); } CHECK(abs(app.set.trim) < 15); }
T(phone_garbage) { fake_reset(MON); srand(11); uint8_t f[140], p[100]; for (int i = 0; i < GARBAGE; i++) { if (!app.link && app.screen != SC_RING && !app.locked) { ev(EV_WAKE, 0); while (app.screen != SC_FACE) { ev(EV_PRESS, 0); pass(400); } menu(2); } int n = rand() % 97; for (int k = 0; k < n; k++) p[k] = (uint8_t)rand(); size_t z = msg(f, (uint8_t)(rand() % 10), p, (uint8_t)(n > 95 ? 95 : n)); if (rand() % 4 == 0) f[rand() % (int)z] ^= (uint8_t)(1 << rand() % 8); rx(f, z); for (int a = 0; a < N_ALARMS; a++) if (app.set.alarm[a].h > 23 || app.set.alarm[a].mi > 59) { CHECK(!"bad alarm accepted"); return; } } checks++; }
T(panel_unplugged) { fake_reset(MON); F.panel_ok = false; pass(700); ev(EV_LIFT, 0); CHECK(app.dirty); F.panel_ok = true; pass(700); CHECK(!app.dirty && F.last_screen == SC_FACE); }
T(set_clock_by_knob) { fake_reset(0); CHECK(app.screen == SC_CLOCK); ev(EV_TURN, 3); ev(EV_PRESS, 0); ev(EV_TURN, -5); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, -1); ev(EV_PRESS, 0); ev(EV_PRESS, 0); cal_t c; cal_from(hal_now(), &c); CHECK(c.y == 2028 && c.mo == 2 && c.d == 29 && c.h == 15 && c.mi == 55); CHECK(app.screen == SC_FACE); }
T(edit_left_alone_is_undone) { fake_reset(MON); menu(0); ev(EV_PRESS, 0); CHECK(app.screen == SC_ALARM); ev(EV_TURN, 4); CHECK(app.set.alarm[0].h == 11); pass(60); CHECK(app.screen == SC_FACE && app.set.alarm[0].h == 7 && !app.set.alarm[0].on); }
T(alarm_by_knob) { fake_reset(MON); menu(0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_TURN, 6); ev(EV_PRESS, 0); ev(EV_TURN, 20); ev(EV_PRESS, 0); ev(EV_TURN, 1); ev(EV_PRESS, 0); ev(EV_PRESS, 0); ev(EV_PRESS, 0); CHECK(app.screen == SC_ALARMS); alarm_t a = app.set.alarm[1]; CHECK(a.on && a.h == 6 && a.mi == 20 && a.days == 0x1F); pass(1201); CHECK(app.ring_left); app_start(); CHECK(app.set.alarm[1].h == 6); }
T(years_of_random_use) {
  fake_reset(MON); srand(21); int drops = 0; for (int i = 0; i < STEPS; i++) { int r = rand() % 100; if (r < 55) pass(rand() % 7200); else if (r < 57) { F.temp = rand() % 700 - 150; drops += F.temp < 0; } else ev((ev_kind)(rand() % 6), rand() % 9 - 4); CHECK(app.dead || F.wake > 0); CHECK(app.pick <= N_ALARMS && app.set.alarm[0].h < 24 && app.edit.mo <= 12); if (fails > 5) return; } CHECK(F.cold_draws <= drops);                // at most one drawing per sudden plunge, the one that hides the time CHECK(F.worst_run <= 5);
}
int main(int argc, char **argv) {
  struct { const char *n; void (*f)(void); } L[] = {
#define R(x) {#x, x}
    R(calendar), R(weekday_alarm), R(once_alarm_turns_off), R(alarm_exact), R(snooze_then_missed), R(two_alarms_one_minute), R(alarm_and_timer_together), R(timer_ignores_clock_change), R(spring_forward), R(autumn_back), R(clock_set_back_keeps_alarms), R(face_is_true_on_a_lift), R(rest_hides_the_time), R(never_six_quick_redraws), R(cold), R(cold_alarm_snooze), R(flat_cell), R(power_cut_while_saving), R(garbage_flash), R(phone_sets_things), R(learns_its_own_drift), R(time_zone_is_not_drift), R(phone_garbage), R(panel_unplugged), R(set_clock_by_knob), R(edit_left_alone_is_undone), R(alarm_by_knob), R(years_of_random_use)};
  int n = 0; for (size_t i = 0; i < sizeof L / sizeof *L; i++) { if (argc > 1 && strcmp(argv[1], L[i].n)) continue; what = L[i].n; int f0 = fails; L[i].f(); n++; printf("%s %s\n", fails == f0 ? "ok  " : "FAIL", what); }
  printf("%d tests, %d checks, %d failed\n", n, checks, fails); return fails != 0;
}
