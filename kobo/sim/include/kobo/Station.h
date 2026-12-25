// Shared by the seven stations, sim/include/kobo/st_*.h. Advice and Grade come from Shop.h.
#pragma once
#include "Shop.h"
namespace kobo {
// The rank for a list of checks. They count in the order given, up to the first that fails, so put the one everything else rests on first. All: Master. All but one: Craftsperson. Half: Pupil
inline Bench::Grade rank(const std::vector<std::pair<std::string, bool>>& c) {
    static const char* K[4][3] = {{"見習い", "minarai", "Apprentice"}, {"弟子", "deshi", "Pupil"}, {"職人", "shokunin", "Craftsperson"}, {"匠", "takumi", "Master"}};
    size_t n = 0; while (n < c.size() && c[n].second) ++n; const int l = !n ? 0 : n == c.size() ? 3 : n + 1 == c.size() ? 2 : 2 * n >= c.size() ? 1 : 0; return {l, K[l][0], K[l][1], K[l][2], c};
}
}
