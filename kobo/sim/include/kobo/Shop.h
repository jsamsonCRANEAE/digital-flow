// The soundboard bench: state, actions, instruments, sound, sand, ageing, replay, mentor, grading and the build timeline.
// Everything here is engine-independent. Unreal calls it; tests/ runs it from a terminal.
#pragma once
#include "Plate.h"
#include <functional>
#include <map>
#include <sstream>
namespace kobo {

// ---------- wood and air ----------
// Equilibrium moisture content of wood, percent (Hailwood-Horrobin fit in the USDA Wood Handbook)
inline double emc(double rh, double tC) {
    const double h = std::clamp(rh / 100, .001, .99), T = tC, W = 349 + 1.29 * T + .0135 * T * T, K = .805 + 7.36e-4 * T - 2.73e-6 * T * T, K1 = 6.27 - 9.38e-3 * T - 3.03e-4 * T * T, K2 = 1.91 + .0407 * T - 2.93e-4 * T * T;
    return 1800 / W * (K * h / (1 - K * h) + (K1 * K * h + 2 * K1 * K2 * K * K * h * h) / (1 + K1 * K * h + K1 * K2 * K * K * h * h));
}

struct Climate { double rh = 45, tC = 21; };

// A finished top through the seasons. The braces and rim hold it, so drying shrinkage becomes tension across the grain.
struct Ageing {
    static constexpr double FSP = 28;            // fibre saturation, percent
    static constexpr double HELD = .5;           // ESTIMATE: share of that strain left as stress after dome movement and relaxation
    static constexpr double TAU_DAYS = 12;       // ESTIMATE: time constant for a finished guitar to follow the room
    double mcGlued = emc(45, 21), mc = mcGlued, worst = 0, pull = 1; bool cracked = false; double day = 0, crackDay = -1;
    void step(const Wood& w, const Climate& c, double days) {
        const double target = emc(c.rh, c.tC);
        mc += (target - mc) * (1 - std::exp(-days / TAU_DAYS)); day += days;
        const double s = stress(w); worst = std::max(worst, s);
        const double limit = w.tensPerp > 0 ? w.tensPerp : 2.5e6;
        if (!cracked && s * pull > limit) { cracked = true; crackDay = day; }
    }
    double shrink(const Wood& w) const { return (w.shrinkR > 0 ? w.shrinkR : 4) / 100 * (mcGlued - mc) / FSP; }
    double stress(const Wood& w) const { return std::max(0., shrink(w)) * w.ER * HELD; }
};

// ---------- log, replay, advice ----------
struct Event { std::string what; double a = 0, b = 0, c = 0, d = 0; double shopMin = 0; };
struct Advice { int severity; std::string what, why, fix; int event; };      // severity 0 note, 1 caution, 2 failure

struct Reading { double value; const char* unit; double resolution, accuracy; };

class Bench {
public:
    static constexpr double START = .0045, CRACK = .0014;
    Bench(const std::string& woodId, unsigned seed = 1) : wood(find(woodId)), plate(wood), rng(seed), seed0(seed) { plate.setThickness(START); }
    Wood wood; Plate plate; Climate air; std::string pattern; double shopMin = 0; bool cracked = false; int crackEvent = -1; double gluedRH = -1;
    std::vector<Event> log;

