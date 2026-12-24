// Cutting the top and the sides by hand: split the bolt, saw the leaves, shoot the seam, press it shut, saw the outline and the hole, shape the sides.
// Engine-independent C++17, metres, newtons and radians. Constants marked ESTIMATE are ours, not published.
#pragma once
#include "Shop.h"
namespace kobo {

// The line a straight, stiff thing settles on when it is pressed at `at` against a bumpy edge: the side of the upper hull under the push
struct Line { double m = 0, b = 0; double y(double x) const { return m * x + b; } };
inline Line settle(const Vec& X, const Vec& H, int i0, int i1, double at) {
    std::vector<int> h; for (int i = i0; i <= i1; ++i) { while (h.size() > 1) { const int a = h[h.size() - 2], b = h.back(); if ((H[b] - H[a]) * (X[i] - X[a]) <= (H[i] - H[a]) * (X[b] - X[a])) h.pop_back(); else break; } h.push_back(i); }
    if (h.size() < 2) return {0, H[h[0]]};
    size_t k = 1; while (k + 1 < h.size() && X[h[k]] < at) ++k;
    const int a = h[k - 1], b = h[k]; const double m = (H[b] - H[a]) / (X[b] - X[a]); return {m, H[a] - m * X[a]};
}

class Cut {
public:
    explicit Cut(unsigned s = 1) : seed(s), rng(s * 7919u + 17u) {
        slope = (rnd() < .5 ? -1 : 1) * (.026 + .035 * rnd()); twist = (rnd() < .5 ? -1 : 1) * (.006 + .014 * rnd());
        piece[0] = Piece(.560, .210, .012, 1.); piece[1] = Piece(.800, .125, .0085, 855. / 425);
        for (auto& p : piece) { p.pinchAt = .38 + .2 * rnd(); p.lean = (rnd() < .5 ? -1 : 1) * LEAN * (.8 + .5 * rnd()); }
        X.resize(NE); for (int i = 0; i < NE; ++i) X[i] = TOP_L * i / (NE - 1);
        for (int k = 0; k < 2; ++k) { edge[k].resize(NE); const double bow = (rnd() < .3 ? -1 : 1) * (1.5 + 2 * rnd()) * 1e-4, p1 = 6 * rnd(), p2 = 6 * rnd(); for (int i = 0; i < NE; ++i) { const double u = X[i] / TOP_L; edge[k][i] = bow * 4 * u * (1 - u) + 6e-5 * std::sin(17 * u + p1) + 4e-5 * std::sin(41 * u + p2); } lean[k] = .02 * (rnd() - .5); }
        margin.assign(RIM, -1); const auto& P = sideProfile(); NP = (int)P.size() / 4; for (auto& q : prof) q.assign(NP, piece[1].W);
    }
    unsigned seed; std::mt19937 rng; double shopMin = 0;
    double rnd() { return (rng() >> 5) / 134217728.; }
    double bell() { return std::sqrt(-2 * std::log(1 - rnd())) * std::cos(2 * PI * rnd()); }

