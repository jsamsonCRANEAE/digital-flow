// Binding: trim the plates flush, let in the end graft, cut the ledges, bend and bind the strips, scrape them level.
// Engine-independent C++17. Wood removed is measured in millimetres inside this file, because every number at this bench is one; the beam and the iron work in metres and newtons.
// S: on a page somebody opened (the key names it in data/stations/heri.json). S-snip: seen only in a search extract. C: calculated, the sum is shown. E: our own estimate.
// Every rate at which a hand takes wood away is E, tuned so that a careful hand succeeds and a careless one fails for the real reason. No working luthier has checked them. Never show an E figure as a fact.
// The player works one half of the rim, from the neck (station 0) to the tail (120). The other half gets the same strokes, for good or bad, and the clock counts both.
#pragma once
#include "Bend.h"
#include "Station.h"
#include <array>
#include <cstdio>
#include <memory>
namespace kobo {

class Heri {
public:
    static constexpr int N = 240, H = 121;                                  // stations round the rim, 6.28 mm apart (C, 1506.6 / 240), and on the half that is worked
    static constexpr double LIP = 4.0;                                      // S-snip om18 and steel say about 3; the project saws 3 to 5 outside the line
    static constexpr double SIDE = 2.1, LINING = 6, TOP_T = 2.9, BACK_T = 2.6;   // the project's own plan
    static constexpr double LEDGE = 6.0, STEP = 1.2, STEP_OUT = 3.1, TALL = 6.35;   // the project's own plan: ledge 6.0 high, purfling step 1.2 deep and 3.1 out from the edge, strip 6.35 tall
    static constexpr double NAIL = .05, SEEN = .10;                         // E: a nail feels 0.05, the eye finds a line of 0.10
    using A = std::vector<double>;

    // ---------- the rim ----------
    struct Rim { std::array<double, N> x, y, s, tx, ty, nx, ny, a; double lap = 0; };
    static const Rim& rim() { static const Rim R = [] { Rim r; const auto& o = outline(); for (int i = 0; i < N; ++i) { r.x[i] = o[2 * i] * 1e3; r.y[i] = o[2 * i + 1] * 1e3; }
        for (int i = 0; i < N; ++i) { const int j = (i + 1) % N, p = (i + N - 1) % N; r.s[i] = r.lap; r.lap += std::hypot(r.x[j] - r.x[i], r.y[j] - r.y[i]); double dx = r.x[j] - r.x[p], dy = r.y[j] - r.y[p]; const double l = std::hypot(dx, dy); r.tx[i] = dx /= l; r.ty[i] = dy /= l; r.nx[i] = dy; r.ny[i] = -dx; r.a[i] = std::atan2(std::fabs(dx), std::fabs(dy)) * 180 / M_PI; }
        double q = 0; for (int i = 0; i < N; ++i) q += r.nx[i] * r.x[i] + r.ny[i] * (r.y[i] + 247.5); if (q < 0) for (int i = 0; i < N; ++i) { r.nx[i] *= -1; r.ny[i] *= -1; } return r; }(); return R; }
    static double alpha(int i) { return rim().a[(i + N) % N]; }               // C: angle between the rim and the grain, which runs from neck to tail
    static double slant(double deg) { return std::sin(2 * deg * M_PI / 180); }
    // C: a cut from narrow to wide meets the grain rising toward the edge. It agrees with the four climb cuts that StewMac tells router users to make first (S-snip bit)
    static bool uphill(int i, int dir) { const auto& r = rim(); i = (i + N) % N; return std::fabs(r.x[i]) > 1e-6 && dir * r.tx[i] * (r.x[i] > 0 ? 1 : -1) > 0; }
    // The four safe runs on a half, from wide to narrow, in stations. C: widest at 204 and 500 mm from the neck, narrowest at 309
    struct Run { int from, to; };
    static constexpr Run RUN[4] = {{32, 0}, {32, 49}, {80, 49}, {80, 120}};

    // ---------- the woods ----------
    double jTop = 2270, jSide = 10440;                                      // Janka in newtons, from the project's wood data: spruce and East Indian rosewood
    static double hard(double J) { return std::pow(2270 / J, .7); }           // E exponent: how deep the same push goes. Spruce 1, maple 0.48, rosewood 0.34
    static double splitC(double J) { return 6 * std::pow(2270 / J, .45); }    // E: 6 in spruce and 3 in rosewood. The exponent only joins those two
    double J(int f) const { return f ? jSide : jTop; }
    void wood(double t, double s) { jTop = t > 200 ? t : 2270; jSide = s > 200 ? s : 10440; }

    unsigned seed; double shopMin = 0, hours = 0; int help = 0;             // shopMin: hands on the work. hours: glue and rest. help: one bit for each job the apprentice did
    double hash(int k) const { std::mt19937 g(seed * 977u + unsigned(k) * 131u + 5u); return std::uniform_real_distribution<double>(-1, 1)(g); }

    // Where the sides stood off the mould at the waist, by `mm`, both plates stop that much short or long there. Only before the first cut: afterwards the lip is what you left
    void waist(double mm) { if (shopMin > 0 || hours > 0 || help || !std::isfinite(mm)) return; const Heri n(seed); mm = std::clamp(mm, 0., 3.); for (int f = 0; f < 2; ++f) for (int i = 0; i < H; ++i) { const double s = i * 1506.6 / N, u = s - 314; over[f][i] = n.over[f][i] + (std::fabs(u) < 120 ? mm * std::pow(std::cos(PI * u / 240), 2) : 0); } }
    explicit Heri(unsigned sd = 1) : seed(sd) {
        for (int f = 0; f < 2; ++f) { for (auto* a : {&split[f], &kSide[f], &wander[f], &d[f], &tearTop[f], &tearSide[f], &lossTop[f], &lossSide[f], &ripple[f], &gap[f], &pTop[f], &pSide[f], &streak[f]}) a->assign(H, 0); chip[f].assign(H, .3); bond[f].assign(H, 1); over[f].resize(H);
            // The saw leaves 3 to 5 mm in long waves. E for their shape
            for (int i = 0; i < H; ++i) over[f][i] = LIP + .34 * std::sin(i * .11 + 3 * hash(f + 1)) + .22 * std::sin(i * .27 + 3 * hash(f + 3)); }
        for (auto* a : {&kTop, &shelf, &err}) a->assign(H, 0); floor_.assign(CELLS, SIDE); tb = 2.03 + .05 * hash(9); seam = 2.2 * hash(11);
    }

