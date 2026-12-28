// Everything the watch needs from its hardware. Each target (test, browser, STM32) supplies these.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

uint32_t hal_now(void);                                 // seconds since 2000-01-01 00:00, local time
void hal_set_time(uint32_t t);
void hal_wake_at(uint32_t t);                           // sleep until then, or until something happens
int16_t hal_temp(void);                                 // tenths of a degree C, at the display
uint16_t hal_cell_mv(void);                             // cell voltage measured under load
bool hal_panel(const uint8_t *fb, bool full);           // draw 200 x 200, 1 = white. false = the panel did not answer
void hal_panel_off(void);                               // cut power to the panel; the picture stays
void hal_buzz(uint8_t pulses);                          // short pulses; 0 stops
void hal_trim(int16_t ppm10);                           // crystal correction, tenths of a part per million
bool hal_nv_read(uint8_t slot, void *p, size_t n);
bool hal_nv_write(uint8_t slot, const void *p, size_t n);
void hal_link(bool on);                                 // power for the phone link
void hal_tx(const uint8_t *p, size_t n);
