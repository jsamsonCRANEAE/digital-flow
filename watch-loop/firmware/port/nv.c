// The last two flash pages, one record each. The core writes them in turn and checks what it reads, so a power cut costs at most the newest save.
#include "parts.h"
#include <string.h>
bool nv_read(uint8_t slot, void *p, size_t n) {
  uint8_t *o = p; if (slot > 1 || n > PAGE_BYTES) return false;
  for (size_t at = 0; at < n; at += 8) { uint32_t w[2]; if (!bus_flash_get(slot, at, w)) return false; memcpy(o + at, w, n - at < 8 ? n - at : 8); }
  return true;
}
bool nv_write(uint8_t slot, const void *p, size_t n) {
  const uint8_t *i = p; if (slot > 1 || n > PAGE_BYTES || !bus_flash_erase(slot)) return false;
  for (size_t at = 0; at < n; at += 8) { uint32_t w[2] = {~0u, ~0u}; memcpy(w, i + at, n - at < 8 ? n - at : 8); if (!bus_flash_put(slot, at, w)) return false; }
  return true;
}
