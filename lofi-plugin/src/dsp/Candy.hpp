// Ear candy: nine small textures that sit on top of the playing. The rack at the end, class Candy, is what the plugin runs.
// x is the finished sound, key the clean guitar at the input (picks are far easier to find there), and every effect only adds
// its own sound to l and r. Stutter and Talk also say how much of the dry sound should stay.
#pragma once

#include "DropShift.hpp"
#include "Primitives.hpp"
#include <array>

namespace lofi::candy {

// Hears a string being picked, also while others ring on: six bands, each comparing now with a moment ago.
class Pick {
public:
    void prepare(double s) {
        sr = s; static const double hz[kB] = {170, 340, 680, 1400, 2800, 5600};
        for (int b = 0; b < kB; ++b) band[b].bandpass(sr, hz[b], 1.1);
        for (int b = 0; b < kB; ++b) { const double ms = std::max(0.0018, 0.9 / hz[b]); up[b] = 1.f - std::exp(-1.f / float(sr * ms)); down[b] = 1.f - std::exp(-1.f / float(sr * std::max(0.010, 3.5 / hz[b]))); }
        lag = 1.f - std::exp(-16.f / float(sr * 0.030)); fade = std::exp(-16.f / float(sr * 3.0)); holdN = int(sr * 0.085 / 16); reset();
    }
    void reset() { for (int b = 0; b < kB; ++b) { band[b].reset(); fast[b] = slow[b] = 0; } top = 0; hold = clock = 0; }
    bool next(float key) {
        for (int b = 0; b < kB; ++b) { const float e = std::fabs(band[b].process(key)); fast[b] += (e > fast[b] ? up[b] : down[b]) * (e - fast[b]); }
        if (++clock < 16) return false;
        clock = 0;
        static constexpr float kSet[3] = {0.5f, 0.2f, 0.04f};                                    // how much has to rise, how little may come from the highs, and how loud
        float all = 1e-9f, rise = 0, high = 0; for (float f : fast) all += f;
        top = std::max(all, top * fade);
        for (int b = 0; b < kB; ++b) {
            const float floor = top * 0.004f, q = std::log2((fast[b] + floor) / (slow[b] + floor)), c = clampf(q - 0.35f, 0.f, 2.f); rise += c; if (b >= 3) high += c;
            slow[b] += (fast[b] > slow[b] ? lag : std::min(1.f, lag * 2.5f)) * (fast[b] - slow[b]);
        }
        if (hold > 0) { --hold; return false; }
        if (all < 4e-4f || all < top * kSet[2] || rise < kSet[0] || high < kSet[1]) return false;
        hold = holdN; return true;
    }
private:
    static constexpr int kB = 6;
    double sr = 48000; Biquad band[kB]; float fast[kB] = {}, slow[kB] = {}, up[kB] = {}, down[kB] = {}, top = 0, lag = 0, fade = 0; int hold = 0, holdN = 0, clock = 0;
};

// Hears which notes are ringing, 90 ms after a pick.
class Notes {
public:
    std::array<float, 4> hz{}; int count = 0;
    void prepare(double s) {
        sr = s; n = s > 60000 ? (s > 120000 ? 16384 : 8192) : 4096;
        fft.init(n); ring.prepare(n); in.assign(size_t(n), 0.f); re.assign(size_t(n / 2 + 1), 0.f); im = re; w.resize(size_t(n));
        for (int i = 0; i < n; ++i) w[size_t(i)] = 0.5f - 0.5f * float(std::cos(2 * kPi * i / n));
        reset();
    }
    void reset() { ring.reset(); wait = 0; count = 0; }
    // drop: how far the guitar is being tuned down, in semitones. True when the notes of a fresh pick are in.
    bool next(float key, bool picked, float drop) {
        ring.push(key);
        if (picked) wait = int(sr * 0.090);
        if (wait == 0 || --wait > 0) return false;
        listen(std::exp2(-drop / 12.f));
        return count > 0;
    }
private:
    double sr = 48000; int n = 4096, wait = 0; FftR fft; Delay ring; std::vector<float> in, re, im, w;
    void listen(float ratio) {
        for (int i = 0; i < n; ++i) in[size_t(i)] = ring.at(n - 1 - i) * w[size_t(i)];
        fft.forward(in.data(), re.data(), im.data());
        const float bin = float(sr / n); const int lo = int(75.f / bin), hi = int(1100.f / bin);
        const auto mag = [&](int k) { return std::sqrt(re[size_t(k)] * re[size_t(k)] + im[size_t(k)] * im[size_t(k)]); };
        float best = 1e-9f; for (int k = lo; k <= hi; ++k) best = std::max(best, mag(k));
        count = 0; float amp[4] = {}, raw[4] = {};
        for (int k = lo; k <= hi && count < 4; ++k) {
            const float a = mag(k - 1), b = mag(k), c = mag(k + 1);
            if (b < a || b <= c || b < best * 0.25f) continue;
            const float la = std::log(a + 1e-12f), lb = std::log(b + 1e-12f), lc = std::log(c + 1e-12f), f = (float(k) + 0.5f * (la - lc) / (la - 2 * lb + lc)) * bin;
            bool overtone = false;
            for (int i = 0; i < count; ++i) { const float q = f / raw[i], r = std::round(q); overtone |= r >= 2 && std::fabs(q - r) < 0.035f * r * 0.5f && b < amp[i] * 2.5f; }
            // A string has overtones; a resonance of the guitar's body rings alone.
            const auto peakAt = [&](float q) { const int m = int(q / bin + 0.5f), wide = std::max(1, int(q * 0.006f / bin)); float t = 0; for (int i = m - wide; i <= m + wide; ++i) if (i > 1 && i < n / 2 - 1 && mag(i) >= mag(i - 1) && mag(i) >= mag(i + 1)) t = std::max(t, mag(i)); return t; };
            const float two = peakAt(2 * f), three = peakAt(3 * f);
            if (overtone || std::max(two, three) < b * 0.30f) continue;
            raw[count] = f; amp[count] = b; hz[size_t(count++)] = f * ratio;
        }
    }
};

inline float octaveInto(float f, float lo) { while (f < lo) f *= 2; while (f >= 2 * lo) f *= 0.5f; return f; }

// 1. HALO: an octave-up glow that blooms behind every note and climbs as it fades.
class Halo {
public:
    void prepare(double s) {
        sr = s;
        static const int len[8] = {1423, 1789, 2137, 2557, 2999, 3467, 3907, 4463};
        for (int i = 0; i < 8; ++i) { n[i] = int(len[i] * sr / 48000); d[i].prepare(n[i] + 4); damp[i].cutoff(sr, 5200); }
        static const int ap[4] = {211, 337, 523, 797};
        for (int i = 0; i < 4; ++i) in[i].prepare(int(ap[i] * sr / 48000), 0.65f);
        tape.prepare(int(sr * 0.25)); hp.highpass(sr, 130, 0.7); lp.lowpass(sr, 6500, 0.7); reset();
    }
    void reset() { for (auto& x : d) x.reset(); for (auto& x : damp) x.reset(); for (auto& x : in) x.reset(); tape.reset(); hp.reset(); lp.reset(); ph = 0; back = 0; }
    void process(float x, float amount, float& l, float& r) {
        tape.push(hp.process(x + back * kClimb));                                                   // the filter sits inside the loop: an octave above nothing is still nothing, so low rumble would build up for ever
        const double win = sr * 0.11; ph += 1.0 / win; if (ph >= 1) ph -= 1;                        // two heads at double speed, crossfading
        const double p2 = ph < 0.5 ? ph + 0.5 : ph - 0.5; const float w = sinTurn(0.5 * ph);
        float y = tape.cubic((1 - ph) * win + 2) * w * w + tape.cubic((1 - p2) * win + 2) * (1 - w * w);
        y = lp.process(y); for (auto& a : in) y = a.process(y);
        float v[8]; for (int i = 0; i < 8; ++i) v[i] = damp[i].lp(d[i].at(n[i] - 1)) * 0.86f;
        for (int h = 1; h < 8; h *= 2) for (int i = 0; i < 8; i += 2 * h) for (int j = i; j < i + h; ++j) { const float a = v[j], b = v[j + h]; v[j] = (a + b) * 0.70710678f; v[j + h] = (a - b) * 0.70710678f; }
        for (int i = 0; i < 8; ++i) d[i].push(v[i] + y * 0.5f);
        const float a = v[0] + v[2] + v[4] + v[6], b = v[1] + v[3] + v[5] + v[7]; back = a;
        l += a * amount * 0.5f; r += b * amount * 0.5f;
    }
private:
    static constexpr float kClimb = 0.10f;                // how much goes round again, an octave higher each time
    double sr = 48000, ph = 0; Delay d[8], tape; int n[8] = {}; OnePole damp[8]; Allpass in[4]; Biquad hp, lp; float back = 0;
};

// 2. GLITTER: every pick throws a handful of tiny bells, tuned to the notes you just played.
class Glitter {
public:
    void prepare(double s) { sr = s; reset(); }
    void reset() { for (auto& b : bell) b = Bell(); rng = Noise(); }
    void throwBells(const Notes& n, float step, float loud) {
        const int many = 5 + int(rng.uni() * 4);
        for (int i = 0; i < many; ++i) {
            Bell* b = &bell[0]; for (auto& c : bell) if (c.env < b->env && c.wait <= 0) b = &c;
            *b = Bell(); b->wait = int(sr * (step * float(i) * 0.5f + 0.012f * rng.uni())); b->env = 1.f;
            const float f = octaveInto(n.hz[size_t(rng.uni() * float(n.count) * 0.999f)], rng.uni() < 0.35f ? 2600.f : 1300.f);
            b->inc = double(f) / sr; b->fall = std::exp(-1.f / float(sr * (0.07 + 0.16 * rng.uni()))); b->gain = loud * (0.5f + 0.5f * rng.uni()) * std::exp2(-0.28f * float(i)) * std::sqrt(1300.f / f);
            const float pan = (i & 1 ? 1.f : -1.f) * (0.35f + 0.6f * rng.uni()); b->l = std::sqrt(0.5f * (1 - pan)); b->r = std::sqrt(0.5f * (1 + pan));
        }
    }
    void process(float amount, float& l, float& r) {
        for (auto& b : bell) {
            if (b.env < 1e-4f) { b.env = 0; continue; }
            if (b.wait > 0) { --b.wait; continue; }
            b.rise += (1.f - b.rise) * 0.012f; b.env *= b.fall; b.hard *= b.fall * b.fall;
            b.ph += b.inc; if (b.ph >= 1) b.ph -= 1; b.ph2 += b.inc * 2.756; if (b.ph2 >= 1) b.ph2 -= 1;
            const float y = b.rise * b.gain * (b.env * sinTurn(b.ph) + (b.inc * 2.756 < 0.4 ? 0.22f * b.hard * sinTurn(b.ph2) : 0.f)) * amount;
            l += y * b.l; r += y * b.r;
        }
    }
private:
    struct Bell { double ph = 0, ph2 = 0, inc = 0; float env = 0, hard = 1, fall = 0, gain = 0, l = 0, r = 0, rise = 0; int wait = 0; };
    double sr = 48000; Bell bell[28]; Noise rng;
};

// 3. WHISPER: breath that speaks the notes. Noise in twelve bands from 900 Hz to 10 kHz, each opened by one of the guitar's, from 75 Hz to 2.5 kHz.
class Whisper {
public:
    void prepare(double s) {
        sr = s; for (int i = 0; i < kB; ++i) { const double f = 75 * std::pow(2.0, i * 0.46), g = std::min(900 * std::pow(2.0, i * 0.32), sr * 0.44); ear[i].bandpass(sr, f, 3.2); for (auto& m : mouth[i]) m.bandpass(sr, g, 3.6); }
        up = 1.f - std::exp(-1.f / float(sr * 0.004)); down = 1.f - std::exp(-1.f / float(sr * 0.075)); reset();
    }
    void reset() { for (int i = 0; i < kB; ++i) { ear[i].reset(); env[i] = 0; for (auto& m : mouth[i]) m.reset(); } }
    void process(float x, float amount, float& l, float& r) {
        const float nl = rng.bi(), nr = rng.bi(); float a = 0, b = 0;
        for (int i = 0; i < kB; ++i) { const float e = std::fabs(ear[i].process(x)) * (1.f + 0.28f * float(i)); env[i] += (e > env[i] ? up : down) * (e - env[i]); a += mouth[i][0].process(nl) * env[i]; b += mouth[i][1].process(nr) * env[i]; }
        l += a * amount; r += b * amount;
    }
private:
    static constexpr int kB = 12; double sr = 48000; Biquad ear[kB], mouth[kB][2]; float env[kB] = {}, up = 0, down = 0; Noise rng;
};

// 4. TAPE STOP: when you stop the strings, the last moment slows down and falls away like a machine switched off.
class TapeStop {
public:
    void prepare(double s) { sr = s; for (auto& t : tape) t.prepare(int(sr * 2.2)); up = 1.f - std::exp(-1.f / float(sr * 0.002)); down = 1.f - std::exp(-1.f / float(sr * 0.022)); fade = std::exp(-1.f / float(sr * 4.0)); every = int(sr * 0.010); reset(); }
    void reset() { for (auto& t : tape) t.reset(); env = top = 0; std::fill(past, past + 16, 0.f); at = clock = 0; t = -1; armed = false; }
    void process(float x, float y, float key, bool picked, float amount, float& l, float& r) {
        tape[0].push(x); tape[1].push(y);
        const float e = std::fabs(key); env += (e > env ? up : down) * (e - env); top = std::max(env, top * fade);
        if (picked) { armed = true; if (t >= 0 && t < 1) cut = std::min(cut, 1.f); cutting = t >= 0; }
        if (++clock >= every) {
            clock = 0; past[at] = env; at = (at + 1) & 15; const float before = past[(at + 3) & 15];       // 130 ms ago
            if (armed && t < 0 && before > top * 0.10f && env < before * 0.22f) { armed = false; t = 0; cut = 1; cutting = false; lag = sr * 0.16; }
        }
        if (t < 0) return;
        const double length = 0.62; t += 1.0 / (sr * length); if (t >= 1 || cut < 0.002f) { t = -1; return; }
        if (cutting) cut *= 1.f - 1.f / float(sr * 0.012);
        const double speed = (1 - t) * (1 - t); lag += 1 - speed;
        const float g = cut * std::min(1.f, float(t) * 40.f) * std::min(1.f, float(1 - t) * 5.f) * amount;
        l += tape[0].cubic(lag) * g; r += tape[1].cubic(lag) * g;
    }
private:
    double sr = 48000, t = -1, lag = 0; Delay tape[2]; float env = 0, top = 0, up = 0, down = 0, fade = 0, past[16] = {}, cut = 1; int at = 0, clock = 0, every = 480; bool armed = false, cutting = false;
};

// 5. STUTTER: now and then a note trips over itself: its first sixteenth repeats, then in halves, and may flip or jump an octave.
class Stutter {
public:
    void prepare(double s) { sr = s; for (auto& t : tape) t.prepare(int(sr * 2.5)); reset(); }
    void reset() { for (auto& t : tape) t.reset(); wait = 0; left = 0; keep = 1; rng = Noise(); rng.s = 77; for (int i = 0; i < 9; ++i) rng.u32(); since = 99; }
    // returns how much of the dry sound stays
    float process(float x, float y, bool picked, float beat, float chance, float amount, float& l, float& r) {
        for (int c = 0; c < 2; ++c) tape[c].push(c ? y : x);
        if (picked && left == 0 && wait == 0 && ++since > 2 && rng.uni() < chance) { seg = int(sr * beat * 0.25); wait = seg; since = 0; }
        if (wait > 0 && --wait == 0) { left = 3 * seg; part = 0; pos = 0; len = seg; rate = 1; back = false; gone = 0; }
        float want = 1;
        if (left > 0) {
            want = 0;
            if (pos >= len) {
                pos = 0; ++part; len = part < 2 ? seg : part < 4 ? seg / 2 : seg / 4; rate = part == 3 || part >= 6 ? 2 : 1; back = part == 2 && rng.uni() < 0.5f;
            }
            // the newest sample is `gone` past the end of the piece, which is `seg` long
            const double in = back ? double(len - pos) : double(pos) * rate; const int edge = std::min(pos, len - pos);
            const float g = std::min(1.f, float(edge) / float(sr * 0.0025)) * amount, pan = part < 2 ? 0.f : (part & 1 ? 0.55f : -0.55f);
            const double d = double(gone) + double(seg) - std::min(in, double(seg - 2)) + 1;
            l += tape[0].cubic(d) * g * (1 - std::max(0.f, pan)); r += tape[1].cubic(d) * g * (1 + std::min(0.f, pan));
            ++pos; ++gone; --left;
        }
        keep += (want - keep) * (1.f / float(sr * 0.0025));
        return 1 - (1 - keep) * std::min(1.f, amount);
    }
private:
    double sr = 48000; Delay tape[2]; int wait = 0, left = 0, seg = 1, pos = 0, len = 1, part = 0, rate = 1, gone = 0, since = 99; bool back = false; float keep = 1; Noise rng;
};

// 6. DROPLETS: water dripping in tune. Each pick shakes a few loose over the next moment.
class Droplets {
public:
    void prepare(double s) { sr = s;
        static const int a[4] = {479, 743, 1129, 1601};
        for (int i = 0; i < 4; ++i) { cave[i].prepare(int(a[i] * sr / 48000), 0.55f); } reset(); }
    void reset() { for (auto& d : drop) d = Drop(); for (auto& c : cave) c.reset(); rng = Noise(); rng.s = 4242; tail[0] = tail[1] = 0; }
    void shake(const Notes& n, float loud) {
        const int many = 3 + int(rng.uni() * 4);
        for (int i = 0; i < many; ++i) {
            Drop* b = &drop[0]; for (auto& c : drop) if (c.env < b->env) b = &c;
            *b = Drop(); b->env = 1; b->wait = int(sr * (0.02 + 0.75 * rng.uni() * rng.uni() + 0.05 * i)); b->hz = octaveInto(n.hz[size_t(rng.uni() * float(n.count) * 0.999f)], rng.uni() < 0.5f ? 520.f : 900.f);
            b->fall = std::exp(-1.f / float(sr * (0.022 + 0.035 * rng.uni()))); b->bend = 1.f; b->settle = std::exp(-1.f / float(sr * (0.006 + 0.008 * rng.uni()))); b->gain = loud * (0.35f + 0.65f * rng.uni());
            const float pan = 0.9f * rng.bi(); b->l = std::sqrt(0.5f * (1 - pan)); b->r = std::sqrt(0.5f * (1 + pan));
        }
    }
    void process(float amount, float& l, float& r) {
        float a = 0, b = 0;
        for (auto& d : drop) {
            if (d.env < 1e-4f) { d.env = 0; continue; }
            if (d.wait > 0) { --d.wait; continue; }
            d.env *= d.fall; d.bend *= d.settle; d.rise += (1 - d.rise) * 0.02f; d.ph += double(d.hz * (1.f - 0.55f * d.bend)) / sr; if (d.ph >= 1) d.ph -= 1;      // rises into its note, as a closing bubble does
            const float y = d.env * d.rise * d.gain * sinTurn(d.ph); a += y * d.l; b += y * d.r;
        }
        const float wl = cave[1].process(cave[0].process(a + 0.3f * b)), wr = cave[3].process(cave[2].process(b + 0.3f * a));
        l += (a + 0.5f * wl) * amount; r += (b + 0.5f * wr) * amount;
    }
private:
    struct Drop { double ph = 0; float hz = 0, env = 0, fall = 0, bend = 0, settle = 0, gain = 0, l = 0, r = 0, rise = 0; int wait = 0; };
    double sr = 48000; Drop drop[24]; Allpass cave[4]; Noise rng; float tail[2] = {};
};

// 7. CLIMB: echoes that go up a staircase, an octave at a time, from one side to the other.
class Climb {
public:
    void prepare(double s) { sr = s; for (auto& d : line) d.prepare(int(sr * 1.6)); for (auto& p : up) { p.prepare(sr, 3.f, 26.f, 14.f); p.setSemitones(12); } hp.highpass(sr, 70, 0.7); lp[0].lowpass(sr, 7000, 0.7); lp[1].lowpass(sr, 8500, 0.7); reset(); }
    void reset() { for (auto& d : line) d.reset(); for (auto& p : up) p.reset(); hp.reset(); for (auto& b : lp) b.reset(); }
    void process(float x, float beat, float amount, float& l, float& r) {
        const int n = std::min(int(sr * 1.5), int(sr * beat * 0.75));
        line[0].push(hp.process(x)); const float a = line[0].at(n); float b[1] = {a}; up[0].process(b); b[0] = lp[0].process(b[0]); line[1].push(b[0]);
        const float c = line[1].at(n); float d[1] = {c}; up[1].process(d); d[0] = lp[1].process(d[0]); line[2].push(d[0]); const float e = line[2].at(n);
        l += (0.55f * a + 0.25f * c + 0.55f * e) * amount; r += (0.35f * a + 0.75f * c + 0.15f * e) * amount;
    }
private:
    double sr = 48000; Delay line[3]; SpliceShifter<1> up[2]; Biquad hp, lp[2];
};

// 8. GLASS: each chord leaves a wide, motionless pane of itself behind, with no attack at all.
// A frame is a lot of arithmetic, so it is done in sixteen portions while the last one plays: no single buffer has to carry it all.
class Glass {
public:
    void prepare(double s) {
        sr = s; n = s > 60000 ? (s > 120000 ? 32768 : 16384) : 8192; hop = n / 4; fft.init(n); ring.prepare(n);
        for (auto* v : {&in, &w, &sum[0], &sum[1]}) v->assign(size_t(n), 0.f);
        for (auto* v : {&re, &im, &mag}) v->assign(size_t(n / 2 + 1), 0.f);
        for (auto& v : play) v.assign(size_t(hop), 0.f);
        for (int i = 0; i < n; ++i) w[size_t(i)] = float(std::sin(kPi * (i + 0.5) / n));
        up = 1.f - std::exp(-float(hop / sr / 0.16)); down = 1.f - std::exp(-float(hop / sr / 1.5));
        reset();
    }
    void reset() { ring.reset(); for (auto* v : {&sum[0], &sum[1], &play[0], &play[1], &mag}) std::fill(v->begin(), v->end(), 0.f); at = 0; rng = Noise(); }
    void process(float x, float amount, float& l, float& r) {
        ring.push(x); l += play[0][size_t(at)] * amount; r += play[1][size_t(at)] * amount;
        ++at;
        if (at % (hop / 16) == 0) portion(at / (hop / 16) - 1);
        if (at >= hop) at = 0;
    }
private:
    double sr = 48000; int n = 8192, hop = 2048, at = 0; FftR fft; Delay ring; std::vector<float> in, w, sum[2], play[2], re, im, mag; float up = 0, down = 0; Noise rng;
    void portion(int k) {
        const int bins = n / 2 + 1;
        if (k == 0) { for (int i = 0; i < n; ++i) in[size_t(i)] = ring.at(n - 1 - i) * w[size_t(i)]; return; }
        if (k == 1) { fft.forward(in.data(), re.data(), im.data()); return; }
        if (k == 2) {
            for (int b = 0; b < bins; ++b) { const size_t i = size_t(b); const float hz = float(b * sr / n), m = std::sqrt(re[i] * re[i] + im[i] * im[i]) * clampf((hz - 80.f) / 80.f, 0.f, 1.f) * (hz > 5200 ? 5200.f / hz : 1.f); mag[i] += (m > mag[i] ? up : down) * (m - mag[i]); }
            return;
        }
        if (k == 15) {                                       // everything is ready: what plays next, and make room behind it
            for (int c = 0; c < 2; ++c) { std::copy(sum[c].begin(), sum[c].begin() + hop, play[c].begin()); std::copy(sum[c].begin() + hop, sum[c].end(), sum[c].begin()); std::fill(sum[c].end() - hop, sum[c].end(), 0.f); }
            return;
        }
        const int c = k < 9 ? 0 : 1, part = (k - 3) % 6;      // left, then right: four portions of random phases, the transform, the overlap
        if (part < 4) { for (int b = part * bins / 4; b < (part + 1) * bins / 4; ++b) { const double p = rng.uni(); re[size_t(b)] = mag[size_t(b)] * cosTurn(p); im[size_t(b)] = mag[size_t(b)] * sinTurn(p); } }
        else if (part == 4) { im[0] = im[size_t(n / 2)] = 0; fft.backward(re.data(), im.data(), in.data()); }
        else for (int i = 0; i < n; ++i) sum[c][size_t(i)] += in[size_t(i)] * w[size_t(i)] * 0.5f;
    }
};

// 9. TALK: the guitar opens its mouth on every note and says a vowel.
class Talk {
public:
    void prepare(double s) { sr = s; glide = 1.f - std::exp(-16.f / float(sr * 0.055)); reset(); }
    void reset() { for (auto& c : f) for (auto& b : c) b.reset(); say = 0; for (int i = 0; i < 3; ++i) now[i] = kVowel[4][i]; clock = 0; shut = 0; rng = Noise(); }
    float process(float x, float y, bool picked, float amount, float& l, float& r) {
        if (picked) { int q; do q = int(rng.uni() * 4.99f); while (q == say); say = q; shut = int(sr * 0.035); }
        if (shut > 0) --shut;
        if (clock-- <= 0) { clock = 15; for (int i = 0; i < 3; ++i) { now[i] += glide * (kVowel[shut > 0 ? 4 : say][i] - now[i]); for (auto& c : f) c[i].bandpass(sr, double(now[i]), 5.5 + 2.0 * i); } }
        float o[2]; for (int c = 0; c < 2; ++c) { const float q = c ? y : x; o[c] = 1.5f * f[c][0].process(q) + 1.9f * f[c][1].process(q) + 1.5f * f[c][2].process(q); }
        l += o[0] * amount; r += o[1] * amount; return 1.f - 0.75f * std::min(1.f, amount);
    }
private:
    static constexpr float kVowel[5][3] = {{730, 1090, 2440}, {530, 1840, 2480}, {300, 2250, 2950}, {570, 860, 2410}, {310, 800, 2240}};      // ah eh ee oh oo
    double sr = 48000; Biquad f[2][3]; float now[3] = {}, glide = 0; int say = 0, clock = 0, shut = 0; Noise rng;
};

} // namespace lofi::candy

