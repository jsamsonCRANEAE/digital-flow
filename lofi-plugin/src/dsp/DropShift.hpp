// Polyphonic "drop tuning" for a guitar played live.
//
// A tape-style shifter slows the waveform and then has to skip pieces of it, so a short
// chord ends late and every skip lands on some string at the wrong moment. This one leaves
// time alone. Each string partial is found in a long look at the past, then moved to its new
// pitch inside a short window at the newest edge of the sound: attacks, damping and dynamics
// stay where the player put them, and the delay is one short window (about 11 ms).
//
// Analysis window: long slow rise, short fall. Synthesis window: short. Their product is a
// Hann window, so overlapped frames add up to exactly one.
#pragma once

#include "Primitives.hpp"

namespace lofi {

// Radix-4 Stockham FFT on split arrays; sizes are powers of two, 32 or more. No allocation after init().
struct FftR {
    int n = 0, h = 0;                                    // real length, complex length
    std::vector<float> ar, ai, br, bi, cw, sw, cr, sr;   // work, stage twiddles, real-split twiddles
    std::vector<float> c0, s0;                           // the first stage's twiddles again, one power after the other
    void init(int realLen) {
        n = realLen; h = n / 2;
        for (auto* v : {&ar, &ai, &br, &bi}) v->assign(size_t(h), 0.f);
        cw.clear(); sw.clear();
        for (int m = h; m > 2; m /= 4)
            for (int p = 0; p < m / 4; ++p)
                for (int k = 1; k <= 3; ++k) { const double t = 2 * kPi * p * k / m; cw.push_back(float(std::cos(t))); sw.push_back(float(-std::sin(t))); }
        const int A = h / 4;
        c0.assign(size_t(3 * A), 0.f); s0 = c0;
        for (int p = 0; p < A; ++p) for (int k = 0; k < 3; ++k) { c0[size_t(p + k * A)] = cw[size_t(3 * p + k)]; s0[size_t(p + k * A)] = sw[size_t(3 * p + k)]; }
        cr.resize(size_t(h / 2 + 1)); sr.resize(size_t(h / 2 + 1));
        for (int k = 0; k <= h / 2; ++k) { cr[size_t(k)] = float(std::cos(2 * kPi * k / n)); sr[size_t(k)] = float(std::sin(2 * kPi * k / n)); }
    }
    // Four floats at once, spelled out: left to itself the compiler does these one by one.
    typedef float F4 __attribute__((vector_size(16)));
    static F4 get(const float* p) { F4 v; std::memcpy(&v, p, 16); return v; }
    static void put(float* p, F4 v) { std::memcpy(p, &v, 16); }
    static F4 all(float x) { return F4{x, x, x, x}; }
    static void spread(float* o, F4 a, F4 b, F4 c, F4 d) {   // a0 b0 c0 d0  a1 b1 c1 d1 ...
        const F4 p = __builtin_shufflevector(a, b, 0, 4, 1, 5), q = __builtin_shufflevector(c, d, 0, 4, 1, 5), r = __builtin_shufflevector(a, b, 2, 6, 3, 7), t = __builtin_shufflevector(c, d, 2, 6, 3, 7);
        put(o, __builtin_shufflevector(p, q, 0, 1, 4, 5)); put(o + 4, __builtin_shufflevector(p, q, 2, 3, 6, 7));
        put(o + 8, __builtin_shufflevector(r, t, 0, 1, 4, 5)); put(o + 12, __builtin_shufflevector(r, t, 2, 3, 6, 7));
    }
    struct Four { F4 r[4], i[4]; };
    static Four butterfly(const float* r, const float* i, int A, F4 c1, F4 s1, F4 c2, F4 s2, F4 c3, F4 s3) {
        const F4 ar_ = get(r), ai_ = get(i), br_ = get(r + A), bi_ = get(i + A), cr_ = get(r + 2 * A), ci_ = get(i + 2 * A), dr_ = get(r + 3 * A), di_ = get(i + 3 * A);
        const F4 pr = ar_ + cr_, pi = ai_ + ci_, mr = ar_ - cr_, mi = ai_ - ci_, tr = br_ + dr_, ti = bi_ + di_, jr = di_ - bi_, ji = br_ - dr_;
        const F4 ur = mr - jr, ui = mi - ji, vr = pr - tr, vi = pi - ti, zr = mr + jr, zi = mi + ji;
        return {{pr + tr, c1 * ur - s1 * ui, c2 * vr - s2 * vi, c3 * zr - s3 * zi}, {pi + ti, c1 * ui + s1 * ur, c2 * vi + s2 * vr, c3 * zi + s3 * zr}};
    }
    void run(bool inverse) {                             // ar/ai in and out, unscaled
        float *xr = ar.data(), *xi = ai.data(), *yr = br.data(), *yi = bi.data();
        if (inverse) std::swap(xr, xi);
        const float *c = cw.data(), *s = sw.data();
        int m = h, st = 1;
        {                                                // first stage: four neighbouring butterflies, each with its own twiddles
            const int A = m / 4;
            const float *C = c0.data(), *Z = s0.data();
            for (int p = 0; p < A; p += 4) {
                const Four f = butterfly(xr + p, xi + p, A, get(C + p), get(Z + p), get(C + p + A), get(Z + p + A), get(C + p + 2 * A), get(Z + p + 2 * A));
                spread(yr + 4 * p, f.r[0], f.r[1], f.r[2], f.r[3]);
                spread(yi + 4 * p, f.i[0], f.i[1], f.i[2], f.i[3]);
            }
            c += 3 * A; s += 3 * A; m = A; st = 4;
            std::swap(xr, yr); std::swap(xi, yi);
        }
        for (; m > 2; m /= 4, st *= 4) {                 // later stages: four points of one butterfly
            const int q1 = m / 4;
            for (int p = 0; p < q1; ++p, c += 3, s += 3) {
                const F4 c1 = all(c[0]), s1 = all(s[0]), c2 = all(c[1]), s2 = all(s[1]), c3 = all(c[2]), s3 = all(s[2]);
                for (int q = 0; q < st; q += 4) {
                    const Four f = butterfly(xr + st * p + q, xi + st * p + q, st * q1, c1, s1, c2, s2, c3, s3);
                    for (int k = 0; k < 4; ++k) { put(yr + st * (4 * p + k) + q, f.r[k]); put(yi + st * (4 * p + k) + q, f.i[k]); }
                }
            }
            std::swap(xr, yr); std::swap(xi, yi);
        }
        if (m == 2) {
            for (int q = 0; q < st; q += 4) { const F4 a = get(xr + q), b = get(xr + q + st), e = get(xi + q), f = get(xi + q + st); put(yr + q, a + b); put(yr + q + st, a - b); put(yi + q, e + f); put(yi + q + st, e - f); }
            std::swap(xr, yr); std::swap(xi, yi);
        }
        if (inverse) std::swap(xr, xi);
        if (xr != ar.data()) { std::copy(xr, xr + h, ar.data()); std::copy(xi, xi + h, ai.data()); }
    }
    void forward(const float* x, float* re, float* im) { // n reals -> bins 0..n/2
        for (int i = 0; i < h; ++i) { ar[size_t(i)] = x[2 * i]; ai[size_t(i)] = x[2 * i + 1]; }
        run(false);
        re[0] = ar[0] + ai[0]; im[0] = 0; re[h] = ar[0] - ai[0]; im[h] = 0;
        for (int k = 1; k <= h / 2; ++k) {
            const size_t a = size_t(k), b = size_t(h - k);
            const float er = 0.5f * (ar[a] + ar[b]), ei = 0.5f * (ai[a] - ai[b]), qr = 0.5f * (ai[a] + ai[b]), qi = -0.5f * (ar[a] - ar[b]);
            const float tr = cr[a] * qr + sr[a] * qi, ti = cr[a] * qi - sr[a] * qr;
            re[k] = er + tr; im[k] = ei + ti; re[h - k] = er - tr; im[h - k] = ti - ei;
        }
    }
    void backward(const float* re, const float* im, float* x) {   // bins 0..n/2 -> n reals, scaled by 1/n
        const float g = 1.f / float(h);
        ar[0] = 0.5f * g * (re[0] + re[h]); ai[0] = 0.5f * g * (re[0] - re[h]);
        for (int k = 1; k <= h / 2; ++k) {
            const size_t a = size_t(k);
            const float er = 0.5f * g * (re[k] + re[h - k]), ei = 0.5f * g * (im[k] - im[h - k]), dr = 0.5f * g * (re[k] - re[h - k]), di = 0.5f * g * (im[k] + im[h - k]);
            const float qr = cr[a] * dr - sr[a] * di, qi = cr[a] * di + sr[a] * dr;
            ar[a] = er - qi; ai[a] = ei + qr; ar[size_t(h - k)] = er + qi; ai[size_t(h - k)] = qr - ei;
        }
        run(true);
        for (int i = 0; i < h; ++i) { x[2 * i] = ar[size_t(i)]; x[2 * i + 1] = ai[size_t(i)]; }
    }
};

class DropShifter {
public:
    float winMs = 165.f, synMs = 6.67f;                     // longest look back, and the short window that sets the delay; set before prepare()
    float midMs = 60.f, shortMs = 25.f;                     // look back while a note is young, so that it never sees the note before
    float drift = 0.f;                                      // cents each overtone wanders by itself; may change while playing
    float rest = 0.3f;                                      // how much of what fits no partial is kept while strings ring; a pick always passes whole
    float overlap = 3.f;                                    // windows sounding at once: 2, 3 or 4. Fewer cost less
    float pickHz = 0.f, pickQ = 1.4f;                       // the guitar's pickup resonance, 0 = leave it where the shift puts it

