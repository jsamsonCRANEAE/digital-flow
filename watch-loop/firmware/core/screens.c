// What each screen looks like. Drawing only: nothing here changes the watch.
//
// The case puts three windows over the 200 x 200 dots, so everything has a place:
//   top left      the month, or the title and hint of a menu
//   porthole      a steel ring round (157, 46). The moon, and one dot for each hour of the day
//   orange pill   a tinted slot at the lower left. Always the next alarm, or nothing
//   stage         lower right, 148 wide from x = 52. The time, and every menu
#include "watch.h"
#include <string.h>
enum { SX = 52, SW = 148, SY = 104, PX = 157, PY = 46, PR = 36, AX = 23 };
static const char *const WD[] = {"MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"}, *const MO[] = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};
static char *two(char *p, unsigned v) { *p++ = (char)('0' + v / 10 % 10); *p++ = (char)('0' + v % 10); *p = 0; return p; }
static char *num(char *p, unsigned long v) { char b[11]; int n = 0; do b[n++] = (char)('0' + v % 10); while (v /= 10); while (n) *p++ = b[--n]; *p = 0; return p; }
static char *put(char *p, const char *s) { while (*s) *p++ = *s++; *p = 0; return p; }
static void hm(char *b, unsigned h, unsigned m) { b = two(b, h); *b++ = ':'; two(b, m); }
static void at_mid(int cx, int y, const char *s, int k, bool black) { text(cx - text_w(s, k) / 2, y, s, k, black); }
static void mid(int y, const char *s, int k) { at_mid(SX + SW / 2, y, s, k, 1); }
static int wrap(int x, int y, const char *s, int k, int cols, int rows) {              // returns the y after it
  char l[24]; while (*s && rows--) { int n = 0, cut = 0; while (s[n] && n < cols) { if (s[n] == ' ') cut = n; n++; } if (s[n] && s[n] != ' ' && cut) n = cut; memcpy(l, s, (size_t)n); l[n] = 0; text(x, y, l, k, 1); y += 8 * k; s += n; while (*s == ' ') s++; } return y;
}

// ---- the month ----
static void month(const cal_t *c) {
  char b[8]; text(10, 8, MO[c->mo - 1], 1, 1); text(11, 8, MO[c->mo - 1], 1, 1); num(b, c->y); text(105 - text_w(b, 1), 8, b, 1, 1);
  for (int i = 0; i < 7; i++) { char d[2] = {"SMTWTFS"[i], 0}; text(13 + i * 14, 21, d, 1, 1); } rect(10, 31, 104, 31, 1);
  int col = (c->wd + 1 - (c->d - 1) % 7 + 7) % 7;                                     // the weekday the month starts on, counting from Sunday
  for (int d = 1, row = 0; d <= cal_days(c->y, c->mo); d++) { int x = 10 + col * 14, y = 36 + row * 10; if (d == c->d) rect(x - 1, y - 1, x + 11, y + 7, 1); num(b, (unsigned)d); text(x + (d < 10 ? 3 : 0), y, b, 1, d != c->d); if (++col == 7) { col = 0; row++; } }
}
static void title(const char *s, const char *hint) { int y = wrap(10, 12, s, 2, 8, 3); wrap(10, y + 8, hint, 1, 16, 5); }

