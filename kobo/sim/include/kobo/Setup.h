// The last four stages: seat the bridge, lay the finish, glue, string up, and calibrate. Works on the neck the player built.
// Engine-independent C++17, metres and newtons. x runs from the nut along the strings. Constants marked ESTIMATE are ours, not published.
#pragma once
#include "Neck.h"
#include "Plate.h"
namespace kobo {
class Setup {
public:
    static constexpr int ST = Neck::ST, NB = 31, GX = Plate::NX, GY = Plate::NY, SU = 19, SV = 5;
    static constexpr double DOME = 7.620, HALF = .076, DEEP = .032;       // radius of the top, half the width of the bridge, and its footprint along the strings
    static constexpr double SAND = 6.4e-7;                                 // ESTIMATE: wood one stroke on the abrasive takes, m2 of side view. About 60 strokes make a flat bridge follow the dome
    static constexpr double FEELER = 5e-5;                                 // the thinnest blade in the set
    static constexpr double PAD_R = .030, COAT = .55e-6, PAD_RUN = 20, FULL = 14e-6;                                 // ESTIMATES: pad radius, dry film one pass leaves, metres one charge lasts, and the fresh film that starts to pull
    static constexpr double DRY_H = 9, HARD_D = 6.5, SHELLAC = 1150;       // ESTIMATES: hours for a fresh coat to let go of its alcohol, days for the film to harden; density of shellac, kg/m3
    static constexpr double GEAR = PI * .00635 / 14;                        // string wound in per turn of the button: 6.35 mm post, 14:1 gear
    static constexpr double BREAK = 2.5e9;                                  // ESTIMATE: strength of steel music wire this thin, Pa
    static constexpr double ROCK = 2.6e-2 / 714, ARM = .0125;               // ESTIMATE: the bridge rolls 1.5 degrees at full pull; the strings pass 12.5 mm over the top
    static constexpr double PEEL = 2;                                      // ESTIMATE: how much more the back edge of the glue line carries than an even spread would give it
    static constexpr double LASTING = .6;                                  // share of its short-term strength that wood keeps under a load that never lets go
    static constexpr double LEDGE = .001;                                  // the mask is cut this much smaller than the bridge, so the finish runs just under its edge
    static constexpr double ON_FILM = .2;                                  // ESTIMATE: glue on shellac against glue on bare wood
    static constexpr double SLACK = 3e-4;                                 // ESTIMATE: what new windings and a new ball end still give back, metres
    static constexpr double FILE_NUT = 1.2e-5, FILE_BONE = 2e-5;            // ESTIMATES: one stroke of a nut file, and of the saddle on 120 grit

    // ---------- state ----------
    double off[2], under[NB]; bool masked = false;                         // bridge: how far each end sits from its mark (sixth-string end, first-string end), and wood sanded off the underside
    Vec film, soft, flaw, rough, last; double charge = 0, dryH = 1e4, tone = 0; int sessions = 0; bool dirty = false, polished = false;                             // the finish, one value for each cell of the top
    bool opened = false; double skin[SU * SV]; std::vector<double> clamp, when; double clock = -1, glueH = -1; bool glued = false, lifted = false; Vec line;                             // glue under the bridge
    double take[ST], loose[ST], T[ST] = {0, 0, 0, 0, 0, 0}; bool snapped[ST]; double creep = 0, heldH = 0; bool tuned = false;                                      // the strings: how far each is wound in, and how much slack its windings still hide
    double rod = 0, nut[ST], bone[2], crown[ST]; bool boneOut = false;      // turns of the rod; nut slots over the fret plane; bone over the bridge at strings 6 and 1; crown of the saddle behind the front of its slot
    double shopMin = 0, waitH = 0; unsigned seed; std::mt19937 rng; std::string failure;

    explicit Setup(unsigned sd = 1) : film(GX * GY, 0), soft(GX * GY, 0), flaw(GX * GY, 0), rough(GX * GY, .1), last(GX * GY, 0), seed(sd), rng(sd * 977 + 5) {
        std::uniform_real_distribution<double> u(-1, 1); const double a = u(rng) < 0 ? -1 : 1; off[0] = a * (3.2 + 1.2 * u(rng)) * 1e-3; off[1] = a * (1.6 + 1.2 * u(rng)) * 1e-3;                 // put down by eye
        for (double& v : under) v = 0; for (double& v : skin) v = 0; for (int i = 0; i < ST; ++i) { take[i] = -.004; loose[i] = SLACK; snapped[i] = false; nut[i] = born[i] = (.52 + .05 * u(rng) - .045 * i) * 1e-3; crown[i] = 1.6e-3; }
        bone[0] = .0056; bone[1] = .0052;
    }

