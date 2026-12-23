// g++ -std=c++17 -O2 -Isim/include sim/tests/test_bend.cpp -o /tmp/test_bend && /tmp/test_bend
#include "kobo/Bend.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static const Wood& W(const char* id) { for (auto& w : woods()) if (std::string(id) == w.id) return w; throw 1; }
static double crackForce(Strip s, double at, double T, double warm) { if (warm > 0) s.iron(warm, T, at, 1); for (double f = 5; f < 400; f += 1) { s.iron(warm > 0 ? .8 : .05, T, at, f); if (s.cracked()) return f; } return 999; }
static double crackCurve(Strip s, double at, double T, double warm) { const int i = int(at / s.ds + .5); if (warm > 0) s.iron(warm, T, at, 1); double k = 0; const double rate = warm > 0 ? .4 : 20; for (double f = 5; f < 600; f += rate * .1) { s.iron(.1, T, at, f); if (s.cracked()) return k; k = std::fabs(s.st[i].k); } return k; }
// A steady pair of hands: waist first, then the bouts. At each spot damp the wood, warm it until it softens, lean in slowly until it follows, let it cool, move on.
static void work(Strip& s, double T) {
    s.soak(15); std::vector<int> order; for (int i = 40; i < 62; i += 3) order.push_back(i); for (int i = 62; i < Strip::NS - 2; i += 3) order.push_back(i); for (int i = 38; i > 2; i -= 3) order.push_back(i);
    for (int pass = 0; pass < 3; ++pass) for (int i : order) { const double at = i * s.ds, sg = s.want[i] > 0 ? 1 : -1, goal = std::fabs(s.want[i]); if (goal < 1 || sg * s.st[i].k > goal * .93) continue;
        if (s.moisture(i) < 12) s.mist(); for (int q = 0; q < 30 && s.softness(i) < .6; ++q) s.iron(1, T, at, sg * 2); auto enough = [&] { for (int j = std::max(0, i - 6); j <= std::min(Strip::NS - 1, i + 6); ++j) if (sg * s.st[j].k > std::max(0., sg * s.want[j]) * 1.05 + (j == i ? 0 : 1.2)) return true; return s.cracked(); };
        for (double f = 3; f < 34 && !enough(); f += .4) s.iron(.5, T, at, sg * f); s.rest(2); }
}
int main() {
    const double at = .55;
    {   // cold and light: a spring. Curvature matches beam theory and it goes back to straight
        Strip s(W("east_indian_rosewood")); const int i = int(at / s.ds + .5); s.iron(.2, 21, at, 8); const double EI = s.E(s.st[i].c[0]) * s.b * std::pow(s.t, 3) / 12, k = 8 * (Strip::ARM - std::fabs(i * s.ds - at)) / EI; CHECK(std::fabs(s.st[i].k / k - 1) < .02);
        printf("8 N cold: curve %.2f per m, beam theory %.2f\n", s.st[i].k, k); s.iron(.2, 21, at, 0); CHECK(std::fabs(s.st[i].k) < .02 * k); CHECK(!s.cracked());
    }
    for (const char* id : {"east_indian_rosewood", "black_walnut", "hard_maple", "honduran_mahogany", "sapele", "koa", "sitka_spruce"}) {   // cold breaks where the literature says, hot goes about twice as far
        Strip s(W(id)); Strip w = s; w.soak(15); const double kc = crackCurve(s, at, 21, 0), kh = crackCurve(w, at, 185, 8), fc = crackForce(s, at, 21, 0), fh = crackForce(w, at, 185, 8);
        printf("%-18s cold: breaks at R %3.0f mm (strain %.2f%%, %3.0f N)   hot and damp: R %3.0f mm (%.2f%%, %3.0f N)\n", id, 1e3 / kc, kc * s.t / 2 * 100, fc, 1e3 / kh, kh * s.t / 2 * 100, fh); CHECK(1e3 / kc > 58 && 1e3 / kc < 145); CHECK(kh > kc * 1.3); CHECK(fh < fc);
    }
    {   // the same 25 N does nothing lasting cold, and makes a lasting bend hot
        Strip c(W("east_indian_rosewood")), h = c; h.soak(15); const int i = int(at / c.ds + .5); c.iron(20, 21, at, 25); h.iron(8, 185, at, 2); h.iron(10, 185, at, 25); const double held = h.st[i].k; c.iron(.2, 21, at, 0); h.rest(120); printf("25 N: cold keeps %.2f per m, hot keeps %.1f of %.1f\n", c.st[i].k, h.st[i].k, held); CHECK(std::fabs(c.st[i].k) < .3); CHECK(!h.cracked()); CHECK(h.st[i].k > 4 && h.st[i].k > .6 * held);
    }
    {   // wood temperature: the far face lags, water holds it near 100 C, and a parked iron scorches sooner when hotter
        Strip s(W("east_indian_rosewood")); s.soak(15); const int i = int(at / s.ds + .5); s.iron(4, 185, at, 0); CHECK(s.st[i].c[0].T > s.st[i].c[Strip::NZ - 1].T + 5); auto t = [&](double T) { Strip q(W("east_indian_rosewood")); double u = 0; while (q.scorch() < 1 && u < 600) { q.iron(1, T, at, 0); ++u; } return u; }; const double a = t(185), b = t(205), c = t(250); printf("scorch, standing still: 185 C %.0f s, 205 C %.0f s, 250 C %.0f s\n", a, b, c); CHECK(a > b && b > c && a > 30 && c < 20);
    }
    {   // a backing strap carries the pull, so it bends tighter before it breaks
        Strip s(W("sapele")), q = s; s.soak(15); q = s; q.strap = true; CHECK(crackCurve(q, at, 185, 8) > 1.2 * crackCurve(s, at, 185, 8));
    }
    for (const char* id : {"east_indian_rosewood", "honduran_mahogany"}) {   // the whole side, worked properly, drops into the mould
        Strip s(W(id)); s.strap = std::string(id) == "honduran_mahogany"; const double f0 = s.fitForce();   // mahogany has little stretch in it, so it gets a backing strap
        work(s, 180); const double f1 = s.fitForce(), m = s.clock / 60; CHECK(!s.cracked()); s.mould(48); const double f2 = s.fitForce();
        double worst = 0; for (auto& x : s.st) worst = std::max(worst, x.damage); printf("%s: %.0f N to press into the mould flat, %.0f N off the iron after %.0f min, %.0f N after 48 h in the mould. Scorch %.2f, used %.0f%% of its stretch\n", id, f0, f1, m, f2, s.scorch(), worst * 100); CHECK(f2 < 15 && f2 < f1); CHECK(!s.cracked()); CHECK(s.scorch() < 1);
        Strip c(W(id)); c.mould(48); CHECK(c.cracked());                      // forced in cold and flat, it breaks
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
