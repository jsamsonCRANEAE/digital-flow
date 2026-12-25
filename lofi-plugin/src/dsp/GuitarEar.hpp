// Listens to about ten seconds of playing and works out how the guitar differs from the one
// the Rockman voicings were tuned on: overall level, and tone in seven octave bands.
#pragma once
#include "Primitives.hpp"
#include <algorithm>
#include <vector>

namespace lofi {

struct GuitarEar {
    static constexpr int kBands = 7, kSlots = 1 + kBands;      // slot 0 is level
    static constexpr float kHz[kBands] = {100, 200, 400, 800, 1600, 3200, 6400};
    static constexpr int kNeed = 200;                          // 50 ms frames with playing in them
    float result[kSlots] = {};                                 // dB to add
    float raw[kSlots] = {};                                    // what was heard, for calibration
    float progress = 0.f;
    bool active = false;

    void prepare(double sampleRate) {
        sr = sampleRate; frame = int(sr * 0.05);
        for (int i = 0; i < kBands; ++i) for (auto& b : bp[i]) b.bandpass(sr, std::min(double(kHz[i]), sr * 0.4), 0.9);
        store.reserve(kMax); active = false; progress = 0.f;
    }
    void start() {
        store.clear(); n = 0; loudest = 1e-9f; progress = 0.f; active = true;
        for (auto& q : bp) for (auto& b : q) b.reset();
        for (float& e : acc) e = 0.f;
    }
    void cancel() { active = false; progress = 0.f; }

    void push(float x) {
        acc[0] += x * x;
        for (int i = 0; i < kBands; ++i) {
            float y = x;
            for (auto& b : bp[i]) y = b.process(y);
            acc[1 + i] += y * y;
        }
        if (++n < frame) return;
        Frame f;
        for (int i = 0; i < kSlots; ++i) { f.e[i] = acc[i] / float(frame); acc[i] = 0.f; }
        n = 0;
        if (f.e[0] < 1e-6f) return;                            // under -60 dBFS nobody is playing
        loudest = std::max(loudest, f.e[0]);
        if (int(store.size()) < kMax) store.push_back(f);
        int good = 0;
        for (const Frame& q : store) good += q.e[0] > loudest * kFloor;
        progress = std::min(1.f, float(good) / float(kNeed));
        if (good >= kNeed || int(store.size()) == kMax) finish();
    }

private:
    static constexpr int kMax = 1200;                          // give up waiting after a minute of quiet frames
    static constexpr float kFloor = 0.00316f;                  // 25 dB under the loudest frame
    struct Frame { float e[kSlots]; };
    std::vector<Frame> store;
    Biquad bp[kBands][3];                                      // three deep, or low notes leak into the treble bands
    double sr = 48000;
    float acc[kSlots] = {}, loudest = 0.f;
    int n = 0, frame = 2400;

    void finish() {
        double sum[kSlots] = {};
        int good = 0;
        float lv[kMax];
        for (const Frame& q : store) {
            if (q.e[0] <= loudest * kFloor) continue;
            for (int i = 0; i < kSlots; ++i) sum[i] += q.e[i];
            lv[good++] = q.e[0];
        }
        std::nth_element(lv, lv + good * 9 / 10, lv + good);
        raw[0] = 10.f * std::log10(lv[good * 9 / 10]);
        float mean = 0.f, off = 0.f;
        for (int i = 1; i < kSlots; ++i) { raw[i] = 10.f * std::log10(float(sum[i] / good) + 1e-12f); if (i < 7) mean += raw[i] / 6.f; }
        for (int i = 1; i < kSlots; ++i) raw[i] -= mean;
        // The guitar heard in tuning, measured the same way: level, then the tone of each band.
        static const float home[kSlots] = {-27.32f, -0.94f, 6.33f, 7.09f, 2.40f, -3.26f, -11.62f, -29.65f};
        for (int i = 1; i < kSlots; ++i) result[i] = clampf(0.8f * (home[i] - raw[i]), -10.f, i == 7 ? 6.f : 10.f);
        for (int i = 1; i < 7; ++i) off += result[i] / 6.f;
        for (int i = 1; i < kSlots; ++i) result[i] -= off;
        result[0] = clampf(home[0] - raw[0], -18.f, 30.f);
        active = false; progress = 1.f;
    }
};

} // namespace lofi
