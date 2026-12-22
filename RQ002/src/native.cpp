// Native caches, written the way a real key-value cache would hold its metadata. They
// answer two questions the simulator cannot: how much CPU time a request costs, and
// whether the bytes charged in docs/MEMORY.md are enough for a real data structure.
//
//   native <jobs.tsv> <core> <repeats>
//
// A job is: trace, limit, warm-up, budget, seed, policy, objects. `objects` is the peak
// number of residents, known from the simulator; tables are allocated for exactly that many.
// All caches share one design: packed entries, a chained hash index with one 32-bit bucket
// per object, 32-bit links, opaque 64-bit keys. Payload is not stored or copied.
//
// The rules and programs to compile come from native_rules.hpp in the build directory,
// written by rq2/native.py. Decisions equal those of the simulator with the same sampling
// seed. Three designs may differ slightly: S3-FIFO and programs with ghosts (approximate
// ghost table), GDSF and programs (order of equal priorities).
#include <sched.h>
#include <time.h>
#include <x86intrin.h>

#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <numeric>

#include "common.hpp"
#include "rule.hpp"

namespace rq {

std::size_t g_bytes = 0;  // bytes held by all tables of the cache under test

template <class T>
class Table {  // fixed array on the heap whose size is accounted for
 public:
  explicit Table(std::size_t n) : n_(n), p_(static_cast<T*>(std::malloc(std::max<std::size_t>(1, n) * sizeof(T)))) {
    RQ_CHECK(p_, "out of memory");
    std::memset(static_cast<void*>(p_), 0xFF, n * sizeof(T));  // NIL links; also touches the pages before timing
    g_bytes += n * sizeof(T);
  }
  ~Table() {
    std::free(p_);
    g_bytes -= n_ * sizeof(T);
  }
  Table(const Table&) = delete;
  Table& operator=(const Table&) = delete;
  T& operator[](std::size_t i) { return p_[i]; }
  const T& operator[](std::size_t i) const { return p_[i]; }

 private:
  std::size_t n_;
  T* p_;
};

#pragma pack(push, 4)
struct Core {
  u64 key;
  u32 size;   // the top bits hold a policy's flags
  u32 chain;  // next entry in the same hash bucket, or next free entry
};
#pragma pack(pop)
constexpr u32 FLAG = 0x80000000u, SIZE_MASK = 0x1FFFFFFFu;

// Entries plus hash index. 16 bytes per entry and 4 per bucket make the 20-byte base.
template <class E>
class Index {
 public:
  explicit Index(u32 capacity) : e(capacity), cap_(capacity), bucket_(capacity) {}
  u32 find(u64 key) const {
    u32 s = bucket_[bucket(key)];
    while (s != NIL && e[s].key != key) s = e[s].chain;
    return s;
  }
  void prefetch(u64 key) const { __builtin_prefetch(&bucket_[bucket(key)]); }
  void link(u32 s) {
    u32& b = bucket_[bucket(e[s].key)];
    e[s].chain = b;
    b = s;
  }
  void unlink(u32 s) { *pointer_to(s, e[s].key) = e[s].chain; }
  void relocated(u32 from, u32 to) { *pointer_to(from, e[to].key) = to; }  // entry was copied
  u32 capacity() const { return cap_; }
  Table<E> e;

 private:
  u32 bucket(u64 key) const { return static_cast<u32>((static_cast<unsigned __int128>(key * 0x9E3779B97F4A7C15ull) * cap_) >> 64); }
  u32* pointer_to(u32 s, u64 key) {
    u32* p = &bucket_[bucket(key)];
    while (*p != s) p = &e[*p].chain;
    return p;
  }
  u32 cap_;
  Table<u32> bucket_;
};

template <class E>
class Slots : public Index<E> {  // hands out entries; free ones are linked through `chain`
 public:
  using Index<E>::Index;
  u32 take(u64 key, u32 size) {
    u32 s = free_;
    if (s != NIL) {
      free_ = this->e[s].chain;
    } else {
      s = used_++;
      RQ_CHECK(s < this->capacity(), "more residents than planned");
    }
    this->e[s].key = key;
    this->e[s].size = size;
    this->link(s);
    return s;
  }
  void give(u32 s) {
    this->unlink(s);
    this->e[s].chain = free_;
    free_ = s;
  }

