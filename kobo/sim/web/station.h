// What every station's binding file, st_<id>.cpp, finds ready: text and floats out, state in and out, advice and rank. Included by bind.cpp before the station's own file.
#pragma once
#include "kobo/Station.h"
#include "keep.h"
#include <memory>
using namespace kobo;
static const char* yes(bool v) { return v ? "true" : "false"; }
static int advise(const std::vector<Advice>& v) { std::ostringstream o; o << "["; for (size_t i = 0; i < v.size(); ++i) o << (i ? "," : "") << "{\"s\":" << v[i].severity << ",\"what\":" << q(v[i].what) << ",\"why\":" << q(v[i].why) << ",\"fix\":" << q(v[i].fix) << "}"; o << "]"; return emit(o); }
static int stamp(const Bench::Grade& g) { std::ostringstream o; o << "{\"level\":" << g.level << ",\"kanji\":" << q(g.kanji) << ",\"romaji\":" << q(g.romaji) << ",\"title\":" << q(g.title) << ",\"checks\":["; for (size_t i = 0; i < g.checks.size(); ++i) o << (i ? "," : "") << "[" << q(g.checks[i].first) << "," << (g.checks[i].second ? 1 : 0) << "]"; o << "]}"; return emit(o); }
