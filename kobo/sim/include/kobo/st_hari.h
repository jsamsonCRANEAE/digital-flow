// Making the braces: split the stock, curve the feet, cut the crossing, glue in the go-bar deck, brace the back.
// Engine-independent C++17, metres and newtons unless a name says otherwise. S sourced, C calculated, E our own estimate. The pages behind each S are in data/stations/hari.json.
// Every field starts at 0 and 0 always means "nothing done yet", so that a save cut off anywhere still loads as something that makes sense.
#pragma once
#include "Station.h"
#include "Cut.h"
#include <array>
namespace kobo {
using V61 = std::array<double, 61>;

namespace brace {
constexpr int N = 61;                                                      // stations along each brace, for foot, chalk, light and glue
constexpr double EL = 12.133e9, ER = .946e9;                               // Pa, Sitka along the grain and across it (data/woods.json, with its shear correction)
constexpr double SEAT = 6e8, GRIT = .02, RATE = 1.4e-7;                    // N/m2 bed of a glued foot, the share of it on abrasive, m of wood for each N/m and m of travel: Body::bed() and Body::GRIT, all E
constexpr double PUSH = 31.5, THIN = 20;                                   // N, one glass rod in this deck (C, see barForce); N/m that squeeze the glue thin (C from squeeze flow, the thickness of the glue is E)
inline double unit(double v) { return std::clamp(v, 0., 1.); }

// What is left of the stiffness when the fibres slope by `s`, as a share. Sitka: 12.133, 0.522 and 0.740 GPa, Poisson 0.467                    C
inline double keepsE(double s) { const double a = std::atan(s), c = std::pow(std::cos(a), 2), q = std::pow(std::sin(a), 2); return 1 / 12.133 / (c * c / 12.133 + q * q / .5217 + q * c * (1 / .7401 - 2 * .467 / 12.133)); }

// A beam on a bed that can push but never pull. e: gap under each station. z: how far it is pressed down, p: load in N/m                       C, the same idea as Body::bed()
struct Bed { V61 z{}, p{}; };
inline Bed press(const V61& e, const V61& F, double EI, double L, double k0 = SEAT) {
    const double h = L / (N - 1); std::array<bool, N> on; on.fill(true); Bed r; auto w = [&](int i) { return i && i < N - 1 ? h : h / 2; };
    V61 d0{}, d1{}, d2{}; for (int i = 1; i < N - 1; ++i) { const double b = EI / (h * h * h); d0[i - 1] += b; d0[i] += 4 * b; d0[i + 1] += b; d1[i - 1] -= 2 * b; d1[i] -= 2 * b; d2[i - 1] += b; }
    for (int it = 0; it < 60; ++it) {
        V61 a = d0, b = d1, c = d2, f{}; for (int i = 0; i < N; ++i) { const double k = on[i] ? k0 * w(i) : 0; a[i] += k + 1e-9 * k0 * h; f[i] = F[i] + k * e[i]; }
        for (int i = 0; i < N; ++i) { if (i + 1 < N) { const double m = b[i] / a[i], bi = b[i], ci = c[i]; a[i + 1] -= m * bi; if (i + 2 < N) b[i + 1] -= m * ci; f[i + 1] -= m * f[i]; if (i + 2 < N) { const double q = ci / a[i]; a[i + 2] -= q * ci; f[i + 2] -= q * f[i]; } } }
        for (int i = N - 1; i >= 0; --i) r.z[i] = (f[i] - (i + 1 < N ? b[i] * r.z[i + 1] : 0) - (i + 2 < N ? c[i] * r.z[i + 2] : 0)) / a[i];
        bool same = true; for (int i = 0; i < N; ++i) { const bool n = r.z[i] > e[i]; same &= n == on[i]; on[i] = n; } if (same) break;
    }
    for (int i = 0; i < N; ++i) r.p[i] = on[i] ? std::max(0., k0 * (r.z[i] - e[i])) : 0; return r;
}
inline void addPoint(V61& f, double x, double P, double L) { const double t = std::clamp((x + L / 2) / (L / (N - 1)), 0., double(N - 1)); const int j = std::min(int(t), N - 2); f[j] += P * (1 - t + j); f[j + 1] += P * (t - j); }

// Glue: what each stretch of the foot still has between it and the plate. The project's glue law keeps all its strength up to 0.15 mm and none at 0.5 (S, project notes)
struct Joint { double gap = 0, share = 0, bond = 0; V61 load{}; };
inline Joint joint(const V61& gap, const std::vector<double>& bars, double L, double EI, double first = 2, double last = 5, double bevel = 0, double P = PUSH) {
    Joint j; if (bars.empty()) { j.gap = *std::max_element(gap.begin(), gap.end()); return j; } V61 f{}; for (double x : bars) addPoint(f, x, P, L); const Bed b = press(gap, f, EI, L); double sum = 0; j.load = b.p;
    for (int i = 0; i < N; ++i) { const double open = std::max(0., gap[i] - b.z[i]), film = open + bevel / 2 + (b.p[i] >= THIN ? .05e-3 : .25e-3); j.gap = std::max(j.gap, open); j.share += b.p[i] >= THIN; sum += unit(1 - (film - .15e-3) / .35e-3); }
    j.share /= N; j.bond = sum / N * unit(1 - (first - 5) / 2) * unit(1 - (last - 10) / 5); return j;             // open 4 to 6 minutes, all of it in 10 to 15                                S `tb`
}
inline std::vector<double> evenly(int n, double L) { std::vector<double> v; for (int i = 0; i < n; ++i) v.push_back(n == 1 ? 0 : -L / 2 + .02 + (L - .04) * i / (n - 1)); return v; }

// One stroke of the dish. ex: wood above the true arc. u: where the two hands press, -1 to 1 of the half length                                C from the grit rate, which is E
inline V61 rubbed(const V61& ex, std::vector<double> u, double P, double L, double EI, double travel = .3, V61* bend = nullptr) {
    V61 f{}, e{}; const double top = *std::max_element(ex.begin(), ex.end()); for (double c : u) { V61 q{}; double s = 0; for (int i = 0; i < N; ++i) { const double x = -L / 2 + L * i / (N - 1); q[i] = std::exp(-std::pow((x - c * L / 2) / .05, 2)); s += q[i]; } for (int i = 0; i < N; ++i) f[i] += P / u.size() * q[i] / s; }
    for (int i = 0; i < N; ++i) e[i] = top - ex[i]; const Bed b = press(e, f, EI, L, GRIT * SEAT); if (bend) *bend = b.z; V61 d{}; for (int i = 0; i < N; ++i) d[i] = RATE * b.p[i] * travel; return d;
}
// Radius of the curve that a foot really has: a parabola laid through it                                                                         C
inline double radius(const V61& ex, double L, double R) {
    double s0 = 0, s2 = 0, s4 = 0, y0 = 0, y2 = 0; for (int i = 0; i < N; ++i) { const double x = -L / 2 + L * i / (N - 1), q = x * x; s0 += 1; s2 += q; s4 += q * q; y0 += ex[i]; y2 += q * ex[i]; } const double a = (s0 * y2 - s2 * y0) / (s0 * s4 - s2 * s2), k = 1 / R - 2 * a; return 1 / std::max(k, .005);
}
// The light under a brace that nobody holds. It stands on two places, one on each side of its middle                                             C
inline V61 light(const V61& ex) {
    int A = 0, B = N - 1; double best = 1e9; for (int i = 0; i <= N / 2; ++i) for (int j = N / 2; j < N; ++j) { if (i == j) continue; const double v = ex[i] + (ex[j] - ex[i]) * (N / 2 - i) / (j - i); if (v >= best) continue; bool over = true; for (int k = 0; k < N && over; ++k) over = ex[i] + (ex[j] - ex[i]) * (k - i) / (j - i) >= ex[k] - 1e-12; if (over) { best = v; A = i; B = j; } }
    V61 g; for (int k = 0; k < N; ++k) g[k] = std::max(0., ex[A] + (ex[B] - ex[A]) * (k - A) / (B - A) - ex[k]); return g;
}
// The dome that is left once the guitar lives at 45 %. keep: the braces' own share of the stiffness. C: how far the plate shrinks across the brace. Taking 50 mm of plate as working with each brace is the project's assumption, so this is a direction and no forecast    C
inline double dome(bool back, double rh, double foot) { const double R = back ? 4.57 : 7.62, keep = back ? .638 : .479, C = back ? .04261 : .04895; return 1 / std::max(1 / R - keep * (1 / R - 1 / foot) - C * (emc(rh, 21) - emc(45, 21)), .005); }
// Stiffness of the open leg at the crossing, with 50 mm of a 2.9 mm top, against a whole leg. Millimetres                                         C
inline double slot(double floor, double cap, double H = 15.5) {
    const double a = 49.01 * PI / 180, tx = std::sin(a), ty = std::cos(a), Ep = ER * std::pow(tx, 4) + EL * std::pow(ty, 4) + (4 * .7765e9 + 2 * .372 * ER) * tx * tx * ty * ty; struct Lay { double E, b, p, q; };
    auto EI = [](const std::vector<Lay>& l) { double A = 0, z = 0, s = 0; for (auto& t : l) { A += t.E * t.b * (t.q - t.p); z += t.E * t.b * (t.q * t.q - t.p * t.p) / 2; } z /= A; for (auto& t : l) s += t.E * t.b * (std::pow(t.q - t.p, 3) / 12 + (t.q - t.p) * std::pow((t.p + t.q) / 2 - z, 2)); return s; };
    std::vector<Lay> l = {{Ep, 50, -2.9, 0}, {EL, 7.9, 0, std::max(.1, floor)}}; if (cap > 0) l.push_back({EL, 7.9, H, H + cap}); return EI(l) / EI({{Ep, 50, -2.9, 0}, {EL, 7.9, 0, H}});
}
// A glass rod 609.6 mm long bent into an opening. 27.7 N is its buckling load at 4.75 mm and 41.4 GPa (S, snippet `rod`), 1.12 what the rubber tips add (E)
constexpr double ROD = .6096;
inline double barForce(double opening) { const double s = 1 - opening / ROD; return 27.7 * 1.12 * (1 + s / 2 + .35 * s * s); }
inline double barBow(double opening) { return 2 / PI * std::sqrt(std::max(0., 1 - opening / ROD)) * ROD; }
constexpr double HARD = .344;                                              // rosewood against spruce for a hand tool: (2270 / 10440)^0.7, hardness S `janka` and `sitka`, the exponent is E
}

class Hari {
public:
    // ---------- the pieces ----------
    enum { XO, XC, UPPER, TONE1, TONE2, FING1, FING2, HOLE1, HOLE2, PLATE, CAP, BACK1, BACK2, BACK3, BACK4, SEAM, PIECES };
    struct Def { const char* name; double L, w, h, R; int bars, job; };    // metres. Lengths from docs/PLAN.md
    static const Def& def(int i) { static const Def d[PIECES] = {{"Open X leg", .4345, .0079, .0155, 7.62, 7, 0}, {"Closed X leg", .4345, .0079, .0155, 7.62, 7, 0}, {"Upper brace", .2506, .0095, .016, 7.62, 4, 1}, {"Tone bar 1", .2429, .0064, .012, 7.62, 4, 2}, {"Tone bar 2", .2309, .0064, .011, 7.62, 4, 2}, {"Finger brace 1", .075, .006, .009, 7.62, 2, -1}, {"Finger brace 2", .075, .006, .009, 7.62, 2, -1},
        {"Soundhole strip 1", .098, .020, .002, 7.62, 2, -1}, {"Soundhole strip 2", .098, .020, .002, 7.62, 2, -1}, {"Bridge plate", .132, .038, .0024, 7.62, 4, -1}, {"Cap", .050, .0079, .003, 7.62, 2, -1}, {"Back brace 1", .2483, .008, .013, 4.57, 4, 3}, {"Back brace 2", .2397, .008, .013, 4.57, 4, 3}, {"Back brace 3", .3185, .008, .013, 4.57, 5, 4}, {"Back brace 4", .3594, .008, .013, 4.57, 5, 4}, {"Seam strip", .431, .018, .0025, 4.57, 7, -1}}; return d[std::clamp(i, 0, PIECES - 1)]; }
    // Worked in pairs, middles aligned, as a luthier does: both X legs, the upper brace, both tone bars, back 1 with 2, back 3 with 4
    static constexpr int JOBS = 5, STRIPS = 9;
    static int longest(int j) { static const int k[JOBS] = {XO, UPPER, TONE1, BACK1, BACK4}; return k[std::clamp(j, 0, JOBS - 1)]; }
    static int strip(int i) { static const int k[STRIPS] = {XO, XC, UPPER, BACK3, BACK4, TONE1, TONE2, BACK1, BACK2}; return k[std::clamp(i, 0, STRIPS - 1)]; }   // the first five come out of the thick half, the rest and one spare out of the thin one
    static int stripOf(int piece) { for (int i = 0; i < STRIPS; ++i) if (strip(i) == piece) return i; return -1; }
    static double jobL(int j) { return def(longest(j)).L; } static double jobR(int j) { return def(longest(j)).R; } static double sag(double L, double R) { return L * L / (8 * R); }

