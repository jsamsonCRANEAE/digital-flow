// The hardware layer on a PC: the real drivers, the real loop and the real core, on pretend parts (port_sim.c) in pretend time. `make port-test`
#include "../port/parts.h"
#include "../core/watch.h"
#include "port_sim.h"
#include <math.h>
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
static int fails, checks; static char at_[120];                                       // at_: which case, for a failure to name
#define CHECK(c) do { checks++; if (!(c)) { fails++; if (fails < 9) printf("  FAIL %s:%d at %.3f s: %s  %s\n", __func__, __LINE__, S.us / 1e6, #c, at_); } } while (0)

// ---- the chip ----
static struct { uint32_t base, alarm, flags, skew; bool int1, int2, busy, link; uint16_t ring[2048]; uint32_t put, got; double next_light, looked, asleep, stop; int trim, sleeps; uint32_t fed; } C;
static struct { char out[20000]; int n; char keys[8]; int k; const char *plan; bool listening, stop, waking, sda_low, scl_low, loose1, loose2, never_stops, dark, no_factory, no_crystal, bad_flash; chip_t chip; uint32_t hz; double turn_at, cover_at; } Z;
static void (*world)(void); static double light_at(void); static uint16_t mv = 2950; static int16_t deg = 250;
static void look(void) {                                                              // what the outside does, and which lines that moves
  if (world) world();
  sim_wrist(); C.looked = S.us; bool a = sim_int1(), b = sim_int2(), z = sim_busy(); if ((a && !C.int1) || (b && !C.int2)) C.flags |= F_MOTION; if (C.busy && !z) C.flags |= F_BUSY; C.int1 = a; C.int2 = b; C.busy = z;
  if (C.alarm && hal_now() >= C.alarm) { C.flags |= F_ALARM; C.alarm = 0; }
  while (C.link && S.us >= C.next_light) { C.next_light += 2014; C.flags |= F_TICK; if (C.put - C.got < 2048) C.ring[C.put++ & 2047] = (uint16_t)light_at(); else sim_err("light samples lost"); }
}
static void pass_us(double us) { S.us += us; if (S.us - C.looked > 1000) look(); }
uint32_t bus_ticks(void) { return (uint32_t)(uint64_t)(S.us * 1024 / 1e6) + 0xFFFF0000u; }     // wraps after a minute, to prove that is harmless
uint32_t hal_now(void) { return C.base + (uint32_t)(S.us / 1e6); }
void hal_set_time(uint32_t t) { C.base = t - (uint32_t)(S.us / 1e6); }
void hal_trim(int16_t p) { C.trim = p; }
void bus_us(uint32_t us) { pass_us(us); }
uint32_t bus_flags(void) { uint32_t f = C.flags; C.flags = 0; return f; }
void bus_sleep(uint32_t t) {
  double end = S.us + fmin(t, 60 * 1024) * 1e6 / 1024; if (C.stop > S.us && C.stop < end) end = C.stop; C.sleeps++; if (Z.stop && !Z.listening && !C.link && !Z.never_stops) Z.waking = true;
  if (C.flags) pass_us(5); while (!C.flags && S.us < end) { double d = fmin(end - S.us, C.link ? 500 : S.p.power || knob.moved ? 1000 : 5000); S.us += d; C.asleep += d; look(); }
}
void bus_alarm(uint32_t t) { C.alarm = t; }
void bus_dog(void) { uint32_t s = (uint32_t)(S.us / 1e6); CHECK(s - C.fed <= 120); C.fed = s; }
void bus_fast(bool on) { (void)on; }
bool bus_i2c(uint8_t a, const uint8_t *o, size_t n, uint8_t *in, size_t m) {
  pass_us(25); if (Z.sda_low || Z.scl_low || !sim_i2c_addr(a)) return false;
  for (size_t i = 0; i < n; i++) { uint8_t b = o[i]; pass_us(23); if (!sim_i2c(a, false, &b, !i)) return false; }
  for (size_t i = 0; i < m; i++) { pass_us(23); if (!sim_i2c(a, true, &in[i], !i)) return false; }
  return true;
}
static void pins(bool rst, bool cs, bool dc) { sim_panel_pins(S.p.power, rst, cs, dc); }
void bus_spi(bool data, const uint8_t *p, size_t n) { pins(S.p.rst, true, data); pins(S.p.rst, false, data); while (n--) { sim_spi(*p++); pass_us(1); } pins(S.p.rst, true, data); }
void bus_panel(bool on) { if (on) sim_panel_pins(true, false, false, false); else { pins(false, false, false); sim_panel_pins(false, false, false, false); } look(); }
void bus_panel_reset(bool held) { pins(!held, !held, S.p.dc); }
bool bus_busy(void) { return sim_busy(); }
bool bus_moved(void) { return sim_int1() || sim_int2(); }
void bus_motor(bool on) { sim_motor_power(on); }
void bus_link(bool on) { C.link = on; C.put = C.got = 0; C.next_light = S.us; }
bool bus_light(uint16_t *v) { if (C.put == C.got) return false; *v = C.ring[C.got++ & 2047]; return true; }
// the serial line, with somebody at the other end who does as the screen says
static double lit; static int nbits; static uint8_t bits[64];
static void answer(void) {
  if (Z.n < 200) return;
  const char *e = Z.out + Z.n; int l = Z.n > 300 ? 300 : Z.n; const char *last = e - l;
  if (!memcmp(e - 2, "? ", 2) && *Z.plan) { Z.keys[Z.k++] = *Z.plan++; C.flags |= F_RX; }
  if (strstr(last, "Now turn the magnet") && Z.turn_at < 0) Z.turn_at = S.us;
  if (strstr(last, "Now cover the light") && Z.cover_at < 0) Z.cover_at = S.us;
  if (strstr(last, "If you have the phone") && !lit) { static const uint8_t b[] = {0xFF, 0xFF, 0xFF, 0x2D, 0xA5, 7}; memcpy(bits, b, sizeof b); nbits = 48; lit = S.us + 2e6; }
}
bool bus_rx(uint8_t *b) { if (!Z.k) return false; *b = (uint8_t)Z.keys[0]; memmove(Z.keys, Z.keys + 1, 7); Z.k--; return true; }
void bus_tx(const uint8_t *p, size_t n) { pass_us(87.0 * (double)n); if (Z.n + (int)n < (int)sizeof Z.out - 1) { memcpy(Z.out + Z.n, p, n); Z.n += (int)n; Z.out[Z.n] = 0; } if (Z.plan) answer(); }
int16_t bus_temp(void) { return deg; }
uint16_t bus_cell_mv(void) { return mv; }

