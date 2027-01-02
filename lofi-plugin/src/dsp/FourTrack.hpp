// A cassette four-track of 1990, built from its service manual: a channel strip played far too loud, and the tape behind it.
// Figures marked [S] are read off the schematic or the specification pages, [E] are estimates.
//   Jack   50 kOhm and 1500 pF across the pickup [S]. An ordinary instrument input is 1 MOhm, so here the pickup's own peak
//          falls from about 3.5 kHz to 1.4 kHz and everything above it goes. Most of the dark, rubbery sound is this.
//   Trim   not a volume control but the first op-amp's feedback: 1 to 101 times [S].
//   Clip   three op-amps between 0 and 10 V, resting at 5 [S]. There is nothing soft about them.
//   EQ     the real network, all four capacitors of it, between the first clip and the second [S].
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
    float tape = 0.f;                // 0 off, then how hard the tape is hit
    int speed = 0;                   // 0 high 9.5 cm/s, 1 normal 4.8, 2 slow 2.4
    bool dbx = true, jack = true;
};

class FourTrack {
public:
    static constexpr float kVolts = 1.6f;                                    // a guitar peaking at -10 dBFS is half a volt [E]

    // How far each op-amp swings before its supply stops it, volts up and down from its resting point.
    struct Parts { float up1 = 3.5f, down1 = 3.3f, up2 = 4.0f, down2 = 3.9f, up3 = 4.0f, down3 = 3.9f; } parts;      // [E]

    void prepare(double s) {
        sr = s;
        for (Side& q : side) { q.over.prepare(); q.iron.prepare(); q.line.prepare(int(sr * 0.004)); for (OnePole* f : {&q.c4, &q.c11}) f->cutoff(sr * 8, 3.0); q.out.cutoff(sr, 3.0); }
        for (Smooth* m : {&sOn, &sTrim, &sLow, &sHigh, &sFader, &sTape, &sTapeOn, &sDbx, &sJack}) m->prepare(sr, 20);
        const auto k = [&](double t) { return 1.f - std::exp(-1.f / float(sr * t)); };
        slow = k(1.2); fade = std::exp(-1.f / float(sr * 4.0)); rms = k(0.031);      // 22 uF and the 18.4 uA the manual has you set [S]
        flutter.set(sr / 32, 3.0);
        loadJack(); loadDbx(); speedNow = -1; loadSpeed(); eqLow = -9; loadEq(0.5, 0.5);
        reset();
    }
    void reset() {
        for (Side& q : side) { q.over.reset(); q.iron.reset(); q.line.reset(); for (Biquad* b : {&q.jack, &q.emph, &q.deemph, &q.wEnc, &q.wDec, &q.wEnc2, &q.wDec2, &q.boost, &q.cut, &q.bump, &q.loss, &q.loss2}) b->reset(); for (OnePole* f : {&q.c4, &q.c11, &q.out}) f->reset(); std::fill(q.z, q.z + 4, 0.0); std::fill(q.hold, q.hold + 4, 0.f); q.enc = q.dec = 1e-3f; }
        before = after = 1e-9f; top = 0; rng = Noise(); fu = fv = 0; move = to = 0; tick = 0;
    }
    void set(const FourTrackSettings& p) {
        sOn.set(p.on ? 1.f : 0.f); sTrim.set(p.trim); sLow.set(p.low); sHigh.set(p.high); sFader.set(p.fader);
        sTape.set(p.tape); sTapeOn.set(p.tape > 0.005f ? 1.f : 0.f); sDbx.set(p.dbx ? 1.f : 0.f); sJack.set(p.jack ? 1.f : 0.f); speed = p.speed;
    }
    void snap() { for (Smooth* m : {&sOn, &sTrim, &sLow, &sHigh, &sFader, &sTape, &sTapeOn, &sDbx, &sJack}) m->snap(); }

    void process(float& l, float& r) {
        const float on = sOn.next(), trim = sTrim.next(), low = sLow.next(), high = sHigh.next(), fader = sFader.next(), tape = sTape.next(), rolling = sTapeOn.next(), nr = sDbx.next(), jack = sJack.next();
        if (on == 0.f) { if (awake) { reset(); awake = false; } return; }
        awake = true;
        if (--tick <= 0) {
            tick = 32;
            if (std::fabs(low - eqLow) + std::fabs(high - eqHigh) > 1e-4f) loadEq(0.5 + 0.5 * double(low), 0.5 + 0.5 * double(high));
            gain = dbToGain(40.f * trim); push = 2.3404f * dbToGain(40.f * (fader - 1.f));              // 110k over 47k [S]; the slide, 40 dB of it
            if (speed != speedNow) loadSpeed();
            to = flutter.next(fu, fv, rng.bi());
        }
        move += 0.02f * (to - move);
        const float x[2] = {l, r}; float y[2];
        for (int c = 0; c < 2; ++c) {
            Side& q = side[c];
            float v = x[c] * kVolts;
            v += jack * (q.jack.process(v) - v);
            v = q.over.process(v, [&](float s) {
                s = q.c4.hp(rail(s * gain, parts.up1, parts.down1));                                                    // uPC4570 [S], how close to its supply it gets [E]
                s = rail(eq(q, s), parts.up2, parts.down2);                                                              // NJM4565
                return q.c11.hp(rail(s * push, parts.up3, parts.down3));
            });
            y[c] = q.out.hp(v);
        }
        // As loud as what went in: the machine's controls change the tone, and the plugin's own Output sets the volume.
        const float m0 = 0.5f * (x[0] + x[1]), m1 = 0.5f * (y[0] + y[1]);
        before += slow * (m0 * m0 - before); after += slow * (m1 * m1 - after);
        const float g = std::sqrt((before + 1e-10f) / (after + 1e-10f));
        y[0] *= g; y[1] *= g;
        if (rolling > 0.f) record(y, tape, rolling, nr);
        l += on * (y[0] - l); r += on * (y[1] - r);
    }

