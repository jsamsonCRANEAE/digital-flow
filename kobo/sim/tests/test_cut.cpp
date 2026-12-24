// g++ -std=c++17 -O2 -Isim/include sim/tests/test_cut.cpp -o /tmp/test_cut && /tmp/test_cut
#include "kobo/Cut.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static void split(Cut& c, double angle = 0, double at = .5) { for (int k = 0; k < 200 && !c.riven; ++k) c.rive(angle, at); }
// Handle low from the corner, turn the board whenever the far end would go blind, change ends half way, wedge the kerf when it closes
static int saw(Cut& c, int p, int press = 0) { c.gauge(p); int near = 0, end = 0, turns = 0; auto& q = c.piece[p]; for (int k = 0; k < 9000 && !q.apart(); ++k) { if (q.sawn() > .3) c.wedge(p); if (end == 0 && q.sawn() > .5) { end = 1; ++turns; } if (c.farEnd(p, near, end, false) == 2) { near = 1 - near; ++turns; if (c.farEnd(p, near, end, false) == 2) { c.pull(p, near, end, true, press); continue; } } c.pull(p, near, end, false, press); } return turns; }
static void shootWell(Cut& c) { for (int k = 0; k < 200; ++k) if (c.shoot(2, .06, .50, 5e-5, 0) < 1e-6) break; for (int k = 0; k < 14; ++k) c.shoot(2, 0, Cut::TOP_L, 4e-5, 0); for (int k = 0; k < 6; ++k) c.shoot(2, 0, Cut::TOP_L, 2e-5, 0); }
static double most(const Vec& g) { double m = 0; for (double v : g) m = std::max(m, v); return m; }

