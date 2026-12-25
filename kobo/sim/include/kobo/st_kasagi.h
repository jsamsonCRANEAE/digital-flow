// The neck blank: the head joint, the truss rod, the tenon and its bolts, the headplate and the tuner holes.
// Engine-independent C++17, metres, newtons, radians and bench minutes. Every constant says S sourced (data/stations/kasagi.json names the page), C calculated (the sum is shown) or E our own estimate.
// Neck frame, as in Neck.h: x from the nut toward the bridge, y to the treble side, z up from the neck face. The head runs to negative x.
#pragma once
#include "Neck.h"
#include "Station.h"
namespace kobo {

class Kasagi {
public:
    // ---------- the blank ----------
    static constexpr double T = .023, WB = .086, WS = .060;                 // S (Quinn uses 22.2): thickness. C: head 79.5 at its widest and 3.25 to spare each side. E: the shaft sawn parallel once the heel is on
    static constexpr double A0 = 14 * PI / 180, L0 = .0922470, S0 = .0950721;                       // S: 14 degrees. C: T / tan 14 and T / sin 14
    static constexpr double HEAD = .113, SPARE = .036;                      // C: head beyond the slope. C: a 900 board less the 864 it needs
    static constexpr double HEAD_T = .0129, PLATE = .0018, HEAD_ALL = .0147;                         // C: guitar.py, the head's wood, its plate, and both
    // ---------- the saw and the plane ----------
    static constexpr double PULL = .0032, STEER = .040, BLADE = .012, PULL_MIN = .33;               // C: 95 mm in ten minutes by hand is 9.5 mm a minute, so one pull here is 20 s of sawing. E: steering, and the depth over which a deep blade answers
    static constexpr int NH = 21, LANES = 3; static constexpr double IRON = .057, LANE = .0287;      // C: the kanna in the CAD cuts 57 wide. C: 86 / 3
    static constexpr double DIP = 3e-5, MARKS = 8e-5;                       // E: what a tipped plane takes extra at an end. E: saw marks
    // ---------- the glue ----------
    static constexpr double AREA = S0 * WB, OPEN_MU = .10, DRY_MU = .35, TACK = 4;                  // C: 8176 mm2. E: friction of wet glue at first and at last, and the minutes between, set on the maker's open time of 4 to 6
    static constexpr double BRAD = 115, BLOCKS = 5000, SKATE = 3.2e-6, SKEW = 3e-7;                  // C: 32 MPa x 1.2 x 3 mm. E: end blocks. E: metres of slip a minute for each newton too many (3.2 mm for a kilonewton), and radians of turn the same way
    static constexpr double CLAMPS = 9100, WANT = .86e6;     // S: three bar clamps at 680 lb each. S: 125 psi, the low end for medium woods
    static constexpr double SHEAR = 8.48, LOAD = 1.466;                     // S: mahogany along the grain, MPa. C: 714 N x 15.75 mm at the nut over 50 x 14.7, times sin 14 cos 14
    static constexpr int WU = 10, WV = 4;                                   // cells of the glue brush, along the slope and across it
    // ---------- the rod ----------
    static constexpr int NG = 24; static constexpr double G0 = .027, G1 = .383, ROD_L = .362, IRON_W = .00635, NUT_L = .054, NUT_W9 = .0095, POCKET = .045;      // S (snippet): a 14 1/4 in low-profile rod, 6.35 wide, its nut end 9.5 wide over 54
    // ---------- tenon, bolts ----------
    static constexpr double TEN_L = .025, TEN_W = .019, LEAVE = 3e-4, PITCH = .00127, REACH = .001;  // S: tenon 25 long and 19 wide. E: what a careful saw leaves proud. C: 1/4-20 thread. E: how far the shoulder stands off before the key turns
    static constexpr double DROP = .2874, NUT_K = .25;                      // C: joint to scale line, as Neck::TO_SADDLE. E: nut factor, 0.2 to 0.3 is usual
    // ---------- the tuner holes ----------
    static constexpr double BIT = .005, REV = 1.5, PLAY = 6, GUIDE = .004;  // S: a 10 mm hole. E: turns a second. One second here is six on a real bench. E: the first 4 mm decide the direction
    static constexpr int NO = 72;                                           // points along the outline of the head

    // A saw in a cut: how deep it is, and at each of the two faces how far it is off the line (+ into the good wood) and where it is heading
    struct Kerf { double d = 0, e[2] = {0, 0}, th[2] = {0, 0}; int seen = 0;
        double pull(double p, double lean, double drift, double part = 1) { const double dd = PULL * p * part, k = 1 - std::exp(-dd / BLADE); for (int f = 0; f < 2; ++f) { const double go = STEER * lean + (f == seen ? 0 : drift * (p > .85 ? 2 : 1)); th[f] += (go - th[f]) * k; e[f] += th[f] * dd; } d += dd; return dd; }
        template <class IO> void io(IO& o) { o.d(d); for (int f = 0; f < 2; ++f) { o.d(e[f]); o.d(th[f]); } o.n(seen); } };

    // ---------- state ----------
    unsigned seed; double shopMin = 0; int boards = 0, ticks = 0;
    double L = .074; bool struck = false; Kerf k; double turned = 0, prof[2][NH] = {}; double h[LANES][NH] = {}; bool stacked = false; int strokes = 0;
    int brads = 0; bool block = false, open = false, closed = false, cured = false; double t = 0, F = 0, slip = 0, yaw = 0, tFull = 0, held = 0; int wet[WV] = {0, 0, 0, 0};
    int arrow[3] = {0, 0, 0}; bool heel = false, waste = false, plate = false; double headT = T;
    double g[NG] = {}, w[NG], stop = .009, nutW = IRON_W, rodH, rodW = .00635; bool bed = false, seated = false; int chops = 0;
    int cut = 0; Kerf s; double sh[4] = {0, 0, 0, 0}, off[2] = {0, 0}, tw = .0198, mw = .0191; bool dowel = false, inserts = false, home = false, strip = false, crush = false, split = false; double insLean = 0, turn = 0, Tq = 0, push_ = 0;
    double out[NO]; struct Hole { double px = 0, py = 0, z = 0, tx = 0, ty = 0, bx = 0, by = 0, tear = 0; bool awl = false, begun = false; } hole[6]; bool backed = false, over = false;

