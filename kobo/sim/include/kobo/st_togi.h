// Sharpening: one neglected plane iron and one 24 mm chisel, two waterstones, a small hammer and the plane's own body.
// Engine-independent C++17. Inside this file an edge is measured in micrometres and a tool in millimetres, because that is how a maker thinks of them. The door, st_togi.cpp, takes and gives metres.
// S: on a page somebody opened. S-snip: seen only in a search result. C: calculated, the sum is shown. E: our own estimate, chosen so that the times and the feel are believable. Never show an E figure to the player as a fact.
#pragma once
#include "Station.h"
#include <array>
#include <random>
namespace kobo {

// ---------- what an edge does: the functions that every bench may read ----------
// w is the width of the worn, blunt strip at the edge in micrometres. Lengths t in micrometres
namespace edge {
inline double lim(double x, double a, double b) { return std::max(a, std::min(b, x)); }
inline double sind(double d) { return std::sin(d * 3.14159265358979 / 180); }
inline double tmin(double w) { return 5 + 3 * w; }                                                       // E. The thinnest shaving that starts at all. Fits two points: a contest shaving of 9 um from a fresh edge (Kenney, S), and a 50 um shaving that fails at 14.6 um (Beach, S-snip)
inline double bite(double t, double w) { return t * lim((t / tmin(w) - 1) / .5, 0, 1); }                  // E. What an iron set to t really takes
inline double drag(double w) { return 1 + w / 12; }                                                       // E. Effort compared with a perfect edge
inline double bond(double w) { return 1 - .3 * lim((w - 12) / 12, 0, 1); }                                // E. Strength of a glue face cut by this edge. That a dull knife crushes the cells is S-snip. How much strength is lost is not known, so say "weaker" and never a figure
inline double tear(double t, double w, double gap, double a) { return 2 * a * t * (1 + w / 12) * lim((gap - .1) / .7, .1, 1); }   // E, sourced in direction only. Depth of tear-out in um. gap: chip breaker to edge, mm. a: 0 with the grain, 1 against it
// Wear in um for each metre of cut. J Janka hardness in N, hard 1.5 for ebony and 1 for the rest (E), clear the room under the bevel in degrees
inline double wear(double J, double hard, double gap, double clear, bool end) {
    return .067 * std::sqrt(J / 2760) * hard                                                             // C: a Japanese iron in Douglas fir, 9 pixels of 1.82 um after 243.8 m (Beach, S-snip). Douglas fir 2760 N (S). The square root is E
         * (1 + .5 * lim((.4 - gap) / .3, 0, 1)) * std::pow(10 / std::max(3., clear), 1.41) * (end ? 3 : 1); }   // a close chip breaker wears the iron faster (E). 1.41 = ln(2268/1226)/ln(17/11) (C, Old Chips, S-snip). End grain three times as hard (E)
}

class Togi {
public:
    static constexpr int N = 15;                                                                         // stations across an edge
    static constexpr double BETA = 28, BED = 38, HARD = 2.0;                                             // degrees: our bevel (E, inside 27.5 to 30, S-snip) and the bed (S-snip, 39 by Hunter, S). HARD: thickness of the hard steel, mm (E, sources say 1 to 3)
    static constexpr double KUT[2] = {.25, .05}, WEAR[2] = {.30, .10}, SCR[2] = {7, 1.5};                 // um a stroke there and back at 30 N on the plane iron (E). um of hollow the stone gains a stroke (E). Deepest scratch, half the grain of 14 and 3 um (C, grains S-snip)
    static constexpr double TRAVEL = 160, TRIP = 12, RUB = 200, WET = .2;                                 // mm the edge may travel on the stone. One drag there and back counts as 12 strokes, 200 mm of rubbing on the plate as one rub, and under WET the stone clogs (E; that a dry stone clogs is Odate, S)
    static constexpr double FINGERS = 40;                                                                // mm behind the edge. Further back than this the weight lies on the heel of the bevel (E)
    static constexpr double PECK[3] = {.05, .12, .25};                                                    // J. A 115 g hammer falling 5 cm gives .056 (C, m g h)
    using Row = std::array<double, N>;

