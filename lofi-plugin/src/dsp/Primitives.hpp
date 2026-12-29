// Building blocks shared by the lofi chain and the Rockman chain.
// No framework dependency, no allocation after prepare().
#pragma once

#include "FastMath.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace lofi {

constexpr double kPi = 3.14159265358979323846;

inline float dbToGain(float db) { return fastExp2(db * 0.166096405f); }
inline float gainToDb(float g) { return 20.0f * std::log10(std::max(g, 1e-9f)); }
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }

// Slow random movement around 0, about 1 on average, as fast as `hz`: two one-pole filters on noise.
struct Drifter {
    float a = 0, g = 0;
    void set(double rate, double hz) {
        const double r = 1.0 - std::exp(-2.0 * kPi * hz / rate);
        a = float(r); g = float(std::sqrt(3.0 * (2 - r) * (2 - r) * (2 - r) / (r * (2 - 2 * r + r * r))));
    }
    float next(float& u, float& v, float noise) const { u += a * (noise * g - u); v += a * (u - v); return v < -2.5f ? -2.5f : v > 2.5f ? 2.5f : v; }     // noise: -1..1
};

// ---------------------------------------------------------------- smoothing

struct Smooth {
    float y = 0.f, target = 0.f, a = 1.f;
    void prepare(double sr, float ms) { a = 1.f - std::exp(-1.f / (float(sr) * ms * 0.001f)); }
    void set(float v) { target = v; }
    void snap() { y = target; }
    float next() {
        y += a * (target - y);
        if (std::fabs(target - y) < 1e-7f) y = target;
        return y;
    }
    bool isZero() const { return y == 0.f && target == 0.f; }
};

struct Noise {
    uint32_t s = 0x9E3779B9u;
    uint32_t u32() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
    float uni() { return float(u32() >> 8) * (1.f / 16777216.f); }   // 0..1
    float bi() { return uni() * 2.f - 1.f; }                          // -1..1
};

inline float softClip(float x) { return x / std::sqrt(1.f + x * x * 0.6f); }

// ---------------------------------------------------------------- filters

struct Biquad {
    double b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0;
    void reset() { z1 = z2 = 0; }
    float process(float in) {
        const double x = in, y = b0 * x + z1;
        z1 = b1 * x - a1 * y + z2;
        z2 = b2 * x - a2 * y;
        return float(y);
    }
    void norm(double B0, double B1, double B2, double A0, double A1, double A2) {
        const double i = 1.0 / A0;
        b0 = B0 * i; b1 = B1 * i; b2 = B2 * i; a1 = A1 * i; a2 = A2 * i;
    }
    static double w(double sr, double f) { return 2.0 * kPi * std::min(f, sr * 0.49) / sr; }
    void lowpass(double sr, double f, double q) {
        const double o = w(sr, f), c = std::cos(o), al = std::sin(o) / (2 * q);
        norm((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + al, -2 * c, 1 - al);
    }
    void highpass(double sr, double f, double q) {
        const double o = w(sr, f), c = std::cos(o), al = std::sin(o) / (2 * q);
        norm((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + al, -2 * c, 1 - al);
    }
    void bandpass(double sr, double f, double q) {
        const double o = w(sr, f), c = std::cos(o), al = std::sin(o) / (2 * q);
        norm(al, 0, -al, 1 + al, -2 * c, 1 - al);
    }
    void peak(double sr, double f, double q, double db) {
        const double A = std::pow(10.0, db / 40), o = w(sr, f), c = std::cos(o), al = std::sin(o) / (2 * q);
        norm(1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A);
    }
    void lowshelf(double sr, double f, double db, double s = 0.7) {
        const double A = std::pow(10.0, db / 40), o = w(sr, f), c = std::cos(o);
        const double al = std::sin(o) / 2 * std::sqrt((A + 1 / A) * (1 / s - 1) + 2), k = 2 * std::sqrt(A) * al;
        norm(A * ((A + 1) - (A - 1) * c + k), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - k),
             (A + 1) + (A - 1) * c + k, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - k);
    }
    void highshelf(double sr, double f, double db, double s = 0.7) {
        const double A = std::pow(10.0, db / 40), o = w(sr, f), c = std::cos(o);
        const double al = std::sin(o) / 2 * std::sqrt((A + 1 / A) * (1 / s - 1) + 2), k = 2 * std::sqrt(A) * al;
        norm(A * ((A + 1) + (A - 1) * c + k), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - k),
             (A + 1) - (A - 1) * c + k, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - k);
    }
};

