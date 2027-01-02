// Robustness checks for the audio engine. Prints one line per check, exits 1 on any failure.
#include "../src/Params.hpp"
#include "../src/Dice.hpp"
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
            for (uint32_t i = kGrain; i <= pGrainFreeze; ++i) if (U(g) < .1f) q.v[i] = kParams[i].min + U(g) * (kParams[i].max - kParams[i].min);
            for (uint32_t i = kPedal; i < kPedal + kPedalCount; ++i) if (U(g) < .1f) q.v[i] = kParams[i].min + U(g) * (kParams[i].max - kParams[i].min);
            for (uint32_t i = kPlay; i < kPlay + kPlayCount; ++i) if (U(g) < .1f) q.v[i] = kParams[i].min + U(g) * (kParams[i].max - kParams[i].min);
            if (b % 40 == 0) { q.v[pVoice] = std::floor(U(g) * float(kVoiceCount)); for (uint32_t i = pGuitar0; i <= pGuitar7; ++i) q.v[i] = kParams[i].min + U(g) * (kParams[i].max - kParams[i].min); }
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
    for (uint32_t sw : {uint32_t(pBypass), uint32_t(pRockOn), uint32_t(pLowpassOn), uint32_t(pPhoneOn), uint32_t(pWarmthOn), uint32_t(pMode), uint32_t(pDrop), uint32_t(pTape), uint32_t(pVoice), uint32_t(pGuitar0), uint32_t(pTouch), uint32_t(pDouble), uint32_t(pEcho), uint32_t(pEchoTime)}) {
        Rig q(48000);                                                   // switches must not click: look above 8 kHz on a low note
        q.v[pVinylOn] = 0; q.v[pRoomOn] = 0; q.v[pRockOn] = sw == pMode || sw == pDrop || sw == pVoice || sw == pGuitar0 || sw >= pTouch; if (sw == pEchoTime) q.v[pEcho] = 60; q.v[pDrive] = 10; q.apply();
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
    for (float drop : {0.f, 5.f, 7.f}) {   // matching: a quieter, duller guitar must be pulled back towards the same guitar at full level
        float res[2][8] = {};
        for (int k = 0; k < 2; ++k) {
            Rig q(48000);
            q.v[pVinylOn] = 0; q.v[pRockOn] = 1; q.v[pDrop] = drop; q.apply(); q.e.snap();
            Biquad dull; dull.highshelf(48000, 1500, -10);
            q.e.guitarEar().start();
            std::vector<float> l(48000 * 16), r;
            for (size_t i = 0; i < l.size(); ++i) {
                const double t = std::fmod(double(i) / 48000, 0.5), f = 110 * std::pow(2.0, double((i / 24000) % 7) / 6);
                double x = 0;
                for (int h = 1; h < 60; ++h) x += std::sin(2 * kPi * f * h * t) * std::exp(-t * (2 + 0.2 * h)) / h;   // up to 13 kHz, so there is treble to cut
                l[i] = .1f * float(x);
                if (k) l[i] = .1778f * dull.process(l[i]);
            }
            r = l;
            for (size_t i = 0; i < l.size(); i += 480) q.run(l, r, i, 480);
            if (q.e.guitarEar().progress < 1.f || q.e.guitarEar().active) check("guitar matching finishes", false, q.e.guitarEar().progress);
            for (int i = 0; i < 8; ++i) res[k][i] = q.e.guitarEar().result[i];
        }
        const float level = res[1][0] - res[0][0], tilt = (res[1][6] - res[1][2]) - (res[0][6] - res[0][2]);
        char nm[80];
        std::snprintf(nm, sizeof nm, "matching at Drop %.0f: 15 dB quieter gets 12 to 20 dB back", double(drop));
        check(nm, level > 12 && level < 20, level);
        std::snprintf(nm, sizeof nm, "matching at Drop %.0f: 10 dB duller gets 4 to 10 dB back", double(drop));
        check(nm, tilt > 4 && tilt < 10, tilt);
    }
    {   // reset (a DAW does it whenever playback starts) must give the same sound as a freshly loaded plugin
        std::vector<float> l[2], r[2];
        for (int k = 0; k < 2; ++k) {
            Rig q(48000);
            q.v[pVinylOn] = 0; q.v[pWowOn] = 0; q.v[pRockOn] = 1; q.v[pBowed] = 30; q.apply(); q.e.snap();
            if (k) {
                std::vector<float> a(48000 * 3), b;
                for (size_t i = 0; i < a.size(); ++i) a[i] = .2f * float(std::sin(2 * kPi * 147 * double(i) / 48000)) + .1f * (U(g) - .5f);
                b = a;
                for (size_t i = 0; i < a.size(); i += 480) q.run(a, b, i, 480);
                q.e.reset(); q.apply(); q.e.snap();
            }
            l[k].resize(48000 * 4);
            for (size_t i = 0; i < l[k].size(); ++i) { const double t = std::fmod(double(i) / 48000, 0.5); l[k][i] = .15f * float(std::sin(2 * kPi * 196 * t) * std::exp(-3 * t)); }
            r[k] = l[k];
            for (size_t i = 0; i < l[k].size(); i += 480) q.run(l[k], r[k], i, 480);
        }
        double d = 0, e = 1e-20;
        for (size_t i = 0; i < l[0].size(); ++i) { d += std::pow(l[0][i] - l[1][i], 2) + std::pow(r[0][i] - r[1][i], 2); e += std::pow(l[0][i], 2) + std::pow(r[0][i], 2); }
        const double db = 10 * std::log10(d / e + 1e-30);
        check("same sound after a reset as when freshly loaded", db < -70, db);
    }
    for (int mode = 0; mode < 2; ++mode) {   // a DAW may set the sample rate, parameters and state in any order, and more than once
        std::vector<float> l[2], r[2];
        for (int k = 0; k < 2; ++k) {
            float v[kParamCount];
            for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def;
            LofiEngine e;
            if (k) { e.prepare(mode ? 96000 : 44100); e.setParams(toEngine(v)); e.snap(); std::vector<float> z(4800, .01f), y = z; e.process(z.data(), y.data(), z.data(), y.data(), 4800); e.prepare(48000); e.setParams(toEngine(v)); e.snap(); }
            v[pVinylOn] = 0; v[pRockOn] = 1; v[pVoice] = 2; v[pDrive] = 80; v[pTone] = 70;
            if (!k) { e.setParams(toEngine(v)); e.prepare(48000); }
            e.setParams(toEngine(v)); e.reset(); e.snap();
            l[k].resize(48000 * 4);
            for (size_t i = 0; i < l[k].size(); ++i) { const double t = std::fmod(double(i) / 48000, 0.5); l[k][i] = .15f * float(std::sin(2 * kPi * 196 * t) * std::exp(-3 * t)); }
            r[k] = l[k];
            for (size_t i = 0; i < l[k].size(); i += 480) e.process(&l[k][i], &r[k][i], &l[k][i], &r[k][i], 480);
        }
        double d = 0, e = 1e-20;
        for (size_t i = 0; i < l[0].size(); ++i) { d += std::pow(l[0][i] - l[1][i], 2) + std::pow(r[0][i] - r[1][i], 2); e += std::pow(l[0][i], 2) + std::pow(r[0][i], 2); }
        const double db = 10 * std::log10(d / e + 1e-30);
        check(mode ? "start-up order and 96 to 48 kHz do not change the sound" : "start-up order and 44.1 to 48 kHz do not change the sound", db < -90, db);
    }
    for (int k = 0; k < 4; ++k) {   // the dry signal, bypass and the wet attack must all be late by exactly what the host is told
        Rig q(48000);
        for (uint32_t i : {uint32_t(pLowpassOn), uint32_t(pWarmthOn), uint32_t(pRoomOn), uint32_t(pWowOn), uint32_t(pVinylOn)}) q.v[i] = 0;
        q.v[pRockOn] = k != 2; q.v[pMix] = k == 3 ? 100 : 0; q.v[pDrop] = 7; q.v[pBypass] = k == 1; q.v[pSpace] = q.v[pChorus] = 0;
        auto e = toEngine(q.v); e.rock.lag = true; q.e.setParams(e); q.e.snap();
        const int late = q.e.latency();
        std::vector<float> l(48000), r;
        for (size_t i = 24000; i < l.size(); ++i) { const double t = double(i - 24000) / 48000; l[i] = .2f * float(std::sin(2 * kPi * 330 * t) * std::exp(-9 * t)); }
        const std::vector<float> in = l; r = l;
        for (size_t i = 0; i < l.size(); i += 480) q.run(l, r, i, 480);
        if (k < 3) {
            double d = 0;
            for (size_t i = size_t(late); i < l.size(); ++i) d = std::max(d, double(std::fabs(l[i] - in[i - size_t(late)])));
            check(k == 0 ? "dry side of Mix lines up with the reported delay" : k == 1 ? "bypass lines up with the reported delay" : "Rockman switched off lines up with the reported delay", d < 1e-5 && late > 100, d);
        } else {
            double pk = peak(l), at = 0;
            for (size_t i = 24000; i < l.size(); ++i) if (std::fabs(l[i]) > .35 * pk) { at = (double(i) - 24000 - late) / 48; break; }
            check("a picked note arrives within 3 ms of the reported delay", std::fabs(at) < 3, at);
        }
    }
    {   // the reported delay may only change when Drop goes to or from 0, or Rockman is first used
        LagRule g2; float v[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def;
        bool ok = !g2.update(v);
        v[pRockOn] = 1; ok = ok && g2.update(v); v[pRockOn] = 0; ok = ok && g2.update(v); v[pRockOn] = 1; ok = ok && g2.update(v);
        v[pDrop] = 0; ok = ok && !g2.update(v); v[pWhammy] = -3; ok = ok && g2.update(v); v[pWhammy] = 0; ok = ok && g2.update(v);
        check("switching Rockman or the whammy back and forth keeps the delay", ok, ok);
    }
    {   // tuner
        double worst = 0;
        for (double f : {55.0, 82.41, 110.0, 146.83, 196.0, 246.94, 329.63}) {
            Rig q(48000); q.e.tuning = true;
            std::vector<float> l(72000), r;
            for (size_t i = 0; i < l.size(); ++i) { const double t = double(i) / 48000; double x = 0; for (int h = 1; h < 10; ++h) x += std::sin(2 * kPi * f * h * t) * std::exp(-t * h) / h; l[i] = .1f * float(x); }
            r = l;
            for (size_t i = 0; i < l.size(); i += 480) q.run(l, r, i, 480);
            worst = std::max(worst, std::fabs(1200 * std::log2(std::max(1.0, double(q.e.tuner.hz)) / f)));
        }
        check("tuner is within 2 cents from A1 to E4", worst < 2, worst);
    }
    for (double sr : {44100.0, 48000.0, 96000.0, 192000.0}) {          // the pedals on a string that is played for 2 s, then stopped dead
        const int n = int(3.5 * sr), stop = int(2 * sr);
        const auto play = [&](float bu, float gh, float gl, float in, float sw = 0) {
            LofiEngine e; std::vector<float> x(size_t(n), 0.f), a(x), b(x);
            for (int i = 0; i < stop; ++i) { const double t = i / sr, k = std::fmod(t, 0.5); x[size_t(i)] = in * float(std::exp(-3 * k) * (std::sin(2 * kPi * 110 * t) + .5 * std::sin(2 * kPi * 220 * t) + .3 * std::sin(2 * kPi * 554 * t))); }
            float v[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def;
            for (uint32_t i = 0; i < kPresetParams; ++i) v[i] = kPresets[6].v[i];
            v[pSpace] = 0; v[pBurst] = bu; v[pGhost] = gh; v[pGlue] = gl; v[pSwell] = sw;
            e.setParams(toEngine(v)); e.prepare(sr); e.setParams(toEngine(v)); e.snap(); e.process(x.data(), x.data(), a.data(), b.data(), uint32_t(n)); return a;
        };
        const auto rms = [&](const std::vector<float>& a, double t0, double t1) { double q = 0; int c = 0; for (int i = int(t0 * sr); i < int(t1 * sr); ++i, ++c) q += double(a[size_t(i)]) * a[size_t(i)]; return 10 * std::log10(q / c + 1e-15); };
        const auto dry = play(0, 0, 0, .25f), bu = play(80, 0, 0, .25f), gh = play(0, 80, 0, .25f), gl = play(0, 0, 80, .25f), quiet = play(80, 80, 80, 0.f);
        char t[96];
        const double shut = rms(bu, 2.4, 2.9) - rms(bu, 1, 2); std::snprintf(t, sizeof t, "Burst shuts when the string stops, %.0f Hz (dB)", sr); check(t, shut < -45, shut);
        const double said = rms(gh, 2.2, 2.6) - rms(dry, 2.2, 2.6); std::snprintf(t, sizeof t, "Ghost speaks after the string stops, %.0f Hz (dB more)", sr); check(t, said > 10, said);
        const double loud = rms(gl, 1, 2) - rms(dry, 1, 2); std::snprintf(t, sizeof t, "Glue keeps the volume, %.0f Hz (dB)", sr); check(t, std::fabs(loud) < 3.5, loud);
        const auto sw = play(0, 0, 0, .25f, 1);
        const double pick = rms(sw, 1.005, 1.045) - rms(dry, 1.005, 1.045), held = rms(sw, 1.30, 1.48) - rms(dry, 1.30, 1.48);
        std::snprintf(t, sizeof t, "Swell takes the attack off, %.0f Hz (dB)", sr); check(t, pick < -10, pick);
        std::snprintf(t, sizeof t, "Swell lets the note through, %.0f Hz (dB)", sr); check(t, std::fabs(held) < 4, held);
        const double hush = rms(quiet, 0, 3.4); std::snprintf(t, sizeof t, "pedals add nothing to silence, %.0f Hz (dB)", sr); check(t, hush < -90, hush);
    }
    for (double sr : {44100.0, 48000.0, 96000.0}) {                    // Drop on ringing strings: how much sound lands where no overtone belongs
        const auto stray = [&](std::initializer_list<double> notes) {
            const int n = int(2.6 * sr); std::vector<float> x(size_t(n), 0.f); const double down = std::exp2(-7.0 / 12);
            int id = 0;
            for (double f0 : notes) for (int h = 1; h < 24; ++h) { const double fh = f0 * h; if (fh > 5000) break; const double ph = 1.7 * ++id; for (int i = 0; i < n; ++i) { const double t = i / sr; x[size_t(i)] += float(0.15 * std::pow(h, -1.1) * std::exp(-t * (.5 + .25 * h)) * std::sin(2 * kPi * fh * t + ph)); } }
            DropShifter d; d.prepare(sr); d.setSemitones(-7, true); for (auto& v : x) v = d.process(v);
            FftR f; const int N = sr > 50000 ? 262144 : 131072; f.init(N); std::vector<float> w(size_t(N), 0.f), re(size_t(N / 2 + 1)), im(re); const int a = int(.3 * sr), L = std::min(N, n - a);
            for (int i = 0; i < L; ++i) { const double p = 2 * kPi * i / (L - 1); w[size_t(i)] = x[size_t(a + i)] * float(.42 - .5 * std::cos(p) + .08 * std::cos(2 * p)); }
            f.forward(w.data(), re.data(), im.data());
            double in = 1e-20, out = 1e-20;
            for (int k = int(40 * N / sr); k < int(3000 * N / sr); ++k) { const double hz = k * sr / N, e = double(re[size_t(k)]) * re[size_t(k)] + double(im[size_t(k)]) * im[size_t(k)]; bool own = false; for (double f0 : notes) { const double q = hz / (f0 * down); own = own || (q > .5 && std::fabs(q - std::round(q)) * f0 * down < std::max(2.5, .004 * hz)); } (own ? in : out) += e; }
            return 10 * std::log10(out / in);
        };
        char t[96];
        const double one = stray({82.41}), third = stray({82.41, 98.0}), chord = stray({82.41, 123.47, 164.81, 207.65});
        std::snprintf(t, sizeof t, "Drop: a low E stays clean, %.0f Hz (dB)", sr); check(t, one < -40, one);
        std::snprintf(t, sizeof t, "Drop: low E and G stay apart, %.0f Hz (dB)", sr); check(t, third < -25, third);
        std::snprintf(t, sizeof t, "Drop: a low chord stays clean, %.0f Hz (dB)", sr); check(t, chord < -28, chord);
    }
    for (double sr : {44100.0, 48000.0, 192000.0}) {                   // the granular cloud, fed a steady tone
        const auto cloud = [&](GrainSettings p, double secs, double stopAt, double freezeAt, std::vector<float>& l, std::vector<float>& r, double hz = 330) {
            Grains c; c.prepare(sr); const int n = int(secs * sr); l.assign(size_t(n), 0.f); r = l;
            for (int i = 0; i < n; ++i) { p.freeze = i / sr >= freezeAt; c.process(i / sr < stopAt ? .2f * float(std::sin(2 * kPi * hz * i / sr)) * std::min(1.f, float(i) / float(.02 * sr)) * std::min(1.f, std::max(0.f, float((stopAt * sr - i) / (.02 * sr)))) : 0.f, p, p.amount, l[size_t(i)], r[size_t(i)]); }
        };
        const auto rms = [&](const std::vector<float>& a, double t0, double t1) { double q = 0; int c = 0; for (int i = int(t0 * sr); i < int(t1 * sr); ++i, ++c) q += double(a[size_t(i)]) * a[size_t(i)]; return 10 * std::log10(q / c + 1e-15); };
        const auto tone = [&](const std::vector<float>& a, double hz, double t0, double t1) { double re = 0, im = 0, w = 0; for (int i = int(t0 * sr); i < int(t1 * sr); ++i) { const double k = .5 - .5 * std::cos(2 * kPi * (i - t0 * sr) / ((t1 - t0) * sr)); re += k * a[size_t(i)] * std::cos(2 * kPi * hz * i / sr); im += k * a[size_t(i)] * std::sin(2 * kPi * hz * i / sr); w += k; } return 20 * std::log10(2 * std::hypot(re, im) / w + 1e-9); };
        std::vector<float> l, r; char t[96]; GrainSettings p; p.amount = 1;
        double lo = 1e9, hi = -1e9;
        for (float rate : {6.f, 15.f, 50.f}) for (float ms : {60.f, 200.f, 600.f}) for (float sc : {0.f, .5f, 1.f}) { if (rate * ms < 900) continue; p.rate = rate; p.ms = ms; p.scatter = sc; cloud(p, 5, 9, 9, l, r); const double q = rms(l, 2.5, 5) + 16.99; lo = std::min(lo, q); hi = std::max(hi, q); }
        std::snprintf(t, sizeof t, "grains: quietest and loudest setting, %.0f Hz (dB)", sr); check(t, lo > -9 && hi < 9, lo); check("   loudest", hi < 9, hi);
        p = GrainSettings(); p.amount = 1; p.rate = 20; p.ms = 150; p.scatter = 0; p.semis = 12; cloud(p, 4, 9, 9, l, r);
        const auto around = [&](double hz) { double e = 0; for (int k = -30; k <= 30; ++k) e += std::pow(10.0, tone(l, hz + 1.5 * k, 2, 4) / 10); return 10 * std::log10(e); };      // grains spread a tone into a cluster
        const double oct = around(660) - around(330); std::snprintf(t, sizeof t, "grains an octave up, %.0f Hz (dB over the original)", sr); check(t, oct > 30, oct);
        p.semis = 0; p.scatter = .5f; cloud(p, 9, 3, 2.9, l, r); const double held = rms(l, 7, 9) - rms(l, 2, 2.8); std::snprintf(t, sizeof t, "frozen grains keep sounding, %.0f Hz (dB)", sr); check(t, std::fabs(held) < 4, held);
        cloud(p, 9, 3, 99, l, r); const double gone = rms(l, 6, 9); std::snprintf(t, sizeof t, "without freeze they end with the playing, %.0f Hz (dB)", sr); check(t, gone < -90, gone);
        double click = 0;                                              // a smooth tone has no corners: any jump is the engine's own
        for (float back : {0.f, 1.f}) for (float st : {-12.f, 0.f, 12.f}) { p.semis = st; p.reverse = back; p.rate = 30; p.ms = 90; p.scatter = 1; cloud(p, 6, 9, 3, l, r, 110); for (size_t i = 2; i < l.size(); ++i) click = std::max(click, std::fabs(double(l[i]) - 2 * l[i - 1] + l[i - 2]) * sr * sr / (48000.0 * 48000.0)); }
        std::snprintf(t, sizeof t, "grains: sharpest corner, %.0f Hz", sr); check(t, click < 0.01, click);
    }
    for (double sr : {44100.0, 48000.0, 96000.0}) {                    // Drift: every overtone's pitch wanders, and not together
        const auto wander = [&](float on, double& cents, double& together) {
            const int n = int(9 * sr); const double f[2] = {440, 1210}, down = std::exp2(-7.0 / 12); LofiEngine e; std::vector<float> x(size_t(n), 0.f), a(x), b(x);
            for (int i = 0; i < n; ++i) x[size_t(i)] = .05f * float(std::sin(2 * kPi * f[0] * i / sr) + std::sin(2 * kPi * f[1] * i / sr));
            float v[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def;
            for (uint32_t i = 0; i < kPresetParams; ++i) v[i] = kPresets[6].v[i];
            v[pSpace] = v[pChorus] = v[pOvertones] = v[pDrive] = 0; v[pDrift] = on;
            e.setParams(toEngine(v)); e.prepare(sr); e.setParams(toEngine(v)); e.snap(); e.process(x.data(), x.data(), a.data(), b.data(), uint32_t(n));
            const int hop = int(.05 * sr); std::vector<double> c[2];
            for (int q = 0; q < 2; ++q) {                              // phase of each partial every 50 ms
                double last = 0; bool first = true;
                for (int s0 = int(sr); s0 + 2 * hop < n; s0 += hop) {
                    double re = 0, im = 0; for (int i = 0; i < 2 * hop; ++i) { const double w = .5 - .5 * std::cos(kPi * i / hop), p = 2 * kPi * f[q] * down * (s0 + i) / sr; re += w * a[size_t(s0 + i)] * std::cos(p); im -= w * a[size_t(s0 + i)] * std::sin(p); }
                    const double ph = std::atan2(im, re); if (!first) { double d = ph - last; d -= 2 * kPi * std::round(d / (2 * kPi)); c[q].push_back(1200 * std::log2(1 + d / (2 * kPi * .05 * f[q] * down))); } last = ph; first = false;
                }
            }
            double m[2] = {}, s[2] = {}, r = 0; const size_t k = c[0].size(); for (int q = 0; q < 2; ++q) { for (double u : c[q]) m[q] += u / double(k); for (double u : c[q]) s[q] += (u - m[q]) * (u - m[q]) / double(k); }
            for (size_t i = 0; i < k; ++i) r += (c[0][i] - m[0]) * (c[1][i] - m[1]) / double(k);
            cents = std::sqrt((s[0] + s[1]) / 2); together = r / std::sqrt(s[0] * s[1]);
        };
        char t[96]; double off, on, tOff, tOn; wander(0, off, tOff); wander(1, on, tOn);
        std::snprintf(t, sizeof t, "Drift moves the pitch, %.0f Hz (cents)", sr); check(t, on > off + 1.5 && on < 14, on);
        std::snprintf(t, sizeof t, "Drift moves overtones apart, %.0f Hz (correlation)", sr); check(t, std::fabs(tOn) < 0.5, tOn);
        std::snprintf(t, sizeof t, "pitch stays put without it, %.0f Hz (cents)", sr); check(t, off < 4, off);
    }
    {   // Ear candy: silent when off, as loud at every sample rate, in tune, never over full scale, and gone when the playing is
        const auto guitar = [](double sr, double secs, std::vector<double> hz) {       // a note every half second, strings stopped at 3 s
            std::vector<float> x(size_t(sr * secs)); for (int n = 0; n < 6; ++n) { const size_t s0 = size_t(sr * 0.5 * n); const double f = hz[size_t(n) % hz.size()]; for (size_t i = s0; i < std::min(size_t(sr * 3), s0 + size_t(sr * 0.5)); ++i) { const double t = double(i - s0) / sr; double v = 0; for (int h = 1; h < 9; ++h) v += std::sin(2 * lofi::kPi * f * h * t + h) * std::exp(-t * (1 + h)) / h; x[i] = float(0.25 * v * std::min(1.0, t / 0.001) * std::min(1.0, (0.5 - t) / 0.01)); } } return x; };
        const char* names[] = {"Halo", "Glitter", "Whisper", "Tape Stop", "Stutter", "Droplets", "Climb", "Glass", "Talk"};
        double level[9][3] = {}; int q = 0;
        for (double sr : {44100., 48000., 96000.}) {
            char t[90]; const auto x = guitar(sr, 9, {196, 220, 246.94});
            const auto play = [&](lofi::CandySettings p, std::vector<float>& wet, float& peak) { lofi::Candy c; c.prepare(sr); c.set(p); c.snap(); wet.assign(x.size(), 0.f); peak = 0; bool ok = true; for (size_t i = 0; i < x.size(); ++i) { float l = x[i], r = l; c.process(l, r, x[i]); ok = ok && std::isfinite(l + r); peak = std::max(peak, std::max(std::fabs(l), std::fabs(r))); wet[i] = 0.5f * (l + r) - x[i]; } return ok; };
            const auto rms = [&](const std::vector<float>& v, double a, double b) { double s = 0; for (size_t i = size_t(a * sr); i < size_t(b * sr); ++i) s += double(v[i]) * v[i]; return 10 * std::log10(s / ((b - a) * sr) + 1e-14); };
            std::vector<float> w; float peak = 0; play({}, w, peak); bool same = true; for (float v : w) same = same && v == 0.f; std::snprintf(t, sizeof t, "candy off changes nothing, %.0f Hz", sr); check(t, same, 0);
            bool ok = true; double tail = -200;
            for (int k = 0; k < 9; ++k) { lofi::CandySettings p; p.amount[k] = .5f; ok = ok && play(p, w, peak); level[k][q] = rms(w, 0, 4) - rms(x, 0, 3); tail = std::max(tail, rms(w, 8.5, 9)); }
            std::snprintf(t, sizeof t, "candy is finite, %.0f Hz", sr); check(t, ok, 0); std::snprintf(t, sizeof t, "candy dies away, 5.5 s after the last note, %.0f Hz (dB)", sr); check(t, tail < -60, tail);
            lofi::CandySettings all; for (float& v : all.amount) v = 1.f; play(all, w, peak); std::snprintf(t, sizeof t, "candy, all nine full: peak, %.0f Hz", sr); check(t, peak < 1.0, peak);
            {   // one repeated A: every bell has to be an A
                const auto a = guitar(sr, 4, {220}); lofi::Candy c; c.prepare(sr); lofi::CandySettings p; p.amount[lofi::Candy::kGlitter] = .5f; c.set(p); c.snap(); std::vector<float> g(a.size()); for (size_t i = 0; i < a.size(); ++i) { float l = a[i], r = l; c.process(l, r, a[i]); g[i] = 0.5f * (l + r) - a[i]; }
                double best = 0, at = 0; for (double f = 1300; f < 5300; f *= 1.0006) { double cc = 0, ss = 0; const double st = 2 * lofi::kPi * f / sr; for (size_t i = 0; i < g.size(); i += 3) { cc += g[i] * std::cos(st * double(i)); ss += g[i] * std::sin(st * double(i)); } const double m = cc * cc + ss * ss; if (m > best) { best = m; at = f; } }
                const double cents = 1200 * std::remainder(std::log2(at / 220), 1.0); std::snprintf(t, sizeof t, "Glitter's bells are in tune, %.0f Hz (cents)", sr); check(t, std::fabs(cents) < 12, cents);
            }
            {   // turned off in the middle of a tail
                lofi::Candy c; c.prepare(sr); lofi::CandySettings p; p.amount[0] = p.amount[7] = .8f; c.set(p); c.snap(); double jump = 0, usual = 0; float last = 0, last2 = 0; const size_t cut = size_t(sr * 2.6);
                for (size_t i = 0; i < size_t(sr * 3.5); ++i) { if (i == cut) { p.amount[0] = p.amount[7] = 0; c.set(p); } float l = x[i], r = l; c.process(l, r, x[i]); const float v = l - x[i], d = std::fabs(v - 2 * last + last2); last2 = last; last = v; if (i > cut) jump = std::max(jump, double(d)); else if (i > sr) usual = std::max(usual, double(d)); }
                std::snprintf(t, sizeof t, "candy switches off without a click, %.0f Hz (against usual)", sr); check(t, jump < usual * 1.5, jump / usual);
            }
            ++q;
        }
        double off = 0; for (int k = 0; k < 9; ++k) { if (k == lofi::Candy::kTapeStop || k == lofi::Candy::kStutter) continue; off = std::max(off, std::max(std::fabs(level[k][0] - level[k][1]), std::fabs(level[k][2] - level[k][1]))); } check("candy is as loud at every sample rate (dB off)", off < 3, off);
        for (int k = 0; k < 9; ++k) { char t[90]; std::snprintf(t, sizeof t, "%s at half way, against the guitar (dB)", names[k]); check(t, level[k][1] > -32 && level[k][1] < 1, level[k][1]); }
    }
    {   // Analog and the four-track: nothing when off, overtones where they belong, the same loudness, and no clicks
        const auto sine = [](double sr, double f, float a, double sec, auto&& go) { std::vector<float> o(size_t(sr * sec)); for (size_t i = 0; i < o.size(); ++i) { float l = a * float(std::sin(2 * lofi::kPi * f * double(i) / sr)), r = l; go(l, r); o[i] = l; } return o; };
        const auto part = [](const std::vector<float>& v, double sr, double f) { const size_t n0 = v.size() / 2, N = v.size() - n0; double c = 0, s = 0, w = 0; for (size_t i = 0; i < N; ++i) { const double h = 0.5 - 0.5 * std::cos(2 * lofi::kPi * double(i) / double(N)), p = 2 * lofi::kPi * f * double(i) / sr; c += h * v[n0 + i] * std::cos(p); s += h * v[n0 + i] * std::sin(p); w += h; } return 20 * std::log10(2 * std::sqrt(c * c + s * s) / w + 1e-9); };
        for (double sr : {44100., 48000., 96000.}) {
            char t[90];
            const auto machine = [&](lofi::AnalogSettings q, double f) { lofi::Analog a; a.prepare(sr); q.life = 0; a.set(q); a.snap(); return sine(sr, f, .3f, 1.0, [&](float& l, float& r) { a.process(l, r); }); };
            const auto tube = machine({.6f, 0, 0, 0}, 220), tape = machine({0, .6f, 0, 0}, 220), low = machine({0, 0, .6f, 0}, 82), top = machine({0, 0, .6f, 0}, 660), off = machine({0, 0, 0, 0}, 220), all = machine({1, 1, 1, 0}, 220);
            const double t2 = part(tube, sr, 440) - part(tube, sr, 220), t3 = part(tube, sr, 660) - part(tube, sr, 220); std::snprintf(t, sizeof t, "Tube leads with the 2nd harmonic, %.0f Hz (dB over the 3rd)", sr); check(t, t2 - t3 > 8 && t2 > -30, t2 - t3);
            const double p2 = part(tape, sr, 440), p3 = part(tape, sr, 660); std::snprintf(t, sizeof t, "Tape is odd, %.0f Hz (3rd over 2nd, dB)", sr); check(t, p3 - p2 > 40, p3 - p2);
            const double i1 = part(low, sr, 246) - part(low, sr, 82), i2 = part(top, sr, 1980) - part(top, sr, 660); std::snprintf(t, sizeof t, "Iron works on low notes, %.0f Hz (dB more than high)", sr); check(t, i1 - i2 > 15, i1 - i2);
            const double loud = part(all, sr, 220) - 20 * std::log10(.3); std::snprintf(t, sizeof t, "Analog keeps the volume, all full, %.0f Hz (dB)", sr); check(t, std::fabs(loud) < 2.5, loud);
            bool same = true; for (size_t i = 0; i < off.size(); ++i) same = same && off[i] == .3f * float(std::sin(2 * lofi::kPi * 220 * double(i) / sr)); std::snprintf(t, sizeof t, "Analog at 0 changes nothing, %.0f Hz", sr); check(t, same, 0);
            // the four-track against its service manual
            const auto strip = [&](lofi::FourTrackSettings q, double f, float a) { lofi::FourTrack m; q.on = true; m.prepare(sr); m.set(q); m.snap(); return sine(sr, f, a, 1.2, [&](float& l, float& r) { m.process(l, r); }); };
            lofi::FourTrackSettings q; q.jack = false; q.trim = 0;
            const float most = 1.8f * 1.4142f / lofi::FourTrack::kVolts; const auto edge = strip(q, 1000, most); const double thd = 100 * std::pow(10, (part(edge, sr, 3000) - part(edge, sr, 1000)) / 20); std::snprintf(t, sizeof t, "4-track takes 1.8 V at minimum trim, %.0f Hz (%% distortion)", sr); check(t, thd < 1, thd);
            q.trim = .5f; const auto hot = strip(q, 220, .3125f); const double d3 = part(hot, sr, 660) - part(hot, sr, 220); std::snprintf(t, sizeof t, "4-track clips half a volt at +20 dB, %.0f Hz (3rd, dB)", sr); check(t, d3 > -25 && d3 < -12, d3); 
            {   // ordinary playing stays as loud while the knobs turn; but what the machine squashes has to stay squashed
                double off = 0; for (float tr : {0.f, .3f, .6f, .9f}) for (float e : {-1.f, 0.f, 1.f}) { q.trim = tr; q.low = e; off = std::max(off, std::fabs(part(strip(q, 220, .055f), sr, 220) - 20 * std::log10(.055))); } q.low = 0;
                std::snprintf(t, sizeof t, "4-track keeps ordinary playing level, %.0f Hz (dB off)", sr); check(t, off < 4, off);
                q.trim = .9f; lofi::FourTrack m; q.on = true; m.prepare(sr); m.set(q); m.snap(); double soft = 0, loud = 0; const size_t n = size_t(sr * 8); for (size_t i = 0; i < n; ++i) { const float a = i < n / 2 ? .05f : .2f; float l = a * float(std::sin(2 * lofi::kPi * 220 * double(i) / sr)), r = l; m.process(l, r); if (i > n * 3 / 8 && i < n / 2) soft += double(l) * l; if (i > n * 7 / 8) loud += double(l) * l; }
                const double d = 10 * std::log10(loud / soft); std::snprintf(t, sizeof t, "4-track cranked squashes 12 dB, and it stays squashed, %.0f Hz (dB)", sr); check(t, d < 2, d); q.trim = .5f;
            }
            double worst = 0; for (double f : {100., 1000., 3000., 8000.}) for (double e : {-1., 0., 1.}) { lofi::FourTrack::Tone tone; const double R = sr * 8; tone.set(R, 0.5 + 0.5 * e, 0.5 - 0.5 * e); double c = 0, s = 0; const int N = int(R * 0.1); for (int i = 0; i < 2 * N; ++i) { const double y = double(tone.process(std::sin(2 * lofi::kPi * f * i / R), 1e9, 1e9)); if (i >= N) { c += y * std::cos(2 * lofi::kPi * f * i / R); s += y * std::sin(2 * lofi::kPi * f * i / R); } } worst = std::max(worst, std::fabs(20 * std::log10(2 * std::hypot(c, s) / N * 1.22) - double(lofi::FourTrack::response(f, e, -e, false)))); }
            {   // against its supply, with both knobs up, it must neither leave the supply nor remember the blow for ever
                lofi::FourTrack::Tone tone; const double R = sr * 8; tone.set(R, 1, 1); double top = 0, rest = 0; for (int i = 0; i < int(R * 0.6); ++i) { const double y = std::fabs(double(tone.process(i < int(R * 0.2) ? 40 * std::sin(2 * lofi::kPi * 110 * i / R) : 0., 4, 3.9))); if (i < int(R * 0.2)) top = std::max(top, y); else if (i > int(R * 0.5)) rest = std::max(rest, y); }
                std::snprintf(t, sizeof t, "4-track EQ stage stays inside its supply, %.0f Hz (V)", sr); check(t, top <= 4.0001, top); std::snprintf(t, sizeof t, "and settles afterwards, %.0f Hz (V)", sr); check(t, rest < 0.01, rest);
            }
            std::snprintf(t, sizeof t, "4-track EQ is the circuit's, %.0f Hz (dB off)", sr); check(t, worst < 0.15, worst);
        }
    }
    {   // the Random button: same key, same loudness, no peaks through the top, and never the same sound twice
        dice::Taster taster; dice::Cook cook(11); std::vector<dice::Print> known; const auto never = [] { return false; };
        float from[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) from[i] = kParams[i].def; for (uint32_t i = 0; i < kPresetParams; ++i) from[i] = kPresets[6].v[i];
        from[pDrop] = 4; from[pTape] = -1; from[pGuitar3] = 5;
        double off = 0, peak = -99, close = 99; bool kept = true, valid = true, named = true;
        for (int n = 0; n < 4; ++n) {
            const dice::Roll r = dice::explore(cook, taster, from, known, 2, never); valid = valid && r.ok; named = named && r.name.size() > 4 && r.name.size() < 28;
            kept = kept && r.v[pDrop] == 4 && r.v[pTape] == -1 && r.v[pGuitar3] == 5 && r.v[pWhammy] == 0 && r.v[pBypass] == 0;
            for (uint32_t i = 0; i < kParamCount; ++i) valid = valid && r.v[i] >= kParams[i].min && r.v[i] <= kParams[i].max;
            off = std::max(off, double(r.loud - dice::kLoud)); peak = std::max(peak, double(r.peak)); if (n) close = std::min(close, double(dice::nearest(r.print, known))); known.push_back(r.print);
        }
        check("random: rolls are complete and in range", valid, 0); check("random: drop, tape pitch and guitar match are left alone", kept, 0); check("random: every roll has a name", named, 0);
        check("random: none louder than the presets (dB)", off < 0.6, off); check("random: highest peak (dBFS)", peak < -0.8, peak); check("random: closest to anything known", close > 0.15, close);
        from[pRockOn] = 0; const dice::Roll lone = dice::explore(cook, taster, from, known, 1, never); check("random: Rockman was off, so nothing drops in pitch", lone.v[pDrop] == 0, lone.v[pDrop]);
        from[pRockOn] = 1; from[pOutput] = -9; dice::Roll now; std::copy(from, from + kParamCount, now.v); taster.taste(now, never); const dice::Roll v = dice::vary(cook, taster, from, 2, never); const double d = dice::distance(now.print, v.print);
        check("vary: keeps the loudness it found (dB)", v.ok && std::fabs(v.loud - now.loud) < 2.1, v.loud - now.loud); check("vary: changed, but related", d > 0.02 && d < 1.2, d);
    }
    {   // the fast maths against the real thing
        double e = 0, sn = 0, at = 0, cb = 0;
        for (int i = 0; i < 400000; ++i) {
            const float x = -40.f + 80.f * U(g), t = 20.f * (U(g) - .5f), y = 2.f * U(g) - 1.f, z = 2.f * U(g) - 1.f, q = std::pow(10.f, 12.f * U(g));
            e = std::max(e, std::fabs(double(fastExp2(x)) / std::exp2(double(x)) - 1));
            sn = std::max({sn, std::fabs(double(sinTurn(t)) - std::sin(2 * kPi * double(t))), std::fabs(double(cosTurn(t)) - std::cos(2 * kPi * double(t)))});
            at = std::max(at, std::fabs(double(fastAtan2(y, z)) - std::atan2(double(y), double(z))));
            cb = std::max(cb, std::fabs(double(invCbrt(q)) * std::cbrt(double(q)) - 1));
        }
        check("fast power of two, relative error", e < 1e-6, e);
        check("fast sine and cosine", sn < 1e-6, sn);
        check("fast arctangent", at < 1e-6, at);
        check("fast inverse cube root, relative error", cb < 1e-6, cb);
        check("fast maths survives zero, NaN and huge values", fastAtan2(0, 0) == 0 && std::isfinite(fastExp2(NAN)) && std::isfinite(fastExp2(1e9f)) && fastExp2(-1e9f) >= 0, fastExp2(1e9f));
    }
    for (int len : {256, 512, 1024, 2048, 4096, 8192, 16384, 32768}) {   // the transform against the definition, at every size any sample rate can ask for
        FftR f; f.init(len);
        std::vector<float> x(size_t(len), 0.f), re(size_t(len / 2 + 1)), im(re), y(x);
        for (auto& v : x) v = U(g) - .5f;
        f.forward(x.data(), re.data(), im.data());
        double bad = 0;
        for (int k : {0, 1, 7, len / 8 + 3, len / 4, len / 2 - 1, len / 2}) {
            double a = 0, b = 0;
            for (int i = 0; i < len; ++i) { const double w = 2 * kPi * double((int64_t(i) * k) % len) / len; a += x[size_t(i)] * std::cos(w); b -= x[size_t(i)] * std::sin(w); }
            bad = std::max(bad, std::hypot(a - re[size_t(k)], b - im[size_t(k)]) / std::sqrt(double(len)));
        }
        f.backward(re.data(), im.data(), y.data());
        for (int i = 0; i < len; ++i) bad = std::max(bad, double(std::fabs(x[size_t(i)] - y[size_t(i)])));
        if (bad > 1e-5 || len == 8192) check("transform matches its definition and inverts", bad < 1e-5, bad);
    }
    std::printf("%d failure(s)\n", failures);
    return failures != 0;
}