    // One pull of the kanna toward the player: a pass of width w (m) along x, between y0 (far) and y1 (near), taking `cut` metres
    bool plane(double x, double y0, double y1, double cut, double width = .057) {
        if (cracked) return false;
        record({"plane", x, y0, y1, cut}, .12);
        if (y1 > y0) { fail("The kanna was pushed."); return false; }     // Japanese planes cut on the pull
        // The sole is flat and rides on the high spots, so the iron only reaches wood that stands above them minus the set.
        // That is why a plane levels a board and sandpaper does not.
        const double c = std::min(cut, 2e-4); std::vector<size_t> under;
        for (size_t i = 0; i < plate.cells.size(); ++i) { auto& k = plate.cells[i]; if (std::fabs(k.x - x) <= width / 2 && k.y <= y0 && k.y >= y1) under.push_back(i); }
        std::vector<double> next; next.reserve(under.size());
        for (size_t i : under) { double high = 0; for (size_t j : under) if (std::fabs(plate.cells[j].y - plate.cells[i].y) < .137) high = std::max(high, plate.cells[j].h); next.push_back(std::min(plate.cells[i].h, high - c)); }
        for (size_t i = 0; i < under.size(); ++i) { plate.cells[under[i]].h = next[i]; if (next[i] < CRACK) { fail("Planed through."); return false; } }
        if (plate.ring.on() && plate.underRing() < 5e-4) { fail("Planed through to the rosette."); return false; }
        dirty = true; return true;
    }
    // mine: braces from your own brace bench. Height, bond and slide off the line for each of the nine, then stiffness by slope of the fibres, the X at its crossing, humidity at gluing, and the dome that is left. Empty: the shop's
    static constexpr int MINE = 31; Vec mine;
    bool brace(const std::string& p, const Vec& own = {}) {
        const auto& d = kobo::braces(p); if (d.empty() || cracked) return false;
        const bool my = own.size() == MINE && d.size() == 9;
        record({"brace:" + p, my ? own[29] : air.rh, my ? 1. : 0.}, my ? 0 : 120); pattern = p; gluedRH = my ? own[29] : air.rh; plate.braces.clear(); mine = my ? own : Vec{}; plate.dome = my ? own[30] : 0;
        for (auto& b : d) plate.braces.push_back({b.name, b.x0, b.y0, b.x1, b.y1, b.w, Vec(60, b.h), b.h});
        if (my) { for (int i = 0; i < 9; ++i) { auto& b = plate.braces[i]; b.h.assign(60, own[i]); b.blank = own[i]; b.bond = own[9 + i]; b.E *= own[27]; const double L = Plate::len(b), nx = -(b.y1 - b.y0) / L * own[18 + i], ny = (b.x1 - b.x0) / L * own[18 + i]; b.x0 += nx; b.x1 += nx; b.y0 += ny; b.y1 += ny; } plate.braces[0].soft = own[28]; }
        else shopMin += 24 * 60;                                          // your own time and nights are booked at the brace bench
        dirty = true; return true;
    }
    // Your own rosette lies in the top: from here on there is less spruce to plane away under it
    bool ring(const Vec& left, const Vec& beta) { if (left.size() != 72 || beta.size() != 72 || cracked) return false; record({"ring"}, 0); plate.ring = {left, beta}; dirty = true; return true; }
    // Shave a brace around position t (0..1) by `cut` metres
    bool carve(int i, double t, double cut, double reach = .05) {
        if (cracked || i < 0 || i >= (int)plate.braces.size()) return false;
        record({"carve", (double)i, t, cut, reach}, .35); auto& b = plate.braces[i];
        for (size_t k = 0; k < b.h.size(); ++k) { double u = ((k + .5) / b.h.size() - t) / reach; b.h[k] = std::max(0., b.h[k] - cut * std::exp(-u * u)); }
        dirty = true; return true;
    }
    void setAir(double rh, double tC) { record({"air", rh, tC}, 0); air = {rh, tC}; }

    const Plate::Modes& modes() { if (dirty) { cache = plate.solve(14); dirty = false; } return cache; }

    // ---------- instruments: true value, then the error a real one has ----------
    Reading caliper(double x, double y) { return read(plate.thicknessAt(x, y) * 1e3, "mm", .01, .02); }
    Reading braceHeight(int i, double t) { auto& b = plate.braces.at(i); return read(b.h[std::min(b.h.size() - 1, size_t(t * b.h.size()))] * 1e3, "mm", .01, .02); }
    Reading deflectionDial(double newton = 50) { return read(plate.deflection(newton) * 1e3, "mm", .01, .025); }
    Reading hygrometer() { return read(air.rh, "%RH", 1, 3); }
    Reading scale() { return read(plate.mass() * 1e3, "g", 1, 1); }
    Reading spectrumPeak(int mode) { return read(modes().freq.at(mode), "Hz", .67, .34); }    // 65,536-point FFT at 44.1 kHz