    // ================ 1. trim the plates ================
    A over[2], split[2]; double glued_[2] = {0, 0};                         // over: lip outside the side, negative is a dent in the side. split: how far a split ran inside the side line. glued_: splits closed with glue show 0.3 of themselves (E)
    struct Bite { double after, split, risk; };                             // risk: 1 is where the split leaves the waste and enters the guitar
    static Bite bite(double o, double b, bool up, double a, double C) {
        const double after = o <= .3 && b <= .3 ? std::max(0., o - b) : b > o ? -.3 * (b - std::max(o, 0.)) + std::min(o, 0.) : o - b, left = std::max(0., after); double s = 0, r = 0;   // E: a flat back that lies on the side guides itself. A chip thicker than the lip lifts it off, and it digs in
        if (a > 60) s = std::max(s, 1.0 * b - left);                         // E: end grain breaks away at the last fibres
        if (up) { s = std::max(s, C * b * slant(a) - left); r = left > .05 ? C * b * slant(a) / left : o > .05 ? std::min(3., C * b * slant(a) / .3) : 0; }
        if (o <= .02) return {o, 0, 0}; return {after, std::max(0., s), r}; }   // E: where the plate is flush already there is nothing to lift the chisel, and it rides on the side
    double cover(int f) const { return f ? 2.0 : STEP_OUT; }                  // C: what ledge and purfling step will cut away later
    double splitSeen(int f, int i) const { const double v = std::max(0., split[f][i] - cover(f)); return glued_[f] > 0 ? v * .3 : v; }
    bool lipDone(int f) const { for (double v : over[f]) if (v > .3) return false; return true; }
    void mendSplit(int f) { glued_[f] = 1; shopMin += 5; hours += 12; }        // E: thin glue, tape, and a night

    // ================ 2. the end graft ================
    static constexpr double TALLSIDE = 99.5, W0 = 20, W1 = 14, TAU = (W0 - W1) / TALLSIDE;   // C 0.0603. The size is E: no published taper was found
    static constexpr int ACROSS = 4, ALONG = 14, CELLS = ACROSS * ALONG;
    double seam = 0, kerf[2][2] = {{0, 0}, {0, 0}}, sawn[2] = {0, 0}, wedge[2] = {W0 + .4, W1 + .4}, chipOff = 0, graftH = -1, proud = .2, sunk = 0, seat[2] = {0, 0}, slid = 0; int wedges = 1; bool in = false; A floor_;   // kerf: how far each line left its mark at the top and at the back, outward positive
    double slot(int e) const { return (e ? W1 : W0) + kerf[0][e] + kerf[1][e]; }
    struct Fit { double drop, gapTop, gapBack; };
    static Fit fitOf(double s0, double s1, double w0, double w1, double high = 0) { const double a = (s0 - w0) / TAU, c = (s1 - w1) / TAU, q = std::min(a, c); Fit f{q, (a - q) * TAU, (c - q) * TAU}; if (high > .1) { f.gapTop = std::max(f.gapTop, high); f.gapBack = std::max(f.gapBack, high); } return f; }   // C: a wedge stops where its first corner is tight. E: a high floor rocks it
    double floorHigh() const { return *std::max_element(floor_.begin(), floor_.end()); }
    Fit fit() const { return fitOf(slot(0), slot(1), wedge[0], wedge[1], floorHigh()); }
    // One pull of the saw along line k. e0, e1: how far the hand left the line at the top and at the back, mm. share: how much of the line the pull covered
    void saw(int k, double e0, double e1, double share) { if (graftH >= 0) return; if (sawn[k] <= 0) { shopMin += 4; for (int e = 0; e < 2; ++e) kerf[k][e] = std::clamp(.3 * (e ? e1 : e0) + .12 * hash(20 + 2 * k + e), -.6, .6); } sawn[k] = std::min(3.4, sawn[k] + .55 * std::clamp(share, 0., 1.)); shopMin += .5; }   // E: the guide block lets a third of the wobble through, and the first pull sets the line
    // One push of the chisel along the floor. u: across the slot from 0 to 1, v0 to v1 along it, b the chip
    double chop(double u, double v0, double v1, double b) { if (graftH >= 0) return 0; if (v1 < v0) std::swap(v0, v1); double cut = 0; for (int j = 0; j < ALONG; ++j) { const double v = (j + .5) / ALONG; if (v < v0 - .5 / ALONG || v > v1 + .5 / ALONG) continue; const double w = W0 + (W1 - W0) * v; for (int i = 0; i < ACROSS; ++i) { if (std::fabs((i + .5) / ACROSS - u) * w > 6.2) continue; double& h = floor_[j * ACROSS + i]; const double o = h;   // the chisel is 12 mm wide
                h = h <= .3 && b <= .3 ? std::min(h, std::max(0., h - b)) : b > h ? -.3 * (b - std::max(h, 0.)) + std::min(h, 0.) : h - b; h = std::max(-1.2, h); cut += o - h; if (i == 0 || i == ACROSS - 1) { const double x = std::min(SIDE, SIDE - o + b) - sawn[i ? 1 : 0]; if (x > .05 && o > .05) chipOff = std::max(chipOff, 1.5 * x); } } }   // E, as at the ledge: a chip deeper than the saw cut breaks out past the line
        shopMin += .3 * std::max(.08, v1 - v0); return cut; }
    void planeWedge(double m0, double m1, int n) { if (graftH >= 0) return; const double m = (m0 + m1) / 2, w = std::fabs(m1 - m0) > .6 ? 1 : 0; for (int k = 0; k < n; ++k) { wedge[0] -= .05 * (w ? 1 : std::clamp(1.25 - 1.5 * m, 0., 1.)); wedge[1] -= .05 * (w ? 1 : std::clamp(1.5 * m - .25, 0., 1.)); shopMin += .15; } in = false; }   // E: 0.05 mm for one light stroke
    void push() { in = true; shopMin += .5; } void pullOut() { if (graftH < 0) { in = false; shopMin += .3; } }
    void newWedge() { if (graftH >= 0) return; ++wedges; wedge[0] = slot(0) + .4; wedge[1] = slot(1) + .4; in = false; shopMin += 12; }
    bool glueWedge() { if (!in || graftH >= 0 || sawn[0] < SIDE - .1 || sawn[1] < SIDE - .1) return false; const Fit q = fit(); seat[0] = q.gapTop; seat[1] = q.gapBack; slid = q.drop; graftH = 1; shopMin += 12; hours += 1; return true; }
    static double sinkAfter(double h) { return .06 * std::exp(-h / 8); }      // E. That it happens at all, and about 24 h: S tbask
    void level(int n) { if (graftH < 0) return; for (int k = 0; k < n; ++k) { if (proud <= 0) break; proud = std::max(0., proud - .05); shopMin += .6; if (proud <= 0) sunk = sinkAfter(graftH); } }
    double graftGap() const { return std::max(seat[0], seat[1]); }
    double graftHole() const { return graftH < 0 ? 0 : std::max({0., slid - 11, -slid - 6}); }    // C: cut 5 long, and the ledges take 6 at each end
    bool graftDone() const { return graftH >= 0 && proud <= 0; }
    void redoGraft() { for (auto& k : kerf) k[0] = k[1] = 1; sawn[0] = sawn[1] = SIDE; floor_.assign(CELLS, 0); newGraft(); shopMin += 35; } void newGraft() { graftH = -1; proud = .2; sunk = 0; chipOff = 0; in = false; wedge[0] = slot(0) + .4; wedge[1] = slot(1) + .4; ++wedges; }   // sawn out again, 2 mm wider

