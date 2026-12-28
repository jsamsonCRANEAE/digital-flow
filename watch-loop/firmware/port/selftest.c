// Tests every part and wire over the serial line, for someone at a desk with a terminal program (release/README.md). It runs before the watch starts, only when asked,
// never touches the settings, and gives up by itself after two minutes without a key, so it can stay in every watch.
#include "parts.h"
#include "watch.h"
#ifndef BUILD
#define BUILD "unknown build"
#endif
static char buf[200]; static int len, good, bad; static char lost[200]; static int nlost;
static void t(const char *s) { while (*s && len < (int)sizeof buf - 3) buf[len++] = *s++; }
static void n(int32_t v, int places) {                                                // places: digits behind the point
  char d[12]; int k = 0; uint32_t u = v < 0 ? 0u - (uint32_t)v : (uint32_t)v; if (v < 0) t("-");
  do { if (k == places && places) d[k++] = '.'; d[k++] = (char)('0' + u % 10); u /= 10; } while (u || k < places + (places ? 2 : 0));
  while (k) { char c[2] = {d[--k], 0}; t(c); }
}
static void x(uint32_t v, int digits) { while (digits--) { char c[2] = {"0123456789ABCDEF"[v >> digits * 4 & 15], 0}; t(c); } }
static void send(const char *end) { t(end); bus_tx((const uint8_t *)buf, (size_t)len); len = 0; }
static void say(const char *s) { t(s); send("\r\n"); }
static void head(const char *mark, const char *name) { t(mark); t("  "); int from = len; t(name); while (len < from + 18) t(" "); }
static bool result(bool ok, const char *name) {                                       // starts the line; what was measured follows
  head(ok ? "PASS" : "FAIL", name); if (ok) { good++; return true; }
  bad++; if (nlost) for (const char *c = ", "; *c && nlost < 198; ) lost[nlost++] = *c++;
  while (*name && nlost < 198) lost[nlost++] = *name++;
  lost[nlost] = 0; return false;
}
static int key(void) { uint8_t b; int k = -1; while (bus_rx(&b)) k = b >= 'A' && b <= 'Z' ? b + 32 : b; return k; }
static int pause(uint32_t ms) { for (uint32_t i = 0; i < ms; i += 20) { bus_dog(); int k = key(); if (k >= 0) return k; wait_ms(20); } return -1; }
static uint32_t root(uint32_t v) { uint32_t r = 0; for (uint32_t b = 1u << 15; b; b >>= 1) if ((r | b) * (r | b) <= v) r |= b; return r; }
static uint32_t size(const int32_t v[3]) { return root((uint32_t)(v[0] * v[0]) + (uint32_t)(v[1] * v[1]) + (uint32_t)(v[2] * v[2])); }