    // ---------- state ----------
    double seed = 1, shopMin = 0, waitMin = 0, dull = 0, weak = 0;          // minutes at the bench, minutes left alone; dull and weak: what is missing from the player's own plane, 0 for a borrowed sharp one (togi)
    int helped = 0;                                                         // one bit for each tool that the shop prepared
    // 1 the billet
    double place = 0, phi = 0, crack = 0, opened = 0, lastE = 0; int billets = 0, blows = 0, cuts = 0; bool struck = false, split = false, sawn = false, trued = false;   // place: blade off the middle, m
    double ripX = 0, ripE = 0, ripMax = 0; std::array<double, STRIPS> astray{}, thinned{}; int fresh = 0;       // how far the saw wandered at each strip, how much the plane has taken, one bit for a strip that was replaced
    // 2 the feet
    struct Foot { V61 took{}, clean{}; double near = 0, away = 0, top = 0, lost = 0, strokes = 0, owe = 0, passes = 0, digs = 0; bool lit = false; };
    std::array<Foot, JOBS> foot; V61 bend{};                                // took: wood gone from the foot. near: how close to the middle the last pass began, from the tip. away: how far from its own place it was rubbed. top: planed off the top edge, m
    // 3 the lap
    struct Slot { double saw[2] = {}, wall[2] = {}, cut = 0, shim = 0; bool pared[2] = {}; }; Slot lap[2]; double in = 0; int tries = 0, filed = 0; bool home = false, crushed = false, held = false;
    // 4 and 5 the deck
    struct Bar { double piece = 0, x = 0, lean = 0, t = 0; }; std::vector<Bar> bars; double rh = 0, rhBack = 0, clock = 0, trim = 0, capT = 0; int dry = 0; bool card = false, laid = false, sliced = false, seated = false, noCap = false, flush = false, stripLaid = false, looked = false, dented = false;
    struct Glue { double wet = 0, slid = 0, bond = 0, gap = 0, share = 0, a = 0, b = 0, last = 0; bool done = false; }; std::array<Glue, PIECES> glue;   // wet: clock when the brush touched it, plus one. a, b: where the bead came, one bit a station
    double bsaw[4][2] = {}, boff[4][2] = {}, chopped[4] = {}, nick[4] = {}; int torn[4] = {};

