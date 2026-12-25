// Bridge, nut and saddle: drill and slot the bridge, carve its wings, and once it is glued on, ream the pin holes, fit the two bones and fix the tuners.
// Engine-independent C++17, metres and newtons. Marks: S sourced (the key names a page in data/stations/koma.json), C calculated (the sum is shown), E our own estimate.
// The cutting speeds are all E: tuned so that a careful hand succeeds and a careless one fails for the real reason. No working luthier has checked them.
// x runs across the guitar, bass negative and treble positive. d runs back from the front edge of the bridge, the edge that faces the neck. String i = 0 is string 6.
#pragma once
#include "Station.h"
#include <array>
#include <cstdio>
namespace kobo {

class Koma {
public:
    static constexpr int ST = 6, NF = 37, NH = 21, NW = 17, NB = 39;         // strings; 2 mm cells along the slot; holes in the row; 2.5 mm cells on a wing; 4 mm cells along the back edge
    static constexpr double MM = 1e-3, PI = 3.14159265358979;
    // The bridge. Sizes from blender/guitar.py
    static constexpr double HIGH = 9.4e-3, DOME = 76. * 76 / (2 * 7620) * MM;   // C: the foot is a 7.62 m dome, so fitting it takes 0.379 mm out of the middle of a 152 mm bridge and leaves 9.02
    static constexpr double SLOTW = 3.2e-3, SLOTD = 5e-3, PIN = 28.5e-3, SPACE = 10.8e-3;   // E: slot 3.2 by 5.0, a little over half the height. C: pins 15 + 13.5 behind the front edge, 54 / 5 apart
    static constexpr double NARROW = 3.15e-3, WIDE = 3.25e-3, SHALLOW = 4.5e-3, THIN = 2.5e-3;   // E, E; half the height (S kdepth); least wood under the slot (S kdepth)
    static constexpr double FLAG = 4.8e-3, BIT_PIN = 4.8e-3, BIT_ROW = 3e-3;   // the tape on the 3 mm bit; 3/16 inch (S kmake); the row
    static double pinX(int i) { return (-27 + 10.8 * i) * MM; }
    static double behind(double x) { return (2.4 - 2.4 * x / MM / 54) * MM; }                     // C: front of the slot behind the scale line, 3.6 mm at string 6 and 1.2 at string 1, one straight line
    static double slotGoal(int e) { return 15 * MM + behind(e ? 27 * MM : -27 * MM); }            // C: 18.6 and 16.2 behind the front edge
    static double rowX(int k) { return (-35.5 + 3.55 * k) * MM; }                                // C: 21 holes over (74 - 3) / 20
    static double cellX(int c) { return (-36. + 2 * c) * MM; }
    static double wingX(int c) { return (36 + 2.5 * c) * MM; }
    static double backX(int j) { return (-76. + 4 * j) * MM; }
    static double goal(double x) { return HIGH - 5.6 * MM * std::pow(std::clamp((std::fabs(x) / MM - 42) / 26, 0., 1.), 1.3); }     // C: the drawing's curve from 9.0 to 3.8, and the 0.4 the dome takes
    static double slope(double x) { const double t = (std::fabs(x) / MM - 42) / 26; return t <= 0 || t >= 1 ? 0 : std::atan(5.6 * 1.3 / 26 * std::pow(t, .3)) * 180 / PI; }   // C: its fall toward the tip, degrees
    static double backLine(double x) { const double q = x / MM / 45.6; return (30 + 9 * std::exp(-q * q)) * MM; }                    // 39.0 deep in the middle, 30.6 at the tips
    static double gauge(int i) { static constexpr double G[ST] = {.053, .042, .032, .024, .016, .012}; return G[i] * .0254; }          // a light set
    // Drills. E: game time, about eight times faster than a hand
    static constexpr double FEED[4] = {2e-3, 5e-3, 2e-3, 4e-3}, FULL = 8e-3, SWAY = 2.5, MEMORY = 1.5, STEER = 6;   // m/s at full push: pin hole, row, through the top, pilot. A bit's flutes fill in 8 mm. Sway in degrees and seconds; how far a hand can lean against it
    static constexpr double THRU = 5.3e-3;                                  // C: 14.3 - 9.0, the top and the plate
    // Pins. S kpin, kream: 5 degrees, 5.588 mm (0.220 inch) under the collar
    static constexpr double COLLAR = 5.588e-3, TAPER = (.312 - .135) / 2;      // C: 0.0885 of width for each unit of depth, 5.07 degrees
    static constexpr double THUMB = 60, STUCK = 1.5e-3;                     // E: newtons in a thumb; a pin that stands higher than this will not go home
    static constexpr double BONE = 3.57e-3, NUTBLANK = 5.2e-3, NUTW = 4.6e-3, NUTL = 44.5e-3;   // 9/64 inch blank (S kbone); E; the gap between fretboard and headplate, and the nut's length, as drawn
    static constexpr double SCREW = 8e-3, CORE = 1.7e-3, SNAP = .19;            // E, E. C from two estimates: pi d^3 tau / 16 with 200 MPa gives 0.193 N m

    unsigned seed, rolls = 0, touched = 0; double shopMin = 0, waitH = 0; int blanks = 0, mends = 0, tears = 0;
    // the slot and the holes
    double slotAt[2], px[ST], py[ST], pz[ST], leanSum[ST], leanW[ST], row[NH], deep[NF], wallF[NF], wallB[NF], pack = 0, sway = 0, lean = 0, rest = 0;
    bool pricked[ST], knifeF[NF], knifeB[NF], open[NF], noFlag = false;
    // the wings: height, depth of a splinter pit, wood outside the line at the back; how far the fibres dive toward the treble tip, degrees
    double h[2][NW], torn[2][NW], back[NB], runout = 0;
    // on the guitar
    double gap = 3e-3, thru[ST], endP[ST], chip[ST], D[ST], part[ST], fill = 0, cut[ST]; bool clamped = false; int home[ST];              // home: 0 not in, 1 home, 2 in but loose
    // the bones
    double t[2], stand[2], crown = 0, tn[2], in[2], nin[2], mark[ST], notch[ST]; bool seated = false, nutIn = false, split = false;
    // the tuners
    double ang[ST], pilot[ST], turned[ST]; bool waxed = false, snapped[ST];
    int whole = 1;                                                          // last in the save: it says that nothing is missing