    // ---------- sound ----------
    // Hold the board at (hx, hy), tap at (tx, ty). Modes that move where you hold it are choked, so finding the node matters.
    std::vector<float> tap(double hx, double hy, double tx, double ty, double seconds = 1.6, int rate = 44100) {
        const auto& m = modes(); std::vector<float> out(size_t(seconds * rate), 0.f); double peak = 1e-12; Vec s(out.size(), 0);
        for (int k = 0; k < m.n; ++k) {
            const double w = 2 * PI * m.freq[k], held = plate.shape(m, k, hx, hy), struck = plate.shape(m, k, tx, ty), out2 = std::fabs(plate.volume(m, k)) * 60 + .12;
            const double decay = w * LOSS / 2 + 14 * held * held * .02 + 3, amp = struck * out2 * std::exp(-std::pow(m.freq[k] / 900, 2));
            for (size_t i = 0; i < s.size(); ++i) { const double t = double(i) / rate; s[i] += amp * std::exp(-decay * t) * std::sin(w * t); }
        }
        std::mt19937 r(7); std::normal_distribution<double> n(0, 1); double lp = 0;
        for (size_t i = 0; i < s.size() && i < size_t(rate / 60); ++i) { lp += .25 * (n(r) - lp); s[i] += lp * .15 * std::exp(-double(i) / (rate * .003)); }   // the knuckle itself
        for (double v : s) peak = std::max(peak, std::fabs(v));
        for (size_t i = 0; i < s.size(); ++i) out[i] = float(.85 * s[i] / peak);
        return out;
    }
    // Closed-box air and top resonances if this board were glued to its sides now
    std::array<double, 2> boxPeaks() {
        Plate p = plate; p.rim = 3e6; p.rimRot = 20; auto m = p.solve(1); const double Ap = p.volume(m, 0), S = PI * HOLE_R * HOLE_R, rho = 1.2, c = 343, ma = rho * S * (.003 + 1.7 * HOLE_R), k = rho * c * c / BOX_VOLUME;
        const double a = std::pow(2 * PI * m.freq[0], 2) + k * Ap * Ap, b = k * Ap * S / std::sqrt(ma), d = k * S * S / ma, h = (a + d) / 2, r = std::hypot((a - d) / 2, b);
        return {std::sqrt(h - r) / (2 * PI), std::sqrt(h + r) / (2 * PI)};
    }
    // Where dry sand walks to when the board is driven at frequency f from (dx, dy). Returns x, y pairs.
    Vec sand(double f, double dx, double dy, int grains = 3000, int steps = 900) {
        const auto& m = modes(); Vec g(plate.cells.size()); double top = 0; std::vector<std::complex<double>> q(m.n);
        for (int k = 0; k < m.n; ++k) { const double w = 2 * PI * m.freq[k], o = 2 * PI * f; q[k] = plate.shape(m, k, dx, dy) / std::complex<double>(w * w - o * o, LOSS * 2 * w * w); }
        std::vector<Plate::Shape> sh(1);
        for (size_t c = 0; c < g.size(); ++c) { plate.eval(plate.cells[c].x, plate.cells[c].y, sh[0]); std::complex<double> v = 0; for (int k = 0; k < m.n; ++k) { double w = 0; for (int i = 0; i < Plate::N; ++i) w += m.vec[k * Plate::N + i] * sh[0].w[i]; v += q[k] * w; } g[c] = std::abs(v); top = std::max(top, g[c]); }
        std::vector<int> at(Plate::NX * Plate::NY, -1); for (size_t c = 0; c < g.size(); ++c) at[plate.index[c]] = (int)c;
        auto amp = [&](double x, double y) { int i = int(((x - plate.cx) / plate.sx + 1) / 2 * Plate::NX), j = int(((y - plate.cy) / plate.sy + 1) / 2 * Plate::NY); if (i < 0 || j < 0 || i >= Plate::NX || j >= Plate::NY) return -1.; int c = at[j * Plate::NX + i]; return c < 0 ? -1. : g[c] / top; };
        std::mt19937 r(3); std::normal_distribution<double> n(0, 1); std::uniform_int_distribution<size_t> pick(0, g.size() - 1); Vec out;
        for (int e = 0; e < grains; ++e) { auto& c = plate.cells[pick(r)]; std::uniform_real_distribution<double> ju(-.5, .5); double x = c.x + ju(r) * 2 * plate.sx / Plate::NX, y = c.y + ju(r) * 2 * plate.sy / Plate::NY; if (amp(x, y) < 0) { x = c.x; y = c.y; } for (int s = 0; s < steps; ++s) { double a = amp(x, y), l = .018 * std::max(0., a - .015); double X = x + l * n(r), Y = y + l * n(r); if (amp(X, Y) >= 0) { x = X; y = Y; } } out.push_back(x); out.push_back(y); }
        return out;
    }

    // ---------- replay: the state after the first n actions, rebuilt from the log ----------
    Bench replay(size_t n) const {
        Bench b(wood.id, seed0);
        for (size_t i = 0; i < n && i < log.size(); ++i) { const auto& e = log[i];
            if (e.what == "plane") b.plane(e.a, e.b, e.c, e.d); else if (e.what == "carve") b.carve((int)e.a, e.b, e.c, e.d); else if (e.what == "air") b.setAir(e.a, e.b); else if (e.what == "ring") b.ring(plate.ring.left, plate.ring.beta); else if (e.what.rfind("brace:", 0) == 0) b.brace(e.what.substr(6), e.b > 0 ? mine : Vec{}); }
        return b;
    }

