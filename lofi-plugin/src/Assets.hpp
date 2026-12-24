// Reads the artwork pack made by art/pack.py and decodes animation frames off the UI thread.
#pragma once

#include <array>
#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <mutex>
#include <thread>
#include <vector>

#include "Layout.hpp"

#define STB_IMAGE_IMPLEMENTATION
#define STB_IMAGE_STATIC
#define STBI_ONLY_JPEG
#define STBI_NO_STDIO
#if defined(__GNUC__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#endif
#include "stb_image.h"
#if defined(__GNUC__)
#pragma GCC diagnostic pop
#endif

extern "C" const unsigned char lofi_assets[];

namespace assets {

struct Blob { const unsigned char* data = nullptr; int size = 0; };

inline Blob find(const char* name) {
    uint32_t n;
    std::memcpy(&n, lofi_assets + 4, 4);
    int lo = 0, hi = int(n) - 1;                    // entries are sorted by name
    while (lo <= hi) {
        const int mid = (lo + hi) / 2;
        const unsigned char* e = lofi_assets + 8 + 40 * mid;
        const int c = std::strncmp(name, reinterpret_cast<const char*>(e), 32);
        if (c == 0) {
            uint32_t o[2];
            std::memcpy(o, e + 32, 8);
            return {lofi_assets + o[0], int(o[1])};
        }
        if (c < 0) hi = mid - 1; else lo = mid + 1;
    }
    return {};
}

struct Pixels {
    int w = 0, h = 0;
    std::vector<unsigned char> rgba;
};

inline std::shared_ptr<Pixels> decode(const char* name) {
    auto p = std::make_shared<Pixels>();
    const Blob b = find(name);
    int comp = 0;
    if (unsigned char* d = b.data ? stbi_load_from_memory(b.data, b.size, &p->w, &p->h, &comp, 4) : nullptr) {
        p->rgba.assign(d, d + size_t(p->w) * size_t(p->h) * 4);
        stbi_image_free(d);
        return p;
    }
    p->w = p->h = 2;                                // never hand back an empty image
    p->rgba.assign(16, 0);
    return p;
}

// Colour JPEG plus greyscale alpha JPEG -> premultiplied RGBA.
inline std::shared_ptr<Pixels> decodeAlpha(const char* rgb, const char* alpha) {
    auto p = decode(rgb);
    const Blob b = find(alpha);
    int w = 0, h = 0, comp = 0;
    if (unsigned char* a = b.data ? stbi_load_from_memory(b.data, b.size, &w, &h, &comp, 1) : nullptr) {
        if (w == p->w && h == p->h)
            for (size_t i = 0, n = size_t(w) * size_t(h); i < n; ++i) {
                const unsigned v = a[i] < 3 ? 0 : a[i];
                unsigned char* q = &p->rgba[i * 4];
                q[0] = (unsigned char)((q[0] * v + 127) / 255);
                q[1] = (unsigned char)((q[1] * v + 127) / 255);
                q[2] = (unsigned char)((q[2] * v + 127) / 255);
                q[3] = (unsigned char)v;
            }
        stbi_image_free(a);
    }
    return p;
}

// Decodes the frames of the wanted scene ahead of the play head. Frame 0 of every scene
// stays in memory, so a newly touched control always has a picture to show at once.
class FrameBank {
public:
    using Ptr = std::shared_ptr<const Pixels>;

    FrameBank() {
        for (int s = 0; s < layout::kHeroCount; ++s) {
            char nm[40];
            int n = layout::kHeroes[s].frames;
            std::snprintf(nm, sizeof nm, "%s_%03d.jpg", layout::kHeroes[s].name, n);
            if (find(nm).data) ++n;                 // optional extra "at rest" frame
            frames[size_t(s)].resize(size_t(n));
        }
        worker = std::thread([this] { run(); });
    }
    ~FrameBank() {
        { std::lock_guard<std::mutex> l(m); quit = true; }
        cv.notify_all();
        worker.join();
    }
    int count(int scene) const { return int(frames[size_t(scene)].size()); }

    void want(int scene, int previous, int frame) {
        bool wake;
        { std::lock_guard<std::mutex> l(m); wake = scene != wanted || previous != kept || frame != head; wanted = scene; kept = previous; head = frame; }
        if (wake) cv.notify_one();
    }
    // Exact frame if decoded, otherwise the closest earlier one. `got` says which.
    Ptr get(int scene, int frame, int& got) {
        std::lock_guard<std::mutex> l(m);
        auto& f = frames[size_t(scene)];
        const int n = int(f.size());
        for (int i = 0; i < n; ++i) {
            const int k = ((frame - i) % n + n) % n;
            if (f[size_t(k)]) { got = k; return f[size_t(k)]; }
        }
        got = -1;
        return {};
    }

private:
    std::array<std::vector<Ptr>, layout::kHeroCount> frames;
    std::thread worker;
    std::mutex m;
    std::condition_variable cv;
    int wanted = 0, kept = -1, head = 0;
    bool quit = false;

    static Ptr load(int s, int i) {
        char nm[40];
        std::snprintf(nm, sizeof nm, "%s_%03d.jpg", layout::kHeroes[s].name, i);
        return decode(nm);
    }
    bool next(int& s, int& i) {                     // called with the lock held
        for (int k = 0; k < layout::kHeroCount; ++k)
            if (!frames[size_t(k)][0]) { s = k; i = 0; return true; }
        auto& f = frames[size_t(wanted)];
        const int n = int(f.size());
        for (int k = 0; k < n; ++k) {
            const int q = (head + k) % n;
            if (!f[size_t(q)]) { s = wanted; i = q; return true; }
        }
        return false;
    }
    void run() {
        std::unique_lock<std::mutex> l(m);
        while (!quit) {
            for (int s = 0; s < layout::kHeroCount; ++s)
                if (s != wanted && s != kept)
                    for (size_t i = 1; i < frames[size_t(s)].size(); ++i) frames[size_t(s)][i].reset();
            int s = 0, i = 0;
            if (!next(s, i)) { cv.wait(l); continue; }
            l.unlock();
            Ptr p = load(s, i);
            l.lock();
            frames[size_t(s)][size_t(i)] = std::move(p);
        }
    }
};

} // namespace assets
