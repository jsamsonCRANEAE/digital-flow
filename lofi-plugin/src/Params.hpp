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
    pVoice,                                 // which song's voicing the Rockman chain uses
    pGuitar0, pGuitar1, pGuitar2, pGuitar3, pGuitar4, pGuitar5, pGuitar6, pGuitar7,   // correction for the player's guitar
    pLearn,                                 // 1 while listening to the guitar
    pHeard0, pHeard1, pHeard2, pHeard3, pHeard4, pHeard5, pHeard6, pHeard7, pLearned,  // outputs: the result, then progress
    kParamCount
};
constexpr uint32_t kGuitarSlots = 8;
constexpr bool isOutput(uint32_t i) { return (i >= pMeterIn && i <= pMeterGr) || i >= pHeard0; }
constexpr uint32_t kPresetParams = pBypass;    // presets store everything before the bypass switch

enum class Kind { Toggle, Percent, Hertz, Semis, Db, Mode, Meter, Voice, Guitar };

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
    {"drop", "Baritone Drop", Kind::Semis, 0, 12, 7},
    {"sustain", "Sustain", Kind::Percent, 0, 100, 8},
    {"drive", "Drive", Kind::Percent, 0, 100, 57},
    {"tone", "Tone", Kind::Percent, 0, 100, 55},
    {"overtones", "Overtones", Kind::Percent, 0, 100, 33},
    {"bowed", "Bowed Pad", Kind::Percent, 0, 100, 0},
    {"chorus", "Chorus", Kind::Percent, 0, 100, 34},
    {"space", "Space", Kind::Percent, 0, 100, 44},
    {"mix", "Rockman Mix", Kind::Percent, 0, 100, 100},
    {"bypass", "Bypass", Kind::Toggle, 0, 1, 0},
    {"meterIn", "Input Level", Kind::Meter, 0, 2, 0},
    {"meterOut", "Output Level", Kind::Meter, 0, 2, 0},
    {"meterGr", "Gain Reduction", Kind::Meter, 0, 60, 0},
    {"voice", "Rockman Voice", Kind::Voice, 0, float(lofi::kVoiceCount - 1), 0},
    {"guitarLevel", "My Guitar Level", Kind::Guitar, -18, 30, 0},
    {"guitar100", "My Guitar 100 Hz", Kind::Guitar, -20, 20, 0},
    {"guitar200", "My Guitar 200 Hz", Kind::Guitar, -20, 20, 0},
    {"guitar400", "My Guitar 400 Hz", Kind::Guitar, -20, 20, 0},
    {"guitar800", "My Guitar 800 Hz", Kind::Guitar, -20, 20, 0},
    {"guitar1600", "My Guitar 1.6 kHz", Kind::Guitar, -20, 20, 0},
    {"guitar3200", "My Guitar 3.2 kHz", Kind::Guitar, -20, 20, 0},
    {"guitar6400", "My Guitar 6.4 kHz", Kind::Guitar, -20, 20, 0},
    {"learn", "Match My Guitar", Kind::Toggle, 0, 1, 0},
    {"heard0", "Heard 0", Kind::Meter, -40, 40, 0},
    {"heard1", "Heard 1", Kind::Meter, -40, 40, 0},
    {"heard2", "Heard 2", Kind::Meter, -40, 40, 0},
    {"heard3", "Heard 3", Kind::Meter, -40, 40, 0},
    {"heard4", "Heard 4", Kind::Meter, -40, 40, 0},
    {"heard5", "Heard 5", Kind::Meter, -40, 40, 0},
    {"heard6", "Heard 6", Kind::Meter, -40, 40, 0},
    {"heard7", "Heard 7", Kind::Meter, -40, 40, 0},
    {"learned", "Match Progress", Kind::Meter, 0, 1, 0},
};

struct Preset { const char* name; int voice; float v[kPresetParams]; };