    explicit Hari(unsigned s = 1) : seed(s) {}
    template <class IO> void io(IO& o) {
        o.d(seed); o.d(shopMin); o.d(waitMin); o.d(dull); o.d(weak); o.n(helped); for (double* p : {&place, &phi, &crack, &opened, &lastE}) o.d(*p); o.n(billets); o.n(blows); o.n(cuts); o.n(struck); o.n(split); o.n(sawn); o.n(trued);
        o.d(ripX); o.d(ripE); o.d(ripMax); for (auto& v : astray) o.d(v); for (auto& v : thinned) o.d(v); o.n(fresh);
        for (auto& f : foot) { for (auto& v : f.took) o.d(v); for (auto& v : f.clean) o.n(v); for (double* p : {&f.near, &f.away, &f.top, &f.lost, &f.strokes, &f.owe, &f.passes, &f.digs}) o.d(*p); o.n(f.lit); }
        for (auto& s : lap) { o.d(s.saw[0]); o.d(s.saw[1]); o.d(s.wall[0]); o.d(s.wall[1]); o.d(s.cut); o.d(s.shim); o.n(s.pared[0]); o.n(s.pared[1]); } o.d(in); o.n(tries); o.n(filed); o.n(home); o.n(crushed); o.n(held);
        int k = (int)bars.size(); o.n(k); if (!o.save) bars.assign(std::clamp(k, 0, 24), Bar()); for (auto& b : bars) { o.d(b.piece); o.d(b.x); o.d(b.lean); o.d(b.t); }
        for (double* p : {&rh, &rhBack, &clock, &trim, &capT}) o.d(*p); o.n(dry); for (bool* p : {&card, &laid, &sliced, &seated, &noCap, &flush, &stripLaid, &looked, &dented}) o.n(*p);
        for (auto& g : glue) { for (double* p : {&g.wet, &g.slid, &g.bond, &g.gap, &g.share, &g.a, &g.b, &g.last}) o.d(*p); o.n(g.done); }
        for (int i = 0; i < 4; ++i) { o.d(bsaw[i][0]); o.d(bsaw[i][1]); o.d(boff[i][0]); o.d(boff[i][1]); o.d(chopped[i]); o.d(nick[i]); o.n(torn[i]); }
        if (!o.save) mend();
    }
    // A save may be cut off or damaged. Whatever cannot be is brought back to something that can
    void mend() {
        auto ok = [](double& v, double lo, double hi) { v = std::isfinite(v) ? std::clamp(v, lo, hi) : 0; }; ok(seed, 0, 1e6); ok(shopMin, 0, 1e6); ok(waitMin, 0, 1e7); ok(dull, 0, .95); ok(weak, 0, .9); ok(place, -.025, .025); ok(phi, -.6, .6); ok(crack, 0, BIL); ok(opened, 0, BIL); cuts = std::clamp(cuts, 0, 8); ok(ripX, 0, BIL); ok(ripE, -.01, .01); ok(ripMax, 0, .01);
        for (auto& v : astray) ok(v, 0, .009); for (auto& v : thinned) ok(v, 0, .009); for (int j = 0; j < JOBS; ++j) { auto& f = foot[j]; for (auto& v : f.took) ok(v, -.001, .012); for (auto& v : f.clean) v = v > .5; ok(f.near, 0, jobL(j) / 2); ok(f.away, 0, .3); ok(f.top, 0, .02); ok(f.lost, 0, .01); ok(f.strokes, 0, 1e5); ok(f.owe, 0, .3); ok(f.passes, 0, 1e5); ok(f.digs, 0, 1e5); }
        for (auto& s : lap) { for (int k : {0, 1}) { ok(s.saw[k], 0, 15.5); ok(s.wall[k], -8, 8); } ok(s.cut, 0, 15.4); ok(s.shim, 0, 5); } ok(in, 0, 7.75); std::vector<Bar> good; for (auto& b : bars) if (std::isfinite(b.piece + b.x + b.lean + b.t) && b.piece >= 0 && b.piece < PIECES) good.push_back(b); bars = good;
        ok(rh, 0, 90); ok(rhBack, 0, 90); ok(clock, 0, 1e6); ok(trim, 0, 20); ok(capT, 0, 5); for (auto& g : glue) { ok(g.wet, 0, 1e6); ok(g.slid, 0, 20); ok(g.bond, 0, 1); ok(g.gap, 0, 1); ok(g.share, 0, 1); ok(g.a, 0, 2147483647.); ok(g.b, 0, 2147483647.); ok(g.last, 0, 1e6); }
        for (int i = 0; i < 4; ++i) { for (int k : {0, 1}) { ok(bsaw[i][k], 0, 5); ok(boff[i][k], -10, 10); } ok(chopped[i], 0, 2.5); ok(nick[i], 0, 2.6); torn[i] = std::clamp(torn[i], 0, 9); }
    }
    double luck(int k) const { const double v = std::sin(seed * 12.9898 + k * 78.233) * 43758.5453; return v - std::floor(v); }      // 0 to 1, always the same for one guitar
    double iron(double s) const { return s * (1 - dull); }

    // ---------- 1. billet ----------
    static constexpr double BIL = .480, DEEP = .060, WIDE = .050;           // m: length, across the rings, along the rings. E
    static constexpr double KERF = .0012, TRUE = .0015;                     // m: ryoba cut (E); 1.0 to true the split, 0.5 for the old face (E)
    double drift() const { return .001 + .006 * luck(1 + billets); }        // m over the length: how far this billet's fibres leave the sawn face. E
    double blank() const { return (.002 + .022 * luck(40)) / BIL; }         // slope of the fibres in bought blanks, 1 in 240 to 1 in 20. E
    double slope() const { return sawn ? blank() : split ? .002 : 0; }      // a split face follows the fibres; 0.002 is Cut's own figure for one (E)
    static double perJoule() { return Cut::INTO / (Cut::splitEnergy(Cut::spruce()) * DEEP); }                // m of crack for each joule: 0.4 of the blow goes into the crack (E), 176.3 J/m2 opens it (C)
    double gone() const { return .04 * 2 * std::fabs(place) / WIDE * (opened > 0 ? opened : BIL); }           // m, a split started off the middle runs to the thin side: Cut::WANDER, E. Turned over in time, only the opened part counts
    double thin() const { return WIDE / 2 - std::fabs(place) - gone() - .0072 * std::fabs(std::sin(phi)) - drift() / 2; }   // m. The spec leaves the drift out. It has to come off one end of each half, so we count half of it
    double thick() const { return WIDE / 2 + std::fabs(place) - drift() / 2; }
    static double flatOf(double t) { return std::max(0., t - TRUE); }
    double flat(int half) const { return sawn ? .023 : !split ? 0 : flatOf(half ? thin() : thick()); }
    void blade(double x, double a) { if (crack <= 0 && !split && !sawn) { place = std::clamp(x, -.020, .020); phi = std::clamp(a, -.6, .6); struck = false; } }
    bool swing(double J) { if (split || sawn) return false; J = std::clamp(J, .5, 6.); lastE = J; ++blows; shopMin += .5; struck = true; crack = std::min(BIL, crack + J * perJoule()); if (crack >= BIL - 1e-9) { split = true; shopMin += 2; } return true; }
    void turnOver() { if (crack > 0 && !split && opened <= 0) { opened = crack; shopMin += 1; } }              // and strike the middle of the other end
    void newBillet() { ++billets; place = phi = crack = opened = lastE = 0; struck = split = sawn = trued = false; cuts = 0; ripX = ripE = ripMax = 0; astray.fill(0); thinned.fill(0); fresh = 0; shopMin += 10; }
    void blanks() { if (split || crack > 0) return; sawn = trued = true; shopMin += 5; }
    void trueFaces() { if ((split || sawn) && !trued) { trued = true; shopMin += 14; } }
    // The saw follows the hand with a lag of 40 mm. Written so that many small moves come to the same as one long one
    bool rip(double ds, double hand) { if (!trued || cuts >= 8) return false; ds = std::min(std::max(0., ds), BIL - ripX); ripE += (std::clamp(hand, -.006, .006) - ripE) * (1 - std::exp(-ds / .040)); ripMax = std::max(ripMax, std::fabs(ripE)); ripX += ds; if (ripX < BIL - 1e-6) return false;
        const int h = cuts / 4, k = cuts % 4; for (int s : {h * 5 + k, k == 3 ? h * 5 + 4 : -1}) if (s >= 0 && s < STRIPS) astray[s] = std::max(k == 3 && s % 5 == 4 ? 0. : astray[s], ripMax); ++cuts; ripX = ripE = ripMax = 0; shopMin += 2; return true; }
    void ripRest() { while (cuts >= 4 && cuts < 8) { const double e = astray[cuts % 4]; const int k = cuts % 4; if (5 + k < STRIPS) astray[5 + k] = e; ++cuts; ripX = ripE = ripMax = 0; shopMin += 2; } }
    bool ripped() const { return cuts >= 8 || (helped & 1); }
    double rough(int s) const { return (strip(s) == UPPER ? .012 : .010) - ((fresh >> s & 1) ? 0 : astray[s]); }        // m, width as it leaves the saw
    double rail(int s) const { return def(strip(s)).w; }
    double width(int s) const { return std::max(rail(s), rough(s) - thinned[s]); }
    bool marks(int s) const { return rough(s) < rail(s) + .0002; }                                              // the saw went too deep into the strip: its marks stay on one side
    bool planed(int s) const { return width(s) <= rail(s) + 1e-6; }
    bool planedJob(int j) const { for (int s = 0; s < STRIPS; ++s) if (def(strip(s)).job == j && !planed(s)) return false; return true; }
    bool planedAll() const { for (int j = 0; j < JOBS; ++j) if (!planedJob(j)) return false; return true; }
    bool rails(int j, double press, int passes = 5) { if (!ripped()) return false; const double s = iron(.05e-3 + .15e-3 * brace::unit(press)); bool took = false; for (int k = 0; k < STRIPS; ++k) if (def(strip(k)).job == j) { const double a = width(k); if (a > rail(k) + 1e-9) { thinned[k] = std::min(rough(k) - rail(k), thinned[k] + passes * s); took = true; } } shopMin += took ? .8 : .2; return took; }
    void railsRest() { for (int j = 1; j < JOBS; ++j) if (planedJob(0) && !planedJob(j)) { for (int k = 0; k < STRIPS; ++k) if (def(strip(k)).job == j) thinned[k] = std::max(0., rough(k) - rail(k)); shopMin += 7; } }
    void another(int s) { if (s < 0 || s >= STRIPS || !marks(s)) return; shopMin += fresh ? 20 : 10; fresh |= 1 << s; thinned[s] = 0; }   // the spare strip, later another one out of the offcut
    bool stock() const { return ripped() && planedAll(); }

