// Vibration and static stiffness of the soundboard as it is being worked. Engine-independent C++17.
// Rayleigh-Ritz, orthotropic, thickness varies from point to point. Same method as game/core/plate.py.
#pragma once
#include "Data.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <random>
#include <stdexcept>
#if defined(__cpp_exceptions)
#define KOBO_FAIL(m) throw std::runtime_error(m)
#else
#include <cstdlib>
#define KOBO_FAIL(m) std::abort()                      // builds without exceptions, such as WebAssembly
#endif
namespace kobo {
constexpr double PI = 3.14159265358979323846;
using Vec = std::vector<double>;

// E and rho default to Sitka spruce, woods.json plus the 10% shear correction
struct Brace { std::string name; double x0, y0, x1, y1, w; std::vector<double> h; double blank; bool glued = true; double E = 12.133e9, rho = 425; double bond = 1, soft = 1; };  // h: metres at equal stations. bond: share of the foot that holds the plate. soft: what is left of the stiffness where a leg is notched for the crossing

class Plate {
public:
    static constexpr int ORDER = 13, N = (ORDER + 1) * (ORDER + 2) / 2, NX = 56, NY = 72;
    struct Modes { Vec freq; Vec vec; int n = 0; };                      // vec[m*N + i], unit modal mass

    explicit Plate(const Wood& w, bool soundhole = true) : wood(w), hole(soundhole) {
        const auto& o = outline();
        x0 = y0 = 1e9; double x1 = -1e9, y1 = -1e9;
        for (size_t i = 0; i < o.size(); i += 2) { x0 = std::min(x0, o[i]); x1 = std::max(x1, o[i]); y0 = std::min(y0, o[i + 1]); y1 = std::max(y1, o[i + 1]); }
        sx = (x1 - x0) / 2; sy = (y1 - y0) / 2; cx = (x0 + x1) / 2; cy = (y0 + y1) / 2;
        for (int j = 0; j < NY; ++j) for (int i = 0; i < NX; ++i) {
            // share of the cell that is wood, from a 4 x 4 sub-sample
            int in = 0;
            for (int b = 0; b < 4; ++b) for (int a = 0; a < 4; ++a) in += onWood(cx + sx * (2 * (i + (a + .5) / 4) / NX - 1), cy + sy * (2 * (j + (b + .5) / 4) / NY - 1), hole);
            if (!in) continue;
            double x = cx + sx * (2 * (i + .5) / NX - 1), y = cy + sy * (2 * (j + .5) / NY - 1);
            cells.push_back({x, y, 4 * sx * sy / (NX * NY) * in / 16.0, .0029});
            index.push_back(j * NX + i);
        }
        B.resize(cells.size()); for (size_t c = 0; c < cells.size(); ++c) eval(cells[c].x, cells[c].y, B[c]);
    }
    struct Cell { double x, y, dA, h; };
    struct Shape { std::array<double, N> w, xx, yy, xy, dx, dy; };
    std::vector<Cell> cells;
    std::vector<int> index;
    std::vector<Brace> braces;
    Wood wood;
    bool hole;                                                            // the back has none
    Vec rimAt;                                                            // optional: share of the edge spring at each outline point, for a poor glue joint
    double dome = 0;                                                      // m: radius it was glued to. 0: the one in the drawing
    double arch = 0;                                                      // N/m3: push-back of an arched plate whose rim cannot spread
    double rim = 0, rimRot = 0;                                          // springs along the edge: 0 free, large glued

