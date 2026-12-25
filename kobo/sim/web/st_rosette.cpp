// The page's way into sim/include/kobo/st_rosette.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_rosette.data.js.
#include "kobo/st_rosette.h"
static std::unique_ptr<Rosette> T;
API void rosette_new(int seed) { T = std::make_unique<Rosette>(unsigned(seed)); }
API int rosette_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void rosette_unpack() { if (inb.empty()) return; T = std::make_unique<Rosette>(); IO o{false, inb}; T->io(o); }
API void rosette_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int rosette_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int rosette_advice() { return advise(T->mentor()); }
API int rosette_grade() { return stamp(T->grade()); }
