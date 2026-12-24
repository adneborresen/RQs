// A second replay of LRU, GDSF, GDSP, the frozen program of the extension and its control, fast enough for the real logs.
// An AI reviewer wrote it from docs/SIMULATOR_SPEC.md, docs/EXTENSION.md, docs/MEMORY.md and the formula in the README to
// refute the third test. It shares no code with src/. Afterwards names and layout were changed, and one error was repaired: sums of
// size and bookkeeping were taken in 32 bits, which wrapped around for the objects of 4,294,967,295 bytes in the Meta CDN logs.
// The control was added last.
//
//   second_simulator <trace.rqt> <lengths.rqt or -> <operations or -> <warm-up> <bytes per remembered object> <policies, any of GPSLC> <budget>...
//
// Prints for every policy and budget: name, budget, misses, missed bytes, requests, bytes.
// With a second file, which holds the length of every single request, a request longer than the cached copy is a miss and
// replaces the copy. Without it an object keeps the size of its first request, as in the tests.
// With a third file, which has a letter for every request, the same four counts follow once more for the requests with the letter r,
// the reads. The cache treats all requests alike.
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
using namespace std;
typedef uint32_t u32;
typedef uint64_t u64;

struct Request { u32 id, size; };  // bytes are added up in 64 bits

static vector<Request> load(const char* path, u32& ids) {
  FILE* f = fopen(path, "rb");
  if (!f) { perror(path); exit(1); }
  char h[32];
  if (fread(h, 1, 32, f) != 32 || memcmp(h, "RQT1", 4)) { fprintf(stderr, "bad header %s\n", path); exit(1); }
  u64 n;
  memcpy(&ids, h + 4, 4);
  memcpy(&n, h + 8, 8);
  vector<Request> v(n);
  if (fread(v.data(), 8, n, f) != n) { fprintf(stderr, "%s is too short\n", path); exit(1); }
  fclose(f);
  return v;
}

struct Key {
  double p; u64 s;
  bool operator<(const Key& o) const { return p < o.p || (p == o.p && s < o.s); }
};

struct Heap {  // the smallest key on top; four children per node; finds an object by its number
  vector<u32> h, pos;
  vector<Key> k;
  explicit Heap(u32 n) : pos(n, ~0u), k(n) {}
  bool has(u32 x) const { return pos[x] != ~0u; }
  u32 top() const { return h[0]; }
  void up(u32 i) {
    u32 x = h[i];
    while (i) {
      u32 q = (i - 1) / 4;
      if (!(k[x] < k[h[q]])) break;
      h[i] = h[q]; pos[h[i]] = i; i = q;
    }
    h[i] = x; pos[x] = i;
  }
  void down(u32 i) {
    u32 x = h[i], n = h.size();
    for (;;) {
      u32 c = 4 * i + 1, b = ~0u;
      for (u32 j = c; j < c + 4 && j < n; ++j) if (b == ~0u || k[h[j]] < k[h[b]]) b = j;
      if (b == ~0u || !(k[h[b]] < k[x])) break;
      h[i] = h[b]; pos[h[i]] = i; i = b;
    }
    h[i] = x; pos[x] = i;
  }
  void set(u32 x, Key y) {
    k[x] = y;
    if (!has(x)) { h.push_back(x); pos[x] = h.size() - 1; up(pos[x]); }
    else { up(pos[x]); down(pos[x]); }
  }
  void del(u32 x) {
    u32 i = pos[x], l = h.back();
    h.pop_back(); pos[x] = ~0u;
    if (l != x) { h[i] = l; pos[l] = i; up(i); down(pos[l]); }
  }
};

enum { GDSF, PROGRAM, GDSP, LRU, CONTROL };
struct Out {
  u64 misses = 0, missed_bytes = 0, requests = 0, bytes = 0;
  void add(u32 size, bool miss) { ++requests; bytes += size; if (miss) { ++misses; missed_bytes += size; } }
};

