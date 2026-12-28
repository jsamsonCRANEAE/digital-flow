#include "port_sim.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PI 3.14159265358979
sim_t S;
void sim_err(const char *what) { S.errors++; if (!S.first) S.first = what; }
double sim_rand(void) { double s = 0; for (int i = 0; i < 12; i++) { S.seed = S.seed * 1664525u + 1013904223u; s += S.seed / 4294967296.0; } return s - 6; }

// ---- SSD1681 ----
static void panel_por(void) { memset(S.p.reg, 0, sizeof S.p.reg); S.p.reg[0x22][0] = 0xFF; S.p.reg[0x44][1] = 0x15; S.p.reg[0x45][2] = 0x27; S.p.reg[0x45][3] = 1; S.p.reg[0x11][0] = 3; S.p.cmd = -1; S.p.x = S.p.y = 0; }
bool sim_busy(void) { return S.p.power && !S.p.absent && (S.p.sleep || S.us < S.p.busy_to); }
void sim_panel_pins(bool power, bool rst, bool cs, bool dc) {                         // rst and cs as levels: low = active
  if (!power && (rst || cs || dc)) sim_err("a wire to the display is high while its power is off");
  if (power && !S.p.power) { S.p.on_at = S.us; S.p.sleep = false; S.p.busy_to = 0; panel_por(); for (int i = 0; i < 5000; i++) { S.p.ram[0][i] = (uint8_t)(i * 37 ^ 0x5A); S.p.ram[1][i] = (uint8_t)(i * 91 ^ 0x33); } }
  if (!power && S.p.power) { if (S.us < S.p.busy_to && S.p.rst) sim_err("display power cut in the middle of a redraw without a reset"); S.p.active += S.us - S.p.on_at; }
  if (power && S.p.power && (rst || cs || dc) && S.us < S.p.on_at + 132e3) sim_err("a wire to the display is high before its supply is up");      // 33 nF on the switch: up to 132 ms to fill 200 uF
  if (power && S.p.rst && !rst) S.p.rst_at = S.us;
  if (power && !S.p.rst && rst && S.us - S.p.rst_at > 100) { S.p.sleep = false; S.p.busy_to = 0; panel_por(); S.p.rst_at = S.us; }
  S.p.power = power; S.p.rst = rst; S.p.cs = cs; S.p.dc = dc;
}
static void refresh(void) {
  uint8_t c = S.p.reg[0x22][0]; if (S.p.absent) return;
  if (S.p.reg[0x01][0] != 199 || S.p.reg[0x18][0] != 0x80) sim_err("display drawn before it was set up");
  if (c == 0xF7) { memcpy(S.p.glass, S.p.ram[0], 5000); S.p.fulls++; S.p.busy_to = S.us + 1.907e6; }
  else if (c == 0xFF) { for (int i = 0; i < 5000; i++) { uint8_t d = S.p.ram[0][i] ^ S.p.ram[1][i]; S.p.glass[i] = (uint8_t)((S.p.glass[i] & ~d) | (S.p.ram[0][i] & d)); } S.p.quicks++; S.p.busy_to = S.us + 459e3 + 96e3 + 141e3; }       // moves only what the two memories disagree on
  else sim_err("unknown update code");
  if (S.p.stuck) S.p.busy_to = 1e18;
}
void sim_spi(uint8_t b) {
  if (S.p.absent) return;
  if (!S.p.power || !S.p.rst || S.p.cs || S.p.sleep) { sim_err("display spoken to while it cannot hear"); return; }
  if (S.us < S.p.on_at + 142e3) sim_err("display spoken to within 10 ms of power");
  if (sim_busy()) sim_err("display spoken to while busy");
  if (!S.p.dc) { S.p.cmd = b; S.p.n = 0; if (b == 0x12) { panel_por(); S.p.cmd = b; S.p.busy_to = S.us + 1e3; } if (b == 0x20) refresh(); return; }
  int c = S.p.cmd; if (c == 0x24 || c == 0x26) {
    int x0 = S.p.reg[0x44][0], x1 = S.p.reg[0x44][1], y0 = S.p.reg[0x45][0] | S.p.reg[0x45][1] << 8, y1 = S.p.reg[0x45][2] | S.p.reg[0x45][3] << 8; if (S.p.x < 25 && S.p.y < 200) S.p.ram[c == 0x26][S.p.y * 25 + S.p.x] = b; else sim_err("write outside the display");
    if (++S.p.x > x1) { S.p.x = x0; if (++S.p.y > y1) S.p.y = y0; } return;
  }
  if (c < 0) { sim_err("data without a command"); return; }
  if (S.p.n < 8) S.p.reg[c][S.p.n++] = b;
  if (c == 0x4E) S.p.x = b;
  if (c == 0x4F) S.p.y = S.p.reg[c][0] | (S.p.n > 1 ? S.p.reg[c][1] << 8 : 0);
  if (c == 0x10 && b) S.p.sleep = true;
}

