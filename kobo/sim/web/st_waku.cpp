// The page's way into sim/include/kobo/st_waku.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_waku.data.js.
// The core thinks in millimetres. Long rows of places go out in metres, because that is what the page draws in. Numbers for the paper stay in millimetres.
#include "kobo/st_waku.h"
static std::unique_ptr<Waku> T;
API void waku_new(int seed) { T = std::make_unique<Waku>(unsigned(seed)); }
API int waku_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void waku_unpack() { if (inb.empty()) return; T = std::make_unique<Waku>(); IO o{false, inb}; T->io(o); T->mend(); }
// the blocks
API int waku_screw(double turns) { return T->screw(turns); }
API void waku_ease() { T->ease(); }
API void waku_newside() { T->newSide(); }
API void waku_rub(int b, double m) { T->rub(b, m * 1e3); }
API int waku_saw(int line, double m) { return T->sawAlong(line, m * 1e3); }
API int waku_knock() { return T->knock(); }
API double waku_shave(double press) { return T->shave(press); }
API int waku_shimslot() { return T->shimSlot(); }
API void waku_place(int b, double m) { T->place(b, m * 1e3); }
API void waku_nudge(int b, double m) { T->nudge(b, m * 1e3); }
API void waku_brush(int b) { T->brush(b); }
API double waku_tighten(int b, int k, double d) { return T->tighten(b, k, d); }
API void waku_loosen(int b) { T->loosen(b); }
API void waku_tap(int d) { T->tap(d); }
API int waku_takeout(int b) { return T->takeOut(b); }
API int waku_sleep() { return T->sleep(); }
// the edges
API int waku_plane(int f, int from, int to, int bite, int start) { return T->plane(f, from, to, Waku::BITE[std::clamp(bite, 0, 2)], start); }
API int waku_uphill(int f, int i, int dir) { return T->uphill(f, i, dir); }
API int waku_gluenicks() { return T->glueNicks(); }
// the cloth
API void waku_dip(int k) { T->dip(k); }
API void waku_soak(int k, double sec) { T->soak(k, sec); }
API void waku_stick(int k, double m) { T->stick(k, m * 1e3); }
API void waku_rest(double sec) { T->rest(sec); }
API void waku_thumb(int k, double a, double b) { T->thumb(k, a, b); }
API void waku_peel(int k) { T->peel(k); }
API int waku_same(int q) { return T->same(q); }
API int waku_drytape() { return T->dryTape(); }
// the linings
API int waku_pull(double press) { return T->pull(press); }
API int waku_nextslot() { return T->nextSlot(); }
API int waku_sawrest() { return T->sawRest(); }
API void waku_newstrips() { T->newStrips(); }
API void waku_wet(int k) { T->wet(k); }
API int waku_offer(int k) { return T->offer(k); }
API void waku_card(double mm) { T->card = rim::lim(mm, -1, 2.5); }
API int waku_spread(int k) { return T->spread(k); }
API int waku_peg(int k, double m) { return T->peg(k, m * 1e3); }
API int waku_sweep(int k, double a, double b) { return T->sweep(k, a * 1e3, b * 1e3); }
API int waku_nearpeg(int k, double m) { return T->nearPeg(k, m * 1e3); }
API int waku_lift(int k, int i) { return T->lift(k, i); }
API int waku_unpeg(int k, int i) { return T->unpeg(k, i); }
API void waku_wait(int k, double min) { T->wait(k, min); }
API int waku_leave(int k) { return T->leave(k); }
API int waku_others(int k) { return T->others(k); }
API int waku_ripout(int k) { return T->ripOut(k); }
API int waku_fill(int k) { return T->fill(k); }
API int waku_cap(int k) { return T->cap(k); }
// the pockets
API int waku_sawpocket(int k, int line, double m) { return T->sawPocketAlong(k, line, m * 1e3); }
API int waku_pare(int k, double press, double reach) { const auto c = T->pare(k, press, reach * 1e3); return c.c <= 0 ? 0 : 1 + (c.torn ? 2 : 0) + (c.jumped ? 4 : 0); }
API int waku_try(int f) { return T->tryPlate(f); }
API int waku_shimpocket(int k) { return T->shimPocket(k); }
API int waku_glueblock(int k) { return T->glueBlock(k); }
API int waku_restpockets(int f) { return T->restPockets(f); }

