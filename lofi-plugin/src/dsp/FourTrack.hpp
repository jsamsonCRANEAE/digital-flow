// A cassette four-track of 1990, built from its service manual: a channel strip played far too loud, and the tape behind it.
// Figures marked [S] are read off the schematic or the specification pages, [E] are estimates.
//   Jack   50 kOhm and 1500 pF across the pickup [S]. An ordinary instrument input is 1 MOhm, so here the pickup's own peak
//          falls from about 3.5 kHz to 1.4 kHz and everything above it goes. Most of the dark, rubbery sound is this.
//   Trim   not a volume control but the first op-amp's feedback: 1 to 101 times [S].
//   Clip   four op-amps between 0 and 10 V, resting at 5 [S]: the input's, the EQ's, the fader's and the master's. Nothing soft about them.
//   EQ     the real network, all four capacitors of it [S]. Pushed against its supply it lets go of them, and stops being an EQ.
//   Tape   treble boost into a track that saturates, the losses of each speed, and dbx II around it: 2:1 in, 1:2 out,
//          with the emphasis, weighting and timing set by the parts on the board [S]. Where the tape can't follow, it breathes.
#pragma once

#include "Primitives.hpp"
#include <complex>

namespace lofi {

struct FourTrackSettings {
    bool on = false;
    float trim = 0.5f;               // 0..1, 0 to 40 dB
    float low = 0.f, high = 0.f;     // -1..1, the two EQ knobs
    float fader = 0.7f;              // 0..1
    float master = 0.7f;             // 0..1
    float tape = 0.f;                // 0 off, then how hard the tape is hit
    int speed = 0;                   // 0 high 9.5 cm/s, 1 normal 4.8, 2 slow 2.4
    bool dbx = true, jack = true;
    float usual = 1.f;               // how loud the sound that comes in usually is, against a guitar straight in
};

class FourTrack {
public:
    static constexpr float kVolts = 1.6f;                                    // a guitar peaking at -10 dBFS is half a volt [E]

    // How far the op-amps swing before their supply stops them, volts up and down from rest. The uPC4570 at the input, and the NJM4565 in
    // the three stages after it. Fitted to captures of two real machines; see "Against the real thing" in the README.
    struct Parts { float up1 = 3.5f, down1 = 2.57f, upN = 3.70f, downN = 3.66f; } parts;

    void prepare(double s) {
        sr = s;
        for (Side& q : side) { q.over.prepare(); q.iron.prepare(); q.line.prepare(int(sr * 0.004)); q.c4.cutoff(sr * 8, 3.5); q.c11.cutoff(sr * 8, 2.2); q.c13.cutoff(sr * 8, 4.9); q.out.cutoff(sr, 1.9);      // 10 uF into what follows it [S]
            q.edge.highpass(sr, 4.93, 0.62); q.edge2.highpass(sr, 5.85, 0.30); q.air.cutoff(sr, std::min(15250.0, sr * 0.45)); }      // the far ends, as captured
        for (Smooth* m : {&sOn, &sTrim, &sLow, &sHigh, &sFader, &sMaster, &sTape, &sTapeOn, &sDbx, &sJack}) m->prepare(sr, 20);
        const auto k = [&](double t) { return 1.f - std::exp(-1.f / float(sr * t)); };
        fade = std::exp(-1.f / float(sr * 4.0)); rms = k(0.031);      // 22 uF and the 18.4 uA the manual has you set [S]
        flutter.set(sr / 32, 3.0);
        loadJack(); loadDbx(); speedNow = -1; loadSpeed(); eqLow = -9; loadEq(0.5, 0.5);
        reset();
    }
    void reset() {
        for (Side& q : side) { q.over.reset(); q.iron.reset(); q.line.reset(); for (Biquad* b : {&q.edge, &q.edge2, &q.jack, &q.emph, &q.deemph, &q.wEnc, &q.wDec, &q.wEnc2, &q.wDec2, &q.boost, &q.cut, &q.bump, &q.loss, &q.loss2}) b->reset(); for (OnePole* f : {&q.c4, &q.c11, &q.c13, &q.out, &q.air}) f->reset(); q.tone.reset(); std::fill(q.hold, q.hold + 4, 0.f); q.enc = q.dec = 1e-3f; }
        makeup = 0; std::fill(owedFor, owedFor + 4, -1.f); top = 0; rng = Noise(); fu = fv = 0; move = to = 0; tick = 0;
    }
    void set(const FourTrackSettings& p) {
        sOn.set(p.on ? 1.f : 0.f); sTrim.set(p.trim); sLow.set(p.low); sHigh.set(p.high); sFader.set(p.fader); sMaster.set(p.master);
        sTape.set(p.tape); sTapeOn.set(p.tape > 0.005f ? 1.f : 0.f); sDbx.set(p.dbx ? 1.f : 0.f); sJack.set(p.jack ? 1.f : 0.f); speed = p.speed; if (usual != p.usual) { usual = p.usual; owedFor[0] = -1.f; }
    }
    void snap() { for (Smooth* m : {&sOn, &sTrim, &sLow, &sHigh, &sFader, &sMaster, &sTape, &sTapeOn, &sDbx, &sJack}) m->snap(); }

