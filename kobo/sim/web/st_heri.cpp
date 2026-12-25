// The page's way into sim/include/kobo/st_heri.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_heri.data.js.
#include "kobo/st_heri.h"
static std::unique_ptr<Heri> T;
API void heri_new(int seed) { T = std::make_unique<Heri>(unsigned(seed)); }
API int heri_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void heri_unpack() { if (inb.empty()) return; T = std::make_unique<Heri>(); IO o{false, inb}; T->io(o); }
API void heri_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int heri_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int heri_advice() { return advise(T->mentor()); }
API int heri_grade() { return stamp(T->grade()); }
