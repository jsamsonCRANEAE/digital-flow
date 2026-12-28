// The watch, with no hardware in it. One event in, one screen and one wake-up time out.
#pragma once
#include "hal.h"

#define FW_VERSION 1
#define W 200
#define H 200
#define FB_BYTES (W / 8 * H)

// ---- calendar ----
typedef struct { uint16_t y; uint8_t mo, d, h, mi, s, wd; } cal_t;                 // wd: 0 = Monday
void cal_from(uint32_t t, cal_t *c);
uint32_t cal_to(uint16_t y, uint8_t mo, uint8_t d, uint8_t h, uint8_t mi, uint8_t s);
uint8_t cal_days(uint16_t y, uint8_t mo);

// ---- settings kept in flash ----
#define N_ALARMS 6
#define N_DST 6
typedef struct { uint8_t h, mi, days, on; char label[9]; uint8_t pad[3]; uint32_t rang; } alarm_t; // days: bit 0 = Monday; 0 = once. rang: nothing at or before this moment rings
typedef struct { uint32_t at; int16_t minutes; uint16_t pad; } dst_t;               // clock moves by this much when it reaches 'at'
typedef struct {
  alarm_t alarm[N_ALARMS]; dst_t dst[N_DST];
  uint32_t last_sync, redraws, fulls; int16_t trim; uint8_t quiet, spare; uint16_t resets, pad;
} settings_t;
bool store_load(settings_t *s);                                                     // false = nothing valid, defaults used
bool store_save(const settings_t *s);

// ---- events ----
typedef enum { EV_WAKE, EV_TURN, EV_PRESS, EV_LIFT, EV_STILL, EV_MOVE, EV_RX } ev_kind;
typedef struct { ev_kind kind; int8_t steps; const uint8_t *data; uint8_t len; } ev_t;

typedef enum { SC_FACE, SC_REST, SC_MENU, SC_ALARMS, SC_ALARM, SC_TIMER, SC_CLOCK, SC_PHONE, SC_ABOUT, SC_RING, SC_NOTE, SC_COLD, SC_CELL, SC_FAULT } screen_t;
typedef struct {
  settings_t set; screen_t screen; uint8_t field, pick, ring_left, snoozes, partials, low_reads; int8_t ring_alarm, snooze_alarm;
  uint32_t shown_min, ui_until, snooze_at, timer_at, ring_at, last_draw, next_tick, last_check, tokens_at, buzz_at, born; int32_t tokens;   // tokens: thousandths of a redraw
  uint16_t timer_min; cal_t edit; alarm_t draft; bool worn, locked, dead, dirty, link; uint8_t cell_low, got;                          // got: what the phone has set so far. bit 7 = the time, bits 0 to 5 = alarms
  char note_title[22], note_body[66]; uint8_t fb[FB_BYTES];
  uint32_t n_part, n_full, n_buzz, n_wake, n_link_s;                                 // counters the power model reads
} app_t;
extern app_t app;
void app_clock_changed(uint32_t before);                                            // after any jump of the clock
void app_set_alarm(uint8_t i, const alarm_t *a);
bool app_unset(void);                                                               // nobody has set the clock yet
void app_start(void);
void app_event(const ev_t *e);
uint32_t alarm_next(const alarm_t *a, uint32_t now);                                // 0 = never
uint32_t app_next_alarm(uint32_t now, int8_t *which);

// ---- drawing ----
void px(int x, int y, bool black);
void rect(int x0, int y0, int x1, int y1, bool black);
void frame(int x0, int y0, int x1, int y1);
void dot(int cx10, int cy10, int r10, int mode);                                    // tenths of a pixel; 0 = ring, 1 = black
int text(int x, int y, const char *s, int scale, bool black);                       // returns the x after it
int text_w(const char *s, int scale);
bool glyph_dot(char ch, int c, int r);                                               // is this dot of the 5 x 7 letter on?
uint16_t moon_age(uint32_t t);
void draw_screen(void);

// ---- phone messages ----
enum { MSG_HELLO = 1, MSG_STATUS, MSG_TIME, MSG_DST, MSG_ALARM, MSG_NOTE, MSG_ACK, MSG_ERR };
#define MSG_MAX 96
uint16_t crc16(const uint8_t *p, size_t n);
void link_reset(void);
void light_reset(void);                                                             // the phone's screen, flashing through the clear back
bool light_sample(uint16_t brightness, uint8_t ms);
bool light_synced(void);
void link_rx(const uint8_t *p, size_t n);                                           // any split of the byte stream