    struct Iron {
        double W = 57, area = 1, beta = BETA, round = 0, camber = 0, scr = 1.5, back = 0, seat = 0, cutHeel = 0, finW = 0, finNick = 0, strokes[2] = {0, 0}; int side = 1, passes = 0, made = 0, idle = 0; bool torn = false, cracked = false; Row w{}, nick{}, cut{}, burr{}, land{}, lift{}, felt{};
        double x(int i) const { return ((i + .5) / N - .5) * W; }
        double need(int i) const { return 4 * w[i] + edge::sind(beta) * nick[i]; }                        // um of steel, square to the bevel, before the edge is new. C: the worn strip is under .10 mm on the chip side (Beach, S-snip), .10 mm x sin 28 = 48 um at w = 12, so 4
        double weld() const { return HARD / edge::sind(beta); }                                           // where the bright steel ends, mm from the edge along the bevel. 4.26 at 28 degrees (C)
        double apex() const { return .7 * std::pow(scr / 7, .813); }                                      // C, through .7 um after a 1000 stone and .2 um after a 6000 (Science of Sharp, S-snip)
        double now(int i) const { double v = std::max(apex(), std::min(w[i], std::max(0., need(i) - cut[i]) / 4)); if (burr[i] > 1 || torn) v = std::max(v, 1.5); if (land[i] <= 0) v = std::max(v, 15.); return v; }   // the strip that would be left if you stopped here
        double nickNow(int i) const { return std::max(0., std::min(nick[i], std::max(0., need(i) - cut[i]) / edge::sind(beta))); }
        double clear() const { return BED - beta - round; }
        double top(const Row& a) const { return *std::max_element(a.begin(), a.end()); }
        double low(const Row& a) const { return *std::min_element(a.begin(), a.end()); }
        double wMean() const { double s = 0; for (double v : w) s += v; return s / N; }
        bool fresh() const { return top(w) < 1 && top(nick) <= 5; }                                       // black under the lamp
    };

    unsigned seed; Iron iron[2]; int sel = 0, g = 0, face = 1, others = 0; double dish[2] = {60, 36}, mark[2] = {0, 0}, rubs[2] = {0, 0}, dry = 0, water = 0, force = 30, shopMin = 0, over = 0;
    double lastY = 0, lo = 0, hi = 0, v = 0, trip = 0;
    double outL = -.10, outR = -.08, gap = 2.0; int seated = 0, taps = 0, pulls = 0, crushed = 0; Row last{}, slots{}; double lastWide = 0, lastMean = 0; int lastFault = 0, good = 0;
    int pine = 0, pineIron = 0, tone = 0, pecks = 0; double worked = 0, crackX = 0;

    explicit Togi(unsigned s = 1) : seed(s) {                                                             // every seeded value comes from the seed, so the same number gives the same neglected tools (E)
        std::mt19937 r(s); auto u = [&](double a, double b) { return a + (b - a) * (r() % 10001) / 10000.; };
        setup(iron[0], 57, 1, u(12, 16)); iron[0].nick[3 + int(u(0, 8.99))] = u(20, 50);
        setup(iron[1], 24, 57 * 14.06 / (24 * 11.08), u(11, 14)); outL += u(-.03, .03);                    // the chisel's bevel is a third of the size, so the same force cuts three times as fast (C)
    }
    static void setup(Iron& b, double W, double area, double w) { b.W = W; b.area = area; b.w.fill(w); for (int i = 0; i < N; ++i) b.land[i] = .25 + .9 * std::pow(2 * b.x(i) / W, 2); }