    void process(float& l, float& r) {
        const float on = sOn.next(), trim = sTrim.next(), low = sLow.next(), high = sHigh.next(), fader = sFader.next(), master = sMaster.next(), tape = sTape.next(), rolling = sTapeOn.next(), nr = sDbx.next(), jack = sJack.next();
        if (on == 0.f) { if (awake) { reset(); awake = false; } return; }
        awake = true;
        if (--tick <= 0) {
            tick = 32;
            if (std::fabs(low - eqLow) + std::fabs(high - eqHigh) > 1e-4f) loadEq(0.5 + 0.5 * double(low), 0.5 + 0.5 * double(high));
            gain = dbToGain(40.f * trim); push = 2.3404f * dbToGain(40.f * (fader - 1.f)); last = 2.106f * dbToGain(40.f * (master - 1.f));      // 110k over 47k; 120k over 75k, panned to the middle, then 120k over 47k [S]. Both slides span 40 dB
            if (gain != owedFor[0] || push != owedFor[1] || last != owedFor[2] || low != owedFor[3]) { owedFor[0] = gain; owedFor[1] = push; owedFor[2] = last; owedFor[3] = low; owed = giveBack(); if (makeup == 0.f) makeup = owed; }
            if (speed != speedNow) loadSpeed();
            to = flutter.next(fu, fv, rng.bi());
        }
        move += 0.02f * (to - move);
        const float x[2] = {l, r}; float y[2];
        for (int c = 0; c < 2; ++c) {
            Side& q = side[c];
            float v = x[c] * kVolts;
            v += jack * (q.jack.process(v) - v);
            y[c] = q.air.lp(q.edge2.process(strip(q, q.edge.process(v))));
        }
        // The controls change the tone, and the plugin's own Output sets the volume. How much to give back follows from where the knobs
        // stand and never from the playing: evening that out would undo the squash, which is half of what the machine does.
        makeup += 0.002f * (owed - makeup);
        y[0] *= makeup; y[1] *= makeup;
        if (rolling > 0.f) record(y, tape, rolling, nr);
        l += on * (y[0] - l); r += on * (y[1] - r);
    }

    // How loud a frequency comes out, in dB against 1 kHz with everything flat: the jack (or not) and the two EQ knobs. low, high: -1..1
    static float response(double hz, double low, double high, bool jack) {
        typedef std::complex<double> C;
        const C s(0, 2 * kPi * hz);
        const double P = 100e3, lo = 0.5 + 0.5 * low, hi = 0.5 + 0.5 * high, Rc = (1 - hi) * P, Rd = hi * P, Ra = (1 - lo) * P, Rb = lo * P;
        const C Qh = P + s * 1.8e-9 * (10e3 * P + Rc * Rd), da = 1.0 + s * Ra * 15e-9, db = 1.0 + s * Rb * 15e-9, na = 22e3 * da + Ra, nb = 18e3 * db + Rb, Ql = 5.6e3 * (na * db + nb * da) + na * nb;
        double v = std::abs((Rd * s * 1.8e-9 * Ql + nb * da * Qh) / (Rc * s * 1.8e-9 * Ql + na * db * Qh + (1 / 470e3 + s * 47e-12) * Qh * Ql)) * 1.22;
        if (jack) { const double L = 2.8, R = 6500; v *= std::abs((1.0 + (R + s * L) * (1 / 125e3 + 1e-6 + s * 580e-12)) / (1.0 + (R + s * L) * (1 / 125e3 + 1 / 51e3 + s * 2060e-12))) * 1.1; }
        return float(20 * std::log10(v + 1e-9));
    }