int main() {
    {   // the settling line against brute force
        Vec X, H; std::mt19937 r(5); for (int i = 0; i < 40; ++i) { X.push_back(i * .01); H.push_back((r() % 1000) * 1e-6); }
        for (double at : {.05, .17, .2, .33}) { const Line l = settle(X, H, 0, 39, at); double best = 1; for (int i = 0; i < 40; ++i) for (int j = i + 1; j < 40; ++j) { if (X[i] > at || X[j] < at) continue; const double m = (H[j] - H[i]) / (X[j] - X[i]), b = H[i] - m * X[i]; bool over = true; for (int k = 0; k < 40; ++k) over &= m * X[k] + b >= H[k] - 1e-12; if (over) best = std::min(best, m * at + b); } CHECK(std::fabs(l.y(at) - best) < 1e-12); for (int k = 0; k < 40; ++k) CHECK(l.y(X[k]) >= H[k] - 1e-12); }
    }
    {   // a board too thin for two leaves is called out before anyone saws it
        Cut c(3); while (!c.riven) c.rive(0, .3); bool told = false; for (const auto& m : c.mentor()) told |= m.severity == 2 && m.what.find("only") != std::string::npos; CHECK(c.room() < Cut::THIN); CHECK(told);
        Cut d(3); while (!d.riven) d.rive(0, .5); CHECK(d.room() > Cut::THIN + .002); for (const auto& m : d.mentor()) CHECK(m.what.find("This board is") == std::string::npos);
    }
    {   // riving: energy from fracture toughness, few blows, true in the middle, astray off centre
        const double G = Cut::splitEnergy(woods()[0]); printf("splitting spruce costs %.0f J/m2, one blow opens %.0f mm\n", G, Cut(1).perBlow() * 1e3); CHECK(G > 80 && G < 400);
        Cut a(3), b(3), c(3), d(3); split(a); split(b, 0, .3); split(c, .35); d.sawBolt(); printf("halved: board %.1f mm after %d blows. Off centre: %.1f mm. Froe 20 degrees off the ray: %.1f mm, rings lean %.0f degrees, %.0f%% of cross stiffness\n", a.room() * 1e3, a.blows, b.room() * 1e3, c.room() * 1e3, c.ring * 57.3, 100 * Cut::across(woods()[0], c.ring));
        CHECK(a.room() >= .0115 && a.blows >= 6 && a.blows < 30); CHECK(b.room() < a.room() - .003 && b.lost > .004); CHECK(c.room() < a.room()); CHECK(std::fabs(a.runout(0)) < .006 && std::fabs(d.runout(0)) > .02); CHECK(b.mentor().size() && !a.mentor().size() && d.mentor().size()); CHECK(!a.rive(0, .5));
        CHECK(std::fabs(Cut::keeps(std::atan(.1)) - 81) < .1 && Cut::keeps(0) == 100 && std::fabs(Cut::keeps(std::atan(.2)) - 55) < .1); CHECK(std::fabs(Cut::across(woods()[0], 0) - 1) < 1e-9); CHECK(std::fabs(Cut::across(woods()[0], PI / 2) - woods()[0].ET / woods()[0].ER) < 1e-9); printf("rings 5, 10, 20 degrees off: %.0f, %.0f, %.0f%% of cross stiffness\n", 100 * Cut::across(woods()[0], .0873), 100 * Cut::across(woods()[0], .1745), 100 * Cut::across(woods()[0], .349));
    }
    {   // resawing: corner to corner stays true, one side only wanders, hard pushing wanders more
        double good = 0, blind = 1, hard = 9; for (unsigned s = 1; s <= 12; ++s) { Cut a(s), b(s), h(s); for (Cut* c : {&a, &b, &h}) split(*c); const int turns = saw(a, 0); const auto& q = a.piece[0]; CHECK(q.apart()); CHECK(std::fabs(q.sawn() - 1) < 1e-9); int hole = 0; for (float v : q.e) hole += std::isnan(v); CHECK(hole == 0);
            for (Cut* c : {&b, &h}) { c->gauge(0); c->wedge(0); for (int k = 0; k < 9000 && !c->piece[0].apart(); ++k) c->pull(0, 0, 0, false, c == &h ? 2 : 0); CHECK(c->piece[0].apart()); }
            if (s == 1) printf("top board: %d strokes, %.0f min, %d turns, drift %.2f mm, leaves clean to %.2f and %.2f mm. One side only: drift %.1f mm. Pushing hard: %.1f mm\n", q.strokes, q.min, turns, a.worstDrift(0) * 1e3, a.clean(0, 0) * 1e3, a.clean(0, 1) * 1e3, b.worstDrift(0) * 1e3, h.worstDrift(0) * 1e3);
            good = std::max(good, a.worstDrift(0)); blind = std::min(blind, b.worstDrift(0)); hard = std::min(hard, h.worstDrift(0) / b.worstDrift(0)); CHECK(std::min(a.clean(0, 0), a.clean(0, 1)) >= Cut::NEED[0]); CHECK(std::min(b.clean(0, 0), b.clean(0, 1)) < Cut::NEED[0]); CHECK(!b.mentor().empty() && b.mentor()[0].severity == 2); }
        printf("over 12 boards: worst drift turning it %.2f mm, best drift sawing one side %.2f mm, pushing hard at least %.1f times that\n", good * 1e3, blind * 1e3, hard); CHECK(good < .0013); CHECK(blind > .002); CHECK(hard > 1.2);
        Cut r(4); saw(r, 1); printf("rosewood side board: %d strokes, %.0f min, leaves clean to %.2f and %.2f mm\n", r.piece[1].strokes, r.piece[1].min, r.clean(1, 0) * 1e3, r.clean(1, 1) * 1e3); CHECK(std::min(r.clean(1, 0), r.clean(1, 1)) >= Cut::NEED[1]);
        const auto& q = r.piece[1]; CHECK(std::fabs(q.work - q.L * q.W) < .12 * q.L * q.W);        // area sawn equals the sum of the bites
        CHECK(Cut::stroke(0) == .25 && std::fabs(Cut::stroke(.2) - .1) < 1e-12 && Cut::stroke(.297) == .09); CHECK(std::fabs(1 / Cut::beat(.25) - 40) < .1);   // a 300 mm blade across a 210 mm board has only a short stroke left
        Cut w(2); split(w); w.gauge(0); for (int k = 0; k < 4000 && !w.piece[0].pinched; ++k) w.pull(0, k / 100 % 2, 0, false, 1); CHECK(w.piece[0].pinched); const double a0 = w.piece[0].sawn(); w.pull(0, 0, 0, false, 1, 10); const double slow = w.piece[0].sawn() - a0; w.wedge(0); const double a1 = w.piece[0].sawn(); w.pull(0, 0, 0, false, 1, 10); CHECK(w.piece[0].sawn() - a1 > 3 * slow); Cut u(2); u.pull(0, 0, 0, false, 1, 50); CHECK(u.piece[0].strokes == 0);
    }
    {   // shooting: a hump survives full strokes, stopped strokes hollow it until the plane stops cutting, then full ones close it
        for (unsigned s = 1; s <= 8; ++s) { Cut a(s), b(s), c(s), d(s); const double g0 = most(a.light()); shootWell(a); const double g1 = most(a.light()); for (int k = 0; k < 60; ++k) b.shoot(2, 0, Cut::TOP_L, 4e-5, 2); for (int k = 0; k < 60; ++k) { c.shoot(0, .06, .5, 4e-5, 0); c.shoot(1, .06, .5, 4e-5, 0); } for (int k = 0; k < 20; ++k) { c.shoot(0, 0, 1, 4e-5, 0); c.shoot(1, 0, 1, 4e-5, 0); }
            if (s == 1) printf("seam: gap %.2f mm to start, %.3f mm shot well in %d strokes, %.2f mm with the weight left at the back. Square: %.3f mm folded, %.3f mm one at a time\n", g0 * 1e3, g1 * 1e3, a.shots, most(b.light()) * 1e3, a.wedgeGap() * 1e3, c.wedgeGap() * 1e3); CHECK(g1 < Cut::SEEN * 1.5); CHECK(most(b.light()) > 5e-5); CHECK(a.wedgeGap() < 5e-6 && c.wedgeGap() > 4e-5);
            int k = 0; while (d.shoot(2, .1, .46, 5e-5, 0) > 1e-6 && k < 500) ++k; CHECK(k < 400); }
    }
    {   // pressing: tent, buckling, hollow
        printf("6 mm strip squeezes %.2f MPa; loose plates pop above %.2f, held ones above %.2f. A 0.10 mm hollow needs %.2f MPa\n", Cut::tent(.006) / 1e6, Cut::buckles(.0045, .2, false) / 1e6, Cut::buckles(.0045) / 1e6, Cut::toClose(1e-4, .0045) / 1e6); CHECK(std::fabs(Cut::tent(.006) / Cut::tent(.003) - 4) < 1e-9);
        // the tent's shortening, exactly: two leaves of width w leaning at a rise a cover 2 sqrt(w^2 - a^2)
        const double w = .2, a = .006, eps = (2 * w - 2 * std::sqrt(w * w - a * a)) / (2 * w); CHECK(std::fabs(eps * woods()[0].ER * Cut::GIVE / Cut::tent(a) - 1) < 2e-3);
        Cut g(3), p(3), r(3), q(3); for (Cut* c : {&g, &p, &q}) shootWell(*c); { const double c = std::sqrt(w * w - a * a) + .0045 * a / w; CHECK(std::fabs((w - c) - Cut::slack(a, .0045)) < 1e-7); CHECK(Cut::slack(.006, .0045) < 0 && Cut::slack(.012, .0045) > 0); }   // an upright tack meets the leaf's top corner: exact geometry
        g.press(.006, true, true, true); CHECK(g.seam.bond > .99 && !g.seam.popped && !g.seam.stuck && g.mentor().empty()); p.press(.006, true, false, true); CHECK(p.seam.popped && p.mentor()[0].severity == 2); q.press(.006, false, true, true); CHECK(q.seam.stuck); r.press(.006, true, true, true); printf("unshot seam pressed anyway: %.0f%% touches\n", 100 * r.seam.bond); CHECK(r.seam.bond < .9);
    }
    {   // outline: on a board it survives, hanging in the air it splits where it crosses the grain
        CHECK(Cut::downhill(5) != 0); int wide = 0; for (int i = 0; i < Cut::RIM / 2; ++i) if (std::fabs(Cut::rimX(i)) > std::fabs(Cut::rimX(wide))) wide = i; CHECK(Cut::downhill(wide + 6) == 1 && Cut::downhill(wide - 6) == -1);
        Cut a(1), b(1), c(1); for (int i = 0; i < Cut::RIM; ++i) { a.sawRim(i, .004, Cut::downhill(i) < 0 ? -1 : 1, true, 0); b.sawRim(i, .004, 1, false, 1); c.sawRim(i, .004, Cut::downhill(i) < 0 ? 1 : -1, true, 1); } printf("plate hanging free: %.1f MPa across the grain against %.1f. Uphill leaves %.1f of 4 mm\n", Cut::pry(.0031, 10) / 1e6, woods()[0].tensPerp / 1e6, c.least() * 1e3); CHECK(a.freed() && !a.tore && a.least() > .0039); CHECK(b.tore); CHECK(c.least() < .003 && c.least() > .0015);
        Cut h(1); h.turn(0, 4); CHECK(!h.out); h.turn(1, 10); CHECK(h.out && h.burst == 0); Cut k(1); k.turn(0, 20); CHECK(k.out && k.burst > .002);
    }
    {   // sides: the curved line leaves enough everywhere, a straight taper does not
        const auto& P = sideProfile(); const int N = (int)P.size() / 4; const double L = P[4 * (N - 1)]; CHECK(std::fabs(L - .7533) < .002); Cut a(1), b(1), c(1); for (Cut* q : {&a, &b}) { q->lay(0); q->lay(2); CHECK(q->mirrored()); }
        for (int i = 0; i < N - 1; i += 6) a.sawSide(Cut::sAt(i), Cut::lineAt(i) + .002, Cut::sAt(i + 6), Cut::lineAt(i + 6) + .002); for (int k = 0; k < 60; ++k) for (int i = 0; i < N; ++i) a.planeSide(Cut::sAt(i), 1e-4); b.sawSide(0, .084, L, .104);
        printf("sides: to the curve %.1f to %.1f mm spare. Straight taper 84 to 104: %.1f mm\n", a.spare(0, true) * 1e3, a.spare(0, false) * 1e3, b.spare(0, true) * 1e3); CHECK(a.sided() && a.spare(0, true) > .0045 && a.spare(1, false) < .0065); CHECK(b.spare(0, true) < -.004); CHECK(b.mentor()[0].severity == 2); c.lay(2); CHECK(!c.mirrored() && c.mentor()[0].severity == 2);
    }
    {   // the whole job done well earns the top grade, and the same strokes always give the same result
        auto job = [](unsigned s) { Cut c(s); split(c); saw(c, 0); shootWell(c); c.press(.006, true, true, true); for (int i = 0; i < Cut::RIM; ++i) c.sawRim(i, .004, Cut::downhill(i) < 0 ? -1 : 1, true, 0); c.turn(0, 5); c.turn(1, 8); saw(c, 1); c.lay(0); c.lay(2); for (int i = 0; i < 60; i += 6) c.sawSide(Cut::sAt(i), Cut::lineAt(i) + .002, Cut::sAt(i + 6), Cut::lineAt(i + 6) + .002); for (int k = 0; k < 60; ++k) for (int i = 0; i < 61; ++i) c.planeSide(Cut::sAt(i), 1e-4); return c; };
        Cut a = job(7), b = job(7); for (auto& k : a.grade().checks) if (!k.second) printf("missed: %s\n", k.first.c_str()); for (auto& q : a.mentor()) printf("mentor: %s\n", q.what.c_str()); CHECK(a.grade().level == 3); CHECK(a.mentor().empty()); CHECK(a.piece[0].e == b.piece[0].e && a.shopMin == b.shopMin); printf("whole job: %.0f bench minutes besides glue\n", a.shopMin); CHECK(Cut(1).grade().level == 0);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad;
}
