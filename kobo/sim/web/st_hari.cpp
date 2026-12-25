// The page's way into sim/include/kobo/st_hari.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_hari.data.js.
#include "kobo/st_hari.h"
static std::unique_ptr<Hari> T;
API void hari_new(int seed) { T = std::make_unique<Hari>(unsigned(seed)); }
API int hari_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void hari_unpack() { if (inb.empty()) return; T = std::make_unique<Hari>(); IO o{false, inb}; T->io(o); }
API void hari_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int hari_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int hari_advice() { return advise(T->mentor()); }
API int hari_grade() { return stamp(T->grade()); }
