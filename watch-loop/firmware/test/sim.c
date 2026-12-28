// Lives with the watch for years and reports what it cost. Prints one JSON line per kind of wearer.
#include "fake.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static double u(void) { return rand() / (RAND_MAX + 1.0); }
int main(int argc, char **argv) {
  static const struct { const char *name; int lifts, alarms, turns, phone_days, desk; } P[] = {{"light", 80, 1, 2, 30, 0}, {"typical", 160, 1, 5, 7, 0}, {"heavy", 350, 3, 12, 1, 0}, {"never taken off", 200, 1, 5, 7, 1}};
  for (size_t k = 0; k < sizeof P / sizeof *P; k++) {
    if (argc > 1 && (size_t)atoi(argv[1]) != k) continue;
    srand(4); uint32_t t0 = cal_to(2027, 1, 4, 0, 0, 0); fake_reset(t0); F.ppm = 12; int years = 5; long stale = 0, looks = 0; double start = F.real;
    for (int i = 0; i < P[k].alarms; i++) app.set.alarm[i] = (alarm_t){.h = (uint8_t)(6 + i * 3), .mi = 30, .days = 0x1F, .on = 1}; app_clock_changed(hal_now()); ev(EV_WAKE, 0);
    for (int d = 0; d < 365 * years; d++) {
      double wake = 6.4 + u() * .8, bed = wake + 16.2 + u() * .8; if (!P[k].desk) ev(EV_STILL, 0); double t = 0; int n = P[k].lifts, turns = P[k].turns; double step = (bed - wake) / n;
      for (int i = 0; i < n; i++) { double at_ = wake + step * (i + u()); if (at_ * 3600 > t) { pass(at_ * 3600 - t); t = at_ * 3600; } if (app.ring_left) ev(EV_PRESS, 0); ev(EV_LIFT, 0); if (app.screen == SC_FACE) { looks++; if (F.last_draw_min != hal_now() / 60) stale++; } if (i % (n / turns + 1) == 5) { ev(EV_TURN, 1); ev(EV_TURN, 1); ev(EV_TURN, -1); } }
      if (d % P[k].phone_days == P[k].phone_days / 2) { ev(EV_TURN, 1); ev(EV_TURN, 2); ev(EV_PRESS, 0); if (app.screen == SC_PHONE) { uint32_t tt = (uint32_t)(t0 + F.real + .5); uint8_t f[16], p[4]; for (int i = 0; i < 4; i++) p[i] = (uint8_t)(tt >> 8 * i); rx(f, msg(f, MSG_TIME, p, 4)); } }
      pass(86400 - t);
    }
    double days = (F.real - start) / 86400; printf("{\"name\":\"%s\",\"lifts\":%d,\"quick\":%.1f,\"full\":%.1f,\"pulses\":%.1f,\"wakes\":%.1f,\"phone_s\":%.1f,\"stale\":%ld,\"looks\":%ld,\"redraws5y\":%.0f,\"clock_error_s\":%.1f}\n", P[k].name, P[k].lifts, F.quick / days, F.full / days, F.buzz / days, app.n_wake / days, app.n_link_s / days, stale, looks, (F.quick + F.full) / days * 1826, F.watch - (t0 + F.real));
  }
}