    // ================ 3. the ledges ================
    double dSet = 2.10, tb = 2.03; bool measured = false; A kTop, kSide[2], wander[2], shelf, d[2], tearTop[2], tearSide[2], chip[2]; double glueT[2] = {0, 0}; int veneers = 0;
    static double knifeStep(double F, double J) { return .030 * F * hard(J); }                  // E: mm for one pull at F newtons
    static double wanderStep(double F, double a) { return .04 * (F / 10) * (F / 10) * slant(a); }   // E: only the first pull can be led away by the grain
    static constexpr double RUNOUT = 10;                                   // E, degrees. On the side the line runs along the grain, so what leads the blade away is only the wood's own runout. The specification used the plate's angle here
    void knife(int f, int line, int i, double F, int n) { if (line == 0 && f) return; double& k = line ? kSide[f][i] : kTop[i]; for (int q = 0; q < n; ++q) { if (k < .15) wander[f][i] += wanderStep(F, line ? RUNOUT : alpha(i)); k += knifeStep(F, line ? jSide : jTop); k = std::min(k, line ? 2.4 : 1.5); } }   // E: how far the blade stands out of the gauge. It can go no deeper
    double target(int f, int i) const { return dSet - std::fabs(over[f][i]); }                   // C: the fence rides on what is left of the lip, or bridges a dent
    struct Chip { double cut, tear; bool met; };
    // b of 0.2 or less is a paring cut: it stops at the line by itself (E). A thicker chip breaks past it
    static double shelfTear(double x, bool up, double a) { return x > .05 ? .5 * x + (up ? 6 * x * slant(a) : 0) : 0; }
    static double sideTear(double x) { return x > .05 ? 1.5 * x : 0; }
    Chip pareShelf(int i, int dir, double b) { const double o = shelf[i], left = kTop[i] - o; if (b <= .2 && left < b) { shelf[i] = std::max(o, kTop[i]); return {shelf[i] - o, 0, true}; } const double x = o + b - kTop[i], t = shelfTear(x, uphill(i, dir), alpha(i)); if (t > 0) glueT[0] = 0; tearTop[0][i] += t; shelf[i] = std::min(TOP_T, o + b); return {shelf[i] - o, t, x > -.03}; }
    Chip pareSide(int f, int i, double b) { double& v = d[f][i]; const double o = v, k = kSide[f][i] >= SIDE ? 9 : kSide[f][i], T = std::max(0., target(f, i)); if (b <= .2 && std::min(T, k) - o < b) { v = std::max(o, std::min(T, k)); if (v >= T - .05) chip[f][i] = 0; return {v - o, 0, true}; }
        const double x = std::min(o + b, SIDE) - k, t = sideTear(x); if (t > 0) glueT[f] = std::min(glueT[f], 0.); tearSide[f][i] += t; v = o + b > T ? std::max(o, T) + .3 * (o + b - std::max(o, T)) : o + b; v = std::min(v, SIDE + LINING); if (b <= .3 && v >= T - .05) chip[f][i] = 0; return {v - o, t, v >= T - .03}; }   // E 0.3: the chisel sits in the scribed line on the shelf and pares the wall only slowly
    bool ledgeDone(int f) const { for (int i = 0; i < H; ++i) if (d[f][i] < std::max(1.2, target(f, i) - .15) || (!f && shelf[i] < .9)) return false; return true; }
    void mendTear(int f) { glueT[f] = 1; shopMin += 5; hours += 12; }
    void veneer(int f) { bool any = false; for (int i = 0; i < H; ++i) if (d[f][i] > tb) { d[f][i] -= .5; any = true; } if (any) { ++veneers; shopMin += 15; hours += 12; } }   // E minutes
    double tearSeen(int f, int i) const { return std::max(tearTop[f][i], tearSide[f][i]) * (glueT[f] > 0 ? .3 : 1); }

    // ================ 4. bend and bind ================
    static constexpr double STRIP_T = .00203, STRIP_B = .03175, FULL = 34;     // m: five strips side by side, 5 x 6.35 (project BOM). FULL: newtons at a full trigger, 130 on the bend bench x 0.26 (C, b t^3 against 110 mm x 2.1^3)
    static constexpr double BEAM_EI = .0614, BEAM_K = 1e8, DS = .7533 / 120;  // N m2 for one strip (C, 13.88e9 x 6.35e-3 x 2.03e-3^3 / 12). N/m2, E. m
    static constexpr double TAPE_N = 10, CORD_N = 30, TIE_MIN = 7. / 60, TURN_MIN = 10. / 60, OPEN = 5, TOTAL = 12;   // E: the pull of tape and of cord, and the seconds each takes. S tbsheet: 4 to 6 minutes open, 10 to 15 in all
    static constexpr double GRIP = 16.7;                                    // C: atan 0.3, from an E friction of 0.3. That a cord must lie square: S-snip rope
    std::unique_ptr<Strip> band; int bent = 0, packs = 1; double stretch = 0, scorch = 0, ironC = 180; bool strap = false, damp = false; A err;   // bent: 0 flat, 1 on the iron, 2 fitted and dry, 3 broken
    struct Tie { int i; double kind, pull, at; }; std::vector<Tie> tie[2], plan[2]; double clock[2] = {-1, -1}, boundH[2] = {-1, -1}, filled[2] = {0, 0}; A gap[2], bond[2];
    static const Wood& maple() { for (auto& w : woods()) if (std::string(w.id) == "hard_maple") return w; return woods()[0]; }
    static std::unique_ptr<Strip> fresh() { return std::make_unique<Strip>(maple(), STRIP_T, STRIP_B); }
    Strip& onIron() { if (!band) { band = fresh(); } band->strap = strap; if (!bent) bent = 1; return *band; }
    void newPack() { if (bent == 3) ++packs; band.reset(); bent = 0; damp = false; stretch = scorch = 0; shopMin += 10; err.assign(H, 0); }
    void water() { auto& s = onIron(); if (damp) s.mist(); else s.soak(15); damp = true; shopMin += .5; }
    void iron(double dt, double at, double pull) { if (bent > 1) return; auto& s = onIron(); s.iron(dt, ironC, at, std::clamp(pull, -1., 1.) * FULL); shopMin += dt / 60; if (s.cracked()) { bent = 3; stretch = 1; } }
    void rest(double dt) { if (bent == 1 && band) { band->rest(dt); shopMin += dt / 60; } }
    // Tape the strip dry into its ledge and leave it until tomorrow. What has not set by then springs back, and what was not bent has to stretch cold
    bool dryFit() { if (bent > 1) return bent == 2; auto& s = onIron(); s.rest(60); scorch = s.scorch(); s.strap = false; s.mould(12); hours += 12; shopMin += 8; stretch = 0; for (auto& c : s.st) stretch = std::max(stretch, std::min(1., c.damage)); if (s.cracked()) { bent = 3; stretch = 1; return false; } for (int i = 0; i < H; ++i) err[i] = s.st[i].k - s.want[i]; bent = 2; band.reset(); settle(0); settle(1); return true; }
    double worstErr() const { double w = 0; for (int i = 4; i < H - 4; ++i) { double m = 0; for (int j = i - 4; j <= i + 4; ++j) m += err[j] / 9; w = std::max(w, std::fabs(m)); } return w; }