// flash that loses power on demand: an erase leaves a mixture, a write leaves 8 bytes that fail their error code
static struct { uint32_t w[3][256][2]; bool bad[3][256]; int cut, ops; jmp_buf out; } N;
static bool cut(void) { return N.ops++ == N.cut; }
int bus_stopped(void) { bool w = Z.waking; Z.waking = false; return w ? 2 : -1; } void bus_stop(bool a) { Z.stop = a; } void bus_key(bool on) { (void)on; } void bus_listen(bool on) { Z.listening = on; }
uint32_t bus_wires(void) { return (uint32_t)!Z.scl_low | (uint32_t)!Z.sda_low << 1 | (uint32_t)(sim_int1() && !Z.loose1) << 2 | (uint32_t)(sim_int2() && !Z.loose2) << 3; } uint32_t bus_clock_hz(void) { return Z.hz; } void bus_chip(chip_t *c) { *c = Z.chip; }
bool bus_flash_erase(uint8_t s) { bool c = cut(); for (int i = 0; i < 256; i++) if (!c || (i * 7919) % 3) { N.w[s][i][0] = N.w[s][i][1] = ~0u; N.bad[s][i] = c && i % 5 == 0; } if (c) longjmp(N.out, 1); return true; }
bool bus_flash_put(uint8_t s, uint32_t at, const uint32_t w[2]) {
  uint32_t *p = N.w[s][at / 8]; if (at % 8 || at >= 2048) { sim_err("flash address"); return false; }
  if (p[0] != ~0u || p[1] != ~0u) { sim_err("flash written twice without an erase"); return false; }
  bool c = cut(); p[0] = c || (Z.bad_flash && at == 40) ? w[0] | 0x5A5A5A5A : w[0]; p[1] = c ? ~0u : w[1]; if (c) { N.bad[s][at / 8] = N.cut % 2; longjmp(N.out, 1); } return true;
}
bool bus_flash_get(uint8_t s, uint32_t at, uint32_t w[2]) { memcpy(w, N.w[s][at / 8], 8); return !N.bad[s][at / 8]; }

// what the core is told, by way of the linker's --wrap
static struct { int n[8], clicks, late; uint32_t want; char log[64]; int len; } E;
void __real_app_event(const ev_t *e); void __real_hal_wake_at(uint32_t t);
void __wrap_hal_wake_at(uint32_t t) { E.want = t; __real_hal_wake_at(t); }
void __wrap_app_event(const ev_t *e) {
  E.n[e->kind]++; if (e->kind == EV_TURN) E.clicks += e->steps;
  if (E.len < 63 && e->kind != EV_WAKE) E.log[E.len++] = "wTPLSMr"[e->kind];
  if (E.want && hal_now() > E.want + 4) E.late++;                                     // a redraw may hold it up for 3 s, nothing else may
  E.want = 0; __real_app_event(e); if (!E.want && !app.dead) sim_err("the core set no wake-up time");
}
static void boot(void) { sim_reset(); memset(&C, 0, sizeof C); memset(&N, 0xFF, sizeof N.w); memset(N.bad, 0, sizeof N.bad); N.cut = -1; N.ops = 0; memset(&E, 0, sizeof E); memset(&Z, 0, sizeof Z); Z.chip = (chip_t){.dev = 0x489, .rev = 0x1000, .kb = 256, .uid = 0x12345678, .crystal = true, .factory = true}; Z.hz = 32771; Z.turn_at = Z.cover_at = -1; lit = 0; S.k.hall[0] = .3; S.k.hall[1] = -.2; S.k.hall[2] = .3; C.base = cal_to(2027, 1, 4, 6, 0, 0); S.w.at = 0; memcpy(S.w.slow, S.w.g, sizeof S.w.g); look(); }
static void face(void) { uint32_t was = hal_now(); hal_set_time(cal_to(2027, 1, 4, 6, 0, 0)); app_clock_changed(was); app.screen = SC_FACE; app.ui_until = 0; app.worn = true; app.partials = 0; __wrap_hal_wake_at(hal_now() + 1); }
static void run(double s) { double end = C.stop = S.us + s * 1e6; while (S.us < end) loop(); C.stop = 0; }