    // The EQ stage, node by node: U102B, its two controls and four capacitors [S]. As long as the op-amp is in charge its inverting
    // input sits still and this is the EQ. Against the supply it isn't: the output stops, the input floats, and the capacitors go on
    // charging from there. So a hard-driven boost doesn't boost, and comes back late. Trapezoidal rule at the oversampled rate.
    struct Tone {
        double g6 = 0, g7 = 0, g9 = 0, r5 = 0, r6 = 0, r7 = 0, Rh = 1, Ga = 0, Gb = 0, Gs = 1, share = 0.5;      // share: how much of the input the High wiper sees
        double e5 = 0, j6 = 0, j7 = 0, j9 = 0;                                                                  // what the capacitors remember
        static constexpr double P = 100e3, C5 = 1.8e-9, C6 = 15e-9, C7 = 15e-9, C9 = 47e-12, R6 = 22e3, R7 = 18e3, R8 = 5.6e3, R9 = 10e3, R12 = 470e3;
        void reset() { e5 = j6 = j7 = j9 = 0; }
        void set(double rate, double lo, double hi) {
            lo = std::min(0.9995, std::max(0.0005, lo)); hi = std::min(0.9995, std::max(0.0005, hi));
            const double Rc = (1 - hi) * P, Rd = hi * P, Ra = (1 - lo) * P, Rb = lo * P, k = 2 * rate;
            r5 = 1 / (k * C5); g6 = k * C6; g7 = k * C7; g9 = k * C9; r6 = 1 / (1 / Ra + g6); r7 = 1 / (1 / Rb + g7);
            share = Rd / P; Rh = Rc * Rd / P + R9 + r5; Ga = 1 / (R6 + r6); Gb = 1 / (R7 + r7); Gs = 1 / (Ga + Gb + 1 / R8);
        }
        float process(double in, double up, double down) {
            // Current into the inverting input, as a * out + b * (that input) + c = 0
            const double ia = (in - r6 * j6) * Ga, ib = -r7 * j7 * Gb;                                            // less what the middle node takes
            const double a = (1 - share) / Rh + Gb * Gs / R8 + 1 / R12 + g9, c = (share * in - e5) / Rh + (ia + ib) * Gs / R8 - j9;
            double out = -c / a, n = 0;
            if (out > up || out < -down) { out = out > 0 ? up : -down; const double b = -1 / Rh + Gs / (R8 * R8) - 1 / R8 - 1 / R12 - g9; n = -(a * out + c) / b; }
            const double i5 = (share * in + (1 - share) * out - n - e5) / Rh, mid = (ia + ib + out * Gb + n / R8) * Gs;
            const double i6 = (in - mid - r6 * j6) * Ga, i7 = (out - mid - r7 * j7) * Gb, v6 = r6 * (i6 + j6), v7 = r7 * (i7 + j7), v9 = out - n;
            e5 += 2 * r5 * i5;                                                                                    // voltage plus one step's worth of current
            j6 = 2 * g6 * v6 - j6; j7 = 2 * g7 * v7 - j7; j9 = 2 * g9 * v9 - j9;
            return float(out);
        }
    };

private:
    struct Side {
        Oversampler8 over; Oversampler4 iron; Delay line;
        Biquad edge, edge2, jack, emph, deemph, wEnc, wDec, wEnc2, wDec2, boost, cut, bump, loss, loss2; OnePole c4, c11, c13, out, air; Tone tone;
        float hold[4] = {}, enc = 1e-3f, dec = 1e-3f;
    } side[2];
    double sr = 48000;
    Smooth sOn, sTrim, sLow, sHigh, sFader, sMaster, sTape, sTapeOn, sDbx, sJack;
    Drifter flutter; Noise rng;
    float gain = 1, push = 1, last = 1, fade = 0, rms = 0, makeup = 0, owed = 0, usual = 1, owedFor[4] = {}, top = 0, eqLow = -9, eqHigh = -9, fu = 0, fv = 0, move = 0, to = 0, sway = 0;
    int speed = 0, speedNow = -1, tick = 0;
    bool awake = false;