struct OnePole {
    float a = 1.f, y = 0.f;
    void cutoff(double sr, double f) { a = 1.f - float(std::exp(-2.0 * kPi * std::min(f, sr * 0.49) / sr)); }
    void reset() { y = 0.f; }
    float lp(float x) { y += a * (x - y); return y; }
    float hp(float x) { return x - lp(x); }
};

// Zero-delay state-variable filter; safe to sweep while audio runs.
struct Svf {
    float g = 0, k = 1, a1 = 0, a2 = 0, a3 = 0, s1 = 0, s2 = 0;
    void reset() { s1 = s2 = 0; }
    void set(double sr, double f, double q) {
        g = float(std::tan(kPi * std::min(f, sr * 0.48) / sr)); k = float(1.0 / q);
        a1 = 1.f / (1.f + g * (g + k)); a2 = g * a1; a3 = g * a2;
    }
    float lp(float x) { tick(x); return v2; }
    float hp(float x) { tick(x); return x - k * v1 - v2; }
private:
    float v1 = 0, v2 = 0;
    void tick(float x) {
        const float v3 = x - s2;
        v1 = a1 * s1 + a2 * v3;
        v2 = s2 + a2 * s1 + a3 * v3;
        s1 = 2 * v1 - s1;
        s2 = 2 * v2 - s2;
    }
};

// ---------------------------------------------------------------- delay line

struct Delay {
    std::vector<float> b;
    int mask = 0, w = 0;
    void prepare(int minLen) {
        int n = 1;
        while (n < minLen + 8) n <<= 1;
        b.assign(size_t(n), 0.f);
        mask = n - 1; w = 0;
    }
    void reset() { std::fill(b.begin(), b.end(), 0.f); }
    void push(float x) { w = (w + 1) & mask; b[size_t(w)] = x; }
    float at(int d) const { return b[size_t((w - d) & mask)]; }        // d = 0 is the newest sample
    float lin(float d) const {
        const int i = int(d);
        const float f = d - float(i);
        return at(i) + f * (at(i + 1) - at(i));
    }
    float cubic(double d) const {                                       // 4-point Hermite, needs d >= 1
        const int i = int(d);
        const float f = float(d - i);
        const float xm = at(i - 1), x0 = at(i), x1 = at(i + 1), x2 = at(i + 2);
        const float c = (x1 - xm) * 0.5f, v = x0 - x1, ww = c + v, a = ww + v + (x2 - x0) * 0.5f, bn = ww + a;
        return ((a * f - bn) * f + c) * f + x0;
    }
};

struct Allpass {
    Delay d;
    int len = 1;
    float g = 0.6f;
    void prepare(int n, float gain) { len = std::max(1, n); g = gain; d.prepare(len + 2); }
    void reset() { d.reset(); }
    float process(float x) {
        const float z = d.at(len - 1);
        const float v = x - g * z;
        d.push(v);
        return z + g * v;
    }
};

// ---------------------------------------------------------------- oversampling

// Polyphase half-band IIR (elliptic, two all-pass branches). Adds no reportable latency.
struct Halfband {
    static constexpr int kMax = 12;
    int n = 0;
    float c[kMax] = {}, x[kMax] = {}, y[kMax] = {}, dx[kMax] = {}, dy[kMax] = {};

    void design(int coefs, double transition) {
        n = coefs;
        double k = std::tan((1 - transition * 2) * kPi / 4);
        k *= k;
        const double r = std::pow(1 - k * k, 0.25), e = 0.5 * (1 - r) / (1 + r), e4 = e * e * e * e;
        const double q = e * (1 + e4 * (2 + e4 * (15 + 150 * e4)));
        const int order = coefs * 2 + 1;
        for (int i = 0; i < coefs; ++i) {
            const int ci = i + 1;
            double num = 0, den = 0, t = 1;
            for (int j = 0, s = 1; std::fabs(t) > 1e-100 && j < 60; ++j, s = -s) {
                t = std::pow(q, double(j) * (j + 1));
                num += s * t * std::sin((j * 2 + 1) * ci * kPi / order);
            }
            t = 1;
            for (int j = 1, s = -1; std::fabs(t) > 1e-100 && j < 60; ++j, s = -s) {
                t = std::pow(q, double(j) * j);
                den += s * t * std::cos(j * 2 * ci * kPi / order);
            }
            const double ww = num * std::pow(q, 0.25) / (den + 0.5), w2 = ww * ww;
            const double xx = std::sqrt((1 - w2 * k) * (1 - w2 / k)) / (1 + w2);
            c[i] = float((1 - xx) / (1 + xx));
        }
        reset();
    }
    void reset() { for (int i = 0; i < kMax; ++i) x[i] = y[i] = dx[i] = dy[i] = 0.f; }
    void up(float in, float& o0, float& o1) {
        float s[2] = {in, in};
        run(s, x, y);
        o0 = s[0]; o1 = s[1];
    }
    float down(float i0, float i1) {
        float s[2] = {i1, i0};
        run(s, dx, dy);
        return 0.5f * (s[0] + s[1]);
    }
private:
    void run(float (&s)[2], float* px, float* py) {
        for (int i = 0; i < n; ++i) {
            float& v = s[i & 1];
            const float t = (v - py[i]) * c[i] + px[i];
            px[i] = v; py[i] = t; v = t;
        }
    }
};

