// The page's way into sim/include/kobo/st_heri.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_heri.data.js.
// This station measures in millimetres and newtons on both sides, except along the strip on the iron, which is in metres as on the bend bench.
#include "kobo/st_heri.h"
static std::unique_ptr<Heri> T;
static double r3(double v) { v = std::round(v * 1000) / 1000; return v == 0 ? 0 : v; }
API void heri_new(int seed) { T = std::make_unique<Heri>(unsigned(seed)); }
API int heri_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void heri_unpack() { if (inb.empty()) return; T = std::make_unique<Heri>(); IO o{false, inb}; T->io(o); }
API void heri_waist(double mm) { T->waist(mm); }
API void heri_wood(double top, double side) { T->wood(top, side); }
// one stroke along the rim. kind: 0 trim, 1 knife on the plate, 2 knife on the side, 3 pare the step, 4 pare the ledge, 5 scrape above, 6 scrape the side
API void heri_begin(int kind, int f, int i, double a, double b, int n) { T->begin(kind, f, i, a, b, n); }
API void heri_lean(double b) { T->sk.b = std::clamp(b, 0., 1.); }
API int heri_to(int i) { const auto r = T->to(i); std::ostringstream o; o << "{\"cut\":" << r3(r.cut) << ",\"risk\":" << r3(r.risk) << ",\"ahead\":" << r3(r.ahead) << ",\"split\":" << r3(r.split) << ",\"tear\":" << r3(r.tear) << ",\"dent\":" << r3(r.dent) << ",\"steps\":" << r.steps << ",\"dir\":" << r.dir << ",\"up\":" << yes(r.up) << ",\"met\":" << yes(r.met) << ",\"glide\":" << yes(r.glide) << ",\"back\":" << yes(r.back) << "}"; return emit(o); }
API void heri_mendsplit(int f) { T->mendSplit(f & 1); }
// the end graft
API void heri_saw(int k, double e0, double e1, double share) { T->saw(k & 1, e0, e1, share); }
API double heri_chop(double u, double v0, double v1, double b) { return T->chop(u, v0, v1, b); }
API void heri_plane(double m0, double m1, int n) { T->planeWedge(m0, m1, n); }
API void heri_push() { T->push(); }
API void heri_pull() { T->pullOut(); }
API void heri_newwedge() { T->newWedge(); }
API int heri_gluewedge() { return T->glueWedge(); }
API void heri_level(int n) { T->level(n); }
API void heri_redo() { T->redoGraft(); }
// the ledges
API void heri_measure() { if (!T->measured) { T->measured = true; T->shopMin += 2; } }
API void heri_gauge(double v) { T->dSet = std::clamp(v, 1.5, 2.8); }
API void heri_mendtear(int f) { T->mendTear(f & 1); }
API void heri_veneer(int f) { T->veneer(f & 1); }
// the strip on the iron
API void heri_strap(int on) { T->strap = on; }
API void heri_ironc(double c) { T->ironC = std::clamp(c, 120., 240.); }
API void heri_water() { T->water(); }
API void heri_iron(double dt, double at, double pull) { T->iron(dt, at, pull); }
API void heri_rest(double dt) { T->rest(dt); }
API int heri_dry() { return T->dryFit(); }
API void heri_newpack() { T->newPack(); }
// The strip as it lies on the iron at `at` metres from the neck, and the curve it has to take. x along, y toward the iron's side, both from the place of contact, 14 numbers for each of 121 stations
API int heri_strip(double at) {
    const Strip& s = T->onIron(); const int n = Strip::NS, c = std::clamp(int(at / s.ds + .5), 0, n - 1); const double way = s.want[c] < 0 ? -1 : 1; std::vector<std::array<double, 4>> p(n);
    for (int k = 0; k < 2; ++k) for (int d : {1, -1}) { double a = 0, x = 0, y = 0; p[c][2 * k] = p[c][2 * k + 1] = 0; for (int i = c + d; i >= 0 && i < n; i += d) { const double q = k ? (s.want[i] + s.want[i - d]) / 2 : (s.st[i].k + s.st[i - d].k) / 2; a += way * q * s.ds; const double b = a - way * q * s.ds / 2; x += d * s.ds * std::cos(b); y += s.ds * std::sin(b); p[i][2 * k] = x; p[i][2 * k + 1] = y; } }
    buf.clear(); for (int i = 0; i < n; ++i) { const auto& q = s.st[i]; double e = 0; int m = 0; for (int j = std::max(0, i - 4); j <= std::min(n - 1, i + 4); ++j) e += s.st[j].k - s.want[j], ++m; for (double v : {p[i][0], p[i][1], p[i][2], p[i][3], s.temperature(i), s.moisture(i), s.softness(i), std::max(q.scorchIn, q.scorchOut), q.damage, double(q.cracked), q.k, s.want[i], e / m, way}) buf.push_back(float(v)); }
    return n; }