 private:
  u32 free_ = NIL, used_ = 0;
};

// ---------------------------------------------------------------- queues
#pragma pack(push, 4)
struct Linked1 : Core { u32 next; };        // towards the head
struct Linked2 : Core { u32 prev, next; };  // prev: towards the head
#pragma pack(pop)

struct Queue1 {  // FIFO queue with one link per entry
  u32 head = NIL, tail = NIL;
  template <class I> void push(I& ix, u32 s) {
    ix.e[s].next = NIL;
    if (head != NIL) ix.e[head].next = s; else tail = s;
    head = s;
  }
  template <class I> u32 pop(I& ix) {
    const u32 s = tail;
    tail = ix.e[s].next;
    if (tail == NIL) head = NIL;
    return s;
  }
};

struct Queue2 {
  u32 head = NIL, tail = NIL;
  template <class I> void push(I& ix, u32 s) {
    ix.e[s].prev = NIL;
    ix.e[s].next = head;
    if (head != NIL) ix.e[head].prev = s; else tail = s;
    head = s;
  }
  template <class I> void remove(I& ix, u32 s) {
    const u32 a = ix.e[s].prev, b = ix.e[s].next;
    if (a != NIL) ix.e[a].next = b; else head = b;
    if (b != NIL) ix.e[b].prev = a; else tail = a;
  }
};

struct ProgramFeatures {
  double now, clock, prev, hits, size, gap, res, hit, past, away;
};

struct Setup {
  u64 capacity;  // budget minus the header
  u32 objects;
  u64 seed;
};

template <u32 R>
struct Budget {  // bytes in use, charged as in docs/MEMORY.md
  u64 cap, used = 0;
  bool fits(u32 size) const { return used + size + R <= cap; }
  bool possible(u32 size) const { return u64(size) + R <= cap; }
  void add(u32 size) { used += size + R; }
  void sub(u32 size) { used -= size + R; }
};

template <bool SECOND_CHANCE>
class FifoCache {  // FIFO and CLOCK
 public:
  explicit FifoCache(const Setup& s) : ix_(s.objects), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    if (const u32 s = ix_.find(key); s != NIL) {
      if constexpr (SECOND_CHANCE) ix_.e[s].size |= FLAG;
      return true;
    }
    if (!b_.possible(size)) return false;
    while (!b_.fits(size)) {
      const u32 s = q_.pop(ix_);
      if (SECOND_CHANCE && (ix_.e[s].size & FLAG)) {
        ix_.e[s].size &= ~FLAG;
        q_.push(ix_, s);
        continue;
      }
      b_.sub(ix_.e[s].size);
      ix_.give(s);
    }
    b_.add(size);
    q_.push(ix_, ix_.take(key, size));
    return false;
  }

 private:
  Slots<Linked1> ix_;
  Queue1 q_;
  Budget<20> b_;
};

class LruCache {
 public:
  explicit LruCache(const Setup& s) : ix_(s.objects), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    if (const u32 s = ix_.find(key); s != NIL) {
      if (q_.head != s) {
        q_.remove(ix_, s);
        q_.push(ix_, s);
      }
      return true;
    }
    if (!b_.possible(size)) return false;
    while (!b_.fits(size)) {
      const u32 s = q_.tail;
      q_.remove(ix_, s);
      b_.sub(ix_.e[s].size);
      ix_.give(s);
    }
    b_.add(size);
    q_.push(ix_, ix_.take(key, size));
    return false;
  }

 private:
  Slots<Linked2> ix_;
  Queue2 q_;
  Budget<28> b_;
};