    float testEq(float x) { return eq(side[0], x); }                  // for tests: the EQ stage alone, at eight times the rate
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

private:
    struct Side {
        Oversampler8 over; Oversampler4 iron; Delay line;
        Biquad jack, emph, deemph, wEnc, wDec, wEnc2, wDec2, boost, cut, bump, loss, loss2; OnePole c4, c11, out;
        double z[4] = {}; float hold[4] = {}, enc = 1e-3f, dec = 1e-3f;
    } side[2];
    double sr = 48000, B[5] = {1}, A[5] = {1};
    Smooth sOn, sTrim, sLow, sHigh, sFader, sTape, sTapeOn, sDbx, sJack;
    Drifter flutter; Noise rng;
    float gain = 1, push = 1, slow = 0, fade = 0, rms = 0, before = 1e-9f, after = 1e-9f, top = 0, eqLow = -9, eqHigh = -9, fu = 0, fv = 0, move = 0, to = 0, sway = 0;
    int speed = 0, speedNow = -1, tick = 0;
    bool awake = false;

    // Straight up to the supply, then flat: an op-amp's feedback holds it linear until it runs out of room.
    static float rail(float x, float up, float down) {
        const float lim = x > 0 ? up : down, u = x / lim, a = u * u;
        if (a < 0.16f) return x;                                              // nowhere near: a millionth off
        if (a > 64.f) return x > 0 ? up : -down;
        const float q = a * a;                                                // u / (1 + u^12)^(1/12)
        return x * std::sqrt(std::sqrt(invCbrt(1.f + q * q * q)));
    }
    float eq(Side& q, float in) const {
        const double x = in, y = B[0] * x + q.z[0];
        for (int i = 0; i < 3; ++i) q.z[i] = B[i + 1] * x - A[i + 1] * y + q.z[i + 1];
        q.z[3] = B[4] * x - A[4] * y;
        return float(y);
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
    // Vo/Vi of U102B with its whole network, as polynomials in s, then to this sample rate.
public:
    void loadEq(double lo, double hi) {
        eqLow = float(2 * lo - 1); eqHigh = float(2 * hi - 1);
        const double P = 100e3, C5 = 1.8e-9, C6 = 15e-9, C7 = 15e-9, C9 = 47e-12, R6 = 22e3, R7 = 18e3, R8 = 5.6e3, R9 = 10e3, R12 = 470e3;
        const double Rc = (1 - hi) * P, Rd = hi * P, Ra = (1 - lo) * P, Rb = lo * P;
        struct Poly { double c[5] = {}; };
        const auto mul = [](const Poly& a, const Poly& b) { Poly o; for (int i = 0; i < 5; ++i) for (int j = 0; i + j < 5; ++j) o.c[i + j] += a.c[i] * b.c[j]; return o; };
        const auto add = [](const Poly& a, const Poly& b) { Poly o; for (int i = 0; i < 5; ++i) o.c[i] = a.c[i] + b.c[i]; return o; };
        const auto k = [](double a, double b) { Poly o; o.c[0] = a; o.c[1] = b; return o; };
        const Poly Qh = k(P, C5 * (R9 * P + Rc * Rd)), da = k(1, Ra * C6), db = k(1, Rb * C7), na = k(R6 + Ra, R6 * Ra * C6), nb = k(R7 + Rb, R7 * Rb * C7);
        const Poly Ql = add(mul(k(R8, 0), add(mul(na, db), mul(nb, da))), mul(na, nb));
        const Poly num = add(mul(k(0, Rd * C5), Ql), mul(mul(nb, da), Qh)), den = add(add(mul(k(0, Rc * C5), Ql), mul(mul(na, db), Qh)), mul(mul(k(1 / R12, C9), Qh), Ql));
        const double K = 2 * sr * 8;
        double b[5] = {}, a[5] = {};
        for (int n = 0; n < 5; ++n) {                                        // s^n -> K^n (1-z)^n (1+z)^(4-n)
            double q[5] = {1};
            for (int i = 0; i < 4; ++i) { const double t = i < n ? -1 : 1; for (int j = 4; j > 0; --j) q[j] += t * q[j - 1]; }
            const double Kn = std::pow(K, n);
            for (int j = 0; j < 5; ++j) { b[j] += num.c[n] * Kn * q[j]; a[j] += den.c[n] * Kn * q[j]; }
        }
        for (int j = 0; j < 5; ++j) { B[j] = b[j] / a[0]; A[j] = a[j] / a[0]; }
    }
};

} // namespace lofi
