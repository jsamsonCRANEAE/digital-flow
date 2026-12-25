// The page's way into sim/include/kobo/st_togi.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_togi.data.js.
#include "kobo/st_togi.h"
static std::unique_ptr<Togi> T;
API void togi_new(int seed) { T = std::make_unique<Togi>(unsigned(seed)); }
API int togi_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void togi_unpack() { if (inb.empty()) return; T = std::make_unique<Togi>(); IO o{false, inb}; T->io(o); }
API void togi_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int togi_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int togi_advice() { return advise(T->mentor()); }
API int togi_grade() { return stamp(T->grade()); }