    // ---------- what your own bridge, saddle, nut, pins, tuners and neck bolts bring, from the benches where you make them ----------
    // Everywhere 0 means the shop's own, so an old save reads as it always did
    enum { BLANK, SPRING, SLOT, THICK = SLOT + 2, CROWN = THICK + 2, STAND = CROWN + ST, NOTCH = STAND + 2, PINUP = NOTCH + ST, CHIP = PINUP + ST, LOOSE = CHIP + ST, TIPS = LOOSE + ST, ROUND, OWN };
    double own[OWN] = {}, born[ST];                                       // born: the heights of the shop's nut slots, from the seed
    double startBone(int e) const { return own[STAND + e] > 0 ? own[STAND + e] : e ? .0052 : .0056; }
    double startNut(int i) const { return own[NOTCH + i] > 0 ? own[NOTCH + i] : born[i]; }
    double startCrown(int i) const { return own[CROWN + i] > 0 ? own[CROWN + i] : 1.6e-3; }
    double saddleT(int i) const { const double a = own[THICK] > 0 ? own[THICK] : .0032, b = own[THICK + 1] > 0 ? own[THICK + 1] : .0032; return a + (b - a) * i / 5.; }
    double play(int i) const { if (!(own[SLOT] > 0) || !(own[THICK] > 0)) return 0; const double w = own[SLOT] + (own[SLOT + 1] - own[SLOT]) * i / 5.; return std::max(0., w - saddleT(i)); }      // room beside a loose saddle
    double slack0(int i) const { return SLACK * (1 + 500 * own[PINUP + i] + 250 * own[CHIP + i]); }                                                             // ESTIMATE: a ball end that sits high, or on a chipped hole, beds in for longer
    // Hands over what you made. A bridge that is glued stays the bridge that was glued. A new saddle or a new nut starts from its own height again, one that has not changed keeps the work done on it here
    void given(const double* g) {
        static const double most[] = {.02, 5, .008, .008, .008, .008}; double w[OWN]; for (int i = 0; i < OWN; ++i) { const double top = i < CROWN ? most[i] : i < STAND ? .006 : i < NOTCH ? .015 : i < PINUP ? .004 : i < LOOSE ? .02 : i < TIPS ? 1 : i < ROUND ? .01 : 40; w[i] = std::isfinite(g[i]) && g[i] > 0 && g[i] <= top ? g[i] : 0; }
        if (glued) for (int i = BLANK; i < THICK; ++i) w[i] = own[i]; auto differs = [&](int a, int b) { for (int i = a; i < b; ++i) if (std::fabs(w[i] - own[i]) > 1e-4 * std::max(w[i], own[i])) return true; return false; };
        const bool saddle = differs(THICK, NOTCH), nuts = differs(NOTCH, PINUP); double was[ST]; for (int i = 0; i < ST; ++i) was[i] = slack0(i); for (int i = 0; i < OWN; ++i) own[i] = w[i]; for (int i = 0; i < ST; ++i) loose[i] += slack0(i) - was[i];
        if (saddle) { bone[0] = startBone(0); bone[1] = startBone(1); for (int i = 0; i < ST; ++i) crown[i] = startCrown(i); } if (nuts) for (int i = 0; i < ST; ++i) nut[i] = startNut(i); pull(nullptr);
    }
    double thicker() const { return own[BLANK] > 0 ? own[BLANK] - under[NB / 2] - .009 : 0; }                                                                    // your finished bridge against the drawing's 9.0 mm
    double tips() const { return own[TIPS] > 0 ? own[TIPS] * std::min(1., pullAll() / 700) : 0; }                                                                 // how far loose neck bolts let the strings tip the neck, at the saddle
    static const Plate& top() { static const Plate p(woods().front()); return p; }
    static bool covered(double x, double y) { const double sy = -(SCALE - Neck::JOINT); return (std::fabs(x) < HALF && y < sy + .016 && y > sy - .017) || (std::fabs(x) < .0285 && y > -.0915); }      // under the bridge, and under the end of the fretboard
    static double partX(int k) { return HALF * (2. * k / (NB - 1) - 1); }

    // ---------- where the bridge goes ----------
    static double front(int i) { return (3.6 - .48 * i) * 1e-3; }           // front edge of the saddle slot behind the scale line, from the drawing
    bool onMark(int end) const { return off[end] >= -1.05e-4 && off[end] <= 5.5e-4; }         // behind the mark there is still room for the crown; in front of it string 6 runs out of saddle
    double error(int i) const { return off[0] + (off[1] - off[0]) * i / 5.; }
    double reads(int end) const { const int i = end ? 5 : 0; return SCALE + front(i) + error(i); }                    // what the rule says from the nut to the slot
    void slide(int end, double d) { if (glued || masked) return; off[end] = std::clamp(off[end] + d, -.012, .012); shopMin += .02; }