class SieveCache {
 public:
  explicit SieveCache(const Setup& s) : ix_(s.objects), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    if (const u32 s = ix_.find(key); s != NIL) {
      ix_.e[s].size |= FLAG;
      return true;
    }
    if (!b_.possible(size)) return false;
    while (!b_.fits(size)) {
      u32 s = hand_ == NIL ? q_.tail : hand_;
      while (ix_.e[s].size & FLAG) {
        ix_.e[s].size &= ~FLAG;
        s = ix_.e[s].prev == NIL ? q_.tail : ix_.e[s].prev;
      }
      hand_ = ix_.e[s].prev;
      q_.remove(ix_, s);
      b_.sub(ix_.e[s].size);
      ix_.give(s);
    }
    b_.add(size);
    q_.push(ix_, ix_.take(key, size));
    return false;
  }

 private:
  Slots<Linked2> ix_;
  Queue2 q_;
  u32 hand_ = NIL;
  Budget<28> b_;
};

// S3-FIFO with the ghost table its authors describe: 4-byte fingerprints and 4-byte
// insertion stamps in buckets of eight, no ghost queue. The stamp counts bytes inserted
// into the ghost queue so far, in units of 64. Not identical to the simulator's exact
// ghost queue, so miss counts may differ slightly.
class S3FifoCache {
  static constexpr u32 COUNT_SHIFT = 29, COUNT_ONE = 1u << COUNT_SHIFT, IN_MAIN = 0x80000000u;

 public:
  explicit S3FifoCache(const Setup& s) : ix_(s.objects), cap_(s.capacity), buckets_(s.objects / 8 + 1), ghost_(std::size_t(buckets_) * 8) {
    capS_ = cap_ / 10;
    capM_ = cap_ - capS_;
    capQ_ = cap_ * 9 / 10;
  }
  bool access(u64 key, u32 size) {
    if (const u32 s = ix_.find(key); s != NIL) {
      u32& v = ix_.e[s].size;
      if (((v >> COUNT_SHIFT) & 3) < 3) v += COUNT_ONE;
      return true;
    }
    const u32 f = size + 20;
    if (f > cap_) return false;
    const bool ghost_hit = forget(key);
    while (bytes_[0] + bytes_[1] + f + 8 * ghosts_ > cap_) {
      full_ = true;
      if (bytes_[1] > capM_ || q_[0].tail == NIL) evict_main(); else evict_small();
    }
    const bool to_main = ghost_hit || (!full_ && bytes_[0] >= capS_);
    const u32 s = ix_.take(key, size | (to_main ? IN_MAIN : 0));
    q_[to_main].push(ix_, s);
    bytes_[to_main] += f;
    return false;
  }

 private:
  struct Ghost { u32 print, stamp; };
  static u32 fingerprint(u64 key) { return static_cast<u32>(key >> 32) | 1u; }
  Ghost* bucket(u64 key) { return &ghost_[std::size_t((key & 0xFFFFFFFFu) * u64(buckets_) >> 32) * 8]; }
  bool live(const Ghost& g) const { return g.print != NIL && u64(clock_ - g.stamp) * 64 <= capQ_; }
  bool forget(u64 key) {
    Ghost* g = bucket(key);
    for (int i = 0; i < 8; ++i)
      if (g[i].print == fingerprint(key)) {
        const bool ok = live(g[i]);
        g[i].print = NIL;
        --ghosts_;
        return ok;
      }
    return false;
  }
  void remember(u64 key, u32 f) {
    inserted_ += f;
    clock_ = static_cast<u32>(inserted_ / 64);
    Ghost* g = bucket(key);
    int slot = 0;
    for (int i = 0; i < 8; ++i) {
      if (g[i].print != NIL && !live(g[i])) {
        g[i].print = NIL;
        --ghosts_;
      }
      if (g[i].print == NIL) slot = i;
      else if (g[slot].print != NIL && g[i].stamp < g[slot].stamp) slot = i;
    }
    ghosts_ += g[slot].print == NIL;
    g[slot] = {fingerprint(key), clock_};
  }
  void evict_small() {
    while (q_[0].tail != NIL) {
      const u32 s = q_[0].pop(ix_);
      const u32 v = ix_.e[s].size, f = (v & SIZE_MASK) + 20;
      bytes_[0] -= f;
      if (((v >> COUNT_SHIFT) & 3) >= 2) {
        ix_.e[s].size = (v & SIZE_MASK) | IN_MAIN;
        q_[1].push(ix_, s);
        bytes_[1] += f;
      } else {
        remember(ix_.e[s].key, f);
        ix_.give(s);
        return;
      }
    }
  }
  void evict_main() {
    while (q_[1].tail != NIL) {
      const u32 s = q_[1].pop(ix_);
      const u32 v = ix_.e[s].size, c = (v >> COUNT_SHIFT) & 3, f = (v & SIZE_MASK) + 20;
      if (c) {
        ix_.e[s].size = v - COUNT_ONE;
        q_[1].push(ix_, s);
      } else {
        bytes_[1] -= f;
        ix_.give(s);
        return;
      }
    }
  }
  Slots<Linked1> ix_;
  Queue1 q_[2];
  u64 bytes_[2] = {0, 0}, cap_, capS_, capM_, capQ_, inserted_ = 0, ghosts_ = 0;
  u32 buckets_, clock_ = 0;
  Table<Ghost> ghost_;
  bool full_ = false;
};

