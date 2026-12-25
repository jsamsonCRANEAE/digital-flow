// The rim: blocks, sides planed to height, cloth across the grain, kerfed linings under clothes-pegs, pockets for the brace ends.
// Engine-independent C++17. This bench works in millimetres, newtons, minutes and megapascals, because that is how a luthier reads it. Only the beam under the pegs works in metres.
// Every constant says where it comes from: S on a page somebody opened, S-snip seen only in a search result, C calculated (the sum is there), E our own estimate.
// Every rate at which a hand tool takes wood away is E, tuned so that a careful hand succeeds and a careless one fails for the real reason.
#pragma once
#include "Station.h"
#include "Body.h"
namespace kobo {
namespace rim {
using Row = std::array<double, 240>;
inline double lim(double v, double a, double b) { return std::min(b, std::max(a, v)); }
constexpr int N = 240, HALF = 120; constexpr double PI_ = 3.14159265358979323846;
constexpr double DEPTH_NECK = 80.5, DEPTH_TAIL = 99.5, LONG = 495, R_TOP = 7620, R_BACK = 4570;   // docs/PROCESS.md: depth of the sides without the two plates, radius of the two domes
constexpr double SIDE = 2.1, LINING = 6, TALL = 15;                                               // thickness of a side, width and height of a lining. E, near what the shops use: 5.6 x 14.3 (S)
constexpr double NECK_END = 34, TAIL_END = 715;                                                   // C: the linings run between the blocks, 68 and 76 wide

// The rim as numbers: 240 stations round it, 6.28 mm apart. 0 is the neck centre, 120 the tail
struct Shape { std::array<double, N> x, y, s, nx, ny, K, fall, done; std::array<Row, 2> slope, grade; double around = 0;
    // n points to the inside. K is the curvature in 1/m, positive on the bouts. fall: how far the finished top edge lies under the straight sawn one. done: from that straight edge to the finished back edge
    // slope: how much the dome rises over one mm across the edge. grade: how many degrees the finished line climbs along s, seen from the wood that stays
    Shape() { Body b(1); std::array<double, N> r2; double low = 1e9; for (int i = 0; i < N; ++i) { x[i] = b.pt[i].x * 1e3; y[i] = b.pt[i].y * 1e3; s[i] = b.pt[i].s * 1e3; r2[i] = x[i] * x[i] + (y[i] + LONG / 2) * (y[i] + LONG / 2); low = std::min(low, r2[i]); } around = b.around * 1e3;
        for (int i = 0; i < N; ++i) { const int a = (i + N - 1) % N, c = (i + 1) % N; const double ux = x[c] - x[a], uy = y[c] - y[a], l = std::hypot(ux, uy); nx[i] = uy / l; ny[i] = -ux / l; if (nx[i] * -x[i] + ny[i] * (-LONG / 2 - y[i]) < 0 && std::fabs(x[i]) > 100) { nx[i] *= -1; ny[i] *= -1; }
            const double p = std::atan2(y[i] - y[a], x[i] - x[a]), q = std::atan2(y[c] - y[i], x[c] - x[i]); K[i] = -std::remainder(q - p, 2 * PI_) / (l / 2) * 1e3; }   // C: the turn over 12.6 mm, which smooths it as the side itself does
        if (ny[0] > 0) for (int i = 0; i < N; ++i) { nx[i] *= -1; ny[i] *= -1; }
        for (int i = 0; i < N; ++i) { const double t = lim(-y[i] / LONG, 0, 1), top = (r2[0] - low) / (2 * R_TOP), rise = (r2[0] - r2[i]) / (2 * R_TOP); fall[i] = top - rise; done[i] = top + DEPTH_NECK + (DEPTH_TAIL - DEPTH_NECK) * t + (r2[0] - r2[i]) / (2 * R_BACK);
            const double r = std::sqrt(r2[i]), in = (-x[i] * nx[i] + (-LONG / 2 - y[i]) * ny[i]); (void)r; slope[0][i] = in / R_TOP; slope[1][i] = std::max(.005, in / R_BACK - (DEPTH_TAIL - DEPTH_NECK) / LONG * ny[i]); }                       // C: r cos(phi) / R
        for (int i = 0; i < N; ++i) { const int a = (i + N - 1) % N, c = (i + 1) % N; const double l = 2 * around / N; grade[0][i] = std::atan((-fall[c] + fall[a]) / l) * 180 / PI_; grade[1][i] = std::atan((done[c] - done[a]) / l) * 180 / PI_; } }
    double half(int i) const { return std::min(s[i], around - s[i]); }
    static int at(int q, int j) { return q ? (N - j) % N : j; }                                    // station j of side q, counted from the neck
    double depth(int i) const { return done[i] - fall[i]; } };
inline const Shape& shape() { static const Shape s; return s; }

// ---------- one glue law for every joint here ----------
constexpr double SPREAD = .15, THIN = .08, FULL = .86;                                             // mm: Titebond's own 6 mils (S) and the thin end of the strongest lines in the Wood Handbook. MPa: its 125 psi for medium woods (S). That mahogany is one is E
inline double film(double p) { return SPREAD - (SPREAD - THIN) * std::min(1., std::max(0., p) / FULL); }   // the straight line between the two is E
inline double bond(double gap, double p, double t) { return lim(1 - (film(p) + gap - SPREAD) / .35, 0, 1) * lim(1 - (t - 5) / 7, 0, 1); }   // the same limits as in Body.h: 4 to 6 minutes open, 10 to 15 in all (S)

// ---------- the lining: small blocks on a thin skin ----------
constexpr double PITCH = 6.35, SLOT = 1.2, BLOCK = PITCH - SLOT, STOP = .4;                        // a quarter inch (S), the ryoba's kerf, what the stop leaves
constexpr double DRY = .0125, DAMP = .0275, E_MAH = 10.06e9;                                       // breaking strain: Bend.h, and C from a shop whose .381 skin bends to one inch when wet (S). Pa, data/woods.json
constexpr double PEG = 20, CARD = .76;                                                            // newtons, E: we found no measurement of a clothes-peg. A bank card, mm
inline double strain(double web, double K, double pitch = PITCH, double slot = SLOT) { return web * 1e-3 * (pitch * std::fabs(K)) / (2 * (slot + 2 * web)); }   // the skin bends over the slot and a little beyond. C, the "+ 2 web" is E
inline double stiff(double web) { return E_MAH * TALL * 1e-3 * std::pow(std::max(web, .02) * 1e-3, 3) / 12 * PITCH / (SLOT + 2 * web); }                       // N m2
inline double close(double web) { return PITCH * (LINING - web) / SLOT; }                          // the radius at which the slots shut, mm
struct Lay { static constexpr int M = 217; static constexpr double A = 36, B = 715; std::array<double, M> gap{}, hold{}; double worst = 0, mean = 0, where = 0;
    static double at(int k) { return A + (B - A) * k / (M - 1); } };
// A strip pressed from straight to the curve of the side, on a bed that only pushes, one point load for each peg, both ends free. broken: places where the skin has snapped, so that no bending passes
template <class Pegs> Lay lay(const Pegs& pegs, double web, double set, const std::vector<double>& broken = {}, double force = PEG) {
    constexpr int M = Lay::M; const Shape& R = shape(); Lay r; const double h = (Lay::B - Lay::A) / (M - 1) * 1e-3, ei = stiff(web), bed = 1e8, w[3] = {1, -2, 1};
    std::array<double, M> k, F{}, z{}, d, l1, l2, D0{}, D1{}, D2{}, b0{}; std::array<char, M> on, cut{}; for (int i = 0; i < M; ++i) { const double u = Lay::at(i) / R.around * N; const int a = std::min(HALF - 1, int(u)); k[i] = (R.K[a] + (u - a) * (R.K[a + 1] - R.K[a])) * (1 - set); on[i] = 1; }
    for (double q : broken) cut[int(std::lround(lim((q - Lay::A) / (Lay::B - Lay::A), 0, 1) * (M - 1)))] = 1; for (const auto& p : pegs) F[int(std::lround(lim((p.s - Lay::A) / (Lay::B - Lay::A), 0, 1) * (M - 1)))] -= force;
    for (int a = 0; a + 2 < M; ++a) { const double c = cut[a + 1] ? ei * 1e-4 : ei, q = c / (h * h * h); D0[a] += q; D0[a + 1] += 4 * q; D0[a + 2] += q; D1[a] += -2 * q; D1[a + 1] += -2 * q; D2[a] += q; for (int e = 0; e < 3; ++e) b0[a + e] += c / h * w[e] * k[a + 1]; }
    for (int it = 0; it < 90; ++it) {                                                              // two bands under the diagonal: factor, solve, let go of what lifts, again
        for (int i = 0; i < M; ++i) { d[i] = D0[i] + (on[i] ? bed * h : 1e-6); l1[i] = i ? D1[i - 1] : 0; l2[i] = i > 1 ? D2[i - 2] : 0; }
        for (int i = 0; i < M; ++i) { if (i > 1) l2[i] /= d[i - 2]; if (i) { double v = l1[i]; if (i > 1) v -= l2[i] * d[i - 2] * l1[i - 1]; l1[i] = v / d[i - 1]; } if (i) d[i] -= l1[i] * l1[i] * d[i - 1]; if (i > 1) d[i] -= l2[i] * l2[i] * d[i - 2]; }
        for (int i = 0; i < M; ++i) z[i] = b0[i] + F[i] - (i ? l1[i] * z[i - 1] : 0) - (i > 1 ? l2[i] * z[i - 2] : 0); for (int i = 0; i < M; ++i) z[i] /= d[i]; for (int i = M - 1; i >= 0; --i) z[i] -= (i + 1 < M ? l1[i + 1] * z[i + 1] : 0) + (i + 2 < M ? l2[i + 2] * z[i + 2] : 0);
        bool same = true; for (int i = 0; i < M; ++i) { const char n = z[i] <= 0; if (n != on[i]) { on[i] = n; same = false; } } if (same) break; }
    for (int i = 0; i < M; ++i) { r.gap[i] = std::max(0., z[i]) * 1e3; if (r.gap[i] > r.worst) { r.worst = r.gap[i]; r.where = Lay::at(i); } double q = 1e9, t = 99; for (const auto& p : pegs) { const double e = std::fabs(p.s - Lay::at(i)); if (e < q) { q = e; t = p.t; } }
        r.hold[i] = bond(r.gap[i] + BLOCK * BLOCK * std::fabs(k[i] / std::max(1e-9, 1 - set)) / 8000, q <= 3.2 ? force / (BLOCK * TALL) : 0, t); r.mean += r.hold[i] / M; }   // flat blocks on a curved wall leave .04 to .06 of their own (C)
    return r;
}

// ---------- the box bench may use these on what results() hands over ----------
inline double wide(int f, int i, double top, double edge) { return lim((top - edge) / shape().slope[f][i], SIDE, SIDE + LINING); }                                       // how much of the 8.1 mm the plate really meets, when the lining's top lies at `top` and the sanded edge at `edge`. C
inline double factor(double wide, double hold, double ledge = 2) { return lim((wide - std::max(ledge, 2.)) / 6.1, 0, 1) * std::min(1., hold / .85); }                    // heri's own factor, widened
}

class Waku {
public:
    static constexpr int N = rim::N, HALF = rim::HALF, TAPES = 6, ENDS = 14; static constexpr double BITE[3] = {.1, .2, .3};
    static constexpr double SAG[2] = {.395, .488}, WIDE[2] = {68, 76}, HIGH[2] = {88.5, 107.5}, AREA[2] = {6018, 8170}, CLAMP = 3000;  // as high as the sawn side, because plane and dish bring block and rim down together. C: how far the outline bows behind 68 and 76 mm. N: one aluminium bar clamp by hand, 680 lb (S)
    static constexpr double PACK = .05, SLOT_W = 19, SLOT_D = 24.4, WALL = .8, REACH = 5.1;       // light shows from .05 (E). Kasagi's tenon. The wall one builder leaves, 1/32 inch (S). Length of brace over the lining: it stops 3 inside the outline (C)
    static const std::array<double, TAPES>& marks() { static const std::array<double, TAPES> m = {110, 225, 325, 440, 555, 635}; return m; }    // C: at least 15 clear of every brace end
    struct End { int f, i; const char* name; double wide, skew; };
    // Where the big braces reach the rim. First the top: both legs of the X at both ends and the upper brace. Then the four back braces. Stations from Body::land with the shop's own braces (C). skew: how many degrees the brace leans from square to the side
    static const std::array<End, ENDS>& ends() { static const std::array<End, ENDS> e = [] { std::array<End, ENDS> v = {{{0, 23, "Upper brace", 9.5, 0}, {0, 217, "Upper brace", 9.5, 0}, {0, 33, "X, upper end", 7.9, 0}, {0, 207, "X, upper end", 7.9, 0}, {0, 81, "X, lower end", 7.9, 0}, {0, 159, "X, lower end", 7.9, 0},
            {1, 25, "Back brace 1", 8, 0}, {1, 215, "Back brace 1", 8, 0}, {1, 43, "Back brace 2", 8, 0}, {1, 197, "Back brace 2", 8, 0}, {1, 65, "Back brace 3", 8, 0}, {1, 175, "Back brace 3", 8, 0}, {1, 84, "Back brace 4", 8, 0}, {1, 156, "Back brace 4", 8, 0}}};
            const rim::Shape& R = rim::shape(); for (End& q : v) { double dx = -1, dy = 0; if (q.name[0] == 'X') { dx = -.755; dy = q.i == 33 || q.i == 207 ? -.656 : .656; } if (q.i > HALF) dx = -dx; const double c = dx * R.nx[q.i] + dy * R.ny[q.i], s = dx * R.ny[q.i] - dy * R.nx[q.i]; q.skew = std::atan2(s, c) * 180 / rim::PI_; } return v; }(); return e; }