    // What an ordinary guitar loses or gains on the way through: notes of five strengths through the four limits.
    float giveBack() const {
        const float eq = dbToGain(0.5f * (response(150, double(eqLow), double(eqHigh), false) + response(330, double(eqLow), double(eqHigh), false)) - 1.7f);
        float in = 0, out = 0;
        for (float a : {0.025f, 0.045f, 0.08f, 0.13f, 0.20f})
            for (int i = 0; i < 12; ++i) {
                const float x = a * usual * sinTurn((i + 0.5) / 12.0); float y = rail(x * gain, parts.up1, parts.down1);
                y = rail(-y * eq, parts.upN, parts.downN); y = rail(-y * push, parts.upN, parts.downN); y = rail(y * last, parts.upN, parts.downN);
                in += x * x; out += y * y;
            }
        return std::sqrt(in / (out + 1e-12f)) / kVolts;
    }
    // The channel strip, in volts from the jack to the line output.
    float strip(Side& q, float v) {
        return q.out.hp(q.over.process(v, [&](float s) {
            s = q.c4.hp(rail(s * gain, parts.up1, parts.down1));                                       // U101, uPC4570
            s = q.c11.hp(q.tone.process(s, parts.upN, parts.downN));                                   // U102B, NJM4565, turns the signal over
            s = q.c13.hp(rail(-s * push, parts.upN, parts.downN));                                     // U102A, and back
            return rail(s * last, parts.upN, parts.downN);                                             // the mix bus and U106 turn it over twice
        }));
    }
    // Straight up to the supply, then flat: an op-amp's feedback holds it linear until it runs out of room.
    static float rail(float x, float up, float down) {
        const float lim = x > 0 ? up : down, u = x / lim, a = u * u;
        if (a < 0.16f) return x;                                              // nowhere near: a millionth off
        if (a > 64.f) return x > 0 ? up : -down;
        const float q = a * a;                                                // u / (1 + u^12)^(1/12)
        return x * std::sqrt(std::sqrt(invCbrt(1.f + q * q * q)));
    }

    void record(float (&y)[2], float tape, float rolling, float nr) {
        top = std::max(std::max(std::fabs(y[0]), std::fabs(y[1])), top * fade);
        const float ref = std::max(top, 0.01f), hit = dbToGain(-9.f + 21.f * tape) / ref, back = 1.f / hit;      // 1 = the level Tascam calls 0 dB, as a peak
        for (int c = 0; c < 2; ++c) {
            Side& q = side[c];
            const float x = y[c] * hit;
            // dbx II. The encoder listens to its own output and the decoder to the tape, so with a perfect tape they cancel.
            const float ge = std::min(60.f, 1.f / std::sqrt(q.enc + 1e-7f)), coded = q.emph.process(x) * ge * kCode;
            float w = q.wEnc2.process(q.wEnc.process(coded)); q.enc += rms * (w * w * kWeigh - q.enc);
            float v = x + nr * (coded - x);
            v = q.boost.process(v);
            v = q.iron.process(v, [&](float s) { return magnet(q, s); });
            v = q.loss2.process(q.loss.process(q.bump.process(q.cut.process(v)))) + 0.0025f * rng.bi();      // hiss: 55 dB under, unweighted [S]
            w = q.wDec2.process(q.wDec.process(v)); q.dec += rms * (w * w * kWeigh - q.dec);
            const float open = q.deemph.process(v / kCode) * std::sqrt(q.dec + 1e-7f);
            q.line.push((v + nr * (open - v)) * back);
            const float t = q.line.cubic(3.0 * sr / 48000 + double(sway * (2.6f + move)));
            y[c] += rolling * (t - y[c]);
        }
    }
    // Magnetised tape: saturates, and a little of where it was stays. 1 to 2 % third harmonic at 0 dB [S].
    static float magnet(Side& q, float s) {
        static constexpr float R[4] = {0.006f, 0.02f, 0.05f, 0.12f}, W[4] = {0.045f, 0.035f, 0.025f, 0.015f};
        float m = 0.88f * s;
        for (int i = 0; i < 4; ++i) { q.hold[i] = std::max(s - R[i], std::min(s + R[i], q.hold[i])); m += W[i] * q.hold[i]; }
        const float d = 0.42f * m;
        return m / std::sqrt(std::sqrt(1.f + d * d * (1.75f + d * d)));
    }
    static constexpr float kCode = 1.f, kWeigh = 0.6f;

