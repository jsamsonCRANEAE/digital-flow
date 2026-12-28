// Runs the real images, build/fw-board and build/fw-bench, on a pretend STM32U073: a Cortex-M0+ and the few peripherals port/chip.c uses, wired to the pretend parts in port_sim.c.
// It counts cycles, so it also says how long the watch is awake. Its rules come from ST's manual, data sheet and errata (RM0503, DS14548, ES0602), like the code it runs: a shared misreading would not show.
#include "../core/watch.h"
#include "port_sim.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#undef W
#undef H
static uint8_t flash[256 << 10], ram[40 << 10]; static bool bad[256 << 7]; static uint32_t R[16], M[1 << 17], pend, primask, active, vtor;       // M: plain registers, by the low bits of their address
static bool fN, fZ, fC, fV, nmi; static double mhz = 4, awake_us, stop_us, doze_us, fast_us, charge, stall_us; static uint64_t cycles, instr; static uint32_t resets, why = 1u << 27, deepest = ~0u;
static void die(const char *s) { printf("  EMULATOR: %s, pc %08x lr %08x at %.6f s\n", s, R[15], R[14], S.us / 1e6); if (S.first) printf("  %s\n", S.first); exit(1); }

// ---- peripherals ----
#define REG(a) M[((a) >> 2 & 0xFFFF) | ((a) >> 28 == 5 ? 0x10000 : 0)]
enum { RCC = 0x40021000, PWR = 0x40007000, FLR = 0x40022000, RTC = 0x40002800, TAMP = 0x4000B000, IWDG = 0x40003000, GA = 0x50000000, GB = 0x50000400, EXTI = 0x40021800, I2C = 0x40005400, SPI = 0x40013000, ADC = 0x40012400, ADCC = 0x40012708, UART = 0x40004400, DBG = 0x40015800, SYSC = 0x40010000 };
static double lse_at, rtc0, wut_at, adc_at, flash_at, dog_at, i2c_at, spi_at; static uint32_t rtc_sec, sr, nvic_on, key, optkey, exti_r, exti_f, adc_val, lines, uart_n, dog_len; static bool rtc_init, adc_ok, dog; static uint8_t uart[1 << 16], uin[64]; static double adc_rest, wut_ok; static bool bench, blank_cal; static uint64_t tick0; static uint32_t tick_ctl; static int uin_n, uin_i; static uint16_t (*light)(void);
static struct { int left, dir, addr, got; bool first, tc, stop, nack, rx; uint8_t b; } I;
static double rtc_t(void) { uint32_t c = REG(RTC + 0x28); double f = 1 + ((c >> 15 & 1) * 512.0 - (c & 511)) / 1048576; return rtc_init ? 0 : (S.us - rtc0) / 1e6 * f; }     // seconds since it was last set
static bool clocked(uint32_t a) {
  uint32_t e1 = REG(RCC + 0x58), e2 = REG(RCC + 0x60), io = REG(RCC + 0x4C), p = a & ~0x3FFu; return p == RTC || p == TAMP ? e1 >> 10 & 1 : p == PWR ? e1 >> 28 & 1 : p == I2C ? e1 >> 21 & 1 : p == UART ? e1 >> 17 & 1 : p == SPI ? e2 >> 12 & 1 : p == ADC ? e2 >> 20 & 1 : p == GA ? io & 1 : p == GB ? io >> 1 & 1 : true;
}
static void pins(void) {                                                              // what the outputs do to the parts
  uint32_t ma = REG(GA), mb = REG(GB), oa = REG(GA + 0x14), ob = REG(GB + 0x14);
#define OUTA(p) ((ma >> 2 * (p) & 3) == 1 && oa >> (p) & 1)
  if (bench) { sim_panel_pins(true, (mb & 3) == 1 && ob & 1, OUTA(4), OUTA(6)); sim_motor_power(true); return; }      // the breakout boards always have power
  if (OUTA(8) != S.p.power || ((mb & 3) == 1 && (ob & 1)) != S.p.rst || OUTA(4) != S.p.cs || OUTA(6) != S.p.dc || (!OUTA(8) && (OUTA(5) || OUTA(7)))) sim_panel_pins(OUTA(8), (mb & 3) == 1 && ob & 1, OUTA(4) || (!OUTA(8) && (OUTA(5) || OUTA(7))), OUTA(6));
  if (OUTA(15) != S.m.power) sim_motor_power(OUTA(15));
}
static void tick(void) {                                                              // time has passed: raise what is due
  sim_wrist(); uint32_t now = (uint32_t)sim_busy() << 1 | (uint32_t)sim_int2() << 3 | (uint32_t)sim_int1() << 5, up = now & ~lines, down = lines & ~now; lines = now;
  uint32_t portb = REG(EXTI + 0x60), port5 = REG(EXTI + 0x64); if ((portb >> 8 & 255) != 1) down &= ~2u;
  if (portb >> 24 != 1) up &= ~8u;
  if ((port5 >> 8 & 255) != 1) up &= ~32u;
  exti_r |= up & REG(EXTI); exti_f |= down & REG(EXTI + 4);
  if (REG(RTC + 0x18) >> 10 & 1 && wut_at && S.us >= wut_at) { sr |= 4; uint32_t c = REG(RTC + 0x18) & 7; wut_at += (REG(RTC + 0x14) + 1) * (c == 4 ? 1e6 : (16 >> c) / 32768.0 * 1e6); }
  static double last; double t = rtc_t(); if (REG(RTC + 0x18) >> 8 & 1 && !rtc_init) { uint32_t a = REG(RTC + 0x40), s = rtc_sec + (uint32_t)t; if (floor(last) != floor(t)) { cal_t c; cal_from(s, &c); uint32_t w = (uint32_t)((c.d / 10 << 4 | c.d % 10) << 24 | (c.h / 10 << 4 | c.h % 10) << 16 | (c.mi / 10 << 4 | c.mi % 10) << 8 | (c.s / 10 << 4 | c.s % 10)); if (w == (a & 0x3F3F7F7F)) sr |= 1; } } last = t;
  uint32_t cr = REG(RTC + 0x18), im = REG(EXTI + 0x80), e = (exti_r | exti_f) & im; bool rtc = ((sr & 1 && cr >> 12 & 1) || (sr & 4 && cr >> 14 & 1)) && im >> 28 & 1;
  if (REG(UART) & 4 && uin_i < uin_n && REG(UART) >> 5 & 1) pend |= 1u << 28;
  if (rtc) pend |= 1u << 2;
  if (e & 3) pend |= 1u << 5;
  if (e & 12) pend |= 1u << 6;
  if (e & 0xFFF0) pend |= 1u << 7;
  if (uin_i < uin_n && (REG(GA) >> 6 & 3) == 0 && !(portb >> 24) && REG(EXTI + 4) & 8) { exti_f |= 8; uin_i++; }                    // a key struck while the line is only watched for an edge
  if (dog && S.us - dog_at > dog_len / 32e3 * 1e6) { die("the watchdog bit"); }
}
static void reboot(uint32_t cause);
static uint32_t rd_reg(uint32_t a) {
  if (!clocked(a)) { die("read from a peripheral without a clock"); return 0; }
  uint32_t v = REG(a); switch (a) {
  case DBG: return 0x10006489;
  case RCC: return v | 2 | (v >> 8 & 1) << 10;
  case RCC + 0x90: return v | (v & 1 && S.us > lse_at ? 2 : 0);
  case RCC + 0x94: return v | (v & 1) << 1 | why;
  case FLR + 0x10: return S.us < flash_at ? 1u << 16 : v;
  case RTC: case RTC + 4: { cal_t c; cal_from(rtc_sec + (uint32_t)rtc_t(), &c); int y = c.y - 2000; return a == RTC ? (uint32_t)((c.h / 10 << 4 | c.h % 10) << 16 | (c.mi / 10 << 4 | c.mi % 10) << 8 | (c.s / 10 << 4 | c.s % 10)) : (uint32_t)((y / 10 << 4 | y % 10) << 16 | (c.wd + 1) << 13 | (c.mo / 10 << 4 | c.mo % 10) << 8 | (c.d / 10 << 4 | c.d % 10)); }
  case RTC + 8: { double t = rtc_t(); return 1023 - (uint32_t)((t - floor(t)) * 1024); }
  case RTC + 0xC: { cal_t c; cal_from(rtc_sec, &c); return (v & 0x80) | (REG(RTC + 0x18) >> 10 & 1 || S.us < wut_ok ? 0 : 4) | (v & 0x80 ? 0x40 : 0) | (c.y > 2000 && REG(RCC + 0x90) >> 15 & 1 ? 0x10 : 0); }
  case RTC + 0x50: return sr;
  case IWDG + 0xC: return 1u << 8;
  case GA + 0x10: return REG(GA + 0x14);
  case GB + 0x10: { uint32_t m = REG(GB), i = 0xC0; for (int p = 0; p < 6; p++) if ((m >> 2 * p & 3) == 0) i |= lines & 1u << p; return i | (uint32_t)(sim_busy() && !(m >> 2 & 3)) << 1; }
  case EXTI + 0xC: return exti_r;
  case EXTI + 0x10: return exti_f;
  case I2C + 0x18: {
    if (!(REG(I2C) & 1)) return 1;
    if (S.us < i2c_at) return 0x8001;
    if (I.addr < 0) return I.stop ? 0x21 : 1;
    if (I.nack) return 0x10 | 1 | (I.stop ? 0x20 : 0);
    if (!I.left) { if (REG(I2C + 4) >> 25 & 1) return 0x21; return 0x8041; }
    static int spurious; uint32_t berr = ++spurious % 97 == 0 ? 0x100 : 0;                 // bus errors that never happened (ES 2.8.2)
    if (I.dir) { if (!I.rx) { if (!sim_i2c((uint8_t)I.addr, true, &I.b, I.first)) sim_err("read refused half way"); I.first = false; I.rx = true; i2c_at = S.us + 22.5; return 0x8001; } return 0x8005 | berr; }
    return 0x8003 | berr;
  }
  case I2C + 0x24: { uint32_t b = I.b; if (!I.rx) sim_err("read an empty I2C register"); I.rx = false; I.left--; if (I.left) i2c_at = S.us; return b; }
  case SPI + 8: { bool busy = S.us < spi_at; double left = (spi_at - S.us) * mhz / 16; return (left > 3 ? 0 : 2) | (busy ? 0x80 | 1u << 11 : 0); }
  case ADC: return (adc_ok ? 1 : 0) | (adc_at && S.us >= adc_at ? 4 : 0) | (v & 1u << 13);
  case ADC + 8: { uint32_t c = v; if (adc_at && S.us >= adc_at) c &= ~4u; return c; }
  case ADC + 0x40: if (adc_at) adc_rest = adc_at; adc_at = 0; REG(ADC + 8) &= ~4u; return adc_val;
  case UART + 0x1C: return 0xC0 | (uin_i < uin_n ? 0x20 : 0);
  case UART + 0x24: return uin_i < uin_n ? uin[uin_i++] : 0;
  }
  return v;
}
static void i2c_start(uint32_t v) { I.addr = v >> 1 & 127; I.dir = v >> 10 & 1; I.left = v >> 16 & 255; I.first = true; I.rx = I.stop = false; if (!(REG(RCC) >> 8 & 1)) sim_err("I2C without its oscillator"); I.nack = !sim_i2c_addr((uint8_t)I.addr); if (I.nack) I.stop = v >> 25 & 1; i2c_at = S.us + 25; REG(I2C + 4) &= ~(1u << 13); }
static void wr_reg(uint32_t a, uint32_t v) {
  if (!clocked(a)) { die("write to a peripheral without a clock"); return; }
  uint32_t old = REG(a), p = a & ~0x3FFu; if (p == RTC && a != RTC + 0x24 && key != 2) { sim_err("clock written while locked"); return; }
  REG(a) = v; switch (a) {
  case RCC: { static const double r[] = {.1, .2, .4, .8, 1, 2, 4, 8, 16, 24, 32, 48}; mhz = r[v >> 4 & 15]; if (mhz > 24 && !(REG(FLR) & 7)) die("48 MHz without a flash wait state"); break; }
  case RCC + 0x90: if (v >> 16 & 1) { memset(&REG(RTC), 0, 128); REG(a) = 0; } if (v & 1 && !(old & 1)) lse_at = S.us + 2.4e6; if ((v >> 8 & 3) == 1 && !(old >> 8 & 3)) { rtc0 = S.us; rtc_sec = 0; } break;
  case RCC + 0x94: if (v >> 23 & 1) why = 0; break;
  case FLR + 8: { static uint32_t k; if (v == 0x45670123) k = 1; else if (v == 0xCDEF89AB && k) { REG(FLR + 0x14) &= ~(1u << 31); k = 0; } } break;
  case FLR + 0xC: if (v == 0x08192A3B) optkey = 1; else if (v == 0x4C5D6E7F && optkey == 1) { REG(FLR + 0x14) &= ~(1u << 30); optkey = 0; } break;
  case FLR + 0x10: REG(a) = old & ~v; break;
  case FLR + 0x14: if (old >> 31) { REG(a) = old; break; } if (v >> 16 & 1) { if (!(v & 2)) sim_err("flash started without an erase"); uint32_t pg = v >> 3 & 127; if (pg < 125) die("erasing the program"); memset(flash + pg * 2048, 0xFF, 2048); memset(bad + pg * 256, 0, 256); flash_at = S.us + 22e3; REG(a) &= ~(1u << 16); }
    if (v >> 17 & 1) { die("writing option bytes: a power cut now could lock the chip for good"); } if (v >> 27 & 1 && !(v >> 30 & 1)) reboot(1u << 25); break;
  case FLR + 0x18: REG(a) = old & ~(v & 3u << 30); nmi = false; break;
  case RTC + 0x24: { static uint32_t k; if (v == 0xCA) k = 1; else if (v == 0x53 && k) { key = 2; k = 0; } else { key = 0; k = 0; } break; }
  case RTC: case RTC + 4: if (!rtc_init) sim_err("clock set outside its set-up mode"); break;
  case RTC + 0xC: if (v & 0x80 && !rtc_init) { rtc_sec += (uint32_t)rtc_t(); rtc_init = true; } if (!(v & 0x80) && rtc_init) { uint32_t t = REG(RTC), d = REG(RTC + 4);
#define TWO(x) (((x) >> 4 & 15) * 10 + ((x) & 15))
      rtc_sec = cal_to((uint16_t)(2000 + TWO(d >> 16)), (uint8_t)TWO(d >> 8 & 31), (uint8_t)TWO(d & 63), (uint8_t)TWO(t >> 16 & 63), (uint8_t)TWO(t >> 8 & 127), (uint8_t)TWO(t & 127)); rtc0 = S.us; rtc_init = false; if (REG(RTC + 0x10) != (31u << 16 | 1023)) sim_err("clock prescaler"); } break;
  case RTC + 0x18: if (v >> 10 & 1 && !(old >> 10 & 1)) { uint32_t c = v & 7; wut_at = S.us + (REG(RTC + 0x14) + 1) * (c == 4 ? 1e6 : (16 >> c) / 32768.0 * 1e6); } if (!(v >> 10 & 1)) { if (old >> 10 & 1) wut_ok = S.us + (old & 4 ? 1007 : 92); wut_at = 0; } if (v >> 10 & 1 && !(old >> 10 & 1) && S.us < wut_ok) sim_err("wake-up timer set before it was free"); break;
  case RTC + 0x5C: sr &= ~v; pend &= ~(1u << 2); break;
  case PWR + 0x18: if (v >> 8 & 1) REG(PWR + 0x10) &= ~(7u << 9); break;
  case IWDG: if (v == 0xCCCC) { dog = true; dog_at = S.us; dog_len = 4 * 4096; } if (v == 0xAAAA) { dog_at = S.us; dog_len = (4u << (REG(IWDG + 4) & 15)) * (REG(IWDG + 8) + 1); } break;
  case GA + 0x18: case GB + 0x18: { uint32_t o = p + 0x14; REG(o) = (REG(o) & ~(v >> 16)) | (v & 0xFFFF); pins(); break; }
  case GA: case GB: if (a == GA && (v >> 26 & 15) != 10) die("the programming pads were taken away"); pins(); break;
  case EXTI + 0xC: exti_r &= ~v; REG(a) = 0; pend &= ~0xE0u; break;
  case EXTI + 0x10: exti_f &= ~v; REG(a) = 0; pend &= ~0xE0u; break;
  case I2C: if (!(v & 1)) { I.addr = -1; I.stop = false; I.nack = false; } break;
  case I2C + 4: if (v >> 13 & 1) i2c_start(v); else if (v >> 14 & 1) { I.stop = true; i2c_at = S.us + 5; } break;
  case I2C + 0x28: { uint8_t b = (uint8_t)v; if (!sim_i2c((uint8_t)I.addr, false, &b, I.first)) I.nack = true; I.first = false; I.left--; i2c_at = S.us + 22.5; break; }
  case SPI + 0xC: { if (!(REG(SPI) >> 6 & 1)) sim_err("SPI off"); if ((REG(GA) >> 10 & 3) != 2 || (REG(GA + 0x20) >> 20 & 15) != 5 || REG(GA + 0x20) >> 28 != 5) sim_err("SPI pins"); double t = S.us; sim_spi((uint8_t)v); spi_at = fmax(t, spi_at) + 16 / mhz; break; }
  case ADC: REG(a) = 0; if (v & 4) adc_at = 0; if (v & 1) adc_ok = false; break;
  case ADC + 8: if (v >> 31) REG(a) &= ~(1u << 31); if (v & 2) { REG(a) &= ~3u; adc_ok = false; } else if (v & 1) { if (!(v >> 28 & 1)) sim_err("ADC without its regulator"); if (!adc_ok) adc_rest = S.us; adc_ok = true; }
    if (v & 4 && !(old & 4 && adc_at && S.us < adc_at)) { uint32_t ch = REG(ADC + 0x28); double vdda = mhz > 24 ? 2.88 : 2.95; if (S.us - adc_rest > 100 && !(REG(ADC + 0x10) >> 29 & 1)) sim_err("ADC rested too long between samples"); adc_at = S.us + 173 * 2 / mhz; if (ch == 1u << 12) { if (!(REG(ADCC) >> 22 & 1)) sim_err("reference off"); adc_val = (uint32_t)(1.212 / vdda * 4095); } else if (ch == 1u << 11) { if (!(REG(ADCC) >> 23 & 1)) sim_err("thermometer off"); adc_val = (uint32_t)((.76 - (30 - 24.0) * .0025) / vdda * 4095); } else if (ch == 1u << 4) { if ((REG(GA) >> 2 & 3) != 1 || !(REG(GA + 0x14) >> 1 & 1)) sim_err("light sensor off"); adc_val = light ? light() : 800; } else sim_err("ADC channel"); } break;
  case ADC + 0x28: REG(ADC) |= 1u << 13; break;
  case UART + 0x28: if (uart_n < sizeof uart) uart[uart_n++] = (uint8_t)v; if (!(REG(UART) & 8)) sim_err("serial out is off"); if (REG(UART + 0xC) != 139) sim_err("serial speed"); break;
  }
  tick();
}

