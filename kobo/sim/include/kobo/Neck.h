// The neck: heel angle, fret slots, carving, hammering, levelling. Then six strings pull on it and every fret either rings true, plays sour or buzzes.
// Engine-independent C++17, metres and newtons. x runs from the nut along the strings. Constants marked ESTIMATE are ours, not published.
#pragma once
#include "Shop.h"
namespace kobo {
class Neck {
    friend class Setup;
public:
    static constexpr int FR = 20, NS = 48, NA = 25, ST = 6, LANES = 3;
    static constexpr double NUT_W = .0445, W14 = .056, FB_T = .0064, CROWN = .00115, JOINT = .35780, SPAN = .29;     // SPAN: nut to where the heel begins to swell
    static constexpr double ROD_W = .0056, ROD_DEEP = .01015;                             // underside of the truss rod below the neck face
    static constexpr double TO_SADDLE = .2874, HEEL_H = .080, CHEEKS = .042;                                        // joint to scale line; heel length; distance between the two cheeks
    static constexpr double NEED = .00145;                                 // bridge 9.0 - fretboard 6.4 - fret 1.15 mm
    static constexpr double PARE = 5e-5;                                    // one careful pass of the chisel. ESTIMATE
    static constexpr double TANG = .0018, BOARD_R = .406;                   // depth the fret tang needs, and the radius the board is rounded to after it is slotted
    static constexpr double ROD_NM = 9;                                    // ESTIMATE: bending moment of the truss rod per full turn, N m. A quarter turn moves the bow 0.06 mm; guides say a few thousandths of an inch
    static constexpr double E_NECK = 11.066e9, E_BOARD = 18.579e9;         // Honduran mahogany and ebony, data/woods.json with the 10% shear correction

    static double fretAt(int n) { return SCALE * (1 - std::pow(2., -n / 12.)); }
    static double width(double x) { return NUT_W + (W14 - NUT_W) * x / fretAt(14); }
    // The board is slotted flat and rounded afterwards, which takes this much off its edges. The slot must be deeper by the same amount.
    static double slotGoal(int n) { const double h = width(fretAt(n)) / 2; return TANG + BOARD_R - std::sqrt(BOARD_R * BOARD_R - h * h); }
    static double depthGoal(double x) { const double t = std::clamp((x - fretAt(1)) / (fretAt(10) - fretAt(1)), 0., 1.4); return .0146 + .0024 * t; }                      // with the fretboard: 21.0 mm at fret 1, 23.4 mm at fret 10
    static double angle(int a) { return (double(a) / (NA - 1) - .5) * PI; }
    static double station(int s) { return SPAN * s / (NS - 1); }
    static double goal(double x, double a) { const double c = 1.9; return std::pow(std::pow(std::fabs(std::sin(a)) / (width(x) / 2), c) + std::pow(std::max(1e-9, std::cos(a)) / depthGoal(x), c), -1 / c); }

    // ---------- state ----------
    double slot[FR + 1], deep[FR + 1];                                     // where each slot really is (-1: not cut), and how deep
    double heel[4] = {0, 0, 0, 0}, gap0, side0;                            // wood pared off: top edge left, top edge right, cap left, cap right
    Vec r;                                                                 // NS x NA, neck face centre to the surface
    double board[FR + 1], proud[FR + 1][5], sprung[FR + 1], filed[FR + 1][LANES]; int hits[FR + 1]; bool inked[FR + 1][LANES], crowned = true, trued = false, broke = false;
    double rod = 0, shopMin = 0; unsigned seed; std::mt19937 rng; std::string failure;

