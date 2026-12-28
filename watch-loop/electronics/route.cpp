// A small board router. Every net is routed on a 0.05 mm grid, crossing others at a price; the price rises each round until nobody crosses (PathFinder).
// Two signal layers. Nets marked "plane" only need each pad to reach a via. Reads pads from stdin, writes tracks to stdout. Called by board.py.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <queue>
#include <random>
#include <string>
#include <vector>
using namespace std;
const double G = .05, X0 = -16.2, Y0 = -19.2, TW = .15, VD = .45, C = .13, EDGE = .25, HOLE = .47;     // grid, corner, track, via, gap, gap to edge, closest via centres of one net
const int W = 649, H = 761, N = W * H;
struct Pad { int net, big; double x0, y0, x1, y1; };
struct Net { string name; int plane; double wide; vector<int> pads; vector<vector<int>> paths; vector<int> t[2], v; };      // t, v: cells this net denies to other tracks and vias
vector<Pad> P; vector<Net> M; vector<pair<double, double>> edge;
vector<int> own[2], ownV; vector<unsigned char> bad, badV, noVia; vector<short> occT[2], occV; vector<float> hist[2], histV;
int id(int i, int j) { return j * W + i; }
double px(int c) { return X0 + (c % W) * G; } double py(int c) { return Y0 + (c / W) * G; }
double toRect(const Pad &p, double x, double y) { double dx = max({p.x0 - x, 0., x - p.x1}), dy = max({p.y0 - y, 0., y - p.y1}); return hypot(dx, dy); }
bool inside(double x, double y) { bool r = false; for (size_t i = 0, j = edge.size() - 1; i < edge.size(); j = i++) if ((edge[i].second > y) != (edge[j].second > y) && x < (edge[j].first - edge[i].first) * (y - edge[i].second) / (edge[j].second - edge[i].second) + edge[i].first) r = !r; return r; }
double toEdge(double x, double y) { double b = 1e9; for (size_t i = 0, j = edge.size() - 1; i < edge.size(); j = i++) { double ax = edge[j].first, ay = edge[j].second, dx = edge[i].first - ax, dy = edge[i].second - ay, L = dx * dx + dy * dy, u = L ? max(0., min(1., ((x - ax) * dx + (y - ay) * dy) / L)) : 0; b = min(b, hypot(x - ax - u * dx, y - ay - u * dy)); } return b; }
vector<pair<int, int>> disc(double r) { vector<pair<int, int>> d; int k = int(r / G) + 1; for (int j = -k; j <= k; j++) for (int i = -k; i <= k; i++) if (hypot(i, j) * G < r - 1e-6) d.push_back({i, j}); return d; }
vector<pair<int, int>> dTT, dTV, dVV; vector<int> stamp; int st = 0;
void zone(vector<int> &out, const vector<int> &cells, const vector<pair<int, int>> &d) { for (int c : cells) { int i = c % W, j = c / W; for (auto &q : d) { int a = i + q.first, b = j + q.second; if (a < 0 || b < 0 || a >= W || b >= H) continue; int k = id(a, b); if (stamp[k] != st) { stamp[k] = st; out.push_back(k); } } } }
void commit(Net &n) {
  vector<int> tr[2], vi; for (auto &p : n.paths) for (size_t k = 0; k < p.size(); k++) { int l = p[k] / N, c = p[k] % N; tr[l].push_back(c); if (k && p[k - 1] / N != l) vi.push_back(c); }
  for (int l = 0; l < 2; l++) { n.t[l].clear(); st++; zone(n.t[l], tr[l], dTT); zone(n.t[l], vi, dTV); for (int c : n.t[l]) occT[l][c]++; }
  n.v.clear(); st++; for (int l = 0; l < 2; l++) zone(n.v, tr[l], dTV); zone(n.v, vi, dVV); for (int c : n.v) occV[c]++; }