    // Every field once, in one order. Undo, saving and loading all use this. Add new fields at the end, and let 0 mean "as it was before", because an old save gives 0 for them
    template <class IO> void io(IO& o) { o.n(seed); o.n(sel); o.n(g); o.n(face); o.n(others); for (int k = 0; k < 2; ++k) { o.d(dish[k]); o.d(mark[k]); o.d(rubs[k]); } o.d(dry); o.d(water); o.d(force); o.d(shopMin); o.d(over); o.d(lastY); o.d(lo); o.d(hi); o.d(v); o.d(trip); o.d(outL); o.d(outR); o.d(gap); o.n(seated); o.n(taps); o.n(pulls); o.n(crushed); for (double& q : last) o.d(q); for (double& q : slots) o.d(q); o.d(lastWide); o.d(lastMean); o.n(lastFault); o.n(good); o.n(pine); o.n(pineIron); o.n(tone); o.n(pecks); o.d(worked);
        for (Iron& b : iron) { o.d(b.W); o.d(b.area); o.d(b.beta); o.d(b.round); o.d(b.camber); o.d(b.scr); o.d(b.back); o.d(b.seat); o.d(b.cutHeel); o.d(b.finW); o.d(b.finNick); o.d(b.strokes[0]); o.d(b.strokes[1]); o.n(b.side); o.n(b.passes); o.n(b.made); o.n(b.idle); o.n(b.torn); o.n(b.cracked); for (Row* a : {&b.w, &b.nick, &b.cut, &b.burr, &b.land, &b.lift, &b.felt}) for (double& q : *a) o.d(q); } o.d(crackX); }
    // A save that was cut off, or one with nonsense in it, still opens: what is missing goes back to how it was found
    void mend() { Togi n(seed); auto bad = [](double q) { return !std::isfinite(q); };
        for (int k = 0; k < 2; ++k) { Iron& b = iron[k]; const Iron& a = n.iron[k]; bool off = bad(b.beta) || b.beta < 15 || b.beta > 60 || bad(b.scr) || b.scr <= 0 || std::fabs(b.W - a.W) > .1; for (const Row* q : {&b.w, &b.nick, &b.cut, &b.burr, &b.land, &b.lift, &b.felt}) for (double z : *q) off |= bad(z); if (!off && b.top(b.w) <= 0) off = true; if (off) b = a; b.area = a.area; for (double* q : {&b.round, &b.camber, &b.back, &b.seat, &b.cutHeel, &b.finW, &b.finNick, &b.strokes[0], &b.strokes[1]}) if (bad(*q)) *q = 0; if (b.side != 1 && b.side != -1) b.side = 1; if (bad(dish[k]) || dish[k] < 0) dish[k] = n.dish[k]; }
        if (lastFault < 0 || lastFault > PATCHY) lastFault = 0; for (int* q : {&others, &seated, &taps, &pulls, &crushed, &good, &pine, &pecks}) if (*q < 0) *q = 0; sel = sel == 1; g = g == 1; if (face != 1 && face != -1) face = 1; if (bad(force) || force < 3) force = 30; for (double* q : {&water, &shopMin, &v, &trip, &lastY, &lo, &hi, &outL, &outR, &gap, &dry, &over, &mark[0], &mark[1], &rubs[0], &rubs[1], &lastWide, &lastMean, &worked, &crackX}) if (bad(*q)) *q = 0; for (Row* a : {&last, &slots}) for (double& q : *a) if (bad(q)) q = 0; if (!seated && !taps) { outL = n.outL; outR = n.outR; gap = n.gap; } }

    // ---------- 1. flatten the stone ----------
    void turnStone(int k) { g = k == 1; shopMin += .1; }
    void splash() { water = 1; dry = 0; shopMin += .05; }
    void pencil() { mark[g] = std::max(dish[g], 1e-9); over = 0; shopMin += .2; }
    double left(int k) const { return mark[k] > 0 && dish[k] > 0 ? std::sqrt(edge::lim(dish[k] / mark[k], 0, 1)) : 0; }   // the pencil that is left fills this share of the half length and half width. C: the hollow is a shallow bowl, a paraboloid
    void plate(double mm) { const double n = mm / RUB; water = std::max(0., water - .008 * n); dry = water < WET ? dry + n : 0; shopMin += n / 30; if (dry > 5) return;   // dry, the plate clogs after five rubs (E)
        rubs[g] += n; if (dish[g] <= 0) { over += n; return; } dish[g] = std::max(0., dish[g] - (g ? 1. : 2.) * n); if (dish[g] < 1e-9) dish[g] = 0; }   // um a rub, 2 on the 1000 side and 1 on the 6000 side (E)

    // ---------- 2. tap out the back ----------
    // How the hammer sounds y mm from the edge: 0 a dull tock on soft iron, 1 a glassy tick near the weld, 2 a ping on the hard steel, 3 dead, near the thick heel
    int ring(double y) const { const double w = iron[0].weld(); return y < w ? 2 : y < 1.5 * w ? 1 : y > 12 ? 3 : 0; }
    // One burst of ten light pecks, 6 seconds, x mm from the middle and y mm from the edge along the bevel, each of E joules
    void peck(double x, double y, double E) { Iron& b = iron[0]; if (b.cracked) return; const double w = b.weld(); tone = ring(y); shopMin += .1; ++pecks;
        if ((y < w && E > .02) || (y < 1.5 * w && E > .1) || E > .2) { b.cracked = true; crackX = x; return; }           // the limits are E. That hard steel cracks when it is struck, or struck too hard: Speetjens (S). That the iron nearest the steel is dangerous too: S-snip
        const double p = y < w ? 0 : y <= 12 ? 1 : .4; for (int i = 0; i < N; ++i) b.lift[i] += 4 * E / .05 * p * std::exp(-std::pow((x - b.x(i)) / 5, 2)); }   // um the edge is pushed toward the back (E)
    void rubSafe() { Iron& b = iron[0]; for (double& q : b.land) q += .1; b.back = std::max(0., b.back - .1); shopMin += 4; }   // without a hammer: the whole back on the 1000 side. Slow, and it uses up the hollow (E)
    void grind() { Iron& b = iron[0]; const int m = b.made; setup(b = Iron(), 57, 1, 20); b.made = m; shopMin += 120; seated = 0; }                     // back past the crack on a wet stone, two hours (E)

