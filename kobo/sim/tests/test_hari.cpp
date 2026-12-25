// g++ -std=c++17 -O2 -Isim/include sim/tests/test_hari.cpp -o /tmp/test_hari && /tmp/test_hari
// The rows are those of the test table in the specification.
#include "kobo/st_hari.h"
#include "../web/keep.h"
#include <cstdio>
#include <random>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, tol) do { ++n; const double x_ = (a), y_ = (b); if (!(std::fabs(x_ - y_) <= (tol))) { ++bad; printf("FAIL line %d: %s = %.5g, expected %.5g within %g\n", __LINE__, #a, x_, y_, double(tol)); } } while (0)
using H = Hari;
static std::vector<double> packOf(H& h) { std::vector<double> v; IO o{true, v}; h.io(o); return v; }
static H loadOf(std::vector<double> v) { H h; IO o{false, v}; h.io(o); return h; }
static V61 line(double L, double (*f)(double)) { V61 e; for (int i = 0; i < 61; ++i) e[i] = f(-L / 2 + L * i / 60); return e; }
static int hits(double J) { H h(3); h.blade(0, 0); int k = 0; while (!h.split) { h.swing(J); ++k; } return k; }
static bool sane(H& h) { for (double v : packOf(h)) if (!std::isfinite(v)) return false; for (int i = 0; i < H::PIECES; ++i) if (!(h.glue[i].bond >= 0 && h.glue[i].bond <= 1) || !std::isfinite(h.height(i))) return false; h.mentor(); h.grade(); return std::isfinite(h.domeTop() + h.domeBack() + h.soft() + h.loose() + h.proud()); }
// A careful pair of hands, from the billet to the last back brace
static void billet(H& h) { while (!h.split) h.swing(4); h.trueFaces(); for (int c = 0; c < 4; ++c) for (int i = 0; i < 60; ++i) h.rip(.008, .0002); h.ripRest(); for (int k = 0; k < 9; ++k) h.rails(0, .33); h.railsRest(); }
static void feet(H& h, double u = .5, double p = .4, int strokes = 60) { for (int k = 3; k <= 30; k += 3) h.plane(0, H::ideal(7.62, .1e-3, 31 - k), 1 / 3.); h.rub(0, u, p, .3 * strokes); h.look(0); for (int i = 0; i < 9 && !h.edge(0); ++i) {} h.footRest(); }
static void cross(H& h) { for (int w : {0, 1}) while (h.lap[0].saw[w] < h.target(0) - .02) h.saw(0, w, .2, std::min(1., std::max(0., (h.target(0) - h.lap[0].saw[w] - .2) / .6)), 1); while (h.lap[0].cut < h.target(0) - 1e-6) { const double left = h.target(0) - h.lap[0].cut; h.pare(0, std::clamp((std::min(left, .5) - .1) / 1.4, 0., 1.)); if (left < .1) break; } for (int w : {0, 1}) h.wall(0, w, .3); h.lapRest(); for (int i = 0; i < 9 && h.push(80) < 7.75; ++i) { const int l = h.slack(0) < h.slack(1) ? 0 : 1; h.apart(); h.file(l, h.lap[l].wall[0] > h.lap[l].wall[1] ? 0 : 1); } h.lift(); }
static void glueIn(H& h, const std::vector<int>& v, int st, bool rehearse = true) { if (rehearse) h.rehearse(st, v); for (int i : v) h.brush(i); for (int i : v) for (double x : brace::evenly(H::def(i).bars, H::def(i).L)) h.bar(i, x, 0, h.isDry(st)); }
static void top(H& h, double rh = 45) { h.air(rh); h.sheet(); h.lay(); glueIn(h, h.round(), 1); h.let(25); h.slice(); h.bars_off(35); while (h.spare() < 0) h.shave(1); h.seat(); glueIn(h, h.round(), 2); h.bars_off(1440); h.capOf(3); glueIn(h, h.round(), 3); h.bars_off(60); }
static void back(H& h, double rh = 45) { h.airBack(rh); h.layStrip(); glueIn(h, h.roundBack(), 5); h.bars_off(1440); for (int s : {0, 1}) while (h.bsaw[0][s] < 2.5 - 1e-6) h.sawBack(0, s, .1, std::clamp((2.5 - h.bsaw[0][s] - .1) / .3, 0., 1.), 1); while (h.crumb(0) > .001) h.chop(0, std::clamp((h.crumb(0) - .1) / .9, 0., 1.)); h.backRest(); for (int k : {7, 8}) { glueIn(h, h.roundBack(), k); h.bars_off(k == 7 ? 60 : 1440); } }

