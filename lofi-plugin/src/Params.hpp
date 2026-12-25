// Parameter list and factory presets, shared by the audio and interface code.
// Order is part of the saved-project format: only ever append.
#pragma once

#include "dsp/LofiEngine.hpp"
#include <cstdio>

enum ParamId : uint32_t {
    pLowpassOn, pLowpass, pPhoneOn, pWarmthOn, pWarmth, pRoomOn, pRoom, pWowOn, pWow, pVinylOn, pVinyl, pTape, pOutput,
    pRockOn, pMode, pDrop, pSustain, pDrive, pTone, pOvertones, pBowed, pChorus, pSpace, pMix,
    pBypass,
    pMeterIn, pMeterOut, pMeterGr,          // outputs, for the interface
    kParamCount
};
constexpr uint32_t kPresetParams = pBypass;    // presets store everything before the bypass switch

enum class Kind { Toggle, Percent, Hertz, Semis, Db, Mode, Meter };

struct ParamDef { const char* id; const char* name; Kind kind; float min, max, def; };

constexpr ParamDef kParams[kParamCount] = {
    {"lowpassOn", "Low-pass On", Kind::Toggle, 0, 1, 1},
    {"lowpass", "Low-pass Cutoff", Kind::Hertz, 300, 15000, 3000},
    {"phoneOn", "Phone On", Kind::Toggle, 0, 1, 0},
    {"warmthOn", "Warmth On", Kind::Toggle, 0, 1, 1},
    {"warmth", "Warmth", Kind::Percent, 0, 100, 40},
    {"roomOn", "Room On", Kind::Toggle, 0, 1, 1},
    {"room", "Room", Kind::Percent, 0, 100, 25},
    {"wowOn", "Wow/Flutter On", Kind::Toggle, 0, 1, 1},
    {"wow", "Wow/Flutter", Kind::Percent, 0, 100, 20},
    {"vinylOn", "Vinyl Noise On", Kind::Toggle, 0, 1, 1},
    {"vinyl", "Vinyl Noise", Kind::Percent, 0, 100, 20},
    {"tape", "Tape Pitch", Kind::Semis, -6, 2, 0},
    {"output", "Output", Kind::Db, -24, 12, 0},
    {"rockOn", "Rockman On", Kind::Toggle, 0, 1, 0},
    {"mode", "Rockman Mode", Kind::Mode, 0, 2, 1},
    {"drop", "Baritone Drop", Kind::Semis, 0, 12, 5},
    {"sustain", "Sustain", Kind::Percent, 0, 100, 66},
    {"drive", "Drive", Kind::Percent, 0, 100, 47},
    {"tone", "Tone", Kind::Percent, 0, 100, 80},
    {"overtones", "Overtones", Kind::Percent, 0, 100, 62},
    {"bowed", "Bowed Pad", Kind::Percent, 0, 100, 0},
    {"chorus", "Chorus", Kind::Percent, 0, 100, 0},
    {"space", "Space", Kind::Percent, 0, 100, 14},
    {"mix", "Rockman Mix", Kind::Percent, 0, 100, 100},
    {"bypass", "Bypass", Kind::Toggle, 0, 1, 0},
    {"meterIn", "Input Level", Kind::Meter, 0, 2, 0},
    {"meterOut", "Output Level", Kind::Meter, 0, 2, 0},
    {"meterGr", "Gain Reduction", Kind::Meter, 0, 60, 0},
};

struct Preset { const char* name; float v[kPresetParams]; };