    // ---------- 1. splitting the bolt ----------
    // The fibres of a trunk spiral a little. Nobody can see it on a sawn face; the USDA Wood Handbook says the best test is to split a sample on a radius.
    static constexpr double TOP_L = .560, TOP_W = .210, BOLT = .060;       // the bolt: length, bark to heart, thickness. Drawn with parallel faces; a real one is a wedge, and this is its thin edge
    static constexpr double DRIED = .7;                                    // share of the green-to-bone-dry shrinkage gone by 8.5% moisture, starting from 28%. The rings stand upright, so the board loses thickness the tangential way
    static constexpr double KIC = 4.2e5;                                   // Pa m^.5, red spruce, TL: the split lies on a ray and runs along the grain (Wood Handbook table 5-10; it has no figure for Sitka)
    static constexpr double BLOW = 7, INTO = .4;                           // ESTIMATE: joules in one swing of a 0.9 kg maul, and the share that opens the crack
    static constexpr double WANDER = .04;                                  // ESTIMATE: radians the split runs toward the thin side when it is started off centre
    double slope, twist, froe = 0, place = .5, crack = 0, thick = BOLT, ring = 0, lost = 0; int blows = 0, rounds = 0; bool riven = false, sawnBolt = false;
    // Energy to open a square metre of split, from the fracture toughness and the wood's stiffnesses (Sih, Paris and Irwin)
    static double splitEnergy(const Wood& w) { return KIC * KIC * std::sqrt(1 / (2 * w.EL * w.ET)) * std::sqrt(std::sqrt(w.EL / w.ET) + (w.EL / w.GLT - 2 * w.nuLR) / 2); }
    static const Wood& spruce() { return woods()[0]; }
    double perBlow() const { return BLOW * INTO / (splitEnergy(spruce()) * TOP_W); }
    bool rive(double angle, double at) {                                   // one blow. The first one decides where the split starts
        if (rounds >= 2 || sawnBolt) return false; if (crack <= 0) { froe = std::clamp(angle, -.6, .6); place = std::clamp(at, .12, .88); }
        ++blows; shopMin += .3; crack += perBlow() * (.85 + .3 * rnd()); if (crack < TOP_L) return true;
        const double keep = std::min(place, 1 - place), off = std::fabs(place - .5) * 2, gone = WANDER * off * TOP_L; lost = gone; ring = std::max(std::fabs(ring), std::fabs(froe)); thick = std::max(.004, keep * thick - gone - TOP_W * .12 * std::fabs(std::sin(froe))); crack = 0; ++rounds; riven = rounds >= 2; shopMin += 4; if (riven) piece[0].T = std::min(piece[0].T, room()); return true;
    }
    void sawBolt() { if (rounds || crack > 0) return; sawnBolt = riven = true; rounds = 2; thick = .0155; ring = .02; shopMin += 20; }   // the sawmill's way: straight through, whatever the fibres do
    double room() const { return thick * (1 - spruce().shrinkT / 100 * DRIED) - .0015; }   // thickest flat board left once it has dried and both faces are planed
    // Angle between fibre and face. A split starts true at the bark edge; the spiral changes toward the heart, and a flat plate cannot follow it
    double runout(double v) const { return (sawnBolt ? slope : .002) + twist * v; }
    static double keeps(double a) {                                        // bending strength left at that slope, percent (Wood Handbook table 5-12)
        static const double T[6][2] = {{0, 100}, {.04, 96}, {.05, 93}, {1 / 15., 89}, {.1, 81}, {.2, 55}}; const double t = std::fabs(std::tan(a)); for (int i = 1; i < 6; ++i) if (t <= T[i][0]) return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * (t - T[i - 1][0]) / (T[i][0] - T[i - 1][0]); return 55; }
    // Stiffness across the plate when the rings lean by a from upright, as a share of a perfectly quartered plate
    static double across(const Wood& w, double a) { const double c = std::cos(a), s = std::sin(a); return 1 / w.ER / (c * c * c * c / w.ER + s * s * s * s / w.ET + c * c * s * s * (1 / w.GRT - 2 * .44 / w.ER)); }