    explicit Koma(unsigned s = 1) : seed(s) { freshBridge(); freshHoles(); freshBone(); freshTuners(); }

    // Every field once, in one order. Add new fields at the end, before nothing: whole marks what a save cut off half way has lost, and heal() makes those parts new
    template <class IO> void io(IO& o) {
        auto ds = [&](double* a, int n) { for (int i = 0; i < n; ++i) o.d(a[i]); }; auto bs = [&](bool* a, int n) { for (int i = 0; i < n; ++i) o.n(a[i]); };
        o.n(seed); o.n(rolls); o.n(touched); o.d(shopMin); o.d(waitH); o.n(blanks); o.n(mends); o.n(tears);
        ds(slotAt, 2); ds(px, ST); ds(py, ST); ds(pz, ST); ds(leanSum, ST); ds(leanW, ST); ds(row, NH); ds(deep, NF); ds(wallF, NF); ds(wallB, NF); o.d(pack); o.d(sway); o.d(lean); o.d(rest); bs(pricked, ST); bs(knifeF, NF); bs(knifeB, NF); bs(open, NF); o.n(noFlag);
        ds(h[0], 2 * NW); ds(torn[0], 2 * NW); ds(back, NB); o.d(runout);
        o.d(gap); ds(thru, ST); ds(endP, ST); ds(chip, ST); ds(D, ST); ds(part, ST); o.d(fill); ds(cut, ST); o.n(clamped); for (int& v : home) o.n(v);
        ds(t, 2); ds(stand, 2); o.d(crown); ds(tn, 2); ds(in, 2); ds(nin, 2); ds(mark, ST); ds(notch, ST); o.n(seated); o.n(nutIn); o.n(split);
        ds(ang, ST); ds(pilot, ST); ds(turned, ST); o.n(waxed); bs(snapped, ST); o.n(whole); heal();
    }

    // ---------- the bridge blank: marks, holes, slot ----------
    void moveSlot(int e, double d) { if (rowBegun()) return; touched |= 1; slotAt[e] = std::clamp(slotAt[e] + d, 14e-3, 21e-3); shopMin += .02; }
    void prick(int i, double ex, double ey) { if (pz[i] > 0) return; touched |= 1; px[i] = std::clamp(ex, -4e-3, 4e-3); py[i] = std::clamp(ey, -4e-3, 4e-3); pricked[i] = true; shopMin += .5; }
    void lift() { pack = 0; }                                              // the bit comes out and its chips fall
    // kind 0 a pin hole in the blank, 1 a hole in the row, 2 the same pin hole on through the top and the plate, 3 the pilot hole of a tuner's screw. steer, -1 to 1, leans against the sway.
    // Works in fixed steps, so a slow computer drills the same hole. True when this hole is finished
    bool drill(int kind, int i, double press, double steer, double dt) {
        static constexpr double DT = 1. / 240; press = std::clamp(press, 0., 1.); steer = std::clamp(steer, -1., 1.); touched |= kind < 2 ? 1 : kind == 2 ? 4 : 16;
        for (rest += std::min(dt, 30.); rest >= DT; rest -= DT) {
            sway += -sway / MEMORY * DT + SWAY * std::sqrt(2 / MEMORY * DT) * (1 + pack) * gauss(); lean = sway - STEER * steer;
            if (drilled(kind, i)) return true;
            bite(kind, i, FEED[kind] * press * (1 - .7 * pack) * DT, lean, press); shopMin += DT * 8 / 60;
        }
        return drilled(kind, i);
    }
    // The wood one bite of the drill takes. Kept apart from the sway so that it can be tested by itself
    void bite(int kind, int i, double dz, double degrees, double press = 1) {
        if (kind == 0) { if (pz[i] <= 0) { const double a = 2 * PI * roll(), s = pricked[i] ? .1e-3 : .5e-3; px[i] += s * std::cos(a); py[i] += s * std::sin(a); pricked[i] = true; }      // E: without a prick the bit skates half a millimetre before it bites
            dz = std::min(dz, HIGH - pz[i]); const double w = pz[i] < 3e-3 ? 1 : .25; leanSum[i] += w * degrees * dz; leanW[i] += w * dz; pz[i] += dz; }                               // E: the first 3 mm set the lean, then the hole holds the bit
        if (kind == 1) { dz = std::min(dz, (noFlag ? HIGH : std::max(FLAG, row[i])) - row[i]); row[i] += dz; }
        if (kind == 2) { dz = std::min(dz, THRU - thru[i]); const double z = thru[i] + dz; if (z > THRU - .5e-3) endP[i] += press * std::min(dz, z - (THRU - .5e-3)) / .5e-3; thru[i] = z;
            if (z >= THRU - 1e-9) { thru[i] = THRU; const double g = clamped ? gap : 3e-3; chip[i] = (g > .3e-3 ? std::min(4., 2 + 2 * endP[i]) : .3 * endP[i]) * MM; } }             // E: that a drill with nothing behind it breaks the plate is S kdrill
        if (kind == 3) { dz = std::min(dz, SCREW - pilot[i]); pilot[i] += dz; }
        pack = std::min(1., pack + dz / FULL);                                    // E: that chips of hard rosewood and ebony pack a cutter is S kchips
    }
    bool drilled(int kind, int i) const { return kind == 0 ? pz[i] >= HIGH - 1e-9 : kind == 1 ? row[i] >= (noFlag ? HIGH : FLAG) - 1e-9 : kind == 2 ? thru[i] >= THRU - 1e-9 : pilot[i] >= SCREW - 1e-9; }
    void score(int line, double a, double b) { touched |= 1; swept(a, b, [&](int c) { (line ? knifeB : knifeF)[c] = true; }); shopMin += std::fabs(b - a) * 4; }
    // One pass of the 3 mm chisel from a to b. side 0 the floor, -1 the front wall, +1 the back wall. Returns 1 when it cleared a web
    int pare(int side, double a, double b, double press) {
        int did = 0; touched |= 1; press = std::clamp(press, 0., 1.);
        swept(a, b, [&](int c) {
            const double z = holeAt(c); if (z <= 0) return;                          // nowhere to start a chisel
            if (!open[c]) { if (press > .4) { open[c] = true; deep[c] = z; wallF[c] = wallB[c] = .1e-3; did = 1; } return; }
            if (!side) { deep[c] = std::min(HIGH, deep[c] + .10 * MM * press); return; }
            double& w = side < 0 ? wallF[c] : wallB[c]; const bool kn = (side < 0 ? knifeF : knifeB)[c]; const double was = w; w -= .05 * MM * press;
            if (!kn) w += .04 * MM * gauss(); else if (was >= -1e-9 && press <= .6) w = std::max(w, 0.);      // E: the knife line holds the edge until you lean on it
        });
        shopMin += std::fabs(b - a) * 3; return did;
    }
    double holeAt(int c) const { int k = 0; for (int j = 1; j < NH; ++j) if (std::fabs(rowX(j) - cellX(c)) < std::fabs(rowX(k) - cellX(c))) k = j; return row[k]; }
    double width(int c) const { return open[c] ? SLOTW - wallF[c] - wallB[c] : 0; }
    double under(int c) const { return HIGH - DOME - deep[c]; }                  // C: test 5
    bool rowBegun() const { for (double v : row) if (v > 0) return true; return false; }
    int rowDone() const { int n = 0; for (double v : row) n += v >= FLAG - .05e-3; return n; }
    int holesDone() const { int n = 0; for (int i = 0; i < ST; ++i) n += drilled(0, i); return n; }
    bool opened() const { for (bool v : open) if (!v) return false; return true; }
    double lo(const double* a) const { return *std::min_element(a, a + NF); } double hi(const double* a) const { return *std::max_element(a, a + NF); }
    double wMin() const { double m = 9; for (int c = 0; c < NF; ++c) m = std::min(m, width(c)); return m; } double wMax() const { double m = 0; for (int c = 0; c < NF; ++c) m = std::max(m, width(c)); return m; }
    // The 3.2 mm strip dropped in at the bass end and pushed along: the cell where it stops, or -1 when it slides right through
    int strip() const { for (int c = 0; c < NF; ++c) if (width(c) < NARROW || deep[c] < SHALLOW) return c; return -1; }
    double pinLean(int i) const { return leanW[i] > 0 ? leanSum[i] / leanW[i] : 0; }
    double pinExit(int i, double depth) const { return depth * std::tan(pinLean(i) * PI / 180); }    // C: 3 degrees is 0.49 mm after 9.4 and 0.75 after 14.3
    double pinOff(int i) const { return std::hypot(px[i], py[i]); }
    void plugPin(int i) { px[i] = py[i] = pz[i] = leanSum[i] = leanW[i] = 0; pricked[i] = false; shopMin += 20; waitH += 24; ++mends; }
    void newBlank() { ++blanks; freshBridge(); shopMin += 60; waitH += 24; touched &= ~3u; }
    bool bridgeMade() const { return holesDone() == ST && opened(); }

