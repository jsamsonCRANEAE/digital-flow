// Experimental, off by default (voice.grit = 0): the fine noise of a cassette 4-track preamp, carried by the playing.
// In two passages of the records with little but guitar in them, the gaps between partials above 1.5 kHz hold more
// than this chain leaves there, and rise and fall with the notes. The other instruments may account for part of
// that, so this stays off until it wins the comparison on songs it was not tuned on.
#pragma once

#include "Primitives.hpp"

namespace lofi {

class Grit {
public:
    void prepare(double sr) {
        hp.highpass(sr, 1300, 0.6); lp.lowpass(sr, std::min(6000.0, sr * 0.4), 0.6);
        up = 1.f - std::exp(-1.f / float(sr * 0.003)); down = 1.f - std::exp(-1.f / float(sr * 0.110));
        reset();
    }
    void reset() { hp.reset(); lp.reset(); env = 0.f; rng = Noise(); }
    // amount: noise against the level of the note, linear. Returns what to add; nothing at all once a note has died.
    float process(float x, float amount) {
        const float a = std::fabs(x);
        env += (a > env ? up : down) * (a - env);
        if (amount <= 0.f) return 0.f;
        return lp.process(hp.process(rng.bi())) * amount * env;
    }

private:
    Biquad hp, lp;
    Noise rng;
    float env = 0.f, up = 0.f, down = 0.f;
};

} // namespace lofi