// ---------------------------------------------------------------- GDSF
template <class E>
class Heap {  // binary min-heap over entries with `prio` and `pos`; 4 bytes per entry
 public:
  Heap(Slots<E>& ix, u32 capacity) : ix_(ix), h_(capacity) {}
  bool empty() const { return n_ == 0; }
  u32 size() const { return n_; }
  u32 top() const { return h_[0]; }
  void push(u32 s) { up(n_++, s); }
  void pop() {
    const u32 last = h_[--n_];
    if (n_) down(0, last);
  }
  void raised(u32 s) { down(ix_.e[s].pos, s); }
  void changed(u32 s) {
    const u32 i = ix_.e[s].pos;
    if (i && ix_.e[s].prio < ix_.e[h_[(i - 1) / 2]].prio) up(i, s); else down(i, s);
  }

 private:
  void put(u32 i, u32 s) {
    h_[i] = s;
    ix_.e[s].pos = i;
  }
  void up(u32 i, u32 s) {
    const double p = ix_.e[s].prio;
    while (i) {
      const u32 q = (i - 1) / 2, t = h_[q];
      if (!(p < ix_.e[t].prio)) break;
      put(i, t);
      i = q;
    }
    put(i, s);
  }
  void down(u32 i, u32 s) {
    const double p = ix_.e[s].prio;
    for (;;) {
      u32 c = 2 * i + 1;
      if (c >= n_) break;
      if (c + 1 < n_ && ix_.e[h_[c + 1]].prio < ix_.e[h_[c]].prio) ++c;
      const u32 t = h_[c];
      if (!(ix_.e[t].prio < p)) break;
      put(i, t);
      i = c;
    }
    put(i, s);
  }
  Slots<E>& ix_;
  Table<u32> h_;
  u32 n_ = 0;
};

#pragma pack(push, 4)
struct Ranked : Core {
  u32 count, pos;
  double prio;
};
#pragma pack(pop)

template <bool FOOTPRINT>
class GdsfCache {  // 32-byte entries, 4-byte bucket, 4-byte heap slot
 public:
  explicit GdsfCache(const Setup& s) : ix_(s.objects), heap_(ix_, s.objects), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    if (const u32 s = ix_.find(key); s != NIL) {
      Ranked& e = ix_.e[s];
      ++e.count;
      e.prio = priority(e);
      heap_.raised(s);  // a hit never lowers a priority
      return true;
    }
    if (!b_.possible(size)) return false;
    while (!b_.fits(size)) {
      const u32 s = heap_.top();
      L_ = ix_.e[s].prio;
      heap_.pop();
      b_.sub(ix_.e[s].size);
      ix_.give(s);
    }
    b_.add(size);
    const u32 s = ix_.take(key, size);
    Ranked& e = ix_.e[s];
    e.count = 1;
    e.prio = priority(e);
    heap_.push(s);
    return false;
  }

 private:
  double priority(const Ranked& e) const { return L_ + double(e.count) * 1.0e6 / double(e.size + (FOOTPRINT ? 40 : 0)); }
  Slots<Ranked> ix_;
  Heap<Ranked> heap_;
  double L_ = 0.0;
  Budget<40> b_;
};