    // The strip as a beam on a bed that can only push. e: its curvature less the wall's, 1/m, positive where it is rounder than the wall. bump: waste left in the corner, m. Gap out in mm
    static A beam(const A& e, const std::vector<Tie>& ties, const A& bump = {}) {
        const int n = (int)e.size(); A w(n, 0), F(n, 0), g(n), z; for (int i = 1; i < n - 1; ++i) w[i + 1] = 2 * w[i] - w[i - 1] - e[i] * DS * DS; for (auto& t : ties) if (t.i >= 0 && t.i < n) F[t.i] += t.pull * M_SQRT2;   // C: a band that turns a square corner presses with the square root of 2 times its pull
        for (int i = 0; i < n; ++i) { F[i] += .5 * DS; g[i] = (bump.empty() ? 0 : bump[i]) - w[i]; }                                                     // E: 0.5 N/m, the strip's own weight and the hand that lays it in
        std::vector<char> on(n, 1); const double c = BEAM_EI / (DS * DS * DS);
        for (int it = 0; it < 60; ++it) { A a(n, 0), b(n, 0), r(n, 0); z.assign(n, 0); for (int i = 0; i < n; ++i) { const double k = (on[i] ? BEAM_K : 1e-6 * BEAM_EI) * DS + 1e-9 * c; a[i] = k; z[i] = (on[i] ? k * g[i] : 0) - F[i]; } for (int i = 0; i + 2 < n; ++i) { a[i] += c; a[i + 1] += 4 * c; a[i + 2] += c; b[i] -= 2 * c; b[i + 1] -= 2 * c; r[i] += c; }
            for (int i = 0; i < n; ++i) { if (i + 1 < n) { const double l = b[i] / a[i]; a[i + 1] -= l * b[i]; if (i + 2 < n) b[i + 1] -= l * r[i]; z[i + 1] -= l * z[i]; } if (i + 2 < n) { const double l = r[i] / a[i]; a[i + 2] -= l * r[i]; z[i + 2] -= l * z[i]; } }   // Gauss on a matrix with five bands
            for (int i = n - 1; i >= 0; --i) { if (i + 1 < n) z[i] -= b[i] * z[i + 1]; if (i + 2 < n) z[i] -= r[i] * z[i + 2]; z[i] /= a[i]; }
            bool same = true; for (int i = 0; i < n; ++i) { const char q = z[i] <= g[i] + 1e-12; if (q != on[i]) { on[i] = q; same = false; } } if (same) break; }
        A o(n); for (int i = 0; i < n; ++i) o[i] = std::clamp((z[i] - g[i]) * 1e3, 0., 9.); return o; }
    void settle(int f) { A b(H); for (int i = 0; i < H; ++i) b[i] = chip[f][i] > .05 ? chip[f][i] * 1e-3 : 0; gap[f] = beam(err, tie[f], b); }
    static double bondOf(double g, double t) { return std::clamp(1 - (g - .15) / .35, 0., 1.) * std::clamp(1 - (t - OPEN) / (TOTAL - OPEN), 0., 1.); }   // E, the project's own glue law from Body.h
    static int half(int i) { i = (i % N + N) % N; return i <= 120 ? i : N - i; }
    void add(int f, Tie t) { for (auto& q : tie[f]) if (std::abs(q.i - t.i) < 2 && q.kind == t.kind) { q = t; return; } if (tie[f].size() < 80) tie[f].push_back(t); }
    bool tape(int f, int i, double pull) { if (bent != 2 || boundH[f] >= 0) return false; const bool wet = clock[f] >= 0; if (wet) clock[f] += TIE_MIN; shopMin += 2 * TIE_MIN; add(f, {std::clamp(i, 0, H - 1), 0, TAPE_N * std::clamp(pull, 0., 1.), wet ? clock[f] : -1}); settle(f); return true; }
    bool untape(int f, int i) { if (boundH[f] >= 0) return false; for (size_t k = tie[f].size(); k--;) if (std::abs(tie[f][k].i - i) < 2) { tie[f].erase(tie[f].begin() + long(k)); settle(f); return true; } return false; }
    // Angle between a cord and the square to the edge, at both ends, degrees
    static std::pair<double, double> cordAngle(int a, int b) { const auto& r = rim(); double x = r.x[b] - r.x[a], y = r.y[b] - r.y[a]; const double l = std::max(1e-9, std::hypot(x, y)); x /= l; y /= l; return {std::acos(std::clamp(-(x * r.nx[a] + y * r.ny[a]), -1., 1.)) * 180 / M_PI, std::acos(std::clamp(x * r.nx[b] + y * r.ny[b], -1., 1.)) * 180 / M_PI}; }
    bool cord(int f, int a, int b) { if (bent != 2 || boundH[f] >= 0) return false; const bool wet = clock[f] >= 0; if (wet) clock[f] += TURN_MIN; shopMin += 2 * TURN_MIN; const auto q = cordAngle(a, b); if (std::max(q.first, q.second) > GRIP) return false; for (int e : {a, b}) add(f, {half(e), 1, CORD_N, wet ? clock[f] : -1}); lines[f].push_back(a * 1000 + b); settle(f); return true; }
    A lines[2];                                                             // where the turns of cord lie, for the picture: first end x 1000 + second
    int partner(int a) const { int k = -1; double best = 99; const auto& r = rim(); for (int b = 0; b < N; ++b) { if (std::hypot(r.x[a] - r.x[b], r.y[a] - r.y[b]) < 150) continue; const auto q = cordAngle(a, b); const double m = std::max(q.first, q.second); if (m < best) { best = m; k = b; } } return k; }   // C: every station has one that holds
    void spread(int f) { if (bent != 2 || boundH[f] >= 0) return; if (tie[f].size() > 3) plan[f] = tie[f]; tie[f].clear(); lines[f].clear(); clock[f] = 1.5; shopMin += 3; settle(f); }   // E: 1.5 min to brush one half
    void again(int f) { if (clock[f] < 0) return; auto p = plan[f]; for (auto& t : p) if (t.kind < .5) tape(f, t.i, t.pull / TAPE_N); }
    bool takeOff(int f) { if (clock[f] < 0 || clock[f] > OPEN || boundH[f] >= 0) return false; tie[f].clear(); lines[f].clear(); clock[f] = -1; shopMin += 8; settle(f); return true; }   // E: off, wiped, and again
    bool close(int f) { if (clock[f] < 0 || boundH[f] >= 0 || tie[f].size() < 5) return false; settle(f);
        for (int i = 0; i < H; ++i) { double t = clock[f], q = 1e9; for (auto& e : tie[f]) if (std::abs(e.i - i) < q) { q = std::abs(e.i - i); t = e.at; } bond[f][i] = bondOf(gap[f][i], t); pTop[f][i] = TALL - LEDGE; pSide[f][i] = tb - d[f][i]; }
        boundH[f] = 8; hours += 8; shopMin += 6; if (boundH[1 - f] >= 0) boundH[1 - f] += 8; return true; }
    void fill(int f) { if (boundH[f] < 0) return; filled[f] = 1; shopMin += 12; hours += 4; }
    double gapSeen(int f, int i) const { return (gap[f][i] + std::max(0., wander[f][i] - .03)) * (filled[f] > 0 ? .5 : 1); }
    double held(int f) const { double b = 0; for (double v : bond[f]) b += v / H; return b; }

