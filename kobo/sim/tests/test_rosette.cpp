// g++ -std=c++17 -O2 -Isim/include sim/tests/test_rosette.cpp -o /tmp/test_rosette && /tmp/test_rosette
// Cases 1 to 29 are the table of the specification, with its own numbers. The rest are whole jobs, done well, badly and half.
#include "kobo/st_rosette.h"
#include "../web/keep.h"
#include <cstdio>
#include <string>
using namespace kobo; using R = Rosette;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, e) do { ++n; const double x_ = (a), y_ = (b); if (!(std::fabs(x_ - y_) <= (e))) { ++bad; printf("FAIL line %d: %s is %.6f, not %.6f\n", __LINE__, #a, x_, y_); } } while (0)
static const double D = R::PI / 180, mm = 1e-3;

static void arc(R& t, double from, double to, double P, bool leaf = false) { const int N = std::max(1, int(std::fabs(to - from) / 4)); t.lift(); for (int i = 0; i < N; ++i) t.swing((from + (to - from) * i / N) * D, (from + (to - from) * (i + 1) / N) * D, P, leaf); }
static void lap(R& t, double P, bool leaf = false, int dir = 1) { arc(t, 0, 360. * dir, P, leaf); }
// The right way for a wall: outer from top and bottom to the sides, inner the other way. In the leaf it is the other way round
static void quarters(R& t, double P, bool leaf = false) { if ((t.wall == 1) != leaf) { arc(t, 0, 90, P, leaf); arc(t, 360, 270, P, leaf); arc(t, 180, 90, P, leaf); arc(t, 180, 270, P, leaf); } else { arc(t, 90, 0, P, leaf); arc(t, 270, 360, P, leaf); arc(t, 90, 180, P, leaf); arc(t, 270, 180, P, leaf); } }
static void circles(R& t) { t.drivePin(); t.wipe(); for (int w : {1, 0}) { t.choose(w); if (t.face != t.rightFace(w, false)) t.flip(); quarters(t, .5); quarters(t, 1); for (int i = 0; i < 5; ++i) lap(t, 1); } }
static void chisel(R& t, double b, int dir) { for (double r : {.058, .062}) { t.lift(); for (int i = 0; i < 180; ++i) t.clear(r, dir * i * 2 * D, dir * (i + 1) * 2 * D, b * mm); } }
static int good(const R& t) { return t.rho > 0 ? -1 : 1; }
static void channel(R& t) { for (int i = 0; i < 5; ++i) chisel(t, .3, good(t)); }
static void ring(R& t, int laps = 5) { for (int w : {1, 0}) { t.choose(w); if (t.face != t.rightFace(w, true)) t.flip(); quarters(t, .5, true); for (int i = 0; i < 12 && R::lo(t.rc[w]) < 2.05e-3; ++i) lap(t, 1, true); } t.tape(); for (int i = 0; i < 40 && !t.free; ++i) t.planeLeaf(.1e-3); t.planeLeaf(.1e-3); t.takeOut(); for (int i = 0; i < 4; ++i) t.bend(1); for (int i = 0; i < laps; ++i) t.shave(2 * PI, 1); t.lower(); }
static void brushAll(R& t) { t.lift(); for (int i = 0; i < 90; ++i) t.brush(i * 4 * D, (i + 1) * 4 * D); }
static void glue(R& t, bool rehearsed = true) { if (rehearsed) t.rehearse(); brushAll(t); t.place(); t.place(); t.place(); t.lay(); for (int i = 0; i < 400 && !t.home && !t.jammed; ++i) t.press(.05); for (int i = 0; i < 4; ++i) t.bar(); }
static void around(R& t, int tool, double set_, int k) { t.lift(); for (int i = 0; i < 120; ++i) { const double a = i * 3 * D, b = a + 3 * D; t.level(tool, .06 * std::sin(a), .06 * std::cos(a), .06 * std::sin(b), .06 * std::cos(b), set_ * mm, k); } }
static R made(int seed = 7) { R t(seed); circles(t); channel(t); ring(t); glue(t); t.night(); return t; }
static void same(const R& a, const R& b) { std::vector<double> u, v; IO x{true, u}, y{true, v}; const_cast<R&>(a).io(x); const_cast<R&>(b).io(y); CHECK(u.size() == v.size()); double m = 0; for (size_t i = 0; i < u.size() && i < v.size(); ++i) m = std::max(m, std::fabs(u[i] - v[i])); NEAR(m, 0, 1e-12); }
static bool says(const std::vector<Advice>& v, const char* s) { for (auto& a : v) if ((a.what + " " + a.why + " " + a.fix).find(s) != std::string::npos) return true; return false; }

int main() {
    // ---------- the specification's table ----------
    NEAR(R::bite(0, 1, 1, 2270) / mm, .400, .001); NEAR(R::bite(1 * mm, 1, 1, 2270) / mm, .267, .001); NEAR(R::bite(0, 1, 1, 4490) / mm, .284, .001);                                                                                      // 1 to 3
    { double c = R::bite(0, .5, 1, 2270); int k = 1; while (c < 1.8 * mm) { c += R::bite(c, 1, 1, 2270); ++k; } CHECK(k == 7); NEAR(c / mm, 1.862, .005); }                                                                              // 4
    CHECK(!R::against(1, 60 * D, 1) && R::against(1, 60 * D, -1)); CHECK(R::against(0, 60 * D, 1) && !R::against(0, 60 * D, -1)); CHECK(!R::against(1, 240 * D, 1) && !R::against(1, 120 * D, -1));                                      // 5 to 7
    CHECK(R::against(1, 60 * D, 1, true) && !R::against(1, 60 * D, -1, true) && !R::against(0, 60 * D, 1, true));                                                                                                                       // in the leaf both rules turn round
    NEAR(R::drift(87.5 * D, 1, 0, 1) / mm, .299, .002); NEAR(R::drift(87.5 * D, 2, 0, 1) / mm, 1.198, .002); NEAR(R::drift(87.5 * D, 1, .5 * mm, 1), 0, 1e-9);                                                                           // 8, 9
    NEAR(R::chip(.8 * mm, 2.5 * D, false) / mm, .479, .002); NEAR(R::chip(.8 * mm, 87.5 * D, false) / mm, .001, .002); NEAR(R::chip(.8 * mm, 2.5 * D, true) / mm, .2395, .002);                                                           // 10
    NEAR(R::wedge(1.8 * mm) / mm, .482, .002); NEAR(R::wedge(1.0 * mm) / mm, .268, .002); NEAR(R::wear(1, 14, false) / mm, .140, .001); NEAR(R::wear(1, 14, true) / mm, .014, .001);                                                       // 11, 12
    NEAR(R::dive(.020, .4 * mm, 87.5 * D, .045, 1) / mm, .900, .002); NEAR(R::dive(.020, .4 * mm, 87.5 * D, .045, -1), 0, 1e-12); NEAR(R::dive(.020, .4 * mm, 87.5 * D, .002, 1) / mm, .040, .001); NEAR(R::dive(.020, .1 * mm, 87.5 * D, .045, 1), 0, 1e-12);   // 13, 14
    NEAR(R::tearOf(1.5 * mm, 1.0 * mm, 2.5 * D) / mm, 1.597, .005); NEAR(R::tearOf(1.5 * mm, 1.0 * mm, 87.5 * D) / mm, .003, .005); NEAR(R::tearOf(1.5 * mm, 1.8 * mm, 2.5 * D), 0, 1e-9);                                                // 15, 16
    NEAR(R::play(7.80 * mm, 4) / mm, .168, .001); NEAR(R::play(8.05 * mm, 4) / mm, -.082, .001); NEAR(R::snaps(7.8 * mm, 2 * mm, 4.8e6), .416, .002); NEAR(R::swell(60) / mm, .126, .001); NEAR(R::swell(120) / mm, .173, .001);           // 17 to 19
    NEAR(R::jamsAt(.05 * mm), 33.4, 1); NEAR(R::jamsAt(.10 * mm), 67.8, 1); NEAR(R::jamsAt(.15 * mm), 157, 1); CHECK(R::jamsAt(.20 * mm) > 1e8); NEAR(R::jamsAt(0), 11.5, 1);                                                             // 20
    { R t; t.strips = 4; for (auto [C, L] : {std::pair{.168, .034}, {.30, .100}, {.50, .200}}) { t.w = (7.968 - C) * mm; NEAR(t.line(10) / mm, L, .001); } }                                                                              // 21
    { double h = .5 * mm, s = 0; R::plane(h, s, .05 * mm); NEAR(h / mm, .45, 1e-6); NEAR(s, 0, 1e-12); h = .02 * mm; R::plane(h, s, .05 * mm); NEAR(h, 0, 1e-12); NEAR(s / mm, .03, 1e-6); h = -.03 * mm; s = 0; R::plane(h, s, .02 * mm); NEAR(h / mm, -.01, 1e-6); NEAR(s / mm, .02, 1e-6); }   // 22, and a ring in a dish
    { double h = .05 * mm, s = 0; for (int i = 0; i < 20; ++i) R::rub(R::SCRAPER, h, s, 4490); NEAR(h / mm, .0166, .001); NEAR(s / mm, .111, .002); }                                                                                     // 23
    { double h = .05 * mm, s = 0; for (int i = 0; i < 20; ++i) R::rub(R::BLOCK, h, s, 4490); NEAR(h / mm, .0053, .001); NEAR(s / mm, .010, .001); }                                                                                       // 24
    { double h = .05 * mm, s = 0; for (int i = 0; i < 60; ++i) R::rub(R::PAD, h, s, 10440); NEAR(h / mm, .099, .002); NEAR(s / mm, .188, .002); }                                                                                         // 25
    NEAR(R::damp(3) / mm, .066, .001); NEAR(R::damp(24) / mm, .018, .001); NEAR(R::damp(72) / mm, .001, .001);                                                                                                                             // 26
    NEAR(R::effective(3, 1.4, 1), 3, .002); NEAR(R::effective(3, 1.4, .5), 2.496, .002); NEAR(R::effective(3, 1.4, 0), 1.6, .002); NEAR(R::stress(3, 1.4, 1), 1, .002); NEAR(R::stress(3, 1.4, .5), 1.304, .002); NEAR(R::stress(3, 1.4, 0), 1.875, .002);   // 27, 28
    CHECK(R::strain(1) < .0075 && R::strain(2) > .0091); for (int s = 0; s < 400; ++s) { CHECK(R::strain(1, .0545) < R::breaksAt(s, 0)); CHECK(R::strain(2) > R::breaksAt(s, 0)); }                                                         // one strip never breaks, two together always do

    // ---------- a good job from end to end ----------
    { R t(7); CHECK(t.fresh() && t.grade().level == 0 && std::string(t.next(0)) == "pin"); circles(t); NEAR(R::lo(t.c[0]) / mm, 1.862, .06); NEAR(R::lo(t.c[1]) / mm, 1.862, .06); CHECK(t.marks(0) < .03 * mm && t.marks(1) < .03 * mm); CHECK(std::string(t.next(0)) == "ok"); CHECK(says(t.mentor(0), "Two true circles"));
      channel(t); NEAR(t.dmin() / mm, 1.5, .001); NEAR(t.dmax() / mm, 1.5, .001); CHECK(R::hi(t.tear[0]) == 0 && R::hi(t.tear[1]) == 0); CHECK(std::string(t.next(1)) == "ok");
      ring(t); NEAR(t.w / mm, 7.80, .001); NEAR(t.fit() / mm, .168, .001); CHECK(t.leaf > 1.85 * mm && t.leaf < 2.35 * mm); CHECK(std::string(t.next(2)) == "ok"); CHECK(says(t.mentor(2), "drops home"));
      glue(t); CHECK(t.home && !t.jammed); CHECK(t.clock > 85 && t.clock < 140); CHECK(std::string(t.next(3)) == "night"); t.night(); CHECK(t.glued && t.hours == 24); CHECK(t.weakest() > .99); NEAR(t.line(20) / mm, .04, .012); NEAR(t.high() / mm, .88, .001);
      for (int i = 0; i < 20 && t.high() > .08 * mm; ++i) around(t, R::PLANE, .05, 1); CHECK(R::hi(t.s) == 0); CHECK(std::string(t.next(4)) == "wait"); t.wait(72); around(t, R::PLANE, .03, 1); around(t, R::PLANE, .03, 1); around(t, R::BLOCK, 0, 10); CHECK(t.worst(&R::step) <= .02 * mm); CHECK(R::hi(t.s) <= .15 * mm); CHECK(t.left() > 1.35 * mm); CHECK(t.done()); CHECK(std::string(t.next(4)) == "ok");
      const auto g = t.grade(); CHECK(g.level == 3 && g.checks.size() == 6); CHECK(t.shopMin > 60 && t.shopMin < 200); CHECK(t.finger(1) == 0); }
    // ---------- the circles ----------
    { R t(3); t.drivePin(); t.wipe(); lap(t, 1); CHECK(t.marks(1) > .25 * mm && t.marks(1) < .31 * mm && t.cause == 1); CHECK(t.grade().level == 0); CHECK(says(t.mentor(0), "stronger than your hand")); const double m = t.marks(1); t.widen(1); CHECK(t.marks(1) < .02 * mm && t.need() == 5 && m > 0); NEAR(t.ro() / mm, 65.508, .001); CHECK(R::hi(t.c[1]) == 0); t.widen(1); CHECK(t.need() == 5); }
    { R t(3); t.drivePin(); arc(t, 90, 88, 1); const double tug = t.swing(88 * D, 87 * D, 1); CHECK(tug > .9 && t.marks(1) < .01 * mm); arc(t, 100, 80, 1); CHECK(t.marks(1) > .2 * mm); }             // the tug comes first, the mark after 5 degrees
    { R t(3); t.drivePin(); quarters(t, 1.8); CHECK(t.cause == 2 && t.marks(1) > .3 * mm); R u(3); u.drivePin(); u.wipe(); quarters(u, 1.8); CHECK(u.marks(1) < .6 * t.marks(1)); }
    { R t(3); t.drivePin(); t.flip(); quarters(t, .5); for (int i = 0; i < 6; ++i) lap(t, 1); CHECK(t.cause == 3 && t.marks(1) > .45 * mm); }
    { R t(3); for (int i = 0; i < 14; ++i) lap(t, .4); CHECK(t.slop > .05 * mm); R u(3); u.drivePin(); for (int i = 0; i < 14; ++i) lap(u, .4); CHECK(u.slop < .01 * mm); }
    { R t(3); t.swing(0, 0, 1); t.swing(1, 1, 1); CHECK(t.shopMin == 0); for (int i = 0; i < 50; ++i) { t.swing(2.4 * D, 2.6 * D, 1); t.swing(2.6 * D, 2.4 * D, 1); } CHECK(t.c[1][0] <= .4001 * mm); }        // a hand that trembles on one spot does not saw
    { R t(3); for (int i = 0; i < 60; ++i) lap(t, 2); CHECK(R::hi(t.c[1]) <= t.T0 + 1e-12); CHECK(says(t.mentor(0), "half way through")); }
    for (bool leaf : {false, true}) for (int w : {0, 1}) { R t(3); t.drivePin(); t.wall = w; t.face = R::rightFace(w, leaf); for (int i = 0; i < 8; ++i) { const auto q = t.quarter(leaf); arc(t, q[0] / D, q[1] / D, 1, leaf); } CHECK(R::lo(leaf ? t.rc[w] : t.c[w]) > .5 * mm); CHECK(R::hi(leaf ? t.nick[w] : t.scar[w]) < 1e-9); }      // the quarters that are shown leave no mark
    // ---------- the channel ----------
    { R t(7); circles(t); for (int i = 0; i < 4; ++i) chisel(t, .4, -good(t)); CHECK(t.dmax() > 1.75 * mm); CHECK(says(t.mentor(1), "other way") || says(t.mentor(1), "Too deep")); }
    { R t(7); for (int i = 0; i < 4; ++i) chisel(t, .3, good(t)); CHECK(R::hi(t.tear[1]) > 2 * mm); CHECK(says(t.mentor(1), "tore")); t.refill(); CHECK(t.dmax() == 0 && R::hi(t.tear[1]) > 2 * mm); }
    { R t(7); circles(t); for (int i = 0; i < 12; ++i) chisel(t, .3, good(t)); CHECK(std::string(t.next(1)) == "deep"); CHECK(says(t.mentor(1), "less than a millimetre")); }
    { R t(8); t.lift(); t.clear(.060, 0, .1, .3 * mm); CHECK(t.dmax() <= .3001 * mm); NEAR(t.gauge(.0436, .060) / mm, .3, .001); CHECK(t.seat() == 0); CHECK(t.floorAt(0) > 0); }
    { R t(7); t.inputs(.002, .0045, 1, 1); CHECK(t.rho == .002); circles(t); for (int i = 0; i < 5; ++i) chisel(t, .3, 1); CHECK(t.dmax() < 1.62 * mm); t.inputs(.05, .003, .6, 1); CHECK(t.rho == .002 && t.chisel == .6); }      // split wood forgives the wrong way round. What is begun keeps its wood
    { R t(8); t.lift(); t.clear(.062, 0, .5, .3 * mm); for (double r_ : {.062, .058}) { t.lift(); for (int i = 0; i < 180; ++i) t.clear(r_, i * 2 * D, (i + 1) * 2 * D, .3 * mm, .3 * mm); } NEAR(t.dmin() / mm, .3, 1e-9); NEAR(t.dmax() / mm, .3, 1e-9); }                                     // one even layer, whatever was tried before
    // ---------- the ring ----------
    { R t(7); circles(t); channel(t); t.wall = 1; t.face = -1; lap(t, 1, true); CHECK(R::hi(t.nick[1]) > .2 * mm); CHECK(says(t.mentor(2), "turns round")); }
    { R t(7); circles(t); channel(t); ring(t, 0); CHECK(t.fit() < 0 && says(t.mentor(2), "will not go in")); CHECK(t.force(.2, 0) < 1 && !t.broken); t.force(.8, 0); CHECK(t.broken == 2 && std::string(t.next(2)) == "broken"); t.turnRing(); CHECK(t.broken == 1); t.newRing(); CHECK(!t.broken && t.leaf == R::LEAF && t.rings == 1); }
    { R t(7); circles(t); channel(t); ring(t); t.raise(); CHECK(t.pull(.3, PI) < 1 && !t.broken); CHECK(t.pull(.9, PI) >= 1 && t.broken == 1); }
    { R t(7); circles(t); channel(t); CHECK(!t.bend(2) && t.snapped == 1 && t.strips == 0); CHECK(t.bend(1) && t.strips == 1); for (int i = 0; i < 9; ++i) t.bend(1); CHECK(t.strips == t.need() + 1); R u(7); CHECK(!u.bend(1) && !u.snapped); }     // no strips into a channel that is not there
    { R t(7); t.planeLeaf(.1 * mm); CHECK(t.leaf == R::LEAF); t.tape(); for (int i = 0; i < 80; ++i) t.planeLeaf(.15 * mm); CHECK(t.leaf >= .4 * mm - 1e-12 && !t.free); t.takeOut(); CHECK(!t.out); }                                                  // a leaf that was never cut gives no ring
    { R t(7); t.wood = 3; t.wall = 1; t.face = -1; int k = 0; while (R::lo(t.rc[1]) < 2.05 * mm && k < 40) { lap(t, 1, true); ++k; } CHECK(k >= 5 && k <= 6); }                                                                                        // rosewood: 16 to 17 laps, three to a swing
    // ---------- the glue ----------
    { R t(7); circles(t); channel(t); ring(t, 2); glue(t, false); CHECK(t.jammed && !t.home && t.down < 1); CHECK(says(t.mentor(3), "Do not hit it")); R u = t; CHECK(u.hammer(3) && u.cracked); u.night(); CHECK(u.weakest() == 0 && u.grade().level < 2); t.pullOut(); CHECK(!t.jammed && !t.clock && R::hi(t.wet) == 0); t.raise(); for (int i = 0; i < 4; ++i) t.shave(2 * PI, 1); glue(t); CHECK(t.home); t.night(); CHECK(t.weakest() > .99); }
    { R t(7); circles(t); channel(t); ring(t, 2); glue(t, false); t.night(); CHECK(t.glued && t.jammed && t.weakest() == 0 && t.high() > .9 * mm); CHECK(says(t.mentor(3), "dried half way")); t.refill(); CHECK(!t.glued && t.dmax() == 0 && !t.strips && t.leaf == R::LEAF); }
    { R t(7); circles(t); channel(t); ring(t); t.rehearse(); t.lift(); for (int i = 0; i < 45; ++i) t.brush(i * 4 * D, (i + 1) * 4 * D); t.place(); t.place(); t.place(); while (!t.home && !t.jammed) t.press(.05); for (int i = 0; i < 4; ++i) t.bar(); t.night(); CHECK(t.weakest() == 0 && t.stuck); CHECK(says(t.mentor(3), "missed a place") && says(t.mentor(3), "glued on")); }
    { R t(7); circles(t); channel(t); ring(t); t.rehearse(); brushAll(t); const double c0 = t.clock; for (int i = 0; i < 9000; ++i) t.idle(.05); NEAR(t.clock - c0, 40, .051); }                                                                        // a player who walks away loses 40 seconds, not the ring
    { R t(7); t.press(1); t.place(); t.lay(); t.bar(); t.night(); t.hammer(0); t.brush(0, 1); CHECK(!t.placed && !t.clock && !t.glued && !t.bars); R u(7); circles(u); channel(u); ring(u); glue(u); u.bars = 1; u.night(); CHECK(u.weakest() < .3 && says(u.mentor(3), "too little weight")); }     // nothing out of order does anything
    { for (double C : {.02, .06, .10, .12, .15, .17, .25}) { R t(7); circles(t); channel(t); ring(t, 0); t.raise(); t.w = 7.968 * mm - C * mm; glue(t); const double ready = 20 + 4 * 15; if (R::jamsAt(C * mm) < ready) CHECK(t.jammed); if (R::jamsAt(C * mm) > ready + 60) CHECK(t.home); } }
    // ---------- level ----------
    { R t = made(); for (int i = 0; i < 25 && t.high() > .001 * mm; ++i) around(t, R::PLANE, .05, 1); CHECK(says(t.mentor(4), "flush today")); t.wait(72); NEAR(t.low() / mm, -.017, .002); CHECK(t.done()); around(t, R::PLANE, .02, 1); around(t, R::PLANE, .02, 1); CHECK(t.worst(&R::step) < .01 * mm); }
    { R t = made(); for (int i = 0; i < 20 && t.high() > .05 * mm; ++i) around(t, R::PLANE, .05, 1); t.wait(72); for (int i = 0; i < 12; ++i) around(t, R::SCRAPER, 0, 4); CHECK(R::hi(t.s) > .15 * mm); CHECK(says(t.mentor(4), "digging spruce")); CHECK(t.grade().level <= 2); }
    { R t = made(); t.lift(); CHECK(t.level(R::PLANE, .045, 0, .075, 0, .15 * mm, 1)); CHECK(R::hi(t.notch) > 0 && says(t.mentor(4), "broke below")); R u = made(); u.lift(); CHECK(!u.level(R::PLANE, .045, 0, .075, 0, .08 * mm, 1)); for (int i = 0; i < 20 && t.high() > .05 * mm; ++i) around(t, R::PLANE, .05, 1); CHECK(std::string(t.next(4)) == "patch"); t.patch(); CHECK(!R::hi(t.notch)); }
    { R t = made(); CHECK(!t.level(R::PLANE, .2, .2, .21, .2, .05 * mm, 1)); CHECK(!t.level(R::PLANE, 0, 0, 0, 0, .05 * mm, 1)); NEAR(t.high() / mm, .88, .001); for (int i = 0; i < 40; ++i) around(t, R::PLANE, .15, 1); CHECK(t.left() < 0 && !t.done() && says(t.mentor(4), "breaking up")); }
    { R t(7); around(t, R::PLANE, .05, 1); t.wait(72); CHECK(!t.hours && !t.done() && R::hi(t.s) == 0); CHECK(std::string(t.next(4)) == "need"); }
    // ---------- a fresh bench, saving, undo, and a save that was cut off ----------
    { R t(9); for (int i = 0; i < 5; ++i) { CHECK(t.next(i)[0]); CHECK(t.mentor(i).empty()); } CHECK(!t.done()); CHECK(t.weakest() == 0); CHECK(std::isfinite(t.line(0)) && std::isfinite(t.ringTop())); }
    { R t = made(11); around(t, R::PLANE, .05, 3); std::vector<double> v; IO o{true, v}; t.io(o); R u; IO i{false, v}; u.io(i); u.mend(); same(t, u); CHECK(u.seed == 11);
      for (size_t cut = 0; cut <= v.size(); cut += 17) { std::vector<double> p(v.begin(), v.begin() + cut); R q; IO j{false, p}; q.io(j); q.mend(); for (int k = 0; k < 5; ++k) { q.next(k); q.mentor(k); } q.grade(); q.swing(0, 1, 1); q.clear(.06, 0, 1, .3 * mm); q.level(0, .06, 0, .05, .03, .05 * mm, 1); if (!std::isfinite(q.shopMin) || !std::isfinite(q.high()) || q.T0 < 1e-3 || q.leaf <= 0 || q.w <= 0) { CHECK(!"a save that was cut off"); break; } } }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
