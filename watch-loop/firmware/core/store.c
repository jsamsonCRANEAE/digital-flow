// Settings live in two flash slots, written in turn. Losing power half way through a write leaves the older copy intact.
#include "watch.h"
#include <string.h>
typedef struct { uint32_t magic, seq; settings_t s; uint16_t len, crc; } rec_t;
#define MAGIC 0x57A7C401u
static uint32_t seq; static uint8_t last;
static uint16_t sum(const rec_t *r) { return crc16((const uint8_t *)r, offsetof(rec_t, crc)); }
static bool good(const rec_t *r) { return r->magic == MAGIC && r->len == sizeof(settings_t) && r->crc == sum(r); }
bool store_load(settings_t *s) {
  static rec_t a; bool any = false; seq = 0; last = 1;
  for (uint8_t i = 0; i < 2; i++) if (hal_nv_read(i, &a, sizeof a) && good(&a) && (!any || a.seq > seq)) { *s = a.s; seq = a.seq; last = i; any = true; }
  return any;
}
bool store_save(const settings_t *s) {
  static rec_t r; if (seq && hal_nv_read(last, &r, sizeof r) && good(&r) && !memcmp(&r.s, s, sizeof *s)) return true;       // nothing new: spare the flash
  memset(&r, 0, sizeof r); r.magic = MAGIC; r.seq = seq + 1; r.s = *s; r.len = sizeof(settings_t); r.crc = sum(&r);
  uint8_t slot = last ^ 1u; if (!hal_nv_write(slot, &r, sizeof r)) return false;
  static rec_t back; if (!hal_nv_read(slot, &back, sizeof back) || !good(&back)) return false;
  last = slot; seq = r.seq; return true;
}
