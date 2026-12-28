// Pretend parts for the hardware layer: they keep registers, time and power as the real ones are documented to, and complain when misused.
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct {
  double us; int errors; const char *first; unsigned seed;                            // time, and how often a part was mistreated
  // display
  struct { bool power, rst, cs, dc, sleep, stuck, absent; double on_at, rst_at, busy_to; uint8_t ram[2][5000], glass[5000], reg[256][8]; int cmd, n, x, y; int fulls, quicks; double active; } p;
  // knob sensor and the magnet
  struct { uint8_t reg[32], ptr; bool asleep, dead; double awake_at, done_at; double turn, push, dx, dy, tilt, phone[3], hall[3], gain, noise; double charge; int looks; } k;     // turn in degrees, push and offset in mm, fields in mT, charge in uC. hall: the sensor's own error
  // motion sensor
  struct { uint8_t reg[128], ptr, stat[3]; double g[3], ref[3], slow[3], off_since, still_since, at; bool dead, broken; } w;     // g: along the part's own axes. broken: answers, but its mass does not move
  // motor driver
  struct { uint8_t reg[64], ptr; bool power, stuck, loose; double on_at, last_on, run; int pulses; bool on; } m;                                                         // loose: the driver is there but no motor
} sim_t;
extern sim_t S;
void sim_reset(void);
void sim_err(const char *what);
void sim_panel_pins(bool power, bool rst, bool cs, bool dc);                          // call after every change
void sim_spi(uint8_t b);
bool sim_busy(void);
bool sim_i2c(uint8_t addr, bool read, uint8_t *b, bool first);                        // one byte; false = not acknowledged
bool sim_i2c_addr(uint8_t addr);
void sim_motor_power(bool on);
void sim_wrist(void);                                                                 // let the motion sensor look at the world now
bool sim_int1(void); bool sim_int2(void);
void sim_tap(void);                                                                   // two knocks on the glass
void sim_field(double b[3]);
double sim_rand(void);                                                                // normal, 1 rms