    static bool onWood(double x, double y, bool hole = true) {
        if (hole && std::hypot(x, y - HOLE_Y) < HOLE_R) return false;
        const auto& o = outline(); bool r = false; size_t n = o.size() / 2;
        for (size_t i = 0, j = n - 1; i < n; j = i++)
            if ((o[2 * i + 1] > y) != (o[2 * j + 1] > y) && x < (o[2 * j] - o[2 * i]) * (y - o[2 * i + 1]) / (o[2 * j + 1] - o[2 * i + 1]) + o[2 * i]) r = !r;
        return r;
    }
    void setThickness(double h) { for (auto& c : cells) c.h = h; }
    // Your own rosette, 72 sectors of 5 degrees clockwise from the neck side: how deep its strips still lie in the top, m, and how much of each is bonded. Empty: the shop's ring, which counts as solid wood
    struct Ring { Vec left, beta; bool on() const { return left.size() == 72 && beta.size() == 72; } } ring;
    int ringAt(const Cell& c) const { const double X = c.x, Y = c.y - HOLE_Y, r = std::hypot(X, Y); if (!ring.on() || r < .055 || r > .065) return -1; const double a = std::atan2(X, Y); return std::clamp(int((a < 0 ? a + 2 * PI : a) / (2 * PI) * 72), 0, 71); }
    // The thickness that bends: a strip that has let go of its channel carries nothing
    double stiffAt(size_t p) const { const double T = cells[p].h; const int k = ringAt(cells[p]); if (k < 0 || ring.beta[k] >= 1) return T; return T * std::cbrt(ring.beta[k] + (1 - ring.beta[k]) * std::pow(1 - std::min(1., ring.left[k] / T), 3)); }
    // Least wood under the ring, m. 9 where there is no ring of your own
    double underRing() const { double m = 9; if (ring.on()) for (const auto& c : cells) { const int k = ringAt(c); if (k >= 0) m = std::min(m, c.h - ring.left[k]); } return m; }
    // How much more the thin places beside loose strips pull when the top shrinks. 1 without a ring of your own
    double ringPull() const { double m = 1; if (ring.on()) for (const auto& c : cells) { const int k = ringAt(c); if (k >= 0) m = std::max(m, 1 / std::max(.1, 1 - (1 - ring.beta[k]) * ring.left[k] / c.h)); } return m; }
    double thicknessAt(double x, double y) const { return cells[nearest(x, y)].h; }
    size_t nearest(double x, double y) const {
        size_t k = 0; double d = 1e9;
        for (size_t i = 0; i < cells.size(); ++i) { double q = std::hypot(cells[i].x - x, cells[i].y - y); if (q < d) { d = q; k = i; } }
        return k;
    }
    double mass() const { double m = 0; for (auto& c : cells) m += c.h * c.dA * wood.rho; for (auto& b : braces) for (double h : b.h) m += b.rho * b.w * h * len(b) / b.h.size(); return m; }

    void eval(double x, double y, Shape& s) const {
        double P[ORDER + 1], D[ORDER + 1], S[ORDER + 1], Q[ORDER + 1], E[ORDER + 1], T[ORDER + 1];
        legendre((x - cx) / sx, P, D, S); legendre((y - cy) / sy, Q, E, T);
        int k = 0;
        for (int i = 0; i <= ORDER; ++i) for (int j = 0; j <= ORDER - i; ++j, ++k) {
            s.w[k] = P[i] * Q[j]; s.dx[k] = D[i] * Q[j] / sx; s.dy[k] = P[i] * E[j] / sy;
            s.xx[k] = S[i] * Q[j] / (sx * sx); s.yy[k] = P[i] * T[j] / (sy * sy); s.xy[k] = D[i] * E[j] / (sx * sy);
        }
    }