    // ---------- 2. sawing two leaves out of one board ----------
    // The board stands in the vice. The saw follows the line it can be seen on. On the far side nobody is watching, so there it leans the way the sawyer leans.
    static constexpr int U = 56, V = 22;
    static constexpr double PLATE = .0007, SET = .00025, KERF = PLATE + 2 * SET;                                    // Gyokucho 616 ryoba, maker's figures: 0.7 mm plate, 0.25 mm set each side
    static constexpr double WIDE = .100, TURN = WIDE * WIDE / (8 * 2 * SET);                                        // tightest curve a saw this wide can follow inside its own kerf: 2.5 m
    static constexpr double PULL = 40, EATS = 30e6;                        // ESTIMATE: newtons along the saw; joules to turn a cubic metre of spruce to sawdust, scaled by density for others
    static constexpr double BLADE = .300;                                  // the teeth must leave the wood to drop their dust, so what the cut covers is lost from the stroke
    static double stroke(double cut) { return std::clamp(BLADE - cut, .09, .25); }                                   // ESTIMATE: the two limits. Right across a wide board only short strokes are left
    static constexpr double LEAN = .012;                                   // ESTIMATE: radians a saw drifts on a face nobody can see, with a light hand
    static constexpr double WATCHED = .6;                                  // ESTIMATE: share of that lean that stays even while you watch the line
    static double beat(double len) { return (.7 + 3.2 * len) / 60; }       // ESTIMATE: minutes for one stroke, there and back: 40 a minute when long, 60 when short
    struct Piece { double L = 0, W = 0, T = 0, hard = 1, pinchAt = 1, lean = 0; bool gauged = false, wedged = false, pinched = false; int strokes = 0; double blind = 0, work = 0, min = 0; double D[2][V]; std::vector<float> e; double en = 0, ef = 0, an = 0, af = 0, known = 0, low = 0; int side = -1, end = -1;
        Piece() {} Piece(double l, double w, double t, double h) : L(l), W(w), T(t), hard(h), e(U * V, NAN) { for (auto& a : D) for (double& d : a) d = 0; }
        double sawn() const { double a = 0; for (int v = 0; v < V; ++v) a += std::min(L, D[0][v] + D[1][v]); return a / (V * L); }
        bool apart() const { for (int v = 0; v < V; ++v) if (D[0][v] + D[1][v] < L - 1e-6) return false; return true; }
        float& at(int g, int u, int v) { return e[(g ? U - 1 - u : u) * V + v]; } };
    Piece piece[2];                                                        // 0 the spruce board for a top, 1 the rosewood board for the sides
    void board(int p, double T) { auto& q = piece[p]; if (q.strokes) return; q.T = p ? std::clamp(T, .006, .012) : std::clamp(T, .006, room()); }
    void gauge(int p) { if (p == 0 && !riven) return; piece[p].gauged = true; shopMin += 8; }
    void wedge(int p) { if (piece[p].wedged) return; piece[p].wedged = true; piece[p].pinched = false; shopMin += .5; }
    double bite(int p, double len) const { return PULL * len / (EATS * piece[p].hard * KERF); }                      // square metres sawn by a pull of that length
    // near: which edge faces you. end: which end is up. level: the teeth held square across instead of handle-low from the corner
    void pull(int p, int near, int end, bool level, int press, int n = 1) {
        auto& q = piece[p]; if (!q.gauged || q.apart()) return; const double dv = 1. / V;
        for (int k = 0; k < n && !q.apart(); ++k) {
            auto D = q.D[end]; auto at = [&](double t) { return near ? 1 - t : t; };                                 // t runs from your edge to the far one
            const double k1 = level ? 0 : q.W, from = q.side == near && q.end == end ? q.low : D[near ? V - 1 : 0], cut = level ? q.W : std::min(1., from / q.W) * q.W * std::sqrt(2.), len = stroke(cut); double area = bite(p, len) * (press == 0 ? .7 : press == 1 ? 1 : 1.45); if (q.sawn() > q.pinchAt && !q.wedged) { q.pinched = true; area *= .25; }
            const int vn = near ? V - 1 : 0, vf = near ? 0 : V - 1; const double other = q.D[1 - end][vf];
            if (q.side != near || q.end != end) {                          // the saw starts afresh: in the old kerf if there is one, on the line if not
                q.side = near; q.end = end; q.known = D[vf]; q.low = D[vn]; const int u = int(D[vn] / q.L * U) - 1; q.en = u >= 0 && !std::isnan(q.at(end, std::min(u, U - 1), vn)) ? q.at(end, std::min(u, U - 1), vn) : 1.5e-4 * bell(); q.ef = 1.5e-4 * bell(); q.an = q.af = 0; }
            auto line = [&](double a, double t) { return a - k1 * t; };
            auto gain = [&](double a) { double s = 0; for (int v = 0; v < V; ++v) { const double t = (v + .5) * dv, d = std::min(line(a, t), q.L - q.D[1 - end][near ? V - 1 - v : v]), o = D[near ? V - 1 - v : v]; s += std::max(0., d - o); } return s * q.W * dv; };
            double lo = 0, hi = q.L + k1 + .01; for (int i = 0; i < 40; ++i) { const double m = (lo + hi) / 2; (gain(m) < area ? lo : hi) = m; } const double a = hi;
            // where the far end of the teeth comes out: on the end grain (you can see that line), in a kerf already sawn from the other side, or blind
            const double b = line(a, 1), da = std::max(1e-5, a - q.low), had = q.known; const bool open = b <= 0 && !level, led = b <= had + 1e-6 || q.L - b <= other;
            auto steer = [&](double& err, double& ang, double bias, bool seen, double step) { const double want = seen ? std::clamp(-err / .05, -.03, .03) + bias * WATCHED + .006 * bell() : bias; ang += std::clamp(want - ang, -step / TURN, step / TURN); err += ang * step; };
            const double push = (press == 0 ? .8 : press == 1 ? 1 : 2.1) * (q.pinched ? 1.6 : 1);
            steer(q.en, q.an, q.lean * push, true, std::min(da, .02));
            if (open) steer(q.ef, q.af, q.lean * push, true, std::min(da, .02));
            else if (led) { const int u = std::clamp(int(b / q.L * U), 0, U - 1); if (!std::isnan(q.at(end, u, vf))) q.ef += .5 * (q.at(end, u, vf) - q.ef); q.af = 0; }
            else { steer(q.ef, q.af, q.lean * push, false, std::min(da, .02)); q.blind += std::min(da, .02); }
            const double reach = open ? std::clamp(a / k1, .02, 1.) : 1;
            for (int v = 0; v < V; ++v) { const int w = near ? V - 1 - v : v; const double t = (v + .5) * dv, d = std::min(line(a, t), q.L - q.D[1 - end][w]); if (d <= D[w]) continue; const double err = q.en + (q.ef - q.en) * std::min(1., t / reach);
                for (int u = std::max(0, int(D[w] / q.L * U)); u < std::min(U, int(std::ceil(d / q.L * U))); ++u) q.at(end, u, w) = float(err); D[w] = d; }
            q.low = a; ++q.strokes; q.work += area; q.min += beat(len); shopMin += beat(len);
        }
    }
    // Where the far end of the teeth will come out next: 0 on the end grain, 1 in a kerf already sawn from the other side, 2 on a face you cannot see
    int farEnd(int p, int near, int end, bool level) const { const auto& q = piece[p]; const auto D = q.D[end]; const bool same = q.side == near && q.end == end; const double b = (same ? q.low : D[near ? V - 1 : 0]) - (level ? 0 : q.W); return b <= 0 && !level ? 0 : b <= (same ? q.known : D[near ? 0 : V - 1]) + 1e-6 || q.L - b <= q.D[1 - end][near ? 0 : V - 1] ? 1 : 2; }
    // Leaf thickness where the saw has been. k 0 keeps the marked face, k 1 is the other half
    double leafAt(int p, int k, int i) const { const auto& q = piece[p]; const double e = std::isnan(q.e[i]) ? 0 : q.e[i]; return q.T / 2 - KERF / 2 + (k ? -e : e); }
    // What is left once each sawn face has been planed flat down to its lowest spot
    double clean(int p, int k) const { double m = 1; for (int i = 0; i < U * V; ++i) m = std::min(m, leafAt(p, k, i)); return m - 1e-4; }
    double worstDrift(int p) const { double m = 0; for (float v : piece[p].e) if (!std::isnan(v)) m = std::max(m, double(std::fabs(v))); return m; }
    static constexpr double THIN = 2 * (.0034 + 1e-4) + KERF;              // thinnest board that can still give two leaves for a top: 8.2 mm
    static constexpr double NEED[2] = {.0034, .0024};                      // least clean leaf: a top finished at 2.9 to 3.2 mm, a side at 2.0 to 2.2 mm, with a little to plane away