API int heri_ironsays(double at, double pull) { std::ostringstream o; const Strip& s = T->onIron(); o << s.mentor(std::clamp(int(at / s.ds + .5), 0, Strip::NS - 1), std::fabs(pull) * Heri::FULL); return emit(o); }
API double heri_length() { return T->bent == 1 && T->band ? T->band->length : .7533; }
// tape and cord
API int heri_tape(int f, int i, double pull) { return T->tape(f & 1, i, pull); }
API int heri_untape(int f, int i) { return T->untape(f & 1, i); }
API int heri_cord(int f, int a, int b) { return T->cord(f & 1, a, b); }
API double heri_angle(int a, int b) { if (a == b) return 90; const auto r = Heri::cordAngle(a, b); return std::max(r.first, r.second); }
API int heri_partner(int a) { return T->partner(a); }
API void heri_spread(int f) { T->spread(f & 1); }
API void heri_clock(int f, double min) { f &= 1; if (T->clock[f] >= 0 && T->boundH[f] < 0) { T->clock[f] = std::min(30., T->clock[f] + min); T->shopMin += min; } }
API void heri_again(int f) { T->again(f & 1); }
API int heri_takeoff(int f) { return T->takeOff(f & 1); }
API int heri_close(int f) { return T->close(f & 1); }
API void heri_fill(int f) { T->fill(f & 1); }
API int heri_ties(int f) { f &= 1; buf.clear(); for (auto& t : T->tie[f]) for (double v : {double(t.i), t.kind, t.pull, t.at}) buf.push_back(float(v)); return (int)T->tie[f].size(); }
API int heri_lines(int f) { f &= 1; buf.clear(); for (double v : T->lines[f]) { buf.push_back(float(int(v) / 1000)); buf.push_back(float(int(v) % 1000)); } return (int)T->lines[f].size(); }

API void heri_wait(double h) { T->wait(h); }
API void heri_helper(int job, int f) { T->helper(job, f & 1); }
API int heri_left(int kind, int f, int from) { return T->left(kind, f & 1, from); }
API int heri_ready(int tool) { return T->ready(tool); }
API void heri_catchup(int tool) { T->catchUp(tool); }
// the rim, once: x, y, outward normal, along, distance from the neck, angle to the grain. 8 numbers for each of 240 stations
API int heri_rim() { buf.clear(); const auto& r = Heri::rim(); for (int i = 0; i < Heri::N; ++i) for (double v : {r.x[i], r.y[i], r.nx[i], r.ny[i], r.tx[i], r.ty[i], r.s[i], r.a[i]}) buf.push_back(float(v)); return Heri::N; }
// which way is downhill at a station: 1 toward the tail, -1 toward the neck, 0 either
API int heri_down(int i) { return Heri::slant(Heri::alpha(i)) < .05 ? 0 : Heri::uphill(i, 1) ? -1 : 1; }
static constexpr int COLS = 25;
API int heri_cols() { return COLS; }
// everything along the edge of plate f, COLS numbers for each of 121 stations
API int heri_rows(int f) { f &= 1; buf.clear(); const bool wet = T->clock[f] >= 0 && T->boundH[f] < 0; for (int i = 0; i < Heri::H; ++i) { const double g = T->gap[f][i], t = T->target(f, i);
        for (double v : {T->over[f][i], T->split[f][i], f ? 0 : T->kTop[i], T->kSide[f][i], f ? 0 : T->shelf[i], T->d[f][i], T->chip[f][i], T->tearTop[f][i], T->tearSide[f][i], g, T->bond[f][i], T->pTop[f][i], T->pSide[f][i], T->lossTop[f][i], T->lossSide[f][i],
            std::exp(-T->lossTop[f][i] / .02), std::exp(-T->lossSide[f][i] / .02), T->wander[f][i], t, std::clamp((T->d[f][i] - 1.75) / .3, 0., 1.), T->splitSeen(f, i), T->tearSeen(f, i), T->gapSeen(f, i), wet && g < .15 ? 1. : 0., T->tb - T->d[f][i]}) buf.push_back(float(v)); } return Heri::H; }
