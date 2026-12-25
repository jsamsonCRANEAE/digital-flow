// The page's way into sim/include/kobo/st_rosette.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_rosette.data.js.
// Lengths leave here in millimetres, because that is how the job is read. Angles are radians from 12 o'clock, clockwise as you look at the show face. Places are metres from the centre of the hole.
#include "kobo/st_rosette.h"
#include <iomanip>
static std::unique_ptr<Rosette> T;
static const double K = 1e3;
API void rosette_new(int seed) { T = std::make_unique<Rosette>(unsigned(seed)); }
API int rosette_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void rosette_unpack() { if (inb.empty()) return; T = std::make_unique<Rosette>(); IO o{false, inb}; T->io(o); T->mend(); }
API void rosette_inputs(double slope, double thick, double chisel, double iron) { T->inputs(slope, thick, chisel, iron); }
API void rosette_lift() { T->lift(); }
// circle
API void rosette_pin() { T->drivePin(); }
API void rosette_wipe() { T->wipe(); }
API void rosette_choose(int wall) { T->choose(wall); }
API void rosette_flip() { T->flip(); }
API double rosette_swing(double a0, double a1, double P, int leaf) { return T->swing(a0, a1, P, leaf); }
API double rosette_quarter(int leaf, int end) { return T->quarter(leaf)[end ? 1 : 0]; }
API void rosette_widen(int wall) { T->widen(wall); }
// clear
API double rosette_clear(double r, double a0, double a1, double b, double to) { return T->clear(r, a0, a1, b / K, to / K) * K; }
API double rosette_gauge(double a, double r) { return T->gauge(a, r) * K; }
API int rosette_track(double r) { return T->track(r); }
API void rosette_refill() { T->refill(); }
// ring
API void rosette_wood(int i) { T->pickWood(i); }
API void rosette_pale(int v) { T->pale = v; }
API void rosette_tape() { T->tape(); }
API void rosette_plane(double set) { T->planeLeaf(set / K); }
API void rosette_takeout() { T->takeOut(); }
API int rosette_bend(int together) { return T->bend(together); }
API void rosette_lower() { T->lower(); }
API void rosette_raise() { T->raise(); }
API void rosette_shave(double da, double P) { T->shave(da, P); }
API double rosette_pull(double p, double a) { return T->pull(p, a); }
API double rosette_force(double P, double a) { return T->force(P, a); }
API void rosette_newring() { T->newRing(); }
API void rosette_turnring() { T->turnRing(); }
// inlay
API void rosette_rehearse() { T->rehearse(); }
API void rosette_brush(double a0, double a1) { T->brush(a0, a1); }
API void rosette_idle(double dt) { T->idle(dt); }
API void rosette_place() { T->place(); }
API void rosette_lay() { T->lay(); }
API void rosette_press(double dt) { T->press(dt); }
API int rosette_hammer(double a) { return T->hammer(a); }
API void rosette_bar() { T->bar(); }
API void rosette_pullout() { T->pullOut(); }
API void rosette_night() { T->night(); }
// flush
API void rosette_wait(double hours) { T->wait(hours); }
API int rosette_level(int tool, double x0, double y0, double x1, double y1, double set, int n, double to) { return T->level(tool, x0, y0, x1, y1, set / K, n, to / K); }      // to: -1000 is freely
API double rosette_skim(double set, int n) { return T->skim(set / K, n) * K; }
API int rosette_passes(int tool) { return T->passes(tool); }
API double rosette_finger(double a) { return T->finger(a) * K; }
API void rosette_patch() { T->patch(); }

