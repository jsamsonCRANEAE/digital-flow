// Turns the reverb down when the player stops the string.
//
// The gate listens to the clean guitar and has no on/off state. A string that rings loses a few tens of dB per
// second; a string that is stopped loses that within hundredths of a second. The reverb is turned down by the
// shortfall between the two, up to a set depth. A decaying chord never crosses a threshold, so there is nothing
// to chatter, and it works the same at any input level.
#pragma once

#include "Primitives.hpp"

namespace lofi {

struct KeyGate {
    float kneeDb = 8.f, slope = 2.f, fallDb = 60.f;    // slack before it closes, closing ratio, natural decay allowed in dB/s
    float depthDb = 0.f;                              // the most a stopped string turns it down
    float gain = 1.f;

    void prepare(double sr) {
        bucketN = std::max(1, int(sr * 0.012 / kStep)); // longest half-wave of the dropped low string
        perStep = float(kStep / sr);
        openA = 1.f - std::exp(-1.f / float(sr * 0.002));
        shutA = 1.f - std::exp(-1.f / float(sr * 0.006));
        relDb = 900.f * perStep;                        // fastest fall the level reading follows
        reset();
    }
    void reset() { cur = prev = blk = 0.f; n = 0; tick = kStep; env = ref = lo = -120.f; target = gain = 1.f; }
    float next(float key) {
        blk = std::max(blk, std::fabs(key));
        if (--tick <= 0) { tick = kStep; step(); }
        gain += (target > gain ? openA : shutA) * (target - gain);
        return gain;
    }
private:
    static constexpr int kStep = 8;
    float cur = 0, prev = 0, blk = 0, env = -120, ref = -120, lo = -120, target = 1, perStep = 0, relDb = 0, openA = 1, shutA = 1;
    int bucketN = 1, n = 0, tick = kStep;
    void step() {
        cur = std::max(cur, blk); blk = 0.f;
        const float l = gainToDb(std::max(cur, prev));
        if (++n >= bucketN) { n = 0; prev = cur; cur = 0.f; }
        env = std::max(l, env - relDb);
        lo = std::min(env, lo + 30.f * perStep);
        ref = std::max(env, ref - fallDb * perStep);
        if (env > lo + 6.f) { ref = env; lo = env; }    // a new note, however soft, starts its own reference
        const float under = ref - env - kneeDb;
        const float shut = std::min(depthDb, slope * std::max(0.f, under));
        target = dbToGain(-shut);
    }
};

} // namespace lofi
