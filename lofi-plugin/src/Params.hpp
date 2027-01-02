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
    pTouch, pDouble, pWhammy, pEcho, pEchoTime, pEchoRepeats, pEchoSync,   // saved with presets, see kPlay
    pTunerOn, pTunerHz,                     // tuner switch, and the pitch it hears (output)
    pBurst, pGhost, pGlue, pSwell, pDrift,   // saved with presets, see kPedal
    pGrains, pGrainSize, pGrainRate, pGrainPitch, pGrainScatter, pGrainReverse,   // saved with presets, see kGrain
    pGrainFreeze,                           // played, not saved with presets
    pTube, pTapeHeat, pIron, pLife,         // saved with presets, see kAnalog
    pFour, pFourTrim, pFourLow, pFourHigh, pFourFader, pFourTape, pFourSpeed, pFourDbx, pFourJack,   // saved with presets, see kFour
    pHalo, pGlitter, pWhisper, pTapeStop, pStutter, pDroplets, pClimb, pGlass, pTalk,   // saved with presets, see kCandy; same order as lofi::Candy
    pFourMaster,                            // the four-track's last fader, saved with presets
    kParamCount
};
constexpr uint32_t kGuitarSlots = 8;
constexpr uint32_t kPlay = pTouch, kPlayCount = 7, kPedal = pBurst, kPedalCount = 5, kGrain = pGrains, kGrainCount = 6, kAnalog = pTube, kAnalogCount = 4, kFour = pFour, kFourCount = 9, kCandy = pHalo, kCandyCount = 9;
constexpr bool isOutput(uint32_t i) { return (i >= pMeterIn && i <= pMeterGr) || (i >= pHeard0 && i <= pLearned) || i == pTunerHz; }
constexpr uint32_t kPresetParams = pBypass;    // presets store everything before the bypass switch

enum class Kind { Toggle, Percent, Hertz, Semis, Db, Mode, Meter, Voice, Guitar, Time, GrainMs, GrainRate, Speed };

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
    {"touch", "Touch", Kind::Percent, 0, 100, 50},
    {"double", "Double", Kind::Percent, 0, 100, 50},
    {"whammy", "Whammy", Kind::Semis, -12, 5, 0},
    {"echo", "Echo", Kind::Percent, 0, 100, 0},
    {"echoTime", "Echo Time", Kind::Time, 0, 100, 62.5f},
    {"echoRepeats", "Echo Repeats", Kind::Percent, 0, 100, 35},
    {"echoSync", "Echo Sync", Kind::Toggle, 0, 1, 1},
    {"tunerOn", "Tuner", Kind::Toggle, 0, 1, 0},
    {"tunerHz", "Tuner Pitch", Kind::Meter, 0, 1000, 0},
    {"burst", "Burst", Kind::Percent, 0, 100, 0},
    {"ghost", "Ghost", Kind::Percent, 0, 100, 0},
    {"glue", "Glue", Kind::Percent, 0, 100, 0},
    {"swell", "Swell", Kind::Toggle, 0, 1, 0},
    {"vibrato", "Drift", Kind::Toggle, 0, 1, 0},
    {"grains", "Grains", Kind::Percent, 0, 100, 0},
    {"grainSize", "Grain Size", Kind::GrainMs, 0, 100, 45},
    {"grainRate", "Grain Density", Kind::GrainRate, 0, 100, 55},
    {"grainPitch", "Grain Pitch", Kind::Semis, -12, 12, 0},
    {"grainScatter", "Grain Scatter", Kind::Percent, 0, 100, 35},
    {"grainReverse", "Grain Reverse", Kind::Percent, 0, 100, 0},
    {"grainFreeze", "Grain Freeze", Kind::Toggle, 0, 1, 0},
    {"analogTube", "Analog Tube", Kind::Percent, 0, 100, 0},
    {"analogTape", "Analog Tape", Kind::Percent, 0, 100, 0},
    {"analogIron", "Analog Iron", Kind::Percent, 0, 100, 0},
    {"analogLife", "Analog Life", Kind::Percent, 0, 100, 35},
    {"fourOn", "4-Track", Kind::Toggle, 0, 1, 0},
    {"fourTrim", "4-Track Trim", Kind::Percent, 0, 100, 50},
    {"fourLow", "4-Track Low", Kind::Db, -10, 10, 0},
    {"fourHigh", "4-Track High", Kind::Db, -10, 10, 0},
    {"fourFader", "4-Track Fader", Kind::Percent, 0, 100, 70},
    {"fourTape", "4-Track Tape", Kind::Percent, 0, 100, 35},
    {"fourSpeed", "4-Track Speed", Kind::Speed, 0, 2, 0},
    {"fourDbx", "4-Track Noise Reduction", Kind::Toggle, 0, 1, 1},
    {"fourJack", "4-Track Guitar Jack", Kind::Toggle, 0, 1, 0},
    {"candyHalo", "Halo", Kind::Percent, 0, 100, 0},
    {"candyGlitter", "Glitter", Kind::Percent, 0, 100, 0},
    {"candyWhisper", "Whisper", Kind::Percent, 0, 100, 0},
    {"candyTapeStop", "Tape Stop", Kind::Percent, 0, 100, 0},
    {"candyStutter", "Stutter", Kind::Percent, 0, 100, 0},
    {"candyDroplets", "Droplets", Kind::Percent, 0, 100, 0},
    {"candyClimb", "Climb", Kind::Percent, 0, 100, 0},
    {"candyGlass", "Glass", Kind::Percent, 0, 100, 0},
    {"candyTalk", "Talk", Kind::Percent, 0, 100, 0},
    {"fourMaster", "4-Track Master", Kind::Percent, 0, 100, 70},
};