    // ================ 5. scrape ================
    A pTop[2], pSide[2], lossTop[2], lossSide[2], ripple[2], streak[2]; double sinkB[2] = {0, 0};   // proud above the plate, proud of the side, wood lost beside the strip, chatter
    static constexpr double SHAVE = .02, SHARE = STEP_OUT / 30;               // E mm of maple for one firm stroke. C: the share of a 30 mm wide cut that lies on the edge
    static double soft(double J) { return 6450 / J; }                          // C, taking wear as the inverse of hardness, which is E: 2.84 for spruce, 0.62 for rosewood
    static void shave(double& p, double& loss, double press, double lean, double k) { const double c = SHAVE * press; if (p < 0) { const double q = c * k * (SHARE + std::max(0., lean - .2) / .8); loss += q; p = std::min(0., p + q); return; } const double r = std::max(0., c - p); p = std::max(0., p - c); loss += r * SHARE * k + c * k * std::max(0., lean - .2) / .8; }
    void scrape(int f, int face, int i, int dir, double press, double lean, int n) { if (boundH[f] < 0) return; double& p = face ? pSide[f][i] : pTop[f][i]; const double o = p; for (int q = 0; q < n; ++q) { shave(p, face ? lossSide[f][i] : lossTop[f][i], press, lean, soft(face ? jSide : J(f)));
            double& gone = face ? lossSide[f][i] : lossTop[f][i]; gone = std::min(gone, face ? SIDE : f ? BACK_T : TOP_T); double& s = streak[f][i]; if (s * dir < 0) { s = 0; ripple[f][i] = std::max(0., ripple[f][i] - .02); } s += dir; if (std::fabs(s) > 12) { ripple[f][i] += .01; } }   // E: strokes that all run one way fall into step. A stroke back breaks them. The specification counts 8
        if (o > 0 && p <= 0) sinkB[f] = std::max(sinkB[f], sinkAfter(boundH[f])); }
    double width(int f, int i) const { return std::max(0., std::min(tb, d[f][i]) - lossSide[f][i]); }
    std::pair<double, double> widths(int f) const { double a = 9, b = 0; for (int i = 0; i < H; ++i) { a = std::min(a, width(f, i)); b = std::max(b, width(f, i)); } return {a, b}; }
    bool levelDone(int f) const { if (boundH[f] < 0) return false; for (int i = 0; i < H; ++i) if (pTop[f][i] > .05 || pSide[f][i] > .05) return false; return true; }

    void wait(double h) { hours += h; if (graftH >= 0) graftH += h; for (double& b : boundH) if (b >= 0) b += h; }

    // ---------- one stroke along the rim ----------
    // kind: 0 trim, 1 knife on the plate, 2 knife on the side, 3 pare the step, 4 pare the ledge, 5 scrape the plate side, 6 scrape the side
    static constexpr int GRACE = 2;                                         // E: a split runs in the waste for two stations, 12 mm, before it turns into the guitar. That is the time to let go
    struct Stroke { int kind = -1, f = 0, i = 0, n = 1; double a = 0, b = 0; bool first = true; int warned = 0, way = 0, far = 0; } sk;   // way: a knife and a chisel cut one way only, the way the stroke began. far: how far it has come
    struct Report { double cut = 0, risk = 0, ahead = 0, split = 0, tear = 0, dent = 0; int steps = 0, dir = 0; bool up = false, met = false, glide = false, back = false; };
    void begin(int kind, int f, int i, double a, double b, int n) { sk = {kind, std::clamp(f, 0, 1), std::clamp(i, 0, H - 1), std::clamp(n, 1, 30), a, b, true, 0, 0, std::clamp(i, 0, H - 1)}; }
    Report to(int i) { Report r; i = std::clamp(i, 0, H - 1); if (sk.kind < 0 || i == sk.i) return r; r.dir = i > sk.i ? 1 : -1; const bool oneWay = sk.kind < 5; if (oneWay && !sk.way) sk.way = r.dir;
        if (oneWay && r.dir != sk.way) { sk.i = i; if ((sk.far - i) * sk.way >= 3) sk.far = i; r.back = true; return r; }   // going back, the blade is lifted. After 19 mm (E) a new chip begins there. Less than that is only a trembling hand
        if (sk.first) { sk.first = false; one(sk.i, r); } while (sk.i != i) { sk.i += r.dir; if (oneWay && (sk.i - sk.far) * sk.way <= 0) continue; sk.far = sk.i; one(sk.i, r); } r.cut /= std::max(1, r.steps); r.up = uphill(i, r.dir);
        if (sk.kind == 0) { const int q = std::clamp(i + 2 * r.dir, 0, H - 1); r.ahead = bite(over[sk.f][q], sk.a, uphill(q, r.dir), alpha(q), splitC(J(sk.f))).risk; } return r; }
    void one(int i, Report& r) { const int f = sk.f; ++r.steps;
        if (sk.kind == 0) { const double o = over[f][i]; const Bite q = bite(o, sk.a, uphill(i, r.dir), alpha(i), splitC(J(f))); over[f][i] = q.after; r.cut += o - q.after; sk.warned = q.risk > 1 ? sk.warned + 1 : 0; if (q.split > split[f][i] && (q.risk <= 1 || sk.warned > GRACE)) { split[f][i] = q.split; r.split = std::max(r.split, q.split); if (q.split > cover(f)) glued_[f] = 0; } r.risk = std::max(r.risk, q.risk); if (q.after < -.02 && q.after < o) r.dent = std::max(r.dent, -q.after); if (o - q.after < .005) r.glide = true; shopMin += .04; }   // E minutes, both halves
        if (sk.kind == 1 || sk.kind == 2) { double& k = sk.kind == 1 ? kTop[i] : kSide[f][i]; const double o = k; knife(f, sk.kind - 1, i, sk.a, sk.n); r.cut += k - o; shopMin += .004 * sk.n; }
        if (sk.kind == 3 || sk.kind == 4) { const Chip c = sk.kind == 3 ? pareShelf(i, r.dir, sk.a) : pareSide(f, i, sk.a); r.cut += c.cut; r.tear = std::max(r.tear, c.tear); r.met |= c.met; if (c.cut < .005) r.glide = true; shopMin += .04; }
        if (sk.kind >= 5) { const int s = sk.kind - 5; const double p = s ? pSide[f][i] : pTop[f][i], l = s ? lossSide[f][i] : lossTop[f][i]; scrape(f, s, i, r.dir, sk.a, sk.b, sk.n); r.cut += p - (s ? pSide[f][i] : pTop[f][i]); r.tear = std::max(r.tear, (s ? lossSide[f][i] : lossTop[f][i]) - l); if (p < .005) r.glide = true; shopMin += .006 * sk.n; } }

    // Where to go next: the safe run with the most lip left, or -1
    int nextRun(int f) const { int k = -1; double m = .05; for (int q = 0; q < 4; ++q) { double v = 0; int n = 0; for (int i = std::min(RUN[q].from, RUN[q].to); i <= std::max(RUN[q].from, RUN[q].to); ++i, ++n) v = std::max(v, over[f][i]); if (v > m + .02) { m = v; k = q; } } return k; }