    explicit Neck(unsigned sd = 1) : r(NS * NA), seed(sd), rng(sd * 131 + 17) {
        std::uniform_real_distribution<double> u(-1, 1); std::normal_distribution<double> n(0, 1);
        gap0 = (-.4 + .5 * u(rng)) * 1e-3; side0 = (u(rng) < 0 ? -1 : 1) * (1.6 + .6 * u(rng)) * 1e-3;                                          // a sawn heel, close but not right
        const double p = u(rng) * PI; for (int i = 0; i <= FR; ++i) { slot[i] = i ? -1 : 0; deep[i] = sprung[i] = 0; hits[i] = 0; board[i] = (.07 * std::sin(i * .7 + p) + .03 * n(rng)) * 1e-3; for (double& v : proud[i]) v = -1; for (int l = 0; l < LANES; ++l) { filed[i][l] = 0; inked[i][l] = false; } }
        for (int s = 0; s < NS; ++s) for (int a = 0; a < NA; ++a) { const double w = width(station(s)) / 2 + .0012, sn = std::fabs(std::sin(angle(a))), cs = std::max(1e-9, std::cos(angle(a))); r[s * NA + a] = std::min(sn > 1e-9 ? w / sn : 9., .023 / cs); }
    }

    // ---------- what your own blank brings, from the neck blank bench ----------
    double rodDeep = ROD_DEEP, rodW = ROD_W, rodLoose = 0;                 // underside and width of the rod's channel as you cut it, and the play left beside the rod
    // Anything that is not a number, or is out of all reason, means the shop's own: the draw this neck was born with, and the drawing's groove. So it can be called again and again
    // What the body adds, mm: how much lower its flatter dome lies at the saddle, how far the binding there stands proud, and how far the foot of the neck block stands out over its 80 mm. The first two tip the neck back, so the line rises at the saddle. The last tips it forward
    static double bodyAdds(double crown, double proud, double foot) { auto ok = [](double v) { return std::isfinite(v) && std::fabs(v) < 8 ? v : 0; }; return (ok(crown) + ok(proud) - ok(foot) * TO_SADDLE / .080) / 1e3; }
    void given(double gap, double side, double deep, double wide, double loose, double plus = 0) {
        auto ok = [](double v, double a, double b) { return std::isfinite(v) && v >= a && v <= b; }; const Neck shop(seed);
        gap0 = (ok(gap, -.03, .03) ? gap : shop.gap0) + (ok(plus, -.03, .03) ? plus : 0); side0 = ok(side, -.03, .03) ? side : shop.side0; rodDeep = ok(deep, .004, .016) ? deep : ROD_DEEP; rodW = ok(wide, .004, .012) ? wide : ROD_W; rodLoose = ok(loose, 0, .003) ? loose : 0;
    }

    // ---------- heel ----------
    void pare(int corner, int passes = 1, double bite = 1) { heel[corner] += PARE * passes * bite; shopMin += .5 * passes; }
    // Straightedge on the bare neck face: gap down to the top at the saddle line, and how far it lands from the centreline
    double saddleGap() const { return gap0 + ((heel[2] + heel[3]) - (heel[0] + heel[1])) / 2 * TO_SADDLE / HEEL_H; }
    double sideways() const { return side0 + ((heel[0] + heel[2]) - (heel[1] + heel[3])) / 2 * TO_SADDLE / CHEEKS; }
    double setback() const { return (heel[0] + heel[1] + heel[2] + heel[3]) / 4; }

    // ---------- slots ----------
    int nextSlot() const { for (int i = 1; i <= FR; ++i) if (slot[i] < 0) return i; return 0; }
    // One pull of the saw. The first pull fixes the place; the set of the teeth lets it wander a little.
    void saw(int n, double x, double pull) { if (n < 1 || n > FR) return; if (slot[n] < 0) { std::normal_distribution<double> g(0, 3e-5); slot[n] = x + g(rng); } deep[n] += pull * .006; shopMin += .06; }       // ESTIMATE: 0.03 mm wander, 0.6 mm deep per 100 mm of pull
    // Someone with a steel rule and a knife finishes the rest. chain: each slot is measured from the one before it.
    void sawRest(bool chain) { std::normal_distribution<double> g(0, 5e-5); for (int i = 1; i <= FR; ++i) if (slot[i] < 0) { slot[i] = chain ? slot[i - 1] + (fretAt(i) - fretAt(i - 1)) + g(rng) + 3e-5 : fretAt(i) + g(rng); deep[i] = slotGoal(i) + 1e-4; shopMin += 3.3; } else if (deep[i] < slotGoal(i)) { deep[i] = slotGoal(i) + 1e-4; shopMin += 1; } }   // ESTIMATE: 0.05 mm reading error, and a knife line always lands a hair past the mark
    double slotError(int n) const { return slot[n] < 0 ? 0 : slot[n] - fretAt(n); }

