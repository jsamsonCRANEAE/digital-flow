// A pretend watch body: clock with drift, temperature, cell, flash that can lose power, and a panel that keeps score.
#pragma once
#include "../core/watch.h"
typedef struct {
  double real, watch; double ppm; int trim; uint32_t wake; int temp; uint16_t mv; bool panel_ok, link; int quick, full, run, worst_run, buzz; uint32_t last_draw_min; screen_t last_screen;
  uint8_t nv[2][1024]; int cut; uint8_t tx[256]; size_t ntx; uint8_t pic[FB_BYTES]; int cold_draws;
} fake_t;
extern fake_t F;
void fake_reset(uint32_t t);
void pass(double seconds);                    // real time goes by; the watch wakes itself when it asked to
void ev(ev_kind k, int steps);
void rx(const uint8_t *p, size_t n);
size_t msg(uint8_t *out, uint8_t type, const uint8_t *p, uint8_t n);
bool shows(const char *s, int scale, bool black, int *px, int *py);   // find printed text on the panel
