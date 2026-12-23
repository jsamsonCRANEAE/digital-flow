// Bending a guitar side on a hot iron. Push too lightly and it springs straight back; too hard, too cold or too dry and it cracks;
// stay too long and it scorches. Fibre model: the strip is cut into stations along its length and cells through its thickness.
// Each cell carries its own temperature, moisture and permanent strain. Engine-independent C++17.
//
// Sourced inputs are in data/bending_physics.json (search extracts). Lines marked ESTIMATE have no published figure behind them:
// nobody was found to have measured springback or scorch time for a 2 mm side on an iron.
#pragma once
#include "Data.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <string>
#include <vector>
namespace kobo {

class Strip {
public:
    static constexpr int NS = 121, NZ = 12;
    static constexpr double AIR = 21, IRON_R = .025;                       // C; bending iron radius at the working end, m
    static constexpr double DIFF = 1.6e-7, COND = .16;                     // heat diffusivity m2/s and conductivity W/mK across the grain, usual values for wood
    static constexpr double H_IRON = 700, H_AIR = 12;                      // ESTIMATE: contact and still-air heat transfer, W/m2K
    static constexpr double TAU_SET = 4;                                   // ESTIMATE: seconds for hot, soft wood to give up its stress
    static constexpr double DRY_SET = 7;                                   // ESTIMATE: percent moisture lost under load for the same effect
    static constexpr double SCORCH_S = 25, SCORCH_K = 12;                  // ESTIMATE: brown after 25 s with the face at 200 C, e times faster per 12 C
    static constexpr double LATENT = 11.3;                                 // C of cooling for each 1% of moisture boiled off
    static constexpr double BOIL = .5, STEAM = .75;                        // ESTIMATE: how briskly it boils, and the share of steam driven inward
    static constexpr double FOOT = .022;                                   // ESTIMATE: half-width of the hot contact patch, m
    static constexpr double ARM = .12;                                     // hands this far either side of the iron, m
    struct Cell { double T = AIR, M = 8.5, ep = 0; };                      // C, percent, permanent strain
    struct Station { std::array<Cell, NZ> c; double k = 0, e0 = 0, damage = 0, peak[2] = {0, 0}, scorchIn = 0, scorchOut = 0; bool cracked = false, still = false; };

    Strip(const Wood& w, double thickness = .0021, double height = .11) : wood(w), t(thickness), b(height) {
        const auto& o = outline(); const size_t n = o.size() / 2 / 2 + 1;  // neck joint round one side to the tail
        Vec2 p; std::vector<double> s{0}; for (size_t i = 0; i < n; ++i) { p.push_back({o[2 * i], o[2 * i + 1]}); if (i) s.push_back(s[i - 1] + std::hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); }
        length = s.back(); ds = length / (NS - 1); size_t j = 0;
        for (int i = 0; i < NS; ++i) { const double u = i * ds; while (j + 2 < n && s[j + 1] < u) ++j; const double q = std::clamp((u - s[j]) / (s[j + 1] - s[j]), 0., 1.); goal.push_back({p[j][0] + q * (p[j + 1][0] - p[j][0]), p[j][1] + q * (p[j + 1][1] - p[j][1])}); }
        std::vector<double> raw(NS, 0); for (int i = 1; i < NS - 1; ++i) { double a = std::atan2(goal[i][1] - goal[i - 1][1], goal[i][0] - goal[i - 1][0]), c = std::atan2(goal[i + 1][1] - goal[i][1], goal[i + 1][0] - goal[i][0]); raw[i] = -std::remainder(c - a, 2 * M_PI) / ds; }
        raw[0] = raw[1]; raw[NS - 1] = raw[NS - 2]; want = raw; for (int i = 1; i < NS - 1; ++i) want[i] = (raw[i - 1] + 2 * raw[i] + raw[i + 1]) / 4;
        for (auto& x : st) for (auto& c : x.c) c.M = 8.5;
    }
    using Vec2 = std::vector<std::array<double, 2>>;
    Wood wood; double t, b, length = 0, ds = 0, clock = 0; bool strap = false; std::array<Station, NS> st; std::vector<double> want; Vec2 goal;   // want: curvature the mould asks for, 1/m, positive on the bouts