    // ---------- 3. the bevel ----------
    // n strokes there and back on stone k. e: how far the hands hold the blade off its own bevel, degrees. s: weight to one side, -.5 to .5. rate: strokes a second, 1 is normal
    void hone(int k, double n, double P = 30, double e = 0, double s = 0, double rate = 1, double spread = .8, bool wet = true) {
        Iron& b = iron[sel]; if (b.cracked || n <= 0) return; mark[k] = 0; b.felt.fill(0);
        e = (std::fabs(e) <= .5 ? 0 : e) + std::max(0., rate - 1.5);                                      // a wide bevel seats itself, and haste rocks the blade a degree for every extra stroke a second (E)
        const double dh = KUT[k] * b.area * P / 30 * n * (wet ? 1 : .3), m = 1 - std::exp(-dh / 20);       // the bevel remembers its last 20 um of steel (E). Exponential, so that ten small moves and one long one come to the same
        b.round += (std::max(0., e) - b.round) * m; b.camber += (.25 * dish[k] - b.camber) * m; b.seat = e; dish[k] += WEAR[k] * n * P / 30 * (1 - .8 * spread); b.strokes[k] += n; shopMin += n / 60;
        if (e < -.5) { b.beta -= .01 * dh; b.cutHeel += n; return; }                                      // the weight is on the heel: the edge never touches the stone (S-snip), the rate is E
        b.cutHeel = 0;
        for (int i = 0; i < N; ++i) { const double d = dh * (1 + s * 2 * b.x(i) / b.W); b.cut[i] += d; b.land[i] -= d / 1000 / edge::sind(b.beta); const double o = 2 * (b.cut[i] - b.need(i));   // C, geometry: the flat behind the edge shrinks as the edge moves back
            if (!k) b.burr[i] = edge::lim(o, 0, 200); else { const double q = std::max(b.burr[i], edge::lim(o, 0, 40)); b.burr[i] = q > 40 ? 40 + (q - 40) * std::exp(-dh / 5) : q; } }   // E. Hundreds of microns after a 1000 stone is S-snip
        if (b.top(b.burr) > 0) b.side = 1; b.scr = k ? std::max(SCR[1], b.scr - dh) : SCR[0]; }

    // the thumb, drawn from the back out over the edge, x mm from the middle. It never moves along the edge, and there is no way to ask for that. Gives how many places caught
    int feel(double x) { Iron& b = iron[sel]; int c = 0; for (int i = 0; i < N; ++i) if (std::fabs(b.x(i) - x) <= 8) { b.felt[i] = b.burr[i] >= 10 ? 2 : 1; c += b.burr[i] >= 10; } shopMin += .05; return c; }
    int caught() const { int c = 0; for (double q : iron[sel].felt) c += q == 2; return c; }
    int touched() const { int c = 0; for (double q : iron[sel].felt) c += q > 0; return c; }
    bool burrAll() const { return iron[sel].low(iron[sel].burr) >= 10; }

    // ---------- 4. turn the burr off ----------
    // Ten light strokes. f 1: back down, -1: bevel down. raised: how far the blade was lifted off the back, degrees
    void turn(int f, double P = 8, double raised = 0) { Iron& b = iron[sel]; if (b.cracked) return; ++b.passes; shopMin += .15; b.felt.fill(0);
        if (P > 20 && b.top(b.burr) > 20) { b.torn = true; b.burr.fill(0); }                              // E
        else if (f == b.side) { for (double& q : b.burr) if (q > 0) q = std::min(q, std::max(.35 * q, .05 * P)); b.side = -b.side; b.idle = 0; }   // E. Each turn wears it to a third, but a heavy hand raises a little of its own: .05 um for each newton
        else ++b.idle;                                                                                   // the burr is lying on the other side, so nothing happens
        if (f == 1) { if (sel) for (double& q : b.land) if (q < 1) q += .02; b.back = raised > .5 ? std::max(b.back, raised) : std::max(0., b.back - .1); for (int i = 0; i < N; ++i) { const double q = std::min(5., b.lift[i]); b.lift[i] -= q; b.land[i] += q / 20; } } }   // the hollow rises 20 um a millimetre behind the flat (E)
    void finish() { Iron& b = iron[sel]; if (b.cracked || !working()) return; Row w = b.w, k = b.nick; for (int i = 0; i < N; ++i) { w[i] = b.now(i); k[i] = b.nickNow(i); } b.w = w; b.nick = k; b.finW = b.top(w); b.finNick = b.top(k); b.cut.fill(0); b.burr.fill(0); b.felt.fill(0); b.torn = false; b.side = 1; b.passes = b.idle = 0; ++b.made; b.strokes[0] = b.strokes[1] = 0; face = 1; trip = 0; shopMin += .5; if (!sel) seated = 0; pine = 0; }
    bool working() const { const Iron& b = iron[sel]; return b.top(b.cut) > 0 || b.torn; }                // steel has come off since the last finished edge
    // pare the end grain of a pine block. 3 whole and shiny, 2 breaks and looks dull, 1 dust and crushed fibres (S for the test, E for the limits)
    int pare() { const double w = iron[sel].top(iron[sel].w); pine = w < 1 ? 3 : w <= 3 ? 2 : 1; pineIron = sel; shopMin += .5; return pine; }
    void jig() { Iron& b = iron[sel]; b.beta = BETA; b.round = 0; b.cut.fill(0); b.burr.fill(0); b.scr = 7; b.w.fill(std::max(b.wMean(), 10.)); shopMin += 40; }   // set the angle again with a guide (E)

