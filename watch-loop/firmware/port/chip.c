// STM32U073KC on the watch, STM32U083RC on the Nucleo board (-DBENCH). Registers only. RM = ST's manual RM0503 rev 4, DS = data sheet DS14548 rev 2, ES = errata ES0602 rev 3.
// Pins: electronics/INTERFACE.md. This has never run on a chip; port/README.md says what to check.
#include "parts.h"
#include "watch.h"
#include "stm32u0xx.h"
#ifdef BENCH                                                                          // the breakout boards always have power, so the display must be left asleep, not held in reset. And the chip only dozes, or the next file could not be loaded over USB
enum { ALWAYS_ON = 1 };
#else
enum { ALWAYS_ON = 0 };
#endif
#define RAM __attribute__((section(".ramfunc"), long_call, noinline))                // runs from RAM: erasing a page stops the flash for 22 ms, and the light samples must go on
#define UNTIL(c) do { for (uint32_t n_ = 200000; !(c) && n_; n_--) { } } while (0)     // every wait ends. What hangs beyond that is the watchdog's business

enum { LIGHT = 0, LIGHT_ON = 1, TX = 2, RX = 3, CS = 4, SCK = 5, DC = 6, MOSI = 7, EPD_ON = 8, BUZZ_ON = 15 };             // port A
enum { RST = 0, BUSY = 1, INT2 = 3, INT1 = 5, SCL = 6, SDA = 7 };                      // port B
enum { IN, OUT, AF, ANALOG };
static void mode(GPIO_TypeDef *g, int pin, uint32_t m) { g->MODER = (g->MODER & ~(3u << pin * 2)) | m << pin * 2; }
static void pull(GPIO_TypeDef *g, int pin, uint32_t p) { g->PUPDR = (g->PUPDR & ~(3u << pin * 2)) | p << pin * 2; }              // 1 up, 2 down
static void alt(GPIO_TypeDef *g, int pin, uint32_t f) { g->AFR[pin / 8] = (g->AFR[pin / 8] & ~(15u << pin % 8 * 4)) | f << pin % 8 * 4; }
static void high(GPIO_TypeDef *g, int pin) { g->BSRR = 1u << pin; }
static void low(GPIO_TypeDef *g, int pin) { g->BSRR = 1u << (pin + 16); }

// ---- clocks: 4 MHz to run, 16 for drawing, 48 only as a test load ----
static uint8_t mhz = 4;
static void speed(uint32_t range, uint8_t to) {
  if (to > 24) { FLASH->ACR |= FLASH_ACR_LATENCY_0; UNTIL(FLASH->ACR & FLASH_ACR_LATENCY_0); }
  UNTIL(RCC->CR & RCC_CR_MSIRDY); RCC->CR = (RCC->CR & ~RCC_CR_MSIRANGE) | range << RCC_CR_MSIRANGE_Pos | RCC_CR_MSIRGSEL; UNTIL(RCC->CR & RCC_CR_MSIRDY);
  if (to <= 24) FLASH->ACR &= ~FLASH_ACR_LATENCY;
  mhz = to;
}
void bus_fast(bool on) { speed(on ? 8 : 6, on ? 16 : 4); }
void bus_us(uint32_t us) { uint32_t n = (us * mhz >> 2) + (us * mhz >> 3) + 1; __ASM volatile(".syntax unified\n1: subs %0, #1\n bne 1b" : "+l"(n) : : "cc"); }      // 3 cycles a turn, so 3/8 of the cycles is an eighth too long, never too short
static void hsi(bool on) { if (on) { RCC->CR |= RCC_CR_HSION; UNTIL(RCC->CR & RCC_CR_HSIRDY); } else RCC->CR &= ~RCC_CR_HSION; }