    static double noise(unsigned n) { n = (n ^ 61) ^ (n >> 16); n *= 9; n ^= n >> 4; n *= 0x27d4eb2d; n ^= n >> 15; n = n * 1664525u + 1013904223u; n ^= n >> 13; n *= 0x5bd1e995; n ^= n >> 15; return n / 2147483648.0 - 1; }     // -1 to 1, the same for the same number, so undo gives back the same wood and the same hand
    double rnd(int n) const { return noise(seed * 7919u + unsigned(n) * 104729u); }
    explicit Kasagi(unsigned sd = 1) : seed(sd) { for (double& v : w) v = IRON_W; for (double& v : out) v = -1; arrow[1 + int(rnd(3) > 0)] = 1; rodH = .0095 + .0001 * std::floor((rnd(4) + 1) * 2); insLean = .3 + .3 * (rnd(5) + 1); }     // one block comes from the saw the wrong way round. E: rods of one kind differ by 0.3 mm in height, so measure yours

    // Every field once, in one order. New fields go at the end, and 0 must mean "as it was before"
    template <class IO> void io(IO& o) {
        o.n(seed); o.d(shopMin); o.n(boards); o.n(ticks);
        o.d(L); o.n(struck); k.io(o); o.d(turned); for (auto& f : prof) for (double& v : f) o.d(v); for (auto& l : h) for (double& v : l) o.d(v); o.n(stacked); o.n(strokes);
        o.n(brads); o.n(block); o.n(open); o.n(closed); o.n(cured); o.d(t); o.d(F); o.d(slip); o.d(yaw); o.d(tFull); o.d(held); for (int& v : wet) o.n(v); for (int& v : arrow) o.n(v); o.n(heel); o.n(waste); o.n(plate); o.d(headT);
        for (double& v : g) o.d(v); for (double& v : w) o.d(v); o.d(stop); o.d(nutW); o.d(rodH); o.d(rodW); o.n(bed); o.n(seated); o.n(chops);
        o.n(cut); s.io(o); for (double& v : sh) o.d(v); for (double& v : off) o.d(v); o.d(tw); o.d(mw); o.n(dowel); o.n(inserts); o.n(home); o.n(strip); o.n(crush); o.n(split); o.d(insLean); o.d(turn); o.d(Tq); o.d(push_);
        for (double& v : out) { double q = v + 1; o.d(q); v = q - 1; } for (Hole& q : hole) { o.d(q.px); o.d(q.py); o.d(q.z); o.d(q.tx); o.d(q.ty); o.d(q.bx); o.d(q.by); o.d(q.tear); o.n(q.awl); o.n(q.begun); } o.n(backed); o.n(over);
    }
    // A save that was cut off half way gives 0 for what is missing. Lengths that can never be 0 go back to what a new blank has
    void heal() { const Kasagi n(seed); auto fix = [](double& v, double d) { if (!(v > 0) || !std::isfinite(v)) v = d; }; fix(L, n.L); fix(headT, T); fix(stop, n.stop); fix(nutW, IRON_W); fix(rodH, n.rodH); fix(rodW, n.rodW); fix(tw, n.tw); fix(mw, n.mw); fix(insLean, n.insLean); for (double& v : w) fix(v, IRON_W);
        L = std::clamp(L, .05, .11); cut = std::clamp(cut, 0, 4); brads = std::clamp(brads, 0, 2); }