    unsigned seed; double shopMin = 0;
    // the blocks. 0 neck, 1 tail
    double stand = 1; bool split = false; int bruise = 0;
    double crown[2] = {0, 0}, rubs[2] = {0, 0}, sawn[2] = {0, 0}, mw = 0, waste = 0; int phase[2] = {0, 0};   // phase: 0 on the bench, 1 in its place dry, 2 with glue, 3 set
    double off[2] = {0, 0}, square = 0, nip[2][4] = {}, clock[2] = {-1, -1}, when[2] = {0, 0}, held[2] = {0, 0}; int side[2] = {1, 1};
    // the edges. high: wood above the finished line. nick: splinter below it. Row by row: top, back
    std::array<rim::Row, 2> high{}, nick{}; double passes = 0; int torn = 0;
    // the cloth: 0 to 5 on the first side, 6 to 11 on the other
    struct Tape { double at = 0, soak = 0, air[2] = {1, 1}, clock = 0; int phase = 0; bool holds() const { return phase == 3 && soak > .9 && air[0] < .15 && air[1] < .15; } }; std::array<Tape, 2 * TAPES> tape;   // phase: 0 dry in the hand, 1 in the glue, 2 on the side, 3 set
    // the linings: 0 and 1 along the top edge, 2 and 3 along the back
    struct Peg { double s = 0, t = 0, up = 0; }; struct Strip4 { int phase = 0; double clock = -1, set = 0, dry = 0; std::vector<Peg> peg; std::vector<double> broken; bool filled = false, capped = false; rim::Lay got; };   // phase: 0 loose, 1 with glue, 2 set
    std::vector<double> own; double web = 6, card = 0; bool sawnAll = false; std::array<Strip4, 4> strip;
    // the pockets
    struct Pocket { double stub = 2.5, cut[2] = {0, 0}, wall = rim::LINING, torn = 0, floor[12] = {}; int pushes = 0; bool tried = false, shim = false; double dep() const { double d = 9; for (int j = 0; j < 10; ++j) d = std::min(d, floor[j]); return d; } double prop() const { return std::max(0., stub - dep()); } double air() const { return std::max(0., dep() - stub); } double hole() const { return std::max(0., -wall); }
        bool good() const { return tried && prop() <= .1 && air() <= .15 && torn <= 0 && hole() <= 0; } }; std::array<Pocket, ENDS> pocket;
    int nap = 0;                                                                                   // nights slept: 1 cloth dry