// ---- interrupts only take notes ----
static volatile uint32_t flags; static volatile bool linked, listening; static bool stop = !ALWAYS_ON;
static volatile uint16_t ring[2048]; static volatile uint32_t put_, got_;             // 4 s of light, longer than the longest redraw
static volatile uint8_t heard[256]; static volatile uint8_t hput, hgot;
RAM void RTC_TAMP_IRQHandler(void) {
  uint32_t s = RTC->SR; RTC->SCR = s & (RTC_SCR_CALRAF | RTC_SCR_CWUTF); if (s & RTC_SR_ALRAF) flags |= F_ALARM;
  if (!(s & RTC_SR_WUTF)) return;
  flags |= F_TICK; if (!linked) return;
  if (ADC1->ISR & ADC_ISR_EOC) { uint16_t v = (uint16_t)ADC1->DR; if (put_ - got_ < 2048) ring[put_++ & 2047] = v; }       // the one started 2 ms ago
  ADC1->CR |= ADC_CR_ADSTART;
}
RAM void EXTI0_1_IRQHandler(void) { EXTI->FPR1 = 1u << BUSY; flags |= F_BUSY; }
RAM void EXTI2_3_IRQHandler(void) { flags |= EXTI->FPR1 & 1u << RX ? F_RX : F_MOTION; EXTI->RPR1 = 1u << INT2; EXTI->FPR1 = 1u << RX; }       // line 3 serves INT2 (port B, rising) or a key on the serial line (port A, falling), see bus_key
RAM void EXTI4_15_IRQHandler(void) { EXTI->RPR1 = 1u << INT1; flags |= F_MOTION; }
RAM void USART2_LPUART2_IRQHandler(void) { while (USART2->ISR & USART_ISR_RXNE_RXFNE) { heard[hput] = (uint8_t)USART2->RDR; if ((uint8_t)(hput + 1) != hgot) hput++; } flags |= F_RX; }
void HardFault_Handler(void) { NVIC_SystemReset(); }
uint32_t bus_flags(void) { __disable_irq(); uint32_t f = flags; flags = 0; __enable_irq(); return f; }

