// The simulation core for a web page. Same headers the tests and Unreal use; this file only hands over pointers.
#include "kobo/Bend.h"
#include "kobo/Shop.h"
#include <memory>
using namespace kobo;
#define API extern "C" __attribute__((visibility("default")))
static std::unique_ptr<Bench> B, V; static std::unique_ptr<Strip> S; static std::string text; static std::vector<float> buf; static Timeline T;
static int emit(std::ostringstream& o) { text = o.str(); return (int)text.size(); }
static std::string q(const std::string& s) { std::string r = "\""; for (char c : s) { if (c == '"' || c == '\\') r += '\\'; r += c; } return r + "\""; }
API const char* text_ptr() { return text.data(); }
API const float* buf_ptr() { return buf.data(); }

// ---------- soundboard ----------
API void bench_new(int wood) { B = std::make_unique<Bench>(woods().at(wood).id); }
API int bench_plane(double x, double y0, double y1, double cut, int strokes) { bool ok = true; for (int i = 0; i < strokes && ok; ++i) ok = B->plane(x, y0, y1, cut); return ok; }
API int bench_brace(int p) { static const char* n[] = {"ladder", "x", "fan"}; return B->brace(n[p]); }
API int bench_carve(int i, double t, double cut, double reach) { return B->carve(i, t, cut, reach); }
API void bench_air(double rh, double c) { B->setAir(rh, c); }
API int bench_log() { return (int)B->log.size(); }
API void bench_rewind(int n) { auto r = std::make_unique<Bench>(B->replay(n)); B = std::move(r); }
API int cells() { return (int)B->plate.cells.size(); }
API void thickness() { const auto& p = B->plate; buf.assign(Plate::NX * Plate::NY, -1); for (size_t c = 0; c < p.cells.size(); ++c) buf[p.index[c]] = float(p.cells[c].h * 1e3); }
API void grid_box(double* o) { const auto& p = B->plate; o[0] = p.cx; o[1] = p.cy; o[2] = p.sx; o[3] = p.sy; }
API int brace_heights() { buf.clear(); for (auto& b : B->plate.braces) for (double h : b.h) buf.push_back(float(h * 1e3)); return (int)B->plate.braces.size(); }
API int brace_defs(int p) { static const char* n[] = {"ladder", "x", "fan"}; std::ostringstream o; o << "["; bool c = false; for (auto& b : braces(n[p])) { o << (c ? "," : "") << "{\"name\":" << q(b.name) << ",\"x0\":" << b.x0 << ",\"y0\":" << b.y0 << ",\"x1\":" << b.x1 << ",\"y1\":" << b.y1 << ",\"w\":" << b.w << ",\"h\":" << b.h << "}"; c = true; } o << "]"; return emit(o); }
API int modes() { const auto& m = B->modes(); buf.assign(m.freq.begin(), m.freq.end()); return m.n; }
// How far each cell swings when the board is driven at f from (x, y), 0..1
API void swing(double f, double x, double y) {
    const auto& m = B->modes(); auto& p = B->plate; std::vector<std::complex<double>> a(m.n); for (int k = 0; k < m.n; ++k) { const double w = 2 * PI * m.freq[k], o = 2 * PI * f; a[k] = p.shape(m, k, x, y) / std::complex<double>(w * w - o * o, Bench::LOSS * 2 * w * w); }
    buf.assign(Plate::NX * Plate::NY, -1); float top = 1e-20f; Plate::Shape s; for (size_t c = 0; c < p.cells.size(); ++c) { p.eval(p.cells[c].x, p.cells[c].y, s); std::complex<double> v = 0; for (int k = 0; k < m.n; ++k) { double w = 0; for (int i = 0; i < Plate::N; ++i) w += m.vec[k * Plate::N + i] * s.w[i]; v += a[k] * w; } buf[p.index[c]] = (float)std::abs(v); top = std::max(top, buf[p.index[c]]); }
    for (auto& v : buf) if (v >= 0) v /= top;
}
API int tap(double hx, double hy, double tx, double ty) { buf = B->tap(hx, hy, tx, ty, 1.4); return (int)buf.size(); }
API int state() {                                                          // everything the readouts need, with instrument error where an instrument is used
    std::ostringstream o; double lo = 1, hi = 0, m = 0; for (auto& c : B->plate.cells) { lo = std::min(lo, c.h); hi = std::max(hi, c.h); m += c.h / B->plate.cells.size(); }
    o << "{\"lo\":" << lo * 1e3 << ",\"hi\":" << hi * 1e3 << ",\"mean\":" << m * 1e3 << ",\"mass\":" << B->scale().value << ",\"min\":" << B->shopMin << ",\"log\":" << B->log.size() << ",\"cracked\":" << (B->cracked ? "true" : "false") << ",\"pattern\":" << q(B->pattern) << ",\"rh\":" << B->hygrometer().value << "}"; return emit(o);
}
API int box() { if (B->pattern.empty()) { std::ostringstream o; o << "null"; return emit(o); } auto p = B->boxPeaks(); std::ostringstream o; o << "[" << p[0] << "," << p[1] << "]"; return emit(o); }
API double caliper(double x, double y) { return B->caliper(x, y).value; }
API double dial() { return B->deflectionDial(9.81).value; }
API int mentor() { std::ostringstream o; o << "["; bool c = false; for (auto& a : B->mentor()) { o << (c ? "," : "") << "{\"s\":" << a.severity << ",\"what\":" << q(a.what) << ",\"why\":" << q(a.why) << ",\"fix\":" << q(a.fix) << ",\"event\":" << a.event << "}"; c = true; } o << "]"; return emit(o); }
API int grade() { auto g = B->grade(); std::ostringstream o; o << "{\"level\":" << g.level << ",\"kanji\":" << q(g.kanji) << ",\"romaji\":" << q(g.romaji) << ",\"title\":" << q(g.title) << ",\"checks\":["; bool c = false; for (auto& k : g.checks) { o << (c ? "," : "") << "[" << q(k.first) << "," << (k.second ? 1 : 0) << "]"; c = true; } o << "]}"; return emit(o); }
API int year(double summer, double winter) {                                // a year on the wall: stress across the grain, day by day, MPa
    Ageing a; a.mcGlued = a.mc = emc(B->gluedRH > 0 ? B->gluedRH : 45, 21); buf.clear(); for (int d = 0; d < 365; ++d) { const double u = .5 - .5 * std::cos(2 * PI * (d - 15) / 365.); a.step(B->wood, {winter + (summer - winter) * u, 21}, 1); buf.push_back(float(a.stress(B->wood) / 1e6)); }
    std::ostringstream o; o << "{\"worst\":" << a.worst / 1e6 << ",\"limit\":" << (B->wood.tensPerp > 0 ? B->wood.tensPerp / 1e6 : 2.5) << ",\"known\":" << (B->wood.tensPerp > 0 ? "true" : "false") << ",\"day\":" << a.crackDay << "}"; return emit(o);
}
API int wood_list() { std::ostringstream o; o << "["; bool c = false; for (auto& w : woods()) { o << (c ? "," : "") << "{\"id\":" << q(w.id) << ",\"name\":" << q(w.name) << ",\"rho\":" << w.rho << ",\"E\":" << w.EL / 1e9 << ",\"MOR\":" << w.MOR / 1e6 << ",\"crush\":" << w.crush / 1e6 << ",\"perp\":" << w.tensPerp / 1e6 << ",\"shrink\":" << w.shrinkR << "}"; c = true; } o << "]"; return emit(o); }

