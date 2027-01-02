// The Random button. Three things make it more than a throw of the dice:
//   1. It cooks rather than draws: a body, a room, some movement and a texture, each from a range that works, with a
//      limit on how much can go on at once. The pitch you hear stays put, so it can be used in the middle of a song.
//   2. It listens: every candidate plays a short phrase nobody hears. Ones that are broken, dull, harsh or boomy are
//      thrown away, and the rest are set to the loudness of the factory presets.
//   3. It explores: of those left, it picks the one least like anything heard before, factory presets included.
// No interface code in here, so tests/dice.cpp can run it by the hundred.
#pragma once

#include "Params.hpp"
#include <array>
#include <random>
#include <string>
#include <vector>

namespace dice {

constexpr int kPrint = 13;
using Print = std::array<float, kPrint>;                 // what a sound is like: seven bands, tail, attack, movement, width, punch, and grit
struct Roll { float v[kParamCount] = {}; std::string name; Print print{}; float loud = 0, hard = 0, peak = 0; bool ok = false; };

// What a roll may change. Not Drop, Tape Pitch or Whammy (they would change the key), nor bypass, the guitar match or the tuner.
constexpr bool touches(uint32_t i) {
    return (i < kPresetParams && i != pDrop && i != pTape) || i == pVoice || (i >= kPlay && i < kPlay + kPlayCount && i != pWhammy)
        || (i >= kPedal && i < kPedal + kPedalCount) || (i >= kGrain && i < kGrain + kGrainCount) || (i >= kAnalog && i < kAnalog + kAnalogCount) || (i >= kFour && i < kFour + kFourCount) || (i >= kCandy && i < kCandy + kCandyCount) || i == pFourMaster;
}

inline float distance(const Print& a, const Print& b) { float d = 0; for (int i = 0; i < kPrint; ++i) d += (a[size_t(i)] - b[size_t(i)]) * (a[size_t(i)] - b[size_t(i)]); return std::sqrt(d / float(kPrint)); }

// ---------------------------------------------------------------- listening
class Taster {
public:
    static constexpr double kRate = 48000;
    Taster() {
        // A spread chord, a note, a pair, then the strings are stopped: 1.6 s of playing and 0.8 s of what is left. Last, half a
        // second of the hardest thing a guitar can send, a low power chord, so that nothing jumps out when somebody digs in.
        phrase.assign(size_t(2.95 * kRate), 0.f);
        const auto pluck = [&](double hz, double at, double amp, double until = 1.6) {
            const size_t s0 = size_t(at * kRate), end = size_t(until * kRate);
            for (int h = 1; h < 26; ++h) {
                const double f = hz * h * std::sqrt(1 + 6e-5 * h * h); if (f > 7000) break;
                const double a = amp * std::pow(h, -1.15) * (h % 5 == 0 ? 0.4 : 1.0), d = 0.9 + 0.28 * h;
                for (size_t i = s0; i < end; ++i) { const double t = double(i - s0) / kRate; phrase[i] += float(a * std::exp(-t * d) * std::min(1.0, t / 0.0015) * std::min(1.0, double(end - i) / (0.02 * kRate)) * std::sin(2 * lofi::kPi * f * t + 0.7 * h)); }
            }
        };
        pluck(220.00, 0.00, 1.0); pluck(329.63, 0.02, 0.9); pluck(493.88, 0.04, 0.7); pluck(293.66, 0.70, 1.1); pluck(196.00, 1.10, 1.0); pluck(329.63, 1.12, 0.8);
        pluck(82.41, 2.40, 1.6, 2.95); pluck(123.47, 2.41, 1.5, 2.95); pluck(164.81, 2.42, 1.3, 2.95);
        // The playing is as loud as people really play: the same level Match My Guitar brings every guitar to. The chord peaks at -6.
        const size_t cut = size_t(2.4 * kRate), step = size_t(0.05 * kRate); std::vector<float> lv;
        for (size_t a = 0; a + step < size_t(1.6 * kRate); a += step) { float q = 0; for (size_t i = a; i < a + step; ++i) q += phrase[i] * phrase[i]; lv.push_back(q / float(step)); }
        std::sort(lv.begin(), lv.end());
        float top = 0; for (size_t i = cut; i < phrase.size(); ++i) top = std::max(top, std::fabs(phrase[i]));
        const float g0 = lofi::dbToGain(-27.7f) / std::sqrt(lv[lv.size() * 9 / 10]), g1 = 0.5f / top;
        for (size_t i = 0; i < phrase.size(); ++i) phrase[i] *= i < cut ? g0 : g1;
        fft.init(kN); re.resize(size_t(kN / 2 + 1)); im = re; w.resize(size_t(kN)); in.resize(size_t(kN));
        for (int i = 0; i < kN; ++i) w[size_t(i)] = 0.5f - 0.5f * float(std::cos(2 * lofi::kPi * i / kN));
    }
    template <class Stop> void taste(Roll& r, Stop stop) {
        float v[kParamCount]; std::copy(r.v, r.v + kParamCount, v);
        for (uint32_t i = 0; i < kGuitarSlots; ++i) v[pGuitar0 + i] = 0.f;         // the phrase is already played on the right guitar
        v[pBypass] = v[pGrainFreeze] = v[pWhammy] = 0.f;
        const lofi::EngineParams e = toEngine(v);
        engine.setParams(e); if (!ready) { engine.prepare(kRate); ready = true; } engine.reset(); engine.setParams(e); engine.snap();
        const size_t n = phrase.size(); l.assign(n, 0.f); rr.assign(n, 0.f);
        for (size_t i = 0; i < n; i += 512) { if (stop()) { r.ok = false; return; } const uint32_t k = uint32_t(std::min<size_t>(512, n - i)); engine.process(&phrase[i], &phrase[i], &l[i], &rr[i], k); }
        r.ok = true;
        measure(r);
    }

private:
    static constexpr int kN = 2048, kHop = 1024;
    std::vector<float> phrase, l, rr, re, im, w, in;
    lofi::FftR fft;
    lofi::LofiEngine engine;
    bool ready = false;

