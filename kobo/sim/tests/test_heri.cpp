// g++ -std=c++17 -O2 -Isim/include sim/tests/test_heri.cpp -o /tmp/test_heri && /tmp/test_heri
// The numbers T1 to T27 are the rows of the test table in the specification, section 5.
#include "kobo/st_heri.h"
#include "../web/keep.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, t) do { ++n; const double q_ = (a), w_ = (b); if (!(std::fabs(q_ - w_) <= (t))) { ++bad; printf("FAIL line %d: %s is %.4f, wanted %.4f\n", __LINE__, #a, q_, w_); } } while (0)
using A = Heri::A; using Ties = std::vector<Heri::Tie>;

static Ties every(double mm, double pull) { Ties t; for (double s = mm / 2; s < 753.3; s += mm) t.push_back({int(std::lround(s / (753.3 / 120))), 0, pull, 0}); return t; }
static A waist(double e) { A a(Heri::H, 0); for (int i = 0; i < Heri::H; ++i) { const double s = i * 753.3 / 120; if (s >= 270 && s <= 360) a[i] = e; } return a; }   // positive: straighter than the wall asks for, so that it bridges the hollow
static double most(const A& a) { return *std::max_element(a.begin(), a.end()); }
static std::vector<double> keepOf(Heri& h) { std::vector<double> v; IO o{true, v}; h.io(o); return v; }
static bool sane(const Heri& h) { for (int f = 0; f < 2; ++f) for (auto* a : {&h.over[f], &h.split[f], &h.d[f], &h.gap[f], &h.bond[f], &h.pTop[f], &h.lossTop[f], &h.kSide[f]}) { if (a->size() != size_t(Heri::H)) return false; for (double v : *a) if (!std::isfinite(v)) return false; } return std::isfinite(h.shopMin) && std::isfinite(h.fit().drop) && !h.grade().checks.empty() && h.tb > 1.9 && h.dSet > 1 && h.floor_.size() == size_t(Heri::CELLS); }
// One half trimmed the right way: thick chips first, then the flat back on the side
static void trim(Heri& h, int f, double first = 1.2) { for (auto r : Heri::RUN) { for (int k = 0; k < 3; ++k) { double lo = 9; for (int i = std::min(r.from, r.to) + 1; i < std::max(r.from, r.to); ++i) lo = std::min(lo, h.over[f][i]); const double b = std::min(first, lo - .25); if (b < .1) break; h.begin(0, f, r.from, b, 0, 1); h.to(r.to); } for (int k = 0; k < 6; ++k) { h.begin(0, f, r.from, .3, 0, 1); h.to(r.to); } } }
static void sweep(Heri& h, int kind, int f, double a, double b, int n) { if (kind == 1 || kind == 2 || kind > 4) { static int way = 0; way = !way; h.begin(kind, f, way ? 0 : 120, a, b, n); h.to(way ? 120 : 0); return; } for (auto r : Heri::RUN) { h.begin(kind, f, r.from, a, b, n); h.to(r.to); } }
static void ledges(Heri& h) { h.measured = true; h.dSet = std::round((h.tb - .07) * 100) / 100; for (int f = 0; f < 2; ++f) { if (!f) { sweep(h, 1, 0, 8, 0, 5); for (int k = 0; k < 7; ++k) sweep(h, 3, 0, .2, 0, 1); } for (int q = 0; q < 6; ++q) { sweep(h, 2, f, 8, 0, 4); for (int k = 0; k < 2; ++k) sweep(h, 4, f, .2, 0, 1); } } }
static void bindUp(Heri& h) { h.helper(3, 0); h.help = 0; for (int f = 0; f < 2; ++f) { h.spread(f); for (int i = 0; i < Heri::H; i += 6) h.tape(f, i, 1); h.close(f); h.wait(8); } h.wait(24); }

