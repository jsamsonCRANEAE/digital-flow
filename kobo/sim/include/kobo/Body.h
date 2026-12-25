// Closing the box: true the rim in a radius dish, clamp and glue the plates before the glue skins over, and hear what the trapped air does.
// Engine-independent C++17, metres and newtons. Constants marked ESTIMATE are ours, not published.
#pragma once
#include "Shop.h"
#include <memory>
namespace kobo {

// ---------- the closed box as an instrument ----------
// Every plate mode is a spring and mass; the plug of air in the soundhole is one more. They all push on the same trapped air.
// Potential = sum(w_i^2 q_i^2)/2 + k (sum a_i q_i)^2 / 2, with k = rho c^2 / V. That is a diagonal plus one rank-one term,
// so the coupled notes are the roots of 1 + k sum a_i^2 / (w_i^2 - x) = 0, exactly one between each pair of uncoupled ones.
struct Air { static constexpr double RHO = 1.2, C = 343; };
struct Coupled {
    Vec w2, a; double k = 0;                                               // uncoupled w^2, volume swept per unit of each coordinate, air spring
    Vec x;                                                                 // coupled w^2, ascending
    void solve() {
        std::vector<std::pair<double, double>> p; double s = 0; for (size_t i = 0; i < w2.size(); ++i) { p.push_back({w2[i], a[i] * a[i]}); s += a[i] * a[i]; } std::sort(p.begin(), p.end()); x.clear();
        auto f = [&](double v) { double r = 1; for (auto& q : p) r += k * q.second / (q.first - v); return r; };
        for (size_t i = 0; i < p.size(); ++i) { double lo = p[i].first, hi = i + 1 < p.size() ? p[i + 1].first : lo + k * s + 1; const double pad = (hi - lo) * 1e-13; lo += pad; hi -= pad;
            for (int n = 0; n < 90; ++n) { const double m = (lo + hi) / 2; (f(m) < 0 ? lo : hi) = m; } x.push_back((lo + hi) / 2); }
    }
    // Unit-mass shape of coupled note m, in the uncoupled coordinates
    Vec shape(int m) const { Vec v(a.size()); double n = 0; for (size_t i = 0; i < a.size(); ++i) { v[i] = a[i] / (w2[i] - x[m]); n += v[i] * v[i]; } n = std::sqrt(n); for (auto& q : v) q /= n; return v; }
};
inline double holeMass(double r = HOLE_R, double t = .003) { return Air::RHO * PI * r * r * (t + 1.7 * r); }              // air plug with its two end corrections
inline double helmholtz(double volume, double r = HOLE_R) { const double S = PI * r * r; return std::sqrt(Air::RHO * Air::C * Air::C * S * S / (volume * holeMass(r))) / (2 * PI); }

class Body {
public:
    static constexpr int N = 240;                                          // stations round the rim, about 6 mm apart
    static constexpr double PLAN_NECK = .0805, PLAN_TAIL = .0995;          // side depth in the procedure
    static constexpr double PLATE_EI = .3;                                 // ESTIMATE, N m2: a 20 mm wide strip of 2.9 mm plate, averaged round the grain
    static constexpr double SEAT = 6e8;                                    // N/m2: 8 mm of lining under the plate, squeezed across the grain
    static constexpr double CLAMP_N = 120, PAD = .015;                     // ESTIMATE: finger-tight spool clamp; its felt pad is 30 mm across
    static constexpr double GRIT = 1.4e-7;                                 // ESTIMATE: metres sanded per (N/m) of edge load per metre of travel, 80 grit
    static constexpr double OPEN_MIN = 5, TOTAL_MIN = 12;                  // Titebond Original at 21 C and 50% RH: 4-6 min open, 10-15 min total
    static constexpr double GAP_OK = 1.5e-4;                               // USDA Wood Handbook ch. 10: the strongest gluelines are 0.08-0.15 mm; thicker ones weaken

    struct Pt { double x, y, s, ds; };
    std::vector<Pt> pt; double around = 0, area = 0;
    struct Side {                                                          // one edge of the rim: 0 the top edge, 1 the back edge
        Vec e; std::vector<char> chalk; std::vector<double> clamp; std::vector<double> when; std::vector<int> ends; bool pocket = false, pinned = false, dry = false, glued = false; double offset = 0, clock = -1; Vec gap; Vec bond;
        Vec prop, wide, grip, ledge;                                       // from your own rim and binding, empty for the shop's. prop: station and height in m of each brace end that does not drop into its pocket. wide: mm of the 8.1 mm edge the plate meets. grip: how well the lining holds. ledge: mm the binding's ledge took from it
    };
    Side side[2]; double trim = 0;                                         // trim: extra side depth over the plan, m
    double shopMin = 0; unsigned seed;