// ---- the tests ----
static void test_display(void) {
  static uint8_t a[5000]; boot(); double t0;
  for (int round = 0; round < 3; round++) for (int i = 0; i < 6; i++) {
    for (int j = 0; j < 5000; j++) if (!i || rand() % 9 == 0) a[j] = (uint8_t)rand();
    t0 = S.us; CHECK(hal_panel(a, !i)); hal_panel_off(); CHECK(!memcmp(S.p.glass, a, 5000)); CHECK(!S.p.power); if (!round && i < 2) printf("  display: %s redraw %.0f ms\n", i ? "quick" : "full", (S.us - t0) / 1e3);
    S.us += 1e6;
  }
  CHECK(S.p.fulls == 3 && S.p.quicks == 15); CHECK(S.errors == 0);
  S.p.stuck = true; t0 = S.us; CHECK(!hal_panel(a, false)); CHECK(S.us - t0 < 6e6); CHECK(!S.p.power); t0 = S.us; CHECK(!hal_panel(a, true)); CHECK(S.us - t0 < 11e6); CHECK(!S.p.power); S.p.stuck = false; S.us += 1e6;
  a[7] ^= 0x55; CHECK(hal_panel(a, false)); CHECK(S.p.fulls == 5 && !memcmp(S.p.glass, a, 5000));       // a quick redraw after a failure is made full: nobody knows what the glass shows. 3 good, 1 stuck, 1 made full
  S.p.absent = true; CHECK(!hal_panel(a, true)); CHECK(!hal_panel(a, false)); CHECK(S.errors == 0);
}