    // ---------- 1. the slope ----------
    static double angle(double run) { return std::atan(T / run); }                              // C: 1 mm of error in the run is 0.14 degrees
    double slope() const { return std::hypot(T, L); }
    void mark(double run) { if (!k.d && !struck) L = std::clamp(run, .05, .11); }
    void strike() { if (!struck) { struck = true; shopMin += 20; } }
    double drift() const { return .012 * rnd(11 + boards); }                                    // E: how the saw wanders on the side you cannot see
    bool sawn() const { return struck && k.d >= slope() - 1e-9; }
    // One pull, or part of one. p is the weight of the hand, lean -1 to 1 tips the saw toward the good wood
    double pull(double p, double lean, double part = 1) { return pull(p, lean, part, drift()); }
    double pull(double p, double lean, double part, double B) { if (!struck || sawn()) return 0; const double d0 = k.d, dd = k.pull(p, std::clamp(lean, -1., 1.), B, part), S = slope(); shopMin += PULL_MIN * part; if (k.d > S) k.d = S; for (int i = 0; i < NH; ++i) { const double at = S * i / (NH - 1); if (at > d0 - 1e-9 || !d0) for (int f = 0; f < 2; ++f) prof[f][i] = k.e[f]; } return dd; }
    void turnRound() { k.seen ^= 1; turned = k.d; shopMin += .5; }
    double kerfOff() const { return std::max(std::fabs(k.e[0]), std::fabs(k.e[1])); }
    // The two pieces laid one on the other. u runs from the thin end of the long piece (0) to its thick end (.5), then from the thin end of the short piece to its thick end (1). The saw started at the thin end of the long piece
    double err(int f, double at) const { const double q = std::clamp(at, 0., 1.) * (NH - 1); const int i = std::min(NH - 2, int(q)); return prof[f][i] + (prof[f][i + 1] - prof[f][i]) * (q - i); }
    void stack() { if (!sawn() || stacked) return; stacked = true; shopMin += 8; for (int l = 0; l < LANES; ++l) for (int i = 0; i < NH; ++i) { const double u = double(i) / (NH - 1), at = u <= .5 ? 2 * u : 2 * (1 - u), e = err(0, at) * (1 - l / 2.) + err(1, at) * l / 2.; h[l][i] = (i == 10 ? 0 : i < 10 ? -e : e) + MARKS * .5 * (rnd(40 + l * NH + i) + 1); } }
    static void hull(const double* a, double* H) { int P[NH], n = 0; for (int i = 0; i < NH; ++i) { while (n >= 2 && (a[P[n - 1]] - a[P[n - 2]]) * (i - P[n - 2]) <= (a[i] - a[P[n - 2]]) * (P[n - 1] - P[n - 2])) --n; P[n++] = i; } for (int q = 0; q + 1 < n; ++q) for (int i = P[q]; i <= P[q + 1]; ++i) H[i] = a[P[q]] + (a[P[q + 1]] - a[P[q]]) * (i - P[q]) / (P[q + 1] - P[q]); }
    // The line the sole takes over a lane. Inside, it rides over the wood from high place to high place. As the iron starts, the sole in front of it lies on the wood; as it leaves, the sole behind does. So within 3 steps (about 29 mm, E) of an end it keeps its line and does not dip after a low edge
    static void sole(const double* a, double* H) { hull(a, H); for (int i = 0; i < 3; ++i) { H[i] = std::max(H[i], H[3] - (H[4] - H[3]) * (3 - i)); H[NH - 1 - i] = std::max(H[NH - 1 - i], H[NH - 4] - (H[NH - 5] - H[NH - 4]) * (3 - i)); } }
    // One stroke at y across the board, from u0 to u1. The sole is flat and rides on the highest wood of every lane under the iron. tip > 0: weight on the wrong end at u = 0, tip < 0 at u = 1
    double plane(double y, double u0, double u1, double cutT = 8e-5, double tip = 0) {
        if (!stacked || cured) return 0; if (u0 > u1) std::swap(u0, u1); double H[LANES][NH], top[NH]; bool in[LANES]; for (double& v : top) v = -1; int n = 0;
        for (int l = 0; l < LANES; ++l) if ((in[l] = std::fabs((l - 1) * LANE - y) < IRON / 2)) { ++n; sole(h[l], H[l]); for (int i = 0; i < NH; ++i) top[i] = std::max(top[i], H[l][i]); }
        if (!n) return 0; double off_ = 0; for (int i = 0; i < NH; ++i) { const double u = double(i) / (NH - 1); if (u < u0 - 1e-9 || u > u1 + 1e-9) continue; const double dip = DIP * (std::max(0., tip) * std::max(0., 1 - u / .2) + std::max(0., -tip) * std::max(0., (u - .8) / .2)), lim = top[i] - cutT - dip; for (int l = 0; l < LANES; ++l) if (in[l] && h[l][i] > lim) { off_ += h[l][i] - lim; h[l][i] = lim; } }
        ++strokes; shopMin += .15; return off_ / (n * NH);
    }
    // Light under a straightedge pressed at the middle of one slope: half 1 is the one that gets the glue, half 0 becomes the face of the head
    static double light(const double* a, int half) { double H[NH]; hull(a, H); const int m = half ? 15 : 5; const double s = (H[m + 1] - H[m - 1]) / 2; double big = 0; for (int i = m - 5; i <= m + 5; ++i) big = std::max(big, H[m] + s * (i - m) - a[i]); return big; }
    int worstLane() const { int w = 1; double m = 0; for (int l = 0; l < LANES; ++l) { const double g = std::max(light(h[l], 0), light(h[l], 1)); if (g > m + 1e-9) { m = g; w = l; } } return w; }
    void lightLine(int l, double* o) const { double H[NH]; hull(h[l], H); for (int i = 0; i < NH; ++i) o[i] = 0; for (int half = 0; half < 2; ++half) { const int m = half ? 15 : 5; const double s = (H[m + 1] - H[m - 1]) / 2; for (int i = m - 5; i <= m + 5; ++i) o[i] = std::max(o[i], H[m] + s * (i - m) - h[l][i]); } }      // what shows under the straightedge, to draw it
    double gap(int half = 1) const { if (!stacked) return 2e-5; double m = 0; for (auto& l : h) m = std::max(m, light(l, half)); return m; }      // not made yet: the shop's joint
    double light() const { return std::max(gap(0), gap(1)); }
    // Why there is light, in the lane that shows the most: + the wood is bent upwards there and the sole would ride over it for ever, by so much; - it is only a hollow, and long strokes will reach it
    double hump() const { if (!stacked) return 0; const double* a = h[worstLane()]; double H[NH]; sole(a, H); const double stays = std::max(light(H, 0), light(H, 1)); return stays > 3e-5 ? stays : -std::max(light(a, 0), light(a, 1)); }
    double twist() const { double a = 0, b = 0; for (int i = 0; i < NH; ++i) { a += h[0][i]; b += h[2][i]; } return (b - a) / NH; }                       // the square across the slope: one side higher than the other
    double headAngle() const { if (!struck) return A0; const double S = slope(); double a = angle(L); if (stacked) { double sxy = 0, sxx = 0; for (auto& l : h) for (int i = 0; i < NH; ++i) { const double u = double(i) / (NH - 1) - .5; sxy += u * l[i]; sxx += u * u; } a += std::atan(sxy / sxx / (2 * S)); } else if (k.d) a -= std::atan((k.e[0] + k.e[1]) / 2 / S); return a; }
    double lost() const { double m = 0; for (auto& l : h) for (int i = 0; i <= 10; ++i) m = std::max(m, -l[i]); if (!stacked) m = std::max({0., k.e[0], k.e[1]}); return m / std::sin(angle(L)); }                 // C: every millimetre off the slope moves the nut line 4.13 along the neck
    void freshBoard() { const double m = shopMin; const int b = boards + 1; Kerf z; k = z; struck = stacked = false; strokes = 0; turned = 0; L = .074; for (auto& f : prof) for (double& v : f) v = 0; for (auto& l : h) for (double& v : l) v = 0; boards = b; shopMin = m + 30; parted(); }
    bool sloped() const { return stacked && strokes > 0; }