    // ---------- carving: a flat iron can only take the wood that stands proud of its own edge ----------
    double support(int s, double th) const { double h = 0; for (int a = 0; a < NA; ++a) h = std::max(h, r[s * NA + a] * std::cos(angle(a) - th)); return h; }
    static double goalSupport(double x, double th) { double h = 0; for (int a = 0; a <= 90; ++a) { const double q = (a / 90. - .5) * PI; h = std::max(h, goal(x, q) * std::cos(q - th)); } return h; }
    bool carve(double th, double x0, double x1, double cut) {
        if (broke) return false; if (x0 > x1) std::swap(x0, x1); Vec h(NS); for (int s = 0; s < NS; ++s) h[s] = support(s, th); shopMin += .12; auto ease = [&](double x) { return std::min({1., .3 + (x - x0) / .02, .3 + (x1 - x) / .02}); };              // the iron enters and leaves the cut gently
        for (int s = 0; s < NS; ++s) { const double x = station(s); if (x < x0 || x > x1) continue; const double edge = ease(x); double high = 0; for (int q = 0; q < NS; ++q) if (station(q) >= x0 && station(q) <= x1 && std::fabs(station(q) - x) < .02 && ease(station(q)) >= edge) high = std::max(high, h[q]);
            const double lim = std::min(h[s], high - cut * edge); for (int a = 0; a < NA; ++a) { const double c = std::cos(angle(a) - th); if (c > .05) r[s * NA + a] = std::min(r[s * NA + a], lim / c); } }
        for (int s = 0; s < NS; ++s) if (r[s * NA + NA / 2] < rodDeep + .0006) { broke = true; failure = "The iron broke into the truss rod channel."; return false; } return true;
    }
    void rough(double leave = .0011) { for (double t : {0., -.62, .62, -1.1, 1.1, -.31, .31, -.86, .86}) for (int s = 0; s < NS; ++s) { const double lim = goalSupport(station(s), t) + leave; for (int a = 0; a < NA; ++a) { const double c = std::cos(angle(a) - t); if (c > .05) r[s * NA + a] = std::min(r[s * NA + a], lim / c); } } shopMin += 45; }
    double thick(double x) const { const int s = std::clamp(int(x / SPAN * (NS - 1) + .5), 0, NS - 1); return r[s * NA + NA / 2] + FB_T; }
    // Largest amount of wood still to come off, and the deepest place gone past the goal, metres
    std::array<double, 2> shapeError() const { double hi = 0, lo = 0; for (int s = 1; s < NS - 1; ++s) for (int a = 2; a < NA - 2; ++a) { const double e = r[s * NA + a] - goal(station(s), angle(a)); hi = std::max(hi, e); lo = std::min(lo, e); } return {hi, -lo}; }

