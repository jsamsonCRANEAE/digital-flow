// The rosette: two scored circles, a channel cleared by hand, a wooden ring made to fit it, the race against wet glue, and the levelling.
// Engine-independent C++17, metres, newtons and radians. Every constant says where it comes from: S a page we opened, S-snip seen only in a search extract, C calculated here, E our own estimate.
// The laws, their sources and the test table are in docs/stations/rosette.md.
#pragma once
#include "Station.h"
#include <array>
#include <cmath>
#include <cstdio>
namespace kobo {

class Rosette {
public:
    static constexpr int NA = 72, NR = 5;                                  // 72 sectors of 5 degrees, and five floor cells of 2 mm across the channel
    static constexpr double PI = 3.14159265358979, MMM = 1e-3;
    static constexpr double RI = .055, RO = .065;                          // the channel, E as a design: the ring of blender/guitar.py
    static constexpr double STRIP = .508e-3, TALL = 2.38e-3;               // purfling strip 0.020 by 3/32 inch, S-snip (parts list)
    static constexpr double LEAF = 3e-3, W0 = 8.05e-3;                     // walnut leaf, and the ring as cut between 55.95 and 64.0 mm, C
    static constexpr double J_SPRUCE = 2270;                               // Janka hardness of Sitka, N, woods.json
    enum Tool { CIRCLE, CLEAR, RING, INLAY, FLUSH };
    enum Leveller { PLANE, SCRAPER, BLOCK, PAD };
    using Row = std::array<double, NA>;

    // The woods a ring can be cut from. Hardness from woods.json. Strength across the grain: walnut 4.8 MPa from the Wood Handbook (strength.json), the others E, scaled from walnut by density
    struct Wood { const char *id, *name; double janka, sigma; };
    static const Wood& woodAt(int i) { static const Wood w[] = {{"walnut", "Walnut", 4490, 4.8e6}, {"koa", "Koa", 5180, 4.8e6}, {"maple", "Maple", 6450, 5.5e6}, {"rosewood", "Rosewood", 10440, 6.7e6}}; return w[std::clamp(i, 0, 3)]; }

    // ---------- the laws, each one alone so that each can be tested ----------
    static double phi(int k) { return (k + .5) * 2 * PI / NA; }            // from 12 o'clock, clockwise as you look at the show face
    // One pass of the blade. E: 0.40 mm in spruce at a steady hand, less in harder wood, less as the groove deepens. At P 0.75 it is the 0.3 mm of Cut::PASS
    static double bite(double c, double P, double edge, double janka) { return .40e-3 * P * edge / std::sqrt(janka / J_SPRUCE) / (1 + c / 2e-3); }
    // Which way the fibres pull the blade: above 0 they lead it out of the circle. C, a straight fibre meeting a circle
    static double lead(double a, int dir) { return -dir * std::sin(2 * a); }
    // Out into wood that stays, or not. In the channel the waste lies between the circles. In the leaf the ring lies there, so both rules turn round
    static bool against(int wall, double a, int dir, bool leaf = false) { const double l = lead(a, dir) * (leaf ? -1 : 1); return wall ? l > 1e-9 : l < -1e-9; }
    static double drift(double a, double P, double c, double edge) { const double s = std::sin(a); return std::min(1.5e-3, .30e-3 * P * P * s * s * (1 - std::min(1., c / .5e-3)) * (2 - edge)); }   // E for the size: a groove 0.5 mm deep guides the blade
    static double chip(double dc, double a, bool shellac) { const double c = std::cos(a); return .8 * std::max(0., dc - .5e-3) / .5 * c * c * (shellac ? .5 : 1); }                                // E: a pass over 0.5 mm splinters the edge where it crosses the grain. Shellac halves it
    static double wedge(double c) { return std::min(.5e-3, c * std::tan(15 * PI / 180)); }                                // C from a 15 degree bevel (E) and a 0.5 mm blade: the bevel pushes against the wall that stays
    static double wear(double P, double laps, bool pinned) { return .010e-3 * P * laps * (pinned ? .1 : 1); }             // E: a pin that turns in soft spruce wears its hole. In the board it hardly does
    static double dive(double L, double b, double a, double rho, int dir) { return dir * rho > 0 ? std::min(L, .020) * std::tan(std::fabs(rho)) * std::fabs(std::sin(a)) * std::clamp((b - .1e-3) / .3e-3, 0., 1.) : 0; }   // C: a split runs along the fibre. E: 20 mm before the chip breaks, and a shaving of 0.1 mm bends instead of splitting
    static double tearOf(double floor, double score, double a) { const double c = std::cos(a); return std::min(3e-3, 4 * std::max(0., floor - score - .1e-3)) * c * c; }        // E for the 4: fibres that were not cut through pull out of the face
    static double play(double w, int strips, double wide = 0) { return RO - RI + wide - strips * STRIP - w; }             // C
    static double snaps(double w, double t, double sigma) { return sigma * w * t * t / (6 * .060); }                       // C: force on a 60 mm arm that breaks the ring across its short grain
    static double strain(int together, double r = RI) { return together * STRIP / (2 * r); }                              // C: bending strips dry
    static double swell(double clock) { return .20e-3 * (1 - std::exp(-clock / 60)); }                                     // C on E: four strips, the ring's edges and the walls. The 60 s is E, held by one builder who waits a minute for the most swelling (S)
    static constexpr double STIFF = 11.3e6, PUSH = 400, CRACKS = 1500;     // N per metre of interference, C on E. What a person leaning on a block gives, E. Where the spruce under the ring cracks, E
    static constexpr double JAM = PUSH / STIFF;                                // C: PUSH / STIFF
    static double jamsAt(double C) { const double q = (C + JAM) / .20e-3; return q >= 1 ? 1e9 : q <= 0 ? 0 : -60 * std::log(1 - q); }   // seconds until it will not move any more
    static double skin(double clock) { return std::clamp(1 - (clock - 300) / 300, 0., 1.); }                              // S: the glue should be closed within 4 to 6 minutes. E for the slope
    static double damp(double hours) { return .08e-3 * std::exp(-hours / 16); }                                            // C for 0.08 mm of water soaked in, E for the 16 hours: what will still sink away
    static double effective(double T, double left, double beta) { return T * std::cbrt(beta + (1 - beta) * std::pow(1 - left / T, 3)); }   // C, for the top bench: stiffness of the band as a thickness
    static double stress(double T, double left, double beta) { return 1 / (1 - (1 - beta) * left / T); }                   // C, for ageing
    // The levelling tools. How far each gives and sinks into spruce, and what it takes from the ring in one stroke. All E: no measurement found
    static double give(int tool) { return tool == SCRAPER ? .025e-3 : tool == BLOCK ? .008e-3 : .120e-3; }
    static double takes(int tool) { return tool == SCRAPER ? .010e-3 : .003e-3; }
    // One stroke. h: how far the ring stands above the spruce, below 0 if it lies in a dish. s: spruce lost from the show face
    static void plane(double& h, double& s, double iron) { if (h >= 0) { s += std::max(0., iron - h); h = std::max(0., h - iron); } else { s += iron; h = std::min(0., h + iron); } }   // C: a flat sole rides on whatever is higher
    static void rub(int tool, double& h, double& s, double janka) { const double H = janka / J_SPRUCE, u = std::clamp(1 - h / give(tool), 0., 1.), r = takes(tool); h -= r * ((1 - u) - H * u); s += r * H * u; }          // C on E: pressure shared between hard ring and soft spruce