    // ---------- 2. glue ----------
    static double mu(double min) { return OPEN_MU + (DRY_MU - OPEN_MU) * (1 - std::exp(-min / TACK)); }
    double grip() const { return BRAD * brads + (block ? BLOCKS : 0); }
    double excess() const { return F * (std::tan(headAngle()) - mu(t)) - grip(); }                                                                       // C: the clamps press on two faces that lie 14 degrees off the seam, so a quarter of the squeeze pushes along it
    double spread() const { int n = 0; for (int r : wet) for (int i = 0; i < WU; ++i) n += r >> i & 1; return double(n) / (WU * WV); }
    void setBrads(int n) { if (!open && !cured) { brads = std::clamp(n, 0, 2); shopMin += 3; } }
    void setBlocks(bool on) { if (!open && !cured) { block = on; shopMin += 4; } }
    // u along the slope and v across it, 0 to 1
    void brush(double u, double v) { if (closed || cured) return; open = true; const int i = std::clamp(int(u * WU), 0, WU - 1); const double q = v * WV - .5; for (int j = 0; j < WV; ++j) if (std::fabs(j - q) < .8) wet[j] |= 1 << i; }                          // E: a 25 mm brush
    void close() { if (open && !closed) { closed = true; F = 0; slip = brads ? 0 : 1e-4 * rnd(70); } }
    void squeeze(double dF) { if (closed && !cured) F = std::clamp(F + dF, 0., CLAMPS); }
    double pressure() const { return F / AREA; }
    double aim() const { return .5 * rnd(71); }                                                 // E: nobody sets a clamp exactly over the centreline
    void clock(double min) { if (!open || cured) return; shopMin += min; for (double left = min; left > 1e-12;) { const double dt = std::min(.01, left); left -= dt; if (closed) { const double X = excess(); if (X > 0) { slip += SKATE * X * dt; yaw += SKEW * X * aim() * dt; } if (!tFull && pressure() >= WANT) tFull = std::max(1e-6, t); } t += dt; } }
    bool loose() const { return t < 6; }                                                        // S: the maker's open time, 4 to 6 minutes
    bool setBack() { if (!closed || cured || !loose()) return false; F = 0; slip = yaw = 0; tFull = 0; t += .5; shopMin += .5; return true; }
    double quality() const { const double P = cured ? held / AREA : pressure(); const double qt = !tFull ? .8 * std::min(1., P / WANT) : (tFull <= 10 ? 1 : tFull <= 15 ? 1 - .2 * (tFull - 10) / 5 : std::max(.3, .8 - .05 * (tFull - 15))) * std::min(1., P / WANT); return qt * std::max(.2, 1 - std::max(0., gap(1) - 5e-5) / 3e-4) * spread(); }       // E, around the maker's 10 to 15 minutes in all
    double safety() const { return cured ? SHEAR * quality() / LOAD : 5.8; }                    // how many times stronger the seam is than the pull of the strings. The shop's joint: 5.8
    double step() const { return slip * std::sin(headAngle()); }
    double aside() const { return yaw * .19; }                                                  // C: the end of the head is 0.19 m from the middle of the seam
    void leaveIt() { if (!closed || cured) return; held = F; cured = true; shopMin += 5; }
    void parted() { t = F = slip = yaw = tFull = held = 0; for (int& v : wet) v = 0; open = closed = cured = heel = waste = plate = false; brads = 0; block = false; headT = T; }
    void cutApart() { if (!closed) return; parted(); shopMin += 60; }
    void turnBlock(int i) { if (i >= 0 && i < 3 && !heel) { arrow[i] ^= 1; shopMin += .2; } }
    int wrongBlocks() const { return arrow[0] + arrow[1] + arrow[2]; }
    void glueHeel() { if (cured && !heel) { heel = true; shopMin += 20; } }
    void sawBack() { if (cured && !waste) { waste = true; headT = HEAD_T + .0015; shopMin += 12; } }
    double planeBack(double part) { if (!waste || plate) return 0; const double c = .00015 * std::clamp(part, 0., 1.); headT = std::max(.004, headT - c); shopMin += .15; return c; }
    double seamAt() const { return (S0 - headT / std::tan(A0)); }                               // C: where the seam shows on the back of the head, from the nut line
    void gluePlate() { if (waste && !plate) { plate = true; shopMin += 25; } }

    // ---------- 3. the groove ----------
    static double station(int i) { return G0 + (G1 - G0) * i / (NG - 1); }
    bool inPocket(int i) const { return station(i) < G0 + POCKET - 1e-9; }
    void chop(double p) { if (seated) return; double high = 1; for (int i = 0; i < NG; ++i) if (inPocket(i)) high = std::min(high, g[i]); for (int i = 0; i < NG; ++i) if (inPocket(i)) g[i] = std::max(g[i], high + .001 * p); ++chops; shopMin += .6; }      // the chisel takes the high places first
    // The plough over a stretch of the neck. push is how hard the hand leans away from the fence, 0 to 1
    double plough(double x0, double x1, double p, double push = 0) { if (seated) return 0; if (x0 > x1) std::swap(x0, x1); double most = 0; for (int i = 0; i < NG; ++i) { const double x = station(i); if (x < x0 - 1e-9 || x > x1 + 1e-9 || (inPocket(i) && g[i] < .004)) continue; const double n = std::max(g[i], std::min(stop, g[i] + .00075 * p)); most = std::max(most, n - g[i]); g[i] = n; if (push > .35) w[i] += .00015 * (push - .35); } shopMin += std::fabs(x1 - x0) / (G1 - G0); return most; }
    void openNut(double p) { if (!seated) { nutW += .0005 * p; shopMin += 1; } }
    double lowest() const { return *std::min_element(g, g + NG); }  double deepest() const { return *std::max_element(g, g + NG); }  double widest() const { return *std::max_element(w, w + NG); }
    double proud() const { return std::max(0., rodH - lowest()); }  double low() const { return std::max(0., deepest() - rodH); }  double play() const { return std::max(0., widest() - rodW); }
    double depthAt(double x) const { const double q = std::clamp((x - G0) / (G1 - G0), 0., 1.) * (NG - 1); const int i = std::min(NG - 2, int(q)); return g[i] + (g[i + 1] - g[i]) * (q - i); }
    double left(int fret) const { return Neck::depthGoal(Neck::fretAt(fret)) - depthAt(Neck::fretAt(fret)); }                                              // C: wood behind the rod once the neck is carved
    double thinnest() const { double m = 1; for (int i = 0; i < NG; ++i) if (station(i) < .29) m = std::min(m, Neck::depthGoal(station(i)) - g[i]); return m; }
    bool nutFits() const { return nutW >= NUT_W9 - 1e-9; }
    int seat() { if (!nutFits()) return 1; if (proud() > 5e-5) return 2; seated = true; shopMin += 15; return 0; }                                           // 1 stops at its nut end, 2 stands proud, 0 it is in
    void lift() { seated = false; }
    void bedIt() { if (!bed) { bed = true; shopMin += 4; } }
    double rodLoose() const { const double v = std::max(low(), play()); return bed && v <= 5e-4 ? 0 : v; }                                               // S: silicone in the groove. E: how much it can take up
    void relay() { for (double& v : g) v = std::min(v, rodH - .0008); for (double& v : w) v = IRON_W; seated = bed = false; nutW = std::min(nutW, NUT_W9); shopMin += 45; }                      // a strip glued in, to cut again

