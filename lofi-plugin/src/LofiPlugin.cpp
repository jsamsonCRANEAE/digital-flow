#include "DistrhoPlugin.hpp"
#include "extra/ScopedDenormalDisable.hpp"
#include "Params.hpp"
#include <atomic>

START_NAMESPACE_DISTRHO

class LofiPlugin : public Plugin {
public:
    LofiPlugin() : Plugin(kParamCount, kPresetCount, 0) {
        for (uint32_t i = 0; i < kParamCount; ++i) values[i] = kParams[i].def;
        engine.prepare(getSampleRate());
        report();
        apply();
        engine.snap();
    }

protected:
    const char* getLabel() const override { return "LofiFilter"; }
    const char* getDescription() const override { return "Lofi tape, vinyl and direct-recorded baritone guitar effect."; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getHomePage() const override { return DISTRHO_PLUGIN_URI; }
    const char* getLicense() const override { return "ISC"; }
    uint32_t getVersion() const override { return d_version(1, 9, 0); }

    void initParameter(uint32_t i, Parameter& p) override {
        const ParamDef& d = kParams[i];
        p.symbol = d.id;
        p.name = d.name;
        p.ranges.min = d.min; p.ranges.max = d.max; p.ranges.def = d.def;
        p.hints = kParameterIsAutomatable;
        switch (d.kind) {
            case Kind::Toggle:  p.hints |= kParameterIsBoolean | kParameterIsInteger; break;
            case Kind::Percent: p.unit = "%"; break;
            case Kind::Hertz:   p.unit = "Hz"; p.hints |= kParameterIsLogarithmic; break;
            case Kind::Semis:   p.unit = "st"; break;
            case Kind::Db:      p.unit = "dB"; break;
            case Kind::Guitar:  p.unit = "dB"; p.hints |= kParameterIsHidden; break;
            case Kind::Meter:   p.hints = kParameterIsOutput; break;
            case Kind::Voice:
                p.hints |= kParameterIsInteger;
                p.enumValues.count = lofi::kVoiceCount;
                p.enumValues.restrictedMode = true;
                p.enumValues.values = new ParameterEnumerationValue[lofi::kVoiceCount];
                for (int k = 0; k < lofi::kVoiceCount; ++k) { p.enumValues.values[k].value = float(k); p.enumValues.values[k].label = lofi::kVoiceNames[k]; }
                break;
            case Kind::Mode:
                p.hints |= kParameterIsInteger;
                p.enumValues.count = 3;
                p.enumValues.restrictedMode = true;
                p.enumValues.values = new ParameterEnumerationValue[3]{{0.f, "Clean"}, {1.f, "Edge"}, {2.f, "Distortion"}};
                break;
            case Kind::Speed:
                p.hints |= kParameterIsInteger;
                p.enumValues.count = 3;
                p.enumValues.restrictedMode = true;
                p.enumValues.values = new ParameterEnumerationValue[3]{{0.f, "High"}, {1.f, "Normal"}, {2.f, "Slow"}};
                break;
        }
        if (d.kind == Kind::Time) p.unit = "%";
        if (i == pTunerOn) p.hints = kParameterIsBoolean | kParameterIsInteger | kParameterIsHidden;
        if (i == pLearn) p.hints = kParameterIsBoolean | kParameterIsInteger | kParameterIsHidden;
        if (i == pBypass) p.initDesignation(kParameterDesignationBypass);
    }
    void initProgramName(uint32_t i, String& name) override { name = kPresets[i].name; }

    float getParameterValue(uint32_t i) const override { return values[i]; }
    void setParameterValue(uint32_t i, float v) override {
        if (i >= kParamCount || isOutput(i) || !std::isfinite(v)) return;
        v = lofi::clampf(v, kParams[i].min, kParams[i].max);
        if (i == pLearn && (v > 0.5f) != (values[i] > 0.5f)) learnEdge = v > 0.5f ? 1 : -1;
        values[i] = v;
        report();
        dirty = true;
    }
    void loadProgram(uint32_t n) override {
        if (n >= kPresetCount) return;
        for (uint32_t i = 0; i < kPresetParams; ++i) values[i] = kPresets[n].v[i];
        values[pVoice] = float(kPresets[n].voice);
        for (uint32_t i = 0; i < kPlayCount; ++i) values[kPlay + i] = kPresets[n].play[i];
        for (uint32_t i = 0; i < kPedalCount; ++i) values[kPedal + i] = kPresets[n].pedal[i];
        for (uint32_t i = 0; i < kGrainCount; ++i) values[kGrain + i] = kPresets[n].grain[i];
        for (uint32_t i = 0; i < kAnalogCount; ++i) values[kAnalog + i] = kPresets[n].analog[i];
        for (uint32_t i = 0; i < kFourCount; ++i) values[kFour + i] = kPresets[n].four[i];
        report();
        dirty = true;
    }

    void activate() override { apply(); engine.reset(); engine.snap(); }
    void sampleRateChanged(double sr) override { engine.prepare(sr); apply(); engine.snap(); report(); }

    void run(const float** in, float** out, uint32_t frames) override {
        const ScopedDenormalDisable sdd;
        const TimePosition& pos = getTimePosition();
        const double tempo = pos.bbt.valid && pos.bbt.beatsPerMinute > 1.0 ? pos.bbt.beatsPerMinute : 120.0;
        if (std::fabs(tempo - bpm) > 0.01) { bpm = tempo; dirty = true; }
        if (dirty) { dirty = false; apply(); }
        engine.tuning = values[pTunerOn] > 0.5f;
        const int edge = learnEdge.exchange(0);
        auto& ear = engine.guitarEar();
        if (edge > 0) { ear.start(); values[pLearned] = 0.f; } else if (edge < 0) ear.cancel();
        engine.process(in[0], in[1], out[0], out[1], frames);
        // Peak-hold with a host-block-size independent decay so the UI never misses a hit.
        const float k = std::exp(-float(frames) / float(getSampleRate() * 0.09));
        values[pMeterIn] = std::max(std::min(engine.inPeak, 2.f), values[pMeterIn] * k);
        values[pMeterOut] = std::max(std::min(engine.outPeak, 2.f), values[pMeterOut] * k);
        values[pMeterGr] = engine.grDb;
        if (ear.progress >= 1.f && !ear.active) for (uint32_t i = 0; i < kGuitarSlots; ++i) values[pHeard0 + i] = ear.result[i];
        values[pLearned] = ear.progress;
        values[pTunerHz] = engine.tuning ? engine.tuner.hz : 0.f;
    }

private:
    // The delay is worked out where parameters arrive, so a host that asks right after loading a song gets the truth.
    void report() { lag.update(values); setLatency(lag.on ? uint32_t(engine.shiftLatency()) : 0); }
    void apply() { auto e = toEngine(values, bpm); e.rock.lag = lag.on; engine.setParams(e); }

    lofi::LofiEngine engine;
    LagRule lag;
    double bpm = 120.0;
    float values[kParamCount] = {};
    bool dirty = true;
    std::atomic<int> learnEdge{0};
    DISTRHO_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(LofiPlugin)
};

Plugin* createPlugin() { return new LofiPlugin(); }

END_NAMESPACE_DISTRHO