    // ---------- the wings ----------
    static double biteOf(double press) { return .30 * MM * press * press; }          // E: 1 is a chisel, 0.45 a file, 0.2 a scraper
    // How far the edge runs with the grain, degrees. Below -1 the fibres lift. side 0 bass, 1 treble; out: the stroke runs toward the tip
    double grain(int side, double x, bool out) const { const double a = slope(x) - (side ? runout : -runout); return out ? a : -a; }
    double risk(int side, double x, bool out, double press) const { return std::clamp((-grain(side, x, out) - .2) / .8, 0., 1.) * std::clamp((biteOf(press) / MM - .05) / .03, 0., 1.); }   // 1 is where a splinter lifts
    // One stroke, which began at from, moves on from a to b, both measured from the middle of the bridge; n strokes at once. side 2 is the back edge, seen from above. Returns 1 when a splinter lifts
    int carve(int side, double from, double a, double b, double press, int n = 1) {
        int bad = 0; touched |= 2; press = std::clamp(press, 0., 1.); n = std::clamp(n, 1, 20); const bool out = b > a;
        auto ramp = [&](double x) { return std::min(1., std::fabs(x - from) / (4 * MM)); }; auto on = [&](double x) { return x > std::min(a, b) && x <= std::max(a, b); };
        if (side > 1) { for (int j = 0; j < NB; ++j) if (on(backX(j))) back[j] = std::max(-6 * MM, back[j] - std::min(biteOf(press), .061 * MM) * n * ramp(backX(j))); shopMin += std::fabs(b - a) * 1.2 * n; return 0; }        // the back edge is filed, never chiselled
        for (int c = 0; c < NW; ++c) if (on(wingX(c))) {
            const double k = biteOf(press) * ramp(wingX(c)); double& z = h[side][c]; const double was = z; z = std::max(.4e-3, z - k * n); torn[side][c] = std::max(0., torn[side][c] - (was - z));
            if (k > .08 * MM && grain(side, wingX(c), out) < -1) { const double q = std::min(1.5 * MM, 2 * k); if (torn[side][c] < q) torn[side][c] = q; bad = 1; }                                        // E; that downhill is the safe way is S kblank
        }
        tears += bad; shopMin += std::fabs(b - a) * 2 * n; return bad;
    }
    double heightAt(int side, double x) const { const double q = std::clamp((x / MM - 36) / 2.5, 0., NW - 1.); const int i = std::min(NW - 2, int(q)); return h[side][i] + (h[side][i + 1] - h[side][i]) * (q - i); }
    double tip(int s) const { double v = 0; int n = 0; for (int c = 0; c < NW; ++c) if (wingX(c) > 67.9e-3) { v += h[s][c]; ++n; } return v / n; }
    double proud(int s) const { double m = -1; for (int c = 0; c < NW; ++c) m = std::max(m, h[s][c] - goal(wingX(c))); return m; }           // where the card rests
    double low(int s) const { double m = 1; for (int c = 0; c < NW; ++c) m = std::min(m, h[s][c] - goal(wingX(c))); return m; }
    double pits(int s) const { return *std::max_element(torn[s], torn[s] + NW); }
    double backHi() const { return *std::max_element(back, back + NB); } double backLo() const { return *std::min_element(back, back + NB); }
    bool carved(int s) const { return tip(s) < 6e-3; }
    void gluePits() { for (auto& w : torn) for (double& v : w) v = 0; shopMin += 30; }
    // C: mean height from 42 to 76 mm, with the foot fitted to the dome. 6.08 mm when carved to the line, 6.05 on today's bridge
    double wingMean() const { double s = 0, n = 0; for (int e = 0; e < 2; ++e) for (double x = 42.5; x < 76; ++x, ++n) s += heightAt(e, x * MM) - DOME * (1 - x * x / 5776); return s / n; }
    static double spring(double mean) { return std::pow(mean / 6.05e-3, 3); }       // C: a plank bends with the cube of its height

