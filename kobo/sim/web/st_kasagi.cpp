// The page's way into sim/include/kobo/st_kasagi.h. bind.cpp compiles it, with station.h, into this station's own small core inside web/st_kasagi.data.js.
#include "kobo/st_kasagi.h"
static std::unique_ptr<Kasagi> T;
API void kasagi_new(int seed) { T = std::make_unique<Kasagi>(unsigned(seed)); }
API int kasagi_pack() { pack.clear(); IO o{true, pack}; T->io(o); return (int)pack.size(); }
API void kasagi_unpack() { if (inb.empty()) return; T = std::make_unique<Kasagi>(); IO o{false, inb}; T->io(o); }
API void kasagi_stroke(int n) { for (int k = 0; k < n; ++k) T->stroke(); }
API int kasagi_state() { std::ostringstream o; o << "{\"strokes\":" << T->strokes << ",\"min\":" << T->shopMin << "}"; return emit(o); }
API int kasagi_advice() { return advise(T->mentor()); }
API int kasagi_grade() { return stamp(T->grade()); }
