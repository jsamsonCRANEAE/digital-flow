// Runs the dice on a thread of its own, so neither the sound nor the window waits for it. Keeps two rolls ready.
#pragma once

#include "Dice.hpp"
#include "UserPresets.hpp"
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <deque>
#include <fstream>
#include <mutex>
#include <thread>
#include <xmmintrin.h>

#ifdef _WIN32
extern "C" __declspec(dllimport) void* __stdcall GetCurrentThread(void);
extern "C" __declspec(dllimport) int __stdcall SetThreadPriority(void*, int);
#endif

class Roller {
public:
    ~Roller() {
        quit = true;
        { std::lock_guard<std::mutex> l(m); }
        cv.notify_all();
        if (worker.joinable()) worker.join();
    }
    // Starts getting rolls ready. `now` is the sound they have to fit in with: only its key matters.
    void warm(const float* now) {
        std::lock_guard<std::mutex> l(m);
        const float key = now[pRockOn] > 0.5f ? now[pDrop] : 0.f;
        if (std::fabs(key - keyOf(from)) > 0.01f || !started) { ready.clear(); ++age; }
        std::copy(now, now + kParamCount, from);
        if (!started) { started = true; worker = std::thread([this] { work(); }); }
        cv.notify_all();
    }
    bool take(dice::Roll& r) { std::lock_guard<std::mutex> l(m); if (ready.empty()) { hurry = true; return false; } r = ready.front(); ready.pop_front(); hurry = false; cv.notify_all(); return true; }
    void askVariation(const float* now) { warm(now); std::lock_guard<std::mutex> l(m); std::copy(now, now + kParamCount, near); varied = dice::Roll(); wantVary = true; cv.notify_all(); }
    // 0 still working, 1 here it is, -1 found nothing better
    int takeVariation(dice::Roll& r) { std::lock_guard<std::mutex> l(m); if (wantVary) return 0; r = varied; return r.ok ? 1 : -1; }

    static std::filesystem::path diary() { const auto f = user::folder(); return f.empty() ? f : f.parent_path() / "explored.txt"; }
    // What has been heard, kept between sessions so that it stays explored.
    static void remember(const dice::Print& p) {
        const auto f = diary(); if (f.empty()) return;
        std::error_code e; std::filesystem::create_directories(f.parent_path(), e);
        std::ofstream o(f, std::ios::app); for (float x : p) o << x << ' '; o << '\n';
    }

private:
    std::thread worker;
    std::mutex m;
    std::condition_variable cv;
    std::atomic<bool> quit{false}, wantVary{false}, hurry{false};
    std::atomic<int> age{0};
    bool started = false;
    float from[kParamCount] = {}, near[kParamCount] = {};
    std::deque<dice::Roll> ready;
    dice::Roll varied;

    static float keyOf(const float* v) { return v[pRockOn] > 0.5f ? v[pDrop] : 0.f; }
    void work() {
#ifdef _WIN32
        SetThreadPriority(GetCurrentThread(), -1);                   // below normal: the song comes first
#endif
        _mm_setcsr(_mm_getcsr() | 0x8040);
        dice::Taster taster;
        dice::Cook cook(uint32_t(std::chrono::high_resolution_clock::now().time_since_epoch().count()) ^ uint32_t(std::random_device{}()));
        std::vector<dice::Print> known;
        if (const auto f = diary(); !f.empty()) { std::ifstream in(f); dice::Print p; while (in) { for (float& x : p) in >> x; if (in) known.push_back(p); } if (known.size() > 300) known.erase(known.begin(), known.end() - 300); }
        float v[kParamCount];
        while (!quit) {
            bool vary; int born;
            {
                std::unique_lock<std::mutex> l(m);
                cv.wait(l, [&] { return quit || wantVary || ready.size() < 2; });
                if (quit) return;
                vary = wantVary; born = age; std::copy(vary ? near : from, (vary ? near : from) + kParamCount, v);
            }
            if (vary) {
                const dice::Roll r = dice::vary(cook, taster, v, 3, [&] { return quit.load(); });
                std::lock_guard<std::mutex> l(m); varied = r; wantVary = false;
            } else {
                const dice::Roll r = dice::explore(cook, taster, v, known, hurry ? 3 : 8, [&] { return quit || wantVary || born != age; });
                std::lock_guard<std::mutex> l(m);
                if (r.ok && born == age) { ready.push_back(r); known.push_back(r.print); }
            }
        }
    }
};