// ---- memory ----
static uint32_t sys_word(uint32_t a) { return a == 0x1FFF6EA0 ? 256 : a >= 0x1FFF6E50 && a < 0x1FFF6E5C ? a * 2654435761u : a == 0x1FFF6EA4 ? blank_cal ? 0xFFFF : (uint32_t)(1.212 / 3 * 4095) : a == 0x1FFF6E68 ? (uint32_t)(.76 / 3 * 4095) : a == 0x1FFF6E8A ? (uint32_t)((.76 + .25) / 3 * 4095) : 0; }
static uint32_t rd(uint32_t a, int n) {
  if (a % (uint32_t)n) { die("misaligned read"); return 0; }
  if (a < 0x40000) a += 0x08000000;                                                   // flash also shows at 0
  if (a >> 18 == 0x08000000 >> 18) { if (S.us < flash_at) { stall_us += flash_at - S.us; S.us = flash_at; } a &= 0x3FFFF; if (bad[a / 8]) { REG(FLR + 0x18) |= 1u << 31; nmi = true; } uint32_t v = 0; memcpy(&v, flash + a, (size_t)n); return v; }
  if (a - 0x20000000 < sizeof ram) { uint32_t v = 0; memcpy(&v, ram + (a & 0xFFFF), (size_t)n); return v; }
  if (a >> 28 == 4 || a >> 28 == 5) { uint32_t v = rd_reg(a & ~3u); return n == 4 ? v : v >> (a & 3) * 8 & ((1u << n * 8) - 1); }
  if (a >> 16 == 0x1FFF) return sys_word(a);
  if (a >> 16 == 0xE000) return a == 0xE000E018 ? 0xFFFFFF - (uint32_t)((cycles - tick0) & 0xFFFFFF) : a == 0xE000E100 ? nvic_on : a == 0xE000ED08 ? vtor : M[0x1C000 | (a >> 2 & 0x3FFF)];
  die("read from nowhere"); return 0;
}
static void wr(uint32_t a, uint32_t v, int n) {
  if (a % (uint32_t)n) { die("misaligned write"); return; }
  if (a - 0x20000000 < sizeof ram) { memcpy(ram + (a & 0xFFFF), &v, (size_t)n); return; }
  if (a >> 28 == 4 || a >> 28 == 5) { if (n != 4 && a != SPI + 0xC) sim_err("narrow write to a register"); wr_reg(a & ~3u, v); return; }
  if (a >> 18 == 0x08000000 >> 18) { a &= 0x3FFFF; if (!(REG(FLR + 0x14) & 1) || REG(FLR + 0x14) >> 31 || n != 4) { die("flash written while locked"); return; } if (a < 250 << 10) { die("writing over the program"); return; } uint32_t w; memcpy(&w, flash + a, 4); if (w != ~0u) sim_err("flash written twice without an erase"); memcpy(flash + a, &v, 4); if (a & 4) flash_at = S.us + 85; return; }
  if (a >> 16 == 0xE000) { if (a == 0xE000E010 && v & 1 && !tick_ctl) { tick0 = cycles; tick_ctl = 1; } else if (a == 0xE000E010) tick_ctl = v & 1; else if (a == 0xE000E100) nvic_on |= v; else if (a == 0xE000ED08) vtor = v; else if (a == 0xE000ED0C) { if (v >> 16 == 0x5FA && v & 4) reboot(1u << 28); } else M[0x1C000 | (a >> 2 & 0x3FFF)] = v; return; }
  die("write to nowhere");
}
static void reboot(uint32_t cause) {
  uint32_t bd = REG(RCC + 0x90), rtcregs[32], bk = REG(TAMP + 0x100); memcpy(rtcregs, &REG(RTC), sizeof rtcregs); memset(M, 0, sizeof M); REG(RCC + 0x90) = bd; memcpy(&REG(RTC), rtcregs, sizeof rtcregs); REG(TAMP + 0x100) = bk;
  REG(RCC) = 0x61; REG(GA) = 0xEBFFFFFF; REG(GB) = 0xFFFFFFFF; REG(FLR + 0x14) = 3u << 30; REG(EXTI + 0x80) = 0xFFF80000; REG(I2C + 0x18) = 1; REG(IWDG + 8) = 4095;
  why |= cause | 1u << 26; key = 0; pend = nvic_on = primask = active = exti_r = exti_f = 0; vtor = 0; mhz = 4; dog = false; nmi = false; I.addr = -1; adc_ok = false; adc_at = 0; resets++; pins(); if (!bench) { sim_panel_pins(false, false, false, false); sim_motor_power(false); }
  R[13] = rd(0, 4); R[15] = rd(4, 4) & ~1u; R[14] = ~0u;
}