static void two(std::ostringstream& o, const char* k, double a, double b) { o << ",\"" << k << "\":[" << a * K << "," << b * K << "]"; }
API int rosette_state() {
    const Rosette& t = *T; std::ostringstream o; const double st = t.seat(); int even = 0; for (double v : t.d) even += v >= 1.4e-3 && v <= 1.6e-3 + 1e-9;
    o << "{\"min\":" << t.shopMin << ",\"next\":[" << q(t.next(0)) << "," << q(t.next(1)) << "," << q(t.next(2)) << "," << q(t.next(3)) << "," << q(t.next(4)) << "],\"T0\":" << t.T0 * K << ",\"ro\":" << t.ro() * K << ",\"ri\":" << t.ri() * K << ",\"fresh\":" << yes(t.fresh());
    o << ",\"wall\":" << t.wall << ",\"face\":" << t.face << ",\"pinned\":" << yes(t.pinned) << ",\"shellac\":" << yes(t.shellac) << ",\"wide\":[" << t.wide[0] << "," << t.wide[1] << "]"; two(o, "lo", t.lo(t.c[0]), t.lo(t.c[1])); two(o, "hi", t.hi(t.c[0]), t.hi(t.c[1])); two(o, "mark", t.marks(0), t.marks(1)); two(o, "tear", t.hi(t.tear[0]), t.hi(t.tear[1]));
    o << ",\"dmin\":" << t.dmin() * K << ",\"dmax\":" << t.dmax() * K << ",\"seat\":" << st * K << ",\"even\":" << 100. * even / t.d.size() << ",\"dir\":" << t.lastDir << ",\"filled\":" << t.filled << ",\"open\":" << yes(t.open()) << ",\"split\":" << yes(std::fabs(t.rho) <= .005) << ",\"combs\":" << t.combs();
    o << ",\"wood\":" << t.wood << ",\"woodName\":" << q(t.woodAt(t.wood).name) << ",\"woodId\":" << q(t.woodAt(t.wood).id) << ",\"hard\":" << t.woodAt(t.wood).janka / t.J_SPRUCE << ",\"pale\":" << t.pale; two(o, "rlo", t.lo(t.rc[0]), t.lo(t.rc[1])); two(o, "rhi", t.hi(t.rc[0]), t.hi(t.rc[1])); two(o, "nick", t.hi(t.nick[0]), t.hi(t.nick[1]));
    o << ",\"leaf\":" << t.leaf * K << ",\"w\":" << t.w * K << ",\"taped\":" << yes(t.taped) << ",\"free\":" << yes(t.free) << ",\"out\":" << yes(t.out) << ",\"strips\":" << t.strips << ",\"need\":" << t.need() << ",\"snapped\":" << t.snapped << ",\"in\":" << yes(t.in) << ",\"tried\":" << yes(t.tried) << ",\"felt\":" << t.felt * K << ",\"fit\":" << t.fit() * K << ",\"broken\":" << t.broken << ",\"grams\":" << t.snaps(t.w, t.leaf, t.woodAt(t.wood).sigma) / 9.81e-3 << ",\"ready\":" << yes(t.ready());
    o << ",\"rehearsed\":" << yes(t.rehearsed) << ",\"clock\":" << t.clock << ",\"wetted\":" << 100 * t.wetted() << ",\"placed\":" << t.placed << ",\"paper\":" << yes(t.paper) << ",\"down\":" << t.down << ",\"jammed\":" << yes(t.jammed) << ",\"home\":" << yes(t.home) << ",\"force\":" << std::min(t.PUSH, t.clock > 0 ? t.force() : 0) << ",\"load\":" << t.bars * t.BAR << ",\"bars\":" << t.bars << ",\"cracked\":" << yes(t.cracked) << ",\"crackAt\":" << t.crackAt << ",\"glued\":" << yes(t.glued) << ",\"pulled\":" << t.pulled;
    o << ",\"beta\":" << 100 * (t.glued ? t.weakest() : 0) << ",\"line\":" << t.worst(&Rosette::line) * K << ",\"hours\":" << t.hours << ",\"high\":" << t.high() * K << ",\"low\":" << t.low() * K << ",\"off\":" << t.hi(t.s) * K << ",\"left\":" << t.left() * K << ",\"damp\":" << t.damp(t.hours) * K << ",\"step\":" << (t.glued ? t.worst(&Rosette::step) * K : 0) << ",\"notched\":" << yes(t.hi(t.notch) > 0 && t.worst(&Rosette::step) > .1e-3) << ",\"ringTop\":" << t.ringTop() * K << ",\"tall\":" << t.TALL * K << ",\"done\":" << yes(t.done()) << "}"; return emit(o);
}
// For drawing, mm, 72 to a row: score inner, outer; mark inner, outer; tear inner, outer; leaf score inner, outer; nick inner, outer; wet; height of the ring above the spruce; spruce lost; notch. Then the floor, 72 times 5
API int rosette_view() {
    buf.clear(); const Rosette& t = *T; auto row = [&](auto f, double u = K) { for (int k = 0; k < t.NA; ++k) buf.push_back(float(f(k) * u)); };
    for (int w : {0, 1}) row([&](int k) { return t.c[w][k]; }); for (int w : {0, 1}) row([&](int k) { return t.scar[w][k]; }); for (int w : {0, 1}) row([&](int k) { return t.tear[w][k]; }); for (int w : {0, 1}) row([&](int k) { return t.rc[w][k]; }); for (int w : {0, 1}) row([&](int k) { return t.nickAt(w, k); });
    row([&](int k) { return t.wet[k]; }, 1); row([&](int k) { return t.h[k]; }); row([&](int k) { return t.s[k]; }); row([&](int k) { return t.notch[k]; }); for (double v : t.d) buf.push_back(float(v * K)); return (int)buf.size();
}
// What the other benches may know, SI and shares, or null. The names are in docs/stations/rosette.md
API int rosette_results() {
    const Rosette& t = *T; std::ostringstream o; if (!t.done()) { o << "null"; return emit(o); } const double st = t.seat(); o << std::setprecision(4); auto row = [&](const char* n, auto f) { o << ",\"" << n << "\":["; for (int k = 0; k < t.NA; ++k) { const double v = f(k); o << (k ? "," : "") << (std::fabs(v) < 1e-9 ? 0 : v); } o << "]"; };
    o << "{\"own\":true,\"done\":true,\"wood\":" << q(t.woodAt(t.wood).id) << ",\"pale\":" << t.pale << ",\"ro\":" << t.ro() << ",\"ri\":" << t.ri() << ",\"width\":" << t.w << ",\"strips\":" << t.strips << ",\"slop\":" << t.slop << ",\"weakest\":" << t.weakest() << ",\"widest\":" << t.worst(&Rosette::line) << ",\"off\":" << t.hi(t.s) << ",\"rest\":" << t.left() << ",\"broken\":" << t.broken << ",\"cracked\":" << yes(t.cracked);
    row("left", [&](int k) { return st - t.s[k]; }); row("beta", [&](int k) { return t.beta(k, st); }); row("line", [&](int k) { return t.line(k); }); row("step", [&](int k) { return t.dry(k); }); row("s", [&](int k) { return t.s[k]; }); row("wall", [&](int k) { return t.mark(0, k) + t.tear[0][k]; }); o << "}"; return emit(o);
}
API int rosette_advice(int tool) { return advise(T->mentor(tool)); }
API int rosette_grade() { return stamp(T->grade()); }
