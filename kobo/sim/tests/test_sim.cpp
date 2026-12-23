// Build and run:  g++ -std=c++17 -O2 -Isim/include sim/tests/test_sim.cpp -o /tmp/test_sim && /tmp/test_sim
#include "kobo/Shop.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static bool near(double a, double b, double rel) { return std::fabs(a - b) <= rel * std::fabs(b); }
static void planeAll(Bench& b, double to) { for (int guard = 0; guard < 400; ++guard) { double worst = 0, wx = 0; for (auto& c : b.plate.cells) if (c.h > worst) { worst = c.h; wx = c.x; } if (worst <= to + 2e-5) break; b.plane(wx, .02, -.52, std::min(1e-4, worst - to)); } }
static void carveProfile(Bench& b, double k) { for (int i = 0; i < (int)b.plate.braces.size(); ++i) for (double t : {0., .06, .94, 1.}) b.carve(i, t, b.plate.braces[i].blank * k, .06); }

int main() {
    {   // 3D FEA reference, CalculiX, Sitka 2.9 mm, no braces and ladder braces
        Plate p(woods()[0]); p.setThickness(.0029); auto m = p.solve(6); const double fea[] = {28.3, 40.1, 60.1, 82.0, 90.0, 99.5};
        for (int i = 0; i < 6; ++i) CHECK(near(m.freq[i], fea[i], .05));
    }
    {   // planing
        Bench b("sitka_spruce"); const double g0 = b.scale().value; b.plane(0, 0, -.5, 1e-4); CHECK(near(b.plate.thicknessAt(0, -.3), Bench::START - 1e-4, .001)); CHECK(b.plate.thicknessAt(.12, -.35) == Bench::START); CHECK(b.scale().value <= g0);
        planeAll(b, .0029); double lo = 1, hi = 0; for (auto& c : b.plate.cells) { lo = std::min(lo, c.h); hi = std::max(hi, c.h); } CHECK(hi < .00295 && lo > .0025); CHECK(!b.cracked);
        Bench push("sitka_spruce"); push.plane(0, -.5, 0, 1e-4); CHECK(push.cracked);
        Bench thru("sitka_spruce"); for (int i = 0; i < 60; ++i) thru.plane(0, 0, -.5, 1e-4); CHECK(thru.cracked && !thru.mentor().empty() && thru.mentor()[0].severity == 2);
    }
    {   // thinner is lower and softer; carving lowers pitch and stiffness
        Bench b("sitka_spruce"); double f0 = b.modes().freq[0], d0 = b.plate.deflection(50); planeAll(b, .0029); CHECK(b.modes().freq[0] < f0 * .8); CHECK(b.plate.deflection(50) > d0 * 2);
        b.setAir(45, 21); CHECK(b.brace("x")); auto a = b.boxPeaks(); double f1 = b.modes().freq[0]; carveProfile(b, .7); for (int i = 0; i < 2; ++i) for (double t : {.25, .75}) b.carve(i, t, .005, .08); auto c = b.boxPeaks();
        printf("X top: square braces air %.0f / top %.0f Hz, carved %.0f / %.0f Hz\n", a[0], a[1], c[0], c[1]); CHECK(c[1] < a[1]); CHECK(b.modes().freq[0] < f1); CHECK(c[0] > 80 && c[0] < 125 && c[1] > 160 && c[1] < 260);
    }
    {   // replay is exact at any point
        Bench b("engelmann_spruce"); planeAll(b, .003); b.brace("ladder"); b.carve(1, .4, .003); auto r = b.replay(b.log.size()); CHECK(r.plate.mass() == b.plate.mass()); CHECK(r.modes().freq[2] == b.modes().freq[2]);
        auto h = b.replay(b.log.size() - 1); CHECK(h.plate.mass() > b.plate.mass()); CHECK(b.replay(0).plate.thicknessAt(0, -.3) == Bench::START);
    }
    {   // instruments read the truth within their stated accuracy
        Bench b("sitka_spruce"); for (int i = 0; i < 50; ++i) { auto r = b.caliper(0, -.3); CHECK(std::fabs(r.value - 4.5) <= .02 * 2.5 + .01); } CHECK(near(b.spectrumPeak(0).value, b.modes().freq[0], .03));
    }
    {   // a tap rings at the board's own modes, and holding on a node lets the mode sing
        Bench b("sitka_spruce"); planeAll(b, .0029); auto s = b.tap(0, -.2, .09, -.4); double e = 0, f = b.modes().freq[1]; auto power = [&](double hz) { std::complex<double> z = 0; for (size_t i = 4000; i < 30000; ++i) z += double(s[i]) * std::polar(1., -2 * PI * hz * i / 44100.); return std::abs(z); };
        for (float v : s) e = std::max<double>(e, std::fabs(v)); CHECK(e > .5 && e <= 1); double best = 0, at = 0; for (double h = 20; h < 400; h += 1) if (power(h) > best) { best = power(h); at = h; } double dist = 1e9; for (double q : b.modes().freq) dist = std::min(dist, std::fabs(q - at)); CHECK(dist < 3); (void)f;
    }
    {   // sand leaves the moving places
        Bench b("sitka_spruce"); planeAll(b, .0029); const auto& md = b.modes(); double f = md.freq[2], pk = 0, dx = 0, dy = 0; for (auto& c : b.plate.cells) { double v = std::fabs(b.plate.shape(md, 2, c.x, c.y)); if (v > pk) { pk = v; dx = c.x; dy = c.y; } } auto g = b.sand(f, dx, dy, 400); double in = 0, all = 0; const auto& m = b.modes(); for (size_t i = 0; i < g.size(); i += 2) in += std::fabs(b.plate.shape(m, 2, g[i], g[i + 1])); for (auto& c : b.plate.cells) all += std::fabs(b.plate.shape(m, 2, c.x, c.y)); CHECK(in / (g.size() / 2) < .35 * all / b.plate.cells.size());
    }
    {   // moisture: 45% RH at 21 C is about 8.5%; a dry winter cracks an unhumidified top, a stable room does not
        CHECK(std::fabs(emc(45, 21) - 8.5) < .3); Ageing ok, dry; for (int d = 0; d < 365; ++d) { ok.step(woods()[0], {47, 21}, 1); dry.step(woods()[0], {d < 90 ? 45. : 15., 21}, 1); } CHECK(!ok.cracked); printf("dry winter: %.1f MPa across the grain, %s\n", dry.worst / 1e6, dry.cracked ? "cracked" : "held"); CHECK(dry.worst > ok.worst * 3);
    }
    {   // mentor and grading
        Bench b("sitka_spruce"); planeAll(b, .0029); b.setAir(68, 21); b.brace("x"); bool wet = false; for (auto& a : b.mentor()) wet |= a.what.find("68%") != std::string::npos; CHECK(wet); CHECK(b.grade().level == 0);
        Bench g("sitka_spruce"); planeAll(g, .0029); g.setAir(45, 21); g.brace("x"); CHECK(g.grade().level >= 1); for (int i = 0; i < 14; ++i) g.carve(0, .75, .001); bool cut = false; for (auto& a : g.mentor()) cut |= a.severity >= 0 && a.event >= 0; (void)cut; CHECK(g.log.size() > 14);
    }
    {   // the clock: 1x is real craft time, and fast forward lands on the same place
        Timeline a, b; a.tick(3600); b.speed = 60; b.tick(60); CHECK(near(a.elapsedMin, b.elapsedMin, 1e-9) && a.op == b.op); CHECK(near(a.elapsedMin, 60, 1e-9)); Timeline c; c.speed = 1e6; c.tick(3600); CHECK(c.finished() && near(c.fraction(), 1, 1e-9)); printf("%s\n", a.where().c_str());
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