    // ---------- 2. the foot ----------
    double raw(int j, int i) const { const double L = jobL(j), x = -L / 2 + L * i / (brace::N - 1); return x * x / (2 * jobR(j)); }
    V61 ex(int j) const { V61 e; for (int i = 0; i < brace::N; ++i) e[i] = raw(j, i) - foot[j].took[i]; return e; }                          // wood above the true arc, m
    V61 exOf(int piece) const { const int j = def(piece).job; V61 e{}; if (j < 0) return e; const V61 a = ex(j); const double q = def(piece).L / jobL(j); for (int i = 0; i < brace::N; ++i) { const double t = (brace::N - 1) / 2. * (1 - q) + i * q; const int k = std::min(int(t), brace::N - 2); e[i] = a[k] + (a[k + 1] - a[k]) * (t - k); } return e; }
    void pass(int j, double x0, double s, bool uphill = false) { auto& f = foot[j]; const double L = jobL(j), R = jobR(j); for (int i = 0; i < brace::N; ++i) { const double x = std::fabs(-L / 2 + L * i / (brace::N - 1)); if (x >= x0 - 1e-9) f.took[i] += s * (uphill ? 1 + 2 * std::min(1., 35 * x / R) : 1); } f.passes += 1; f.lit = false; f.clean.fill(0); }
    // One drag is three passes at each end. Their starts are spread evenly from the last one to this one. Toward the middle the iron climbs the slope and digs in (E)
    bool plane(int j, double x0, double press, bool uphill = false) { if (j < 0 || j >= JOBS || foot[j].top > 0) return false; auto& f = foot[j]; const double half = jobL(j) / 2, was = half - f.near, s = iron(.05e-3 + .15e-3 * brace::unit(press)); x0 = std::clamp(std::fabs(x0), 0., half - .002); for (int k = 1; k <= 3; ++k) pass(j, was + (x0 - was) * k / 3, s, uphill); f.near = half - x0; if (uphill) f.digs += 1; shopMin += .5; return true; }
    static double ideal(double R, double s, int k) { return std::sqrt(2 * R * s * k); }                          // where a perfect set of passes would begin
    // hands u of the way out from the middle, one on each side. Whole strokes of 300 mm; what is left over is kept for the next move
    int rub(int j, double u, double press, double travel, double away = 0) { if (j < 0 || j >= JOBS || foot[j].top > 0) return 0; auto& f = foot[j]; const auto& d = def(longest(j)); const double L = d.L, EI = brace::EL * d.w * std::pow(.019, 3) / 12, P = 10 + 50 * brace::unit(press); u = std::clamp(std::fabs(u), 0., 1.); away = std::max(0., std::fabs(away) - .015); f.owe += std::clamp(travel, 0., 6.); int n = 0;
        while (f.owe >= .3 - 1e-12) { f.owe -= .3; V61 e = ex(j); const V61 t = brace::rubbed(e, {-u, u}, P, L, EI, .3, &bend); for (int i = 0; i < brace::N; ++i) { f.took[i] += t[i]; if (t[i] > .5e-6) f.clean[i] = 1; } f.away += (away - f.away) * std::min(1., 1 / std::min(10., f.strokes + 1)); f.strokes += 1; f.lit = false; shopMin += .06; ++n; } if (f.owe < 1e-9) f.owe = 0; return n; }
    void look(int j) { if (j >= 0 && j < JOBS) { if (!foot[j].lit) shopMin += .5; foot[j].lit = true; } }
    V61 shine(int j) const { return brace::light(ex(j)); } double shineMax(int j) const { const V61 g = shine(j); return *std::max_element(g.begin(), g.end()); }
    double chalk(int j) const { double n = 0; for (double v : foot[j].clean) n += v > .5 ? 0 : 1; return n / brace::N; }
    double below(int j) const { const V61 e = ex(j); return std::max(0., -*std::min_element(e.begin(), e.end())); }
    double radiusOf(int j) const { return brace::radius(ex(j), jobL(j), jobR(j)); }
    double bevel(int j) const { return def(longest(j)).w * foot[j].away / jobR(j); }                              // m, the foot leans when it was rubbed away from its own place                                C
    double reach(int piece) const { const int s = stripOf(piece), j = def(piece).job; if (j < 0) return def(piece).h; const double f = s < 5 ? flat(0) : flat(1); return std::min(.019, f > 0 && !(helped & 1) ? f : .019) - sag(def(piece).L, def(piece).R) - below(j); }
    double height(int piece) const { const int j = def(piece).job; return j < 0 ? def(piece).h : std::max(.004, std::min(def(piece).h, reach(piece)) - foot[j].lost); }
    static constexpr double PROUD = 1.0e-3, LICK = .3e-3;                   // m: sawn to 1.0 above the gauge line, then 0.3 a drag. E
    int edge(int j) { if (j < 0 || j >= JOBS) return 0; auto& f = foot[j]; shopMin += .4; if (f.top >= PROUD - 1e-9) { f.lost += iron(LICK); return 2; } if (f.top <= 0) shopMin += 4; f.top = std::min(PROUD, f.top + std::max(.02e-3, iron(LICK))); return f.top >= PROUD - 1e-9 ? 1 : 0; }   // 1: the feather peels. 2: below the line
    bool footed(int j) const { return foot[j].top >= PROUD - 1e-9; }
    bool feet(bool back) const { return back ? footed(3) && footed(4) : footed(0) && footed(1) && footed(2); }
    // The rest in the same way: the same faults, as large as the sag of each piece (E)
    void footRest() { if (!footed(0)) return; const V61 e = ex(0); for (int j = 1; j < JOBS; ++j) if (!footed(j)) { auto& f = foot[j]; const double k = sag(jobL(j), jobR(j)) / sag(jobL(0), jobR(0)); for (int i = 0; i < brace::N; ++i) f.took[i] = raw(j, i) - e[i] * k; f.clean = foot[0].clean; f.top = PROUD; f.lost = foot[0].lost; f.lit = true; shopMin += 12; } }
    void newPair(int j) { if (j < 0 || j >= JOBS) return; foot[j] = Foot(); shopMin += 30 * (j == 1 ? .6 : 1); if (j == 0) { lap[0] = lap[1] = Slot(); in = 0; home = held = false; } }

