// g++ -std=c++17 -O2 -Isim/include sim/tests/test_kasagi.cpp -o /tmp/test_kasagi && /tmp/test_kasagi
// Numbers in brackets are the rows of the test table in the specification.
#include "kobo/st_kasagi.h"
#include "../web/keep.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
#define NEAR(a, b, t) do { ++n; const double A_ = (a), B_ = (b); if (!(std::fabs(A_ - B_) <= (t))) { ++bad; printf("FAIL line %d: %s is %.5g, expected %.5g within %.3g\n", __LINE__, #a, A_, B_, double(t)); } } while (0)
using K = Kasagi; static const double D = 180 / PI;
static K board() { K t(7); t.mark(K::L0); t.strike(); return t; }
static std::vector<double> save(K& t) { std::vector<double> v; IO o{true, v}; t.io(o); return v; }
static K load(std::vector<double> v) { K t; IO i{false, v}; t.io(i); t.heal(); return t; }
static K good(unsigned sd = 7);
struct Run { double slip, step, tFull, k, SF, P; };
template <class Fn> static Run glue(Fn F, int brads, bool block, double end = 20, double gap = 2e-5, double angle = 0) { K t = board(); while (!t.sawn()) t.pull(.7, 0, 1, 0); t.stack(); for (auto& l : t.h) for (int i = 0; i < K::NH; ++i) l[i] = i > 10 && i < 20 ? -gap : 0; t.setBrads(brads); t.setBlocks(block); if (angle < 0) t.block = true; for (int i = 0; i < 10; ++i) for (int j = 0; j < 4; ++j) t.brush((i + .5) / 10, (j + .5) / 4); t.close(); t.slip = 0; while (t.t < end - 1e-9) { t.F = F(t.t); t.clock(.01); } const double P = t.pressure() / 1e6; t.leaveIt(); return {t.slip * 1e3, t.step() * 1e3, t.tFull, t.quality(), t.safety(), P}; }