// ---- the processor: ARMv6-M ----
static uint32_t nz(uint32_t v) { fN = v >> 31; fZ = !v; return v; }
static uint32_t add(uint32_t a, uint32_t b, uint32_t c) { uint64_t s = (uint64_t)a + b + c; uint32_t r = (uint32_t)s; fC = s >> 32; fV = (~(a ^ b) & (a ^ r)) >> 31; return nz(r); }
static uint32_t lsl(uint32_t v, uint32_t s) { if (!s) return nz(v); fC = s <= 32 && v >> (32 - s) & 1; return nz(s > 31 ? 0 : v << s); }
static uint32_t lsr(uint32_t v, uint32_t s) { if (!s) return nz(v); fC = s <= 32 && v >> (s - 1) & 1; return nz(s > 31 ? 0 : v >> s); }
static uint32_t asr(uint32_t v, uint32_t s) { if (!s) return nz(v); if (s > 31) { fC = v >> 31; return nz(fC ? ~0u : 0); } fC = v >> (s - 1) & 1; return nz((uint32_t)((int32_t)v >> s)); }
static bool cond(int c) { bool r = (bool[]){fZ, fC, fN, fV, fC && !fZ, fN == fV, !fZ && fN == fV, true}[c >> 1]; return c & 1 ? !r : r; }
static void leave(uint32_t to) {
  if (to >> 28 != 0xF) { if (!(to & 1)) { die("jump out of Thumb"); return; } R[15] = to & ~1u; return; }
  uint32_t sp = R[13]; for (int i = 0; i < 4; i++) R[i] = rd(sp + 4u * (uint32_t)i, 4); R[12] = rd(sp + 16, 4); R[14] = rd(sp + 20, 4); R[15] = rd(sp + 24, 4); uint32_t x = rd(sp + 28, 4); fN = x >> 31; fZ = x >> 30 & 1; fC = x >> 29 & 1; fV = x >> 28 & 1; R[13] = sp + 32 + (x >> 9 & 1) * 4; active = x & 63; cycles += 13;
}
static void enter(uint32_t n) {
  uint32_t odd = R[13] >> 2 & 1, sp = R[13] - 32 - odd * 4; for (int i = 0; i < 4; i++) wr(sp + 4u * (uint32_t)i, R[i], 4); wr(sp + 16, R[12], 4); wr(sp + 20, R[14], 4); wr(sp + 24, R[15], 4); wr(sp + 28, (uint32_t)fN << 31 | (uint32_t)fZ << 30 | (uint32_t)fC << 29 | (uint32_t)fV << 28 | odd << 9 | active, 4);
  R[13] = sp; R[14] = active ? 0xFFFFFFF1 : 0xFFFFFFF9; active = n; R[15] = rd((vtor ? vtor : 0) + n * 4, 4) & ~1u; cycles += 15;
}
static bool napping, nap_new; static double nap_from;
static void doze(double end) {                                                        // the core has stopped. Until an interrupt, or until the test wants to do something
  bool deep = M[0x1C000 | (0xE000ED10 >> 2 & 0x3FFF)] & 4; double from = S.us;
  if (nap_new && deep) { if ((REG(PWR) & 7) != 2) sim_err("not Stop 2"); if (REG(ADC + 8)) sim_err("asleep with the ADC on"); if (REG(RCC) >> 8 & 1) sim_err("asleep with the fast oscillator on"); if (REG(UART)) sim_err("asleep with the serial port on"); if (REG(ADCC)) sim_err("asleep with the reference on"); if (REG(SPI) >> 6 & 1) sim_err("asleep with the SPI on"); if (REG(I2C) & 1) sim_err("asleep with the I2C on"); if ((exti_r | exti_f) && !(pend & nvic_on)) sim_err("an old edge keeps the chip from stopping"); REG(PWR + 0x10) |= 6u << 9; }
  nap_new = false; while (!(pend & nvic_on) && S.us < end) { double d = S.p.power ? 200 : wut_at ? fmax(30, fmin(5000, wut_at - S.us)) : 5000; if (adc_at || !deep) d = fmin(d, 100); S.us += d; tick(); if (S.us - nap_from > 130e6) die("asleep for good"); }
  if (deep) stop_us += S.us - from; else doze_us += S.us - from;
  charge += (S.us - from) * (deep ? 1.35e-6 : mhz > 4 ? .525e-3 : .22e-3);            // uC. DS table 40: 0.985 with the clock running, 0.25 more for the stronger crystal drive (table 51), 0.11 for the watchdog's oscillator (55). Table 36 for dozing
  if (pend & nvic_on) { napping = false; if (deep) S.us += 12; }                          // DS table 45, roughly
}
static int one(void) {                                                                // returns cycles
  uint32_t pc = R[15], op = rd(pc, 2), d = op & 7, n = op >> 3 & 7, m = op >> 6 & 7, i5 = op >> 6 & 31, i8 = op & 255, x = op >> 8 & 7; R[15] = pc + 2; uint32_t P = pc + 4; instr++;
#define RR(k) ((k) == 15 ? P : R[k])
  switch (op >> 11) {
  case 0: R[d] = i5 ? lsl(R[n], i5) : nz(R[n]); return 1;
  case 1: R[d] = lsr(R[n], i5 ? i5 : 32); return 1;
  case 2: R[d] = asr(R[n], i5 ? i5 : 32); return 1;
  case 3: { uint32_t b = op >> 10 & 1 ? m : R[m]; R[d] = op >> 9 & 1 ? add(R[n], ~b, 1) : add(R[n], b, 0); return 1; }
  case 4: R[x] = nz(i8); return 1;
  case 5: add(R[x], ~i8, 1); return 1;
  case 6: R[x] = add(R[x], i8, 0); return 1;
  case 7: R[x] = add(R[x], ~i8, 1); return 1;
  case 8:
    if (!(op >> 10 & 1)) { uint32_t b = R[n], a = R[d]; switch (op >> 6 & 15) {
      case 0: R[d] = nz(a & b); break; case 1: R[d] = nz(a ^ b); break; case 2: R[d] = lsl(a, b & 255); break; case 3: R[d] = lsr(a, b & 255); break; case 4: R[d] = asr(a, b & 255); break; case 5: R[d] = add(a, b, fC); break; case 6: R[d] = add(a, ~b, fC); break;
      case 7: { uint32_t s = b & 255; if (s) { s &= 31; if (s) a = a >> s | a << (32 - s); fC = a >> 31; } R[d] = nz(a); break; }
      case 8: nz(a & b); break; case 9: R[d] = add(0, ~b, 1); break; case 10: add(a, ~b, 1); break; case 11: add(a, b, 0); break; case 12: R[d] = nz(a | b); break; case 13: R[d] = nz(a * b); break; case 14: R[d] = nz(a & ~b); break; default: R[d] = nz(~b); } return 1; }
    { uint32_t k = d | (op >> 4 & 8), v = RR(op >> 3 & 15); switch (op >> 8 & 3) { case 0: v += RR(k); if (k == 15) { R[15] = v & ~1u; return 2; } R[k] = v; return 1; case 1: add(RR(k), ~v, 1); return 1; case 2: if (k == 15) { R[15] = v & ~1u; return 2; } R[k] = v; return 1; default: if (op >> 7 & 1) R[14] = (pc + 2) | 1; leave(v); return 2; } }
  case 9: R[x] = rd((P & ~3u) + i8 * 4, 4); return 2;
  case 10: case 11: { uint32_t a = R[n] + R[m]; switch (op >> 9 & 7) { case 0: wr(a, R[d], 4); break; case 1: wr(a, R[d] & 0xFFFF, 2); break; case 2: wr(a, R[d] & 255, 1); break; case 3: R[d] = (uint32_t)(int8_t)rd(a, 1); break; case 4: R[d] = rd(a, 4); break; case 5: R[d] = rd(a, 2); break; case 6: R[d] = rd(a, 1); break; default: R[d] = (uint32_t)(int16_t)rd(a, 2); } return 2; }
  case 12: wr(R[n] + i5 * 4, R[d], 4); return 2;
  case 13: R[d] = rd(R[n] + i5 * 4, 4); return 2;
  case 14: wr(R[n] + i5, R[d] & 255, 1); return 2;
  case 15: R[d] = rd(R[n] + i5, 1); return 2;
  case 16: wr(R[n] + i5 * 2, R[d] & 0xFFFF, 2); return 2;
  case 17: R[d] = rd(R[n] + i5 * 2, 2); return 2;
  case 18: wr(R[13] + i8 * 4, R[x], 4); return 2;
  case 19: R[x] = rd(R[13] + i8 * 4, 4); return 2;
  case 20: R[x] = (P & ~3u) + i8 * 4; return 1;
  case 21: R[x] = R[13] + i8 * 4; return 1;
  case 22: case 23: switch (op >> 8 & 15) {
    case 0: R[13] += (op & 0x80 ? -1u : 1u) * (op & 127) * 4; return 1;
    case 2: { uint32_t v = R[n]; R[d] = (uint32_t[]){(uint32_t)(int16_t)v, (uint32_t)(int8_t)v, v & 0xFFFF, v & 255}[op >> 6 & 3]; return 1; }
    case 4: case 5: { uint32_t l = i8, c = (uint32_t)__builtin_popcount(l) + (op >> 8 & 1), a = R[13] - 4 * c; R[13] = a; for (int i = 0; i < 8; i++) if (l >> i & 1) { wr(a, R[i], 4); a += 4; } if (op >> 8 & 1) wr(a, R[14], 4); return 1 + (int)c; }
    case 12: case 13: { uint32_t a = R[13], c = (uint32_t)__builtin_popcount(i8); for (int i = 0; i < 8; i++) if (i8 >> i & 1) { R[i] = rd(a, 4); a += 4; } if (op >> 8 & 1) { uint32_t to = rd(a, 4); R[13] = a + 4; leave(to); return 4 + (int)c; } R[13] = a; return 1 + (int)c; }
    case 10: { uint32_t v = R[n]; int k = op >> 6 & 3; R[d] = k == 0 ? __builtin_bswap32(v) : k == 1 ? (__builtin_bswap32(v) >> 16 | __builtin_bswap32(v) << 16) : (uint32_t)(int16_t)__builtin_bswap16((uint16_t)v); return 1; }
    case 6: primask = op >> 4 & 1; return 1;
    case 15: if (op == 0xBF30) { napping = nap_new = true; nap_from = S.us; return 2; } return 1;
    default: die("unknown instruction"); return 1; }
  case 24: { uint32_t a = R[x]; int c = 0; for (int i = 0; i < 8; i++) if (i8 >> i & 1) { wr(a, R[i], 4); a += 4; c++; } R[x] = a; return 1 + c; }
  case 25: { uint32_t a = R[x]; int c = 0; bool own = i8 >> x & 1; for (int i = 0; i < 8; i++) if (i8 >> i & 1) { R[i] = rd(a, 4); a += 4; c++; } if (!own) R[x] = a; return 1 + c; }
  case 26: case 27: { int c = op >> 8 & 15; if (c >= 14) { die("undefined instruction"); return 1; } if (cond(c)) { R[15] = P + (uint32_t)((int32_t)(int8_t)i8 * 2); return 2; } return 1; }
  case 28: R[15] = P + (uint32_t)((int32_t)(op << 21) >> 20); return 2;
  case 30: { uint32_t o2 = rd(pc + 2, 2); R[15] = pc + 4; if ((o2 & 0xD000) == 0xD000) { uint32_t s = op >> 10 & 1, j1 = !((o2 >> 13 & 1) ^ s), j2 = !((o2 >> 11 & 1) ^ s); int32_t off = (int32_t)(s << 31 | j1 << 30 | j2 << 29 | (op & 1023) << 19 | (o2 & 2047) << 8) >> 7; R[14] = (pc + 4) | 1; R[15] = P + (uint32_t)off; return 3; }
      if (op == 0xF3EF) { R[o2 >> 8 & 15] = (o2 & 255) == 16 ? primask : (o2 & 255) == 8 ? R[13] : 0; return 3; } if ((op & 0xFFF0) == 0xF380) { if ((o2 & 255) == 16) primask = R[op & 15] & 1; else if ((o2 & 255) == 8) R[13] = R[op & 15]; return 3; } if (op == 0xF3BF) return 3; die("unknown wide instruction"); return 1; }
  }
  die("unknown instruction"); return 1;
}
static double *prof;
static void run(double s) {
  double end = S.us + s * 1e6, looked = 0; while (S.us < end) {
    if (napping) { doze(end); continue; }
    double was = S.us; int c = one(); if (R[13] < deepest) deepest = R[13]; S.us += c / mhz; cycles += (uint64_t)c; double up = S.us - was; if (prof) prof[(R[15] & 0x3FFFF) / 2 + (R[15] >> 29 ? 1 << 17 : 0)] += up; awake_us += up; if (mhz > 4) fast_us += up; charge += up * (mhz > 24 ? 3.75e-3 : mhz > 4 ? 1.35e-3 : .42e-3) + (REG(RCC) >> 8 & 1 ? up * 155e-6 : 0);      // DS table 26; at 4 MHz it only lists the lower core voltage, 0.365
    if (S.us - looked > 50) { looked = S.us; tick(); }
    if (nmi && active != 2) { nmi = false; enter(2); continue; }
    uint32_t q = pend & nvic_on; if (q && !primask && !active) { int k = __builtin_ctz(q); pend &= ~(1u << k); enter(16 + (uint32_t)k); tick(); }
  }
}