    // ---------- the hand on the stone ----------
    double lean(double along) const { return along <= FINGERS ? 0 : -std::min(3., .75 + (along - FINGERS) / 20); }   // where the fingertips press, mm behind the edge, and how far that tips the blade (E)
    void start(double y) { lastY = lo = hi = y; v = 0; }
    void turnOver() { face = -face; trip = 0; shopMin += .05; }
    // The hand has moved the edge to y mm along the stone in dt seconds. job 0: hone on the stone that is up. 1: turn off the burr, on the 6000 side. 2: rub the back after tapping
    int drawTo(double y, double dt, double along, double side, int job) {
        y = edge::lim(y, -TRAVEL / 2, TRAVEL / 2); const double d = std::fabs(y - lastY), t = d / (2 * TRAVEL); lastY = y; if (d <= 0) return 0; dt = edge::lim(dt, .001, 1); v += (std::min(t / dt, 6.) - v) * (1 - std::exp(-dt / .4)); const double n = TRIP * t;
        lo += (y - lo) * (1 - std::exp(-n / 60)); hi += (y - hi) * (1 - std::exp(-n / 60)); lo = std::min(lo, y); hi = std::max(hi, y); const bool wet = water >= WET; water = std::max(0., water - .01 * n);   // .01 a stroke: eight drags from full to dry (E)
        if (job == 0) { hone(g, n, 30, lean(along), edge::lim(side, -1, 1) * .5, v, edge::lim((hi - lo) / TRAVEL, 0, 1), wet); return 0; }
        if (!wet) { dry = 6; return 0; } trip += t / .85; int k = 0; while (trip >= 1) { trip -= 1;   // a drag that stops a little short of both ends is still ten strokes
            if (job == 1) turn(face, force, std::max(0., v - 1.5)); else { const int s = sel; sel = 0; turn(1, 8, std::max(0., v - 1.5)); sel = s; } ++k; } return k; }