    void measure(Roll& r) {
        static const float edge[8] = {70, 160, 320, 640, 1250, 2500, 5000, 10000};
        const int frames = int((l.size() - size_t(kN)) / kHop) + 1, stop = int(1.6 * kRate / kHop), chord = int(2.4 * kRate / kHop);
        std::vector<std::array<float, 8>> e; e.resize(size_t(frames)); double mid = 1e-12, side = 1e-12; float top = 0, soft = 0;
        for (size_t i = 0; i < l.size(); ++i) { const double m = 0.5 * (l[i] + rr[i]), s = 0.5 * (l[i] - rr[i]); if (!std::isfinite(m + s)) { r.ok = false; return; } mid += m * m; side += s * s; top = std::max(top, std::max(std::fabs(l[i]), std::fabs(rr[i]))); if (i < size_t(2.4 * kRate)) soft = top; }
        for (int f = 0; f < frames; ++f) {
            auto& q = e[size_t(f)]; q.fill(1e-12f);
            for (const std::vector<float>* c : {&l, &rr}) {
                for (int i = 0; i < kN; ++i) in[size_t(i)] = (*c)[size_t(f * kHop + i)] * w[size_t(i)];
                fft.forward(in.data(), re.data(), im.data());
                for (int k = 2; k < kN / 2; ++k) {
                    const float hz = float(k * kRate / kN), p = (re[size_t(k)] * re[size_t(k)] + im[size_t(k)] * im[size_t(k)]) / float(kN) / float(kN) * 5.33f;
                    int b = 0; while (b < 7 && hz >= edge[b + 1]) ++b;
                    if (hz >= edge[0] && b < 7) q[size_t(b)] += p;
                    const float h2 = hz * hz, hp = h2 / (h2 + 60.f * 60.f), up = 1.f + 1.5f * h2 / (h2 + 1700.f * 1700.f);      // roughly how loud the ear finds it
                    q[7] += p * hp * up;
                }
            }
        }
        const auto db = [](double x) { return float(10 * std::log10(x + 1e-12)); };
        float loudest = 0; for (int f = 0; f < stop; ++f) loudest = std::max(loudest, e[size_t(f)][7]);
        double sum = 0, band[7] = {}; int n = 0; float flux = 0; int nf = 0;
        for (int f = 0; f < stop; ++f) { if (e[size_t(f)][7] < loudest * 0.01f) continue; sum += e[size_t(f)][7]; ++n; for (int b = 0; b < 7; ++b) band[b] += e[size_t(f)][size_t(b)];
            if (f) for (int b = 1; b < 6; ++b) { flux += std::fabs(db(e[size_t(f)][size_t(b)]) - db(e[size_t(f - 1)][size_t(b)])); ++nf; } }
        r.loud = db(sum / std::max(1, n)); r.peak = 20.f * std::log10(top + 1e-9f);
        double dug = 1e-12; int nd = 0; for (int f = chord + 1; f < frames; ++f, ++nd) dug += e[size_t(f)][7];
        r.hard = db(dug / std::max(1, nd));
        double tail = 1e-12; int nt = 0; for (int f = stop + 6; f < chord - 1; ++f, ++nt) tail += e[size_t(f)][7];
        float mean = 0; for (double b : band) mean += db(b / std::max(1, n)) / 7.f;
        for (int b = 0; b < 7; ++b) r.print[size_t(b)] = (db(band[b] / std::max(1, n)) - mean) / 7.f;
        const float after = db(tail / std::max(1, nt)) - r.loud, hit = db(e[1][7]) - db(e[8][7]), width = db(side) - db(mid), punch = 20.f * std::log10(soft + 1e-9f) - r.loud;
        r.print[7] = lofi::clampf(after, -45.f, 0.f) / 10.f; r.print[8] = lofi::clampf(hit, -20.f, 15.f) / 6.f; r.print[9] = flux / std::max(1, nf) / 1.2f;
        r.print[10] = lofi::clampf(width, -40.f, 0.f) / 9.f; r.print[11] = punch / 4.f; r.print[12] = (db(band[5] / std::max(1, n)) - db(band[2] / std::max(1, n))) / 9.f;
        // Broken or unpleasant, whatever the recipe says.
        const float low = db(band[0] / std::max(1, n)) - db((band[1] + band[2] + band[3]) / std::max(1, n)), harsh = db((band[5] + band[6]) / std::max(1, n)) - db((band[1] + band[2] + band[3]) / std::max(1, n)), dull = db((band[3] + band[4]) / std::max(1, n)) - db((band[1] + band[2]) / std::max(1, n));
        r.ok = r.loud > -48.f && r.hard > r.loud + 3.f && low < 3.f && harsh < -7.f && dull > -24.f && after < -4.f && (hit > -18.f || r.v[pSwell] > 0.5f);
    }
};

// ---------------------------------------------------------------- cooking
class Cook {
public:
    explicit Cook(uint32_t seed) : g(seed) {}

