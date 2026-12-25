// The page's way into sim/include/kobo/st_koma.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_koma.data.js.
// Lengths go in and come out in millimetres, but for koma_carry, which speaks to the other benches in metres.
#include "kobo/st_koma.h"
static std::unique_ptr<Koma> T; static constexpr double mm = 1e-3;
API void koma_new(int seed) { T = std::make_unique<Koma>(unsigned(seed)); }
API int koma_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void koma_unpack() { if (inb.empty()) return; T = std::make_unique<Koma>(); IO o{false, inb}; T->io(o); }

API void koma_slot(int e, double d) { T->moveSlot(e, d * mm); }
API void koma_prick(int i, double x, double y) { T->prick(i, x * mm, y * mm); }
API int koma_drill(int kind, int i, double press, double steer, double dt) { return T->drill(kind, i, press, steer, dt); }
API void koma_lift() { T->lift(); }
API void koma_flag(int on) { T->noFlag = !on; }
API void koma_score(int line, double a, double b) { T->score(line, a * mm, b * mm); }
API int koma_pare(int side, double a, double b, double press) { return T->pare(side, a * mm, b * mm, press); }
API void koma_plugpin(int i) { T->plugPin(i); }
API void koma_blank() { T->newBlank(); }
API int koma_carve(int side, double from, double a, double b, double press, int n) { return T->carve(side, from * mm, a * mm, b * mm, press, n); }
API double koma_risk(int side, double x, int out, double press) { return T->risk(side, x * mm, out, press); }
API void koma_gluepits() { T->gluePits(); }
API void koma_block(double d) { T->pushBlock(d * mm); }
API void koma_clamp(int on) { T->clampBlock(on); }
API void koma_ream(int i, double turns, double press) { T->ream(i, turns, press); }
API void koma_brush() { T->brush(); }
API void koma_saw(int i, int n, double press) { T->saw(i, n, press); }
API int koma_pin(int i) { return T->pressPin(i); }
API void koma_liftpin(int i) { T->liftPin(i); }
API void koma_plughole(int i) { T->plugHole(i); }
API void koma_patch() { T->patchPlate(); }
API void koma_likepin(int i) { T->likePin(i); }
API void koma_rub(int what, int n, double press, double lean) { T->rub(what, n, press, lean); }
API int koma_try(int nut) { return T->tryBone(nut); }
API int koma_hammer() { return T->hammer(); }
API void koma_pull(int nut) { T->pullBone(nut); }
API void koma_newbone(int nut) { T->newBone(nut); }
API void koma_mend() { T->mendSplit(); }
API void koma_mark(int i, double d) { T->moveMark(i, d * mm); }
API void koma_notch(int i, int n, double press) { T->fileNotch(i, n, press); }
API void koma_turn(int i, double degrees) { T->turnTuner(i, degrees); }
API void koma_wax() { T->wax(); }
API int koma_drive(int i, double turns) { return T->drive(i, turns); }
API void koma_bore(int i) { T->boreOut(i); }
API void koma_liketuner(int i) { T->likeTuner(i); }

template <class F> static std::ostringstream& row(std::ostringstream& o, const char* n, int k, F f) { o << ",\"" << n << "\":["; for (int i = 0; i < k; ++i) { o << (i ? "," : ""); o << f(i); } o << "]"; return o; }
// What never changes: goals and sizes
API int koma_goals() { std::ostringstream o; const int S = Koma::ST; o << "{\"high\":" << Koma::HIGH / mm << ",\"strip\":" << Koma::SLOTW / mm; row(o, "slot", 2, [](int e) { return Koma::slotGoal(e) / mm; }); row(o, "pinX", S, [](int i) { return Koma::pinX(i) / mm; }); row(o, "rowX", Koma::NH, [](int k) { return Koma::rowX(k) / mm; }); row(o, "cellX", Koma::NF, [](int c) { return Koma::cellX(c) / mm; });
    row(o, "wingX", Koma::NW, [](int c) { return Koma::wingX(c) / mm; }); row(o, "wing", Koma::NW, [](int c) { return Koma::goal(Koma::wingX(c)) / mm; }); row(o, "backX", Koma::NB, [](int j) { return Koma::backX(j) / mm; }); row(o, "back", Koma::NB, [](int j) { return Koma::backLine(Koma::backX(j)) / mm; }); row(o, "gauge", S, [](int i) { return Koma::gauge(i) / mm; }); row(o, "cut", S, [](int i) { return Koma::cutGoal(i) / mm; });
    o << ",\"pinD\":" << Koma::PIN / mm << ",\"thru\":" << Koma::THRU / mm << ",\"flag\":" << Koma::FLAG / mm << ",\"screw\":" << Koma::SCREW / mm << ",\"collar\":" << Koma::COLLAR / mm << ",\"taper\":" << Koma::TAPER << ",\"nutL\":" << Koma::NUTL / mm << ",\"nutW\":" << Koma::NUTW / mm << ",\"stuck\":" << Koma::STUCK / mm << ",\"notch\":" << Koma::NOTCH() / mm << "}"; return emit(o); }
