// The player's own presets: one small text file each, "name value" per line, in
//   Windows  %APPDATA%\Lofi Filter\Presets        elsewhere  ~/.config/Lofi Filter/Presets
// Only the interface touches these files, never the audio thread.
#pragma once

#include "Params.hpp"

#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <limits>
#include <string>
#include <vector>

namespace user {

namespace fs = std::filesystem;

struct Preset { std::string name; fs::path file; float v[kParamCount]; };

// What a preset holds: the sound, but not bypass, the guitar match, the tuner or a bent whammy.
constexpr bool stored(uint32_t i) { return i < kPresetParams || i == pVoice || (i >= kPlay && i < kPlay + kPlayCount && i != pWhammy) || (i >= kPedal && i < kPedal + kPedalCount) || (i >= kGrain && i < kGrain + kGrainCount) || (i >= kAnalog && i < kAnalog + kAnalogCount) || (i >= kFour && i < kFour + kFourCount) || (i >= kCandy && i < kCandy + kCandyCount) || i == pFourMaster; }

inline fs::path folder() {
#ifdef _WIN32
    const wchar_t* base = _wgetenv(L"APPDATA");
    return base ? fs::path(base) / L"Lofi Filter" / L"Presets" : fs::path();
#else
    const char *x = std::getenv("XDG_CONFIG_HOME"), *h = std::getenv("HOME");
    return x && *x ? fs::path(x) / "Lofi Filter" / "Presets" : h ? fs::path(h) / ".config" / "Lofi Filter" / "Presets" : fs::path();
#endif
}

inline bool read(const fs::path& file, Preset& p) {
    std::ifstream in(file);
    std::string line;
    if (!in || !std::getline(in, line) || line.rfind("Lofi Filter preset", 0) != 0) return false;
    p.file = file;
    p.name = file.stem().string();
    for (float& x : p.v) x = std::numeric_limits<float>::quiet_NaN();
    for (uint32_t i = 0; i < kPedalCount; ++i) p.v[kPedal + i] = 0.f;        // presets saved before these existed had them off
    for (uint32_t i = 0; i < kGrainCount; ++i) p.v[kGrain + i] = kParams[kGrain + i].def;
    for (uint32_t i = 0; i < kAnalogCount; ++i) p.v[kAnalog + i] = kParams[kAnalog + i].def;
    for (uint32_t i = 0; i < kFourCount; ++i) p.v[kFour + i] = kParams[kFour + i].def;
    for (uint32_t i = 0; i < kCandyCount; ++i) p.v[kCandy + i] = 0.f;
    p.v[pFourMaster] = kParams[pFourMaster].def;
    while (std::getline(in, line)) {
        const size_t gap = line.find(' ');
        if (gap == std::string::npos) continue;
        const std::string id = line.substr(0, gap), rest = line.substr(gap + 1);
        if (id == "name") { p.name = rest.substr(0, 40); continue; }
        for (uint32_t i = 0; i < kParamCount; ++i)
            if (id == kParams[i].id && stored(i)) { char* end = nullptr; const double x = std::strtod(rest.c_str(), &end); if (end != rest.c_str()) p.v[i] = float(x); }
    }
    return true;
}

inline std::vector<Preset> load() {
    std::vector<Preset> all;
    std::error_code e;
    const fs::path dir = folder();
    if (dir.empty()) return all;
    for (fs::directory_iterator it(dir, e), end; !e && it != end && all.size() < 500; it.increment(e)) {
        Preset p;
        if (it->path().extension() == ".lofipreset" && read(it->path(), p)) all.push_back(std::move(p));
    }
    std::sort(all.begin(), all.end(), [](const Preset& a, const Preset& b) {
        return std::lexicographical_compare(a.name.begin(), a.name.end(), b.name.begin(), b.name.end(), [](char x, char y) { return std::tolower((unsigned char)x) < std::tolower((unsigned char)y); });
    });
    return all;
}

inline bool save(const std::string& name, const float* v) {
    std::error_code e;
    const fs::path dir = folder();
    if (dir.empty() || name.empty()) return false;
    fs::create_directories(dir, e);
    std::string safe;                                      // file names: letters, digits and a few harmless signs
    for (char c : name) safe += std::isalnum((unsigned char)c) || c == ' ' || c == '-' || c == '_' ? c : '_';
    while (!safe.empty() && safe.back() == ' ') safe.pop_back();
    const fs::path tmp = dir / (safe + ".tmp"), file = dir / (safe + ".lofipreset");
    {
        std::ofstream out(tmp, std::ios::trunc);
        out << "Lofi Filter preset 1\nname " << name << "\n";
        char line[96];
        for (uint32_t i = 0; i < kParamCount; ++i)
            if (stored(i)) { std::snprintf(line, sizeof line, "%s %.6g\n", kParams[i].id, double(v[i])); out << line; }
        if (!out.flush()) return false;
    }
    fs::rename(tmp, file, e);                              // never leaves half a preset behind
    return !e;
}

inline void remove(const Preset& p) { std::error_code e; if (p.file.extension() == ".lofipreset") fs::remove(p.file, e); }

inline bool same(const Preset& p, const float* v) {
    for (uint32_t i = 0; i < kParamCount; ++i)
        if (stored(i) && std::isfinite(p.v[i]) && std::fabs(p.v[i] - v[i]) > 1e-3f * (kParams[i].max - kParams[i].min)) return false;
    return true;
}

} // namespace user
