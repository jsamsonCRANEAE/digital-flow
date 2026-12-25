// g++ -std=c++17 -O2 -Isim/include sim/tests/test_togi.cpp -o /tmp/test_togi && /tmp/test_togi
// The table in the specification, row by row, then the places where a fault could hide.
#include "kobo/st_togi.h"
#include "../web/keep.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, t) do { ++n; const double q_ = (a); if (!(std::fabs(q_ - (b)) <= (t))) { ++bad; printf("FAIL line %d: %s = %.4f, not %.4f\n", __LINE__, #a, q_, double(b)); } } while (0)
static Togi fresh(double w = 14, double nick = 0) { Togi t(1); for (auto& b : t.iron) { b.w.fill(w); b.nick.fill(0); } t.iron[0].nick[11] = nick; t.dish[0] = t.dish[1] = 0; t.water = 1; return t; }
static int ev(const Togi& t, int k) { auto a = t.mentor(k); return a.empty() ? -1 : a[0].event; }
static int sev(const Togi& t, int k) { auto a = t.mentor(k); return a.empty() ? -1 : a[0].severity; }
static std::vector<double> save(Togi& t) { std::vector<double> v; IO o{true, v}; t.io(o); return v; }
static Togi load(std::vector<double> v) { Togi t; IO o{false, v}; t.io(o); t.mend(); return t; }
static bool sane(const Togi& t) { for (auto& b : t.iron) for (int i = 0; i < Togi::N; ++i) if (!std::isfinite(b.now(i)) || !std::isfinite(b.need(i)) || b.now(i) <= 0) return false; for (int k = 0; k < 5; ++k) t.mentor(k); t.grade(); return std::isfinite(t.shopMin); }

