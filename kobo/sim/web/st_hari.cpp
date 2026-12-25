// The page's way into sim/include/kobo/st_hari.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_hari.data.js.
// Lengths go in and come out in millimetres, angles in degrees.
#include "kobo/st_hari.h"
static std::unique_ptr<Hari> T;
API void hari_new(int seed) { T = std::make_unique<Hari>(unsigned(seed)); }
API int hari_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void hari_unpack() { if (inb.empty()) return; T = std::make_unique<Hari>(); IO o{false, inb}; T->io(o); }
API void hari_edge(double cut, double glue) { T->dull = std::clamp(1 - cut, 0., .95); T->weak = std::clamp(1 - glue, 0., .9); }
API void hari_shop(int tool) { T->shop(tool); }
// what a hand on the slider means: 0 a shaving, mm. 1 weight in the dish, N. 2 a chip in the lap, mm. 3 a chip on the back, mm. 4 one saw stroke in the lap, mm. 5 one on the back, mm. 6 a swing of the mallet, J. 7 a push of the fingers, N
API double hari_mm(int kind, double p) { static const double K[8][2] = {{.05, .15}, {10, 50}, {.1, 1.4}, {.1, .9}, {.2, .6}, {.1, .3}, {0, 6}, {0, Hari::GRIP}}; return K[kind & 7][0] + K[kind & 7][1] * brace::unit(p); }
// 1 the billet
API void hari_blade(double at, double deg) { T->blade(at / 1e3, deg * PI / 180); }
API void hari_swing(double joule) { T->swing(joule); }
API void hari_turn() { T->turnOver(); }
API void hari_billet() { T->newBillet(); }
API void hari_blanks() { T->blanks(); }
API void hari_true() { T->trueFaces(); }
API int hari_rip(double ds, double hand) { return T->rip(ds / 1e3, hand / 1e3); }
API void hari_riprest() { T->ripRest(); }
API int hari_rail(int job, double press) { return T->rails(job, press); }
API void hari_railrest() { T->railsRest(); }
API void hari_another(int strip) { T->another(strip); }
// 2 the feet
API int hari_plane(int job, double x, double press, int uphill) { return T->plane(job, x / 1e3, press, uphill); }
API int hari_rub(int job, double u, double press, double travel, double away) { return T->rub(job, u, press, travel / 1e3, away / 1e3); }
API void hari_look(int job) { T->look(job); }
API int hari_top(int job) { return T->edge(job); }
API void hari_footrest() { T->footRest(); }
API void hari_pair(int job) { T->newPair(job); }
// 3 the lap
API int hari_saw(int leg, int wall, double e, double press, double strokes) { return T->saw(leg & 1, wall & 1, e, press, strokes); }
API double hari_pare(int leg, double press) { return T->pare(leg & 1, press); }
API void hari_wall(int leg, int wall, double press) { T->wall(leg & 1, wall & 1, press); }
API void hari_file(int leg, int wall) { T->file(leg & 1, wall & 1); }
API double hari_push(double newton) { return T->push(newton); }
API void hari_apart() { T->apart(); }
API int hari_lift() { return T->lift(); }
API void hari_shim() { T->shimLeg(); }
API void hari_slip() { T->slip(); }
API void hari_leg() { T->newLeg(); }
API void hari_laprest() { T->lapRest(); }
// 4 and 5 the deck
API void hari_air(double rh, int back) { back ? T->airBack(rh) : T->air(rh); }
API void hari_sheet() { T->sheet(); }
API void hari_lay() { T->lay(); }
API void hari_dry(int back) { T->rehearse(back ? T->stageBack() : T->stage(), back ? T->roundBack() : T->round()); }
API void hari_brush(int piece) { T->brush(piece); }
API int hari_bar(int piece, double x, double lean, int easy) { return T->bar(piece, x / 1e3, lean, easy); }
API void hari_unbar() { T->unbar(); }
API int hari_others(int back) { return T->others(back); }
API void hari_condition(int back) { T->condition(back); }
API int hari_redo(int piece) { return T->redo(piece); }
API void hari_let(double min) { T->let(min); }
API int hari_slice() { return T->slice(); }
API int hari_off(double min) { return T->bars_off(min); }
API void hari_shave(int n) { T->shave(n); }
API int hari_seat() { return T->seat(); }
API void hari_flush() { T->flushX(); }
API void hari_cap(double mm) { T->capOf(mm); }
API void hari_nocap() { T->skipCap(); }
API void hari_strip() { T->layStrip(); }
API int hari_bsaw(int k, int side, double e, double press, double strokes) { return T->sawBack(k, side & 1, e, press, strokes); }
API int hari_chop(int k, double press) { return T->chop(k, press); }
API void hari_backrest() { T->backRest(); }
API void hari_widen(int k) { T->widen(k); }
API void hari_patch(int k) { T->patch(k); }
API void hari_level() { T->looked = true; }

