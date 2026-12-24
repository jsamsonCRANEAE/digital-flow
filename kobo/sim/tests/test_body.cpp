// g++ -std=c++17 -O2 -Isim/include sim/tests/test_body.cpp -o /tmp/test_body && /tmp/test_body
#include "kobo/Body.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static const Wood& W(const char* id) { for (auto& w : woods()) if (std::string(id) == w.id) return w; throw 1; }
static void walk(Body& b, int f, int laps, double newton = 60) { for (int l = 0; l < laps; ++l) for (int i = 0; i < Body::N; i += 8) b.dish(f, b.pt[i].x * .55, (b.pt[i].y + .2475) * .55 - .2475, newton, .25); }
static void ring(Body& b, int f, int k) { for (int i = 0; i < k; ++i) b.clamp(f, b.around * i / k); }

int main() {
    {   // coupled notes against a plain matrix eigen solve (Jacobi)
        Coupled c; c.w2 = {1.1e6, 1.9e6, 3.3e6, 2.4e6, 1.}; c.a = {.05, -.012, .03, .06, 4.}; c.k = 3e4; c.solve(); const int m = 5; double A[5][5]; for (int i = 0; i < m; ++i) for (int j = 0; j < m; ++j) A[i][j] = (i == j ? c.w2[i] : 0) + c.k * c.a[i] * c.a[j];
        for (int s = 0; s < 60; ++s) for (int p = 0; p < m; ++p) for (int q = p + 1; q < m; ++q) { if (std::fabs(A[p][q]) < 1e-9) continue; const double t = .5 * std::atan2(2 * A[p][q], A[q][q] - A[p][p]), co = std::cos(t), si = std::sin(t); for (int k = 0; k < m; ++k) { const double x = A[k][p], y = A[k][q]; A[k][p] = co * x - si * y; A[k][q] = si * x + co * y; } for (int k = 0; k < m; ++k) { const double x = A[p][k], y = A[q][k]; A[p][k] = co * x - si * y; A[q][k] = si * x + co * y; } }
        Vec e; for (int i = 0; i < m; ++i) e.push_back(A[i][i]); std::sort(e.begin(), e.end()); for (int i = 0; i < m; ++i) CHECK(std::fabs(c.x[i] / e[i] - 1) < 1e-6);
    }
    {   // air alone: a dreadnought-sized box of about 18.5 litres sits near the 121 Hz measured on a D-28 with its plates held still
        printf("air plug alone: %.0f Hz at 18.5 l, %.0f Hz in our box\n", helmholtz(.0185, .0508), helmholtz(.0139)); CHECK(std::fabs(helmholtz(.0185, .0508) - 121) < 6); CHECK(helmholtz(.0139, .045) < helmholtz(.0139)); CHECK(helmholtz(.016) < helmholtz(.0139));
    }
    {   // the dish: chalk goes from the high spots first, walking round trues the edge, leaning on one side tips it
        Body b(3); const auto q0 = b.fit(0); CHECK(b.chalkLeft(0) == 1); walk(b, 0, 1); const double c1 = b.chalkLeft(0); CHECK(c1 < 1 && c1 > .05); int laps = 1; while (b.chalkLeft(0) > 0 && laps < 60) { walk(b, 0, 1); ++laps; } const auto q1 = b.fit(0);
        printf("rim: waves %.2f mm sanded to %.3f mm in %d laps, %.2f mm lower, tip %.2f mm\n", q0.wave * 1e3, q1.wave * 1e3, laps, (q1.drop - q0.drop) * 1e3, q1.tip * 1e3); CHECK(q1.wave < .15 * q0.wave); CHECK(laps < 30); CHECK(q1.tip < .5e-3);
        Body l(3); for (int i = 0; i < 700; ++i) l.dish(0, .14, -.37, 60, .25); printf("leaning on one spot: tip %.2f mm, chalk left %.0f%%\n", l.fit(0).tip * 1e3, 100 * l.chalkLeft(0)); CHECK(l.fit(0).tip > 3 * q1.tip); bool said = false; for (auto& a : l.mentor()) said |= a.what.find("tipped") != std::string::npos; CHECK(said);
    }
    {   // plate edge on a one-sided bed: loads balance, nothing pulls, and it matches Hetenyi for a beam that stays in touch
        Body b(5); ring(b, 0, 28); Vec p; Vec g = b.press(0, &p); double sum = 0; const double h = b.around / Body::N; for (int i = 0; i < Body::N; ++i) { sum += p[i] * h; CHECK(p[i] >= 0 && (p[i] == 0 || g[i] == 0)); } printf("28 clamps: bed carries %.0f N of %.0f\n", sum, 28 * Body::CLAMP_N + .6 * b.around); CHECK(std::fabs(sum / (28 * Body::CLAMP_N + .6 * b.around) - 1) < .02);
        Body w(5); w.side[0].e.assign(Body::N, 0.); Vec F(Body::N, 0), z, q; F[60] = 100; for (auto& f : F) f += 400 * h; const double EI = 60, be = std::pow(Body::SEAT / 4 / EI, .25); w.bed(w.side[0].e, F, z, &q, EI); const double got = -(z[60] - z[180]), want = 100 * be / 2 / Body::SEAT; printf("point load on a bed: %.3f um, Hetenyi %.3f um\n", got * 1e6, want * 1e6); CHECK(std::fabs(got / want - 1) < .05);
    }
    {   // a good job, a rushed job and a job with a bad rim
        Body g(7), r(7), u(7); for (int l = 0; l < 40 && g.chalkLeft(0) > 0; ++l) walk(g, 0, 1); g.pin(0); ring(g, 0, 30); g.spread(0); ring(g, 0, 30); CHECK(g.side[0].clock < 5.5); CHECK(g.close(0)); CHECK(g.held(0) > .97); CHECK(std::fabs(g.side[0].offset) < .5e-3); for (auto& a : g.mentor()) { printf("  good job: %s\n", a.what.c_str()); CHECK(a.severity < 1); }
        for (int l = 0; l < 40 && r.chalkLeft(0) > 0; ++l) walk(r, 0, 1); r.pin(0); r.spread(0); ring(r, 0, 40); CHECK(r.side[0].clock > 8); r.close(0); printf("rushed: %.1f min, holds %.0f%%\n", r.side[0].clock, 100 * r.held(0)); CHECK(r.held(0) < g.held(0) - .1);
        ring(u, 0, 16); u.spread(0); ring(u, 0, 16); u.close(0); printf("unsanded, 16 clamps: holds %.0f%%\n", 100 * u.held(0)); CHECK(u.held(0) < .9); CHECK(u.mentor()[0].severity == 2); CHECK(!u.close(0));
        Body d(7); for (int l = 0; l < 40 && d.chalkLeft(0) > 0; ++l) walk(d, 0, 1); ring(d, 0, 12); d.spread(0); ring(d, 0, 12); d.close(0); printf("sanded, 12 clamps: holds %.0f%%\n", 100 * d.held(0)); CHECK(d.held(0) > u.held(0));
    }
    {   // closing the box splits the top's one note in two, with the air below and the top pushed up
        Bench t("sitka_spruce"); t.plate.setThickness(.0029); t.brace("x"); Body b(7); for (int f = 0; f < 2; ++f) { for (int l = 0; l < 60 && b.chalkLeft(f) > 0; ++l) walk(b, f, 1); b.pin(f); ring(b, f, 30); b.spread(f); ring(b, f, 30); b.close(f); }
        Plate back = Body::backPlate(W("east_indian_rosewood")); const auto open = b.voice(t.plate, back, 1), shut = b.voice(t.plate, back, 2); const auto two = t.boxPeaks();
        printf("open back: top %.0f Hz. Closed: air %.0f, top with the back held still %.0f (one-note sketch %.0f and %.0f). Volume %.1f l\n", open.top, shut.air, shut.top, two[0], two[1], b.volume() * 1e3);
        CHECK(shut.air < helmholtz(b.volume())); CHECK(shut.air > 80 && shut.air < 120); CHECK(shut.top > open.top); CHECK(shut.top > 180 && shut.top < 300); CHECK(std::fabs(b.volume() - BOX_VOLUME) < .06 * BOX_VOLUME); CHECK(shut.air < two[0] && shut.air > .8 * two[0]);
        Body deep = b; deep.trim = .02; const auto low = deep.voice(t.plate, back, 2); printf("20 mm deeper: air %.0f Hz\n", low.air); CHECK(low.air < shut.air - 2);
        Body leak = b; for (int i = 0; i < 80; ++i) leak.side[0].bond[i] = 0; const auto lk = leak.voice(t.plate, back, 1); printf("a third of the top unglued: %.0f Hz on the rim\n", lk.top); CHECK(lk.top < open.top - 5);
        auto s = Body::knock(shut); float m = 0; for (float v : s) { CHECK(std::isfinite(v)); m = std::max(m, std::fabs(v)); if (!std::isfinite(v)) break; } CHECK(m > .8 && m < .9); auto g = b.grade(&shut); for (auto& c : g.checks) printf("  %s: %d\n", c.first.c_str(), c.second); CHECK(g.level >= 2);
        // the back's own notes against 3D finite elements (data/fea/back.json): flat on a firm edge, then arched with an edge that cannot spread
        Plate p = back; p.rim = 1e7; p.rimRot = 0; const double fe[4] = {139.8, 203.2, 245.4, 343.2}; auto m2 = p.solve(4); for (int i = 0; i < 4; ++i) { printf("  back %d: %.0f Hz, FEA %.0f\n", i + 1, m2.freq[i], fe[i]); CHECK(std::fabs(m2.freq[i] / fe[i] - 1) < .09); } p.arch = Body::archOf(p, 4.57, 1); printf("  arched, held: %.0f Hz, FEA 186\n", p.solve(1).freq[0]); CHECK(std::fabs(p.solve(1).freq[0] / 186.4 - 1) < .08);
        Plate wb = t.plate; Body::addBridge(wb); const auto br = b.voice(wb, back, 2); printf("  with the bridge on: air %.0f, top with the back held still %.0f Hz\n", br.air, br.top); CHECK(br.top < shut.top);
        Plate thin = t.plate; for (auto& r : thin.braces) for (double& h : r.h) h *= .65; const auto lo = b.voice(thin, back, 2); printf("braces cut to 65%%: %.0f Hz, was %.0f\n", lo.top, shut.top); CHECK(lo.top < shut.top - 15);       // carving still matters once the box is closed
    }
    {   // brace ends hold the plate off the rim until each has its pocket
        Bench t("sitka_spruce"); t.plate.setThickness(.0029); t.brace("x"); for (int f = 0; f < 2; ++f) { Body b(3), g(3); for (Body* q : {&b, &g}) { q->land(f, f ? Body::backPlate(W("east_indian_rosewood")) : t.plate); for (int l = 0; l < 60 && q->chalkLeft(f) > 0; ++l) walk(*q, f, 1); } g.cutPockets(f); printf("%s: %d brace ends land on the lining\n", f ? "back" : "top", (int)b.side[f].ends.size()); CHECK(b.side[f].ends.size() >= (f ? 8u : 4u));
            for (Body* q : {&b, &g}) { q->pin(f); ring(*q, f, 28); q->spread(f); ring(*q, f, 28); q->close(f); } printf("  no pockets: holds %.0f%%. Pockets: %.0f%%\n", 100 * b.held(f), 100 * g.held(f)); CHECK(b.held(f) < .85); CHECK(g.held(f) > .97); bool said = false; for (auto& a : b.mentor()) said |= a.what.find("brace ends") != std::string::npos; CHECK(said); for (auto& a : g.mentor()) CHECK(a.what.find("brace ends") == std::string::npos); }
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad;
}
