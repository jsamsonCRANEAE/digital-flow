// The simulation core for a web page. Same headers the tests and Unreal use; this file only hands over pointers.
// It builds two things. Plain, it is the workshop's main core. With -DSTATION='"st_togi.cpp"' it is that one station's own small core and nothing else, so a station can be built and tested alone. See docs/STATIONS.md.
#ifdef STATION
#include "station.h"
#include STATION
int main() { return 0; }
#else
#include "kobo/Bend.h"
#include "kobo/Body.h"
#include "kobo/Cut.h"
#include "kobo/Neck.h"
#include "kobo/Setup.h"
#include "kobo/Shop.h"
#include "kobo/st_kasagi.h"
#include <memory>
using namespace kobo;
static std::unique_ptr<Bench> B, V; static std::unique_ptr<Cut> C; static std::unique_ptr<Strip> S;
#include "out.h"

// ---------- soundboard ----------
API void bench_new(int wood) { B = std::make_unique<Bench>(woods().at(wood).id); }
API int bench_plane(double x, double y0, double y1, double cut, int strokes) { bool ok = true; for (int i = 0; i < strokes && ok; ++i) ok = B->plane(x, y0, y1, cut); return ok; }
// Your own braces: 31 numbers in in_ptr, see Bench::MINE. mm and shares as the brace bench hands them over
API int bench_brace_own() { Vec o = inb; if ((int)o.size() != Bench::MINE) return 0; for (int i = 0; i < 9; ++i) { o[i] = std::clamp(o[i], .5, 40.) / 1e3; o[9 + i] = std::clamp(o[9 + i], 0., 1.); o[18 + i] = std::clamp(o[18 + i], -20., 20.) / 1e3; } o[27] = std::clamp(o[27], .1, 1.1); o[28] = std::clamp(o[28], .02, 1.); o[29] = std::clamp(o[29], 1., 99.); o[30] = std::clamp(o[30], 3., 60.); return B->brace("x", o); }
// Your own rosette: depth of the strips and share bonded, 72 each, m
API int bench_ring() { if (inb.size() != 144) return 0; Vec l(inb.begin(), inb.begin() + 72), b(inb.begin() + 72, inb.end()); for (double& v : l) v = std::clamp(v, 0., .004); for (double& v : b) v = std::clamp(v, 0., 1.); return B->ring(l, b); }
API double bench_under() { return B->plate.ring.on() ? B->plate.underRing() * 1e3 : -1; }
API int bench_brace(int p) { static const char* n[] = {"ladder", "x", "fan"}; return B->brace(n[p]); }
API int bench_carve(int i, double t, double cut, double reach) { return B->carve(i, t, cut, reach); }
API void bench_air(double rh, double c) { B->setAir(rh, c); }
API int bench_log() { return (int)B->log.size(); }
API void bench_rewind(int n) { auto r = std::make_unique<Bench>(B->replay(n)); B = std::move(r); }
// Spruce left between the soundhole and your own ring, mm: the ring's inner wall where the spruce is worst, less the hole. 55 and 50 mm from the centre in the drawing
API double ring_land(double ri, double slop) { double w = 0; for (double v : inb) w = std::max(w, v); return (ri - HOLE_R - slop / 2 - w) * 1e3; }
API int cells() { return (int)B->plate.cells.size(); }
API void thickness() { const auto& p = B->plate; buf.assign(Plate::NX * Plate::NY, -1); for (size_t c = 0; c < p.cells.size(); ++c) buf[p.index[c]] = float(p.cells[c].h * 1e3); }
API void grid_box(double* o) { const auto& p = B->plate; o[0] = p.cx; o[1] = p.cy; o[2] = p.sx; o[3] = p.sy; }
API int brace_heights() { buf.clear(); for (auto& b : B->plate.braces) for (double h : b.h) buf.push_back(float(h * 1e3)); return (int)B->plate.braces.size(); }
API int brace_defs(int p) { static const char* n[] = {"ladder", "x", "fan"}; std::ostringstream o; o << "["; bool c = false; auto one = [&](const std::string& name, double x0, double y0, double x1, double y1, double w, double h) { o << (c ? "," : "") << "{\"name\":" << q(name) << ",\"x0\":" << x0 << ",\"y0\":" << y0 << ",\"x1\":" << x1 << ",\"y1\":" << y1 << ",\"w\":" << w << ",\"h\":" << h << "}"; c = true; }; if (p < 0) for (auto& b : B->plate.braces) one(b.name, b.x0, b.y0, b.x1, b.y1, b.w, b.blank); else for (auto& b : braces(n[p])) one(b.name, b.x0, b.y0, b.x1, b.y1, b.w, b.h); o << "]"; return emit(o); }   // -1: the braces that are on the board now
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
static int stamp(const Bench::Grade& g) { std::ostringstream o; o << "{\"level\":" << g.level << ",\"kanji\":" << q(g.kanji) << ",\"romaji\":" << q(g.romaji) << ",\"title\":" << q(g.title) << ",\"checks\":["; bool c = false; for (auto& k : g.checks) { o << (c ? "," : "") << "[" << q(k.first) << "," << (k.second ? 1 : 0) << "]"; c = true; } o << "]}"; return emit(o); }
API int grade() { return stamp(B->grade()); }
API int year(double summer, double winter) {                                // a year on the wall: stress across the grain, day by day, MPa
    Ageing a; a.mcGlued = a.mc = emc(B->gluedRH > 0 ? B->gluedRH : 45, 21); const double pull = B->plate.ringPull(); a.pull = pull; buf.clear(); for (int d = 0; d < 365; ++d) { const double u = .5 - .5 * std::cos(2 * PI * (d - 15) / 365.); a.step(B->wood, {winter + (summer - winter) * u, 21}, 1); buf.push_back(float(a.stress(B->wood) * pull / 1e6)); }
    std::ostringstream o; o << "{\"worst\":" << a.worst * pull / 1e6 << ",\"limit\":" << (B->wood.tensPerp > 0 ? B->wood.tensPerp / 1e6 : 2.5) << ",\"known\":" << (B->wood.tensPerp > 0 ? "true" : "false") << ",\"day\":" << a.crackDay << "}"; return emit(o);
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

// ---------- state in and out, for undo and for coming back tomorrow ----------
#include "keep.h"

// ---------- the box ----------
static std::unique_ptr<Body> Y; static Body::Voice vo; static int voStage = 0;
static void body_io(IO o) { o.n(Y->seed); o.d(Y->trim); o.d(Y->shopMin); for (auto& s : Y->side) { o.list(s.e); o.list(s.chalk); o.list(s.clamp); o.list(s.when); o.n(s.pocket); o.n(s.pinned); o.n(s.dry); o.n(s.glued); o.d(s.offset); o.d(s.clock); o.list(s.gap); o.list(s.bond); } for (auto& s : Y->side) { o.list(s.prop); o.list(s.wide); o.list(s.grip); o.list(s.ledge); } for (double& v : Y->back) o.d(v); }
API void body_new(int seed) { Y = std::make_unique<Body>(seed); voStage = 0; vo = {}; }
API int body_pack() { pack.clear(); body_io({true, pack}); return (int)pack.size(); }
API void body_unpack() { if (inb.empty()) return; Y = std::make_unique<Body>(unsigned(inb[0])); body_io({false, inb}); voStage = 0; vo = {}; }
API int body_rim() { buf.clear(); for (auto& p : Y->pt) { buf.push_back(float(p.x)); buf.push_back(float(p.y)); buf.push_back(float(p.s)); } return Body::N; }
API void body_trim(double mm) { Y->trim = mm / 1e3; }
API void body_dish(int f, double px, double py, double newton, double travel, int times) { for (int i = 0; i < times; ++i) Y->dish(f, px, py, newton, travel); }
API void body_clamp(int f, double s) { Y->clamp(f, s); }
API void body_unclamp(int f, double s) { Y->unclamp(f, s); }
API void body_pin(int f) { Y->pin(f); }
static Plate shelfTop();
static Plate shelfBack(const Wood& w) { return Body::backPlate(w, .0026, Y ? Y->back : nullptr); }
static void land(int f) { Y->land(f, f ? shelfBack(woods()[0]) : shelfTop()); }
// Your own rim, binding and back braces, all in in_ptr, NaN for the shop's: edges 2 x 240, linings 2 x 240, hold 2 x 240, brace ends 6 and 8 pairs, pockets 2, ledges 2 x 31, back braces 4 heights mm, 4 bonds, dome m
API void body_given() { const int N = Body::N; if ((int)inb.size() != 6 * N + 28 + 2 + 62 + 9) return; double* p = inb.data(); Body::Given g; g.edge[0] = p; g.edge[1] = p + N; g.lining[0] = p + 2 * N; g.lining[1] = p + 3 * N; g.hold[0] = p + 4 * N; g.hold[1] = p + 5 * N; p += 6 * N; g.prop[0] = p; g.prop[1] = p + 12; g.pocket = p + 28; g.ledge[0] = p + 30; g.ledge[1] = p + 61; p += 92; for (int i = 0; i < 4; ++i) p[i] /= 1e3; g.back = p; Y->given(g); voStage = 0; }
API void body_pocket(int f) { land(f); Y->cutPockets(f); }
API void body_spread(int f) { Y->spread(f); }
API void body_wait(int f, double min) { Y->wait(f, min); }
API int body_close(int f) { voStage = 0; land(f); return Y->close(f); }
// Height of the edge above its best-fitting dish, chalk, gap under the plate with the clamps now on, bond
API int body_edge(int f) { if (!Y->side[f].glued) land(f); const auto& S = Y->side[f]; double q[3]; Y->plane(S.e, q); const Vec g = S.glued ? S.gap : Y->press(f); buf.clear(); for (int i = 0; i < Body::N; ++i) { buf.push_back(float((S.e[i] - q[0] - q[1] * Y->pt[i].x - q[2] * (Y->pt[i].y + .2475)) * 1e3)); buf.push_back(S.chalk[i]); buf.push_back(float(g[i] * 1e3)); buf.push_back(S.glued ? float(S.bond[i]) : -1); } return Body::N; }
API int body_state() { std::ostringstream o; o << "{\"trim\":" << Y->trim * 1e3 << ",\"litres\":" << Y->volume() * 1e3 << ",\"plug\":" << helmholtz(Y->volume()) << ",\"min\":" << Y->shopMin << ",\"side\":["; for (int f = 0; f < 2; ++f) { const auto& S = Y->side[f]; const auto q = Y->fit(f); o << (f ? "," : "") << "{\"chalk\":" << Y->chalkLeft(f) << ",\"wave\":" << q.wave * 1e3 << ",\"tip\":" << q.tip * 1e3 << ",\"drop\":" << q.drop * 1e3 << ",\"clock\":" << S.clock << ",\"pocket\":" << (S.pocket ? "true" : "false") << ",\"pinned\":" << (S.pinned ? "true" : "false") << ",\"dry\":" << (S.dry ? "true" : "false") << ",\"glued\":" << (S.glued ? "true" : "false") << ",\"held\":" << Y->held(f) << ",\"seat\":" << (S.glued ? Y->seated(f) : 1) << ",\"prop\":" << [&] { double m = 0; for (size_t q = 1; q < S.prop.size(); q += 2) m = std::max(m, S.prop[q]); return m * 1e3; }() << ",\"offset\":" << S.offset * 1e3 << ",\"clamps\":["; for (size_t i = 0; i < S.clamp.size(); ++i) o << (i ? "," : "") << S.clamp[i]; o << "]}"; } o << "]}"; return emit(o); }
// The apprentice: patient, rehearsed, never brilliant
API void body_helper(int f) { auto& Q = *Y; if (Q.side[f].glued) return; for (int lap = 0; lap < 60 && Q.chalkLeft(f) > .01; ++lap) for (int i = 0; i < Body::N; i += 6) Q.dish(f, Q.pt[i].x * .55, -.2475 + (Q.pt[i].y + .2475) * .55, 60, .19); Q.cutPockets(f); Q.pin(f); while (!Q.side[f].clamp.empty()) Q.unclamp(f, Q.side[f].clamp[0]); for (int w = 0; w < 2; ++w) { for (int i = 0; i < 28; ++i) Q.clamp(f, Q.around * i / 28); if (!w) Q.spread(f); } Q.close(f); voStage = 0; }
static Plate shelfTop() { if (B && !B->pattern.empty() && !B->cracked) return B->plate; static const Plate lent = [] { Bench t("sitka_spruce"); t.plate.setThickness(.0029); t.brace("x"); return t.plate; }(); return lent; }
API int body_voice(int stage, int backWood, int bridge) { Plate top = shelfTop(); if (bridge) Body::addBridge(top); vo = Y->voice(top, shelfBack(woods().at(backWood)), stage); voStage = stage; std::ostringstream o; o << "{\"air\":" << vo.air << ",\"top\":" << vo.top << ",\"mass\":" << top.mass() * 1e3 << ",\"f\":["; for (size_t i = 0; i < vo.f.size(); ++i) o << (i ? "," : "") << vo.f[i]; o << "],\"back\":["; for (size_t i = 0; i < vo.back.size(); ++i) o << (i ? "," : "") << vo.back[i]; o << "]}"; return emit(o); }
API int body_knock() { buf = Body::knock(vo); return (int)buf.size(); }
API int body_curve(double f0, double f1, int n) { const Vec c = Body::curve(vo, f0, f1, n); buf.assign(c.begin(), c.end()); return n; }

// ---------- the neck ----------
static std::unique_ptr<Neck> K; static Neck::Set NS_; static bool lend = false;
static bool ownNeck() { return K && K->allIn() && K->crowned && !K->broke; }
static const Neck& shown() { return lend ? Setup::lent() : *K; }               // the last bench draws a finished neck when the player has none
API void neck_lend(int on) { lend = on; }
static void neck_io(IO o) { auto& k = *K; o.n(k.seed); for (double& v : k.slot) o.d(v); for (double& v : k.deep) o.d(v); for (double& v : k.heel) o.d(v); o.d(k.gap0); o.d(k.side0); for (double& v : k.board) o.d(v); for (auto& p : k.proud) for (double& v : p) o.d(v); for (double& v : k.sprung) o.d(v); for (auto& p : k.filed) for (double& v : p) o.d(v); for (int& v : k.hits) o.n(v); for (auto& p : k.inked) for (bool& v : p) o.n(v); o.n(k.crowned); o.n(k.trued); o.n(k.broke); o.d(k.rod); o.d(k.shopMin); for (double& v : k.r) o.d(v); if (!o.save && k.broke) k.failure = "The iron broke into the truss rod channel."; }
API void neck_new(int seed) { K = std::make_unique<Neck>(seed); }
API int neck_pack() { pack.clear(); neck_io({true, pack}); return (int)pack.size(); }
API void neck_unpack() { if (inb.empty()) return; K = std::make_unique<Neck>(unsigned(inb[0])); neck_io({false, inb}); K->rng.seed(unsigned(K->seed * 131 + K->shopMin * 1000)); }
API void neck_given(double gap, double side, double deep, double wide, double loose, double crown, double proud, double foot) { K->given(gap, side, deep, wide, loose, Neck::bodyAdds(crown, proud, foot)); }
API void neck_pare(int c, int n, double bite) { K->pare(c, n, bite > 0 && bite <= 1 ? bite : 1); }
API void neck_saw(int n, double x, double pull) { K->saw(n, x, pull); }
API void neck_saw_rest(int chain) { K->sawRest(chain); }
API int neck_carve(double th, double x0, double x1, double cut, int n) { bool ok = true; for (int i = 0; i < n && ok; ++i) ok = K->carve(th, x0, x1, cut); return ok; }
API void neck_rough(double leave) { K->rough(leave); }
API int neck_radii(int goal) { buf.clear(); for (int s = 0; s < Neck::NS; ++s) for (int a = 0; a < Neck::NA; ++a) buf.push_back(float(goal ? Neck::goal(Neck::station(s), Neck::angle(a)) : shown().r[s * Neck::NA + a])); return Neck::NS * Neck::NA; }
API double neck_tap(int n, double u, double hard) { return K->tap(n, u, hard); }
API void neck_tap_rest() { K->tapRest(); }
API void neck_true() { K->trueBoard(); }
API void neck_ink() { K->ink(); }
API double neck_level(int lane, double push, double at) { return K->level(lane, push, at); }
API void neck_crown() { K->crownThem(); }
API void neck_rod(double t) { K->rod = t; }
// 15 numbers for each fret: where it should be and is, slot depth, five heights over the board, three crown heights, three ink marks, crown left
API int neck_frets() { buf.clear(); for (int i = 0; i <= Neck::FR; ++i) { buf.push_back(float(Neck::fretAt(i))); buf.push_back(float(shown().slot[i])); buf.push_back(float(shown().deep[i] * 1e3)); for (double v : shown().proud[i]) buf.push_back(float(v * 1e3)); for (int l = 0; l < 3; ++l) buf.push_back(float(shown().crown(i, l) * 1e3)); for (bool v : shown().inked[i]) buf.push_back(v); buf.push_back(float(shown().left(i) * 1e3)); } return Neck::FR + 1; }
API int neck_state() { auto& k = shown(); int in = 0, cut = 0, at = 0; for (int i = 1; i <= Neck::FR; ++i) { in += k.seated(i); cut += k.slot[i] >= 0 && k.deep[i] >= Neck::slotGoal(i) - 1e-4; } const double rk = k.allIn() ? k.worstRock(&at) : 0; std::ostringstream o; o << "{\"gap\":" << k.saddleGap() * 1e3 << ",\"side\":" << k.sideways() * 1e3 << ",\"setback\":" << k.setback() * 1e3 << ",\"heel\":[" << k.heel[0] * 1e3 << "," << k.heel[1] * 1e3 << "," << k.heel[2] * 1e3 << "," << k.heel[3] * 1e3 << "],\"cut\":" << cut << ",\"in\":" << in << ",\"allIn\":" << (k.allIn() ? "true" : "false") << ",\"ink\":" << k.inkLeft() << ",\"rock\":" << rk * 1e3 << ",\"rockAt\":" << at << ",\"trued\":" << (k.trued ? "true" : "false") << ",\"crowned\":" << (k.crowned ? "true" : "false") << ",\"broke\":" << (k.broke ? "true" : "false") << ",\"t1\":" << k.thick(Neck::fretAt(1)) * 1e3 << ",\"t10\":" << k.thick(Neck::fretAt(10)) * 1e3 << ",\"hi\":" << k.shapeError()[0] * 1e3 << ",\"low\":" << k.shapeError()[1] * 1e3 << ",\"rod\":" << k.rod << ",\"min\":" << k.shopMin << "}"; return emit(o); }
// Strings on. For each string and fret: cents, room in mm, the fret it would hit
API int neck_string() { NS_ = K->stringUp(); std::ostringstream o; auto row = [&](const char* n, const std::array<double, 6>& a) { o << ",\"" << n << "\":["; for (int i = 0; i < 6; ++i) o << (i ? "," : "") << a[i] * 1e3; o << "]"; }; o << "{\"relief\":" << NS_.relief * 1e3; row("action", NS_.action); { auto z = NS_.nut; for (double& v : z) v -= NS_.low; row("nut", z); } row("stand", NS_.stand); row("saddle", NS_.saddle); row("comp", NS_.comp); o << "}"; buf.clear(); for (int i = 0; i < 6; ++i) for (int n = 0; n <= Neck::FR; ++n) { int w = 0; buf.push_back(float(K->cents(NS_, i, n))); buf.push_back(n == Neck::FR ? 1.f : float(K->room(NS_, i, n, &w) * 1e3)); buf.push_back(float(w)); } return emit(o); }

// ---------- finish and setup ----------
static std::unique_ptr<Setup> E; static Neck::Set ES;
static const Neck& EK() { return ownNeck() ? *K : Setup::lent(); }
static void end_io(IO o) { auto& s = *E; o.n(s.seed); for (double& v : s.off) o.d(v); for (double& v : s.under) o.d(v); o.n(s.masked); for (Vec* a : {&s.film, &s.soft, &s.flaw, &s.rough, &s.last}) for (int g : Setup::top().index) o.d((*a)[g]); o.d(s.charge); o.d(s.dryH); o.n(s.sessions); o.n(s.dirty); o.n(s.polished);
    o.n(s.opened); for (double& v : s.skin) o.d(v); o.list(s.clamp); o.list(s.when); o.d(s.clock); o.d(s.glueH); o.n(s.glued); o.n(s.lifted); o.list(s.line); o.n(s.rehearsed); o.d(s.stored); o.d(s.wetness); for (double& v : s.take) o.d(v); for (double& v : s.loose) o.d(v); for (bool& v : s.snapped) o.n(v); o.d(s.creep); o.d(s.heldH); o.n(s.tuned); o.d(s.rod); for (double& v : s.nut) o.d(v); for (double& v : s.bone) o.d(v); for (double& v : s.crown) o.d(v); o.n(s.boneOut); o.d(s.shopMin); o.d(s.waitH); for (double& v : s.own) o.d(v); if (!o.save) { s.failure = "The bridge let go."; s.pull(&EK()); } }
API void end_new(int seed) { E = std::make_unique<Setup>(seed); }
API int end_pack() { pack.clear(); end_io({true, pack}); return (int)pack.size(); }
API void end_unpack() { if (inb.empty()) return; E = std::make_unique<Setup>(unsigned(inb[0])); end_io({false, inb}); }
API int end_own() { return ownNeck(); }
// 39 numbers in the order of Setup's list, from in_ptr. The last one arrives as the torque on the neck bolts, or below 0 for the shop's
API void end_given() { inb.resize(Setup::OWN, 0); double& t = inb[Setup::TIPS]; t = t >= 0 ? Kasagi::dropFor(t) : 0; E->given(inb.data()); }
API void end_edges() { if (inb.size() == 31) E->edges(inb.data()); }
API void end_slide(int e, double d) { E->slide(e, d); }
API void end_sand(double lean, int n) { E->sand(lean, n); }
API void end_mask(int on) { E->mask(on); }
API void end_load() { E->load(); }
API void end_rub(double x0, double y0, double x1, double y1, double sec, int n) { E->rub(x0, y0, x1, y1, sec, n); }
API void end_stick(double x, double y) { E->stick(x, y); }
API void end_rest(double h) { E->rest(h); }
API void end_session() { E->newSession(); }
API void end_again(int n) { E->again(n); }
API void end_level(double x0, double y0, double x1, double y1, int n) { E->level(x0, y0, x1, y1, n); }
API void end_polish() { E->polish(); }
API void end_uncover() { E->uncover(); }
API void end_scrape(double u, double v) { E->scrape(u, v); }
API void end_clamp(double at) { E->clampAt(at); }
API void end_spread() { E->spread(); }
API void end_wait(double min) { E->wait(min); }
API int end_glue() { return E->glue(); }
API void end_rejoin() { E->rejoin(); }
API int end_turn(int i, double turns) { return E->turn(EK(), i, turns); }
API double end_sharp(int i) { return E->sharp(i); }
API int end_tune() { return E->tune(EK()); }
API void end_stretch(int i) { E->stretch(EK(), i); }
API void end_restring(int i) { E->replaceString(i); }
API int end_settle(double h) { return E->settle(EK(), h); }
API void end_rod(double t) { E->turnRod(EK(), t); }
API void end_bone(int out) { E->takeBone(EK(), out); }
API void end_sandbone(double lean, int n) { E->sandBone(lean, n); }
API void end_newbone() { E->newBone(); }
API void end_filenut(int i, int n) { E->fileNut(i, n); }
API void end_fillnut(int i) { E->fillNut(i); }
API void end_crown(int i, double d) { E->fileCrown(i, d); }
// film um, soft um, flaw, roughness for every cell of the top grid
API void end_film() { const int n = Setup::GX * Setup::GY; buf.assign(n * 4, -1); for (int g : Setup::top().index) { buf[g * 4] = float(E->film[g] * 1e6); buf[g * 4 + 1] = float(E->soft[g] * 1e6); buf[g * 4 + 2] = float(E->flaw[g]); buf[g * 4 + 3] = float(E->rough[g]); } }
API int end_skin() { buf.assign(E->skin, E->skin + Setup::SU * Setup::SV); return (int)buf.size(); }
// gap under the bridge as it sits, with the clamps now on, and wood sanded away, mm
API int end_seat() { const Vec g = E->seat(), p = E->glued ? E->line : E->pressed(); buf.clear(); for (int k = 0; k < Setup::NB; ++k) { buf.push_back(float(g[k] * 1e3)); buf.push_back(float(p[k] * 1e3)); buf.push_back(float(E->under[k] * 1e3)); } return Setup::NB; }
API int end_state() { auto& s = *E; const Neck& k = EK(); const auto f = s.coat(); ES = s.lay(k); std::ostringstream o; auto b = [](bool v) { return v ? "true" : "false"; }; auto row = [&](const char* n, auto fn) { o << ",\"" << n << "\":["; for (int i = 0; i < 6; ++i) o << (i ? "," : "") << fn(i); o << "]"; };
    o << "{\"own\":" << b(ownNeck()) << ",\"off\":[" << s.off[0] * 1e3 << "," << s.off[1] * 1e3 << "],\"reads\":[" << s.reads(0) * 1e3 << "," << s.reads(1) * 1e3 << "],\"gap\":" << s.gap() * 1e3 << ",\"feeler\":" << s.feeler() << ",\"tip\":" << s.tip() * 1e3 << ",\"masked\":" << b(s.masked)
      << ",\"film\":{\"mean\":" << f.mean * 1e6 << ",\"lo\":" << f.lo * 1e6 << ",\"hi\":" << f.hi * 1e6 << ",\"thin\":" << f.thin << ",\"flaw\":" << f.flaw << ",\"rough\":" << f.rough << ",\"grams\":" << f.mass * 1e3 << ",\"soft\":" << f.soft * 1e6 << "},\"charge\":" << s.charge << ",\"sessions\":" << s.sessions << ",\"dirty\":" << b(s.dirty) << ",\"dryDays\":" << s.dryH / 24 << ",\"hard\":" << s.hardness() << ",\"marks\":" << b(s.nailMarks()) << ",\"polished\":" << b(s.polished)
      << ",\"opened\":" << b(s.opened) << ",\"bare\":" << s.bare() << ",\"clock\":" << s.clock << ",\"glued\":" << b(s.glued) << ",\"lifted\":" << b(s.lifted) << ",\"glueH\":" << s.glueH << ",\"bond\":" << s.bond() << ",\"rehearsed\":" << b(s.rehearsed) << ",\"holds\":" << s.safety(714) << ",\"years\":" << s.safety(714, true) << ",\"stored\":" << s.stored / 1e6 << ",\"clamps\":["; for (size_t i = 0; i < s.clamp.size(); ++i) o << (i ? "," : "") << s.clamp[i]; o << "]"
      << ",\"pull\":" << s.pullAll() << ",\"tuned\":" << b(s.tuned) << ",\"held\":" << s.heldH / 24 << ",\"rod\":" << s.rod << ",\"out\":" << b(s.boneOut) << ",\"bone\":[" << s.bone[0] * 1e3 << "," << s.bone[1] * 1e3 << "],\"relief\":" << ES.relief * 1e3 << ",\"neckGap\":" << k.saddleGap() * 1e3 << ",\"min\":" << s.shopMin << ",\"days\":" << s.waitH / 24;
    row("T", [&](int i) { return s.T[i]; }); row("sharp", [&](int i) { return s.sharp(i); }); row("hz", [&](int i) { return s.freq(i); }); row("snapped", [&](int i) { return b(s.snapped[i]); }); row("clear", [&](int i) { return s.clearOne(k, ES, i) * 1e3; }); row("goal", [&](int i) { return Setup::clearGoal(i) * 1e3; }); row("action", [&](int i) { return ES.action[i] * 1e3; }); row("crown", [&](int i) { return s.crown[i] * 1e3; }); row("c12", [&](int i) { return k.cents(ES, i, 12); }); o << "}"; return emit(o); }
// The strung guitar in the same shape as neck_string, for the same drawing code
API int end_set() { const Neck& k = EK(); ES = E->lay(k); std::ostringstream o; auto row = [&](const char* n, const std::array<double, 6>& a) { o << ",\"" << n << "\":["; for (int i = 0; i < 6; ++i) o << (i ? "," : "") << a[i] * 1e3; o << "]"; }; o << "{\"relief\":" << ES.relief * 1e3; row("action", ES.action); { auto z = ES.nut; for (double& v : z) v -= ES.low; row("nut", z); } row("stand", ES.stand); row("saddle", ES.saddle); row("comp", ES.comp); o << "}"; buf.clear(); for (int i = 0; i < 6; ++i) for (int n = 0; n <= Neck::FR; ++n) { int w = 0; buf.push_back(float(k.cents(ES, i, n))); buf.push_back(n == Neck::FR ? 1.f : float(k.room(ES, i, n, &w) * 1e3)); buf.push_back(float(w)); } return emit(o); }
// The closed box with its film and its bridge
API int end_voice(int backWood) { Plate top = shelfTop(); Body::addBridge(top); const double m = E->coat().mass, m0 = top.mass(); top.wood.rho *= 1 + m / m0; vo = Y->voice(top, shelfBack(woods().at(backWood)), 2); voStage = 2; std::ostringstream o; o << "{\"air\":" << vo.air << ",\"top\":" << vo.top << ",\"mass\":" << (m0 + m) * 1e3 << "}"; return emit(o); }

API int advice_of(int which) { std::ostringstream o; o << "["; bool c = false; for (auto& a : which == 3 ? E->mentor(EK()) : which == 2 ? C->mentor() : which ? K->mentor() : Y->mentor()) { o << (c ? "," : "") << "{\"s\":" << a.severity << ",\"what\":" << q(a.what) << ",\"why\":" << q(a.why) << ",\"fix\":" << q(a.fix) << "}"; c = true; } o << "]"; return emit(o); }
API int grade_of(int which) { return which == 3 ? stamp(E->grade(EK())) : which == 2 ? stamp(C->grade()) : which ? stamp(K->grade()) : stamp(Y->grade(voStage == 2 ? &vo : nullptr)); }

// ---------- the whole build ----------
API int build() { std::ostringstream o; o << "["; for (size_t i = 0; i < stages().size(); ++i) { auto& s = stages()[i]; o << (i ? "," : "") << "{\"kanji\":" << q(s.kanji) << ",\"romaji\":" << q(s.romaji) << ",\"name\":" << q(s.name) << ",\"goal\":" << q(s.goal) << ",\"ops\":["; bool c = false; for (auto& p : ops()) if (p.stage == (int)i) { o << (c ? "," : "") << "{\"do\":" << q(p.text) << ",\"tools\":" << q(p.tools) << ",\"lo\":" << p.minLo << ",\"hi\":" << p.minHi << ",\"wait\":" << p.waitH << ",\"sourced\":" << (p.sourced ? "true" : "false") << ",\"check\":" << q(p.check) << ",\"hazard\":" << q(p.hazard) << ",\"why\":" << q(p.why) << "}"; c = true; } o << "]}"; } o << "]"; return emit(o); }
int main() { return 0; }

// ---------- cutting the top and the sides ----------
API void cut_new(int seed) { C = std::make_unique<Cut>(unsigned(seed)); }
API int cut_rive(double a, double at) { return C->rive(a, at); }
API void cut_sawbolt() { C->sawBolt(); }
API void cut_board(int p, double mm) { C->board(p, mm / 1e3); }
API void cut_gauge(int p) { C->gauge(p); }
API void cut_wedge(int p) { C->wedge(p); }
API void cut_pull(int p, int near, int end, int level, int press, int n) { C->pull(p, near, end, level, press, n); }
API int cut_far(int p, int near, int end, int level) { return C->farEnd(p, near, end, level); }
API double cut_shoot(int who, double y0, double y1, double mm, int weight, int n) { return C->shoot(who, y0, y1, mm / 1e3, weight, n) * 1e3; }
API void cut_press(double mm, int paper, int weight, int glue) { C->press(mm / 1e3, paper, weight, glue); }
API void cut_reopen() { C->reopen(); }
API double cut_rim(int i, double mm, int dir, int held, int press) { return C->sawRim(i, mm / 1e3, dir, held, press) * 1e3; }
API void cut_turn(int f, int n) { C->turn(f, n); }
API void cut_lay(int f) { C->lay(f); }
API void cut_side(double s0, double d0, double s1, double d1) { C->sawSide(s0, d0, s1, d1); }
API void cut_trim(double s, double mm, int n) { for (int i = 0; i < n; ++i) C->planeSide(s, mm / 1e3); }
API void cut_copy() { C->copySide(); }
API int cut_kerf(int p) { buf.clear(); const auto& q = C->piece[p]; for (float v : q.e) buf.push_back(std::isnan(v) ? 99.f : v * 1e3f); for (int g = 0; g < 2; ++g) for (int v = 0; v < Cut::V; ++v) buf.push_back(float(q.D[g][v])); return Cut::U * Cut::V; }
API int cut_edges() { const Vec g = C->light(); buf.clear(); for (int i = 0; i < Cut::NE; ++i) buf.insert(buf.end(), {float(C->edge[0][i] * 1e3), float(C->edge[1][i] * 1e3), float(g[i] * 1e3), C->seam.left.empty() ? 0.f : float(C->seam.left[i] * 1e3)}); return Cut::NE; }
API int cut_margin() { buf.clear(); for (int i = 0; i < Cut::RIM; ++i) buf.insert(buf.end(), {float(C->margin[i] < -.5 ? 99 : C->margin[i] * 1e3), float(Cut::downhill(i)), float(Cut::crossing(i))}); return Cut::RIM; }
API int cut_sides() { buf.clear(); for (int i = 0; i < C->NP; ++i) buf.insert(buf.end(), {float(Cut::sAt(i)), float(C->prof[0][i]), float(C->prof[1][i]), float(Cut::doneAt(i)), float(Cut::lineAt(i))}); return C->NP; }
API int cut_state() { auto& c = *C; std::ostringstream o; auto b = [](bool v) { return v ? "true" : "false"; }; double gap = 0; for (double v : c.light()) gap = std::max(gap, v);
    o << "{\"min\":" << c.shopMin << ",\"crack\":" << c.crack / Cut::TOP_L << ",\"rounds\":" << c.rounds << ",\"blows\":" << c.blows << ",\"riven\":" << b(c.riven) << ",\"sawn\":" << b(c.sawnBolt) << ",\"thick\":" << c.thick * 1e3 << ",\"room\":" << c.room() * 1e3 << ",\"ring\":" << c.ring * 57.2958 << ",\"lost\":" << c.lost * 1e3 << ",\"place\":" << c.place
      << ",\"across\":" << 100 * Cut::across(Cut::spruce(), c.ring) << ",\"bark\":" << c.runout(0) << ",\"heart\":" << c.runout(1) << ",\"keeps\":" << Cut::keeps(c.runout(0)) << ",\"piece\":[";
    for (int p = 0; p < 2; ++p) { const auto& q = c.piece[p]; o << (p ? "," : "") << "{\"T\":" << q.T * 1e3 << ",\"L\":" << q.L << ",\"W\":" << q.W << ",\"gauged\":" << b(q.gauged) << ",\"wedged\":" << b(q.wedged) << ",\"pinched\":" << b(q.pinched) << ",\"strokes\":" << q.strokes << ",\"sawn\":" << q.sawn() << ",\"apart\":" << b(q.apart()) << ",\"drift\":" << c.worstDrift(p) * 1e3 << ",\"clean\":[" << c.clean(p, 0) * 1e3 << "," << c.clean(p, 1) * 1e3 << "],\"need\":" << Cut::NEED[p] * 1e3 << ",\"low\":" << q.low << ",\"side\":" << q.side << ",\"end\":" << q.end << "}"; }
    const auto& s = c.seam; o << "],\"gap\":" << gap * 1e3 << ",\"shots\":" << c.shots << ",\"square\":" << c.wedgeGap() * 1e3 << ",\"seam\":{\"tried\":" << b(s.tried) << ",\"glued\":" << b(s.glued) << ",\"popped\":" << b(s.popped) << ",\"stuck\":" << b(s.stuck) << ",\"crushed\":" << b(s.crushed) << ",\"squeeze\":" << s.squeeze / 1e6 << ",\"bond\":" << s.bond << "}"
      << ",\"freed\":" << b(c.freed()) << ",\"tore\":" << b(c.tore) << ",\"toreAt\":" << c.toreAt << ",\"least\":" << c.least() * 1e3 << ",\"most\":" << c.most() * 1e3 << ",\"hole\":[" << c.hole[0] * 1e3 << "," << c.hole[1] * 1e3 << "],\"out\":" << b(c.out) << ",\"burst\":" << c.burst * 1e3
      << ",\"flipped\":" << b(c.flipped) << ",\"turned\":" << b(c.turned) << ",\"taped\":" << b(c.taped) << ",\"marked\":" << b(c.marked) << ",\"mirrored\":" << b(c.mirrored()) << ",\"sided\":" << b(c.sided()) << ",\"spare\":[" << c.spare(0, true) * 1e3 << "," << c.spare(0, false) * 1e3 << "," << c.spare(1, true) * 1e3 << "," << c.spare(1, false) * 1e3 << "]}"; return emit(o); }
#endif
