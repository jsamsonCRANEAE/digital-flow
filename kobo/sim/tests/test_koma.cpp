// g++ -std=c++17 -O2 -Isim/include sim/tests/test_koma.cpp -o /tmp/test_koma && /tmp/test_koma
// The numbers T1 to T25 are the rows of the test table in the specification of this bench.
#include "kobo/st_koma.h"
#include "../web/keep.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, tol) do { ++n; const double a_ = (a), b_ = (b); if (!(std::fabs(a_ - b_) <= (tol))) { ++bad; printf("FAIL line %d: %s is %.5f, not %.5f\n", __LINE__, #a, a_, b_); } } while (0)
static constexpr double mm = 1e-3;
static std::vector<double> saved(Koma& k) { std::vector<double> v; IO o{true, v}; k.io(o); return v; }
static Koma loaded(std::vector<double> v) { Koma k; IO o{false, v}; k.io(o); return k; }

// A good hand at each tool. dt is how often the page draws
static void slot(Koma& k, double dt = 1 / 60.) {
    for (int e = 0; e < 2; ++e) k.moveSlot(e, Koma::slotGoal(e) - k.slotAt[e]);
    for (int i = 0; i < 6; ++i) { k.prick(i, .1 * mm, -.1 * mm); double held = 0; for (int s = 0; s < 4000 && !k.drill(0, i, .8, std::clamp(k.sway / 6, -1., 1.), dt); ++s) if ((held += dt) > 1.6) { k.lift(); held = 0; } k.lift(); }
    for (int h = 0; h < Koma::NH; ++h) { for (int s = 0; s < 4000 && !k.drill(1, h, .8, 0, dt); ++s) {} k.lift(); }
    k.score(0, -38 * mm, 38 * mm); k.score(1, -38 * mm, 38 * mm); k.pare(0, -38 * mm, 38 * mm, .5); for (int p = 0; p < 5; ++p) { k.pare(0, p % 2 ? 38 * mm : -38 * mm, p % 2 ? -38 * mm : 38 * mm, .5); k.pare(-1, -38 * mm, 38 * mm, .5); k.pare(1, -38 * mm, 38 * mm, .5); }
}
static void wings(Koma& k) {
    for (int s = 0; s < 17; ++s) k.carve(2, -90 * mm, -90 * mm, 90 * mm, .45);
    for (int e = 0; e < 2; ++e) for (double bite : {.7, .45, .2}) for (int s = 0; s < 400; ++s) {            // take each place down to a hair over the line, from where the grain allows it
        const double room = Koma::biteOf(bite) + (bite > .3 ? .02 * mm : 0); double a = 0, b = 0; bool any = false; for (int c = 0; c < Koma::NW; ++c) if (k.h[e][c] - Koma::goal(Koma::wingX(c)) >= room && Koma::wingX(c) > 42 * mm) { if (!any) a = Koma::wingX(c) - 1.2 * mm; b = Koma::wingX(c) + 1.2 * mm; any = true; } else if (any) break;
        if (!any) break; for (double p = a; p < b - 1e-9; p += 2.4 * mm) { const double q = std::min(b, p + 2.4 * mm), x = (p + q) / 2; const bool out = k.grain(e, x, true) >= -1; if (out) k.carve(e, a - 9 * mm, p, q, bite); else k.carve(e, b + 9 * mm, q, p, bite); } }
}
static void holes(Koma& k) {
    k.pushBlock(3 * mm); k.clampBlock(true); for (int i = 0; i < 6; ++i) { for (int s = 0; s < 4000 && !k.drill(2, i, k.thru[i] > 4.5 * mm ? .3 : .8, 0, 1 / 60.); ++s) {} k.lift(); } k.clampBlock(false);
    for (int i = 0; i < 6; ++i) { for (int s = 0; s < 60 && k.stands(i, false) > 1.2 * mm; ++s) { k.ream(i, 1, k.stands(i, false) > 2.5 * mm ? 1 : .4); if (s % 2) k.brush(); } k.brush(); for (int s = 0; s < 60 && k.cut[i] < Koma::cutGoal(i); ++s) k.saw(i, 1, .5); }
}
static void bones(Koma& k) {
    while (std::max(k.t[0] - k.slotWidth(0), k.t[1] - k.slotWidth(1)) > -.01 * mm) k.rub(0, 1, 1, std::clamp((k.play(0) - k.play(1)) / mm * -10, -1., 1.) * -1); k.rub(1, 35, 1, 0); k.rub(2, 10, 1, 0); while (k.nutPlay(0) < .02 * mm) k.rub(3, 1, 1, 0);
    const auto m = Koma::even(3.25 * mm); for (int r = 0; r < 8; ++r) for (int i = 0; i < 6; ++i) k.moveMark(i, m[i] - k.mark[i]); for (int i = 0; i < 6; ++i) while (k.notch[i] > .6 * mm) k.fileNotch(i, 1, 1);
}
static void tuners(Koma& k) { k.wax(); for (int i = 0; i < 6; ++i) { k.turnTuner(i, -k.ang[i]); while (!k.drill(3, i, 1, 0, 1 / 60.)) {} k.lift(); while (!k.drive(i, .05)) {} } }