    // The nearest place that still needs this job, or -1. kind as in a stroke, 7 is the tape
    int left(int kind, int f, int from) const { int k = -1; for (int i = 0; i < H; ++i) { const double t = target(f, i); const bool need = kind == 0 ? over[f][i] > .05 : kind == 1 ? kTop[i] < 1.1 && shelf[i] < 1 : kind == 2 ? kSide[f][i] < t - .02 && d[f][i] < t - .05 : kind == 3 ? shelf[i] < STEP - .12 : kind == 4 ? d[f][i] < t - .05 : kind == 5 ? pTop[f][i] > .02 : kind == 6 ? pSide[f][i] > .02 : gap[f][i] > .10; if (need && (k < 0 || std::abs(i - from) < std::abs(k - from))) k = i; } return k; }

    // ---------- the apprentice ----------
    // Careful, not perfect. Each job leaves its bit in help, and the rank says so
    void helper(int job, int f) { help |= 1 << (job * 2 + f); const auto wob = [&](int i, int k, double a) { return a * std::sin(i * .19 + 3 * hash(40 + k + f)); };
        if (job == 0) { for (int i = 0; i < H; ++i) { over[f][i] = std::max(0., .01 + wob(i, 1, .02)); split[f][i] = std::min(split[f][i], .8); } shopMin += 20; }
        if (job == 1) { kerf[0][0] = .06; kerf[1][0] = .02; kerf[0][1] = .05; kerf[1][1] = .01; sawn[0] = sawn[1] = SIDE + .1; floor_.assign(CELLS, .02); chipOff = 0; wedge[0] = slot(0) - .05; wedge[1] = slot(1) - .02; in = true; graftH = -1; glueWedge(); wait(24); proud = 0; sunk = sinkAfter(graftH); shopMin += 48; }
        if (job == 2) { measured = true; dSet = std::round((tb - .07) * 100) / 100; for (int i = 0; i < H; ++i) { if (!f) { kTop[i] = shelf[i] = STEP + wob(i, 2, .02); } kSide[f][i] = 2.1; d[f][i] = std::max(1.5, dSet - std::fabs(over[f][i]) + wob(i, 3, .02)); chip[f][i] = 0; wander[f][i] = .02; tearTop[f][i] = tearSide[f][i] = 0; } shopMin += f ? 60 : 90; }
        if (job == 3) { for (int i = 0; i < H; ++i) err[i] = wob(i, 4, .9); bent = 2; stretch = .2; scorch = .5; band.reset(); shopMin += 58; hours += 12; settle(0); settle(1); }
        if (job == 4) { if (bent != 2) return; tie[f].clear(); lines[f].clear(); clock[f] = 1.5; for (int i = 0; i < H; i += 5) tape(f, i, 1); close(f); shopMin += 14; }
        if (job == 5) { for (int i = 0; i < H; ++i) { pTop[f][i] = 0; pSide[f][i] = std::min(0., pSide[f][i]); lossTop[f][i] = .02 + std::fabs(wob(i, 5, .015)); lossSide[f][i] = .01; ripple[f][i] = 0; } if (boundH[f] < 24) wait(24 - boundH[f]); sinkB[f] = sinkAfter(boundH[f]); shopMin += 30; } }

    bool ready(int tool) const { const bool lips = lipDone(0) && lipDone(1); return tool == 1 ? lips : tool == 2 ? lips && graftDone() : tool == 3 ? ledgeDone(0) && ledgeDone(1) : tool == 4 ? bound() : true; }
    void catchUp(int tool) { if (tool > 0) for (int f = 0; f < 2; ++f) if (!lipDone(f)) helper(0, f); if (tool > 1 && !graftDone()) helper(1, 0); if (tool > 2) for (int f = 0; f < 2; ++f) if (!ledgeDone(f)) helper(2, f); if (tool > 3) { if (bent != 2) helper(3, 0); for (int f = 0; f < 2; ++f) if (boundH[f] < 0) helper(4, f); } }

    // ---------- what the other benches may know ----------
    bool bound() const { return boundH[0] >= 0 && boundH[1] >= 0; }
    static double rimHold(double depth) { return std::clamp((8.1 - depth) / 6.1, 0., 1.); }        // C: side 2.1 and lining 6.0 make 8.1 of glue width, less the ledge. That stiffness follows it is E. 1 at 2.0 deep
    double proudAt(int f) const { double m = 0; for (int i = 0; i < 2; ++i) m = std::max(m, pTop[f][i]); return boundH[f] < 0 ? 0 : m; }
    static constexpr double SADDLE = 287.4 / 80.0;                           // C: from the neck joint to the saddle, over the height of the heel. 0.1 mm at the top edge is 0.36 mm at the saddle
    double atSaddle() const { return (proudAt(0) - proudAt(1)) * SADDLE; }
    double flaw(int i) const { double v = std::max({splitSeen(0, i), tearTop[0][i] * (glueT[0] > 0 ? .3 : 1), gapSeen(0, i) > .2 ? gapSeen(0, i) : 0.}); return v < SEEN ? 0 : std::min(1., v); }
    static double most(const A& a) { return a.empty() ? 0 : *std::max_element(a.begin(), a.end()); }
    static int where(const A& a) { return a.empty() ? 0 : int(std::max_element(a.begin(), a.end()) - a.begin()); }
    double worstGap(int f) const { double m = 0; for (int i = 0; i < H; ++i) m = std::max(m, gapSeen(f, i)); return m; }
    double worstSplit(int f) const { double m = 0; for (int i = 0; i < H; ++i) m = std::max(m, splitSeen(f, i)); return m; }
    double worstTear(int f) const { double m = 0; for (int i = 0; i < H; ++i) m = std::max(m, tearSeen(f, i)); return m; }