// ---- time: the clock's calendar, 2000 to 2099. A prescaler of 32 x 1024 gives 1/1024 s to read, at little extra current ----
static uint32_t skew;
static uint32_t two(uint32_t v) { return (v >> 4 & 15) * 10 + (v & 15); }
static uint32_t bcd(uint32_t v) { return v / 10 << 4 | v % 10; }
static uint32_t raw(uint32_t *sec) {
  static uint32_t cached = ~0u, day; uint32_t t, d, ss; do { ss = RTC->SSR; t = RTC->TR; d = RTC->DR; } while (ss != RTC->SSR || t != RTC->TR || d != RTC->DR);
  if (d != cached) { cached = d; day = cal_to((uint16_t)(2000 + two(d >> 16)), (uint8_t)two(d >> 8 & 0x1F), (uint8_t)two(d & 0x3F), 0, 0, 0); }
  uint32_t s = day + two(t >> 16 & 0x3F) * 3600 + two(t >> 8 & 0x7F) * 60 + two(t & 0x7F); if (sec) *sec = s;
  return (s << 10) + 1023 - (ss & 1023);
}
uint32_t bus_ticks(void) { return raw(0) + skew; }
uint32_t hal_now(void) { uint32_t s; raw(&s); return s; }
void hal_set_time(uint32_t t) {
  uint32_t now, before = raw(&now); if ((t - now) % 900 == 0 && before % 1024 >= 512) t++;                 // a change of zone must not lose the half second we are in
  cal_t c; cal_from(t, &c); __disable_irq(); RTC->ICSR |= RTC_ICSR_INIT; UNTIL(RTC->ICSR & RTC_ICSR_INITF);
  RTC->PRER = 31u << RTC_PRER_PREDIV_A_Pos | 1023;
  RTC->TR = bcd(c.h) << 16 | bcd(c.mi) << 8 | bcd(c.s); RTC->DR = bcd((c.y - 2000u) % 100) << 16 | (c.wd + 1u) << 13 | bcd(c.mo) << 8 | bcd(c.d);
  RTC->ICSR &= ~RTC_ICSR_INIT; UNTIL(!(RTC->ICSR & RTC_ICSR_INITF)); __enable_irq(); skew += before - raw(0);
}
void hal_trim(int16_t ppm10) {                                                        // steps of 0.954 ppm: CALP adds 512 pulses in 2^20, CALM takes away 0 to 511. Positive makes the watch faster. LPCAL spreads that over 17 minutes and saves 0.27 uA (DS table 40)
  int32_t n = (ppm10 * 6872 + (ppm10 < 0 ? -32768 : 32768)) / 65536; n = n > 511 ? 511 : n < -511 ? -511 : n;
  UNTIL(!(RTC->ICSR & RTC_ICSR_RECALPF)); RTC->CALR = RTC_CALR_LPCAL | (n > 0 ? RTC_CALR_CALP | (uint32_t)(512 - n) : (uint32_t)-n);
}
void bus_alarm(uint32_t t) {
  RTC->CR &= ~(RTC_CR_ALRAE | RTC_CR_ALRAIE); RTC->SCR = RTC_SCR_CALRAF; if (!t) return;
  cal_t c; cal_from(t, &c); RTC->ALRMASSR = 0; RTC->ALRMAR = bcd(c.d) << 24 | bcd(c.h) << 16 | bcd(c.mi) << 8 | bcd(c.s); RTC->CR |= RTC_CR_ALRAE | RTC_CR_ALRAIE;
  if (hal_now() >= t) { __disable_irq(); flags |= F_ALARM; __enable_irq(); }           // it struck while we were setting it
}
static struct { bool on; uint32_t at, period; } wut;                                    // the wake-up timer: its next stroke, no later than this, and the time between strokes
static void every(uint32_t clock, uint32_t count) {                                   // stopping it takes up to 1 ms to register when it counts seconds, 0.1 ms otherwise (RM 31.3.9)
  RTC->CR &= ~(RTC_CR_WUTE | RTC_CR_WUTIE); UNTIL(RTC->ICSR & RTC_ICSR_WUTWF); RTC->SCR = RTC_SCR_CWUTF;
  RTC->CR = (RTC->CR & ~RTC_CR_WUCKSEL) | clock; RTC->WUTR = count - 1; RTC->CR |= RTC_CR_WUTE | RTC_CR_WUTIE; wut.on = false;
}
static void arm(uint32_t t) {
  uint32_t now = bus_ticks(); while (wut.on && due(now, wut.at)) wut.at += wut.period;
  if (wut.on && due(now + t, wut.at) && wut.at - now >= t - t / 4) return;                    // it will strike a little early anyway. Leave it running
  if (t > 4096) { every(4, t / 1024); wut.period = t / 1024 * 1024; wut.at = now + wut.period - 1024; } else { every(3, t ? t * 16 : 1); wut.period = t ? t : 1; wut.at = now + wut.period; }       // whole seconds, or 1/16384 s
  wut.on = true;
}
void bus_stop(bool allowed) { stop = allowed; }
int bus_stopped(void) { uint32_t f = PWR->SR1 >> PWR_SR1_STOPF_Pos & 7; PWR->SCR = PWR_SCR_CSBF; return f & 4 ? (int)(f & 3) : -1; }
void bus_sleep(uint32_t t) {
  if (t > 60 * 1024) t = 60 * 1024;
  if (!linked) arm(t);
  __disable_irq();
  if (!flags) { if (linked || listening || !stop) SCB->SCR &= ~SCB_SCR_SLEEPDEEP_Msk; else SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk; __DSB(); __WFI(); __ISB(); }       // an interrupt that is already waiting ends WFI at once
  __enable_irq();
}
static void clock_start(void) {
  RCC->APBENR1 |= RCC_APBENR1_PWREN | RCC_APBENR1_RTCAPBEN; (void)RCC->APBENR1; PWR->CR1 |= PWR_CR1_DBP; UNTIL(PWR->CR1 & PWR_CR1_DBP);
  bool runs = (RCC->BDCR & (RCC_BDCR_RTCSEL | RCC_BDCR_LSERDY | RCC_BDCR_RTCEN)) == (RCC_BDCR_RTCSEL_0 | RCC_BDCR_LSERDY | RCC_BDCR_RTCEN);
  if (!runs) {                                                                        // a reset leaves a running clock alone; only an empty cell gets here
    RCC->BDCR = RCC_BDCR_BDRST; RCC->BDCR = 0; bool ok = false;
    for (uint32_t drive = 2; drive <= 3 && !ok; drive++) {                            // the board's crystal asks for 0.76 uA/V at worst; drives 0 to 3 give 0.5, 0.75, 1.7 and 2.7 (DS table 51)
      RCC->BDCR = drive << RCC_BDCR_LSEDRV_Pos; RCC->BDCR |= RCC_BDCR_LSEON; for (int i = 0; i < 6000 && !ok; i++) { bus_us(1000); ok = RCC->BDCR & RCC_BDCR_LSERDY; }       // 2 s is typical, not the worst
      if (!ok) { RCC->BDCR &= ~RCC_BDCR_LSEON; bus_us(200); }
    }
    if (!ok) { RCC->CSR |= RCC_CSR_LSION; UNTIL(RCC->CSR & RCC_CSR_LSIRDY); }          // no crystal: the chip's own 32 kHz keeps the watch awake, but not on time. The next reset tries again
    RCC->BDCR |= (ok ? RCC_BDCR_RTCSEL_0 : RCC_BDCR_RTCSEL_1); RCC->BDCR |= RCC_BDCR_RTCEN;
  }
  RTC->WPR = 0xCA; RTC->WPR = 0x53; RTC->CR |= RTC_CR_BYPSHAD;                          // unlocked for good; read directly, since the copies are stale after a sleep
  if (!(RTC->CALR & RTC_CALR_LPCAL)) hal_trim(0);
  if (!(RTC->ICSR & RTC_ICSR_INITS)) hal_set_time(86400);                              // a year of 00 means never set, so the core will ask
}

