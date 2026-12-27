// Fingers near the neck, as heard on each note.
//
// A string plucked and sensed near the middle of its sounding length is weak in its 2nd partial, and the
// higher up the neck it is stopped, the nearer to the middle the same hand position falls. An ordinary
// guitar, picked nearer the bridge, keeps that partial. An equaliser cannot make the difference: the same
// 500 Hz is the 2nd partial of a high note and the 4th of a low one. So this listens for notes and turns
// down the 2nd partial of each high one (and the 4th and 5th of the highest), wherever its pitch puts them.
//
// Listening: semitone-spaced resonators at about 6 kHz. A pitch counts as a note only if nothing strong
// sounds an octave, a twelfth or two octaves below it, where it would be an overtone.
#pragma once

#include "Primitives.hpp"

namespace lofi {

class PluckPoint {
public:
    void prepare(double sampleRate) {
        sr = sampleRate;
        dec = std::max(1, int(sr / 6000.0 + 0.5));
        fs = sr / dec;
        aa[0].lowpass(sr, 2200, 0.5412); aa[1].lowpass(sr, 2200, 1.3066);
        for (int i = 0; i < N; ++i) {
            const double f = hz(float(kLow + i)), r = std::exp(-2.0 * kPi * (0.032 * f + 1.0) / fs), w = 2.0 * kPi * f / fs;
            cr[i] = float(r * std::cos(w)); ci[i] = float(r * std::sin(w)); in[i] = float(1.0 - r);
        }
        hop = std::max(8, int(fs * 0.005));
        slew = 1.f - std::exp(-1.f / float(sr * 0.018));
        reset();
    }
    void reset() {
        for (auto& b : aa) b.reset();
        for (int i = 0; i < N; ++i) ar[i] = ai[i] = br[i] = bi[i] = pr[i] = pi[i] = 0.f;
        for (auto& v : voice) v = Voice();
        phase = count = 0;
    }
    // round: share of the measured 2nd-partial cut; top: the same for partials 4 and 5. Both 0 = not called.
    float process(float x, float round, float top) {
        const float a = aa[1].process(aa[0].process(x));
        if (++phase >= dec) { phase = 0; listen(a, round, top); }
        for (auto& v : voice) {
            if (v.goal == 0.f && v.cut < 2e-3f) { v.cut = v.cutTop = 0.f; continue; }
            v.cut += slew * (v.goal - v.cut);
            x -= v.cut * v.p[0].band(x);                   // unity peak: the partial falls by 1 - cut
            v.cutTop += slew * (v.goalTop - v.cutTop);
            if (v.cutTop > 1e-4f) for (int k = 1; k < 3; ++k) x -= v.cutTop * v.p[k].band(x);
        }
        return x;
    }

private:
    static constexpr int kLow = 31, N = 66, V = 6;
    static constexpr float kInvQ = 1.f / 9.f;
    struct Band {
        float s1 = 0, s2 = 0, a1 = 0, a2 = 0, a3 = 0;
        void tune(double f, double sr) {
            const float g = float(std::tan(kPi * std::min(f, sr * 0.45) / sr));
            a1 = 1.f / (1.f + g * (g + kInvQ)); a2 = g * a1; a3 = g * a2;
        }
        float band(float x) {
            const float v3 = x - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3;
            s1 = 2.f * v1 - s1; s2 = 2.f * v2 - s2;
            return kInvQ * v1;
        }
    };
    struct Voice { float f = 0, cut = 0, goal = 0, cutTop = 0, goalTop = 0; Band p[3]; bool seen = false; };
    Biquad aa[2];
    Voice voice[V];
    double sr = 48000, fs = 6000;
    int dec = 8, hop = 30, phase = 0, count = 0;
    float cr[N] = {}, ci[N] = {}, in[N] = {}, ar[N] = {}, ai[N] = {}, br[N] = {}, bi[N] = {}, pr[N] = {}, pi[N] = {}, pw[N] = {};
    float slew = 0;