    // ---------- mentor: reads the board and the log, and says why ----------
    std::vector<Advice> mentor() {
        std::vector<Advice> r; char t[400];
        double lo = 1, hi = 0, m = 0; for (auto& c : plate.cells) { lo = std::min(lo, c.h); hi = std::max(hi, c.h); m += c.h; } m /= plate.cells.size();
        const bool ringOut = cracked && plate.ring.on() && plate.underRing() < 5e-4; if (ringOut) r.push_back({2, failure, "The channel took its depth from the show face, and you were planing the other one. Under the ring there was only half a millimetre of spruce left.", "Rewind to the pass before it, and stop thinning round the soundhole sooner. A shallower channel leaves more room.", crackEvent});
        if (!cracked && plate.ring.on() && plate.underRing() < 1.2e-3) { snprintf(t, sizeof t, "There is %.1f mm of spruce left under the rosette.", plate.underRing() * 1e3); r.push_back({1, t, "The ring is let in from the other face, and every pull on this side takes wood from under it.", "Leave the ring round the soundhole alone now, and thin the rest.", lastOf("plane")}); }
        if (cracked && !ringOut) r.push_back({2, failure, "Below about 1.4 mm the cutter has nothing left to bear on and the board splits along the grain.", "Rewind to the pass before it. Set the iron finer, and measure every few strokes.", crackEvent});
        if (!cracked && hi - lo > 4e-4) { snprintf(t, sizeof t, "The board runs from %.2f to %.2f mm.", lo * 1e3, hi * 1e3); r.push_back({1, t, "Stiffness follows the cube of thickness, so a thin patch moves far more than its neighbours.", "Overlap each pass by half, and plane the thick areas first.", lastOf("plane")}); }
        if (m < .0024) { snprintf(t, sizeof t, "The average thickness is %.2f mm.", m * 1e3); r.push_back({1, t, "Published steel-string tops run 2.4 to 3.3 mm.", "Only an unusually stiff board earns this. Check the deflection dial before going further.", lastOf("plane")}); }
        for (const auto& b : plate.braces) if (b.bond < .6) { snprintf(t, sizeof t, "%s holds on %.0f%% of its foot.", b.name.c_str(), b.bond * 100); r.push_back({b.bond < .3 ? 2 : 1, t, "A brace that is loose in part adds little stiffness, and it buzzes.", "Take it back to the brace bench. A loose brace is worked off and glued again before the box is closed.", eventOf("brace:")}); break; }
        if (gluedRH > 50) { snprintf(t, sizeof t, "The braces were glued at %.0f%% humidity.", gluedRH); r.push_back({2, t, "The board was swollen. When it dries in a normal room it shrinks against the braces, flattens and can crack.", "Bring the shop to 40-50% and let the wood settle for a week before gluing.", eventOf("brace:")}); }
        if (gluedRH >= 0 && gluedRH < 35) r.push_back({1, "The braces were glued in very dry air.", "The board will swell in a normal room and dome more than you planned.", "Aim for 40-50%.", eventOf("brace:")});
        for (size_t i = 0; i < plate.braces.size(); ++i) { auto& b = plate.braces[i]; double h = 0; for (size_t k = 20; k < 40; ++k) h += b.h[k] / 20; const double left = std::pow(h / b.blank, 3);
            if (left < .3) { snprintf(t, sizeof t, "%s is down to %.0f%% of its original stiffness in the middle.", b.name.c_str(), left * 100); r.push_back({left < .12 ? 2 : 1, t, "Stiffness goes with the cube of height. You cannot glue shavings back on.", "Move to another brace. If it is already too low, rewind.", lastCarve((int)i)}); } }
        if (!cracked && !pattern.empty()) { auto p = boxPeaks(); const double q = p[1] / p[0];
            if (q > 2.4) { snprintf(t, sizeof t, "Glued up now, the top would sit at %.0f Hz over an air note of %.0f Hz.", p[1], p[0]); r.push_back({0, t, "A ratio near 1.8 to 2.4 is typical of a well-voiced guitar. Above that the top is still stiff.", "Shave the lower legs a little and tap again.", -1}); }
            if (q < 1.8) { snprintf(t, sizeof t, "The top note has fallen to %.0f Hz.", p[1]); r.push_back({1, t, "The top is loose for steel strings. It may be loud now and sink later.", "Stop carving.", lastOf("carve")}); } }
        return r;
    }

