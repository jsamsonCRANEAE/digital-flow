// The four parts on the board. Portable: they reach the hardware only through bus.h.
#pragma once
#include "bus.h"

// ---- display, SSD1681 ----
bool epd_draw(const uint8_t *fb, bool full);                                          // 200 x 200, 1 = white. Always ends with the power cut
void epd_off(void);
extern int32_t epd_took;                                                              // how long it was busy with the last redraw, ms. -1 = until we gave up

// ---- knob, TMAG5273 ----
typedef struct { int16_t q[8], raw[3]; uint8_t n; bool moved, foreign; } knob_t;       // q: what happened, in order: clicks turned, or 0 for a press. raw: the last look, KNOB_MT to 1 mT
extern knob_t knob;
bool knob_next(int *clicks);                                                          // the oldest of them
void knob_start(void);                                                                // forget where the knob was: it may have moved while unwatched
void knob_poll(uint32_t now);
void knob_stop(void);
void knob_forget(void);
bool knob_feed(int32_t x, int32_t y, int32_t z, uint32_t now, bool sure);             // one reading. true = look again with less noise
int32_t knob_angle(int32_t x, int32_t y);                                             // 65536 to a turn
bool knob_look(int32_t uT[3], uint32_t *id);
enum { KNOB_MT = 820 };                                                               // counts in 1 mT

// ---- wrist, BMA400 ----
enum { M_LIFT = 1, M_STILL = 2, M_MOVE = 4, M_TAP = 8 };
bool motion_start(void);
void motion_taps(bool on);
bool motion_pull(int v[3]);
bool motion_check(int mg[3]);                                                         // self-test. Right is at least 1500, 1200, 250
void motion_lines(bool idle_high);
uint32_t motion_read(bool shaken);                                                         // which of the above happened. shaken = our own motor was running

// ---- vibration motor, DRV2605L ----
void motor_buzz(uint8_t pulses);
enum { MOTOR_THERE = 1, MOTOR_RIGHT_CHIP = 2, MOTOR_FITTED = 4 };
uint32_t motor_check(void);
bool motor_run(uint32_t now, uint32_t *next);                                         // false = finished. Otherwise when to call again

// ---- settings ----
bool nv_read(uint8_t slot, void *p, size_t n);
bool nv_write(uint8_t slot, const void *p, size_t n);

// ---- the main loop, in main.c ----
void begin(void);
void selftest(bool patient);                                                          // offers the test menu on the serial line for a moment
void loop(void);                                                                      // one event at most, then sleep
