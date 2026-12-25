// How the core hands things to the page: JSON as text, long rows of numbers as floats. Used by bind.cpp and by every station.
#pragma once
#include <memory>
#include <sstream>
#include <string>
#include <vector>
#define API extern "C" __attribute__((visibility("default")))
static std::string text; static std::vector<float> buf; static std::vector<double> inb;   // inb is what the page pokes in, see keep.h
static int emit(std::ostringstream& o) { text = o.str(); return (int)text.size(); }
static std::string q(const std::string& s) { std::string r = "\""; for (char c : s) { if (c == '"' || c == '\\') r += '\\'; r += c; } return r + "\""; }
API const char* text_ptr() { return text.data(); }
API const float* buf_ptr() { return buf.data(); }