    // ---------- 3. shooting the seam ----------
    static constexpr int NE = 113; static constexpr double SOLE = .274, NOSE = .137;                                // our kanna: the iron sits half way along the sole
    static constexpr double ROCK = 2.5;                                     // ESTIMATE: how much deeper than its setting the iron bites at an end when the weight is off the wood, in settings
    static constexpr double SEEN = 1e-5;                                   // ESTIMATE: smallest gap that shows light at a window
    Vec X; Vec edge[2]; double lean[2]; int shots = 0;                     // height of each edge above a straight line, and how far it is out of square
    // who: 0 or 1 one leaf, 2 both folded together. weight: 0 moves from the front of the plane to the back, 1 stays on the front, 2 stays on the back
    double shoot(int who, double y0, double y1, double iron, int weight, int n = 1) {
        const double s0 = std::clamp(std::min(y0, y1), 0., TOP_L), s1 = std::clamp(std::max(y0, y1), 0., TOP_L); double took = 0; if (s1 - s0 < .05) return 0;
        for (int c = 0; c < n; ++c) {
            Vec h = who == 2 ? edge[0] : edge[who]; if (who == 2) for (int i = 0; i < NE; ++i) h[i] = std::max(edge[0][i], edge[1][i]);
            Vec g = h; for (int i = 0; i < NE; ++i) { const double s = X[i]; if (s < s0 - 1e-9 || s > s1 + 1e-9) continue; int a = 0, b = NE - 1; while (X[a] < s - NOSE) ++a; while (X[b] > s + SOLE - NOSE) --b; const Line l = settle(X, h, a, b, (X[a] + X[b]) / 2); double d = iron;
                if (weight == 1 && s < NOSE) d += iron * ROCK * (1 - s / NOSE); if (weight == 2 && s > TOP_L - NOSE) d += iron * ROCK * (1 - (TOP_L - s) / NOSE);
                g[i] = std::min(h[i], l.y(s) - d); }
            for (int k = 0; k < 2; ++k) if (who == 2 || who == k) for (int i = 0; i < NE; ++i) if (g[i] < edge[k][i]) { took = std::max(took, edge[k][i] - g[i]); edge[k][i] = g[i]; }
            const double jig = .006; if (took > 0) { if (who == 2) { lean[0] += (jig - lean[0]) * .5; lean[1] += (-jig - lean[1]) * .5; } else lean[who] += (jig - lean[who]) * .5; }   // the board is never quite square: folded together the two errors cancel
            ++shots; shopMin += .15;
        }
        return took;
    }
    // Gap along the closed joint, metres, held at the middle
    Vec light() const { Vec H(NE); for (int i = 0; i < NE; ++i) H[i] = edge[0][i] + edge[1][i]; const Line l = settle(X, H, 0, NE - 1, TOP_L / 2); for (int i = 0; i < NE; ++i) H[i] = std::max(0., l.y(X[i]) - H[i]); return H; }
    double wedgeGap(double t = .0045) const { return std::fabs(lean[0] + lean[1]) * t; }                             // open on one face if the edges are not square to each other