    // ---------- frets ----------
    void trueBoard() { if (trued) return; std::normal_distribution<double> g(0, 1.2e-5); for (int i = 0; i <= FR; ++i) board[i] = g(rng); trued = true; shopMin += 35; }
    bool started(int n) const { return proud[n][0] >= 0; }
    void start(int n) { if (!started(n)) { for (double& v : proud[n]) v = .0016; shopMin += .25; } }
    // A dead blow at u (-1 bass edge, 1 treble edge). Ends first pins the wire; middle first makes the ends kick up, and they never sit fully.
    double tap(int n, double u, double hard = 1) {
        if (n < 1 || n > FR || slot[n] < 0) return 0; start(n); ++hits[n]; shopMin += .03; double before = 0, after = 0; const bool ends = proud[n][0] < 8e-4 && proud[n][4] < 8e-4; const double mid = std::exp(-u * u / .12);
        for (int j = 0; j < 5; ++j) { before += proud[n][j]; const double d = u - (j - 2) / 2.; proud[n][j] = std::max(0., proud[n][j] - .00075 * hard * std::exp(-d * d / .16)); }
        if (!ends && mid > .3) { for (int j : {0, 4}) proud[n][j] = std::min(.002, proud[n][j] + 1.6e-4 * mid * hard); sprung[n] = std::min(1.2e-4, sprung[n] + 5e-5 * mid * hard); }
        for (double v : proud[n]) after += v; return before - after;
    }
    void tapRest() { trueBoard(); for (int i = 1; i <= FR; ++i) if (slot[i] >= 0) { start(i); for (double& v : proud[i]) v = 0; shopMin += 1.5; } }
    bool seated(int n) const { if (!started(n)) return false; for (double v : proud[n]) if (v > 2e-5) return false; return true; }
    bool allIn() const { for (int i = 1; i <= FR; ++i) if (!started(i)) return false; return true; }
    // Height of a crown above its true line, before strings. lane 0 bass, 1 middle, 2 treble
    double crown(int n, int l) const { const double p = started(n) ? (l == 1 ? proud[n][2] : proud[n][l ? 4 : 0] + sprung[n]) : 0; return board[n] + p - filed[n][l]; }
    double left(int n) const { double m = 0; for (double v : filed[n]) m = std::max(m, v); return CROWN - m; }

    void ink() { for (auto& f : inked) for (bool& v : f) v = true; }
    // A long flat beam: it rests on the two frets that hold it up and wears down only what touches
    double level(int lane, double push, double at = .2) {
        double cutMost = 0; if (!allIn()) return 0; shopMin += .1; crowned = false;
        for (int l = 0; l < LANES; ++l) { const double w = l == lane ? 1 : std::abs(l - lane) == 1 ? .35 : 0; if (w == 0) continue; double m = 0, b = 0; rest(l, at, m, b); for (int i = 1; i <= FR; ++i) { const double lim = m * fretAt(i) + b - push * w, z = crown(i, l); if (z > lim) { filed[i][l] += z - lim; cutMost = std::max(cutMost, z - lim); } if (z > lim - 2e-6) inked[i][l] = false; } }
        return cutMost;
    }
    int inkLeft() const { int n = 0; for (int i = 1; i <= FR; ++i) for (bool v : inked[i]) n += v; return n; }
    void crownThem() { crowned = true; shopMin += 40; for (int i = 1; i <= FR; ++i) for (double& v : filed[i]) v += 4e-6; }
    // Fret rocker over frets n, n+1, n+2: how far the middle one stands above the other two
    double rock(int n, int l) const { const double x0 = fretAt(n), x1 = fretAt(n + 1), x2 = fretAt(n + 2), t = (x1 - x0) / (x2 - x0); return crown(n + 1, l) - (crown(n, l) * (1 - t) + crown(n + 2, l) * t); }
    double worstRock(int* where = nullptr) const { double m = 0; for (int n = 1; n <= FR - 2; ++n) for (int l = 0; l < LANES; ++l) if (rock(n, l) > m) { m = rock(n, l); if (where) *where = n + 1; } return m; }