    // Stiffness and mass of the board exactly as it stands now
    void assemble(Vec& K, Vec& M) const {
        K.assign(N * N, 0); M.assign(N * N, 0);
        const double nRL = wood.nuLR * wood.ER / wood.EL, q = 1 / (12 * (1 - wood.nuLR * nRL));
        std::array<double, N> a, b, c;
        for (size_t p = 0; p < cells.size(); ++p) {
            const Shape& s = B[p]; const double h3 = std::pow(ring.on() ? stiffAt(p) : cells[p].h, 3), dA = cells[p].dA;
            const double d11 = wood.ER * h3 * q * dA, d12 = wood.nuLR * d11, d22 = wood.EL * h3 * q * dA, d66 = 4 * wood.GLR * h3 / 12 * dA, m = wood.rho * cells[p].h * dA;
            for (int i = 0; i < N; ++i) { a[i] = d11 * s.xx[i] + d12 * s.yy[i]; b[i] = d12 * s.xx[i] + d22 * s.yy[i]; c[i] = d66 * s.xy[i]; }
            for (int i = 0; i < N; ++i) { double *k = &K[i * N], *mm = &M[i * N]; const double X = s.xx[i], Y = s.yy[i], Z = s.xy[i], W = m * s.w[i];
                const double A = arch * dA * s.w[i];
                for (int j = 0; j <= i; ++j) { k[j] += X * a[j] + Y * b[j] + Z * c[j] + A * s.w[j]; mm[j] += W * s.w[j]; } }
        }
        Shape s; std::array<double, N> cu, tw;
        for (auto& br : braces) {
            const double L = len(br), tx = (br.x1 - br.x0) / L, ty = (br.y1 - br.y0) / L; const int n = (int)br.h.size(); const double ds = L / n;
            for (int e = 0; e < n; ++e) {
                const double t = (e + .5) / n, x = br.x0 + (br.x1 - br.x0) * t, y = br.y0 + (br.y1 - br.y0) * t, h = std::max(br.h[e], 1e-6), hp = thicknessAt(x, y);
                eval(x, y, s);
                const double Ep = wood.ER * tx * tx * tx * tx + wood.EL * ty * ty * ty * ty + (4 * wood.GLR + 2 * wood.nuLR * wood.ER) * tx * tx * ty * ty;
                const double Ab = br.E * br.w * h, Ap = Ep * .05 * hp, z = Ab * (h + hp) / 2 / (Ab + Ap);
                const double EI = (br.E * br.w * h * h * h / 12 + br.bond * (Ab * std::pow((h + hp) / 2 - z, 2)) + br.bond * (Ap * z * z)) * (e == 5 * n / 12 ? br.soft : 1);   // a brace that lets go of the plate is left with its own stiffness alone. 25 of 60: where the X crosses
                const double A = std::max(br.w, h), Bm = std::min(br.w, h), J = A * Bm * Bm * Bm * (1. / 3 - .21 * Bm / A * (1 - std::pow(Bm / A, 4) / 12)), GJ = .0625 * br.E * J, m = br.rho * br.w * h * ds;
                for (int i = 0; i < N; ++i) { cu[i] = tx * tx * s.xx[i] + 2 * tx * ty * s.xy[i] + ty * ty * s.yy[i]; tw[i] = tx * ty * (s.yy[i] - s.xx[i]) + (tx * tx - ty * ty) * s.xy[i]; }
                for (int i = 0; i < N; ++i) for (int j = 0; j <= i; ++j) { K[i * N + j] += ds * (EI * cu[i] * cu[j] + GJ * tw[i] * tw[j]); M[i * N + j] += m * s.w[i] * s.w[j]; }
            }
        }
        if (rim > 0) {
            const auto& o = outline(); size_t n = o.size() / 2;
            for (size_t p = 0; p < n; ++p) { size_t r = (p + 1) % n; double ex = o[2 * r] - o[2 * p], ey = o[2 * r + 1] - o[2 * p + 1], l = std::hypot(ex, ey); eval(o[2 * p] + ex / 2, o[2 * p + 1] + ey / 2, s);
                for (int i = 0; i < N; ++i) cu[i] = (s.dx[i] * ey - s.dy[i] * ex) / l;
                for (int i = 0; i < N; ++i) for (int j = 0; j <= i; ++j) K[i * N + j] += l * (rimAt.empty() ? 1 : rimAt[p]) * (rim * s.w[i] * s.w[j] + rimRot * cu[i] * cu[j]); }
        }
        for (int i = 0; i < N; ++i) for (int j = 0; j < i; ++j) { K[j * N + i] = K[i * N + j]; M[j * N + i] = M[i * N + j]; }
    }