struct Preset { const char* name; int voice; float v[kPresetParams]; float play[kPlayCount] = {50, 50, 0, 0, 62.5f, 35, 1}; float pedal[kPedalCount] = {}; float grain[kGrainCount] = {0, 45, 55, 0, 35, 0}; float analog[kAnalogCount] = {0, 0, 0, 35}; float four[kFourCount] = {0, 50, 0, 0, 70, 35, 0, 1, 0}; float candy[kCandyCount] = {}; float master = 70; };

// Echo Time: note lengths when synced to the song, milliseconds when not.
struct EchoStep { const char* name; float beats; };
constexpr EchoStep kEchoSteps[] = {{"1/16", 0.25f}, {"1/8 T", 1 / 3.f}, {"1/16 D", 0.375f}, {"1/8", 0.5f}, {"1/4 T", 2 / 3.f}, {"1/8 D", 0.75f}, {"1/4", 1}, {"1/4 D", 1.5f}, {"1/2", 2}};
constexpr int kEchoStepCount = sizeof(kEchoSteps) / sizeof(kEchoSteps[0]);
inline int echoStep(float v) { return std::max(0, std::min(kEchoStepCount - 1, int(v * 0.01f * float(kEchoStepCount - 1) + 0.5f))); }
inline float grainMs(float v) { return 20.f * std::pow(30.f, v * 0.01f); }      // 20 to 600 ms
inline float grainRate(float v) { return std::pow(50.f, v * 0.01f); }             // 1 to 50 a second
inline float echoMs(float v) { return 40.f * std::pow(30.f, v * 0.01f); }