    explicit Waku(unsigned s = 1) : seed(s) {
        std::mt19937 r(s * 31 + 7); auto u = [&] { return double(r()) / 4294967296.; }; const rim::Shape& R = rim::shape(); stand = .8 + .8 * u(); square = std::round((u() < .5 ? -1 : 1) * (2 + 3 * u())) / 10; side[0] = u() < .5 ? -1 : 1; side[1] = u() < .5 ? -1 : 1;
        double a[4], p[4]; for (int k = 0; k < 4; ++k) { a[k] = .4 * (.3 + .7 * u()) / 4; p[k] = u() * 2 * rim::PI_; }
        for (int i = 0; i < N; ++i) { double v = 0; for (int k = 0; k < 4; ++k) v += a[k] * std::sin((k + 2) * 2 * rim::PI_ * i / N + p[k]); high[0][i] = R.fall[i]; high[1][i] = 5 + v; }   // the top edge was sawn dead straight, so the wood on it is the shape of the dome itself (C). The back edge is 5 mm spare, sawn by hand (E)
        for (Pocket& q : pocket) q.stub = 2.2 + std::round(u() * 12) / 20; }                       // E: 2.5 is meant, a hand makes it 2.2 to 2.8

    // Every field once, in one order. Undo, saving and loading all use this. New fields go at the end, and 0 means "as it was before"
    template <class IO> void io(IO& o) {
        o.n(seed); o.d(shopMin); o.d(stand); o.n(split); o.n(bruise); for (int b = 0; b < 2; ++b) { o.d(crown[b]); o.d(rubs[b]); o.d(sawn[b]); o.n(phase[b]); o.d(off[b]); o.d(clock[b]); o.d(when[b]); o.d(held[b]); o.n(side[b]); for (double& q : nip[b]) o.d(q); } o.d(mw); o.d(waste); o.d(square);
        for (auto& f : high) for (double& q : f) o.d(q); for (auto& f : nick) for (double& q : f) o.d(q); o.d(passes); o.n(torn);
        for (Tape& t : tape) { o.d(t.at); o.d(t.soak); o.d(t.air[0]); o.d(t.air[1]); o.d(t.clock); o.n(t.phase); }
        o.list(own); o.d(web); o.d(card); o.n(sawnAll); for (Strip4& s : strip) { o.n(s.phase); o.d(s.clock); o.d(s.set); o.d(s.dry); int k = (int)s.peg.size(); o.n(k); s.peg.resize(std::clamp(k, 0, 80)); for (Peg& p : s.peg) { o.d(p.s); o.d(p.t); o.d(p.up); } o.list(s.broken); o.n(s.filled); o.n(s.capped); }
        for (Pocket& q : pocket) { o.d(q.stub); o.d(q.cut[0]); o.d(q.cut[1]); o.d(q.wall); o.d(q.torn); for (double& v : q.floor) o.d(v); o.n(q.pushes); o.n(q.tried); o.n(q.shim); } o.n(nap); }
    // A save that stopped half way, or one from before a field existed, gives zeros. Bring everything back to something a rim can be
    void mend() {
        auto fix = [](double& v, double a, double b, double other) { if (!(v >= a && v <= b)) v = other; }; const Waku fresh(seed); fix(shopMin, 0, 1e7, 0); fix(stand, -2.5, 2.5, fresh.stand); double most = 0; for (double v : high[1]) most = std::max(most, std::fabs(v)); if (most < 1e-9) { high = fresh.high; nick = fresh.nick; }
        for (int b = 0; b < 2; ++b) { fix(crown[b], 0, 3, 0); fix(off[b], -40, 40, 0); phase[b] = std::clamp(phase[b], 0, 3); side[b] = side[b] < 0 ? -1 : 1; fix(held[b], 0, 1, 0); fix(when[b], 0, 1e4, 0); fix(sawn[b], 0, 39, 0); if (phase[b] == 2 && !(clock[b] >= 0)) clock[b] = .5; for (double& q : nip[b]) fix(q, 0, 1, 0); if (phase[b] == 3 && held[b] <= 0 && !crown[b] && !(clock[b] > 0)) phase[b] = 0; }
        fix(mw, 0, 40, 0); fix(waste, 0, 1, 0); fix(square, -2, 2, fresh.square); for (auto& f : high) for (double& v : f) fix(v, -20, 8, 0); for (auto& f : nick) for (double& v : f) fix(v, 0, 8, 0);
        for (Tape& t : tape) { t.phase = std::clamp(t.phase, 0, 3); fix(t.at, 0, 760, 0); fix(t.soak, 0, 1, 0); fix(t.air[0], 0, 1, 1); fix(t.air[1], 0, 1, 1); if (t.phase == 0) t = Tape(); }
        for (double& w : own) fix(w, 0, 6, .4); fix(web, 0, 6, 6); if (web <= 0) web = 6; fix(card, -2, 3, 0); if (own.empty()) sawnAll = false;
        for (Strip4& s : strip) { s.phase = std::clamp(s.phase, 0, 2); if (!sawnAll) s = Strip4(); fix(s.set, 0, .5, 0); for (Peg& p : s.peg) { fix(p.s, 0, 760, 360); fix(p.t, 0, 1e4, 3); fix(p.up, -3, 3, 0); } for (double& b : s.broken) fix(b, 34, 715, 314); if (s.phase && s.clock < 0) s.clock = .6; if (s.phase == 2 && s.peg.empty()) s = Strip4(); solve(int(&s - &strip[0])); }
        for (size_t k = 0; k < pocket.size(); ++k) { Pocket& q = pocket[k]; if (!(q.stub > .5 && q.stub < 8)) q = fresh.pocket[k]; fix(q.wall, -2.1, rim::LINING, rim::LINING); fix(q.torn, 0, 6, 0); for (double& v : q.floor) fix(v, 0, 9, 0); for (double& v : q.cut) fix(v, 0, 9, 0); if (q.wall == 0 && q.pushes == 0) q.wall = rim::LINING; }
    }