    // ---------- the state ----------
    unsigned seed; double shopMin = 0;
    double rho = .010, T0 = 4.5e-3, chisel = 1, iron = 1;                  // fibre slope in the plate, its thickness, and the edges from the sharpening bench
    // circle
    std::array<Row, 2> c{}, scar{}, tear{};                                // [inner wall, outer wall]: depth of the score, marks beside the line, torn wall
    double slop = 0; int pinned = 0, shellac = 0, wall = 1, face = 1, cause = 0; std::array<int, 2> wide{};   // face +1: the flat of the blade looks outward. wide: a wall cut half a millimetre wider for one more strip
    // clear
    std::array<double, NA * NR> d{}; int lastDir = 0, filled = 0;          // filled: how often the channel was filled with spruce and cut again
    // ring
    int wood = 0, taped = 0, free = 0, out = 0, strips = 0, in = 0, tried = 0, broken = 0, snapped = 0, pale = 0, rings = 0; std::array<Row, 2> rc{}, nick{}; double leaf = LEAF, w = W0, felt = 0;   // broken: 0 whole, 1 at 12 o'clock, 2 at 6. pale: every second strip is pale maple
    // inlay
    double clock = 0, slack = 0, down = 0, closed = 0, crackAt = 0; int rehearsed = 0, placed = 0, paper = 0, jammed = 0, home = 0, bars = 0, cracked = 0, glued = 0, pulled = 0, stuck = 0; Row wet{};
    // flush
    double hours = 0; Row h{}, s{}, notch{};
    double run = 0, ride = -1, came = 0; int prevK = -1, prevDir = 0;                           // the stroke that is under way. Not saved: a save is made between strokes

    explicit Rosette(unsigned sd = 1) : seed(sd) { rho = sd % 2 ? .010 : -.010; }   // E: sawn tops commonly run out a little. Which way is for the player to find out
    // Every field once, in one order. New fields go at the end, and 0 must mean "as it was before"
    template <class IO> void io(IO& o) {
        o.n(seed); o.d(shopMin); o.d(rho); o.d(T0); o.d(chisel); o.d(iron); for (auto* q : {&c, &scar, &tear}) for (auto& r : *q) for (double& v : r) o.d(v);
        o.d(slop); o.n(pinned); o.n(shellac); o.n(wall); o.n(face); o.n(cause); for (int& v : wide) o.n(v); for (double& v : d) o.d(v); o.n(lastDir); o.n(filled);
        for (int* v : {&wood, &taped, &free, &out, &strips, &in, &tried, &broken, &snapped, &pale, &rings}) o.n(*v); for (auto* q : {&rc, &nick}) for (auto& r : *q) for (double& v : r) o.d(v); o.d(leaf); o.d(w); o.d(felt);
        for (double* v : {&clock, &slack, &down, &closed, &crackAt}) o.d(*v); for (int* v : {&rehearsed, &placed, &paper, &jammed, &home, &bars, &cracked, &glued, &pulled, &stuck}) o.n(*v); for (double& v : wet) o.d(v);
        o.d(hours); for (auto* q : {&h, &s, &notch}) for (double& v : *q) o.d(v);
    }
    // A save that was cut off gives zeros. Zeros that make no sense become a fresh value again
    void mend() { if (!(T0 > 1e-3)) T0 = 4.5e-3; if (!(chisel > .1)) chisel = 1; if (!(iron > .1)) iron = 1; if (!face) face = 1; if (!(leaf > 0)) leaf = LEAF; if (!(w > 0)) w = W0; wood = std::clamp(wood, 0, 3); wall = wall ? 1 : 0; strips = std::clamp(strips, 0, 7); if (glued && !(hours > 0)) { hours = 24; reglue(); } }

    bool fresh() const { return !shopMin; }
    void inputs(double slope, double thick, double chi, double pla) { chisel = std::clamp(chi, .5, 1.); iron = std::clamp(pla, .5, 1.); if (!fresh()) return; if (slope) rho = slope; if (thick > 1e-3) T0 = thick; }