void rip(Net &n) { for (int l = 0; l < 2; l++) { for (int c : n.t[l]) occT[l][c]--; n.t[l].clear(); } for (int c : n.v) occV[c]--; n.v.clear(); n.paths.clear(); }
vector<float> dist; vector<int> from, seen; int mark = 0; double PRICE = 1; const double VIA = 14;
bool okT(int n, int l, int c) { return !bad[c] && (own[l][c] == -1 || own[l][c] == n); }
bool okV(int n, int c) { return !badV[c] && !noVia[c] && (ownV[c] == -1 || ownV[c] == n); }
bool search(int n, const vector<int> &src, const vector<unsigned char> &goal, const vector<int> &myVia) {
  mark++; typedef pair<float, int> E; priority_queue<E, vector<E>, greater<E>> q; for (int s : src) { dist[s] = 0; from[s] = -1; seen[s] = mark; q.push({0, s}); }
  static const int dx[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dy[8] = {0, 0, 1, -1, 1, -1, 1, -1};
  while (!q.empty()) {
    auto [d, u] = q.top(); q.pop(); if (d > dist[u] + 1e-6) continue; int l = u / N, c = u % N, i = c % W, j = c / W;
    if (goal[u] == mark % 200 + 1) { vector<int> p; for (int k = u; k >= 0; k = from[k]) p.push_back(k); reverse(p.begin(), p.end()); M[n].paths.push_back(p); return true; }
    for (int k = 0; k < 8; k++) { int a = i + dx[k], b = j + dy[k]; if (a < 0 || b < 0 || a >= W || b >= H) continue; int e = id(a, b); if (!okT(n, l, e)) continue; float w = (k < 4 ? 1 : 1.4142f) * (1 + hist[l][e]) * (1 + PRICE * occT[l][e]); int v = l * N + e; if (seen[v] != mark || d + w < dist[v] - 1e-6) { seen[v] = mark; dist[v] = d + w; from[v] = u; q.push({d + w, v}); } }
    if (okV(n, c) && okT(n, 1 - l, c)) { bool close = false; for (int m : myVia) if (m != c && hypot(m % W - i, m / W - j) * G < HOLE) close = true; if (close) continue; float w = VIA * (1 + histV[c]) * (1 + PRICE * occV[c]); int v = (1 - l) * N + c; if (seen[v] != mark || d + w < dist[v] - 1e-6) { seen[v] = mark; dist[v] = d + w; from[v] = u; q.push({d + w, v}); } }
  }
  return false; }
vector<int> cells(const Pad &p) { vector<int> r; double s = min({.06, (p.x1 - p.x0) / 4, (p.y1 - p.y0) / 4}); for (int j = int((p.y0 - Y0) / G); j <= int((p.y1 - Y0) / G) + 1; j++) for (int i = int((p.x0 - X0) / G); i <= int((p.x1 - X0) / G) + 1; i++) { double x = X0 + i * G, y = Y0 + j * G; if (x >= p.x0 + s && x <= p.x1 - s && y >= p.y0 + s && y <= p.y1 - s) r.push_back(N + id(i, j)); } return r; }      // layer 1 is the parts side
int route(int n) {
  Net &t = M[n]; static vector<unsigned char> goal(2 * N, 0); int miss = 0; vector<vector<int>> pc; for (int p : t.pads) pc.push_back(cells(P[p])); vector<int> myVia;
  auto note = [&] { auto &p = t.paths.back(); for (size_t k = 1; k < p.size(); k++) if (p[k] / N != p[k - 1] / N) myVia.push_back(p[k] % N); };
  if (t.plane) { vector<int> tree; for (size_t a = 0; a < pc.size(); a++) { fill(goal.begin(), goal.end(), 0); int g = (mark + 1) % 200 + 1; for (int c = 0; c < N; c++) goal[c] = g; for (int c : tree) goal[c] = g; for (int c : pc[a]) goal[c] = 0; if (!search(n, pc[a], goal, myVia)) miss++; else { note(); for (int c : t.paths.back()) tree.push_back(c); } } return miss; }      // reaching the other layer means a via, and so the plane
  vector<int> tree = pc[0]; vector<char> done(pc.size(), 0); done[0] = 1;
  for (size_t k = 1; k < pc.size(); k++) { fill(goal.begin(), goal.end(), 0); int g = (mark + 1) % 200 + 1; for (size_t a = 0; a < pc.size(); a++) if (!done[a]) for (int c : pc[a]) goal[c] = g; if (!search(n, tree, goal, myVia)) { miss++; for (size_t a = 0; a < pc.size(); a++) if (!done[a]) { done[a] = 1; for (int c : pc[a]) tree.push_back(c); break; } continue; }
    note(); int e = t.paths.back().back(); for (size_t a = 0; a < pc.size(); a++) if (!done[a] && find(pc[a].begin(), pc[a].end(), e) != pc[a].end()) { done[a] = 1; for (int c : pc[a]) tree.push_back(c); } for (int c : t.paths.back()) tree.push_back(c); }
  return miss; }
int main(int argc, char **argv) {
  int rounds = argc > 1 ? atoi(argv[1]) : 60, n; mt19937 rng(argc > 2 ? atoi(argv[2]) : 1); cin >> n; edge.resize(n); for (auto &e : edge) cin >> e.first >> e.second; cin >> n; M.resize(n); for (auto &m : M) cin >> m.name >> m.plane >> m.wide; cin >> n; P.resize(n);
  for (int i = 0; i < n; i++) { auto &p = P[i]; cin >> p.net >> p.x0 >> p.y0 >> p.x1 >> p.y1 >> p.big; if (p.net < 0) p.net = -100 - i; else if (p.big < 2) M[p.net].pads.push_back(i); }
  for (int l = 0; l < 2; l++) own[l].assign(N, -1), occT[l].assign(N, 0), hist[l].assign(N, 0); ownV.assign(N, -1); occV.assign(N, 0); histV.assign(N, 0); bad.assign(N, 0); badV.assign(N, 0); noVia.assign(N, 0); stamp.assign(N, 0); dist.assign(2 * N, 0); from.assign(2 * N, 0); seen.assign(2 * N, 0);
  dTT = disc(TW + C); dTV = disc((TW + VD) / 2 + C); dVV = disc(VD + C);
  for (int c = 0; c < N; c++) { double x = px(c), y = py(c), e = inside(x, y) ? toEdge(x, y) : 0; bad[c] = e < EDGE + TW / 2; badV[c] = e < EDGE + VD / 2; }
  for (auto &p : P) for (int j = max(0, int((p.y0 - Y0 - 1) / G)); j < min(H, int((p.y1 - Y0 + 1) / G)); j++) for (int i = max(0, int((p.x0 - X0 - 1) / G)); i < min(W, int((p.x1 - X0 + 1) / G)); i++) { int c = id(i, j); double d = toRect(p, px(c), py(c)); auto put = [&](int &o) { o = o == -1 || o == p.net ? p.net : -2; }; if (d < C + TW / 2) put(own[1][c]); if (d < C + VD / 2) put(ownV[c]); if (!p.big && d < VD / 2 + .03) noVia[c] = 1; }
  vector<int> ord; for (size_t i = 0; i < M.size(); i++) if (M[i].pads.size() > 1 || M[i].plane) ord.push_back(i); auto span = [&](int a) { double x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (int p : M[a].pads) x0 = min(x0, P[p].x0), x1 = max(x1, P[p].x1), y0 = min(y0, P[p].y0), y1 = max(y1, P[p].y1); return M[a].plane * 1000 + x1 - x0 + y1 - y0; }; sort(ord.begin(), ord.end(), [&](int a, int b) { return span(a) < span(b); });
  int miss = 0, over = 0; bool stuck = false; vector<int> todo = ord;
  for (int r = 0; r < rounds; r++) {
    PRICE = min(40., .4 * pow(1.35, r)); miss = 0; for (int a : todo) { rip(M[a]); route(a); commit(M[a]); }
    over = 0; todo.clear(); vector<string> who; for (int a : ord) { bool hit = false; size_t want = M[a].plane ? M[a].pads.size() : M[a].pads.size() - 1; if (M[a].paths.size() < want) miss += want - M[a].paths.size(), hit = true;
      for (auto &p : M[a].paths) for (size_t k = 0; k < p.size(); k++) { int l = p[k] / N, c = p[k] % N; if (occT[l][c] > 1) { hit = true; over++; hist[l][c] += stuck ? 1.f : .15f; } if (k && p[k - 1] / N != l && occV[c] > 1) { hit = true; over++; histV[c] += stuck ? 2.f : .3f; } } if (hit) { todo.push_back(a); who.push_back(M[a].name); } }
    fprintf(stderr, "round %d  crossings %d  missing %d  nets %zu\n", r + 1, over, miss, todo.size()); if (todo.empty()) break; stuck = todo.size() < 5 && r > 15; if (r % 6 == 5 || (stuck && r % 2)) todo = ord; if (r > 8) shuffle(todo.begin(), todo.end(), rng);
    if (r == rounds - 1) for (auto &w : who) fprintf(stderr, "%s ", w.c_str()); }
  for (int a : ord) for (auto &p : M[a].paths) for (size_t k = 1, s = 0; k < p.size(); k++) { int l = p[k] / N; if (p[k - 1] / N != l) { printf("via %s %.3f %.3f\n", M[a].name.c_str(), px(p[k] % N), py(p[k] % N)); s = k; continue; }
    bool turn = k + 1 == p.size() || p[k + 1] / N != l || p[k + 1] - p[k] != p[k] - p[k - 1]; if (turn) { printf("%s %s %.3f %.3f %.3f %.3f\n", l ? "B.Cu" : "F.Cu", M[a].name.c_str(), px(p[s] % N), py(p[s] % N), px(p[k] % N), py(p[k] % N)); s = k; } }
  return over || miss; }