    // ---------- 3. the lap. Millimetres in this part ----------
    static constexpr double HALF = 7.75, GO = 7.75, GRIP = 80;               // depth of each slot, how far the legs slide together, N at the end of the trigger
    double legH(int leg) const { return height(leg ? XC : XO) * 1e3; }
    double target(int leg) const { return leg ? HALF : legH(0) - HALF; }     // the line is 7.75 up from the foot on both legs. The open one is sawn from its top edge, the other from its foot
    double knife(int leg, int w) const { return .002 + .010 * luck(11 + leg * 2 + w); }        // a knife line is a real line with a width: how much wood lies inside it even when you pare to it. E
    int saw(int leg, int w, double e, double press, double strokes) { auto& s = lap[leg]; if (s.saw[w] <= 0) { s.wall[w] = e >= 0 && e < .5 ? .15 : e < 0 && e > -.5 ? -.40 : e; s.pared[w] = false; shopMin += .5; } const double a = s.saw[w]; s.saw[w] = std::min(legH(leg) - .1, a + (.2 + .6 * brace::unit(press)) * std::max(0., strokes)); shopMin += .03 * strokes; return s.saw[w] >= target(leg) + 1e-9 && a < target(leg) ? 1 : 0; }   // kerf 0.4 (S, snippet `kerf`): on the wrong side of the line all of it is gone from the leg
    double sawnTo(int leg) const { return std::min(lap[leg].saw[0], lap[leg].saw[1]); }
    double pare(int leg, double press) { auto& s = lap[leg]; const double c = .1 + 1.4 * brace::unit(press), d = c + (c > .5 ? 8 * slope() : 0), room = sawnTo(leg) < target(leg) - .3 ? std::max(0., sawnTo(leg) - s.cut) : 99; const double took = std::min({d, room, legH(leg) - .5 - s.cut}); if (took <= 0) return 0; s.cut += took; shopMin += .25; if (home) { home = held = false; in = 0; } return took; }   // a thick chip follows the fibre: at 1 in 10 it dives 0.8 over the 8 mm (C)
    void wall(int leg, int w, double press) { auto& s = lap[leg]; if (s.saw[w] <= 0) return; press = brace::unit(press); s.wall[w] = std::min(s.wall[w], press <= .4 ? knife(leg, w) : -.1 * (press - .4) / .6); s.pared[w] = true; shopMin += 1; home = held = false; in = 0; }        // light: the edge stays in the knife line. E
    void file(int leg, int w) { lap[leg].wall[w] -= .015; ++filed; shopMin += .5; home = held = false; in = 0; }                      // one stroke of a fine file, E
    double slack(int leg) const { const auto& s = lap[leg]; return -(s.wall[0] + s.wall[1] + s.shim); }
    static double squeeze(double slack) { return slack >= 0 ? 0 : std::min(946 * -slack / 7.9, 4.0); }                                     // MPa. 4.0 is where Sitka crushes across the grain (S, project notes)
    static double goes(double s0, double s1, double F) { const double q = squeeze(s0) + squeeze(s1); return q <= 0 ? GO : std::min(GO, F / (2 * .4 * q * 7.9)); }                    // friction 0.4 is E
    bool cutBoth() const { return lap[0].cut > HALF - 2 && lap[1].cut > HALF - 2 && lap[0].saw[0] > 0 && lap[1].saw[0] > 0; }
    double push(double F) { if (!cutBoth()) return 0; F = std::clamp(F, 0., GRIP); in = std::max(in, goes(slack(0), slack(1), F)); if (in < GO - 1e-9) crushed |= F > 70 && std::max(squeeze(slack(0)), squeeze(slack(1))) >= 4 - 1e-9; else home = true; return in; }
    void apart() { if (in > 0) ++tries; in = 0; home = held = false; shopMin += .7; }
    double loose() const { return std::max(slack(0), slack(1)); }
    bool lift() { if (home) { held = loose() <= .13; shopMin += .3; } return held; }                                                         // slack up to 0.13 is what a tenon may have (S `fit`)
    double proud() const { return std::max(0., legH(0) - lap[0].cut - lap[1].cut); }                                                         // the closed leg stands on the other one, and its foot hangs this high
    double openFloor() const { return legH(0) - std::max(lap[0].cut, std::max(lap[0].saw[0], lap[0].saw[1]) > target(0) ? std::max(lap[0].saw[0], lap[0].saw[1]) : 0.); }   // what is left of the open leg. A saw cut that ran too deep counts too
    void shimLeg() { const int l = slack(0) > slack(1) ? 0 : 1; if (slack(l) > .13) { lap[l].shim += .1; shopMin += 5; waitMin += 60; home = held = false; in = 0; } }
    void slip() { for (int l : {0, 1}) if (lap[l].cut > target(l) + .1) { lap[l].cut = target(l); for (double& s : lap[l].saw) s = std::min(s, target(l)); shopMin += 10; waitMin += 60; } }
    void newLeg() { const int l = slack(0) > slack(1) ? 0 : 1; lap[l] = Slot(); in = 0; home = held = false; shopMin += 30; }
    bool legDone(int l) const { return lap[l].cut >= target(l) - .3 && lap[l].pared[0] && lap[l].pared[1]; }
    void lapRest() { if (!legDone(0) || lap[1].saw[0] > 0) return; for (int w : {0, 1}) { lap[1].saw[w] = target(1) + (lap[0].saw[w] - target(0)); lap[1].wall[w] = std::fabs(lap[0].wall[w] - knife(0, w)) < 1e-9 ? knife(1, w) : lap[0].wall[w]; lap[1].pared[w] = true; } lap[1].cut = target(1) + lap[0].cut - target(0); shopMin += 12; }
    bool crossed() const { return home || (helped & 4); }