    // ---------- fitting its underside to the dome ----------
    double under_(int k, double tilt) const { const double x = partX(k); return under[k] + x * x / 2 / dome() + tilt * x; }
    double dome() const { return own[ROUND] > 3 && own[ROUND] < 40 ? own[ROUND] : DOME; }     // your own top may have settled flatter or rounder than the drawing
    // Splits and gaps you left beside the binding still show when the finish goes on. v: 31 places from the neck round to the tail, 0 to 1. Only before the first pad touches the wood
    void edges(const double* v) { if (sessions || charge > 0) return; for (double f : film) if (f > 0) return; const auto& o = outline(); const int n = (int)o.size() / 2; const auto& p = top();
        for (size_t c = 0; c < p.cells.size(); ++c) { double d = 1; int k = 0; for (int i = 0; i < n; ++i) { const double e = std::hypot(o[2 * i] - p.cells[c].x, o[2 * i + 1] - p.cells[c].y); if (e < d) { d = e; k = i; } } const double u = double(k) / n, h = (u <= .5 ? u : 1 - u) * 60; const int a = std::min(29, int(h)); flaw[p.index[c]] = d < .008 && std::isfinite(v[0]) ? std::clamp(v[a] + (h - a) * (v[a + 1] - v[a]), 0., 1.) : 0; } }
    // One stroke on sandpaper taped to the top. lean: where the hand presses, -1 the bass wing, 1 the treble wing. Only what touches wears
    void sand(double lean, int strokes = 1) {
        if (glued) return; const double w = 2 * HALF / (NB - 1); for (int s = 0; s < strokes; ++s) { double lo = 0, hi = .002, g0 = 1; for (int k = 0; k < NB; ++k) g0 = std::min(g0, under_(k, -lean * .003));
            for (int q = 0; q < 26; ++q) { const double c = (lo + hi) / 2; double V = 0; for (int k = 0; k < NB; ++k) V += std::max(0., c - (under_(k, -lean * .003) - g0)) * w; (V > SAND ? hi : lo) = c; }
            for (int k = 0; k < NB; ++k) under[k] += std::max(0., lo - (under_(k, -lean * .003) - g0)); shopMin += .04; }
    }
    // Set down by itself it settles where the largest gap is smallest
    Vec seat() const { auto span = [&](double t) { double a = 1, b = -1; for (int k = 0; k < NB; ++k) { const double g = under_(k, t); a = std::min(a, g); b = std::max(b, g); } return b - a; }; double a = -.02, b = .02; for (int i = 0; i < 60; ++i) { const double p = a + (b - a) / 3, q = b - (b - a) / 3; if (span(p) < span(q)) b = q; else a = p; } const double t = (a + b) / 2; Vec g(NB); double m = 1; for (int k = 0; k < NB; ++k) m = std::min(m, g[k] = under_(k, t)); for (double& v : g) v -= m; return g; }
    double gap() const { const Vec g = seat(); return *std::max_element(g.begin(), g.end()); }
    // How much thinner one wing has become than the other
    double tip() const { double m = 0, n = 0; for (int k = 0; k < NB; ++k) { m += under[k] * partX(k); n += partX(k) * partX(k); } return m / n * 2 * HALF; }
    double feeler() const { const Vec g = seat(); int n = 0; for (double v : g) n += v > FEELER; return double(n) / NB; }    // share of the edge where the thinnest blade slips in
    void mask(bool on = true) { if (sessions || dirty || glued) return; masked = on; if (on) shopMin += 20; }