    // ---------- 4. pressing the seam shut ----------
    // The two leaves lie edge to edge between two rows of tacks with a strip under the seam, like a low tent. Pressing the tent flat squeezes the seam.
    // Drive the second row while the tent is up. Driven with the leaves flat, the tacks give no squeeze at all.
    // The figure is only a guide. It takes each leaf as a thin line. A tilted leaf of real thickness meets an upright tack with its top corner, and then a low strip gains little (slack() below), so the dry rehearsal decides.
    static constexpr double GIVE = .5;                                     // ESTIMATE: share of the squeeze that is left after the tacks lean
    static double slack(double strip, double t, double w = .200) { return strip * strip / (2 * w) - t * strip / w; }  // metres each leaf is pushed in by a perfectly upright, rigid tack. Below zero it is loose
    static constexpr double GLUE_OK = 1e-4;                                // ESTIMATE: widest gap a wood glue still bridges. The Wood Handbook's 0.08 to 0.15 mm is for stiff structural adhesives, not for these
    struct Seam { bool tried = false, glued = false, popped = false, stuck = false, crushed = false; double squeeze = 0, gap = 0, bond = 0, step = 0; Vec left; } seam;
    static double tent(double strip, double w = .200) { return spruce().ER * strip * strip / (2 * w * w) * GIVE; }                                                          // pressure on the seam, Pa
    static double buckles(double t, double w = .200, bool held = true) { const double k = held ? 2.046 : 1, span = held ? w : 2 * w; return k * PI * PI * spruce().ER * t * t / (12 * span * span); }   // Euler: the plates pop up above this. Held down at the seam, each leaf is half the span and fixed at one end
    // Pressure per metre of hollow: each leaf bends edgewise like a deep beam, and mostly it shears
    static double toClose(double hollow, double t, double L = TOP_L, double w = .200) { const auto& s = spruce(); const double I = t * w * w * w / 12, A = t * w, q = 5 * L * L * L * L / (384 * s.EL * I) + L * L / (8 * .83 * s.GLR * A); return hollow / 2 / q / t; }
    void press(double strip, bool paper, bool weight, bool glue, double t = .0045) {
        Seam m; m.tried = true; m.glued = glue; m.squeeze = tent(strip); m.crushed = strip > .0105; const double lim = buckles(t, .2, weight); if (m.squeeze > lim) { m.popped = !weight; m.squeeze = lim; } if (m.popped) m.step = 6e-4;
        const Vec g = light(); double hi = 0; for (double v : g) hi = std::max(hi, v); m.gap = hi; const double need = toClose(hi, t), f = need > 0 ? std::max(0., 1 - m.squeeze / need) : 0; m.left = g; double ok = 0;
        for (double& v : m.left) { v = v * f + wedgeGap(t) * .5 + (m.popped ? 2.6e-4 : 0); ok += v < GLUE_OK ? 1 : std::max(0., 1 - (v - GLUE_OK) / GLUE_OK); } m.bond = ok / NE; m.stuck = glue && !paper; shopMin += glue ? 45 : 5; seam = m;           // bench time only: the glue then dries overnight
    }
    void reopen() { seam = {}; for (auto& e : edge) for (int i = 0; i < NE; ++i) e[i] += 5e-5 * std::sin(23 * X[i] / TOP_L + 2 * (&e - edge)); shopMin += 15; }

