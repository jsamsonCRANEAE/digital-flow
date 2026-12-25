// The page's way into sim/include/kobo/st_togi.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_togi.data.js.
// The page gives metres and seconds. In here they become the millimetres and micrometres that the edge is measured in.
#include "kobo/st_togi.h"
static std::unique_ptr<Togi> T;
API void togi_new(int seed) { T = std::make_unique<Togi>(unsigned(seed)); }
API int togi_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void togi_unpack() { if (inb.empty()) return; T = std::make_unique<Togi>(); IO o{false, inb}; T->io(o); T->mend(); }
// the stone
API void togi_side(int k) { T->turnStone(k); }
API void togi_water() { T->splash(); }
API void togi_pencil() { T->pencil(); }
API void togi_plate(double m) { T->plate(m * 1e3); }
// the hammer
API void togi_peck(double x, double y, int s) { T->peck(x * 1e3, y * 1e3, Togi::PECK[std::clamp(s, 0, 2)]); }
API int togi_ring(double y) { return T->ring(y * 1e3); }
API void togi_safe() { T->rubSafe(); }
API void togi_grind() { T->grind(); }
// the bevel and the burr
API void togi_take(int k) { T->sel = k == 1; }
API void togi_start(double y) { T->start(y * 1e3); }
API int togi_draw(double y, double dt, double along, double side, int job) { return T->drawTo(y * 1e3, dt, along * 1e3, side, job); }
API double togi_lean(double along) { return T->lean(along * 1e3); }
API int togi_feel(double x) { return T->feel(x * 1e3); }
API void togi_turn() { T->turnOver(); }
API void togi_force(double n) { T->force = edge::lim(n, 3, 40); }
API void togi_finish() { T->finish(); }
API int togi_pare() { return T->pare(); }
API void togi_jig() { T->jig(); }
// the plane
API void togi_wedge() { T->wedge(); }
API void togi_head(double at, int firm) { T->head(at, firm ? 3 : 1); }
API void togi_tail(int side, int firm) { T->tail(side, firm ? 3 : 1); }
API void togi_cap(int firm) { T->cap(firm ? 3 : 1); }
API void togi_capback() { T->capBack(); }
API void togi_pull() { T->pull(); }
API void togi_work() { T->work(); }
API void togi_rest() { T->rest(); }

static void row(std::ostringstream& o, const char* k, const Togi::Row& a) { o << ",\"" << k << "\":["; for (int i = 0; i < Togi::N; ++i) o << (i ? "," : "") << std::round(a[i] * 1000) / 1000; o << "]"; }
API int togi_state() {
    std::ostringstream o; const Togi& t = *T; o << "{\"min\":" << t.shopMin << ",\"sel\":" << t.sel << ",\"g\":" << t.g << ",\"face\":" << t.face << ",\"force\":" << t.force << ",\"water\":" << t.water << ",\"wet\":" << yes(t.water >= Togi::WET) << ",\"clogged\":" << yes(t.dry > 5) << ",\"v\":" << t.v << ",\"touched\":" << yes(t.shopMin > 0)
      << ",\"dish\":[" << t.dish[0] / 1e3 << "," << t.dish[1] / 1e3 << "],\"mark\":[" << yes(t.mark[0] > 0) << "," << yes(t.mark[1] > 0) << "],\"left\":[" << t.left(0) << "," << t.left(1) << "],\"rubs\":[" << std::floor(t.rubs[0]) << "," << std::floor(t.rubs[1]) << "],\"light\":" << yes(t.dish[t.g] > 20)
      << ",\"pecks\":" << t.pecks << ",\"tone\":" << t.tone << ",\"out\":[" << t.outL << "," << t.outR << "],\"mean\":" << (t.outL + t.outR) / 2 << ",\"gap\":" << t.gap << ",\"capRisk\":[" << yes(t.gap - .15 <= 1e-9) << "," << yes(t.gap - .45 <= 1e-9) << "],\"capSays\":" << t.capSays() << ",\"seated\":" << yes(t.seated) << ",\"taps\":" << t.taps << ",\"pulls\":" << t.pulls << ",\"wide\":" << t.lastWide << ",\"thick\":" << t.lastMean / 1e3 << ",\"fault\":" << t.lastFault << ",\"set\":" << yes(t.set())
      << ",\"pine\":" << t.pine << ",\"pineIron\":" << t.pineIron << ",\"others\":" << yes(t.others) << ",\"canRest\":" << yes(!t.others && t.iron[0].made && t.iron[1].made && t.iron[0].fresh() && t.iron[1].fresh()) << ",\"working\":" << yes(t.working()) << ",\"caught\":" << t.caught() << ",\"probed\":" << t.touched() << ",\"worked\":" << t.worked;
    row(o, "last", t.last); row(o, "slots", t.slots); Togi::Row p; for (int i = 0; i < Togi::N; ++i) p[i] = t.out(i); row(o, "proud", p); Togi::Row nx; const double nw = t.shaving(nx); row(o, "next", nx); o << ",\"nextWide\":" << nw << ",\"crackX\":" << t.crackX / 1e3 << ",\"bed\":" << Togi::BED; o << ",\"irons\":[";
    for (int k = 0; k < 2; ++k) { const Togi::Iron& b = t.iron[k]; Togi::Row lit, dot; double cut = 0; for (int i = 0; i < Togi::N; ++i) { const double w = b.now(i); dot[i] = b.nickNow(i); lit[i] = std::max(edge::lim((w - 1) / 11, 0, 1), edge::lim(b.burr[i] / 60, 0, .7)); cut += b.cut[i] / Togi::N; }
        o << (k ? "," : "") << "{\"W\":" << b.W << ",\"beta\":" << b.beta << ",\"round\":" << b.round << ",\"band\":" << 1 / (1 + 4 * b.round) << ",\"camber\":" << b.camber / 1e3 << ",\"scr\":" << b.scr << ",\"bright\":" << edge::lim((7 - b.scr) / 5.5, 0, 1) << ",\"back\":" << b.back << ",\"heel\":" << yes(b.seat < -.5) << ",\"weld\":" << b.weld() << ",\"strokes\":[" << std::floor(b.strokes[0]) << "," << std::floor(b.strokes[1]) << "],\"side\":" << b.side << ",\"passes\":" << b.passes << ",\"made\":" << b.made << ",\"torn\":" << yes(b.torn) << ",\"cracked\":" << yes(b.cracked) << ",\"fresh\":" << yes(b.fresh()) << ",\"cut\":" << cut / 1e3 << ",\"clear\":" << b.clear() << ",\"landLow\":" << b.low(b.land) << ",\"landTop\":" << b.top(b.land) << ",\"lift\":" << b.top(b.lift) << ",\"burr\":" << b.top(b.burr) << ",\"grey\":" << yes(b.scr > 1.51);
        double w = 0; for (int i = 0; i < Togi::N; ++i) w = std::max(w, b.now(i)); o << ",\"wide\":" << w << ",\"nickTop\":" << b.top(dot); row(o, "lit", lit); row(o, "dot", dot); row(o, "land", b.land); row(o, "felt", b.felt); o << "}"; }
    o << "]}"; return emit(o); }
