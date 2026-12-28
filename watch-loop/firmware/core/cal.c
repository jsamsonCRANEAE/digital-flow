#include "watch.h"
static bool leap(uint16_t y) { return y % 4 == 0; }                                  // right for 2000 to 2099
uint8_t cal_days(uint16_t y, uint8_t mo) { static const uint8_t d[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31}; return mo == 2 && leap(y) ? 29 : d[(mo - 1) % 12]; }
void cal_from(uint32_t t, cal_t *c) {
  uint32_t day = t / 86400, s = t % 86400; c->h = (uint8_t)(s / 3600); c->mi = (uint8_t)(s / 60 % 60); c->s = (uint8_t)(s % 60); c->wd = (uint8_t)((day + 5) % 7);   // 1 January 2000 was a Saturday
  uint16_t y = 2000; for (;;) { uint16_t n = leap(y) ? 366 : 365; if (day < n) break; day -= n; y++; }
  uint8_t m = 1; while (day >= cal_days(y, m)) day -= cal_days(y, m++);
  c->y = y; c->mo = m; c->d = (uint8_t)(day + 1);
}
uint32_t cal_to(uint16_t y, uint8_t mo, uint8_t d, uint8_t h, uint8_t mi, uint8_t s) {
  uint32_t day = d - 1u; for (uint16_t q = 2000; q < y; q++) day += leap(q) ? 366 : 365; for (uint8_t m = 1; m < mo; m++) day += cal_days(y, m);
  return day * 86400u + h * 3600u + mi * 60u + s;
}
