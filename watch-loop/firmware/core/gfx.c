#include "font.h"
#include "watch.h"
void px(int x, int y, bool black) { if (x < 0 || y < 0 || x >= W || y >= H) return; uint8_t *p = &app.fb[y * (W / 8) + x / 8], m = (uint8_t)(0x80 >> (x & 7)); if (black) *p &= (uint8_t)~m; else *p |= m; }
void rect(int x0, int y0, int x1, int y1, bool black) { for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) px(x, y, black); }
void frame(int x0, int y0, int x1, int y1) { rect(x0, y0, x1, y0, 1); rect(x0, y1, x1, y1, 1); rect(x0, y0, x0, y1, 1); rect(x1, y0, x1, y1, 1); }
void dot(int cx, int cy, int r, int mode) {
  int in = r - 11; for (int y = (cy - r) / 10 - 1; y <= (cy + r) / 10 + 1; y++) for (int x = (cx - r) / 10 - 1; x <= (cx + r) / 10 + 1; x++) { int dx = x * 10 - cx, dy = y * 10 - cy, d = dx * dx + dy * dy; if (d <= r * r && (mode || d > in * in)) px(x, y, 1); }
}
static const uint8_t *glyph(char c) { if (c >= 'a' && c <= 'z') c = (char)(c - 32); return FONT[c < 32 || c > 95 ? '?' - 32 : c - 32]; }
int text(int x, int y, const char *s, int k, bool black) {
  for (; *s; s++, x += 6 * k) { const uint8_t *g = glyph(*s); for (int r = 0; r < 7; r++) for (int c = 0; c < 5; c++) if (g[r] >> (4 - c) & 1) rect(x + c * k, y + r * k, x + c * k + k - 1, y + r * k + k - 1, black); }
  return x;
}
int text_w(const char *s, int k) { int n = 0; while (s[n]) n++; return n ? n * 6 * k - k : 0; }
void big(int x, int y, char ch) { const uint8_t *g = glyph(ch); for (int r = 0; r < 7; r++) for (int c = 0; c < 5; c++) if (g[r] >> (4 - c) & 1) dot((x + c * 11) * 10, (y + r * 11) * 10, 46, 1); else px(x + c * 11, y + r * 11, 1); }