int main() {
    // ---------- trimming ----------
    CHECK(!Heri::uphill(89, 1) && Heri::uphill(89, -1));                    // T1
    CHECK(!Heri::uphill(58, -1) && Heri::uphill(58, 1));                    // T2
    const double C0 = Heri::splitC(2270), C1 = Heri::splitC(10440), a89 = Heri::alpha(89); NEAR(a89, 32, 1.5); NEAR(Heri::alpha(25), 24, 1.5); NEAR(Heri::alpha(80), 1, 1); NEAR(Heri::alpha(0), 90, .5); NEAR(Heri::alpha(120), 90, .5);
    { auto q = Heri::bite(2, 1, true, a89, C0); NEAR(q.after, 1, 1e-9); NEAR(q.split, 4.36, .1); CHECK(q.risk > 1); }     // T3
    { auto q = Heri::bite(2, 1, false, a89, C0); NEAR(q.after, 1, 1e-9); CHECK(q.split == 0 && q.risk == 0); }           // T4
    NEAR(Heri::bite(2, 1, true, a89, C1).split, 1.68, .1);                  // T5
    NEAR(Heri::bite(.2, 1, false, a89, C0).after, -.24, .01);               // T6
    { auto q = Heri::bite(.2, .3, false, a89, C0); NEAR(q.after, 0, .001); CHECK(q.split == 0); }                          // T7
    { auto q = Heri::bite(0, .3, true, a89, C0); CHECK(q.after == 0 && q.split == 0); q = Heri::bite(-.2, .3, true, a89, C0); CHECK(q.after == -.2); }   // a flat back on a finished side takes nothing, either way
    for (auto r : Heri::RUN) { const int s = r.to > r.from ? 1 : -1; for (int i = r.from + s; i != r.to; i += s) CHECK(!Heri::uphill(i, s) || Heri::slant(Heri::alpha(i)) < .1); }   // the four runs on the arrows are safe all the way
    { Heri h(3); for (int f = 0; f < 2; ++f) { double lo = 9, hi = 0; for (double v : h.over[f]) lo = std::min(lo, v), hi = std::max(hi, v); CHECK(lo > 3 && hi < 5); } trim(h, 0); CHECK(h.lipDone(0)); CHECK(h.worstSplit(0) == 0); CHECK(most(h.over[0]) < .05); double dent = 0; for (double v : h.over[0]) dent = std::min(dent, v); CHECK(dent > -.1); CHECK(h.nextRun(0) == -1 && h.nextRun(1) >= 0); CHECK(h.shopMin > 5 && h.shopMin < 60); }
    { Heri h(3); h.begin(0, 0, 80, 1, 0, 1); auto r = h.to(100); CHECK(r.risk == 0 || r.split < .1); Heri g(3); g.begin(0, 0, 49, 1.5, 0, 1); double risk = 0, first = 0; for (int i = 50; i <= 70; ++i) { auto q = g.to(i); if (!first && q.split > 3.1) first = i; if (!first) risk = std::max(risk, std::max(q.risk, q.ahead)); } CHECK(risk > .5); CHECK(g.worstSplit(0) > 0); CHECK(g.mentor(0)[0].severity == 2); g.mendSplit(0); const double m = g.worstSplit(0); CHECK(m > 0 && m < 3); CHECK(g.mentor(0).empty() || g.mentor(0)[0].severity < 2); }
    // ---------- the end graft ----------
    { auto f = Heri::fitOf(20.35, 14, 20, 14); NEAR(f.drop, 0, .01); NEAR(f.gapTop, .35, .01); NEAR(f.gapBack, 0, .01); f = Heri::fitOf(20.35, 14, 20, 13.65); NEAR(f.drop, 5.80, .05); NEAR(f.gapTop, 0, .001); NEAR(f.gapBack, 0, .001); }   // T8, T9
    NEAR(Heri::fitOf(20, 14, 19.9, 13.9).drop, 1.66, .02);                  // T10
    NEAR(Heri::sinkAfter(1), .053, .001); NEAR(Heri::sinkAfter(24), .003, .001);   // T25
    { Heri h(5); CHECK(!h.glueWedge()); CHECK(h.fit().drop < 0 || h.floorHigh() > 2); for (int k = 0; k < 2; ++k) for (int q = 0; q < 5; ++q) h.saw(k, .1, -.1, 1); CHECK(h.sawn[0] > 2.1 && h.sawn[1] > 2.1); for (int q = 0; q < 9; ++q) for (double u : {.25, .75}) h.chop(u, 0, 1, .3); CHECK(h.floorHigh() <= .1); CHECK(h.chipOff == 0); h.push(); for (int q = 0; q < 60 && std::max(h.fit().gapTop, h.fit().gapBack) > .05; ++q) { h.pullOut(); h.fit().gapTop < h.fit().gapBack ? h.planeWedge(0, .3, 1) : h.planeWedge(.7, 1, 1); h.push(); } for (int q = 0; q < 60 && h.fit().drop < 0; ++q) h.planeWedge(0, 1, 1); h.push(); CHECK(std::max(h.fit().gapTop, h.fit().gapBack) <= .1); const double drop = h.fit().drop; CHECK(drop > -6.5 && drop < 11); CHECK(h.glueWedge()); CHECK(!h.glueWedge()); h.level(9); CHECK(h.graftDone()); CHECK(h.sunk > .04); CHECK(!h.mentor(1).empty()); h.redoGraft(); CHECK(!h.graftDone() && h.wedges == 2); NEAR(h.slot(0), 22, 1.3); }
    { Heri h(5); for (int q = 0; q < 2; ++q) h.saw(0, 0, 0, 1); h.chop(.2, 0, 1, 2); CHECK(h.chipOff > .2); }         // a chip deeper than the saw cut breaks out
    // ---------- the ledges ----------
    NEAR(Heri::knifeStep(8, 2270), .240, .002); NEAR(Heri::knifeStep(8, 10440), .082, .002);                             // T11
    NEAR(Heri::wanderStep(8, a89), .023, .005); NEAR(Heri::wanderStep(25, a89), .223, .008);                              // T12. The specification rounds the angle
    { Heri h; h.over[0].assign(Heri::H, 0); h.d[0][89] = 1; h.kSide[0][89] = 1.5; auto c = h.pareSide(0, 89, .4); NEAR(h.d[0][89], 1.4, 1e-9); CHECK(c.tear == 0); }   // T13
    { Heri h; h.over[0].assign(Heri::H, 0); h.d[0][89] = 1; h.kSide[0][89] = 1.2; auto c = h.pareSide(0, 89, .8); NEAR(h.d[0][89], 1.8, 1e-9); NEAR(c.tear, .90, .01); }   // T14
    { Heri h; h.shelf[89] = .6; h.kTop[89] = .9; NEAR(h.pareShelf(89, -1, .6).tear, 1.76, .03); Heri g; g.shelf[89] = .6; g.kTop[89] = .9; NEAR(g.pareShelf(89, 1, .6).tear, .15, .001); }   // T15
    { Heri h(8); trim(h, 0); trim(h, 1); ledges(h); CHECK(h.ledgeDone(0) && h.ledgeDone(1)); CHECK(h.worstTear(0) == 0 && h.worstTear(1) == 0); for (int f = 0; f < 2; ++f) { const double hi = most(h.d[f]); CHECK(hi < h.tb && hi > h.tb - .12); CHECK(most(h.wander[f]) < .05); CHECK(most(h.chip[f]) == 0); } CHECK(most(h.shelf) < 1.7 && most(h.shelf) > 1.1); CHECK(h.mentor(2).empty()); }
    { Heri h(8); h.measured = true; h.tb = 2.03; h.dSet = 2.5; h.over[1].assign(Heri::H, 0); h.kSide[1].assign(Heri::H, 3); h.d[1].assign(Heri::H, 2.5); CHECK(!h.mentor(2).empty()); h.veneer(1); NEAR(most(h.d[1]), 2.0, 1e-9); CHECK(h.veneers == 1); h.veneer(1); CHECK(h.veneers == 1); }
    // ---------- the strip on the iron ----------
    { Strip s(Heri::maple(), Heri::STRIP_T, Heri::STRIP_B); s.mould(12); CHECK(s.cracked()); }                            // T22
    { Heri h(2); h.onIron(); CHECK(!h.dryFit()); CHECK(h.bent == 3); CHECK(!h.mentor(3).empty() && h.mentor(3)[0].severity == 2); h.newPack(); CHECK(h.bent == 0 && h.packs == 2); }   // cold wood breaks, and a new pack starts again
    // ---------- the strip in the ledge ----------
    const auto T40 = every(40, 10), C40 = every(40, 30), T25 = every(25, 10), T80 = every(80, 10); CHECK(T40.size() == 19);
    CHECK(most(Heri::beam(waist(0), T40)) < .01);                            // T16
    NEAR(most(Heri::beam(waist(3), T40)), .094, .094 * .15);                 // T17
    NEAR(most(Heri::beam(waist(6.6), T40)), .271, .271 * .15); NEAR(most(Heri::beam(waist(6.6), C40)), .193, .193 * .15); NEAR(most(Heri::beam(waist(6.6), T25)), .145, .145 * .15);   // T18
    { A b(Heri::H, 0); b[50] = .3e-3; NEAR(most(Heri::beam(waist(0), T40, b)), .243, .243 * .20); }                       // T19
    CHECK(most(Heri::beam(waist(6.6), T80)) > 2 * most(Heri::beam(waist(6.6), T40))); CHECK(most(Heri::beam(waist(6.6), {})) > .5); CHECK(most(Heri::beam(waist(-3), T40)) < .3);
    NEAR(Heri::bondOf(.27, 3), .657, .005); NEAR(Heri::bondOf(0, 8), .571, .005); CHECK(Heri::bondOf(.5, 1) == 0);         // T20
    { auto a = Heri::cordAngle(50, 190), b = Heri::cordAngle(89, 151); NEAR(std::max(a.first, a.second), 5, 1); NEAR(std::max(b.first, b.second), 32, 1); }   // T21
    { Heri h; int holds = 0; for (int i = 0; i < 240; ++i) { const int k = h.partner(i); auto q = Heri::cordAngle(i, k); holds += std::max(q.first, q.second) <= Heri::GRIP; } CHECK(holds == 240); }
    { Heri h(8); trim(h, 0); trim(h, 1); ledges(h); bindUp(h); CHECK(h.bound()); CHECK(h.held(0) > .95 && h.held(1) > .95); NEAR(h.worstGap(0), .05, .05); CHECK(h.clock[0] < 5); NEAR(h.pTop[0][30], .35, 1e-9); CHECK(h.pSide[0][30] > .03 && h.pSide[0][30] < .15); CHECK(!h.tape(0, 5, 1) && !h.cord(0, 50, 190) && !h.takeOff(0)); }
    { Heri h(8); h.helper(2, 0); h.helper(2, 1); h.helper(3, 0); h.spread(0); CHECK(h.clock[0] > 0); for (int i = 3; i < 121; i += 6) h.tape(0, i, 1); CHECK(h.takeOff(0)); CHECK(h.clock[0] < 0 && h.tie[0].empty()); CHECK(!h.cord(0, 89, 151)); CHECK(h.cord(0, 50, 190)); CHECK(h.lines[0].size() == 1); }
    { Heri h(8); h.helper(2, 0); h.helper(3, 0); h.spread(0); h.clock[0] = 5; for (int k = 0; k < 60; ++k) h.tape(0, 3 + 2 * k, .2); CHECK(h.clock[0] > 7); CHECK(h.close(0)); CHECK(h.held(0) < .9); bool told = false; for (auto& a : h.mentor(3)) told |= a.what.find("of the glue") != std::string::npos; CHECK(told); }   // too slow: the glue has skinned over
    { Heri h(8); h.helper(2, 0); h.helper(3, 0); h.err = waist(9); h.spread(0); for (int i = 3; i < 121; i += 12) h.tape(0, i, 1); CHECK(h.close(0)); CHECK(h.worstGap(0) > .2); const double g = h.worstGap(0); h.fill(0); NEAR(h.worstGap(0), g / 2, 1e-6); }
    // ---------- scraping ----------
    { double p = .35, l = 0; for (int k = 0; k < 18; ++k) Heri::shave(p, l, 1, 0, Heri::soft(2270)); NEAR(p, 0, 1e-9); NEAR(l, .003, .005); for (int k = 0; k < 25; ++k) Heri::shave(p, l, 1, 0, Heri::soft(2270)); NEAR(l, .150, .005); }   // T23
    { double p = .35, l = 0; for (int k = 0; k < 5; ++k) Heri::shave(p, l, 1, .6, Heri::soft(2270)); NEAR(p, .25, .005); NEAR(l, .142, .005); }   // T24
    NEAR(Heri::rimHold(2.0), 1, .002); NEAR(Heri::rimHold(2.5), .918, .002); NEAR(Heri::rimHold(3.2), .803, .002); CHECK(Heri::rimHold(0) == 1);   // T26
    { Heri h; h.boundH[0] = h.boundH[1] = 24; h.pTop[0][0] = .1; NEAR(h.atSaddle(), .359, .002); CHECK(Heri().atSaddle() == 0); }   // T27
    // ---------- a whole guitar, by a careful hand ----------
    Heri h(11); CHECK(h.grade().level == 0); CHECK(h.mentor().empty());      // nothing done: nothing to blame
    trim(h, 0); trim(h, 1); for (int k = 0; k < 2; ++k) for (int q = 0; q < 5; ++q) h.saw(k, .05, -.05, 1); for (int q = 0; q < 9; ++q) for (double u : {.25, .75}) h.chop(u, 0, 1, .3); h.wedge[0] = h.slot(0) - .1; h.wedge[1] = h.slot(1) - .1; h.push(); CHECK(h.glueWedge()); h.wait(24); h.level(9); ledges(h); bindUp(h);
    { Heri q = [&] { std::vector<double> v = keepOf(h); Heri u; IO in{false, v}; u.io(in); return u; }(); CHECK(q.grade().level < 3); q.scrape(0, 0, 10, 1, 1, 0, 3); CHECK(q.pTop[0][10] < .35); }
    for (int f = 0; f < 2; ++f) { for (int k = 0; k < 7; ++k) sweep(h, 5, f, 1, 0, 3); for (int k = 0; k < 2; ++k) sweep(h, 6, f, 1, 0, 3); }
    { Heri u(4); u.boundH[0] = 30; u.pTop[0].assign(Heri::H, .35); for (int k = 0; k < 8; ++k) { u.begin(5, 0, 0, 1, 0, 3); u.to(120); } CHECK(most(u.ripple[0]) > .05); CHECK(!u.mentor(4).empty()); }   // always the same way: it chatters
    { auto g = h.grade(); if (g.level != 3) for (auto& c : g.checks) printf("%d %s\n", c.second, c.first.c_str()); CHECK(g.level == 3); CHECK(h.shopMin > 200 && h.shopMin < 560); printf("a careful hand: %.0f minutes of work, %.0f hours of waiting\n", h.shopMin, h.hours); }
    { std::vector<double> v = keepOf(h); Heri u; IO in{false, v}; u.io(in); std::vector<double> w = keepOf(u); CHECK(v == w); if (v != w) for (size_t k = 0; k < v.size(); ++k) if (v[k] != w[k]) { printf("  the save differs at %zu of %zu: %.17g %.17g\n", k, v.size(), v[k], w[k]); break; } CHECK(u.grade().level == 3 && u.seed == 11);
        for (size_t k = 0; k <= v.size(); k += k < 60 ? 1 : 37) { std::vector<double> c(v.begin(), v.begin() + long(k)); if (c.empty()) c.push_back(11); Heri z; IO part{false, c}; z.io(part); if (!sane(z)) { ++bad; printf("FAIL a save cut off at %zu of %zu does not open\n", k, v.size()); break; } ++n; } }
    { Heri u(4); u.begin(0, 0, 80, 1, 0, 1); u.to(110); const auto was = keepOf(u); u.begin(0, 0, 110, 2, 0, 1); u.to(60); CHECK(keepOf(u) != was); IO in{false, const_cast<std::vector<double>&>(was)}; Heri w; w.io(in); CHECK(keepOf(w) == was); }   // undo is the save from before
    { Heri u(4); u.onIron(); u.water(); for (int i = 0; i < 60; ++i) u.iron(.5, .3, -.08); const auto was = keepOf(u); Heri w; IO in{false, const_cast<std::vector<double>&>(was)}; w.io(in); CHECK(w.bent == 1 && w.band); if (w.band) CHECK(std::fabs(w.band->st[48].k - u.band->st[48].k) < 1e-3); }
    // ---------- overdone, and by the apprentice ----------
    { Heri u = [&] { std::vector<double> v = keepOf(h); Heri q; IO in{false, v}; q.io(in); return q; }(); for (int k = 0; k < 40; ++k) sweep(u, 5, 0, 1, .8, 3); CHECK(most(u.lossTop[0]) > .2); CHECK(u.mentor(4)[0].severity == 2); CHECK(u.grade().level < 3); CHECK(sane(u)); }
    { Heri u(6); for (int f = 0; f < 2; ++f) u.helper(0, f); u.helper(1, 0); for (int f = 0; f < 2; ++f) u.helper(2, f); u.helper(3, 0); for (int f = 0; f < 2; ++f) u.helper(4, f); for (int f = 0; f < 2; ++f) u.helper(5, f); if (u.grade().level != 3) for (auto& c : u.grade().checks) printf("helper %d %s\n", c.second, c.first.c_str()); CHECK(u.grade().level >= 2); CHECK(u.help != 0); CHECK(sane(u)); }
    { Heri u(3); u.begin(0, 0, 80, 1, 0, 1); u.to(70); const double o = u.over[0][74]; const auto r = u.to(73); CHECK(r.back && r.cut == 0); u.to(70); CHECK(u.over[0][74] == o); u.to(78); CHECK(u.over[0][74] == o); u.to(70); CHECK(u.over[0][74] < o - .9); CHECK(u.worstSplit(0) == 0); u.begin(5, 0, 80, 1, 0, 3); }   // a chisel cuts one way: a trembling hand takes no second chip, a real return does
    { Heri u(6); CHECK(u.left(0, 0, 40) == 40 && u.left(1, 0, 7) == 7); u.helper(0, 0); CHECK(u.left(0, 0, 40) == -1 && u.left(0, 1, 40) == 40); u.kTop.assign(Heri::H, 1.2); u.kTop[90] = .5; CHECK(u.left(1, 0, 20) == 90); }
    for (int t = 0; t < 5; ++t) { Heri u(6); u.catchUp(t); CHECK(u.ready(t)); if (t < 4) CHECK(!u.ready(t + 1)); }      // the apprentice brings you up to any tool, and no further
    { Heri u; u.helper(4, 0); CHECK(u.boundH[0] < 0); u.scrape(0, 0, 5, 1, 1, 0, 3); CHECK(u.pTop[0][5] == 0); u.level(3); CHECK(u.graftH < 0); CHECK(!u.close(0)); u.again(0); u.mendTear(0); u.fill(0); CHECK(u.filled[0] == 0); CHECK(sane(u)); }   // tools used out of turn do no harm
    {   // from the review: no cut goes deeper than the wood, and a ledge through the lining is named
        Heri h(5); h.measured = true; h.dSet = 2.0; for (int k = 0; k < 400; ++k) h.pareSide(0, 40, 1.0); CHECK(h.d[0][40] <= Heri::SIDE + Heri::LINING + 1e-9); bool said = false; for (auto& a : h.mentor(2)) said |= a.what.find("through the lining") != std::string::npos; CHECK(said); h.boundH[0] = 48; for (int k = 0; k < 4000; ++k) h.scrape(0, 0, 40, k % 2 ? 1 : -1, 1, 1, 3); CHECK(h.lossTop[0][40] <= Heri::TOP_T + 1e-9);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
