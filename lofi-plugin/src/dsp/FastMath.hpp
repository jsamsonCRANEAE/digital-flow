// The maths used for every sample. The Windows runtime this is built with takes 40 to 80 ns for a sine or a
// power, ten to twenty times what Linux needs, and the engine asks for several per sample. These take a few.
// Good to about seven digits, which is all a float holds; tests/checks.cpp compares them with the real thing.
#pragma once

#include <cmath>
#include <cstdint>
#include <cstring>

namespace lofi {

inline float fastExp2(float x) {
    x = x < -126.f ? -126.f : x > 127.f ? 127.f : x == x ? x : 0.f;
    const int whole = int(std::lrint(x));
    const float f = x - float(whole);                                       // -0.5 .. 0.5
    const float y = 1.f + f * (0.693147181f + f * (0.240226507f + f * (0.0555041087f + f * (0.00961812911f + f * (0.00133335581f + f * (0.000154035304f + f * 0.0000152527338f))))));
    const uint32_t bits = uint32_t(whole + 127) << 23;
    float scale;
    std::memcpy(&scale, &bits, 4);
    return y * scale;
}
inline float fastExp(float x) { return fastExp2(x * 1.44269504f); }

// Sine and cosine of a number of whole turns.
inline float sinTurn(double turns) {
    float t = float(turns - double(std::lrint(turns)));                     // -0.5 .. 0.5
    if (t > 0.25f) t = 0.5f - t; else if (t < -0.25f) t = -0.5f - t;
    const float z = 6.28318531f * t, q = z * z;
    return z * (1.f + q * (-0.166666667f + q * (0.00833333333f + q * (-0.000198412698f + q * (2.75573192e-6f + q * -2.50521084e-8f)))));
}
inline float cosTurn(double turns) { return sinTurn(turns + 0.25); }

inline float fastAtan2(float y, float x) {
    const float ax = std::fabs(x), ay = std::fabs(y), big = ax > ay ? ax : ay, small = ax > ay ? ay : ax;
    if (!(big > 0.f)) return 0.f;
    float a = small / big, base = 0.f;
    if (a > 0.414213562f) { a = (a - 1.f) / (a + 1.f); base = 0.785398163f; }
    const float q = a * a;
    float r = base + a + a * q * (-0.333329492f + q * (0.199777106f + q * (-0.138776856f + q * 0.0805374450f)));
    if (ay > ax) r = 1.57079633f - r;
    if (x < 0.f) r = 3.14159265f - r;
    return y < 0.f ? -r : r;
}

// t^(-1/3) for t >= 1: a guess from the exponent, then three Newton steps.
inline float invCbrt(float t) {
    uint32_t b;
    std::memcpy(&b, &t, 4);
    b = 0x54a2fa8cu - b / 3;
    float y;
    std::memcpy(&y, &b, 4);
    for (int i = 0; i < 3; ++i) y *= 1.3333333f - 0.33333333f * t * y * y * y;
    return y;
}

} // namespace lofi