    // ---------- shellac ----------
    void load() { charge = 1; shopMin += .5; }
    // The pad glides from a to b in `seconds`, there and back `passes` times over
    void rub(double x0, double y0, double x1, double y1, double seconds, int passes = 1) {
        const double L = std::hypot(x1 - x0, y1 - y0); if (L < 1e-5) return; if (L > .012) { const int n = int(std::ceil(L / .01)); for (int k = 0; k < n; ++k) rub(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n, seconds / n, passes); return; }      // short steps, so a fast hand and a slow one lay the same film
        const auto& p = top(); dirty = true; const bool slow = L / std::max(seconds, 1e-3) < .05; shopMin += L * passes / .35 / 60;
        for (size_t c = 0; c < p.cells.size(); ++c) { const auto& k = p.cells[c]; if (masked && covered(k.x, k.y)) continue; const double t = std::clamp(((k.x - x0) * (x1 - x0) + (k.y - y0) * (y1 - y0)) / L / L, 0., 1.), d = std::hypot(k.x - x0 - t * (x1 - x0), k.y - y0 - t * (y1 - y0)); if (d > PAD_R) continue;
            // each cell gets its share of the stroke once, however finely the stroke was cut up
            const double chord = 2 * std::sqrt(std::max(0., PAD_R * PAD_R - d * d)), w = std::min(1., L / std::max(chord, 1e-4)) * (1 - .5 * d * d / PAD_R / PAD_R), add = COAT * passes * w * charge; const int g = p.index[c];
            film[g] += add; soft[g] += add; last[g] += add; rough[g] += (.35 - rough[g]) * std::min(1., .12 * passes * w); if (soft[g] > FULL) flaw[g] = std::min(1., flaw[g] + .05 * passes * w); if (slow && soft[g] > 2e-6) flaw[g] = std::min(1., flaw[g] + .06 * w); if (charge < .08 && soft[g] > 2e-6) flaw[g] = std::min(1., flaw[g] + .02 * passes * w); }
        charge *= std::exp(-L * passes / PAD_RUN); polished = false;
    }
    // A pad that stops on wet shellac sticks to it
    void stick(double x, double y) { const auto& p = top(); for (size_t c = 0; c < p.cells.size(); ++c) { const auto& k = p.cells[c]; const int g = p.index[c]; if (soft[g] > 2e-6 && std::hypot(k.x - x, k.y - y) < .022) flaw[g] = std::min(1., flaw[g] + .5); } }
    void rest(double h) { waitH += h; dryH = dirty ? h : dryH + h; if (dirty) { ++sessions; dirty = false; } const double k = std::exp(-h / DRY_H); for (double& v : soft) v *= k; }
    // The apprentice repeats your last session stroke for stroke, thin places and all
    void again(int n) { const Vec one = last; for (int s = 0; s < n; ++s) { for (int g = 0; g < GX * GY; ++g) { film[g] += one[g]; soft[g] += one[g]; if (one[g] > 0) rough[g] += (.35 - rough[g]) * .8; } dirty = true; shopMin += 35; rest(24); } }
    void newSession() { std::fill(last.begin(), last.end(), 0.); }
    double hardness() const { return dirty ? 0 : 1 - std::exp(-dryH / 24 / HARD_D); }
    bool nailMarks() const { return hardness() < .9; }                      // the fingernail test on a scrap finished the same day
    // 1500 grit behind cork, dry: takes the ridges, then the film
    void level(double x0, double y0, double x1, double y1, int passes = 1) {
        const double L = std::hypot(x1 - x0, y1 - y0); if (L < 1e-5) return; if (L > .012) { const int n = int(std::ceil(L / .01)); for (int k = 0; k < n; ++k) level(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, x0 + (x1 - x0) * (k + 1) / n, y0 + (y1 - y0) * (k + 1) / n, passes); return; }
        const auto& p = top(); const bool gummy = nailMarks(); shopMin += L * passes / .35 / 60; polished = false;
        struct Hit { int g; double w, touch; }; std::vector<Hit> hit; double top_ = 0, sum = 0;
        for (size_t c = 0; c < p.cells.size(); ++c) { const auto& k = p.cells[c]; if (masked && covered(k.x, k.y)) continue; const double t = std::clamp(((k.x - x0) * (x1 - x0) + (k.y - y0) * (y1 - y0)) / L / L, 0., 1.), d = std::hypot(k.x - x0 - t * (x1 - x0), k.y - y0 - t * (y1 - y0)); if (d > .026) continue; const int g = p.index[c]; hit.push_back({g, std::min(1., L / (2 * std::sqrt(std::max(1e-9, .026 * .026 - d * d)))), 0}); top_ = std::max(top_, film[g]); }
        if (hit.empty()) return;
        for (auto& h : hit) sum += h.touch = std::exp((film[h.g] - top_) / 8e-6) + .02;                                        // the cork follows the dome but rides on the ridges, and the paper only just reaches the hollows
        for (auto& h : hit) { const double w = h.w * std::min(3., h.touch * hit.size() / sum); film[h.g] = std::max(0., film[h.g] - .3e-6 * passes * w); rough[h.g] *= std::pow(.9, passes * std::max(.5 * h.w, w)); flaw[h.g] = gummy ? std::min(1., flaw[h.g] + .03 * passes * w) : flaw[h.g] * std::pow(.965, passes * w); }
    }
    void polish() { if (nailMarks()) return; for (double& v : rough) v *= .2; for (double& v : film) v = std::max(0., v - .4e-6); polished = true; shopMin += 60; }
    struct Film { double mean = 0, lo = 1, hi = 0, thin = 0, flaw = 0, rough = 0, mass = 0, soft = 0; };
    Film coat() const { Film f; const auto& p = top(); double A = 0; for (size_t c = 0; c < p.cells.size(); ++c) { const auto& k = p.cells[c]; if (covered(k.x, k.y)) continue; const int g = p.index[c]; A += k.dA; f.mean += film[g] * k.dA; f.lo = std::min(f.lo, film[g]); f.hi = std::max(f.hi, film[g]); f.thin += (film[g] < 1.5e-5) * k.dA; f.flaw += (flaw[g] > .25) * k.dA; f.rough += rough[g] * k.dA; f.soft = std::max(f.soft, soft[g]); } f.mass = f.mean * SHELLAC; f.mean /= A; f.thin /= A; f.flaw /= A; f.rough /= A; return f; }