    // ---------- walking round ----------
    static double turn(double a0, double a1) { return std::remainder(a1 - a0, 2 * PI); }
    // Every sector whose middle the hand passes, in order: f(sector, direction, travel so far)
    template <class F> static void walk(double a0, double a1, F f) {
        const double da = turn(a0, a1), q = 2 * PI / NA, u0 = a0 / q - .5, u1 = u0 + da / q; auto at = [](int k) { return ((k % NA) + NA) % NA; };
        if (da > 0) for (int k = (int)std::floor(u0) + 1; k <= (int)std::floor(u1); ++k) f(at(k), 1, (k - u0) * q); else for (int k = (int)std::ceil(u0) - 1; k >= (int)std::ceil(u1); --k) f(at(k), -1, (u0 - k) * q);
    }
    static int sector(double a) { return std::clamp(int(std::floor((a - 2 * PI * std::floor(a / 2 / PI)) / (2 * PI) * NA)), 0, NA - 1); }
    void lift() { run = 0; prevK = -1; prevDir = 0; ride = -1; came = 0; }                      // the hand comes off the work
    void heading(int dir) { if (dir != prevDir) { run = 0; prevDir = dir; } }

    // ---------- 1. the circles ----------
    double ro() const { return RO + wide[1] * STRIP; } double ri() const { return RI - wide[0] * STRIP; } double wider() const { return (wide[0] + wide[1]) * STRIP; }
    static int rightFace(int wall, bool leaf) { return (wall == 1) != leaf ? 1 : -1; }                                     // the flat goes toward the wood that stays
    void drivePin() { if (!pinned) { pinned = 1; shopMin += 5; } }
    void wipe() { if (!shellac) { shellac = 1; shopMin += 4; } }
    void choose(int q) { if (q != wall) { wall = q ? 1 : 0; shopMin += 2; } }
    void flip() { face = -face; shopMin += 1; }
    // The arm swings from a0 to a1. Returns the tug the hand feels: 1 is a drift of 0.3 mm. A mark is only made after 5 degrees of travel, so a hand that lifts at the first tug has lost nothing
    double swing(double a0, double a1, double P, bool leaf_ = false) {
        const double da = turn(a0, a1); if (!da) return 0; const int dir = da > 0 ? 1 : -1; heading(dir); const bool blunt = face != rightFace(wall, leaf_); const double J = leaf_ ? woodAt(wood).janka : J_SPRUCE, lim = leaf_ ? leaf : T0;
        auto& C = leaf_ ? rc[wall] : c[wall]; auto& M = leaf_ ? nick[wall] : scar[wall];
        walk(a0, a1, [&](int k, int dr, double t) { if (k == prevK) return; prevK = k; const double a = phi(k); const bool off = against(wall, a, dr, leaf_) && run + t >= 5 * PI / 180 - 1e-9;
            const double groove = came; came = C[k];                                                                        // a blade that comes out of a groove keeps its line over a short gap
            for (int n = 0; n < (leaf_ ? 3 : 1); ++n) { const double dc = bite(C[k], P, 1, J), dr_ = off ? drift(a, P, std::max(C[k], groove), 1) : 0, ch = chip(dc, a, !leaf_ && shellac); C[k] = std::min(lim, C[k] + dc);
                auto hurt = [&](double v, int why) { if (v <= M[k]) return; if (v >= hi(M)) cause = why; M[k] = v; }; hurt(dr_, 1); hurt(ch, 2); if (blunt) hurt(wedge(C[k]), 3); }      // the worst mark says what went wrong
            if (!leaf_) slop += wear(P, 1. / NA, pinned); shopMin += (leaf_ ? 1.5 : .5) / NA; });
        run += std::fabs(da); const int k = sector(a1 + dir * PI / NA); return against(wall, a1, dir, leaf_) ? drift(a1, P, std::max(C[k], came), 1) / .3e-3 : 0;       // felt for the wood just ahead of the blade
    }
    // The quarter that needs the knife most, swung the way the grain wants it: from[0] to from[1], radians
    std::array<double, 2> quarter(bool leaf_ = false) const {
        const auto& C = leaf_ ? rc[wall] : c[wall]; int best = 0; double low = 1; for (int q = 0; q < 4; ++q) { double m = 1; for (int k = q * NA / 4; k < (q + 1) * NA / 4; ++k) m = std::min(m, C[k]); if (m < low - 1e-6) { low = m; best = q; } }
        const double a = best * PI / 2, b = a + PI / 2; return against(wall, a + PI / 4, 1, leaf_) ? std::array<double, 2>{b, a} : std::array<double, 2>{a, b};
    }
    double mark(int q, int k) const { return scar[q][k] + slop / 2; }      // the worn pin hole adds to every circle
    void widen(int q) { if (glued || wide[q]) return; wide[q] = 1; for (int k = 0; k < NA; ++k) { scar[q][k] = std::max(0., scar[q][k] - STRIP); tear[q][k] = std::max(0., tear[q][k] - STRIP); c[q][k] = 0; } wall = q; in = 0; shopMin += 4; }   // the honest rescue for a mark: cut the wall away, and lay one strip more