static pair<Out, Out> run(int policy, const vector<Request>& t, u32 ids, const vector<Request>* length, const string& operations, u64 warmup, u64 budget, u32 per_ghost) {
  const u32 per_object[] = {40, 40, 44, 28, 40};
  const u64 r = per_object[policy];
  const double ratio = policy == PROGRAM ? 1.5 : policy == GDSP || policy == CONTROL ? 1.0 : 0.0;
  const u64 g = ratio > 0 ? per_ghost : 0;
  const u64 room = budget - 64;
  Heap H(ids);
  vector<double> count(ids, 0), old_count(ids, 0);
  vector<u32> size(ids, 0), last(ids, 0), left(ids, 0);  // left: when the object was evicted, 0 if it is not remembered
  deque<pair<u32, u32>> ghosts;  // object and time, oldest first; entries that no longer hold are skipped
  u64 remembered = 0, used = 0, residents = 0, seq = 0;
  double L = 0;
  Out all, reads;

  auto value = [&](u32 x) {
    double s = size[x], c = count[x];
    if (policy == GDSF) return L + c * 1e6 / s;
    if (policy == PROGRAM) return L + (c > 0 ? c * 25 / (c + 25) + 1 : 0.5) * 1e6 / (s + 40);
    if (policy == GDSP) return L + 1e6 * c / (s + 40);
    if (policy == CONTROL) return L + min(c + 0.5, 16.0) * 1e6 / (s + 40);
    return 0.0;
  };
  auto forget = [&]() {
    for (;;) {
      auto [x, w] = ghosts.front();
      ghosts.pop_front();
      if (left[x] == w) { left[x] = 0; --remembered; return; }
    }
  };
  auto evict = [&](u32 now) {
    u32 v = H.top();
    if (policy != LRU) L = H.k[v].p;
    H.del(v); used -= size[v] + r; --residents;
    if (ratio > 0) {
      left[v] = now; old_count[v] = policy == GDSP ? count[v] : min(count[v], 255.0);
      ghosts.push_back({v, now}); ++remembered;
      while ((double)remembered > ratio * (double)residents) forget();
    }
  };
  auto make_room = [&](u64 bytes, u32 now) {
    while (used + g * remembered + bytes > room) { if (H.h.empty()) forget(); else evict(now); }
  };

  for (u64 i = 0; i < t.size(); ++i) {
    const u32 x = t[i].id, now = i + 1, want = length ? (*length)[i].size : t[i].size;
    bool miss = false;
    if (H.has(x)) {
      if (length && want > size[x]) {  // the cached copy is too short; if the longer one does not fit at all, the old copy stays
        miss = true;
        if (want + r <= room) {
          H.del(x); used -= size[x] + r; --residents;
          make_room(want + r, now);
          size[x] = want; used += want + r; ++residents;
        }
      }
      count[x] = policy == GDSP ? count[x] * exp2(-(double)(now - last[x]) / 300000.0) + 1 : count[x] + 1;
      const double p = value(x);
      if (policy == LRU) H.set(x, {(double)now, now});
      else if (policy == GDSF) H.set(x, {p, now});
      else if (policy == GDSP || !H.has(x) || p != H.k[x].p) H.set(x, {p, ++seq});
      last[x] = now;
    } else {
      miss = true;
      if (want + r <= room) {
        double past = 0, away = 0;
        if (left[x]) { past = old_count[x]; away = now - left[x]; left[x] = 0; --remembered; }
        make_room(want + r, now);
        size[x] = want; used += want + r; ++residents;
        if (policy == GDSF) count[x] = 1;
        if (policy == LRU) count[x] = 0;
        if (policy == GDSP) count[x] = away > 0 ? past * exp2(-(double)(now - last[x]) / 300000.0) + 1 : 1.0 / 3;
        if (policy == CONTROL) count[x] = away > 0 ? floor(past / 2 + 2) : 0;
        if (policy == PROGRAM) {
          const double start = past / 2 + (away > 0 ? 1.0 : 0.0) * 6 / (1 + away * L / (double)now * ((double)want + 40) / 1e6);
          count[x] = min(floor(max(start, 0.0)), 255.0);
        }
        if (policy == LRU) H.set(x, {(double)now, now});
        else if (policy == GDSF) H.set(x, {value(x), now});
        else H.set(x, {value(x), ++seq});
        last[x] = now;
      }
    }
    if (used + g * remembered > room) { fprintf(stderr, "over budget\n"); exit(1); }
    if (i >= warmup) { all.add(want, miss); if (!operations.empty() && operations[i] == 'r') reads.add(want, miss); }
  }
  return {all, reads};
}

static void print(const Out& o) {
  printf("\t%llu\t%llu\t%llu\t%llu", (unsigned long long)o.misses, (unsigned long long)o.missed_bytes, (unsigned long long)o.requests, (unsigned long long)o.bytes);
}

int main(int argc, char** argv) {
  if (argc < 8) { fprintf(stderr, "see the top of tests/second_simulator.cpp\n"); return 2; }
  u32 ids, unused;
  const vector<Request> t = load(argv[1], ids);
  const bool two = strcmp(argv[2], "-") != 0;
  const vector<Request> lengths = two ? load(argv[2], unused) : vector<Request>();
  if (two && lengths.size() != t.size()) { fprintf(stderr, "the two files differ in length\n"); return 1; }
  string operations;
  if (strcmp(argv[3], "-")) {
    ifstream f(argv[3], ios::binary);
    operations.assign(istreambuf_iterator<char>(f), {});
    if (operations.size() != t.size()) { fprintf(stderr, "not one operation per request\n"); return 1; }
  }
  const u64 warmup = strtoull(argv[4], nullptr, 10);
  const u32 per_ghost = atoi(argv[5]);
  const string policies = argv[6];
  const char* names[] = {"GDSF", "program", "GDSP", "LRU", "control"};
  for (int p = 0; p < 5; ++p)
    if (policies.find("GPSLC"[p]) != string::npos)
      for (int j = 7; j < argc; ++j) {
        const auto [all, reads] = run(p, t, ids, two ? &lengths : nullptr, operations, warmup, strtoull(argv[j], nullptr, 10), per_ghost);
        printf("%s\t%s", names[p], argv[j]);
        print(all);
        if (!operations.empty()) print(reads);
        printf("\n");
      }
}