// ---- the magnet: a ring 5.4 x 2.8 x 0.98 mm magnetised across, 6.7 mm from the sensor, as a sum of small dipoles ----
void sim_field(double b[3]) {
  double a = -S.k.turn * PI / 180,                                                      // turn counts clockwise, seen from the front. The sensor's X points to 3 o'clock and Y to 12, so its own angle falls
     mx = cos(a), my = sin(a); b[0] = b[1] = b[2] = 0; static double px[96], py[96], pz[96], pw[96]; static int n; if (!n) for (int l = 0; l < 2; l++) for (int r = 0; r < 3; r++) for (int i = 0; i < 16; i++) { double q = 1.4 + 1.3 * (r + .5) / 3; px[n] = q * cos(2 * PI * i / 16); py[n] = q * sin(2 * PI * i / 16); pz[n] = (l - .5) * .49; pw[n++] = q; }
  double sum = 0; for (int i = 0; i < n; i++) sum += pw[i];
  double k = 0.0172e-7 * 1e9 * 1e3 / sum;                                             // mT from mm: mu0/4pi x moment
  for (int i = 0; i < n; i++) { double x = S.k.dx - px[i], y = S.k.dy - py[i], z = 6.7 - S.k.push - pz[i], r2 = x * x + y * y + z * z, r = sqrt(r2), d = 3 * (mx * x + my * y) / r2, w = k * pw[i] / (r2 * r); b[0] += w * (d * x - mx); b[1] += w * (d * y - my); b[2] += w * d * z; }
  double t = S.k.tilt * PI / 180, bx = b[0] * cos(t) + b[2] * sin(t), bz = b[2] * cos(t) - b[0] * sin(t); b[0] = bx; b[2] = bz;
  for (int i = 0; i < 3; i++) b[i] += S.k.phone[i];
  b[0] += 0.03; b[1] -= 0.02; b[2] += 0.035;                                          // the Earth
}
static bool knob_byte(bool read, uint8_t *b, bool first) {
  uint8_t *r = S.k.reg; r[0x0D] = 1; r[0x0E] = 0x49; r[0x0F] = 0x54; if (S.k.dead || S.us < S.k.awake_at) return false;
  if (S.k.done_at && S.us >= S.k.done_at) {
    double f[3]; sim_field(f); int avg = 1 << (r[0] >> 2 & 7); for (int i = 0; i < 3; i++) { double v = (f[i] * S.k.gain + S.k.hall[i] + sim_rand() * S.k.noise * (i == 2 ? .54 : 1) / sqrt(avg)) * 820; int q = (int)lrint(v > 32767 ? 32767 : v < -32768 ? -32768 : v); r[0x12 + 2 * i] = (uint8_t)(q >> 8); r[0x13 + 2 * i] = (uint8_t)q; }
    r[0x18] |= 1; S.k.done_at = 0; S.k.looks++;
  }
  if (read) { *b = r[S.k.ptr & 31]; S.k.ptr++; return true; }
  if (first) { S.k.ptr = *b & 0x7F; if (*b & 0x80) { if (r[1] & 3) sim_err("knob sensor asked to measure while not in standby"); if ((r[2] >> 4 & 7) != 7) sim_err("knob sensor: not all three axes on"); int t = 70 + (25 << (r[0] >> 2 & 7)) * 3 + 25; S.k.done_at = S.us + t; r[0x18] &= (uint8_t)~1; S.k.charge += t * 2.3e-3; } return true; }
  r[S.k.ptr & 31] = *b; if (S.k.ptr++ == 1) S.k.asleep = (*b & 3) == 1;
  return true;
}

