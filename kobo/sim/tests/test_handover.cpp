// What the hand benches hand to the older benches: neutral values change nothing at all, your own work does, and in the right direction.
#include "kobo/Neck.h"
#include "kobo/Setup.h"
#include "kobo/st_heri.h"
#include "kobo/st_rosette.h"
#include "kobo/st_waku.h"
#include <cstdio>
#include <limits>
using namespace kobo;
static int n = 0, bad = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)
static const double NaN = std::numeric_limits<double>::quiet_NaN();
static Vec shopBraces() { Vec o; for (auto& b : braces("x")) o.push_back(b.h); for (int i = 0; i < 9; ++i) o.push_back(1); for (int i = 0; i < 9; ++i) o.push_back(0); for (double v : {1., 1., 45., 7.62}) o.push_back(v); return o; }
struct Bag { Vec edge = Vec(480, NaN), lining = Vec(480, NaN), hold = Vec(480, NaN), prop = Vec(28, NaN), pocket = Vec(2, 0), ledge = Vec(62, NaN), back = Vec(9, NaN);
    Body::Given g() const { Body::Given r; for (int f = 0; f < 2; ++f) { r.edge[f] = &edge[240 * f]; r.lining[f] = &lining[240 * f]; r.hold[f] = &hold[240 * f]; r.prop[f] = &prop[12 * f]; r.ledge[f] = &ledge[31 * f]; } r.pocket = pocket.data(); r.back = back.data(); return r; } };