// When the pitch shifter, and with it its delay, is in the path. A host has to re-align everything when a
// plugin's delay changes, so once Rockman has been used with a drop the delay stays, also while Rockman is
// switched off, until Drop is back at 0. Switching Rockman on and off in a song then moves nothing.
struct LagRule {
    bool on = false, bar = false;
    bool update(const float* v) {
        const bool rock = v[pRockOn] > 0.5f, drop = v[pDrop] > 0.005f;
        bar = bar || (rock && std::fabs(v[pWhammy]) > 0.005f);
        on = (on || rock) && (drop || bar);
        return on;
    }
};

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
    {"ROCKMAN Riff",       1, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 5,  28,  54,  55,  57,   8,  60,  33, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Dream Police",       2, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,  27,  63,  55,  23,   8,  60,  29, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Lonely Fight",       3, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,  12,  57,  55,  25,   8,  60,  33, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"You Got It",         4, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   4,  59,  55,  26,   8,  60,  32, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"You Got It Bright",  5, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   4,  59,  55,  26,   8,  60,  32, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Little Bit More",    6, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,  10,  54,  55,  31,   8,  60,  49, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"How Many Miles",     7, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   8,  56,  55,  23,   8,  60,  28, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Are You Looking Up", 8, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 4,   5,  59,  55,  18,   8,  60,  34, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Volume On 10",       0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,  0.2f,   1, 1, 7,  35,  88,  55,  33,   0,  34,  44, 100}},
    {"Tape Vibrato",       0, {0, 6000,  0, 1, 35, 0, 20, 1, 30, 0, 10,   0,     -2.1f,   1, 1, 3,  15,  55,  55,  20,   0,   0,  45, 100}},
    {"Blown Preamp",       0, {1, 5200,  0, 1, 25, 0, 20, 1, 16, 0, 10,   0,     -1.6f,   1, 1, 7,  55,  88,  50,  35,   0,  35,  35, 100}},
    {"Dream Lead",         0, {0, 6000,  0, 1, 15, 1, 12, 1, 14, 0, 10,   0,     -1.2f,   1, 2, 7,  70,  40,  50,  60,  15,  60,  45, 100}, {55, 70, 0, 35, 62.5f, 40, 1}},
    {"Bowed Pad",          0, {0, 6000,  0, 1, 12, 1, 25, 1, 14, 0, 10,   0,     -3.4f,   1, 0, 7,  65,  30,  50,  45,  80,  55,  45, 100}, {50, 80, 0, 25, 75, 45, 1}},
    {"Bedroom 4-Track",    0, {1, 4200,  0, 1, 45, 1, 18, 1, 32, 1, 16,  -0.20f,   -0.7f,   1, 1, 7,  60,  55,  50,  40,  10,  45,  30, 100}},
    {"Full Rig",           0, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   8,  57,  55,  33,   8,  60,  32, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}},
    {"Blown Room",         0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,  -3.2f,   1, 1, 7,  25,  78,  52,  30,   0,  25,  12, 100}, {60, 50, 0, 0, 62.5f, 35, 1}, {85, 0, 65}},
    {"Backwards",          0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  20,  45,  50,  40,   0,  55,  55, 100}, {40, 65, 0, 0, 75, 35, 1}, {15, 85, 45}},
    {"Slow Gear",          0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  30,  50,  52,  40,   0,  60,  60, 100}, {50, 70, 0, 0, 75, 35, 1}, {0, 35, 35, 1}},
    {"Grain Cloud",        0, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   8,  52,  52,  33,   8,  60,  50, 100}, {45, 60, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {60, 55, 62, 0, 70, 30}},
    {"Octave Dust",        0, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   8,  52,  55,  33,   0,  60,  55, 100}, {50, 60, 0, 0, 62.5f, 35, 1}, {0, 20, 0, 0, 1}, {45, 32, 66, 12, 60, 15}},
    {"Reverse Fog",        0, {0, 6000,  0, 0, 15, 0, 20, 1, 15, 0, 10,   0,     0,   1, 1, 7,  12,  48,  48,  36,  10,  60,  62, 100}, {40, 70, 0, 0, 75, 35, 1}, {0, 0, 25, 0, 1}, {70, 88, 45, 0, 55, 100}},
    {"Analog Bloom",       0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   8,  52,  50,  33,   0,  45,  45, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {60, 30, 30, 55}},
    {"Hot Reel",           0, {0, 6000,  0, 0, 15, 0, 20, 1, 12, 0, 10,   0,     0,   1, 1, 7,  12,  45,  52,  33,   0,  50,  40, 100}, {50, 55, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {25, 85, 20, 60}},
    {"Iron Baritone",      0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0, -1.5f,   1, 1, 7,  10,  40,  48,  33,   0,  40,  35, 100}, {55, 40, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {35, 30, 65, 40}},
    {"Full Rig 4-Track",   0, {0, 6000,  0, 0, 15, 0, 20, 1, 10, 0, 10,   0,     0,   1, 1, 7,   8,  57,  55,  33,   8,  60,  32, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 40, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 25, 0, 0, 70, 35, 0, 1, 0}},
    {"Straight In",        0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,  9,   0, 1, 7,   8,  52,  50,  33,   0,  45,  45, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 55, 3, 4, 75, 35, 0, 1, 1}},
    {"Cranked Channel",    0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     -1.5f,   1, 0, 7,  15,  35,  55,  33,   0,  35,  28, 100}, {55, 40, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 52, -2, 4, 85, 20, 1, 0, 0}},
    {"Sugar Rush",         0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,   8,  48,  54,  33,   0,  60,  45, 100}, {50, 55, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {0, 50, 0, 0, 70, 35, 0, 1, 0}, {45, 60, 0, 0, 0, 0, 0, 0, 0}},
    {"Glass Aquarium",     0, {0, 6000,  0, 0, 15, 0, 20, 1, 14, 0, 10,   0,    -1,   1, 0, 7,  15,  30,  52,  33,   0,  60,  40, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {0, 50, 0, 0, 70, 35, 0, 1, 0}, {0, 0, 0, 0, 0, 60, 0, 55, 0}},
    {"Skipping Tape",      0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,     0,   1, 1, 7,  12,  55,  52,  33,   0,  40,  28, 100}, {55, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 25, 0, 0, 70, 45, 1, 1, 0}, {0, 0, 0, 60, 40, 0, 0, 0, 0}},
    {"Night Voices",       0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0,  2.5f,   1, 1, 7,  20,  50,  48,  33,   8,  45,  45, 100}, {45, 60, 0, 0, 62.5f, 35, 1}, {0, 30, 0, 0, 1}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {0, 50, 0, 0, 70, 35, 0, 1, 0}, {0, 0, 60, 0, 0, 0, 35, 0, 55}},
    // Knob positions read off captures of a real machine, see "Against the real thing" in the README.
    {"424 Clean",          0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0, 7,   0, 1, 7,   8,  52,  50,  33,   0,  45,  45, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 24.9f, 4.32f, 1.54f, 80.2f, 0, 0, 1, 1}, {}, 99.4f},
    {"424 Driven",         0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0, 5.5f,   0, 1, 7,   8,  52,  50,  33,   0,  45,  45, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 66, 0.95f, 0.06f, 91.8f, 0, 0, 1, 1}, {}, 92.3f},
    {"424 Cranked",        0, {0, 6000,  0, 0, 15, 0, 20, 0, 12, 0, 10,   0, 4,   0, 1, 7,   8,  52,  50,  33,   0,  45,  45, 100}, {50, 50, 0, 0, 62.5f, 35, 1}, {0, 0, 0, 0, 0}, {0, 45, 55, 0, 35, 0}, {0, 0, 0, 35}, {1, 81.9f, 10, 9.54f, 100, 0, 0, 1, 1}, {}, 63.4f},
};
constexpr uint32_t kPresetCount = sizeof(kPresets) / sizeof(kPresets[0]);