    // ---------- 4. and 5. the deck ----------
    static constexpr int OWN = 24;
    int up(int piece) const { int n = 0; for (auto& b : bars) n += int(b.piece) == piece; return n; }
    double tack(int i) const { return glue[i].wet > 0 ? clock - glue[i].wet + 1 : -1; }                          // minutes since the brush, -1 without glue
    std::vector<int> round() const {                                       // the pieces that go in together now
        auto rest = [&](std::initializer_list<int> l) { std::vector<int> v; for (int i : l) if (!glue[i].done) v.push_back(i); return v; };
        if (auto v = rest({XO, XC}); !v.empty()) return v; if (auto v = rest({PLATE, UPPER, TONE1, TONE2, FING1, FING2, HOLE1, HOLE2}); !v.empty()) return v; if (!noCap) return rest({CAP}); return {}; }
    std::vector<int> roundBack() const { if (!glue[SEAM].done) return {SEAM}; std::vector<int> v; for (int i : {BACK1, BACK2}) if (!glue[i].done) v.push_back(i); if (v.empty()) for (int i : {BACK3, BACK4}) if (!glue[i].done) v.push_back(i); return v; }
    int stage() const { return !glue[XO].done || !glue[XC].done ? 1 : (int)round().size() && round()[0] != CAP ? 2 : !round().empty() ? 3 : 4; }
    int stageBack() const { return !glue[SEAM].done ? 5 : !gapsOpen() ? 6 : !glue[BACK1].done || !glue[BACK2].done ? 7 : !glue[BACK3].done || !glue[BACK4].done ? 8 : 9; }
    bool isDry(int st) const { return dry >> st & 1; }
    static double sound(double v) { return std::isfinite(v) ? std::clamp(v, 20., 80.) : 45; } void air(double now) { if (laid || glue[XO].wet > 0) return; rh = sound(now); } void airBack(double now) { if (!stripLaid) rhBack = sound(now); }
    void sheet() { if (!card) { card = true; shopMin += 1; } } void lay() { if (card && !laid) { laid = true; shopMin += 3; } }
    // Every bar once without glue: twenty seconds a bar to find the way, five to take it off. Afterwards each one takes ten seconds instead of twenty (E)
    void rehearse(int st, const std::vector<int>& v) { if (isDry(st)) return; int n = 0; for (int i : v) n += def(i).bars; dry |= 1 << st; shopMin += n * (25 / 60.) + 1; }
    void brush(int i) { if (i < 0 || i >= PIECES || glue[i].done || glue[i].wet > 0) return; if (i == XO || i == XC) { clock += 1; shopMin += 1; for (int k : {XO, XC}) if (!glue[k].done) glue[k].wet = clock + 1; } else { clock += .3; shopMin += .3; glue[i].wet = clock + 1; } if (i == CAP && capT <= 0) capT = 3; }
    // 1: it stands. 2: it leaned so far that it jumped out. 0: not possible. lean in degrees, x from the middle of the piece
    int bar(int i, double x, double lean, bool easy) { if (i < 0 || i >= PIECES || glue[i].done || (int)bars.size() >= OWN) return 0; const double L = def(i).L, t = easy ? 1 / 6. : 1 / 3.; clock += t; shopMin += t; lean = std::fabs(lean);
        if (lean > 15) { dented = true; return 2; } const int n = up(i) + 1; bars.push_back({double(i), std::clamp(x, -L / 2 + .003, L / 2 - .003), lean, tack(i)}); if (lean > 3 && tack(i) >= 0) glue[i].slid += .4 * (lean - 3) / n; settle(i); return 1; }        // the first bar pushes hardest: nothing else holds the piece yet. E
    // How one piece sits under the bars it has now
    double EI(int i) const { const auto& d = def(i); const double h = i <= XC || (d.job >= 0) ? height(i) : i == CAP ? std::max(.001, capT * 1e-3) : d.h, E = i == PLATE ? 12.6e9 : i == SEAM ? brace::ER : brace::EL, caul = i == HOLE1 || i == HOLE2 || i == PLATE || i == CAP || i == SEAM ? brace::EL * d.w * std::pow(.010, 3) / 12 : 0; return E * d.w * std::pow(h, 3) / 12 * (d.job >= 0 ? brace::keepsE(slope()) : 1) + caul; }   // spruce cauls 10 mm thick over everything thin
    V61 gapOf(int i) const { const auto& d = def(i); V61 g{}; if (d.job >= 0) { const V61 e = exOf(i); const double top = *std::max_element(e.begin(), e.end()); for (int k = 0; k < brace::N; ++k) g[k] = top - e[k]; }
        for (int k = 0; k < brace::N; ++k) { const double x = -d.L / 2 + d.L * k / (brace::N - 1); if (i == XC && std::fabs(x - (.185 - d.L / 2)) > .004) g[k] += proud() * 1e-3; if (i >= BACK1 && i <= BACK4 && std::fabs(x) > .009) g[k] += crumb(i - BACK1) * 1e-3; if (i == PLATE && !sliced && std::fabs(x) < d.L / 2 - .004) g[k] += .7e-3; } return g; }   // a bead that nobody sliced holds the plate 0.7 mm up. C
    brace::Joint now(int i) const { std::vector<double> x; double first = 0, last = 0; for (auto& b : bars) if (int(b.piece) == i) { x.push_back(b.x); if (x.size() == 1) first = b.t; last = std::max(last, b.t); } if (glue[i].wet <= 0) first = last = 99; auto j = brace::joint(gapOf(i), x, def(i).L, EI(i), first, last, def(i).job >= 0 ? bevel(def(i).job) : 0); return j; }
    void settle(int i) { const auto j = now(i); auto& g = glue[i]; g.bond = j.bond * (1 - weak); if (i == CAP) g.bond *= capSeat(); g.gap = j.gap; g.share = j.share; g.a = g.b = 0; for (int k = 0; k < brace::N; ++k) if (j.load[k] >= brace::THIN) (k < 31 ? g.a : g.b) += std::pow(2., k < 31 ? k : k - 31); for (auto& b : bars) if (int(b.piece) == i) g.last = clock; }
    bool beadAt(int i, int k) const { const double v = k < 31 ? glue[i].a : glue[i].b; return (long long)v >> (k < 31 ? k : k - 31) & 1; }
    void unbar() { if (bars.empty()) return; const int i = int(bars.back().piece); bars.pop_back(); shopMin += .1; settle(i); }
    void condition(bool back) { (back ? rhBack : rh) = 45; waitMin += 1440; }                                 // a day for the shop and the wood to come to 45%. E: a thin top needs about that long
    // The rest in the same way, one piece after the other: each new bar goes where the others are farthest away, until none stand more than 75 mm apart. They lean as much as the player's own did
    int others(bool back) { const auto v = back ? roundBack() : round(); double lean = 0; for (auto& b : bars) lean += b.lean / bars.size(); const int st = back ? stageBack() : stage(); int n = 0, need = 0; for (int i : v) need += std::max(0, def(i).bars - up(i));
        for (int i : v) { if (glue[i].wet <= 0) brush(i); const auto& d = def(i); if (!up(i)) for (double x : brace::evenly(d.bars, d.L)) { n += bar(i, x, std::min(lean, 14.), isDry(st)) == 1; --need; }
            for (int guard = 0; guard < 24 && (int)bars.size() < OWN; ++guard) { double best = 0, at = 0; for (int k = 0; k <= 80; ++k) { const double x = -d.L / 2 + .02 + (d.L - .04) * k / 80; double far = 1; for (auto& b : bars) if (int(b.piece) == i) far = std::min(far, std::fabs(b.x - x)); if (far > best + 1e-9) { best = far; at = x; } } const bool few = up(i) < d.bars; if (!few && (best <= .0375 || (int)bars.size() + need >= OWN)) break; n += bar(i, at, std::min(lean, 14.), isDry(st)) == 1; if (few) --need; } } return n; }
    // Taking a piece out again. 0: free, the glue is still wet. 1: strip it, wipe, dry for a day. 2: warm knife, 45 minutes
    int redo(int i) { if (i < 0 || i >= PIECES) return -1; auto& g = glue[i]; const bool was = g.done; const double a = was ? 99 : tack(i); std::vector<Bar> keep; for (auto& b : bars) if (int(b.piece) != i) keep.push_back(b); bars = keep; if (!was && a <= 5) { g.slid = 0; settle(i); return 0; } g = Glue(); if (i == CAP) noCap = false; if (!was && a <= 15) { waitMin += 1440; shopMin += 5; return 1; } shopMin += 45; return 2; }
    double resting() const { double t = 1e9; for (int i : {XO, XC}) t = std::min(t, clock - glue[i].last); return t; }       // minutes since the last bar on the X
    void let(double min) { clock += min; waitMin += min; }
    int slice() { if (sliced || glue[XO].wet <= 0) return 0; const double a = resting(); if (a < 20) return 0; sliced = true; shopMin += a <= 40 ? 2 : 6; clock += a <= 40 ? 2 : 6; return a <= 40 ? 1 : 2; }          // rubbery from 20 to 40 minutes. E
    // The bars come off and the round is over. Pieces with glue and at least one bar are in for good
    int bars_off(double min) { int n = 0; const std::vector<Bar> had = bars; for (int i = 0; i < PIECES; ++i) if (!glue[i].done && glue[i].wet > 0 && up(i)) { settle(i); glue[i].done = true; ++n; } if (!n) return 0; let(min); bars.clear(); return n; }
    double spare() const { return -1.0 + trim; }                            // mm of room on each side of the bridge plate. It is cut 1.0 too big on purpose
    void shave(int n) { if (!seated) { trim += .1 * std::clamp(n, 0, 20); shopMin += .15 * n; } }
    double shortBy() const { return spare() < 0 ? -spare() / .755 : 0; }     // it wedges between the legs before it reaches its place: sin 49 = 0.755  C
    bool seat() { shopMin += .3; return seated = shortBy() < .15; }
    double lapHeight() const { return flush ? 0 : proud(); } double capSeat() const { return brace::unit(1 - (lapHeight() - .15) / .35); }
    void flushX() { if (!flush && proud() > 0) { flush = true; shopMin += 5; } }
    void capOf(double mm) { if (glue[CAP].wet <= 0) capT = std::clamp(mm, 1., 4.); } void skipCap() { noCap = true; }
    double capBond() const { return glue[CAP].done ? glue[CAP].bond : 0; }
    double soft() const { const double H = legH(0), bare = brace::slot(openFloor(), 0, H), with = brace::slot(openFloor(), glue[CAP].done ? capT : 0, H); return std::min(1., bare + (with - bare) * capBond()); }