// ---------------------------------------------------------------- sampled rules
#pragma pack(push, 4)
template <bool ON, int TAG> struct Field {
  u32 v;
  u32 get() const { return v; }
  void set(u32 x) { v = x; }
};
template <int TAG> struct Field<false, TAG> {
  u32 get() const { return 0; }
  void set(u32) {}
};
template <class P>
struct Prioritised : Core, Field<P::COUNT, 0>, Field<P::LAST, 1>, Field<P::INS, 2> {
  using Count = Field<P::COUNT, 0>;
  using Last = Field<P::LAST, 1>;
  using Ins = Field<P::INS, 2>;
  u32 pos;
  double prio;
};
template <class Rule>
struct Sampled : Core, Field<Rule::LAST, 0>, Field<Rule::INS, 1>, Field<Rule::HITS, 2>, Field<Rule::GAP, 3> {
  using Last = Field<Rule::LAST, 0>;
  using Ins = Field<Rule::INS, 1>;
  using Hits = Field<Rule::HITS, 2>;
  using Gap = Field<Rule::GAP, 3>;
};
#pragma pack(pop)

template <class Rule>
class SampledCache {
  using E = Sampled<Rule>;
  static constexpr u32 R = 20 + 4 * (Rule::LAST + Rule::INS + Rule::HITS + Rule::GAP);
  static_assert(sizeof(E) + 4 == R, "the entry must be as large as its charge");

 public:
  explicit SampledCache(const Setup& s) : ix_(s.objects), rng_(s.seed), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    ++now_;
    if (const u32 s = ix_.find(key); s != NIL) {
      E& e = ix_.e[s];
      if constexpr (Rule::GAP) e.E::Gap::set(now_ - e.E::Last::get());
      if constexpr (Rule::LAST) e.E::Last::set(now_);
      if constexpr (Rule::HITS) e.E::Hits::set(e.E::Hits::get() + 1);
      return true;
    }
    if (!b_.possible(size)) return false;
    if (b_.fits(size)) {
      RQ_CHECK(n_ < ix_.capacity(), "more residents than planned");
      put(n_++, key, size);
      return false;
    }
    for (;;) {
      const u32 s = victim();
      b_.sub(ix_.e[s].size);
      ix_.unlink(s);
      if (b_.fits(size)) {
        put(s, key, size);
        return false;
      }
      if (const u32 last = --n_; s != last) {
        ix_.e[s] = ix_.e[last];
        ix_.relocated(last, s);
      }
    }
  }

 private:
  void put(u32 s, u64 key, u32 size) {
    E& e = ix_.e[s];
    e.key = key;
    e.size = size;
    e.E::Last::set(now_);
    e.E::Ins::set(now_);
    e.E::Hits::set(0);
    e.E::Gap::set(0);
    ix_.link(s);
    b_.add(size);
  }
  u32 victim() {
    u32 slot[LANES], m = 0;
    if (n_ <= LANES) {
      for (; m < n_; ++m) slot[m] = m;
    } else {
      while (m < LANES) {
        const u32 j = rng_.draw(n_);
        bool dup = false;
        for (u32 q = 0; q < m; ++q) dup |= slot[q] == j;
        if (dup) continue;
        __builtin_prefetch(&ix_.e[j]);
        slot[m++] = j;
      }
    }
    alignas(64) double a[N_FEATURES][LANES] = {};
    for (u32 q = 0; q < m; ++q) {
      const E& e = ix_.e[slot[q]];
      const double age = double(now_ - e.E::Last::get());
      if constexpr (Rule::LAST) a[AGE][q] = age;
      if constexpr (Rule::INS) a[RES][q] = double(now_ - e.E::Ins::get());
      if constexpr (Rule::HITS) a[HITS][q] = double(e.E::Hits::get());
      a[SIZE][q] = double(e.size);
      // Without a hit counter "never hit" is recognised by a gap of zero, which no hit leaves behind.
      if constexpr (Rule::GAP) a[GAP][q] = e.E::Gap::get() ? double(e.E::Gap::get()) : age;
    }
    vd f[N_FEATURES];
    std::memcpy(f, a, sizeof(a));
    alignas(64) double score[LANES];
    const vd v = Rule::score(f);
    std::memcpy(score, &v, sizeof(score));
    u32 best = 0;
    double top = -std::numeric_limits<double>::infinity();
    for (u32 q = 0; q < m; ++q) {
      const bool better = score[q] > top;
      top = better ? score[q] : top;
      best = better ? q : best;
    }
    return slot[best];
  }
  Index<E> ix_;
  Rng rng_;
  u32 n_ = 0, now_ = 0;
  Budget<R> b_;
};