API int koma_state() { auto& t = *T; std::ostringstream o; const int S = Koma::ST, F = Koma::NF; o << "{\"min\":" << t.shopMin << ",\"days\":" << t.waitH / 24 << ",\"touched\":" << t.touched << ",\"blanks\":" << t.blanks << ",\"pack\":" << t.pack << ",\"lean\":" << t.lean << ",\"flag\":" << yes(!t.noFlag);
    row(o, "slotAt", 2, [&](int e) { return t.slotAt[e] / mm; }); row(o, "pricked", S, [&](int i) { return yes(t.pricked[i]); }); row(o, "px", S, [&](int i) { return t.px[i] / mm; }); row(o, "py", S, [&](int i) { return t.py[i] / mm; }); row(o, "off", S, [&](int i) { return t.pinOff(i) / mm; }); row(o, "pz", S, [&](int i) { return t.pz[i] / mm; }); row(o, "pinLean", S, [&](int i) { return t.pinLean(i); }); row(o, "holeDone", S, [&](int i) { return yes(t.drilled(0, i)); });
    row(o, "row", Koma::NH, [&](int k) { return t.row[k] / mm; }); row(o, "deep", F, [&](int c) { return t.deep[c] / mm; }); row(o, "wf", F, [&](int c) { return t.wallF[c] / mm; }); row(o, "wb", F, [&](int c) { return t.wallB[c] / mm; }); row(o, "kf", F, [&](int c) { return int(t.knifeF[c]); }); row(o, "kb", F, [&](int c) { return int(t.knifeB[c]); }); row(o, "open", F, [&](int c) { return int(t.open[c]); }); row(o, "width", F, [&](int c) { return t.width(c) / mm; });
    { bool line = true, prick = true; int kn = 0; for (int e = 0; e < 2; ++e) line &= std::fabs(t.slotAt[e] - Koma::slotGoal(e)) <= .25 * mm; for (int i = 0; i < S; ++i) prick &= t.pricked[i]; for (int c = 0; c < F; ++c) kn += t.knifeF[c] + t.knifeB[c]; o << ",\"lined\":" << yes(line) << ",\"allPricked\":" << yes(prick) << ",\"knifed\":" << kn / (2. * F); }
    o << ",\"opened\":" << yes(t.opened()) << ",\"rowDone\":" << t.rowDone() << ",\"holes\":" << t.holesDone() << ",\"deepLo\":" << t.lo(t.deep) / mm << ",\"deepHi\":" << t.hi(t.deep) / mm << ",\"wLo\":" << t.wMin() / mm << ",\"wHi\":" << t.wMax() / mm << ",\"left\":" << (Koma::HIGH - Koma::DOME - t.hi(t.deep)) / mm << ",\"stops\":" << t.strip() << ",\"made\":" << yes(t.bridgeMade());
    row(o, "h", 2 * Koma::NW, [&](int k) { return t.h[k / Koma::NW][k % Koma::NW] / mm; }); row(o, "torn", 2 * Koma::NW, [&](int k) { return t.torn[k / Koma::NW][k % Koma::NW] / mm; }); row(o, "back", Koma::NB, [&](int j) { return t.back[j] / mm; }); row(o, "tip", 2, [&](int e) { return t.tip(e) / mm; }); row(o, "proud", 2, [&](int e) { return t.proud(e) / mm; }); row(o, "lowest", 2, [&](int e) { return t.low(e) / mm; }); row(o, "pits", 2, [&](int e) { return t.pits(e) / mm; }); row(o, "carved", 2, [&](int e) { return yes(t.carved(e)); });
    o << ",\"backHi\":" << t.backHi() / mm << ",\"backLo\":" << t.backLo() / mm << ",\"runout\":" << t.runout << ",\"gap\":" << t.gap / mm << ",\"clamped\":" << yes(t.clamped) << ",\"fill\":" << std::min(1., t.fill + t.heap) << ",\"allThrough\":" << yes(t.allThrough());
    row(o, "thru", S, [&](int i) { return t.thru[i] / mm; }); row(o, "through", S, [&](int i) { return yes(t.drilled(2, i)); }); row(o, "chip", S, [&](int i) { return t.chip[i] / mm; }); row(o, "D", S, [&](int i) { return t.D[i] / mm; }); row(o, "cut", S, [&](int i) { return t.cut[i] / mm; }); row(o, "stands", S, [&](int i) { return t.stands(i, false) / mm; }); row(o, "strung", S, [&](int i) { return t.stands(i, true) / mm; }); row(o, "home", S, [&](int i) { return t.home[i]; });
    row(o, "t", 2, [&](int e) { return t.t[e] / mm; }); row(o, "slotW", 2, [&](int e) { return t.slotWidth(e) / mm; }); row(o, "play", 2, [&](int e) { return t.play(e) / mm; }); row(o, "push", 2, [&](int e) { return Koma::push(t.play(e)); }); row(o, "stand", 2, [&](int e) { return t.stand[e] / mm; }); row(o, "tn", 2, [&](int e) { return t.tn[e] / mm; }); row(o, "nutPlay", 2, [&](int e) { return t.nutPlay(e) / mm; }); row(o, "nutPush", 2, [&](int e) { return Koma::push(t.nutPlay(e)); }); row(o, "in", 2, [&](int e) { return t.in[e]; }); row(o, "nin", 2, [&](int e) { return t.nin[e]; });
    o << ",\"crown\":" << t.crown << ",\"leans\":" << Koma::leans(std::max(t.play(0), t.play(1))) << ",\"seated\":" << yes(t.seated) << ",\"nutIn\":" << yes(t.nutIn) << ",\"split\":" << yes(t.split) << ",\"fits\":" << yes(t.boneFits()) << ",\"nutFits\":" << yes(t.nutFits()) << ",\"spread\":" << t.gapSpread() / mm;
    row(o, "mark", S, [&](int i) { return t.mark[i] / mm; }); row(o, "gaps", S - 1, [&](int j) { return Koma::between(t.mark, j) / mm; }); row(o, "notch", S, [&](int i) { return t.notch[i] / mm; });
    row(o, "ang", S, [&](int i) { return t.ang[i]; }); row(o, "pilot", S, [&](int i) { return t.pilot[i] / mm; }); row(o, "turned", S, [&](int i) { return t.turned[i] / mm; }); row(o, "torque", S, [&](int i) { return t.torque(i, t.turned[i]); }); row(o, "load", S, [&](int i) { return std::min(1., t.torque(i, t.turned[i]) / Koma::SNAP); }); row(o, "snapped", S, [&](int i) { return yes(t.snapped[i]); }); row(o, "held", S, [&](int i) { return yes(t.held(i)); });
    o << ",\"waxed\":" << yes(t.waxed) << "}"; return emit(o); }