    // ---------- 5. the back. Millimetres for the cuts ----------
    static constexpr double SEAMT = 2.5;                                     // the strip, S and docs/PLAN.md
    void layStrip() { if (!stripLaid) { stripLaid = true; shopMin += 12; } }  // scrape the seam, five short pieces, joins where the braces will stand
    int sawBack(int k, int side, double e, double press, double strokes) { if (!glue[SEAM].done || k < 0 || k > 3) return 0; double& d = bsaw[k][side]; if (d <= 0) { boff[k][side] = std::fabs(e) < .5 ? .1 : e; shopMin += .5; } const double c = (.1 + .3 * brace::unit(press)) * std::max(0., strokes), soft = std::max(0., SEAMT - d), was = d; d += c <= soft ? c : soft + (c - soft) * brace::HARD; d = std::min(d, 4.); if (d > SEAMT) nick[k] = std::max(nick[k], d - SEAMT); shopMin += .03 * strokes; return was < SEAMT && d >= SEAMT ? 1 : 0; }   // e: outside the knife line positive
    double crumb(int k) const { return room(k) < 0 ? SEAMT : std::max(0., SEAMT - chopped[k]); }
    double room(int k) const { return boff[k][0] + boff[k][1]; }
    // 0 a clean chip, 1 the last of it came away, 2 the iron is in the rosewood, 3 the strip tore beside the gap
    int chop(int k, double press) { if (!glue[SEAM].done || k < 0 || k > 3) return -1; const double c = .1 + .9 * brace::unit(press), left = SEAMT - chopped[k]; shopMin += .3; if (std::min(bsaw[k][0], bsaw[k][1]) < SEAMT - .1) { ++torn[k]; shopMin += 5; return 3; } if (c > left + 1e-9) { nick[k] = std::max(nick[k], brace::HARD * (c - left)); chopped[k] = SEAMT; return 2; } chopped[k] += c; return chopped[k] >= SEAMT - 1e-9 ? 1 : 0; }
    bool gap(int k) const { return chopped[k] > .5 && std::min(bsaw[k][0], bsaw[k][1]) >= SEAMT - .1; }
    void backRest() { if (!gap(0)) return; for (int k = 1; k < 4; ++k) if (chopped[k] <= 0) { for (int s : {0, 1}) { bsaw[k][s] = bsaw[0][s]; boff[k][s] = boff[0][s]; } chopped[k] = chopped[0]; nick[k] = nick[0]; shopMin += 11; } }
    void widen(int k) { if (k >= 0 && k < 4 && room(k) < 0) { boff[k][0] = std::max(boff[k][0], .1); boff[k][1] = std::max(boff[k][1], .1); shopMin += 6; } }   // saw the side again, on the line this time
    void patch(int k) { if (k >= 0 && k < 4 && nick[k] > .3) { nick[k] = 0; shopMin += 10; waitMin += 60; } }     // thin glue and a small spruce patch
    bool gapsOpen() const { for (int k = 0; k < 4; ++k) if (!gap(k)) return false; return true; }
    double domeTop() const { return glue[XO].done ? brace::dome(false, rh > 0 ? rh : 45, radiusOf(0)) : 7.62; }
    double domeBack() const { return glue[BACK4].done ? brace::dome(true, rhBack > 0 ? rhBack : 45, radiusOf(4)) : 4.57; }
    static double crown(double R) { return std::min(1.5, 12.9 * (1 / 7.62 - 1 / R) * 1e3 / 1e3); }                 // mm less height at the saddle: 160.6^2 / 2 = 12.9e3, half the width of the body there    C
    static double air300(double R) { return .150 * .150 / (2 * R) * 1e3; }                                       // mm under each end of a 300 mm straightedge that rocks on its middle    C

    // ---------- the shop prepares what is missing ----------
    void shop(int tool) { // good work, but not yours: it earns no rank
        if (tool >= 1 && !stock()) { if (!split && !sawn) { split = trued = true; crack = BIL; } trued = true; cuts = 8; astray.fill(0); for (int s = 0; s < STRIPS; ++s) thinned[s] = std::max(0., rough(s) - rail(s)); helped |= 1; }
        auto true_ = [&](int j) { if (footed(j)) return; auto& f = foot[j]; for (int i = 0; i < brace::N; ++i) f.took[i] = raw(j, i); f.clean.fill(1); f.top = PROUD; f.lit = true; f.lost = 0; f.away = 0; };
        if (tool == 2 && !footed(0)) { true_(0); helped |= 2; } if (tool == 3) { bool any = false; for (int j : {0, 1, 2}) any |= !footed(j); if (any) { for (int j : {0, 1, 2}) true_(j); helped |= 2; } } if (tool == 4) { if (!footed(3) || !footed(4)) { true_(3); true_(4); helped |= 2; } }
        if (tool == 3 && !home) { for (int l : {0, 1}) { lap[l] = Slot(); lap[l].cut = target(l); for (int w : {0, 1}) { lap[l].saw[w] = target(l); lap[l].wall[w] = -.01; lap[l].pared[w] = true; } } in = GO; home = held = true; helped |= 4; }
    }
    bool started() const { return blows || sawn || cuts || foot[0].passes > 0 || lap[0].saw[0] > 0 || glue[XO].wet > 0 || card || stripLaid || helped; }