// ---------------------------------------------------------------- priority programs (docs/EXTENSION.md)
// Evicted keys live in a hash table with buckets of eight. A new one takes the place of the
// oldest in its bucket, so the table holds roughly the last `GHOSTS` evictions per resident.
template <class P>
class ProgramCache {
  using E = Prioritised<P>;
  static constexpr u32 R = 36 + 4 * (P::COUNT + P::LAST + P::INS);
  static_assert(sizeof(E) + 8 == R, "the entry must be as large as its charge");
  static constexpr bool REMEMBERS = P::GHOSTS > 0;

 public:
  explicit ProgramCache(const Setup& s)
      : ix_(s.objects), heap_(ix_, s.objects), buckets_(REMEMBERS ? u32(P::GHOSTS * s.objects / 8) + 1 : 0),
        ghost_(std::size_t(buckets_) * 8), b_{s.capacity} {}
  bool access(u64 key, u32 size) {
    ++now_;
    if (const u32 s = ix_.find(key); s != NIL) {
      E& e = ix_.e[s];
      if constexpr (P::COUNT) e.E::Count::set(e.E::Count::get() + 1);
      rank(e, now_ - e.E::Last::get(), true, 0, 0, e.prio);
      if constexpr (P::LAST) e.E::Last::set(now_);
      heap_.changed(s);
      return true;
    }
    if (!b_.possible(size)) return false;
    u32 past = 0, away = 0;
    if constexpr (REMEMBERS) recall(key, past, away);
    while (!b_.fits(size + 8 * ghosts_)) {
      if (heap_.empty()) {  // only ghosts are left
        std::memset(static_cast<void*>(&ghost_[0]), 0xFF, std::size_t(buckets_) * 8 * sizeof(Ghost));
        ghosts_ = 0;
      } else {
        evict();
      }
    }
    b_.add(size);
    const u32 s = ix_.take(key, size);
    E& e = ix_.e[s];
    e.E::Count::set(0);
    e.E::Ins::set(now_);
    const double first = P::start(features(e, away ? away : now_, false, past, away, clock_));
    if constexpr (P::COUNT) e.E::Count::set(first > 0 ? u32(std::min(first, 255.0)) : 0);
    rank(e, away ? away : now_, false, past, away, clock_);
    if constexpr (P::LAST) e.E::Last::set(now_);
    heap_.push(s);
    return false;
  }