    // ---------- 4. tenon and bolts ----------
    static constexpr const char* CUTS[4] = {"left shoulder", "right shoulder", "left cheek", "right cheek"};
    static double cutDeep(int c) { return c < 2 ? (WS - TEN_W) / 2 : TEN_L; }
    double sawTenon(double p, double lean, double part = 1) { if (cut > 3) return 0; const double dd = s.pull(p, std::clamp(lean, -1., 1.), .012 * rnd(80 + cut), part); shopMin += PULL_MIN * part; if (s.d >= cutDeep(cut)) { if (cut < 2) { sh[cut] = LEAVE - s.e[0]; sh[cut + 2] = LEAVE - s.e[1]; } else { off[cut - 2] = (s.e[0] + s.e[1]) / 2; tw -= off[cut - 2]; } ++cut; s = Kerf(); if (cut == 4) shopMin += 60; } return dd; }
    void turnTenon() { s.seen ^= 1; shopMin += .3; }
    void pare(int side, int passes = 1) { if (cut < 4 || home) return; tw -= Neck::PARE * passes; off[side ? 1 : 0] += Neck::PARE * passes; shopMin += .5 * passes; }
    double clear() const { return mw - tw; }
    static double pushFor(double c) { return 15 + 1.75e6 * std::max(0., 1e-4 - c); }              // E: newtons to slide it in
    double push() const { return pushFor(clear()); }
    int drive(double N) { push_ = N; if (cut < 4 || home || split) return home; if (N < push()) return 0; if (clear() < -1e-4 - 1e-9) { split = true; shopMin += 1; return 2; } home = true; turn = 0; shopMin += 1; return 1; }                 // E: a wedge fatter than the slot by 0.1 opens the block
    void pullOut() { if (home) { home = false; turn = Tq = 0; shopMin += 2; } }
    double swing() const { return std::max(0., clear()) / TEN_L * DROP; }                       // C: how far the neck can swing over the bridge while the bolts are loose
    void setDowel() { if (!dowel && !home) { dowel = true; inserts = false; shopMin += 90; } }
    void setInserts() { if (!inserts && cut > 3 && !home) { inserts = true; shopMin += 75; } }
    bool starts() const { return insLean <= 1.7; }                                              // C: 0.79 of play in an 8 mm hole over 26
    double standOff() const { return home ? std::max(0., REACH - turn * PITCH) : REACH; }
    // The key. It runs free until the shoulder meets the body. After that a tenth of a turn is a newton metre: E
    int key(double turns) { if (!home || !inserts) return 0; const double free = REACH / PITCH; turn = std::max(0., turn + turns); if (strip) { Tq = std::min(.1, Tq); return 0; } Tq = std::max(0., (turn - free) * 10); if (!dowel && Tq >= 2.9) { strip = true; Tq = .1; shopMin += 1; return 2; } if (dowel && Tq >= 5.5) { strip = crush = true; Tq = .1; return 2; } if (Tq >= 2.6 && !crush) { crush = true; return 1; } return 0; }       // C, from a borrowed lag screw formula: 2.9 and 5.5. C: 2.0 kN under a 19 washer reaches 8.3 MPa at 2.6
    static double preload(double Nm) { return Nm / (NUT_K * .00635); }                          // C: 630 N for each newton metre
    double openAt() const { return home ? 3e-4 * std::max(0., 1 - preload(Tq) / 119) : 0; }      // C: 119 N on the lower bolt. E: how far it gives
    static double dropFor(double Nm) { return 3e-4 * std::max(0., 1 - preload(Nm) / 119) / .054 * DROP; }                                                   // C: the tilt over 54, carried to the bridge
    double gap0() const { return .00175 + ((sh[0] + sh[1]) - (sh[2] + sh[3])) / 2 * Neck::TO_SADDLE / Neck::HEEL_H; }
    double side0() const { return ((sh[1] + sh[3]) - (sh[0] + sh[2])) / 2 * Neck::TO_SADDLE / Neck::CHEEKS; }
    void shim() { if (cut > 3 && !home) { tw += 6e-4; shopMin += 40; } }
    void mendBolts() { if (strip) { dowel = true; inserts = true; } strip = crush = false; turn = Tq = 0; shopMin += 75; }
    void mendBlock() { split = false; shopMin += 50; }