static void chip(void) {
  chip_t c; bus_chip(&c); result(c.dev == 0x489 && c.kb >= 256, "chip"); t(c.dev == 0x489 ? "STM32U073 or U083, " : "not the chip this was made for, "); n(c.kb, 0); t(" KB, id "); x(c.dev, 3); t(" "); x(c.rev, 4); t(", serial "); x(c.uid, 8); say("");
  uint32_t hz = bus_clock_hz(); result(c.crystal && hz > 32100 && hz < 33450, "crystal"); if (!c.crystal) t("did not start, so the clock runs on the chip's own oscillator. "); n((int32_t)hz, 0); say(" Hz against the chip's own clock (right is 32768, within 2%)");
  uint16_t mv = bus_cell_mv(); result(mv >= 2350 && mv <= 3650, "supply"); n(mv, 0); say(c.factory ? " mV with the processor at full speed" : " mV, within 2.5%: this chip has no factory value for its reference");
  int16_t d = bus_temp(); result(d > 50 && d < 450, "temperature"); n(d, 1); say(" C inside the chip, within about 5");
}
static bool answers(uint8_t a) { uint8_t r = 0, b; if (bus_i2c(a, &r, 1, &b, 1)) return true; bus_us(150); return bus_i2c(a, &r, 1, &b, 1); }       // twice: the knob sensor sleeps through the first call
static uint32_t scan(void) {                                                          // bit 0 motion, 1 knob, 2 motor
  uint32_t w = bus_wires(), got = 0; result((w & 3) == 3, "bus wires");
  if ((w & 3) != 3) { say(w & 1 ? "SDA is low. No power on the sensor boards, or SDA is loose or touches ground" : w & 2 ? "SCL is low. No power on the sensor boards, or SCL is loose or touches ground" : "SCL and SDA are both low. Do the sensor boards have 3.3 V?"); return 0; }
  say("SCL and SDA are both held up"); bus_motor(true); wait_ms(6); int others = 0; uint8_t odd[6];
  for (uint8_t a = 8; a < 0x78; a++) { bus_dog(); if (answers(a)) { if (a == 0x14) got |= 1; else if (a == 0x35) got |= 2; else if (a == 0x5A) got |= 4; else if (others < 6) odd[others++] = a; } }
  bus_motor(false); result(got == 7, "bus"); if (!got) t("nobody answers. Are SCL and SDA swapped? ");
  if (got & 1) t("motion at 14, ");
  if (got & 2) t("knob at 35, ");
  if (got & 4) t("motor at 5A, ");
  for (int i = 0; i < others; i++) { t(odd[i] == 0x15 ? "motion sensor with its address jumper set, at " : odd[i] == 0x22 || odd[i] == 0x44 || odd[i] == 0x78 ? "a knob sensor of another kind, at " : "a stranger at "); x(odd[i], 2); t(", "); }
  t(got == 7 ? "all there" : "missing:"); if (!(got & 1)) t(" motion"); if (!(got & 2)) t(" knob"); if (!(got & 4)) t(" motor"); say(""); return got;
}
static void motion(void) {
  bool there = motion_start(); result(there, "motion sensor"); say(there ? "BMA400" : "no answer at address 14"); if (!there) return;
  int mg[3] = {0}; bool ok = motion_check(mg); ok = ok && mg[0] >= 1500 && mg[1] >= 1200 && mg[2] >= 250; result(ok, "motion self-test"); t("moved itself by "); n(mg[0], 0); t(", "); n(mg[1], 0); t(", "); n(mg[2], 0); say(" mg (at least 1500, 1200, 250)");
  motion_start(); wait_ms(150); int v[3] = {0}; motion_pull(v); int32_t g[3]; int top = 0; for (int i = 0; i < 3; i++) { g[i] = v[i] * 1000 / 512; if ((v[i] < 0 ? -v[i] : v[i]) > (v[top] < 0 ? -v[top] : v[top])) top = i; }
  int32_t all = (int32_t)size(g); result(all > 850 && all < 1150, "which way is up"); t(v[top] > 0 ? "the sensor's +" : "the sensor's -"); char c[2] = {"XYZ"[top], 0}; t(c); t(" side. x "); n(g[0], 0); t(", y "); n(g[1], 0); t(", z "); n(g[2], 0); say(" mg. Keep it still for this one");
  motion_lines(true); wait_ms(2); uint32_t up = bus_wires(); motion_lines(false); wait_ms(2); uint32_t down = bus_wires(), moves = up & ~down;
  result((moves & 12) == 12, "motion wires"); t(moves & 4 ? "INT1 follows, " : "INT1 does NOT follow, "); say(moves & 8 ? "INT2 follows" : "INT2 does NOT follow"); motion_start();
}
static void field(const int32_t f[3]) { n((int32_t)(size(f) / 10), 2); t(" mT"); }
static bool turned(bool forever) {                                                     // live: strength, clicks, presses. True if a key ended it before anything happened
  int right = 0, left = 0, presses = 0, d, k = -1; uint32_t i = 0; knob_forget(); knob_start(); knob_poll(bus_ticks());
  for (; (forever || i < 750) && k < 0; i++) {
    if (i % 25 == 0) { int32_t f[3]; for (int j = 0; j < 3; j++) f[j] = knob.raw[j] * 1000 / KNOB_MT; t("  "); field(f); t("   clicks right "); n(right, 0); t(", left "); n(left, 0); t("   presses "); n(presses, 0); if (knob.foreign) t("   strange field"); send("      \r"); }
    knob_poll(bus_ticks()); while (knob_next(&d)) if (d > 0) right += d; else if (d) left -= d; else presses++;
    k = pause(20);
  }
  knob_stop(); say(""); if (k >= 0 && !(right + left + presses)) return true;
  result(right + left > 0, "knob turn"); n(right, 0); t(" clicks to the right, "); n(left, 0); say(" to the left (24 make a full turn)"); result(presses > 0, "knob press"); n(presses, 0); say(" presses"); return false;
}
static void knobs(void) {
  int32_t f[3]; uint32_t id = 0; bool there = knob_look(f, &id); knob_stop(); result(there && id == 1, "knob sensor"); say(!there ? "no answer at address 35" : id == 1 ? "TMAG5273, the 40 mT kind" : id == 2 ? "TMAG5273 of the 133 mT kind. The firmware expects the 40 mT kind" : "answers, but is not a TMAG5273"); if (!there) return;
  uint32_t s = size(f); result(s > 2500 && s < 7000, "magnet"); field(f); say(s < 300 ? ". No magnet near the sensor" : ". In the watch it is 3.8 to 4.7. Move the magnet until it is"); say("Now turn the magnet or knob both ways, then push it closer for a moment. 15 seconds. Any key skips this.");
  if (turned(false)) { head("----", "knob turn"); say("skipped"); }
}
static void buzz(void) { uint32_t next; motor_buzz(3); while (motor_run(bus_ticks(), &next)) { bus_dog(); wait_ms(5); } }
static void motor(void) {
  uint32_t m = motor_check(); bool there = m & MOTOR_THERE, right = m & MOTOR_RIGHT_CHIP; result(right, "motor driver"); say(!there ? "no answer at address 5A" : right ? "DRV2605L" : "answers, but is not a DRV2605L"); if (!there) return;
  result(m & MOTOR_FITTED, "motor"); say(m & MOTOR_FITTED ? "found. You should feel three short buzzes now" : "the driver finds no motor. If you do feel three buzzes now, it is only unsure"); buzz();
}
static bool light(bool message) {                                                     // live level for 10 s, or 30 s of looking for the phone page's start signal. True if skipped
  uint32_t low = 4095, top = 0, now = 0, sum = 0, count = 0; int k = -1; bool seen = false; uint16_t v; light_reset(); bus_link(true); wait_ms(40); while (bus_light(&v)) { }
  for (int i = 0; i < (message ? 1500 : 500) && k < 0 && !seen; i++) {
    k = pause(20); while (bus_light(&v) && !seen) { if (message) { light_sample(v, 2); seen = light_synced(); }       // stop at the start signal: what follows would go to the core, which is not running yet
      sum += v; if (++count == 50) { now = sum / 50; sum = count = 0; if (now < low) low = now; if (now > top) top = now; } }
    if (i % 25 == 0 && i) { t("  light "); n((int32_t)now, 0); t(" of 4095, darkest "); n((int32_t)low, 0); t(", brightest "); n((int32_t)top, 0); send("      \r"); }
  }
  bus_link(false); say(""); if (k >= 0) return true;
  if (message) { result(seen, "light message"); say(seen ? "read the start signal of the phone page" : "no start signal in 30 seconds"); return false; }
  result(top > 60 && top - low > top / 3, "light sensor"); t("from "); n((int32_t)low, 0); t(" to "); n((int32_t)top, 0); say(top <= 60 ? ". Always dark: no power, or its signal wire is loose" : top - low > top / 3 ? "" : ". It hardly changed. Did you cover it?"); return false;
}
static void lights(void) {
  say("Now cover the light sensor with a finger, then uncover it. 10 seconds. Any key skips this."); if (light(false)) { head("----", "light sensor"); say("skipped"); }
  say("If you have the phone page open, start it and hold the screen against the sensor. 30 seconds. Any key skips this."); if (light(true)) { head("----", "light message"); say("skipped"); }
}
static void picture(const char *a, const char *b) { rect(0, 0, W - 1, H - 1, 0); frame(0, 0, W - 1, H - 1); frame(4, 4, W - 5, H - 5); text(20, 30, a, 3, 1); text(20, 90, b, 8, 1); rect(20, 170, 60, 185, 1); }
static bool redraw(bool full, const char *name) {
  bool ok = epd_draw(app.fb, full); result(ok, name); if (ok) { t("busy for "); n(epd_took, 0); say(full ? " ms (about 2000 at room temperature)" : " ms (300 to 800 at room temperature)"); }
  else say(epd_took < 0 ? "stayed busy until we gave up. BUSY wire, or the display's own power" : "never got busy. RES, CS, D/C, SCK, SDI or BUSY is loose, or the display has no power");
  return ok;
}
static void display(void) { picture("SLOW", "1 2"); if (redraw(true, "display full")) { picture("QUICK", "3 4"); if (redraw(false, "display quick")) say("The display should now say QUICK 3 4, black on white, with a double frame."); } }
static void flash(void) {
  uint32_t from = bus_ticks(), wrong = 0; bool ok = bus_flash_erase(TEST_SLOT); for (uint32_t i = 0; i < 32; i++) ok = bus_flash_put(TEST_SLOT, i * 8, (uint32_t[]){i * 0x01234567u, ~i}) && ok;
  for (uint32_t i = 0; i < 32; i++) { uint32_t w[2] = {0}; ok = bus_flash_get(TEST_SLOT, i * 8, w) && ok; wrong += w[0] != i * 0x01234567u || w[1] != ~i; }
  result(ok && !wrong, "settings flash"); n(256 - (int32_t)wrong * 8, 0); t(" of 256 bytes right, erased and written in "); n((int32_t)((bus_ticks() - from) * 1000 / 1024), 0); say(" ms (a spare page, not your settings)");
}
static void nap(bool bench) {
  say("Asleep for 10 seconds. Read the current meter now."); motion_start(); bus_listen(false); bus_stop(true); bus_stopped(); uint32_t from = bus_ticks(), end = from + 10240, wakes = 0;
  while (!due(bus_ticks(), end)) { bus_dog(); bus_flags(); bus_sleep(end - bus_ticks()); wakes++; }
  uint32_t ms = (bus_ticks() - from) * 1000 / 1024; int depth = bus_stopped(); bus_stop(!bench); bus_listen(true); result(depth == 2 && ms < 10200, "sleep"); n((int32_t)ms, 0); t(" ms, "); n((int32_t)wakes, 0); say(depth != 2 ? " wake-ups, but the chip never stopped. Is a debugger attached?" : wakes == 1 ? " wake-up, in Stop 2" : " wake-ups, in Stop 2. More than one: something moved");
}
static void everything(bool bench) {
  good = bad = nlost = 0; lost[0] = 0; chip(); scan(); motion(); knobs(); motor(); lights(); display(); flash(); nap(bench);
  t(bad ? "RESULT  " : "RESULT  all good: "); n(good, 0); t(" passed, "); n(bad, 0); t(" failed"); if (bad) { t(": "); send(""); t(lost); } say("");
}
// ---- for the current meter ----
static bool rest(uint32_t until) {                                                     // in Stop 2, serial off. True if a key was struck
  while (!due(bus_ticks(), until)) { bus_dog(); if (bus_flags() & F_RX) return true; bus_sleep(until - bus_ticks()); }
  return false;
}
static void energy(bool bench) {
  say("One full redraw, then a quick one every 3 seconds, 100 times. Asleep in between. Press any key to stop."); motion_start(); bus_listen(false); bus_stop(true); bus_key(true); bool ok = true, stop = false; int i = 0; uint32_t busy = 0, at = bus_ticks();
  for (; i <= 100 && ok && !stop; i++) {                                              // the minutes of a clock face, so about as much changes as on the watch
    char m[6] = {'1', '0', ':', (char)('0' + i / 10 % 6), (char)('0' + i % 10), 0}; rect(0, 0, W - 1, H - 1, 0); text(20, 70, m, 6, 1); ok = epd_draw(app.fb, !i); if (i && ok) busy += (uint32_t)epd_took;
    at += i ? 3 * 1024 : 6 * 1024; stop = rest(at);
  }
  bus_key(false); bus_stop(!bench); bus_listen(true); n(i > 1 ? i - 1 : 0, 0); t(" quick redraws"); if (i > 1) { t(", busy for "); n((int32_t)(busy / (uint32_t)(i - 1)), 0); t(" ms each"); } say(ok ? "" : ". Then the display stopped answering");
}
static void asleep(bool bench) {
  say("Asleep until you press a key or the reset button."); motion_start(); bus_listen(false); bus_stop(true); bus_key(true); while (!rest(bus_ticks() + 60 * 1024)) { } bus_key(false); bus_stop(!bench); bus_listen(true); say("Awake again.");
}
void selftest(bool bench) {
  bus_stop(!bench); bus_listen(true); say(""); t("Watch Loop, "); say(BUILD); say("Press T now for the self-test. Otherwise the watch starts."); int k = pause(bench ? 5000 : 1000);
  while (k == 't' || (bench && k >= 0)) {
    say(""); say("  1  test everything (about 2 minutes, it tells you what to do)"); say("  2  watch the knob"); say("  3  watch the light sensor"); say("  4  buzz"); say("  5  redraw every 3 seconds, for the current meter"); say("  6  stay asleep, for the current meter"); say("  0  start the watch"); send("? ");
    do k = pause(120000); while (k == 't' || k == '\r' || k == '\n');                 // a key held down, or Enter, is not a choice
    if (k < 0 || k == '0' || k == 'q') break;
    say(""); if (k == '1') everything(bench); else if (k == '2') turned(true); else if (k == '3') light(false); else if (k == '4') motor(); else if (k == '5') energy(bench); else if (k == '6') asleep(bench);
    k = 't';
  }
  say("Starting the watch."); bus_listen(false);
}
