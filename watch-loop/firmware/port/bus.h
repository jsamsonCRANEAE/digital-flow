// What the part drivers and the main loop may ask of the chip. chip.c answers on the STM32, test/port_test.c on a PC.
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

// ---- time. One tick is 1/1024 s. It never jumps when the clock is set, and wraps after 48 days: compare differences only ----
uint32_t bus_ticks(void);
void bus_us(uint32_t us);                                                             // spins, so keep it short
#define MS(ms) ((uint32_t)(ms) * 1024u / 1000u + 1u)
static inline bool due(uint32_t now, uint32_t at) { return (int32_t)(now - at) >= 0; }

// ---- sleep. Anything that happened since the last look makes it return at once, so nothing is lost ----
enum { F_MOTION = 1, F_BUSY = 2, F_ALARM = 4, F_TICK = 8, F_RX = 16 };
uint32_t bus_flags(void);                                                             // what happened since the last call
void bus_sleep(uint32_t ticks);                                                       // until then, or until a flag is raised
void bus_alarm(uint32_t t);                                                           // raise F_ALARM at this second since 2000; 0 = never
void bus_dog(void);                                                                   // the watchdog bites 2 minutes after the last call
void bus_fast(bool on);                                                               // 16 MHz for drawing and sums, 4 MHz for the rest

// ---- wires ----
bool bus_i2c(uint8_t addr, const uint8_t *out, size_t n, uint8_t *in, size_t m);      // write n bytes, then read m. false = no answer
void bus_spi(bool data, const uint8_t *p, size_t n);                                  // to the display
void bus_panel(bool on);                                                              // its supply. Off drives every wire to it low first
void bus_panel_reset(bool held);
bool bus_busy(void);                                                                  // the display is working
bool bus_moved(void);                                                                 // the motion sensor holds an interrupt line up
void bus_motor(bool on);                                                              // the motor driver's supply
void bus_link(bool on);                                                               // light sensor and serial in
bool bus_light(uint16_t *v);                                                          // next sample, one every 2 ms
bool bus_rx(uint8_t *b);
void bus_tx(const uint8_t *p, size_t n);
int16_t bus_temp(void);                                                               // tenths of a degree C
uint16_t bus_cell_mv(void);

// ---- the two settings pages ----
enum { PAGE_BYTES = 2048 };
bool bus_flash_erase(uint8_t slot);
bool bus_flash_put(uint8_t slot, uint32_t at, const uint32_t w[2]);                   // 8 bytes at a multiple of 8
bool bus_flash_get(uint8_t slot, uint32_t at, uint32_t w[2]);                         // false = torn by a power cut

// ---- waiting, in main.c: the knob and the motor carry on meanwhile ----
void wait_ms(uint32_t ms);
int32_t wait_panel(uint32_t limit_ms);                                                // asleep while the display is busy. How long it took, or -1