static double r3(double v) { return std::round(v * 1e3) / 1e3; }
static void two(std::ostringstream& o, const char* k, double a, double b) { o << ",\"" << k << "\":[" << r3(a) << "," << r3(b) << "]"; }
API int waku_state() {
    std::ostringstream o; const Waku& t = *T; o << "{\"min\":" << r3(t.shopMin) << ",\"stand\":" << r3(t.stand) << ",\"springs\":" << r3(t.springs()) << ",\"split\":" << yes(t.split) << ",\"bruise\":" << t.bruise << ",\"mw\":" << r3(t.mw) << ",\"waste\":" << t.waste << ",\"gauge\":" << t.gauge() << ",\"square\":" << r3(t.square) << ",\"blocks\":" << yes(t.blocks()) << ",\"block\":[";
    for (int b = 0; b < 2; ++b) { o << (b ? "," : "") << "{\"phase\":" << t.phase[b] << ",\"rubs\":" << std::floor(t.rubs[b]) << ",\"crown\":" << r3(t.crown[b]) << ",\"gap\":" << r3(t.gap(b)) << ",\"pencil\":" << r3(t.pencil(b)) << ",\"rocks\":" << yes(t.rocks(b)) << ",\"sawn\":" << r3(t.sawn[b]) << ",\"off\":" << r3(t.off[b]) << ",\"newton\":" << std::round(t.newton(b)) << ",\"share\":" << r3(t.press(b) / rim::FULL) << ",\"clock\":" << r3(t.clock[b]) << ",\"held\":" << r3(t.promise(b)) << ",\"nip\":["; for (int k = 0; k < 4; ++k) o << (k ? "," : "") << r3(t.nip[b][k]); o << "]}"; }
    o << "]"; two(o, "low", t.low(0), t.low(1)); two(o, "top", t.top(0), t.top(1)); two(o, "nick", t.deepest(0), t.deepest(1)); o << ",\"trimmed\":[" << yes(t.trimmed(0)) << "," << yes(t.trimmed(1)) << "],\"planed\":[" << yes(t.planed(0)) << "," << yes(t.planed(1)) << "],\"passes\":" << std::floor(t.passes + .01) << ",\"sides\":[["; for (int f = 0; f < 2; ++f) o << (f ? "],[" : "") << r3(t.low(f, 0)) << "," << r3(t.top(f, 0)) << "," << r3(t.low(f, 1)) << "," << r3(t.top(f, 1)); o << "]]";
    o << ",\"tape\":["; for (int k = 0; k < 2 * Waku::TAPES; ++k) { const auto& q = t.tape[k]; o << (k ? "," : "") << "{\"at\":" << r3(q.at) / 1e3 << ",\"mark\":" << Waku::marks()[k % Waku::TAPES] / 1e3 << ",\"soak\":" << r3(q.soak) << ",\"air\":[" << r3(q.air[0]) << "," << r3(q.air[1]) << "],\"clock\":" << r3(q.clock) << ",\"phase\":" << q.phase << ",\"tight\":" << yes(q.air[0] < .15 && q.air[1] < .15) << ",\"gel\":" << yes(t.gelled(k)) << ",\"holds\":" << yes(q.holds()) << "}"; } o << "],\"onSide\":" << t.on(); two(o, "run", t.run(0), t.run(1));
    o << ",\"own\":" << t.own.size() << ",\"web\":" << r3(t.web) << ",\"last\":" << (t.own.empty() ? 6 : r3(t.own.back())) << ",\"mean\":" << r3(t.mean()) << ",\"least\":" << r3(t.least()) << ",\"skin\":" << r3(t.lining()) << ",\"goodSlots\":" << yes(t.good()) << ",\"sawnAll\":" << yes(t.sawnAll) << ",\"crumbs\":" << yes(t.sawnAll && t.crumbs()) << ",\"card\":" << r3(t.card) << ",\"strips\":" << yes(t.strips()) << ",\"strip\":[";
    for (int k = 0; k < 4; ++k) { const auto& s = t.strip[k]; double lo = 0, hi = 0, w = 0; if (!s.peg.empty()) t.span(k, lo, hi); o << (k ? "," : "") << "{\"phase\":" << s.phase << ",\"clock\":" << r3(s.clock) << ",\"set\":" << s.set << ",\"dry\":" << s.dry << ",\"pegs\":" << s.peg.size() << ",\"crept\":" << t.crept(k) << ",\"worst\":" << r3(s.got.worst) << ",\"where\":" << r3(s.got.where) / 1e3 << ",\"mean\":" << r3(s.got.mean) << ",\"lo\":" << r3(lo) << ",\"hi\":" << r3(hi) << ",\"risk\":" << (t.sawnAll ? r3(t.risk(k, &w)) : 0) << ",\"riskAt\":" << r3(w) / 1e3 << ",\"firm\":" << yes(t.firm(k)) << ",\"proud\":" << yes(s.phase && t.proud(k)) << ",\"filled\":" << yes(s.filled) << ",\"capped\":" << yes(s.capped) << ",\"broken\":["; for (size_t j = 0; j < s.broken.size(); ++j) o << (j ? "," : "") << r3(s.broken[j]) / 1e3; o << "]}"; }
    o << "],\"pocket\":["; for (int k = 0; k < Waku::ENDS; ++k) { const auto& q = t.pocket[k]; const auto& e = Waku::ends()[k]; o << (k ? "," : "") << "{\"f\":" << e.f << ",\"i\":" << e.i << ",\"name\":\"" << e.name << "\",\"wide\":" << e.wide / 1e3 << ",\"skew\":" << r3(e.skew) << ",\"stub\":" << r3(q.stub) << ",\"cut\":[" << r3(q.cut[0]) << "," << r3(q.cut[1]) << "],\"dep\":" << r3(q.dep()) << ",\"front\":" << r3(q.floor[0]) << ",\"wall\":" << r3(q.wall) << ",\"torn\":" << r3(q.torn) << ",\"prop\":" << r3(q.prop()) << ",\"air\":" << r3(q.air()) << ",\"hole\":" << r3(q.hole()) << ",\"pushes\":" << q.pushes << ",\"tried\":" << yes(q.tried) << ",\"good\":" << yes(q.good()) << ",\"floor\":["; for (int j = 0; j < 12; ++j) o << (j ? "," : "") << r3(q.floor[j]); o << "]}"; }
    o << "]"; two(o, "props", t.props(0), t.props(1)); o << ",\"worst\":[" << t.worst(0) << "," << t.worst(1) << "],\"hands\":[" << t.byHand(0) << "," << t.byHand(1) << "],\"pocketed\":[" << yes(t.pockets(0)) << "," << yes(t.pockets(1)) << "],\"lined\":[" << yes(t.lined(0)) << "," << yes(t.lined(1)) << "],\"any\":" << yes(t.any()) << "}"; return emit(o);
}
// The 240 stations round the rim, eight numbers each: x, y, along the side, the inward normal, the finished top edge, the finished back edge, all in metres, and the curvature in 1/m
API int waku_rim() { const auto& R = rim::shape(); buf.clear(); for (int i = 0; i < rim::N; ++i) for (double v : {R.x[i] / 1e3, R.y[i] / 1e3, R.s[i] / 1e3, R.nx[i], R.ny[i], -R.fall[i] / 1e3, -R.done[i] / 1e3, R.K[i]}) buf.push_back(float(v)); return rim::N; }
// Along both edges, three numbers each: wood above the line, splinter below it, lining above the side. Metres. First the whole top edge, then the back
API int waku_edges() { buf.clear(); for (int f = 0; f < 2; ++f) for (int i = 0; i < rim::N; ++i) for (double v : {T->high[f][i], T->nick[f][i], T->upAt(f, i)}) buf.push_back(float(v / 1e3)); return 2 * rim::N; }
// One lining, place by place: along the side, gap behind it, how high it stands above the side, in metres, and how well it holds
API int waku_strip(int k) { buf.clear(); for (int i = 0; i < rim::Lay::M; ++i) { const double s = rim::Lay::at(i); for (double v : {s / 1e3, T->strip[k].got.gap[i] / 1e3, T->up(k, s) / 1e3, T->strip[k].got.hold[i]}) buf.push_back(float(v)); } return rim::Lay::M; }
API int waku_pegs(int k) { buf.clear(); int i = 0; for (const auto& p : T->strip[k].peg) { for (double v : {p.s / 1e3, p.t, p.up / 1e3, double(T->crept(k, i))}) buf.push_back(float(v)); ++i; } return (int)T->strip[k].peg.size(); }
API int waku_skins() { buf.clear(); for (int j = 0; j < 107; ++j) buf.push_back(float(T->skin(j) / 1e3)); return 107; }
API int waku_lift_off(int f) { const Vec g = T->offer2(f); buf.clear(); for (double v : g) buf.push_back(float(v / 1e3)); return rim::N; }
// What the other benches may know. docs/stations/waku.md says which bench should read what. A part that has not been made is null, or the number that changes nothing
API int waku_result() {
    std::ostringstream o; const Waku& t = *T; if (!t.any()) { o << "null"; return emit(o); } auto row = [&](const char* k, bool on, auto f) { o << ",\"" << k << "\":"; if (!on) { o << "null"; return; } o << "["; for (int e = 0; e < 2; ++e) { o << (e ? ",[" : "["); for (int i = 0; i < rim::N; ++i) o << (i ? "," : "") << r3(f(e, i)); o << "]"; } o << "]"; };
    const bool e = t.planed(0) && t.planed(1), l = t.strips(); o << "{\"stand\":" << (t.blocks() ? r3(std::max(0., t.stand)) : 0) << ",\"square\":" << (t.phase[0] == 3 ? r3(t.square) : 0) << ",\"mw\":" << (t.phase[0] == 3 && t.waste >= 1 ? r3(t.mw) : 19.1) << ",\"off\":[" << (t.phase[0] == 3 ? r3(t.off[0]) : 0) << "," << (t.phase[1] == 3 ? r3(t.off[1]) : 0) << "],\"bond\":[" << (t.phase[0] == 3 ? r3(t.held[0]) : 1) << "," << (t.phase[1] == 3 ? r3(t.held[1]) : 1) << "],\"run\":" << (t.cloth() ? std::to_string((int)std::lround(t.run())) : "null");
    row("edge", e, [&](int f, int i) { return t.high[f][i] + std::max(0., t.upAt(f, i)); }); row("lining", e && l, [&](int f, int i) { return t.high[f][i] + t.upAt(f, i); }); row("hold", l, [&](int f, int i) { return t.holdAt(f, i); });
    for (int f = 0; f < 2; ++f) { o << ",\"" << (f ? "propBack" : "propTop") << "\":"; if (!t.pockets(f)) { o << "null"; continue; } o << "["; for (int k = Waku::first(f); k < Waku::last(f); ++k) o << (k > Waku::first(f) ? "," : "") << "[" << Waku::ends()[k].i << "," << r3(t.pocket[k].prop()) << "," << r3(t.pocket[k].air()) << "," << r3(t.pocket[k].torn) << "]"; o << "]"; } o << ",\"pocket\":[" << yes(t.pockets(0) && t.props(0) <= .1) << "," << yes(t.pockets(1) && t.props(1) <= .1) << "]}"; return emit(o); }
API int waku_advice(int tool) { return advise(T->mentor(tool)); }
API int waku_grade() { return stamp(T->grade()); }
