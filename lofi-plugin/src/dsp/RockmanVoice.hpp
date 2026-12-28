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
    float snap = 0.0f, snapMs = 40.0f;                       // attack given back at the very end: dB per dB of jump in the clean guitar, and its fade
    float width = 1.0f;                                       // stereo spread of chorus and reverb
    float spread = 0.0f, spreadHz = 160.0f, spreadMs = 20.0f; // width of the direct sound: side against mid (0 off, 1 equal), lows kept central below, reach of its voices
    float eq[10] = {};                                        // tone match, dB at kEqHz
    float front = 0.0f;                                       // share of chorus and reverb that runs into the 4-track preamp instead of after it
    float dirt = 2.0f;                                        // distortion on that reverb alone
    float stage2 = 1.25f;                                     // gain into the preamp's second op-amp
    float hpHz = 78.0f;
    float revKey = 0.0f, revWander = 0.0f;                   // both reverbs: dB they are turned down when the player stops the string; drift of its loop delay, +- ms
    float loopHz = 2600.0f, roomHz = 4200.0f, roomMid = 0.0f; // both reverbs: highs lost on every trip round the loop, top of what goes in, dB at 900 Hz of what goes in
    float dropLook = 165.0f, dropLap = 3.0f, dropRest = 0.3f; // DropShift.hpp: ms it looks back at most to tell strings apart, how much of what fits no partial stays while strings ring, and how many windows sound at once
    float dropNew = 0.0f, dropMs = 6.67f, dropPick = 0.0f;                    // 1 = partial-by-partial drop (DropShift.hpp), 0 = the older splicing one; its delay in ms; the player's pickup resonance in Hz, kept in place (0 = off)
    float hold = 0.0f;                                       // how far a sustained note keeps the treble its attack had, 0..1
    float round = 0.0f, roundTop = 0.0f;                      // fingers near the neck: 2nd partial of high notes, and their 4th and 5th; 1 = as measured
    float open = 1.0f, behind = 1.0f, second = 1.0f;          // parts of Overtones: open strings, lengths behind the bridge, regenerated 2nd partial
    float finger = 0.0f, fingerSpare = 18.0f;                 // pick click taken off each onset, and how much an onset may stand out, dB
    float rest = 0.0f;                                       // most that hum and hiss are turned down between notes, dB
    float trim = 0.0f;                                       // output trim in dB, for measuring
};

} // namespace lofi