    // ---------- the blocks ----------
    // The screw spreader at the waist. A side of 2.1 x 90 mm bent over 200 mm pushes back with 5.1 N for each mm (C, 48 EI x / L^3 with E 12.3 GPa). Once it touches the mould the screw only squeezes the wood: 400 N for each mm (E)
    double springs() const { return stand > 0 ? 5.1 * stand : 400 * -stand; }
    int turn(double mm) { if (split) return 3; stand = rim::lim(stand - mm, -2, 2.5); const double x = -stand; shopMin += std::fabs(mm) * .3; if (x > 1.5) { split = true; return 3; } if (x > .5) { bruise = 1; return 2; } return x > 0 ? 1 : 0; }   // E: where it bruises and where it cracks
    int screw(double turns) { double mm = turns * 1.25; const double air = std::max(0., stand); if (mm > air) mm = air + (mm - air) * .35; return turn(mm); }          // the coarse thread of an 8 mm rod climbs 1.25 mm a turn. Once the side is home the same hand turns the nut only a third as far (E)
    void ease() { if (stand < 0) { shopMin += .3; stand = 0; } }                                                                       // back the screw off until it just holds
    void newSide() { if (split) { split = false; bruise = 0; stand = fresh().stand; shopMin += 180; } }                                 // E: bend another side
    // One rub of the block on the paper in the mould, l mm long, pressed with p. Short: the mould cuts its own curve into the block. Long: the block climbs the curve and comes out too round. E
    void rub(int b, double l, double p = 1) { if (phase[b] > 1) return; l = std::fabs(l); if (l < 1) return; p = rim::lim(p, 0, 1); crown[b] += (SAG[b] - crown[b]) * .06 * p * std::min(l, 30.) / 20 + .012 * p * std::max(0., l - 30) / 10; rubs[b] += l / 20; shopMin += .02 * l / 20; phase[b] = 0; }
    double gap(int b) const { return std::fabs(SAG[b] - crown[b]); } bool rocks(int b) const { return crown[b] > SAG[b] + PACK; }
    double pencil(int b) const { return crown[b] >= SAG[b] - PACK ? 0 : std::sqrt(rim::lim(1 - crown[b] / (SAG[b] - PACK), 0, 1)); }    // share of the half width that still carries pencil. C: the curve of the mould passed through a flat face, and the last .05 counts as gone (E)
    // The slot for the neck, cut while the block is loose. Two saw lines a hair inside the pencil, the waste out, then the walls pared until the gauge drops in
    int sawAlong(int line, double travel) { return saw(line, travel * .055); }                                                       // E: one drawn stroke of 50 counts for three real ones
    int saw(int line, double mm) { if (phase[0] > 1) return 2; double& d = sawn[line ? 1 : 0]; d = rim::lim(d + mm, 0, 39); shopMin += mm * .03; return d > SLOT_D + 1 ? 2 : d >= SLOT_D - .2 ? 1 : 0; }
    bool knock() { if (sawn[0] < SLOT_D - 1 || sawn[1] < SLOT_D - 1 || waste >= 1) return false; waste = std::min(1., waste + .25); if (waste >= 1) mw = 18.4 + .1 * (seed % 3); shopMin += 1.5; return true; }
    double shave(double press) { if (waste < 1 || phase[0] > 1) return 0; const double c = .05 + .25 * rim::lim(press, 0, 1); mw += c; shopMin += .6; return c; }     // E
    int gauge() const { return waste < 1 ? 0 : mw < SLOT_W - 1e-9 ? 1 : mw <= 19.4 + 1e-9 ? 2 : 3; }                                       // 1 will not enter, 2 drops in, 3 rattles
    bool shimSlot() { if (gauge() != 3) return false; mw = 19.1; shopMin += 25; return true; }                                             // E: glue a strip in, pare again
    // Into the mould
    void place(int b, double x) { if (phase[b] > 1) return; off[b] = rim::lim(x, -30, 30); phase[b] = 1; shopMin += .3; }
    void nudge(int b, double x) { if (phase[b] == 3 || tight(b) > .15) return; off[b] = rim::lim(x, -30, 30); }
    void brush(int b) { if (phase[b] != 1) return; phase[b] = 2; clock[b] = 1; when[b] = 0; for (double& q : nip[b]) q = 0; shopMin += 1; }     // E: a minute to brush and turn it over
    double tight(int b) const { double m = 0; for (double q : nip[b]) m = std::max(m, q); return m; } double newton(int b) const { double n = 0; for (double q : nip[b]) n += q * CLAMP; return n; } double press(int b) const { return newton(b) / AREA[b]; }
    // The jaws bow a little and the glue is wet: while one clamp alone goes past a third of its force, the block walks. E
    double tighten(int b, int k, double d) { if (phase[b] < 1 || phase[b] > 2) return 0; double& q = nip[b][std::clamp(k, 0, 3)]; const double was = q; q = rim::lim(q + d, 0, 1); double others = 0; for (int j = 0; j < 4; ++j) if (j != k) others = std::max(others, nip[b][j]); double walk = 0; if (phase[b] == 2 && others < .15) { walk = .8 * (std::max(0., q - .3) - std::max(0., was - .3)) / .7; if (walk > 0) off[b] += walk * side[b]; else walk = 0; }
        if (phase[b] == 2) { clock[b] += std::fabs(q - was) * .4; if (q > was) when[b] = clock[b]; } shopMin += std::fabs(q - was) * .4; return walk; }
    void loosen(int b) { if (phase[b] == 3) return; for (double& q : nip[b]) q = 0; if (phase[b] == 2) clock[b] += .2; shopMin += .2; }
    void tap(int d) { if (phase[0] < 1 || phase[0] > 2) return; square += .1 * (d < 0 ? -1 : 1); if (std::fabs(square) < 1e-9) square = 0; square = rim::lim(square, -1.5, 1.5); if (phase[0] == 2) clock[0] += .1; shopMin += .1; }        // E: a tenth over the 80 mm of its height
    bool takeOut(int b) { if (phase[b] == 2) { shopMin += clock[b] <= 5 ? 10 : 25; } else if (phase[b] == 3) { shopMin += 90; crown[b] = 0; rubs[b] = 0; if (!b) { sawn[0] = sawn[1] = mw = waste = 0; square = fresh().square; } } else if (phase[b] == 1) shopMin += .3; else return false; phase[b] = 0; off[b] = 0; clock[b] = -1; when[b] = held[b] = 0; for (double& q : nip[b]) q = 0; return true; }   // E: wipe it and start again, or saw it out and make a new one
    double promise(int b) const { return phase[b] == 3 ? held[b] : phase[b] == 2 ? rim::bond(gap(b), press(b), newton(b) > 0 ? when[b] : 99) * std::min(1., .3 + .7 * press(b) / (.5 * rim::FULL)) : rim::bond(gap(b), rim::FULL, 3); }
    bool sleep() { if (phase[0] != 2 && phase[1] != 2) return false; for (int b = 0; b < 2; ++b) if (phase[b] == 2) { held[b] = promise(b); phase[b] = 3; } shopMin += 24 * 60; return true; }                                                  // S-snip: 24 hours before it is loaded
    bool blocks() const { return phase[0] == 3 && phase[1] == 3; }