    explicit Body(unsigned sd = 1) : seed(sd) {
        const auto& o = outline(); const int n = (int)o.size() / 2; pt.resize(N);
        for (int i = 0; i < N; ++i) { const int j = i * n / N, k = (j + 1) % n; pt[i] = {o[2 * j], o[2 * j + 1], around, std::hypot(o[2 * k] - o[2 * j], o[2 * k + 1] - o[2 * j + 1])}; around += pt[i].ds; area += (o[2 * j] * o[2 * k + 1] - o[2 * k] * o[2 * j + 1]) / 2; }
        area = std::fabs(area); std::mt19937 r(sd * 77 + 5); std::uniform_real_distribution<double> u(0, 1);
        for (int f = 0; f < 2; ++f) { auto& S = side[f]; S.e.assign(N, 0); S.chalk.assign(N, 1); S.offset = (u(r) < .5 ? -1 : 1) * (.7 + .9 * u(r)) * 1e-3;
            // A hand-trimmed edge: long waves from the plane, short bumps where chisel cuts and lining blocks meet. ESTIMATE
            double a[6], b[6]; for (int h = 0; h < 6; ++h) { a[h] = (.24 / (1 + .35 * h)) * (.5 + u(r)) * 1e-3; b[h] = u(r) * 2 * PI; } const int k[5] = {13, 17, 22, 28, 35}; double c[5], g[5]; for (int h = 0; h < 5; ++h) { c[h] = (.05 + .07 * u(r)) * 1e-3; g[h] = u(r) * 2 * PI; }
            for (int i = 0; i < N; ++i) { double v = 0; for (int h = 0; h < 6; ++h) v += a[h] * std::sin((h + 2) * 2 * PI * pt[i].s / around + b[h]); for (int h = 0; h < 5; ++h) v += c[h] * std::sin(k[h] * 2 * PI * pt[i].s / around + g[h]); S.e[i] = v; } const double lo = *std::min_element(S.e.begin(), S.e.end()); for (auto& v : S.e) v -= lo; }
    }

    // ---------- the dish ----------
    // A rigid bowl laid on the edge and pressed down at (px, py). It settles where the springy edge carries the push, then wears what it touches (Preston: wear = pressure x travel).
    void dish(int f, double px, double py, double newton, double travel) {
        auto& S = side[f]; if (S.glued) return; double q[3]; Vec load; settle(S.e, px, py, newton, q, load); shopMin += travel / .25 / 60;
        for (int i = 0; i < N; ++i) if (load[i] > 0) { const double cut = std::min(GRIT * load[i] * travel, 1e-4); S.e[i] -= cut; if (cut > 5e-7) S.chalk[i] = 0; }
    }
    double chalkLeft(int f) const { int n = 0; for (char c : side[f].chalk) n += c; return double(n) / N; }
    // Worst step away from the best-fitting dish, and how far that dish has been tipped from level, both metres
    struct Fit { double wave, tip, drop; };
    Fit fit(int f) const { const auto& e = side[f].e; double q[3]; plane(e, q); double lo = 1, hi = -1, m = 0; for (int i = 0; i < N; ++i) { const double r = e[i] - q[0] - q[1] * pt[i].x - q[2] * (pt[i].y + .2475); lo = std::min(lo, r); hi = std::max(hi, r); m += e[i] / N; } return {hi - lo, std::hypot(q[1] * .383, q[2] * .495), -m}; }