int main() {
    {   Koma a(7); a.prick(2, 0, 0); a.drill(0, 2, .8, 0, 3); NEAR(a.pz[2] / mm, 3.92, .03); NEAR(a.pack, .49, .01);                                              // T1
        Koma b(7); b.prick(2, 0, 0); for (int k = 0; k < 3; ++k) { b.drill(0, 2, .8, 0, 2); b.lift(); } NEAR(b.pz[2] / mm, 8.37, .05);                             // T2
        Koma c(7); c.drill(1, 4, 1, 0, 3); NEAR(c.row[4] / mm, 4.80, .03); Koma d(7); d.noFlag = true; d.drill(1, 4, 1, 0, 3); NEAR(d.row[4] / mm, 8.35, .03); }     // T3
    {   Koma a(3); a.prick(0, 0, 0); a.bite(0, 0, 3 * mm, 3); a.bite(0, 0, 6.4 * mm, 0); NEAR(a.pinLean(0), 1.96, .05); NEAR(a.pinExit(0, Koma::HIGH) / mm, .32, .03); CHECK(a.drilled(0, 0)); }   // T4
    {   Koma a(3); for (int c = 0; c < Koma::NF; ++c) a.open[c] = true, a.deep[c] = 5 * mm; NEAR(a.under(4) / mm, 4.02, .02); a.deep[9] = 6.6 * mm; NEAR(a.under(9) / mm, 2.42, .02); a.touched = 1; CHECK(!a.mentor(0).empty() && a.mentor(0)[0].severity == 2);   // T5
        a.wallF[3] = a.wallB[3] = .1 * mm; NEAR(a.width(3) / mm, 3.0, .001); a.wallF[3] = -.1 * mm; a.wallB[3] = -.05 * mm; NEAR(a.width(3) / mm, 3.35, .001); CHECK(a.strip() == 0); for (int c = 0; c < 9; ++c) a.wallF[c] = a.wallB[c] = 0; CHECK(a.strip() == 9); }   // T6
    NEAR(Koma::behind(-37 * mm) / mm, 4.04, .005); NEAR(Koma::behind(-27 * mm) / mm, 3.6, .005); NEAR(Koma::behind(27 * mm) / mm, 1.2, .005); NEAR(Koma::behind(37 * mm) / mm, .76, .005);   // T7
    for (auto [x, g] : {std::pair{42., 9.4}, {50., 8.19}, {60., 5.93}, {68., 3.8}, {76., 3.8}}) NEAR(Koma::goal(x * mm) / mm, g, .01);                                  // T8
    for (auto [p, b] : {std::pair{1., .3}, {.7, .147}, {.45, .061}, {.2, .012}}) NEAR(Koma::biteOf(p) / mm, b, .001);                                                   // T9
    {   Koma a(5); a.runout = 0; CHECK(a.carve(1, 44 * mm, 44 * mm, 60 * mm, .7) == 0); NEAR(a.torn[1][8] / mm, 0, .01); CHECK(a.risk(1, 56 * mm, false, .7) == 1 && a.risk(1, 56 * mm, true, .7) == 0); CHECK(a.carve(1, 66 * mm, 66 * mm, 50 * mm, .7) == 1); NEAR(a.torn[1][8] / mm, .29, .01);   // T10
        double pit = a.torn[1][8]; a.carve(1, 44 * mm, 44 * mm, 66 * mm, .7); NEAR(a.torn[1][8], pit - Koma::biteOf(.7), 1e-9); a.carve(1, 44 * mm, 44 * mm, 66 * mm, .7, 2); CHECK(a.torn[1][8] == 0);         // carried on down past the pit
        Koma b(5); b.runout = 2; b.carve(1, 60 * mm, 60 * mm, 77 * mm, .7); NEAR(b.torn[1][14] / mm, .29, .01); Koma c(5); c.runout = 2; c.carve(1, 60 * mm, 60 * mm, 77 * mm, .4); NEAR(c.torn[1][14], 0, 1e-9); Koma d(5); d.runout = 2; d.carve(1, 80 * mm, 80 * mm, 69 * mm, .7); NEAR(d.torn[1][14], 0, 1e-9); }   // T11
    {   Koma a(5); for (double& v : a.thru) v = Koma::THRU; a.ream(0, 3, 1); NEAR(a.D[0] / mm, 4.968, .002); NEAR(a.fill, .9, 1e-6); const double d = a.D[0]; a.ream(0, -5, 1); CHECK(a.D[0] == d); Koma b(5); for (double& v : b.thru) v = Koma::THRU; for (int k = 0; k < 300; ++k) b.ream(0, .01, 1); NEAR(b.D[0], d, 1e-9);       // T12, and by the hundredth of a turn
        Koma c(5); c.ream(0, 9, 1); CHECK(c.D[0] == Koma::BIT_PIN);                                    // nothing to ream before the drill has been through
        for (auto [w, s] : {std::pair{4.8, 8.90}, {5.5, .99}, {5.6, -.14}}) { a.D[0] = w * mm; NEAR(a.stands(0, false) / mm, s, .02); }                                 // T13
        a.D[0] = 5.5 * mm; for (auto [q, s] : {std::pair{0., 16.2}, {1.25, 2.08}, {1.45, .99}}) { a.cut[0] = q * mm; NEAR(a.stands(0, true) / mm, s, .05); } CHECK(a.pressPin(0) == 0 && a.home[0] == 1); a.home[0] = 0; a.cut[0] = 0; CHECK(a.pressPin(0) == 1 && !a.home[0]); a.cut[0] = 1.45 * mm; a.D[0] = 5.7 * mm; CHECK(a.pressPin(0) == 2); }   // T14
    {   Koma a(5); while (!a.drill(2, 0, .8, 0, .01)) {} NEAR(a.chip[0] / mm, 3.6, .01); a.pushBlock(9 * mm); a.clampBlock(true); a.lift(); while (!a.drill(2, 1, .8, 0, .01)) {} NEAR(a.chip[1] / mm, .24, .01); CHECK(a.mentor(2)[0].severity == 2); a.patchPlate(); CHECK(a.chip[0] == 0 && a.waitH == 24); }   // T15
    {   Koma a(5), b(5); a.rub(0, 73, 1, 0); NEAR(a.t[0] / mm, 3.183, .002); NEAR(a.t[1] / mm, 3.183, .002); b.rub(0, 40, 1, .5); NEAR(b.t[0] / mm, 3.432, .002); NEAR(b.t[1] / mm, 3.284, .002);                    // T16
        CHECK(a.tryBone(false) == 0 && a.boneFits()); CHECK(b.tryBone(false) == 1 && !b.seated && b.in[1] > b.in[0] && b.in[0] > 0); CHECK(b.hammer() == 1 && b.split); { Koma h(5); h.tryBone(false); h.hammer(); CHECK(h.split && !h.mentor(3).empty() && h.mentor(3)[0].severity == 2); } CHECK(b.mentor(3)[0].severity == 2 && !b.boneFits()); b.mendSplit(); CHECK(!b.split && !b.seated); }
    for (auto [c, f] : {std::pair{.03, 4.}, {0., 28.}, {-.02, 52.}, {-.05, 88.}}) NEAR(Koma::push(c * mm), f, 1);                                                      // T17
    for (auto [t, c, a] : {std::tuple{3.2, 1.6, 0.}, {3., 1.32, 2.3}, {2.4, .48, 9.1}}) { NEAR(Koma::crownAt(t * mm, (3.2 - t) * mm, 4.5 * mm) / mm, c, .01); NEAR(Koma::leans((3.2 - t) * mm), a, .1); }   // T18
    {   const auto m = Koma::even(3.25 * mm); const double w[6] = {3.25, 11.31, 19.11, 26.68, 34.04, 41.25}; for (int i = 0; i < 6; ++i) NEAR(m[i] / mm, w[i], .02); for (int j = 0; j < 5; ++j) NEAR(Koma::between(m.data(), j) / mm, 6.86, .02);   // T19
        double e[6]; for (int i = 0; i < 6; ++i) e[i] = (3.25 + 7.6 * i) * mm; const double g[5] = {6.39, 6.66, 6.89, 7.09, 7.24}; for (int j = 0; j < 5; ++j) NEAR(Koma::between(e, j) / mm, g[j], .02); Koma a(5); for (int i = 0; i < 6; ++i) a.mark[i] = e[i]; NEAR(a.gapSpread() / mm, .85, .02); }   // T20
    {   Koma a(5); a.pilot[0] = a.pilot[1] = Koma::SCREW; NEAR(a.torque(1, Koma::SCREW), .128, .002); a.waxed = true; NEAR(a.torque(0, Koma::SCREW), .080, .002); Koma b(5); while (b.drive(2, .02) != 2) {} NEAR(b.turned[2] / mm, 4.2, .1); CHECK(b.snapped[2] && !b.held(2)); b.boreOut(2); CHECK(!b.snapped[2] && b.pilot[2] == 0);   // T21
        CHECK(a.drive(0, 7.9) == 0); CHECK(a.drive(0, .12) == 1); CHECK(a.held(0)); double more = a.turned[0] / mm - 8; while (a.drive(0, .005) != 2) more += .005; NEAR(more, .1375, .012); Koma c(5); c.pilot[0] = Koma::SCREW; c.drive(0, 8); more = 0; while (c.drive(0, .005) != 2) more += .005; NEAR(more, .0775, .012); }   // T22
    {   Koma a(5); const auto q = a.carry(); CHECK(!q.bridge && !q.wings && !q.holes && !q.bone && !q.nut && !q.tuners); NEAR(q.slant, 2.4e-3, 0); NEAR(q.wing, 6.05e-3, 0); CHECK(q.boneT[0] == 3.2e-3 && q.up[0] == 5.6e-3 && q.up[1] == 5.2e-3 && q.crown[3] == 1.6e-3 && q.through && q.held[5] && q.pinUp[0] == 0); }   // T23: a bench nobody worked at says nothing
    NEAR((Koma::HIGH - Koma::DOME) / mm, 9.02, .002); NEAR((9e-3 - Koma::DOME) / mm, 8.62, .01);                                                              // T24, the part of it that lives here
    for (auto [tip, f] : {std::pair{3., .79}, {3.8, 1.}, {5., 1.38}, {9., 3.3}}) { double s = 0; int c = 0; for (double x = 42.05; x < 76; x += .1, ++c) s += 9 - (9 - tip) * std::pow(std::clamp((x - 42) / 26, 0., 1.), 1.3); NEAR(Koma::spring(s / c * mm), f, .02); }   // T25
    {   Koma a(5); for (int e = 0; e < 2; ++e) for (int c = 0; c < Koma::NW; ++c) a.h[e][c] = Koma::goal(Koma::wingX(c)); NEAR(a.wingMean() / mm, 6.08, .02); NEAR(Koma::spring(a.wingMean()), 1.01, .01); }

    {   // one drag in 1 step or in 20 is the same drag
        Koma a(9), b(9); a.carve(0, 40 * mm, 40 * mm, 77 * mm, .7, 3); for (int k = 0; k < 20; ++k) b.carve(0, 40 * mm, (40 + 37. * k / 20) * mm, (40 + 37. * (k + 1) / 20) * mm, .7, 3); for (int c = 0; c < Koma::NW; ++c) NEAR(a.h[0][c], b.h[0][c], 1e-9);
        for (Koma* k : {&a, &b}) { for (double& v : k->row) v = 4.8 * mm; k->score(0, -40 * mm, 40 * mm); } auto pass = [](Koma& k, int side, int N) { for (int s = 0; s < N; ++s) k.pare(side, (-40 + 80. * s / N) * mm, (-40 + 80. * (s + 1) / N) * mm, .5); }; for (int side : {0, 0, -1, -1}) pass(a, side, 1), pass(b, side, 20); for (int c = 0; c < Koma::NF; ++c) { NEAR(a.deep[c], b.deep[c], 1e-9); NEAR(a.wallF[c], b.wallF[c], 1e-9); }
        Koma p(9), q(9); p.drill(0, 1, .7, .2, 2); for (int k = 0; k < 40; ++k) q.drill(0, 1, .7, .2, .05); NEAR(p.pz[1], q.pz[1], 2e-5); NEAR(p.pinLean(1), q.pinLean(1), .05); }
    {   // the hand decides: against the sway the holes stand upright, without it some lean
        int good = 0, idle = 0; for (int s = 1; s <= 40; ++s) for (int hand = 0; hand < 2; ++hand) { Koma k(s * 31); k.prick(0, 0, 0); for (int f = 0; f < 4000 && !k.drill(0, 0, .8, hand ? std::clamp(k.sway / 6, -1., 1.) : 0, 1 / 60.); ++f) if (f % 100 == 99) k.lift(); (hand ? good : idle) += std::fabs(k.pinLean(0)) <= 2; } CHECK(good == 40); CHECK(idle < 38 && idle > 12);
        Koma k(4); while (!k.drill(0, 3, .8, 0, .02)) {} NEAR(k.pinOff(3) / mm, .5, .001); CHECK(k.mentor(0).size() > 0); k.plugPin(3); CHECK(k.pz[3] == 0 && !k.pricked[3] && k.waitH == 24); }
    {   // walls: a knife line stops the chisel, leaning on it does not, and without a line the wall wanders
        Koma a(6); for (double& v : a.row) v = 4.8 * mm; a.pare(-1, -40 * mm, 40 * mm, .3); CHECK(!a.opened() && a.width(0) == 0); a.score(0, -40 * mm, 40 * mm); a.pare(0, -40 * mm, 40 * mm, .5); CHECK(a.opened()); for (int k = 0; k < 30; ++k) a.pare(-1, -40 * mm, 40 * mm, .55); for (double v : a.wallF) NEAR(v, 0, 1e-9); a.pare(-1, -40 * mm, 40 * mm, 1); CHECK(a.wallF[5] < -.04 * mm);
        for (int k = 0; k < 4; ++k) a.pare(1, -40 * mm, 40 * mm, .5); double lo = 1, hi = -1; for (double v : a.wallB) lo = std::min(lo, v), hi = std::max(hi, v); CHECK(hi - lo > .08 * mm); Koma e(6); e.pare(0, -40 * mm, 40 * mm, 1); CHECK(!e.open[3]); }
    {   // everything well done, at sixty pictures a second and at four, earns the highest rank, and every stage of it survives being saved
        for (double dt : {1 / 60., .25}) { Koma k(17); slot(k, dt); if (k.grade(0).level < 1) for (auto& c : k.grade(0).checks) printf("   %d %s\n", c.second, c.first.c_str()); CHECK(k.strip() == -1); CHECK(k.bridgeMade()); CHECK(k.cap(0) == 0); wings(k); CHECK(k.pits(0) + k.pits(1) == 0); CHECK(k.grade(0).level == 3 && k.cap(0) == 3); CHECK(k.cap(1) == 0); k = loaded(saved(k)); CHECK(k.grade(0).level == 3);
            holes(k); for (int i = 0; i < 6; ++i) CHECK(k.pressPin(i) == 0); bones(k); CHECK(k.tryBone(false) == 0); CHECK(k.tryBone(true) == 0); tuners(k); const auto g = k.grade(1); if (g.level < 3) for (auto& c : g.checks) printf("   %d %s\n", c.second, c.first.c_str()); CHECK(g.level == 3 && k.cap(1) == 3 && k.shopDid(1).empty()); for (auto& a : k.mentor()) { ++bad; printf("a good bench is still told: %s\n", a.what.c_str()); }
            const auto q = loaded(saved(k)).carry(); CHECK(q.bridge && q.wings && q.holes && q.through && q.bone && q.nut && q.tuners); NEAR(q.slant / mm, 2.4, .3); NEAR(q.wing / mm, 6.08, .2); NEAR(q.crown[2] / mm, 1.6, .05); for (int i = 0; i < 6; ++i) CHECK(q.held[i] && q.pinUp[i] == 0 && q.chip[i] < 1 * mm); } }
    {   // the other pins and tuners copy the good and the bad
        Koma k(21); k.pushBlock(3 * mm); k.clampBlock(true); while (!k.drill(2, 0, .5, 0, .02)) {} k.D[0] = 5.49 * mm; k.cut[0] = Koma::cutGoal(0); CHECK(k.pressPin(0) == 0); k.likePin(0); CHECK(k.pinsHome() == 6); for (int i = 0; i < 6; ++i) NEAR(k.stands(i, true), k.stands(0, true), 1e-9);
        k.ang[2] = .4; k.pilot[2] = Koma::SCREW; k.waxed = true; k.drive(2, 8.02); k.likeTuner(2); CHECK(k.tunersHeld() == 6); k.liftPin(3); k.plugHole(3); CHECK(k.D[3] == Koma::BIT_PIN && k.home[3] == 0); }
    {   // a save cut off at any point loads into something whole, and playing on from it never gives nonsense
        Koma k(13); slot(k); wings(k); holes(k); bones(k); const auto v = saved(k); CHECK(loaded(v).D[2] == k.D[2] && loaded(v).mark[5] == k.mark[5] && loaded(v).home[0] == k.home[0]); for (size_t c = 0; c < v.size(); ++c) { Koma q = loaded({v.begin(), v.begin() + c}); bool fine = q.whole == 1 && std::fabs(q.runout) >= 1 && q.D[5] >= 4.7 * mm && q.t[1] > 0 && q.h[1][16] > 0; q.rub(0, 5, 1, .2); q.ream(1, 2, 1); q.carve(1, 40 * mm, 40 * mm, 70 * mm, .7); q.drill(0, 0, 1, 0, .1); for (double d : saved(q)) fine &= std::isfinite(d); if (!fine) { ++bad; printf("cut at %zu\n", c); break; } ++n; }
        Koma e; std::vector<double> none; IO o{false, none}; e.io(o); CHECK(e.h[0][3] == Koma::HIGH && e.t[0] == Koma::BONE); auto w = v; w[60] = NAN; w.back() = 0; CHECK(std::isfinite(loaded(w).wallF[0] + loaded(w).row[3])); }
    {   // an empty bench, half a bench, and one overdone
        Koma k(2); CHECK(k.mentor().empty()); CHECK(k.cap(0) == 0 && k.cap(1) == 0); CHECK(k.strip() == 0); k.carve(0, 30 * mm, 30 * mm, 77 * mm, 1, 20); CHECK(k.tip(0) > 3 * mm); k.carve(0, 30 * mm, 30 * mm, 77 * mm, 1, 20); CHECK(k.mentor(1)[0].severity == 2); for (int s = 0; s < 40; ++s) k.carve(0, 30 * mm, 30 * mm, 77 * mm, 1, 20); CHECK(k.h[0][16] >= .39 * mm); const unsigned r = k.runout * 1e6; k.newBlank(); CHECK(k.h[0][16] == Koma::HIGH && !(k.touched & 3) && unsigned(k.runout * 1e6) != r);
        k.rub(0, 200, 1, 0); CHECK(k.play(0) > .1 * mm && k.tryBone(false) == 0 && !k.boneFits()); CHECK(k.mentor(3)[0].severity == 2); k.newBone(false); CHECK(k.t[0] == Koma::BONE); CHECK(k.grade(1).level < 3); k.moveMark(0, -9 * mm); CHECK(k.mark[0] > 0 && k.mark[0] < 2.5 * mm); k.moveMark(3, 99 * mm); CHECK(k.mark[3] < k.mark[4]); }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