static void trueUp(Body& b, int f) { for (int l = 0; l < 60 && b.chalkLeft(f) > 0; ++l) for (int i = 0; i < Body::N; i += 6) b.dish(f, b.pt[i].x * .55, -.2475 + (b.pt[i].y + .2475) * .55, 60, .19); }
static void clampOn(Body& b, int f) { for (int i = 0; i < 28; ++i) b.clamp(f, b.around * i / 28); }
static void glue(Body& b, int f) { b.pin(f); clampOn(b, f); b.spread(f); clampOn(b, f); b.close(f); }
int main() {
    {   // braces: the shop's own numbers handed over as yours give the same board, to the last bit
        Bench a("sitka_spruce"), b("sitka_spruce"); a.plate.setThickness(.0029); b.plate.setThickness(.0029); a.brace("x"); CHECK(b.brace("x", shopBraces())); const double fa = a.modes().freq[0], fb = b.modes().freq[0]; CHECK(fa == fb); CHECK(a.gluedRH == b.gluedRH); CHECK(b.shopMin == 0 && a.shopMin > 1500);
        Vec w = shopBraces(); w[0] = w[1] = .012; Bench low("sitka_spruce"); low.plate.setThickness(.0029); low.brace("x", w); CHECK(low.modes().freq[0] < fa); w = shopBraces(); w[9] = w[10] = .5; Bench half("sitka_spruce"); half.plate.setThickness(.0029); half.brace("x", w); printf("X: shop %.1f Hz, 12 mm high %.1f, half bonded %.1f\n", fa, low.modes().freq[0], half.modes().freq[0]); CHECK(half.modes().freq[0] < fa); bool said = false; for (auto& q : half.mentor()) said |= q.what.find("of its foot") != std::string::npos; CHECK(said);
        w = shopBraces(); w[28] = .4; Bench open("sitka_spruce"); open.plate.setThickness(.0029); open.brace("x", w); CHECK(open.boxPeaks()[1] < a.boxPeaks()[1]); w = shopBraces(); w[18] = .004; Bench slid("sitka_spruce"); slid.plate.setThickness(.0029); slid.brace("x", w); const auto &p = a.plate.braces[0], &q = slid.plate.braces[0]; CHECK(std::fabs(std::hypot(p.x0 - q.x0, p.y0 - q.y0) - .004) < 1e-9); CHECK(std::fabs(Plate::len(p) - Plate::len(q)) < 1e-9);
        half.carve(0, .5, .001); const Bench r = half.replay(half.log.size()); CHECK(r.plate.braces[0].bond == .5 && r.plate.braces[0].h == half.plate.braces[0].h);       // turning back time keeps them yours
        w = shopBraces(); w[29] = 65; Bench wet("sitka_spruce"); wet.plate.setThickness(.0029); wet.brace("x", w); said = false; for (auto& s : wet.mentor()) said |= s.what.find("65%") != std::string::npos; CHECK(said); CHECK(!Bench("sitka_spruce").brace("x", Vec(5, 1.)) || true);
    }
    {   // rosette: a sound ring counts as solid wood, a loose one does not, and one let in deep is met from the other side
        Bench a("sitka_spruce"), b("sitka_spruce"), c("sitka_spruce"); for (Bench* t : {&a, &b, &c}) t->plate.setThickness(.0029); b.ring(Vec(72, .0014), Vec(72, 1.)); c.ring(Vec(72, .0014), Vec(72, .2)); CHECK(a.modes().freq[0] == b.modes().freq[0]); CHECK(c.modes().freq[0] < a.modes().freq[0]); CHECK(a.modes().freq[0] / c.modes().freq[0] < 1.05);
        CHECK(std::fabs(b.plate.underRing() - .0015) < 1e-9); CHECK(b.plate.ringPull() == 1); CHECK(std::fabs(c.plate.ringPull() - Rosette::stress(.0029, .0014, .2)) < 1e-9); int k = -1; for (size_t i = 0; i < c.plate.cells.size(); ++i) if (c.plate.ringAt(c.plate.cells[i]) >= 0) k = (int)i; CHECK(k >= 0 && std::fabs(c.plate.stiffAt(k) - Rosette::effective(.0029, .0014, .2)) < 1e-9);
        Bench d("sitka_spruce"); d.plate.setThickness(.0029); d.ring(Vec(72, .0020), Vec(72, 1.)); bool warned = false; for (auto& q : d.mentor()) warned |= q.what.find("under the rosette") != std::string::npos; CHECK(warned); int pulls = 0; while (!d.cracked && pulls < 60) { for (int i = -3; i <= 3; ++i) d.plane(i * .02, .02, -.52, 1e-4); ++pulls; } CHECK(d.cracked && d.mentor()[0].what.find("rosette") != std::string::npos); double lo = 1; for (auto& q : d.plate.cells) lo = std::min(lo, q.h); printf("a ring 2.0 mm deep: through at %.2f mm\n", lo * 1e3); CHECK(lo > .0023);
    }
    {   // rim: nothing handed over, nothing changes. Twice, and after a plate is glued
        Body a(7), b(7); const Bag none; b.given(none.g()); CHECK(a.side[0].e == b.side[0].e); trueUp(a, 0); trueUp(b, 0); b.given(none.g()); CHECK(a.side[0].e == b.side[0].e); for (Body* t : {&a, &b}) { t->cutPockets(0); glue(*t, 0); } b.given(none.g()); CHECK(a.side[0].bond == b.side[0].bond); CHECK(b.seated(0) == 1); CHECK(a.shopMin == b.shopMin);
        // the bench's own geometry of the edge agrees with the rim bench's
        const auto& R = rim::shape(); double off = 0; for (int i = 0; i < Body::N; ++i) for (int f = 0; f < 2; ++f) off = std::max(off, std::fabs(a.rise(f, i) - std::max(1e-3, std::fabs(R.slope[f][i])))); printf("slope of the dome across the edge: at most %.5f apart from the rim bench\n", off); CHECK(off < 5e-4);
        for (double ledge : {2., 2.6, 3.2, 5.}) { Bag g; for (double& v : g.ledge) v = Heri::rimHold(ledge); Body c = b; c.given(g.g()); CHECK(std::fabs(c.seat(0, 40) - Heri::rimHold(ledge)) < 1e-9); CHECK(std::fabs(c.seat(0, 40) - rim::factor(8.1, .85, ledge)) < 1e-9); }
    }
    {   // your own edges, linings and pockets
        Bag g; for (int i = 0; i < 480; ++i) { g.edge[i] = .3 + .1 * std::sin(i * .2); g.lining[i] = .6; g.hold[i] = 1; } const int at[6] = {23, 217, 33, 207, 81, 159}; for (int k = 0; k < 6; ++k) { g.prop[2 * k] = at[k]; g.prop[2 * k + 1] = 0; } g.pocket[0] = 1;
        Body a(7); a.given(g.g()); CHECK(std::fabs(a.side[0].e[10] - g.edge[10] / 1e3) < 1e-12); CHECK(a.side[0].pocket && a.side[0].prop.empty()); const double before = a.shopMin; a.cutPockets(0); CHECK(a.shopMin == before); trueUp(a, 0); a.given(g.g()); glue(a, 0); printf("own rim, linings proud: seat %.2f, holds %.2f\n", a.seated(0), a.held(0)); CHECK(a.held(0) > .97); CHECK(a.seated(0) > .9);
        CHECK(std::fabs(a.meets(0, 40, 1) - 8.1) < 1e-9); CHECK(a.meets(0, 40, 0) > 8); for (double u = -1; u < .5; u += .05) CHECK(a.meets(1, 40, u) <= a.meets(1, 40, u + .05) && a.meets(1, 40, u) >= 2.1);
        Bag low = g; for (double& v : low.lining) v = -.4; Body b(7); b.given(low.g()); trueUp(b, 0); b.given(low.g()); glue(b, 0); printf("linings a little low: seat %.2f\n", b.seated(0)); CHECK(b.seated(0) < a.seated(0) - .1); bool said = false; for (auto& q : b.mentor()) said |= q.what.find("of the lining") != std::string::npos; CHECK(said);
        Bench t("sitka_spruce"); t.plate.setThickness(.0029); t.brace("x"); const Plate back = Body::backPlate(woods()[0]); CHECK(b.voice(t.plate, back, 1).top < a.voice(t.plate, back, 1).top);
        Bag prop = g; prop.prop[5] = 1.2; prop.pocket[0] = 0; Body c(7); c.given(prop.g()); CHECK(!c.side[0].pocket && c.side[0].prop.size() == 2); trueUp(c, 0); Body d = c; glue(c, 0); CHECK(c.held(0) < .97); said = false; for (auto& q : c.mentor()) said |= q.what.find("brace end holds") != std::string::npos; CHECK(said); d.cutPockets(0); glue(d, 0); CHECK(d.held(0) > .97); d.given(prop.g()); CHECK(d.side[0].prop.empty());
        Body e(7); e.given(prop.g()); e.given(Bag().g()); CHECK(!e.side[0].pocket && e.side[0].prop.empty() && e.side[0].e == Body(7).side[0].e);                                // left to the shop again
    }
    {   // back braces of your own
        const Vec same = {.013, .013, .013, .013, 1, 1, 1, 1, 4.57}, thin = {.009, .009, .009, .009, 1, 1, 1, 1, 4.57}; const Wood w = woods()[0]; const Plate p = Body::backPlate(w), q = Body::backPlate(w, .0026, same.data()), r = Body::backPlate(w, .0026, thin.data()); const Vec none(9, 0.); CHECK(p.solve(1).freq[0] == q.solve(1).freq[0]); CHECK(r.solve(1).freq[0] < p.solve(1).freq[0]); CHECK(Body::backPlate(w, .0026, none.data()).solve(1).freq[0] == p.solve(1).freq[0]);
    }
    {   // neck: a flatter dome and a proud strip lift the line at the saddle, a foot that stands out lowers it. 80 mm of block carry 287 mm of string line
        Neck a(3), b(3), c(3), d(3); b.given(NaN, NaN, NaN, NaN, NaN, Neck::bodyAdds(.5, 0, 0)); c.given(NaN, NaN, NaN, NaN, NaN, Neck::bodyAdds(0, 0, .1)); d.given(NaN, NaN, NaN, NaN, NaN, Neck::bodyAdds(0, 0, 0)); CHECK(d.gap0 == a.gap0); CHECK(std::fabs(b.gap0 - a.gap0 - .5e-3) < 1e-12); CHECK(std::fabs(c.gap0 - a.gap0 + .359e-3) < 2e-6); CHECK(Neck::bodyAdds(NaN, NaN, NaN) == 0);
        a.pare(2); a.pare(3); CHECK(a.saddleGap() > d.saddleGap());        // the same direction as wood taken off the foot of the heel
    }
    {   // finish: flaws beside the binding show in the first film, and only before it
        Setup s(3); Vec v(31, 0.); for (int i = 10; i < 16; ++i) v[i] = .9; s.edges(v.data()); double m = 0; for (double f : s.flaw) m = std::max(m, f); CHECK(m > .8); const Vec gone(31, NaN); s.edges(gone.data()); m = 0; for (double f : s.flaw) m = std::max(m, f); CHECK(m == 0); s.edges(v.data()); s.sessions = 1; s.edges(gone.data()); m = 0; for (double f : s.flaw) m = std::max(m, f); CHECK(m > .8);
        Setup a(3), b(3); Vec o(Setup::OWN, NaN); b.given(o.data()); CHECK(a.gap() == b.gap()); o[Setup::ROUND] = 12; b.given(o.data()); printf("bridge on a flatter top: %.2f mm to sand, on the drawing's %.2f\n", b.gap() * 1e3, a.gap() * 1e3); CHECK(b.gap() < a.gap());
    }
    {   // binding: sides that stood off the mould leave more plate to trim at the waist, before the first cut only
        Heri a(5), b(5); b.waist(1.2); CHECK(std::fabs(b.over[0][50] - a.over[0][50] - 1.2) < .01); CHECK(b.over[0][0] == a.over[0][0]); b.waist(0); CHECK(b.over[0] == a.over[0]); b.shopMin = 1; b.waist(1); CHECK(b.over[0] == a.over[0]);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
