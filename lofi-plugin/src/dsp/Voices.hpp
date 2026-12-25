// One voicing per reference song [M]. Generated from the measured fits; see "How close" in the README.
#pragma once

#include "RockmanVoice.hpp"

namespace lofi {

constexpr int kVoiceCount = 9;
constexpr const char* kVoiceNames[kVoiceCount] = {"Standard", "ROCKMAN", "Dream Police", "Lonely Fight", "You Got It", "You Got It Bright", "Little Bit More", "How Many Miles", "Looking Up"};

inline RockmanVoice voiceFor(int i) {
    struct Row { float touch, touchMs, width, clean, tail, darkLo, darkMs, attMs, front, trim, eq[10]; };
    static const Row t[kVoiceCount] = {
        // touch, fall ms, width, clean, reverb tail, dark Hz, dark ms, attack ms, effects in front, trim dB, tone match 100 Hz .. 6.3 kHz
        {0.15f, 35.0f, 1.0f, 0.3f, 0.75f, 1700.0f, 160.0f, 3.0f, 0.2f, 0.0f, {-0.6f, 1.3f, 1.0f, -1.9f, -2.7f, -0.8f, -1.0f, -1.9f, -0.9f, 4.4f}},   // Standard
        {0.3f, 30.0f, 0.2f, 0.4f, 0.79f, 1699.0f, 235.0f, 2.752f, 0.0f, 1.6f, {-0.8f, -0.1f, 0.8f, -0.8f, -3.9f, 0.1f, -0.4f, -0.8f, 1.4f, 3.4f}},   // ROCKMAN
        {0.0f, 23.04f, 0.901f, 0.8f, 0.6839f, 918.8f, 40.0f, 7.141f, 0.1409f, 3.6f, {-0.1f, -0.1f, 0.0f, -4.7f, -5.0f, 0.9f, -1.9f, -1.0f, -0.4f, 5.0f}},   // Dream Police
        {0.15f, 82.06f, 0.2f, 0.3725f, 0.88f, 900.0f, 319.1f, 7.739f, 0.246f, 2.9f, {-0.9f, 1.0f, 3.1f, -6.8f, -2.6f, 2.3f, -1.1f, -0.2f, -2.2f, 4.8f}},   // Lonely Fight
        {0.0175f, 32.97f, 1.273f, 0.0f, 0.6927f, 1089.0f, 83.55f, 5.213f, 0.244f, -1.7f, {-1.9f, 4.0f, 2.6f, -3.0f, -3.0f, -0.8f, 0.9f, -2.9f, -2.2f, 4.2f}},   // You Got It
        {0.0175f, 32.97f, 1.273f, 0.0f, 0.6927f, 1089.0f, 83.55f, 5.213f, 0.244f, 2.3f, {-2.7f, -8.3f, -2.3f, -3.2f, -5.5f, 1.2f, 4.0f, 4.5f, 3.8f, 5.0f}},   // You Got It Bright
        {0.0f, 15.34f, 0.8997f, 0.2454f, 0.7674f, 1797.0f, 116.7f, 1.0f, 0.2611f, -2.8f, {1.3f, -0.1f, 1.2f, 1.5f, -0.8f, -5.4f, -2.1f, -4.3f, -0.7f, 5.0f}},   // Little Bit More
        {0.1378f, 21.97f, 1.303f, 0.2205f, 0.88f, 2177.0f, 228.0f, 1.883f, 0.5668f, -0.3f, {1.2f, 1.7f, -0.8f, -0.8f, -2.4f, -1.4f, -3.2f, -1.5f, 0.5f, 3.6f}},   // How Many Miles
        {0.0f, 80.04f, 0.7433f, 0.2655f, 0.5325f, 3377.0f, 255.7f, 5.248f, 0.0f, -1.3f, {-3.1f, 2.4f, 0.1f, 0.9f, -1.5f, -1.5f, 0.5f, -2.6f, -2.5f, 5.0f}},   // Looking Up
    };
    const Row& r = t[i < 0 ? 0 : i >= kVoiceCount ? kVoiceCount - 1 : i];
    RockmanVoice v;
    v.touch = r.touch; v.touchMs = r.touchMs; v.width = r.width; v.clean = r.clean; v.tail = r.tail;
    v.darkLo = r.darkLo; v.darkMs = r.darkMs; v.attMs = r.attMs; v.front = r.front; v.trim = r.trim;
    v.hpHz = 60.0f;
    for (int k = 0; k < 10; ++k) v.eq[k] = r.eq[k];
    return v;
}

} // namespace lofi