int main() {
    // ---------- the slope [1, 2] ----------
    NEAR(K::angle(.0922) * D, 14.01, .05); NEAR(K::angle(.057) * D, 21.97, .05); NEAR(K::angle(.080) * D, 16.04, .05); NEAR(K::angle(.100) * D, 12.95, .05); NEAR(K::L0, K::T / std::tan(K::A0), 1e-6); NEAR(K::S0, K::T / std::sin(K::A0), 1e-6);
    {   // [3, 4, 5] the side you cannot see
        for (double B : {.012, -.012}) { K::Kerf k; double m = 0; while (k.d < .09507) { k.pull(.7, 0, B); m += K::PULL_MIN; } NEAR(k.d * 1e3, 96.3, .05); NEAR(k.e[0], 0, 1e-12); NEAR(k.e[1] * 1e3, B > 0 ? 1.02 : -1.02, .05); }
        K::Kerf k; double m = 0; while (k.d < .09507) { k.pull(1, 0, .012); m += K::PULL_MIN; } NEAR(k.e[1] * 1e3, 2.05, .1); NEAR(m, 9.9, .4);
        // [6] turned every 24 mm and steered by what is seen
        for (double B : {.012, -.012}) { K::Kerf q; double last = 0; while (q.d < .09507) { if (q.d - last >= .024) { q.seen ^= 1; last = q.d; } q.pull(.7, std::clamp(-(q.e[q.seen] * 100 + q.th[q.seen]) / .04, -1., 1.), B); } CHECK(std::fabs(q.e[0]) < 1.5e-4 && std::fabs(q.e[1]) < 1.5e-4); }
        // small bites add up to the same cut as whole pulls
        K::Kerf a, b; for (int i = 0; i < 40; ++i) a.pull(.7, .3, .012); for (int i = 0; i < 400; ++i) b.pull(.7, .3, .012, .1); NEAR(a.d, b.d, 1e-9); NEAR(a.e[1], b.e[1], 2e-4);
    }
    {   // no line, no cut; and a cut stops at the far side
        K t(3); CHECK(t.pull(.7, 0) == 0 && t.k.d == 0); t.mark(.2); NEAR(t.L, .11, 1e-9); t.mark(.01); NEAR(t.L, .05, 1e-9); t.strike(); t.mark(.09); NEAR(t.L, .05, 1e-9); int i = 0; while (!t.sawn() && ++i < 200) t.pull(.7, 0); CHECK(i < 60); NEAR(t.k.d, t.slope(), 1e-9); const double m = t.shopMin; CHECK(t.pull(.7, 0) == 0 && t.shopMin == m);
        CHECK(!t.mentor(0).empty()); CHECK(!t.stacked && t.plane(0, 0, 1) == 0);
    }
    auto flat = [&](double hollow) { K t = board(); while (!t.sawn()) t.pull(.7, 0, 1, 0); t.stack(); for (auto& l : t.h) for (int i = 0; i < K::NH; ++i) { const double u = double(i) / (K::NH - 1); l[i] = -hollow * 4 * u * (1 - u); } return t; };
    {   // [7, 8, 9] the plane
        K t = flat(0); for (int i = 0; i < 10; ++i) t.plane(0, 0, 1); NEAR(t.h[1][10] * 1e3, -.80, .005); NEAR(K::light(t.h[1], 1), 0, 1e-9); NEAR(t.h[0][3], 0, 1e-12);
        K b = flat(0); for (int i = 0; i < 10; ++i) b.plane(0, 0, 1, 8e-5, -1); NEAR((b.h[1][10] - b.h[1][20]) * 1e3, .30, .02); NEAR(K::light(b.h[1], 1) * 1e3, .30, .02);
        K c = flat(3e-4); int k = 0; while (K::light(c.h[1], 1) + K::light(c.h[1], 0) > 2e-5 && k < 20) { c.plane(0, 0, 1); ++k; } CHECK(k >= 3 && k <= 5);
        // three paths make the whole slope flat, and a stroke in the middle only cannot dig a deep hollow
        K d = good(); CHECK(d.light() <= 5e-5); K e = flat(0); for (int i = 0; i < 30; ++i) e.plane(0, .3, .7); NEAR(-e.h[1][10], 8e-5, 1e-9);
        K hu = flat(-3e-4); for (int i = 0; i < 20; ++i) hu.plane(0, 0, 1); CHECK(hu.light() > 5e-5 && hu.hump() > 0); for (int i = 0; i < 40 && hu.plane(0, .05, .95) > 1e-8; ++i) {} for (int i = 0; i < 3; ++i) hu.plane(0, 0, 1); CHECK(K::light(hu.h[1], 1) < 1e-6 && K::light(hu.h[1], 0) < 1e-6);        // a hump stays until the middle is planed first
        CHECK(e.plane(.2, 0, 1) == 0);                                      // off the board
        K f = flat(0); for (int i = 0; i < 3; ++i) f.plane(.014, 0, 1); CHECK(f.h[1][5] < -2e-4 && f.h[2][5] < -2e-4 && f.h[0][5] == 0); CHECK(f.twist() < 0);
        // The master does not blame a missing awl on somebody who used it
        { K a; a.prick(0, .0035, 0); while (!a.through(0)) a.drill(0, .05, .2, 0, 0); bool blame = false, seen = false; for (auto& m : a.mentor(4)) { seen |= m.what.find("off its mark") != std::string::npos; blame |= m.fix.find("Use the awl first") != std::string::npos; } CHECK(a.missed(0) > 5e-4 && seen && !blame); }
        // A low edge must not trap the plane: whoever does what the master says (short strokes when it is high in the middle, long ones when it is low, in the lane with the most light) always ends without light, and within reason
        for (unsigned sd = 1; sd <= 24; ++sd) for (double c : {5e-5, 8e-5, 1.2e-4}) { K q(sd); q.mark(K::L0); q.strike(); while (!q.sawn()) { if (q.k.d - q.turned > .024) q.turnRound(); q.pull(.7, 0); } q.stack(); int took = 0; while (q.light() > 5e-5 && took < 80) { const double y = (q.worstLane() - 1) * .0287; if (q.hump() > 0) q.plane(y, .06, .94, c); else q.plane(y, 0, 1, c); ++took; } CHECK(q.light() <= 5e-5); CHECK(took <= (c < 6e-5 ? 60 : 40)); CHECK(q.lost() < .006); }
        { K lo = flat(0); lo.h[1][0] = -2e-4; for (int i = 0; i < 6; ++i) lo.plane(0, 0, 1); CHECK(lo.light() < 1e-6); }      // one low edge: six shavings reach it
    }
    {   // the angle follows what the saw and the plane really left
        K t = board(); NEAR(t.headAngle() * D, 14, .01); while (!t.sawn()) t.pull(.7, 0, 1, 0); t.k.e[0] = t.k.e[1] = 1e-3; NEAR(t.headAngle() * D, 14 - .60, .02); K p = flat(0); for (auto& l : p.h) for (int i = 0; i < K::NH; ++i) l[i] = 1e-3 * i / 10; NEAR(p.headAngle() * D, 14.60, .02); K o = board(); while (!o.sawn()) o.pull(.7, 0, 1, 0); o.stack(); for (auto& l : o.h) for (double& v : l) v = -1e-3; NEAR(o.lost() * 1e3, 4.13, .02);
    }
    // ---------- the glue [10 to 18] ----------
    auto rush = [](double t) { return std::min(8000., t * 8000); }; auto wait = [](double t) { return t < 4 ? 1200. : std::min(8000., 1200 + (t - 4) * 4000); };
    { const Run r = glue(rush, 0, false); NEAR(r.slip, 4.25, .22); NEAR(r.step, 1.03, .06); } NEAR(glue(rush, 2, false).slip, 2.04, .11); CHECK(glue(rush, 0, true).slip == 0);
    { const Run r = glue(wait, 2, false); CHECK(r.slip == 0); NEAR(r.tFull, 5.5, .1); NEAR(r.k, 1, .01); NEAR(r.SF, 5.8, .1); }
    { K t; t.brads = 2; double F = 0; for (t.F = 0; t.excess() <= 0; t.F += 1) F = t.F; NEAR(F / 1000, 1.54, .02); double m = 0; while (K::mu(m) < std::tan(K::A0)) m += .001; NEAR(m, 3.64, .05); }
    { const Run r = glue([](double t) { return t < 4 ? 1200. : 3020.; }, 2, false); NEAR(r.P, .37, .01); NEAR(r.k, .34, .05); NEAR(r.SF, 2.0, .05); } { const Run r = glue([](double t) { return t < 18 ? 1200. : 8000.; }, 2, false, 25); NEAR(r.k, .65, .05); NEAR(r.SF, 3.8, .05); } { const Run r = glue(wait, 2, false, 20, 2e-4); NEAR(r.k, .50, .05); NEAR(r.SF, 2.9, .05); }
    {   // dry, half brushed, never squeezed
        K t = good(); CHECK(t.cured); { K e = board(); while (!e.sawn()) e.pull(.7, 0, 1, 0); e.stack(); for (auto& l : e.h) for (double& v : l) v = 0; e.setBrads(2); e.setBlocks(true); e.brush(.05, .1); for (int i = 0; i < 10; ++i) for (int j = 0; j < 4; ++j) e.brush((i + .5) / 10, (j + .5) / 4); e.close(); e.clock(3.7); e.squeeze(7600); e.clock(.5); K off = e; e.leaveIt(); off.squeeze(-7600); off.leaveIt(); CHECK(e.safety() > 4); CHECK(off.safety() < 2); }   /* clamps let off again hold nothing */ K u(5); u.squeeze(5000); CHECK(u.F == 0); u.close(); CHECK(!u.closed); u.brush(.05, .1); CHECK(u.open && u.spread() < .1); u.close(); CHECK(u.closed); u.brush(.5, .5); CHECK(u.spread() < .1); u.squeeze(99999); NEAR(u.F, 9100, 1e-9); u.squeeze(-99999); CHECK(u.F == 0); u.clock(3); CHECK(u.t > 2.9); u.leaveIt(); CHECK(u.cured && u.safety() < .1); CHECK(!u.mentor(1).empty() && u.mentor(1)[0].severity == 2); const double m = u.t; u.clock(5); CHECK(u.t == m); u.cutApart(); CHECK(!u.cured && u.t == 0 && u.spread() == 0 && u.safety() == 5.8);
        K w(5); w.brush(.5, .5); w.close(); w.squeeze(8000); w.clock(1); CHECK(w.slip > 5e-4); CHECK(w.setBack() && w.slip == 0 && w.F == 0); w.squeeze(8000); w.clock(6); CHECK(!w.setBack()); CHECK(w.slip > 0); K z(5); z.setBrads(9); CHECK(z.brads == 2);
    }
    {   // the back of the head: the seam walks to 43 mm behind the nut line
        K t = good(); NEAR(t.headT, .0129, .0002); NEAR(t.seamAt() * 1e3, 43.3, .9); NEAR(K::HEAD_T / std::sin(K::A0) * 1e3, 53.3, .2); K u(1); CHECK(u.planeBack(1) == 0); u.sawBack(); CHECK(!u.waste);
    }
    // ---------- the rod [19 to 21] ----------
    { K t; for (double& v : t.g) v = .0095; NEAR(t.left(1) * 1e3, 5.1, .01); for (double& v : t.g) v = .0105; NEAR(t.left(1) * 1e3, 4.1, .01); for (double& v : t.g) v = .0107; CHECK(!t.mentor(2).empty()); for (double& v : t.g) v = .0120; NEAR(t.left(1) * 1e3, 2.6, .01); for (double& v : t.g) v = .0122; CHECK(t.mentor(2)[0].severity == 2); t.relay(); CHECK(t.deepest() < t.rodH); }
    { K t; t.stop = .0095; for (int i = 0; i < 10; ++i) t.chop(1); int d = 0; while (t.lowest() < .0095 - 1e-9 && d < 40) { t.plough(0, .4, .9); ++d; } CHECK(d == 15); NEAR(t.g[10], .0095, 1e-9); CHECK(t.g[0] > .0095); for (int i = 0; i < 9; ++i) t.plough(0, .4, 1); NEAR(t.g[10], .0095, 1e-9); }
    {   // no pocket: the plough cannot start there. A tight nut end stops the rod. A leaning hand widens the groove
        K t; t.rodH = .0095; t.stop = .0095; for (int i = 0; i < 20; ++i) t.plough(0, .4, 1); CHECK(t.g[0] == 0 && t.g[1] == 0 && t.g[2] == 0 && t.g[4] > .009); CHECK(t.seat() == 1); for (int i = 0; i < 7; ++i) t.openNut(1); CHECK(t.nutFits() && t.seat() == 2 && !t.seated); for (int i = 0; i < 9; ++i) t.chop(1); CHECK(t.seat() == 2); t.chop(.5); CHECK(t.seat() == 0 && t.seated); CHECK(t.low() < 1e-4 && t.rodLoose() < 1e-4); const double g5 = t.g[5]; t.plough(0, .4, 1); t.chop(1); CHECK(t.g[5] == g5);
        { K c; c.g[1] = .003; c.chop(1); NEAR(c.g[0], .001, 1e-12); NEAR(c.g[1], .003, 1e-12); }        // it does not dig where it is deep already
        K u; for (int i = 0; i < 6; ++i) u.plough(.08, .4, 1, 1); NEAR(u.play() * 1e3, 6 * .15 * .65, .01); CHECK(u.w[0] == K::IRON_W); CHECK(u.play() > 3e-4 && u.rodLoose() > 0); CHECK(!u.mentor(2).empty()); K s; for (double& v : s.g) v = s.rodH + 4e-4; s.nutW = .0095; CHECK(s.seat() == 0); CHECK(s.rodLoose() > 3e-4); s.bedIt(); CHECK(s.rodLoose() == 0);
    }
    {   // [21] the depth of the groove does not change the bow, but the iron breaks through later: worked out as Neck::stiffness does, with the channel as deep as ours
        auto EI = [](const Neck& q, double x, double deep) { auto e = q.stiffness(x); const double w = .0056, z0 = -deep, z1 = -Neck::ROD_DEEP, E = -Neck::E_NECK, h = z1 - z0; return e[0] + E * w * h * std::pow((z0 + z1) / 2 - e[1], 2); }; Neck q(1); q.rough(0); const double a = EI(q, .15, .0095), b = EI(q, .15, .0120); CHECK(a > b); CHECK((a - b) / a < .04);
    }
    // ---------- tenon and bolts [22 to 27] ----------
    NEAR(K::pushFor(1e-4), 15, 1); NEAR(K::pushFor(0), 190, 1); NEAR(K::pushFor(-5e-5), 277.5, 1); NEAR(K::preload(1), 630, 6.3); NEAR(K::dropFor(0) * 1e3, 1.60, .03); NEAR(K::dropFor(.1) * 1e3, .75, .03); NEAR(K::dropFor(.2), 0, 3e-5);
    auto joint = [&](bool dowel) { K t(4); while (t.cut < 4) t.sawTenon(.7, 0); int side = 0; while (t.clear() < 1.2e-4) t.pare(side ^= 1); if (dowel) t.setDowel(); t.setInserts(); return t; };
    { K t = joint(false); CHECK(t.drive(60) == 1); int r = 0; while (t.Tq < 2.99 && !t.strip) r = std::max(r, t.key(.01)); CHECK(r == 2 && t.strip && t.crush); CHECK(!t.mentor(3).empty() && t.mentor(3)[0].severity == 2); t.mendBolts(); CHECK(t.dowel && !t.strip && t.Tq == 0); }
    { K t = joint(true); CHECK(t.drive(60) == 1); while (t.Tq < 2.99) t.key(.01); CHECK(!t.strip && t.crush); while (!t.strip) t.key(.01); K u = joint(true); u.drive(60); u.key(.5); CHECK(u.Tq == 0 && u.standOff() > 3e-4); u.key(.5); CHECK(u.standOff() == 0 && u.Tq > 1 && u.openAt() == 0); u.key(-9); CHECK(u.Tq == 0 && u.turn == 0); u.pullOut(); CHECK(!u.home); }
    { K t; CHECK(t.drive(400) == 0 && !t.split); while (t.cut < 4) t.sawTenon(.7, 0); CHECK(t.clear() < 0); CHECK(t.drive(50) == 0 && !t.home); CHECK(t.push() > 60 && !t.mentor(3).size()); t.push_ = 100; CHECK(t.mentor(3).size()); t.tw = t.mw + 1.2e-4; CHECK(t.drive(500) == 2 && t.split && !t.home); t.mendBlock(); t.tw = t.mw - 5e-4; CHECK(t.mentor(3).size()); t.shim(); CHECK(t.clear() < 3e-4); CHECK(t.key(1) == 0 && t.Tq == 0); }
    { K t; for (double& v : t.sh) v = 0; NEAR(t.gap0() * 1e3, 1.75, .01); t.sh[2] = t.sh[3] = 6e-4; NEAR(t.gap0() * 1e3, -.41, .01); for (double& v : t.sh) v = 3e-4; NEAR(t.gap0() * 1e3, 1.75, .01); t.sh[0] = t.sh[2] = 5e-4; NEAR(std::fabs(t.side0()) * 1e3, 1.37, .01);
      // the sign: paring the proud side on the next bench must bring the neck back to the middle
      Neck q(3); q.side0 = t.side0(); q.heel[0] = q.heel[2] = 2e-4; NEAR(q.sideways() * 1e3, 0, .01); K u; u.sh[2] = u.sh[3] = 6e-4; Neck r(3); r.gap0 = u.gap0(); r.heel[2] = r.heel[3] = 6e-4; NEAR(r.saddleGap() * 1e3, 1.75, .01); }
    // ---------- tuner holes [28 to 30] ----------
    NEAR(K::tearFor(3e-4, 1e-3, false) * 1e3, 7.2, .05); CHECK(K::tearFor(3e-4, 1e-3, true) == 0 && K::tearFor(1e-4, 1e-3, false) == 0 && K::tearFor(3e-4, 3e-3, false) == 0); for (int i = 0; i < 3; ++i) { K t; t.hole[0].tx = i + 1; NEAR(t.exitShift(0) * 1e3, i == 0 ? .26 : i == 1 ? .51 : .77, .01); } NEAR(K::clearA(0) * 1e3, 2.16, .02); NEAR(K::clearA(5e-4) * 1e3, 1.66, .02); NEAR(K::clearA(1e-3) * 1e3, 1.16, .02);
    {   // a hand that watches the squares, and one that does not
        auto bore = [](K& t, int i, double p, bool look, bool light) { int c = 0; while (!t.through(i) && ++c < 9000) { const auto& h = t.hole[i]; const double sx = look ? std::clamp(-(h.tx * 1.2 + h.bx) / 6, -1., 1.) : 0, sy = look ? std::clamp(-(h.ty * 1.2 + h.by) / 6, -1., 1.) : 0; t.drill(i, 1 / 60., light && h.z > .0122 ? .15 : p, sx, sy); } return c; };
        int upright = 0, leaning = 0; for (unsigned sd = 1; sd <= 30; ++sd) { K a(sd), b(sd); a.prick(1, 1e-3, 0); a.backed = true; bore(a, 1, .5, true, true); upright += a.tilt(1) <= 1.5 && a.missed(1) <= 5e-4 && a.hole[1].tear == 0; bore(b, 1, .5, false, false); leaning += b.tilt(1) > 1; CHECK(b.missed(1) > 5e-4 && b.hole[1].tear > 4e-3); } CHECK(upright >= 29); CHECK(leaning >= 25);
        K t(2); const int c = bore(t, 0, .5, true, true); CHECK(c > 200 && c < 900); CHECK(t.hole[0].tear == 0); t.plug(0); CHECK(!t.hole[0].begun); K o(2); o.over = true; CHECK(o.drill(0, 1, 1, 0, 0) == 0 && o.hole[0].z < 1e-9); o.over = false; while (o.hole[0].z < .0128) o.drill(0, .02, .5, 0, 0); o.over = true; bore(o, 0, 1, false, false); CHECK(o.through(0) && o.hole[0].tear == 0);
        K w(2); w.cured = true; w.held = 100; w.hole[0].z = .0140; w.hole[0].begun = true; w.drill(0, .001, .7, 0, 0); K x(2); x.hole[0].z = .0140; x.hole[0].begun = true; x.drill(0, .001, .7, 0, 0); NEAR(w.hole[0].tear, 2 * x.hole[0].tear, 1e-9); const double was = x.hole[0].tear; x.mendTear(0); CHECK(x.hole[0].tear < was * .2);
        CHECK(!K(1).prick(0, .01, 0)); for (int i = 0; i < 6; ++i) NEAR(K().wall(i) * 1e3, i == 0 || i == 5 ? 7 : 9, .9);
    }
    {   // the outline
        K t; CHECK(t.around() == 0 && !t.freed()); for (int i = 0; i < K::NO; ++i) CHECK(t.sawEdge(i, 1e-3)); CHECK(t.freed()); CHECK(!t.sawEdge(3, 0)); NEAR(t.rough(), 1e-3, 1e-9); for (int r = 0; r < 12; ++r) for (int i = 0; i < K::NO; ++i) t.file(i); NEAR(t.rough(), 0, 1e-9); K u; u.sawEdge(20, -2e-3); NEAR(u.inside(), 2e-3, 1e-9); u.file(20); NEAR(u.inside(), 2e-3, 1e-9); CHECK(!u.sawEdge(-1, 0) && !u.sawEdge(K::NO, 0) && !u.sawEdge(1, .02)); for (const auto& e : K::edge()) NEAR(std::hypot(e.nx, e.ny), 1, 1e-6); NEAR(K::edge()[0].x, -.023, 1e-6); NEAR(K::edge()[K::NO - 1].x, .023, 1e-6);
    }
    {   // rank: nothing done is an apprentice, all of it is a master, and each check can fail alone
        CHECK(K(1).grade().level == 0); K t = good(); if (t.grade().level != 3) for (auto& c : t.grade().checks) printf("%d %s\n", c.second, c.first.c_str()); CHECK(t.grade().level == 3); K a = t; a.Tq = 3; a.crush = true; CHECK(a.grade().level < 3); K b = t; b.hole[2].tear = .005; CHECK(b.grade().level == 2); K c = t; c.slip = 2e-3; CHECK(c.grade().level == 0); for (int k = 0; k < 5; ++k) for (auto& q : t.mentor(k)) CHECK(q.severity == 0); for (unsigned sd = 1; sd < 12; ++sd) CHECK(good(sd).grade().level == 3);
        K e(9); for (int k = 0; k < 5; ++k) CHECK(e.mentor(k).empty());      // an untouched bench says nothing
    }
    {   // [31] nothing here touches the old benches: the same neck and the same setup as before for the same seed
        for (unsigned sd = 1; sd <= 40; ++sd) { Neck q(sd); std::mt19937 r(sd * 131 + 17); std::uniform_real_distribution<double> u(-1, 1); CHECK(q.gap0 == (-.4 + .5 * u(r)) * 1e-3); }
    }
    {   // what is saved comes back the same: after every kind of work, and when the save was cut off at any length
        K t = good(3); auto v = save(t); K u = load(v); CHECK(save(u) == v); CHECK(u.grade().level == 3); K fresh(5); auto f = save(fresh); CHECK(save(*std::make_unique<K>(load(f))) == f);
        for (size_t cut = 1; cut < v.size(); cut += 1) { std::vector<double> p(v.begin(), v.begin() + cut); K o = load(p); CHECK(std::isfinite(o.safety()) && std::isfinite(o.headAngle()) && std::isfinite(o.light()) && o.headT > 0 && o.L > 0 && o.tw > 0 && o.cut >= 0 && o.cut <= 4); for (int k = 0; k < 5; ++k) for (auto& q : o.mentor(k)) CHECK(q.what.find("nan") == std::string::npos && q.why.find("nan") == std::string::npos); o.grade(); o.pull(.7, 0); o.plane(0, 0, 1); o.clock(.1); o.plough(0, .4, 1); o.key(.1); o.drill(0, .1, .5, 0, 0); }
        K w(6); w.strike(); for (int i = 0; i < 9; ++i) w.pull(.7, .2); w.turnRound(); auto s = save(w); K x = load(s); w.pull(1, -.5); x.pull(1, -.5); CHECK(save(w) == save(x)); w.drill(1, .5, .5, 0, 0); x.drill(1, .5, .5, 0, 0); CHECK(save(w) == save(x));       // the same hand after coming back
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}

// A whole neck made with care, by the same acts the page uses
static K good(unsigned sd) {
    K t(sd); t.mark(K::L0); t.strike(); while (!t.sawn()) { if (t.k.d - t.turned > .024) t.turnRound(); const int f = t.k.seen; t.pull(.7, std::clamp(-(t.k.e[f] * 100 + t.k.th[f]) / .04, -1., 1.)); } t.stack(); for (double y : {-.0287, 0., .0287}) for (int i = 0; i < 40 && t.plane(y, .05, .95, 5e-5) > 1e-7; ++i) {} for (int i = 0; i < 40 && (t.light() > 3e-5 || std::fabs(t.twist()) > 1e-4); ++i) for (int l = 0; l < 3; ++l) if (t.twist() * (l - 1) > -1e-4) t.plane((l - 1) * .0287, 0, 1, 5e-5);
    t.setBrads(2); t.setBlocks(true); for (int i = 0; i < 10; ++i) { for (int j = 0; j < 4; ++j) t.brush((i + .5) / 10, (j + .5) / 4); t.clock(.1); } t.close(); t.squeeze(1200); t.clock(4); for (int i = 0; i < 20; ++i) { t.squeeze(400); t.clock(.1); } t.leaveIt(); for (int i = 0; i < 3; ++i) if (t.arrow[i]) t.turnBlock(i); t.glueHeel(); t.sawBack(); while (t.headT > K::HEAD_T + 1e-5) t.planeBack(1); t.gluePlate();
    for (int i = 0; i < 9; ++i) t.chop(1); t.chop((t.rodH - .009) / .001 + .05); t.stop = t.rodH + 5e-5; for (int i = 0; i < 20; ++i) t.plough(.072, .4, 1); while (!t.nutFits()) t.openNut(1); t.seat();
    while (t.cut < 4) { t.sawTenon(.7, std::clamp(-(t.s.e[t.s.seen] * 100 + t.s.th[t.s.seen]) / .04, -1., 1.)); } int side = 0; while (t.clear() < 1.2e-4) t.pare(side ^= 1); t.setDowel(); t.setInserts(); t.drive(50); t.key(K::REACH / K::PITCH + .1);
    for (int i = 0; i < K::NO; ++i) t.sawEdge(i, 0); t.backed = true; for (int i = 0; i < 6; ++i) { t.prick(i, 0, 0); while (!t.through(i)) { const auto& h = t.hole[i]; t.drill(i, 1 / 60., h.z > .012 ? .15 : .5, std::clamp(-(h.tx * 1.2 + h.bx) / 6, -1., 1.), std::clamp(-(h.ty * 1.2 + h.by) / 6, -1., 1.)); } } return t;
}
