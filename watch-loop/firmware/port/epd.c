// Good Display GDEY0154D67, a 200 x 200 panel with an SSD1681 driver.
// Commands and update codes: SSD1681 sheet rev 0.13, table 7-1 and figure 8-1. The order follows GxEPD2_154_GDEY0154D67.cpp, which is proven on this panel.
#include "parts.h"
#include <string.h>
enum { SIDE = 200, ROW = SIDE / 8, BYTES = ROW * SIDE };
enum { RISE_MS = 140,                                                                 // the board slows its switch: up to 132 ms to fill 200 uF at about 12 mA. Sooner, the display is fed through its signal pins (electronics/schematic.py)
       FULL_LIMIT = 10000, QUICK_LIMIT = 5000, TOO_SHORT = 100 };        // the maker says 2 s and 0.26 s at 25 C, GxEPD2 measured 1.9 and 0.46, and the cold makes both longer
int32_t epd_took;
static uint8_t last[BYTES]; static bool known;                                        // what the glass shows now. The driver forgets it when its power goes

static void cmd(uint8_t c) { bus_spi(false, &c, 1); }
static void send(uint8_t c, const uint8_t *p, size_t n) { cmd(c); bus_spi(true, p, n); }
#define SEND(c, ...) do { static const uint8_t d[] = {__VA_ARGS__}; send(c, d, sizeof d); } while (0)
static void fill(uint8_t ram, const uint8_t *p) { SEND(0x4E, 0); SEND(0x4F, 0, 0); send(ram, p, BYTES); }

static bool draw(const uint8_t *fb, bool full) {
  bus_panel(true); wait_ms(RISE_MS); bus_panel_reset(true); wait_ms(1); bus_panel_reset(false); wait_ms(10);
  cmd(0x12); wait_ms(10); if (wait_panel(100) < 0) { epd_took = -1; return false; }                      // software reset
  SEND(0x01, SIDE - 1, 0, 0); SEND(0x11, 3); SEND(0x44, 0, ROW - 1); SEND(0x45, 0, 0, SIDE - 1, 0); SEND(0x18, 0x80);     // 200 lines, left to right and down, whole window, its own thermometer
  if (full) SEND(0x3C, 0x05); else SEND(0x3C, 0x80);                                  // a quick redraw holds the border still instead of driving it white each time
  // Soft start (0x0C) stays at its reset value: that already is the weakest drive with 40 ms steps.
  fill(0x26, full ? fb : last); fill(0x24, fb);                                       // quick: the driver moves only the pixels that differ between the two
  if (full) SEND(0x22, 0xF7); else SEND(0x22, 0xFF);                                  // clock, booster, temperature, waveform 1 or 2, draw, booster off
  cmd(0x20); wait_ms(2); epd_took = wait_panel(full ? FULL_LIMIT : QUICK_LIMIT);
  if (epd_took < TOO_SHORT) return false;                                                 // stuck, or never started: a missing panel is not busy either
  SEND(0x10, 1); return true;                                                         // deep sleep
}
bool epd_draw(const uint8_t *fb, bool full) {
  bool ok = draw(fb, full || !known); if (ok) memcpy(last, fb, BYTES); else { bus_panel_reset(true); wait_ms(1); }       // reset stops the booster even where the power cannot be cut
 
  known = ok; epd_off(); return ok;                                                   // after a failure nobody knows what the glass shows, so the next redraw is full
}
void epd_off(void) { bus_panel(false); }