    // `from` is the sound now: its key is kept.
    Roll fresh(const float* from) {
        Roll r; std::copy(from, from + kParamCount, r.v); float* v = r.v;
        for (uint32_t i = 0; i < kParamCount; ++i) if (touches(i)) v[i] = kParams[i].def;
        if (from[pRockOn] < 0.5f) v[pDrop] = 0.f;                                  // Rockman was off, so the guitar was heard undropped
        v[pRockOn] = 1; v[pMix] = 100; v[pWhammy] = 0; v[pBypass] = 0; v[pGrainFreeze] = 0; v[pOutput] = 0;
        v[pLowpassOn] = v[pWarmthOn] = v[pRoomOn] = v[pWowOn] = v[pVinylOn] = v[pPhoneOn] = 0;
        v[pVoice] = float(pick({4, 1, 1, 1, 1, 1, 1, 1, 1}));
        const char *adj = "", *noun = "";

        // Body
        const int body = pick({4, 5, 3, 2});
        if (body == 0) { v[pMode] = 0; v[pDrive] = in(8, 40); v[pSustain] = in(15, 60); v[pTone] = in(45, 75); adj = word({"Glass", "Paper", "Pale", "Bare", "Porcelain", "Morning"}); }
        if (body == 1) { v[pMode] = 1; v[pDrive] = in(42, 66); v[pSustain] = in(5, 35); v[pTone] = in(40, 68); adj = word({"Amber", "Rusted", "Copper", "Worn", "Velvet", "Sepia"}); }
        if (body == 2) { v[pMode] = 1; v[pDrive] = in(70, 92); v[pSustain] = in(15, 50); v[pTone] = in(38, 58); adj = word({"Blown", "Scorched", "Torn", "Molten", "Overfed", "Burnt"}); }
        if (body == 3) { v[pMode] = 2; v[pDrive] = in(22, 48); v[pSustain] = in(45, 75); v[pTone] = in(40, 60); adj = word({"Neon", "Siren", "Electric", "Feral", "Ultraviolet"}); }
        v[pOvertones] = in(10, 75); v[pTouch] = in(30, 72); v[pDouble] = in(25, 95);

        // Room. Wet things share a budget, or everything turns to soup.
        float budget = in(0.7f, 1.7f);
        const auto take = [&](float lo, float hi) { const float x = std::min(in(lo, hi), std::max(0.f, budget) * 100.f); budget -= x * 0.01f; return x; };
        const int room = pick({3, 4, 3, 2});
        if (room == 0) { v[pSpace] = in(3, 18); noun = word({"Closet", "Bedroom", "Booth", "Drawer"}); }
        if (room == 1) { v[pSpace] = take(22, 48); noun = word({"Hallway", "Kitchen", "Garage", "Stairwell"}); }
        if (room == 2) { v[pSpace] = take(52, 82); noun = word({"Chapel", "Cavern", "Tunnel", "Hangar"}); }
        if (room == 3) { v[pBurst] = take(40, 85); v[pSpace] = in(4, 20); noun = word({"Explosion", "Landslide", "Engine", "Furnace"}); }

        // Movement: one or two
        for (int k = 0, m = -1, n = 1 + int(chance(0.6f)); k < n; ++k) {
            int q; do q = pick({4, 3, 3, 3, 1}); while (q == m); m = q;
            if (q == 0) { v[pDrift] = 1; v[pChorus] = std::max(v[pChorus], in(25, 75)); if (chance(.3f)) adj = word({"Drifting", "Floating", "Loose"}); }
            if (q == 1) { v[pChorus] = in(55, 100); if (chance(.3f)) adj = word({"Liquid", "Silver", "Shallow"}); }
            if (q == 2) { v[pWowOn] = 1; v[pWow] = in(12, 62); if (chance(.5f)) adj = word({"Seasick", "Melting", "Warped", "Sunburnt"}); }
            if (q == 3) { v[pEcho] = take(16, 52); v[pEchoSync] = 1; static const int steps[] = {3, 4, 5, 6, 7}; v[pEchoTime] = float(steps[pick({2, 2, 4, 3, 1})]) * 100.f / float(kEchoStepCount - 1); v[pEchoRepeats] = in(18, 62); if (chance(.3f)) noun = word({"Canyon", "Well", "Corridor"}); }
            if (q == 4 && room != 3) { v[pSwell] = 1; v[pSustain] = in(40, 70); if (v[pGhost] < 1) v[pGhost] = take(15, 45); adj = word({"Slow", "Bowed", "Tidal", "Sleeping"}); }
        }

        // Texture: none to two
        for (int k = 0, m = -1, n = pick({2, 5, 3}); k < n; ++k) {
            int q; do q = pick({4, 3, 3, 2, 2}); while (q == m); m = q;
            if (q == 0) { v[pGrains] = take(28, 78); v[pGrainSize] = in(8, 96); v[pGrainRate] = in(28, 92); v[pGrainScatter] = in(10, 95); v[pGrainReverse] = chance(.45f) ? in(20, 100) : 0.f;
                static const float notes[] = {0, 12, -12, 7}; v[pGrainPitch] = notes[pick({6, 3, 2, 1})];                // octaves and fifths fit any song
                if (v[pGrainPitch] > 0) v[pGrains] = std::min(v[pGrains], 50.f);
                noun = v[pGrainSize] < 35 ? word({"Dust", "Sparks", "Rain", "Static", "Pollen"}) : v[pGrainReverse] > 50 ? word({"Undertow", "Memory", "Mirror"}) : word({"Cloud", "Swarm", "Mosaic", "Snowfall"}); }
            if (q == 1) { v[pGhost] = std::max(v[pGhost], take(25, 80)); noun = word({"Ghost", "Seance", "Attic", "Echoes"}); }
            if (q == 2) { v[pBowed] = take(8, 62); if (v[pBowed] > 30) noun = word({"Strings", "Choir", "Harbor", "Cathedral"}); }
            if (q == 3) { v[pGlue] = in(30, 80); }
            if (q == 4) { v[pOvertones] = in(60, 95); if (chance(.5f)) noun = word({"Wire", "Chimes", "Filament"}); }
        }

        // Analog overtones on about half: one machine leads, sometimes with another behind it. A hot amp gets less.
        if (chance(.5f)) {
            const int lead = pick({4, 3, 3}); const uint32_t m[3] = {pTube, pTapeHeat, pIron}; const float hot = body == 2 ? 0.6f : 1.f;
            v[m[lead]] = hot * in(30, 90); if (chance(.5f)) v[m[(lead + 1 + int(uni() * 1.99f)) % 3]] = hot * in(12, 45);
            v[pLife] = in(15, 90);
            if (chance(.25f)) adj = lead == 0 ? word({"Glowing", "Valve", "Honeyed"}) : lead == 1 ? word({"Magnetic", "Oxide", "Saturated"}) : word({"Iron", "Heavy", "Forged"});
        }

        // Ear candy on nearly half: one piece, sometimes two.
        if (chance(.45f)) {
            for (int k = 0, m = -1, n = 1 + int(chance(.3f)); k < n; ++k) {
                int q; do q = pick({4, 4, 3, 2, 2, 3, 3, 3, 2}); while (q == m); m = q;
                v[kCandy + uint32_t(q)] = q == lofi::Candy::kStutter ? in(15, 45) : in(25, 70);
                if (chance(.6f)) noun = q == 0 ? word({"Halo", "Aurora", "Steeple"}) : q == 1 ? word({"Fireflies", "Tinsel", "Music Box"}) : q == 2 ? word({"Whisper", "Breath", "Secret"}) : q == 3 ? word({"Brownout", "Power Cut", "Slump"})
                    : q == 4 ? word({"Hiccup", "Skip", "Loose Wire"}) : q == 5 ? word({"Aquarium", "Drizzle", "Gutter"}) : q == 6 ? word({"Staircase", "Ladder", "Escalator"}) : q == 7 ? word({"Window", "Icicle", "Greenhouse"}) : word({"Vowels", "Robot", "Gossip"});
            }
        }

        // Now and then the whole thing goes through the four-track.
        if (chance(.3f)) {
            v[pFour] = 1; v[pFourTrim] = body == 2 ? in(10, 30) : in(15, 60); v[pFourLow] = std::round(in(-3, 5)); v[pFourHigh] = std::round(in(-2, 7)); v[pFourFader] = in(55, 85); v[pFourMaster] = in(55, 90);
            v[pFourTape] = in(15, 80); v[pFourSpeed] = float(pick({4, 3, 1})); v[pFourDbx] = chance(.7f) ? 1.f : 0.f; v[pFourJack] = 0;
            if (chance(.35f)) noun = word({"Portable", "Demo", "Bounce", "Track Four"});
        }

        // Lofi colour on about half
        if (chance(.5f)) {
            if (chance(.55f)) { v[pLowpassOn] = 1; v[pLowpass] = 1900.f * std::pow(4.2f, uni()); v[pTone] = std::max(v[pTone], 50.f); }
            if (chance(.6f)) { v[pWarmthOn] = 1; v[pWarmth] = in(12, 60); }
            if (chance(.3f)) { v[pVinylOn] = 1; v[pVinyl] = in(6, 26); noun = chance(.4f) ? word({"Cassette", "Attic Tape", "B-Side", "Photograph"}) : noun; }
            if (chance(.25f)) { v[pRoomOn] = 1; v[pRoom] = in(8, 30); }
            if (v[pDrop] < 3.f && chance(.06f)) { v[pPhoneOn] = 1; v[pLowpassOn] = 0; noun = word({"Voicemail", "Payphone", "Radio"}); }      // a telephone has no room for a dropped guitar
        }
        if (body == 2) { v[pSpace] = std::min(v[pSpace], 55.f); v[pEchoRepeats] = std::min(v[pEchoRepeats], 45.f); }       // a hot amp already fills the room
        for (uint32_t i = 0; i < kParamCount; ++i) if (kParams[i].kind == Kind::Percent && touches(i)) v[i] = std::round(v[i]);
        r.name = std::string(adj) + " " + noun;
        return r;
    }