    // ---------- the pin holes, on the guitar ----------
    void pushBlock(double d) { if (clamped) return; touched |= 4; gap = std::clamp(gap - d, 0., 3e-3); }
    void clampBlock(bool on) { touched |= 4; clamped = on; if (!on) gap = 3e-3; shopMin += 1; }
    bool allThrough() const { for (int i = 0; i < ST; ++i) if (!drilled(2, i)) return false; return true; }
    bool anyThrough() const { for (double v : thru) if (v > 0) return true; return false; }
    // One turn takes 0.08 mm with clean flutes at full push, and less as they fill. The fill counts from one whole turn to the next, so half turns add up to the same hole. Backwards cuts nothing
    void ream(int i, double turns, double press) {
        if (!drilled(2, i) || home[i] || turns <= 0) return; touched |= 4; press = std::clamp(press, 0., 1.); shopMin += turns * .1;
        for (turns = std::min(turns, 60.); turns > 1e-12;) { const double u = std::min(turns, 1 - part[i]); D[i] += .08 * MM * press * (1 - fill) * u; part[i] += u; turns -= u; heap += .3 * press * u; if (part[i] >= 1 - 1e-9) { part[i] = 0; fill = std::min(1., fill + heap); heap = 0; } }
    }
    void brush() { fill = heap = 0; for (double& v : part) v = 0; }
    // C: how far the collar stands above the wood. 0.1 mm of hole is 1.13 mm of pin, and 0.1 mm of missing string slot lifts it just as far
    double stands(int i, bool string) const { return (COLLAR + (string ? std::max(0., gauge(i) - cut[i]) : 0) - D[i]) / TAPER; }
    static double cutGoal(int i) { return gauge(i) + .1e-3; }
    void saw(int i, int pulls, double press) { if (!drilled(2, i) || home[i]) return; touched |= 4; cut[i] = std::min(5e-3, cut[i] + .15 * MM * std::clamp(press, 0., 1.) * pulls); shopMin += .1 * pulls; }     // E
    // String and pin together, pressed with a thumb. 0 home, 1 it will not go, 2 it drops in and rattles
    int pressPin(int i) { if (!drilled(2, i)) return 1; const double s = stands(i, true); if (s > STUCK) return 1; home[i] = s < 0 ? 2 : 1; shopMin += 1; return s < 0 ? 2 : 0; }
    void liftPin(int i) { home[i] = 0; }
    void plugHole(int i) { D[i] = BIT_PIN; cut[i] = part[i] = 0; home[i] = 0; shopMin += 20; waitH += 24; ++mends; }
    void patchPlate() { for (double& v : chip) v = 0; shopMin += 90; waitH += 24; ++mends; }                                    // S kcrack: hardwood, 3/32 inch thick
    // The other pins, done just like pin i, with its good and its bad
    void likePin(int i) { for (int j = 0; j < ST; ++j) if (j != i && !home[j]) { if (!drilled(2, j)) { thru[j] = THRU; chip[j] = chip[i]; } D[j] = D[i]; cut[j] = std::max(0., cut[i] - gauge(i) + gauge(j)); home[j] = home[i]; shopMin += 9; } }
    int pinsHome() const { int n = 0; for (int v : home) n += v == 1; return n; }

