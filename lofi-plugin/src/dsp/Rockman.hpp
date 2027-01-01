// The "Rockman" effect: a direct-recorded baritone guitar chain.
//
//   guitar -> baritone drop -> flatwound/single-coil voicing -> sympathetic strings
//          -> compressor/sustainer -> pre EQ -> LED clipper -> post EQ
//          -> cassette 4-track preamp (two op-amp stages + Baxandall EQ)      } "normal" path
//          -> bowed-pad layer                                                 } parallel path
//          -> BBD stereo chorus -> gated multi-tap BBD reverb
//
// Figures marked [S] come from published sources listed in the README.
// Figures marked [E] are engineering estimates, voiced by measurement.
#pragma once

#include "DropShift.hpp"
#include "Echo.hpp"
#include "Grains.hpp"
#include "GuitarEar.hpp"
#include "KeyGate.hpp"
#include "NoteShape.hpp"
#include "Pedals.hpp"
#include "PluckPoint.hpp"
#include "Hands.hpp"
#include "Primitives.hpp"
#include "TakeSpread.hpp"
#include "TrebleHold.hpp"
#include "Voices.hpp"

namespace lofi {

struct RockmanParams {
    bool on = false;
    int mode = 1;            // 0 clean, 1 edge, 2 distortion
    float drop = 5.f;        // semitones down, 0..12
    float sustain = 0.66f;
    float drive = 0.47f;
    float tone = 0.8f;
    float overtones = 0.62f;
    float bowed = 0.0f;
    float chorus = 0.0f;
    float space = 0.14f;
    float mix = 1.0f;
    bool lag = false;        // the pitch shifter and its delay are in the path (set by LagRule)
    float whammy = 0.0f;     // semitones, on top of the drop
    float touch = 0.5f;      // 0 evens the playing out, 0.5 leaves it, 1 exaggerates soft and hard
    float twice = 0.5f;      // second-take width: 0 mono, 0.5 as the voice has it, 1 wide
    float echo = 0.0f, echoSec = 0.375f, echoRepeats = 0.35f;
    float burst = 0.0f, ghost = 0.0f, glue = 0.0f, swell = 0.0f, drift = 0.0f;       // Pedals.hpp
    GrainSettings grains;
    int voice = -1;          // index into kVoices; -1 keeps whatever `voice` was set to by hand
    float guitar[GuitarEar::kSlots] = {};   // correction for the player's guitar: level, then seven tone bands, dB
};

class Rockman {
public:
    static constexpr int kEq = 10;
    static constexpr float kEqHz[kEq] = {100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300};
    RockmanVoice voice;            // set before prepare()
    float gainReductionDb = 0.f;   // for the UI
    GuitarEar ear;

    void prepare(double sampleRate) {
        sr = sampleRate;
        os = sr * 8;
        buildLed();
        burst.prepare(sr); ghost.prepare(sr); glue.prepare(sr); fadeIn.prepare(sr); copies.prepare(sr); grains.prepare(sr); sGrains.prepare(sr, 40.f); played.prepare(sr); heard.prepare(sr);
        for (Smooth* s : {&sBurst, &sGhost, &sGlue, &sSwell, &sDrift}) s->prepare(sr, 40.f);
        echo.prepare(sr); sTouch.prepare(sr, 40.f); sWide.prepare(sr, 40.f); sBar.prepare(sr / 32, 10.f);
        shape.prepare(sr);                                // before applyVoice(), which sets its fade
        ear.prepare(sr); spread.prepare(sr); finger.prepare(sr); restGate.prepare(sr);
        for (float& v : guitarSet) v = 1e9f;
        for (float& v : eqState) v = 99.f;                // or the filters keep the old sample rate
        applyVoice();
        drop.prepare(sr);
        partials.synMs = voice.dropMs; partials.winMs = voice.dropLook; partials.overlap = voice.dropLap; partials.rest = voice.dropRest; partials.pickHz = voice.dropPick; partials.prepare(sr);
        oct.prepare(sr);
        over.prepare();
        hold.prepare(sr);
        pluckPoint.prepare(sr);

        inHp.highpass(sr, 32, 0.707);

        for (int i = 0; i < kStrings; ++i) sym[i].d.prepare(int(sr / 24));
        updateStrings(true);

        exBand.bandpass(sr, 520, 0.45);
        exHp.highpass(sr, 900, 0.6);
        exLp.lowpass(sr, 6500, 0.6);


        lp1.lowpass(os, 5200, 0.72);
        lp2.lowpass(os, 8800, 0.6);
        bax1.lowshelf(os, 100, 2.5);                      // [S] Baxandall bands at 100 Hz / 10 kHz
        dcA = 1.f - float(std::exp(-2.0 * kPi * 12.0 / os));

        for (int i = 0; i < 4; ++i) {
            static const double f[4] = {140, 330, 780, 1750};
            bowBand[i].bandpass(sr, f[i], 1.1);
        }
        form[0].peak(sr, 285, 2.2, 5.0);                  // [E] violin-family body: air, wood, bridge hill
        form[1].peak(sr, 470, 2.4, 4.5);
        form[2].peak(sr, 1150, 1.6, -3.5);
        form[3].peak(sr, 2500, 1.4, 5.0);
        bowHp.highpass(sr, 110, 0.7);
        bowLp.lowpass(sr, 5200, 0.7);
        bowNoiseBp.bandpass(sr, 2600, 0.8);
        bowL.prepare(int(sr * 0.05)); bowR.prepare(int(sr * 0.05));
        bowAtt = coef(230); onFast = coef(1.2f); onFastR = coef(14); onSlow = coef(38);
        bowLevA = coef(6); bowLevR = coef(300);

        chor.prepare(int(sr * 0.06));
        chIn.lowpass(sr, 6800, 0.6); chOut.lowpass(sr, 6200, 0.7);
        chHp.highpass(sr, 90, 0.7);
        wobble.prepare(int(sr * 0.02));

        rev.prepare(int(sr * 0.24));
        keyGate.prepare(sr);
        fRev.prepare(int(sr * 0.24)); fChor.prepare(int(sr * 0.06));
        fIn.lowpass(sr, 6800, 0.6); fOut.lowpass(sr, 6200, 0.7); fRevHp.highpass(sr, 170, 0.7);
        difF[0].prepare(int(sr * 0.0049), 0.62f); difF[1].prepare(int(sr * 0.0121), 0.58f); difF[2].prepare(int(sr * 0.0219), 0.5f);
        fPeakR = std::exp(-1.f / float(sr * 3.0));
        revInHp.highpass(sr, 170, 0.7);
        difL[0].prepare(int(sr * 0.0047), 0.62f); difL[1].prepare(int(sr * 0.0113), 0.58f); difL[2].prepare(int(sr * 0.0231), 0.5f);
        difR[0].prepare(int(sr * 0.0053), 0.62f); difR[1].prepare(int(sr * 0.0127), 0.58f); difR[2].prepare(int(sr * 0.0207), 0.5f);
        gateA = coef(4); gateR = coef(55); gateEnvR = coef(45);

        outHp.highpass(sr, 38, 0.7);
        tiltL.prepare(sr); tiltR.prepare(sr);

        for (Smooth* s : {&sSustain, &sDrive, &sTone, &sOver, &sBow, &sChorus, &sSpace, &sMix, &sOn,
                          &m1, &m2, &m3, &m4, &m5, &mGain, &mBias, &mOpen, &sMake, &sGuitar})
            s->prepare(sr, 25.f);
        reset();
        apply(true);
    }

