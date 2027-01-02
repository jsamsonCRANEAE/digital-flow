// candy guitar.raw out_prefix BPM [preset] [rate]   plays a guitar (mono floats) through a factory preset with each ear candy on top.
// Writes stereo float files: PREFIX plain.raw, then PREFIXn.raw (the texture alone, at full amount) and PREFIXn.dry (what stays of the dry sound).
//   g++ -std=c++17 -O3 -fno-math-errno -o candy tests/candy.cpp
#include "../src/Params.hpp"
#include "../src/dsp/Candy.hpp"
#include <chrono>
#include <cstdio>
#include <string>
#include <xmmintrin.h>
using namespace lofi;
static const char* kNames[9] = {"Halo", "Glitter", "Whisper", "Tape Stop", "Stutter", "Droplets", "Climb", "Glass", "Talk"};
static void save(const std::string& p, const std::vector<float>& v) { std::FILE* f = std::fopen(p.c_str(), "wb"); std::fwrite(v.data(), 4, v.size(), f); std::fclose(f); }
int main(int argc, char** argv) {
    _mm_setcsr(_mm_getcsr() | 0x8040);
    if (argc < 4) return 1;
    std::FILE* f = std::fopen(argv[1], "rb"); if (!f) return 1;
    std::fseek(f, 0, SEEK_END); std::vector<float> x(size_t(std::ftell(f)) / 4); std::rewind(f); if (std::fread(x.data(), 4, x.size(), f) != x.size()) return 1; std::fclose(f);
    const std::string out = argv[2]; const float beat = 60.f / float(std::atof(argv[3])); const int pre = argc > 4 ? std::atoi(argv[4]) : 6; const double sr = argc > 5 ? std::atof(argv[5]) : 48000;
    float v[kParamCount]; for (uint32_t i = 0; i < kParamCount; ++i) v[i] = kParams[i].def;
    const Preset& P = kPresets[pre]; for (uint32_t i = 0; i < kPresetParams; ++i) v[i] = P.v[i];
    v[pVoice] = float(P.voice); for (uint32_t i = 0; i < kPlayCount; ++i) v[kPlay + i] = P.play[i]; for (uint32_t i = 0; i < kPedalCount; ++i) v[kPedal + i] = P.pedal[i]; for (uint32_t i = 0; i < kGrainCount; ++i) v[kGrain + i] = P.grain[i]; for (uint32_t i = 0; i < kAnalogCount; ++i) v[kAnalog + i] = P.analog[i]; for (uint32_t i = 0; i < kFourCount; ++i) v[kFour + i] = P.four[i];
    const float drop = v[pRockOn] > 0.5f ? v[pDrop] : 0.f;
    LofiEngine e; const auto p = toEngine(v); e.setParams(p); e.prepare(sr); e.setParams(p); e.snap();
    std::vector<float> L(x.size()), R(x.size()), o(2 * x.size()); e.process(x.data(), x.data(), L.data(), R.data(), uint32_t(x.size()));
    for (size_t i = 0; i < x.size(); ++i) { o[2 * i] = L[i]; o[2 * i + 1] = R[i]; }
    save(out + "plain.raw", o);
    {   // what the detectors hear
        candy::Pick pick; candy::Notes notes; pick.prepare(sr); notes.prepare(sr); std::printf("PICKS");
        for (size_t i = 0; i < x.size(); ++i) { const bool k = pick.next(x[i]); if (k) std::printf(" %.3f", double(i) / sr); if (notes.next(x[i], k, drop)) { std::printf("="); for (int q = 0; q < notes.count; ++q) std::printf("%s%.1f", q ? "/" : "", double(notes.hz[size_t(q)])); } }
        std::printf("\n");
    }
    if (argc > 6) return 0;                                   // only the detectors
    for (int n = 0; n < 9; ++n) {
        candy::Pick pick; candy::Notes notes; pick.prepare(sr); notes.prepare(sr);
        candy::Halo a; candy::Glitter b; candy::Whisper c; candy::TapeStop d; candy::Stutter s; candy::Droplets w; candy::Climb u; candy::Glass g; candy::Talk t;
        a.prepare(sr); b.prepare(sr); c.prepare(sr); d.prepare(sr); s.prepare(sr); w.prepare(sr); u.prepare(sr); g.prepare(sr); t.prepare(sr);
        std::vector<float> keep(x.size(), 1.f); const auto t0 = std::chrono::steady_clock::now();
        for (size_t i = 0; i < x.size(); ++i) {
            float l = 0, r = 0; const float m = 0.5f * (L[i] + R[i]); const bool k = pick.next(x[i]);
            switch (n) {
                case 0: a.process(m, 1.f, l, r); break;
                case 1: if (notes.next(x[i], k, drop)) b.throwBells(notes, beat * 0.25f); b.process(1.f, l, r); break;
                case 2: c.process(m, 1.f, l, r); break;
                case 3: d.process(L[i], R[i], x[i], k, 1.f, l, r); break;
                case 4: keep[i] = s.process(L[i], R[i], k, beat, 0.5f, 1.f, l, r); break;
                case 5: if (notes.next(x[i], k, drop)) w.shake(notes); w.process(1.f, l, r); break;
                case 6: u.process(m, beat, 1.f, l, r); break;
                case 7: g.process(m, 1.f, l, r); break;
                case 8: keep[i] = t.process(L[i], R[i], k, 1.f, l, r); break;
            }
            o[2 * i] = l; o[2 * i + 1] = r;
        }
        const double took = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); double sum = 0; float top = 0; bool fine = true;
        for (float q : o) { fine = fine && std::isfinite(q); sum += double(q) * q; top = std::max(top, std::fabs(q)); }
        std::printf("%d %-9s rms %6.1f dB peak %6.1f dB finite %d cpu %.2f %%\n", n, kNames[n], 10 * std::log10(sum / double(o.size()) + 1e-12), double(gainToDb(top)), fine, 100 * took / (double(x.size()) / sr));
        save(out + std::to_string(n) + ".raw", o); save(out + std::to_string(n) + ".dry", keep);
    }
}
