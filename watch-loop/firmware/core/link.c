// Messages to and from the phone. The same bytes work over NFC, Bluetooth or a wire: A5, type, length, payload, CRC.
// The watch listens only while its PHONE screen is open, so nobody can change it without holding it.
#include "watch.h"
#include <string.h>
static uint8_t buf[MSG_MAX + 5]; static size_t have;
uint16_t crc16(const uint8_t *p, size_t n) { uint16_t c = 0xFFFF; while (n--) { c ^= (uint16_t)(*p++ << 8); for (int i = 0; i < 8; i++) c = (uint16_t)(c & 0x8000 ? c << 1 ^ 0x1021 : c << 1); } return c; }
static uint32_t u32(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }
static void send(uint8_t type, const uint8_t *p, uint8_t n) { uint8_t f[40]; f[0] = 0xA5; f[1] = type; f[2] = n; memcpy(f + 3, p, n); uint16_t c = crc16(f + 1, n + 2u); f[3 + n] = (uint8_t)c; f[4 + n] = (uint8_t)(c >> 8); hal_tx(f, n + 5u); }
static void ack(uint8_t type, bool ok) { send(ok ? MSG_ACK : MSG_ERR, &type, 1); }
static bool clean(char *to, const uint8_t *p, size_t n, size_t max) { if (n > max) return false; for (size_t i = 0; i < n; i++) to[i] = p[i] >= 32 && p[i] < 127 ? (char)p[i] : ' '; to[n] = 0; return true; }

static bool set_time(uint32_t t) {
  uint32_t now = hal_now(), last = app.set.last_sync; if (t < 820454400u || t >= 3155760000u) return false;                    // 2026 to 2099
  if (last && now > last + 7 * 86400u && now < last + 85 * 86400u) {                                             // long enough to learn how fast the crystal runs, short enough that the error is under half a quarter hour
    int64_t err = (int64_t)now - t; err = ((err % 900) + 900 + 450) % 900 - 450;    // whole quarter hours are time zones, not drift
    if (err > 1 || err < -1) { int32_t p = app.set.trim - (int32_t)(err * 10000000 / (int64_t)(now - last)); app.set.trim = (int16_t)(p > 1500 ? 1500 : p < -1500 ? -1500 : p); hal_trim(app.set.trim); }
  }
  hal_set_time(t); app.set.last_sync = t; app_clock_changed(now); return true;
}
static void handle(uint8_t type, const uint8_t *p, uint8_t n) {
  bool ok = false, keep = false;
  switch (type) {
  case MSG_HELLO: { uint32_t t = hal_now(), r = app.set.redraws + app.set.fulls; uint16_t mv = hal_cell_mv(); uint8_t s[16] = {FW_VERSION, N_ALARMS, (uint8_t)t, (uint8_t)(t >> 8), (uint8_t)(t >> 16), (uint8_t)(t >> 24), (uint8_t)mv, (uint8_t)(mv >> 8), (uint8_t)r, (uint8_t)(r >> 8), (uint8_t)(r >> 16), (uint8_t)(r >> 24), (uint8_t)app.set.trim, (uint8_t)((uint16_t)app.set.trim >> 8), app.cell_low, 0}; send(MSG_STATUS, s, 16); return; }
  case MSG_TIME: ok = keep = n == 4 && set_time(u32(p)); break;
  case MSG_DST: if (n % 6 == 0 && n / 6 <= N_DST) { ok = true; for (int i = 0; i < n / 6; i++) { int16_t m = (int16_t)(p[i * 6 + 4] | p[i * 6 + 5] << 8); if (m < -120 || m > 120) ok = false; } if (ok) { memset(app.set.dst, 0, sizeof app.set.dst); for (int i = 0; i < n / 6; i++) { app.set.dst[i].at = u32(p + i * 6); app.set.dst[i].minutes = (int16_t)(p[i * 6 + 4] | p[i * 6 + 5] << 8); } keep = true; } } break;
  case MSG_ALARM: if (n >= 5 && n <= 13 && p[0] < N_ALARMS && p[1] < 24 && p[2] < 60 && p[3] < 128 && p[4] < 2) { alarm_t a = {.h = p[1], .mi = p[2], .days = p[3], .on = p[4]}; ok = clean(a.label, p + 5, n - 5u, 8); if (ok) app_set_alarm(p[0], &a); } break;
  case MSG_NOTE: if (n >= 1 && p[0] <= 21 && p[0] + 1 <= n && n - 1 - p[0] <= 65) { ok = clean(app.note_title, p + 1, p[0], 21) && clean(app.note_body, p + 1 + p[0], (size_t)(n - 1 - p[0]), 65); if (ok) { app.screen = SC_NOTE; app.ui_until = hal_now() + 3600; app.link = false; hal_buzz(1); app.n_buzz++; app.dirty = true; app.next_tick = hal_now(); ack(type, true); hal_link(false); } } if (ok) return; break;
  default: break;
  }
  if (keep) ok = store_save(&app.set) && ok;
  if (ok) { app.ui_until = hal_now() + 90; if (type == MSG_TIME) app.got |= 0x80; else if (type == MSG_ALARM) app.got |= (uint8_t)(1u << p[0]); app.dirty = true; app.next_tick = hal_now(); }
  ack(type, ok);
}
void link_reset(void) { have = 0; }
void link_rx(const uint8_t *p, size_t n) {
  while (n--) {
    uint8_t b = *p++; if (!have && b != 0xA5) continue; buf[have++] = b;
    if (have == 3 && buf[2] > MSG_MAX - 1) { have = 0; continue; }
    if (have >= 3 && have == buf[2] + 5u) { uint16_t c = crc16(buf + 1, buf[2] + 2u); if (buf[3 + buf[2]] == (uint8_t)c && buf[4 + buf[2]] == (uint8_t)(c >> 8)) handle(buf[1], buf + 3, buf[2]); else ack(0, false); have = 0; }
  }
}