    // ---------- the edges ----------
    // The sole of 150 mm rides on the highest wood within 75 either way (C), and the iron takes its bite below that. Up the slope of the line it splits the fibres down into the side
    int planeAt(int f, int i, int dir, double bite) {
        const rim::Shape& R = rim::shape(); i = (i % N + N) % N; auto& H = high[f]; const double up = R.grade[f][i] * dir; double M = -99;      // grade: the line climbs toward the wood that is planed away
        for (int d = -12; d <= 12; ++d) if (std::fabs(d) * R.around / N <= 75.01) M = std::max(M, H[(i + d + N) % N]); const int n = M > 1.2 ? int(rim::lim(std::floor((M - 1.2) / bite) + 1, 1, 4)) : 1;        // while there is plenty left one stroke counts for up to four, and the clock is told
        const double after = std::min(H[i], M - n * bite); shopMin += .15 * n / HALF; passes += double(n) / HALF; if (after > H[i] - 1e-9) return 0; H[i] = after; if (up <= 0) return 1;
        const double tear = 4 * std::max(0., bite - .1) * std::min(1., up / 4); if (tear < .05) return 1; const double below = tear - std::max(0., after); if (below > nick[f][i]) { if (nick[f][i] <= 0) ++torn; nick[f][i] = below; } return below > 0 ? 3 : 2; }
    // From one station to another, in the order the plane meets them. Answers 0 nothing came off, 1 a shaving, 2 it tears in the waste, 3 it tore below the line
    int plane(int f, int from, int to, double bite, bool start = false) { if (f < 0 || f > 1 || lined(f)) return 0; int d = to - from; if (d > HALF) d -= N; if (d < -HALF) d += N; int got = 0; const int s = d < 0 ? -1 : 1; if (start && d) got = planeAt(f, from, s, rim::lim(bite, .02, .5)); for (int n = 0; n < std::abs(d); ++n) got = std::max(got, planeAt(f, from + s * (n + 1), s, rim::lim(bite, .02, .5))); return got; }
    bool lined(int f) const { return strip[2 * f].phase || strip[2 * f + 1].phase; }                                                   // once a lining is on, the dish does the rest
    bool uphill(int f, int i, int dir) const { return rim::shape().grade[f][(i % N + N) % N] * dir > .12; }                                  // E: under an eighth of a degree nobody feels it
    double low(int f, int q = -1) const { double m = 99; for (int i = 0; i < N; ++i) if (q < 0 || (q ? i >= HALF : i <= HALF)) m = std::min(m, high[f][i]); return m; } double top(int f, int q = -1) const { double m = -99; for (int i = 0; i < N; ++i) if (q < 0 || (q ? i >= HALF : i <= HALF)) m = std::max(m, high[f][i]); return m; }
    double deepest(int f) const { double m = 0; for (double v : nick[f]) m = std::max(m, v); return m; } bool planed(int f) const { return top(f) <= .85; }
    bool trimmed(int f) const { return low(f) >= -.02 && top(f) <= .8 && top(f) - low(f) <= .5 + 1e-9 && deepest(f) <= 0; }
    bool glueNicks() { bool any = false; for (auto& f : nick) for (double& v : f) if (v > 0) { v = 0; any = true; } if (any) shopMin += 65; return any; }          // E: five minutes and an hour

    // ---------- the cloth ----------
    bool covered(int k) const { return strip[k / TAPES].phase || strip[k / TAPES + 2].phase; }                                         // the linings run over the cloth
    void dip(int k) { Tape& t = tape[k]; if (t.phase == 3 || covered(k)) return; t = Tape(); t.phase = 1; shopMin += .3; } void soak(int k, double sec) { Tape& t = tape[k]; if (t.phase == 1) t.soak = std::min(1., t.soak + .25 * std::max(0., sec)); }                   // E
    void stick(int k, double s) { Tape& t = tape[k]; if (t.phase != 1) return; t.phase = 2; t.at = rim::lim(s, 45, 705); t.clock = 0; shopMin += .5; } void rest(double sec) { for (Tape& t : tape) if (t.phase == 2) t.clock += std::max(0., sec) / 60; }
    bool gelled(int k) const { return tape[k].phase == 2 && tape[k].clock >= 1.5; }                                                         // E: this glue grips as it cools
    // The thumb, from -1 at the lower end of the strip to 1 at the upper. Outward it drives the air before it, inward it pushes it back under the middle
    void thumb(int k, double a, double b, double p = 1) { Tape& t = tape[k]; if (t.phase != 2 || t.clock >= 1.5) return; a = rim::lim(a, -1, 1); b = rim::lim(b, -1, 1); for (int h = 0; h < 2; ++h) { const double s = h ? 1 : -1, u = std::max(0., a * s), v = std::max(0., b * s), d = v - u; t.air[h] = rim::lim(t.air[h] + (d > 0 ? -.7 * d * p : -.3 * d), 0, 1); } }
    void peel(int k) { if (tape[k].phase == 0 || covered(k)) return; tape[k] = Tape(); nap = 0; shopMin += 4; } int on() const { int n = 0; for (const Tape& t : tape) n += t.phase >= 2; return n; }
    bool same(int q) { bool any = false; for (int j = 0; j < TAPES; ++j) { const Tape& a = tape[q * TAPES + j]; Tape& b = tape[(1 - q) * TAPES + j]; if (a.phase >= 2 && b.phase < 2) { b = a; shopMin += 2.5; any = true; } } return any; }                    // the other side the same way, with the same faults
    bool dryTape() { bool any = false; for (Tape& t : tape) { if (t.phase == 1) t = Tape(); if (t.phase == 2) { t.phase = 3; any = true; } } if (any) { shopMin += 12 * 60; nap = 1; } return any; }
    double run(int q) const { double last = rim::NECK_END, m = 0; std::vector<double> a; for (int j = 0; j < TAPES; ++j) if (tape[q * TAPES + j].holds()) a.push_back(tape[q * TAPES + j].at); std::sort(a.begin(), a.end()); for (double v : a) { m = std::max(m, v - 9 - last); last = v + 9; } return std::max(m, rim::TAIL_END - last); }   // C: the longest stretch with nothing across the grain
    double run() const { return std::max(run(0), run(1)); }