// ---------- sides ----------
API void strip_new(int wood, double mm) { S = std::make_unique<Strip>(woods().at(wood), mm / 1e3); }
API void strip_soak(double m) { S->soak(m); }
API void strip_mist() { S->mist(); }
API void strip_strap(int on) { S->strap = on; }
API void strip_iron(double dt, double T, double at, double F) { S->iron(dt, T, at, F); }
API void strip_rest(double s) { S->rest(s); }
API void strip_mould(double h) { S->mould(h); }
API int strip_shape() { buf.clear(); auto p = S->shape(); for (int i = 0; i < Strip::NS; ++i) { auto& s = S->st[i]; buf.insert(buf.end(), {float(p[i][0]), float(p[i][1]), float(S->temperature(i)), float(S->moisture(i)), float(S->softness(i)), float(std::max(s.scorchIn, s.scorchOut)), float(s.damage), float(s.cracked), float(s.k), float(S->want[i])}); } return Strip::NS; }
API int strip_goal() { buf.clear(); for (auto& g : S->goal) { buf.push_back(float(g[0])); buf.push_back(float(g[1])); } return Strip::NS; }
API double strip_length() { return S->length; }
API double strip_fit() { return S->fitForce(); }
API double strip_gap() { return S->gap() * 1e3; }
API double strip_clock() { return S->clock; }
API int strip_say(int i, double F) { std::ostringstream o; o << S->mentor(i, F); return emit(o); }

// ---------- the whole build ----------
API int build() { std::ostringstream o; o << "["; for (size_t i = 0; i < stages().size(); ++i) { auto& s = stages()[i]; o << (i ? "," : "") << "{\"kanji\":" << q(s.kanji) << ",\"romaji\":" << q(s.romaji) << ",\"name\":" << q(s.name) << ",\"goal\":" << q(s.goal) << ",\"ops\":["; bool c = false; for (auto& p : ops()) if (p.stage == (int)i) { o << (c ? "," : "") << "{\"do\":" << q(p.text) << ",\"tools\":" << q(p.tools) << ",\"lo\":" << p.minLo << ",\"hi\":" << p.minHi << ",\"wait\":" << p.waitH << ",\"sourced\":" << (p.sourced ? "true" : "false") << ",\"check\":" << q(p.check) << ",\"hazard\":" << q(p.hazard) << ",\"why\":" << q(p.why) << "}"; c = true; } o << "]}"; } o << "]"; return emit(o); }
int main() { return 0; }