// ---- watchdog: 32 kHz / 1024 x 4096 = 131 s. It also runs in Stop 2, so bus_sleep never sleeps longer than a minute ----
void bus_dog(void) { static uint32_t from; IWDG->KR = 0xAAAA; uint32_t now = bus_ticks(); if (!from) from = now | 1; if (TAMP->BKP0R && now - from > 60 * 1024) TAMP->BKP0R = 0; }
static void dog_start(void) { IWDG->KR = 0xCCCC; IWDG->KR = 0x5555; IWDG->PR = 8; IWDG->RLR = 4095; UNTIL(!(IWDG->SR & (IWDG_SR_PVU | IWDG_SR_RVU))); bus_dog(); }

// ---- I2C1 at 400 kHz from the 16 MHz oscillator ----
// A bus error is not looked at: this chip reports some that never happened, and carries on correctly (ES 2.8.2).
static bool i2c_wait(uint32_t bit) { for (int n = 3000; n; n--) { uint32_t s = I2C1->ISR; if (s & (I2C_ISR_NACKF | I2C_ISR_ARLO)) return false; if (s & bit) return true; } return false; }
static void unstick(void) {                                                           // a part cut off in mid byte holds the data line until it has been clocked out
  if (GPIOB->IDR >> SDA & 1) return;
  high(GPIOB, SCL); mode(GPIOB, SCL, OUT); for (int i = 0; i < 9; i++) { low(GPIOB, SCL); bus_us(5); high(GPIOB, SCL); bus_us(5); } mode(GPIOB, SCL, AF);
}
bool bus_i2c(uint8_t addr, const uint8_t *out, size_t n, uint8_t *in, size_t m) {
  hsi(true); I2C1->CR1 = I2C_CR1_PE; uint32_t to = (uint32_t)addr << 1; bool ok = true;
  if (n) {
    I2C1->CR2 = to | (uint32_t)n << I2C_CR2_NBYTES_Pos | I2C_CR2_START | (m ? 0 : I2C_CR2_AUTOEND);
    for (size_t i = 0; i < n && ok; i++) if ((ok = i2c_wait(I2C_ISR_TXIS))) I2C1->TXDR = out[i];
    if (ok && m) ok = i2c_wait(I2C_ISR_TC);
  }
  if (ok && m) {
    I2C1->CR2 = to | I2C_CR2_RD_WRN | (uint32_t)m << I2C_CR2_NBYTES_Pos | I2C_CR2_START | I2C_CR2_AUTOEND;
    for (size_t i = 0; i < m && ok; i++) if ((ok = i2c_wait(I2C_ISR_RXNE))) in[i] = (uint8_t)I2C1->RXDR;
  }
  if (ok) ok = i2c_wait(I2C_ISR_STOPF); else { I2C1->CR2 |= I2C_CR2_STOP; for (int i = 0; i < 300 && !(I2C1->ISR & I2C_ISR_STOPF); i++) { } }
  I2C1->ICR = 0x3F38; I2C1->CR1 = 0; if (!ok) unstick();
  if (!linked && !listening) hsi(false);
  return ok;
}