    void reset() {
        echo.reset(); burst.reset(); ghost.reset(); glue.reset(); fadeIn.reset(); copies.reset(); grains.reset(); played.reset(); heard.reset(); eN = -60.f;
        drop.reset(); oct.reset(); over.reset(); spread.reset(); partials.reset(); hold.reset(); pluckPoint.reset(); finger.reset(); restGate.reset(); keyGate.reset(); lfoR = 0;
        for (Biquad* b : {&inHp, &flat1, &pickup, &body, &exBand, &exHp, &exLp, &preLs, &prePk, &preHs, &postLs, &postPk,
                          &postHp, &lp1, &lp2, &bax1, &bax2, &bowHp, &bowLp, &bowNoiseBp, &chIn, &chOut, &chHp,
                          &revInLp, &revInHp, &revMid, &outHp})
            b->reset();
        for (Biquad* b : {&eqLow, &eqLowMid, &eqMid, &eqHigh}) b->reset();
        dark[0].reset(); dark[1].reset(); trf = trs = 0; tr = 0; darkTick = 0;
        for (auto& b : bowBand) b.reset();
        for (auto& b : form) b.reset();
        for (auto& b : match) b.reset();
        lowGuitar.reset();
        for (auto& b : guitarEq) b.reset();
        eT = -90.f; shape.reset();
        for (auto& s : sym) { s.d.reset(); s.lp = 0; }
        for (auto& a : difL) a.reset();
        for (auto& a : difR) a.reset();
        fRev.reset(); fChor.reset(); fIn.reset(); fOut.reset(); fRevLp.reset(); fRevHp.reset(); fRevMid.reset(); fFb.reset(); fEnv = fPeak = fGate = 0; fHold = 0;
        for (auto& a : difF) a.reset();
        chor.reset(); wobble.reset(); rev.reset(); bowL.reset(); bowR.reset();
        revFbLp.reset(); tiltL.reset(); tiltR.reset();
        dc1 = opamp(0.05f); dc2 = opamp(0.03f);           // start settled: no thump when switched on
        e1 = e2 = -90.f; swell = 0; onF = onS = 0; bowLev = 0; gate = gateEnv = 0; gateHold = 0; onHold = 0;
        fLfo = 0; lfo1 = 0; lfo2 = 0.3; lfo3 = 0.1; lb1 = 0; lb2 = 0.33; lb3 = 0.66; lv = 0; rng = Noise();     // the same take every time playback starts
    }

    void setParams(const RockmanParams& np) { p = np; apply(false); }
    bool idle() const { return sOn.isZero(); }
    void snap() {
        for (Smooth* s : {&sSustain, &sDrive, &sTone, &sOver, &sBow, &sChorus, &sSpace, &sMix, &sOn,
                          &m1, &m2, &m3, &m4, &m5, &mGain, &mBias, &mOpen, &sMake, &sGuitar}) s->snap();
        spread.snap(); shape.start(); echo.snap(); sTouch.snap(); sWide.snap(); sBar.snap(); sBurst.snap(); sGhost.snap(); sGlue.snap(); sSwell.snap(); sDrift.snap(); sGrains.snap(); setLow(clampf(1.f - p.drop / 3.f, 0.f, 1.f));
        updateEq(); updateStrings(true); tick = 0;
    }