    void prepare(double sampleRate) {
        sr = sampleRate;
        const int L = int(sr * winMs * 0.001);
        W.assign(3, Win()); W[0].len = int(sr * shortMs * 0.001); W[1].len = int(sr * midMs * 0.001); W[2].len = L;
        N = 256; while (N < L - L / 16) N <<= 1;
        const int V = std::max(2, std::min(4, int(overlap + 0.5f)));
        H = std::max(8, int(sr * synMs * 0.001 / V + 0.5)); H += (V * H) & 1; M = V * H; mc = N - M / 2;
        fft.init(N); bins = N / 2 + 1; wander.set(sr / H, 6.0);
        ring.assign(size_t(N), 0.f); fr.assign(size_t(N), 0.f); ola.assign(size_t(M), 0.f);
        std::vector<float> wave(size_t(N), 0.f), re[2], im[2];
        for (auto* v : {&re[0], &re[1], &im[0], &im[1]}) v->assign(size_t(bins), 0.f);
        for (Win& win : W) {
            win.wa.assign(size_t(N), 0.f); win.ws.assign(size_t(M), 0.f);
            const int z = std::max(0, N - win.len);              // silence in front rounds the length up to a power of two
            for (int m = z; m < N; ++m) {
                const double s = std::sin(0.5 * kPi * (m - z + 0.5) / (mc - z));
                win.wa[size_t(m)] = float(m < mc ? s * s : std::cos(0.5 * kPi * (m + 0.5 - mc) / (M / 2)));
            }
            for (int i = 0; i < M; ++i) {
                const double s = std::sin(kPi * (i + 0.5) / M);
                win.ws[size_t(i)] = float(2.0 / V * s * s / std::max(1e-6f, win.wa[size_t(N - M + i)]));
            }
            // Spectrum of one steady partial seen through this window. Row o holds it at every whole bin, o / kOver further up:
            // the transform of the window turned by that fraction of a bin, seen from the middle of the short window.
            for (int o = 0; o <= kOver; ++o) {
                for (int part = 0; part < 2; ++part) {
                    for (int m = 0; m < N; ++m) { const double a = 2 * kPi * double(o) / kOver * m / N; wave[size_t(m)] = win.wa[size_t(m)] * float(part ? -std::sin(a) : std::cos(a)); }
                    fft.forward(wave.data(), re[part].data(), im[part].data());
                }
                for (int j = 0; j < kRow; ++j) {
                    const int b = j - kSpan; const size_t q = size_t(std::abs(b)); const float f = b < 0 ? -1.f : 1.f;     // below 0 Hz a real wave's spectrum is mirrored
                    const double x = re[0][q] - f * im[1][q], y = f * im[0][q] + re[1][q], a = 2 * kPi * (double(b) + double(o) / kOver) * mc / N, c = std::cos(a), s = std::sin(a);
                    win.wr[o][j] = float(x * c - y * s); win.wi[o][j] = float(x * s + y * c);
                }
            }
            cur = &win;
            for (int j = 0; j <= 64; ++j) {
                float r1, i1, r2, i2; const float d = float(j - 32) / 32.f;
                look(1 - d, r1, i1); look(-1 - d, r2, i2);
                win.lean[j] = std::log((r1 * r1 + i1 * i1) / (r2 * r2 + i2 * i2));
            }
        }
        cur = &W.back(); lowBin = int(300.0 * N / sr);
        for (auto* v : {&xr, &xi, &rr, &ri, &yr, &yi, &pw}) v->assign(size_t(bins + 4), 0.f);
        for (auto* v : {&now, &old}) v->assign(size_t(bins), Partial());
        order.assign(size_t(bins), 0);
        fA = 1.f - std::exp(-1.f / float(sr * 0.0004)); fR = 1.f - std::exp(-1.f / float(sr * 0.010)); sA = 1.f - std::exp(-1.f / float(sr * 0.040));
        engage.prepare(sr, 8.f); coil.set(sr, std::max(100.f, pickHz), pickQ);
        reset();
    }
    void reset() {
        coil.reset();
        for (auto* v : {&ring, &ola}) std::fill(v->begin(), v->end(), 0.f);
        w = 0; t = 0; nOld = 0; warm = 0; asleep = true; fresh = false; since = 1 << 28; hold = 0; fast = slow = l1 = l2 = 0;
        rnd = Noise(); restNow = 1.f; leftSlow = 0.f; struck = 0.f; quietFor = 1e9f;
        engage.y = engage.target;
    }
    int latency() const { return M; }
    float engaged() const { return engage.y; }
    // active: whether the shifter, and with it its delay, is in the path. It may hold at 0 semitones.
    void setSemitones(float st, bool active) {
        ratio = std::exp2(st / 12.f);
        // A longer or slacker string keeps its overtone recipe, so partials keep their level. The pickup's
        // resonance is the one thing that must not move: undo it where it landed, put it back where it was.
        if (pickHz > 0.f) { coil.h.set(1.f / (ratio * ratio)); coil.b.set(1.f / (ratio * pickQ)); }
        engage.set(active ? 1.f : 0.f);
    }
    float process(float x) {
        ring[size_t(w)] = x; w = (w + 1) & (N - 1);               // keeps listening at Drop 0, so switching in has a past to look at
        const float e = std::fabs(x - 2.f * l1 + l2); l2 = l1; l1 = x;
        fast += (e > fast ? fA : fR) * (e - fast); slow += sA * (fast - slow);
        if (since < (1 << 28)) ++since;
        if (hold > 0) --hold;
        else if (fast > 2e-5f && fast > slow * 3.f) { hold = int(sr * 0.05); since = 0; fresh = true; }
        if (engage.isZero()) { asleep = true; return x; }
        if (asleep) { asleep = false; std::fill(ola.begin(), ola.end(), 0.f); coil.reset(); t = 0; nOld = 0; warm = M; }
        const float on = warm > 0 ? engage.y : engage.next();     // the first window has to fill before it is heard
        if (warm > 0) --warm;
        float y = ola[size_t(t)];
        if (pickHz > 0.f) y = coil.process(y);
        if (++t == H) { t = 0; frame(); }
        return x + on * (y - x);
    }
private:
    static constexpr int kSpan = 96, kOver = 32, kRow = 2 * kSpan + 1, kMost = 64;
    static constexpr float kFloor = 2.512e-8f;                 // partials 76 dB under the loudest are noise
    struct Partial { float f = 0, re = 0, im = 0, amp = 0, before = 0, turn = 0, w1 = 0, w2 = 0; int k = 0; bool set = false, on = false, drawn = false; };   // turn: output phase minus input phase
    double sr = 48000; float ratio = 1.f;
    int N = 4096, M = 512, H = 128, mc = 0, bins = 0, w = 0, t = 0, nOld = 0, since = 0, hold = 0, warm = 0;
    float fast = 0, slow = 0, l1 = 0, l2 = 0, fA = 0, fR = 0, sA = 0;
    bool asleep = true, fresh = false;
    FftR fft;
    struct Win { int len = 0; std::vector<float> wa, ws; float wr[kOver + 1][kRow] = {}, wi[kOver + 1][kRow] = {}, lean[65] = {}; };
    std::vector<Win> W; const Win* cur = nullptr;
    std::vector<float> ring, fr, ola, xr, xi, rr, ri, yr, yi, pw;
    std::vector<Partial> now, old;
    std::vector<int> order;
    Drifter wander;
    Noise rnd;
    Smooth engage;
    float restNow = 1.f, leftSlow = 0.f, struck = 0.f, quietFor = 1e9f; int lowBin = 0;    // ms left to let a pick through, ms since the last one