    // ---------- clamps and glue ----------
    void clamp(int f, double s, double minutes = -1) { auto& S = side[f]; if (S.glued || S.clamp.size() >= 64) return; for (double c : S.clamp) if (apart(c, s) < .02) return; const bool wet = S.clock >= 0; if (wet) S.clock += minutes > 0 ? minutes : S.dry ? .115 : .23; shopMin += .23; S.clamp.push_back(s); S.when.push_back(wet ? S.clock : -1); }   // ESTIMATE: 7 s a clamp when rehearsed, 14 s when not
    void unclamp(int f, double s) { auto& S = side[f]; if (S.glued) return; for (size_t i = 0; i < S.clamp.size(); ++i) if (apart(S.clamp[i], s) < .02) { S.clamp.erase(S.clamp.begin() + i); S.when.erase(S.when.begin() + i); return; } }
    // Braces run out onto the lining, where they are still STUB high. Until each has a pocket to drop into, it props the plate off the rim.
    static constexpr double STUB = .0025;
    void land(int f, const Plate& p) { auto& E = side[f].ends; E.clear(); for (const auto& b : p.braces) for (int e = 0; e < 2; ++e) { const int k = nearest(e ? b.x1 : b.x0, e ? b.y1 : b.y0); if (b.name != "bridge" && std::hypot(pt[k].x - (e ? b.x1 : b.x0), pt[k].y - (e ? b.y1 : b.y0)) < .014) E.push_back(k); } }
    void cutPockets(int f) { auto& S = side[f]; if (!S.pocket && !S.glued) { S.pocket = true; shopMin += S.prop.empty() ? 38 : 10; S.prop.clear(); } }        // docs/PROCESS.md: 60-90 min for both plates
    void pin(int f) { auto& S = side[f]; if (!S.pinned) { S.pinned = true; S.offset *= .12; shopMin += 12; } }
    // Take the clamps off again and spread glue. Rehearsed means every one was on once already.
    void spread(int f) { auto& S = side[f]; if (S.glued) return; S.dry = S.clamp.size() >= 16; S.clamp.clear(); S.when.clear(); S.clock = 1.4; shopMin += 1.4; }   // ESTIMATE: 1.4 min to brush a 1.5 m edge
    void wait(int f, double min) { if (side[f].clock >= 0) side[f].clock += min; shopMin += min; }

    // How far the plate stands off the rim at every station with the clamps now on. The plate edge is a beam on a one-sided bed.
    Vec press(int f, Vec* load = nullptr) const {
        const auto& S = side[f]; Vec F(N, 0); for (double c : S.clamp) { double w = 0; for (int i = 0; i < N; ++i) if (apart(pt[i].s, c) <= PAD) w += pt[i].ds; for (int i = 0; i < N; ++i) if (apart(pt[i].s, c) <= PAD) F[i] += CLAMP_N * pt[i].ds / w; }
        const double weight = .6; for (int i = 0; i < N; ++i) F[i] += weight * pt[i].ds; Vec z, e = S.e; if (!S.prop.empty()) { for (size_t q = 0; q + 1 < S.prop.size(); q += 2) for (int d = -1; d < 2; ++d) { const int k = (int(S.prop[q]) + d + N) % N; e[k] = std::max(e[k], S.e[k] + S.prop[q + 1]); } } else if (!S.pocket) for (int k : S.ends) for (int d = -1; d < 2; ++d) e[(k + d + N) % N] = S.e[(k + d + N) % N] + STUB; bed(e, F, z, load); Vec g(N); for (int i = 0; i < N; ++i) g[i] = std::max(0., z[i] - S.e[i]); return g;
    }
    // Leave it overnight. The bond at each station needs a thin line and glue that was still wet when the clamp came down.
    bool close(int f) { auto& S = side[f]; if (S.glued || S.clock < 0 || S.clamp.size() < 4) return false; S.gap = press(f); S.bond.assign(N, 1); S.wide.clear(); S.grip.clear(); if (lineTop[f].size() == N) { S.wide.resize(N); S.grip = lineHold[f]; for (int i = 0; i < N; ++i) S.wide[i] = meets(f, i, lineTop[f][i] - S.e[i] * 1e3); }
        for (int i = 0; i < N; ++i) { double t = S.clock, d = 9; for (size_t c = 0; c < S.clamp.size(); ++c) { const double q = apart(S.clamp[c], pt[i].s); if (q < d) { d = q; t = S.when[c]; } } S.bond[i] = std::clamp(1 - (S.gap[i] - GAP_OK) / 3.5e-4, 0., 1.) * std::clamp(1 - (t - OPEN_MIN) / (TOTAL_MIN - OPEN_MIN), 0., 1.); }
        S.glued = true; shopMin += 24 * 60; return true; }
    double held(int f) const { const auto& S = side[f]; if (!S.glued) return 0; double b = 0; for (int i = 0; i < N; ++i) b += S.bond[i] * pt[i].ds; return b / around; }