    // A neighbour of the sound now: most settings move a little, switches stay, and nothing new gets added.
    Roll near(const float* from, float far) {
        Roll r; std::copy(from, from + kParamCount, r.v);
        std::normal_distribution<float> n(0.f, 1.f);
        for (uint32_t i = 0; i < kParamCount; ++i) {
            if (!touches(i) || i == pOutput || i == pMix || i == pVoice || i == pEchoTime || kParams[i].kind == Kind::Toggle || kParams[i].kind == Kind::Mode || kParams[i].kind == Kind::Speed) continue;
            const float lo = kParams[i].min, hi = kParams[i].max;
            if (i == pGrainPitch) continue;
            const bool amount = i == pGhost || i == pBurst || i == pGlue || i == pGrains || i == pBowed || i == pEcho || i == pTube || i == pTapeHeat || i == pIron || (i >= kCandy && i < kCandy + kCandyCount);
            if (((i >= kFour && i < kFour + kFourCount) || i == pFourMaster) && from[pFour] < 0.5f) continue;
            if ((amount && from[i] < 1.f) || uni() < 0.3f) continue;
            if (kParams[i].kind == Kind::Hertz) r.v[i] = lofi::clampf(from[i] * std::exp(0.35f * far * n(g)), lo, hi);
            else r.v[i] = std::round(lofi::clampf(from[i] + (hi - lo) * 0.14f * far * n(g), amount ? 5.f : lo, hi));
        }
        if (chance(.2f)) r.v[pVoice] = float(pick({1, 1, 1, 1, 1, 1, 1, 1, 1}));
        return r;
    }

