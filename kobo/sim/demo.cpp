// Plays the soundboard slice from raw board to voiced top. Writes tap.wav and bench.json into the folder given.
#include "kobo/Shop.h"
#include <cstdio>
#include <fstream>
using namespace kobo;
static std::vector<int16_t> pcm;
static void say(const char* what, Bench& b) {
    for (int k = 0; k < 2; ++k) { auto s = b.tap(-.09, -.2, .09, -.42, 1.0); for (float v : s) pcm.push_back(int16_t(v * 30000)); }
    pcm.insert(pcm.end(), 11025, 0); auto& m = b.modes(); printf("%5.1f s  %-34s %4.0f g  lowest modes %.0f %.0f %.0f Hz\n", pcm.size() / 44100. - 2.25, what, b.scale().value, m.freq[0], m.freq[1], m.freq[2]);
}
static void planeAll(Bench& b, double to) { for (int g = 0; g < 2000; ++g) { double hi = 0, x = 0; for (auto& c : b.plate.cells) if (c.h > hi) { hi = c.h; x = c.x; } if (hi <= to + 2e-5) break; b.plane(x, .02, -.52, std::min(1e-4, hi - to)); } }
int main(int n_, char** a) {
    const std::string dir = n_ > 1 ? a[1] : "."; Bench b("sitka_spruce"); b.setAir(45, 21); say("raw board, 4.5 mm", b); planeAll(b, .0036); say("planed to 3.6 mm", b); planeAll(b, .0029); say("planed to 2.9 mm", b); const size_t ready = b.log.size();
    std::ofstream j(dir + "/bench.json"); j << "{";
    for (std::string p : {"ladder", "fan", "x"}) {
        Bench c = b.replay(ready); c.brace(p); say((p + " braces, square stock").c_str(), c);
        for (int i = 0; i < (int)c.plate.braces.size(); ++i) { const auto def = braces(p)[i]; for (double t : {0., .08, .92, 1.}) c.carve(i, t, def.h * .62, .07); const bool leg = def.name[0] == 'X'; if (def.scalloped || leg) for (double t : {.25, .75}) if (!leg || t > .5) c.carve(i, t, def.h * .38, .07); }
        say((p + " braces, carved").c_str(), c); auto q = c.boxPeaks(); printf("         closed box: air %.0f Hz, top %.0f Hz, ratio %.2f. Grade: %s\n", q[0], q[1], q[1] / q[0], c.grade().title); for (auto& m : c.mentor()) printf("         mentor: %s %s\n", m.what.c_str(), m.fix.c_str());
        auto& m = c.modes(); j << (p == "ladder" ? "" : ",") << "\"" << p << "\":{\"box\":[" << q[0] << "," << q[1] << "],\"modes\":[";
        for (int k = 0; k < 9; ++k) { double pk = 0, dx = 0, dy = 0; for (auto& e : c.plate.cells) { double v = std::fabs(c.plate.shape(m, k, e.x, e.y)); if (v > pk) { pk = v; dx = e.x; dy = e.y; } } auto g = c.sand(m.freq[k], dx, dy, 5200); j << (k ? "," : "") << "{\"f\":" << m.freq[k] << ",\"sand\":["; for (size_t i = 0; i < g.size(); ++i) j << (i ? "," : "") << std::round(g[i] * 1e4) / 10; j << "]}"; } j << "]}";
    }
    j << "}"; std::ofstream w(dir + "/tap.wav", std::ios::binary); auto u32 = [&](uint32_t v) { w.write((char*)&v, 4); }; auto u16 = [&](uint16_t v) { w.write((char*)&v, 2); };
    const uint32_t n = uint32_t(pcm.size() * 2); w << "RIFF"; u32(36 + n); w << "WAVEfmt "; u32(16); u16(1); u16(1); u32(44100); u32(88200); u16(2); u16(16); w << "data"; u32(n); w.write((char*)pcm.data(), n);
}
