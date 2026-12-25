// g++ -std=c++17 -O2 -Isim/include sim/tests/test_rosette.cpp -o /tmp/test_rosette && /tmp/test_rosette
#include "kobo/st_rosette.h"
#include "../web/keep.h"
#include <cstdio>
using namespace kobo;
static int bad = 0, n = 0;
#define CHECK(c) do { ++n; if (!(c)) { ++bad; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)

int main() {
    Rosette t(7); for (int i = 0; i < 10; ++i) t.stroke(); CHECK(t.strokes == 10); CHECK(t.grade().level == 3); CHECK(Rosette(1).grade().level == 0); CHECK(!t.mentor().empty());
    {   // what is saved comes back the same, and a save from before a field existed still loads
        std::vector<double> v; IO out{true, v}; t.io(out); Rosette u; IO in{false, v}; u.io(in); CHECK(u.seed == 7 && u.strokes == 10 && std::fabs(u.shopMin - 1) < 1e-9);
        v.resize(2); Rosette old; IO part{false, v}; old.io(part); CHECK(old.strokes == 10 && old.shopMin == 0);
    }
    printf("%d of %d checks passed\n", n - bad, n); return bad != 0;
}
