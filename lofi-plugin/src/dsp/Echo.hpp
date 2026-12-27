// A dark, slightly unsteady echo that feeds the 4-track preamp, so repeats get dirty along with the playing.
// Changing the time glides like tape instead of jumping.
#pragma once

#include "Primitives.hpp"

namespace lofi {

class Echo {
public:
    void prepare(double sampleRate) {
        sr = sampleRate;
        line.prepare(int(sr * (kMaxSec + 0.05)));
        hp.highpass(sr, 130, 0.707); lp.lowpass(sr, 2900, 0.6);
        mix.prepare(sr, 30.f); fb.prepare(sr, 30.f);
        glide = 1.0 - std::exp(-1.0 / (sr * 0.12));
        reset();
    }
    void reset() { line.reset(); hp.reset(); lp.reset(); time = want; lfo = 0; }
    void snap() { mix.snap(); fb.snap(); time = want; }
    void set(float amount, float seconds, float repeats) {
        mix.set(0.85f * amount); fb.set(0.92f * repeats);
        want = sr * double(clampf(seconds, 0.02f, kMaxSec));
    }
    float process(float x) {                              // returns what to add
        const float m = mix.next(), r = fb.next();
        if (mix.isZero()) { line.push(x); time = want; return 0.f; }
        const double step = glide * (want - time), most = 0.45;       // at most a fifth or so of pitch bend on the way
        time += step > most ? most : step < -most ? -most : step;
        lfo = lfo + 0.47 / sr; if (lfo >= 1) lfo -= 1;
        const double wow = sr * 0.00035 * std::sin(2 * kPi * lfo);
        const float y = lp.process(hp.process(line.cubic(std::max(2.0, time + wow))));
        line.push(softClip(x + y * r));
        return y * m;
    }

private:
    static constexpr float kMaxSec = 2.5f;
    double sr = 48000, time = 20000, want = 20000, glide = 0, lfo = 0;
    Delay line;
    Biquad hp, lp;
    Smooth mix, fb;
};

} // namespace lofi