// ---- display ----
void bus_panel(bool on) {
  if (on) {
    RCC->APBENR2 |= RCC_APBENR2_SPI1EN; high(GPIOA, EPD_ON); mode(GPIOB, BUSY, IN); pull(GPIOB, BUSY, 2);
    SPI1->CR2 = 7u << SPI_CR2_DS_Pos | SPI_CR2_FRXTH; SPI1->CR1 = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI;                       // 8 bits, idle low, half the core clock: 8 MHz of the 20 allowed
  } else {
    low(GPIOA, DC); low(GPIOA, SCK); low(GPIOA, MOSI); mode(GPIOB, BUSY, ANALOG); pull(GPIOB, BUSY, 0);
    if (!ALWAYS_ON) { low(GPIOB, RST); low(GPIOA, CS); low(GPIOA, EPD_ON); }
    RCC->APBENR2 &= ~RCC_APBENR2_SPI1EN;
  }
}
void bus_panel_reset(bool held) { if (held) low(GPIOB, RST); else { high(GPIOA, CS); high(GPIOB, RST); } }        // still low from last time while the supply rises
bool bus_busy(void) { return GPIOB->IDR >> BUSY & 1; }
void bus_spi(bool data, const uint8_t *p, size_t n) {                                 // on only while it sends: it must be off before a stop (RM 4.3.8), and switched off when empty and idle (ES 2.11.1)
  if (data) high(GPIOA, DC); else low(GPIOA, DC);
  SPI1->CR1 |= SPI_CR1_SPE; mode(GPIOA, SCK, AF); mode(GPIOA, MOSI, AF); low(GPIOA, CS); while (n--) { UNTIL(SPI1->SR & SPI_SR_TXE); *(__IO uint8_t *)&SPI1->DR = *p++; }
  UNTIL(!(SPI1->SR & (SPI_SR_FTLVL | SPI_SR_BSY))); high(GPIOA, CS); mode(GPIOA, SCK, OUT); mode(GPIOA, MOSI, OUT); SPI1->CR1 &= ~SPI_CR1_SPE; while (SPI1->SR & SPI_SR_RXNE) (void)*(__IO uint8_t *)&SPI1->DR;
}
bool bus_moved(void) { return GPIOB->IDR & (1u << INT1 | 1u << INT2); }
void bus_motor(bool on) { if (on) high(GPIOA, BUZZ_ON); else low(GPIOA, BUZZ_ON); }

// ---- ADC: light, the chip's temperature, and the cell against the internal reference ----
static void adc_on(void) {
  RCC->APBENR2 |= RCC_APBENR2_ADCEN; ADC1->CFGR2 = ADC_CFGR2_CKMODE_0 | ADC_CFGR2_LFTRIG; ADC1->SMPR = 7;       // half the core clock, 160.5 cycles a sample. LFTRIG: a rest of over 0.1 ms between samples would spoil them (RM 14.5.6)
  ADC1->CR = ADC_CR_ADVREGEN; bus_us(30); ADC1->CR |= ADC_CR_ADCAL; UNTIL(!(ADC1->CR & ADC_CR_ADCAL)); bus_us(5);
  ADC1->ISR = ADC_ISR_ADRDY; ADC1->CR |= ADC_CR_ADEN; UNTIL(ADC1->ISR & ADC_ISR_ADRDY);
}
static void adc_off(void) { ADC1->CR |= ADC_CR_ADDIS; UNTIL(!(ADC1->CR & ADC_CR_ADEN)); ADC1->CR = 0; RCC->APBENR2 &= ~RCC_APBENR2_ADCEN; }
static void adc_pick(uint32_t ch) { ADC1->ISR = ADC_ISR_CCRDY | ADC_ISR_EOC; ADC1->CHSELR = 1u << ch; UNTIL(ADC1->ISR & ADC_ISR_CCRDY); }
static uint32_t adc_get(uint32_t ch) {                                                // the average of 8, in eighths
  uint32_t sum = 0; __disable_irq(); UNTIL(!(ADC1->CR & ADC_CR_ADSTART)); adc_pick(ch);     // the light samples share the converter: they wait, 0.7 ms at most
  for (int i = 0; i < 8; i++) { ADC1->CR |= ADC_CR_ADSTART; UNTIL(ADC1->ISR & ADC_ISR_EOC); sum += ADC1->DR; }
  if (linked) { adc_pick(4); ADC1->CR |= ADC_CR_ADSTART; }
  __enable_irq(); return sum ? sum : 1;
}
static uint32_t factory(void) { uint32_t c = *(const uint16_t *)0x1FFF6EA4; return c > 1500 && c < 1800 ? c : 0; }       // the reference as read at 3.0 V. Blank on the first Nucleo boards (ES 2.1.2)
static uint32_t supply(void) { uint32_t c = factory(); return 3000u * 8 * (c ? c : 1654) / adc_get(12); }        // mV. Without the factory value take the typical 1.212 V: right within 2.5%
uint16_t bus_cell_mv(void) {                                                          // the load is the chip itself: 3.5 mA at 48 MHz (DS table 31), a little more than the display draws
  if (!linked) adc_on();
  ADC1_COMMON->CCR = ADC_CCR_VREFEN; uint8_t was = mhz; __disable_irq(); speed(11, 48); bus_us(3000); __enable_irq(); uint32_t mv = supply(); speed(was == 16 ? 8 : 6, was);
  ADC1_COMMON->CCR = 0; if (!linked) adc_off();
  return (uint16_t)mv;
}
int16_t bus_temp(void) {                                                              // factory readings at 30 and 130 C, both at 3.0 V. Those were taken within 5 C, so this is no better (DS table 5)
  if (!linked) adc_on();
  ADC1_COMMON->CCR = ADC_CCR_VREFEN | ADC_CCR_TSEN; bus_us(150);
  int32_t at30 = *(const uint16_t *)0x1FFF6E68, at130 = *(const uint16_t *)0x1FFF6E8A, mv = (int32_t)supply(), v = (int32_t)adc_get(11) * mv / 3000;
  ADC1_COMMON->CCR = 0; if (!linked) adc_off();
  return at130 == at30 ? 250 : (int16_t)((v - at30 * 8) * 125 / (at130 - at30) + 300);
}