    // ---------- what the player hears ----------
    std::vector<Advice> mentor(int tool = -1) const {
        std::vector<Advice> v; char t[200]; auto say = [&](int k, int s, const char* a, const char* b, const char* c) { if (tool < 0 || tool == k) v.push_back({s, a, b, c, k}); };
        // the billet
        if (crack > 0 && !split && std::fabs(place) > .0025 && opened <= 0) say(0, 1, "The split is leaning toward the thin side.", "It was started off the middle, and the thin side bends more.", "Turn the billet over and strike the middle of the other end.");
        if (split && flat(1) < .0151) { snprintf(t, sizeof t, "The thin half is only %.1f mm.", flat(1) * 1e3); say(0, 2, t, "The back braces and the tone bars come out of it, and they need 15.1.", "Take a second billet. Wood is cheap here."); }
        if (split && flat(0) < .0186) say(0, 2, "Neither half is high enough for the X.", "A leg needs 15.5, and 3.1 more for the curve of its foot.", "Take a second billet.");
        if (split && !trued) { snprintf(t, sizeof t, "The split left the sawn face by %.0f mm.", drift() * 1e3); say(0, 0, t, "That is the sawmill's slope. The split followed the fibre.", "Plane it flat, and take as little as you can."); }
        if (split && std::fabs(phi) > 10 * PI / 180) say(0, 0, "The ring lines lean in these braces.", "The blade was more than 10 degrees off square to them. Tests disagree on how much that matters.", "Lay the blade across the lines the next time.");
        if (sawn) { snprintf(t, sizeof t, "The fibres run out at 1 in %.0f.", 1 / blank()); say(0, blank() > .04 ? 1 : 0, t, blank() > .04 ? "A split would have followed them. A saw does not." : "A saw cannot show you that. A split can.", "Good enough to go on."); }
        if (ripped() && !(helped & 1)) for (int s = 0; s < STRIPS; ++s) if (marks(s)) { snprintf(t, sizeof t, "%s is too narrow.", def(strip(s)).name); say(0, 1, t, "The saw left its line, and its marks stay on one side.", "Take the spare strip for it."); break; }
        // the foot
        for (int j = 0; j < JOBS; ++j) { const auto& f = foot[j]; const double g = shineMax(j) * 1e3, lo = below(j) * 1e3; if (f.passes <= 0 && f.strokes <= 0) continue; if (footed(j) && j) continue; const V61 e = shine(j); const bool mid = std::max_element(e.begin(), e.end()) - e.begin() > 12 && std::max_element(e.begin(), e.end()) - e.begin() < 48;
            if (!footed(j) && f.strokes < 1 && lo > .15 && f.passes <= 15) say(1, 1, "You are already under the arc.", "You began too near the middle, and a hump stays there.", "Start short, close to the tips, and come in slowly.");
            if (f.digs > 0 && f.strokes < 1) say(1, 1, "The iron dug in.", "Toward the middle it climbs the curve and lifts the fibres.", "Plane from the middle out to the tip.");
            if (f.lit && g > .3) { snprintf(t, sizeof t, "Light %s, %.2f mm of it.", mid ? "in the middle" : "at the tips", g); say(1, 2, t, chalk(j) < .02 ? "The chalk is gone and the foot is still wrong. You pressed it flat, and it bent back." : "The foot does not have the curve yet.", mid ? "Move your hands out from the middle and rub on." : "Move your hands in toward the middle and rub on."); }
            else if (f.lit && g > .1) { snprintf(t, sizeof t, "A thread of light %s, %.2f mm.", mid ? "in the middle" : "at the tips", g); say(1, 1, t, "A finger would close it. A finger would also hold it closed, and that is not the same.", mid ? "Hands a little further out, and lighter." : "Hands a little further in."); }
            else if (f.lit && !footed(j)) say(1, 0, g < .03 ? "No light, and no hands on it." : "Only a thread of light, and no hands on it.", g < .03 ? "The foot has the curve of the dish by itself." : "One finger would close it. That is good enough.", "Now the gauge line and the top edge.");
            if (bevel(j) > .0001) { snprintf(t, sizeof t, "The foot leans by %.2f mm.", bevel(j) * 1e3); say(1, 1, t, "It was rubbed away from its own place in the dish, where the bowl is steeper.", "Rub it on its outline."); }
            if (lo > .4 && (f.strokes > 0 || f.passes > 15)) { snprintf(t, sizeof t, "This pair will be %.1f mm high.", height(longest(j)) * 1e3); say(1, 1, t, "You are below the arc, and that wood is missing from the height.", "Keep it, or take a new pair."); }
            if (f.lost > 0) { snprintf(t, sizeof t, "%.1f mm under the line.", f.lost * 1e3); say(1, 1, t, "The feather said stop. Stiffness goes with the height three times over.", "Keep it, or take a new pair."); } }
        // the lap
        for (int l : {0, 1}) { const auto& s = lap[l]; for (int w : {0, 1}) if (s.saw[w] > 0 && s.wall[w] < -.3) { say(2, 2, "The saw stood on the wrong side of the line.", "The whole cut is out of the leg, 0.4 mm.", "Glue a thin shaving to that wall, or take another leg."); break; } if (std::max(s.saw[0], s.saw[1]) > target(l) + .4) { snprintf(t, sizeof t, "A saw cut runs %.1f mm past the line.", std::max(s.saw[0], s.saw[1]) - target(l)); say(2, 1, t, "The leg is thinnest just there.", "Stop at the line, and let the chisel finish."); }
            if (s.cut > target(l) + .3) { snprintf(t, sizeof t, "One slot is %.1f mm too deep.", s.cut - target(l)); say(2, 1, t, slope() > .03 ? "A thick chip follows the fibre, and here the fibre dives." : "The last chip was too thick.", "Glue a slip of spruce onto the floor."); } }
        if (cutBoth()) { const double a = loose(); if (home && a > .5) { snprintf(t, sizeof t, "%.1f mm of play.", a); say(2, 2, t, "A shaving cannot fill that.", "Make another leg."); } else if (home && a > .13) { snprintf(t, sizeof t, "It rattles: %.2f mm of play.", a); say(2, 1, t, "Glue does not fill a gap, and the legs would sit crooked.", "Glue a shaving 0.1 mm thick to the wall."); }
            if (!home && in > 0) { const double q = std::max(squeeze(slack(0)), squeeze(slack(1))); say(2, q >= 4 - 1e-9 ? 1 : 0, q >= 4 - 1e-9 ? "That crushed the wood. It did not cut it." : "It stops there.", "The shiny patch is where it is tight.", "Lift it out and take one stroke with the file, there and nowhere else."); }
            if (home && proud() >= .1) { snprintf(t, sizeof t, "One leg stands on the other. Its foot hangs %.2f mm.", proud()); say(2, proud() > .3 ? 2 : 1, t, "The two slots together are not as deep as the leg is high.", "Lift it out and pare a floor to the line."); } if (home && held && proud() < .1) say(2, 0, "You lifted one leg, and the other came with it.", "That is as tight as it should be.", "Now it can go to the deck."); }
        // the deck
        const double r = rh; if (r > 50) { snprintf(t, sizeof t, "The air is at %.0f%%.", r); say(3, laid ? 1 : 2, t, "The top is swollen across the grain. Glued now, it loses its dome when it dries.", "Bring the shop to 45% and let the wood rest."); } else if (r > 0 && r < 40) { snprintf(t, sizeof t, "The air is at %.0f%%.", r); say(3, 1, t, "The dome will rise too far when the air gets damper.", "Bring the shop to 45%."); }
        auto pieces = [&](int from, int to, int k) { for (int i = from; i <= to; ++i) { const auto& g = glue[i]; if (g.wet <= 0 && !g.done) continue; const auto& d = def(i); const double a = tack(i); const int n = up(i);
            if (!g.done && !n && a > 5) { snprintf(t, sizeof t, "The glue on the %s is skinning over.", low(d.name).c_str()); say(k, 2, t, "It has to be under a bar within about 5 minutes.", a > 5 ? "Wipe it off, let it dry, and start again." : ""); }
            if (g.slid > 1) { snprintf(t, sizeof t, "The %s slid %.1f mm.", low(d.name).c_str(), g.slid); say(k, 1, t, "The first bar leaned. On wet glue, that is a push to the side.", a >= 0 && a < 5 ? "Take its bars off and move it back. The glue is still wet." : "Set the next one upright."); } else if (g.slid > .5) { snprintf(t, sizeof t, "You can see the pencil line beside the %s.", low(d.name).c_str()); say(k, 0, t, "It slid a little under a leaning bar.", "It will do."); }
            if ((g.done || n >= d.bars) && g.bond < .5) { snprintf(t, sizeof t, "The %s is hardly holding.", low(d.name).c_str()); say(k, 2, t, g.gap > .1e-3 ? "There is air under it where the bead is missing." : "The last bar came too late, and the glue had set.", g.done ? "Lift it with a warm knife and glue it again." : a > 5 ? "Strip it, wipe the wood, and let it dry for a day." : "Take it off while it is wet."); }
            else if ((g.done || n >= d.bars) && g.bond < .9) { snprintf(t, sizeof t, "There is no bead along part of the %s.", low(d.name).c_str()); say(k, 1, t, d.job >= 0 && (radiusOf(d.job) > jobR(d.job) * 1.5) ? "The bars pull a flat foot shut. When they go, half of the dome goes with them." : "Where nothing wells up, nothing is pressed.", g.done ? "It will hold, but less." : "Set a bar there now."); } } };
        pieces(XO, CAP, 3); if (dented) say(3, 1, "The bar jumped out.", "It leaned too far to stay. There is a dent in the top edge now, 0.3 mm deep.", "Stand it upright, and keep your face out of line.");
        if (stage() == 2 && !sliced) say(3, 1, "The bead on the X was never sliced.", "It is hard now, and the bridge plate would stand on it, 0.7 mm up.", "Cut it away first. It takes longer than it would have."); if (seated && spare() > .5) say(3, 0, "The bridge plate has room to spare.", "It holds all the same. It is the glue that carries it, and not the fit.", "Leave a little more next time.");
        if (noCap && !glue[CAP].done) say(3, 1, "The slot of the X is open.", "Under string load the wood there is pulled across its grain, close to what it can bear for years.", "A small spruce cap takes that over."); if (glue[CAP].done && capSeat() < .9) say(3, 1, "The cap rocks.", "One leg stands proud under it.", "Plane the crossing flush first.");
        // the back
        for (int k = 0; k < 4; ++k) { const auto& g = glue[BACK1 + k]; if (torn[k]) say(4, 1, "The strip tore beside the gap.", "It was still held at one side.", "Saw both sides through first. The splinter is glued back."); if (nick[k] > .5) { snprintf(t, sizeof t, "A cut %.1f mm deep in the rosewood.", nick[k]); say(4, 2, t, "The back is 2.6 mm thick. A crack can start there.", "Thin glue and a small spruce patch."); } else if (nick[k] > .3) say(4, 1, "That was rosewood.", "It is more than four times as hard as the strip, and you can hear it.", "Lighter, and stop when the sound changes.");
            if (gap(k) && crumb(k) > .05 && !g.done && room(k) >= 0) { snprintf(t, sizeof t, "%.1f mm of strip is still in the gap.", crumb(k)); say(4, g.wet > 0 ? 1 : 0, t, "A brace would stand on it like a seesaw.", "Pare it down to the bare wood."); } if (room(k) < 0 && std::min(bsaw[k][0], bsaw[k][1]) > 0) say(4, 1, "The gap is narrower than the brace.", "A saw stood inside the line, and the brace would sit on the strip.", "Saw that side again, on the line."); }
        if (rhBack > 50 || (rhBack > 0 && rhBack < 40)) { snprintf(t, sizeof t, "The air is at %.0f%%.", rhBack); say(4, 1, t, "Rosewood moves less than spruce, and still enough to change the dome.", "45% is best."); } pieces(BACK1, BACK4, 4);
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    static std::string low(const char* s) { std::string t = s; if (t.size() > 1 && t[0] != 'X') t[0] = char(std::tolower(t[0])); return t; }
    bool topDone() const { return stage() > 2; } bool backDone() const { return stageBack() == 9; }
    double worst(int a, int b) const { double w = 1; for (int i = a; i <= b; ++i) w = std::min(w, glue[i].done ? glue[i].bond : 0); return w; }
    Bench::Grade grade() const {
        double nk = 0; for (double n : nick) nk = std::max(nk, n);
        return rank({{"Both X feet let no light through, hands off", footed(0) && !(helped & 2) && shineMax(0) <= .10e-3 && bevel(0) <= .0001}, {"The lap goes home by hand and holds when you lift it", home && held && loose() <= .13 && proud() < .1 && !(helped & 4)}, {"Glued at 40 to 50% humidity", glue[XO].done && rh >= 40 && rh <= 50}, {"Every brace on the top holds along its whole foot", topDone() && worst(XO, PLATE) >= .9}, {"A spruce cap sits over the open slot", glue[CAP].done && capT >= 2.5 && capBond() >= .9}, {"The back braces stand on bare rosewood", backDone() && worst(BACK1, BACK4) >= .9 && nk < .3}}); }
};
}