    // ---------- what your own rim, braces and binding bring ----------
    // Everything that is not a number means the shop's own work, so this can be called again and again. Nothing changes under a plate that is already glued, but the binding comes after that
    struct Given { const double *edge[2], *lining[2], *hold[2], *prop[2], *pocket, *ledge[2], *back; };   // N mm above the finished line, N mm, N shares, rows of station and mm (6 on the top, 8 on the back), 0 or 1, 31 shares of the glue width; four heights and four bonds of the back braces, and its dome
    double back[9] = {};                                                   // heights m, bonds, dome m. 0: the shop's
    Vec lineTop[2], lineHold[2];                                           // the lining under each edge as you left it, mm over the finished line and share that holds
    void given(const Given& g) {
        std::unique_ptr<Body> shop;
        for (int f = 0; f < 2; ++f) { auto& S = side[f]; if (!S.glued) {
                if (chalkLeft(f) >= 1) { if (std::isfinite(g.edge[f][0])) for (int i = 0; i < N; ++i) S.e[i] = std::clamp(g.edge[f][i], -20., 20.) / 1e3; else { if (!shop) shop = std::make_unique<Body>(seed); S.e = shop->side[f].e; } }   // once the dish has touched it, the edge is what it is
                lineTop[f].clear(); lineHold[f].clear(); if (std::isfinite(g.lining[f][0]) && std::isfinite(g.hold[f][0])) { lineTop[f].assign(g.lining[f], g.lining[f] + N); lineHold[f].assign(g.hold[f], g.hold[f] + N); }
                const bool mine = std::isfinite(g.prop[f][0]); if (mine && !(S.pocket && S.prop.empty())) { S.prop.clear(); for (int k = 0; k < (f ? 8 : 6); ++k) if (g.prop[f][2 * k + 1] > .1) { S.prop.push_back(std::clamp(g.prop[f][2 * k], 0., N - 1.)); S.prop.push_back(std::clamp(g.prop[f][2 * k + 1], 0., 5.) / 1e3); } S.pocket = S.prop.empty(); } else if (!mine && !S.prop.empty()) { S.prop.clear(); S.pocket = false; } }
            S.ledge.clear(); if (std::isfinite(g.ledge[f][0])) for (int i = 0; i < 31; ++i) S.ledge.push_back(8.1 - 6.1 * std::clamp(g.ledge[f][i], 0., 1.)); }
        if (!side[1].glued) for (int i = 0; i < 9; ++i) back[i] = std::isfinite(g.back[i]) ? g.back[i] : 0;
    }
    // How much the plate rises over one mm across the edge, there: r cos(phi) / R for the dome, and for the back the taper of the body as well
    double rise(int f, int i) const { const int a = (i + N - 1) % N, c = (i + 1) % N; const double ux = pt[c].x - pt[a].x, uy = pt[c].y - pt[a].y, l = std::hypot(ux, uy); const double in = (pt[i].x * uy - (pt[i].y + .2475) * ux) / l, up = (in < 0 ? -1 : 1) * ux / l; return f ? std::max(.005, std::fabs(in) / 4.57 - (PLAN_TAIL - PLAN_NECK) / .495 * up) : std::max(1e-3, std::fabs(in) / 7.62); }
    // The share of the edge's glue width that is left at station i: the lining may lie low, hold badly, or have lost wood to the binding's ledge. 1 for the shop's work
    double seat(int f, int i) const { const auto& S = side[f]; double ledge = 2; if (S.ledge.size() == 31) { const double u = (i <= N / 2 ? i : N - i) / 4.; const int a = std::min(29, int(u)); ledge = std::max(2., S.ledge[a] + (u - a) * (S.ledge[a + 1] - S.ledge[a])); } if (S.wide.size() != N && ledge <= 2) return 1; const double w = S.wide.size() == N ? S.wide[i] : 8.1, h = S.grip.size() == N ? S.grip[i] : 1; return std::clamp((w - ledge) / 6.1, 0., 1.) * std::min(1., h / .85); }
    // How many of the 8.1 mm hold when the lining's top lies `up` mm over the sanded edge. The dish brings side and lining to one slope as far as the lining reaches; past that the plate rises away from it, and a thicker glue line holds less, by the same law as the gaps round the rim
    double meets(int f, int i, double up) const { double w = 2.1; const double k = rise(f, i); for (int q = 0; q < 12; ++q) { const double gap = std::max(0., (2.1 + (q + .5) * .5) * k - up) / 1e3; w += .5 * std::clamp(1 - (gap - GAP_OK) / 3.5e-4, 0., 1.); } return w; }
    double seated(int f) const { double b = 0; for (int i = 0; i < N; ++i) b += seat(f, i) * pt[i].ds; return b / around; }

    // ---------- sound ----------
    double depth(double y) const { const double t = std::clamp(-y / .495, 0., 1.); return PLAN_NECK + (PLAN_TAIL - PLAN_NECK) * t + trim; }
    double volume() const { const double drop = fit(0).drop + fit(1).drop; return std::max(.004, area * ((PLAN_NECK + PLAN_TAIL) / 2 + trim - drop + .0055) - 5.5e-4); }     // 5.5 mm: rise of both domes. 0.55 litre: blocks, linings and braces