struct Oversampler4 {
    Halfband a, b;
    void prepare() { a.design(10, 0.02); b.design(5, 0.12); }
    void reset() { a.reset(); b.reset(); }
    template <class F> float process(float in, F&& f) {
        float u[2], v[4];
        a.up(in, u[0], u[1]);
        b.up(u[0], v[0], v[1]);
        b.up(u[1], v[2], v[3]);
        for (float& s : v) s = f(s);
        const float d0 = b.down(v[0], v[1]), d1 = b.down(v[2], v[3]);
        return a.down(d0, d1);
    }
};

struct Oversampler8 {
    Halfband a, b, c;
    void prepare() { a.design(10, 0.02); b.design(5, 0.12); c.design(4, 0.19); }
    void reset() { a.reset(); b.reset(); c.reset(); }
    template <class F> float process(float in, F&& f) {
        float u[2], v[4], w[8];
        a.up(in, u[0], u[1]);
        for (int i = 0; i < 2; ++i) b.up(u[i], v[2 * i], v[2 * i + 1]);
        for (int i = 0; i < 4; ++i) c.up(v[i], w[2 * i], w[2 * i + 1]);
        for (float& s : w) s = f(s);
        for (int i = 0; i < 4; ++i) v[i] = c.down(w[2 * i], w[2 * i + 1]);
        for (int i = 0; i < 2; ++i) u[i] = b.down(v[2 * i], v[2 * i + 1]);
        return a.down(u[0], u[1]);
    }
};

// ---------------------------------------------------------------- pitch shifter