 private:
  struct Ghost { u32 time, tag; };  // tag: 24 bits of the key, 8 bits of the counter
  ProgramFeatures features(const E& e, u32 gap, bool hit, u32 past, u32 away, double prev) const {
    return {double(now_), clock_, prev, double(e.E::Count::get()), double(e.size), double(gap),
            double(now_ - e.E::Ins::get()), double(hit), double(past), double(away)};
  }
  void rank(E& e, u32 gap, bool hit, u32 past, u32 away, double prev) {
    const double p = P::priority(features(e, gap, hit, past, away, prev));
    e.prio = std::isnan(p) ? -std::numeric_limits<double>::infinity() : p;
  }
  void evict() {
    for (;;) {
      const u32 s = heap_.top();
      E& e = ix_.e[s];
      if constexpr (P::RENEWS)
        if (const u32 n = e.E::Count::get()) {
          const u32 gap = now_ - e.E::Last::get();
          if (const double c = P::renew(features(e, gap, false, 0, 0, e.prio)); c >= 0) {
            e.E::Count::set(u32(std::min(c, double(n - 1))));
            rank(e, gap, false, 0, 0, e.prio);
            heap_.changed(s);
            continue;
          }
        }
      if (std::isfinite(e.prio)) clock_ = e.prio;
      heap_.pop();
      b_.sub(e.size);
      if constexpr (REMEMBERS) remember(e.key, e.E::Count::get());
      ix_.give(s);
      return;
    }
  }
  Ghost* bucket(u64 key) { return &ghost_[std::size_t((key & 0xFFFFFFFFu) * u64(buckets_) >> 32) * 8]; }
  void recall(u64 key, u32& past, u32& away) {
    Ghost* g = bucket(key);
    for (int i = 0; i < 8; ++i)
      if (g[i].time != NIL && g[i].tag >> 8 == key >> 40) {
        past = g[i].tag & 255;
        away = now_ - g[i].time;
        g[i].time = NIL;
        --ghosts_;
        return;
      }
  }
  void remember(u64 key, u32 count) {
    Ghost* g = bucket(key);
    int slot = 0;
    for (int i = 0; i < 8 && g[slot].time != NIL; ++i)
      if (g[i].time == NIL || g[i].time < g[slot].time) slot = i;
    ghosts_ += g[slot].time == NIL;
    g[slot] = {now_, u32(key >> 40) << 8 | std::min(count, 255u)};
  }
  Slots<E> ix_;
  Heap<E> heap_;
  u32 buckets_, ghosts_ = 0, now_ = 0;
  Table<Ghost> ghost_;
  double clock_ = 0.0;
  Budget<R> b_;
};

inline vd quotient(vd a, vd b) { return a / Program::pick(b == Program::splat(0.0), Program::splat(1.0), b); }
inline double quotient(double a, double b) { return b == 0.0 ? a : a / b; }
#include "native_rules.hpp"

// ---------------------------------------------------------------- measuring
struct Request {
  u64 key;
  u32 size;
};

struct Job {
  std::string trace, policy;
  u64 limit, warmup, budget, seed;
  u32 objects;
};

inline double cpu_seconds() {
  timespec ts;
  clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts);
  return double(ts.tv_sec) + 1e-9 * double(ts.tv_nsec);
}

inline u64 ticks() {
  unsigned aux;
  return __rdtscp(&aux);
}

double ticks_per_ns() {
  static const double value = [] {
    timespec a, b;
    clock_gettime(CLOCK_MONOTONIC_RAW, &a);
    const u64 t0 = ticks();
    double ns = 0;
    do {
      clock_gettime(CLOCK_MONOTONIC_RAW, &b);
      ns = 1e9 * double(b.tv_sec - a.tv_sec) + double(b.tv_nsec - a.tv_nsec);
    } while (ns < 5e7);
    return double(ticks() - t0) / ns;
  }();
  return value;
}