    Modes solve(int n = 12) const {
        Vec K, M; assemble(K, M); chol(M);
        for (int c = 0; c < N; ++c) fwd(M, K, c);                        // K <- L^-1 K L^-T
        for (int i = 0; i < N; ++i) for (int j = 0; j < i; ++j) std::swap(K[i * N + j], K[j * N + i]);
        for (int c = 0; c < N; ++c) fwd(M, K, c);
        Vec lam; eigen(K, lam);
        Modes r; const int skip = rim > 0 ? 0 : 3; r.n = n; r.vec.resize(n * N);
        for (int m = 0; m < n; ++m) { r.freq.push_back(std::sqrt(std::max(0., lam[m + skip])) / (2 * PI));
            for (int i = N - 1; i >= 0; --i) { double v = K[i * N + m + skip]; for (int k = i + 1; k < N; ++k) v -= M[k * N + i] * r.vec[m * N + k]; r.vec[m * N + i] = v / M[i * N + i]; } }
        return r;
    }
    double shape(const Modes& m, int k, double x, double y) const { Shape s; eval(x, y, s); double v = 0; for (int i = 0; i < N; ++i) v += m.vec[k * N + i] * s.w[i]; return v; }
    double volume(const Modes& m, int k) const { double v = 0; for (size_t p = 0; p < cells.size(); ++p) { double w = 0; for (int i = 0; i < N; ++i) w += m.vec[k * N + i] * B[p].w[i]; v += w * cells[p].dA; } return v; }