// Low-latency polyphonic pitch shifter: a read head drifts against the write
// head and is spliced back by the lag whose waveform matches best, so chords
// stay in phase across the splice. A fresh pick attack snaps the head to the
// shortest delay, which keeps attacks tight and stops them being skipped.
template <int CH> struct SpliceShifter {
    void prepare(double sampleRate, float minLagMs = 3.5f, float maxLagMs = 28.f, float winMs = 12.f) {
        sr = sampleRate;
        dMin = float(sr * 0.0025);
        dMax = float(sr * (maxLagMs + 6.f) * 0.001);
        lagMin = int(sr * minLagMs * 0.001); lagMax = int(sr * maxLagMs * 0.001);
        win = int(sr * winMs * 0.001);
        stride = std::max(1, int(sr / 12000.0));
        fadeLen = int(sr * 0.007);
        for (auto& l : line) l.prepare(int(dMax + float(lagMax + win)) + 64);
        mono.prepare(int(dMax + float(lagMax + win)) + 64);
        fastA = 1.f - std::exp(-1.f / float(sr * 0.0006));
        fastR = 1.f - std::exp(-1.f / float(sr * 0.012));
        slowA = 1.f - std::exp(-1.f / float(sr * 0.030));
        engage.prepare(sr, 8.f);
        reset();
    }
    void reset() {
        for (auto& l : line) l.reset();
        mono.reset();
        d = dMin; dOld = dMin; fade = 0; fast = slow = 0; hold = 0; corr = 1; onset = alerted = false;
        engage.y = engage.target;
    }
    void setSemitones(float st) {
        ratio = std::pow(2.0, double(st) / 12.0);
        engage.set(std::fabs(st) < 0.005f ? 0.f : 1.f);
    }
    void alert() { if (hold <= 0) { alerted = true; hold = int(sr * 0.045); } }   // a new note was heard elsewhere in the spectrum
    void process(float (&x)[CH]) {
        float m = 0;
        for (int c = 0; c < CH; ++c) { line[c].push(x[c]); m += x[c]; }
        mono.push(m);
        const float on = engage.next();
        trackOnset(m);
        if (on == 0.f) { d = dMin; fade = 0; return; }

        const double drift = 1.0 - ratio;
        d += drift;
        if (fade > 0) dOld += drift;
        if (fade == 0) {
            if (drift > 0 && (onset || alerted) && d > dMin * 2) jumpTo(dMin, int(sr * 0.0025), 0.f);
            else if (drift > 0 && d >= dMax) splice(-1);
            else if (drift < 0 && d <= dMin - drift * fadeLen) splice(+1);
            alerted = false;          // an attack that lands inside a crossfade waits for it to end
        }
        onset = false;

        float gNew = 1.f, gOld = 0.f;
        if (fade > 0) {
            const float t = float(fade) / float(fadeN);
            gOld = 0.5f - 0.5f * cosTurn(0.5 * double(t));
            gNew = 1.f - gOld;
            const float n = 1.f / std::sqrt(gNew * gNew + gOld * gOld + 2.f * gNew * gOld * corr);
            gNew *= n; gOld *= n;
            --fade;
        }
        const double rn = std::max(1.0, d), ro = std::max(1.0, dOld);
        for (int c = 0; c < CH; ++c) {
            float y = gNew * line[c].cubic(rn);
            if (gOld != 0.f) y += gOld * line[c].cubic(ro);
            x[c] += on * (y - x[c]);
        }
    }
private:
    Delay line[CH], mono;
    double sr = 48000, ratio = 1, d = 0, dOld = 0;
    float dMin = 0, dMax = 0, fast = 0, slow = 0, fastA = 0, fastR = 0, slowA = 0, corr = 1;
    int lagMin = 0, lagMax = 0, win = 0, stride = 1, fadeLen = 0, fadeN = 1, fade = 0, hold = 0;
    bool onset = false, alerted = false;
    Smooth engage;

    void trackOnset(float m) {
        const float r = std::fabs(m);
        fast += (r > fast ? fastA : fastR) * (r - fast);
        slow += slowA * (fast - slow);
        if (hold > 0) --hold;
        else if (fast > 0.004f && fast > slow * 2.6f) { onset = true; hold = int(sr * 0.060); }
    }
    void jumpTo(double nd, int len, float c) {
        dOld = d; d = nd; fadeN = fade = std::max(8, len); corr = c;
    }
    float match(int ref, int lagged) const {
        float xy = 0, yy = 1e-9f, xx = 1e-9f;
        for (int i = 0; i < win; i += stride) {
            const float a = mono.at(ref + i), b = mono.at(lagged + i);
            xy += a * b; yy += b * b; xx += a * a;
        }
        return xy / std::sqrt(xx * yy);
    }
    void splice(int dir) {
        const int ref = int(d);
        int best = lagMin;
        float bestC = -2.f;
        const int hi = dir < 0 ? std::min(lagMax, ref - int(dMin)) : lagMax;
        for (int l = lagMin; l <= hi; l += stride) {
            const float c = match(ref, ref + dir * l);
            // Favour long jumps slightly: fewer splices per second.
            if (c + 0.02f * float(l) / float(lagMax) > bestC) { bestC = c + 0.02f * float(l) / float(lagMax); best = l; }
        }
        const int c0 = best;
        bestC = -2.f;
        for (int l = std::max(lagMin, c0 - stride); l <= std::min(hi, c0 + stride); ++l) {
            const float c = match(ref, ref + dir * l);
            if (c > bestC) { bestC = c; best = l; }
        }
        double frac = 0;
        if (best > lagMin && best < hi) {
            const float a = match(ref, ref + dir * (best - 1)), c = match(ref, ref + dir * (best + 1));
            const float den = a - 2 * bestC + c;
            if (std::fabs(den) > 1e-9f) frac = clampf(0.5f * (a - c) / den, -0.5f, 0.5f);
        }
        jumpTo(d + dir * (best + frac), fadeLen, clampf(bestC, 0.f, 1.f));
    }
};