// The first six match the original web app; the rest use the Rockman chain. Rockman Standard is one
// setting fitted to seven songs at once; the song presets lean from it towards one song (see the README).
constexpr Preset kPresets[] = {
    //                    Voice  LPon  LP    Ph Won  W   Ron  R   WFon WF  Von  V   Tape  Out | Rk Md Drop Sus Drv Ton Ovr Bow Cho Spc Mix
    {"Classic Lofi",       0, {1, 3000,  0, 1, 40, 1, 25, 1, 20, 1, 20,   0,     0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Study Beats",        0, {1, 4500,  0, 1, 20, 1, 15, 0, 10, 1, 10,   0,     0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Rainy Day",          0, {1, 2000,  0, 1, 55, 1, 40, 1, 14, 1, 38,  -0.53f, 0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Old Radio",          0, {1, 2500,  1, 1, 65, 1,  8, 1, 35, 1, 32,   0,     0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Vinyl",              0, {1, 5500,  0, 1, 30, 0, 18, 1, 14, 1, 45,   0,     0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Clean",              0, {0, 15000, 0, 0,  0, 0,  0, 0,  0, 0,  0,   0,     0,   0, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"Rockman Standard",   0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   8,  57,  55,  33,   0,  34,  44, 100}},
    {"ROCKMAN Riff",       1, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 5,  28,  54,  55,  57,   0,  17,  45, 100}},
    {"Dream Police",       2, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  27,  63,  55,  23,   0,  31,  40, 100}},
    {"Lonely Fight",       3, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  12,  57,  55,  25,   0,  55,  45, 100}},
    {"You Got It",         4, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   4,  59,  55,  26,   0,  48,  44, 100}},
    {"You Got It Bright",  5, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   4,  59,  55,  26,   0,  48,  44, 100}},
    {"Little Bit More",    6, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  10,  54,  55,  31,   0,  18,  67, 100}},
    {"How Many Miles",     7, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   8,  56,  55,  23,   0,  26,  39, 100}},
    {"Are You Looking Up", 8, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 4,   5,  59,  55,  18,   0,  35,  46, 100}},
    {"Volume On 10",       0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,  0.1f,   1, 1, 7,  35,  88,  55,  33,   0,  34,  44, 100}},
    {"Tape Vibrato",       0, {0, 6000,  0, 1, 35, 0, 20, 1, 30, 0, 10,   0,     -2.1f,   1, 1, 3,  15,  55,  55,  20,   0,   0,  45, 100}},
    {"Blown Preamp",       0, {1, 5200,  0, 1, 25, 0, 20, 1, 16, 0, 10,   0,     -1.7f,   1, 1, 7,  55,  88,  50,  35,   0,  35,  35, 100}},
    {"Dream Lead",         0, {0, 6000,  0, 1, 15, 1, 12, 1, 14, 0, 10,   0,     -0.1f,   1, 2, 7,  70,  40,  50,  60,  15,  60,  45, 100}},
    {"Bowed Pad",          0, {0, 6000,  0, 1, 12, 1, 25, 1, 14, 0, 10,   0,     -2.4f,   1, 0, 7,  65,  30,  50,  45,  80,  55,  45, 100}},
    {"Bedroom 4-Track",    0, {1, 4200,  0, 1, 45, 1, 18, 1, 32, 1, 16,  -0.20f,   -0.7f,   1, 1, 7,  60,  55,  50,  40,  10,  45,  30, 100}},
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
    r.voice = int(v[pVoice] + 0.5f);
    for (uint32_t i = 0; i < kGuitarSlots; ++i) r.guitar[i] = v[pGuitar0 + i];
    return e;
}

inline void formatValue(uint32_t i, float v, char* out, size_t n) {
    switch (kParams[i].kind) {
        case Kind::Toggle:  std::snprintf(out, n, "%s", v > 0.5f ? "ON" : "OFF"); break;
        case Kind::Percent: std::snprintf(out, n, "%.0f%%", v); break;
        case Kind::Hertz:   v < 1000 ? std::snprintf(out, n, "%.0f Hz", v) : std::snprintf(out, n, "%.1f kHz", v * 0.001f); break;
        case Kind::Semis:   i == pDrop ? std::snprintf(out, n, v < 0.05f ? "OFF" : "-%.4g st", double(std::round(v * 10) / 10))
                                       : std::snprintf(out, n, "%+.2f st", std::fabs(v) < 0.005f ? 0.0 : double(v)); break;
        case Kind::Guitar:
        case Kind::Db:      std::snprintf(out, n, "%+.1f dB", std::fabs(v) < 0.05f ? 0.0 : double(v)); break;
        case Kind::Mode:    std::snprintf(out, n, "%s", v < 0.5f ? "CLEAN" : v < 1.5f ? "EDGE" : "DIST"); break;
        case Kind::Voice:   std::snprintf(out, n, "%s", lofi::kVoiceNames[std::max(0, std::min(lofi::kVoiceCount - 1, int(v + 0.5f)))]); break;
        case Kind::Meter:   std::snprintf(out, n, "%.2f", v); break;
    }
}