static struct { int clicks, presses; } K;
static void collect(void) { int d; while (knob_next(&d)) if (d) K.clicks += d; else K.presses++; }
static void poll20(void) { double t = S.us; knob_poll(bus_ticks()); collect(); S.us = t + 20508; }
static bool lessons = true; static double worst_hall = 1; static void hall(unsigned i) { double q = i * 2.4; S.k.hall[0] = worst_hall * cos(q); S.k.hall[1] = worst_hall * sin(q); S.k.hall[2] = i & 1 ? worst_hall : -worst_hall; S.k.gain = i % 3 * .15 + .85; }      // the sensor's own faults, at the data sheet's limits
static void fresh(double off, double dir, double tilt) { double t = S.us; static unsigned seed; sim_reset(); S.seed = ++seed; S.us = t + 1e6; S.k.dx = off * cos(dir); S.k.dy = off * sin(dir); S.k.tilt = tilt; S.k.turn = 40; hall(seed); knob_forget(); knob_start(); for (int i = 0; i < 100; i++) poll20(); if (lessons) for (int i = 0; i < 100; i++) { S.k.turn += 5.4; poll20(); } memset(&K, 0, sizeof K); }
static void turns(double offset) {
  int cases = 0; for (int d = 0; d < 6; d++) for (int v = 0; v < (lessons ? 6 : 4); v++) for (int way = -1; way <= 1; way += 2) {
    static const double rev[] = {.05, .2, .5, 1, 2, 3.5}; fresh(offset, d * 1.05, d % 3 * 1.5 - 1.5); cases++;
    for (double left = 360 * 10; left > 0;) { double s = fmin(left, rev[v] * 360 * .020508); S.k.turn += way * s; left -= s; poll20(); }
    for (int i = 0; i < 100; i++) poll20();
    snprintf(at_, sizeof at_, "[side %d speed %.2f way %d: clicks %d presses %d, error %.1f %.1f %.1f gain %.2f]", d, rev[v], way, K.clicks, K.presses, S.k.hall[0], S.k.hall[1], S.k.hall[2], S.k.gain); CHECK(abs(K.clicks - way * 240) <= 2); CHECK(K.presses == 0);          // 2: it may start and stop on the edge between two clicks CHECK(S.errors == 0);
  }
  if (!fails) printf("  knob: %d runs of 10 turns, sensor %.1f mm off centre: every one gave 240 clicks, give or take 2\n", cases, offset);
}
static void test_turns_centred(void) { turns(0); }
static void test_turns_off_centre(void) { turns(1.2); }
static void test_resting_knob(void) {                                                 // 40 minutes of polling with nobody there, the watch waved about in the Earth's field
  double plain = 0, low = 99, most = 0, least = 99; for (int d = 0; d < 4; d++) { fresh(1.2, d * 1.6, 0); for (int i = 0; i < 30000; i++) { double q = i * .002; S.k.phone[0] = .05 * sin(q); S.k.phone[1] = .05 * cos(q * 1.3); poll20(); } CHECK(K.clicks == 0 && K.presses == 0); }
  fresh(1.2, 0, 0); for (int i = 0; i < 360; i++) { S.k.turn = i; double b[3]; sim_field(b); double q = sqrt(b[0] * b[0] + b[1] * b[1] + b[2] * b[2] * 2 / 3), p = sqrt(b[0] * b[0] + b[1] * b[1] + b[2] * b[2]); plain = fmax(plain, p); low = fmin(low, p); most = fmax(most, q); least = fmin(least, q); if (!i) { S.k.push = .3; double c[3]; sim_field(c); printf("  knob: field %.2f mT, a 0.3 mm press adds %.1f%%\n", p, (sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]) / p - 1) * 100); S.k.push = 0; } }
  printf("  knob: a full turn at 1.2 mm changes the field by %.1f%%, and by %.1f%% once corrected\n", (plain / low - 1) * 100, (most / least - 1) * 100);
}
static double tap_shape(double t, double hold) { return t < 0 ? 0 : t < 25 ? t / 25 : t < hold - 25 ? 1 : t < hold ? (hold - t) / 25 : 0; }     // ms
static void presses(double offset, double turning) {
  int want = 0, got = 0; for (int d = 0; d < 6; d++) {
    fresh(offset, d * 1.05, 1.5); double t = 0, start = 400, hold = 150; int n = 0; double from = S.k.turn;
    while (n < 60) { t += 20.508; S.k.turn = from + turning * 360 * t / 1000 + (turning ? 0 : (floor(t / 800) + fmin(fmod(t, 800) / 150, 1)) * 77); S.k.push = .3 * tap_shape(t - start, hold); if (t > start + hold) { n++; start = t + 200 + rand() % 500; hold = 100 + rand() % 400; } poll20(); }
    S.k.push = 0; for (int i = 0; i < 50; i++) poll20();
    int clicks = (int)lrint((S.k.turn - from) / 15); want += n; got += K.presses; snprintf(at_, sizeof at_, "[side %d: clicks %d of %d presses %d of %d, error %.1f %.1f %.1f gain %.2f]", d, K.clicks, clicks, K.presses, n, S.k.hall[0], S.k.hall[1], S.k.hall[2], S.k.gain); CHECK(lessons ? K.presses == n : K.presses >= n - 10); CHECK(abs(K.clicks - clicks) <= (lessons ? 2 : 2 + abs(clicks) / 10)); CHECK(S.errors == 0);
  }
  printf("  knob: %d of %d presses counted, %.1f mm off, %s\n", got, want, offset, turning ? "while turning" : "straight after quarter turns");
}
static void test_presses_still(void) { presses(1.2, 0); presses(0, 0); }
static void test_presses_turning(void) { presses(1.2, .7); presses(1.2, -2); }
static void test_first_use(void) { lessons = false; presses(1.2, 0); turns(1.2); presses(1.2, .5); }       // it has not learned the sensor's own error yet
static void test_knocks(void) {                                                       // a jolt shorter than a poll moves the knob but is not a press
  fresh(1.2, 1, 0); for (int i = 0; i < 20000; i++) { S.k.push = i % 20 == 0 ? .35 : 0; poll20(); } CHECK(K.presses == 0); CHECK(K.clicks == 0);
}
static void test_phone(void) {                                                        // 1 mT at 17 mm and over 9 mT nearer than 10 mm, from every side, at every speed
  int ghosts = 0, back = 0, worst = 0, runs = 0, seen = 0, gp = 0; for (int i = 0; i < 240; i++) {
    fresh(1.2 * (i % 2), i, 0); S.seed = (unsigned)i * 7919; double u[3]; for (int j = 0; j < 3; j++) u[j] = sim_rand(); double l = sqrt(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]), near = 5 + i % 12, speed = (int[]){30, 100, 300, 1000}[i % 4]; bool noticed = false;
    for (double at = 150, way = -1; at <= 150; at += way * speed * .0205) {                    // closer, 5 s there, and away
      bool there = way < 0 && at <= near; if (there) { at = near; way = 1; }
      double b = pow(17 / at, 3); for (int j = 0; j < 3; j++) S.k.phone[j] = b * u[j] / l;
      for (int q = there ? 250 : 1; q; q--) { poll20(); noticed |= knob.foreign; }
    }
    S.k.phone[0] = S.k.phone[1] = S.k.phone[2] = 0; for (int q = 0; q < 300; q++) poll20();
    int g = abs(K.clicks); ghosts += g != 0; if (g > worst) worst = g; gp += K.presses; runs++; if (near < 9) { CHECK(noticed); seen++; }
    int before = K.clicks, p = K.presses; for (int q = 0; q < 24; q++) { S.k.turn += 15; poll20(); } for (int q = 0; q < 20; q++) poll20(); bool fine = abs(K.clicks - before - 24) <= 1; for (int q = 0; q < 12; q++) { S.k.push = q < 8 ? .3 : 0; poll20(); } back += fine && K.presses == p + 1;     // and the knob works again afterwards
  }
  printf("  knob: %d phone passes: %d left the count off by at most %d, %d false presses. It worked at once afterwards in %d\n", runs, ghosts, worst, gp, back); CHECK(back >= runs * 97 / 100); CHECK(gp <= runs / 50); CHECK(worst <= 5);
}