int main() {
    using namespace brace; const double LX = .4345, wx = .0079, EIx = EL * wx * std::pow(.0155, 3) / 12, EIr = EL * wx * std::pow(.019, 3) / 12; const V61 flat0{};
    // 1 to 5: the billet
    CHECK(hits(4) == 4 && hits(2) == 7 && hits(6) == 3);
    { H h(2); h.blade(-.0025, 0); NEAR((h.flatOf(h.thin() + h.drift() / 2)) * 1e3, 19.08, .02); NEAR(h.flatOf(h.thick() + h.drift() / 2) * 1e3, 26.0, .02); h.blade(-.005, 0); NEAR((h.thin() + h.drift() / 2 - H::TRUE) * 1e3, 14.66, .02); h.blade(0, 0); NEAR((h.thin() + h.drift() / 2 - H::TRUE) * 1e3, 23.5, .02);
      const double full = [&] { h.blade(-.005, 0); return h.gone(); }(); h.swing(4); h.turnOver(); CHECK(h.gone() < full * .4); h.swing(4); CHECK(h.gone() < full * .4); }          // turned over in time, most of the loss is saved
    NEAR(keepsE(1 / 25.), .979, .002); NEAR(keepsE(.1), .882, .002); NEAR(keepsE(0), 1, 1e-9);
    { H h(1); billet(h); CHECK(h.stock()); H k(1); while (!k.split) k.swing(4); k.trueFaces(); k.cuts = 8; k.thinned.fill(0); for (int s = 0; s < 9; ++s) k.thinned[s] = k.rough(s) - .0081; CHECK(k.rails(0, 1 / 3.)); NEAR(k.width(0), .0079, 1e-12); CHECK(!k.rails(0, 1 / 3.)); NEAR(k.width(0), .0079, 1e-12); }
    { H a(5), b(5); for (H* h : {&a, &b}) { while (!h->split) h->swing(4); h->trueFaces(); } for (int i = 0; i < 480; ++i) a.rip(.001, .003); for (int i = 0; i < 20; ++i) b.rip(.024, .003); CHECK(a.cuts == 1 && b.cuts == 1); NEAR(a.astray[0], b.astray[0], 1e-7); CHECK(a.marks(0)); a.cuts = 8; a.another(0); CHECK(!a.marks(0)); }     // small moves and large ones come to the same
    // 6: sag
    NEAR(H::sag(LX, 7.62) * 1e3, 3.097, .005); NEAR(H::sag(.2506, 7.62) * 1e3, 1.030, .005); NEAR(H::sag(.3594, 4.57) * 1e3, 3.533, .005);
    // 7 and 8: planing
    { H h(1); for (int k = 31; k >= 1; --k) h.pass(0, H::ideal(7.62, .1e-3, k), .1e-3); const V61 e = h.ex(0); for (double v : e) CHECK(v > -.005e-3 && v < .105e-3); }
    { H h(1); for (int k = 0; k < 31; ++k) h.pass(0, .1, .1e-3); const V61 e = h.ex(0); double hump = 0, low = 0; for (double v : e) { hump = std::max(hump, v); low = std::min(low, v); } NEAR(hump * 1e3, .58, .03); NEAR(low * 1e3, -2.43, .03); CHECK(h.mentor(1).size() && h.height(0) < .0135); }
    // 9 to 12: rubbing. Also through the bench itself, in small moves
    const V61 rough = line(LX, [](double x) { return (.15 + .12 * std::sin(2 * PI * x / .110 + 1) + .10 * std::pow(x / .21725, 2)) * 1e-3; });
    struct Row { double u, P; int gone; double R, tr, light, low; }; for (const Row& r : {Row{.5, 30, 46, 7.73, .05, .05, -1}, Row{0, 30, 59, 8.47, .1, .31, -1}, Row{0, 60, 41, 9.54, .2, .62, .64}, Row{.8, 30, 77, 7.04, .1, .26, -1}}) {
        H h(1); for (int i = 0; i < 61; ++i) h.foot[0].took[i] = h.raw(0, i) - rough[i]; int g = 0; for (int k = 1; k <= 100; ++k) { int m = 0; for (int q = 0; q < 10; ++q) m += h.rub(0, r.u, (r.P - 10) / 50, .03); CHECK(m == 1); if (!g && h.chalk(0) == 0) g = k; }
        NEAR(g, r.gone, 2); NEAR(h.radiusOf(0), r.R, r.tr); NEAR(h.shineMax(0) * 1e3, r.light, .03); if (r.low > 0) { NEAR(h.below(0) * 1e3, r.low, .05); NEAR(h.reach(0) * 1e3, 15.27, .05); } }
    // 13: rubbed in the middle of the dish and not in its own place
    { H h(1); h.foot[1].away = .1955; NEAR(h.bevel(1) * 1e3, .244, .003); NEAR(joint(flat0, evenly(4, .2506), .2506, EL * .0095 * std::pow(.016, 3) / 12, 2, 5, h.bevel(1)).bond, .938, .01); H k(1); k.rub(1, .5, .4, 9, .1955); CHECK(k.bevel(1) > .2e-3); for (int q = 0; q < 5; ++q) k.rub(1, .5, .4, 6, 0); CHECK(k.bevel(1) < .02e-3); }
    // 14 to 18: the lap
    NEAR(H::goes(-.01, 0, 80), 7.75, 1e-9); NEAR(H::goes(-.02, 0, 80), 5.28, .03); NEAR(H::goes(-.05, .2, 80), 3.17, .03); NEAR(H::goes(-.01, -.01, 80), 5.28, .03); CHECK(H::goes(0, 0, 1) == 7.75);
    { H h(1); h.saw(0, 0, .2, .5, 1); h.saw(0, 1, -.2, .5, 1); NEAR(h.lap[0].wall[0], .15, 1e-12); NEAR(h.lap[0].wall[1], -.40, 1e-12); NEAR(h.lap[0].saw[0], .5, 1e-12); }
    { H h(1); h.sawn = true; double s = 0; for (int q = 0; q < 1000 && std::fabs(h.slope() - .04) > .005; ++q) h.seed = q; s = h.slope(); for (int w : {0, 1}) h.saw(0, w, .1, 1, 20); const double a = h.pare(0, .5); NEAR(a, .8 + 8 * s, 1e-9); NEAR(h.pare(0, 1 / 7.), .3, 1e-9); }                          // 17: a thick chip dives with the fibre
    { H h(1); h.shop(3); h.lap[0].cut -= .3; NEAR(h.proud(), .3, 1e-9); h.brush(0); for (double x : evenly(7, LX)) h.bar(1, x, 0, true); NEAR(h.glue[1].bond, .542, .01); for (double x : evenly(7, LX)) h.bar(0, x, 0, true); CHECK(h.glue[0].bond > .99); }
    // 19 to 23: glue
    NEAR(joint(flat0, evenly(3, LX), LX, EIx).bond, .830, .01); NEAR(joint(flat0, evenly(5, LX), LX, EIx).bond, .972, .01); NEAR(joint(flat0, evenly(6, LX), LX, EIx).bond, 1, .01); NEAR(joint(flat0, evenly(7, LX), LX, EIx).share, 1, .01);
    { V61 e = line(LX, [](double x) { return x * x / (2 * 7.62); }), g; for (int i = 0; i < 61; ++i) g[i] = e[0] - e[i]; const Joint j = joint(g, evenly(7, LX), LX, EIx); NEAR(j.gap * 1e3, .058, .01); NEAR(j.bond, .753, .01); NEAR(j.share, .34, .02); }
    { const V61 g = line(LX, [](double x) { return std::fabs(x - .05) < .04 ? .3e-3 * (.5 + .5 * std::cos((x - .05) / .04 * PI)) : 0; }); const Joint j = joint(g, evenly(7, LX), LX, EIx); NEAR(j.gap * 1e3, .289, .01); NEAR(j.bond, .883, .01); }
    NEAR(joint(flat0, evenly(7, LX), LX, EIx, 6, 8).bond, .5, .005); NEAR(joint(flat0, evenly(7, LX), LX, EIx, 3, 12).bond, .6, .005); NEAR(joint(flat0, evenly(7, LX), LX, EIx, 3, 15).bond, 0, .005);
    { const double b = EL * wx * std::pow(.003, 3) / 12, c = b + EL * wx * 1e-6 / 12; NEAR(joint(flat0, evenly(2, .05), .05, b).bond, .863, .01); NEAR(joint(flat0, evenly(2, .05), .05, c).bond, 1, .01); }
    // 24, 25: the rods
    NEAR(barForce(.585), 31.6, .2); NEAR(barForce(.508), 33.9, .2); NEAR(barBow(.585) * 1e3, 78, 1); NEAR(barBow(.508) * 1e3, 158, 1);
    { H h(1); h.shop(3); h.sheet(); h.lay(); h.brush(0); h.bar(0, 0, 8, true); NEAR(h.glue[0].slid, 2, .01); H k(1); k.shop(3); k.brush(0); k.bar(0, 0, 0, true); k.bar(0, .05, 0, true); k.bar(0, -.05, 8, true); NEAR(k.glue[0].slid, .667, .01); k.bar(1, 0, 2, true); NEAR(k.glue[1].slid, 0, 1e-9); CHECK(k.bar(1, .1, 20, true) == 2 && k.up(1) == 1 && k.dented); CHECK(k.redo(0) == 0 && k.glue[0].slid == 0 && k.glue[0].wet > 0); k.let(10); CHECK(k.redo(1) == 1 && k.glue[1].wet == 0); }
    // 26, 27, 28, 32: what it does to the guitar
    NEAR(dome(false, 45, 7.62), 7.62, .03); NEAR(dome(false, 50, 7.62), 10.77, .03); NEAR(dome(false, 45, 1e6), 14.63, .03); NEAR(dome(true, 40, 4.57), 3.98, .03); NEAR(dome(true, 50, 4.57), 5.39, .03); NEAR(dome(true, 60, 4.57), 8.93, .03);
    NEAR(slot(7.75, 0), .203, .005); NEAR(slot(7.75, 2), .790, .005); NEAR(slot(7.75, 3), 1.087, .005); NEAR(slot(6.75, 0), .15, .01); { const double b = slot(7.75, 0); NEAR(std::min(1., b + (slot(7.75, 3) - b) * .5), .645, .005); }
    NEAR(H::crown(7.62), 0, .003); NEAR(H::crown(10.77), .495, .003); NEAR(H::crown(14.63), .811, .003); NEAR(H::air300(4.57), 2.46, .01);
    // 29: the bridge plate
    { H h(1); NEAR(h.shortBy(), 1.32, .01); h.shave(7); NEAR(h.shortBy(), .40, .01); CHECK(!h.seat()); h.shave(7); NEAR(h.shortBy(), 0, .01); CHECK(h.seat()); }
    // 30, 31: the gaps in the back strip
    { H h(1); h.glue[H::SEAM].done = true; for (int s : {0, 1}) h.sawBack(0, s, .1, .5, 10.01); CHECK(h.bsaw[0][0] >= 2.5 && h.nick[0] < .01); h.chopped[0] = 2.3; CHECK(h.chop(0, 4 / 9.) == 2); NEAR(h.crumb(0), 0, 1e-9); NEAR(h.nick[0], .103, .002); H k(1); k.glue[H::SEAM].done = true; CHECK(k.chop(0, .5) == 3 && k.torn[0] == 1); }
    { const double L = .3594, EI = EL * .008 * std::pow(.013, 3) / 12; for (auto [c, b] : {std::pair{0., 1.}, {.1, .767}, {.3, .484}, {2.5, .100}}) { H h(1); h.shop(4); h.glue[H::SEAM].done = true; h.chopped[3] = 2.5 - c; h.boff[3][0] = h.boff[3][1] = .1; h.brush(H::BACK4); for (double x : evenly(5, L)) h.bar(H::BACK4, x, 0, true); NEAR(h.glue[H::BACK4].bond, b, .01); } (void)EI; }
    { H h(1); h.glue[H::SEAM].done = true; h.sawBack(1, 0, -.9, 1, 7); h.sawBack(1, 1, .1, 1, 7); CHECK(h.room(1) < 0 && h.crumb(1) == 2.5); h.widen(1); CHECK(h.room(1) >= 0); }
    // 33: a player who made nothing leaves nothing behind
    { H h(9); CHECK(!h.started()); CHECK(h.grade().level == 0); CHECK(h.mentor().empty()); CHECK(sane(h)); NEAR(h.domeTop(), 7.62, 1e-12); NEAR(h.domeBack(), 4.57, 1e-12); }
    // a whole build by careful hands, then saved, cut off and loaded
    H best(7); billet(best); feet(best); CHECK(best.shineMax(0) < .1e-3 && best.chalk(0) == 0); NEAR(best.height(0) * 1e3, 15.5, .01); cross(best); CHECK(best.home && best.held); CHECK(best.proud() < .1); top(best); back(best); CHECK(best.topDone() && best.backDone()); CHECK(best.worst(H::XO, H::PLATE) > .9 && best.worst(H::BACK1, H::BACK4) > .9); CHECK(best.soft() > .97); NEAR(best.domeTop(), 7.62, .25); NEAR(best.domeBack(), 4.57, .2); { const auto g = best.grade(); if (g.level != 3) for (auto& c : g.checks) printf("  %d %s\n", int(c.second), c.first.c_str()); CHECK(g.level == 3); }
    printf("a careful build: %.0f minutes at the bench, %.0f hours of waiting, feet %.2f and %.2f m, light %.3f mm, bonds %.2f to the top and %.2f to the back\n", best.shopMin, best.waitMin / 60, best.radiusOf(0), best.radiusOf(4), best.shineMax(0) * 1e3, best.worst(H::XO, H::PLATE), best.worst(H::BACK1, H::BACK4)); CHECK(best.shopMin > 200 && best.shopMin < 600);
    for (auto& a : best.mentor()) CHECK(a.severity == 0);
    { const auto v = packOf(best); H u = loadOf(v); CHECK(packOf(u) == v); CHECK(u.grade().level == 3); for (size_t k = 0; k <= v.size(); ++k) { H c = loadOf(std::vector<double>(v.begin(), v.begin() + k)); if (!sane(c)) { CHECK(false); printf("cut off at %zu\n", k); break; } } ++n; }
    // a careless one: each fault has a name, and the rank says so
    { H h(4); while (!h.split) h.swing(4); h.trueFaces(); h.cuts = 8; for (int k = 0; k < 9; ++k) h.rails(0, .3); h.railsRest(); for (int k = 0; k < 10; ++k) h.plane(0, .1, .3); for (int k = 0; k < 6; ++k) h.rub(0, 0, 1, 6); h.look(0); CHECK(h.shineMax(0) > .3e-3); CHECK(h.mentor(1)[0].severity == 2); CHECK(h.grade().level == 0);
      for (int w : {0, 1}) h.saw(0, w, w ? -.2 : .2, 1, 12); CHECK(h.mentor(2)[0].severity == 2); h.lap[0].cut = h.target(0); h.wall(0, 0, .3); h.wall(0, 1, .3); h.lapRest(); h.push(80); CHECK(h.home && h.loose() > .3); h.lift(); CHECK(!h.held); for (int k = 0; k < 8 && h.loose() > .13; ++k) h.shimLeg(); h.push(80); h.lift(); CHECK(h.held); CHECK(sane(h)); }
    { H h(1); h.shop(3); h.air(62); h.sheet(); h.lay(); h.brush(0); h.let(6.5); for (int i : {0, 1}) for (double x : evenly(7, LX)) h.bar(i, x, 0, false); CHECK(h.glue[0].bond < .5); h.bars_off(60); CHECK(h.mentor(3)[0].severity == 2); CHECK(h.domeTop() > 20); CHECK(h.redo(0) == 2 && !h.glue[0].done && h.stage() == 1); }
    { H h(1); h.shop(3); h.air(45); CHECK(!h.laid); h.lay(); CHECK(!h.laid); h.sheet(); h.lay(); CHECK(h.laid); h.brush(0); for (int i : {0, 1}) for (double x : evenly(7, LX)) h.bar(i, x, 0, true); CHECK(h.slice() == 0); h.let(55); CHECK(h.slice() == 2); H k(1); k.shop(3); k.brush(0); for (int i : {0, 1}) for (double x : evenly(7, LX)) k.bar(i, x, 0, true); k.bars_off(60); k.brush(H::PLATE); for (double x : evenly(4, .132)) k.bar(H::PLATE, x, 0, true); CHECK(k.glue[H::PLATE].bond < .5); }       // nobody sliced the bead
    { H h(1); h.shop(3); h.brush(0); for (int k = 0; k < 40; ++k) h.bar(0, -.2 + .01 * k, 0, true); CHECK(h.bars.size() == 24); CHECK(h.bar(0, 0, 0, true) == 0); }                 // you own 24
    for (int i : {H::PLATE, H::HOLE1, H::FING1, H::SEAM, H::CAP, H::TONE1, H::UPPER, H::BACK1, H::BACK3}) { H h(1); h.shop(3); h.sliced = true; h.shop(4); if (i >= H::BACK1 && i <= H::BACK4) h.chopped[i - H::BACK1] = 2.5; h.brush(i); for (double x : evenly(H::def(i).bars, H::def(i).L)) h.bar(i, x, 0, true); if (h.glue[i].bond < .93) printf("  %s %.3f share %.2f\n", H::def(i).name, h.glue[i].bond, h.glue[i].share); CHECK(h.glue[i].bond >= .93); }
    // a random hand can do nothing that breaks the sums
    { std::mt19937 g(5); auto r = [&](double a, double b) { return std::uniform_real_distribution<double>(a, b)(g); }; for (int run = 0; run < 60; ++run) { H h(run + 1); for (int k = 0; k < 160; ++k) { const int j = int(r(-1, 6)), i = int(r(-1, 17)); switch (int(r(0, 34))) { case 0: h.blade(r(-1, 1), r(-9, 9)); break; case 1: case 2: h.swing(r(-1, 20)); break; case 3: h.turnOver(); break; case 4: h.trueFaces(); break; case 5: case 6: h.rip(r(-1, 1), r(-1, 1)); break; case 7: h.ripRest(); break; case 8: case 9: h.rails(j, r(-1, 3)); break; case 10: h.another(i); break; case 11: case 12: h.plane(j, r(-1, 1), r(-1, 2), r(0, 1) > .7); break; case 13: case 14: h.rub(j, r(-3, 3), r(-1, 2), r(-1, 9), r(-1, 1)); break; case 15: h.edge(j); break; case 16: h.footRest(); break; case 17: case 18: h.saw(i & 1, k & 1, r(-9, 9), r(-1, 2), r(-1, 30)); break; case 19: h.pare(i & 1, r(-1, 2)); break; case 20: h.wall(i & 1, k & 1, r(-1, 2)); break; case 21: h.file(i & 1, k & 1); break; case 22: h.push(r(-9, 999)); break; case 23: h.apart(); h.shimLeg(); h.slip(); break; case 24: h.lapRest(); break; case 25: h.air(r(-9, 200)); h.sheet(); h.lay(); break; case 26: h.brush(i); break; case 27: case 28: h.bar(i, r(-1, 1), r(-40, 40), k & 1); break; case 29: h.redo(i); break; case 30: h.bars_off(60); break; case 31: h.sawBack(j, k & 1, r(-3, 3), r(-1, 2), r(-1, 30)); break; case 32: h.chop(j, r(-1, 2)); break; case 33: h.shop(int(r(0, 5))); break; } } auto v = packOf(h); H u = loadOf(v); if (!sane(h) || !sane(u)) { CHECK(false); printf("run %d\n", run); } ++n; } }
    { std::vector<double> v = packOf(best); std::mt19937 g(8); for (int k = 0; k < 200; ++k) { auto w = v; for (int q = 0; q < 6; ++q) w[g() % w.size()] = std::array<double, 5>{-1e9, 1e9, NAN, INFINITY, .5}[g() % 5]; H h = loadOf(w); if (!sane(h)) { CHECK(false); break; } } ++n; }          // nonsense in a save
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