    // own: four heights, four bonds and the dome from your own brace bench. 0 or none: the shop's
    static Plate backPlate(const Wood& w, double t = .0026, const double* own = nullptr) {
        Plate p(w, false); p.setThickness(t); if (own && own[0] <= 0) own = nullptr; if (own) p.dome = own[8]; const double ys[4] = {-.062, -.170, -.300, -.410};
        for (int i = 0; i < 4; ++i) { double hw = 0; const auto& o = outline(); for (size_t k = 0; k < o.size(); k += 2) if (std::fabs(o[k + 1] - ys[i]) < .004) hw = std::max(hw, std::fabs(o[k])); hw -= .009; Vec h(60); for (int k = 0; k < 60; ++k) h[k] = (own ? own[i] : .013) * (std::pow(std::clamp((1 - std::fabs(2 * (k + .5) / 60 - 1)) / .2, 0., 1.), .8) * .84 + .16); p.braces.push_back({"back brace", -hw, ys[i], hw, ys[i], .008, h, own ? own[i] : .013}); if (own) p.braces.back().bond = own[4 + i]; }
        return p;
    }
    struct Voice { Vec f, rad, loss, back; double air = 0, top = 0; };       // each note: pitch, how strongly it speaks when tapped at the bridge, loss factor, the back's share of the motion.
    // top: the top's own main note. With the box closed it is found with the back held still, because a free back shares the motion over several notes and none of them is the top's alone
    static constexpr int MT = 8, MB = 6;
    // An arched plate can only bow if its rim spreads. 3D FEA of the back: 139 Hz with the rim free to spread, 186 Hz with it held (data/fea/back.json).
    // ARCH turns the plate's membrane stiffness into that upper case; a real rim lies between, and HELD takes the middle. ESTIMATE
    static constexpr double ARCH = .62, HELD = .5;
    static double archOf(const Plate& p, double R, double held = HELD) { double h = 0; for (auto& c : p.cells) h += c.h / p.cells.size(); const auto& w = p.wood; return held * ARCH * h * (w.EL + w.ER + 2 * w.nuLR * w.ER) / (R * R); }
    // The bridge: ebony, grain across the guitar, 152 x 34 mm and 9 mm thick thinning to its wings, with saddle and pins
    static void addBridge(Plate& p) { Vec h(60); for (int i = 0; i < 60; ++i) { const double x = std::fabs((i + .5) / 60 - .5) * 152; h[i] = (9 - 5.2 * std::pow(std::clamp((x - 42) / 26, 0., 1.), 1.3)) * 1e-3; } Brace b{"bridge", -.076, SADDLE_Y - .003, .076, SADDLE_Y - .003, .034, h, .009}; b.E = 18.58e9; b.rho = 1040; p.braces.push_back(b); }   // gaboon ebony 955 kg/m3, plus about 4 g of bone and pins spread along it
    // stage 1: top glued to the rim, back still off. stage 2: closed.
    Voice voice(Plate top, Plate back, int stage) const {
        glueEdge(top, 0); top.arch = archOf(top, top.dome > 0 ? top.dome : 7.62); auto m = top.solve(MT); Voice v; Plate::Shape s; auto at = [&](const Plate& p, const Plate::Modes& mm, int k) { return p.shape(mm, k, .02, SADDLE_Y + .02); };
        if (stage < 2) { for (int k = 0; k < MT; ++k) { v.f.push_back(m.freq[k]); v.rad.push_back(std::fabs(at(top, m, k) * top.volume(m, k)) * std::pow(m.freq[k] / 200, 2)); v.loss.push_back(.026); v.back.push_back(0); } v.top = m.freq[0]; return v; }
        glueEdge(back, 1); back.arch = archOf(back, back.dome > 0 ? back.dome : 4.57); auto b = back.solve(MB); Coupled c; Vec drive; const double S = PI * HOLE_R * HOLE_R, V = volume(); c.k = Air::RHO * Air::C * Air::C / V;
        for (int k = 0; k < MT; ++k) { c.w2.push_back(std::pow(2 * PI * m.freq[k], 2)); c.a.push_back(top.volume(m, k)); drive.push_back(at(top, m, k)); }
        for (int k = 0; k < MB; ++k) { c.w2.push_back(std::pow(2 * PI * b.freq[k], 2)); c.a.push_back(back.volume(b, k)); drive.push_back(0); }
        c.w2.push_back(1.); c.a.push_back(S / std::sqrt(holeMass())); drive.push_back(0); c.solve(); const int A = MT + MB; const double air2 = c.w2.back(), airA = c.a.back();
        { Coupled t; for (int k = 0; k < MT; ++k) { t.w2.push_back(c.w2[k]); t.a.push_back(c.a[k]); } t.w2.push_back(air2); t.a.push_back(airA); t.k = c.k; t.solve(); double most = 0; for (size_t n = 1; n < t.x.size(); ++n) { const double q = t.shape((int)n)[0]; if (q * q > most) { most = q * q; v.top = std::sqrt(std::max(0., t.x[n])) / (2 * PI); } } }
        for (size_t n = 0; n < c.x.size(); ++n) { const double f = std::sqrt(std::max(0., c.x[n])) / (2 * PI); if (f < 20) continue; Vec q = c.shape((int)n); double push = 0, flow = 0, eb = 0; for (size_t i = 0; i < q.size(); ++i) { push += drive[i] * q[i]; flow += c.a[i] * q[i]; if ((int)i >= MT && (int)i < A) eb += q[i] * q[i]; }
            v.f.push_back(f); v.rad.push_back(std::fabs(push * flow) * std::pow(f / 200, 2)); v.loss.push_back(.022 + .02 * q[A] * q[A]); v.back.push_back(eb);
            if (!v.air) v.air = f; }
        return v;
    }
    // Sound pressure against pitch for the same tap at every pitch, peak 1. rad already holds (f / 200)^2, so it is taken out again
    static Vec curve(const Voice& v, double f0, double f1, int n) { Vec r(n); double top = 1e-12; for (int i = 0; i < n; ++i) { const double f = f0 + (f1 - f0) * i / (n - 1); std::complex<double> s = 0; for (size_t k = 0; k < v.f.size(); ++k) { const double u = f / v.f[k]; s += v.rad[k] / (v.f[k] * v.f[k]) * u * u / std::complex<double>(1 - u * u, u * (v.loss[k] + 1.3 / v.f[k])); } r[i] = std::abs(s); top = std::max(top, r[i]); } for (auto& q : r) q /= top; return r; }
    static std::vector<float> knock(const Voice& v, double seconds = 1.5, int rate = 44100) {
        std::vector<float> out(size_t(seconds * rate), 0.f); Vec s(out.size(), 0); double top = 1e-12;
        for (size_t k = 0; k < v.f.size(); ++k) { const double w = 2 * PI * v.f[k], d = w * v.loss[k] / 2 + 4, a = v.rad[k] / v.f[k] * std::exp(-std::pow(v.f[k] / 900, 2)); for (size_t i = 0; i < s.size(); ++i) { const double t = double(i) / rate; s[i] += a * std::exp(-d * t) * std::sin(w * t); } }
        std::mt19937 r(7); std::normal_distribution<double> n(0, 1); double lp = 0, mx = 1e-12; for (double q : s) mx = std::max(mx, std::fabs(q)); for (size_t i = 0; i < size_t(rate / 60); ++i) { lp += .25 * (n(r) - lp); s[i] += mx * lp * .12 * std::exp(-double(i) / (rate * .003)); }
        for (double q : s) top = std::max(top, std::fabs(q)); for (size_t i = 0; i < s.size(); ++i) out[i] = float(.85 * s[i] / top); return out;
    }