static void arm(double x, double y, double z) { S.w.g[0] = -x; S.w.g[1] = y; S.w.g[2] = -z; }      // the watch's axes: right, 12 o'clock, out of the glass
static void test_wrist(void) {
  boot(); begin(); CHECK(S.w.reg[0x35] == 0xE4 && S.w.reg[0x19] == 2 && S.w.reg[0x1A] == 0x49 && S.w.reg[0x4D] == 0xEA && S.w.reg[0x4E] == 0x60); face(); run(5); memset(&E, 0, sizeof E);
  for (int i = 0; i < 40; i++) { arm(-.98, .1, .1); run(2); arm(.1, .35, .9); run(3 + i % 5); } CHECK(E.n[EV_LIFT] == 40);
  for (int i = 0; i < 60; i++) { arm(.1 + .3 * (i % 2), .3, .85); run(1); } CHECK(E.n[EV_LIFT] == 40);       // typing: tilts, but the face stays in view
  double t = S.us; while (!E.n[EV_STILL] && S.us < t + 700e6) loop(); CHECK(fabs((S.us - t) / 1e6 - 600) < 15); printf("  wrist: 40 of 40 lifts seen, still after %.0f s\n", (S.us - t) / 1e6); CHECK(!app.worn && app.screen == SC_REST); CHECK((S.w.reg[0x19] & 3) == 1);
  int naps = C.sleeps; run(1800); CHECK(E.n[EV_MOVE] == 0); printf("  asleep on the table: %.1f wake-ups a minute\n", (C.sleeps - naps) / 30.0); CHECK(C.sleeps - naps < 80); arm(.5, .3, .8); run(3); CHECK(E.n[EV_MOVE] == 1 && app.worn && app.screen == SC_FACE); CHECK((S.w.reg[0x19] & 3) == 2);
  CHECK(!memcmp(S.p.glass, app.fb, 5000)); CHECK(S.errors == 0);
}
static void test_taps(void) {                                                         // two knocks press, but only just after a lift or while it rings, and never because of our own motor
  boot(); begin(); face(); run(20); memset(&E, 0, sizeof E);
  sim_tap(); run(1); CHECK(E.n[EV_PRESS] == 0); arm(-1, 0, 0); run(2); arm(0, .3, .9); run(1); CHECK(E.n[EV_LIFT] == 1); sim_tap(); run(1); CHECK(E.n[EV_PRESS] == 1); run(8); sim_tap(); run(1); CHECK(E.n[EV_PRESS] == 1); CHECK(!(S.w.reg[0x20] & 8));
  app_set_alarm(1, &(alarm_t){.h = 6, .mi = 2, .days = 127, .on = 1}); __wrap_hal_wake_at(app.ring_at); while (!app.ring_left) loop();
  CHECK(hal_now() - cal_to(2027, 1, 4, 6, 2, 0) <= 3); run(.2); CHECK(S.m.power); sim_tap(); run(.1); CHECK(E.n[EV_PRESS] == 1); while (S.m.power) loop(); run(.4); sim_tap(); run(.05); CHECK(E.n[EV_PRESS] == 2 && !app.ring_left); CHECK(S.errors == 0);
}
static double at0; static void busy_hand(void) { double t = (S.us - at0) / 1e6; S.k.turn = 40 + 15 * fmin(fmax(t / .1, 0), 1); if (t > .02) arm(0, .3, .9); static bool done; if (t > .7 && !done) { done = true; CHECK(S.p.power && E.n[EV_LIFT] == 0); sim_tap(); } }
static void test_all_at_once(void) {                                                  // a click starts a redraw; a lift and two knocks happen before it ends
  boot(); S.k.turn = 40; begin(); face(); run(20); arm(-1, 0, 0); run(2); arm(0, .3, .9); run(2); arm(-1, 0, 0); run(1.5); memset(&E, 0, sizeof E); at0 = S.us; world = busy_hand; run(3); world = 0;
  CHECK(E.n[EV_TURN] == 1 && E.n[EV_LIFT] == 1 && E.n[EV_PRESS] == 1); printf("  in one redraw: %s\n", E.log); CHECK(S.errors == 0);
}
static void test_motor(void) {
  boot(); begin(); int p = S.m.pulses; hal_buzz(3); double t = S.us; while (S.us < t + 2e6) loop(); CHECK(S.m.pulses == p + 3); CHECK(fabs(S.m.run / 1e3 - 360) < 20); CHECK(!S.m.power); printf("  motor: 3 pulses, %.0f ms of drive\n", S.m.run / 1e3);
  hal_buzz(3); run(.05); CHECK(S.m.power); hal_buzz(0); CHECK(!S.m.power && !S.m.on); run(1); CHECK(S.m.pulses == p + 4);
  hal_buzz(1); CHECK(hal_panel(app.fb, true)); CHECK(S.m.pulses == p + 5); CHECK(S.p.on_at > S.m.last_on + 100e3);      // the display waits for the motor
  S.m.stuck = true; hal_buzz(3); run(1); CHECK(!S.m.power); CHECK(S.errors == 0);
}
static void test_settings(void) {
  boot(); settings_t a, b, c; memset(&a, 0, sizeof a); a.alarm[0].h = 7; CHECK(store_save(&a)); int steps = N.ops, kept = 0, fresh_ = 0; CHECK(steps == 1 + (int)(sizeof(settings_t) + 12 + 7) / 8);
  for (int round = 0; round < 40; round++) for (volatile int at = 0; at < steps; at++) {
    b = a; b.alarm[0].mi = (uint8_t)(b.alarm[0].mi + 1); b.redraws += 7; b.quiet = (uint8_t)at; N.ops = 0; N.cut = at; if (!setjmp(N.out)) { CHECK(store_save(&b)); } N.cut = -1;
    CHECK(store_load(&c)); bool old = !memcmp(&c, &a, sizeof c), new = !memcmp(&c, &b, sizeof c); CHECK(old || new); kept += old; fresh_ += new && !old; a = c;
    if (round % 3 == 0) { a.alarm[2].h++; CHECK(store_save(&a)); }
  }
  printf("  settings: %d power cuts, %d kept the old copy, %d the new one, none lost\n", 40 * steps, kept, fresh_); CHECK(S.errors == 0);
}