    // ---------- glue ----------
    // Shellac under the bridge: the 1 mm margin if it was masked, all of it if it was not
    void uncover() { opened = true; const bool any = coat().mean > 2e-6; for (int v = 0; v < SV; ++v) for (int u = 0; u < SU; ++u) { const double a = u == 0 || u == SU - 1 ? LEDGE / (2 * HALF / SU) : 0, b = v == 0 || v == SV - 1 ? LEDGE / (DEEP / SV) : 0; skin[v * SU + u] = !any ? 0 : masked ? a + b - a * b : 1; } }      // share of each patch still under shellac: all of it, or the 1 mm line the mask leaves
    void scrape(double u, double v, double reach = .011) { if (glued) return; for (int j = 0; j < SV; ++j) for (int i = 0; i < SU; ++i) { const double x = HALF * (2. * (i + .5) / SU - 1), y = DEEP * ((j + .5) / SV - .5); if (std::hypot(x - u, y - v) < reach) skin[j * SU + i] = std::max(0., skin[j * SU + i] - .35); } shopMin += .05; }
    double bare() const { double b = 0; for (double v : skin) b += v < .02 ? 1 : 1 - v; return b / (SU * SV); }
    void clampAt(double x) { if (glued) return; x = std::clamp(x, -HALF, HALF); for (size_t i = 0; i < clamp.size(); ++i) if (std::fabs(clamp[i] - x) < .02) { if (clock < 0) { clamp.erase(clamp.begin() + i); when.erase(when.begin() + i); } return; } if (clamp.size() >= 3) return; if (clock >= 0) clock += rehearsed ? .4 : 1.6; clamp.push_back(x); when.push_back(clock); shopMin += .5; }        // ESTIMATE: 25 seconds a clamp when it was set out and rehearsed, a minute and a half when it was not
    bool rehearsed = false;
    void spread() { if (glued) return; rehearsed = clamp.size() == 3; clamp.clear(); when.clear(); clock = .8; shopMin += 1; }
    void wait(double min) { if (clock >= 0 && !glued) { clock += min; shopMin += min; } }
    // What the clamps leave open, and the pull that a bridge bent down by force keeps on its glue
    Vec pressed(double* spring = nullptr) const {
        Vec g = seat(); auto c = clamp; std::sort(c.begin(), c.end()); if (spring) *spring = 0; if (c.empty()) return g; auto at = [&](double x) { const double q = std::clamp((x / HALF + 1) / 2 * (NB - 1), 0., NB - 1.); const int i = std::min(NB - 2, int(q)); return g[i] + (g[i + 1] - g[i]) * (q - i); }; Vec o(NB);
        for (int k = 0; k < NB; ++k) { const double x = partX(k); double base; if (c.size() == 1) base = at(c[0]); else if (x <= c.front()) base = at(c[0]) + (at(c[0]) - at(c[1])) / (c[0] - c[1]) * (x - c[0]); else if (x >= c.back()) { const size_t n = c.size(); base = at(c[n - 1]) + (at(c[n - 1]) - at(c[n - 2])) / (c[n - 1] - c[n - 2]) * (x - c[n - 1]); } else { size_t j = 0; while (c[j + 1] < x) ++j; base = at(c[j]) + (at(c[j + 1]) - at(c[j])) * (x - c[j]) / (c[j + 1] - c[j]); } o[k] = std::max(0., g[k] - base); }
        if (spring && c.size() > 1) { const double a = std::max(.02, std::max(-c.front(), c.back())), EI = 18.6e9 * .03 * std::pow(.0075, 3) / 12 * (own[SPRING] > 0 ? own[SPRING] : 1); *spring = 3 * EI * std::max(at(c.front()), at(c.back())) / (a * a * a) / (.01 * .03) * PEEL; }          // ebony wing, 30 mm wide and about 7.5 mm thick, bent like a cantilever. ESTIMATE: it hangs on its last 10 mm
        return o;
    }
    bool glue() { if (glued || clock < 0 || clamp.empty()) return false; line = pressed(&stored); wetness = 1; for (double w : when) wetness = std::min(wetness, std::clamp(1 - (w - 5) / 7., 0., 1.)); glued = true; clock = -1; glueH = 0; return true; }        // open 5 minutes, set by 12, as on the box bench
    double stored = 0, wetness = 1;
    void rejoin() { glued = lifted = false; glueH = -1; clamp.clear(); when.clear(); clock = -1; line.clear(); shopMin += 60; for (double& v : skin) v = std::max(v, .3); for (double& v : take) v = std::min(v, -.004); pull(nullptr); }            // off with a warm palette knife; old glue to scrape
    // Share of the glue line that holds, edges counted hard because a bridge peels from its back edge
    double bond() const { if (!glued) return 0; double s = 0, back = 0; for (int j = 0; j < SV; ++j) for (int i = 0; i < SU; ++i) { const double x = (i + .5) / SU * (NB - 1); const double g = line[int(x)]; const double q = (skin[j * SU + i] < .02 ? 1 : 1 - (1 - ON_FILM) * std::min(1., skin[j * SU + i])) * std::clamp(1 - (g - 1e-4) / 2.5e-4, 0., 1.); s += q; if (j == 0) back += q; } return (.5 * s / (SU * SV) + .5 * back / SU) * wetness; }
    double cured() const { return glueH < 0 ? 0 : 1 - std::exp(-glueH / 6.5); }                                       // ESTIMATE: 97% after the day that repairers give it
    double pullAll() const { double s = 0; for (double v : T) s += v; return s; }
    // How many times over the glue line could carry the strings, today or for years
    double safety(double total, bool years = false) const { const double Z = 2 * HALF * DEEP * DEEP / 6, limit = 2.6e6 * bond() * cured() * (years ? LASTING : 1), load = PEEL * total * ARM / Z + (years ? .5 : 1) * stored; return load > 0 ? limit / load : 99; }

