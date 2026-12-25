// Gives a note its attack back. The clipper shaves the first moment of a hard note, and the drop,
// chorus and reverb blur what is left, so the attack no longer stands above the body. The clean
// guitar still has it: this listens there, and lifts the finished sound by a few dB for the few
// hundredths of a second in which the clean level jumps. The bigger the jump, the bigger the lift.
// A steady or dying note gets no lift at all.
#pragma once
#include "Primitives.hpp"

namespace lofi {

struct NoteShape {
    void prepare(double sampleRate) { sr = sampleRate; set(want, 40.f); reset(); }
    void set(float snap, float fadeMs) {                       // dB of lift per dB of jump (0 = off), and how fast the lift is gone
        want = snap;
        fall = 8.686f / float(sr * 0.018);                     // the follower falls 8.7 dB in 18 ms: quicker than any string, slower than one cycle
        fade = std::exp(-1.f / float(sr * std::max(fadeMs, 5.f) * 0.001));
        settle = 1.f - std::exp(-1.f / float(sr * 0.160));     // a new note must beat the last one until that has rung down
        rise = 1.f - std::exp(-1.f / float(sr * 0.008));       // the lift arrives like a finger, not like a click
    }
    void reset() { f = held = kFloor; jump = lift = 0.f; snap = want; }
    void start() { snap = want; }                              // no fade-in when playback starts
    bool on() const { return want > 0.f || snap > 0.f; }

    float gain(float cleanDb) {
        snap += rise * (want - snap);
        if (want <= 0.f && snap < 1e-4f) snap = 0.f;
        f = std::max(std::max(cleanDb, kFloor), f - fall);
        jump *= fade;
        if (f > held) { jump = std::min(jump + f - held, kJump); held = f; }
        else held += settle * (f - held);
        lift += rise * (jump - lift);
        const float db = snap * lift;
        return db < 1e-4f ? 1.f : std::exp(db * 0.1151293f);
    }

private:
    static constexpr float kFloor = -62.f;                     // under this there is only hiss: nothing to lift
    static constexpr float kJump = 9.f;                        // the most of a jump that counts, dB
    double sr = 48000;
    float want = 0.f, snap = 0.f, f = kFloor, held = kFloor, jump = 0.f, lift = 0.f;
    float fall = 0.01f, fade = 0.999f, settle = 0.0001f, rise = 0.003f;
};

} // namespace lofi