    // ---------- strings ----------
    struct String { double f, pull, EA, action, end; };                   // open pitch, tension, stretch stiffness, target height at fret 12, length lost to stiffness at each end
    // .012 and .016 are plain steel, so mu and tension follow from the gauge. The other four share the rest of the 714 N published for the set; their core wires are ESTIMATES.
    // The maker's chart for a .012 to .053 phosphor bronze set at 25.5 inches: 24.95, 28.93, 29.93, 30.06, 23.31 and 23.36 lb from the sixth to the first, 714 N in all
    static const std::array<String, ST>& strings() { static const std::array<String, ST> s = [] { std::array<String, ST> q; static const double share[4] = {24.95, 28.93, 29.93, 30.06}; const double f[6] = {82.41, 110, 146.83, 196, 246.94, 329.63}, core[6] = {.46, .41, .36, .33, .4064, .3048}; double sum = 0; for (int i = 5; i >= 0; --i) { const double A = PI / 4 * core[i] * core[i] * 1e-6; q[i].f = f[i]; q[i].EA = 200e9 * A; q[i].pull = i > 3 ? 7850 * A * std::pow(2 * SCALE * f[i], 2) : (714 - sum) * share[i] / 113.87; if (i > 3) sum += q[i].pull; q[i].action = .0024 - .0007 * i / 5; }
        // A stiff string cannot bend sharply where it is held, so each end takes sqrt(EI / T) out of the speaking length (stiff string, clamped ends). Real ends lie between clamped and hinged: ESTIMATE
        for (int i = 0; i < ST; ++i) q[i].end = std::sqrt(200e9 * PI / 64 * std::pow(core[i] * 1e-3, 4) / q[i].pull); return q; }(); return s; }