    // ---- the parts
    static void bilinear(double rate, double n0, double n1, double n2, double d0, double d1, double d2, Biquad& b) {     // (n0 + n1 s + n2 s2) / (d0 + d1 s + d2 s2)
        const double K = 2 * rate, K2 = K * K;
        b.norm(n0 + n1 * K + n2 * K2, 2 * (n0 - n2 * K2), n0 - n1 * K + n2 * K2, d0 + d1 * K + d2 * K2, 2 * (d0 - d2 * K2), d0 - d1 * K + d2 * K2);
    }
    static double rc(double r, double c) { return r * c; }
    void loadJack() {
        // A single coil (2.8 H, 6.5k), its pots and three metres of cable [E], into this jack instead of a 1 MOhm one.
        const double L = 2.8, R = 6500, g1 = 1 / 125e3 + 1e-6, c1 = 580e-12, g2 = 1 / 125e3 + 1 / 51e3, c2 = 560e-12 + 1500e-12;
        for (Side& q : side) bilinear(sr, 1 + R * g1, L * g1 + R * c1, L * c1, 1 + R * g2, L * g2 + R * c2, L * c2, q.jack);
    }
    void loadDbx() {
        const double z = rc(30.2e3, 15e-9), p = rc(6.2e3, 15e-9), wz = rc(11e3, 33e-9), wp = rc(1e3, 33e-9), h = rc(91e3, 50e-9), t = 1 / (2 * kPi * 10200);
        for (Side& q : side) {
            bilinear(sr, 1, z, 0, 1, p, 0, q.emph); bilinear(sr, 1, p, 0, 1, z, 0, q.deemph);                     // +14 dB above 1.7 kHz, and back
            for (Biquad* b : {&q.wEnc, &q.wDec}) bilinear(sr, 0, h, h * wz, 1, h + wp, h * wp, *b);               // what the level detector hears: rumble out, treble up
            for (Biquad* b : {&q.wEnc2, &q.wDec2}) bilinear(sr, 1, 0, 0, 1, 1.4 * t, t * t, *b);
        }
    }
    void loadSpeed() {
        speedNow = speed;
        static const double top3[3] = {17500, 13600, 7000}, lift[3] = {8, 10, 12}, bumpHz[3] = {62, 48, 40};       // 16 and 12.5 kHz within 3 dB [S]; slow isn't specified [E]
        const int i = std::max(0, std::min(2, speed));
        for (Side& q : side) {
            q.boost.highshelf(sr, 4500, lift[i]); q.cut.highshelf(sr, 4500, -lift[i]);                             // the record amplifier's treble, L101 and friends: into the tape and out again
            q.bump.peak(sr, bumpHz[i], 0.9, 1.6);
            const double f = std::min(top3[i], sr * 0.45); q.loss.lowpass(sr, f, 0.54); q.loss2.lowpass(sr, f, 1.31);
        }
        sway = (i == 0 ? 0.0005f : i == 1 ? 0.0007f : 0.0015f) * float(sr) * 0.052f;                                 // 0.05 and 0.07 % weighted [S]
    }
    void loadEq(double lo, double hi) { eqLow = float(2 * lo - 1); eqHigh = float(2 * hi - 1); for (Side& q : side) q.tone.set(sr * 8, lo, hi); }
};

} // namespace lofi