    // ---------- mentor and grade ----------
    std::vector<Advice> mentor() const {
        std::vector<Advice> r; char t[300]; const char* nm[2] = {"top", "back"};
        for (int f = 0; f < 2; ++f) { const auto& S = side[f]; const auto q = fit(f);
            if (q.tip > .7e-3) { snprintf(t, sizeof t, "The %s edge is tipped by %.1f mm.", nm[f], q.tip * 1e3); r.push_back({1, t, "You leaned on one side of the dish, so that side wore faster. A tipped edge tips the plate, and the neck angle goes with it.", "Keep walking round the rim, and give the high side a few more turns.", -1}); }
            if (S.glued && q.wave > 5e-4) { snprintf(t, sizeof t, "The %s was glued to an edge that waves by %.1f mm.", nm[f], q.wave * 1e3); r.push_back({1, t, "The clamps bent the plate to follow it, so it is under strain before a string goes on.", "The dish makes the edge fit the plate. Clamps only hide a bad fit.", -1}); }
            if (!S.glued) continue; int bad = 0; double worst = 0, late = 0; for (int i = 0; i < N; ++i) { bad += S.bond[i] < .5; worst = std::max(worst, S.gap[i]); } for (double w : S.when) late = std::max(late, w);
            if (std::fabs(S.offset) > .5e-3) { snprintf(t, sizeof t, "The %s slid %.1f mm off the centreline.", nm[f], std::fabs(S.offset) * 1e3); r.push_back({f ? 1 : 2, t, "Wet glue is slippery, and the first clamp pushes the plate sideways. A top glued off-line sends the strings toward one edge of the neck.", "Drill two small locating pins through the plate into the blocks before the glue goes on.", -1}); }
            const bool mine = !S.prop.empty(), prop = mine || (!S.pocket && !S.ends.empty()); if (mine) { double m = 0; for (size_t q = 1; q < S.prop.size(); q += 2) m = std::max(m, S.prop[q]); if (m > 3e-4) { snprintf(t, sizeof t, "A brace end holds the %s %.1f mm up.", nm[f], m * 1e3); r.push_back({m > 1e-3 ? 2 : 1, t, "Its pocket in the lining was too shallow, so the brace stands on the floor of it and the plate does not reach the rim beside it.", "Go back to the rim bench and deepen that pocket until the plate falls onto the lining by itself.", -1}); } } else if (prop) { snprintf(t, sizeof t, "The %s sits on its brace ends, %.1f mm off the rim.", nm[f], worst * 1e3); r.push_back({2, t, "Each brace is still 2.5 mm high where it crosses the lining. It props the plate up, and clamping there bends or cracks it.", "Dry-fit the plate, mark every brace end on the lining, and cut a pocket for each with a 6 mm chisel.", -1}); }
            if (!prop && held(f) < .97 && bad && worst > GAP_OK) { snprintf(t, sizeof t, "There is a gap of %.2f mm under the %s, and %.0f%% of the edge is not holding.", worst * 1e3, nm[f], 100 * (1 - held(f))); r.push_back({2, t, "The rim was low there and no clamp was near enough to pull the plate down. Glue does not fill gaps with strength.", "Sand until the chalk is gone all round, then space the clamps closer.", -1}); }
            if (S.wide.size() == N && seated(f) < .85) { snprintf(t, sizeof t, "The %s meets only %.0f%% of the lining.", nm[f], seated(f) * 100); r.push_back({seated(f) < .6 ? 2 : 1, t, "The lining lies lower than the side in places, or holds badly there, so the plate rests on a thin edge.", "Leave the linings a little proud when you peg them on, and let the dish bring side and lining down together.", -1}); }
            if (bad && late > OPEN_MIN + 1) { snprintf(t, sizeof t, "The last clamp went on after %.0f minutes.", late); r.push_back({2, t, "The glue had already skinned over. It still squeezes out, but it no longer wets the wood on the other side.", "Rehearse dry: put every clamp on once, lay them out in order, and only then open the glue.", -1}); } }
        std::stable_sort(r.begin(), r.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return r;
    }
    Bench::Grade grade(const Voice* v) const {
        std::vector<std::pair<std::string, bool>> c; const bool done = side[0].glued && side[1].glued; c.push_back({"Top and back both glued", done});
        c.push_back({"Chalk gone all round, both edges", chalkLeft(0) < .02 && chalkLeft(1) < .02}); c.push_back({"Top within 0.5 mm of the centreline", side[0].glued && std::fabs(side[0].offset) <= .5e-3});
        c.push_back({"At least 97% of both edges bonded", done && held(0) >= .97 && held(1) >= .97}); c.push_back({"Edges tipped less than 0.5 mm", fit(0).tip < .5e-3 && fit(1).tip < .5e-3}); c.push_back({"Air note between 85 and 110 Hz", v && v->air >= 85 && v->air <= 110});
        int n = 0; while (n < (int)c.size() && c[n].second) ++n; static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}}; const int l = n >= 6 ? 3 : n >= 5 ? 2 : n >= 3 ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
    }