    // ---------- the mentor ----------
    // tool: 0 trim, 1 graft, 2 ledge, 3 bind, 4 scrape, -1 all. Worst first. where: a station, so that the box can be turned to it
    std::vector<Advice> mentor(int tool = -1) const {
        std::vector<Advice> v; char t[200]; const char* nm[2] = {"top", "back"}; const auto on = [&](int k) { return tool < 0 || tool == k; }; const auto say = [&](int s, const char* why, const char* fix, int w = -1) { v.push_back({s, t, why, fix, w}); };
        for (int f = 0; f < 2; ++f) {
            if (on(0)) { const int i = where(split[f]); const double s = split[f][i];
                if (s > cover(f) && !(glued_[f] > 0)) { snprintf(t, sizeof t, "A split ran %.1f mm into the %s.", s, nm[f]); say(2, f ? "You were cutting from narrow to wide, or too thick across the end grain. The binding hides only the first 2.0 mm." : "You were cutting from narrow to wide, or too thick across the end grain. Binding and purfling hide only the first 3.1 mm.", "Work thin glue into it now, tape it shut and leave it until tomorrow. A closed split is a fine line. An open one is a gap for good.", i); }
                else if (s > .5 && !(glued_[f] > 0)) { snprintf(t, sizeof t, "A split ran %.1f mm in. The ledge will take it away.", s); say(1, "The grain rises toward the edge there and leads the split under your chisel.", "Turn round, and come at that place from its wide side.", i); }
                double lo = 0; int w = 0; for (int k = 0; k < H; ++k) if (over[f][k] < lo) { lo = over[f][k]; w = k; } if (lo < -.10) { snprintf(t, sizeof t, "There is a dent of %.2f mm in the side.", -lo); say(1, "The chip was thicker than the lip that was left. The chisel came off its flat back and dug in.", "At the end take 0.3 mm or less. The back then lies on the side and guides you.", w); } }
            if (on(2)) { const int i = where(f ? tearSide[1] : tearTop[0]), j = where(tearSide[f]); if (!f && tearTop[0][i] > SEEN && !(glueT[0] > 0)) { snprintf(t, sizeof t, "The spruce tore %.1f mm past the line.", tearTop[0][i]); say(tearTop[0][i] > .5 ? 2 : 1, "The chip was deeper than the knife line, so nothing stopped it.", "Glue the splinter back before you lose it. Then knife first, and never lift a chip deeper than the line.", i); }
                if (tearSide[f][j] > .2 && !(glueT[f] > 0)) { snprintf(t, sizeof t, "The side broke out %.1f mm below the line.", tearSide[f][j]); say(tearSide[f][j] > .8 ? 2 : 1, "The chip went deeper than the knife had been. Rosewood breaks past an unfinished line.", "Pull the gauge again until the line is as deep as the next chip.", j); }
                const int k = where(d[f]); if (d[f][k] > 6) { snprintf(t, sizeof t, "The ledge has gone almost through the lining."); say(2, "Side and lining are 8.1 mm together. What is left there cannot hold the plate.", "Glue a strip of lining wood in from the outside, let it dry, and cut the ledge again.", k); } else if (measured && d[f][k] > tb + .1) { snprintf(t, sizeof t, "The ledge is %.2f mm deeper than the strip is thick.", d[f][k] - tb); say(d[f][k] > 3.2 ? 2 : 1, d[f][k] > 3.2 ? "Past 3.2 mm there is little lining left to hold the plate." : "The binding will lie below the side, and you would have to scrape the whole side down to it.", "Glue a strip of veneer to the wall and cut it again. Then set the gauge a hair under the strip.", k); }
                if (most(wander[f]) > .08) { snprintf(t, sizeof t, "The first line wandered by %.2f mm.", most(wander[f])); say(1, "The grain leads a blade that is pressed hard before it has a groove to run in.", "The first pull is only a scratch. Press after that.", where(wander[f])); }
                if (!f && std::max(most(kTop), most(shelf)) > 1.7) { snprintf(t, sizeof t, "The step is %.1f mm deep in a 2.9 mm top.", std::max(most(kTop), most(shelf))); say(1, "Less than 1.2 mm of spruce is left over the glue there.", "Stop at 1.2 mm. The purfling needs no more.", where(kTop)); } }
            if (on(3) && boundH[f] >= 0) { const double g = worstGap(f), h = held(f); int w = 0; for (int i = 0; i < H; ++i) if (gapSeen(f, i) > gapSeen(f, w)) w = i;
                if (g > .2 && !(filled[f] > 0)) { snprintf(t, sizeof t, "There is a gap of %.2f mm beside the binding.", g); say(2, "The strip was not bent far enough there, or something was left in the corner. Tape closes a small error. Only the iron closes a big one.", "Fill it with dust and glue. It will show at about half its size.", w); }
                if (h < .85) { snprintf(t, sizeof t, "Only %.0f%% of the glue on the %s took hold.", 100 * h, nm[f]); say(2, "The last tapes went on after the glue had skinned over, or the gap was too wide for glue.", "Lay everything out first and rehearse it dry. The glue gives you about 5 minutes.", w); } }
            if (on(4) && boundH[f] >= 0) { if (most(lossTop[f]) > .2) { snprintf(t, sizeof t, "You scraped %.2f mm off the %s.", most(lossTop[f]), nm[f]); say(2, f ? "The scraper leaned onto the plate." : "The scraper leaned onto the spruce, and spruce goes nearly three times as fast as maple.", "It cannot be put back. Blend it over 80 mm so that nobody sees it.", where(lossTop[f])); }
                else if (most(lossTop[f]) > .1) { snprintf(t, sizeof t, "The %s has lost %.2f mm beside the binding.", nm[f], most(lossTop[f])); say(1, "The scraper is leaning onto the soft wood. The pencil line is gone there.", "Keep your hand over the strip. Stop when the bite turns into a glide.", where(lossTop[f])); }
                if (most(ripple[f]) > .05) { snprintf(t, sizeof t, "The scraper is starting to chatter."); say(1, "Every stroke ran the same way, so the ripples fell into step.", "Go to and fro. Each turn skews the scraper the other way and wipes them out.", where(ripple[f])); }
                if (sinkB[f] > .02) { snprintf(t, sizeof t, "It was scraped %.0f hours after the glue.", std::max(8., -8 * std::log(sinkB[f] / .06))); say(1, "The wood was still swollen with water from the glue. When it dries, the line sinks a few hundredths.", "Leave glue a full day before you level anything over it.", -1); } } }
        if (on(1)) { if (graftH >= 0 && graftGap() > .2) { snprintf(t, sizeof t, "The end graft shows a line of %.2f mm.", graftGap()); say(1, "It was glued while light still came through at one end.", "Saw it out and go 2 mm wider. Then plane the wedge, not the guitar.", 120); }
            if (graftHole() > 0) { snprintf(t, sizeof t, "The wedge is %.0f mm too short for its slot.", graftHole()); say(2, "The ledges cut away 6 mm at each end, and the gap goes further than that.", "Saw it out and make a new one.", 120); }
            if (chipOff > .2) { snprintf(t, sizeof t, "The edge of the slot broke out by %.1f mm.", chipOff); say(1, "The chip was deeper than the saw cut beside it.", "Saw both lines down to the pale block first.", 120); }
            if (sunk > .02) { snprintf(t, sizeof t, "The graft was levelled too soon."); say(1, "Water from the glue was still in the wood. When it dries, the joint sinks a few hundredths and shows as a line.", "Leave it a full day.", 120); }
            if (graftH < 0 && in && floorHigh() > .1) { snprintf(t, sizeof t, "The wedge rocks."); say(1, "There is a high spot under it, so its edges cannot close.", "Take it out, lay the rule on the floor and pare the dark places down to the block.", 120); } }
        if (on(3)) { if (bent == 3) { snprintf(t, sizeof t, "The strips broke."); say(2, "Hard maple 2 mm thick breaks cold at a curve of about 82 mm, and the waist is 61 mm. It has to be hot, damp and bent all the way.", "Take a new pack. Damp it, heat it until it gives, and bend the waist first.", -1); }
            if (scorch > 1) { snprintf(t, sizeof t, "The maple is burnt brown."); say(1, "It lay on the iron too long or too hot. Scorch goes deep in light wood.", "Use about 180 C, keep it damp and keep it moving.", -1); } }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }

    Bench::Grade grade() const {
        double w = 0, g = 0, s = 0, t = 0, p = 0, l = 0, r = 0; for (int f = 0; f < 2; ++f) { const auto q = widths(f); w = std::max(w, q.second - q.first); g = std::max(g, worstGap(f)); s = std::max(s, worstSplit(f)); t = std::max(t, worstTear(f)); p = std::max({p, most(pTop[f]), most(pSide[f])}); l = std::max(l, most(lossTop[f])); r = std::max(r, most(ripple[f])); }
        const bool b = bound(); return rank({{"Both plates bound, the glue dry", b && boundH[0] >= 24 && boundH[1] >= 24}, {"No split or tear left over 0.1 mm", b && s <= SEEN && t <= SEEN}, {"No gap over 0.2 mm beside the binding", b && g <= .2}, {"At least 90% of the glue holds", b && held(0) >= .9 && held(1) >= .9}, {"End graft closed to 0.1 mm", graftDone() && graftGap() <= .1 && graftHole() <= 0 && chipOff <= .2},
            {"Scraped flush, nothing over 0.05 mm", b && levelDone(0) && levelDone(1)}, {"Less than 0.1 mm lost beside it", b && l <= .1 && r <= .05}, {"Binding even in width to 0.2 mm", b && w <= .2}});
    }

    // Every field once, in one order. An old save gives 0 for a field it does not know, so new ones go at the end. Rounded to 0.0001 mm, so that a save stays small
    template <class IO> static void q4(IO& o, double& x) { if (o.save) { double r = std::round(x * 1e4) / 1e4; o.d(r); } else o.d(x); if (!std::isfinite(x) || std::fabs(x) > 1e7) x = 0; }
    template <class IO> static void rail(IO& o, A& a, int n, double def, double lo = -9, double hi = 4000) { double k = 0; if (o.save) for (double x : a) if (std::fabs(x - def) > 5e-5) { k = n; break; } o.d(k); if (!o.save) a.assign(size_t(n), def); if (int(k) != n) return; for (auto& x : a) { q4(o, x); if (!o.save) x = std::clamp(x, lo, hi); } }   // an untouched row costs one number
    template <class IO> static void ties(IO& o, std::vector<Tie>& t) { int k = (int)t.size(); o.n(k); if (!o.save) t.assign(size_t(std::clamp(k, 0, 80)), Tie{}); for (auto& q : t) { o.n(q.i); q4(o, q.kind); q4(o, q.pull); q4(o, q.at); if (!o.save) { q.i = std::clamp(q.i, 0, H - 1); q.pull = std::clamp(q.pull, 0., 60.); } } }
    template <class IO> void io(IO& o) {
        o.n(seed); double full = 1; o.d(full); if (!o.save && full < .5) { *this = Heri(seed); return; }    // a save that stopped right at the start gives a fresh guitar
        q4(o, shopMin); q4(o, hours); o.n(help); q4(o, jTop); q4(o, jSide); if (!o.save) wood(jTop, jSide);
        for (int f = 0; f < 2; ++f) { rail(o, over[f], H, LIP); rail(o, split[f], H, 0); q4(o, glued_[f]); }
        q4(o, seam); for (auto& k : kerf) for (double& e : k) q4(o, e); for (double& s : sawn) q4(o, s); for (double& w : wedge) q4(o, w); q4(o, chipOff); q4(o, graftH); q4(o, proud); q4(o, sunk); for (double& s : seat) q4(o, s); q4(o, slid); o.n(wedges); o.n(in); rail(o, floor_, CELLS, SIDE);
        q4(o, dSet); q4(o, tb); o.n(measured); rail(o, kTop, H, 0); rail(o, shelf, H, 0); for (int f = 0; f < 2; ++f) { for (auto* a : {&kSide[f], &wander[f], &d[f], &tearTop[f], &tearSide[f]}) rail(o, *a, H, 0); rail(o, chip[f], H, .3); q4(o, glueT[f]); } o.n(veneers);
        o.n(bent); o.n(packs); q4(o, stretch); q4(o, scorch); q4(o, ironC); o.n(strap); o.n(damp); rail(o, err, H, 0, -90, 90);
        for (int f = 0; f < 2; ++f) { ties(o, tie[f]); ties(o, plan[f]); q4(o, clock[f]); q4(o, boundH[f]); q4(o, filled[f]); rail(o, gap[f], H, 0); rail(o, bond[f], H, 1); int n = (int)lines[f].size(); o.n(n); if (!o.save) lines[f].assign(size_t(std::clamp(n, 0, 80)), 0); for (auto& x : lines[f]) { o.d(x); if (!o.save) x = std::clamp(x, 0., 239239.); } }
        for (int f = 0; f < 2; ++f) { for (auto* a : {&pTop[f], &pSide[f], &lossTop[f], &lossSide[f], &ripple[f], &streak[f]}) rail(o, *a, H, 0, -99); q4(o, sinkB[f]); }
        int on = band && bent == 1 ? 1 : 0; o.n(on); if (!o.save) { band.reset(); if (on) band = fresh(); }     // the strips on the iron, only while they are there
        if (on) { auto& s = *band; q4(o, s.clock); for (auto& c : s.st) { q4(o, c.k); micro(o, c.e0); q4(o, c.damage); micro(o, c.peak[0]); micro(o, c.peak[1]); q4(o, c.scorchIn); q4(o, c.scorchOut); for (auto& z : c.c) { tenth(o, z.T); tenth(o, z.M); micro(o, z.ep); } if (!o.save) { for (auto& z : c.c) { if (z.T < 5 || z.T > 400) z.T = 21; if (z.M < .3 || z.M > 40) z.M = 8.5; } c.k = std::clamp(c.k, -45., 45.); } } }
        if (!o.save) mendState();
    }
    template <class IO> static void micro(IO& o, double& x) { if (o.save) { double r = std::round(x * 1e6); o.d(r); } else { o.d(x); x = std::isfinite(x) ? std::clamp(x * 1e-6, -.2, .2) : 0; } }
    template <class IO> static void tenth(IO& o, double& x) { if (o.save) { double r = std::round(x * 100) / 100; o.d(r); } else o.d(x); }
    // A save cut off half way must still open as a guitar that can be worked on
    void mendState() { const bool cutShort = tb < 1 || dSet < 1; if (cutShort) { tb = 2.03 + .05 * hash(9); dSet = 2.1; proud = proud > 0 || graftH >= 0 ? proud : .2; if (wedge[0] < 1 || wedge[1] < 1) { wedge[0] = slot(0) + .4; wedge[1] = slot(1) + .4; } if (graftH == 0) graftH = -1; if (!wedges) wedges = 1; }
        bent = std::clamp(bent, 0, 3); packs = std::max(1, packs); if (ironC < 100) ironC = 180; if (wedges < 1) wedges = 1; if (bent == 1 && !band) bent = 0; for (int f = 0; f < 2; ++f) { if (boundH[f] == 0) boundH[f] = -1; if (clock[f] == 0) clock[f] = -1; if (bent != 2) { clock[f] = -1; if (boundH[f] < 0) tie[f].clear(); } if (boundH[f] > 0 && pTop[f][0] == 0 && lossTop[f][0] == 0 && most(pTop[f]) == 0 && most(lossTop[f]) == 0) for (int i = 0; i < H; ++i) { pTop[f][i] = TALL - LEDGE; pSide[f][i] = tb - d[f][i]; } } }
};
}