// iron and chisel: the share of a .05 mm cut that the edge really takes, never under a tenth, so that a dull iron skates and complains but does not freeze an old bench.
// What the other benches may know, once an edge has been finished by hand. docs/stations/togi.md says which bench should read what. Every number is 1 or 0 where it changes nothing
API int togi_result() {
    std::ostringstream o; const Togi& t = *T; if (!t.iron[0].made && !t.iron[1].made) { o << "null"; return emit(o); } Togi::Iron a = t.iron[0]; const Togi::Iron& c = t.iron[1]; const bool split = a.made && a.cracked; if (split) a.w.fill(20);   // cracked steel cuts no better than the blunt edge that is left when the crack has been ground out
    auto share = [](const Togi::Iron& b, double cut) { double s = 0; for (double w : b.w) s += edge::bite(cut, w) / cut; return std::max(.1, std::round(s / Togi::N * 1000) / 1000); }; auto r3 = [](double v) { return std::round(v * 1000) / 1000; };
    o << "{\"iron\":" << (a.made ? share(a, 50) : 1) << ",\"chisel\":" << (c.made ? share(c, 50) : 1) << ",\"ironW\":" << (a.made ? r3(a.wMean()) : 0) << ",\"chiselW\":" << (c.made ? r3(c.wMean()) : 0) << ",\"drag\":" << (a.made ? r3(edge::drag(a.wMean())) : 1) << ",\"bond\":" << (a.made ? r3(edge::bond(a.wMean())) : 1) << ",\"chiselBond\":" << (c.made ? r3(edge::bond(c.wMean())) : 1);
    int at = 0; for (int i = 0; i < Togi::N; ++i) if (a.nick[i] > a.nick[at]) at = i; const bool n = a.made && !split && a.nick[at] > 5; o << ",\"nick\":" << (n ? r3(a.nick[at]) : 0) << ",\"nickAt\":" << (n ? r3(a.x(at)) : 0) << ",\"width\":" << (t.set() && !split ? r3(t.lastWide / 57) : 1) << ",\"out\":" << (t.set() ? r3((t.outL + t.outR) / 2) : 0) << ",\"gap\":" << (t.set() ? r3(t.gap) : 0) << "}"; return emit(o); }
API int togi_advice(int tool) { return advise(T->mentor(tool)); }
API int togi_grade() { return stamp(T->grade()); }