    // ---------- 2. the channel ----------
    int track(double r) const { return r >= (ri() + ro()) / 2 ? NR - 3 : 0; }                  // a 6 mm chisel covers three cells. It leans on one wall or on the other, and the two paths overlap in the middle
    static constexpr double SINK = .05e-3;                                 // E: once it is under way, the chisel rides on the floor it has just cut and goes deeper by at most 1 in 100. So where a lap closes on its own beginning it runs out, and does not cut twice
    // The chisel goes from a0 to a1 at radius r. Its edge is straight, so it takes its shaving from the highest wood under it. Returns how far the split dives at the hand, m
    // to above 0: the hand skims, and stops cutting where the floor is already that deep. That is how one even layer is taken off all round
    double clear(double r, double a0, double a1, double b, double to_ = 0) {
        const double da = turn(a0, a1); if (!da || glued) return 0; const int dir = da > 0 ? 1 : -1; heading(dir); lastDir = dir; const int i0 = track(r); const double R = (RI + RO) / 2; b *= chisel;
        auto L = [&](double t) { return std::fmod((run + t) * R, .020); };                                               // the chip breaks after 20 mm, and the next one starts at nothing
        walk(a0, a1, [&](int k, int dr, double t) { if (k == prevK) return; prevK = k; const double a = phi(k); double top = 1; for (int i = i0; i < i0 + 3; ++i) top = std::min(top, d[k * NR + i]);
            const double cut = to_ > 0 ? std::clamp(to_ - top, 0., b) : b; ride = ride < 0 ? top + cut : std::min(top + cut, ride + SINK); const double to = std::min(T0, ride + dive(L(t), cut, a, rho, dr)); for (int i = i0; i < i0 + 3; ++i) d[k * NR + i] = std::max(d[k * NR + i], to);
            if (i0 == 0) tear[0][k] = std::max(tear[0][k], tearOf(d[k * NR], c[0][k], a)); if (i0 + 3 == NR) tear[1][k] = std::max(tear[1][k], tearOf(d[k * NR + NR - 1], c[1][k], a)); shopMin += .034; });
        run += std::fabs(da); in = 0; return dive(L(0), b, a1, rho, dir);
    }
    int combs() const { return rho > 0 ? -1 : 1; }                          // the way round that does not dig. One and the same on both halves, because the halves are mirrored (C)
    double seat() const { auto v = d; std::nth_element(v.begin(), v.begin() + v.size() / 10, v.end()); return v[v.size() / 10]; }     // the ring stands on the high spots
    double floorAt(int k) const { double m = 0; for (int i = 0; i < NR; ++i) m += d[k * NR + i] / NR; return m; }
    double bed(int k, double st) const { return std::clamp(1 - (floorAt(k) - st - .1e-3) / .2e-3, 0., 1.); }               // glue bridges 0.1 mm, as Cut::GLUE_OK, E
    double dmin() const { return *std::min_element(d.begin(), d.end()); } double dmax() const { return *std::max_element(d.begin(), d.end()); }
    static double lo(const Row& r) { return *std::min_element(r.begin(), r.end()); } static double hi(const Row& r) { return *std::max_element(r.begin(), r.end()); }
    double gauge(double a, double r) const { const double v = d[sector(a) * NR + std::clamp(int((r - ri()) / .002), 0, NR - 1)]; return std::round(v / .05e-3) * .05e-3; }      // E: the scale on the brass foot reads to 0.05 mm
    bool open() const { return dmin() >= 1.0e-3; }                         // deep enough to lay strips in
    void refill() { d.fill(0); c = {}; if (glued) { newRing(); strips = 0; wet.fill(0); clock = down = closed = hours = 0; placed = paper = jammed = home = bars = cracked = glued = stuck = 0; h.fill(0); s.fill(0); notch.fill(0); } in = 0; strips = 0; ++filled; shopMin += 30; lastDir = 0; }   // a thin ring of spruce glued into the channel, and an overnight wait

    // ---------- 3. the ring ----------
    void pickWood(int q) { q = std::clamp(q, 0, 3); if (q != wood && !hi(rc[0]) && !hi(rc[1])) wood = q; }
    double ringDepth() const { return std::min(lo(rc[0]), lo(rc[1])); }
    void tape() { if (!taped) { taped = 1; shopMin += 4; } }
    void planeLeaf(double set) { if (!taped || out) return; leaf = std::max(.4e-3, leaf - set * iron); shopMin += .3; if (leaf <= ringDepth()) free = 1; }
    void takeOut() { if (free && !out) { out = 1; shopMin += 1; } }
    int need() const { return 4 + wide[0] + wide[1]; }
    // Strips are bent in dry, one or two at a time. Cold dry wood breaks at 0.75 to 1.0 percent of strain (bending_physics.json, S-snip there); where in that range is this wood's own affair
    static double breaksAt(unsigned sd, int n) { const double q = std::fabs(std::sin(sd * 12.9898 + n * 78.233) * 43758.5453); return .0075 + .0025 * (q - std::floor(q)) * .66; }
    bool bend(int together) { if (!open() || strips >= need() + 1) return false; shopMin += 3; if (strain(together, ri()) > breaksAt(seed, snapped)) { ++snapped; return false; } strips = std::min(need() + 1, strips + together); in = 0; return true; }
    void unstrip() { if (strips > 0 && !glued) { --strips; in = 0; } }
    double fit() const { return play(w, strips, wider()); }
    void lower() { if (!out) return; in = 1; tried = 1; felt = fit(); shopMin += 1; }
    void raise() { in = 0; }
    void shave(double da, double P) { if (!out || in) return; w = std::max(5e-3, w - .05e-3 * P * std::fabs(da) / (2 * PI) * std::sqrt(4490 / woodAt(wood).janka)); tried = 0; shopMin += 1.2 * std::fabs(da) / (2 * PI); }   // E: one lap of 180 grit
    void breakAt(double a) { if (!broken) { broken = std::cos(a) > 0 ? 2 : 1; in = 0; } }                                   // it gives on the far side, where the grain runs straight across the band
    // Pulled up by one edge at angle a. pull 0 to 1 is a careless hand's 0.8 N (E). Returns the share of the force that breaks it
    double pull(double p, double a) { if (!out || broken) return 0; const double q = p * .8 / snaps(w, leaf, woodAt(wood).sigma); if (q >= 1) breakAt(a); return q; }
    // Pressed down while it does not fit. E: it takes 0.3 of a steady hand
    double force(double P, double a) { if (!in || broken || fit() >= 0) return 0; if (P > .3) breakAt(a); return P / .3; }
    double nickAt(int q, int k) const { return std::max(0., nick[q][k] - (W0 - w) / 2); }                                  // fitting shaves both edges and takes small nicks with it, E
    void newRing() { rc = {}; nick = {}; leaf = LEAF; w = W0; taped = free = out = in = tried = broken = 0; ++rings; shopMin += 25; }
    void turnRing() { if (broken == 2) broken = 1; }                       // put the break under the end of the fretboard, which hides 27 degrees each way at the outside and 21 in the middle (C)

