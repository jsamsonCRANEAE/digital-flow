#include "DistrhoPlugin.hpp"
#include "extra/ScopedDenormalDisable.hpp"
#include "Params.hpp"

START_NAMESPACE_DISTRHO

class LofiPlugin : public Plugin {
public:
    LofiPlugin() : Plugin(kParamCount, kPresetCount, 0) {
        for (uint32_t i = 0; i < kParamCount; ++i) values[i] = kParams[i].def;
        engine.prepare(getSampleRate());
        engine.setParams(toEngine(values));
        engine.snap();
    }

protected:
    const char* getLabel() const override { return "LofiFilter"; }
    const char* getDescription() const override { return "Lofi tape, vinyl and direct-recorded baritone guitar effect."; }
    const char* getMaker() const override { return DISTRHO_PLUGIN_BRAND; }
    const char* getHomePage() const override { return DISTRHO_PLUGIN_URI; }
    const char* getLicense() const override { return "ISC"; }
    uint32_t getVersion() const override { return d_version(1, 0, 0); }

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
            case Kind::Meter:   p.hints = kParameterIsOutput; break;
            case Kind::Mode:
                p.hints |= kParameterIsInteger;
                p.enumValues.count = 3;
                p.enumValues.restrictedMode = true;
                p.enumValues.values = new ParameterEnumerationValue[3]{{0.f, "Clean"}, {1.f, "Edge"}, {2.f, "Distortion"}};
                break;
        }
        if (i == pBypass) p.initDesignation(kParameterDesignationBypass);
    }
    void initProgramName(uint32_t i, String& name) override { name = kPresets[i].name; }

    float getParameterValue(uint32_t i) const override { return values[i]; }
    void setParameterValue(uint32_t i, float v) override {
        if (i >= pMeterIn || !std::isfinite(v)) return;
        values[i] = lofi::clampf(v, kParams[i].min, kParams[i].max);
        dirty = true;
    }
    void loadProgram(uint32_t n) override {
        if (n >= kPresetCount) return;
        for (uint32_t i = 0; i < kPresetParams; ++i) values[i] = kPresets[n].v[i];
        dirty = true;
    }

    void activate() override { engine.reset(); engine.setParams(toEngine(values)); engine.snap(); }
    void sampleRateChanged(double sr) override { engine.prepare(sr); engine.setParams(toEngine(values)); engine.snap(); }

    void run(const float** in, float** out, uint32_t frames) override {
        const ScopedDenormalDisable sdd;
        if (dirty) { dirty = false; engine.setParams(toEngine(values)); }
        engine.process(in[0], in[1], out[0], out[1], frames);
        // Peak-hold with a host-block-size independent decay so the UI never misses a hit.
        const float k = std::exp(-float(frames) / float(getSampleRate() * 0.09));
        values[pMeterIn] = std::max(std::min(engine.inPeak, 2.f), values[pMeterIn] * k);
        values[pMeterOut] = std::max(std::min(engine.outPeak, 2.f), values[pMeterOut] * k);
        values[pMeterGr] = engine.grDb;
    }

private:
    lofi::LofiEngine engine;
    float values[kParamCount] = {};
    bool dirty = true;
    DISTRHO_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR(LofiPlugin)
};

Plugin* createPlugin() { return new LofiPlugin(); }

END_NAMESPACE_DISTRHO