    int latency() const { return partials.latency() + int(sr * 0.0020); }     // the shifter, plus what the amp and tape stages add to a pick [M]

    // l, r: the input on time. L, R: the same input as late as the pitch shifter makes the guitar, and the output.
    void process(float l0, float r0, float& L, float& R) {
        const float on = sOn.next();
        if (--tick <= 0) { tick = 32; updateEq(); const float b = sBar.next(); if (b != barNow) { barNow = b; partials.setSemitones(barNow - p.drop, p.lag); } }

        // ---- guitar ----
        float x[1] = {inHp.process(0.5f * (l0 + r0))};
        x[0] = finger.process(restGate.process(x[0]));
        const float opened = fadeIn.next(x[0]);                 // hears a note before Drop delays it, so it can shut in time
        if (voice.dropNew > 0.f) x[0] = partials.process(x[0]); else drop.process(x);
        if (ear.active) ear.push(x[0]);
        x[0] *= sGuitar.next();
        for (auto& b : guitarEq) x[0] = b.process(x[0]);
        float g = body.process(pickup.process(flat1.process(x[0])));

        if (voice.round > 0.f || voice.roundTop > 0.f) g = pluckPoint.process(g, voice.round, voice.roundTop);

        const float stopped = voice.revKey > 0.f ? keyGate.next(g) : 1.f;     // hears the string before anything that sustains it
        const float ov = sOver.next();
        float ring = 0.f, behind = 0.f;
        for (int i = 0; i < 6; ++i) ring += sym[i].process(g);
        for (int i = 6; i < kStrings; ++i) behind += sym[i].process(g);
        if (voice.open != 1.f) ring *= voice.open;
        if (voice.behind != 1.f) behind *= voice.behind;
        g += (ring + behind) * ov * 0.55f;

        // ---- sustainer: feed-forward, program-dependent release ----
        const float sus = sSustain.next();
        const float level = gainToDb(std::fabs(g));
        e1 += (level > e1 ? e1Att : e1Rel) * (level - e1);
        e2 += (level > e2 ? e2Att : e2Rel) * (level - e2);
        const float env = std::max(e1, e2 - 2.f);
        eT += (level > eT ? tAtt : tRel) * (level - eT);
        eN += (level > eN ? tAtt : tNote) * (level - eN);
        // Touch: half in front of the preamp, so hard notes also bite more, and half behind it.
        const float tk = sTouch.next(), tdb = eN - kTouchRef;
        const float touch = tk == 0.f ? 1.f : dbToGain(0.5f * (tk > 0.f ? 0.7f * tk * clampf(tdb, -30.f, 12.f) : 0.45f * tk * clampf(tdb, -24.f, 12.f) * clampf((eN + 72.f) / 14.f, 0.f, 1.f)));
        const float thr = -20.f - 28.f * sus, knee = 10.f, over66 = clampf((sus - 0.66f) / 0.34f, 0.f, 1.f);
        // Gentle over the range the records sit in; the last third of the knob squeezes hard.
        const float slope = voice.squash * (0.3f + 1.4f * sus) + 0.6f * over66 * over66;
        const float o = env - thr;
        float gr = o <= -knee * 0.5f ? 0.f : (o >= knee * 0.5f ? slope * o : slope * (o + knee * 0.5f) * (o + knee * 0.5f) / (2 * knee));
        const float floorDb = env < -64.f ? (env + 64.f) * 1.2f : 0.f;       // keeps idle hiss down
        gainReductionDb = gr;
        const float cg = dbToGain(-gr + (-9.f - thr) * 0.97f * slope + std::max(floorDb, -40.f));
        float c = g * cg * touch;

        // ---- played harmonics: 2nd..4th partials regenerated from the fundamental band ----
        {
            const float b = clampf(exBand.process(c) * 1.5f, -1.f, 1.f);
            const float b2 = b * b;
            float h = 0.55f * (2.f * b2 - 1.f) + 0.40f * (4.f * b2 * b - 3.f * b) + 0.22f * (8.f * b2 * b2 - 8.f * b2 + 1.f) + 0.33f;   // + 0.33 keeps silence at zero
            if (voice.second != 1.f) h += 1.1f * (voice.second - 1.f) * b2;
            c += ov * 0.42f * exLp.process(exHp.process(h));
        }

        // ---- LED clipper -> cab voicing -> 4-track preamp, all 8x oversampled ----
        float d = preHs.process(prePk.process(preLs.process(c)));
        const float ch = sChorus.next(), sp = sSpace.next();
        d += echo.process(d);
        d = frontEffects(d, g, ch * voice.front, sp * voice.front * stopped);
        const float drv = sDrive.next();
        const float gLed = mGain.next() * fastExp2(drv * 5.2f - 1.0f + voice.push);
        const float gPre = fastExp2(drv * 3.6f - 0.4f + voice.pushPre);
        const float bias = mBias.next();
        const float under = 3.f / std::max(3.f, gLed);
        const float clean = over.process(d * gLed, [&](float v) {
            const float un = v * under;
            v = led(v + bias) - led0;
            v += voice.clean * (un - v);
            v = postPk.process(postLs.process(postHp.process(v)));
            v = lp2.process(lp1.process(v));
            v = opamp(v * gPre + 0.05f);
            dc1 += dcA * (v - dc1); v -= dc1;
            v = bax2.process(bax1.process(v));
            v = opamp(v * voice.stage2 + 0.03f);
            dc2 += dcA * (v - dc2); v -= dc2;
            return v;
        });
        const float comp = 0.62f / (0.55f + 0.45f * std::min(gPre, 4.f) * 0.5f);
        // Strings ringing behind the bridge keep their own decay, past the pluck filter.
        const float chime = behind * cg * ov * ov * kChime * std::min(1.f, gPre);
        float amp = eqHigh.process(eqMid.process(eqLowMid.process(eqLow.process(hold.process(pluckFilter(clean, g, ov) + chime, voice.hold)))));
        for (auto& b : match) amp = b.process(amp);
        if (lowNow > 0.f) amp = lowGuitar.process(amp);
        // The clipper evens out soft and hard notes; this puts the difference back.
        amp *= touch * dbToGain(voice.touch * clampf(eT + 18.f, -30.f, 10.f));
        amp = limit(amp * comp * 0.72f * sMake.next());

        const float sw = sSwell.next();                                    // before chorus and reverb, so the room only hears notes that fade in
        if (sw > 1e-4f) amp *= 1.f + sw * (1.35f * opened - 1.f);

        // ---- bowed-pad layer ----
        const float bow = sBow.next();
        float bl = 0, br = 0;
        if (bow > 1e-5f || sBow.target > 0) bowLayer(g, bl, br);

        // ---- tape-ish instability, BBD chorus ----
        lfo1 = wrap(lfo1 + 0.62 / sr); lfo2 = wrap(lfo2 + 6.7 / sr); lfo3 = wrap(lfo3 + 0.33 / sr);
        wobble.push(amp * (1.f - 0.35f * bow));
        amp = wobble.cubic(sr * (0.0016 + 0.00050 * sin1(lfo1) + 0.000035 * sin1(lfo2)));
        const float dr = sDrift.next();
        partials.drift = 5.f * dr;                        // cents
        amp = copies.process(amp, dr);

        const float side = spread.process(amp);           // width of the direct sound: side only, so the mono sum is untouched
        const float back = 1.f - voice.front, cb = ch * back;
        chor.push(chIn.process(amp));
        const double tri = 4.0 * std::fabs(lfo3 - 0.5) - 1.0;
        // [S] 17-23 ms sweep, a few seconds per cycle; left and right differ only by dry/wet offset
        const float wet = chHp.process(chOut.process(softClip(chor.cubic(sr * (0.020 + 0.0030 * tri)) * 1.1f)));
        float l = amp * (1.f - 0.08f * cb) + wet * cb * 0.30f;
        float r = amp * (1.f - 0.75f * cb) + wet * cb * 0.92f;
        l += bl * bow; r += br * bow;

        // ---- gated, dirty, multi-tap BBD reverb ----
        const float bu = sBurst.next(), gh = sGhost.next(), gl = sGlue.next();
        const float play = played.next(g);
        heard.next(amp);
        float gl_ = 0.f, gr_ = 0.f;
        if (gh > 1e-4f) ghost.process(amp, play, 2.f * p.echoSec, gh, gl_, gr_);
        grains.process(amp, p.grains, sGrains.next(), gl_, gr_);
        reverb(0.5f * (l + r) + 0.35f * (gl_ + gr_), l, r, sp * back * stopped);
        l += gl_; r += gr_;
        if (bu > 1e-4f) burst.process(amp, play, heard.loudest(), bu, l, r);
        if (gl > 1e-4f) glue.process(l, r, gl);
        if (bu > 1e-4f || gl > 1e-4f || sGrains.y > 1e-4f) { l = limit(l); r = limit(r); }

        const float snap = shape.on() ? shape.gain(level) : 1.f;         // lifts the sides too, or attacks would narrow the image
        l *= snap; r *= snap;
        const float md = 0.5f * (l + r), sd = 0.5f * (l - r) * sWide.next() + side * snap;
        l = tiltL.process(md + sd); r = tiltR.process(md - sd);
        const float wm = sMix.next() * on;
        L += wm * (l - L);
        R += wm * (r - R);
    }

private:
    static constexpr int kStrings = 12;
    static constexpr float kChime = 0.5f;