    // Bending stiffness of the neck at x: carved wood, less the rod channel, under a glued ebony board. Returns EI and the neutral axis (above the neck face)
    std::array<double, 2> stiffness(double x) const {
        const int s = std::clamp(int(x / SPAN * (NS - 1) + .5), 0, NS - 1); double EA = 0, ES = 0, EI = 0; auto add = [&](double E, double w, double z0, double z1) { EA += E * w * (z1 - z0); ES += E * w * (z1 * z1 - z0 * z0) / 2; EI += E * w * (z1 * z1 * z1 - z0 * z0 * z0) / 3; };
        const double hw = width(x) / 2; for (int k = 0; k < 40; ++k) { const double z = -.024 * (k + .5) / 40; double half = 0; for (int a = NA / 2; a < NA - 1; ++a) { const double xa = r[s * NA + a] * std::sin(angle(a)), za = -r[s * NA + a] * std::cos(angle(a)), xb = r[s * NA + a + 1] * std::sin(angle(a + 1)), zb = -r[s * NA + a + 1] * std::cos(angle(a + 1)); if (za <= z && zb >= z) half = std::max(half, xa + (xb - xa) * (z - za) / std::max(1e-9, zb - za)); } half = std::min(half, hw); if (half > 0) add(E_NECK, 2 * half, z - .0003, z + .0003); }
        add(-E_NECK, rodW, -rodDeep, -.00065); add(E_BOARD, 2 * hw, 0, FB_T); const double c = ES / EA; return {EI - EA * c * c, c};
    }
    struct Set { Vec z; double relief = 0; std::array<double, ST> nut{}, saddle{}, action{}, comp{}, stand{}; double low = 0; };   // low: the bare nut end, curled up by the strings. z: crown heights by fret and lane, body frame; stand: bone showing above the bridge
    // The neck as a beam held at the body, under a total string pull T and a turned rod: strings curl it up, the rod curls it back.
    Set bow(double T, double turns) const {
        Set o; const int n = 60; const double h = JOINT / n; Vec k(n), curve(FR + 1, 0);
        for (int i = 0; i < n; ++i) { const auto e = stiffness((i + .5) * h); k[i] = (T * (FB_T + CROWN + .0012 - e[1]) - turns * ROD_NM) / e[0]; }                  // strings run about 1.2 mm over the frets along the neck
        auto up = [&](double x) { double z = 0; for (int i = 0; i < n; ++i) { const double t = (i + .5) * h; if (t > x) z += (t - x) * k[i] * h; } return z; };
        for (int i = 0; i <= FR; ++i) curve[i] = fretAt(i) < JOINT ? up(fretAt(i)) : 0; o.z.resize((FR + 1) * LANES); for (int i = 0; i <= FR; ++i) for (int l = 0; l < LANES; ++l) o.z[i * LANES + l] = curve[i] + (i ? crown(i, l) : 0);
        const double t7 = (fretAt(7) - fretAt(1)) / (fretAt(14) - fretAt(1)); o.relief = curve[1] * (1 - t7) + curve[14] * t7 - curve[7]; o.low = curve[0];
        return o;
    }
    // How much closer the two ends of a string come, metres: per newton of total pull, and per turn of the rod (which moves them apart again)
    std::array<double, 2> yields() const { const int n = 60; const double h = JOINT / n; double a = 0, b = 0; for (int i = 0; i < n; ++i) { const auto e = stiffness((i + .5) * h); const double arm = FB_T + CROWN + .0012 - e[1]; a += arm * arm / e[0] * h; b += ROD_NM * arm / e[0] * h; } return {a, b}; }
    // String it up, with the nut, the saddle and its crown all made to suit.
    Set stringUp() const {
        double T = 0; for (auto& q : strings()) T += q.pull; Set o = bow(T, rod);
        const double over = saddleGap() - NEED;                             // fret plane over the bridge top at the saddle
        for (int i = 0; i < ST; ++i) { const auto& s = strings()[i]; const double x12 = slotOr(12), z12 = at(o, 12, i);
            const double part = slotOr(1) / x12, clear = (.5 - .05 * i) * 1e-3; o.nut[i] = (at(o, 1, i) + clear - (z12 + s.action) * part) / (1 - part);      // the nut slot is filed until the open string clears fret 1 by 0.50 mm on the sixth to 0.25 on the first (docs/PROCESS.md)
            double hs = o.nut[i] + (z12 + s.action - o.nut[i]) * SCALE / x12; o.stand[i] = std::clamp(hs + over, .0025, .0055); hs = o.stand[i] - over; o.saddle[i] = hs; o.action[i] = o.nut[i] + (hs - o.nut[i]) * x12 / SCALE - z12;
            // The saddle slot in the drawing: 3.2 mm wide, its front edge 3.6 mm behind the scale line at the sixth string and 1.2 mm at the first. The crown can sit anywhere on it but the outer 0.4 mm
            const double front = (3.6 - .48 * i) * 1e-3; double a = front + .0004, b = front + .0028; for (int q = 0; q < 40; ++q) { o.comp[i] = (a + b) / 2; (cents(o, i, 12) > 0 ? a : b) = o.comp[i]; } }     // the saddle crown is filed until fret 12 is true, as far as the bone allows
        return o;
    }
    // How sharp a fretted note is. Speaking length from where the fret really is, plus the extra pull from pressing the string down
    double cents(const Set& o, int i, int n) const {
        if (n == 0) return 0; const auto& s = strings()[i]; const double L = SCALE + o.comp[i], x = slotOr(n) + (crowned ? 0 : flat(n)), z = at(o, n, i), hs = o.saddle[i]; const double open = std::hypot(L, hs - o.nut[i]), path = std::hypot(x, o.nut[i] - z) + std::hypot(L - x, hs - z), pull = 1 + s.EA * std::max(0., path - open) / open / s.pull;
        return 1200 * std::log2(L / (L - x) * std::sqrt(pull) * (1 + 2 * s.end / (L - x)) / (1 + 2 * s.end / L)) - 100 * n;
    }
    // Smallest room between the swinging string and any fret further up, metres. Below zero it buzzes. where: the fret it hits
    double room(const Set& o, int i, int n, int* where = nullptr) const {
        const double L = SCALE + o.comp[i], x = n ? slotOr(n) : 0, z = n ? at(o, n, i) : o.nut[i], hs = o.saddle[i], swing = (.9e-3 - .06e-3 * i) * (L - x) / L; double m = 1; for (int q = n + 1; q <= FR; ++q) { const double t = (slotOr(q) - x) / (L - x), c = z + (hs - z) * t - at(o, q, i) - swing * std::sin(PI * t); if (c < m) { m = c; if (where) *where = q; } } return m;      // ESTIMATE: a firm pluck swings the sixth string 0.9 mm and the first 0.6 mm
    }