// ---- nothing gets lost: a restless hand, turning and pressing at random, also in the middle of redraws ----
static struct { double next, from, to, t0, press_at, hold; int clicks, presses, moved; } R;
static void restless(void) {
  if (S.us >= R.next) { R.next = S.us + 2.5e5 + rand() % 3000000; R.from = S.k.turn; int d = rand() % 9 - 4; R.to = R.from + d * 15; R.clicks += d; R.moved += abs(d); R.t0 = S.us; if (rand() % 3 == 0) { R.press_at = S.us + 1.2e5; R.hold = 120 + rand() % 120; R.next = fmax(R.next, R.press_at + R.hold * 1e3 + 1e5); R.presses++; } }
  double f = (S.us - R.t0) / 1e5; S.k.turn = f >= 1 ? R.to : R.from + (R.to - R.from) * f; S.k.push = .3 * tap_shape((S.us - R.press_at) / 1e3, R.hold); 
}
static void lost(unsigned seed) {
  boot(); srand(seed); S.k.dx = .8; S.k.dy = -.6; begin(); run(1); memset(&E, 0, sizeof E); R.next = S.us; R.from = R.to = S.k.turn; R.press_at = -1e9; R.hold = 1; world = restless; run(3600); R.next = 1e18; run(4); world = 0;
  CHECK(abs(E.clicks - R.clicks) <= 1); CHECK(E.n[EV_PRESS] == R.presses);       // 1: learning the sensor's own error moves the edge between two clicks once CHECK(E.late == 0); CHECK(S.errors == 0); CHECK(app.dirty || !memcmp(S.p.glass, app.fb, 5000));
  printf("  an hour of turning and pressing: %d clicks both ways, sum %d of %d, %d of %d presses, %d redraws, %d late wake-ups\n", R.moved, E.clicks, R.clicks, E.n[EV_PRESS], R.presses, S.p.fulls + S.p.quicks, E.late); if (S.first) printf("  %s\n", S.first);
}
static void test_nothing_lost_1(void) { lost(1); }
static void test_nothing_lost_2(void) { lost(2); }