    // Dip in metres under a force at the bridge with the board resting on two rods across the grain, `span` apart: the deflection jig
    double deflection(double force, double span = .4) const {
        Vec K, M; assemble(K, M); Shape s; const double c = SADDLE_Y;
        for (double y : {c + span / 2, c - span / 2}) { y = std::clamp(y, cy - sy * .97, cy + sy * .97); for (int e = -10; e <= 10; ++e) { double x = e * .013; if (!onWood(x, y, hole)) continue; eval(x, y, s); for (int i = 0; i < N; ++i) for (int j = 0; j < N; ++j) K[i * N + j] += 1e7 * s.w[i] * s.w[j]; } }
        for (int i = 0; i < N; ++i) K[i * N + i] += 1e-6;
        chol(K); eval(0, c, s); Vec b(N); for (int i = 0; i < N; ++i) b[i] = s.w[i] * force;
        for (int i = 0; i < N; ++i) { for (int k = 0; k < i; ++k) b[i] -= K[i * N + k] * b[k]; b[i] /= K[i * N + i]; }
        for (int i = N - 1; i >= 0; --i) { for (int k = i + 1; k < N; ++k) b[i] -= K[k * N + i] * b[k]; b[i] /= K[i * N + i]; }
        double w = 0; for (int i = 0; i < N; ++i) w += b[i] * s.w[i]; return w;
    }
    static double len(const Brace& b) { return std::hypot(b.x1 - b.x0, b.y1 - b.y0); }
    double x0, y0, sx, sy, cx, cy;
private:
    std::vector<Shape> B;
    static void legendre(double x, double* P, double* D, double* S) {
        P[0] = 1; D[0] = S[0] = 0; P[1] = x; D[1] = 1; S[1] = 0;
        for (int k = 1; k < ORDER; ++k) { P[k + 1] = ((2 * k + 1) * x * P[k] - k * P[k - 1]) / (k + 1); D[k + 1] = D[k - 1] + (2 * k + 1) * P[k]; S[k + 1] = S[k - 1] + (2 * k + 1) * D[k]; }
    }
    static void chol(Vec& A) { for (int j = 0; j < N; ++j) { double d = A[j * N + j]; for (int k = 0; k < j; ++k) d -= A[j * N + k] * A[j * N + k]; if (d <= 0) KOBO_FAIL("plate matrix not positive definite"); d = std::sqrt(d); A[j * N + j] = d;
        for (int i = j + 1; i < N; ++i) { double v = A[i * N + j]; for (int k = 0; k < j; ++k) v -= A[i * N + k] * A[j * N + k]; A[i * N + j] = v / d; } } }
    static void fwd(const Vec& L, Vec& X, int c) { for (int i = 0; i < N; ++i) { double v = X[i * N + c]; for (int k = 0; k < i; ++k) v -= L[i * N + k] * X[k * N + c]; X[i * N + c] = v / L[i * N + i]; } }
    // Householder tridiagonalisation, then implicit QL. Ascending eigenvalues, vectors in the columns of A.
    static void eigen(Vec& A, Vec& d) {
        const int n = N; d.assign(n, 0); Vec e(n, 0); auto a = [&](int i, int j) -> double& { return A[i * n + j]; };
        for (int i = n - 1; i > 0; --i) { int l = i - 1; double h = 0, sc = 0;
            if (l > 0) { for (int k = 0; k <= l; ++k) sc += std::fabs(a(i, k)); if (sc == 0) e[i] = a(i, l); else {
                for (int k = 0; k <= l; ++k) { a(i, k) /= sc; h += a(i, k) * a(i, k); }
                double f = a(i, l), g = f >= 0 ? -std::sqrt(h) : std::sqrt(h); e[i] = sc * g; h -= f * g; a(i, l) = f - g; f = 0;
                for (int j = 0; j <= l; ++j) { a(j, i) = a(i, j) / h; g = 0; for (int k = 0; k <= j; ++k) g += a(j, k) * a(i, k); for (int k = j + 1; k <= l; ++k) g += a(k, j) * a(i, k); e[j] = g / h; f += e[j] * a(i, j); }
                double hh = f / (h + h); for (int j = 0; j <= l; ++j) { f = a(i, j); e[j] = g = e[j] - hh * f; for (int k = 0; k <= j; ++k) a(j, k) -= f * e[k] + g * a(i, k); } } }
            else e[i] = a(i, l); d[i] = h; }
        d[0] = e[0] = 0;
        for (int i = 0; i < n; ++i) { if (d[i] != 0) for (int j = 0; j < i; ++j) { double g = 0; for (int k = 0; k < i; ++k) g += a(i, k) * a(k, j); for (int k = 0; k < i; ++k) a(k, j) -= g * a(k, i); } d[i] = a(i, i); a(i, i) = 1; for (int j = 0; j < i; ++j) a(j, i) = a(i, j) = 0; }
        for (int i = 1; i < n; ++i) e[i - 1] = e[i]; e[n - 1] = 0;
        for (int l = 0; l < n; ++l) { int it = 0, m; do { for (m = l; m < n - 1; ++m) { double dd = std::fabs(d[m]) + std::fabs(d[m + 1]); if (std::fabs(e[m]) <= 1e-15 * dd) break; }
            if (m != l) { if (it++ > 60) KOBO_FAIL("eigen solver did not converge"); double g = (d[l + 1] - d[l]) / (2 * e[l]), r = std::hypot(g, 1.); g = d[m] - d[l] + e[l] / (g + (g >= 0 ? r : -r)); double s = 1, c = 1, p = 0; int i;
                for (i = m - 1; i >= l; --i) { double f = s * e[i], b = c * e[i]; e[i + 1] = r = std::hypot(f, g); if (r == 0) { d[i + 1] -= p; e[m] = 0; break; } s = f / r; c = g / r; g = d[i + 1] - p; r = (d[i] - g) * s + 2 * c * b; d[i + 1] = g + (p = s * r); g = c * r - b;
                    for (int k = 0; k < n; ++k) { f = a(k, i + 1); a(k, i + 1) = s * a(k, i) + c * f; a(k, i) = c * a(k, i) - s * f; } }
                if (r == 0 && i >= l) continue; d[l] -= p; e[l] = g; e[m] = 0; } } while (m != l); }
        std::vector<int> o(n); for (int i = 0; i < n; ++i) o[i] = i; std::sort(o.begin(), o.end(), [&](int x, int y) { return d[x] < d[y]; });
        Vec C(n * n), D(n); for (int j = 0; j < n; ++j) { D[j] = d[o[j]]; for (int i = 0; i < n; ++i) C[i * n + j] = a(i, o[j]); } A.swap(C); d.swap(D);
    }
};
}
