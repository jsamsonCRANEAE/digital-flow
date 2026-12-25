// The neck blank: the head joint, the truss rod, the tenon and its bolts, the headplate and the tuner holes. PLACEHOLDER: it only counts strokes.
// Engine-independent C++17, metres and newtons. Say of every constant where it comes from: S sourced (name the page), C calculated (show the sum), E our own estimate.
#pragma once
#include "Station.h"
namespace kobo {

class Kasagi {
public:
    unsigned seed; int strokes = 0; double shopMin = 0;
    explicit Kasagi(unsigned s = 1) : seed(s) {}
    // Every field once, in one order. Undo, saving and loading all use this. Add new fields at the end, and let 0 mean "as it was before", because an old save gives 0 for them
    template <class IO> void io(IO& o) { o.n(seed); o.n(strokes); o.d(shopMin); }

    void stroke() { ++strokes; shopMin += .1; }

    // What the mentor sees, worst first. severity 0 note, 1 caution, 2 failure
    std::vector<Advice> mentor() const {
        std::vector<Advice> v; if (strokes == 10) v.push_back({0, "Ten strokes.", "This is a placeholder, so there is nothing to learn from it yet.", "Go on to the next bench.", -1});
        std::stable_sort(v.begin(), v.end(), [](const Advice& a, const Advice& b) { return a.severity > b.severity; }); return v;
    }
    Bench::Grade grade() const { return rank({{"Ten strokes made", strokes >= 10}}); }
};
}