    // (s^2 + s r w/Q + r^2 w^2) / (r^2 (s^2 + s w/Q + w^2)): the poles stay put, so only two output gains move with Drop.
    struct Coil {
        float g = 0, k = 1, a1 = 1, s1 = 0, s2 = 0; Smooth h, b;
        void set(double sr, double f, double q) { g = float(std::tan(kPi * std::min(f, sr * 0.4) / sr)); k = float(1 / q); a1 = 1.f / (1.f + g * (g + k)); h.prepare(sr, 5.f); b.prepare(sr, 5.f); }
        void reset() { s1 = s2 = 0; h.snap(); b.snap(); }
        float process(float x) {
            const float v3 = x - s2, v1 = a1 * (s1 + g * v3), v2 = s2 + g * v1;
            s1 = 2 * v1 - s1; s2 = 2 * v2 - s2;
            return h.next() * (x - k * v1 - v2) + b.next() * v1 + v2;
        }
    } coil;
    static float wrapPi(float a) { return a - float(2 * kPi) * std::floor(a * float(0.5 / kPi) + 0.5f); }
    void look(float nu, float& r, float& i) const {           // |nu| < kSpan
        const auto& wr = cur->wr; const auto& wi = cur->wi;
        const float b = std::floor(nu), p = (nu - b) * kOver; const int o = std::min(kOver - 1, int(p)), j = std::max(0, std::min(kRow - 1, int(b) + kSpan)); const float u = p - float(o);
        r = wr[o][j] + u * (wr[o + 1][j] - wr[o][j]); i = wi[o][j] + u * (wi[o + 1][j] - wi[o][j]);
    }
    // Adds one steady partial at bin position f, with its mirror image below 0 Hz. Negative size removes it.
    void draw(float f, float re, float im, float* a, float* b) const {
        const auto& wr = cur->wr; const auto& wi = cur->wi;
        const int up = int(std::ceil(f)); const float p = (float(up) - f) * kOver; const int o = std::min(kOver - 1, int(p)); const float u = p - float(o), v = 1.f - u;
        const int k0 = std::max(0, up - kSpan), k1 = std::min(bins - 1, up + kSpan - 1), off = kSpan - up;
        const float *__restrict r0 = wr[o] + off + k0, *__restrict r1 = wr[o + 1] + off + k0, *__restrict i0 = wi[o] + off + k0, *__restrict i1 = wi[o + 1] + off + k0;
        float *__restrict x = a + k0, *__restrict y = b + k0;
        for (int k = 0, e = k1 - k0; k <= e; ++k) {
            const float r = v * r0[k] + u * r1[k], i = v * i0[k] + u * i1[k];
            x[k] += re * r - im * i; y[k] += re * i + im * r;
        }
        for (int k = 0; float(k) + f < kSpan - 1; ++k) { float r, i; look(float(k) + f, r, i); a[k] += re * r + im * i; b[k] += re * i - im * r; }
    }
    // Position and complex size of the partial that peaks at bin k of (a, b).
    void fit(const float* a, const float* b, int k, Partial& p) const { fit3(a + k - 1, b + k - 1, k, p); }
    void fit3(const float* a, const float* b, int k, Partial& p) const {      // a, b: bins k - 1, k, k + 1
        const float* lean = cur->lean;
        const float up = a[2] * a[2] + b[2] * b[2] + 1e-20f, dn = a[0] * a[0] + b[0] * b[0] + 1e-20f, l = std::log(up / dn);
        int j = 0; for (int s = 32; s; s >>= 1) if (j + s < 64 && lean[j + s] <= l) j += s;
        const float d = clampf((float(j - 32) + clampf((l - lean[j]) / (lean[j + 1] - lean[j]), 0.f, 1.f)) / 32.f, -0.9f, 0.9f);
        float nr = 0, ni = 0, q = 0;
        for (int i = 0; i < 3; ++i) { float r, m; look(float(i - 1) - d, r, m); nr += a[i] * r + b[i] * m; ni += b[i] * r - a[i] * m; q += r * r + m * m; }
        p.f = std::max(0.5f, float(k) + d); p.re = nr / q; p.im = ni / q;
    }
    // Measures a partial again with everything else taken out, and corrects what was removed for it.
    void refine(Partial& p) {
        float a[3], b[3];
        for (int i = 0; i < 3; ++i) { float r, m; look(float(p.k + i - 1) - p.f, r, m); a[i] = rr[size_t(p.k + i - 1)] + p.re * r - p.im * m; b[i] = ri[size_t(p.k + i - 1)] + p.re * m + p.im * r; }
        const Partial was = p;
        fit3(a, b, p.k, p);
        draw(was.f, was.re, was.im, rr.data(), ri.data()); draw(p.f, -p.re, -p.im, rr.data(), ri.data());
    }

