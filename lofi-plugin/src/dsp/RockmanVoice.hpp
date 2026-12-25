// How the Rockman chain is voiced, and one voicing per reference song.
#pragma once

namespace lofi {

// Voicing constants [M]: fitted so that notes transcribed from released recordings, played
// through this chain, measure like the recordings do. See "How close" in the README.
struct RockmanVoice {
    float flat = -7.53f, pick = 1.73f, body = -2.0f;         // guitar: string darkness, pickup peak, 210 Hz
    float darkLo = 2150.0f, darkHi = 6608.0f, darkMs = 139.0f; // pluck: bright attack, then the highs fall away
    float pluck = 1.06f;                                     // how easily an attack opens it
    float low = 12.0f, lowMid = 1.28f, mid = -6.0f, high = -9.0f; // final EQ at 130 / 330 / 850 / 2600 Hz
    float push = 0.0f, pushPre = -0.87f;                     // LED clipper and 4-track preamp drive, octaves
    float squash = 0.15f, attMs = 1.52f, relMs = 149.0f;       // compressor slope at half Sustain, attack, release
    float clean = 0.2f;                                       // unclipped signal kept under the LED clipper
    float tail = 0.75f;                                       // how long the reverb keeps ringing before its gate shuts
    float touch = 0.0f, touchMs = 60.0f;                      // playing dynamics given back after the clipper, and how fast they fall
    float width = 1.0f;                                       // stereo spread of chorus and reverb
    float eq[10] = {};                                        // tone match, dB at kEqHz
    float front = 0.0f;                                       // share of chorus and reverb that runs into the 4-track preamp instead of after it
    float dirt = 2.0f;                                        // distortion on that reverb alone
    float stage2 = 1.25f;                                     // gain into the preamp's second op-amp
    float hpHz = 78.0f;
    float trim = 0.0f;                                       // output trim in dB, for measuring
};

} // namespace lofi
