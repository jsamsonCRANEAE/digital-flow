// dice N SEED [dumb|smart] [guitar.raw out_prefix]   rolls N sounds and prints what they are like; "dumb" draws every setting
// blindly, for comparison. With a guitar (mono 48 kHz floats) it also plays every roll on it. dice 0 0 presets: the factory table.
//   g++ -std=c++17 -O3 -fno-math-errno -o dice tests/dice.cpp
#include "../src/Dice.hpp"
#include <chrono>
#include <xmmintrin.h>
int main(int argc, char** argv) {
    _mm_setcsr(_mm_getcsr() | 0x8040);
    const int N = argc > 1 ? std::atoi(argv[1]) : 20; const uint32_t seed = argc > 2 ? uint32_t(std::atoi(argv[2])) : 1; const bool dumb = argc > 3 && std::string(argv[3]) == "dumb";
    dice::Taster taster; dice::Cook cook(seed); std::vector<dice::Print> known; std::mt19937 g(seed);
    float from[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) from[i] = kParams[i].def; for (uint32_t i = 0; i < kPresetParams; ++i) from[i] = kPresets[6].v[i];
    if (argc > 3 && std::string(argv[3]) == "presets") {
        for (uint32_t n = 0; n < kPresetCount; ++n) { dice::Roll r; std::copy(from, from + kParamCount, r.v); for (uint32_t i = 0; i < kPresetParams; ++i) r.v[i] = kPresets[n].v[i]; r.v[pVoice] = float(kPresets[n].voice); for (uint32_t i = 0; i < kPlayCount; ++i) r.v[kPlay + i] = kPresets[n].play[i]; for (uint32_t i = 0; i < kPedalCount; ++i) r.v[kPedal + i] = kPresets[n].pedal[i]; for (uint32_t i = 0; i < kGrainCount; ++i) r.v[kGrain + i] = kPresets[n].grain[i]; for (uint32_t i = 0; i < kAnalogCount; ++i) r.v[kAnalog + i] = kPresets[n].analog[i]; for (uint32_t i = 0; i < kFourCount; ++i) r.v[kFour + i] = kPresets[n].four[i];
            taster.taste(r, [] { return false; }); std::printf("%-20s loud %6.1f hard %6.1f peak %6.1f ok %d |", kPresets[n].name, double(r.loud), double(r.hard), double(r.peak), r.ok); for (float x : r.print) std::printf(" %.2f", double(x)); std::printf("\n"); }
        return 0;
    }
    for (int n = 0; n < N; ++n) {
        const auto t0 = std::chrono::steady_clock::now(); dice::Roll r;
        if (dumb) { std::copy(from, from + kParamCount, r.v); for (uint32_t i = 0; i < kParamCount; ++i) if (dice::touches(i) && i != pOutput && i != pRockOn) r.v[i] = kParams[i].min + (kParams[i].max - kParams[i].min) * std::uniform_real_distribution<float>(0, 1)(g); taster.taste(r, [] { return false; }); r.name = "dumb"; }
        else { r = dice::explore(cook, taster, from, known, 8, [] { return false; }); }
        float d = 1e9f; for (const dice::Print& k : known) d = std::min(d, dice::distance(k, r.print));
        known.push_back(r.print);
        if (argc > 5) {
            static std::vector<float> x; if (x.empty()) { std::FILE* f = std::fopen(argv[4], "rb"); std::fseek(f, 0, SEEK_END); x.resize(size_t(std::ftell(f)) / 4); std::rewind(f); if (std::fread(x.data(), 4, x.size(), f) != x.size()) return 1; std::fclose(f); }
            lofi::LofiEngine e; const auto p = toEngine(r.v); e.setParams(p); e.prepare(48000); e.setParams(p); e.snap(); std::vector<float> a(x.size()), b(x.size()), o; e.process(x.data(), x.data(), a.data(), b.data(), uint32_t(x.size()));
            for (size_t i = 0; i < a.size(); ++i) { o.push_back(a[i]); o.push_back(b[i]); }
            std::FILE* f = std::fopen((std::string(argv[5]) + std::to_string(n) + ".raw").c_str(), "wb"); std::fwrite(o.data(), 4, o.size(), f); std::fclose(f);
        }
        std::printf("ROLL %d %.2f s ok %d loud %.1f peak %.1f new %.2f |%s|", n, std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(), r.ok, double(r.loud), double(r.peak), double(d), r.name.c_str());
        for (uint32_t i = 0; i < kParamCount; ++i) if (dice::touches(i)) std::printf(" %s=%g", kParams[i].id, double(r.v[i]));
        std::printf("\n");
    }
}