    // ---------- 4. the glue ----------
    bool ready() const { return open() && out && strips >= need(); }
    double pace() const { return rehearsed ? 15 : 25; }                    // seconds for each of the five pieces, E
    double takesUp() const { return 20 + 5 * pace(); }                    // the whole glue-up without a pause: brush, two pairs of strips, ring, paper, press
    void rehearse() { if (!rehearsed) { rehearsed = 1; shopMin += 4; } }
    void brush(double a0, double a1) { if (!ready() || home || glued) return; walk(a0, a1, [&](int k, int, double) { if (k == prevK) return; prevK = k; wet[k] = 1; clock += 20. / NA; }); slack = 0; in = 0; }        // E: 20 s for one lap of the brush
    double wetted() const { double m = 0; for (double v : wet) m += v / NA; return m; }
    void idle(double dt) { if (clock > 0 && !home && !glued && !jammed && slack < 40) { const double q = std::min(dt, 40 - slack); slack += q; clock += q; } }       // real seconds count too, but never more than 40 between two moves, so that nobody loses a ring to a telephone
    void place() { if (!clock || placed >= 3 || glued) return; ++placed; clock += pace(); slack = 0; }                        // outer strips, inner strips, ring
    void lay() { if (placed == 3 && !paper && !home) { paper = 1; clock += pace(); slack = 0; } }
    double grip() const { return std::max(0., swell(clock) - fit()); }     // interference, m
    double force() const { return STIFF * grip(); }
    // Leaning on the block for dt seconds. The whole way down takes 2.5 of them and stands for one piece's time in the shop
    void press(double dt) { if (placed < 3 || home || jammed || glued) return; slack = 0; for (int n = std::max(1, (int)std::ceil(dt / .02)); n > 0; --n) { const double q = std::min(dt, 1.) / std::max(1, (int)std::ceil(dt / .02)) / 2.5; clock += pace() * q; const double i = grip(); if (i >= JAM) { jammed = 1; return; } down += q * (1 - i / JAM) * 1.0001; if (down >= 1 - 1e-6) { down = 1; home = 1; closed = clock; return; } } }
    bool hammer(double a) { if (!jammed || glued) return false; const bool bad = force() > CRACKS; if (bad) { cracked = 1; crackAt = a; } jammed = 0; down = 1; home = 1; closed = clock; return bad; }
    static constexpr double BAR = 207;                                     // C on E: a bowed ash bar 600 x 22 x 7 mm at 12 GPa pushes with its buckling load, pi^2 E I / L^2
    void bar() { if (home && !glued && bars < 6) ++bars; }
    double hold() const { return std::min(1., bars * BAR / 800); }         // E: no maker was found who says how hard a rosette is pressed
    void pullOut() { if (glued) return; placed = paper = jammed = home = bars = 0; clock = slack = down = closed = 0; wet.fill(0); tried = 0; ++pulled; shopMin += 15; }                                             // everything out while it is wet, wiped, and a day to dry
    double beta(int k, double st) const { if (jammed) return 0; if (cracked && std::fabs(turn(crackAt, phi(k))) < 20 * PI / 180) return 0; return wet[k] * bed(k, st) * skin(closed ? closed : clock) * hold(); }
    double line(int k) const { double m = 0; for (int q : {0, 1}) m = std::max(m, mark(q, k) + tear[q][k] + nickAt(q, k)); return std::max(0., fit() - .10e-3) / 2 + m; }   // E: half the swelling stays, because the glue sets while the wood is wide
    double sunkBy() const { return (1 - down) * seat(); }
    void reglue() { h.fill(std::max(TALL, leaf) - seat() + sunkBy()); }      // what stands highest: the strips, or a ring left thicker than they are tall
    void night() { if (glued || !(home || jammed)) return; glued = 1; hours = 24; reglue(); if (!paper) { stuck = 1; shopMin += 20; } }
    double ringTop() const { return leaf - seat() + sunkBy(); }            // where the ring itself ends, above the show face, before anything is levelled

