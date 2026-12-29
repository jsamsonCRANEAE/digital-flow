// Effects his reported rig or his records have and the first versions of this plugin did not. All are off at 0.
//   Burst: a short, dense reverb run into distortion, held open by the playing and shut when it stops
//   Ghost: the last moments played back to front at a low clock rate, heard in the gaps
//   Glue:  one compressor over guitar and reverb together, so the room comes up between hits
//   Drift: detuned copies whose tuning wanders. On the records every overtone moves by itself, never all together [M]
//   Swell: takes the pick away and fades each note in, like a volume pedal or a bow
// Written from descriptions of what such boxes do, not from their circuits [E].
#pragma once

#include "Primitives.hpp"

namespace lofi {

// How hard the guitar is being played right now, against how hard it has been played lately: 0 stopped, 1 a full hit.
class PlayMeter {
public:
    void prepare(double sr) {
        up = 1.f - std::exp(-1.f / float(sr * 0.002)); down = 1.f - std::exp(-1.f / float(sr * 0.060)); fade = std::exp(-1.f / float(sr * 4.0));
        reset();
    }
    void reset() { env = top = 0.f; }
    float loudest() const { return top; }
    float next(float x) {
        const float a = std::fabs(x);
        env += (a > env ? up : down) * (a - env);
        top = std::max(env, top * fade);
        return top < 0.002f ? 0.f : std::min(1.f, env / top * 1.25f);
    }

private:
    float env = 0, top = 0, up = 0, down = 0, fade = 0;
};

class Burst {
public:
    void prepare(double sr) {
        static const double ms[kN] = {11.3, 14.9, 18.7, 23.3, 27.1, 31.9, 37.3, 43.1};
        for (int i = 0; i < kN; ++i) {
            len[i] = float(ms[i] * 0.001 * sr);
            line[i].prepare(int(len[i]) + 8);
            fb[i] = float(std::pow(10.0, -3.0 * ms[i] * 0.001 / 0.9));      // 0.9 s to die, were it not for the gate
            damp[i].cutoff(sr, 3800);
        }
        inHp.highpass(sr, 210, 0.7); inLp.lowpass(sr, 4200, 0.7);
        for (Biquad* b : {&outL, &outR}) b->lowpass(sr, 4600, 0.7);
        for (Biquad* b : {&hpL, &hpR}) b->highpass(sr, 230, 0.7);
        reset();
    }
    void reset() {
        for (auto& l : line) l.reset();
        for (auto& d : damp) d.reset();
        for (Biquad* b : {&inHp, &inLp, &outL, &outR, &hpL, &hpR}) b->reset();
    }
    // play: how hard the string sounds, 0..1; loud: level of the loudest recent note, which the roar stays under
    void process(float x, float play, float loud, float amount, float& l, float& r) {
        const float in = inLp.process(inHp.process(x));
        float y[kN], sum = 0.f;
        for (int i = 0; i < kN; ++i) { y[i] = damp[i].lp(line[i].lin(len[i])) * fb[i]; sum += y[i]; }
        sum *= 2.f / kN;
        for (int i = 0; i < kN; ++i) line[i].push(y[i] - sum + (i & 1 ? -in : in) * 0.5f);
        const float norm = 1.f / std::max(0.02f, loud);                      // equally dirty for quiet and loud guitars
        const float a = y[0] - y[3] + y[4] - y[7], b = y[1] - y[2] + y[5] - y[6];
        const float gain = (0.8f + 2.4f * amount) * norm;                              // more of it is also dirtier
        const float open = play * std::sqrt(play) * amount * loud * 1.5f;    // the gate: follows the string, not the tail
        l += outL.process(hpL.process(std::tanh(a * gain))) * open;
        r += outR.process(hpR.process(std::tanh(b * gain))) * open;
    }

private:
    static constexpr int kN = 8;
    Delay line[kN];
    OnePole damp[kN];
    Biquad inHp, inLp, outL, outR, hpL, hpR;
    float len[kN] = {}, fb[kN] = {};
};

class Ghost {
public:
    void prepare(double s) {
        sr = s;
        tape.prepare(int(sr * (2.0 * kMax + 0.1)));
        inLp.lowpass(sr, 3300, 0.7); inHp.highpass(sr, 180, 0.7);
        for (Biquad* b : {&outL, &outR}) b->lowpass(sr, 3600, 0.7);
        slow = 1.f - std::exp(-1.f / float(sr * 0.180));
        reset();
    }
    void reset() { tape.reset(); for (Biquad* b : {&inLp, &inHp, &outL, &outR}) b->reset(); pos[0] = 0; pos[1] = 0.5; len = 0; held = clock = duck = 0; }
    // seconds: how long each backwards piece lasts
    void process(float x, float play, float seconds, float amount, float& l, float& r) {
        clock += 11000.f / float(sr);                                        // a slow converter: holds each value, so the top gets grainy
        if (clock >= 1.f) { clock -= 1.f; held = x; }
        tape.push(inLp.process(inHp.process(held)));
        duck += slow * (play - duck);
        const float quiet = 1.f - 0.8f * duck;
        const double want = std::min(kMax, std::max(0.18, double(seconds))) * sr;
        if (len <= 0) len = want;
        float o[2];
        for (int h = 0; h < 2; ++h) {
            pos[h] += 1.0 / len;
            if (pos[h] >= 1.0) { pos[h] -= 1.0; if (h == 0) { pos[1] = pos[0] + 0.5; len = want; } }
            const float w = sinTurn(0.5 * pos[h]);
            o[h] = tape.lin(float(2.0 * pos[h] * len + 1.0)) * w * w;        // reading back while the tape runs on: twice the time gone by
        }
        const float g = amount * quiet * 1.4f;
        l += outL.process(o[0] + 0.45f * o[1]) * g;
        r += outR.process(o[1] + 0.45f * o[0]) * g;
    }

private:
    static constexpr double kMax = 1.2;
    double sr = 48000, pos[2] = {0, 0.5}, len = 0;
    Delay tape;
    Biquad inLp, inHp, outL, outR;
    float held = 0, clock = 0, duck = 0, slow = 0;
};

class Glue {
public:
    void prepare(double sr) {
        det.highpass(sr, 90, 0.7);
        const auto c = [&](double t) { return 1.f - std::exp(-1.f / float(sr * t)); };
        pw = c(0.008); att = c(0.012); rel = c(0.160); fall = float(3.0 / sr); slow = c(1.5);
        reset();
    }
    void reset() { det.reset(); ms = gr = 0; before = after = 1e-9f; top = -60.f; }
    void process(float& l, float& r, float amount) {
        const float m = det.process(0.5f * (l + r));
        ms += pw * (m * m - ms);
        const float level = 0.5f * gainToDb(ms + 1e-12f);
        top = std::max(level, std::max(-60.f, top - fall));                  // loudest lately, forgotten at 3 dB a second: works alike on quiet and loud tracks
        const float over = level - (top - 7.f - 14.f * amount), slope = 0.85f * amount;
        const float want = over <= -5.f ? 0.f : slope * (over >= 5.f ? over : (over + 5.f) * (over + 5.f) * 0.05f);
        gr += (want > gr ? att : rel) * (want - gr);
        const float cut = dbToGain(-gr);
        before += slow * (m * m - before); after += slow * (m * m * cut * cut - after);
        const float g = cut * std::min(5.f, std::sqrt((before + 1e-9f) / (after + 1e-9f)));     // gives back the energy it takes, so the knob changes the feel and not the volume
        l = tape(l * g); r = tape(r * g);
    }

private:
    static float tape(float x) { return x / std::sqrt(1.f + 0.35f * x * x); }   // rounds off what the attack lets through
    Biquad det;
    float ms = 0, gr = 0, before = 1e-9f, after = 1e-9f, top = -60.f, pw = 0, att = 0, rel = 0, fall = 0, slow = 0;
};

class Drift {
public:
    void prepare(double s) { sr = s; line.prepare(int(sr * 0.03)); slow.set(sr / kStep, 2.0); glide = 1.f - std::exp(-1.f / float(sr * 0.010)); reset(); }
    void reset() { line.reset(); rng = Noise(); n = 0; for (int i = 0; i < kTaps; ++i) { u[i] = v[i] = 0; at[i] = want[i] = home(i); } }
    float process(float x, float amount) {
        line.push(x);
        if (amount <= 1e-4f) return x;
        if (n-- <= 0) { n = kStep - 1; for (int i = 0; i < kTaps; ++i) want[i] = home(i) + 0.0004 * sr * double(slow.next(u[i], v[i], rng.bi())); }
        float y = 0.f;
        for (int i = 0; i < kTaps; ++i) { at[i] += double(glide) * (want[i] - at[i]); y += line.cubic(std::max(2.0, at[i])); }
        const float mix = amount * 0.404f;                                   // each copy 8 dB under the guitar
        return (x + mix * y) / std::sqrt(1.f + float(kTaps) * mix * mix);    // and the sum no louder than before
    }

private:
    static constexpr int kTaps = 3, kStep = 32;
    double home(int i) const { static const double ms[kTaps] = {9.3, 13.1, 17.9}; return ms[i] * 0.001 * sr; }
    double sr = 48000, at[kTaps] = {}, want[kTaps] = {};
    float u[kTaps] = {}, v[kTaps] = {}, glide = 0;
    int n = 0;
    Drifter slow;
    Delay line;
    Noise rng;
};

class Swell {
public:
    void prepare(double s) {
        sr = s;
        const auto c = [&](double t) { return 1.f - std::exp(-1.f / float(sr * t)); };
        fastUp = c(0.0015); fastDown = c(0.030); slowC = c(0.045); cut = c(0.0025); rise = float(1.0 / (sr * 0.260));
        reset();
    }
    void reset() { fast = slow = 0; ramp = 1.f; gain = 1.f; wait = 0; }
    // x: the clean guitar, which shows where notes start. Returns the volume for the finished sound.
    float next(float x) {
        const float a = std::fabs(x);
        fast += (a > fast ? fastUp : fastDown) * (a - fast);
        slow += slowC * (fast - slow);
        if (wait > 0) --wait;
        else if (fast > 0.002f && fast > slow * 1.7f) { ramp = 0.f; wait = int(sr * 0.070); }      // a new note: shut, then open over a quarter of a second
        ramp = std::min(1.f, ramp + rise);
        const float want = ramp * ramp * (3.f - 2.f * ramp);
        gain += cut * (want - gain);
        return gain;
    }

private:
    double sr = 48000;
    float fast = 0, slow = 0, ramp = 1, gain = 1, fastUp = 0, fastDown = 0, slowC = 0, cut = 0, rise = 0;
    int wait = 0;
};

} // namespace lofi