    // ---------- what heat and water do to the wood ----------
    static double glass(double M) { return M >= 20 ? 80 : 150 - 3.5 * M; }                                          // lignin softening: 150 C dry, 80 C at 20% (one source)
    static double soft(double T, double M) { const double x = std::clamp((T - glass(M) + 20) / 40, 0., 1.); return x * x * (3 - 2 * x); }
    double E(const Cell& c) const { return wood.EL * (1 - .025 * (std::min(c.M, 24.) - 12)) * std::max(.4, 1 - .0022 * (c.T - 20)); }   // -2.5% per 1% water, -6 to -7% at 50 C
    double yield(const Cell& c) const {                                                                            // crushing strength
        static const double X[] = {20, 60, 100, 140, 220}, Y[] = {1, .89, .88, .97, .38}; double dry = c.T <= 20 ? 1 : .38; for (int i = 0; i < 4; ++i) if (c.T > X[i] && c.T <= X[i + 1]) dry = Y[i] + (Y[i + 1] - Y[i]) * (c.T - X[i]) / (X[i + 1] - X[i]);
        const double wet = std::max(.3, 1 - .0074 * (c.T - 20)), s = std::clamp((c.M - 8) / 12, 0., 1.);            // paulownia free to dry; saturated parica
        return wood.crush * (1 - .031 * (std::min(c.M, 24.) - 12)) * (dry + (wet - dry) * s);
    }
    double breakStrain(const Cell& c) const { const double cold = std::clamp(1.1 * wood.MOR / wood.EL * 1.1, .0075, .0125); return cold * (1 + soft(c.T, c.M)); }  // 0.75-1% cold, about double when hot and moist

    // ---------- the bench ----------
    void soak(double minutes) { clock += minutes * 60; const double g = 1 - std::exp(-minutes / 25); for (auto& s : st) for (int z = 0; z < NZ; ++z) { const double edge = std::min(z, NZ - 1 - z) / (NZ / 2.), f = g * (1 - .5 * edge); s.c[z].M += (28 - s.c[z].M) * f; } }   // ESTIMATE: uptake of a thin strip
    void mist() { for (auto& s : st) for (int z : {0, 1, NZ - 2, NZ - 1}) s.c[z].M = std::min(28., s.c[z].M + 5); }

    // Hold the strip on the iron at `at` metres from the neck end and lean on it with `force` newtons. Positive bends a bout, negative the waist.
    void iron(double dt, double ironC, double at, double force) {
        const double h = .05; for (double left = dt; left > 1e-9; left -= h) { const double d = std::min(h, left); heat(d, ironC, at, force >= 0); for (int i = 0; i < NS; ++i) { const double arm = ARM - std::fabs(i * ds - at); settle(st[i], arm > 0 ? force * arm : 0, d); } clock += d; }
    }
    void rest(double seconds) { const double h = .25; for (double u = 0; u < seconds; u += h) { heat(h, AIR, -9, true); for (auto& s : st) settle(s, 0, h); } clock += seconds; }
    // Clamp into the mould and leave it to cool and dry. Whatever has not set by then springs back.
    void mould(double hours) {
        std::array<double, NS> k0; for (int i = 0; i < NS; ++i) k0[i] = st[i].k;
        for (int q = 1; q <= 40; ++q) { heat(.25, AIR, -9, true); for (int i = 0; i < NS; ++i) hold(st[i], k0[i] + (want[i] - k0[i]) * q / 40, .25); }
        for (int q = 0; q < 1200; ++q) { heat(.25, AIR, -9, true); for (int i = 0; i < NS; ++i) hold(st[i], want[i], .25); }                       // the first five minutes, step by step
        const double end = 8.5, f = std::exp(-hours / 10);                                                                                     // ESTIMATE: 10 h drying constant in a mould
        for (int q = 0; q < 40; ++q) for (int i = 0; i < NS; ++i) { for (auto& c : st[i].c) { const double m = end + (c.M - end) * std::pow(f, 1. / 40), dm = c.M - m; c.M = m; c.T = AIR; flow(st[i], c, dm); } hold(st[i], want[i], 0); }
        clock += hours * 3600; for (auto& s : st) bend(s, 0, 0);
    }