    // ---------- the linings ----------
    // One pull of the saw. At the stop the blade rides on hardwood: a light hand takes nothing more, a heavy one crushes it. E
    int pull(double press) { if (sawnAll) return 0; press = rim::lim(press, 0, 1); const bool was = web <= rim::STOP + 1e-9; if (!was) web = std::max(rim::STOP, web - .9 * press); else web = std::max(.02, web - .06 * std::max(0., press - .5) / .5); shopMin += .02; return web <= rim::STOP + 1e-9 ? was ? 2 : 1 : 0; }
    bool nextSlot() { if (sawnAll || web > 5.5 || own.size() >= 24) return false; own.push_back(web); web = 6; shopMin += .05; return true; }
    bool good() const { int n = 0; for (double w : own) n += w <= .52 && w >= .15; return n >= 8; }
    double mean() const { double m = 0; for (double w : own) m += w; return own.empty() ? 6 : m / own.size(); } double least() const { double m = 6; for (double w : own) m = std::min(m, w); return m; }
    // Slot j of the 107 in each strip. The first ones are the player's own, the rest have the same mean and the same scatter
    double skin(int j) const { if (own.empty()) return 6; if (j < (int)own.size()) return own[j]; const double m = mean(); double v = 0; for (double w : own) v += (w - m) * (w - m); v = std::sqrt(v / own.size()); std::mt19937 r(seed * 131 + j); double g = 0; for (int k = 0; k < 6; ++k) g += double(r()) / 4294967296. - .5; return rim::lim(m + v * g * 1.41, .05, 6); }
    double lining() const { double m = 0; for (int j = 0; j < 107; ++j) m += skin(j); return own.empty() ? 6 : m / 107; }
    bool sawRest() { if (own.size() < 8 || sawnAll) return false; shopMin += (107 - (double)own.size()) * .2; sawnAll = true; web = 6; return true; }      // four strips side by side, 12 seconds a slot, E
    void newStrips() { own.clear(); web = 6; sawnAll = false; for (Strip4& s : strip) if (s.phase < 2) s = Strip4(); shopMin += 15; } bool crumbs() const { int n = 0; for (int j = 0; j < 107; ++j) n += skin(j) < .15; return n > 4; }   // E: under .15 it falls apart in the hand
    void wet(int k) { Strip4& s = strip[k]; if (s.phase || s.set > 0) return; s.set = .5; shopMin += 3; }
    static double kink(double at) { const rim::Shape& R = rim::shape(); const double u = at / R.around * N; const int a = std::min(HALF - 1, int(u)); return R.K[a] + (u - a) * (R.K[a + 1] - R.K[a]); }
    // How near to breaking the skin comes where the side bends hardest, 1 is the break
    double risk(int k, double* where = nullptr) const { double m = 0; for (int j = 0; j < 107; ++j) { const double at = rim::NECK_END + (j + .5) * rim::PITCH, K = kink(at); bool gone = false; for (double b : strip[k].broken) gone |= std::fabs(b - at) < 4; if (gone) continue; const double r = rim::strain(skin(j), K) / (strip[k].set > 0 ? rim::DAMP : rim::DRY); if (r > m) { m = r; if (where) *where = at; } } return m; }
    // Laid to the side dry. If the skin cannot take the bend it snaps, once or twice, and the ends are pushed together. That costs a minute and no strength
    int offer(int k) { Strip4& s = strip[k]; if (!sawnAll || s.phase || s.dry > 0) return 0; int n = 0; double at = 0; while (n < 6 && risk(k, &at) > 1) { s.broken.push_back(at); ++n; shopMin += 1; } s.dry = 1; shopMin += .5; return n; }
    bool spread(int k) { Strip4& s = strip[k]; if (!sawnAll || crumbs() || s.phase) return false; offer(k); s.phase = 1; s.clock = .6; s.peg.clear(); shopMin += .6; return true; }                               // E
    // A peg, seven seconds. In the first minute the glue is slippery and the peg pulls the strip down by .2 (E)
    bool peg(int k, double at) { Strip4& s = strip[k]; at = at < 50 ? 41 : at > 700 ? 710 : at; if (s.phase != 1 || s.peg.size() >= 60) return false; for (const Peg& p : s.peg) if (std::fabs(p.s - at) < 11) return false; s.clock += 7. / 60; s.peg.push_back({at, s.clock, card - (s.clock < 1 ? .2 : 0)}); shopMin += 7. / 60; solve(k); return true; }
int sweep(int k, double from, double to) { int n = 0; const double d = to < from ? -1 : 1; for (double at = from; (to - at) * d >= 0; at += d) { const bool end = at < 50 || at > 700; if (nearPeg(k, end ? at < 50 ? 41 : 710 : at, end ? 11.5 : 23.5) < 0) n += peg(k, at); } return n; }     // the hand goes along the edge and a peg bites every 24 to 25 mm
    int nearPeg(int k, double at, double r = 9) const { int b = -1; for (size_t i = 0; i < strip[k].peg.size(); ++i) { const double d = std::fabs(strip[k].peg[i].s - at); if (d < r) { r = d; b = (int)i; } } return b; }
    bool crept(int k, int i) const { return i >= 0 && i < (int)strip[k].peg.size() && strip[k].peg[i].up < card - .1; } int crept(int k) const { int n = 0; for (size_t i = 0; i < strip[k].peg.size(); ++i) n += crept(k, (int)i); return n; }
    bool lift(int k, int i) { Strip4& s = strip[k]; if (s.phase != 1 || i < 0 || i >= (int)s.peg.size() || s.clock < 1) return false; s.peg[i].up = card; s.clock += 3. / 60; shopMin += 3. / 60; return true; }                          // push it back to the card
    bool unpeg(int k, int i) { Strip4& s = strip[k]; if (s.phase != 1 || i < 0 || i >= (int)s.peg.size()) return false; s.peg.erase(s.peg.begin() + i); s.clock += 2. / 60; solve(k); return true; }
    void wait(int k, double min) { Strip4& s = strip[k]; if (s.phase == 1) { s.clock += min; shopMin += min; } }
    void solve(int k) { Strip4& s = strip[k]; if (s.phase && !s.peg.empty()) { s.got = rim::lay(s.peg, lining(), s.set, s.broken); if (s.filled) { s.got.worst = s.got.mean = 0; for (int i = 0; i < rim::Lay::M; ++i) { double& g = s.got.gap[i]; if (g > .1) { g = .1; s.got.hold[i] = rim::bond(.1, 0, 3); } s.got.worst = std::max(s.got.worst, g); s.got.mean += s.got.hold[i] / rim::Lay::M; } } } else s.got = rim::Lay(); }
    bool leave(int k) { Strip4& s = strip[k]; if (s.phase != 1 || s.peg.size() < 2) return false; solve(k); s.phase = 2; shopMin += 60; return true; }                                                         // S: half an hour to an hour without strain
    bool strips() const { for (const Strip4& s : strip) if (s.phase != 2) return false; return true; }
    int others(int k) { const Strip4 a = strip[k]; int n = 0; if (a.phase != 2) return 0; for (int j = 0; j < 4; ++j) if (!strip[j].phase) { if (a.set > 0) wet(j); if (!spread(j)) continue; Strip4& s = strip[j]; for (const Peg& p : a.peg) s.peg.push_back(p); s.clock = a.clock; shopMin += a.clock; leave(j); ++n; } return n; }     // the rest the same way: the same pegs at the same minutes
    bool ripOut(int k) { Strip4& s = strip[k]; if (!s.phase) return false; shopMin += s.phase == 2 ? 45 : 5; const double was = s.set; s = Strip4(); s.set = was; return true; }                                 // E: steam it off, clean the side
    bool fill(int k) { Strip4& s = strip[k]; if (s.phase != 2 || s.filled || s.got.worst <= .1 || s.got.worst > 4) return false; s.filled = true; shopMin += 65; solve(k); return true; } bool cap(int k) { Strip4& s = strip[k]; if (s.phase != 2 || s.capped) return false; s.capped = true; shopMin += 25; return true; }   // E: thin glue and a peg. A strip of wood on top, planed
    double up(int k, double at) const { const Strip4& s = strip[k]; if (s.capped) return .75; if (s.peg.empty()) return card; const Peg *a = nullptr, *b = nullptr; for (const Peg& p : s.peg) { if (p.s <= at && (!a || p.s > a->s)) a = &p; if (p.s >= at && (!b || p.s < b->s)) b = &p; } if (!a) return b->up; if (!b || b == a || b->s - a->s < 1e-9) return a->up; return a->up + (b->up - a->up) * (at - a->s) / (b->s - a->s); }
    void span(int k, double& lo, double& hi) const { lo = 9; hi = -9; for (double at = 40; at <= 710; at += 6.28) { const double u = up(k, at); lo = std::min(lo, u); hi = std::max(hi, u); } }
    bool proud(int k) const { double lo, hi; span(k, lo, hi); return lo >= (k < 2 ? .5 : .7) - 1e-9 && hi <= 1.0 + 1e-9; } bool firm(int k) const { return strip[k].phase == 2 && strip[k].got.mean >= .85 && strip[k].got.worst <= .101; }
    static int of(int f, int i) { return 2 * f + (i > HALF); } static bool inBlock(int i) { const double s = rim::shape().half(i); return s < rim::NECK_END || s > rim::TAIL_END; }
    // Station by station, for the box bench: what stands above the side and how well it holds. The blocks were planed with the sides and stand level
    double upAt(int f, int i) const { const int k = of(f, i); return inBlock(i) || strip[k].phase != 2 ? 0 : up(k, rim::shape().half(i)); }
    double gapAt(int k, double s, double* hold = nullptr) const { const double u = rim::lim((s - rim::Lay::A) / (rim::Lay::B - rim::Lay::A), 0, 1) * (rim::Lay::M - 1); const int a = std::min(rim::Lay::M - 2, int(u)); const auto& g = strip[k].got; if (hold) *hold = g.hold[a] + (u - a) * (g.hold[a + 1] - g.hold[a]); return g.gap[a] + (u - a) * (g.gap[a + 1] - g.gap[a]); }
    double holdAt(int f, int i) const { const double s = rim::shape().half(i); if (inBlock(i)) return held[s > 300]; double h = 0; gapAt(of(f, i), s, &h); return h; }