    // ---------- the bones ----------
    double slotWidth(int e) const { if (!bridgeMade()) return SLOTW; double s = 0; for (int c = 0; c < 4; ++c) s += width(e ? NF - 1 - c : c); return s / 4; }
    double play(int e) const { return slotWidth(e) - t[e]; } double nutPlay(int e) const { return NUTW - tn[e]; }
    static double push(double c) { return 4 + 1200 * std::max(0., .02 - c / MM); }                 // E: newtons to push a bone home when c is the play beside it
    // what: 0 the face of the saddle, 1 its foot, 2 its top on 220 grit, 3 the face of the nut. lean -1 bass, 1 treble: where the fingers press is where it wears
    void rub(int what, int n, double press, double lean) {
        touched |= 8; press = std::clamp(press, 0., 1.); lean = std::clamp(lean, -1., 1.); n = std::clamp(n, 0, 200); shopMin += n * .04;
        for (int e = 0; e < 2; ++e) { const double k = n * press * (1 + .7 * lean * (e ? 1 : -1)) * MM; if (what == 0) t[e] = std::max(1e-3, t[e] - .0053 * k); if (what == 1) stand[e] = std::max(1e-3, stand[e] - .02 * k); if (what == 3) tn[e] = std::max(2e-3, tn[e] - .0118 * k); }     // C from FILE_BONE in Setup.h: 0.02 mm on a foot of 237 square mm, shared over 888 and 400
        if (what == 2) crown = std::min(1., crown + .1 * n * press); if (what == 3) nutIn = false, nin[0] = nin[1] = 0; else seated = false, in[0] = in[1] = 0;
    }
    // The thumb pushes. 0 it is home at both ends, 1 it sticks. How far it went in at each end, 0 to 1, is what the hand sees
    int tryBone(bool nut) { touched |= 8; bool ok = true; for (int e = 0; e < 2; ++e) { const double F = push(nut ? nutPlay(e) : play(e)); (nut ? nin : in)[e] = F <= THUMB ? 1 : .92 * THUMB / F; ok &= F <= THUMB; } (nut ? nutIn : seated) = ok; shopMin += .5; return !ok; }
    // S kfit: a saddle knocked in with a hammer splits the bridge along its slot. Returns 1 when it does
    int hammer() { if (seated) return 0; touched |= 8; const double c = std::min(play(0), play(1)); in[0] = in[1] = 1; seated = true; if (push(c) > THUMB) { split = true; return 1; } return 0; }
    void pullBone(bool nut) { if (nut) { nutIn = false; nin[0] = nin[1] = 0; } else { seated = false; in[0] = in[1] = 0; } }
    void newBone(bool nut) { if (nut) { tn[0] = tn[1] = NUTBLANK; nutIn = false; nin[0] = nin[1] = 0; } else { t[0] = t[1] = BONE; stand[0] = 6.3e-3; stand[1] = 5.9e-3; crown = 0; seated = false; in[0] = in[1] = 0; } shopMin += 30; ++mends; }
    void mendSplit() { split = seated = false; in[0] = in[1] = 0; shopMin += 90; waitH += 24; ++mends; }
    // C: a loose tongue in a groove leans until it touches the front edge. c the play, up the bone above the wood
    static double leans(double c) { return std::atan(std::max(0., c) / SLOTD) * 180 / PI; }
    static double crownAt(double thick, double c, double up) { return thick / 2 - up * std::max(0., c) / SLOTD; }
    void moveMark(int i, double d) { touched |= 8; const double a = i ? mark[i - 1] + 2e-3 : .3e-3, b = i < ST - 1 ? mark[i + 1] - 2e-3 : NUTL - .3e-3; mark[i] = std::clamp(mark[i] + d, a, std::max(a, b)); }
    static double between(const double* m, int j) { return m[j + 1] - m[j] - (gauge(j) + gauge(j + 1)) / 2; }     // the gap between two strings, not between their middles (S knut2)
    double gapSpread() const { double a = 1, b = -1; for (int j = 0; j < ST - 1; ++j) { a = std::min(a, between(mark, j)); b = std::max(b, between(mark, j)); } return b - a; }
    static std::array<double, ST> even(double edge) { std::array<double, ST> m; double s = NUTL - 2 * edge; for (int j = 0; j < ST - 1; ++j) s -= (gauge(j) + gauge(j + 1)) / 2; m[0] = edge; for (int j = 0; j < ST - 1; ++j) m[j + 1] = m[j] + s / 5 + (gauge(j) + gauge(j + 1)) / 2; return m; }
    void fileNotch(int i, int n, double press) { touched |= 8; notch[i] = std::max(-.5e-3, notch[i] - 1.2e-5 * n * std::clamp(press, 0., 1.)); shopMin += .08 * n; }                                            // as in Setup.h
    static double NOTCH() { return .5e-3; }                               // S knut3: stop at least half a millimetre above the pencil line, which lies on the frets
    bool boneFits() const { return seated && !split && std::max(play(0), play(1)) <= .05e-3; } bool nutFits() const { return nutIn && std::max(nutPlay(0), nutPlay(1)) <= .05e-3; }

    // ---------- the tuners. E throughout: we found no published torque for these screws ----------
    void turnTuner(int i, double degrees) { if (turned[i] > .5e-3) return; touched |= 16; ang[i] = std::clamp(ang[i] + degrees, -30., 30.); shopMin += .02; }
    void wax() { touched |= 16; waxed = true; shopMin += 1; }
    double torque(int i, double z) const { const double in = std::min(z, SCREW) / MM, p = std::min(pilot[i] / MM, in); return (waxed ? .010 : .016) * p + .045 * (in - p) + .8 * std::max(0., z - SCREW) / MM; }
    // 8 mm screw, 1 mm to the turn. 0 turning, 1 the head has just touched, 2 it snapped
    int drive(int i, double turns) {
        if (snapped[i]) return 2; touched |= 16; const double z0 = turned[i]; shopMin += std::fabs(turns) * .05;
        for (double left = std::fabs(turns); left > 1e-12; left -= .005) { turned[i] = std::max(0., turned[i] + std::copysign(std::min(left, .005), turns) * MM); if (turns > 0 && torque(i, turned[i]) >= SNAP) { snapped[i] = true; return 2; } }
        return z0 < SCREW && turned[i] >= SCREW;
    }
    bool held(int i) const { return !snapped[i] && turned[i] >= SCREW - .05e-3; }
    int tunersHeld() const { int n = 0; for (int i = 0; i < ST; ++i) n += held(i); return n; }
    void boreOut(int i) { snapped[i] = false; turned[i] = pilot[i] = 0; shopMin += 45; ++mends; }          // S kscrew: a hollow bit cuts round the stump; then plug and drill again
    void likeTuner(int i) { for (int j = 0; j < ST; ++j) if (j != i && !snapped[j] && !held(j)) { ang[j] = ang[i]; pilot[j] = pilot[i]; turned[j] = turned[i]; shopMin += 4; } }