namespace lofi {

struct CandySettings {
    float amount[9] = {};            // 0..1 each: halo, glitter, whisper, tape stop, stutter, droplets, climb, glass, talk
    float beat = 0.5f;               // seconds
    float drop = 0.f;                // how far the sound is below what the strings play, in semitones
};

class Candy {
public:
    enum { kHalo, kGlitter, kWhisper, kTapeStop, kStutter, kDroplets, kClimb, kGlass, kTalk, kCount };

    void prepare(double s) {
        sr = s;
        pick.prepare(s); notes.prepare(s); halo.prepare(s); glitter.prepare(s); whisper.prepare(s); stop.prepare(s); stutter.prepare(s); drops.prepare(s); climb.prepare(s); glass.prepare(s); talk.prepare(s);
        for (Smooth& a : amount) a.prepare(s, 30);
        up = 1.f - std::exp(-1.f / float(sr * 0.006)); down = 1.f - std::exp(-1.f / float(sr * 0.25)); hold = std::exp(-1.f / float(sr * 0.12));
        reset();
    }
    void reset() { pick.reset(); notes.reset(); for (int i = 0; i < kCount; ++i) restart(i); loud = top = dry = 0; awake = false; }
    void set(const CandySettings& p) { for (int i = 0; i < kCount; ++i) amount[i].set(p.amount[i]); beat = p.beat; drop = p.drop; }
    void snap() { for (Smooth& a : amount) a.snap(); }