    // ---------- mentor and grade ----------
    std::vector<Advice> mentor() const {
        std::vector<Advice> v; char t[320]; if (broke) v.push_back({2, failure, (snprintf(t, sizeof t, "Only about %.0f mm of wood covers the rod at the first fret, and less over its corners. Once it is open the neck has no strength there.", (.0146 - rodDeep) * 1e3), std::string(t)), "Undo the last strokes. Caliper at frets 1 and 10 every few passes, and stop at 21.0 and 23.4 mm.", -1});
        int far = 0; for (int i = 1; i <= FR; ++i) if (std::fabs(slotError(i)) > std::fabs(slotError(far))) far = i;
        if (far && std::fabs(slotError(far)) > 2e-4) { const double e = slotError(far), c = 1200 * std::log2((SCALE - fretAt(far)) / (SCALE - slot[far])); double jump = 0; for (int i = 1; i <= far; ++i) jump = std::max(jump, std::fabs(slotError(i) - slotError(i - 1))); snprintf(t, sizeof t, "Slot %d is %.2f mm %s.", far, std::fabs(e) * 1e3, e > 0 ? "too near the bridge" : "too near the nut"); const std::string a = t; snprintf(t, sizeof t, "That fret will play %.0f cents %s on every string.%s", std::fabs(c), c > 0 ? "sharp" : "flat", far > 9 && jump < .5 * std::fabs(e) ? " The error grows from slot to slot: small errors add up when each slot is measured from the last." : ""); v.push_back({std::fabs(e) > 5e-4 ? 2 : 1, a, t, "Measure every slot from the nut. A bad slot can be filled with ebony dust and glue and cut again.", -1}); }
        for (int i = 1; i <= FR; ++i) if (deep[i] > slotGoal(i) + .0013) { snprintf(t, sizeof t, "Slot %d is %.1f mm deep.", i, deep[i] * 1e3); v.push_back({1, t, "The tang needs 1.8 mm, plus the 0.6 to 1.1 mm that rounding the board takes off its edges. Any deeper and each slot is a small hinge in the board.", "Put a strip of tape on the blade: 2.4 mm at the nut, 2.9 mm at fret 20.", -1}); break; }
        const auto e = shapeError(); if (!broke && e[1] > .0008) { snprintf(t, sizeof t, "The neck is %.1f mm thinner than planned in one place.", e[1] * 1e3); v.push_back({1, t, "Stiffness falls with the cube of depth, so a thin neck bows more under the same strings.", "Work the high facets, not the one you just cut.", -1}); }
        if (setback() > 1.2e-3) { snprintf(t, sizeof t, "You have taken %.1f mm off the whole heel.", setback() * 1e3); v.push_back({1, t, "The neck now sits nearer the bridge, so the bridge must move too and it leaves its plate inside.", "Take wood from one end or one side at a time, and fit it after every few strokes.", -1}); }
        if (allIn() && rodLoose > 3e-4) { snprintf(t, sizeof t, "The rod has %.1f mm of play in its groove.", rodLoose * 1e3); v.push_back({1, t, "It can buzz against the wood when the low strings are played.", "On the next blank, cut the groove to fit your own rod, and lay a line of silicone in it before the board goes on.", -1}); }
        int sp = 0; for (int i = 1; i <= FR; ++i) sp += sprung[i] > 4e-5; if (sp) { snprintf(t, sizeof t, "%d fret%s lifted ends.", sp, sp > 1 ? "s have" : " has"); v.push_back({1, t, "You struck the middle first. The wire bows, the ends kick up, and the barbs lose their grip.", "Bend the wire a little tighter than the board first, to about 350 mm radius. Then pin both ends with a light tap and work inward.", -1}); }
        if (allIn()) { int w = 0; const double k = worstRock(&w); if (k > 4e-5) { snprintf(t, sizeof t, "Fret %d rocks: it stands %.2f mm above its neighbours.", w, k * 1e3); v.push_back({1, t, "A string pressed just behind it will rattle on top of it.", trued ? "Tap it again. If it is already down, ink the frets and run the levelling beam." : "The board was never trued, so the frets follow its bumps. Ink the frets and level them.", -1}); }
            for (int i = 1; i <= FR; ++i) if (left(i) < .00075) { snprintf(t, sizeof t, "Fret %d has only %.2f mm of crown left.", i, left(i) * 1e3); v.push_back({left(i) < .0006 ? 2 : 1, t, "It still plays, but little is left for the next levelling, and a low fret is harder to press cleanly.", "Stop as soon as the ink is gone from every fret.", -1}); break; }
            if (rod > 0) { const double r = stringUp().relief; if (rod > 1) { snprintf(t, sizeof t, "The truss rod is %.2f turns from neutral.", rod); v.push_back({2, t, "Past one full turn a real builder stops and asks. The rod is hiding some other fault, and forcing it can strip the thread or break it.", r < 1e-4 ? "Loosen it an eighth of a turn at a time until the gap at fret 7 is 0.10 to 0.25 mm." : "Back it off, and look for the cause: a neck carved too thin, or frets that are not level.", -1}); }
                else if (r < 0) v.push_back({1, "The neck bows backwards.", "The rod pulls harder than the strings, so the middle of the neck is a hump and low frets buzz.", "Loosen the rod an eighth of a turn at a time.", -1}); } }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    Bench::Grade grade() const {
        std::vector<std::pair<std::string, bool>> c; double se = 0; bool cut = true; for (int i = 1; i <= FR; ++i) { cut &= slot[i] >= 0; se = std::max(se, std::fabs(slotError(i))); } const auto e = shapeError(); const double g = saddleGap(); const bool in = allIn() && !broke;
        c.push_back({"Neck angle: 1.5-2.2 mm at the saddle line", g >= .0015 && g <= .0022}); c.push_back({"Within 0.5 mm of the centreline", std::fabs(sideways()) <= 5e-4}); c.push_back({"Every slot within 0.2 mm", cut && se <= 2.05e-4});
        c.push_back({"Carved to 21.0 and 23.4 mm, within 0.6 mm", !broke && std::fabs(thick(fretAt(1)) - .021) <= 6e-4 && std::fabs(thick(fretAt(10)) - .0234) <= 6e-4 && e[0] <= .0012}); c.push_back({"No fret rocks more than 0.03 mm", in && worstRock() <= 3e-5});
        bool clean = in && crowned; if (clean) { const Set s = stringUp(); clean = s.relief > .95e-4 && s.relief < 2.55e-4 && rod <= 1; for (int i = 0; i < ST; ++i) for (int n = 0; n <= 14; ++n) clean &= room(s, i, n) >= 0 && std::fabs(cents(s, i, n)) <= 8; } c.push_back({"Bow 0.10-0.25 mm, no buzz, in tune to 8 cents", clean});
        int n = 0; while (n < (int)c.size() && c[n].second) ++n; static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}}; const int l = n >= 6 ? 3 : n >= 5 ? 2 : n >= 3 ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
    }
private:
    double slotOr(int n) const { return n == 0 ? 0 : slot[n] >= 0 ? slot[n] : fretAt(n); }
    double at(const Set& o, int n, int i) const { const double u = i / 5. * 2; const int a = std::min(1, int(u)); const double t = u - a; return o.z[n * LANES + a] * (1 - t) + o.z[n * LANES + a + 1] * t; }
    double flat(int n) const { double f = 0; for (double v : filed[n]) f = std::max(f, v); return std::sqrt(2 * .0013 * f); }                 // half the flat left on a filed crown; the string leaves from its front edge
    // The line a rigid beam settles on: the edge of the upper hull that lies under the hands
    void rest(int l, double at, double& m, double& b) const { double best = 1e9; m = 0; b = 0; for (int i = 1; i <= FR; ++i) for (int j = i + 1; j <= FR; ++j) { const double x0 = fretAt(i), x1 = fretAt(j), s = (crown(j, l) - crown(i, l)) / (x1 - x0), c = crown(i, l) - s * x0; if (x0 > at || x1 < at) continue; bool over = true; for (int q = 1; q <= FR && over; ++q) over = s * fretAt(q) + c >= crown(q, l) - 1e-9; if (over && s * at + c < best) { best = s * at + c; m = s; b = c; } } }
};
}