// ---- a day on the wrist ----
static double day0; static void daily(void) { double s = (S.us - day0) / 1e6, m = fmod(s, 360); if (s > 17 * 3600) arm(0, 0, 1); else if (m < 3) arm(-1, 0, 0); else arm(fmod(s, 7) < 3 ? .3 : -.2, .3, fmod(s, 11) < 5 ? .9 : .7); }
static void test_day(void) {
  boot(); begin(); face(); app_set_alarm(0, &(alarm_t){.h = 7, .days = 127, .on = 1}); run(3); memset(&E, 0, sizeof E); day0 = S.us; world = daily; C.asleep = 0; double q = S.k.charge, p = S.p.active; int f = S.p.fulls, u = S.p.quicks, looks = S.k.looks;
  run(86400); world = 0; CHECK(E.late == 0); CHECK(S.errors == 0); if (S.first) printf("  %s\n", S.first);
  CHECK(E.n[EV_LIFT] >= 165 && E.n[EV_LIFT] <= 175); CHECK(E.n[EV_STILL] == 1); CHECK(!memcmp(S.p.glass, app.fb, 5000)); CHECK(S.m.pulses > 50);
  printf("  a day: %d lifts, %d quick and %d full redraws, display powered %.0f s, knob read %d times taking %.1f mC, alarm of %d pulses\n", E.n[EV_LIFT], S.p.quicks - u, S.p.fulls - f, (S.p.active - p) / 1e6, S.k.looks - looks, (S.k.charge - q) / 1e3, S.m.pulses);
}
// ---- the phone's flashing screen, while the watch keeps redrawing ----
static double light_at(void) {
  if (Z.dark) return 0;
  if (Z.plan && Z.cover_at >= 0 && !lit) return fmod((S.us - Z.cover_at) / 1e6, 4) < 2 ? 1500 : 90;
  double h = (S.us - lit) / 50e3; int i = (int)(h / 2), first = fmod(h, 2) < 1; bool one = h < 0 || i >= nbits ? false : bits[i / 8] >> (7 - i % 8) & 1; double v = h < 0 || i >= nbits ? 900 : one ^ first ? 1400 : 500; return v + 8 * sim_rand();
}
static void test_light(void) {
  boot(); begin(); face(); app.screen = SC_MENU; app.pick = 2; ev_t e = {.kind = EV_PRESS}; __wrap_app_event(&e); CHECK(app.screen == SC_PHONE && C.link);
  static const uint8_t body[] = {MSG_ALARM, 9, 3, 21, 45, 0x15, 1, 'T', 'E', 'S', 'T'}, body2[] = {MSG_ALARM, 7, 4, 5, 6, 1, 1, 'B', 'B'}; uint8_t *p = bits; for (int i = 0; i < 2; i++) { const uint8_t *q = i ? body2 : body; size_t n = i ? sizeof body2 : sizeof body; if (!i) for (int j = 0; j < 4; j++) *p++ = j < 3 ? 0xFF : 0x2D; uint16_t c = crc16(q, n); *p++ = 0xA5; memcpy(p, q, n); p += n; *p++ = (uint8_t)c; *p++ = (uint8_t)(c >> 8); }
  int draws = S.p.quicks + S.p.fulls; nbits = (int)(p - bits) * 8; lit = S.us + 5e5; run(nbits * .1 + 4); CHECK(app.set.alarm[3].h == 21 && app.set.alarm[3].mi == 45 && !strcmp(app.set.alarm[3].label, "TEST")); CHECK(app.set.alarm[4].h == 5 && app.set.alarm[4].mi == 6);       // the second follows straight on, through the redraw and the save
  CHECK(app.got == 0x18); draws = S.p.quicks + S.p.fulls - draws; CHECK(draws > 0); CHECK(S.errors == 0); printf("  light: two messages in one stream, %d redraws in between, nothing missed\n", draws);
}
static void test_broken_parts(void) {                                                 // a watch with a dead motion sensor still answers its knob; a dead display does not hang it
  boot(); S.w.dead = true; begin(); run(3600); memset(&E, 0, sizeof E); world = 0; for (int i = 0; i < 60; i++) { S.k.turn += 1.5; run(.03); } run(1); CHECK(E.clicks == 6); S.w.dead = false; S.w.reg[0x19] = 0; run(7200); CHECK(S.w.reg[0x19] != 0);
  S.p.stuck = true; run(3 * 3600); CHECK(E.late <= 1); S.p.stuck = false; run(3600); CHECK(!memcmp(S.p.glass, app.fb, 5000));
  mv = 2300; run(90000); CHECK(app.dead && app.locked); int naps = C.sleeps, draws = S.p.fulls + S.p.quicks; run(3600); CHECK(C.sleeps - naps < 80);        // a flat cell: no drawing, but an alarm still buzzes and the knob still stops it
  cal_t c; cal_from(hal_now() + 120, &c); app_set_alarm(1, &(alarm_t){.h = c.h, .mi = c.mi, .days = 127, .on = 1}); __wrap_hal_wake_at(app.ring_at); int p = S.m.pulses; while (!app.ring_left) loop(); run(1); CHECK(S.m.pulses == p + 3); S.k.push = .3; run(.15); S.k.push = 0; run(.2); CHECK(!app.ring_left); CHECK(S.p.fulls + S.p.quicks == draws);
  mv = 2900; run(7300); CHECK(!app.dead && !app.locked); CHECK(!memcmp(S.p.glass, app.fb, 5000)); CHECK(S.errors == 0);
}

