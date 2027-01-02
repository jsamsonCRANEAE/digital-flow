// Analog: the overtones that tubes, tape and transformers add. Three machines in a row, as a signal would meet them in a studio.
//   Tube  two triodes. Mostly even harmonics. Its bias moves with the playing, so the mix of overtones changes along a note.
//   Iron  a transformer core. It saturates on flux, which is large for low notes and small for high ones, so it thickens the bottom.
//   Tape  magnetic particles that hold on to what came just before (hysteresis). Odd harmonics, sooner in the highs.
// Life lets the parts age: bias and drive wander, and the two channels are never quite alike.
// Only what the machines add is mixed in, over an untouched signal: nothing is delayed, and at 0 nothing changes at all.
#pragma once

#include "Primitives.hpp"

namespace lofi {

struct AnalogSettings { float tube = 0.f, tape = 0.f, iron = 0.f, life = 0.35f; };      // 0..1

class Analog {
public:
    void prepare(double s) {
        sr = s;
        const double os = sr * 4;
        for (int c = 0; c < 2; ++c) {
            Side& q = side[c];
            q.over.prepare(); q.block.cutoff(os, 110); q.couple.cutoff(os, 25); q.lift.cutoff(os, 2200); q.drop.cutoff(os, 2200); q.trim.cutoff(sr, 45);
        }
        for (Smooth* m : {&sTube, &sTape, &sIron, &sLife}) m->prepare(sr, 30);
        const auto k = [&](double t) { return 1.f - std::exp(-1.f / float(sr * t)); };
        up = k(0.006); down = k(0.140); fade = std::exp(-1.f / float(sr * 4.0)); slow = k(1.2); wander.set(sr / 32, 0.9);
        w0 = float(2 * kPi * 110 / os); leak = float(2 * kPi * 12 / os);
        reset();
    }
    void reset() {
        for (Side& q : side) { q.over.reset(); for (OnePole* f : {&q.block, &q.couple, &q.lift, &q.drop, &q.trim}) f->reset(); q.flux = q.lost = 0; std::fill(q.hold, q.hold + kHold, 0.f); q.env = 0; q.u = q.v = q.u2 = q.v2 = q.drift = q.drift2 = 0; }
        top = 0; before = after = 1e-9f; rng = Noise(); tick = 0;
    }
    void set(const AnalogSettings& p) { sTube.set(p.tube); sTape.set(p.tape); sIron.set(p.iron); sLife.set(p.life); }
    void snap() { for (Smooth* m : {&sTube, &sTape, &sIron, &sLife}) m->snap(); }

    void process(float& l, float& r) {
        const float tube = sTube.next(), tape = sTape.next(), iron = sIron.next(), life = sLife.next();
        if (tube + tape + iron <= 1e-5f) { if (awake) { const float t = top; reset(); top = t; awake = false; } top = std::max(std::max(std::fabs(l), std::fabs(r)), top * fade); return; }
        awake = true;
        top = std::max(std::max(std::fabs(l), std::fabs(r)), top * fade);
        const float ref = std::max(top, 0.03f), in = 1.f / ref;            // against the loudest lately: a quiet guitar gets the same overtones as a loud one
        const bool move = ++tick >= 32; if (move) tick = 0;
        float x[2] = {l, r}, add[2];
        for (int c = 0; c < 2; ++c) {
            Side& q = side[c];
            const float u = x[c] * in, e = std::fabs(u);
            q.env += (e > q.env ? up : down) * (e - q.env);
            if (move) { q.drift = wander.next(q.u, q.v, rng.bi()); q.drift2 = wander.next(q.u2, q.v2, rng.bi()); }
            const float odd = life * (c ? 1.f : -1.f);                                                        // parts of the two channels differ
            const float d = (0.25f + 1.05f * tube) * (1.f + 0.10f * life * q.drift + 0.05f * odd), b = 0.70f - 0.16f * q.env + life * (0.14f * q.drift2 + 0.06f * odd), tb = std::tanh(b), ib = 1.f / (1.f - tb * tb);
            const float d2 = 0.20f + 0.55f * tube, b2 = 0.25f, tb2 = 0.2449187f, ib2 = 1.0638113f, mt = tube * (2 - tube);
            const float dk = (0.9f + 2.2f * iron) * (1.f + 0.04f * odd), mi = iron * (2 - iron);
            const float dt = (0.5f + 2.0f * tape) * (1.f + 0.08f * life * q.drift2 - 0.04f * odd), mg = tape * (2 - tape), grip = q.env * (0.30f + 0.70f * q.env) * dt;
            const float y = q.over.process(u, [&](float s) {
                const float was = s;
                if (mt > 0.f) {
                    float v = (tanhish(d * s + b) - tb) * ib;
                    v = q.couple.hp(v);
                    v = (tanhish(d2 * v + b2) - tb2) * ib2 / (d * d2);
                    s += mt * q.block.hp(v - s);                                                                 // without the slow thump that uneven curves make
                }
                if (mi > 0.f) {
                    q.flux += w0 * s - leak * q.flux;
                    const float f = dk * q.flux + 0.10f, g = f * f, held = f / std::sqrt(std::sqrt(1.f + g * g)), lost = (f - held) / dk;      // what the core can't carry
                    s -= mi * (lost - q.lost) / w0; q.lost = lost;
                }
                if (mg > 0.f) {
                    const float a = dt * (s + 0.9f * q.lift.hp(s)); float m = 0.52f * a;
                    static constexpr float R[kHold] = {0.04f, 0.10f, 0.19f, 0.32f, 0.50f}, W[kHold] = {0.16f, 0.12f, 0.09f, 0.07f, 0.04f};
                    for (int i = 0; i < kHold; ++i) { const float w = R[i] * grip; q.hold[i] = std::max(a - w, std::min(a + w, q.hold[i])); m += W[i] * q.hold[i]; }
                    m = tanhish(m) / dt;
                    const float flat = m - 0.473684f * q.drop.hp(m);                                              // undoes the lift
                    s += mg * (flat - s);
                }
                return s - was;
            });
            add[c] = q.trim.hp(y) * ref;
        }
        l += add[0]; r += add[1];
        // Gives back the loudness it took or added, so that the knobs change the tone and not the volume.
        const float m0 = 0.5f * (x[0] + x[1]), m1 = 0.5f * (l + r);
        before += slow * (m0 * m0 - before); after += slow * (m1 * m1 - after);
        const float g = clampf(std::sqrt((before + 1e-9f) / (after + 1e-9f)), 0.5f, 2.f);
        l *= g; r *= g;
    }

private:
    static constexpr int kHold = 5;
    struct Side { Oversampler4 over; OnePole block, couple, lift, drop, trim; float flux = 0, lost = 0, hold[kHold] = {}, env = 0, u = 0, v = 0, u2 = 0, v2 = 0, drift = 0, drift2 = 0; };
    static float tanhish(float x) { x = clampf(x, -4.97f, 4.97f); const float q = x * x; return x * (135135.f + q * (17325.f + q * (378.f + q))) / (135135.f + q * (62370.f + q * (3150.f + 28.f * q))); }
    double sr = 48000;
    Side side[2];
    Smooth sTube, sTape, sIron, sLife;
    Drifter wander; Noise rng;
    float up = 0, down = 0, fade = 0, slow = 0, w0 = 0, leak = 0, top = 0, before = 1e-9f, after = 1e-9f;
    int tick = 0;
    bool awake = false;
};

} // namespace lofi