    // ---------- 5. sawing the outline ----------
    static constexpr int RIM = 120;
    Vec margin; bool tore = false; int toreAt = -1; double toreIn = 0; double topT = .0031;
    static double rimX(int i) { return outline()[4 * i]; } static double rimY(int i) { return outline()[4 * i + 1]; }                                                         // every second outline point
    // Slope of the outline against the grain: 0 runs with it, 1 straight across
    static double crossing(int i) { const int a = (i + RIM - 1) % RIM, b = (i + 1) % RIM; const double dx = rimX(b) - rimX(a), dy = rimY(b) - rimY(a); return std::fabs(dx) / std::hypot(dx, dy); }
    // +1 when sawing onward round the outline goes from wide to narrow, so the fibres ahead run out into the waste
    static int downhill(int i) { const int a = (i + RIM - 1) % RIM, b = (i + 1) % RIM; const double d = std::fabs(rimX(b)) - std::fabs(rimX(a)); return std::fabs(d) < 1e-4 ? 0 : d < 0 ? 1 : -1; }
    static double pry(double t, double force) { return 3 * force / (t * t); }                                       // bending across the grain beside an unsupported kerf, load spread at 45 degrees, Pa
    static constexpr double DRAG[3] = {4, 10, 16};                          // ESTIMATE: newtons a pull saw presses on the plate, light to hard
    static constexpr double LIFT = .0016;                                  // ESTIMATE: how far fibres lift ahead of the saw going uphill at 45 degrees
    double sawRim(int i, double out, int dir, bool held, int press) {       // returns the wood really left outside the line
        i = (i % RIM + RIM) % RIM; if (tore) return margin[i]; const double c = crossing(i), up = dir * downhill(i) < 0 ? 1 : 0; double m = std::clamp(out, -.03, .03) - up * LIFT * 2 * c * std::sqrt(std::max(0., 1 - c * c)) * (press == 2 ? 1.5 : 1);
        if (!held && pry(topT, DRAG[press]) > spruce().tensPerp) { toreIn = .02 + .05 * c; if (c > .5 && out < .012) { tore = true; toreAt = i; m = -toreIn; } else m -= .003; }
        if (margin[i] < -.5) shopMin += .12; margin[i] = margin[i] < -.5 ? m : std::min(margin[i], m); return margin[i];
    }
    bool freed() const { for (double m : margin) if (m < -.5) return false; return true; }
    double least() const { double q = 1; for (double m : margin) if (m > -.5) q = std::min(q, m); return q; }
    double most() const { double q = -1; for (double m : margin) if (m > -.5) q = std::max(q, m); return q; }

    // ---------- 6. the soundhole ----------
    static constexpr double PASS = 3e-4;                                   // ESTIMATE: depth of one careful turn of the cutter
    static constexpr double SCORE = 5e-4;                                  // ESTIMATE: a score this deep on the far face stops the fibres tearing there
    double hole[2] = {0, 0}, burst = 0; bool out = false;
    void turn(int f, int n = 1, double t = .0031) { for (int i = 0; i < n && !out; ++i) { hole[f] += PASS; shopMin += .25; if (hole[0] + hole[1] >= t) { out = true; const double o = hole[1 - f]; burst = o >= SCORE ? 0 : .003 * (1 - o / SCORE); } } }