// ---- phone link: light sensor and serial, both only while the PHONE screen is open. The chip then dozes instead of stopping ----
void bus_listen(bool on) {                                                            // 115200 baud, both ways
  if (on == listening) return;
  if (on) {
    hsi(true); hput = hgot = 0; RCC->APBENR1 |= RCC_APBENR1_USART2EN; mode(GPIOA, RX, AF); mode(GPIOA, TX, AF); USART2->BRR = 139; USART2->CR3 = USART_CR3_OVRDIS;
    USART2->CR1 = USART_CR1_UE | USART_CR1_RE | USART_CR1_TE | USART_CR1_RXNEIE_RXFNEIE; listening = true;
  } else { listening = false; mode(GPIOA, TX, IN); mode(GPIOA, RX, ANALOG); USART2->CR1 = 0; RCC->APBENR1 &= ~RCC_APBENR1_USART2EN; if (!linked) hsi(false); }
}
void bus_link(bool on) {
  static bool mine; if (on == linked) return;
  if (on) { mine = !listening; high(GPIOA, LIGHT_ON); hsi(true); adc_on(); adc_pick(4); put_ = got_ = 0; linked = true; every(3, 33); bus_listen(true); }       // a sample every 2.014 ms
  else {
    RTC->CR &= ~(RTC_CR_WUTE | RTC_CR_WUTIE); __disable_irq(); linked = false; __enable_irq(); UNTIL(!(ADC1->CR & ADC_CR_ADSTART)); adc_off(); low(GPIOA, LIGHT_ON); if (mine) bus_listen(false);
  }
}
bool bus_light(uint16_t *v) { if (put_ == got_) return false; *v = ring[got_ & 2047]; got_++; return true; }
bool bus_rx(uint8_t *b) { if (hput == hgot) return false; *b = heard[hgot]; hgot++; return true; }
void bus_tx(const uint8_t *p, size_t n) {                                             // the phone sees the answer on the watch's own screen; a computer sees it here
  bool alone = !listening; if (alone) bus_listen(true);
  while (n--) { UNTIL(USART2->ISR & USART_ISR_TXE_TXFNF); USART2->TDR = *p++; }
  UNTIL(USART2->ISR & USART_ISR_TC); if (alone) bus_listen(false);
}
void bus_key(bool on) {                                                               // any key wakes the chip from a stop, by the edge it makes. Shares line 3 with INT2, so one or the other
  if (on) { mode(GPIOA, RX, IN); EXTI->EXTICR[0] &= ~(15u << INT2 * 8); EXTI->RTSR1 &= ~(1u << INT2); EXTI->FTSR1 |= 1u << RX; }
  else { EXTI->FTSR1 &= ~(1u << RX); EXTI->EXTICR[0] |= 1u << INT2 * 8; EXTI->RTSR1 |= 1u << INT2; mode(GPIOA, RX, ANALOG); }
  EXTI->RPR1 = EXTI->FPR1 = 1u << RX;
}

