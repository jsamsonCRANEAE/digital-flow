// Complete signal path: Rockman -> four-track -> analog overtones -> ear candy -> high/low-pass -> warmth -> tape pitch ->
// wow/flutter -> room -> vinyl -> output. Same controls as the original web app.
#pragma once

#include "Analog.hpp"
#include "Candy.hpp"
#include "FourTrack.hpp"
#include "Rockman.hpp"
#include "Tuner.hpp"

namespace lofi {

struct EngineParams {
    bool bypass = false;
    bool lowpassOn = true;   float lowpassHz = 3000.f;
    bool phoneOn = false;
    bool warmthOn = true;    float warmth = 0.40f;
    bool roomOn = true;      float room = 0.25f;
    bool wowOn = true;       float wow = 0.20f;
    bool vinylOn = true;     float vinyl = 0.20f;
    float tapeSemis = 0.f;   // -6..+2
    float outputDb = 0.f;
    FourTrackSettings four;
    AnalogSettings analog;
    CandySettings candy;
    RockmanParams rock;
};

// Small feedback-delay-network room.
class Room {
public:
    void prepare(double sr) {
        static const double ms[8] = {23.3, 29.7, 34.1, 38.9, 43.7, 49.1, 53.9, 61.3};
        for (int i = 0; i < 8; ++i) {
            len[i] = float(ms[i] * 0.001 * sr);
            d[i].prepare(int(len[i]) + 64);
            g[i] = float(std::pow(10.0, -3.0 * ms[i] * 0.001 / 1.25));     // T60 = 1.25 s
            damp[i].cutoff(sr, 3400);
        }
        pre.prepare(int(sr * 0.03)); preLen = int(sr * 0.011);
        ap[0].prepare(int(sr * 0.0041), 0.6f); ap[1].prepare(int(sr * 0.0097), 0.6f);
        hpL.highpass(sr, 160, 0.7); hpR.highpass(sr, 160, 0.7);
        rate = 0.31 / sr; modDepth = float(sr * 0.00025);
        reset();
    }
    void reset() {
        for (auto& x : d) x.reset();
        for (auto& x : damp) x.reset();
        pre.reset(); ap[0].reset(); ap[1].reset(); hpL.reset(); hpR.reset(); ph = 0;
    }
    void process(float l, float r, float& wl, float& wr) {
        pre.push(0.5f * (l + r));
        const float in = ap[1].process(ap[0].process(pre.at(preLen)));
        const float side = 0.35f * (l - r);
        ph += rate; if (ph >= 1) ph -= 1;
        const float m = modDepth * sinTurn(ph);
        float v[8];
        for (int i = 0; i < 8; ++i) v[i] = damp[i].lp(d[i].lin(len[i] + ((i & 1) ? m : -m))) * g[i];
        wl = hpL.process(0.5f * (v[0] - v[2] + v[4] - v[6]));
        wr = hpR.process(0.5f * (v[1] - v[3] + v[5] - v[7]));
        for (int h = 1; h < 8; h <<= 1)                                     // fast Hadamard mix
            for (int i = 0; i < 8; i += h * 2)
                for (int j = i; j < i + h; ++j) { const float a = v[j], b = v[j + h]; v[j] = a + b; v[j + h] = a - b; }
        for (int i = 0; i < 8; ++i) d[i].push(v[i] * 0.35355339f + in + ((i & 1) ? -side : side));
    }
private:
    Delay d[8], pre; OnePole damp[8]; Allpass ap[2]; Biquad hpL, hpR;
    float len[8] = {}, g[8] = {}, modDepth = 0; double ph = 0, rate = 0; int preLen = 1;
};

// Record surface: pops, crackle, hiss and rumble locked to a 33 1/3 rpm turn.
class Vinyl {
public:
    void prepare(double s) {
        sr = s;
        for (int c = 0; c < 2; ++c) { hissHp[c].highpass(sr, 900, 0.6); hissLp[c].lowpass(sr, 7800, 0.6); rum[c].bandpass(sr, 42, 0.9); }
        reset();
    }
    void reset() {
        for (auto& v : voices) v = Voice();
        for (int c = 0; c < 2; ++c) { hissHp[c].reset(); hissLp[c].reset(); rum[c].reset(); }
        turn = 0; rng = Noise();
    }
    void process(float& l, float& r) {
        turn += 0.5556 / sr; if (turn >= 1) turn -= 1;
        const float cyc = 1.f + 0.45f * sinTurn(turn);
        if (rng.uni() < float(26.0 / sr) * cyc) spawn(false);
        if (rng.uni() < float(1.1 / sr) * cyc) spawn(true);
        float o[2] = {0, 0};
        for (auto& v : voices) {
            if (v.env < 1e-5f) continue;
            const float s = v.env * std::sin(v.ph);
            v.ph += v.inc; v.env *= v.dec;
            o[0] += s * v.pl; o[1] += s * v.pr;
        }
        for (int c = 0; c < 2; ++c)
            o[c] += hissLp[c].process(hissHp[c].process(rng.bi())) * 0.030f * (0.9f + 0.1f * cyc) + rum[c].process(rng.bi()) * 0.35f;
        l = o[0]; r = o[1];
    }
private:
    struct Voice { float env = 0, dec = 0, ph = 0, inc = 0, pl = 0, pr = 0; };
    Voice voices[10]; int next = 0;
    Biquad hissHp[2], hissLp[2], rum[2]; Noise rng; double sr = 48000, turn = 0;
    void spawn(bool pop) {
        Voice& v = voices[next]; next = (next + 1) % 10;
        const float u = rng.uni(), pan = rng.uni();
        v.env = pop ? 0.35f + 0.65f * u : 0.03f + 0.30f * u * u * u;
        const float f = pop ? 500.f + 900.f * rng.uni() : 1800.f + 4200.f * rng.uni();
        const float ms = pop ? 1.4f : 0.16f + 0.35f * rng.uni();
        v.inc = 2.f * float(kPi) * f / float(sr);
        v.dec = std::exp(-1.f / float(sr * ms * 0.001));
        v.ph = 0.4f; v.pl = 0.4f + 0.6f * pan; v.pr = 1.0f - 0.6f * pan;
    }
};

class LofiEngine {
public:
    GuitarEar& guitarEar() { return rock.ear; }
    RockmanVoice& rockmanVoice() { return rock.voice; }      // for tests/render; set before prepare()
    // Block meters for the UI, linear peak values.
    float inPeak = 0, outPeak = 0, grDb = 0;
    Tuner tuner;
    bool tuning = false;
    int latency() const { return p.rock.lag ? rock.latency() : 0; }     // samples the output is late by
    int shiftLatency() const { return rock.latency(); }                  // the same, whenever the pitch shifter is in the path