    // ---------- the mentor ----------
    std::vector<Advice> mentor(int tool = -1) const {
        std::vector<Advice> v; char s[240]; auto on = [&](int k) { return tool < 0 || tool == k; }; auto add = [&](int sev, const std::string& a, const char* b, const char* c, int ev = -1) { v.push_back({sev, a, b, c, ev}); }; auto N = [](int i) { return std::to_string(ST - i); };
        if (on(0) && touched & 1) {
            for (int i = 0; i < ST; ++i) if (pz[i] > 3e-3 && std::fabs(pinLean(i)) > 2) { snprintf(s, sizeof s, "The hole for string %d leans %.1f degrees.", ST - i, std::fabs(pinLean(i))); add(drilled(0, i) ? 2 : 1, s, "It will come out half a millimetre off below the plate, and the string will sit crooked.", drilled(0, i) ? "Undo it, or plug it with the same wood and drill again tomorrow." : "Lean against the sway until the bit runs beside the square."); break; }
            for (int i = 0; i < ST; ++i) if (pz[i] > 0 && pinOff(i) > .5e-3) { snprintf(s, sizeof s, "Hole %d is %.1f mm off its cross.", ST - i, pinOff(i) / MM); add(2, s, "You see that from across the room, and the strings lie unevenly.", "Never drill beside a hole. Undo it, or plug it, wait a day, and prick the cross first."); break; }
            if (pack > .8) add(1, "The bit is hot. Lift it.", "Its flutes are full, so it rubs and does not cut.", "Let go for a moment. The chips fall and it cuts again.");
            double m = HIGH; for (int c = 0; c < NF; ++c) if (open[c]) m = std::min(m, under(c)); if (m < THIN) { snprintf(s, sizeof s, "Only %.1f mm of wood is left under the slot.", m / MM); add(2, s, "That is less than any builder we found leaves. The bridge can break there later.", "Undo it, or start a new blank. It is one day lost now."); }
            double wide = 0; for (int c = 0; c < NF; ++c) wide = std::max(wide, width(c)); if (wide > 3.5e-3) add(2, "The slot is wider than any common blank of bone.", "The thickest one we found is 3.57 mm, and it must be rubbed flat first.", "Undo it, or start a new blank."); else if (wide > WIDE) add(0, "The slot has grown a little wide.", "A wide slot is not the end. The bone will follow it.", "Leave it, and cut the bone to fit.");
            if (opened()) { if (lo(deep) < SHALLOW) add(1, "The slot is too shallow somewhere.", "A tall saddle in a shallow slot is a lever, and it splits the front off the bridge.", "Pare the floor down to 5.0 mm."); else if (hi(deep) - lo(deep) > .1e-3) add(1, "The floor of the slot is not flat.", "The bone would rock on the high place.", "Pare only where the reading is smallest."); }
            if (rowBegun()) { for (int e = 0; e < 2; ++e) if (std::fabs(slotAt[e] - slotGoal(e)) > .25e-3) { snprintf(s, sizeof s, "The slot is %.1f mm off its line at string %d.", std::fabs(slotAt[e] - slotGoal(e)) / MM, e ? 1 : 6); add(1, s, "The strings are measured to it, so the whole bridge must sit crooked to be in tune.", "Undo back to the marks, or take care of it when you place the bridge."); break; } }
        }
        if (on(1) && touched & 2) {
            for (int e = 0; e < 2; ++e) { const char* w = e ? "treble" : "bass";
                if (tip(e) < 3e-3) { snprintf(s, sizeof s, "The %s tip is only %.1f mm thick.", w, tip(e) / MM); add(2, s, "A tip that thin lets go of the glue and curls.", "Undo it, or start a new blank."); } else if (tip(e) < 3.5e-3) { snprintf(s, sizeof s, "The %s tip is down to %.1f mm.", w, tip(e) / MM); add(1, s, "Below 3.0 it will not hold.", "Stop here on this side."); }
                if (heightAt(e, 40e-3) < 9.2e-3) { snprintf(s, sizeof s, "The curve has crept in toward the slot on the %s side.", w); add(2, s, "Closer than 40 mm from the middle, the end of the slot has too little wood round it.", "Undo it, or start a new blank. Begin each stroke outside the pencil's shoulder."); }
                if (pits(e) > .05e-3) { snprintf(s, sizeof s, "A splinter lifted on the %s wing, %.1f mm deep.", w, pits(e) / MM); add(proud(e) > pits(e) ? 1 : 2, s, "You cut against the grain.", proud(e) > pits(e) ? "Look at the lines on that end. Come from the other side with a lighter cut, and carry on down past it." : "The curve is already there, so you cannot cut past it. Press the splinter back with glue."); }
            }
            if (carved(0) && carved(1) && std::fabs(tip(0) - tip(1)) > .3e-3) { snprintf(s, sizeof s, "The tips differ: %.1f mm bass, %.1f mm treble.", tip(0) / MM, tip(1) / MM); add(1, s, "You will see it every day.", "Bring the thick one down to match, but not below 3.0."); }
            if (backLo() < -.5e-3) add(1, "The back edge is filed inside its line.", "That edge guards the pin holes, which have only 5.4 mm of wood behind them.", "Stop there, and blend the curve beside it.");
        }
        if (on(2) && touched & 4) {
            const double c = *std::max_element(chip, chip + ST); if (c > 2e-3) { snprintf(s, sizeof s, "The plate has broken away %.1f mm round a hole.", c / MM); add(2, s, "The ball of the string pulls up against that wood, and there is none left.", "Undo it and clamp the block tight, or glue a hardwood patch over the plate."); } else if (c > 1e-3) add(1, "There is a chip on the back of the plate.", "The ball still finds wood, but less of it.", "Go lighter where the drill breaks through.");
            for (int i = 0; i < ST; ++i) if (home[i] == 2) { add(1, "Pin " + N(i) + " drops right in and rattles.", "The hole is too wide for its taper.", "Undo it, or plug the hole and ream it again tomorrow. A thicker pin would also do."); break; }
            for (int i = 0; i < ST; ++i) if (drilled(2, i) && !home[i] && stands(i, false) < 0) { add(2, "Hole " + N(i) + " is reamed too wide.", "The collar sits down, but the shank under it touches nothing.", "Undo the last turn, or plug the hole and start it again."); break; }
            for (int i = 0; i < ST; ++i) if (cut[i] > gauge(i) + 1e-3) { add(1, "The string slot at pin " + N(i) + " is much deeper than its string.", "It eats into the wood between the pin and the saddle.", "Stop when the string lies just inside."); break; }
            if (fill + heap > .8) add(1, "The reamer squeals and turns too easily.", "Its flutes are full of dust, so it cuts almost nothing.", "Lift it out and brush it.");
        }
        if (on(3) && touched & 8) {
            if (split) add(2, "The bridge has split along the saddle slot.", "The bone was too thick, and a hammer is stronger than the grain.", "Undo it. Or work glue into the crack, clamp it for a day, and rub the bone thinner.");
            const double c = std::max(play(0), play(1)), n = std::max(nutPlay(0), nutPlay(1));
            if (c > .1e-3) { snprintf(s, sizeof s, "The saddle is %.2f mm too thin.", c / MM); add(2, s, "It leans toward the neck when the strings pull, sounds sharp, and presses on the edge of the slot.", "Undo it, or start a new blank. Bone is cheap and the bridge is not."); } else if (std::fabs(t[0] - t[1]) > .05e-3 && std::min(t[0], t[1]) < 3.4e-3) { add(1, t[0] > t[1] ? "The bass end of the saddle is thicker." : "The treble end of the saddle is thicker.", "Where your fingers press is where it wears.", "Hold it at the thick end, and rub only that."); }
            if (n > .1e-3) add(2, "The nut is too thin for its gap.", "It can lean and shift, and the open strings will not stay in tune.", "Undo it, or start a new blank.");
            if (seated && crown < .9) add(0, "The top of the saddle is still flat.", "The string must cross one clean crown, or the note buzzes there.", "Round it on the 220 grit.");
            if (mark[0] < 2.5e-3 || NUTL - mark[ST - 1] < 2.5e-3) add(1, "An outer string is too near the edge.", "It will slip off the fretboard when you play.", "Bring its mark in to about 3.25 mm.");
            for (int i = 0; i < ST; ++i) if (notch[i] < .2e-3) { add(1, "The notch of string " + N(i) + " is nearly down on the frets.", "The open string will rattle.", "Undo it. Or fill it with bone dust and glue, and start it again."); break; }
        }
        if (on(4) && touched & 16) {
            for (int i = 0; i < ST; ++i) if (snapped[i]) { add(2, "The screw of tuner " + N(i) + " has snapped.", pilot[i] < 7e-3 ? "It had no pilot hole, so it had to force the wood apart." : "The head had already touched. After that only the steel can give.", "Undo it, or cut round the stump with a hollow bit, plug the hole and drill it again."); break; }
            for (int i = 0; i < ST; ++i) if (!snapped[i] && turned[i] > 1e-3 && torque(i, turned[i]) > .75 * SNAP) { add(1, "That screw is close to breaking.", "The nut in front holds the tuner. The screw only stops it turning.", "Stop when the head touches."); break; }
            for (int i = 0; i < ST; ++i) if (held(i) && std::fabs(ang[i]) > 1) { snprintf(s, sizeof s, "The button of tuner %d leans %.1f degrees.", ST - i, std::fabs(ang[i])); add(0, s, "It works just as well, but you will see it every time you tune.", "Back the screw out and turn the housing square to the rule."); break; }
        }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }

