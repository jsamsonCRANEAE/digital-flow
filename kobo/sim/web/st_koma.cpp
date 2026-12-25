// The page's way into sim/include/kobo/st_koma.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_koma.data.js.
#include "kobo/st_koma.h"
static std::unique_ptr<Koma> T;
API void koma_new(int seed) { T = std::make_unique<Koma>(unsigned(seed)); }
API int koma_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void koma_unpack() { if (inb.empty()) return; T = std::make_unique<Koma>(); IO o{false, inb}; T->io(o); }
API void koma_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int koma_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int koma_advice() { return advise(T->mentor()); }
API int koma_grade() { return stamp(T->grade()); }