    void prepare(double sampleRate) {
        sr = sampleRate;
        rock.prepare(sr);
        four.prepare(sr);
        analog.prepare(sr);
        candy.prepare(sr);
        tuner.prepare(sr);
        room.prepare(sr);
        vinyl.prepare(sr);
        tape.prepare(sr);
        for (int c = 0; c < 2; ++c) {
            over[c].prepare();
            wowLine[c].prepare(int(sr * 0.03));
            head[c].lowshelf(sr, 95, 2.2);
            loss[c].highshelf(sr, 7000, -3.5);
        }
        for (auto& d : late) d.prepare(rock.latency() + 4);
        sLag.prepare(sr, 8); sLp.prepare(sr, 40); sLpMix.prepare(sr, 15); sPhone.prepare(sr, 15);
        sWarm.prepare(sr, 25); sRoom.prepare(sr, 30); sWow.prepare(sr, 180); sVinyl.prepare(sr, 40);
        sOut.prepare(sr, 20); sBypass.prepare(sr, 10);
        gA = 1.f - std::exp(-1.f / float(sr * 0.004)); gR = 1.f - std::exp(-1.f / float(sr * 0.22));
        reset();
        setParams(p);
        snap();
    }
    void reset() {
        for (auto& d : late) d.reset();
        tuner.reset();
        rock.reset(); four.reset(); analog.reset(); candy.reset(); room.reset(); vinyl.reset(); tape.reset();
        for (int c = 0; c < 2; ++c) {
            over[c].reset(); wowLine[c].reset(); lp[c].reset(); hp[c].reset(); hp2[c].reset(); head[c].reset(); loss[c].reset();
        }
        glue = 0; drift = 0; w1 = 0; w2 = 0.2; w3 = 0.5; rng = Noise();
    }
    void setParams(const EngineParams& np) {
        p = np;
        sLp.set(std::log2(p.lowpassHz)); sLpMix.set(p.lowpassOn ? 1.f : 0.f); sPhone.set(p.phoneOn ? 1.f : 0.f);
        sWarm.set(p.warmthOn ? p.warmth : 0.f); sRoom.set(p.roomOn ? p.room : 0.f);
        sWow.set(p.wowOn ? p.wow : 0.f); sVinyl.set(p.vinylOn ? p.vinyl : 0.f);
        sLag.set(p.rock.lag ? 1.f : 0.f);
        sOut.set(dbToGain(p.outputDb)); sBypass.set(p.bypass ? 1.f : 0.f);
        tape.setSemitones(p.tapeSemis);
        rock.setParams(p.rock);
        four.set(p.four); analog.set(p.analog); candy.set(p.candy);
    }
    void snap() {
        for (Smooth* s : {&sLag, &sLp, &sLpMix, &sPhone, &sWarm, &sRoom, &sWow, &sVinyl, &sOut, &sBypass}) s->snap();
        rock.snap(); four.snap(); analog.snap(); candy.snap(); tape.reset(); tick = 0;
    }