// ---- settings: pages 126 and 127 of 128. Page 125 is for the self-test to scribble on ----
enum { FIRST_PAGE = 126, ERRORS = 0x3FA, OLD_ERRORS = 0x9BFB };
static volatile bool torn;
void NMI_Handler(void) { if (FLASH->ECCR & FLASH_ECCR_ECCD) { FLASH->ECCR |= FLASH_ECCR_ECCD; torn = true; } else NVIC_SystemReset(); }      // half-written flash fails its error code when read, and that ends up here (RM 3.3.2)
static uint32_t page(uint8_t slot) { return slot == TEST_SLOT ? FIRST_PAGE - 1 : (uint32_t)FIRST_PAGE + slot; }
static uint32_t where(uint8_t slot) { return FLASH_BASE + page(slot) * PAGE_BYTES; }
RAM static void flash_go(uint32_t cr) { FLASH->CR = cr; FLASH->CR = cr | FLASH_CR_STRT; while (FLASH->SR & (FLASH_SR_BSY1 | FLASH_SR_CFGBSY)) { } }
static bool flash_open(void) {
  UNTIL(!(FLASH->SR & (FLASH_SR_BSY1 | FLASH_SR_CFGBSY))); if (FLASH->CR & FLASH_CR_LOCK) { FLASH->KEYR = 0x45670123; FLASH->KEYR = 0xCDEF89AB; }
  FLASH->SR = OLD_ERRORS; return !(FLASH->CR & FLASH_CR_LOCK);                            // old errors would block the next write
}
static bool flash_shut(void) {
  bool ok = !(FLASH->SR & ERRORS); FLASH->CR = FLASH_CR_LOCK; uint32_t a = FLASH->ACR; FLASH->ACR = a & ~FLASH_ACR_ICEN; FLASH->ACR = (a & ~FLASH_ACR_ICEN) | FLASH_ACR_ICRST; FLASH->ACR = a; return ok;      // the cache may still hold the old words
}
bool bus_flash_erase(uint8_t slot) { if (slot > TEST_SLOT || !flash_open()) return false; flash_go(FLASH_CR_PER | page(slot) << FLASH_CR_PNB_Pos); return flash_shut(); }
bool bus_flash_put(uint8_t slot, uint32_t at, const uint32_t w[2]) {
  if (slot > TEST_SLOT || at > PAGE_BYTES - 8 || !flash_open()) return false;
  __IO uint32_t *p = (__IO uint32_t *)(where(slot) + at); FLASH->CR = FLASH_CR_PG; __disable_irq(); p[0] = w[0]; __ISB(); p[1] = w[1]; __enable_irq();
  UNTIL(!(FLASH->SR & (FLASH_SR_BSY1 | FLASH_SR_CFGBSY))); return flash_shut();
}
bool bus_flash_get(uint8_t slot, uint32_t at, uint32_t w[2]) { const __IO uint32_t *p = (const __IO uint32_t *)(where(slot) + at); torn = false; w[0] = p[0]; w[1] = p[1]; __DSB(); __ISB(); return !torn; }

// ---- for the self-test ----
void bus_chip(chip_t *c) {
  RCC->DBGCFGR |= RCC_DBGCFGR_DBGEN; (void)RCC->DBGCFGR; uint32_t id = DBGMCU->IDCODE; RCC->DBGCFGR &= ~RCC_DBGCFGR_DBGEN; const uint32_t *u = (const uint32_t *)UID_BASE;
  *c = (chip_t){.dev = (uint16_t)(id & 0xFFF), .rev = (uint16_t)(id >> 16), .kb = *(const uint16_t *)FLASHSIZE_BASE, .uid = u[0] ^ u[1] ^ u[2], .crystal = (RCC->BDCR & RCC_BDCR_RTCSEL) == RCC_BDCR_RTCSEL_0, .factory = factory() != 0};
}
uint32_t bus_clock_hz(void) {                                                         // how fast the clock's source runs, timed for half a second with the core's own 4 MHz (1.3%)
  uint32_t from = bus_ticks(), t; UNTIL((t = bus_ticks()) != from); from = t; SysTick->LOAD = 0xFFFFFF; SysTick->VAL = 0; SysTick->CTRL = 5;
  UNTIL((t = bus_ticks()) - from >= 512); uint32_t n = 0xFFFFFF - SysTick->VAL; SysTick->CTRL = 0; return t - from < 512 ? 0 : (uint32_t)((t - from) * 32ull * mhz * 1000000 / n);
}
uint32_t bus_wires(void) {                                                            // bit 0 SCL, 1 SDA: held up against a weak pull down. 2, 3: the motion sensor's lines
  for (int p = SCL; p <= SDA; p++) { pull(GPIOB, p, 2); mode(GPIOB, p, IN); }
  bus_us(50); uint32_t v = GPIOB->IDR; for (int p = SCL; p <= SDA; p++) { pull(GPIOB, p, 0); mode(GPIOB, p, AF); }
  return (v >> SCL & 1) | (v >> SDA & 1) << 1 | (v >> INT1 & 1) << 2 | (v >> INT2 & 1) << 3;
}

