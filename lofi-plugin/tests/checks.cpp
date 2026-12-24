// Robustness checks for the audio engine. Prints one line per check, exits 1 on any failure.
#include "../src/Params.hpp"
#include <cstdlib>
#include <random>
#include <xmmintrin.h>
using namespace lofi;

static int failures = 0;
static void check(const char* what, bool ok, double value) {
    std::printf("%-58s %s  (%.4g)\n", what, ok ? "ok" : "FAILED", value);
    failures += !ok;
}
struct Rig {
    LofiEngine e;
    float v[kParamCount] = {};
    double sr;
    explicit Rig(double rate) : sr(rate) { for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def; e.setParams(toEngine(v)); e.prepare(sr); e.snap(); }
    void apply() { e.setParams(toEngine(v)); }
    void run(std::vector<float>& l, std::vector<float>& r, size_t at, uint32_t n) { e.process(&l[at], &r[at], &l[at], &r[at], n); }
};
static double peak(const std::vector<float>& x, size_t from = 0) { double p = 0; for (size_t i = from; i < x.size(); ++i) p = std::isfinite(x[i]) ? std::max(p, double(std::fabs(x[i]))) : 1e9; return p; }

int main() {
    _mm_setcsr(_mm_getcsr() | 0x8040);
    std::mt19937 g(7);
    std::uniform_real_distribution<float> U(0.f, 1.f);

    for (double sr : {44100.0, 48000.0, 96000.0, 192000.0}) {          // random automation of every control
        Rig q(sr);
        double worst = 0;
        std::vector<float> l(256), r(256);
        double ph = 0;
        for (int b = 0; b < int(20 * sr / 256); ++b) {
            for (int k = 0; k < 2; ++k) { const uint32_t i = uint32_t(U(g) * kPresetParams) % kPresetParams; q.v[i] = i == pOutput ? 0.f : kParams[i].min + U(g) * (kParams[i].max - kParams[i].min); }
            if (kParams[pMode].kind == Kind::Mode) q.v[pMode] = std::round(q.v[pMode]);
            q.apply();
            const float a = U(g) < .1f ? 1.f : .2f;
            for (int i = 0; i < 256; ++i) { ph += 2 * kPi * 110 / sr; l[size_t(i)] = a * float(std::sin(ph)) + .02f * (U(g) - .5f); r[size_t(i)] = l[size_t(i)]; }
            q.run(l, r, 0, 256);
            worst = std::max({worst, peak(l), peak(r)});
        }
        char nm[80];
        std::snprintf(nm, sizeof nm, "random automation, %.0f Hz: peak stays below +12 dBFS", sr);
        check(nm, worst < 4.0, worst);
    }
    {   // damaged or huge input must not stick
        Rig q(48000);
        q.v[pVinylOn] = 0; q.v[pRockOn] = 1; q.v[pBowed] = 60; q.apply(); q.e.snap();
        std::vector<float> l(48000 * 6), r(l.size());
        for (size_t i = 0; i < 48000; ++i) l[i] = r[i] = 1000.f * (U(g) - .5f);
        l[24000] = NAN; r[24001] = INFINITY; l[24010] = -INFINITY;
        for (size_t i = 0; i < l.size(); i += 480) q.run(l, r, i, 480);
        check("recovers from +54 dBFS, NaN and infinity", peak(l, 48000 * 5) < 0.05 && peak(r, 48000 * 5) < 0.05, std::max(peak(l, 48000 * 5), peak(r, 48000 * 5)));
    }
    {   // silence in, silence out (vinyl noise off)
        Rig q(48000);
        q.v[pVinylOn] = 0; q.v[pRockOn] = 1; q.v[pBowed] = 100; q.v[pSpace] = 100; q.apply(); q.e.snap();
        std::vector<float> l(48000 * 4), r(l.size());
        for (size_t i = 0; i < l.size(); i += 512) q.run(l, r, i, uint32_t(std::min<size_t>(512, l.size() - i)));
        check("silence stays silent with every Rockman stage up", peak(l) < 1e-5, peak(l));
    }
    {   // hiss: a -80 dBFS noise floor through full sustain and default drive
        Rig q(48000);
        q.v[pVinylOn] = 0; q.v[pRockOn] = 1; q.v[pSustain] = 100; q.apply(); q.e.snap();
        std::vector<float> l(48000 * 4), r(l.size());
        double s = 0;
        for (auto& x : l) x = 1.73e-4f * (2 * U(g) - 1);
        r = l;
        for (size_t i = 0; i < l.size(); i += 512) q.run(l, r, i, uint32_t(std::min<size_t>(512, l.size() - i)));
        for (size_t i = 96000; i < l.size(); ++i) s += double(l[i]) * l[i];
        const double db = 10 * std::log10(s / double(l.size() - 96000) + 1e-30);
        check("-80 dBFS hiss at full sustain comes out below -45 dBFS", db < -45, db);
    }
    for (uint32_t sw : {uint32_t(pBypass), uint32_t(pRockOn), uint32_t(pLowpassOn), uint32_t(pPhoneOn), uint32_t(pWarmthOn), uint32_t(pMode), uint32_t(pDrop), uint32_t(pTape)}) {
        Rig q(48000);                                                   // switches must not click: look above 8 kHz on a low note
        q.v[pVinylOn] = 0; q.v[pRoomOn] = 0; q.v[pRockOn] = sw == pMode || sw == pDrop; q.v[pDrive] = 10; q.apply();
        Biquad hp[4]; for (auto& h : hp) h.highpass(48000, 8000, 0.7071);
        std::vector<float> l(48000 * 4), r;
        for (size_t i = 0; i < l.size(); ++i) l[i] = .15f * float(std::sin(2 * kPi * 98 * double(i) / 48000));
        r = l;
        double burst = 0, steady = 0;
        for (size_t i = 0, b = 0; i < l.size(); i += 480, ++b) {
            if (b >= 100 && b % 50 == 0) { q.v[sw] = q.v[sw] > (kParams[sw].min + kParams[sw].max) * .5f ? kParams[sw].min : kParams[sw].max; q.apply(); }
            q.run(l, r, i, 480);
            for (size_t k = i; k < i + 480; ++k) { float x = l[k]; for (auto& h : hp) x = h.process(x); const double m = std::fabs(x); if (b >= 100) burst = std::max(burst, m); else if (b > 40) steady = std::max(steady, m); }
        }
        char nm[80];
        std::snprintf(nm, sizeof nm, "switching %s: click above 8 kHz under -50 dBFS", kParams[sw].name);
        check(nm, burst < 0.00316 + 2 * steady, 20 * std::log10(burst + 1e-12));
    }
    std::printf("%d failure(s)\n", failures);
    return failures != 0;
}