    struct SymString {
        Delay d;
        float len = 100, fb = 0.9f, a = 0.5f, lp = 0, in = 1;
        float process(float x) {
            const float y = d.lin(len);
            lp += a * (y - lp);
            d.push(x * in + lp * fb);
            return y;
        }
    };

    struct Tilt {
        Biquad lo, hi; double sr = 48000; float last = -1;
        void prepare(double s) { sr = s; last = -1; set(0.5f); }
        void reset() { lo.reset(); hi.reset(); }
        void set(float t) {
            if (std::fabs(t - last) < 1e-4f) return;
            last = t;
            const float k = (t - 0.5f) * 2.f;
            lo.lowshelf(sr, 260, -5.0 * k);
            hi.highshelf(sr, 2100, 5.0 * k);
        }
        float process(float x) { return hi.process(lo.process(x)); }
    };

    double sr = 48000, os = 384000;
    RockmanParams p;
    PitchShifter<1> drop, oct;
    DropShifter partials;
    NoteShape shape;
    Echo echo;
    Burst burst;
    Ghost ghost;
    Glue glue;
    Swell fadeIn;
    Drift copies;
    Grains grains;
    Smooth sGrains;
    PlayMeter played, heard;
    Smooth sBurst, sGhost, sGlue, sSwell, sDrift;
    Smooth sTouch, sWide, sBar;
    static constexpr float kTouchRef = -24.f;         // how loud an ordinary note is at the compressor
    float darkSpan = 1.f, eN = -60.f, tNote = 0, barNow = 0;
    FingerStage finger;
    RestGate restGate;
    Oversampler8 over;
    TrebleHold hold;
    PluckPoint pluckPoint;
    Biquad inHp, flat1, pickup, body, exBand, exHp, exLp, preLs, prePk, preHs, postLs, postPk, postHp, lp1, lp2, bax1, bax2;
    Biquad bowBand[4], form[4], bowHp, bowLp, bowNoiseBp, chIn, chOut, chHp, revInLp, revInHp, revMid, outHp;
    SymString sym[kStrings];
    TakeSpread spread;
    Delay fRev, fChor, chor, wobble, rev, bowL, bowR;
    Allpass difF[3], difL[3], difR[3];
    OnePole revFbLp, fFb;
    Biquad lowGuitar; float lowNow = 0.f;            // the voices were fitted to a dropped guitar; a really low one needs its low mids back [M]
    Biquad fIn, fOut, fRevLp, fRevHp, fRevMid;
    KeyGate keyGate;
    double fLfo = 0, lfoR = 0;
    float fEnv = 0, fPeak = 0, fPeakR = 0, fGate = 0;
    int fHold = 0;
    Tilt tiltL, tiltR;
    Biquad eqLow, eqLowMid, eqMid, eqHigh, match[kEq], guitarEq[GuitarEar::kBands];
    float guitarSet[GuitarEar::kBands] = {};
    int voiceNow = -1;
    Svf dark[2];
    float trf = 0, trs = 0, tr = 0, trF = 0, trFr = 0, trS = 0, trSr = 0, trD = 0, trA = 0;
    int darkTick = 0;
    Noise rng;
    Smooth sSustain, sDrive, sTone, sOver, sBow, sChorus, sSpace, sMix, sOn, m1, m2, m3, m4, m5, mGain, mBias, mOpen, sMake, sGuitar;
    float eT = -90, tAtt = 0, tRel = 0, e1 = -90, e2 = -90, e1Att = 0, e1Rel = 0, e2Att = 0, e2Rel = 0;
    float dcA = 0, dc1 = 0, dc2 = 0, led0 = 0;
    float swell = 0, bowAtt = 0, onF = 0, onS = 0, onFast = 0, onFastR = 0, onSlow = 0, bowLev = 0, bowLevA = 0, bowLevR = 0;
    float gate = 0, gateEnv = 0, gateA = 0, gateR = 0, gateEnvR = 0;
    int gateHold = 0, onHold = 0, tick = 0;
    double lfo1 = 0, lfo2 = 0.3, lfo3 = 0.1, lb1 = 0, lb2 = 0.33, lb3 = 0.66, lv = 0;
    float eqState[6] = {99, 99, 99, 99, 99, 99};
    float stringsDrop = -1;