    // ---------- strings ----------
    static double core(int i) { static const double d[ST] = {.46, .41, .36, .33, .4064, .3048}; return PI / 4 * d[i] * d[i] * 1e-6; }      // steel that carries the load, as in Neck.h
    static double behind(int i) { static const double d[ST] = {.062, .104, .146, .146, .104, .062}; return d[i]; }                         // string past the nut and past the saddle
    void fit(const Neck& k) { fitted = &k; fittedAt = k.shopMin; const auto y = k.yields(); give = y[0] + ROCK * ARM; lift = y[1]; }
    double give = 1e-6, lift = 1e-4, fittedAt = -1; const Neck* fitted = nullptr;
    // Tension in each string. They share one neck and one top, so every string you tighten slackens the other five
    void pull(const Neck* k) {
        if (k && (k != fitted || k->shopMin != fittedAt)) fit(*k); const double c = give * (1 + .15 * (1 - std::exp(-creep / 60))); double K[ST], u[ST]; for (int i = 0; i < ST; ++i) { const auto& s = Neck::strings()[i]; K[i] = s.EA / (SCALE + behind(i)); u[i] = take[i] + lift * rod - (slack0(i) - loose[i]) - (boneOut ? .03 : ((own[STAND] > 0 ? startBone(0) + (startBone(1) - startBone(0)) * i / 5. : .0056 - .0004 * i / 5.) - bone_(i)) * .35); if (snapped[i]) u[i] = -1; }
        bool on[ST]; for (int i = 0; i < ST; ++i) on[i] = u[i] > 0; double S = 0; for (int it = 0; it < 12; ++it) { double a = 0, b = 1; for (int i = 0; i < ST; ++i) if (on[i]) { a += K[i] * u[i]; b += K[i] * c; } S = a / b; bool same = true; for (int i = 0; i < ST; ++i) { const bool q = u[i] - c * S > 0; same &= q == on[i]; on[i] = q; } if (same) break; } for (int i = 0; i < ST; ++i) T[i] = on[i] ? std::max(0., K[i] * (u[i] - c * S)) : 0;
    }
    // Turn a tuner button. Returns 0, 1 if the string snapped, 2 if the bridge let go
    int turn(const Neck& k, int i, double turns) { if (!glued || snapped[i]) return 0; take[i] = std::max(-.006, take[i] + turns * GEAR); shopMin += std::fabs(turns) * .012; pull(&k); if (T[i] / core(i) > BREAK) { snapped[i] = true; take[i] = -.004; loose[i] = slack0(i); pull(&k); failure = "String " + std::to_string(6 - i) + " snapped."; return 1; } if (safety(pullAll()) < 1) { lifted = true; for (double& v : take) v = -.004; pull(&k); failure = "The bridge let go."; return 2; } return 0; }
    void replaceString(int i) { snapped[i] = false; take[i] = -.004; loose[i] = slack0(i); shopMin += 6; }
    double freq(int i) const { const auto& s = Neck::strings()[i]; const double mu = s.pull / std::pow(2 * SCALE * s.f, 2); return T[i] > 1e-6 ? std::sqrt(T[i] / mu) / 2 / (SCALE + behindBridge(i)) : 0; }
    double behindBridge(int i) const { return front(i) + error(i) + crown[i]; }
    double sharp(int i) const { const double f = freq(i); return f > 0 ? std::max(-2400., 1200 * std::log2(f / Neck::strings()[i].f)) : -2400; }                      // cents from the open note
    // Everyone to pitch, round and round, as a patient hand would do it
    bool tune(const Neck& k) { if (!glued || boneOut) return false; for (int round = 0; round < 40; ++round) { double worst = 0; for (int i = 0; i < ST; ++i) { if (snapped[i]) return false; if (T[i] < 1) { const int r = turn(k, i, .5); if (r) return false; worst = 999; continue; } const double c = sharp(i); worst = std::max(worst, std::fabs(c)); const double want = T[i] * std::pow(2., -c / 600), d = (want - T[i]) * (SCALE + behind(i)) / Neck::strings()[i].EA; if (turn(k, i, std::clamp(d / GEAR, -1.5, 1.5))) return false; } if (worst < .3) { tuned = true; return true; } } return false; }
    void stretch(const Neck& k, int i) { if (T[i] < 20) return; loose[i] = std::max(loose[i] * .3, own[LOOSE + i] > 0 ? .3 * slack0(i) : 0); shopMin += 1; pull(&k); }
    // Hours pass. Windings bed in, the glue hardens, wood creeps, and a weak bridge lets go
    bool settle(const Neck& k, double h) { waitH += h; dryH += h; if (glueH >= 0) glueH += h; if (pullAll() > 300) { for (int i = 0; i < ST; ++i) if (T[i] > 20) loose[i] = std::max(loose[i] * std::exp(-h / 14), own[LOOSE + i] > 0 ? std::min(loose[i], .3 * slack0(i)) : 0); creep += h; heldH += h; if (safety(pullAll(), creep > 100) < 1) { lifted = true; for (double& v : take) v = -.004; pull(&k); failure = "The bridge has lifted."; return false; } } pull(&k); return true; }