// ---- BMA400 ----
static bool wrist_byte(bool read, uint8_t *b, bool first) {
  uint8_t *r = S.w.reg; if (S.w.dead) return false;
  if (!read) { if (first) { S.w.ptr = *b; return true; } if (S.w.ptr == 0x7E && *b == 0xB6) { memset(r, 0, 128); memset(S.w.stat, 0, 3); r[0] = 0x90; r[0x24] = 0x22; } else if (S.w.ptr < 128) { if (S.w.ptr == 0x19 && r[0x19] != *b) { memcpy(S.w.ref, S.w.g, sizeof S.w.ref); S.w.still_since = S.us; S.w.off_since = 0; } r[S.w.ptr] = *b; } S.w.ptr++; return true; }
  uint8_t p = S.w.ptr++; if (p >= 0x0E && p <= 0x10) { *b = S.w.stat[p - 0x0E]; S.w.stat[p - 0x0E] = 0; }
  else if (p >= 4 && p <= 9) { int ax = (p - 4) / 2; double self = r[0x7D] & 1 << ax && !S.w.broken ? (double[]){.95, .8, .2}[ax] * (r[0x7D] & 8 ? -1 : 1) : 0; int v = (int)lrint((S.w.g[ax] + self) * 512) & 0xFFF; *b = (uint8_t)(p & 1 ? v >> 8 : v); if ((r[0x1A] >> 6) != 1) sim_err("motion sensor not at 4 g"); }
  else *b = r[p & 127];
  return true;
}
void sim_wrist(void) {
  uint8_t *r = S.w.reg; double dt = S.us - S.w.at; S.w.at = S.us; int mode = r[0x19] & 3; double far = 0, off = 0; if (S.w.dead) return;
  for (int i = 0; i < 3; i++) { S.w.slow[i] += (S.w.g[i] - S.w.slow[i]) * (1 - exp(-dt / 160e3)); far = fmax(far, fabs((mode == 2 && r[0x35] & 0x10 ? S.w.slow[i] : S.w.g[i]) - S.w.ref[i])); off = fmax(off, fabs(S.w.g[i] - S.w.slow[i])); }
  if (mode == 2) {
    if (far > r[0x36] * .008) { if (!S.w.off_since) S.w.off_since = S.us; if (S.us - S.w.off_since >= r[0x38] * 10e3 && off < .08) { if (r[0x1F] & 2) S.w.stat[0] |= 2; memcpy(S.w.ref, S.w.g, sizeof S.w.ref); S.w.off_since = 0; } } else S.w.off_since = 0;
    if (off > r[0x4C] * .008 || !(r[0x1F] & 8)) S.w.still_since = S.us;
    if (S.us - S.w.still_since >= (r[0x4D] << 8 | r[0x4E]) * 10e3) { S.w.stat[0] |= 8; S.w.still_since = S.us; }
  } else if (mode == 1 && r[0x2D] & 2 && far > r[0x30] * .03125) { S.w.stat[0] |= 1; memcpy(S.w.ref, S.w.g, sizeof S.w.ref); }
}
void sim_tap(void) { uint8_t *r = S.w.reg; if ((r[0x19] & 3) == 2 && (r[0x1A] & 15) == 9 && r[0x20] & 8) S.w.stat[1] |= 8; }
bool sim_int1(void) { return !S.w.dead && ((S.w.stat[0] & S.w.reg[0x21] & 0x0B) != 0) == ((S.w.reg[0x24] & 2) != 0); }       // bit 1: high when raised; otherwise high at rest
bool sim_int2(void) { return !S.w.dead && (S.w.stat[1] & 8 && S.w.reg[0x23] & 0x40) == ((S.w.reg[0x24] & 0x20) != 0); }

// ---- DRV2605L ----
static void motor_look(void) {
  uint8_t *r = S.m.reg; int level = r[0x1D] & 8 ? r[2] - 127 : (int8_t)r[2]; bool on = S.m.power && r[1] == 5 && abs(level) > 2; if (on == S.m.on) return;       // unsigned: 0 is full drive backwards and 127 is rest
  if (on) { S.m.pulses++; S.m.last_on = S.us; if (!(r[0x1A] & 0x80)) sim_err("motor driver set for the wrong kind of motor"); if (!(r[0x1D] & 1)) sim_err("motor driver not in open loop"); if (r[0x17] > 45 || !r[0x17]) sim_err("motor driven too hard"); double hz = 1e6 / (r[0x20] * 98.46); if (hz < 220 || hz > 250) sim_err("motor off its note"); } else S.m.run += S.us - S.m.last_on;
  S.m.on = on;
}
void sim_motor_power(bool on) { if (on && !S.m.power) { memset(S.m.reg, 0, sizeof S.m.reg); S.m.reg[1] = 0x40; S.m.reg[0x1A] = 0x36; S.m.reg[0x1D] = 0xA0; S.m.reg[0] = 0xE0; S.m.on_at = S.us; } S.m.power = on; motor_look(); }
static bool motor_byte(bool read, uint8_t *b, bool first) {
  if (!S.m.power || S.m.stuck) return false;
  if (S.us - S.m.on_at < 250) { sim_err("motor driver spoken to within 250 us of power"); return false; }
  if (read) *b = S.m.reg[S.m.ptr++ & 63]; else if (first) S.m.ptr = *b; else { int p = S.m.ptr++ & 63; S.m.reg[p] = *b; if (p == 0x0C && *b & 1 && S.m.reg[1] == 6) { S.m.reg[0x0C] = 0; S.m.reg[0] = S.m.loose ? 0xE8 : 0xE0; } motor_look(); }
  return true;
}

bool sim_i2c_addr(uint8_t a) {
  if (a == 0x35) { if (S.k.dead) return false; if (S.k.asleep) { S.k.asleep = false; S.k.awake_at = S.us + 50; return false; } return S.us >= S.k.awake_at; }        // being spoken to is what wakes it
  return a == 0x14 ? !S.w.dead : a == 0x5A && S.m.power && !S.m.stuck;
}
bool sim_i2c(uint8_t a, bool read, uint8_t *b, bool first) { return a == 0x35 ? knob_byte(read, b, first) : a == 0x14 ? wrist_byte(read, b, first) : a == 0x5A ? motor_byte(read, b, first) : false; }
void sim_reset(void) { memset(&S, 0, sizeof S); S.seed = 1; S.k.noise = .125; S.k.gain = 1; S.w.reg[0] = 0x90; S.w.reg[0x24] = 0x22; S.w.g[2] = -1; for (int i = 0; i < 5000; i++) S.p.glass[i] = (uint8_t)(i * 13); }        // face up; something old on the glass
