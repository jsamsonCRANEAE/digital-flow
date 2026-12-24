// g++ -std=c++17 -O2 -Isim/include sim/tests/test_neck.cpp -o /tmp/test_neck && /tmp/test_neck
#include "kobo/Neck.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static bool says(const Neck& k, const char* s) { for (auto& a : k.mentor()) if ((a.what + a.why).find(s) != std::string::npos) return true; return false; }
static void finishCarve(Neck& k) { k.rough(); for (int p = 0; p < 24; ++p) for (int t = -12; t <= 12; ++t) { const double th = t * .115; for (int s = 0; s < Neck::NS;) { auto over = [&](int q) { return k.support(q, th) - Neck::goalSupport(Neck::station(q), th); }; if (over(s) < 2e-4) { ++s; continue; } int e = s; while (e + 1 < Neck::NS && over(e + 1) >= 2e-4) ++e; k.carve(th, s < 2 ? -.02 : Neck::station(s - 1), e > Neck::NS - 3 ? Neck::SPAN + .02 : Neck::station(e + 1), 1.5e-4); s = e + 1; } } }
static void setHeel(Neck& k) { for (int i = 0; i < 400; ++i) { if (std::fabs(k.sideways()) > 3e-4) { const int s = k.sideways() > 0 ? 1 : 0; k.pare(s); k.pare(s + 2); } else if (k.saddleGap() < .0017) { k.pare(2); k.pare(3); } else if (k.saddleGap() > .0021) { k.pare(0); k.pare(1); } else break; } }
static Neck good(unsigned seed) { Neck k(seed); setHeel(k); k.sawRest(false); finishCarve(k); k.trueBoard(); k.tapRest(); k.ink(); for (int i = 0; i < 60 && k.inkLeft(); ++i) for (int l = 0; l < 3; ++l) k.level(l, 6e-6); k.crownThem(); return k; }