    static double hz(float m) { return 440.0 * std::exp2((m - 69.f) / 12.f); }
    void tune(Voice& v) { v.p[0].tune(2.0 * v.f, sr); v.p[1].tune(4.0 * v.f, sr); v.p[2].tune(5.0 * v.f, sr); }
    // How far partial 2, and partials 4 and 5, sit above the records on an ordinary guitar, dB by pitch heard.
    static float depth(float m) { return m < 50.f ? 0.4f * std::max(0.f, m - 40.f) : (m < 60.f ? 4.f + 0.5f * (m - 50.f) : std::min(12.f, 9.f + 0.2f * (m - 60.f))); }
    static float topDepth(float m) { return clampf(1.5f * (m - 57.f), 0.f, 12.f); }

    void listen(float a, float round, float top) {
        for (int i = 0; i < N; ++i) {
            pr[i] = br[i]; pi[i] = bi[i];
            const float r1 = ar[i] * cr[i] - ai[i] * ci[i] + in[i] * a, i1 = ar[i] * ci[i] + ai[i] * cr[i];
            const float r2 = br[i] * cr[i] - bi[i] * ci[i] + in[i] * r1, i2 = br[i] * ci[i] + bi[i] * cr[i] + in[i] * i1;
            ar[i] = r1; ai[i] = i1; br[i] = r2; bi[i] = i2;
        }
        if (++count < hop) return;
        count = 0;
        float peak = 1e-9f;
        for (int i = 0; i < N; ++i) { pw[i] = br[i] * br[i] + bi[i] * bi[i]; peak = std::max(peak, pw[i]); }
        for (auto& v : voice) v.seen = false;
        for (int i = 1; i < N - 1; ++i) {
            if (pw[i] < pw[i - 1] || pw[i] < pw[i + 1] || pw[i] < peak * 0.003f || pw[i] < 1e-8f) continue;
            float under = 1e-12f;
            for (int d : {12, 19, 24}) if (i >= d) under = std::max(under, pw[i - d]);
            const float sure = clampf((10.f * std::log10(pw[i] / under) - 2.f) * 0.1f, 0.f, 1.f);
            if (sure <= 0.f) continue;
            const float re = br[i] * pr[i] + bi[i] * pi[i], im = bi[i] * pr[i] - br[i] * pi[i];
            const float f = float(double(fastAtan2(float(im), float(re))) * fs / (2.0 * kPi));
            const float m = float(kLow + i);
            if (!(std::fabs(f / float(hz(m)) - 1.f) < 0.06f)) continue;
            if (depth(m) <= 0.f) continue;
            // Partial 2 already weak: the guitar is round, leave it. Partial 4 above partial 3: only the even partials
            // are raised, so the player doubles the note at the octave, and that note must not be thinned.
            float cut = round * sure * depth(m);
            if (i + 12 < N) {
                const float over = 10.f * std::log10((pw[i + 12] + 1e-12f) / pw[i]);
                cut = std::min(cut, std::max(0.f, over + 5.f + depth(m)));
                if (i + 24 < N && over > -4.f) cut *= clampf((3.f - 10.f * std::log10((pw[i + 24] + 1e-12f) / (pw[i + 19] + 1e-12f))) / 6.f, 0.f, 1.f);
            }
            assign(f, 1.f - dbToGain(-cut), 1.f - dbToGain(-top * sure * topDepth(m)));
        }
        for (auto& v : voice) if (!v.seen) v.goal = v.goalTop = 0.f;
    }
    void assign(float f, float goal, float goalTop) {
        Voice* free = nullptr;
        for (auto& v : voice) {
            if (v.f > 0.f && std::fabs(f / v.f - 1.f) < 0.04f && (v.cut > 0.f || v.goal > 0.f)) {
                v.f += 0.3f * (f - v.f); tune(v); v.goal = goal; v.goalTop = goalTop; v.seen = true; return;
            }
            if (v.cut == 0.f && v.goal == 0.f) free = &v;
        }
        if (!free) return;
        *free = Voice(); free->f = f; free->goal = goal; free->goalTop = goalTop; free->seen = true; tune(*free);
    }
};

} // namespace lofi