static void list(std::ostringstream& o, const char* k, const V61& v, double by) { o << ",\"" << k << "\":["; for (int i = 0; i < 61; ++i) o << (i ? "," : "") << std::round(v[i] * by * 1e4) / 1e4; o << "]"; }
// everything the page draws, for the pair in hand
API int hari_state(int job) { auto& t = *T; job = std::clamp(job, 0, Hari::JOBS - 1); std::ostringstream o; o.precision(7);
    o << "{\"min\":" << t.shopMin << ",\"wait\":" << t.waitMin << ",\"helped\":" << t.helped << ",\"started\":" << yes(t.started());
    o << ",\"place\":" << t.place * 1e3 << ",\"phi\":" << t.phi * 180 / PI << ",\"crack\":" << t.crack * 1e3 << ",\"opened\":" << t.opened * 1e3 << ",\"gone\":" << t.gone() * 1e3 << ",\"joule\":" << t.lastE << ",\"blows\":" << t.blows << ",\"billets\":" << t.billets << ",\"struck\":" << yes(t.struck) << ",\"split\":" << yes(t.split) << ",\"sawn\":" << yes(t.sawn) << ",\"trued\":" << yes(t.trued) << ",\"drift\":" << t.drift() * 1e3 << ",\"thin\":" << t.thin() * 1e3 << ",\"thick\":" << t.thick() * 1e3 << ",\"flat\":[" << t.flat(0) * 1e3 << "," << t.flat(1) * 1e3 << "],\"slope\":" << t.slope() << ",\"keeps\":" << brace::keepsE(t.slope());
    o << ",\"cuts\":" << t.cuts << ",\"ripX\":" << t.ripX * 1e3 << ",\"ripE\":" << t.ripE * 1e3 << ",\"ripMax\":" << t.ripMax * 1e3 << ",\"ripped\":" << yes(t.ripped()) << ",\"stock\":" << yes(t.stock()) << ",\"strips\":["; for (int s = 0; s < Hari::STRIPS; ++s) o << (s ? "," : "") << "{\"name\":" << q(Hari::def(Hari::strip(s)).name) << ",\"job\":" << Hari::def(Hari::strip(s)).job << ",\"w\":" << t.width(s) * 1e3 << ",\"rail\":" << t.rail(s) * 1e3 << ",\"rough\":" << t.rough(s) * 1e3 << ",\"marks\":" << yes(t.marks(s)) << ",\"done\":" << yes(t.planed(s)) << "}";
    o << "],\"jobs\":["; for (int j = 0; j < Hari::JOBS; ++j) { const auto& f = t.foot[j]; const int p = Hari::longest(j); o << (j ? "," : "") << "{\"L\":" << Hari::jobL(j) * 1e3 << ",\"R\":" << Hari::jobR(j) << ",\"w\":" << Hari::def(p).w * 1e3 << ",\"goal\":" << Hari::def(p).h * 1e3 << ",\"h\":" << t.height(p) * 1e3 << ",\"sag\":" << Hari::sag(Hari::jobL(j), Hari::jobR(j)) * 1e3 << ",\"done\":" << yes(t.footed(j)) << ",\"planed\":" << yes(t.planedJob(j)) << ",\"passes\":" << f.passes << ",\"strokes\":" << f.strokes << ",\"near\":" << (Hari::jobL(j) / 2 - f.near) * 1e3 << ",\"top\":" << (Hari::PROUD - f.top) * 1e3 << ",\"touched\":" << yes(f.top > 0) << ",\"lost\":" << f.lost * 1e3 << ",\"lit\":" << yes(f.lit) << ",\"light\":" << t.shineMax(j) * 1e3 << ",\"chalk\":" << t.chalk(j) << ",\"below\":" << t.below(j) * 1e3 << ",\"radius\":" << t.radiusOf(j) << ",\"bevel\":" << t.bevel(j) * 1e3 << "}"; }
    o << "]"; list(o, "ex", t.ex(job), 1e3); list(o, "gap", t.shine(job), 1e3); V61 glow; { const V61 g = t.shine(job); for (int i = 0; i < 61; ++i) glow[i] = g[i] < .03e-3 ? 0 : std::min(1., .25 + (g[i] * 1e3 - .03) * 2.5); } list(o, "glow", glow, 1); list(o, "bend", t.bend, 1e3); list(o, "clean", t.foot[job].clean, 1); o << ",\"feet\":" << yes(t.feet(false)) << ",\"feetBack\":" << yes(t.feet(true));
    o << ",\"lap\":["; for (int l : {0, 1}) { const auto& s = t.lap[l]; o << (l ? "," : "") << "{\"saw\":[" << s.saw[0] << "," << s.saw[1] << "],\"wall\":[" << s.wall[0] << "," << s.wall[1] << "],\"pared\":[" << s.pared[0] << "," << s.pared[1] << "],\"cut\":" << s.cut << ",\"goal\":" << t.target(l) << ",\"h\":" << t.legH(l) << ",\"slack\":" << t.slack(l) << ",\"squeeze\":" << Hari::squeeze(t.slack(l)) << ",\"done\":" << yes(t.legDone(l)) << "}"; }
    o << "],\"in\":" << t.in << ",\"home\":" << yes(t.home) << ",\"held\":" << yes(t.held) << ",\"loose\":" << t.loose() << ",\"proud\":" << t.proud() << ",\"tries\":" << t.tries << ",\"filed\":" << t.filed << ",\"both\":" << yes(t.cutBoth()) << ",\"crossed\":" << yes(t.crossed()) << ",\"floor\":" << t.openFloor();
    auto ids = [&](const std::vector<int>& v) { o << "["; for (size_t i = 0; i < v.size(); ++i) o << (i ? "," : "") << v[i]; o << "]"; };
    o << ",\"rh\":" << t.rh << ",\"rhBack\":" << t.rhBack << ",\"card\":" << yes(t.card) << ",\"laid\":" << yes(t.laid) << ",\"stage\":" << t.stage() << ",\"stageBack\":" << t.stageBack() << ",\"dry\":[" << t.isDry(t.stage()) << "," << t.isDry(t.stageBack()) << "],\"clock\":" << t.clock << ",\"rest\":" << std::min(t.resting(), 1e4) << ",\"sliced\":" << yes(t.sliced) << ",\"spare\":" << t.spare() << ",\"short\":" << t.shortBy() << ",\"seated\":" << yes(t.seated) << ",\"capT\":" << t.capT << ",\"noCap\":" << yes(t.noCap) << ",\"soft\":" << t.soft() << ",\"flushed\":" << yes(t.flush) << ",\"round\":"; ids(t.round()); o << ",\"roundBack\":"; ids(t.roundBack());
    o << ",\"bars\":["; for (size_t i = 0; i < t.bars.size(); ++i) o << (i ? "," : "") << "[" << t.bars[i].piece << "," << t.bars[i].x * 1e3 << "," << t.bars[i].lean << "]";
    o << "],\"pieces\":["; for (int i = 0; i < Hari::PIECES; ++i) { const auto& g = t.glue[i]; const auto& d = Hari::def(i); o << (i ? "," : "") << "{\"name\":" << q(d.name) << ",\"L\":" << d.L * 1e3 << ",\"w\":" << d.w * 1e3 << ",\"h\":" << t.height(i) * 1e3 << ",\"want\":" << d.bars << ",\"n\":" << t.up(i) << ",\"age\":" << t.tack(i) << ",\"wet\":" << yes(g.wet > 0) << ",\"done\":" << yes(g.done) << ",\"slid\":" << g.slid << ",\"bond\":" << g.bond << ",\"gap\":" << g.gap * 1e3 << ",\"share\":" << g.share << ",\"bead\":\""; for (int k = 0; k < 61; ++k) o << (g.wet > 0 && t.beadAt(i, k) ? '1' : '0'); o << "\"}"; }
    o << "],\"gaps\":["; for (int k = 0; k < 4; ++k) o << (k ? "," : "") << "{\"saw\":[" << t.bsaw[k][0] << "," << t.bsaw[k][1] << "],\"off\":[" << t.boff[k][0] << "," << t.boff[k][1] << "],\"crumb\":" << t.crumb(k) << ",\"chopped\":" << t.chopped[k] << ",\"nick\":" << t.nick[k] << ",\"torn\":" << t.torn[k] << ",\"room\":" << t.room(k) << ",\"open\":" << yes(t.gap(k)) << "}";
    o << "],\"stripLaid\":" << yes(t.stripLaid) << ",\"open\":" << yes(t.gapsOpen()) << ",\"domeTop\":" << t.domeTop() << ",\"domeBack\":" << t.domeBack() << ",\"airEnds\":" << Hari::air300(t.domeBack()) << ",\"topDone\":" << yes(t.topDone()) << ",\"backDone\":" << yes(t.backDone()) << ",\"looked\":" << yes(t.looked) << ",\"worst\":[" << t.worst(Hari::XO, Hari::PLATE) << "," << t.worst(Hari::BACK1, Hari::BACK4) << "]}"; return emit(o); }