    // ---------- the rank ----------
    // visit 0: the bridge before it is glued. visit 1: everything. A job left to the shop is sound, so it passes, but it holds the rank down: see cap()
    Bench::Grade grade(int visit = 1) const {
        const bool a = touched & 1, b = touched & 2, c = touched & 4, d = touched & 8, e = touched & 16; bool line = true, pins = true, sq = true, fast = tunersHeld() == ST;
        for (int k = 0; k < 2; ++k) line &= std::fabs(slotAt[k] - slotGoal(k)) <= .25e-3; for (int i = 0; i < ST; ++i) { pins &= drilled(0, i) && pinOff(i) <= .5e-3 && std::fabs(pinLean(i)) <= 2; sq &= std::fabs(ang[i]) <= 1; }
        const bool wing = carved(0) && carved(1) && std::max(proud(0), proud(1)) <= .3e-3 && std::min(low(0), low(1)) >= -.3e-3 && std::fabs(tip(0) - tip(1)) <= .3e-3 && std::max(pits(0), pits(1)) <= .05e-3 && backHi() <= .3e-3 && backLo() >= -.5e-3;
        std::vector<std::pair<std::string, bool>> k = {
            {"Slot on its line at both ends, and 3.15 to 3.25 mm wide", !a || (opened() && line && wMin() >= NARROW - 1e-9 && wMax() <= WIDE + 1e-9)},
            {"Slot 5.0 to 5.3 mm deep, and flat to 0.1", !a || (opened() && lo(deep) >= 4.995e-3 && hi(deep) <= 5.3e-3 && hi(deep) - lo(deep) <= .1e-3 + 1e-9)},
            {"Six holes on their crosses, within 2 degrees of upright", !a || pins}, {"Both wings on the curve and alike to 0.3 mm, no pits, and the back filed to its line", !b || wing}};
        if (visit) { k.push_back({"The plate is whole: no chip over 1 mm", !c || (allThrough() && *std::max_element(chip, chip + ST) <= 1e-3)}); k.push_back({"Six pins home with their strings in, none loose", !c || pinsHome() == ST});
            k.push_back({"Saddle and nut fit, the crown is round, and the string gaps are equal to 0.3 mm", !d || (boneFits() && nutFits() && crown >= .9 && gapSpread() <= .3e-3 && mark[0] >= 2.5e-3 && NUTL - mark[ST - 1] >= 2.5e-3)}); k.push_back({"Six tuners square and held", !e || (sq && fast)}); }
        return rank(k);
    }
    int cap(int visit) const { int n = 0; const int all = visit ? 5 : 2; for (int i = 0; i < all; ++i) n += touched >> i & 1; return n == all ? 3 : 2 * n > all ? 1 : 0; }
    std::string shopDid(int visit) const { static const char* W[5] = {"the slot", "the wings", "the pin holes", "the bones", "the tuners"}; std::string s; for (int i = 0; i < (visit ? 5 : 2); ++i) if (!(touched >> i & 1)) s += (s.empty() ? "" : " and ") + std::string(W[i]); return s; }

