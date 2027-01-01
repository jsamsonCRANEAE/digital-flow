// A granular cloud: the last few seconds of playing, cut into short pieces that play over each other at their own
// place, pitch and direction. Freeze stops the recording and leaves the cloud hanging over what was there.
// Off at 0, and then only the recording runs, so there is a past to play with the moment it is turned up.
#pragma once

#include "Primitives.hpp"

namespace lofi {

struct GrainSettings {
    float amount = 0.f;      // 0..1
    float ms = 92.f;         // length of a grain
    float rate = 8.6f;       // grains a second
    float semis = 0.f;       // -12..12
    float scatter = 0.35f;   // 0 all from one spot in the middle, 1 from the last second and a half, all over the stereo field
    float reverse = 0.f;     // share of grains that play backwards
    bool freeze = false;
};

class Grains {
public:
    static constexpr int kMost = 32;

    void prepare(double s) {
        sr = s;
        size_t n = 1;
        while (n < size_t(7.0 * sr)) n <<= 1;
        tape.assign(n, 0.f);
        fade = 1.f / float(sr * 0.010);
        reset();
    }
    void reset() {
        std::fill(tape.begin(), tape.end(), 0.f);
        for (Grain& g : all) g.left = 0;
        w = int64_t(tape.size()); next = 0.f; rec = 1.f; rng = Noise();
    }
    int sounding() const { int n = 0; for (const Grain& g : all) n += g.left > 0; return n; }

    void process(float x, const GrainSettings& p, float amount, float& l, float& r) {
        // The recording fades out and in around a freeze, so the join in the tape is silence and not a click.
        rec = p.freeze ? std::max(0.f, rec - fade) : std::min(1.f, rec + fade);
        if (rec > 0.f) tape[size_t(w++) & (tape.size() - 1)] = x * rec;
        if (amount <= 1e-4f) { for (Grain& g : all) g.left = 0; next = 0.f; return; }

        if ((next -= 1.f) <= 0.f) {
            start(p);
            next = std::max(32.f, next + float(sr) / p.rate * (1.f + 0.8f * p.scatter * rng.bi()));
        }
        float a = 0.f, b = 0.f;
        for (Grain& g : all) {
            if (g.left <= 0) continue;
            const float s = sinTurn(0.5 * double(g.left) * double(g.step));          // rises and falls once over the grain
            const double at = std::min(g.pos, double(w - 2));                          // never past the newest sample
            const int64_t i = int64_t(at); const float f = float(at - double(i));
            const float y0 = tape[size_t(i) & (tape.size() - 1)], y1 = tape[size_t(i + 1) & (tape.size() - 1)];
            const float y = (y0 + f * (y1 - y0)) * s * s * g.gain;
            a += y * g.left_; b += y * g.right_;
            g.pos += g.inc; --g.left;
        }
        l += a * amount; r += b * amount;
    }

private:
    struct Grain { double pos = 0, inc = 1; float step = 0, gain = 0, left_ = 1, right_ = 1; int left = 0; };
    double sr = 48000;
    std::vector<float> tape;
    Grain all[kMost];
    int64_t w = 0;                                       // samples recorded so far; the newest is at w - 1
    float next = 0.f, rec = 1.f, fade = 0.f;
    Noise rng;

    void start(const GrainSettings& p) {
        for (Grain& g : all) {
            if (g.left > 0) continue;
            const float sc = clampf(p.scatter, 0.f, 1.f);
            const double len = std::max(64.0, sr * 0.001 * double(p.ms) * double(1.f + 0.3f * sc * rng.bi())), ratio = double(fastExp2((p.semis + 0.15f * sc * rng.bi()) / 12.f));
            const bool back = 0.5f * (rng.bi() + 1.f) < p.reverse;
            // A forward grain must not catch up with the recording; one over a frozen tape must fit in front of its end.
            const double room = back ? 4.0 : (p.freeze ? ratio : std::max(0.0, ratio - 1.0)) * len + 4.0;
            const double reach = sr * 1.5 * double(sc * sc) * double(0.5f * (rng.bi() + 1.f));
            g.pos = std::max(1.0, double(w) - room - reach - (p.freeze ? 0.012 * sr : 0.0));
            g.inc = back ? -ratio : ratio;
            g.left = int(len); g.step = float(1.0 / len);
            const float pan = 0.9f * sc * rng.bi(), over = std::max(1.f, p.rate * float(len / sr)), same = clampf(1.f - 4.f * sc, 0.f, 1.f);
            g.gain = 1.3f * fastExp2(-(0.5f + 0.4f * same) * std::log2(over));       // as loud at 50 grains a second as at 5; grains from one spot add up faster
            g.left_ = std::sqrt(1.f - pan); g.right_ = std::sqrt(1.f + pan);
            return;
        }
    }
};

} // namespace lofi