// ---- the porthole ----
uint16_t moon_age(uint32_t t) { return (uint16_t)(((uint64_t)t + 2551443u - 497640u) % 2551443u * 1000u / 2551443u); }      // thousandths of a lunation. 0 = new, 500 = full. Counted from the new moon of 6 January 2000, 18:14; right to about half a day
static int root(int v) { int r = 0; while ((r + 1) * (r + 1) <= v) r++; return r; }
static void moon(uint32_t t) {
  static const int8_t COS[33] = {64, 64, 63, 61, 59, 56, 53, 49, 45, 41, 36, 30, 24, 19, 12, 6, 0, -6, -12, -19, -24, -30, -36, -41, -45, -49, -53, -56, -59, -61, -63, -64, -64};
  static const int8_t SEA[][3] = {{-6, -8, 6}, {3, -7, 4}, {8, -3, 4}, {14, -6, 2}, {-13, -1, 5}, {-3, 7, 4}, {-10, 8, 3}, {10, 4, 2}, {13, 1, 3}};                                          // the dark plains, about where they are
  int a = moon_age(t), c = COS[(a <= 500 ? a : 1000 - a) * 32 / 500];
  for (int y = -19; y <= 19; y++) { int w = root(19 * 19 + 9 - y * y); for (int x = -w; x <= w; x++) { int edge = c * w / 64; bool lit = a <= 500 ? x >= edge : x <= -edge; if (!lit) continue; bool sea = false; for (unsigned i = 0; i < sizeof SEA / sizeof *SEA; i++) { int dx = x - SEA[i][0], dy = y - SEA[i][1]; if (dx * dx + dy * dy <= SEA[i][2] * SEA[i][2] + 2) sea = true; } if (!(sea && (x + y) & 1)) px(PX + x, PY + y, 0); } }
}
static void hour_dots(int h, int alarm) {                                               // midnight at the bottom, noon at the top
  static const int8_t P[24][2] = {{0, 26}, {-7, 25}, {-13, 23}, {-18, 18}, {-23, 13}, {-25, 7}, {-26, 0}, {-25, -7}, {-23, -13}, {-18, -18}, {-13, -23}, {-7, -25}, {0, -26}, {7, -25}, {13, -23}, {18, -18}, {23, -13}, {25, -7}, {26, 0}, {25, 7}, {23, 13}, {18, 18}, {13, 23}, {7, 25}};
  for (int i = 0; i < 24; i++) { int x = PX + P[i][0], y = PY + P[i][1]; if (i == alarm) { rect(x - 2, y - 2, x + 2, y + 2, 0); if (i >= h) rect(x - 1, y - 1, x + 1, y + 1, 1); } else if (i < h) { rect(x - 1, y - 1, x + 1, y + 1, 0); } else px(x, y, 0); }        // square = an alarm is due that hour
}
static void porthole(uint32_t now, int h, int alarm, bool sky) { dot(PX * 10, PY * 10, PR * 10, 1); if (sky) moon(now); if (h >= 0) hour_dots(h, alarm); }

// ---- the orange pill ----
static const uint16_t BELL[] = {0x020, 0x070, 0x0F8, 0x1FC, 0x1FC, 0x1FC, 0x1FC, 0x1FC, 0x3FE, 0x7FF, 0x000, 0x070}, GLASS[] = {0x7FF, 0x401, 0x3FE, 0x1FC, 0x0F8, 0x070, 0x070, 0x088, 0x124, 0x272, 0x4F9, 0x7FF}, DOZE[] = {0x7C0, 0x080, 0x100, 0x200, 0x7C0, 0x000, 0x01F, 0x002, 0x004, 0x008, 0x01F, 0x000};
static void icon(const uint16_t *g, int x0, int y0) { for (int y = 0; y < 12; y++) for (int x = 0; x < 11; x++) if (g[y] >> (10 - x) & 1) px(x0 + x, y0 + y, 1); }
static void pill(uint32_t now) {
  uint32_t a = app_next_alarm(now, 0); const uint16_t *g = BELL; if (app.snooze_at) { a = app.snooze_at; g = DOZE; }
  if (!a || a - now >= 86400) { for (int i = 0; i < 3; i++) dot(AX * 10 + 5, 1390 + i * 150, 20, 1); return; }                                                                             // nothing due in the next day
  cal_t c; cal_from(a, &c); char b[3]; icon(g, AX - 5, 126); two(b, c.h); text(AX - 11, 146, b, 2, 1); two(b, c.mi); text(AX - 11, 166, b, 2, 1);
}