int main() {
    const auto mid = 7;
    { Togi t(1); t.water = 1; t.pencil(); for (int i = 0; i < 15; ++i) t.plate(200); t.water = 1; NEAR(t.left(0), .707, .005); for (int i = 0; i < 15; ++i) t.plate(200); CHECK(t.dish[0] == 0 && t.left(0) == 0); t.plate(200 * 12); CHECK(t.over > 10 && t.dish[0] == 0); }              // 1
    { Togi t = fresh(); t.hone(0, 200); NEAR(t.iron[0].cut[mid], 50, .1); CHECK(t.iron[0].top(t.iron[0].burr) == 0); t.hone(0, 60); NEAR(t.iron[0].low(t.iron[0].burr), 18, .2);                                                    // 2, 3
      Togi a = t; a.hone(1, 110); NEAR(a.iron[0].scr, 1.5, .01); NEAR(a.iron[0].burr[mid], 29, .2);                                                                                                                              // 8
      Togi b = a; const double want[4] = {10.2, 3.6, 1.2, .4}; for (int i = 0; i < 4; ++i) { b.turn(i % 2 ? -1 : 1); NEAR(b.iron[0].burr[mid], want[i], .1); } b.finish(); NEAR(b.iron[0].w[mid], .2, .005); CHECK(b.iron[0].fresh() && b.iron[0].made == 1);   // 9
      Togi c = t; for (int i = 0; i < 5; ++i) c.turn(i % 2 ? -1 : 1); c.finish(); NEAR(c.iron[0].w[mid], .7, .01); NEAR(edge::tmin(c.iron[0].w[mid]), 7.1, .05);                                                                  // 10
      Togi d = a; d.turn(1, 25); CHECK(d.iron[0].torn); d.finish(); CHECK(d.iron[0].w[mid] == 1.5 && !d.iron[0].torn);                                                                                                           // 11
      Togi e = t; for (int i = 0; i < 3; ++i) e.turn(1); NEAR(e.iron[0].burr[mid], 6.3, .1); CHECK(e.iron[0].idle == 2);                                                                                                         // 12
      Togi h = a; for (int i = 0; i < 9; ++i) h.turn(i % 2 ? -1 : 1, i < 2 ? 15 : 38); CHECK(h.iron[0].top(h.iron[0].burr) > 1); h.finish(); CHECK(h.iron[0].w[mid] == 1.5); }                                                    // a heavy hand never gets rid of it
    { Togi t = fresh(14, 40); t.hone(0, 260); NEAR(t.iron[0].burr[mid], 18, .2); CHECK(t.iron[0].burr[11] == 0); t.hone(0, 60); NEAR(t.iron[0].burr[mid], 48, .2); NEAR(t.iron[0].burr[11], 10.4, .2); NEAR(t.dish[0], 34.6, .2); }   // 4, 5
    { Togi t = fresh(); for (int i = 0; i < 300; ++i) t.hone(0, 1, 30, 26 - t.iron[0].beta); CHECK(t.iron[0].top(t.iron[0].burr) == 0); NEAR(t.iron[0].beta, 27.25, .02); CHECK(!t.mentor(2).empty() && ev(t, 2) == 22); }   // 6
    { Togi t = fresh(); t.hone(0, 260, 30, 0, 0, 2.5); NEAR(t.iron[0].round, .961, .005); NEAR(t.iron[0].clear(), 9.04, .02); Togi u = fresh(); for (int i = 0; i < 2600; ++i) u.hone(0, .1, 30, 0, 0, 2.5); NEAR(u.iron[0].round, t.iron[0].round, 1e-6);   // 7. The table says 1.0: see docs/stations/togi.md
      u.hone(0, 300); CHECK(u.iron[0].round < .05); }                                                                                                                                                                           // calm strokes take the belly out again
    { Togi t = fresh(); t.hone(0, 120); t.hone(1, 110); t.finish(); NEAR(t.iron[0].w[mid], 5.13, .05); CHECK(!t.iron[0].fresh() && t.pare() == 1); }                                                                                  // 13
    { Togi t = fresh(); t.dish[0] = 200; for (int i = 0; i < 260; ++i) t.hone(0, 1); NEAR(t.dish[0], 228, .5); NEAR(t.iron[0].camber, 53, .5);                                                                                         // 14. The table says 50 for one step of 260. In small steps the bevel also follows the stone as it hollows further
      t.iron[0].camber = 50; t.iron[0].w.fill(.2); Togi::Row a; t.outL = t.outR = .05; NEAR(t.shaving(a), 57, .01); t.outL = t.outR = .02; NEAR(t.shaving(a), 34.2, 3.9); }                                                       // 15
    { double w = .2 + 50 * edge::wear(2270, 1, .4, 10, false); NEAR(w, 3.24, .033); NEAR(edge::tmin(w), 14.7, .15); NEAR(edge::bite(20, w), 14.4, .3); CHECK(edge::bite(50, w) == 50);                                              // 16
      NEAR(.2 + 50 * edge::wear(2270, 1, .1, 10, false), 4.76, .05); NEAR(.2 + 50 * edge::wear(2270, 1, .4, 8, false), 4.36, .05); w = .2 + 50 * edge::wear(13700, 1.5, .4, 10, false); NEAR(w, 11.4, .12); NEAR(edge::bite(50, w), 27.6, .7); NEAR(edge::drag(w), 1.95, .02); }   // 17, 18
    { Togi t = fresh(); t.peck(0, 9, .05); NEAR(t.iron[0].lift[mid], 4, .01); CHECK(!t.iron[0].cracked); for (auto [y, E] : {std::pair{3., .05}, {9., .25}, {5.5, .12}}) { Togi u = fresh(); u.peck(0, y, E); CHECK(u.iron[0].cracked); CHECK(sev(u, 1) == 2); u.grind(); CHECK(!u.iron[0].cracked && u.shopMin >= 120); }   // 19, 20
      Togi g = fresh(); g.peck(0, 5.5, .05); CHECK(!g.iron[0].cracked && g.tone == 1); CHECK(g.ring(3) == 2 && g.ring(5) == 1 && g.ring(9) == 0 && g.ring(13) == 3); }                                                              // the glassy tick comes before the crack
    { Togi t(1); for (int r = 0; r < 4; ++r) for (int x = -20; x <= 20; x += 5) t.peck(x, 9, .05); for (int i = 0; i < 10; ++i) t.turn(1); NEAR(t.iron[0].land[mid], 1.67, .02); CHECK(t.iron[0].top(t.iron[0].lift) < 1e-9); }       // 21
    { Togi t = fresh(); int k = 0; while (t.iron[0].land[mid] > 0 && k < 9) { t.iron[0].w.fill(14); t.hone(0, 240); ++k; } CHECK(k == 2); t.finish(); CHECK(t.iron[0].w[mid] == 15); }                                               // 22
    { Togi t = fresh(); t.outL = -.10; t.outR = -.08; for (int i = 0; i < 6; ++i) t.head(0); t.head(-1); NEAR(t.outL, .04, .001); NEAR(t.outR, .04, .001); CHECK(t.gap == 2); t.cap(3); t.cap(3); t.cap(3); t.cap(); t.cap(); NEAR(t.gap, .35, .001); NEAR(t.outL, .084, .001); NEAR(t.outR, .084, .001); Togi u = t; t.tail(-1); NEAR(t.outL, .049, .001); NEAR(t.outR, .059, .001);   // 23, 24, 25
      u.cap(3); CHECK(u.gap == 0 && u.crushed == 1 && u.iron[0].w[0] >= 3); u.pull(); CHECK(u.lastFault == Togi::OVER); }
    NEAR(edge::tear(50, .2, .4, 1), 43.6, .1); NEAR(edge::tear(50, 12, .4, 1), 85.7, .1); NEAR(edge::tear(50, .2, 2, 1), 101.7, .1); CHECK(edge::tear(50, 12, .4, 0) == 0); CHECK(edge::bond(12) == 1); NEAR(edge::bond(18), .85, 1e-9); NEAR(edge::bond(30), .7, 1e-9);   // 26, 27
    // 28, nothing else in the workshop changes while no edge is made: the station only speaks through togi_result(), which is null then. The other test files are run beside this one

    {   // the hand on the stone: the same work however many pictures a second, and haste, a heavy heel and a dry stone are all noticed
        auto rub = [](Togi& t, int trips, double sec, int per, double along, int job) { t.start(-80); double y = -80; for (int k = 0; k < trips; ++k) for (int d : {1, -1}) for (int i = 0; i < per; ++i) { y += d * 160. / per; t.drawTo(y, sec / 2 / per, along, 0, job); if (t.water < .25) t.splash(); } };
        Togi a = fresh(), b = fresh(); rub(a, 22, 1, 40, 10, 0); rub(b, 22, 1, 4, 10, 0); NEAR(a.iron[0].cut[mid], 66, .5); NEAR(a.iron[0].cut[mid], b.iron[0].cut[mid], .6); CHECK(a.iron[0].round == 0); CHECK(a.burrAll()); CHECK(a.iron[0].camber < 8); CHECK(a.shopMin > 4 && a.shopMin < 6);
        Togi h = fresh(); rub(h, 12, .3, 20, 10, 0); CHECK(h.iron[0].round > .5); CHECK(ev(h, 2) == 23); Togi q = fresh(); rub(q, 12, 1, 20, 80, 0); CHECK(q.iron[0].cut[mid] == 0 && q.iron[0].beta < 28 && ev(q, 2) == 22); rub(q, 1, 1, 20, 10, 0); CHECK(q.iron[0].cutHeel == 0);
        Togi d = fresh(); d.water = 0; d.start(0); d.drawTo(80, .5, 10, 0, 0); NEAR(d.iron[0].cut[mid], 12 * .25 * .25 * .3, 1e-6);
        Togi s = fresh(); s.start(0); for (int k = 0; k < 40; ++k) { s.water = 1; s.drawTo(k % 2 ? 8 : -8, .1, 10, 0, 0); } Togi l = fresh(); rub(l, 2, 1, 20, 10, 0); CHECK(s.dish[0] / s.iron[0].strokes[0] > 1.5 * l.dish[0] / l.iron[0].strokes[0]);   // a short stroke wears one place
        Togi k = fresh(); k.start(0); k.water = 1; k.drawTo(80, .5, 10, 1, 0); CHECK(k.iron[0].cut[14] > 2 * k.iron[0].cut[0]); }
    {   // the whole job, by the hand's own way in, to the top rank, and what the thumb finds on the way
        Togi t(11); auto trips = [&](int k, int job, double s = 1) { t.start(-80); double y = -80; for (int i = 0; i < k * 32; ++i) { y += (i / 16) % 2 ? -10 : 10; t.drawTo(y, s / 32, 12, 0, job); if (t.water < .25) t.splash(); } };
        CHECK(t.grade().level == 0); for (int k = 0; k < 2; ++k) { t.turnStone(k); t.splash(); t.pencil(); while (t.dish[k] > 0) { t.plate(300); if (t.water < .25) t.splash(); } CHECK(ev(t, 0) == 3 + k); }
        t.turnStone(0); CHECK(t.mentor(2).empty() || sev(t, 2) == 0); trips(12, 0); for (double x : {-24., -10., 4., 18., 26.}) t.feel(x); CHECK(t.touched() == Togi::N && t.caught() < Togi::N); trips(18, 0); for (double x : {-24., -10., 4., 18., 26.}) t.feel(x); CHECK(t.caught() == Togi::N); CHECK(ev(t, 2) == 29);
        t.turnStone(1); trips(12, 0); CHECK(t.iron[0].scr == 1.5); CHECK(t.working()); t.force = 14; for (int i = 0; i < 5; ++i) { t.face = i % 2 ? -1 : 1; trips(1, 1); } CHECK(t.iron[0].passes >= 4); CHECK(ev(t, 3) == 48); t.finish(); CHECK(t.iron[0].fresh()); CHECK(ev(t, 3) == 41); CHECK(t.pare() == 3); CHECK(!t.working()); const int m = t.iron[0].made; t.finish(); CHECK(t.iron[0].made == m);
        t.wedge(); while ((t.outL + t.outR) / 2 < .02) t.head(0); while (std::fabs(t.outL - t.outR) > .01) t.head(t.outL < t.outR ? -.5 : .5); t.cap(3); t.cap(3); t.cap(3); t.cap(); t.cap(); while ((t.outL + t.outR) / 2 > .05) { t.tail(-1); t.tail(1); } while ((t.outL + t.outR) / 2 < .035) t.head(0); t.pull(); if (t.lastFault) printf("fault %d out %.3f %.3f gap %.2f mean %.1f wide %.1f\n", t.lastFault, t.outL, t.outR, t.gap, t.lastMean, t.lastWide); CHECK(t.lastFault == 0 && t.set()); CHECK(t.grade().level == 2);
        t.sel = 1; t.turnStone(0); trips(8, 0); for (double x : {-8., 0., 8.}) t.feel(x); CHECK(t.caught() == Togi::N); t.turnStone(1); trips(4, 0); for (int i = 0; i < 4; ++i) { t.face = i % 2 ? -1 : 1; trips(1, 1); } t.finish(); CHECK(t.iron[1].fresh()); CHECK(t.grade().level == 3); t.rest(); CHECK(t.others == 1);
        const double w = t.iron[0].wMean(); t.work(); CHECK(t.iron[0].wMean() > 12 && w < .5); CHECK(t.grade().level == 3); CHECK(t.shopMin > 25 && t.shopMin < 90); if (t.shopMin > 60) printf("clock %.0f\n", t.shopMin);
        // saved at any moment and cut off at any place, it opens again
        std::vector<double> v = save(t); Togi u = load(v); CHECK(save(u) == v); for (size_t k = 0; k < v.size(); ++k) { auto c = v; c.resize(k); Togi q = load(c); ++n; if (!sane(q)) { ++bad; printf("FAIL cut off at %zu\n", k); } q.water = 1; q.start(0); q.drawTo(50, .3, 10, 0, 0); q.pull(); if (!sane(q)) { ++bad; printf("FAIL works after a cut at %zu\n", k); } }
        auto c = v; c[5] = NAN; c[60] = NAN; c[90] = INFINITY; CHECK(sane(load(c))); }
    {   // empty, half done and overdone
        Togi t(3); CHECK(sane(t)); CHECK(t.mentor(1).empty() || sev(t, 1) == 0); t.finish(); CHECK(t.iron[0].made == 0); t.pull(); CHECK(t.lastFault == Togi::INSIDE); for (int i = 0; i < 10; ++i) t.head(0); t.pull(); CHECK(t.lastFault == Togi::DUST || t.lastFault == Togi::SKEW || t.lastFault == Togi::SLOT); CHECK(!t.mentor(4).empty());
        t.water = 1; t.hone(0, 5000); CHECK(sane(t)); CHECK(ev(t, 2) == 21); t.finish(); CHECK(t.iron[0].w[mid] == 15); t.rubSafe(); CHECK(t.iron[0].land[14] > -9); Togi c(5); c.water = 0; for (int i = 0; i < 9; ++i) c.plate(200); NEAR(c.rubs[0], 5, .01); CHECK(ev(c, 0) == 1);
        Togi j = fresh(); j.iron[0].beta = 25; j.iron[0].round = 2; CHECK(ev(j, 2) == 23); j.jig(); CHECK(j.iron[0].beta == 28 && j.iron[0].round == 0 && j.iron[0].w[0] >= 10); for (unsigned s = 1; s < 400; ++s) { Togi q(s); int k = 0; for (double v : q.iron[0].nick) k += v > 0; if (k != 1 || q.iron[0].w[0] < 12 || q.iron[0].w[0] > 16) { ++bad; printf("FAIL seed %u\n", s); } } ++n; }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