// ---- the watch from outside ----
static uint32_t sym(const char *name) { char l[256], s[128]; uint32_t v = 0; FILE *f = fopen(bench ? "build/fw-bench/watch.sym" : "build/fw-board/watch.sym", "r"); while (f && fgets(l, sizeof l, f)) { uint32_t a; char t; if (sscanf(l, "%x %c %127s", &a, &t, s) == 3 && !strcmp(s, name)) v = a; } if (f) fclose(f); return v; }
static app_t *inside; static int fails;                                               // the same layout on both: no pointers in it, and the Makefile asks for ARM's short enums
#define CHECK(c) do { if (!(c)) { fails++; printf("  FAIL line %d at %.3f s: %s\n", __LINE__, S.us / 1e6, #c); } } while (0)
static double a0, c0, t0, s0, q0; static void mark(void) { a0 = awake_us; c0 = charge; t0 = S.us; s0 = doze_us; q0 = fast_us; }
static void tell(const char *what) { printf("  %-46s %7.2f ms awake (%.1f at 16 MHz), %6.2f uC, over %5.2f s%s\n", what, (awake_us - a0) / 1e3, (fast_us - q0) / 1e3, charge - c0, (S.us - t0) / 1e6, doze_us - s0 > 1e3 ? " (dozing, not stopped)" : ""); }
static void picture(const char *file) { FILE *f = fopen(file, "w"); fprintf(f, "P4 200 200\n"); for (int i = 0; i < 5000; i++) fputc(~S.p.glass[i] & 255, f); fclose(f); }
static void arm(double x, double y, double z) { S.w.g[0] = -x; S.w.g[1] = y; S.w.g[2] = -z; }
static void spin(int clicks) { for (int i = 0; i < abs(clicks) * 5; i++) { S.k.turn += clicks > 0 ? 3 : -3; run(.012); } }
static void push(void) { S.k.push = .3; run(.12); S.k.push = 0; run(.06); }
static uint8_t bits[64]; static int nbits; static double lit;
static uint16_t beam(void) { double h = (S.us - lit) / 50e3; int i = (int)(h / 2); bool first = fmod(h, 2) < 1, b = h < 0 || i >= nbits ? false : bits[i / 8] >> (7 - i % 8) & 1; return (uint16_t)((h < 0 || i >= nbits ? 900 : b ^ first ? 1400 : 500) + 8 * sim_rand()); }
static uint32_t call(const char *f, uint32_t a) {                                     // one function of the image, while the rest stands still
  uint32_t keep[16]; memcpy(keep, R, sizeof R); bool nap = napping; napping = false; R[0] = a; R[14] = 0x0803E001; R[15] = sym(f) & ~1u; while (R[15] != 0x0803E000) S.us += one() / mhz; uint32_t r = R[0]; memcpy(R, keep, sizeof R); napping = nap; return r;
}
static void power_on(void) {
  FILE *f = fopen(bench ? "build/fw-bench/watch.bin" : "build/fw-board/watch.bin", "rb"); memset(flash, 0xFF, sizeof flash); if (!f || !fread(flash, 1, 250 << 10, f)) { printf("no image: make fw\n"); exit(1); } fclose(f);
  sim_reset(); memcpy(S.w.slow, S.w.g, sizeof S.w.g); S.k.hall[0] = .3; S.k.hall[1] = -.2; if (bench) sim_panel_pins(true, false, false, false); reboot(1u << 27); resets = 0; inside = (app_t *)(void *)(ram + (sym("app") & 0xFFFF));
}
static int done(void) {
  CHECK(S.errors == 0); if (S.first) printf("  %s\n", S.first);
  printf("%s: the %s image ran for %.0f s of pretend time, %.0f million instructions, %.2f cycles each, at most %u bytes of stack\n", fails ? "FAILED" : "ok", bench ? "bench" : "board", S.us / 1e6, instr / 1e6, (double)cycles / (double)instr, 0x20008000 - deepest); fflush(stdout); return fails != 0;
}
static int a_watch(void) {
  power_on(); mark(); run(10);
  CHECK(resets == 0); CHECK(inside->screen == SC_MENU); CHECK(!memcmp(S.p.glass, inside->fb, 5000)); tell("start: wait for the crystal, for a key, draw"); picture("build/start.pbm");
  extern void draw_screen(void); app = *inside; memset(app.fb, 0, sizeof app.fb); draw_screen(); CHECK(!memcmp(app.fb, S.p.glass, 5000));         // the PC draws the same picture
  spin(1); run(1); push(); run(3); CHECK(inside->screen == SC_CLOCK);
  for (int i = 0; i < 5; i++) { int d = (int[]){6 - 12, -2, 0, 0, 3}[i]; if (d) spin(d); run(.8); push(); run(.9); }      // the knob sets 06:58 on 4 January
  CHECK(inside->edit.h == 6 && inside->edit.mi == 58 && inside->edit.mo == 1 && inside->edit.d == 4); push(); run(3); CHECK(inside->screen == SC_FACE); CHECK(!memcmp(S.p.glass, inside->fb, 5000)); picture("build/face.pbm"); uint32_t set = rtc_sec; cal_t c; cal_from(set, &c); CHECK(c.y == 2027 && c.h == 6 && c.mi == 58);
  run(12); mark(); arm(-1, 0, 0); run(1); CHECK(S.k.asleep); int looks = S.k.looks; run(20); tell("20 s asleep, arm down"); CHECK(S.k.looks == looks); 
  mark(); arm(.1, .3, .9); run(.3); double l0 = S.us; while (!S.p.power && S.us - l0 < 2e6) run(.005); while (S.p.power) run(.005); tell("a lift in the same minute: nothing to draw"); CHECK(!memcmp(S.p.glass, inside->fb, 5000));
  run(70); arm(-1, 0, 0); run(1); mark(); arm(.1, .3, .9); while (!S.p.power) run(.005); double from = S.us; while (S.p.power) run(.005); tell("a lift with a quick redraw"); printf("  that lift took %.2f s to start drawing and %.2f s to draw\n", (from - t0) / 1e6, (S.us - from) / 1e6); CHECK(S.p.quicks > 0 && !memcmp(S.p.glass, inside->fb, 5000));
  run(.5); mark(); if (getenv("PROF")) prof = calloc(1 << 18, 8);
  int l1 = S.k.looks; run(5); tell("5 s of watching the knob"); CHECK(S.k.looks - l1 > 235); if (prof) { FILE *g = fopen("build/prof.txt", "w"); for (int q = 0; q < 1 << 18; q++) if (prof[q]) fprintf(g, "%08x %.2f\n", q < 1 << 17 ? 0x08000000 + q * 2 : 0x20000000 + (q - (1 << 17)) * 2, prof[q]); fclose(g); prof = 0; } run(8); mark(); run(60); tell("a minute with nothing to do");
  run(1); arm(-1, 0, 0); run(1.5); arm(0, .3, .9); run(1.5); spin(1); run(1); spin(2); run(1); push(); run(1.2); CHECK(inside->screen == SC_PHONE && inside->link);
  static const uint8_t body[] = {MSG_ALARM, 9, 3, 7, 5, 0x7F, 1, 'T', 'E', 'S', 'T'}; uint8_t *p = bits; for (int j = 0; j < 4; j++) *p++ = j < 3 ? 0xFF : 0x2D; uint16_t k = crc16(body, sizeof body); *p++ = 0xA5; memcpy(p, body, sizeof body); p += sizeof body; *p++ = (uint8_t)k; *p++ = (uint8_t)(k >> 8);
  uint32_t u0 = uart_n; light = beam; nbits = (int)(p - bits) * 8; lit = S.us + 3e5; stall_us = 0; mark(); run(nbits * .1 + 1); CHECK(inside->set.alarm[3].h == 7 && inside->set.alarm[3].mi == 5); tell("a message by light, saved and shown"); CHECK(uart_n - u0 >= 6 && uart[u0] == 0xA5 && uart[u0 + 1] == MSG_ACK); printf("  the processor stood still for %.1f ms while flash was written\n", stall_us / 1e3); CHECK(stall_us < 5e3);
  static const uint8_t hello[] = {MSG_HELLO, 0}; k = crc16(hello, 2); uin[0] = 0xA5; memcpy(uin + 1, hello, 2); uin[3] = (uint8_t)k; uin[4] = (uint8_t)(k >> 8); uin_n = 5; uint32_t u = uart_n; tick(); run(4); CHECK(uart_n == u + 21 && uart[u + 1] == MSG_STATUS); if (uart_n > u) printf("  over the wire: cell %d mV\n", uart[u + 9] | uart[u + 10] << 8);
  push(); run(3); CHECK(!inside->link && inside->screen == SC_FACE);
  mark(); while (!inside->ring_left && S.us - t0 < 600e6) run(.05); CHECK(inside->ring_left); cal_from(rtc_sec + (uint32_t)rtc_t(), &c); CHECK(c.h == 7 && c.mi == 5 && c.s < 3); mark(); run(4); tell("4 s of ringing"); CHECK(S.m.pulses >= 5 && S.m.pulses <= 7); push(); run(2); CHECK(!inside->ring_left && !S.m.power);
  for (int i = -1500; i <= 1500; i += 125) { call("hal_trim", (uint32_t)i); double t = rtc_t(), then = S.us; S.us += 1e9; double ppm = (rtc_t() - t - 1000) * 1000; S.us = then; CHECK(fabs(ppm - i / 10.) < .5); }      // tenths of a part per million, plus is faster
  call("hal_trim", 0); { int tenths = (int16_t)call("hal_temp", 0); CHECK(abs(tenths - 240) <= 15); } for (int i = 0; i < 5; i++) { S.us += 2e5; uint32_t k0 = call("bus_ticks", 0), n0 = call("hal_now", 0); call("hal_set_time", n0 + 3600); CHECK(call("hal_now", 0) - n0 - 3600 <= 1); CHECK(call("bus_ticks", 0) - k0 < 8); call("hal_set_time", n0); }
  for (int i = 126 * 256; i < 128 * 256; i++) if (i % 9 == 0) bad[i] = true;                                    // both copies of the settings torn, then the reset pad
  why = 0; napping = false; reboot(0); run(7); CHECK(inside->screen == SC_FACE && inside->set.alarm[0].h == 7 && !inside->set.alarm[3].on); cal_from(rtc_sec + (uint32_t)rtc_t(), &c); CHECK(c.y == 2027 && c.h == 7);      // torn flash is survived, and the time with it
  return done();
}
// the self-test on the real image, driven through the serial line, by somebody who turns, pushes, covers and shines as asked
static bool said(const char *w) { return strstr((char *)uart, w) != 0; }
static void type_(char c) { uin[uin_n++] = (uint8_t)c; tick(); }
static void until(const char *w, double s) { double end = S.us + s * 1e6; while (!said(w) && S.us < end) run(.02); if (!said(w)) { fails++; printf("  never said: %s\n", w); } }
static uint16_t finger(void) { return fmod(S.us / 1e6, 4) < 2 ? 1500 : 90; }
static int a_selftest(void) {
  blank_cal = bench; power_on(); light = finger; until("Press T now", 12); type_(bench ? 'x' : 't'); until("? ", 3); if (bench) CHECK(!stop_us);                 // on the Nucleo any key will do, and the chip must not stop: it could not be loaded again
  type_('1'); until("Now turn the magnet", 20); for (int i = 0; i < 12; i++) spin(1); spin(-3); push(); push(); until("Now cover", 20); until("If you have the phone", 20); static const uint8_t b[] = {0xFF, 0xFF, 0xFF, 0x2D, 0xA5, 7}; memcpy(bits, b, sizeof b); nbits = 48; lit = S.us + 1e6; light = beam;
  until("Asleep for 10", 45); run(1); mark(); run(8); double ua = (charge - c0) / 8; until("RESULT", 5); run(.2); CHECK(said("RESULT  all good: 22 passed, 0 failed")); if (!said("all good")) printf("%s\n", uart); printf("  %s: %.2f uA while asleep, processor only\n", bench ? "bench" : "board", ua); CHECK(ua < 1.5);
  if (bench) CHECK(said("no factory value"));
  uart_n = 0; memset(uart, 0, sizeof uart); type_('5'); until("Press any key to stop", 3); run(26); double was = S.p.quicks; mark(); run(30); printf("  %s: %.0f redraws in 30 s, processor %.1f uC each\n", bench ? "bench" : "board", S.p.quicks - was, (charge - c0) / 10); CHECK(S.p.quicks - was == 10); type_(' '); until("quick redraws, busy for", 8); until("? ", 2);
  uart_n = 0; memset(uart, 0, sizeof uart); type_('6'); run(200); CHECK(!said("Awake")); type_(' '); until("Awake again", 1); type_('0'); until("Starting the watch", 2); run(6); CHECK(inside->screen == SC_MENU && !memcmp(S.p.glass, inside->fb, 5000)); if (bench) CHECK(!fast_us == false);
  return done();
}
int main(void) {                                                                      // three runs side by side
  int bad_ = 0, st; if (!fork()) { bench = true; exit(a_selftest()); } if (!fork()) exit(a_selftest()); if (!fork()) exit(a_watch());
  for (int i = 0; i < 3; i++) { wait(&st); bad_ += st != 0; } return bad_ != 0;
}
// the core is linked in only to draw the same picture on the PC
uint32_t hal_now(void) { return rtc_sec + (uint32_t)rtc_t(); }
void hal_set_time(uint32_t t) { (void)t; } void hal_wake_at(uint32_t t) { (void)t; } int16_t hal_temp(void) { return 250; } uint16_t hal_cell_mv(void) { return 0; } bool hal_panel(const uint8_t *b, bool u) { (void)b; (void)u; return true; } void hal_panel_off(void) {} void hal_buzz(uint8_t n) { (void)n; } void hal_trim(int16_t p) { (void)p; }
bool hal_nv_read(uint8_t s, void *p, size_t n) { (void)s; (void)p; (void)n; return false; } bool hal_nv_write(uint8_t s, const void *p, size_t n) { (void)s; (void)p; (void)n; return false; } void hal_link(bool n) { (void)n; } void hal_tx(const uint8_t *p, size_t n) { (void)p; (void)n; }