    float coef(float ms) const { return 1.f - std::exp(-1.f / float(sr * ms * 0.001)); }
    static double wrap(double v) { return v >= 1.0 ? v - 1.0 : v; }
    static float sin1(double ph) { return sinTurn(ph); }
    static float limit(float x) { const float q = x * x * 1.6f; return x / std::sqrt(std::sqrt(1.f + q * q)); }   // only touches peaks

    // Anti-parallel LEDs shunting a resistor: solves y + k*sinh(y/s) = x, tabulated
    // over u = x/(1+x) so the knee and the slow log tail are both well sampled.
    static constexpr int kLed = 2048;
    float ledTab[kLed + 2] = {};
    void buildLed() {
        constexpr double s = 0.075;
        const double k = 2.0 / std::sinh(1.0 / s);
        for (int i = 0; i <= kLed + 1; ++i) {
            const double u = std::min(double(i) / kLed, 0.9995), x = u / (1.0 - u);
            double y = std::min(x, s * std::asinh(x / k));
            for (int n = 0; n < 12; ++n) y -= (y + k * std::sinh(y / s) - x) / (1.0 + k / s * std::cosh(y / s));
            ledTab[i] = float(y);
        }
    }
    float led(float x) const {
        const float ax = std::fabs(x), p = ax / (1.f + ax) * kLed;
        const int i = std::min(int(p), kLed - 1);
        const float y = ledTab[i] + (p - float(i)) * (ledTab[i + 1] - ledTab[i]);
        return x < 0 ? -y : y;
    }
    // Op-amp running out of rail: linear, then a tight corner.
    static float opamp(float x) {
        const float q = x * x, t = 1.f + q * q * q;       // x / t^(1/6)
        if (!(t < 1e30f)) return x < 0 ? -1.f : 1.f;
        return x * std::sqrt(invCbrt(t));
    }