    // ---------- setup ----------
    double bone_(int i) const { return bone[0] + (bone[1] - bone[0]) * i / 5.; }
    // The guitar as it stands now, in the same terms as the neck bench
    Neck::Set lay(const Neck& k) const {
        Neck::Set o = k.bow(pullAll(), rod); const double over = k.saddleGap() - Neck::NEED - thicker() - tips(); for (int i = 0; i < ST; ++i) { o.nut[i] = o.low + nut[i]; o.stand[i] = bone_(i); o.saddle[i] = o.stand[i] - over; o.comp[i] = behindBridge(i); const double x12 = k.slotOr(12); o.action[i] = o.nut[i] + (o.saddle[i] - o.nut[i]) * x12 / (SCALE + o.comp[i]) - k.at(o, 12, i); } return o; }
    double clearOne(const Neck& k, const Neck::Set& o, int i) const { return o.nut[i] + (o.saddle[i] - o.nut[i]) * k.slotOr(1) / (SCALE + o.comp[i]) - k.at(o, 1, i); }                       // open string over fret 1
    static double clearGoal(int i) { return (.5 - .05 * i) * 1e-3; }
    void turnRod(const Neck& k, double to) { shopMin += 1 + 4 * std::fabs(to - rod); rod = std::clamp(to, 0., 2.); pull(&k); }
    void takeBone(const Neck& k, bool out) { boneOut = out; shopMin += 3; pull(&k); }
    // Strokes of the saddle's flat foot on 120 grit. lean as before: the end you press harder loses more
    void sandBone(double lean, int strokes) { if (!boneOut) return; for (int e = 0; e < 2; ++e) bone[e] = std::max(.0002, bone[e] - FILE_BONE * strokes * (1 + .7 * lean * (e ? 1 : -1))); shopMin += .05 * strokes; }
    void newBone() { bone[0] = startBone(0); bone[1] = startBone(1); for (int i = 0; i < ST; ++i) crown[i] = startCrown(i); shopMin += 45; }
    void fileNut(int i, int strokes) { nut[i] = std::max(-.001, nut[i] - FILE_NUT * strokes); shopMin += .08 * strokes; }
    void fillNut(int i) { nut[i] += 5e-4; shopMin += 20; }                  // bone dust and glue, then start that slot again
    void fileCrown(int i, double d) { const double lean = bone_(i) * play(i) / .005; crown[i] = std::clamp(crown[i] + d, 4e-4 - lean, std::max(4e-4, saddleT(i) - 4e-4) - lean); shopMin += 1; }      // a loose saddle leans in its slot and takes its crown with it

