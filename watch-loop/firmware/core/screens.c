// What each screen looks like. Drawing only: nothing here changes the watch.
#include "watch.h"
#include <string.h>
static const char *const WD[] = {"MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"}, *const MO[] = {"JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"};
static char *two(char *p, unsigned v) { *p++ = (char)('0' + v / 10 % 10); *p++ = (char)('0' + v % 10); *p = 0; return p; }
static char *num(char *p, unsigned long v) { char b[11]; int n = 0; do b[n++] = (char)('0' + v % 10); while (v /= 10); while (n) *p++ = b[--n]; *p = 0; return p; }
static char *put(char *p, const char *s) { while (*s) *p++ = *s++; *p = 0; return p; }
static void hm(char *b, unsigned h, unsigned m) { b = two(b, h); *b++ = ':'; two(b, m); }
static void mid(int y, const char *s, int k) { text((W - text_w(s, k)) / 2, y, s, k, 1); }
static void head(const char *s) { rect(0, 0, W - 1, 25, 1); text(8, 6, s, 2, 0); }
static void row(int i, const char *l, const char *r, bool on) { int y = 32 + i * 24; if (on) rect(4, y, W - 5, y + 21, 1); text(10, y + 4, l, 2, !on); text(W - 10 - text_w(r, 2), y + 4, r, 2, !on); }
static unsigned cell_bars(void) { return app.cell_low == 0 ? 8 : app.cell_low == 1 ? 3 : 1; }