    // ---------- 5. set the iron ----------
    void wedge() { Togi n(seed); outL = n.outL; outR = n.outR; gap = n.gap; seated = 1; lastFault = 0; good = 0; lastWide = lastMean = 0; last.fill(0); slots.fill(0); shopMin += 1; }   // iron and chip breaker go into the body by hand, edge still inside the mouth
    void head(double at, double q = 1) { if (iron[0].cracked) return; const double d = .02 * q; outL += d * edge::lim(1 - at, 0, 1); outR += d * edge::lim(1 + at, 0, 1); ++taps; shopMin += .05; }   // mm, light q = 1 or firm q = 3 (E)
    void tail(int side, double q = 1) { outL -= (side < 0 ? .035 : .025) * q; outR -= (side < 0 ? .025 : .035) * q; ++taps; shopMin += .05; }      // the back end of the body (E)
    void cap(double q = 1) { gap = gap - .15 * q; if (gap < 1e-9) gap = 0; outL += .004 * q; outR += .004 * q; ++taps; shopMin += .05; if (gap <= 0) { for (double& w : iron[0].w) w = std::max(w, 3.); ++crushed; } }   // it drags the iron along (S-snip), the amounts are E. At 0 it has run over the edge
    void capBack() { gap += .1; ++taps; shopMin += .2; }
    int capSays() const { return gap <= 0 ? 0 : gap < .12 ? 1 : gap <= .25 ? 2 : gap <= .505 ? 3 : 4; }     // over the edge, too close, for wild grain, for ordinary work (S-snip), too far back
    double out(int i) const { const Iron& b = iron[0]; const double q = -2 * b.x(i) / b.W; return std::max(0., 1000 * ((outL + outR) / 2 + (outR - outL) / 2 * q) - b.camber * q * q); }   // um the edge stands out of the sole at station i. Left and right are as you see them along the sole. The iron goes in with its bevel down, so its own left lies on the right. We take the shaving to be as thick as that, which holds only for a well kept sole
    double shaving(Row& t) const { int n = 0; for (int i = 0; i < N; ++i) { t[i] = edge::bite(out(i), iron[0].w[i]); n += t[i] > 0; } return iron[0].W * n / N; }
    // what is wrong with the last shaving. 0 nothing, 1 nothing out, 2 dust, 3 chip breaker over the edge, 4 it packs, 5 concertina, 6 to one side, 7 a slot, 8 narrow, 9 too thick, 10 too thin, 11 the chip breaker is too far back, 12 the flat behind the edge has run out, 13 only part of the edge is sharp
    enum { FINE, INSIDE, DUST, OVER, PACK, FOLD, SKEW, SLOT, NARROW, THICK, THIN, OPEN, HOLLOW, PATCHY };
    void pull(double metres = .5) { Iron& b = iron[0]; lastWide = shaving(last); int n = 0; double s = 0, o = 0; for (int i = 0; i < N; ++i) { n += last[i] > 0; s += last[i]; o = std::max(o, out(i)); slots[i] = b.nick[i] > 5 ? b.nick[i] : 0; } lastMean = n ? s / n : 0; ++pulls; shopMin += .1;
        const double dead = b.top(b.w); const bool part = n && n < N && dead > 3;
        lastFault = b.cracked ? DUST : o <= 0 ? INSIDE : gap <= 0 ? OVER : !n ? DUST : part ? (b.low(b.land) <= 0 ? HOLLOW : PATCHY) : b.back > .5 ? PACK : gap < .12 ? FOLD : std::fabs(outL - outR) > .0101 ? SKEW : b.top(slots) > 0 ? SLOT : gap > .505 ? OPEN : lastWide < 54 ? NARROW : lastMean > 50.5 ? THICK : lastMean < 29.5 ? THIN : FINE; good += lastFault == FINE;
        for (int i = 0; i < N; ++i) if (last[i] > 0) b.w[i] += edge::wear(2270, 1, gap, b.clear(), false) * metres; }   // Sitka spruce, 2270 N (S)
    // A whole soundboard, both leaves from 4.5 to 2.9 mm in .05 mm shavings with half overlap: 242 m (C)
    void work(double metres = 242) { Iron& b = iron[0]; const double k = edge::wear(2270, 1, gap > 0 ? gap : .4, b.clear(), false); for (double& w : b.w) w += k * metres; worked += metres; }
    bool set() const { return good > 0; }
    void rest() { if (iron[0].fresh() && iron[1].fresh()) { others = 1; shopMin += 3 * 10; } }               // the small plane and the other two chisels, the same work three times over (E)