    // ---------- reading it ----------
    Vec2 shape() const { Vec2 p{{0, 0}}; double a = 0; for (int i = 1; i < NS; ++i) { a -= (st[i - 1].k + st[i].k) / 2 * ds; p.push_back({p.back()[0] + ds * std::cos(a), p.back()[1] + ds * std::sin(a)}); } return p; }
    double gap() const {                                                    // worst distance from the mould, m, laid in as well as it will go
        const auto p = shape(); double ax = 0, ay = 0, bx = 0, by = 0; for (int i = 0; i < NS; ++i) { ax += p[i][0] / NS; ay += p[i][1] / NS; bx += goal[i][0] / NS; by += goal[i][1] / NS; }
        double c = 0, s = 0; for (int i = 0; i < NS; ++i) { const double x = p[i][0] - ax, y = p[i][1] - ay, X = goal[i][0] - bx, Y = goal[i][1] - by; c += x * X + y * Y; s += x * Y - y * X; } const double a = std::atan2(s, c); double g = 0;
        for (int i = 0; i < NS; ++i) { const double x = p[i][0] - ax, y = p[i][1] - ay; g = std::max(g, std::hypot(x * std::cos(a) - y * std::sin(a) + bx - goal[i][0], x * std::sin(a) + y * std::cos(a) + by - goal[i][1])); } return g;
    }
    double fitForce() const {                                               // newtons at the fingers to press it into the mould: curvature error averaged over 5 cm
        double f = 0; for (int i = 4; i < NS - 4; ++i) { double d = 0; for (int j = i - 4; j <= i + 4; ++j) d += (st[j].k - want[j]) / 9; f = std::max(f, E(st[i].c[NZ / 2]) * b * t * t * t / 12 * std::fabs(d) / ARM); } return f; }
    bool cracked() const { for (auto& s : st) if (s.cracked) return true; return false; }
    double scorch() const { double m = 0; for (auto& s : st) m = std::max({m, s.scorchIn, s.scorchOut}); return m; }
    double strain(int i) const { return std::fabs(st[i].k) * t / 2; }
    double moisture(int i) const { double m = 0; for (auto& c : st[i].c) m += c.M / NZ; return m; }
    double temperature(int i) const { double m = 0; for (auto& c : st[i].c) m += c.T / NZ; return m; }
    double softness(int i) const { double m = 0; for (auto& c : st[i].c) m += soft(c.T, c.M) / NZ; return m; }
    double force(int i, double k) const { return std::fabs(moment(st[i], k)) / ARM; }                             // newtons at the hands to reach curvature k right now
    std::string mentor(int i, double pull) const {
        const Station& s = st[i]; if (s.cracked) return (softness(i) < .4 ? "Cracked cold. The fibres on the outside of the bend stretch about 1% before they part. Hot, damp wood gives about twice that. Let it heat until it yields on its own." : "Cracked hot. It was soft, but you asked for too tight a curve in one push. Rock it over the iron and work along the strip.");
        if (std::max(s.scorchIn, s.scorchOut) > 1) return "Scorched. The iron was too hot, or the wood stood still. Keep it moving.";
        if (moisture(i) < 6 && temperature(i) > 90) return "It has dried out. Dry wood needs about 150 C before it softens. Mist it and go again.";
        if (softness(i) < .3) return pull > 0 && strain(i) > .004 ? "It is bending like a spring. Let go now and it will go straight again. Wait for the heat." : "Still stiff. Rest it on the iron and feel for the moment it gives.";
        return pull < force(i, want[i]) * .5 ? "It is soft now. Lean in slowly and let it follow." : "That is it. Hold the curve while it cools.";
    }

private:
    void heat(double dt, double Ti, double at, bool insideOnIron) {
        const double dx = t / NZ, a = DIFF * dt / (dx * dx); const int sub = std::max(1, (int)std::ceil(a / .4)); const double q = a / sub, rc = COND / DIFF * dx, hd = dt / sub / rc;
        for (int i = 0; i < NS; ++i) { auto& s = st[i]; const double reach = std::fabs(i * ds - at) / FOOT, touch = at < -1 ? 0 : std::exp(-reach * reach);
            bool idle = touch < .01; if (idle) { double m = 0; for (auto& c : s.c) m = std::max(m, std::fabs(c.T - AIR)); if (m < .05) continue; } else s.still = false;
            for (int r = 0; r < sub; ++r) { double T[NZ]; for (int z = 0; z < NZ; ++z) T[z] = s.c[z].T;
                for (int z = 0; z < NZ; ++z) { double f = 0; if (z) f += T[z - 1] - T[z]; if (z < NZ - 1) f += T[z + 1] - T[z]; s.c[z].T += q * f; }
                const int in = insideOnIron ? 0 : NZ - 1, out = NZ - 1 - in; s.c[in].T += hd * ((H_IRON * (Ti - T[in])) * touch + H_AIR * (AIR - T[in]) * (1 - touch)) / (1 + hd * H_IRON * touch); s.c[out].T += hd * H_AIR * (AIR - T[out]); }
            // Water boils off the hot side. Most of the steam is driven on into cooler wood, where it condenses and carries the heat in; the rest escapes.
            const int step = insideOnIron ? 1 : -1;
            for (int z = insideOnIron ? 0 : NZ - 1; z >= 0 && z < NZ; z += step) { auto& c = s.c[z]; if (c.T <= 100 || c.M <= .5) continue;
                const double e = std::min(c.M - .5, BOIL * (c.T - 100) / LATENT * std::min(1., dt / .05)); c.M -= e; c.T -= LATENT * e; flow(s, c, e * (1 - STEAM));
                int cool = z + step; while (cool >= 0 && cool < NZ && s.c[cool].T >= 100) cool += step;
                if (cool >= 0 && cool < NZ) { s.c[cool].M = std::min(28., s.c[cool].M + STEAM * e); s.c[cool].T += LATENT * STEAM * e; } }
            s.scorchIn += dt / SCORCH_S * std::exp((s.c[0].T - 200) / SCORCH_K); s.scorchOut += dt / SCORCH_S * std::exp((s.c[NZ - 1].T - 200) / SCORCH_K);
        }
    }
    double z(int i) const { return ((i + .5) / NZ - .5) * t; }              // cell 0 is the inside of a bout
    static constexpr double HARD = .02;
    double stress(const Cell& c, double e, double* tangent = nullptr) const { const double m = E(c), y = yield(c), s = m * (e - c.ep); if (s < -y) { if (tangent) *tangent = m * HARD; return -y + HARD * (s + y); } if (tangent) *tangent = m; return s; }
    // Strain in the middle that balances push against pull through the thickness at curvature k, and the moment that goes with it
    double moment(const Station& s, double k, double* mid = nullptr, double* dMdk = nullptr) const {
        double e = s.e0, N = 0, M = 0, A = 0, B = 0, D = 0; const double dz = t / NZ;
        for (int it = 0; it < 25; ++it) { N = M = A = B = D = 0;
            for (int i = 0; i < NZ; ++i) { double g; const double f = stress(s.c[i], e + k * z(i), &g); N += f * dz; M += f * z(i) * dz; A += g * dz; B += g * z(i) * dz; D += g * z(i) * z(i) * dz; }
            if (strap) { const double zs = k >= 0 ? t / 2 : -t / 2, es = e + k * zs; if (es > 0) { const double g = 200e9 * .00015; N += g * es; M += g * es * zs; A += g; B += g * zs; D += g * zs * zs; } }
            if (std::fabs(N) < 5) break; e -= N / A; }
        if (mid) *mid = e; if (dMdk) *dMdk = (D - B * B / A) * b; return M * b;
    }
    void settle(Station& s, double target, double dt) { if (target != 0) s.still = false; if (s.still) return; bend(s, target, dt); if (target == 0) { double m = 0; for (auto& c : s.c) m = std::max(m, soft(c.T, c.M)); s.still = m == 0; } }   // skip wood that is cold and let go
    void bend(Station& s, double target, double dt) {
        if (s.cracked) target = 0;
        double k = s.k, e = s.e0, g; for (int it = 0; it < 30; ++it) { const double r = moment(s, k, &e, &g) - target; if (std::fabs(r) < 1e-4) break; k -= std::clamp(r / g, -4., 4.); }
        const double lim = 1 / IRON_R; if (std::fabs(k) > lim) k = std::copysign(lim, k);                       // the iron itself stops it going tighter
        hold(s, k, dt);
    }
    void hold(Station& s, double k, double dt) {
        double e; moment(s, k, &e);                                         // only stretching further than ever before does damage
        for (int f = 0; f < 2; ++f) { const int z0 = f ? NZ - 1 : 0; const double now = e + k * z(z0); if (now > s.peak[f]) { s.damage = std::max(s.damage, 0.) + (now - s.peak[f]) / breakStrain(s.c[z0]); s.peak[f] = now; if (s.damage > 1) s.cracked = true; } }
        s.k = k; s.e0 = e;
        for (int i = 0; i < NZ; ++i) { auto& c = s.c[i]; const double x = e + k * z(i), m = E(c), y = yield(c), el = x - c.ep; if (m * el < -y) c.ep = x + (y - HARD * (m * el + y)) / m; if (dt > 0) c.ep += (x - c.ep) * (1 - std::exp(-dt * soft(c.T, c.M) / TAU_SET)); }
    }
    void flow(Station& s, Cell& c, double lost) { if (lost <= 0) return; const int i = int(&c - &s.c[0]); c.ep += (s.e0 + s.k * z(i) - c.ep) * (1 - std::exp(-lost / DRY_SET)); }   // wood that dries under load keeps the shape
};
}