template <class Cache>
void measure(const std::vector<Request>& req, const Job& j, int repeat) {
  const Setup setup{j.budget - FIXED_BYTES, j.objects, j.seed};
  // 1. Throughput: no timer inside the loop.
  u64 misses = 0;
  double ns = 0;
  std::size_t bytes = 0;
  {
    Cache c(setup);
    bytes = g_bytes;
    for (u64 i = 0; i < j.warmup; ++i) c.access(req[i].key, req[i].size);
    const double t0 = cpu_seconds();
    for (u64 i = j.warmup; i < req.size(); ++i) misses += !c.access(req[i].key, req[i].size);
    ns = 1e9 * (cpu_seconds() - t0) / double(req.size() - j.warmup);
  }
  // 2. Latency: a time stamp around every request, in a histogram of 1 tick up to 64K ticks.
  std::vector<u32> hist(1u << 16, 0);
  u64 longest = 0;
  {
    Cache c(setup);
    for (u64 i = 0; i < j.warmup; ++i) c.access(req[i].key, req[i].size);
    for (u64 i = j.warmup; i < req.size(); ++i) {
      const u64 a = ticks();
      c.access(req[i].key, req[i].size);
      const u64 d = ticks() - a;
      ++hist[std::min<u64>(d, hist.size() - 1)];
      longest = std::max(longest, d);
    }
  }
  const double total = double(req.size() - j.warmup), scale = 1.0 / ticks_per_ns();
  const auto quantile = [&](double q) {
    double seen = 0;
    for (std::size_t t = 0; t < hist.size(); ++t)
      if ((seen += hist[t]) >= q * total) return double(t) * scale;
    return double(hist.size()) * scale;
  };
  std::printf("%s\t%llu\t%s\t%d\t%.3f\t%.1f\t%.1f\t%.1f\t%.1f\t%.1f\t%llu\t%zu\t%u\n", j.trace.c_str(),
              (unsigned long long)j.budget, j.policy.c_str(), repeat, ns, quantile(0.5), quantile(0.99), quantile(0.999),
              quantile(0.9999), double(longest) * scale, (unsigned long long)misses, bytes, j.objects);
  std::fflush(stdout);
}

using Runner = void (*)(const std::vector<Request>&, const Job&, int);
std::map<std::string, Runner> runners() {
  std::map<std::string, Runner> m = {
      {"FIFO", measure<FifoCache<false>>}, {"CLOCK", measure<FifoCache<true>>},
      {"LRU", measure<LruCache>},          {"SIEVE", measure<SieveCache>},
      {"S3-FIFO", measure<S3FifoCache>},   {"GDSF", measure<GdsfCache<false>>},
      {"GDSF-footprint", measure<GdsfCache<true>>}};
#define ADD_RULE(NAME, TYPE) m[NAME] = measure<SampledCache<TYPE>>;
  NATIVE_RULES(ADD_RULE)
#define ADD_PROGRAM(NAME, TYPE) m[NAME] = measure<ProgramCache<TYPE>>;
  NATIVE_PROGRAMS(ADD_PROGRAM)
  return m;
}

}  // namespace rq

int main(int argc, char** argv) {
  using namespace rq;
  RQ_CHECK(argc == 4, "usage: native <jobs.tsv> <core> <repeats>");
  cpu_set_t set;
  CPU_ZERO(&set);
  CPU_SET(std::atoi(argv[2]), &set);
  RQ_CHECK(sched_setaffinity(0, sizeof set, &set) == 0, "cannot pin to core %s", argv[2]);
  std::vector<Job> jobs;
  std::ifstream in(argv[1]);
  Job j;
  while (in >> j.trace >> j.limit >> j.warmup >> j.budget >> j.seed >> j.objects && std::getline(in >> std::ws, j.policy)) jobs.push_back(j);
  RQ_CHECK(!jobs.empty(), "no jobs in %s", argv[1]);
  const auto run = runners();
  std::string loaded;
  std::vector<Request> req;
  // Repeats are the outer loop, so slow phases of the machine spread over all policies.
  const int repeats = std::atoi(argv[3]);
  std::map<std::string, std::vector<const Job*>> by_trace;
  for (const Job& x : jobs) by_trace[x.trace].push_back(&x);
  for (auto& [path, list] : by_trace) {
    const Trace tr(path);
    const u64 n = list[0]->limit ? std::min(list[0]->limit, tr.n) : tr.n;
    req.resize(n);
    for (u64 i = 0; i < n; ++i) req[i] = {Rng(tr.req[i].id).next(), tr.req[i].size};  // opaque keys
    for (int r = 0; r < repeats; ++r)
      for (std::size_t k = 0; k < list.size(); ++k) {
        const Job& x = *list[(k + std::size_t(r) * 7) % list.size()];  // another order every time
        const auto f = run.find(x.policy);
        RQ_CHECK(f != run.end(), "unknown policy '%s'", x.policy.c_str());
        f->second(req, x, r);
      }
  }
  return 0;
}