    void process(const float* inL, const float* inR, float* outL, float* outR, uint32_t n) {
        float ip = 0, op = 0;
        for (uint32_t i = 0; i < n; ++i) {
            const float dl = inL[i], dr = inR[i];
            ip = std::max(ip, std::max(std::fabs(dl), std::fabs(dr)));
            const float by = sBypass.next(), lag = sLag.next();
            // A single NaN or inf from upstream must not poison the feedback paths.
            const float in[2] = {std::isfinite(dl) ? clampf(dl, -16.f, 16.f) : 0.f, std::isfinite(dr) ? clampf(dr, -16.f, 16.f) : 0.f};
            float x[2] = {in[0], in[1]};
            for (int c = 0; c < 2; ++c) { late[c].push(in[c]); if (lag > 0.f) x[c] += lag * (late[c].at(rock.latency()) - x[c]); }
            const float sl = x[0], srr = x[1];
            if (by == 1.f && lag == 0.f) { outL[i] = dl; outR[i] = dr; op = ip; continue; }      // bit-exact
            if (by == 1.f) { outL[i] = sl; outR[i] = srr; op = std::max(op, std::max(std::fabs(sl), std::fabs(srr))); continue; }
            if (tuning) tuner.push(0.5f * (in[0] + in[1]));
            frame(x, in);
            outL[i] = x[0] + by * (sl - x[0]);
            outR[i] = x[1] + by * (srr - x[1]);
            op = std::max(op, std::max(std::fabs(outL[i]), std::fabs(outR[i])));
        }
        inPeak = ip; outPeak = op; grDb = rock.gainReductionDb;
    }

private:
    double sr = 48000;
    EngineParams p;
    Rockman rock;
    FourTrack four;
    Analog analog;
    Candy candy;
    Room room;
    Vinyl vinyl;
    PitchShifter<2> tape;
    Oversampler4 over[2];
    Delay wowLine[2];
    Svf lp[2], hp[2], hp2[2];
    Biquad head[2], loss[2];
    Delay late[2];                                        // the input, as late as the pitch shifter makes the guitar
    Smooth sLag, sLp, sLpMix, sPhone, sWarm, sRoom, sWow, sVinyl, sOut, sBypass;
    Noise rng;
    double w1 = 0, w2 = 0.2, w3 = 0.5;
    float glue = 0, gA = 0, gR = 0, drift = 0;
    int tick = 0;