// ---- the stage ----
static void clock_(int x10, int y10, unsigned h, unsigned m) {                          // 25 x 7 round dots, 5.5 apart and just touching, so it reads as a bold line; dots that are off stay faintly there
  char s[4] = {(char)('0' + h / 10), (char)('0' + h % 10), (char)('0' + m / 10), (char)('0' + m % 10)};
  for (int i = 0; i < 4; i++) for (int r = 0; r < 7; r++) for (int c = 0; c < 5; c++) { int x = x10 + (i * 6 + (i > 1 ? 2 : 0) + c) * 55, y = y10 + r * 55; if (glyph_dot(s[i], c, r)) dot(x, y, 30, 1); else px((x + 5) / 10, (y + 5) / 10, 1); }
  for (int r = 2; r <= 4; r += 2) dot(x10 + 12 * 55, y10 + r * 55, 30, 1);
}
static void row(int i, int y0, int pitch, const char *l, const char *r, bool on) { int y = y0 + i * pitch; if (on) rect(SX, y - 1, SX + SW, y + pitch - 2, 1); text(SX + 4, y + (pitch - 15) / 2, l, 2, !on); text(SX + SW - 1 - text_w(r, 2), y + (pitch - 15) / 2, r, 2, !on); }
static void face(bool rest) {
  uint32_t now = hal_now(), a = app_next_alarm(now, 0); cal_t c; cal_from(now, &c); char b[16]; month(&c); porthole(now, rest ? 0 : c.h, a && a - now < 86400 ? (int)(a / 3600 % 24) : -1, true); pill(now);
  if (rest) { mid(116, "RESTING", 2); mid(142, "LIFT TO", 2); mid(160, "SEE TIME", 2); return; }                                                                                         // off the wrist: no time, because it would soon be wrong
  clock_(580, 1100, c.h, c.mi);
  if (app.timer_at) { cal_t q; cal_from(app.timer_at, &q); icon(GLASS, SX + 5, 158); hm(b, q.h, q.mi); text(SX + 24, 158, b, 2, 1); } else { char *p = put(b, WD[c.wd]); *p++ = ' '; p = num(p, c.d); *p++ = ' '; put(p, MO[c.mo - 1]); text(SX + 4, 157, b, 2, 1); }
  int bars = app.cell_low == 0 ? 10 : app.cell_low == 1 ? 3 : 1; for (int i = 0; i < 10; i++) if (i < bars) rect(SX + 4 + i * 11, 181, SX + 10 + i * 11, 187, 1); else frame(SX + 4 + i * 11, 181, SX + 10 + i * 11, 187);          // the coin cell
}
static void days(char *b, uint8_t m) { if (!m) put(b, "ONCE"); else if (m == 0x7F) put(b, "DAILY"); else if (m == 0x1F) put(b, "WEEKDAY"); else if (m == 0x60) put(b, "WEEKEND"); else { for (int i = 0; i < 7; i++) b[i] = m >> i & 1 ? "MTWTFSS"[i] : '-'; b[7] = 0; } }
static void set_time(unsigned h, unsigned m) { char b[8]; hm(b, h, m); text(SX + 15, 106, b, 4, 1); if (app.field < 2) rect(SX + 15 + app.field * 72, 137, SX + 57 + app.field * 72, 139, 1); }
void draw_screen(void) {
  memset(app.fb, 0xFF, FB_BYTES); char b[32], q[16]; uint32_t now = hal_now(); cal_t c; cal_from(now, &c); bool unset = app_unset();
  if (app.screen != SC_FACE && app.screen != SC_REST) {                                  // the windows stay true whatever the stage shows. Hours only where the time may be shown
    bool hide = unset || app.screen == SC_COLD || app.screen == SC_CELL || app.screen == SC_FAULT; porthole(now, -1, -1, !hide); if (!unset && app.screen != SC_CELL) pill(now);
  }
  switch (app.screen) {
  case SC_FACE: face(false); break;
  case SC_REST: face(true); break;
  case SC_MENU: { static const char *const M[] = {"ALARMS", "TIMER", "PHONE", "SET CLOCK", "ABOUT", "BACK"}; title(unset ? "SET THE TIME" : "MENU", unset ? "BY PHONE OR KNOB" : "TURN TO CHOOSE, PRESS TO OPEN"); for (int i = 0; i < 6; i++) row(i, SY, 16, M[i], "", app.pick == i); break; }
  case SC_ALARMS: { title("ALARMS", "PRESS ONE TO CHANGE IT"); int from = app.pick >= 6 ? 1 : 0; for (int i = 0; i < 6; i++) { int k = i + from; if (k >= N_ALARMS) { row(i, SY, 16, "BACK", "", app.pick == k); continue; } const alarm_t *a = &app.set.alarm[k]; hm(b, a->h, a->mi); row(i, SY, 16, b, a->on ? "ON" : "OFF", app.pick == k); } break; }
  case SC_ALARM: { const alarm_t *a = &app.draft; title(a->label[0] ? a->label : "ALARM", app.field < 2 ? "TURN TO SET, PRESS FOR NEXT" : app.field == 4 ? "PRESS TO SAVE" : "TURN TO CHANGE"); set_time(a->h, a->mi); days(b, a->days); row(0, 146, 18, "DAYS", b, app.field == 2); row(1, 146, 18, "ALARM", a->on ? "ON" : "OFF", app.field == 3); row(2, 146, 18, "SAVE", "", app.field == 4); break; }
  case SC_TIMER: if (app.timer_at) { cal_from(app.timer_at, &c); title("TIMER", "PRESS TO CANCEL"); mid(112, "RINGS AT", 2); hm(b, c.h, c.mi); mid(140, b, 4); } else { title("TIMER", app.timer_min ? "PRESS TO START" : "PRESS TO LEAVE"); num(b, app.timer_min); mid(112, b, 6); mid(170, "MINUTES", 2); } break;
  case SC_CLOCK: title("CLOCK", app.field == 5 ? "PRESS TO SET" : "TURN TO SET, PRESS FOR NEXT"); set_time(app.edit.h, app.edit.mi); num(q, app.edit.y); row(0, 146, 18, "YEAR", q, app.field == 2); row(1, 146, 18, "MONTH", MO[app.edit.mo - 1], app.field == 3); num(q, app.edit.d); row(2, 146, 18, "DAY", q, app.field == 4); break;
  case SC_PHONE: { title("PHONE", "PRESS TO LEAVE"); int n = 0; for (int i = 0; i < N_ALARMS; i++) n += app.got >> i & 1; mid(108, "LAY WATCH ON", 2); mid(126, "PHONE SCREEN", 2);
      if (app.got & 0x80) { char *p = put(b, "SET "); hm(p, c.h, c.mi); mid(154, b, 2); } else if (app.set.last_sync) { cal_t l; cal_from(app.set.last_sync, &l); char *p = put(b, "LAST "); p = num(p, l.d); *p++ = ' '; put(p, MO[l.mo - 1]); mid(154, b, 2); }
      if (n) { char *p = num(b, (unsigned)n); put(p, n == 1 ? " ALARM SET" : " ALARMS SET"); mid(174, b, 2); } break; }
  case SC_ABOUT: { title("ABOUT", "PRESS TO LEAVE"); uint32_t n = app.set.redraws + app.set.fulls; num(put(b, "SOFTWARE "), FW_VERSION); text(SX + 4, 106, b, 2, 1); put(num(b, n), " DRAWN"); text(SX + 4, 124, b, 2, 1); put(num(put(b, "SCREEN "), n / 10000), "%"); text(SX + 4, 142, b, 2, 1); put(num(put(b, "CELL "), hal_cell_mv()), "MV"); text(SX + 4, 160, b, 2, 1); int t = hal_temp() / 10; put(num(put(b, t < 0 ? "TEMP -" : "TEMP "), (unsigned long)(t < 0 ? -t : t)), " C"); text(SX + 4, 178, b, 2, 1); break; }
  case SC_RING: { month(&c); rect(SX - 2, SY - 2, W - 1, H - 1, 1); const char *l = app.ring_alarm < 0 ? "TIMER" : app.set.alarm[app.ring_alarm].label[0] ? app.set.alarm[app.ring_alarm].label : "ALARM"; int cx = SX + SW / 2; at_mid(cx, strlen(l) > 7 ? 109 : 107, l, strlen(l) > 7 ? 2 : 3, 0); hm(b, c.h, c.mi); at_mid(cx, 133, b, 4, 0); if (app.ring_alarm >= 0) at_mid(cx, 166, "TURN: SNOOZE", 2, 0); at_mid(cx, 183, "PRESS: STOP", 2, 0); break; }
  case SC_NOTE: title(app.note_title, "PRESS TO CLEAR"); wrap(SX + 4, 106, app.note_body, 2, 12, 6); break;
  case SC_COLD: mid(108, hal_temp() < 250 ? "TOO COLD" : "TOO HOT", 3); mid(138, "TIME HIDDEN", 2); mid(164, "ALARMS WORK", 2); break;
  case SC_CELL: mid(106, "CHANGE", 4); mid(140, "CELL", 4); mid(176, "CR2450", 2); break;
  case SC_FAULT: mid(124, "DISPLAY", 2); mid(142, "FAULT", 2); break;
  }
}