    void frame() {
        // The longest window that starts after the last pick (its first fifth weighs next to nothing).
        const float known = std::min(float(since), quietFor * 0.001f * float(sr) + float(M));
        cur = &W[0];
        for (const Win& v : W) if (float(v.len) <= 1.25f * known) cur = &v;
        // Time zero of the transform is the middle of the short window.
        for (int i = 0; i < N;) {                                  // in straight runs, between the places where either buffer wraps
            const int to = (i - mc) & (N - 1), from = (w + i) & (N - 1), n = std::min(N - i, std::min(N - to, N - from));
            float *__restrict o = fr.data() + to; const float *__restrict a = ring.data() + from, *__restrict b = cur->wa.data() + i;
            for (int k = 0; k < n; ++k) o[k] = a[k] * b[k];
            i += n;
        }
        fft.forward(fr.data(), xr.data(), xi.data());
        std::copy(ola.begin() + H, ola.end(), ola.begin()); std::fill(ola.end() - H, ola.end(), 0.f);
        float top = 0;
        { const float *__restrict a = xr.data(), *__restrict b = xi.data(); float *__restrict o = pw.data(); for (int k = 0; k < bins; ++k) o[k] = a[k] * a[k] + b[k] * b[k]; }
        for (int k = 0; k < bins; ++k) top = pw[size_t(k)] > top ? pw[size_t(k)] : top;
        if (top < 1e-12f || !std::isfinite(xr[2])) { nOld = 0; return; }
        const float least = top * kFloor;

        int n = 0;
        for (int k = 2, e = std::min(bins - 2, int(16000.0 * N / sr)); k < e; ++k) {
            const size_t q = size_t(k); const float p = pw[q];
            if (p > least && p > pw[q - 1] && p >= pw[q + 1]) { now[size_t(n)] = Partial(); now[size_t(n)].k = k; order[size_t(n)] = n; ++n; }
        }
        if (n == 0) { now[0] = Partial(); now[0].k = 2; order[0] = 0; n = 1; }
        // Strongest first: measure a partial, take it out with its skirts, go on to the next.
        std::copy(xr.begin(), xr.end(), rr.begin()); std::copy(xi.begin(), xi.end(), ri.begin());
        std::sort(order.begin(), order.begin() + n, [&](int a, int b) { return pw[size_t(now[size_t(a)].k)] > pw[size_t(now[size_t(b)].k)]; });
        for (int i = 0; i < n; ++i) {
            Partial& p = now[size_t(order[size_t(i)])];
            const size_t q = size_t(p.k);
            if (rr[q] * rr[q] + ri[q] * ri[q] < 0.1f * pw[q]) continue;      // only the skirt of something louder
            p.on = true;
            fit(rr.data(), ri.data(), p.k, p);
            if (i < kMost) { draw(p.f, -p.re, -p.im, rr.data(), ri.data()); p.drawn = true; }
        }
        for (int i = 0; i < std::min(n, kMost); ++i) if (Partial& p = now[size_t(order[size_t(i)])]; p.drawn) refine(p);     // once more, now that its neighbours are out of the way
        { int j = 0; for (int i = 0; i < n; ++i) if (now[size_t(i)].on) now[size_t(j++)] = now[size_t(i)]; n = std::max(1, j); }

        const float hop = float(2 * kPi * H / N), sh = ratio - 1.f, age = float(since - M / 2);     // samples from the pick to the window's middle
        const bool young = age < float(sr * 0.06);
        if (fresh) { fresh = false; for (int i = 0; i < nOld; ++i) { old[size_t(i)].before = old[size_t(i)].amp; old[size_t(i)].set = false; } }
        // What fits no partial: picks, string noise, tracking errors. It jumps when a string is struck, and is then a good part
        // of the whole sound. That passes untouched; while strings ring it is turned down, or it fills the gaps between partials.
        {
            const auto energy = [&](const std::vector<float>& u, const std::vector<float>& v) { const float *__restrict a = u.data(), *__restrict b = v.data(); float e = 0; for (int k = lowBin; k < bins; ++k) e += a[k] * a[k] + b[k] * b[k]; return e; };
            const float left = energy(rr, ri), all = energy(xr, xi), hopMs = 1000.f * float(H) / float(sr);
            if (left > 1.5f * leftSlow && left > 0.2f * all) { struck = 20.f; if (quietFor > 30.f) quietFor = 0.f; }
            leftSlow += std::min(1.f, hopMs / 45.f) * (left - leftSlow);
            quietFor = std::min(1e9f, quietFor + hopMs); struck = std::max(0.f, struck - hopMs);
            const float want = struck > 0.f ? 1.f : rest;
            restNow += (want > restNow ? 1.f : std::min(1.f, hopMs / 12.f)) * (want - restNow);
        }
        std::fill(yr.begin(), yr.end(), 0.f); std::fill(yi.begin(), yi.end(), 0.f);
        int o = 0, lo = 0;
        for (int i = 0; i < n; ++i) {
            Partial& p = now[size_t(i)];
            p.amp = std::sqrt(p.re * p.re + p.im * p.im);
            while (o + 1 < nOld && std::fabs(old[size_t(o + 1)].f - p.f) <= std::fabs(old[size_t(o)].f - p.f)) ++o;
            float turn = 0; bool born = true;
            if (nOld > 0) {
                const Partial& q = old[size_t(o)];
                const float f = 0.5f * (p.f + q.f), was = fastAtan2(q.im, q.re), is = fastAtan2(p.im, p.re);
                if (std::fabs(q.f - p.f) < 1.5f) { turn = q.turn + sh * (hop * f + wrapPi(is - was - hop * f)); born = false; p.before = q.before; p.set = q.set; p.w1 = q.w1; p.w2 = q.w2; }
                else turn = q.turn + sh * hop * p.f;
            }
            if (young && !p.set && (born || p.amp > 1.4f * p.before)) { turn = sh * (hop / float(H)) * p.f * age; p.set = true; }   // all partials of a pick start together
            if (drift > 0.f) turn += hop * p.f * ratio * drift * 0.00057779f * wander.next(p.w1, p.w2, rnd.bi());      // a cent is that share of the pitch
            p.turn = wrapPi(turn);
            int hi = bins;
            if (i + 1 < n) {                                    // the louder neighbour owns more of the gap
                const Partial& q = now[size_t(i + 1)];
                const float g = std::sqrt(q.re * q.re + q.im * q.im);
                hi = std::max(p.k + 1, std::min(q.k, int((p.f * g + q.f * p.amp) / (p.amp + g + 1e-20f) + 1.f)));
            }
            float c = cosTurn(double(p.turn) * (0.5 / kPi)), s = sinTurn(double(p.turn) * (0.5 / kPi));
            if (p.drawn) draw(p.f * ratio, c * p.re - s * p.im, c * p.im + s * p.re, yr.data(), yi.data());
            c *= restNow; s *= restNow;
            const int d = int(std::lrint(sh * p.f));
            const int q0 = std::max(lo, -d), q1 = std::min(hi, bins - d);
            const float *__restrict fr_ = rr.data(), *__restrict fi_ = ri.data();
            float *__restrict tr_ = yr.data() + d, *__restrict ti_ = yi.data() + d;
            for (int q = q0; q < q1; ++q) { tr_[q] += c * fr_[q] - s * fi_[q]; ti_[q] += c * fi_[q] + s * fr_[q]; }      // what is left (picks, noise, damping) moves with its nearest partial
            lo = hi;
        }
        std::swap(now, old); nOld = n;
        yi[0] = 0; yi[size_t(bins - 1)] = 0;
        fft.backward(yr.data(), yi.data(), fr.data());
        for (int i = 0; i < M; ++i) ola[size_t(i)] += cur->ws[size_t(i)] * fr[size_t((N - M + i - mc) & (N - 1))];
    }
};

} // namespace lofi