    // ---------- 5. level ----------
    void wait(double to) { if (!glued || to <= hours) return; const double m = damp(hours) - damp(to); for (double& v : h) v -= m; hours = to; }                                                      // the water leaves, and the ring sinks with it
    double dry(int k) const { return h[k] - damp(hours); }                 // where it will end once it is dry
    // The plane in place: its flat sole is 40 mm wide and rides on the highest thing within 20 mm along the ring, so it does not dip into a low spot between high ones (C). to: a careful hand stops there, metres above the old show face
    static constexpr double FREELY = -1;
    void sole(int k, double set, double to) { double z = -1; for (int j = -4; j <= 4; ++j) { const int q = (k + j + NA) % NA; z = std::max(z, std::max(h[q], 0.) - s[q]); } z = std::max(z - set, to); const double zr = std::min(h[k] - s[k], z), zs = std::min(-s[k], z); s[k] = std::min(-zs, T0); h[k] = zr - zs; }
    // One even layer: down to the lowest place the hand means to reach in this lap. While anything stands above the spruce, that is never below the spruce
    double skim(double set, int n) const { double top = -1, low = 1, face = -1; for (int k = 0; k < NA; ++k) { top = std::max(top, h[k] - s[k]); low = std::min(low, h[k] - s[k]); face = std::max(face, -s[k]); } return top > face + 1e-6 ? std::max(top - n * set * iron, face) : std::max(face - set * iron, low); }
    int passes(int tool) const { return tool == PLANE ? high() > .25e-3 ? 4 : 1 : 4; }                                      // how many strokes one drag stands for: many while there is a lot to take, one at the end
    void work(int tool, int k, double set, int n, double to = FREELY) { if (tool == PLANE) sole(k, n * set * iron, to); else for (int i = 0; i < n; ++i) if (s[k] < T0) rub(tool, h[k], s[k], woodAt(wood).janka); shopMin += (tool == PLANE ? .5 : .3) * n / NA; }
    // The tool goes from one place to another on the show face, metres from the centre. n: how many strokes this one stands for. Returns true if a strip broke below the surface
    bool level(int tool, double x0, double y0, double x1, double y1, double set, int n, double to = FREELY) {
        if (!glued) return false; const double r0 = std::hypot(x0, y0), r1 = std::hypot(x1, y1), a0 = std::atan2(x0, y0), a1 = std::atan2(x1, y1), side = std::fabs(turn(a0, a1)) * (r0 + r1) / 2; if (std::min(r0, r1) > .085 || std::max(r0, r1) < .03) return false; bool chipped = false;
        if (r0 > .035 && r1 > .035 && side < .2) walk(a0, a1, [&](int k, int, double) { if (k == prevK) return; prevK = k; work(tool, k, set, n, to); });
        const double mid = (RI + RO) / 2; if (std::fabs(r1 - r0) > side && (r0 < mid) != (r1 < mid)) { const int k0 = sector(a1); for (int j = -2; j <= 2; ++j) { const int k = (k0 + j + NA) % NA; if (tool == PLANE && set > .10e-3 + 1e-9 && h[k] > .2e-3) { notch[k] = .3e-3; chipped = true; } work(tool, k, set, n); } prevK = -1; }   // E: a coarse iron across the ring snaps strips that stand up
        return chipped;
    }
    double step(int k) const { return notch[k] > s[k] && notch[k] ? std::max(notch[k] - s[k], std::fabs(dry(k))) : std::fabs(dry(k)); }
    double finger(double a) const { const int k = sector(a); const double v = std::max(std::fabs(h[k]), notch[k] ? std::max(0., notch[k] - s[k]) : 0); return v >= .01e-3 ? v : 0; }                      // S: a fingertip finds about a hundredth of a millimetre
    bool smooth() const { for (int k = 0; k < NA; ++k) if (std::fabs(h[k]) >= .01e-3) return false; return worst(&Rosette::step) <= .02e-3; }      // nothing left that a finger finds
    void patch() { notch.fill(0); shopMin += 10; }                         // a splinter of the same black maple, glued into the gap
    double left() const { return seat() - hi(s); }
    double worst(double (Rosette::*f)(int) const) const { double m = 0; for (int k = 0; k < NA; ++k) m = std::max(m, (this->*f)(k)); return m; }
    double weakest() const { const double st = seat(); double m = 1; for (int k = 0; k < NA; ++k) m = std::min(m, beta(k, st)); return m; }
    double high() const { return hi(h); } double low() const { return lo(h); }
    bool done() const { return glued && worst(&Rosette::step) <= .10e-3 && left() > .2e-3; }                                // level enough to be a rosette and not a step

    // ---------- what comes next: the red button follows this, and so does the sentence on the tray ----------
    double marks(int q) const { double m = 0; for (int k = 0; k < NA; ++k) m = std::max(m, mark(q, k)); return m; }
    const char* next(int tool) const {
        if (tool == CIRCLE) { if (glued) return "ok"; if (!pinned) return "pin"; if (!shellac && !hi(c[0]) && !hi(c[1])) return "shellac"; const bool o = lo(c[1]) >= 1.7e-3, i = lo(c[0]) >= 1.7e-3; if (o && i) return "ok"; if (wall ? o : i) return wall ? "inner" : "outer"; if (face != rightFace(wall, false)) return "turn"; return lo(c[wall]) >= .5e-3 ? "follow" : "score"; }
        if (tool == CLEAR) { if (glued) return "ok"; if (seat() > 2.0e-3 || dmax() > T0 - 1.0e-3) return "deep"; if (std::min(lo(c[0]), lo(c[1])) < 1.6e-3 && dmin() < 1.4e-3) return "circles"; return dmin() >= 1.4e-3 ? "ok" : lastDir ? "round" : "stroke"; }
        if (tool == RING) { if (glued) return "ok"; if (!out) { if (free) return "lift"; if (taped) return "plane"; const bool o = lo(rc[1]) >= 2.05e-3, i = lo(rc[0]) >= 2.05e-3; if (o && i) return "tape"; if (wall ? o : i) return wall ? "inner" : "outer"; if (face != rightFace(wall, true)) return "turn"; return lo(rc[wall]) >= .5e-3 ? "follow" : "score"; }
            if (broken == 2) return "broken"; if (!open()) return "channel"; if (strips < need()) return "strips"; if (!tried) return "try"; const double C = fit(); if (C > .5e-3) return "narrow"; return C < .15e-3 ? in ? "raise" : "shave" : "ok"; }
        if (tool == INLAY) { if (glued) return "ok"; if (!ready()) return "need"; if (jammed) return "jammed"; if (home) return bars * BAR < 800 ? "bars" : "night"; if (!clock) return fit() < 0 || (pulled && jamsAt(fit()) < takesUp()) ? "tight" : rehearsed ? "brush" : "rehearse"; if (wetted() < .97 && !placed) return "brush"; return placed == 0 ? "outer" : placed == 1 ? "inner" : placed == 2 ? "ring" : !paper ? "paper" : "press"; }
        if (!glued) return "need"; if (hi(notch) > 0 && worst(&Rosette::step) > .1e-3 && high() < .1e-3) return "patch"; if (high() > .12e-3) return "plane"; if (hours < 72) return "wait"; return smooth() ? "ok" : "last";
    }

