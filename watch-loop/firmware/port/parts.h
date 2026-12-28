// The four parts on the board. Portable: they reach the hardware only through bus.h.
#pragma once
#include "bus.h"

// ---- display, SSD1681 ----
bool epd_draw(const uint8_t *fb, bool full);                                          // 200 x 200, 1 = white. Always ends with the power cut
void epd_off(void);

// ---- knob, TMAG5273 ----
typedef struct { int16_t q[8]; uint8_t n; bool moved, foreign; } knob_t;               // what happened, in order: clicks turned, or 0 for a press
extern knob_t knob;
bool knob_next(int *clicks);                                                          // the oldest of them
void knob_start(void);                                                                // forget where the knob was: it may have moved while unwatched
void knob_poll(uint32_t now);
void knob_stop(void);
bool knob_feed(int32_t x, int32_t y, int32_t z, uint32_t now, bool sure);             // one reading. true = look again with less noise
int32_t knob_angle(int32_t x, int32_t y);                                             // 65536 to a turn

// ---- wrist, BMA400 ----
enum { M_LIFT = 1, M_STILL = 2, M_MOVE = 4, M_TAP = 8 };
bool motion_start(void);
void motion_taps(bool on);
uint32_t motion_read(bool shaken);                                                         // which of the above happened. shaken = our own motor was running

// ---- vibration motor, DRV2605L ----
void motor_buzz(uint8_t pulses);
bool motor_run(uint32_t now, uint32_t *next);                                         // false = finished. Otherwise when to call again

// ---- settings ----
bool nv_read(uint8_t slot, void *p, size_t n);
bool nv_write(uint8_t slot, const void *p, size_t n);

// ---- the main loop, in main.c ----
void begin(void);
void loop(void);                                                                      // one event at most, then sleep