    // ---------- what the mentor sees, worst first ----------
    // tool: 0 flat, 1 ura, 2 hone, 3 burr, 4 dai
    std::vector<Advice> mentor(int tool) const {
        std::vector<Advice> a; const Iron& b = iron[sel]; const Iron& k = iron[0]; auto say = [&](int s, const char* w, const char* y, const char* f, int e) { a.push_back({s, w, y, f, e}); };
        if (tool == 0) {
            if (dry > 5) say(1, "The plate has stopped cutting.", "It is dry and full of mud.", "Splash water on the stone and go on.", 1);
            else if (over > 10) say(0, "It is flat already.", "More rubbing only wears the stone away.", "Turn it over, or go on to the iron.", 2);
            else if (dish[g] <= 0 && mark[g] > 0) say(0, "The last mark has gone.", g ? "Both kinds of stone go hollow, and the fine one keeps your back flat." : "The rim went first and the middle last. That is how you know it is flat.", g ? "Rinse off every grain before you use it." : dish[1] > 20 ? "Rinse it, turn it over and do the 6000 side." : "Now the iron.", 3 + g);
            else if (rubs[g] > 4 && left(g) > .5) say(0, "The rim goes first.", "The middle of the stone is the lowest place, so its marks go last.", "Wait for the middle.", 5); }
        if (tool == 1) {
            if (k.cracked) say(2, "A click, and a thin dark line in the bright steel.", "The steel has cracked. Hard steel cannot bend, and no stroke on a stone closes a crack.", "Undo it here. In life you would grind back past the crack.", 10);
            else if (pecks && tone == 3) say(0, "You are far from the edge.", "Near the heel the iron is thick, and most of the blow is lost.", "Come closer to the middle of the grey iron.", 12);
            else if (pecks && tone == 1) say(1, "The sound has turned glassy.", "You are close to the weld. A harder blow here would crack the blade.", "Back to the middle of the grey iron.", 11);
            else if (k.top(k.lift) > 22) say(0, "That is enough lift for one round.", "You are after a line, not a wide band.", "Rub the back on the 6000 stone and look.", 13);
            else if (k.low(k.land) >= .495 && k.top(k.lift) < 1) say(0, pecks ? "The shiny line runs from corner to corner." : "It does not need this today.", pecks ? "There is flat steel behind the whole edge again." : "The flat is half a millimetre or more everywhere. Tapping is a repair, not a habit.", "Leave the hammer alone and go on to the bevel.", 14); }
        if (tool == 2) {
            if (b.cracked) say(2, "This iron is cracked.", "No stroke on a stone closes a crack.", "Undo it at the hammer, or grind back past the crack.", 20);
            if (b.low(b.land) <= 0 && b.strokes[0] > 0) say(2, "The flat behind the edge has run out.", "There the edge ends in the hollow, and it cannot get sharp.", sel ? "Lay the back of the chisel on the flat stone and rub until the flat is there again. Then sharpen." : "Tap out the back at that place.", 21);
            if (b.cutHeel >= 36) say(b.cutHeel > 400 ? 2 : 1, "Your weight is on the back of the bevel.", "You are polishing the soft iron. The edge does not touch the stone, and the burr will never come.", "Fingers forward, close behind the edge.", 22);
            if (b.round > .5) say(b.round > 1.5 ? 2 : 1, "The blade is rocking.", "You draw faster than your hands can hold it flat, and the bevel gets a belly.", "Slow down. The next strokes that lie flat take it out again.", 23);
            if (dish[0] > 40 && !g && b.strokes[0] > 0) say(1, "There is light under the straightedge.", "A hollow stone teaches the edge its own shape.", "Flatten the stone first.", 24);
            if (g && working() && !burrAll() && b.strokes[1] > 12) say(1, "Did your thumb find anything?", "Without a burr all the way across, the fine stone only polishes a dull edge.", "Go back to the 1000 side.", 25);
            if (water < WET && b.strokes[g] > 0) say(0, "The stone has gone dry.", "Dry, it clogs and hardly cuts.", "Water.", 26);
            if (b.beta < (sel ? 24 : 26)) say(1, "The bevel has become thin.", "Thin edges chip sooner, most of all in hard wood. Many makers keep a plane iron at 27.5 to 30 degrees.", "Set the angle again with a guide.", 28);
            if (caught() == N) say(0, "A catch from corner to corner.", "The bevel has met the back, and that turned up a thread of steel.", g ? "Go on until the grey scratches are gone." : "Wash your hands and go to the 6000 side.", 29);
            else if (touched() == N && caught() > 0) say(0, caught() >= N - 3 ? "One place does not catch." : "It does not catch everywhere yet.", caught() >= N - 3 ? "That is the nick. The rest must come down to the bottom of it." : "Where it is smooth, the bevel has not reached the back.", "Back to the 1000 side, with a little more weight over that place.", 30);
            else if (touched() == N) say(0, "Nothing to feel yet.", "The bevel has not reached the back.", "Go on with the 1000 side.", 31);
            if (caught() < N && b.low(b.land) > 0 && b.low(b.land) < .2 && b.strokes[0] > 60 && !sel) b.low(b.land) < .08 ? say(1, "The flat behind the edge is almost used up.", "A few more minutes on the stone and the edge ends in the hollow.", "Stop as soon as the burr is there, and tap out the back before the next time.", 27) : say(0, "The flat behind the edge is getting narrow.", "Every sharpening eats a little of it.", "Tap it out next time.", 27); }
        if (tool == 3) {
            if (b.torn) say(2, "The burr tore off.", "Above 20 newtons a long burr breaks, and it takes a little of the edge with it.", "Undo it, or raise a new burr on the 1000 side.", 40);
            else if (!working() && b.made && b.fresh()) say(0, "Nothing to see. That is how it should look.", "An edge this thin throws no light back.", "Try it on the pine.", 41);
            else if (!working() && b.made) say(1, b.top(b.w) > 12 ? "The edge is still white." : "There is still light on the edge.", b.top(b.nick) > 5 ? "The bright dot is what is left of a nick." : "Where it shines, it is blunt.", b.top(b.w) > 3 || b.top(b.nick) > 5 ? "Back to the 1000 side until the burr comes everywhere." : "Back to the 6000 side, and lighter at the end.", 42);
            else if (b.back > .5) say(1, "The back is getting round.", "You draw too fast and lift the blade off the stone. Then shavings pack under the chip breaker.", "Slow down and lay it dead flat. A few calm passes mend it.", 43);
            else if (b.idle > 1) say(0, "You are stroking the empty side.", "The burr is lying on the other one.", "Turn the blade over.", 44);
            else if (dry > 5) say(0, "The stone has gone dry.", "Dry, it does nothing.", "Water.", 45);
            else if (!burrAll() && b.passes == 0 && working()) say(1, "There is no burr all the way across yet.", "What has no burr has not met the back, so it stays dull.", "Go back to the 1000 side first.", 46);
            else if (force > 20 && b.top(b.burr) > 1 && b.passes) say(0, "Lighter.", "A heavy hand turns up a new burr as fast as it wears the old one off.", "Press less with every turn.", 47);
            else if (b.passes > 1 && b.top(b.burr) <= 1 && working()) say(0, "Your thumb finds nothing on either side.", "The burr is gone.", "Dry the blade and look at it under the lamp.", 48); }
        if (tool == 4) {
            static const char* T[14][3] = {{"Listen to that.", "Full width, even, and thin enough to read through.", "This plane is ready for a soundboard."}, {"The iron is still inside the body.", "Nothing stands out of the sole, so nothing can cut.", "Tap the head of the iron."}, {"Dust, and a hiss with no body.", "", ""}, {"The chip breaker has run over the edge.", "It crushed the edge as it went.", "Take the iron out and go back to the stone."}, {"The shaving packs under the chip breaker.", "The back is round, so the chip breaker cannot sit tight on it.", "Rub the back flat on the 6000 side."}, {"The shaving comes out like a concertina.", "The chip breaker is too close to the edge.", "Give it another tenth of a millimetre."}, {"Thick on one side and thin on the other.", "The iron stands skewed in the body.", "Tap its head on the side that has to come down."}, {"A slot in the shaving, and a raised line on the wood.", "That is the nick.", "Back to the 1000 side until the burr comes there too."}, {"The shaving is narrower than the iron.", "The corners lag behind the middle. A hollow stone does that.", "Flatten the stone and hone again."}, {"That shaving is thick.", "It is hard work, and wild grain will tear.", "Tap the back end of the body, left and right in turn."}, {"Very thin, and it hardly holds together.", "The iron stands out less than three hundredths of a millimetre.", "One light tap on the head, in the middle."}, {"A shaving, but the wood behind it is woolly.", "The chip breaker is too far back to bend the shaving before the wood splits ahead of the edge.", "Tap it down to about 0.4 mm from the edge."}, {"The shaving has a gap in it.", "There the flat behind the edge has run out, and the edge ends in the hollow.", "Tap out the back at that place, then hone again."}, {"Only part of the edge cuts.", "The rest is still blunt.", "Look at it under the lamp, and go back to the 1000 side."}};
            const bool dull = k.top(k.w) > 3; if (pulls) { const int f = lastFault; say(f == FINE || f == THIN || f == THICK ? 0 : f == OVER ? 2 : 1, T[f][0], f != DUST ? T[f][1] : dull ? "The iron is dull. Deeper is not sharper." : "The iron is set too fine to bite.", f != DUST ? T[f][2] : dull ? "Look at the edge under the lamp, and go back to the stone." : "One light tap on the head.", 60 + f); }
            else if (gap <= 0) say(2, T[3][0], T[3][1], T[3][2], 63);
            else if (dull && (outL + outR) / 2 > .06) say(1, "Deeper is not sharper.", "This iron is dull, and a dull iron skates or tears.", "Go back to the stone.", 71);
            else if ((outL + outR) / 2 > .12) say(1, "The iron stands far out.", "It would tear the wood or stop dead.", "Tap the back end of the body, left and right in turn.", 72);
            else if (gap < .25 && gap > 0) say(0, "The chip breaker is close to the edge now.", "One more firm tap and it runs over the edge.", "Light taps only.", 73); }
        std::stable_sort(a.begin(), a.end(), [](const Advice& p, const Advice& q) { return p.severity > q.severity; }); return a;
    }
    // The rank counts the checks in this order, up to the first that fails
    Bench::Grade grade() const { const Iron &k = iron[0], &c = iron[1]; const bool a = k.made && !k.cracked && k.finW < 1.8;
        return rank({{"The plane iron takes a clean edge", a}, {"The nick is gone and the edge is black under the lamp", a && k.finW < 1 && k.finNick <= 5}, {"The edge is straight, because the stone was flat", a && k.camber < 8}, {"The bevel is one flat face of 26 to 30 degrees", a && k.round < .5 && k.beta >= 26 && k.beta <= 30}, {"The plane pulls a full shaving you can read through", set()}, {"The chisel has the same edge", c.made && c.finW < 1 && c.finNick <= 5 && c.round < .5}}); }
};
}