// ---- the self-test, with everything in place and with one thing missing at a time ----
static void hands(void) {
  double s = Z.turn_at < 0 ? -1 : (S.us - Z.turn_at) / 1e6; if (s < 0) return;
  S.k.turn = 40 + 120 * fmin(fmax(s - 1, 0), 3) - 90 * fmin(fmax(s - 5, 0), 1); S.k.push = .3 * (tap_shape((s - 8) * 1e3, 200) + tap_shape((s - 10) * 1e3, 200));
}
static const char *failed(void) {                                                     // the names after FAIL, joined
  static char f[300]; f[0] = 0; for (const char *p = Z.out; (p = strstr(p, "\nFAIL  ")); p++) { char n[20]; memcpy(n, p + 7, 18); n[18] = 0; for (int i = 17; i > 0 && n[i] == ' '; i--) n[i] = 0; strcat(f, n); strcat(f, ","); } return f;
}
static bool show;
static void check_selftest(const char *what, const char *want) {
  world = hands; Z.plan = "10"; for (int i = 0; i < 200; i++) Z.out[i] = '\n'; Z.n = 200; Z.keys[Z.k++] = 't'; selftest(true); world = 0;
  if (show) printf("%s\n", Z.out + 200);
  if (strcmp(failed(), want)) { fails++; printf("  %s: failed [%s], expected [%s]\n", what, failed(), want); } checks++; CHECK(strstr(Z.out, *want ? " failed: " : "RESULT  all good: 22 passed, 0 failed")); CHECK(strstr(Z.out, "Starting the watch.")); CHECK(S.errors == 0); if (S.first) printf("  %s\n", S.first);
}
static void test_selftest(void) { show = getenv("SHOW"); boot(); check_selftest("all there", ""); CHECK(S.m.pulses == 3); uint8_t *a = (uint8_t *)N.w[0], *b = (uint8_t *)N.w[1]; for (int i = 0; i < 2048; i++) CHECK(a[i] == 0xFF && b[i] == 0xFF); begin(); run(5); CHECK(!memcmp(S.p.glass, app.fb, 5000)); CHECK(S.errors == 0); }       // the settings pages are not touched, and the watch starts as usual afterwards
static void test_selftest_faults_1(void) {
  boot(); Z.chip.dev = 0x459; check_selftest("another chip", "chip,"); boot(); Z.chip.crystal = false; Z.hz = 32000; check_selftest("no crystal", "crystal,"); boot(); mv = 2200; check_selftest("weak supply", "supply,"); mv = 2950; boot(); deg = 700; check_selftest("hot", "temperature,"); deg = 250;
  boot(); S.w.dead = true; check_selftest("no motion sensor", "bus,motion sensor,"); boot(); S.w.broken = true; check_selftest("motion sensor hurt", "motion self-test,"); boot(); S.w.g[2] = -.4; check_selftest("falling", "which way is up,"); boot(); Z.loose2 = true; check_selftest("INT2 loose", "motion wires,");
}
static void test_selftest_faults_2(void) {
  boot(); S.k.dead = true; check_selftest("no knob sensor", "bus,knob sensor,"); boot(); S.k.gain = 0; check_selftest("no magnet", "magnet,knob turn,knob press,"); boot(); S.m.stuck = true; check_selftest("no motor driver", "bus,motor driver,"); boot(); S.m.loose = true; check_selftest("no motor", "motor,");
  boot(); Z.dark = true; check_selftest("no light sensor", "light sensor,light message,"); boot(); lit = 1; nbits = 0; check_selftest("no phone", "light sensor,light message,");
}
static void test_selftest_faults_3(void) {
  boot(); S.p.absent = true; check_selftest("no display", "display full,"); boot(); S.p.stuck = true; check_selftest("BUSY stuck", "display full,"); boot(); Z.bad_flash = true; check_selftest("bad flash", "settings flash,"); boot(); Z.never_stops = true; check_selftest("no deep sleep", "sleep,");
  boot(); Z.sda_low = true; check_selftest("SDA low", "bus wires,motion sensor,knob sensor,motor driver,"); boot(); Z.scl_low = true; check_selftest("SCL low", "bus wires,motion sensor,knob sensor,motor driver,");
}
static void test_meter_modes(void) {                                                  // 5: a redraw every 3 s, until a key. 6: asleep until a key. And nobody there at all
  boot(); Z.plan = ""; Z.n = 0; double t = S.us; selftest(true); CHECK((S.us - t) / 1e6 < 6); CHECK(strstr(Z.out, "Starting the watch.")); t = S.us; Z.n = 0; selftest(false); CHECK((S.us - t) / 1e6 < 1.5);
  Z.n = 0; Z.keys[Z.k++] = 'x'; selftest(false); CHECK(!strstr(Z.out, "test everything"));           // in a finished watch noise on the pads does not open it, only T does
  boot(); for (int i = 0; i < 200; i++) Z.out[i] = ' '; Z.n = 200; Z.plan = "50"; Z.keys[Z.k++] = 't'; double redraws = S.p.active; selftest(true); CHECK(S.p.fulls == 1 && S.p.quicks == 100); CHECK(strstr(Z.out, "100 quick redraws, busy for 69")); printf("  the meter mode: %d quick redraws, display powered %.2f s each\n", S.p.quicks, (S.p.active - redraws) / 1e6 / 101); CHECK(S.errors == 0); if (S.first) printf("  %s\n", S.first);
}

int main(int n, char **v) {
  static const struct { const char *name; void (*f)(void); } t[] = {
#define T(x) {#x, test_##x}
    T(display), T(turns_centred), T(turns_off_centre), T(resting_knob), T(presses_still), T(presses_turning), T(first_use), T(knocks), T(phone), T(wrist), T(taps), T(all_at_once), T(motor), T(settings), T(nothing_lost_1), T(nothing_lost_2), T(day), T(light), T(broken_parts), T(selftest), T(selftest_faults_1), T(selftest_faults_2), T(selftest_faults_3), T(meter_modes) };
  int bad = 0, total = (int)(sizeof t / sizeof *t), running = 0, st;
  for (int i = 0; i < total; i++) {                                                   // each in a process of its own, a few at a time
    if (n > 1 && strcmp(v[1], t[i].name)) continue;
    fflush(stdout); if (running == 4) { wait(&st); bad += st != 0; running--; }
    if (!fork()) { static char buf[1 << 16]; setvbuf(stdout, buf, _IOFBF, sizeof buf); t[i].f(); printf("%s %s, %d checks\n", fails ? "FAIL" : "ok  ", t[i].name, checks); fflush(stdout); _exit(fails != 0); }
    running++;
  }
  while (running--) { wait(&st); bad += st != 0; }
  printf(bad ? "%d port tests FAILED\n" : "all port tests passed\n", bad); return bad != 0;
}