// ---- start ----
// The brown-out reset stays at its factory level, 1.64 V. It is always on and the chip works down to there (DS table 24). Raising it means writing option bytes, and losing power during that can lock the chip for good (RM 3.4.2).
extern void (*const g_pfnVectors[])(void);
static void start(void) {
  static uint32_t vectors[48] __attribute__((aligned(256))); for (int i = 0; i < 48; i++) vectors[i] = (uint32_t)g_pfnVectors[i]; SCB->VTOR = (uint32_t)vectors;       // in RAM, for the same reason as the handlers
  RCC->IOPENR |= RCC_IOPENR_GPIOAEN | RCC_IOPENR_GPIOBEN; (void)RCC->IOPENR;
  speed(6, 4); GPIOA->BSRR = 0xFFFFu << 16; GPIOA->MODER = 0xEBFFFFFF; GPIOB->MODER = 0xFFFFFFFF;    // everything analog except the two programming pads
  for (int p = CS; p <= EPD_ON; p++) mode(GPIOA, p, OUT);
  mode(GPIOA, BUZZ_ON, OUT); mode(GPIOA, LIGHT_ON, OUT); low(GPIOB, RST); mode(GPIOB, RST, OUT); alt(GPIOA, SCK, 5); alt(GPIOA, MOSI, 5); alt(GPIOA, TX, 7); alt(GPIOA, RX, 7); pull(GPIOA, TX, 1); pull(GPIOA, RX, 1); mode(GPIOA, TX, IN); GPIOA->OSPEEDR |= 1u << SCK * 2 | 1u << MOSI * 2;
  high(GPIOB, SCL); GPIOB->OTYPER |= 1u << SCL | 1u << SDA; alt(GPIOB, SCL, 4); alt(GPIOB, SDA, 4); mode(GPIOB, SCL, AF); mode(GPIOB, SDA, AF);        // pull-ups are on the board
  for (int p = INT2; p <= INT1; p += INT1 - INT2) { mode(GPIOB, p, IN); pull(GPIOB, p, 2); }     // held low in case the motion sensor is dead
  RCC->CCIPR |= RCC_CCIPR_I2C1SEL_1 | RCC_CCIPR_USART2SEL_1; RCC->APBENR1 |= RCC_APBENR1_I2C1EN; (void)RCC->APBENR1; I2C1->TIMINGR = 0x10320309; unstick();       // both from the 16 MHz oscillator. Low 1.25 us, high 0.5 us, plus about 0.18 us each to sense the line
  clock_start(); PWR->CR1 = (PWR->CR1 & ~PWR_CR1_LPMS) | PWR_CR1_LPMS_1; dog_start();         // Stop 2
  EXTI->EXTICR[0] |= 1u << BUSY * 8 | 1u << INT2 * 8; EXTI->EXTICR[1] |= 1u << (INT1 - 4) * 8; EXTI->FTSR1 |= 1u << BUSY; EXTI->RTSR1 |= 1u << INT1 | 1u << INT2;
  EXTI->IMR1 |= 1u << BUSY | 1u << INT1 | 1u << INT2 | EXTI_IMR1_IM28;                // 28 is the clock's alarm and timer (RM table 59)
  for (int i = 0; i < 4; i++) NVIC_EnableIRQ((IRQn_Type[]){RTC_TAMP_IRQn, EXTI0_1_IRQn, EXTI2_3_IRQn, EXTI4_15_IRQn}[i]);
  NVIC_EnableIRQ(USART2_LPUART2_IRQn); flags = bus_moved() ? F_MOTION : 0;
}
static void brake(uint32_t why) {                                                             // each start is a full redraw. If the cell or a fault keeps resetting us, rest 10 minutes in between: it saves the panel
  if (ALWAYS_ON || !(why & (RCC_CSR_IWDGRSTF | RCC_CSR_SFTRSTF | RCC_CSR_PWRRSTF))) { TAMP->BKP0R = 0; return; }        // the reset pad
  uint32_t n = TAMP->BKP0R++, at = bus_ticks() + 600 * 1024; while (n >= 4 && !due(bus_ticks(), at)) { IWDG->KR = 0xAAAA; bus_flags(); bus_sleep(60 * 1024); }
}
void _init(void) {}
int main(void) {
  start(); uint32_t why = RCC->CSR; RCC->CSR |= RCC_CSR_RMVF; if (!(why & RCC_CSR_IWDGRSTF)) selftest(ALWAYS_ON);           // only runs if a computer on the serial line asks for it
  brake(why); begin(); for (;;) loop();
}
