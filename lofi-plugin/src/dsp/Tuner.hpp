// Finds the pitch of a single guitar string, 0 when unsure. Runs on the dry input, at a low rate.
#pragma once

#include "Primitives.hpp"

namespace lofi {

class Tuner {
public:
    float hz = 0.f;
    void prepare(double sampleRate) {
        dec = std::max(1, int(sampleRate / 8000.0));
        fs = sampleRate / dec;
        for (auto& f : aa) f.lowpass(sampleRate, 1100, 0.707);
        reset();
    }
    void reset() { for (auto& f : aa) f.reset(); std::fill(buf, buf + N, 0.f); w = phase = fresh = 0; hz = 0.f; quiet = 0; }
    void push(float x) {
        const float y = aa[1].process(aa[0].process(x));
        if (++phase < dec) return;
        phase = 0;
        buf[w] = y; w = (w + 1) & (N - 1);
        if (++fresh >= N / 8) { fresh = 0; step(); }
    }

private:
    static constexpr int N = 2048;                        // about a quarter of a second
    Biquad aa[2];
    float buf[N] = {}, x[N], d[N / 2];
    double fs = 8000;
    int dec = 6, w = 0, phase = 0, fresh = 0, quiet = 0;

    void step() {                                         // normalised difference function (YIN)
        double e = 0;
        for (int i = 0; i < N; ++i) { x[i] = buf[(w + i) & (N - 1)]; e += double(x[i]) * x[i]; }
        if (e / N < 1e-7) { if (++quiet > 6) hz = 0.f; return; }
        const int lo = int(fs / 700.0), hi = std::min(N / 2 - 2, int(fs / 38.0));
        double run = 0;
        int best = 0;
        d[0] = 1.f;
        for (int t = 1; t <= hi + 1; ++t) {
            float s = 0;
            for (int i = 0; i < N / 2; ++i) { const float q = x[i + N / 2 - t] - x[i + N / 2]; s += q * q; }
            run += s;
            d[t] = run > 0 ? float(s * t / run) : 1.f;
        }
        for (int t = lo; t <= hi && !best; ++t)
            if (d[t] < 0.12f) { while (t < hi && d[t + 1] < d[t]) ++t; best = t; }
        if (!best) { if (++quiet > 6) hz = 0.f; return; }
        quiet = 0;
        const float a = d[best - 1], b = d[best], c = d[best + 1], q = a - 2 * b + c;
        const float f = float(fs / (best + (q > 1e-9f ? 0.5f * (a - c) / q : 0.f)));
        hz = hz > 0.f && std::fabs(f / hz - 1.f) < 0.03f ? hz + 0.35f * (f - hz) : f;     // settle on a held note, jump to a new one
    }
};

} // namespace lofi