    // ---------- 7. the sides ----------
    int NP = 61; Vec prof[2]; bool flipped = false, turned = false, taped = false, marked = false; int laid = 0;                          // depth of each side from its straight top edge
    static double sAt(int i) { return sideProfile()[4 * i]; } static double doneAt(int i) { return sideProfile()[4 * i + 2]; } static double lineAt(int i) { return sideProfile()[4 * i + 3]; }
    bool mirrored() const { return flipped && !turned; }                   // opened like a book: turned over about the long edge, same end first
    void lay(int f) { if (f == 0) flipped = !flipped; if (f == 1) turned = !turned; if (f == 2) taped = !taped; if (f == 3) marked = true; ++laid; }
    void sawSide(double s0, double d0, double s1, double d1) { if (s1 < s0) { std::swap(s0, s1); std::swap(d0, d1); } if (s1 - s0 < .02) return; for (int k = 0; k < (taped ? 2 : 1); ++k) for (int i = 0; i < NP; ++i) { const double s = sAt(i); if (s < s0 - 1e-3 || s > s1 + 1e-3) continue; prof[k][i] = std::min(prof[k][i], d0 + (d1 - d0) * (s - s0) / (s1 - s0) + 2e-4 * bell()); } shopMin += 60 * (s1 - s0) * .12 + .5; }
    void planeSide(double s, double cut) { for (int k = 0; k < (taped ? 2 : 1); ++k) for (int i = 0; i < NP; ++i) { const double u = (sAt(i) - s) / .05; if (std::fabs(u) < 1 && prof[k][i] > lineAt(i)) prof[k][i] = std::max(lineAt(i), prof[k][i] - cut * (1 - u * u)); } shopMin += .005; }
    void copySide() { if (taped) return; for (int i = 0; i < NP; ++i) prof[1][i] = prof[0][i] + 3e-4 * bell(); shopMin += 15; }
    double spare(int k, bool least) const { double q = least ? 1 : -1; for (int i = 0; i < NP; ++i) { const double v = prof[k][i] - doneAt(i); q = least ? std::min(q, v) : std::max(q, v); } return q; }
    bool sided() const { return spare(0, false) < .012 && spare(1, false) < .012; }