    void process(float& l, float& r, float key) {
        float a[kCount]; bool any = false;
        for (int i = 0; i < kCount; ++i) {
            a[i] = amount[i].next();
            if (a[i] > 0.f) { live[i] = true; any = true; } else if (live[i]) { live[i] = false; restart(i); }      // no old tail when it comes back
        }
        if (!any) { if (awake) { pick.reset(); notes.reset(); loud = top = dry = 0; awake = false; } return; }
        awake = true;
        const bool hit = pick.next(key);
        if (a[kTalk] > 0.f) { float o[2] = {}; const float keep = talk.process(l, r, hit, a[kTalk], o[0], o[1]); l = l * keep + o[0]; r = r * keep + o[1]; }
        const float m = 0.5f * (l + r), e = std::fabs(m);
        loud += (e > loud ? up : down) * (e - loud);
        float w[2] = {};
        if (a[kGlitter] > 0.f || a[kDroplets] > 0.f) {
            if (notes.next(key, hit, drop)) { if (a[kGlitter] > 0.f) glitter.throwBells(notes, beat * 0.25f, loud); if (a[kDroplets] > 0.f) drops.shake(notes, loud); }
            if (a[kGlitter] > 0.f) glitter.process(level(kGlitter, a), w[0], w[1]);
            if (a[kDroplets] > 0.f) drops.process(level(kDroplets, a), w[0], w[1]);
        }
        if (a[kHalo] > 0.f) halo.process(m, level(kHalo, a), w[0], w[1]);
        if (a[kWhisper] > 0.f) whisper.process(m, level(kWhisper, a), w[0], w[1]);
        if (a[kClimb] > 0.f) climb.process(m, beat, level(kClimb, a), w[0], w[1]);
        if (a[kGlass] > 0.f) glass.process(m, level(kGlass, a), w[0], w[1]);
        if (a[kTapeStop] > 0.f) stop.process(l, r, key, hit, 1.4f * a[kTapeStop] / (0.4f + a[kTapeStop]), w[0], w[1]);
        if (a[kStutter] > 0.f) { float o[2] = {}; const float keep = stutter.process(l, r, hit, beat, a[kStutter], std::min(1.f, a[kStutter] * 20.f), o[0], o[1]); l = l * keep + o[0]; r = r * keep + o[1]; }      // the knob is how often
        // What they add together only gets the room the guitar leaves under full scale, so all nine turned up can't swamp it.
        top = std::max(std::max(std::fabs(w[0]), std::fabs(w[1])), top * hold); dry = std::max(std::max(std::fabs(l), std::fabs(r)), dry * hold);
        const float room = std::max(0.2f, 0.95f - dry), g = top > room ? room / top : 1.f;
        l += w[0] * g; r += w[1] * g;
    }

private:
    double sr = 48000;
    candy::Pick pick; candy::Notes notes; candy::Halo halo; candy::Glitter glitter; candy::Whisper whisper; candy::TapeStop stop; candy::Stutter stutter; candy::Droplets drops; candy::Climb climb; candy::Glass glass; candy::Talk talk;
    Smooth amount[kCount];
    bool live[kCount] = {}, awake = false;
    float beat = 0.5f, drop = 0, loud = 0, up = 0, down = 0, top = 0, dry = 0, hold = 0;

    // At half way each sits under the guitar where it was judged by measurement to sit well; all the way up is 10 dB more.
    static float level(int i, const float* a) { static constexpr float half[kCount] = {0.49f, 0.30f, 0.12f, 1, 1, 0.44f, 0.33f, 0.52f, 1}; return half[i] * std::pow(2.f * a[i], 1.6f); }
    void restart(int i) {
        switch (i) {
            case kHalo: halo.reset(); break;
            case kGlitter: glitter.reset(); break;
            case kWhisper: whisper.reset(); break;
            case kTapeStop: stop.reset(); break;
            case kStutter: stutter.reset(); break;
            case kDroplets: drops.reset(); break;
            case kClimb: climb.reset(); break;
            case kGlass: glass.reset(); break;
            case kTalk: talk.reset(); break;
        }
    }
};

} // namespace lofi