// The first six match the original web app; the rest use the Rockman chain. The seven named
// after songs were set by measuring against those songs (see the README).
constexpr Preset kPresets[] = {
    //                      LPon  LP     Ph Won  W   Ron  R   WFon WF  Von  V   Tape  Out | Rk Md Drop Sus Drv Ton Ovr Bow Cho Spc Mix
    {"Classic Lofi",       {1, 3000,  0, 1, 40, 1, 25, 1, 20, 1, 20,   0,     0,   0, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Study Beats",        {1, 4500,  0, 1, 20, 1, 15, 0, 10, 1, 10,   0,     0,   0, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Rainy Day",          {1, 2000,  0, 1, 55, 1, 40, 1, 14, 1, 38,  -0.53f, 0,   0, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Old Radio",          {1, 2500,  1, 1, 65, 1,  8, 1, 35, 1, 32,   0,     0,   0, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Vinyl",              {1, 5500,  0, 1, 30, 0, 18, 1, 14, 1, 45,   0,     0,   0, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Clean",              {0, 15000, 0, 0,  0, 0,  0, 0,  0, 0,  0,   0,     0,   0, 1, 0, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"ROCKMAN Riff",       {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 66, 47, 80, 62,  0,  0, 14, 100}},
    {"Dream Police",       {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 22, 46, 65, 20,  0,  9, 26, 100}},
    {"Lonely Fight",       {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 23, 46, 50, 18,  0, 20, 57, 100}},
    {"You Got It",         {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 36, 46, 27, 38,  0, 52, 51, 100}},
    {"You Got It Bright",  {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 36, 46, 75, 38,  0, 52, 51, 100}},
    {"Little Bit More",    {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5,  8, 64, 33, 40,  0,  0, 79, 100}},
    {"How Many Miles",     {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 32, 44, 55, 43,  0, 26, 46, 100}},
    {"Are You Looking Up", {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5, 14, 63, 55, 14,  0,  9, 30, 100}},
    {"Volume On 10",       {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 4, 40, 82, 62, 45,  0,  0, 26, 100}},
    {"Tape Vibrato",       {0, 6000,  0, 1, 35, 0, 20, 1, 30, 0, 10,   0,     0,   1, 1, 3, 30, 44, 55, 30,  0,  0, 45, 100}},
    {"Blown Preamp",       {1, 5200,  0, 1, 25, 0, 20, 1, 16, 0, 10,   0,     0,   1, 1, 7, 65, 85, 45, 35,  0, 35, 35, 100}},
    {"Dream Lead",         {0, 6000,  0, 1, 15, 1, 12, 1, 14, 0, 10,   0,     0,   1, 2, 5, 70, 40, 45, 60, 15, 60, 45, 100}},
    {"Bowed Pad",          {0, 6000,  0, 1, 12, 1, 25, 1, 14, 0, 10,   0,     0,   1, 0, 5, 65, 30, 50, 45, 80, 55, 45, 100}},
    {"Bedroom 4-Track",    {1, 4200,  0, 1, 45, 1, 18, 1, 32, 1, 16,  -0.20f, 0,   1, 1, 5, 60, 55, 45, 40, 10, 45, 30, 100}},
};
constexpr uint32_t kPresetCount = sizeof(kPresets) / sizeof(kPresets[0]);

inline lofi::EngineParams toEngine(const float* v) {
    lofi::EngineParams e;
    const auto on = [&](uint32_t i) { return v[i] > 0.5f; };
    const auto pc = [&](uint32_t i) { return v[i] * 0.01f; };
    e.bypass = on(pBypass);
    e.lowpassOn = on(pLowpassOn); e.lowpassHz = v[pLowpass]; e.phoneOn = on(pPhoneOn);
    e.warmthOn = on(pWarmthOn); e.warmth = pc(pWarmth); e.roomOn = on(pRoomOn); e.room = pc(pRoom);
    e.wowOn = on(pWowOn); e.wow = pc(pWow); e.vinylOn = on(pVinylOn); e.vinyl = pc(pVinyl);
    e.tapeSemis = v[pTape]; e.outputDb = v[pOutput];
    auto& r = e.rock;
    r.on = on(pRockOn); r.mode = int(v[pMode] + 0.5f); r.drop = v[pDrop]; r.sustain = pc(pSustain); r.drive = pc(pDrive);
    r.tone = pc(pTone); r.overtones = pc(pOvertones); r.bowed = pc(pBowed); r.chorus = pc(pChorus); r.space = pc(pSpace); r.mix = pc(pMix);
    return e;
}

inline void formatValue(uint32_t i, float v, char* out, size_t n) {
    switch (kParams[i].kind) {
        case Kind::Toggle:  std::snprintf(out, n, "%s", v > 0.5f ? "ON" : "OFF"); break;
        case Kind::Percent: std::snprintf(out, n, "%.0f%%", v); break;
        case Kind::Hertz:   v < 1000 ? std::snprintf(out, n, "%.0f Hz", v) : std::snprintf(out, n, "%.1f kHz", v * 0.001f); break;
        case Kind::Semis:   i == pDrop ? std::snprintf(out, n, v < 0.05f ? "OFF" : "-%.4g st", double(std::round(v * 10) / 10))
                                       : std::snprintf(out, n, "%+.2f st", std::fabs(v) < 0.005f ? 0.0 : double(v)); break;
        case Kind::Db:      std::snprintf(out, n, "%+.1f dB", std::fabs(v) < 0.05f ? 0.0 : double(v)); break;
        case Kind::Mode:    std::snprintf(out, n, "%s", v < 0.5f ? "CLEAN" : v < 1.5f ? "EDGE" : "DIST"); break;
        case Kind::Meter:   std::snprintf(out, n, "%.2f", v); break;
    }
}
