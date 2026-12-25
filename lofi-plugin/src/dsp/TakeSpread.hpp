// Width for the direct sound, the way a second take gives it.
//
// On the wide records the side level is the same from the pick to the end of the note and the same for
// soft and hard notes, and it shows no shared detune, so it is neither a reverb nor an LFO chorus.
// Here the side channel is a short, dense, slowly wandering copy of the guitar: four voices inside
// about 20 ms, the first within 4 ms, each drifting on its own random path. It is added to the left
// and taken from the right, so the mono sum is exactly the guitar without it.
#pragma once

#include "Primitives.hpp"

namespace lofi {

class TakeSpread {
public:
    void prepare(double sampleRate) {
        sr = sampleRate;
        line.prepare(int(sr * 0.050) + 4);
        dif[0].prepare(int(sr * 0.00131), 0.5f); dif[1].prepare(int(sr * 0.00293), -0.5f);
        amount.prepare(sr, 40.f); time.prepare(sr / kTick, 60.f);
        hz = -1; reset();
    }
    // level: side against mid, linear (0 = off). lowHz: below this the guitar stays in the middle. ms: spacing of the last voice.
    void set(float level, float lowHz, float ms) {
        amount.set(clampf(level, 0.f, 1.f)); time.set(clampf(ms, 4.f, 40.f));
        if (lowHz != hz) { hz = lowHz; hp.highpass(sr, clampf(lowHz, 20.f, 2000.f), 0.707); }
    }
    void snap() { amount.snap(); time.snap(); tick = 0; steps(true); }
    void reset() {
        line.reset(); hp.reset();
        for (auto& d : dif) d.reset();
        rng = Noise();
        for (int i = 0; i < kVoices; ++i) { from[i] = rng.bi(); to[i] = rng.bi(); ph[i] = float(i) / kVoices; }
        tick = 0; steps(true);
    }
    // The side signal for one sample of the (mono) guitar.
    float process(float x) {
        line.push(dif[1].process(dif[0].process(hp.process(x))));
        const float a = amount.next();
        if (amount.isZero()) return 0.f;
        if (--tick < 0) steps(false);
        float s = 0.f;
        for (int i = 0; i < kVoices; ++i) { pos[i] += inc[i]; s += kGain[i] * line.cubic(pos[i]); }
        return a * s;
    }

private:
    static constexpr int kVoices = 4, kTick = 32;
    static constexpr float kAt[kVoices] = {0.16f, 0.37f, 0.62f, 1.f};          // fractions of the spacing
    static constexpr float kGain[kVoices] = {0.62f, -0.52f, -0.45f, 0.37f};    // squares add up to 1
    static constexpr float kEvery[kVoices] = {1.31f, 1.73f, 1.51f, 2.03f};     // seconds from one resting point of the drift to the next

    double sr = 48000, pos[kVoices] = {}, inc[kVoices] = {};
    float from[kVoices] = {}, to[kVoices] = {}, ph[kVoices] = {}, hz = -1;
    int tick = 0;
    Delay line;
    Allpass dif[2];
    Biquad hp;
    Noise rng;
    Smooth amount, time;

    void steps(bool jump) {
        tick = kTick - 1;
        const float ms = time.next();
        for (int i = 0; i < kVoices; ++i) {
            ph[i] += float(kTick / (sr * kEvery[i]));
            if (ph[i] >= 1.f) { ph[i] -= 1.f; from[i] = to[i]; to[i] = rng.bi(); }
            const float e = ph[i] * ph[i] * (3.f - 2.f * ph[i]);
            const double base = kAt[i] * ms, d = base + std::min(1.0, base * 0.3) * (from[i] + e * (to[i] - from[i]));
            const double want = std::max(1.5, sr * 0.001 * d);
            if (jump) { pos[i] = want; inc[i] = 0; } else inc[i] = (want - pos[i]) / kTick;
        }
    }
};

} // namespace lofi
