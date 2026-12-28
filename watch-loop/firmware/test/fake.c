#include "fake.h"
#include <string.h>
fake_t F;
static double rate(void) { return 1 + (F.ppm + F.trim / 10.0) * 1e-6; }
uint32_t hal_now(void) { return (uint32_t)(F.watch + 1e-6); }
void hal_set_time(uint32_t t) { F.watch = t; }
void hal_wake_at(uint32_t t) { F.wake = t; }
int16_t hal_temp(void) { return (int16_t)F.temp; }
uint16_t hal_cell_mv(void) { return F.mv; }
bool hal_panel(const uint8_t *fb, bool full) { if (!F.panel_ok) return false; if (F.temp < 0) F.cold_draws++; if (full) { F.full++; F.run = 0; } else { F.quick++; F.run++; if (F.run > F.worst_run) F.worst_run = F.run; } memcpy(F.pic, fb, FB_BYTES); F.last_draw_min = hal_now() / 60; F.last_screen = app.screen; return true; }
void hal_panel_off(void) {}
void hal_buzz(uint8_t n) { F.buzz += n; }
void hal_trim(int16_t p) { F.trim = p; }
bool hal_nv_read(uint8_t s, void *p, size_t n) { memcpy(p, F.nv[s], n); return true; }
bool hal_nv_write(uint8_t s, const void *p, size_t n) { memset(F.nv[s], 0xFF, 1024); if (F.cut >= 0) { memcpy(F.nv[s], p, (size_t)F.cut < n ? (size_t)F.cut : n); return false; } memcpy(F.nv[s], p, n); return true; }
void hal_link(bool on) { F.link = on; }
void hal_tx(const uint8_t *p, size_t n) { if (F.ntx + n <= sizeof F.tx) { memcpy(F.tx + F.ntx, p, n); F.ntx += n; } }
void fake_reset(uint32_t t) { memset(&F, 0, sizeof F); memset(F.nv, 0xFF, sizeof F.nv); F.watch = t; F.temp = 250; F.mv = 2950; F.panel_ok = true; F.cut = -1; app_start(); }
void ev(ev_kind k, int steps) { ev_t e = {.kind = k, .steps = (int8_t)steps}; app_event(&e); }
void rx(const uint8_t *p, size_t n) { while (n) { uint8_t k = n > 20 ? 20 : (uint8_t)n; ev_t e = {.kind = EV_RX, .data = p, .len = k}; app_event(&e); p += k; n -= k; } }
void pass(double s) {
  double end = F.real + s; int guard = 0;
  while (F.wake && guard < 2000000) { double dt = (F.wake - F.watch) / rate(); if (dt < 0) dt = 0; if (F.real + dt > end) break; F.real += dt; F.watch = F.wake > F.watch ? F.wake : F.watch; F.wake = 0; ev(EV_WAKE, 0); guard++; }
  F.watch += (end - F.real) * rate(); F.real = end;
}
size_t msg(uint8_t *f, uint8_t type, const uint8_t *p, uint8_t n) { f[0] = 0xA5; f[1] = type; f[2] = n; memcpy(f + 3, p, n); uint16_t c = crc16(f + 1, n + 2u); f[3 + n] = (uint8_t)c; f[4 + n] = (uint8_t)(c >> 8); return n + 5u; }
bool shows(const char *s, int k, bool black, int *ox, int *oy) {
  static uint8_t keep[FB_BYTES]; memcpy(keep, app.fb, FB_BYTES); int w = text_w(s, k), h = 7 * k; static uint8_t want[H][W]; memset(app.fb, 0xFF, FB_BYTES); text(0, 0, s, k, 1);
  for (int y = 0; y < h; y++) for (int x = 0; x < w && x < W; x++) want[y][x] = !(app.fb[y * 25 + x / 8] >> (7 - x % 8) & 1);
  memcpy(app.fb, keep, FB_BYTES); if (w > W) return false;
  for (int y = 0; y + h <= H; y++) for (int x = 0; x + w <= W; x++) { bool ok = true; for (int j = 0; j < h && ok; j += 1) for (int i = 0; i < w; i++) { bool b = !(F.pic[(y + j) * 25 + (x + i) / 8] >> (7 - (x + i) % 8) & 1); if (b != (black ? want[j][i] : !want[j][i])) { ok = false; break; } } if (ok) { if (ox) *ox = x; if (oy) *oy = y; return true; } }
  return false;
}