    // ---------- grade ----------
    struct Grade { int level; const char* kanji; const char* romaji; const char* title; std::vector<std::pair<std::string, bool>> checks; };
    Grade grade() {
        double lo = 1, hi = 0, m = 0; for (auto& c : plate.cells) { lo = std::min(lo, c.h); hi = std::max(hi, c.h); m += c.h / plate.cells.size(); }
        std::vector<std::pair<std::string, bool>> c; const bool braced = !pattern.empty() && !cracked;
        c.push_back({"Board in one piece", !cracked}); c.push_back({"Thickness 2.4-3.3 mm", m >= .0024 && m <= .0033}); c.push_back({"Braced at 40-50% humidity", braced && gluedRH >= 40 && gluedRH <= 50});
        c.push_back({"Even within 0.4 mm", hi - lo <= 4e-4}); bool sound = braced; if (braced) for (auto& a : mentor()) sound &= a.severity < 1; c.push_back({"No fault the mentor can find", sound});
        bool voiced = false; if (braced) { auto p = boxPeaks(); voiced = p[1] / p[0] >= 1.8 && p[1] / p[0] <= 2.4; } c.push_back({"Voiced: top to air ratio 1.8-2.4", voiced});
        int n = 0; while (n < (int)c.size() && c[n].second) ++n;                     // each grade needs everything before it
        static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}};
        const int l = n >= 6 ? 3 : n >= 5 ? 2 : n >= 3 ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
    }
    static constexpr double LOSS = .016;                                            // ESTIMATE: loss factor of a hand-held spruce plate
private:
    static Wood find(const std::string& id) { for (auto& w : woods()) if (id == w.id) return w; KOBO_FAIL("unknown wood"); }
    void record(Event e, double min) { shopMin += min; e.shopMin = shopMin; log.push_back(e); }
    void fail(const char* s) { cracked = true; failure = s; crackEvent = (int)log.size() - 1; }
    int lastOf(const std::string& s) const { for (int i = (int)log.size() - 1; i >= 0; --i) if (log[i].what == s) return i; return -1; }
    int eventOf(const std::string& s) const { for (int i = (int)log.size() - 1; i >= 0; --i) if (log[i].what.rfind(s, 0) == 0) return i; return -1; }
    int lastCarve(int b) const { for (int i = (int)log.size() - 1; i >= 0; --i) if (log[i].what == "carve" && (int)log[i].a == b) return i; return -1; }
    Reading read(double v, const char* u, double res, double acc) { std::normal_distribution<double> n(0, acc / 2); return {std::round((v + n(rng)) / res) * res, u, res, acc}; }
    bool dirty = true; Plate::Modes cache; std::mt19937 rng; unsigned seed0; std::string failure;
};

// ---------- timeline and shop clock ----------
struct Timeline {
    int op = 0; double doneMin = 0, elapsedMin = 0; double speed = 1;               // speed 1 = real craft time
    static constexpr double DAY = 8 * 60;                                           // a working day at the bench
    const Op& now() const { return ops()[std::min(op, (int)ops().size() - 1)]; }
    bool finished() const { return op >= (int)ops().size(); }
    static double minutes(const Op& o) { return (o.minLo + o.minHi) / 2; }
    // realSeconds of play become realSeconds * speed of shop time
    void tick(double realSeconds) { double m = realSeconds * speed / 60; while (m > 0 && !finished()) { double left = minutes(now()) - doneMin; if (m < left) { doneMin += m; elapsedMin += m; m = 0; } else { elapsedMin += left; m -= left; doneMin = 0; ++op; } } }
    double skipWait() { double w = now().waitH * 60; elapsedMin += w; return w; }   // glue and finish cure on their own
    double fraction() const { double a = 0, b = 0; for (int i = 0; i < (int)ops().size(); ++i) { double m = minutes(ops()[i]); b += m; if (i < op) a += m; } return (a + (finished() ? 0 : doneMin)) / b; }
    double hoursLeft() const { double b = -doneMin; for (int i = op; i < (int)ops().size(); ++i) b += minutes(ops()[i]); return std::max(0., b) / 60; }
    std::string where() const { if (finished()) return "Finished. Play it."; const auto& s = stages()[now().stage]; int first = op, n = 0; while (first > 0 && ops()[first - 1].stage == now().stage) --first; for (auto& o : ops()) n += o.stage == now().stage;
        std::ostringstream r; r << "Stage " << now().stage << " of " << stages().size() - 1 << ", " << s.name << ": step " << op - first + 1 << " of " << n << ". " << std::lround(fraction() * 100) << "% of the bench work done, about " << std::lround(hoursLeft()) << " hours to go."; return r.str(); }
};
}