API int hari_advice(int tool) { return advise(T->mentor(tool)); }
API int hari_grade() { return stamp(T->grade()); }
// What the other benches may know. Null until the X is glued in. docs/stations/hari.md says who should read which name
API int hari_result() { auto& t = *T; std::ostringstream o; o.precision(6); if (!t.topDone()) { o << "null"; return emit(o); } double nk = 0; for (double v : t.nick) nk = std::max(nk, v); const bool b = t.backDone();
    o << "{\"rh\":" << t.rh << ",\"domeTop\":" << t.domeTop() << ",\"domeBack\":" << t.domeBack() << ",\"crown\":" << Hari::crown(t.domeTop()) << ",\"slope\":" << t.slope() << ",\"stiff\":" << brace::keepsE(t.slope()) << ",\"soft\":" << t.soft() << ",\"cap\":" << (t.glue[Hari::CAP].done ? t.capT : 0) << ",\"capBond\":" << t.capBond() << ",\"nick\":" << nk << ",\"min\":" << t.shopMin << ",\"back\":" << (b ? 1 : 0);
    static const int I[13] = {Hari::XO, Hari::XC, Hari::UPPER, Hari::TONE1, Hari::TONE2, Hari::FING1, Hari::FING2, Hari::HOLE1, Hari::HOLE2, Hari::BACK1, Hari::BACK2, Hari::BACK3, Hari::BACK4}; o << ",\"b\":["; for (int k = 0; k < 13; ++k) { const int i = I[k]; const bool on = t.glue[i].done; o << (k ? "," : "") << "{\"h\":" << (on ? t.height(i) : Hari::def(i).h) * 1e3 << ",\"bond\":" << (on ? t.glue[i].bond : 1) << ",\"dx\":" << (on ? t.glue[i].slid : 0) << "}"; } o << "]}"; return emit(o); }