    void applyVoice() {
        flat1.highshelf(sr, 3600, voice.flat);           // flatwounds: dark upper partials
        pickup.peak(sr, 2900, 1.3, voice.pick);          // loaded single-coil resonance
        body.peak(sr, 210, 0.7, voice.body);             // stops dropped chords turning to mud before the clipper
        eqLow.lowshelf(sr, 130, voice.low); eqLowMid.peak(sr, 330, 0.9, voice.lowMid);
        eqMid.peak(sr, 850, 0.8, voice.mid); eqHigh.peak(sr, 2600, 0.7, voice.high);
        darkSpan = std::log2(voice.darkHi / voice.darkLo);
        trF = coef(1.2f); trFr = coef(24); trS = coef(45); trSr = coef(160); trD = coef(voice.darkMs); trA = coef(0.42f);
        e1Rel = coef(voice.relMs); e2Att = coef(35 + voice.attMs); e2Rel = coef(520); e1Att = coef(voice.attMs);
        postHp.highpass(os, voice.hpHz, 0.7);
        for (int i = 0; i < kEq; ++i) match[i].peak(sr, kEqHz[i], 1.4, voice.eq[i]);
        tAtt = coef(4); tRel = coef(voice.touchMs); tNote = coef(650);
        keyGate.depthDb = voice.revKey;
        shape.set(voice.snap, voice.snapMs);
        for (Biquad* b : {&revInLp, &fRevLp}) b->lowpass(sr, voice.roomHz, 0.7);
        for (Biquad* b : {&revMid, &fRevMid}) b->peak(sr, 900, 0.7, voice.roomMid);
        for (OnePole* o : {&revFbLp, &fFb}) o->cutoff(sr, voice.loopHz);
        finger.amount = voice.finger; finger.spareDb = voice.fingerSpare; restGate.depthDb = voice.rest;
    }

    void apply(bool force) {
        if (p.voice >= 0 && p.voice != voiceNow) { voiceNow = p.voice; voice = voiceFor(p.voice); applyVoice(); }
        sOn.set(p.on ? 1.f : 0.f);
        sSustain.set(p.sustain); sDrive.set(p.drive); sTone.set(p.tone); sOver.set(p.overtones);
        sBow.set(p.bowed); sChorus.set(p.chorus); sSpace.set(p.space); sMix.set(p.mix);
        drop.setSemitones(-p.drop);
        sBar.set(p.whammy); partials.setSemitones(barNow - p.drop, p.lag);
        sTouch.set(2.f * p.touch - 1.f); echo.set(p.echo, p.echoSec, p.echoRepeats);
        sBurst.set(p.burst); sGhost.set(p.ghost); sGlue.set(p.glue); sSwell.set(p.swell); sDrift.set(p.drift); sGrains.set(p.grains.amount);
        const float w = 2.f * clampf(p.twice, 0.f, 1.f);
        spread.set(w <= 1.f ? voice.spread * w : lerp(voice.spread, 0.9f, w - 1.f), voice.spreadHz, voice.spreadMs);
        sWide.set(voice.width * (w <= 1.f ? w : 0.5f + 0.5f * w));
        oct.setSemitones(12.f);
        // Mode voicings. Clean is near flat [S]; edge cuts bass and lifts treble before the
        // clipper [S]; distortion adds a large boost around 1 kHz [S]. Exact dB values are [E].
        static const float V[3][8] = {
            //  pre low, pre mid, pre high, post low, post mid, gain, bias, how open sustained notes stay
            {-2.5f, 2.0f, 1.0f, 0.5f, 3.0f, 0.55f, 0.00f, 1.0f},
            {-9.0f, 4.0f, 5.0f, 3.0f, 5.5f, 1.30f, 0.06f, 1.0f},
            {-11.0f, 10.0f, -1.0f, 2.5f, 5.5f, 5.50f, 0.10f, 2.5f}};
        const float* v = V[std::max(0, std::min(2, p.mode))];
        m1.set(v[0]); m2.set(v[1]); m3.set(v[2]); m4.set(v[3]); m5.set(v[4]); mGain.set(v[5]); mBias.set(v[6]); mOpen.set(v[7]);
        // Loudness match: measured LUFS of a guitar loop at drive 0, .25, .5, .75, 1 per mode,
        // so changing mode or drive changes the tone and not the volume.
        static const float LU[3][5] = {{-52.2f, -39.7f, -27.9f, -19.2f, -15.0f}, {-45.4f, -33.0f, -22.6f, -17.2f, -14.6f}, {-30.7f, -21.4f, -15.6f, -13.1f, -13.1f}};
        const float dp = clampf(p.drive, 0.f, 1.f) * 4.f;
        const int di = std::min(3, int(dp));
        const float* lu = LU[std::max(0, std::min(2, p.mode))];
        static const float squeezed[3] = {10.3f, 6.7f, 2.8f};      // extra level at full Sustain, taken back out
        const float top = clampf((p.sustain - 0.66f) / 0.34f, 0.f, 1.f);
        const float even = 2.2f * (p.sustain - 0.5f) + 8.f * std::max(0.f, p.space - 0.25f);   // Sustain and the long reverb both add level
        sMake.set(dbToGain(voice.trim - 21.f - even - squeezed[std::max(0, std::min(2, p.mode))] * top * top - lerp(lu[di], lu[di + 1], dp - float(di))));
        sGuitar.set(dbToGain(p.guitar[0]));
        for (int i = 0; i < GuitarEar::kBands; ++i)
            if (p.guitar[1 + i] != guitarSet[i]) { guitarSet[i] = p.guitar[1 + i]; guitarEq[i].peak(sr, GuitarEar::kHz[i], 1.0, guitarSet[i]); }
        updateStrings(false);
        if (force) snap();
    }