    // ---------- the pockets ----------
    int sawPocket(int k, int line, double press = 1) { Pocket& q = pocket[k]; double& c = q.cut[line ? 1 : 0]; c = std::min(9., c + .3 * rim::lim(press, 0, 1)); q.tried = false; shopMin += .05; return c > q.stub + .35 ? 2 : c >= q.stub - .05 ? 1 : 0; }                            // E: .3 mm a stroke
    int sawPocketAlong(int k, int line, double travel) { int r = 0; for (double n = travel / 20; n > 1e-6; n -= 1) r = sawPocket(k, line, std::min(1., n)); return r; }                                    // 20 mm of travel is one stroke
    struct Chip { double c, x; bool torn, jumped; };
    // One push from the inside toward the side. reach: how far the edge went into the 6 mm of the lining
    Chip pare(int k, double press, double reach) { Pocket& q = pocket[k]; press = rim::lim(press, 0, 1); double c = .1 + .7 * press; if (press > .6) reach += 4 * (press - .6); reach = rim::lim(reach, 0, rim::LINING + rim::SIDE); if (reach < .5) return {0, 0, false, false}; q.tried = false; ++q.pushes; shopMin += .25; const double level = q.floor[0] + c; bool any = false;
        for (int j = 0; j < 12; ++j) if (reach >= (j + 1) * .5 - .01 && q.floor[j] < level) { q.floor[j] = std::min(9., level); any = true; } if (!any) c = 0; q.wall = std::min(q.wall, rim::LINING - reach); const double x = level - std::min(q.cut[0], q.cut[1]); bool t = false; if (any && x > .05) { q.torn = std::min(5., q.torn + 1.5 * x); t = true; } return {c, x, t, press > .6}; }
    static int first(int f) { return f ? 6 : 0; } static int last(int f) { return f ? 14 : 6; }
    // The plate laid on the trued rim by its own weight: how far it stands off, station by station. The beam and the bed are the box bench's own (Body::press)
    Vec offer2(int f, int clamps = 0) const { Body b(seed); auto& S = b.side[f]; S.e.assign(N, 0.); S.pocket = true; S.ends.clear(); for (int k = first(f); k < last(f); ++k) { const double p = stands(k); for (int d = -1; d < 2; ++d) { double& e = S.e[(ends()[k].i + d + N) % N]; e = std::max(e, p * 1e-3); } } for (int c = 0; c < clamps; ++c) b.clamp(f, b.around * c / clamps); Vec g = b.press(f); for (int i = 0; i < N; ++i) g[i] = (g[i] + S.e[i]) * 1e3; return g; }
    double stands(int k) const { return pocket[k].prop(); } double props(int f) const { double m = 0; for (int k = first(f); k < last(f); ++k) m = std::max(m, stands(k)); return m; } int worst(int f) const { int b = first(f); for (int k = first(f); k < last(f); ++k) if (stands(k) > stands(b)) b = k; return b; }
    bool tryPlate(int f) { for (int k = first(f); k < last(f); ++k) pocket[k].tried = true; shopMin += 1.5; return props(f) <= .1; }
    bool shimPocket(int k) { Pocket& q = pocket[k]; if (q.air() <= .05) return false; for (double& v : q.floor) v = std::min(v, q.stub); q.shim = true; q.tried = false; shopMin += 66; return true; } bool glueBlock(int k) { Pocket& q = pocket[k]; if (q.torn <= 0) return false; q.torn = 0; shopMin += 65; return true; }
    int byHand(int f) const { int n = 0; for (int k = first(f); k < last(f); ++k) n += pocket[k].pushes > 0 && pocket[k].dep() > .5; return n; }
    // The rest of this plate the same way: the player's own mean error, scatter, wall and saw depth
    int restPockets(int f) { double m = 0, v = 0, w = 0, t = 0, c = 0; int n = 0, did = 0; for (int k = first(f); k < last(f); ++k) if (pocket[k].dep() > .5) { m += pocket[k].dep() - pocket[k].stub; w += pocket[k].wall; t += pocket[k].torn; c += std::min(pocket[k].cut[0], pocket[k].cut[1]) - pocket[k].stub; ++n; } if (n < 2) return 0; m /= n; w /= n; t /= n; c /= n; for (int k = first(f); k < last(f); ++k) if (pocket[k].dep() > .5) v += std::pow(pocket[k].dep() - pocket[k].stub - m, 2); v = std::sqrt(v / n);
        std::mt19937 r(seed * 17 + f); for (int k = first(f); k < last(f); ++k) { Pocket& q = pocket[k]; if (q.dep() > .5) continue; const double g = double(r()) / 2147483648. - 1, d = std::max(.1, q.stub + m + v * g); q.cut[0] = q.cut[1] = std::max(0., q.stub + c); q.wall = w; for (int j = 0; j < 12; ++j) q.floor[j] = (j + 1) * .5 <= rim::LINING - w + .01 ? d : 0; q.torn = t > .3 ? t : 0; q.pushes = 4; q.tried = false; shopMin += 4; ++did; } return did; }

    // ---------- what is done ----------
    bool cloth() const { for (const Tape& t : tape) if (t.phase == 3) return true; return false; } bool pockets(int f) const { for (int k = first(f); k < last(f); ++k) if (!pocket[k].tried || pocket[k].dep() < .5) return false; return true; }
    bool any() const { return phase[0] == 3 || phase[1] == 3 || planed(0) || planed(1) || cloth() || strips() || pockets(0) || pockets(1); }
    double weak() const { double m = 1; for (const Strip4& s : strip) m = std::min(m, s.phase == 2 ? s.got.mean : 0); return m; }

