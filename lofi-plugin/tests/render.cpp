// Offline renderer: runs the plugin's DSP on a WAV so it can be measured.
// usage: render in.wav out.wav [preset=0..16] [key=value ...]      (32-bit float WAV in and out)
#include "../src/Params.hpp"
#include <chrono>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <xmmintrin.h>
using namespace lofi;

static bool readWav(const char* fn, std::vector<float>& l, std::vector<float>& r, int& sr) {
    FILE* f = std::fopen(fn, "rb"); if (!f) return false;
    char id[4]; uint32_t sz; uint16_t fmt = 0, ch = 0, bits = 0; std::fseek(f, 12, SEEK_SET);
    while (std::fread(id, 1, 4, f) == 4 && std::fread(&sz, 4, 1, f) == 1) {
        if (!std::memcmp(id, "fmt ", 4)) {
            std::vector<uint8_t> b(sz); if (std::fread(b.data(), 1, sz, f) != sz) return false;
            std::memcpy(&fmt, &b[0], 2); std::memcpy(&ch, &b[2], 2); std::memcpy(&sr, &b[4], 4); std::memcpy(&bits, &b[14], 2);
        } else if (!std::memcmp(id, "data", 4)) {
            if (bits != 32) return false;
            std::vector<float> d(sz / 4); if (std::fread(d.data(), 4, d.size(), f) != d.size()) return false;
            for (size_t i = 0; i + ch <= d.size(); i += ch) { l.push_back(d[i]); r.push_back(d[i + (ch > 1)]); }
            std::fclose(f); return true;
        } else std::fseek(f, sz + (sz & 1), SEEK_CUR);
    }
    std::fclose(f); return false;
}
static void writeWav(const char* fn, const std::vector<float>& l, const std::vector<float>& r, int sr) {
    FILE* f = std::fopen(fn, "wb"); uint32_t n = uint32_t(l.size() * 8), v; uint16_t s;
    std::fwrite("RIFF", 1, 4, f); v = 36 + n; std::fwrite(&v, 4, 1, f); std::fwrite("WAVEfmt ", 1, 8, f);
    v = 16; std::fwrite(&v, 4, 1, f); s = 3; std::fwrite(&s, 2, 1, f); s = 2; std::fwrite(&s, 2, 1, f);
    v = uint32_t(sr); std::fwrite(&v, 4, 1, f); v = uint32_t(sr) * 8; std::fwrite(&v, 4, 1, f);
    s = 8; std::fwrite(&s, 2, 1, f); s = 32; std::fwrite(&s, 2, 1, f); std::fwrite("data", 1, 4, f); std::fwrite(&n, 4, 1, f);
    for (size_t i = 0; i < l.size(); ++i) { std::fwrite(&l[i], 4, 1, f); std::fwrite(&r[i], 4, 1, f); }
    std::fclose(f);
}
int main(int argc, char** argv) {
    _mm_setcsr(_mm_getcsr() | 0x8040);
    if (argc < 3) return 1;
    std::vector<float> l, r; int sr = 0;
    if (!readWav(argv[1], l, r, sr)) { std::fprintf(stderr, "cannot read %s\n", argv[1]); return 1; }
    std::map<std::string, float> a;
    for (int i = 3; i < argc; ++i) { std::string s = argv[i]; auto e = s.find('='); a[s.substr(0, e)] = std::stof(s.substr(e + 1)); }
    auto get = [&](const char* k, float d) { auto it = a.find(k); return it == a.end() ? d : it->second; };
    EngineParams p;
    p.lowpassOn = get("lpon", 0) > 0; p.lowpassHz = get("lp", 3000); p.phoneOn = get("phone", 0) > 0;
    p.warmthOn = p.roomOn = p.wowOn = p.vinylOn = true;
    p.warmth = get("warmth", 0); p.room = get("room", 0); p.wow = get("wow", 0); p.vinyl = get("vinyl", 0);
    p.tapeSemis = get("tape", 0); p.outputDb = get("out", 0); p.bypass = get("bypass", 0) > 0;
    p.rock.on = get("rock", 0) > 0; p.rock.mode = int(get("mode", 1)); p.rock.drop = get("drop", p.rock.drop);
    p.rock.sustain = get("sustain", p.rock.sustain); p.rock.drive = get("drive", p.rock.drive); p.rock.tone = get("tone", p.rock.tone);
    p.rock.overtones = get("over", p.rock.overtones); p.rock.bowed = get("bowed", p.rock.bowed); p.rock.chorus = get("chorus", p.rock.chorus);
    p.rock.space = get("space", p.rock.space); p.rock.mix = get("mix", p.rock.mix);
    p.rock.touch = get("touch", .5f); p.rock.twice = get("double", .5f); p.rock.whammy = get("whammy", 0); p.rock.echo = get("echo", 0); p.rock.echoSec = get("echoSec", .375f); p.rock.echoRepeats = get("repeats", .35f);
    p.rock.burst = get("burst", 0); p.rock.ghost = get("ghost", 0); p.rock.glue = get("glue", 0); p.rock.swell = get("swell", 0); p.rock.drift = get("drift", 0);
    p.four.on = get("four", 0) > 0; p.four.trim = get("trim4", .5f); p.four.low = get("low4", 0); p.four.high = get("high4", 0); p.four.fader = get("fader4", .7f); p.four.tape = get("tape4", 0); p.four.speed = int(get("speed4", 0)); p.four.dbx = get("dbx4", 1) > 0; p.four.jack = get("jack4", 0) > 0;
    p.analog = {get("tube", 0), get("tape2", 0), get("iron", 0), get("life", .35f)};
    p.rock.grains = {get("grains", 0), get("grainMs", 92), get("grainRate", 8.6f), get("grainPitch", 0), get("grainScatter", .35f), get("grainReverse", 0), get("grainFreeze", 0) > 0};
    p.rock.lag = p.rock.on && (p.rock.drop > 0.005f || p.rock.whammy != 0.f);
    p.rock.voice = a.count("voice") ? int(a["voice"]) : -1;
    for (int i = 0; i < GuitarEar::kSlots; ++i) p.rock.guitar[i] = get(("g" + std::to_string(i)).c_str(), 0);   // a correction learnt earlier
    if (a.count("preset")) {                        // factory preset instead of single settings
        float v[kParamCount] = {};
        const int n = std::max(0, std::min(int(kPresetCount) - 1, int(a["preset"])));
        for (uint32_t i = 0; i < kPresetParams; ++i) v[i] = kPresets[n].v[i];
        v[pVoice] = float(kPresets[n].voice);
        for (uint32_t i = 0; i < kPlayCount; ++i) v[kPlay + i] = kPresets[n].play[i];
        for (uint32_t i = 0; i < kPedalCount; ++i) v[kPedal + i] = kPresets[n].pedal[i];
        for (uint32_t i = 0; i < kGrainCount; ++i) v[kGrain + i] = kPresets[n].grain[i];
        for (uint32_t i = 0; i < kAnalogCount; ++i) v[kAnalog + i] = kPresets[n].analog[i];
        for (uint32_t i = 0; i < kFourCount; ++i) v[kFour + i] = kPresets[n].four[i];
        p = toEngine(v);
        std::printf("%-16s ", kPresets[n].name);
    }
    LofiEngine e;
    RockmanVoice& w = e.rockmanVoice();             // v.name=value overrides a voicing constant
    if (p.rock.voice >= 0 && std::any_of(a.begin(), a.end(), [](const auto& q) { return q.first.rfind("v.", 0) == 0; })) {
        w = voiceFor(p.rock.voice);                 // start from the chosen voice, and stop the engine loading it over the changes
        p.rock.voice = -1;
    }
    for (auto& [k, dst] : std::map<std::string, float*>{{"flat", &w.flat}, {"pick", &w.pick}, {"body", &w.body}, {"darkLo", &w.darkLo}, {"darkHi", &w.darkHi},
             {"darkMs", &w.darkMs}, {"pluck", &w.pluck}, {"low", &w.low}, {"lowMid", &w.lowMid}, {"mid", &w.mid}, {"high", &w.high}, {"push", &w.push}, {"pushPre", &w.pushPre}, {"squash", &w.squash}, {"attMs", &w.attMs}, {"relMs", &w.relMs}, {"trim", &w.trim}, {"front", &w.front}, {"dirt", &w.dirt}, {"stage2", &w.stage2}, {"hpHz", &w.hpHz}, {"touch", &w.touch}, {"touchMs", &w.touchMs}, {"width", &w.width}, {"eq0", &w.eq[0]}, {"eq1", &w.eq[1]}, {"eq2", &w.eq[2]}, {"eq3", &w.eq[3]}, {"eq4", &w.eq[4]}, {"eq5", &w.eq[5]}, {"eq6", &w.eq[6]}, {"eq7", &w.eq[7]}, {"eq8", &w.eq[8]}, {"eq9", &w.eq[9]}, {"clean", &w.clean}, {"tail", &w.tail}, {"spread", &w.spread}, {"spreadHz", &w.spreadHz}, {"spreadMs", &w.spreadMs}, {"dropNew", &w.dropNew}, {"dropMs", &w.dropMs}, {"loopHz", &w.loopHz}, {"roomHz", &w.roomHz}, {"roomMid", &w.roomMid}, {"dropLook", &w.dropLook}, {"dropLap", &w.dropLap}, {"dropRest", &w.dropRest}, {"dropPick", &w.dropPick}, {"hold", &w.hold}, {"snap", &w.snap}, {"snapMs", &w.snapMs}, {"round", &w.round}, {"roundTop", &w.roundTop}, {"open", &w.open}, {"behind", &w.behind}, {"second", &w.second}, {"finger", &w.finger}, {"fingerSpare", &w.fingerSpare}, {"rest", &w.rest}, {"revKey", &w.revKey}, {"revWander", &w.revWander}})
        *dst = get(("v." + k).c_str(), *dst);
    e.setParams(p); e.prepare(sr);
    if (get("learn", 0) > 0) {                      // hear the guitar first, then play it with the correction
        std::vector<float> a1(l.size()), a2(l.size());
        e.setParams(p); e.snap(); e.guitarEar().start();
        e.process(l.data(), r.data(), a1.data(), a2.data(), uint32_t(l.size()));
        const GuitarEar& g = e.guitarEar();
        std::printf("heard");
        for (float v : g.raw) std::printf(" %.2f", v);
        std::printf(" | adds");
        for (int i = 0; i < GuitarEar::kSlots; ++i) { std::printf(" %.2f", g.result[i]); p.rock.guitar[i] = g.result[i]; }
        std::printf(" | progress %.2f\n", g.progress);
        e.setParams(p); e.prepare(sr);
    }
    const size_t tail = size_t(get("tail", 1) * sr); l.resize(l.size() + tail); r.resize(l.size());
    std::vector<float> ol(l.size()), orr(l.size());
    const uint32_t bs = uint32_t(get("block", 256));
    auto t0 = std::chrono::steady_clock::now();
    for (size_t i = 0; i < l.size(); i += bs) {
        const uint32_t n = uint32_t(std::min<size_t>(bs, l.size() - i));
        if (a.count("freezeAt")) { p.rock.grains.freeze = double(i) / sr >= a["freezeAt"]; e.setParams(p); }      // press Freeze partway through
        e.process(&l[i], &r[i], &ol[i], &orr[i], n);
    }
    const double el = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    size_t bad = 0; float pk = 0;
    for (size_t i = 0; i < ol.size(); ++i) { if (!std::isfinite(ol[i]) || !std::isfinite(orr[i])) ++bad; pk = std::max(pk, std::max(std::fabs(ol[i]), std::fabs(orr[i]))); }
    std::printf("cpu %.2f%%  peak %.2f dBFS  nonfinite %zu\n", 100 * el * sr / double(l.size()), gainToDb(pk), bad);
    writeWav(argv[2], ol, orr, sr);
    return bad ? 2 : 0;
}