    void updateEq() {
        for (int i = 0; i < 31 && tick == 32; ++i) { m1.next(); m2.next(); m3.next(); m4.next(); m5.next(); }
        const float v[5] = {m1.y, m2.y, m3.y, m4.y, m5.y};
        bool ch = false;
        for (int i = 0; i < 5; ++i) if (std::fabs(v[i] - eqState[i]) > 1e-3f) { eqState[i] = v[i]; ch = true; }
        if (ch) {
            preLs.lowshelf(sr, 240, v[0]);
            prePk.peak(sr, 1000, 0.6, v[1]);
            preHs.highshelf(sr, 2800, v[2]);
            postLs.lowshelf(os, 150, v[3]);
            postPk.peak(os, 760, 0.8, v[4]);
        }
        led0 = led(mBias.y);
        for (int i = 0; i < 32; ++i) { sTone.next(); mOpen.next(); }
        const float t = sTone.y;
        if (std::fabs(t - eqState[5]) > 1e-3f) { eqState[5] = t; bax2.highshelf(os, 10000, -4.0 + 8.0 * t); }
        tiltL.set(t); tiltR.set(t);
        setLow(lowNow + 0.05f * (clampf(1.f - p.drop / 3.f, 0.f, 1.f) - lowNow));
    }
    void setLow(float k) {                               // all of it at Drop 0, none from 3 up
        k = k < 1e-3f ? 0.f : k > 0.999f ? 1.f : k;
        if (k == lowNow) return;
        lowNow = k; lowGuitar.peak(sr, 380, 0.5, 2.2f * k);
    }

    // Six open strings of the instrument you hear after the drop, plus the short
    // string lengths behind an offset guitar's bridge [E], which ring on their own.
    void updateStrings(bool force) {
        if (!force && std::fabs(p.drop - stringsDrop) < 0.01f) return;
        stringsDrop = p.drop;
        static const float open[6] = {82.41f, 110.f, 146.83f, 196.f, 246.94f, 329.63f};
        static const float behind[6] = {1174.f, 1327.f, 1492.f, 1689.f, 1911.f, 2143.f};
        const float r = std::exp2(-p.drop / 12.f);
        for (int i = 0; i < kStrings; ++i) {
            const bool o = i < 6;
            const float f = o ? open[i] * r : behind[i - 6];
            const float t60 = o ? 2.6f - 0.18f * float(i) : 0.42f;
            const float fc = o ? 2600.f : 6500.f;
            auto& s = sym[i];
            s.a = 1.f - std::exp(-2.f * float(kPi) * fc / float(sr));
            const float lpDelay = (1.f - s.a) / s.a;
            s.len = std::max(2.f, float(sr) / f - lpDelay - 1.f);
            s.fb = std::pow(10.f, -3.f / (t60 * f));
            s.in = (o ? 0.030f : 0.055f);
        }
    }

    // Flatwound strings played direct lose their highs within a tenth of a second while the
    // lows hang on. The compressor would undo that, so a low-pass follows each pluck instead.
    float pluckFilter(float x, float g, float ov) {
        const float a = std::fabs(g);
        trf += (a > trf ? trF : trFr) * (a - trf);
        trs += (trf > trs ? trS : trSr) * (trf - trs);
        const float hit = clampf((trf / (trs + 0.002f) - 1.25f) * 0.9f * voice.pluck, 0.f, 1.f);
        tr = hit > tr ? tr + trA * (hit - tr) : tr + trD * (hit - tr);
        if (--darkTick <= 0) {
            darkTick = 8;
            const float shift = fastExp2((sTone.y - 0.5f) * (sTone.y > 0.5f ? 6.f : 3.f) + (ov - 0.4f) * 1.5f) * mOpen.y;
            const float fc = std::min(voice.darkLo * fastExp2(darkSpan * tr) * shift, float(sr) * 0.42f);
            dark[0].set(sr, fc, 0.54f); dark[1].set(sr, fc * 1.35f, 0.9f);
        }
        return dark[1].lp(dark[0].lp(x));
    }

