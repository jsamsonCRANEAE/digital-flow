// The watch in a browser. JavaScript supplies the clock, the panel and the rest through imports; the rules are the same C as on the chip.
#include "../core/watch.h"
#include <string.h>
#define IN(n) __attribute__((import_module("hal"), import_name(#n)))
#define OUT(n) __attribute__((export_name(#n)))
IN(now) double js_now(void); IN(set) void js_set(double); IN(wake) void js_wake(double); IN(temp) int js_temp(void); IN(mv) int js_mv(void); IN(panel) int js_panel(const uint8_t *, int); IN(buzz) void js_buzz(int); IN(trim) void js_trim(int); IN(link) void js_link(int); IN(tx) void js_tx(const uint8_t *, int);
void *memcpy(void *d, const void *s, size_t n) { uint8_t *a = d; const uint8_t *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, size_t n) { uint8_t *a = d; while (n--) *a++ = (uint8_t)c; return d; }
char *strncpy(char *d, const char *s, size_t n) { size_t i = 0; for (; i < n && s[i]; i++) d[i] = s[i]; for (; i < n; i++) d[i] = 0; return d; }
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
int memcmp(const void *a, const void *b, size_t n) { const uint8_t *x = a, *y = b; for (; n--; x++, y++) if (*x != *y) return *x - *y; return 0; }
char *strcat(char *d, const char *s) { char *p = d; while (*p) p++; while ((*p++ = *s++)) {} return d; }
uint32_t hal_now(void) { return (uint32_t)js_now(); } void hal_set_time(uint32_t t) { js_set(t); } void hal_wake_at(uint32_t t) { js_wake(t); } int16_t hal_temp(void) { return (int16_t)js_temp(); } uint16_t hal_cell_mv(void) { return (uint16_t)js_mv(); }
bool hal_panel(const uint8_t *fb, bool full) { return js_panel(fb, full) != 0; } void hal_panel_off(void) {} void hal_buzz(uint8_t n) { js_buzz(n); } void hal_trim(int16_t p) { js_trim(p); } void hal_link(bool on) { js_link(on); } void hal_tx(const uint8_t *p, size_t n) { js_tx(p, (int)n); }
static uint8_t nv[2][512]; bool hal_nv_read(uint8_t s, void *p, size_t n) { memcpy(p, nv[s], n); return true; } bool hal_nv_write(uint8_t s, const void *p, size_t n) { memcpy(nv[s], p, n); return true; }
static uint8_t rxbuf[128]; OUT(rxbuf) uint8_t *w_rx(void) { return rxbuf; }
OUT(start) void w_start(void) { app_start(); }
OUT(event) void w_event(int kind, int steps, int len) { ev_t e = {.kind = (ev_kind)kind, .steps = (int8_t)steps, .data = rxbuf, .len = (uint8_t)len}; app_event(&e); }
OUT(screen) int w_screen(void) { return app.screen; } OUT(count) int w_count(int full) { return (int)(full ? app.n_full : app.n_part); } OUT(ringing) int w_ring(void) { return app.ring_left; }
OUT(alarm) void w_alarm(int i, int h, int m, int days, int on) { alarm_t a = app.set.alarm[i]; a.h = (uint8_t)h; a.mi = (uint8_t)m; a.days = (uint8_t)days; a.on = (uint8_t)on; app_set_alarm((uint8_t)i, &a); ev_t e = {.kind = EV_WAKE}; app_event(&e); }
OUT(crc) int w_crc(int n) { return crc16(rxbuf, (size_t)n); }
OUT(light) int w_light(int v, int ms) { return light_sample((uint16_t)v, (uint8_t)ms); } OUT(got) int w_got(void) { return app.got; } OUT(check) void w_check(void) { app.last_check = 0; ev_t e = {.kind = EV_WAKE}; app_event(&e); }