int main() {
    {   // the printed table, and what a misplaced slot does to pitch
        const double want[5] = {36.21, 161.85, 238.75, 322.60, 441.97}; const int f[5] = {1, 5, 8, 12, 20}; for (int i = 0; i < 5; ++i) CHECK(std::fabs(Neck::fretAt(f[i]) * 1e3 - want[i]) < .006);
        auto c = [](int k, double e) { return 1200 * std::log2((SCALE - Neck::fretAt(k)) / (SCALE - Neck::fretAt(k) - e)); }; printf("0.2 mm off: %.1f cents at fret 1, %.1f at fret 20\n", c(1, 2e-4), c(20, 2e-4)); CHECK(std::fabs(c(1, 2e-4) - .57) < .05 && std::fabs(c(20, 2e-4) - 1.7) < .05);
    }
    {   // measured from the nut errors stay small; measured from the last slot they pile up
        double a = 0, b = 0; for (unsigned s = 1; s <= 40; ++s) { Neck p(s), q(s); p.sawRest(false); q.sawRest(true); a += std::fabs(p.slotError(20)) / 40; b += std::fabs(q.slotError(20)) / 40; } printf("slot 20 is off by %.2f mm measured from the nut, %.2f mm measured from the last slot\n", a * 1e3, b * 1e3); CHECK(a < 1.2e-4); CHECK(b > 4 * a);
        Neck q(3); q.sawRest(true); CHECK(says(q, "add up")); Neck h(4); for (int i = 0; i < 4; ++i) h.saw(1, Neck::fretAt(1), .1); CHECK(std::fabs(h.deep[1] - .0024) < 1e-9); CHECK(std::fabs(h.slotError(1)) < 1.5e-4); CHECK(h.nextSlot() == 2);
    }
    {   // heel leverage: 0.1 mm at the cap moves the straightedge 0.36 mm over the bridge
        Neck k(2); const double g = k.saddleGap(), s = k.sideways(); k.pare(2, 2); k.pare(3, 2); CHECK(std::fabs(k.saddleGap() - g - 1e-4 * .2874 / .08) < 1e-9); CHECK(std::fabs(k.sideways() - s) < 1e-12); k.pare(0, 2); k.pare(1, 2); CHECK(std::fabs(k.saddleGap() - g) < 1e-12); CHECK(std::fabs(k.setback() - 1e-4) < 1e-12); setHeel(k); printf("heel: %.2f mm gap, %.2f mm sideways, %.2f mm set back\n", k.saddleGap() * 1e3, k.sideways() * 1e3, k.setback() * 1e3); CHECK(k.saddleGap() > .0015 && k.saddleGap() < .0022 && std::fabs(k.sideways()) < 5e-4);
    }
    {   // carving: only high wood goes, the profile closes on the drawing, and greed finds the rod
        Neck k(1); const double t0 = k.thick(.0362); CHECK(t0 > .028); k.carve(0, 0, .29, 3e-4); CHECK(std::fabs(t0 - k.thick(.15) - 3e-4) < 2e-5); finishCarve(k); const auto e = k.shapeError(); printf("carved: fret 1 %.1f mm, fret 10 %.1f mm, high by %.2f, low by %.2f mm\n", k.thick(Neck::fretAt(1)) * 1e3, k.thick(Neck::fretAt(10)) * 1e3, e[0] * 1e3, e[1] * 1e3); CHECK(!k.broke); CHECK(e[0] < 6e-4 && e[1] < 3e-4);
        int c = 0; while (k.carve(0, .05, .15, 3e-4) && c < 60) ++c; printf("%d greedy strokes to the rod\n", c); CHECK(k.broke); CHECK(c > 6 && c < 25); CHECK(k.mentor()[0].severity == 2);
    }
    {   // beam theory: the section agrees with a plain rectangle, and the bow with a closed form
        Neck k(1); for (int s = 0; s < Neck::NS; ++s) for (int a = 0; a < Neck::NA; ++a) { const double sn = std::fabs(std::sin(Neck::angle(a))), cs = std::max(1e-9, std::cos(Neck::angle(a))); k.r[s * Neck::NA + a] = std::min(sn > 1e-9 ? .05 / sn : 9., .0168 / cs); } const double w = Neck::width(.1), En = Neck::E_NECK, Eb = Neck::E_BOARD; double A = 0, S = 0, I = 0; auto add = [&](double E, double b, double z0, double z1) { A += E * b * (z1 - z0); S += E * b * (z1 * z1 - z0 * z0) / 2; I += E * b * (z1 * z1 * z1 - z0 * z0 * z0) / 3; }; add(En, w, -.0168, 0); add(Eb, w, 0, .0064); add(-En, .0056, -.01015, -.00065); const double want = I - S * S / A, got = k.stiffness(.1)[0]; printf("EI of a square neck %.0f N m2, by hand %.0f\n", got, want); CHECK(std::fabs(got / want - 1) < .02);
        Neck g = good(5); double T = 0; for (auto& s : Neck::strings()) T += s.pull; CHECK(std::fabs(T - 714) < .01); CHECK(std::fabs(Neck::strings()[5].pull - 103.7) < .5); const auto o = g.stringUp(); const auto e = g.stiffness(.18); const double L = Neck::fretAt(14) - Neck::fretAt(1), k0 = T * (.0064 + .00115 + .0012 - e[1]) / e[0]; printf("EI %.0f N m2 at the middle. Strings bow it %.2f mm; constant-moment formula %.2f mm\n", e[0], o.relief * 1e3, k0 * L * L / 8 * 1e3); CHECK(std::fabs(o.relief / (k0 * L * L / 8) - 1) < .2); CHECK(o.relief > 2e-4 && o.relief < 9e-4);
        Neck t = g; for (auto& v : t.r) v *= .86; CHECK(t.stringUp().relief > 1.2 * o.relief); Neck q = g; q.rod = .6; printf("0.6 turn of the rod: %.2f mm\n", q.stringUp().relief * 1e3); CHECK(q.stringUp().relief < o.relief - 7e-5);
    }
    {   // hammering: ends first sits flat, middle first leaves the ends up
        Neck a(1), b(1); a.sawRest(false); b.sawRest(false); a.trueBoard(); b.trueBoard(); for (double u : {-1., 1., -1., 1., -.5, .5, 0., -.5, .5, 0., -1., 1., 0.}) a.tap(5, u); for (double u : {0., 0., 0., -.5, .5, -1., 1., -1., 1., -1., 1., -1., 1., -.5, .5, 0.}) b.tap(5, u); printf("ends first: end %.3f mm; middle first: end %.3f mm\n", a.crown(5, 0) * 1e3, b.crown(5, 0) * 1e3); CHECK(a.seated(5)); CHECK(b.crown(5, 0) > a.crown(5, 0) + 5e-5); CHECK(!says(a, "lifted")); CHECK(says(b, "lifted"));
    }
    {   // levelling takes the high ones first and stops the rocking
        Neck k(6); k.sawRest(false); for (int i = 1; i <= 20; ++i) { k.start(i); for (double& v : k.proud[i]) v = 0; } const double r0 = k.worstRock(); k.ink(); int s = 0; while (k.inkLeft() && s < 400) { k.level(s % 3, 6e-6); ++s; } double low = 1; for (int i = 1; i <= 20; ++i) low = std::min(low, k.left(i)); printf("untrued board: rocks %.3f mm, after %d beam strokes %.3f mm, thinnest crown %.2f mm\n", r0 * 1e3, s, k.worstRock() * 1e3, low * 1e3); CHECK(r0 > 6e-5); CHECK(k.worstRock() < 2e-5); CHECK(low > .0008);
    }
    {   // the whole neck, strung: clean when done well, and each fault is heard where it should be
        for (unsigned s = 1; s <= 6; ++s) { Neck k = good(s); k.rod = .5; const auto o = k.stringUp(); double worst = 0, tight = 1; int wi = 0, wn = 0; for (int i = 0; i < 6; ++i) for (int f = 0; f <= 14; ++f) { const double c = std::fabs(k.cents(o, i, f)); if (c > worst) { worst = c; wi = i; wn = f; } tight = std::min(tight, k.room(o, i, f)); } const auto g = k.grade(); printf("neck %u: relief %.2f, action %.2f and %.2f mm, bone %.1f and %.1f mm, worst %.1f cents (string %d fret %d), least room %.2f mm, %s\n", s, o.relief * 1e3, o.action[0] * 1e3, o.action[5] * 1e3, o.stand[0] * 1e3, o.stand[5] * 1e3, worst, 6 - wi, wn, tight * 1e3, g.title); for (auto& c : g.checks) if (!c.second) printf("   misses: %s\n", c.first.c_str()); CHECK(worst < 9); CHECK(tight > 0); CHECK(g.level == 3); }
        Neck k = good(2); k.rod = .5; const auto o = k.stringUp(); CHECK(std::fabs(k.cents(o, 5, 12)) < .1);
        Neck h = k; h.proud[7][2] = h.proud[7][0] = h.proud[7][4] = 2.5e-4; int at = 0; const double r = h.room(h.stringUp(), 5, 6, &at); printf("fret 7 stands 0.25 mm proud: note at fret 6 has %.2f mm room, hits fret %d\n", r * 1e3, at); CHECK(r < 0 && at == 7); CHECK(h.room(h.stringUp(), 5, 7) >= 0); CHECK(says(h, "Fret 7 rocks"));
        Neck c = k; c.slot[3] += 1e-3; const double d = c.cents(c.stringUp(), 4, 3) - k.cents(o, 4, 3); printf("slot 3 off by 1 mm: %.1f cents\n", d); CHECK(std::fabs(d - 3.2) < .4);
        Neck lo = k; lo.gap0 -= .004; const auto p = lo.stringUp(); printf("neck angle 4 mm low: action %.1f mm on the sixth with the saddle at its limit\n", p.action[0] * 1e3); CHECK(p.action[0] > .0034); CHECK(p.stand[0] < .00251); Neck fl = k; for (int i = 0; i < 12; ++i) fl.level(1, 1e-5); CHECK(std::fabs(fl.cents(fl.stringUp(), 2, 5)) > std::fabs(k.cents(o, 2, 5)) + .5);
    }
    {   // found by the luthier review: slot depth on a flat board, the saddle inside its slot, nut clearance, rod limits, how low a fret may go
        const double d1 = Neck::slotGoal(1) * 1e3, d20 = Neck::slotGoal(20) * 1e3; printf("saw %.2f mm deep at fret 1, %.2f at fret 20\n", d1, d20); CHECK(d1 > 2.38 && d1 < 2.5); CHECK(d20 > 2.8 && d20 < 2.92);
        Neck k = good(2); k.rod = .5; const auto o = k.stringUp(); for (int i = 0; i < 6; ++i) { const double front = 3.6 - .48 * i, c = o.comp[i] * 1e3, room1 = o.nut[i] + (o.saddle[i] - o.nut[i]) * Neck::fretAt(1) / SCALE - o.z[3 + (i < 2 ? 0 : i < 4 ? 1 : 2)]; printf("string %d: saddle %.2f mm behind the scale line, slot %.1f to %.1f, clears fret 1 by %.2f mm, fret 12 %.1f cents\n", 6 - i, c, front, front + 3.2, room1 * 1e3, k.cents(o, i, 12)); CHECK(c > front && c < front + 3.2); CHECK(std::fabs(k.cents(o, i, 12)) < 2); CHECK(std::fabs(room1 * 1e3 - (.5 - .05 * i)) < .05); }
        CHECK(o.comp[4] > o.comp[3]);                                       // the plain second string needs more setback than the wound third, as on every compensated saddle
        CHECK(!says(k, "truss rod") && !says(k, "backwards")); Neck t = k; t.rod = 1.5; CHECK(says(t, "truss rod")); CHECK(t.grade().level < 3); Neck b = k; b.rod = 2; CHECK(b.stringUp().relief < 0);
        int hit = 0; for (unsigned s = 1; s <= 12; ++s) { Neck q(s); q.sawRest(false); for (int i = 1; i <= 20; ++i) { q.start(i); for (double& v : q.proud[i]) v = 0; } q.ink(); for (int i = 0; i < 400 && q.inkLeft(); ++i) q.level(i % 3, 6e-6); hit += says(q, "crown left"); } printf("levelled until the ink was gone: %d of 12 untrued boards warned about a low fret\n", hit); CHECK(hit <= 2);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad;
}