    void bowLayer(float g, float& outL, float& outR) {
        const float a = std::fabs(g);
        onF += (a > onF ? onFast : onFastR) * (a - onF);
        onS += onSlow * (onF - onS);
        if (onHold > 0) --onHold;
        else if (onF > 0.006f && onF > onS * 1.9f) { swell *= 0.12f; onHold = int(sr * 0.09); }
        swell += bowAtt * (1.f - swell);
        bowLev += (a > bowLev ? bowLevA : bowLevR) * (a - bowLev);

        float o[1] = {g};
        oct.process(o);
        const float n = 1.f / (bowLev + 0.004f);
        const float src = (g + 0.55f * o[0]) * n;
        float s = 0;
        for (auto& b : bowBand) {
            const float v = b.process(src) * 2.4f;
            s += std::tanh(v + 0.35f) - 0.33638f;       // per-band stick-slip buzz without chord mud
        }
        s += bowNoiseBp.process(rng.bi()) * 0.06f;
        s = bowLp.process(bowHp.process(s));
        for (auto& f : form) s = f.process(s);
        const float amp = swell * std::min(1.f, std::sqrt(bowLev * 9.f)) * clampf((bowLev - 0.0008f) * 400.f, 0.f, 1.f) * 0.21f;
        s *= amp * swell;

        lb1 = wrap(lb1 + 0.41 / sr); lb2 = wrap(lb2 + 0.57 / sr); lb3 = wrap(lb3 + 0.73 / sr); lv = wrap(lv + 5.1 / sr);
        const double vib = 0.00016 * sin1(lv);
        bowL.push(s);
        outL = 0.62f * bowL.cubic(sr * (0.0070 + 0.0018 * sin1(lb1) + vib)) + 0.48f * bowL.cubic(sr * (0.0125 + 0.0023 * sin1(lb2) + vib));
        outR = 0.62f * bowL.cubic(sr * (0.0085 + 0.0018 * sin1(lb1 + 0.5) + vib)) + 0.48f * bowL.cubic(sr * (0.0145 + 0.0021 * sin1(lb3) + vib));
    }

    // The order he is reported to use live: chorus and a distorted, gated reverb first, then the
    // 4-track, so a hard note drives its own echo into the preamp. Gate follows the dry guitar.
    float frontEffects(float d, float dry, float ch, float sp) {
        if (voice.front <= 0.f) return d;
        fLfo = wrap(fLfo + 1.0 / sr);
        fChor.push(fIn.process(d));
        const double tri = 4.0 * std::fabs(fLfo - 0.5) - 1.0;
        const float wet = fOut.process(fChor.cubic(sr * (0.0195 + 0.0012 * tri)));
        const float x = d * (1.f - 0.35f * ch) + wet * ch * 0.75f;

        const float a = std::fabs(dry);
        fEnv = std::max(a, fEnv + gateEnvR * (a - fEnv));
        fPeak = std::max(fEnv, fPeak * fPeakR);
        if (fEnv > std::max(0.004f, fPeak * 0.10f)) fHold = int(sr * 0.12);
        else if (fHold > 0) --fHold;
        const float open = fHold > 0 ? 1.f : 0.f;
        fGate += (open > fGate ? gateA : gateR) * (open - fGate);
        static const double tap[6] = {0.0198, 0.0331, 0.0597, 0.0863, 0.1395, 0.1664};
        float t[6];
        for (int i = 0; i < 6; ++i) t[i] = fRev.lin(float(tap[i] * sr));
        fRev.push(softClip(room(fRevMid, fRevLp.process(fRevHp.process(x))) + fFb.lp(t[5]) * voice.tail));
        float w = 0.44f * (t[0] - t[1]) + 0.40f * (t[2] + t[3]) + 0.34f * (t[4] - t[5]);
        for (auto& q : difF) w = q.process(w);
        w = std::tanh(w * voice.dirt * 2.f) / std::max(0.8f, voice.dirt);
        return x + w * fGate * sp * 0.9f;
    }

    float room(Biquad& b, float x) { return voice.roomMid == 0.f ? x : b.process(x); }

    void reverb(float in, float& l, float& r, float amt) {
        const float a = std::fabs(in);
        gateEnv = std::max(a, gateEnv + gateEnvR * (a - gateEnv));
        if (gateEnv > 0.035f) gateHold = int(sr * 0.21);
        else if (gateHold > 0) --gateHold;
        const float open = gateHold > 0 ? 1.f : 0.f;
        gate += (open > gate ? gateA : gateR) * (open - gate);

        // [S] MN3011 tap positions 396/662/1194/1726/2790/3328 at a 10 kHz clock; every other tap per side
        static const double tap[6] = {0.0198, 0.0331, 0.0597, 0.0863, 0.1395, 0.1664};
        float t[6];
        for (int i = 0; i < 6; ++i) t[i] = rev.lin(float(tap[i] * sr));
        float back = t[5];
        if (voice.revWander > 0.f) {                    // a BBD clock is never quite steady; a loop that is rings at one fixed period
            lfoR = wrap(lfoR + 0.53 / sr);
            back = rev.lin(float(sr * (tap[5] + 0.001 * voice.revWander * sin1(lfoR))));
        }
        const float fb = revFbLp.lp(back) * voice.tail;
        rev.push(softClip((room(revMid, revInLp.process(revInHp.process(in))) * 1.6f + fb)));
        float wl = 0.62f * t[0] + 0.54f * t[2] + 0.44f * t[4];
        float wr = 0.60f * t[1] + 0.50f * t[3] + 0.42f * t[5];
        for (auto& d : difL) wl = d.process(wl);
        for (auto& d : difR) wr = d.process(wr);
        l += wl * gate * amt * 0.95f;
        r += wr * gate * amt * 0.95f;
    }
};

} // namespace lofi