    void frame(float (&x)[2], const float (&on)[2]) {         // x: the input, already late if anything is; on: the input on time
        const float key = 0.5f * (x[0] + x[1]);                            // the clean guitar, in step with the sound
        if (rock.idle()) rockAsleep = true;
        else {
            if (rockAsleep) { rock.reset(); rockAsleep = false; }          // no stale reverb tail on re-enable
            rock.process(on[0], on[1], x[0], x[1]);
        }

        four.process(x[0], x[1]);
        analog.process(x[0], x[1]);
        candy.process(x[0], x[1], key);

        // ---- filters ----
        const float f = sLp.next(), lm = sLpMix.next(), ph = sPhone.next();
        if (--tick <= 0) {
            tick = 16;
            for (int c = 0; c < 2; ++c) { lp[c].set(sr, fastExp2(f), 1.1); hp[c].set(sr, 380, 0.8); hp2[c].set(sr, 380, 0.8); }
        }
        const float wm = sWarm.next();
        for (int c = 0; c < 2; ++c) {
            if (ph > 0) x[c] += ph * (hp2[c].hp(hp[c].hp(x[c])) - x[c]);
            const float y = lp[c].lp(x[c]);
            x[c] += lm * (y - x[c]);
        }

        // ---- warmth: the web app's soft-clip curve, now oversampled, with head bump and glue ----
        if (wm > 0) {
            const float k = wm * 1.8f, mk = 1.f / (1.f + 0.55f * k), blend = std::min(1.f, wm * 8.f);
            float y[2];
            for (int c = 0; c < 2; ++c) {
                y[c] = over[c].process(x[c], [k](float v) { return (1.f + k) * v / (1.f + k * std::fabs(v)); });
                y[c] = loss[c].process(head[c].process(y[c])) * mk;
            }
            const float lev = std::max(std::fabs(y[0]), std::fabs(y[1]));
            glue += (lev > glue ? gA : gR) * (lev - glue);
            const float o = gainToDb(glue) + 16.f;
            const float gr = o > 0 ? dbToGain(-0.5f * wm * o) : 1.f;
            for (int c = 0; c < 2; ++c) x[c] += blend * (y[c] * gr - x[c]);
        }

        tape.process(x);

        // ---- wow (33 rpm) + flutter: real pitch movement, delay collapses to nothing at zero ----
        const float ww = sWow.next();
        w1 += 0.5556 / sr; if (w1 >= 1) w1 -= 1;
        w2 += 6.3 / sr;    if (w2 >= 1) w2 -= 1;
        w3 += 0.173 / sr;  if (w3 >= 1) w3 -= 1;
        drift += 0.00004f * (rng.bi() * 12.f - drift);
        for (int c = 0; c < 2; ++c) wowLine[c].push(x[c]);
        if (ww > 0) {
            const float m = 0.62f * sinTurn(w1) + 0.38f * sinTurn(w3) + 0.055f * sinTurn(w2) + drift;
            const double d = 1.0 + sr * 0.0042 * double(ww) * double(clampf(1.25f + m, 0.f, 3.f));
            for (int c = 0; c < 2; ++c) {
                const float bl = std::min(1.f, ww * 200.f);
                x[c] += bl * (wowLine[c].cubic(d) - x[c]);
            }
        }

        // ---- room ----
        const float rm = sRoom.next();
        float wl, wr;
        room.process(x[0], x[1], wl, wr);
        x[0] = x[0] * (1.f - 0.35f * rm) + wl * rm;
        x[1] = x[1] * (1.f - 0.35f * rm) + wr * rm;

        // ---- vinyl ----
        const float vn = sVinyl.next();
        if (vn > 0) {
            float vl, vr;
            vinyl.process(vl, vr);
            const float a = vn * vn * 0.55f + vn * 0.06f;
            x[0] += vl * a; x[1] += vr * a;
        }

        const float og = sOut.next();
        x[0] *= og; x[1] *= og;
    }
    bool rockAsleep = true;
};

} // namespace lofi
