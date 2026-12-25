// The Rockman voices [M]. Generated from the measured fits; see "How close" in the README.
#pragma once

#include "RockmanVoice.hpp"

namespace lofi {

constexpr int kVoiceCount = 9;
constexpr const char* kVoiceNames[kVoiceCount] = {"Standard", "ROCKMAN", "Dream Police", "Lonely Fight", "You Got It", "You Got It Bright", "Little Bit More", "How Many Miles", "Looking Up"};

// Everything that proved to hold for all his songs is shared; a voice only sets stereo width and tone.
inline RockmanVoice voiceFor(int i) {
    struct Row { float spread, width, trim, eq[10]; };
    static const Row t[kVoiceCount] = {
        // direct width, effects width, loudness trim dB, tone match 100 Hz .. 6.3 kHz
        {0.3655f, 0.7386f, -0.8f, {-1.4f, -0.4f, -2.1f, -3.4f, -2.1f, -0.3f, -0.2f, -0.8f, 0.9f, 5.0f}},   // Standard
        {0.07f, 0.05f, -0.5f, {-1.6f, -1.2f, -2.2f, -3.6f, -2.3f, 0.5f, -0.1f, 0.9f, 1.6f, 4.5f}},   // ROCKMAN
        {0.6f, 0.35f, -1.2f, {-1.9f, -0.5f, -2.3f, -3.7f, -2.5f, 0.3f, -1.2f, -0.4f, 0.3f, 5.0f}},   // Dream Police
        {0.11f, 0.08f, 0.9f, {-2.3f, -1.0f, -1.4f, -4.5f, -2.3f, 0.9f, 0.3f, -0.8f, -0.6f, 5.0f}},   // Lonely Fight
        {0.58f, 0.35f, -1.9f, {-0.7f, 0.9f, -1.2f, -3.4f, -1.9f, -0.4f, -0.3f, -2.0f, 0.2f, 4.3f}},   // You Got It
        {0.58f, 0.35f, 5.2f, {-4.5f, -8.4f, -8.1f, -7.2f, -6.0f, 1.8f, 1.7f, 1.5f, 7.0f, 5.0f}},   // You Got It Bright
        {0.6f, 0.35f, -2.1f, {-0.9f, -1.6f, -1.5f, -1.0f, -0.9f, -1.7f, -0.2f, -0.7f, 0.3f, 4.8f}},   // Little Bit More
        {0.6f, 0.35f, -2.1f, {-1.2f, -0.3f, -2.2f, -2.1f, -1.5f, -0.3f, -0.5f, 0.2f, 0.9f, 3.9f}},   // How Many Miles
        {0.43f, 0.3f, -0.1f, {-2.9f, 0.1f, -2.8f, -2.9f, -1.9f, -0.0f, 1.2f, -0.3f, 0.5f, 5.0f}},   // Looking Up
    };
    const Row& r = t[i < 0 ? 0 : i >= kVoiceCount ? kVoiceCount - 1 : i];
    RockmanVoice v;
    v.clean = 0.3751f;
    v.tail = 0.88f;
    v.darkLo = 1228.0f;
    v.darkMs = 167.4f;
    v.attMs = 3.973f;
    v.front = 0.1854f;
    v.snap = 0.3418f;
    v.snapMs = 35.77f;
    v.hold = 0.3039f;
    v.hpHz = 60.0f;
    v.dropNew = 1.0f;       // partial-by-partial pitch drop
    v.round = 1.0f;         // round the high notes off like fingers near the neck
    v.open = 0.0f;          // no ringing at open-string pitches: the records show none
    v.rest = 12.0f;         // hum and hiss gate between notes
    v.revWander = 0.5f;     // keeps the reverb loop from repeating at one fixed time
    v.spread = r.spread; v.width = r.width; v.trim = r.trim;
    for (int k = 0; k < 10; ++k) v.eq[k] = r.eq[k];
    return v;
}

} // namespace lofi
