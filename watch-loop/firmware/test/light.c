// A pretend phone screen shining on a pretend light sensor. How fast can it flash before the watch misreads it?
#include "fake.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static double u(void) { return rand() / (RAND_MAX + 1.0); }
static double gauss(void) { return sqrt(-2 * log(u() + 1e-12)) * cos(6.2831853 * u()); }
typedef struct { const char *name; double fps, late, rise_ms, pwm_hz, duty, leak, wobble, bright; } phone_t;
static const phone_t PH[] = {
  {"LCD, bright", 60, .01, 9, 0, 1, .05, 0, 1}, {"LCD, slow and dim", 60, .03, 18, 0, 1, .12, .1, .15}, {"OLED, 240 Hz dimming", 60, .02, 1, 240, .25, .02, 0, .3},
  {"OLED 120 Hz, very dim", 120, .02, 1, 480, .1, .1, .1, .06}, {"busy phone, drops frames", 60, .15, 9, 0, 1, .05, 0, .6}, {"room light leaking in", 60, .02, 6, 0, 1, .6, .3, .4}, {"90 Hz screen", 90, .02, 5, 0, 1, .05, 0, .8}, {"so bright it clips", 60, .02, 6, 0, 1, .1, 0, 4}};
// one attempt: send 'n' bytes of messages, return whether the watch now holds the right time and alarm
static bool attempt(const phone_t *p, double half, int tries) {
  uint32_t t0 = cal_to(2027, 1, 4, 6, 0, 0), want = cal_to(2027, 5, 6, 7, 8, 9); fake_reset(t0); ev(EV_TURN, 1); ev(EV_TURN, 2); ev(EV_PRESS, 0);
  uint8_t f[64] = {0xFF, 0xFF, 0xFF, 0x2D}, q[4] = {(uint8_t)want, (uint8_t)(want >> 8), (uint8_t)(want >> 16), (uint8_t)(want >> 24)}, a[] = {1, 6, 15, 31, 1, 'G', 'Y', 'M'}; size_t n = 4; n += msg(f + n, MSG_TIME, q, 4); n += msg(f + n, MSG_ALARM, a, sizeof a);
  static uint8_t lev[2048]; int m = 0; for (int i = 0; i < 4; i++) lev[m++] = 0; for (size_t i = 0; i < n; i++) for (int b = 7; b >= 0; b--) { int v = f[i] >> b & 1; lev[m++] = (uint8_t)!v; lev[m++] = (uint8_t)v; } for (int i = 0; i < 4; i++) lev[m++] = 0;
  double total = m * half * tries, frame = 1000 / p->fps, dt = 2 * (1 + (u() - .5) * .03), next = u() * frame, x = u(), y = 0, ph = u(), amb = p->leak * p->bright; int shown = 0; double phase = u() * half;
  for (double t = 0, s = 0; t < total; t += .25) {
    if (t >= next) { next += frame * (u() < p->late ? 2 : 1); shown = lev[(int)((t + phase) / half) % m]; }                                     // the page picks the level by the clock, but only a new frame can show it
    x += (shown - x) * (1 - exp(-.25 / (p->rise_ms / 2.2))); ph += p->pwm_hz * .00025; ph -= floor(ph); double lum = (p->pwm_hz && ph > p->duty ? 0 : x / p->duty) * p->bright;
    double light = lum + amb * (1 + p->wobble * sin(t / 1000 * 2 * 3.14159 * .7) + .1 * sin(t / 1000 * 2 * 3.14159 * 120)); y += (light - y) * (1 - exp(-.25 / 4.7));  // 4.7 ms filter on the board: 10 k and 470 nF
    if (t >= s) { s += dt; double c = y * 1500 + gauss() * 3; light_sample((uint16_t)(c < 0 ? 0 : c > 4095 ? 4095 : c), 2); if ((app.got & 0x82) == 0x82) break; }
  }
  uint32_t now = hal_now(); return (app.got & 0x82) == 0x82 && now >= want && now < want + 60 && app.set.alarm[1].h == 6 && app.set.alarm[1].mi == 15 && !strcmp(app.set.alarm[1].label, "GYM");
}
int main(int argc, char **argv) {
  int k = LIGHT_HALF, n = argc > 1 ? atoi(argv[1]) : 200; srand((unsigned)k + 1); double h = k;
  printf("{\"half_ms\":%.1f,\"bits_per_s\":%.1f", h, 500 / h); int wrong = 0; double worst1 = 100, worst3 = 100;
  for (size_t i = 0; i < sizeof PH / sizeof *PH; i++) { int one = 0, three = 0; for (int j = 0; j < n; j++) { one += attempt(&PH[i], h, 1); three += attempt(&PH[i], h, 3); } double a = 100. * one / n, b = 100. * three / n; if (a < worst1) worst1 = a; if (b < worst3) worst3 = b; printf(",\"%s\":[%.1f,%.1f]", PH[i].name, a, b); }
  // flicker with no message in it must never set anything
  for (int j = 0; j < 40; j++) { fake_reset(cal_to(2027, 1, 4, 6, 0, 0)); ev(EV_TURN, 1); ev(EV_TURN, 2); ev(EV_PRESS, 0); double v = 0; for (int i = 0; i < 20000; i++) { if (u() < .1) v = u() * 4000; light_sample((uint16_t)v, 4); } wrong += app.got != 0; }
  printf(",\"worst_one_pass\":%.1f,\"worst_three_passes\":%.1f,\"false_sets\":%d}\n", worst1, worst3, wrong); return wrong != 0;
}