// Calls f(parameter, value) for everything a factory preset sets.
template <class F> void eachOf(const Preset& p, F&& f) {
    for (uint32_t i = 0; i < kPresetParams; ++i) f(i, p.v[i]);
    f(uint32_t(pVoice), float(p.voice));
    for (uint32_t i = 0; i < kPlayCount; ++i) f(kPlay + i, p.play[i]);
    for (uint32_t i = 0; i < kPedalCount; ++i) f(kPedal + i, p.pedal[i]);
    for (uint32_t i = 0; i < kGrainCount; ++i) f(kGrain + i, p.grain[i]);
    for (uint32_t i = 0; i < kAnalogCount; ++i) f(kAnalog + i, p.analog[i]);
    for (uint32_t i = 0; i < kFourCount; ++i) f(kFour + i, p.four[i]);
    for (uint32_t i = 0; i < kCandyCount; ++i) f(kCandy + i, p.candy[i]);
    f(uint32_t(pFourMaster), p.master);
}

inline lofi::EngineParams toEngine(const float* v, double bpm = 120.0) {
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
    r.touch = pc(pTouch); r.twice = pc(pDouble); r.whammy = v[pWhammy]; r.echo = pc(pEcho); r.echoRepeats = pc(pEchoRepeats);
    r.burst = pc(pBurst); r.ghost = pc(pGhost); r.glue = pc(pGlue); r.swell = on(pSwell) ? 1.f : 0.f; r.drift = on(pDrift) ? 1.f : 0.f;
    r.grains.amount = pc(pGrains); r.grains.ms = grainMs(v[pGrainSize]); r.grains.rate = grainRate(v[pGrainRate]); r.grains.semis = v[pGrainPitch];
    r.grains.scatter = pc(pGrainScatter); r.grains.reverse = pc(pGrainReverse); r.grains.freeze = on(pGrainFreeze);
    e.four.on = on(pFour); e.four.trim = pc(pFourTrim); e.four.low = v[pFourLow] * 0.1f; e.four.high = v[pFourHigh] * 0.1f; e.four.fader = pc(pFourFader); e.four.master = pc(pFourMaster); e.four.usual = on(pRockOn) ? 2.4f : 1.f;
    e.four.tape = pc(pFourTape); e.four.speed = int(v[pFourSpeed] + 0.5f); e.four.dbx = on(pFourDbx); e.four.jack = on(pFourJack);
    for (uint32_t i = 0; i < kCandyCount; ++i) e.candy.amount[i] = pc(kCandy + i);
    e.candy.beat = float(60.0 / std::max(20.0, bpm)); e.candy.drop = on(pRockOn) ? v[pDrop] - v[pWhammy] : 0.f;
    e.analog = {pc(pTube), pc(pTapeHeat), pc(pIron), pc(pLife)};
    r.echoSec = on(pEchoSync) ? kEchoSteps[echoStep(v[pEchoTime])].beats * float(60.0 / std::max(20.0, bpm)) : 0.001f * echoMs(v[pEchoTime]);
    LagRule lag;
    r.lag = lag.update(v);                                   // the plugin replaces this with its own rule, which remembers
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
        case Kind::Time:    std::snprintf(out, n, "%s / %.0f ms", kEchoSteps[echoStep(v)].name, double(echoMs(v))); break;
        case Kind::GrainMs: std::snprintf(out, n, "%.0f ms", double(grainMs(v))); break;
        case Kind::GrainRate: std::snprintf(out, n, "%.3g / s", double(grainRate(v))); break;
        case Kind::Speed:   std::snprintf(out, n, "%s", v < 0.5f ? "HIGH" : v < 1.5f ? "NORMAL" : "SLOW"); break;
        case Kind::Meter:   std::snprintf(out, n, "%.2f", v); break;
    }
}