    float uni() { return std::uniform_real_distribution<float>(0.f, 1.f)(g); }

private:
    std::mt19937 g;
    float in(float lo, float hi) { return lo + (hi - lo) * uni(); }
    bool chance(float p) { return uni() < p; }
    int pick(std::initializer_list<int> weight) { int s = 0; for (int x : weight) s += x; int q = int(uni() * float(s)), i = 0; for (int x : weight) { if (q < x) return i; q -= x; ++i; } return i - 1; }
    std::vector<const char*> said;                       // words of the last few names
    const char* word(std::initializer_list<const char*> w) {
        const char* c = "";
        for (int n = 0; n < 8; ++n) { c = *(w.begin() + std::min(w.size() - 1, size_t(uni() * float(w.size())))); if (std::find(said.begin(), said.end(), c) == said.end()) break; }
        said.push_back(c); if (said.size() > 60) said.erase(said.begin());
        return c;
    }
};

// ---------------------------------------------------------------- choosing
constexpr float kLoud = -19.7f;                          // where the Rockman presets sit, measured by Taster
constexpr float kDig = 9.9f;                             // how much louder a hard low chord may come out
constexpr float kFresh = 0.5f;                           // this far from everything known is new enough; farther only means extreme

// What the factory presets are like, so that a roll isn't one of them. Printed by `tests/dice.cpp 0 0 presets`.
constexpr int kFactoryCount = 41;
static_assert(kFactoryCount == int(kPresetCount), "print the factory presets again");
inline const std::array<Print, size_t(kFactoryCount)>& factory() {
    static const std::array<Print, size_t(kFactoryCount)> t{{
    {{-2.38f, 2.28f, 2.06f, 1.19f, 0.58f, -0.57f, -3.17f, -2.81f, -0.02f, 0.76f, -2.10f, 2.16f, -2.04f}},
    {{-2.62f, 2.15f, 1.90f, 1.02f, 0.38f, -0.44f, -2.38f, -3.37f, 0.12f, 0.77f, -2.63f, 2.20f, -1.82f}},
    {{-1.82f, 2.11f, 1.75f, 1.13f, 0.61f, -1.29f, -2.49f, -2.11f, 0.03f, 0.66f, -1.50f, 2.26f, -2.36f}},
    {{-2.38f, 0.82f, 1.96f, 1.60f, 1.00f, -0.47f, -2.53f, -2.35f, 0.05f, 0.72f, -2.75f, 2.28f, -1.89f}},
    {{-2.01f, 1.93f, 1.66f, 0.81f, 0.14f, -0.63f, -1.89f, -2.16f, 0.18f, 0.78f, -3.82f, 2.28f, -1.78f}},
    {{-2.75f, 2.09f, 1.84f, 0.99f, 0.28f, -0.61f, -1.84f, -4.50f, 0.21f, 0.67f, -4.44f, 2.21f, -1.90f}},
    {{1.94f, 2.11f, 1.76f, 1.06f, -0.14f, -1.70f, -5.04f, -1.76f, 0.50f, 0.94f, -1.47f, 2.22f, -2.69f}},
    {{0.43f, 2.35f, 1.38f, 1.11f, -0.17f, -1.14f, -3.96f, -1.03f, 0.31f, 1.21f, -3.25f, 2.10f, -1.96f}},
    {{1.57f, 2.05f, 1.82f, 0.97f, -0.51f, -1.69f, -4.21f, -1.26f, -0.04f, 1.14f, -1.00f, 2.67f, -2.72f}},
    {{1.68f, 2.20f, 1.80f, 1.26f, -0.24f, -1.71f, -4.99f, -1.05f, 0.24f, 1.27f, -2.64f, 2.76f, -2.73f}},
    {{1.86f, 2.33f, 2.00f, 1.05f, -0.49f, -1.85f, -4.91f, -1.26f, 0.07f, 1.14f, -1.05f, 2.73f, -3.00f}},
    {{0.61f, 0.96f, 1.14f, 1.22f, 0.44f, -0.45f, -3.90f, -1.17f, 0.07f, 1.11f, -1.32f, 3.28f, -1.24f}},
    {{1.48f, 2.25f, 2.37f, 1.20f, -0.39f, -1.63f, -5.27f, -1.15f, -0.08f, 1.09f, -0.99f, 2.80f, -3.11f}},
    {{1.70f, 2.19f, 2.07f, 1.17f, -0.36f, -1.59f, -5.18f, -1.22f, -0.03f, 1.14f, -1.04f, 2.92f, -2.84f}},
    {{0.53f, 2.37f, 1.65f, 1.20f, -0.28f, -1.56f, -3.91f, -0.72f, 0.11f, 1.08f, -1.41f, 2.17f, -2.50f}},
    {{1.51f, 1.55f, 1.14f, 0.36f, -0.60f, -1.55f, -2.40f, -1.40f, 0.62f, 0.87f, -1.18f, 2.20f, -2.09f}},
    {{0.26f, 2.64f, 1.38f, 1.15f, -0.25f, -1.60f, -3.60f, -0.61f, 0.31f, 0.70f, -1.37f, 1.98f, -2.32f}},
    {{1.83f, 1.73f, 1.16f, 0.34f, -0.67f, -1.51f, -2.87f, -1.66f, 0.60f, 0.88f, -1.30f, 2.16f, -2.08f}},
    {{1.16f, 1.46f, 1.46f, 1.03f, -0.07f, -1.56f, -3.48f, -0.96f, 0.15f, 0.90f, -0.63f, 1.98f, -2.35f}},
    {{1.36f, 1.96f, 1.54f, 0.48f, 0.02f, -0.94f, -4.42f, -1.30f, 0.49f, 1.12f, -0.58f, 2.42f, -1.93f}},
    {{1.90f, 2.24f, 1.69f, 0.89f, -0.20f, -1.62f, -4.91f, -1.76f, 0.37f, 0.93f, -1.26f, 2.56f, -2.57f}},
    {{1.66f, 2.17f, 1.93f, 1.12f, -0.38f, -1.61f, -4.90f, -1.09f, 0.10f, 1.03f, -1.18f, 2.75f, -2.76f}},
    {{1.23f, 1.49f, 1.45f, 1.04f, 0.21f, -1.65f, -3.77f, -2.53f, -0.33f, 0.94f, -0.79f, 2.15f, -2.41f}},
    {{2.15f, 2.30f, 2.10f, 1.39f, 0.09f, -1.64f, -6.39f, -0.45f, 0.37f, 0.91f, -1.00f, 2.38f, -2.91f}},
    {{2.40f, 2.62f, 2.48f, 1.45f, 0.06f, -2.23f, -6.79f, -0.71f, -3.33f, 1.00f, -0.87f, 2.37f, -3.66f}},
    {{1.63f, 2.37f, 2.13f, 1.29f, -0.27f, -1.60f, -5.54f, -0.81f, 0.42f, 1.16f, -1.08f, 2.37f, -2.91f}},
    {{1.13f, 1.83f, 1.80f, 0.99f, -0.33f, -1.73f, -3.70f, -0.91f, 0.08f, 1.74f, -0.97f, 2.43f, -2.75f}},
    {{1.57f, 2.44f, 2.33f, 1.38f, -0.32f, -1.61f, -5.77f, -0.40f, 0.09f, 0.99f, -0.78f, 2.20f, -3.06f}},
    {{1.59f, 2.19f, 2.08f, 1.22f, -0.38f, -1.68f, -5.01f, -1.46f, 0.13f, 1.06f, -1.28f, 2.37f, -2.92f}},
    {{1.45f, 1.99f, 1.85f, 1.10f, -0.38f, -1.40f, -4.61f, -1.46f, -0.01f, 0.98f, -1.24f, 2.09f, -2.52f}},
    {{2.08f, 2.15f, 1.67f, 1.02f, -0.15f, -1.56f, -5.22f, -1.97f, 0.46f, 1.03f, -1.73f, 2.49f, -2.51f}},
    {{1.71f, 2.21f, 1.98f, 1.12f, -0.42f, -1.70f, -4.89f, -1.04f, -0.07f, 1.04f, -1.21f, 2.59f, -2.86f}},
    {{-1.91f, 2.54f, 2.16f, 1.27f, 0.49f, -1.37f, -3.18f, -4.50f, 0.04f, 0.81f, -4.44f, 2.01f, -2.75f}},
    {{1.99f, 2.42f, 1.87f, 0.65f, -0.80f, -1.99f, -4.14f, -1.90f, 0.20f, 1.05f, -1.42f, 1.82f, -3.00f}},
    {{0.94f, 1.53f, 1.45f, 0.61f, 0.03f, -1.50f, -3.06f, -1.27f, 0.00f, 1.04f, -1.05f, 2.65f, -2.29f}},
    {{2.85f, 2.79f, 2.03f, 1.09f, 0.46f, -1.88f, -7.35f, -1.15f, 0.64f, 1.18f, -1.27f, 2.31f, -3.04f}},
    {{1.26f, 1.77f, 1.35f, 0.81f, -0.32f, -1.59f, -3.29f, -1.09f, -0.30f, 1.66f, -1.32f, 2.45f, -2.28f}},
    {{0.57f, 1.33f, 1.45f, 0.36f, -0.87f, -1.32f, -1.53f, -1.16f, 0.27f, 0.77f, -1.00f, 2.49f, -2.15f}},
    {{-1.99f, 2.65f, 2.22f, 1.28f, 0.50f, -1.41f, -3.25f, -4.50f, 0.20f, 0.70f, -4.44f, 2.17f, -2.82f}},
    {{-1.53f, 2.42f, 2.12f, 1.22f, 0.40f, -1.36f, -3.27f, -4.50f, 0.12f, 0.81f, -4.44f, 0.90f, -2.70f}},
    {{-0.01f, 1.99f, 1.38f, 0.71f, -0.06f, -1.31f, -2.70f, -4.50f, 0.00f, 0.69f, -4.44f, 0.08f, -2.09f}}}};
    return t;
}

// Sets the output so that a roll is as loud as `loud` (the factory presets, or the sound it varies), without letting peaks through the top.
inline bool level(Roll& r, float loud = kLoud, float dig = kDig) {
    if (!r.ok) return false;
    const float want = r.v[pOutput] + loud - std::max(r.loud, r.hard - dig), room = r.v[pOutput] - 2.f - r.peak;
    const float out = std::round(std::min(want, room) * 10.f) / 10.f;
    if (out < kParams[pOutput].min || out > kParams[pOutput].max || want - out > 2.f) return false;
    r.loud += out - r.v[pOutput]; r.hard += out - r.v[pOutput]; r.peak += out - r.v[pOutput]; r.v[pOutput] = out;
    return true;
}
inline float nearest(const Print& p, const std::vector<Print>& known) { float d = 1e9f; for (const Print& k : known) d = std::min(d, distance(p, k)); for (const Print& k : factory()) d = std::min(d, distance(p, k)); return d; }

// A new sound: one of `tries` good ones that is far enough from everything known, or else the farthest. stop() is asked between tastings.
template <class Stop> Roll explore(Cook& cook, Taster& taster, const float* from, const std::vector<Print>& known, int tries, Stop stop) {
    Roll best; float far = -1.f;
    for (int good = 0, n = 0; good < tries && n < 3 * tries && !stop(); ++n) {
        Roll r = cook.fresh(from); taster.taste(r, stop);
        if (!level(r)) continue;
        ++good;
        const float d = std::min(kFresh, nearest(r.print, known)) + 0.02f * cook.uni();
        if (d > far) { far = d; best = r; }
    }
    return best;
}
// A variation: clearly different from the sound now, but still its relative.
template <class Stop> Roll vary(Cook& cook, Taster& taster, const float* from, int tries, Stop stop) {
    Roll now; std::copy(from, from + kParamCount, now.v); taster.taste(now, stop);
    Roll best; float off = 1e9f;
    for (int n = 0, good = 0; good < tries && n < 5 * tries && !stop(); ++n) {
        Roll r = cook.near(from, 1.f + 0.4f * float(n % 3)); taster.taste(r, stop);
        if (!level(r, now.loud, std::max(kDig, now.hard - now.loud))) continue;
        const float quiet = std::fabs(r.loud - now.loud);
        if (quiet > 2.f) continue;                            // a low chord made it turn down too far: not the same loudness any more
        ++good;
        const float d = std::fabs(distance(r.print, now.print) - 0.45f) + 0.1f * quiet;
        if (d < off) { off = d; best = r; }
    }
    return best;
}

} // namespace dice