    // ---------- the mentor ----------
    // What they see, worst first. severity 0 note, 1 caution, 2 failure
    std::vector<Advice> mentor(int tool) const {
        std::vector<Advice> v; char t[260]; auto say = [&](int s_, std::string a, std::string b, std::string f) { v.push_back({s_, std::move(a), std::move(b), std::move(f), -1}); }; auto mm = [&](const char* f, double x) { snprintf(t, sizeof t, f, x * 1e3); return std::string(t); };
        if (tool == CIRCLE && !glued) {
            for (int q : {1, 0}) { const double m = marks(q); if (m <= .10e-3) continue; const bool bad = m > .5e-3; const int why = m == slop / 2 ? 4 : cause;
                say(bad ? 2 : 1, mm(bad ? "The knife left the line. The mark is %.2f mm wide." : "There is a mark %.2f mm wide beside the line.", m), why == 1 ? "The knife is not wrong. The grain is stronger than your hand there." : why == 2 ? "That was too much for one pass, and the edge splintered where it crosses the grain." : why == 3 ? "The bevel looks at the wood that stays, and pushes it aside." : "The pin has worn its hole in the soft spruce, so the circle is no longer round.",
                    why == 1 ? "Come from the other side, and lighter. Once the groove is half a millimetre deep, it holds the blade." : why == 2 ? "Go down in light passes." : why == 3 ? "Turn the blade round." : "Drive the pin into the board first."); }
            for (int q : {1, 0}) if (hi(c[q]) > 3e-3) say(2, mm("The knife is %.1f mm deep.", hi(c[q])), "The floor will be at 1.5 mm, and the top ends at about 3 mm. This cut would go half way through it.", "Stop at 1.8 mm. Undo the last laps.");
            if (lo(c[1]) >= 1.7e-3 && lo(c[0]) >= 1.7e-3 && v.empty()) say(0, "Two true circles.", mm("They go %.1f mm down, a little deeper than the floor will be.", std::min(lo(c[0]), lo(c[1]))), "Now lift out what lies between them.");
        }
        if (tool == CLEAR && !glued) {
            const double T = std::max(hi(tear[0]), hi(tear[1])), hiD = dmax(), st = seat(); if (T > .1e-3) say(T > .25e-3 ? 2 : 1, mm("The wall tore, %.1f mm into the face.", T), "The floor went below your score there. Fibres that were still whole pulled out from under the edge.", "Undo, and score that circle deeper before you go on.");
            if (hiD > T0 - 1e-3) say(2, "Stop. There is less than a millimetre of spruce under the chisel.", mm("The floor is %.1f mm deep here.", hiD), "Glue a thin ring of spruce into the channel and cut it again."); else if (st > 2.0e-3) say(2, mm("Too deep. The floor is at %.1f mm.", st), "A 3 mm top keeps less than a millimetre of spruce here.", "Glue a thin ring of spruce into the channel and cut it again.");
            else if (hiD > 1.7e-3 && hiD > st + .15e-3) say(1, mm("There is a pit %.1f mm deep.", hiD), std::fabs(rho) > .005 && lastDir * rho > 0 ? "One way round the chisel combs. This way the fibres dive, and it follows them down." : "The chisel went over this place more often than the rest.", std::fabs(rho) > .005 && lastDir * rho > 0 ? "Go round the other way with a thin bite. Over a pit the ring stands on glue alone." : "Take the high places down to 1.5 and leave this one alone. Over a pit the ring stands on glue alone."); else if (hiD > 1.6e-3 && v.empty()) say(1, mm("The deepest place is %.2f mm.", hiD), "The ring stands on the high spots, and over the low ones there is only glue.", "Stop there. Take the high places down to 1.5 and leave this one alone.");
            if (std::fabs(rho) <= .005 && hiD > 0 && dmin() < 1.4e-3 && v.empty()) say(0, "This plate was split, not sawn.", "Its fibres run level with the face, so the chisel combs both ways round.", "Go whichever way suits your hand.");
            if (dmin() >= 1.4e-3 && hiD <= 1.6e-3) say(0, "One even floor.", "The wall is cut to 1.8 mm and the floor is at 1.5. Leave that difference alone. It keeps your corners clean.", "Now make the ring.");
        }
        if (tool == RING && !glued) {
            const double N = std::max(hi(nick[0]), hi(nick[1])); if (broken) say(broken == 1 ? 1 : 2, "The ring broke.", snprintf(t, sizeof t, "At the top and the bottom the grain runs straight across the band. About %.0f grams is enough.", snaps(w, leaf, woodAt(wood).sigma) / 9.81e-3) ? t : "", broken == 1 ? "The break lies at the top, where the end of the fretboard will hide it. Use it, and nobody will know." : "Turn the break to the top, under the end of the fretboard, or cut a new ring.");
            if (N > .1e-3 && !out) say(N > .5e-3 ? 2 : 1, mm("The knife ran %.2f mm into the ring.", N), "This time you keep the band and lose the rest, so every rule from the channel turns round.", cause == 3 ? "Turn the blade round. Its flat side goes toward the ring." : "Swing the outer circle from the sides, and the inner one from the top and bottom.");
            if (taped && !free && ringDepth() < 1.8e-3) say(1, mm("The circles are only %.1f mm deep.", ringDepth()), "The ring comes free when the plane reaches them, so it would be that thin. It has to stand above the show face.", "Undo the tape and cut deeper first, to 2.1 mm.");
            if (free && leaf < std::max(1.6e-3, seat() + .15e-3) && open()) say(2, mm("The ring is only %.1f mm thick.", leaf), "It would lie below the show face, and then all the spruce would have to come down to it.", "Undo a few passes, or cut a new ring.");
            if (out && !broken) { const double C = fit(); if (snapped && strips < need()) say(1, "Two at once is too much.", "Bent together they stretch by almost one percent, and cold dry wood breaks at about that.", "Lay them one after the other. One strip bends to this curve with room to spare.");
                if (tried && strips >= need()) { if (C < 0) say(1, "It will not go in.", "The ring is wider than its place. If you press now, it breaks.", "Lift it with the card, and shave one lap off the edge."); else if (C < .10e-3) say(1, "It goes in with a squeak.", "Dry, it must feel too loose. The glue is mostly water, and wet strips grow.", "Take another lap or two off the edge."); else if (C <= .30e-3) say(0, "It drops home by its own weight.", C < .15e-3 ? "It fits, but only just, and the glue leaves you little time." : "It slides a hair and ticks when you shake the board. That is what it needs for the glue.", C < .15e-3 ? "Lift it with the card and take one more lap." : "Leave it like this."); else if (C <= .5e-3) say(1, "It rattles.", "The glue will show as a dark line round the ring.", "It can be used. A new ring would be better."); else say(2, "It is far too loose.", mm("There is %.2f mm of play.", C), "Add one more strip, or cut a new ring."); } }
        }
        if (tool == INLAY) {
            if (glued) { const double b = weakest(); if (jammed) say(2, "It dried half way down.", "Nothing holds it but the squeeze.", "Fill the channel with spruce and begin again."); else if (cracked) say(2, "The floor is cracked under the ring.", "Hitting it put more than 150 kilos on a thin plate.", "Nothing holds there. Fill the channel with spruce and begin again."); else if (b < .7) say(2, "Some of the ring is not held.", lo(wet) < 1 ? "The brush missed a place, and dry wood does not bond." : hold() < .7 ? "There was too little weight on the block." : skin(closed) < .7 ? "The glue had a skin before the ring went down." : "The floor has pits, and glue does not fill them.", "It can work loose later. Fill the channel with spruce and begin again, or go on and remember it."); else if (b < .95) say(1, "The bond is thin in places.", "It will hold, but not everywhere.", "Go on. Next time, a flatter floor, a full brush and more weight."); if (stuck) say(1, "The block is glued on.", "There was no waxed paper under it. Twenty minutes with a warm iron set it free.", "Paper first, next time."); }
            else if (jammed) say(1, "It has stopped. Do not hit it.", "The water in the glue has made the strips grow, and now they grip the ring.", "Take everything out while it is wet. Tomorrow, shave the ring a little."); else if (clock > 0 && !home && clock > 300) say(1, "The glue is drying.", "It should be closed within four to six minutes.", "Press now, or take it all out and start again."); else if (cracked) say(2, "You heard that. The spruce under the ring is cracked.", "A jammed ring needs more force than a thin plate can carry.", "Undo it, or let it dry and begin again.");
        }
        if (tool == FLUSH && glued) {
            const double S_ = hi(s), H = high(), L = low(); if (left() <= .2e-3) say(2, "The strips are breaking up.", mm("Only %.1f mm of the ring is left.", std::max(0., left())), "Undo. From the show face you only take what stands above it."); else if (S_ > .15e-3) say(S_ > .4e-3 ? 2 : 1, mm("You are digging spruce now. %.2f mm has gone from the face.", S_), "The spruce is half as hard as the ring. Anything that gives sinks into it and digs beside the ring.", "Put this tool down. A plane or a hard block rides on the ring.");
            if (hi(notch) > 0) say(2, "A strip broke below the surface.", "The iron was set coarse and went across strips that stood up with nothing behind them.", "Follow the ring round, or set the iron fine. The gap can be filled with a splinter of the same maple.");
            if (hours < 72 && H < .03e-3 && S_ <= .15e-3) say(1, "It is flush today.", mm("The glue is still wet. As it dries, the ring will sink by another %.3f mm.", damp(hours)), "Wait until the third day, and take the last hair then."); else if (hours >= 72 && smooth() && S_ <= .15e-3) say(0, "Enough. Your finger finds nothing.", "The ring and the face are one surface.", "From here you work from the other side."); else if (hours >= 72 && L < -.02e-3) say(1, "The ring lies in a shallow dish.", "It was levelled while the glue was wet, and then it sank.", "Take the plane, set fine. It rides on the spruce and brings the face down to the ring.");
        }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }

    Bench::Grade grade() const {
        const bool circles = std::max(marks(0), marks(1)) <= .25e-3 && std::min(lo(c[0]), lo(c[1])) >= 1.6e-3, floor = dmin() >= 1.4e-3 && dmax() <= 1.6e-3 + 1e-9, bonded = glued && !jammed && !cracked && weakest() >= .95; const double st = glued ? worst(&Rosette::step) : 1;
        return rank({{"Both circles true, no mark over 0.25 mm", circles}, {"The floor between 1.4 and 1.6 mm", floor}, {"The ring home, and held all round", bonded}, {"No line or break over 0.10 mm in sight", glued && broken != 2 && worst(&Rosette::line) <= .10e-3}, {"No step over 0.02 mm once it is dry", glued && st <= .02e-3}, {"Less than 0.15 mm off the show face", glued && st <= .10e-3 && hi(s) <= .15e-3}});
    }
};
}