    // ---------- what the last bench may read ----------
    struct Carry { bool bridge = false, wings = false, holes = false, through = true, bone = false, nut = false, tuners = false; double blank = HIGH, slant = 2.4e-3, slotW[2] = {SLOTW, SLOTW}, wing = 6.05e-3, boneT[2] = {SLOTW, SLOTW}, up[2] = {5.6e-3, 5.2e-3}, crown[ST], notch[ST], mark[ST], pinUp[ST] = {}, chip[ST] = {}; bool held[ST]; };
    Carry carry() const {
        Carry q; for (int i = 0; i < ST; ++i) { q.held[i] = true; q.crown[i] = 1.6e-3; q.notch[i] = (.52 - .045 * i) * MM; q.mark[i] = (3.25 + 7.6 * i) * MM; }
        if ((q.bridge = bridgeMade())) { q.slant = slotAt[0] - slotAt[1]; for (int e = 0; e < 2; ++e) q.slotW[e] = slotWidth(e); } if ((q.wings = touched & 2 && (carved(0) || carved(1)))) q.wing = wingMean();
        if ((q.holes = anyThrough())) { q.through = allThrough(); for (int i = 0; i < ST; ++i) { q.pinUp[i] = home[i] ? 0 : std::max(0., stands(i, true)); q.chip[i] = chip[i]; } }
        if ((q.bone = seated)) for (int i = 0; i < ST; ++i) { const double u = i / 5., th = t[0] + (t[1] - t[0]) * u, c = play(0) + (play(1) - play(0)) * u, up = stand[0] + (stand[1] - stand[0]) * u; q.crown[i] = crownAt(th, c, up); if (i < 2) { q.boneT[i] = t[i]; q.up[i] = stand[i]; } }
        if ((q.nut = nutIn)) for (int i = 0; i < ST; ++i) { q.notch[i] = std::clamp(notch[i], .2e-3, 1.5e-3); q.mark[i] = mark[i]; } if ((q.tuners = touched & 16 && startedTuners())) for (int i = 0; i < ST; ++i) q.held[i] = held(i);
        return q;
    }
    bool startedTuners() const { for (int i = 0; i < ST; ++i) if (turned[i] > 0) return true; return false; }
    double heap = 0;                                                        // dust of the turn under way. Not saved: undo and loading come between turns

private:
    double roll() { unsigned long long z = (seed * 2654435761ull) + (++rolls) * 0x9E3779B97F4A7C15ull; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; z ^= z >> 31; return double(z >> 11) / 9007199254740992.; }
    double gauss() { return std::sqrt(-2 * std::log(1 - roll())) * std::cos(2 * PI * roll()); }
    template <class F> void swept(double a, double b, F f) { const double lo_ = std::min(a, b), hi_ = std::max(a, b); for (int c = 0; c < NF; ++c) if (cellX(c) > lo_ && cellX(c) <= hi_) f(c); }
    void freshBridge() {
        for (int e = 0; e < 2; ++e) slotAt[e] = slotGoal(e) + (roll() < .5 ? -1 : 1) * (.6 + .5 * roll()) * MM; for (int i = 0; i < ST; ++i) px[i] = py[i] = pz[i] = leanSum[i] = leanW[i] = 0, pricked[i] = false; for (double& v : row) v = 0;
        for (int c = 0; c < NF; ++c) deep[c] = 0, wallF[c] = wallB[c] = .1e-3, knifeF[c] = knifeB[c] = open[c] = false; pack = sway = lean = rest = 0; for (auto& w : h) for (double& v : w) v = HIGH; for (auto& w : torn) for (double& v : w) v = 0; for (double& v : back) v = 1e-3;
        runout = (roll() < .5 ? -1 : 1) * (1.4 + 1.1 * roll());                  // always enough to matter on one wing, so that there is something to look for
    }
    void freshHoles() { gap = 3e-3; clamped = false; fill = 0; for (int i = 0; i < ST; ++i) thru[i] = endP[i] = chip[i] = part[i] = cut[i] = 0, D[i] = BIT_PIN, home[i] = 0; }
    void freshBone() { t[0] = t[1] = BONE; stand[0] = 6.3e-3; stand[1] = 5.9e-3; crown = 0; tn[0] = tn[1] = NUTBLANK; in[0] = in[1] = nin[0] = nin[1] = 0; seated = nutIn = split = false; mark[0] = (2.1 + 2.4 * roll()) * MM; mark[5] = NUTL - (2.1 + 2.4 * roll()) * MM; for (int i = 1; i < 5; ++i) mark[i] = mark[0] + (mark[5] - mark[0]) * i / 5; for (double& v : notch) v = 1.5e-3; }
    void freshTuners() { waxed = false; for (int i = 0; i < ST; ++i) { ang[i] = (roll() < .5 ? -1 : 1) * (2 + 6 * roll()); pilot[i] = turned[i] = 0; snapped[i] = false; } }
    // A save cut off half way, or spoiled, gives 0 for what it lost. A part that cannot be true is made new, and the rest stays
    void heal() {
        if (whole == 1) return; whole = 1; const unsigned r = rolls; auto ok = [](const double* a, int n, double lo, double hi) { for (int i = 0; i < n; ++i) if (!(a[i] >= lo && a[i] <= hi)) return false; return true; };
        if (!ok(slotAt, 2, 13e-3, 22e-3) || !ok(h[0], 2 * NW, .3e-3, 10e-3) || !ok(back, NB, -7e-3, 1.1e-3) || std::fabs(runout) < 1) { freshBridge(); touched &= ~3u; } if (!ok(D, ST, 4.7e-3, 9e-3) || !ok(cut, ST, 0, 6e-3)) { freshHoles(); touched &= ~4u; }
        if (!ok(t, 2, .9e-3, 4e-3) || !ok(stand, 2, .9e-3, 7e-3) || !ok(tn, 2, 1.9e-3, 6e-3) || !ok(mark, ST, .1e-3, NUTL) || !ok(notch, ST, -.6e-3, 1.6e-3) || (notch[ST - 1] == 0 && ang[0] == 0)) { freshBone(); touched &= ~8u; } if (ang[ST - 1] == 0 && ang[0] == 0) { freshTuners(); touched &= ~16u; } rolls = std::max(rolls, r);
    }
};
}
