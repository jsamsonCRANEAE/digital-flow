// g++ -std=c++17 -O2 -Isim/include sim/tests/test_setup.cpp -o /tmp/test_setup && /tmp/test_setup
#include "kobo/Setup.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static bool says(const Setup& s, const Neck& k, const char* w) { for (auto& a : s.mentor(k)) if ((a.what + a.why).find(w) != std::string::npos) return true; return false; }
static void session(Setup& s, int passes = 8) { s.newSession(); s.load(); for (double y = -.005; y > -.52; y -= .032) { s.rub(-.24, y, .24, y, 1.1, passes); if (s.charge < .5) s.load(); } }
static void scrapeAll(Setup& s) { s.uncover(); for (int r = 0; r < 3; ++r) for (double u = -.074; u < .077; u += .008) for (double v = -.014; v < .016; v += .007) s.scrape(u, v); }
static void three(Setup& s) { for (double x : {-.055, 0., .055}) s.clampAt(x); }
static void glueUp(Setup& s) { three(s); s.spread(); three(s); CHECK(s.glue()); }
static Setup seated(unsigned seed, bool mask = true) { Setup s(seed); s.off[0] = s.off[1] = 0; while (s.gap() > 3e-5) s.sand(0); if (mask) s.mask(); return s; }
static Setup finished(unsigned seed, bool mask = true) { Setup s = seated(seed, mask); session(s); s.rest(12); s.again(7); s.rest(21 * 24); for (double y = -.005; y > -.52; y -= .032) s.level(-.24, y, .24, y, 8); s.polish(); return s; }
static void saddleTo(Setup& s, const Neck& k, double bass, double treble) { s.takeBone(k, true); for (int i = 0; i < 400; ++i) { Setup q = s; q.takeBone(k, false); q.tune(k); const auto o = q.lay(k); const double a = o.action[0] - bass, b = o.action[5] - treble; if (a < 3e-5 && b < 3e-5) break; s.sandBone(std::clamp((b - a) / 6e-4, -1., 1.), 3); } s.takeBone(k, false); CHECK(s.tune(k)); }
static void nutToGoal(Setup& s, const Neck& k) { for (int i = 0; i < 6; ++i) while (s.clearOne(k, s.lay(k), i) > Setup::clearGoal(i) + 1e-5) s.fileNut(i, 1); s.tune(k); }