static void side(const cal_t *c, uint32_t now, bool rest) {
  char b[12]; rect(132, 6, 132, 193, 1); rect(132, 112, 194, 112, 1); rect(132, 164, 194, 164, 1); text(140, 9, WD[c->wd], 3, 1); two(b, c->d); if (c->d < 10) b[0] = ' '; text(140, 39, b, 5, 1); text(140, 83, MO[c->mo - 1], 3, 1);
  uint32_t a = app_next_alarm(now, 0); int ah = a && a - now < 86400 ? (int)(a / 3600 % 24) : -1;
  for (int i = 0; i < 24; i++) { int x = 1430 + i % 6 * 94, y = 1210 + i / 6 * 110; if (i == ah) { frame(x / 10 - 3, y / 10 - 3, x / 10 + 3, y / 10 + 3); if (!rest && i < c->h) rect(x / 10 - 3, y / 10 - 3, x / 10 + 3, y / 10 + 3, 1); } else dot(x, y, 34, !rest && i < c->h); }   // square = the hour an alarm is due
  frame(139, 174, 190, 189); rect(191, 178, 193, 185, 1); for (unsigned i = 0; i < cell_bars(); i++) rect(142 + (int)i * 6, 177, 145 + (int)i * 6, 186, 1);
}
static const uint16_t BELL[] = {0x020, 0x070, 0x0F8, 0x1FC, 0x1FC, 0x1FC, 0x1FC, 0x1FC, 0x3FE, 0x7FF, 0x000, 0x070}, GLASS[] = {0x7FF, 0x401, 0x3FE, 0x1FC, 0x0F8, 0x070, 0x070, 0x088, 0x124, 0x272, 0x4F9, 0x7FF}, DOZE[] = {0x7C0, 0x080, 0x100, 0x200, 0x7C0, 0x000, 0x01F, 0x002, 0x004, 0x008, 0x01F, 0x000};
static void soon_(const uint16_t *icon, uint32_t t) { char b[8]; cal_t q; cal_from(t, &q); hm(b, q.h, q.mi); for (int y = 0; y < 12; y++) for (int x = 0; x < 11; x++) if (icon[y] >> (10 - x) & 1) px(27 + x, 91 + y, 1); text(45, 90, b, 2, 1); }
static void face(bool rest) {
  uint32_t now = hal_now(); cal_t c; cal_from(now, &c); char b[24]; side(&c, now, rest); uint32_t a = app_next_alarm(now, 0);
  if (rest) {                                                          // off the wrist: no time, because it would soon be wrong
    text(14, 20, "RESTING", 2, 1); text(14, 48, "LIFT TO", 2, 1); text(14, 66, "SEE TIME", 2, 1);
    if (a) { cal_t q; cal_from(a, &q); text(14, 120, "ALARM", 2, 1); hm(b, q.h, q.mi); text(14, 142, b, 3, 1); text(14, 170, WD[q.wd], 2, 1); } return;
  }
  big(13, 14, (char)('0' + c.h / 10)); big(79, 14, (char)('0' + c.h % 10)); big(13, 113, (char)('0' + c.mi / 10)); big(79, 113, (char)('0' + c.mi % 10));
  if (app.timer_at) soon_(GLASS, app.timer_at); else if (app.snooze_at) soon_(DOZE, app.snooze_at); else if (a && a - now < 86400) soon_(BELL, a);
}
static void days(char *b, uint8_t m) { if (!m) put(b, "ONCE"); else if (m == 0x7F) put(b, "DAILY"); else if (m == 0x1F) put(b, "WEEKDAY"); else if (m == 0x60) put(b, "WEEKEND"); else { for (int i = 0; i < 7; i++) b[i] = m >> i & 1 ? "MTWTFSS"[i] : '-'; b[7] = 0; } }
static void wrap(int y, const char *s, int k, int cols, int rows) {
  char l[36]; while (*s && rows--) { int n = 0, cut = 0; while (s[n] && n < cols) { if (s[n] == ' ') cut = n; n++; } if (s[n] && s[n] != ' ' && cut) n = cut; memcpy(l, s, (size_t)n); l[n] = 0; text(10, y, l, k, 1); y += 9 * k; s += n; while (*s == ' ') s++; }
}
void draw_screen(void) {
  memset(app.fb, 0xFF, FB_BYTES); char b[32], q[16]; uint32_t now = hal_now();
  switch (app.screen) {
  case SC_FACE: face(false); break;
  case SC_REST: face(true); break;
  case SC_MENU: { static const char *const M[] = {"ALARMS", "TIMER", "PHONE", "SET CLOCK", "ABOUT", "BACK"}; head(app_unset() ? "SET THE TIME" : "MENU"); for (int i = 0; i < 6; i++) row(i, M[i], "", app.pick == i); break; }
  case SC_ALARMS: head("ALARMS"); for (int i = 0; i < N_ALARMS; i++) { const alarm_t *a = &app.set.alarm[i]; hm(b, a->h, a->mi); row(i, b, a->on ? "ON" : "OFF", app.pick == i); } text(10, 182, app.pick == N_ALARMS ? "> BACK" : "BACK", 2, 1); break;
  case SC_ALARM: { const alarm_t *a = &app.draft; head(a->label[0] ? a->label : "ALARM"); hm(b, a->h, a->mi); text(28, 44, b, 5, 1); if (app.field < 2) rect(app.field ? 118 : 28, 84, app.field ? 172 : 82, 88, 1);
      days(b, a->days); row(3, "DAYS", b, app.field == 2); row(4, "ALARM", a->on ? "ON" : "OFF", app.field == 3); row(5, "SAVE", "", app.field == 4); break; }
  case SC_TIMER: head("TIMER"); if (app.timer_at) { cal_t c; cal_from(app.timer_at, &c); mid(52, "RINGS AT", 2); hm(b, c.h, c.mi); mid(82, b, 5); mid(150, "PRESS TO CANCEL", 2); } else { num(b, app.timer_min); mid(60, b, 7); mid(120, "MINUTES", 2); mid(160, app.timer_min ? "PRESS TO START" : "PRESS TO LEAVE", 2); } break;
  case SC_CLOCK: { head("SET CLOCK"); hm(b, app.edit.h, app.edit.mi); text(28, 38, b, 5, 1); if (app.field < 2) rect(app.field ? 118 : 28, 78, app.field ? 172 : 82, 81, 1); num(q, app.edit.y); row(3, "YEAR", q, app.field == 2); row(4, "MONTH", MO[app.edit.mo - 1], app.field == 3); num(q, app.edit.d); row(5, "DAY", q, app.field == 4); mid(180, app.field == 5 ? "> PRESS TO SET <" : "SET", 2); break; }
  case SC_PHONE: { head("PHONE"); int n = 0; for (int i = 0; i < N_ALARMS; i++) n += app.got >> i & 1; mid(44, "LAY WATCH ON", 2); mid(64, "PHONE SCREEN", 2);
      if (app.got & 0x80) { cal_t c; cal_from(now, &c); char *p = put(b, "TIME SET "); hm(p, c.h, c.mi); mid(100, b, 2); } else if (app.set.last_sync) { cal_t c; cal_from(app.set.last_sync, &c); char *p = put(b, "LAST "); p = num(p, c.d); *p++ = ' '; put(p, MO[c.mo - 1]); mid(100, b, 2); }
      if (n) { char *p = num(b, (unsigned)n); put(p, n == 1 ? " ALARM SET" : " ALARMS SET"); mid(124, b, 2); } mid(166, "PRESS TO LEAVE", 2); break; }
  case SC_ABOUT: { head("ABOUT"); uint32_t n = app.set.redraws + app.set.fulls; num(put(b, "SOFTWARE "), FW_VERSION); wrap(36, b, 2, 15, 1); num(put(b, "REDRAWS "), n); wrap(58, b, 2, 15, 1); num(put(b, "OF 1000000 "), 0); num(put(put(b, "DISPLAY "), ""), n / 10000); strcat(b, "%"); wrap(80, b, 2, 15, 1); num(put(b, "CELL MV "), hal_cell_mv()); wrap(102, b, 2, 15, 1); int t = hal_temp() / 10; num(put(b, t < 0 ? "TEMP -" : "TEMP "), (unsigned long)(t < 0 ? -t : t)); strcat(b, " C"); wrap(124, b, 2, 15, 1); mid(170, "PRESS TO LEAVE", 2); break; }
  case SC_RING: { cal_t c; cal_from(now, &c); rect(0, 0, W - 1, H - 1, 1); const char *l = app.ring_alarm < 0 ? "TIMER" : app.set.alarm[app.ring_alarm].label[0] ? app.set.alarm[app.ring_alarm].label : "ALARM"; text((W - text_w(l, 3)) / 2, 20, l, 3, 0); hm(b, c.h, c.mi); text((W - text_w(b, 6)) / 2, 70, b, 6, 0); if (app.ring_alarm >= 0) text((W - text_w("TURN TO SNOOZE", 2)) / 2, 140, "TURN TO SNOOZE", 2, 0); text((W - text_w("PRESS TO STOP", 2)) / 2, 164, "PRESS TO STOP", 2, 0); break; }
  case SC_NOTE: head("MESSAGE"); wrap(34, app.note_title, 2, 15, 2); wrap(76, app.note_body, 2, 15, 5); mid(180, "PRESS TO CLEAR", 1); break;
  case SC_COLD: { cal_t c; cal_from(now, &c); bool cold = hal_temp() < 250; mid(40, cold ? "TOO COLD" : "TOO HOT", 3); mid(72, "TO SHOW TIME", 2); hm(b, c.h, c.mi); char l[24]; put(put(l, "PAUSED AT "), b); mid(120, l, 2); mid(150, "ALARMS STILL WORK", 1); break; }
  case SC_CELL: mid(50, "CHANGE", 4); mid(90, "CELL", 4); mid(140, "CR2450", 2); mid(164, "NO TIME SHOWN", 2); break;
  case SC_FAULT: mid(80, "DISPLAY FAULT", 2); break;
  }
}