// a chip of b mm at station i, before it is taken: how near the split comes to the guitar, either way along. 1 is there
API double heri_risk(int f, int i, int dir, double b) { f &= 1; i = std::clamp(i, 0, Heri::H - 1); return Heri::bite(T->over[f][i], b, Heri::uphill(i, dir), Heri::alpha(i), Heri::splitC(T->J(f))).risk; }

static double share(const Heri::A& a, double goal) { int n = 0; for (double v : a) n += v >= goal; return double(n) / double(a.size()); }
API int heri_state() {
    const auto& h = *T; std::ostringstream o; const auto num = [&](const char* k, double v) { o << ",\"" << k << "\":" << r3(v); }; const auto bit = [&](const char* k, bool v) { o << ",\"" << k << "\":" << yes(v); };
    o << "{\"touched\":" << yes(h.shopMin > 0 || h.hours > 0 || h.help); num("min", h.shopMin); num("hours", h.hours); num("help", h.help); num("tb", h.tb); num("dSet", h.dSet); bit("measured", h.measured); bit("bound", h.bound()); num("tall", Heri::TALL); num("ledge", Heri::LEDGE); num("step", Heri::STEP); num("out", Heri::STEP_OUT); num("side", Heri::SIDE); num("top", Heri::TOP_T); num("open", Heri::OPEN); num("total", Heri::TOTAL);
    o << ",\"face\":["; for (int f = 0; f < 2; ++f) { double lo = 0, left = 0, hi = 0; int bump = 0; for (double v : h.over[f]) { lo = std::min(lo, v); hi = std::max(hi, v); left += std::max(0., v) / Heri::H; bump += v > .05; } const auto w = h.widths(f); int kd = 0, dd = 0, sd = 0; double dmin = 9; for (int i = 0; i < Heri::H; ++i) { const double t = h.target(f, i); kd += h.kSide[f][i] >= t - .02; dd += h.d[f][i] >= t - .05; sd += h.shelf[i] >= Heri::STEP - .12; dmin = std::min(dmin, h.d[f][i]); }
        double gd = 0; for (double g : h.gap[f]) gd += g > .10; int scr = 0, scs = 0; for (int i = 0; i < Heri::H; ++i) scr += h.pTop[f][i] <= .02, scs += h.pSide[f][i] <= .02;
        const int job = h.boundH[f] >= 0 ? 4 : !f && share(h.kTop, 1.1) < 1 && share(h.shelf, 1.) < 1 ? 0 : !f && share(h.shelf, 1.) < 1 ? 1 : dd == Heri::H ? 4 : kd < Heri::H && dd < Heri::H ? 2 : 3;   // which of the four jobs at the ledge comes next
        o << (f ? ",{" : "{") << "\"lipMax\":" << r3(hi); num("lipMean", left); num("rough", double(bump) / Heri::H); num("dent", -lo); num("split", Heri::most(h.split[f])); num("splitSeen", h.worstSplit(f)); num("cover", h.cover(f)); bit("glued", h.glued_[f] > 0); num("run", h.nextRun(f)); bit("lipDone", h.lipDone(f));
        num("kTop", share(h.kTop, 1.1)); num("shelf", double(sd) / Heri::H); num("kSide", double(kd) / Heri::H); num("cut", double(dd) / Heri::H); num("dMax", Heri::most(h.d[f])); num("dMin", dmin); num("tear", h.worstTear(f)); num("tearTop", Heri::most(h.tearTop[f])); num("tearSide", Heri::most(h.tearSide[f])); bit("mended", h.glueT[f] > 0); num("wander", Heri::most(h.wander[f])); bit("ledgeDone", h.ledgeDone(f)); num("job", job); bit("deep", Heri::most(h.d[f]) > h.tb);
        num("ties", double(h.tie[f].size())); num("cords", double(h.lines[f].size())); num("plan", double(h.plan[f].size())); num("clock", h.clock[f]); num("boundH", h.boundH[f]); num("gap", Heri::most(h.gap[f])); num("gapAt", Heri::where(h.gap[f])); num("open", gd / Heri::H); num("gapSeen", h.worstGap(f)); num("held", h.held(f)); bit("filled", h.filled[f] > 0);
        num("pTop", Heri::most(h.pTop[f])); num("pSide", Heri::most(h.pSide[f])); num("above", double(scr) / Heri::H); num("beside", double(scs) / Heri::H); num("loss", Heri::most(h.lossTop[f])); num("lossSide", Heri::most(h.lossSide[f])); num("ripple", Heri::most(h.ripple[f])); num("wMin", w.first); num("wMax", w.second); bit("level", h.levelDone(f)); num("sink", h.sinkB[f]); o << "}"; }
    const auto q = h.fit(); o << "],\"graft\":{\"slot0\":" << r3(h.slot(0)) << ",\"slot1\":" << r3(h.slot(1)); num("w0", h.wedge[0]); num("w1", h.wedge[1]); num("saw0", h.sawn[0]); num("saw1", h.sawn[1]); o << ",\"kerf\":[" << r3(h.kerf[0][0]) << "," << r3(h.kerf[0][1]) << "," << r3(h.kerf[1][0]) << "," << r3(h.kerf[1][1]) << "]"; num("high", h.floorHigh()); int flat = 0; for (double v : h.floor_) flat += v <= .1; num("flat", double(flat) / Heri::CELLS);
    num("drop", q.drop); num("gapTop", q.gapTop); num("gapBack", q.gapBack); bit("in", h.in); bit("glued", h.graftH >= 0); num("h", h.graftH); num("proud", h.proud); bit("done", h.graftDone()); num("seat", h.graftGap()); num("hole", h.graftHole()); num("chip", h.chipOff); num("seam", h.seam); num("wedges", h.wedges); num("travel", .1 / Heri::TAU); bit("short", q.drop > 11 || q.drop < -6); num("sunk", h.sunk);
    o << ",\"floor\":["; for (int i = 0; i < Heri::CELLS; ++i) o << (i ? "," : "") << r3(h.floor_[i]); o << "]}";
    const bool on = h.bent == 1 && h.band; double sc = h.scorch, st = h.stretch, e = h.bent == 2 ? h.worstErr() : 0; if (on) { const auto& s = *h.band; sc = s.scorch(); for (auto& c : s.st) st = std::max(st, c.damage); for (int i = 4; i < Heri::H - 4; ++i) { double m = 0; for (int j = i - 4; j <= i + 4; ++j) m += (s.st[j].k - s.want[j]) / 9; e = std::max(e, std::fabs(m)); } }
    o << ",\"band\":{\"bent\":" << h.bent; num("packs", h.packs); bit("strap", h.strap); bit("damp", h.damp); num("ironC", h.ironC); num("stretch", st); num("scorch", sc); num("err", e); num("off", on ? h.band->gap() * 1e3 : 0); num("fit", on ? h.band->fitForce() / 5 : 0); num("full", Heri::FULL); o << "}}"; return emit(o); }