int main() {
    const Neck& k = Setup::lent(); { Neck q = k; q.rod = .25; const auto g = q.grade(); for (auto& c : g.checks) if (!c.second) printf("lent neck: %s\n", c.first.c_str()); CHECK(g.level == 3); } CHECK(std::fabs(k.saddleGap() - .0016) < 1e-9 && std::fabs(k.sideways()) < 1e-9 && k.setback() < 1.2e-3); CHECK(k.worstRock() < 3e-5);
    {   // the bridge: the rule, and sanding on the dome
        Setup s(1); CHECK(std::fabs(s.off[0]) > 5e-4 || std::fabs(s.off[1]) > 5e-4); s.off[0] = s.off[1] = 0; CHECK(std::fabs(s.reads(0) - .6488) < 5e-5 && std::fabs(s.reads(1) - .6464) < 5e-5);
        const double sag = Setup::HALF * Setup::HALF / 2 / Setup::DOME; printf("a flat bridge stands off the dome by %.2f mm at its tips\n", s.gap() * 1e3); CHECK(std::fabs(s.gap() - sag) < 2e-6);
        int c = 0; while (s.gap() > Setup::FEELER && c < 500) { s.sand(0); ++c; } printf("%d strokes until a 0.05 mm blade enters nowhere\n", c); CHECK(c > 30 && c < 90); CHECK(s.feeler() == 0 && std::fabs(s.tip()) < 1e-6);
        double g0 = 1; Setup t(1); for (int i = 0; i < 60; ++i) { t.sand(0); const double g = t.gap(); CHECK(g <= g0 + 1e-9); g0 = g; }
        Setup l(1); for (int i = 0; i < 110; ++i) l.sand(1); printf("leaning on the treble wing: it still fits (%.3f mm) but that wing is %.2f mm thinner\n", l.gap() * 1e3, l.tip() * 1e3); CHECK(l.gap() < 5e-5 && l.tip() > 3e-4);
        Setup m(1); const double was = m.off[0]; m.mask(); m.slide(0, .001); CHECK(m.off[0] == was); m.mask(false); m.slide(0, .001); CHECK(m.off[0] != was);
        // moving the bridge 1 mm moves fret 12 by 2.7 cents, as the procedure says
        Setup a = finished(3); scrapeAll(a); glueUp(a); a.settle(k, 24); a.tune(k); Setup b = a; b.off[0] = b.off[1] = .001; b.tune(k); const double d = k.cents(a.lay(k), 2, 12) - k.cents(b.lay(k), 2, 12); printf("1 mm of bridge is %.2f cents at fret 12\n", d); CHECK(std::fabs(d - 2.7) < .15);
    }
    {   // shellac: thin coats build, a wet film tears, a soft one marks
        Setup s = seated(1); session(s); auto f = s.coat(); printf("one session: %.1f um, thinnest %.1f\n", f.mean * 1e6, f.lo * 1e6); CHECK(f.mean > 3e-6 && f.mean < 9e-6); CHECK(f.flaw == 0 && f.soft < Setup::FULL); CHECK(s.film[0] == 0);
        double under = 0; for (size_t c = 0; c < Setup::top().cells.size(); ++c) { const auto& q = Setup::top().cells[c]; if (Setup::covered(q.x, q.y)) under = std::max(under, s.film[Setup::top().index[c]]); } CHECK(under == 0);
        Setup w = s; for (int i = 0; i < 3; ++i) session(w); f = w.coat(); printf("four sessions in one go: %.0f%% of the top torn\n", 100 * f.flaw); CHECK(f.flaw > .3); CHECK(says(w, k, "pulled"));
        Setup p = s; p.stick(0, -.35); CHECK(p.flaw[Setup::GX * 20 + 28] > 0 || p.coat().flaw > 0); Setup slow = s; for (int i = 0; i < 8; ++i) slow.rub(-.05, -.3, .05, -.3, 6, 1); CHECK(slow.coat().flaw > 0);
        s.rest(12); CHECK(s.sessions == 1); s.again(7); f = s.coat(); printf("eight sessions: %.0f um, %.1f g on the top\n", f.mean * 1e6, f.mass * 1e3); CHECK(s.sessions == 8); CHECK(f.mean > 3e-5 && f.mean < 8e-5 && f.flaw == 0); CHECK(f.mass > .002 && f.mass < .012);
        Setup early = s; early.rest(4 * 24); CHECK(early.nailMarks()); for (double y = -.005; y > -.52; y -= .032) early.level(-.24, y, .24, y, 16); CHECK(early.coat().flaw > .1); early.polish(); CHECK(!early.polished);
        s.rest(21 * 24); CHECK(!s.nailMarks()); Setup through = s; for (int i = 0; i < 400; ++i) through.level(-.1, -.3, .1, -.3, 8); CHECK(through.coat().lo == 0); CHECK(through.coat().thin > .02 && says(through, k, "nearly bare"));
        const double r0 = s.coat().rough; for (double y = -.005; y > -.52; y -= .032) s.level(-.24, y, .24, y, 8); s.polish(); f = s.coat(); CHECK(f.rough < .1 * r0 && s.polished && f.thin == 0); s.load(); s.rub(0, -.3, .1, -.3, .3, 1); CHECK(!s.polished);
        // however finely the browser cuts one stroke up, the film is the same
        Setup a = seated(1), b = seated(1); a.load(); b.load(); a.rub(-.1, -.3, .1, -.3, 1, 4); for (int i = 0; i < 20; ++i) b.rub(-.1 + .01 * i, -.3, -.09 + .01 * i, -.3, .05, 4); printf("one stroke %.3f um, the same in 20 bits %.3f um\n", a.coat().mean * 1e6, b.coat().mean * 1e6); CHECK(std::fabs(a.coat().mean / b.coat().mean - 1) < 1e-9);
    }
    {   // glue: bare wood and a good fit hold, shellac and a rushed cure do not
        Setup s = finished(2); s.uncover(); const double edge = s.bare(); CHECK(std::fabs(edge - .150 * .030 / (.152 * .032)) < .002);       // all but the 1 mm line round a 152 x 32 mm foot
        Setup lazy = s; scrapeAll(s); CHECK(s.bare() == 1); glueUp(s); CHECK(s.safety(714) < .5); s.settle(k, 24); printf("holds %.1f times the strings today, %.1f times for years\n", s.safety(714), s.safety(714, true)); CHECK(s.safety(714, true) > 1.8 && s.safety(714) < 6);
        CHECK(s.tune(k)); CHECK(s.settle(k, 200)); glueUp(lazy); lazy.settle(k, 24); printf("1 mm of shellac left round the edge: %.1f times today, %.1f for years\n", lazy.safety(714), lazy.safety(714, true)); CHECK(lazy.safety(714) < .97 * s.safety(714) && lazy.safety(714) > .8 * s.safety(714)); CHECK(lazy.tune(k)); CHECK(lazy.settle(k, 200)); CHECK(!lazy.lifted && !lazy.grade(k).checks[1].second);
        Setup all = finished(2, false); all.uncover(); CHECK(all.bare() == 0); glueUp(all); all.settle(k, 24); CHECK(!all.tune(k) && all.lifted && says(all, k, "shellac under it")); CHECK(all.pullAll() == 0); all.rejoin(); CHECK(!all.glued && !all.lifted); scrapeAll(all); glueUp(all); all.settle(k, 24); CHECK(all.tune(k));
        Setup rush = finished(2); scrapeAll(rush); glueUp(rush); rush.settle(k, 1); CHECK(!rush.tune(k)); CHECK(says(rush, k, "green"));
        Setup flat(5); flat.off[0] = flat.off[1] = 0; three(flat); flat.spread(); three(flat); flat.glue(); flat.settle(k, 24); printf("never fitted, clamped flat: %.1f times today, %.1f for years\n", flat.safety(714), flat.safety(714, true)); CHECK(flat.stored > 2e5 && flat.safety(714, true) < .85 * s.safety(714, true)); CHECK(flat.grade(k).checks[1].second == false);
        Setup one(5); one.off[0] = one.off[1] = 0; one.clampAt(0); one.spread(); one.clampAt(0); one.glue(); CHECK(one.bond() < .85); Setup late = seated(6); late.spread(); late.wait(9); three(late); late.glue(); CHECK(late.bond() < .35); Setup q = seated(6); three(q); CHECK(q.clamp.size() == 3); q.clampAt(0); CHECK(q.clamp.size() == 2);
    }
    {   // strings: they pull on each other, they settle, they snap
        Setup s = finished(1); scrapeAll(s); CHECK(s.turn(k, 0, 5) == 0 && s.T[0] == 0); glueUp(s); s.settle(k, 24);
        for (int i = 0; i < 6; ++i) { int c = 0; while (s.sharp(i) < 0 && c++ < 2000) CHECK(s.turn(k, i, .05) == 0); } printf("tuned once through, sixth to first: "); for (int i = 0; i < 6; ++i) printf("%.0f ", s.sharp(i)); puts("cents"); CHECK(s.sharp(0) < -60 && s.sharp(0) > -160 && s.sharp(5) > -1); for (int i = 0; i < 4; ++i) CHECK(s.sharp(i) < s.sharp(i + 1));
        CHECK(s.tune(k)); for (int i = 0; i < 6; ++i) { CHECK(std::fabs(s.sharp(i)) < .31); CHECK(std::fabs(s.T[i] / Neck::strings()[i].pull - 1) < .03); } CHECK(std::fabs(s.pullAll() - 714) < 12);
        Setup slept = s; slept.settle(k, 12); printf("first morning: first string %.0f, sixth %.0f cents\n", slept.sharp(5), slept.sharp(0)); CHECK(slept.sharp(5) < -10 && slept.sharp(5) > -120); Setup st = s; for (int i = 0; i < 6; ++i) { st.stretch(k, i); st.stretch(k, i); } st.tune(k); st.settle(k, 12); CHECK(std::fabs(st.sharp(5)) < .5 * std::fabs(slept.sharp(5)));
        for (int d = 0; d < 7; ++d) { s.settle(k, 24); s.tune(k); } s.settle(k, 24); CHECK(std::fabs(s.sharp(5)) < 3); CHECK(s.heldH > 160);
        s.tune(k); Setup z = s; double c = 0; while (true) { c = z.sharp(5); if (z.turn(k, 5, .02)) break; if (c > 1500) break; } printf("the first string snaps %.1f semitones over pitch\n", c / 100); CHECK(z.snapped[5] && c > 350 && c < 650); CHECK(says(z, k, "snapped")); CHECK(!z.tune(k)); z.replaceString(5); CHECK(z.tune(k));
        const double before = s.sharp(3); s.turnRod(k, .5); printf("half a turn of the rod: %.1f cents\n", s.sharp(3) - before); CHECK(s.sharp(3) > before + 1); s.takeBone(k, true); CHECK(s.pullAll() == 0); CHECK(!s.tune(k)); s.takeBone(k, false); CHECK(s.tune(k));
    }
    {   // calibration, in order, on several necks and starts: every number lands
        for (unsigned q = 1; q <= 6; ++q) { Setup s = finished(q); scrapeAll(s); glueUp(s); s.settle(k, 24); CHECK(s.tune(k)); for (int d = 0; d < 7; ++d) { s.settle(k, 24); CHECK(s.tune(k)); }
            const auto o = s.lay(k); if (q == 1) printf("as strung: bow %.2f, over fret 12 %.1f and %.1f, over fret 1 %.2f to %.2f mm\n", o.relief * 1e3, o.action[0] * 1e3, o.action[5] * 1e3, s.clearOne(k, o, 0) * 1e3, s.clearOne(k, o, 5) * 1e3); CHECK(o.action[0] > .0029 && o.action[5] > .0022); for (int i = 0; i < 6; ++i) CHECK(s.clearOne(k, o, i) > Setup::clearGoal(i) + 1.5e-4); CHECK(s.grade(k).level < 3);
            if (q == 1) { Setup two = s; const double a0 = s.lay(k).action[5]; two.takeBone(k, true); two.sandBone(0, 25); two.takeBone(k, false); two.tune(k); const double cut = s.bone[1] - two.bone[1], fell = a0 - two.lay(k).action[5]; printf("%.2f mm off the saddle lowers fret 12 by %.2f mm\n", cut * 1e3, fell * 1e3); CHECK(std::fabs(fell / cut - .5) < .03); Setup nu = s; for (int i = 0; i < 6; ++i) nu.fileNut(i, 20); nu.tune(k); CHECK(std::fabs((a0 - nu.lay(k).action[5]) / (20 * Setup::FILE_NUT) - .5) < .03); Setup deep = s; deep.fileNut(0, 90); CHECK(says(deep, k, "too deep")); CHECK(k.room(deep.lay(k), 0, 0) < 0); deep.fillNut(0); CHECK(deep.nut[0] > s.nut[0] - 7e-4); }
            saddleTo(s, k, .00262, .00188); nutToGoal(s, k); saddleTo(s, k, .0024, .0017); nutToGoal(s, k); for (int r = 0; r < 3; ++r) { for (int i = 0; i < 6; ++i) s.fileCrown(i, k.cents(s.lay(k), i, 12) / 2.7 * 1e-3); s.tune(k); }
            const auto g = s.grade(k); if (g.level < 3 || q == 1) { const auto c = s.read(k); printf("start %u: bow %.2f, action %.2f %.2f, nut off %.3f, tune %.2f, fret 12 %.2f cents, room %.2f mm, bone %.1f %.1f, %s\n", q, c.relief * 1e3, c.action[0] * 1e3, c.action[1] * 1e3, c.nutOff * 1e3, c.tune, c.worst12, c.buzz * 1e3, s.bone[0] * 1e3, s.bone[1] * 1e3, g.title); for (auto& c : g.checks) if (!c.second) printf("   no: %s\n", c.first.c_str()); } CHECK(g.level == 3); CHECK(s.mentor(k).empty()); if (q == 1) printf("%.1f hours of work and %.0f days of waiting\n", s.shopMin / 60, s.waitH / 24); }
        Setup f = finished(1); CHECK(f.grade(k).level <= 1); Setup lost(1); CHECK(lost.grade(k).level == 0);
    }
    {   // what you made yourself. Nothing given, or nonsense given: every reading stays what it was, to the last bit
        auto same = [&](const Setup& a, const Setup& b) { const auto p = a.lay(k), q = b.lay(k); bool ok = a.pullAll() == b.pullAll() && a.safety(700) == b.safety(700); for (int i = 0; i < 6; ++i) ok &= p.action[i] == q.action[i] && p.nut[i] == q.nut[i] && p.comp[i] == q.comp[i] && a.T[i] == b.T[i] && a.loose[i] == b.loose[i]; return ok; };
        Setup base = finished(2); scrapeAll(base); glueUp(base); base.settle(k, 24); base.tune(k); base.settle(k, 100); base.tune(k); double none[Setup::OWN], junk[Setup::OWN]; for (double& v : none) v = NAN; for (int i = 0; i < Setup::OWN; ++i) junk[i] = i % 3 ? -1 : 1e9;
        { Setup s = base; s.given(none); CHECK(same(s, base)); s.given(junk); CHECK(same(s, base)); }
        double g[Setup::OWN] = {}; g[Setup::BLANK] = .0094; g[Setup::STAND] = .0062; g[Setup::STAND + 1] = .0058; for (int i = 0; i < 6; ++i) g[Setup::NOTCH + i] = .0009; Setup s = base; s.given(g);
        CHECK(s.own[Setup::BLANK] == 0);                                    // glued: that bridge stays the one that was glued
        CHECK(s.bone[0] == .0062 && s.bone[1] == .0058 && s.nut[3] == .0009); s.tune(k); CHECK(s.lay(k).action[0] > base.lay(k).action[0] + 2e-4);   // a taller saddle and higher slots lift the strings
        const double a0 = s.lay(k).action[0]; s.fileNut(0, 10); const double cut = s.nut[0]; s.given(g); CHECK(s.nut[0] == cut);                    // told the same again, it keeps your filing
        s.takeBone(k, true); s.sandBone(0, 10); const double low = s.bone[0]; s.takeBone(k, false); s.given(g); CHECK(s.bone[0] == low); s.newBone(); CHECK(s.bone[0] == .0062); s.given(none); CHECK(s.bone[0] == .0056 && s.nut[3] == base.born[3]); (void)a0;
        // before the glue the height of the bridge counts: 9.4 mm less what the dome takes is the drawing's 9.0
        Setup f = seated(4, false); f.given(g); printf("a 9.4 mm blank, fitted, ends %.2f mm off the drawing\n", f.thicker() * 1e3); CHECK(std::fabs(f.thicker()) < 1e-4); g[Setup::BLANK] = .0100; Setup h = seated(4, false); h.given(g); CHECK(std::fabs(h.lay(k).saddle[2] - f.lay(k).saddle[2] - 6e-4) < 1e-9);   // 0.6 mm more bridge lifts the saddle by 0.6 mm
        // pins that sit high make a string settle for longer, a tuner that turns by itself never stops
        double q[Setup::OWN] = {}; q[Setup::PINUP] = .002; q[Setup::LOOSE + 5] = 1; Setup r = finished(2); scrapeAll(r); r.given(q); glueUp(r); r.settle(k, 24); r.tune(k); Setup c = finished(2); scrapeAll(c); glueUp(c); c.settle(k, 24); c.tune(k); r.settle(k, 24); c.settle(k, 24); printf("a day later: string 6 at %.1f cents with a high pin, %.1f without\n", r.sharp(0), c.sharp(0)); CHECK(r.sharp(0) < c.sharp(0) - .5); r.settle(k, 2000); CHECK(r.loose[5] > .29 * Setup::SLACK && r.loose[2] < 1e-9);
        // loose neck bolts: the strings pull the neck up, and the action with it
        double b[Setup::OWN] = {}; b[Setup::TIPS] = .0016; Setup e = base; e.given(b); CHECK(e.lay(k).action[0] > base.lay(k).action[0] + 5e-4);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad;
}
