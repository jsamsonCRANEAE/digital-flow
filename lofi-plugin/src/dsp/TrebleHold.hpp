// Keeps a sustained note's treble tied to its body, the way a chain that stays in distortion does.
#pragma once
#include "Primitives.hpp"

namespace lofi {

// Remembers how bright the last attacks were against the 300-1200 Hz body and lets the treble fall
// only (1 - amount) as far from there as it otherwise would. It only ever lifts, by at most kMax dB,
// and it has no absolute target: guitar, notes, Drive and Tone set the brightness, this holds it.
class TrebleHold {
public:
    static constexpr float kHz = 2200.f, kMax = 18.f, kHeard = 4200.f;

    void prepare(double sr) {
        hp.highpass(sr, kHz, 0.7); det.highpass(sr, kHeard, 0.7); det2.highpass(sr, kHeard, 0.7); lo.highpass(sr, 300, 0.7); hi.lowpass(sr, 1200, 0.7);
        att = c(sr, 1.5f); rel = c(sr, 12.f);
        const double tick = sr / kTick;
        refUp = c(tick, 4.f); refDown = c(tick, 5000.f); up = c(tick, 15.f); down = c(tick, 3.f); glide = c(sr, 1.f);
        reset();
    }
    void reset() { hp.reset(); det.reset(); det2.reset(); lo.reset(); hi.reset(); eT = eB = 0.f; ref = kNone; lift = 0.f; gain = target = 1.f; n = 0; }

    float process(float x, float amount) {
        if (amount <= 0.f) {                               // switched off: glide out, then cost nothing
            if (gain < 1.0005f) { if (gain != 1.f || ref != kNone) reset(); return x; }
            amount = 0.f;
        }
        const float t = hp.process(x), aT = std::fabs(det2.process(det.process(x))),     // steep and high, or the body leaks in
                     aB = std::fabs(hi.process(lo.process(x)));
        eT += (aT > eT ? att : rel) * (aT - eT);
        eB += (aB > eB ? att : rel) * (aB - eB);
        if (--n <= 0) {
            n = kTick;
            float want = 0.f;
            if (eB > 1e-4f) {                              // under that nobody is playing: let go
                const float r = gainToDb(eT + 1e-7f) - gainToDb(eB);
                if (ref == kNone) ref = r;
                ref += (r > ref ? refUp : refDown) * (r - ref);
                want = clampf(amount * (ref - r), 0.f, kMax);
            }
            lift += (want > lift ? up : down) * (want - lift);
            target = dbToGain(lift);
        }
        gain += glide * (target - gain);
        return x + (gain - 1.f) * t;
    }

private:
    static constexpr int kTick = 16;
    static constexpr float kNone = -999.f;
    static float c(double rate, float ms) { return 1.f - std::exp(-1.f / float(rate * ms * 0.001)); }
    Biquad hp, det, det2, lo, hi;
    float att = 0, rel = 0, refUp = 0, refDown = 0, up = 0, down = 0, glide = 0;
    float eT = 0, eB = 0, ref = kNone, lift = 0, gain = 1, target = 1;
    int n = 0;
};

} // namespace lofi