// For the last bench, in metres. A part that is not made here is left out, so the neutral value stands. null: nothing is made
API int koma_carry() { const auto q = T->carry(); std::ostringstream o; o.precision(10); if (!q.bridge && !q.wings && !q.holes && !q.bone && !q.nut && !q.tuners) { o << "null"; return emit(o); } o << "{\"made\":true"; const int S = Koma::ST;
    if (q.bridge) { o << ",\"blank\":" << q.blank << ",\"slant\":" << q.slant; row(o, "slotW", 2, [&](int e) { return q.slotW[e]; }); } if (q.wings) o << ",\"wingMean\":" << q.wing << ",\"spring\":" << Koma::spring(q.wing); if (q.holes) { o << ",\"holes\":" << yes(q.through); row(o, "pinUp", S, [&](int i) { return q.pinUp[i]; }); row(o, "chip", S, [&](int i) { return q.chip[i]; }); }
    if (q.bone) { row(o, "boneT", 2, [&](int e) { return q.boneT[e]; }); row(o, "stand", 2, [&](int e) { return q.up[e]; }); row(o, "crown", S, [&](int i) { return q.crown[i]; }); } if (q.nut) { row(o, "notch", S, [&](int i) { return q.notch[i]; }); row(o, "mark", S, [&](int i) { return q.mark[i]; }); } if (q.tuners) row(o, "held", S, [&](int i) { return yes(q.held[i]); }); o << "}"; return emit(o); }
API int koma_advice(int tool) { return advise(T->mentor(tool)); }
API int koma_grade(int visit) { return stamp(T->grade(visit)); }
API int koma_cap(int visit) { return T->cap(visit); }
API int koma_who(int visit) { std::ostringstream o; o << T->shopDid(visit); return emit(o); }
