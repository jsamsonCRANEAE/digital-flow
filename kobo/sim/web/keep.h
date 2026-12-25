// State in and out, for undo and for coming back tomorrow. Used by bind.cpp and by every station.
// Write one io function that names every field once: saving pushes them, loading reads them back in the same order. A field that an old save does not have comes back as 0,
// so add new fields at the end, and choose them so that 0 means "as it was before".
#pragma once
#include "out.h"
#include <algorithm>
struct IO { bool save; std::vector<double>& v; size_t i = 0;
    void d(double& x) { if (save) v.push_back(x); else x = i < v.size() ? v[i++] : 0; }
    template <class T> void n(T& x) { double q = double(x); d(q); if (!save) x = T(q); }
    template <class T> void list(std::vector<T>& a) { int k = (int)a.size(); n(k); if (!save) a.assign(std::clamp(k, 0, 5000), T()); for (auto& x : a) n(x); } };
static std::vector<double> pack; API double* in_ptr(int n) { inb.assign(n, 0); return inb.data(); }
API const double* pack_ptr() { return pack.data(); }