    // ---------- mentor and grade ----------
    std::vector<Advice> mentor() const {
        std::vector<Advice> v; char t[400]; auto say = [&](int s, const char* why, const char* fix) { v.push_back({s, t, why, fix, -1}); };
        if (rounds && !sawnBolt && lost > .004) { snprintf(t, sizeof t, "The split ran %.0f mm off to the thin side.", lost * 1e3); say(1, "The thinner half bends more easily, so the crack steers toward it.", "Set the blade on the middle of whatever is left. Halve it, then halve the halves."); }
        if (riven && !piece[0].strokes && room() < THIN + .002) { const bool no = room() < THIN; snprintf(t, sizeof t, no ? "This board is only %.1f mm thick." : "This board is %.1f mm thick. That is tight.", room() * 1e3); say(no ? 2 : 1, no ? "Two leaves of 3.4 mm and a 1.2 mm saw cut need more than 8 mm, before the saw wanders at all." : "Two leaves and the saw cut fit, but only if the saw hardly wanders.", no ? "Undo and split nearer the middle, or take a new bolt. This one can become braces." : "Turn the board often when you saw, or undo and split nearer the middle."); }
        if (rounds && ring > .175) { snprintf(t, sizeof t, "The rings lean %.0f degrees in this board.", ring * 57.3); say(1, (std::string("A plate this far off the quarter keeps ") + std::to_string(int(100 * across(spruce(), ring))) + "% of its stiffness across the grain.").c_str(), "Lay the blade along a ray, square to the rings."); }
        if (sawnBolt && std::fabs(runout(0)) > .0175) { snprintf(t, sizeof t, "The fibres dive through this board at 1 in %.0f.", 1 / std::tan(std::fabs(runout(0)))); say(1, "You could not see it on the sawn face. It costs strength at the bridge, and the two halves of the top will shine differently.", "Split the bolt instead. The split shows you the fibre and follows it."); }
        for (int p = 0; p < 2; ++p) { const auto& q = piece[p]; if (q.pinched) { snprintf(t, sizeof t, "The kerf is closing on your saw."); say(1, "Sawing lets go of old stress in the board, and the halves lean together.", "Tap a thin wedge into the top of the kerf."); }
            if (worstDrift(p) > .0013 && !q.apart()) { snprintf(t, sizeof t, "The cut has wandered %.1f mm on the side you cannot see.", worstDrift(p) * 1e3); say(1, "You sawed past the far corner, and the hidden end of the saw went its own way.", "Turn the board round. Saw only down a line you can see."); }
            if (q.apart() && std::min(clean(p, 0), clean(p, 1)) < NEED[p]) { snprintf(t, sizeof t, "One leaf cleans up to only %.1f mm.", std::max(0., std::min(clean(p, 0), clean(p, 1))) * 1e3); say(2, p ? "A side needs about 2.1 mm after planing." : "A steel-string top needs about 3 mm after planing.", "Undo, turn the board more often, or start from a thicker board."); } }
        if (seam.tried) { if (seam.popped) { snprintf(t, sizeof t, "The seam popped up like a tent."); say(2, "The squeeze is stronger than the plates can hold flat by themselves.", "Lay paper and a straight caul over the seam, and put weight on it."); } if (seam.stuck) { snprintf(t, sizeof t, "The top is glued to the board."); say(2, "Glue squeezed out below the seam.", "Undo, and put greaseproof paper under the seam and over it."); }
            if (seam.crushed) { snprintf(t, sizeof t, "That is a tall tent."); say(1, "The builders we read use about 6 mm. A taller tent squeezes harder until the tacks lean over, and we cannot calculate when that happens.", "Rehearse it dry. If the tacks stay upright and the seam lies flat, keep it."); } if (seam.bond < .97 && !seam.popped) { snprintf(t, sizeof t, "%.0f%% of the seam touches.", seam.bond * 100); say(seam.glued ? 2 : 1, "Clamping does not close a badly shot joint. The leaves are far too stiff edgewise.", "Go back to the plane and the window."); } }
        if (tore) { snprintf(t, sizeof t, "The plate split %.0f mm in from the edge.", toreIn * 1e3); say(2, "Hanging in the air, the waste bent the plate across the grain, and thin spruce has little strength that way.", "Keep both sides of the cut on a board, and saw lightly."); } else if (least() < 0) { snprintf(t, sizeof t, "The saw is %.1f mm inside the guitar.", -least() * 1e3); say(2, "What you saw off here cannot be put back.", "Undo. Stay 3 to 5 mm outside the line."); } else if (freed() && least() < .0015) { snprintf(t, sizeof t, "Only %.1f mm is left outside the line in one place.", least() * 1e3); say(1, "The rim never lands exactly on the drawing. The overhang is what forgives it.", "Leave 3 to 5 mm."); }
        if (out && burst > 0) { snprintf(t, sizeof t, "The far face of the soundhole tore out."); say(2, "The last fibres had nothing behind them where the cutter runs across the grain.", "Score one face, turn the plate over, and finish from the other."); }
        if (laid && taped && !mirrored()) { snprintf(t, sizeof t, "You are about to make two of the same side."); say(2, turned ? "The second leaf has its tail where the first has its neck, so the figure does not mirror and the taper runs backwards." : "Both leaves lie the same way up. Shaped together like this they are both left sides.", "Fold them like a closed book: turn one leaf over about its long edge, keeping the neck ends together."); }
        for (int k = 0; k < 2; ++k) if (spare(k, true) < 0) { int w = 0; for (int i = 0; i < NP; ++i) if (prof[k][i] - doneAt(i) < prof[k][w] - doneAt(w)) w = i; snprintf(t, sizeof t, "The side is %.1f mm too shallow, %.0f mm from the neck.", -spare(k, true) * 1e3, sAt(w) * 1e3); say(2, "The back is a dome, and the waist sits near its middle where it is highest. The edge of the side has to rise there too.", "Undo. Saw to the curved line, never a straight taper."); break; }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    Bench::Grade grade() const {
        std::vector<std::pair<std::string, bool>> c; double g = 0; for (double v : light()) g = std::max(g, v);
        c.push_back({"Split on the quarter, runout under 1 in 57 at the seam", riven && ring <= .175 && std::fabs(runout(0)) < .0175}); c.push_back({"Both leaves of the top clean up to 3.4 mm", piece[0].apart() && std::min(clean(0, 0), clean(0, 1)) >= NEED[0]});
        c.push_back({"Seam closed along its whole length", seam.glued && !seam.popped && !seam.stuck && seam.bond >= .97}); c.push_back({"Clean soundhole", out && burst == 0}); c.push_back({"Outline 1.5 to 7 mm outside the line, nothing torn", freed() && !tore && least() >= .0015 && most() <= .007});
        c.push_back({"A true pair of sides, 3 to 7 mm to spare", piece[1].apart() && std::min(clean(1, 0), clean(1, 1)) >= NEED[1] && mirrored() && sided() && std::min(spare(0, true), spare(1, true)) >= .003 && std::max(spare(0, false), spare(1, false)) <= .007});
        int n = 0; while (n < (int)c.size() && c[n].second) ++n; static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}}; const int l = n >= 6 ? 3 : n >= 5 ? 2 : n >= 3 ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
    }
};
}