    double apart(double a, double b) const { double d = std::fabs(a - b); return std::min(d, around - d); }
    int nearest(double x, double y) const { int k = 0; double d = 1e9; for (int i = 0; i < N; ++i) { const double q = std::hypot(pt[i].x - x, pt[i].y - y); if (q < d) { d = q; k = i; } } return k; }

    // Beam round the rim, springs only where it touches: solve, drop the springs in tension, repeat
    void bed(const Vec& e, const Vec& F, Vec& z, Vec* load = nullptr, double EI = PLATE_EI) const {
        const double h = around / N; std::vector<char> on(N, 1); Vec K(N * N), b(N);
        for (int it = 0; it < 40; ++it) { std::fill(K.begin(), K.end(), 0.); const double c = EI / (h * h * h); for (int i = 0; i < N; ++i) { static const double w[3] = {1, -2, 1}; for (int p = 0; p < 3; ++p) for (int q = 0; q < 3; ++q) K[((i + p) % N) * N + (i + q) % N] += c * w[p] * w[q]; }
            for (int i = 0; i < N; ++i) { const double k = (on[i] ? SEAT : 1e-3 * EI) * h; K[i * N + i] += k; b[i] = k * e[i] - F[i]; if (!on[i]) b[i] = -F[i]; }
            // Cholesky. Only two bands and the two rows that close the ring are ever filled
            for (int j = 0; j < N; ++j) { const int k0 = j < N - 2 ? std::max(0, j - 2) : 0; double d = K[j * N + j]; for (int k = k0; k < j; ++k) d -= K[j * N + k] * K[j * N + k]; d = std::sqrt(std::max(d, 1e-12)); K[j * N + j] = d; for (int i = j + 1; i < N; ++i) { if (i > j + 2 && i < N - 2) i = N - 2; double v = K[i * N + j]; for (int k = k0; k < j; ++k) v -= K[i * N + k] * K[j * N + k]; K[i * N + j] = v / d; } }
            z = b; for (int i = 0; i < N; ++i) { for (int k = i < N - 2 ? std::max(0, i - 2) : 0; k < i; ++k) z[i] -= K[i * N + k] * z[k]; z[i] /= K[i * N + i]; } for (int i = N - 1; i >= 0; --i) { for (int k = i + 1; k < N; ++k) z[i] -= K[k * N + i] * z[k]; z[i] /= K[i * N + i]; }
            bool same = true; for (int i = 0; i < N; ++i) { const char o = z[i] <= e[i]; if (o != on[i]) { on[i] = o; same = false; } } if (same) break; }
        if (load) { load->assign(N, 0); for (int i = 0; i < N; ++i) if (on[i]) (*load)[i] = std::max(0., (e[i] - z[i]) * SEAT); }
    }
    void plane(const Vec& e, double q[3]) const { double A[3][4] = {}; for (int i = 0; i < N; ++i) { const double v[3] = {1, pt[i].x, pt[i].y + .2475}; for (int a = 0; a < 3; ++a) { for (int b = 0; b < 3; ++b) A[a][b] += v[a] * v[b]; A[a][3] += v[a] * e[i]; } } solve3(A, q); }
private:
    void glueEdge(Plate& p, int f) const { p.rim = 3e6; p.rimRot = 20; if (side[f].glued) { const int n = (int)outline().size() / 2; p.rimAt.resize(n); for (int i = 0; i < n; ++i) p.rimAt[i] = std::max(.002, side[f].bond[i * N / n] * seat(f, i * N / n)); } }
    static void solve3(double A[3][4], double q[3]) { for (int c = 0; c < 3; ++c) { int p = c; for (int r = c + 1; r < 3; ++r) if (std::fabs(A[r][c]) > std::fabs(A[p][c])) p = r; for (int k = 0; k < 4; ++k) std::swap(A[c][k], A[p][k]); for (int r = 0; r < 3; ++r) if (r != c) { const double m = A[r][c] / A[c][c]; for (int k = c; k < 4; ++k) A[r][k] -= m * A[c][k]; } } for (int c = 0; c < 3; ++c) q[c] = A[c][3] / A[c][c]; }
    // Height and two tilts of the dish so that the springy edge carries `newton` centred on (px, py). Newton's method on three balances.
    void settle(const Vec& e, double px, double py, double newton, double q[3], Vec& load) const {
        const double K = SEAT * .02; double top = *std::max_element(e.begin(), e.end()); q[0] = top - 1e-6; q[1] = q[2] = 0; const double Y = .2475;     // the abrasive and the thin edge are far softer than solid lining: ESTIMATE 2% of its stiffness
        for (int it = 0; it < 80; ++it) { double A[3][4] = {}, F = 0, X = 0, Z = 0; for (int i = 0; i < N; ++i) { const double v[3] = {1, pt[i].x, pt[i].y + Y}, g = e[i] - (q[0] + q[1] * v[1] + q[2] * v[2]); if (g <= 0) continue; const double k = K * pt[i].ds; F += k * g; X += k * g * v[1]; Z += k * g * v[2]; for (int a = 0; a < 3; ++a) for (int b = 0; b < 3; ++b) A[a][b] += k * v[a] * v[b]; }
            const double r[3] = {F - newton, X - newton * px, Z - newton * (py + Y)}; if (it > 3 && std::fabs(r[0]) < 1e-4 * newton && std::hypot(r[1], r[2]) < 1e-4 * newton) break; for (int a = 0; a < 3; ++a) { A[a][a] += 1e-3 * K * (a ? .01 : 1) + 1e-9; A[a][3] = r[a]; } double d[3]; solve3(A, d); const double step = std::min(1., 4e-4 / (std::fabs(d[0]) + .2 * std::hypot(d[1], d[2]) + 1e-12)); for (int a = 0; a < 3; ++a) q[a] += step * d[a]; }
        load.assign(N, 0); for (int i = 0; i < N; ++i) load[i] = std::max(0., K * (e[i] - (q[0] + q[1] * pt[i].x + q[2] * (pt[i].y + Y))));
    }
};
}