    // What the mentor sees with this tool in the hand, worst first. severity 0 note, 1 caution, 2 failure
    std::vector<Advice> mentor(int tool) const {
        std::vector<Advice> v; char t[260]; auto say = [&](int s, const std::string& a, const char* b, const char* c) { v.push_back({s, a, b, c, -1}); }; static const char* BL[2] = {"neck", "tail"}; static const char* ED[2] = {"top", "back"};
        if (tool == 0) {
            if (split) say(2, "The side has cracked.", "The screw went on after the side had reached the mould. Two millimetres of wood cannot be squeezed any flatter.", "Step back, or bend another side. Turn until the light is gone, and no more.");
            else if (bruise) say(1, "The pads have bruised the side.", "Past the mould every turn only crushes wood.", "Back the screw off until it just holds.");
            for (int b = 0; b < 2; ++b) { if (phase[b] == 0 && rocks(b)) { snprintf(t, sizeof t, "The %s block rocks.", BL[b]); say(1, t, "Long rubs climb the curve of the mould, and the face comes out too round.", "Go on with short rubs of about 20 mm. The mould brings it back."); }
                if (phase[b] == 2 && std::fabs(off[b]) > 1) { snprintf(t, sizeof t, "The %s block has walked %.1f mm off the line.", BL[b], std::fabs(off[b])); say(1, t, "Wet glue is slippery, and one tight clamp pushes sideways.", clock[b] <= 5 ? "Let go, push it back to the line, nip every clamp, and only then tighten." : "The glue has begun to set. Leave it and note how far off it is."); }
                if (phase[b] == 3) { if (held[b] < .6) { snprintf(t, sizeof t, "The %s block will not hold.", BL[b]); say(2, t, gap(b) > .15 ? "The face did not follow the side, and the clamps cannot close that. Mould and block are both stiff." : when[b] > 6 ? "The glue had skinned over before the clamps were tight." : "The clamps never came to their pressure, so the glue line is thick.", "Saw it out and make a new block. The strings will pull here for as long as the guitar lives."); } else if (held[b] < .9) { snprintf(t, sizeof t, "The %s block holds, but not as well as it could.", BL[b]); say(1, t, gap(b) > .1 ? "There is still light in the joint, so the glue is thick there." : press(b) < .6 ? "More clamps would have made a thinner line of glue." : "The last clamps came late.", "It will do. The next one gets a better face."); }
                    if (std::fabs(off[b]) > 1) { snprintf(t, sizeof t, "The %s block sits %.1f mm off the centre line.", BL[b], std::fabs(off[b])); say(std::fabs(off[b]) > 5 ? 2 : 1, t, "It walked while the first clamp was still alone.", "Nip. Look. Then turn. Allow for it when the top goes on."); } } }
            if (gauge() == 3) { snprintf(t, sizeof t, "The gauge rattles. The slot is %.1f mm wide.", mw); say(1, t, "The tenon of the neck is 19 mm, and it needs walls that hold it.", "Glue in a thin strip and pare again, or note it and make the tenon to fit."); } if (phase[0] >= 2 && std::fabs(square) >= .25) { snprintf(t, sizeof t, "The face of the neck block leans by %.1f mm.", std::fabs(square)); say(1, t, "The neck follows this face. Over the length of the strings it grows nearly four times.", phase[0] == 2 ? "Tap the end that stands out while the clamps are only nipped." : "Write it down. The neck must be fitted to it."); } }
        if (tool == 1) for (int f = 0; f < 2; ++f) { const double lo = low(f), hi = top(f); if (deepest(f) > 0) { snprintf(t, sizeof t, "A splinter tore %.1f mm below the line on the %s edge.", deepest(f), ED[f]); say(2, t, "You planed up the slope with a thick shaving, and the grain ran down into the side.", "Glue it down now. Then plane from the other end."); } if (lo < -.02) { snprintf(t, sizeof t, "The %s edge is %.1f mm below the line at its lowest.", ED[f], -lo); say(1, t, "The whole edge has to follow its lowest spot. The body gets that much shallower.", "Do not dig there again. Bring the rest down to it, smoothly."); } else if (hi <= .85 && hi - lo > .5) { snprintf(t, sizeof t, "The %s edge waves by %.1f mm.", ED[f], hi - lo); say(0, t, "The dish would need long for that.", "A long stroke with a thin shaving takes only the hills."); } }
        if (tool == 2) { int bad = 0, dryBits = 0, wrong = 0; for (const Tape& q : tape) if (q.phase == 3) { bad += q.air[0] >= .15 || q.air[1] >= .15; dryBits += q.soak <= .9; } const auto& m = marks(); for (int k = 0; k < 2 * TAPES; ++k) if (tape[k].phase >= 2 && std::fabs(tape[k].at - m[k % TAPES]) > 10) ++wrong; for (int k = 0; k < 2 * TAPES; ++k) if (gelled(k) && (tape[k].air[0] >= .15 || tape[k].air[1] >= .15)) { say(1, "The glue has turned to jelly.", "Hide glue grips as it cools, and the air is locked in.", "Take the strip off with a warm damp rag and start it again."); break; }
            if (bad) say(2, bad > 1 ? "There is air under some of the strips." : "There is air under one strip.", "Where the cloth does not touch, a crack goes on under it.", "Take it off with a warm rag. From the middle, send the air out by the ends."); if (dryBits) say(2, "The cloth was not soaked through.", "Pale threads hold nothing.", "Give it four seconds in the glue, until it is dark all over."); if (wrong) say(1, "A strip sits away from its mark.", "The end of a brace may come just there, and the chisel would meet cloth.", "Take it off and lay it on the line."); }
        if (tool == 3) { if (crumbs()) say(2, "The strips fall apart in the hand.", "You went on sawing against the stop, and hardly any skin is left.", "Cut new strips. When the sound goes soft, let go."); else if (sawnAll && lining() > .52) { snprintf(t, sizeof t, "The skin is %.1f mm thick.", lining()); say(1, t, "You let go before the sound went soft. It will not go round the waist dry.", "Damp it there and bend it once with your fingers, or saw new strips."); }
            for (int k = 0; k < 4; ++k) { const Strip4& s = strip[k]; if (s.phase == 2) { double lo, hi; span(k, lo, hi); if (s.got.worst > .101) { if (s.got.worst > 4) snprintf(t, sizeof t, "The %s lining has sprung %.0f mm off the side.", ED[k / 2], s.got.worst); else snprintf(t, sizeof t, "There is a gap of %.1f mm behind the %s lining.", s.got.worst, ED[k / 2]); say(2, t, s.got.where < 90 || s.got.where > 660 ? "The ends spring away first, and no peg held them." : s.got.where > 270 && s.got.where < 360 ? "It wants to spring off at the waist, and no peg was near." : "Between two pegs the strip is on its own.", s.got.worst > 4 ? "Take it off, wipe it and begin again. Ends first, then the waist." : "Run thin glue in and peg it again. The top would buzz there."); } if (lo < (k < 2 ? .3 : .5) && !s.capped) { snprintf(t, sizeof t, "The %s lining stands only %.1f mm above the side.", ED[k / 2], lo); say(1, t, "The plate is a dome. It would touch the side and miss the inner edge of the lining.", "Glue a thin strip on top and plane it. The dish only takes away."); } if (s.got.mean < .85 && s.got.worst <= .101) { snprintf(t, sizeof t, "The %s lining holds only %.0f per cent.", ED[k / 2], s.got.mean * 100); say(1, t, "The last pegs came when the glue had skinned over.", "One strip at a time, and no pause."); } } else if (s.phase == 1 && s.clock > 6) say(1, "The glue is skinning over.", "It has been open for six minutes.", "Finish the pegs now, or take the strip off and wipe it."); } }
        if (tool == 4) for (int k = 0; k < ENDS; ++k) { const Pocket& q = pocket[k]; const std::string nm = ends()[k].name; if (q.hole() > 0) say(2, "The chisel has come through the side.", "The side is 2.1 mm thick and the push did not stop.", "Press the splinter back with a drop of glue. The binding ledge will take that place away."); if (q.torn > 0) { snprintf(t, sizeof t, "%.1f mm of the next block broke out.", q.torn); say(1, t, "The floor went below the saw cuts, and the grain carried the chip on.", "Glue it back. Saw deeper before you pare again."); } if (q.tried && q.air() > .15) { snprintf(t, sizeof t, "This pocket is %.1f mm too deep.", q.air()); say(1, nm + ": the end hangs in the air.", t, "Glue a shaving of spruce on the floor. A loose brace end works itself free."); } }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    Bench::Grade grade() const {
        const bool g = blocks() && held[0] >= .9 && held[1] >= .9; bool lin = strips(), hi = lin; for (int k = 0; k < 4 && lin; ++k) { lin = lin && firm(k); hi = hi && proud(k); } bool pk = true; for (const Pocket& q : pocket) pk = pk && q.good();
        return rank({{"Both blocks glued without a gap", g}, {"Blocks on the centre line, square, slot to the gauge", g && gauge() == 2 && std::fabs(off[0]) <= 1 && std::fabs(off[1]) <= 1 && std::fabs(square) <= .101}, {"Edges planed to the line, waves under 0.5 mm", trimmed(0) && trimmed(1)}, {"No crack could run further than 100 mm", run() <= 100}, {"Linings on the side all the way, and 0.5 to 1 mm proud", lin && hi}, {"Every brace end drops into its pocket", pk}});
    }
private:
    Waku fresh() const { return Waku(seed); }
};
}