    // ---------- mentor and grade ----------
    std::vector<Advice> mentor(const Neck& k) const {
        std::vector<Advice> v; char t[360]; auto add = [&](int s, const std::string& a, const std::string& b, const std::string& c) { v.push_back({s, a, b, c, -1}); };
        if (lifted) { snprintf(t, sizeof t, "The strings pull with %.0f newtons, 12 mm above the top, so they try to roll the bridge forward and peel up its back edge.", 714.); add(2, failure, t + std::string(bare() < .97 ? " There was still shellac under it, and glue does not hold on shellac." : stored > 4e5 ? " It never fitted the dome. The clamps bent it down, and it has been trying to spring back ever since." : cured() < .9 ? " The glue was still green." : " The glue line was too thick, or it had begun to set before the clamps were on."), "Cover the finish with foil on card, warm the bridge until the glue softens, and lift it with a thin knife that does not follow the grain down. Clean both faces, fit it again, and give the glue a full day."); }
        for (int i = 0; i < ST; ++i) if (snapped[i]) { snprintf(t, sizeof t, "String %d snapped.", 6 - i); add(2, t, "A plain first string at pitch already works at more than half of what its steel can bear. Four or five semitones more is the end of it.", "Fit a new string. Watch the note, not the button, and protect your eyes."); }
        if (!glued && (sessions || dirty) && (!onMark(0) || !onMark(1))) add(1, "The finish went on around a bridge that is in the wrong place.", "The bare patch under the mask marks where the bridge will be glued.", "Measure both ends from the nut again: 648.8 mm at string 6 and 646.4 mm at string 1.");
        const Film f = coat(); if (f.flaw > .02) add(1, "The pad has pulled at the film.", dirty && f.soft > FULL ? "Fresh alcohol softens what you laid a minute ago. Past a certain wetness the pad tears it." : "It marks where the pad stopped, ran dry, or met a film that was still soft.", "Stop for today. Let it dry overnight, and level the marks out later. Keep the pad moving, and glide on and off.");
        if (sessions && f.thin > .02 && f.mean > 2e-5) { snprintf(t, sizeof t, "%.0f%% of the top is nearly bare.", 100 * f.thin); add(1, t, "Edges are easy to miss, and that is where sweat and moisture get in.", "Work the edges first in every session, then the middle."); }
        if (f.mean > 9e-5) { snprintf(t, sizeof t, "The film is %.2f mm thick and weighs %.0f grams.", f.mean * 1e3, f.mass * 1e3); add(1, t, "Every gram on the top has to be moved by the strings.", "Level some of it off."); }
        if (tuned && !boneOut) { const auto o = lay(k); if (rod > 1) { snprintf(t, sizeof t, "The rod is %.2f turns from neutral.", rod); add(2, t, "Past one full turn a real builder stops and asks.", "Back it off and look for the real cause."); } else if (o.relief < 0) add(1, "The neck bows backwards.", "The rod pulls harder than the strings, so low frets buzz.", "Loosen it an eighth of a turn at a time.");
            for (int i = 0; i < ST; ++i) if (clearOne(k, o, i) < clearGoal(i) - 1.3e-4) { snprintf(t, sizeof t, "The nut slot of string %d is too deep.", 6 - i); add(1, t, "The open string will rattle on the first fret.", "Fill the slot with bone dust and glue and cut it again, or make a new nut."); break; }
            if (std::min(bone[0], bone[1]) < .0025) add(1, "There is less than 2.5 mm of saddle above the bridge.", "The strings cross it at too shallow an angle to press it down, and the note goes weak. If the action is still too high, the fault is the neck angle.", "Make a new saddle. If that puts the action out of reach, go back to the heel."); }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    struct Check { double relief, action[2], nutOff, tune, worst12, buzz; };
    Check read(const Neck& k) const { Check c{}; const auto o = lay(k); c.relief = o.relief; c.action[0] = o.action[0]; c.action[1] = o.action[5]; c.buzz = 1; for (int i = 0; i < ST; ++i) { c.nutOff = std::max(c.nutOff, std::fabs(clearOne(k, o, i) - clearGoal(i))); c.tune = std::max(c.tune, std::fabs(sharp(i))); c.worst12 = std::max(c.worst12, std::fabs(k.cents(o, i, 12))); for (int n = 0; n <= 14; ++n) c.buzz = std::min(c.buzz, k.room(o, i, n)); } return c; }
    Bench::Grade grade(const Neck& k) const {
        std::vector<std::pair<std::string, bool>> c; const Film f = coat(); const bool on = glued && !lifted && tuned && !boneOut; const Check r = on ? read(k) : Check{};
        c.push_back({"Bridge on its mark, or up to 0.5 mm behind it", onMark(0) && onMark(1)}); c.push_back({"Bridge fits the dome, on bare wood", glued && !lifted && gap() <= FEELER && bare() > .97 && bond() > .9});
        c.push_back({"Shellac 0.03-0.08 mm, whole and unmarked", f.mean >= 3e-5 && f.mean <= 8e-5 && f.thin < .01 && f.flaw < .02 && polished}); c.push_back({"In tune to 1 cent after a week strung", on && r.tune <= 1 && heldH >= 160}); c.push_back({"Neck bow 0.10-0.25 mm", on && r.relief >= .95e-4 && r.relief <= 2.55e-4 && rod <= 1});
        c.push_back({"Strings 2.2-2.8 and 1.5-2.0 mm over fret 12", on && r.action[0] >= .00215 && r.action[0] <= .00285 && r.action[1] >= .00145 && r.action[1] <= .00205}); c.push_back({"Nut slots within 0.06 mm", on && r.nutOff <= 6e-5}); c.push_back({"Fret 12 true to 2 cents, no buzz to fret 14", on && r.worst12 <= 2.05 && r.buzz >= 0});
        int n = 0; while (n < (int)c.size() && c[n].second) ++n; static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}}; const int l = n >= 8 ? 3 : n >= 6 ? 2 : n >= 3 ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
    }
    // A neck with every step done well, lent to a player who has not finished one
    static const Neck& lent() { static const Neck n = [] { Neck k(4); const double up = (.0016 - k.gap0) * Neck::HEEL_H / Neck::TO_SADDLE, over = -k.side0 * Neck::CHEEKS / Neck::TO_SADDLE; double h[4] = {over / 2, -over / 2, up + over / 2, up - over / 2}; const double m = std::min({h[0], h[1], h[2], h[3], 0.}); for (int i = 0; i < 4; ++i) k.heel[i] = h[i] - m; k.sawRest(false); for (int s = 0; s < Neck::NS; ++s) for (int a = 0; a < Neck::NA; ++a) k.r[s * Neck::NA + a] = Neck::goal(Neck::station(s), Neck::angle(a)) + 1e-4; k.tapRest(); k.ink(); for (int i = 0; i < 60 && k.inkLeft(); ++i) for (int l = 0; l < 3; ++l) k.level(l, 6e-6); k.crownThem(); return k; }(); return n; }
};
}
