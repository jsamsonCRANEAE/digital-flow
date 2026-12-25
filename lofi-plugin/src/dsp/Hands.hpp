// What happens between the player's hands and the Rockman chain.
//
// FingerStage: turns a pick's onset into something closer to a fingertip's. A pick puts a burst
//   above 2 kHz on the first few milliseconds that a fingertip on a flatwound does not. The stage
//   compares treble with body at each onset, and takes off only what stands out by more than
//   `spareDb` over the same guitar's own ringing notes. A guitar already played with fingers has
//   nothing to take off, and nothing is touched outside the first few tens of milliseconds.
// RestGate: turns hum and hiss down between notes. It follows the noise floor it hears, so it has
//   no threshold to set, and it moves slowly enough that a dying note fades instead of stopping.
#pragma once
#include "Primitives.hpp"

namespace lofi {

struct FingerStage {
    float amount = 0.f;                 // 0 off (bit-exact, no delay), 1 takes off all of the excess
    float spareDb = 18.f;               // how much more treble than its own ringing notes an onset may have

    void prepare(double sampleRate) {
        sr = sampleRate;
        split.cutoff(sr, 2500);
        hi.highpass(sr, 2500, 0.707); body.lowpass(sr, 1200, 0.707); body2.highpass(sr, 90, 0.707);
        hA = c(0.15f); hR = c(5); bA = c(1.0f); bR = c(30); sA = c(30); sR = c(120);
        winR = 1.f - std::pow(1.f - c(10), float(kTick)); ratioA = 1.f - std::pow(1.f - c(600), float(kTick));
        gA = c(0.3f); gR = c(6);
        holdN = int(sr * 0.012 / kTick);
        ahead.prepare(int(sr * 0.002)); aheadN = latency();
        reset();
    }
    int latency() const { return int(sr * 0.0015); }                // samples, only while amount > 0
    void reset() {
        split.reset(); hi.reset(); body.reset(); body2.reset(); ahead.reset();
        eH = eB = slow = win = 0; hold = 0; n = 0; g = target = 0; ratio = kHome;
    }
    float process(float x) {
        if (amount <= 0.f) return x;
        const float h = std::fabs(hi.process(x)), b = std::fabs(body2.process(body.process(x)));
        eH += (h > eH ? hA : hR) * (h - eH);
        eB += (b > eB ? bA : bR) * (b - eB);
        slow += (eH > slow ? sA : sR) * (eH - slow);
        if (--n <= 0) { n = kTick; control(); }
        g += (target > g ? gA : gR) * (target - g);
        ahead.push(x);
        const float y = ahead.at(aheadN);
        return y - g * split.hp(y);                                 // a first-order treble shelf that opens and closes
    }
    float cutDb() const { return -gainToDb(1.f - g); }              // for tests

private:
    static constexpr int kTick = 8;
    static constexpr float kHome = -24.f;                           // treble under body in the ringing notes of a typical guitar
    double sr = 48000;
    OnePole split;
    Biquad hi, body, body2;
    Delay ahead;
    float hA = 0, hR = 0, bA = 0, bR = 0, sA = 0, sR = 0, winR = 0, ratioA = 0, gA = 0, gR = 0;
    float eH = 0, eB = 0, slow = 0, win = 0, g = 0, target = 0, ratio = kHome;
    int hold = 0, holdN = 1, n = 0, aheadN = 1;

    float c(float ms) const { return 1.f - std::exp(-1.f / float(sr * ms * 0.001)); }
    void control() {
        if (eH > slow * 2.f + 1e-5f) { win = 1.f; hold = holdN; }
        else if (hold > 0) --hold;
        else win -= winR * win;
        const float r = gainToDb(eH) - gainToDb(eB + 1e-6f);
        if (win < 0.05f && eB > 5e-4f) ratio += ratioA * (clampf(r, -60.f, 0.f) - ratio);
        const float over = std::min(r, 6.f) - ratio - spareDb;      // before the body has arrived r means little
        target = over > 0.f ? win * (1.f - dbToGain(-std::min(24.f, amount * over))) : 0.f;
    }
};

struct RestGate {
    float depthDb = 0.f;                // 0 off (bit-exact); the most it turns down

    void prepare(double sampleRate) {
        sr = sampleRate;
        keyHp.highpass(sr, 200, 0.707); keyLp.lowpass(sr, 1500, 0.707);          // where notes are strong, and most hum and hiss is not
        eA = c(9); eR = c(70); rise = float(1.5 * kTick / sr); down = c(180); up = c(0.7f);
        reset();
    }
    void reset() { keyHp.reset(); keyLp.reset(); env = 0; noise = kStart; g = 1.f; target = 1.f; n = 0; }
    float process(float x) {
        if (depthDb <= 0.f) return x;
        const float k = keyLp.process(keyHp.process(x)), p = k * k;
        env += (p > env ? eA : eR) * (p - env);
        if (--n <= 0) {
            n = kTick;
            const float l = 10.f * std::log10(env + 1e-12f);
            // Drops to a lower floor at once; climbs slowly, and slower still while someone is playing.
            noise = l < noise ? noise + 0.02f * (l - noise) : std::min(noise + (l < noise + 15.f ? rise : 0.1f * rise), -50.f);
            const float under = noise + kAbove - l;                // dB below the point where a note sinks into the noise
            target = under > 0.f ? dbToGain(-std::min(depthDb, under * kSlope)) : 1.f;
        }
        g += (target > g ? up : down) * (target - g);
        return x * g;
    }
    float cutDb() const { return -gainToDb(g); }                    // for tests

private:
    static constexpr int kTick = 16;
    static constexpr float kAbove = 9.f, kSlope = 2.f, kStart = -62.f;
    double sr = 48000;
    float eA = 0, eR = 0, rise = 0, down = 0, up = 0, env = 0, noise = kStart, g = 1.f, target = 1.f;
    int n = 0;
    Biquad keyHp, keyLp;
    float c(float ms) const { return 1.f - std::exp(-1.f / float(sr * ms * 0.001)); }
};

} // namespace lofi