API int heri_result() { std::ostringstream o; const auto& h = *T; if (!h.bound()) { o << "null"; return emit(o); }
    double w = 0, loss = 0; for (int f = 0; f < 2; ++f) { const auto q = h.widths(f); w = std::max(w, q.second - q.first); } loss = Heri::most(h.lossTop[0]); o << "{\"bound\":true,\"saddle\":" << r3(h.atSaddle()) << ",\"gap\":" << r3(std::max(h.worstGap(0), h.worstGap(1))) << ",\"width\":" << r3(w) << ",\"split\":" << r3(std::max(h.worstSplit(0), h.worstSplit(1))) << ",\"loss\":" << r3(loss) << ",\"packs\":" << h.packs << ",\"min\":" << std::round(h.shopMin) << ",\"hours\":" << std::round(h.hours);
    for (int f = 0; f < 2; ++f) { o << (f ? ",\"holdBack\":[" : ",\"holdTop\":["); for (int i = 0; i < Heri::H; i += 4) o << (i ? "," : "") << r3(Heri::rimHold(h.d[f][i])); o << "]"; }   // every fourth station from the neck to the tail
    o << ",\"flaw\":["; for (int i = 0; i < Heri::H; i += 4) { double v = 0; for (int j = std::max(0, i - 2); j <= std::min(Heri::H - 1, i + 1); ++j) v = std::max(v, h.flaw(j)); o << (i ? "," : "") << r3(v); } o << "]}"; return emit(o); }
API int heri_advice(int tool) { const auto v = T->mentor(tool); std::ostringstream o; o << "["; for (size_t i = 0; i < v.size(); ++i) o << (i ? "," : "") << "{\"s\":" << v[i].severity << ",\"what\":" << q(v[i].what) << ",\"why\":" << q(v[i].why) << ",\"fix\":" << q(v[i].fix) << ",\"at\":" << v[i].event << "}"; o << "]"; return emit(o); }
API int heri_grade() { return stamp(T->grade()); }