// Band-split wrapper. Each band finds its own splice point, so a splice only has to
// suit the one or two notes in that band instead of a whole chord. Linkwitz-Riley
// splits with all-pass compensation sum back flat.
#ifndef LOFI_SHIFT_XOVER
#define LOFI_SHIFT_XOVER 120.0, 175.0, 235.0, 320.0, 480.0, 900.0
#endif
template <int CH> struct PitchShifter {
    static constexpr double kFc[] = {LOFI_SHIFT_XOVER};
    static constexpr int X = int(sizeof(kFc) / sizeof(kFc[0])), B = X + 1;

    void prepare(double sr) {
        for (int x = 0; x < X; ++x) {
            Biquad l, h, a;
            l.lowpass(sr, kFc[x], 0.70710678); h.highpass(sr, kFc[x], 0.70710678);
            const double o = Biquad::w(sr, kFc[x]), c = std::cos(o), al = std::sin(o) / (2 * 0.70710678);
            a.norm(1 - al, -2 * c, 1 + al, 1 + al, -2 * c, 1 - al);
            for (int ch = 0; ch < CH; ++ch) {
                for (int k = 0; k < 2; ++k) { lp[ch][x][k] = l; hp[ch][x][k] = h; }
                for (int k = 0; k < X; ++k) ap[ch][k][x] = a;
            }
        }
        for (int i = 0; i < B; ++i) {
            const float centre = float(i == 0 ? 80.0 : (i == X ? kFc[X - 1] * 1.6 : std::sqrt(kFc[i - 1] * kFc[i])));
            const float period = 1000.f / centre;
            band[i].prepare(sr, std::max(2.f, period * 0.8f), clampf(period * 7.f, 26.f, 36.f), clampf(period * 2.2f, 11.f, 20.f));
        }
        engage.prepare(sr, 8.f);
        fA = 1.f - std::exp(-1.f / float(sr * 0.0004)); fR = 1.f - std::exp(-1.f / float(sr * 0.010)); sA = 1.f - std::exp(-1.f / float(sr * 0.040));
        holdN = int(sr * 0.050);
        reset();
    }
    void reset() {
        fast = slow = last = last2 = 0; hold = 0;
        for (int c = 0; c < CH; ++c)
            for (int x = 0; x < X; ++x) {
                for (int k = 0; k < 2; ++k) { lp[c][x][k].reset(); hp[c][x][k].reset(); }
                for (int k = 0; k < X; ++k) ap[c][k][x].reset();
            }
        for (auto& b : band) b.reset();
        engage.y = engage.target;
    }
    void setSemitones(float st) {
        for (auto& b : band) b.setSemitones(st);
        engage.set(std::fabs(st) < 0.005f ? 0.f : 1.f);
    }
    void process(float (&x)[CH]) {
        const float on = engage.next();
        if (on == 0.f && asleep) return;
        if (asleep) { asleep = false; const float t = engage.y; reset(); engage.y = t; }
        // Attacks are clearest in the highs, where a ringing chord has already faded.
        float m = 0;
        for (int c = 0; c < CH; ++c) m += x[c];
        const float e = std::fabs(m - 2.f * last + last2); last2 = last; last = m;
        fast += (e > fast ? fA : fR) * (e - fast);
        slow += sA * (fast - slow);
        if (hold > 0) --hold;
        else if (fast > 2e-5f && fast > slow * 3.f) { hold = holdN; for (int i = kAlertFrom; i < B; ++i) band[i].alert(); }
        float b[B][CH], sum[CH] = {};
        for (int c = 0; c < CH; ++c) {
            float rest = x[c];
            for (int i = 0; i < X; ++i) {
                float lo = rest;
                for (int k = 0; k < 2; ++k) { lo = lp[c][i][k].process(lo); rest = hp[c][i][k].process(rest); }
                for (int j = i + 1; j < X; ++j) lo = ap[c][i][j].process(lo);
                b[i][c] = lo;
            }
            b[X][c] = rest;
        }
        for (int i = 0; i < B; ++i) { band[i].process(b[i]); for (int c = 0; c < CH; ++c) sum[c] += b[i][c]; }
        for (int c = 0; c < CH; ++c) x[c] += on * (sum[c] - x[c]);
        if (on == 0.f) asleep = true;
    }
private:
    SpliceShifter<CH> band[B];
    Biquad lp[CH][X][2], hp[CH][X][2], ap[CH][X][X];
    Smooth engage;
    static constexpr int kAlertFrom = 5;       // bands above about 480 Hz; the bass keeps its own, calmer detector
    float fast = 0, slow = 0, last = 0, last2 = 0, fA = 0, fR = 0, sA = 0;
    int hold = 0, holdN = 0;
    bool asleep = true;
};

} // namespace lofi