    // ---------- 5. the head ----------
    // The outline of the head, from blender/guitar.py. x across, y from the back of the nut
    static const std::array<std::array<double, 2>, 19>& headLine() { static const std::array<std::array<double, 2>, 19> p = {{{-23, 0}, {-29, 16}, {-34, 40}, {-36.5, 90}, {-38.5, 140}, {-39, 160}, {-36, 172}, {-27, 179.5}, {-14, 184}, {0, 187}, {14, 188.5}, {27, 187.5}, {36, 182}, {40.5, 170}, {39.5, 140}, {36.5, 90}, {34, 40}, {29, 16}, {23, 0}}}; return p; }
    struct Edge { double x, y, nx, ny; };                                   // a point on the line, and the way out
    static const std::array<Edge, NO>& edge() { static const std::array<Edge, NO> E = [] { const auto& P = headLine(); double len[19] = {0}; for (int i = 1; i < 19; ++i) len[i] = len[i - 1] + std::hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]); std::array<Edge, NO> q;
        auto on = [&](double s, int c) { int i = 1; while (i < 18 && len[i] < s) ++i; const double u = std::clamp((s - len[i - 1]) / (len[i] - len[i - 1]), 0., 1.); const double a = P[std::max(0, i - 2)][c], b = P[i - 1][c], d = P[i][c], e = P[std::min(18, i + 1)][c]; const double m0 = i > 1 ? (d - a) / 2 : d - b, m1 = i < 18 ? (e - b) / 2 : d - b, U = u * u, V = U * u; return .5 * (b + (d - b) * u) + .5 * ((2 * V - 3 * U + 1) * b + (V - 2 * U + u) * m0 + (3 * U - 2 * V) * d + (V - U) * m1); };
        for (int i = 0; i < NO; ++i) { const double s = len[18] * i / (NO - 1); q[i].x = on(s, 0) / 1000; q[i].y = on(s, 1) / 1000; } for (int i = 0; i < NO; ++i) { const Edge a = q[std::max(0, i - 1)], b = q[std::min(NO - 1, i + 1)]; const double n = std::hypot(b.x - a.x, b.y - a.y); q[i].nx = -(b.y - a.y) / n; q[i].ny = (b.x - a.x) / n; } return q; }(); return E; }
    static const std::array<std::array<double, 2>, 6>& post() { static const std::array<std::array<double, 2>, 6> p = [] { std::array<std::array<double, 2>, 6> q; const double y[6] = {44, 86, 128, 128, 86, 44}; for (int i = 0; i < 6; ++i) { const double w = y[i] <= 90 ? 34 + 2.5 * (y[i] - 40) / 50 : 36.5 + 3 * (y[i] - 90) / 50; q[i] = {(i < 3 ? -1 : 1) * (w - (i == 0 || i == 5 ? 12 : 14)) / 1000, y[i] / 1000}; } return q; }(); return p; }      // C: 44, 86 and 128 from the nut, 12 and 14 in from the edge
    int around() const { int n = 0; for (double v : out) n += v > -.9; return n; }  bool freed() const { return around() == NO; }
    // The turning saw passes point i, off metres outside the pencil line. It cannot give wood back
    bool sawEdge(int i, double o) { if (i < 0 || i >= NO || out[i] > -.9 || o > .006 || o < -.004) return false; out[i] = o; shopMin += .5; return true; }
    void file(int i, double take = 2.5e-4) { for (int j = -2; j <= 2; ++j) if (const int q = i + j; q >= 0 && q < NO && out[q] > -.9) { const double c = take * (1 - std::abs(j) / 3.); if (out[q] > 0) out[q] = std::max(0., out[q] - c); } shopMin += .06; }
    double rough() const { double m = 0; for (double v : out) if (v > -.9) m = std::max(m, std::fabs(v)); return m; }  double inside() const { double m = 0; for (double v : out) if (v > -.9) m = std::max(m, -v); return m; }
    double wall(int i) const { double m = 1; const double x = post()[i][0] + hole[i].px, y = post()[i][1] + hole[i].py; for (int j = 0; j < NO; ++j) { const Edge& e = edge()[j]; const double o = out[j] > -.9 ? out[j] : 0; m = std::min(m, std::hypot(e.x + e.nx * o - x, e.y + e.ny * o - y)); } return m - BIT; }      // wood between the hole and the edge
    bool through(int i) const { return hole[i].z >= HEAD_ALL - 1e-9; }  int drilled() const { int n = 0; for (int i = 0; i < 6; ++i) n += through(i); return n; }
    // The point of the awl finds the crossing of two knife lines: a quarter of the miss is left. E
    bool prick(int i, double ox, double oy) { Hole& q = hole[i]; if (q.begun || std::hypot(ox, oy) > .004) return false; q.awl = true; q.px = ox * .25; q.py = oy * .25; shopMin += .5; return true; }
    static double feed(double p) { return 5e-5 + 3.5e-4 * p; }                                  // E: metres a turn
    static double tearFor(double f, double rest, bool behind) { return rest < .0015 && f > 1.2e-4 && !behind ? 40 * (f - 1.2e-4) : 0; }                       // E: a splinter at the back. S: scrap clamped behind holds the fibres down
    // Seconds of play with the brace turning. sx and sy are where the hand leans it, -1 to 1
    int drill(int i, double dt, double p, double sx, double sy) {
        Hole& q = hole[i]; if (through(i)) return 0; if (over && q.z < HEAD_ALL - .0021) return 0;
        if (!q.begun) { q.begun = true; const double miss = (q.awl ? .00015 : .0008) * (1 + .25 * rnd(250 + i + ticks)), a = 3 * rnd(200 + i + 31 * ticks); q.px += miss * std::cos(a); q.py += miss * std::sin(a); q.bx = (rnd(210 + i + ticks) > 0 ? 1 : -1) * (1.4 + .8 * std::fabs(rnd(220 + i + ticks))); q.by = (rnd(230 + i + ticks) > 0 ? 1 : -1) * (.9 + 1. * std::fabs(rnd(240 + i + ticks))); q.tx = q.bx; q.ty = q.by; }       // E: nobody stands a brace upright without looking
        for (double left_ = dt; left_ > 1e-9;) { const double q_ = std::min(.02, left_); left_ -= q_; ++ticks; const double root = std::sqrt(q_), free = std::clamp(1 - q.z / GUIDE, 0., 1.), a = 1 - std::exp(-3.2 * q_); q.bx += .4 * root * 1.7 * rnd(1000 + 2 * ticks); q.by += .4 * root * 1.7 * rnd(1001 + 2 * ticks);        // E: the hand wanders 0.4 degrees in a second
            if (!over) { q.tx += (6 * std::clamp(sx, -1., 1.) + q.bx - q.tx) * a * free; q.ty += (6 * std::clamp(sy, -1., 1.) + q.by - q.ty) * a * free; } const double f = feed(p); q.tear = std::max(q.tear, tearFor(f, HEAD_ALL - q.z, backed || over) * ((i == 0 || i == 5) && cured && safety() < 4 ? 2 : 1)); q.z = std::min(HEAD_ALL, q.z + f * REV * PLAY * q_); shopMin += PLAY * q_ / 60; if (through(i)) { shopMin += 12; return 1; } }
        return 0;
    }
    double tilt(int i) const { return std::hypot(hole[i].tx, hole[i].ty); }                      // degrees
    double exitShift(int i) const { return HEAD_ALL * std::tan(tilt(i) * PI / 180); }            // C: 0.26 for each degree
    double missed(int i) const { return std::hypot(hole[i].px, hole[i].py); }
    double worst(int what) const { double m = 0; for (int i = 0; i < 6; ++i) if (hole[i].begun) m = std::max(m, what == 0 ? (hole[i].z > .001 ? tilt(i) : 0) : what == 1 ? missed(i) : hole[i].tear); return m; }
    static double clearA(double in) { return 2.16e-3 - .997 * in; }                             // C: the A string past the windings on the low E post
    void plug(int i) { if (hole[i].begun) { hole[i] = Hole(); ++ticks; shopMin += 40; } }
    void mendTear(int i) { if (hole[i].tear > 0) { hole[i].tear = std::min(8e-4, hole[i].tear * .15); shopMin += 20; } }       // E: glue, press the splinter down, scrape

    // ---------- what the mentor sees on each bench, worst first. severity 0 note, 1 caution, 2 failure ----------
    static std::string mm(double v, int n = 1) { char b[32]; snprintf(b, 32, "%.*f", n, v * 1000 + 0.); return b; }
    static std::string dg(double v, int n = 1) { char b[32]; snprintf(b, 32, "%.*f", n, v + 0.); return b; }
    std::vector<Advice> mentor(int tool) const {
        std::vector<Advice> v; auto say = [&](int s_, std::string a, std::string b, std::string c, int at = -1) { v.push_back({s_, a, b, c, at}); };
        if (tool == 0) {
            const double A = headAngle() * 180 / PI; if (struck && (A < 13 || A > 17)) say(1, "The bevel shows light. This slope is " + dg(A) + " degrees.", "Our guide allows 13 to 17. We want 14.", k.d > 0 ? "Plane it true, or start on a fresh board." : "Undo, and move the second line.");
            if (k.d > 0 && !sawn()) { const double e = k.e[k.seen]; if (std::fabs(k.e[k.seen ^ 1]) > 5e-4 && k.d - turned > .012) say(1, "You see one line. The saw follows two.", "It pulls to one side at the back, and you have not looked for " + mm(k.d - turned, 0) + " mm.", "Turn the board round."); if (e > 1.5e-3) say(2, "The cut is " + mm(e) + " mm inside the good wood.", "Planing that out costs " + mm(4.13 * e, 0) + " mm of neck.", "Lean the saw to the waste side, gently."); else if (std::fabs(e) > 5e-4) say(1, "The cut has left the line by " + mm(std::fabs(e)) + " mm.", "A deep blade answers slowly.", "Lean it back a little, and give it time."); }
            if (sawn() && !stacked) { if (kerfOff() > 1.5e-3) say(2, "It is off, and only the turned side showed it.", "The cut wandered " + mm(kerfOff()) + " mm.", "The plane can still save it. It costs length."); else say(0, "Through.", "The plane will do the rest.", "Lay one piece on the other, so that the two slopes make one."); }
            if (stacked) { if (lost() > .015) say(2, "That is " + mm(lost(), 0) + " mm of neck gone.", "The board has " + mm(SPARE, 0) + " to spare, and the head needs some of it.", "Start on a fresh board."); if (light() > 5e-5 && hump() > 0) say(light() > 2e-4, "It is high in the middle.", "A plane rides over a hump and leaves it there, however often you go.", "Start and stop a finger's width inside the ends until it cuts no more. Then take long ones."); else if (light() > 2e-4) say(1, "There is light under the straightedge.", "Glue does not fill a gap. It only covers it.", "Long strokes, end to end, until the hollow is gone."); else if (light() > 5e-5) say(0, "Nearly. A hair of light still shows.", "The plane has stopped cutting in the low places. That is right.", "One or two long ones, end to end."); else if (std::fabs(twist()) > 3e-4) say(1, "Flat, but the square rocks.", "One side is " + mm(std::fabs(twist())) + " mm higher, so the head would twist.", "Take a few strokes along the high side only."); else if (strokes) say(0, "No light.", "One shaving over both slopes.", "Do not touch it again. Take it to the glue."); }
        }
        if (tool == 1) {
            if (closed && !cured) { if (slip > 3e-3) say(2, "It skated " + mm(slip) + " mm.", "The clamps press on faces that lie 14 degrees off the seam, so a quarter of the squeeze pushes the pieces apart.", loose() ? "Let the clamps off and set it back." : "The glue has begun to take. Cut it apart and start again."); else if (slip > 5e-4) say(1, "It moved. Stop.", "Squeezing harder makes it worse. The pencil lines have parted by " + mm(slip) + " mm.", loose() ? "Let the clamps off and set it back." : "Hold it there."); else if (excess() > -60 && F > 300) say(1, "Easy. It is about to slide.", "The glue is still slippery.", "Wait at this squeeze."); else if (t > 15 && !tFull) say(2, "The glue has gone dull.", "The maker allows 10 to 15 minutes in all.", "Undo, or cut it apart and start again."); else if (t > 10 && !tFull) say(1, "The clock is running.", "Full pressure should be on by ten minutes.", "Tighten now. It holds."); else if (tFull && slip <= 5e-4) say(0, "Beads all round, and the lines still meet.", "Full pressure, and the glue is still open.", "Leave it for the night."); }
            if (cured) { if (safety() < 2) say(2, "This seam will not hold the strings.", "It is only " + dg(safety()) + " times stronger than their pull. We want four.", "Cut it apart and glue it again."); else if (safety() < 4) say(1, "The seam is weaker than it should be.", "It carries " + dg(safety()) + " times the pull of the strings. A good one carries nearly six.", spread() < .9 ? "Glue was missing in places." : "Next time be sooner with the clamps, and harder."); if (std::fabs(yaw) * .19 > .003) say(1, "The head leans " + mm(std::fabs(yaw) * .19) + " mm to one side.", "That eats the spare width.", "Draw the outline from the centreline of the neck, not from the edges."); if (waste && headT < .0125) say(1, "The head is getting thin.", mm(headT) + " mm. The tuners are made for 14.7 with the plate on.", "Stop here."); if (heel && wrongBlocks()) say(1, "One arrow points the wrong way.", "When you carve the heel, that block will tear where the others cut clean.", "Remember it when you carve."); }
        }
        if (tool == 2) {
            const double L1 = thinnest(); if (deepest() > 0 && L1 < .0025) say(2, "Only " + mm(L1) + " mm would be left behind the rod.", "A real neck broke there with less than one.", "Glue a strip in the bottom, and cut it again."); else if (deepest() > 0 && L1 < .004) say(1, "The groove is getting deep.", mm(L1) + " mm would be left behind it. The bow of the neck does not change, but you carve into it from behind.", "Stop, and measure."); if (play() > 3e-4) say(1, "The groove is " + mm(play()) + " mm too wide.", "The rod will click when you tap the neck.", "Hold the fence tight. A strip of wood can close it again."); if (seated && low() > 3e-4) say(1, "The rod lies " + mm(low()) + " mm low.", "It touches the fretboard only when it is turned hard.", "Bed it in silicone, or glue a strip under it."); if (seated && rodLoose() <= 3e-4 && !v.size()) say(0, "It drops in, and it lies flush.", "There are " + mm(left(1)) + " mm behind it at the first fret.", "Remember that when you carve.");
        }
        if (tool == 3) {
            if (strip) say(2, "The wood gave way, not the bolt.", dowel ? "Even a hardwood dowel strips at about 5.5 newton metres, our estimate." : "Threads in end grain are like a screw in a broom.", "Dowel, glue, tomorrow."); if (split) say(2, "The block has split.", "A fat tenon is a wedge.", "Glue the block, then pare until it slides by hand."); if (crush && !strip) say(1, "The washer has sunk into the block.", "The bolt squeezes harder than the wood can stand.", "Let it off, put a wider washer under it, and use two fingers."); else if (Tq > 1.6 && !strip) say(1, "Thumb and finger. That is enough for a guitar.", "The strings ask 119 newtons of the lower bolt. You have " + std::to_string(int(preload(Tq) / 10) * 10) + ".", "Stop here."); if (cut > 3 && clear() > 3e-4) say(1, "The tenon rocks.", "It has " + mm(clear(), 2) + " mm of room, and the neck can swing " + mm(swing()) + " mm over the bridge.", "Glue a shaving on each cheek."); if (home && !dowel && !strip) say(1, "The inserts sit in bare end grain.", "They strip at about 2.9 newton metres, our estimate, and a hand can do that without noticing.", "Take it apart and glue a hardwood dowel across the pull first."); if (cut > 3 && !home && push() > 60 && push_ > 60) say(1, "Slide, do not drive.", "It asks for " + std::to_string(int(push())) + " newtons. By hand means under 60.", "Look for the shiny marks, and pare there.");
            if (home && inserts && !strip && !crush && Tq >= .8 && Tq <= 1.5 && dowel) say(0, "The shoulder closed with a soft stop.", "No glue in this joint. It can come apart again in fifty years.", "Leave the bolts so.");
        }
        if (tool == 4) for (int i = 0; i < 6; ++i) if (hole[i].begun) { const Hole& q = hole[i]; if (q.tear > .004) say(2, "The back has torn " + mm(q.tear, 0) + " mm.", "The bit pushed the last fibres out instead of cutting them.", "Clamp scrap behind, and press less at the end. Glue the splinter down.", i); else if (q.tear > .001) say(1, "A splinter at the back.", "The last two millimetres want a light hand and wood behind them.", "Glue it down.", i); if (through(i) && tilt(i) > 3) say(2, "This hole leans " + dg(tilt(i)) + " degrees.", "The tuner would sit crooked and turn stiffly.", "Plug it and drill again.", i); else if (through(i) && tilt(i) > 1.5) say(1, "This hole leans " + dg(tilt(i)) + " degrees.", "The bit comes out " + mm(exitShift(i), 2) + " mm off at the back.", "Look at the squares, not at the hole.", i); if (missed(i) > 1.5e-3) say(2, "This hole is " + mm(missed(i)) + " mm off its mark.", "", "Plug it and drill again.", i); else if (missed(i) > 5e-4) say(1, "This hole is " + mm(missed(i)) + " mm off its mark.", hole[i].awl ? "The awl went in beside the cross, and the bit follows the awl." : "Without a small hole to sit in, the tip walks.", hole[i].awl ? "Look twice before you press it. A mark can be pricked again until you drill." : "Use the awl first.", i); if (wall(i) < .004) say(1, "Only " + mm(wall(i)) + " mm of wood to the edge.", "One builder wants four or five, in maple.", "Mind that hole.", i); }
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    // The six checks. The angle of the neck is not one of them: that is the next bench's work
    Bench::Grade grade() const {
        bool posts = drilled() == 6; for (int i = 0; i < 6; ++i) posts = posts && tilt(i) <= 1.5 && missed(i) <= 5e-4 && hole[i].tear <= .001; const double a = headAngle() * 180 / PI;
        return rank({{"Head at 14 degrees, and no light under the slope", sloped() && std::fabs(a - 14) <= 1 && light() <= 5e-5}, {"The seam tight, and the head straight", cured && safety() >= 4 && slip <= 5e-4 && std::fabs(aside()) <= 1e-3}, {"The rod flush, quiet, with 4 mm of wood behind it", seated && low() <= 3e-4 && rodLoose() <= 3e-4 && left(1) >= .004}, {"The tenon slides by hand and does not rock", dowel && cut > 3 && home && push() <= 60 && clear() <= 3e-4}, {"The bolts firm, and nothing crushed", home && Tq >= .8 && Tq <= 1.5 && !crush && !strip && !split}, {"Six holes, upright and clean at the back", posts}});
    }
};
}
