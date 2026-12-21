// Eviction policies. Semantics: docs/SIMULATOR_SPEC.md. Byte charges: docs/MEMORY.md.
//
// Interface used by simulate():
//   bool hit(id, t)                 lookup; updates state when resident
//   void miss(id, size, t, ledger)  make room and admit (the object is known to fit)
//   u64  ghosts()                   number of remembered evicted keys
//   Costs costs()                   bytes per resident and per ghost
#pragma once
#ifdef __AVX512F__
#include <immintrin.h>
#endif

#include "common.hpp"
#include "rule.hpp"

namespace rq {

// ---------------------------------------------------------------- lists
struct Node {
  u32 id, size, prev, next, count, tag;
};

class Pool {
 public:
  u32 make(u32 id, u32 size) {
    u32 s;
    if (free_.empty()) {
      s = static_cast<u32>(v_.size());
      v_.push_back({});
    } else {
      s = free_.back();
      free_.pop_back();
    }
    v_[s] = Node{id, size, NIL, NIL, 0, 0};
    return s;
  }
  void release(u32 s) { free_.push_back(s); }
  Node& operator[](u32 s) { return v_[s]; }

 private:
  std::vector<Node> v_;
  std::vector<u32> free_;
};

struct List {  // head = most recently inserted
  u32 head = NIL, tail = NIL;
  u64 bytes = 0, n = 0;
  void push_head(Pool& p, u32 s, u64 footprint) {
    p[s].prev = NIL;
    p[s].next = head;
    if (head != NIL) p[head].prev = s;
    head = s;
    if (tail == NIL) tail = s;
    bytes += footprint;
    ++n;
  }
  void unlink(Pool& p, u32 s, u64 footprint) {
    const u32 a = p[s].prev, b = p[s].next;
    if (a != NIL) p[a].next = b; else head = b;
    if (b != NIL) p[b].prev = a; else tail = a;
    bytes -= footprint;
    --n;
  }
};

class PolicyBase {
 public:
  PolicyBase(u32 n_ids, u64 capacity, Costs c) : slot_(n_ids, NIL), C_(capacity), cost_(c) {}
  Costs costs() const { return cost_; }
  u64 ghosts() const { return 0; }
  void prefetch_slot(u32 id) const { __builtin_prefetch(&slot_[id]); }
  void prefetch_entry(u32) const {}

 protected:
  u64 fp(u32 size) const { return u64(size) + cost_.resident; }
  std::vector<u32> slot_;  // simulator-side index: key -> slot; the charged index is in docs/MEMORY.md
  u64 C_;
  Costs cost_;
  u64 used_ = 0;
};

// ---------------------------------------------------------------- queue policies
class Fifo : public PolicyBase {
 public:
  Fifo(u32 n_ids, u64 cap, bool md) : PolicyBase(n_ids, cap, {md ? BASE_BYTES : 0, 0}) {}
  bool hit(u32 id, u64) { return slot_[id] != NIL; }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    while (used_ + fp(size) > C_) {
      const u32 s = q_.tail;
      const Node v = pool_[s];
      q_.unlink(pool_, s, fp(v.size));
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      pool_.release(s);
      led.evicted(t, v.id, v.size);
    }
    const u32 s = pool_.make(id, size);
    q_.push_head(pool_, s, fp(size));
    slot_[id] = s;
    used_ += fp(size);
  }

 private:
  Pool pool_;
  List q_;
};

class Lru : public PolicyBase {
 public:
  Lru(u32 n_ids, u64 cap, bool md) : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 8 : 0, 0}) {}
  bool hit(u32 id, u64) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    if (q_.head != s) {
      const u64 f = fp(pool_[s].size);
      q_.unlink(pool_, s, f);
      q_.push_head(pool_, s, f);
    }
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    while (used_ + fp(size) > C_) {
      const u32 s = q_.tail;
      const Node v = pool_[s];
      q_.unlink(pool_, s, fp(v.size));
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      pool_.release(s);
      led.evicted(t, v.id, v.size);
    }
    const u32 s = pool_.make(id, size);
    q_.push_head(pool_, s, fp(size));
    slot_[id] = s;
    used_ += fp(size);
  }

 private:
  Pool pool_;
  List q_;
};

class Clock : public PolicyBase {
 public:
  Clock(u32 n_ids, u64 cap, bool md) : PolicyBase(n_ids, cap, {md ? BASE_BYTES : 0, 0}) {}
  bool hit(u32 id, u64) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    pool_[s].count = 1;
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    while (used_ + fp(size) > C_) {
      u32 s = q_.tail;
      while (pool_[s].count) {
        pool_[s].count = 0;
        const u64 f = fp(pool_[s].size);
        q_.unlink(pool_, s, f);
        q_.push_head(pool_, s, f);
        s = q_.tail;
      }
      const Node v = pool_[s];
      q_.unlink(pool_, s, fp(v.size));
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      pool_.release(s);
      led.evicted(t, v.id, v.size);
    }
    const u32 s = pool_.make(id, size);
    q_.push_head(pool_, s, fp(size));
    slot_[id] = s;
    used_ += fp(size);
  }

 private:
  Pool pool_;
  List q_;
};

class Sieve : public PolicyBase {
 public:
  Sieve(u32 n_ids, u64 cap, bool md) : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 8 : 0, 0}) {}
  bool hit(u32 id, u64) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    pool_[s].count = 1;
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    while (used_ + fp(size) > C_) {
      u32 s = hand_ == NIL ? q_.tail : hand_;
      while (pool_[s].count) {
        pool_[s].count = 0;
        s = pool_[s].prev == NIL ? q_.tail : pool_[s].prev;
      }
      const Node v = pool_[s];
      hand_ = v.prev;
      q_.unlink(pool_, s, fp(v.size));
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      pool_.release(s);
      led.evicted(t, v.id, v.size);
    }
    const u32 s = pool_.make(id, size);
    q_.push_head(pool_, s, fp(size));
    slot_[id] = s;
    used_ += fp(size);
  }

 private:
  Pool pool_;
  List q_;
  u32 hand_ = NIL;
};

struct S3Params {
  double small = 0.10, ghost = 0.90;
  u32 threshold = 2;
  bool paper = false;  // true: always insert new keys into S (original version)
};

class S3Fifo : public PolicyBase {
  enum : u32 { SMALL = 0, MAIN = 1 };

 public:
  S3Fifo(u32 n_ids, u64 cap, bool md, S3Params p)
      : PolicyBase(n_ids, cap, {md ? BASE_BYTES : 0, md ? 8u : 0u}), par_(p), gslot_(n_ids, NIL) {
    capS_ = static_cast<u64>(double(cap) * p.small);
    capM_ = cap - capS_;
    capQ_ = static_cast<u64>(double(cap) * p.ghost);
  }
  u64 ghosts() const { return g_.n; }
  bool hit(u32 id, u64) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    ++pool_[s].count;
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    const bool ghost_hit = gslot_[id] != NIL;
    if (ghost_hit) drop_ghost(gslot_[id]);
    while (total() + fp(size) > C_) {
      if (q_[SMALL].n + q_[MAIN].n == 0) {
        drop_ghost(g_.tail);
        continue;
      }
      evicted_any_ = true;
      if (q_[MAIN].bytes > capM_ || q_[SMALL].n == 0)
        evict_main(t, led);
      else
        evict_small(t, led);
    }
    u32 where = SMALL;
    if (ghost_hit || (!par_.paper && !evicted_any_ && q_[SMALL].bytes >= capS_)) where = MAIN;
    const u32 s = pool_.make(id, size);
    pool_[s].tag = where;
    q_[where].push_head(pool_, s, fp(size));
    slot_[id] = s;
  }

 private:
  u64 total() const { return q_[SMALL].bytes + q_[MAIN].bytes + cost_.ghost * g_.n; }
  void drop_ghost(u32 s) {
    gslot_[gpool_[s].id] = NIL;
    g_.unlink(gpool_, s, fp(gpool_[s].size));
    gpool_.release(s);
  }
  void remember(u32 id, u32 size) {
    if (fp(size) > capQ_) return;
    while (g_.bytes + fp(size) > capQ_) drop_ghost(g_.tail);
    const u32 s = gpool_.make(id, size);
    g_.push_head(gpool_, s, fp(size));
    gslot_[id] = s;
  }
  void leave(u32 where, u32 s, u64 t, Ledger& led) {
    const Node v = pool_[s];
    q_[where].unlink(pool_, s, fp(v.size));
    slot_[v.id] = NIL;
    pool_.release(s);
    led.evicted(t, v.id, v.size);
  }
  void evict_small(u64 t, Ledger& led) {
    while (q_[SMALL].n) {
      const u32 s = q_[SMALL].tail;
      const Node v = pool_[s];
      if (v.count >= par_.threshold) {
        q_[SMALL].unlink(pool_, s, fp(v.size));
        pool_[s].count = 0;
        pool_[s].tag = MAIN;
        q_[MAIN].push_head(pool_, s, fp(v.size));
      } else {
        leave(SMALL, s, t, led);
        remember(v.id, v.size);
        return;
      }
    }
  }
  void evict_main(u64 t, Ledger& led) {
    while (q_[MAIN].n) {
      const u32 s = q_[MAIN].tail;
      const u32 c = pool_[s].count;
      if (c >= 1) {
        const u64 f = fp(pool_[s].size);
        q_[MAIN].unlink(pool_, s, f);
        pool_[s].count = std::min(c, 3u) - 1;
        q_[MAIN].push_head(pool_, s, f);
      } else {
        leave(MAIN, s, t, led);
        return;
      }
    }
  }
  S3Params par_;
  Pool pool_, gpool_;
  List q_[2], g_;
  std::vector<u32> gslot_;
  u64 capS_, capM_, capQ_;
  bool evicted_any_ = false;
};

// Default: byte-sized ARC that keeps the published limits T1+B1 <= C and
// T1+T2+B1+B2 <= 2C. The variants exist for comparison with libCacheSim, whose
// ghost lists outgrow those limits as soon as object sizes differ.
struct ArcParams {
  bool scale_step = true;  // move the target by the size of the ghost, not by one byte
  bool bounded = true;     // trim ghosts by size instead of one per eviction
};

class Arc : public PolicyBase {
  enum : u32 { T1 = 0, T2 = 1, B1 = 2, B2 = 3 };

 public:
  Arc(u32 n_ids, u64 cap, bool md, ArcParams p)
      : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 8 : 0, md ? 8u : 0u}), par_(p) {}
  u64 ghosts() const { return l_[B1].n + l_[B2].n; }
  bool hit(u32 id, u64) {
    const u32 s = slot_[id];
    if (s == NIL || pool_[s].tag >= B1) return false;
    move(s, T2);
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    const u64 f = fp(size);
    bool in_b1 = false, in_b2 = false;
    if (const u32 g = slot_[id]; g != NIL) {
      const double b1 = double(l_[B1].bytes), b2 = double(l_[B2].bytes);
      const double step = par_.scale_step ? double(f) : 1.0;
      if (pool_[g].tag == B1) {
        in_b1 = true;
        p_ = std::min(p_ + std::max(b2 / b1, 1.0) * step, double(C_));
      } else {
        in_b2 = true;
        p_ = std::max(p_ - std::max(b1 / b2, 1.0) * step, 0.0);
      }
      forget(g);
    }
    // The published order: ghosts that no longer fit the limits go first, so they do
    // not take up memory while a victim is chosen. A ghost hit leaves both sums as is.
    if (par_.bounded && !in_b1 && !in_b2) trim(f);
    while (total() + f > C_) {
      if (l_[T1].n + l_[T2].n == 0)
        forget(l_[B2].n ? l_[B2].tail : l_[B1].tail);
      else if (par_.bounded || in_b1 || in_b2)
        replace(in_b2, t, led);
      else
        evict_libcachesim(f, t, led);
    }
    const u32 s = pool_.make(id, size);
    const u32 where = (in_b1 || in_b2) ? T2 : T1;
    pool_[s].tag = where;
    l_[where].push_head(pool_, s, f);
    slot_[id] = s;
    if (par_.bounded) trim(0);
  }

 private:
  u64 total() const { return l_[T1].bytes + l_[T2].bytes + cost_.ghost * ghosts(); }
  u64 lists() const { return l_[T1].bytes + l_[B1].bytes + l_[T2].bytes + l_[B2].bytes; }
  void move(u32 s, u32 to) {
    const u64 f = fp(pool_[s].size);
    l_[pool_[s].tag].unlink(pool_, s, f);
    pool_[s].tag = to;
    l_[to].push_head(pool_, s, f);
  }
  void forget(u32 s) {
    slot_[pool_[s].id] = NIL;
    l_[pool_[s].tag].unlink(pool_, s, fp(pool_[s].size));
    pool_.release(s);
  }
  void trim(u64 incoming) {  // T1+B1 <= C and T1+T2+B1+B2 <= 2C, counting the new object
    const auto l1 = [&] { return l_[T1].bytes + l_[B1].bytes + incoming; };
    while (l_[B1].n && l1() > C_) forget(l_[B1].tail);
    // If T1 alone is too large, the eviction will bring it back to C; B2 need not pay.
    while (l_[B2].n && std::min(l1(), C_) + l_[T2].bytes + l_[B2].bytes > 2 * C_) forget(l_[B2].tail);
  }
  void replace(bool ghost_hit_b2, u64 t, Ledger& led) {
    const double t1 = double(l_[T1].bytes);
    const bool from_t1 = (l_[T1].n && (t1 > p_ || (t1 == p_ && ghost_hit_b2))) || l_[T2].n == 0;
    const u32 s = from_t1 ? l_[T1].tail : l_[T2].tail;
    const Node v = pool_[s];
    move(s, from_t1 ? B1 : B2);
    led.evicted(t, v.id, v.size);
  }
  void evict_libcachesim(u64 f, u64 t, Ledger& led) {
    if (l_[T1].bytes + l_[B1].bytes + f > C_) {
      if (l_[B1].n == 0) {
        const u32 s = l_[T1].tail;
        const Node v = pool_[s];
        forget(s);
        led.evicted(t, v.id, v.size);
        return;
      }
      forget(l_[B1].tail);
    } else if (lists() >= 2 * C_ && l_[B2].n) {
      forget(l_[B2].tail);
    }
    replace(false, t, led);
  }
  ArcParams par_;
  Pool pool_;
  List l_[4];
  double p_ = 0.0;
};

// ---------------------------------------------------------------- ranked policies
template <class Key>
class IndexedHeap {  // min-heap over slots with position tracking
 public:
  bool empty() const { return h_.empty(); }
  u32 top() const { return h_[0]; }
  const Key& key(u32 s) const { return key_[s]; }
  void push(u32 s, Key k) {
    if (s >= pos_.size()) {
      pos_.resize(s + 1, NIL);
      key_.resize(s + 1);
    }
    key_[s] = k;
    pos_[s] = static_cast<u32>(h_.size());
    h_.push_back(s);
    up(pos_[s]);
  }
  void update(u32 s, Key k) {
    key_[s] = k;
    up(pos_[s]);
    down(pos_[s]);
  }
  void remove(u32 s) {
    const u32 i = pos_[s], last = h_.back();
    h_.pop_back();
    pos_[s] = NIL;
    if (last != s) {
      h_[i] = last;
      pos_[last] = i;
      up(i);
      down(pos_[last]);
    }
  }

 private:
  void up(u32 i) {
    while (i) {
      const u32 par = (i - 1) / 2;
      if (!(key_[h_[i]] < key_[h_[par]])) break;
      swap(i, par);
      i = par;
    }
  }
  void down(u32 i) {
    for (;;) {
      u32 m = i;
      for (u32 c = 2 * i + 1; c <= 2 * i + 2 && c < h_.size(); ++c)
        if (key_[h_[c]] < key_[h_[m]]) m = c;
      if (m == i) return;
      swap(i, m);
      i = m;
    }
  }
  void swap(u32 a, u32 b) {
    std::swap(h_[a], h_[b]);
    pos_[h_[a]] = a;
    pos_[h_[b]] = b;
  }
  std::vector<u32> h_, pos_;
  std::vector<Key> key_;
};

class Lfu : public PolicyBase {
 public:
  Lfu(u32 n_ids, u64 cap, bool md) : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 12 : 0, 0}) {}
  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    heap_.update(s, {heap_.key(s).first + 1, t});
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    while (used_ + fp(size) > C_) {
      const u32 s = heap_.top();
      const Node v = pool_[s];
      heap_.remove(s);
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      pool_.release(s);
      led.evicted(t, v.id, v.size);
    }
    const u32 s = pool_.make(id, size);
    heap_.push(s, {0, t});
    slot_[id] = s;
    used_ += fp(size);
  }

 private:
  Pool pool_;
  IndexedHeap<std::pair<u64, u64>> heap_;  // (hits, last access)
};

class Gdsf : public PolicyBase {
 public:
  // footprint: divide by size + R instead of size.
  // insert_first: libCacheSim's current variant, in which the new object competes
  // with the residents. That is a form of admission control and is kept apart.
  Gdsf(u32 n_ids, u64 cap, bool md, bool footprint, bool insert_first)
      : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 20 : 0, 0}), footprint_(footprint), insert_first_(insert_first) {}
  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    Node& e = pool_[s];
    ++e.count;
    heap_.update(s, {priority(e), t});
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    if (!insert_first_)
      while (used_ + fp(size) > C_) evict(t, led);
    const u32 s = pool_.make(id, size);
    pool_[s].count = 1;
    heap_.push(s, {priority(pool_[s]), t});
    slot_[id] = s;
    used_ += fp(size);
  }
  bool insert_first() const { return insert_first_; }
  void settle(u64 t, Ledger& led) {
    while (used_ > C_) evict(t, led);
  }

 private:
  double priority(const Node& e) const {
    const double s = footprint_ ? double(fp(e.size)) : double(e.size);
    return L_ + double(e.count) * 1.0e6 / s;
  }
  void evict(u64 t, Ledger& led) {
    const u32 s = heap_.top();
    const Node v = pool_[s];
    L_ = heap_.key(s).first;
    heap_.remove(s);
    used_ -= fp(v.size);
    slot_[v.id] = NIL;
    pool_.release(s);
    led.evicted(t, v.id, v.size);
  }
  bool footprint_, insert_first_;
  Pool pool_;
  IndexedHeap<std::pair<double, u64>> heap_;  // (priority, last access)
  double L_ = 0.0;
};

// ---------------------------------------------------------------- slot-based policies
struct Entry {
  u32 id, size, last, ins, hits, gap;
};

// Index of the highest score, the earliest one on ties; NaN counts as minus infinity.
inline u32 first_maximum(const double* score, u32 m) {
#ifdef __AVX512F__
  if (m <= 8) {  // same answer as the loop below without its unpredictable branches
    const __m512d low = _mm512_set1_pd(-std::numeric_limits<double>::infinity());
    const __mmask8 valid = static_cast<__mmask8>((1u << m) - 1);
    __m512d v = _mm512_mask_loadu_pd(low, valid, score);
    v = _mm512_mask_mov_pd(v, _mm512_cmp_pd_mask(v, v, _CMP_UNORD_Q), low);
    const __m512d top = _mm512_set1_pd(_mm512_reduce_max_pd(v));
    return static_cast<u32>(__builtin_ctz(_mm512_mask_cmp_pd_mask(valid, v, top, _CMP_EQ_OQ)));
  }
#endif
  u32 best = 0;
  double top = std::isnan(score[0]) ? -std::numeric_limits<double>::infinity() : score[0];
  for (u32 q = 1; q < m; ++q)
    if (score[q] > top) {
      top = score[q];
      best = q;
    }
  return best;
}

// Scorer: void score(const Entry* const* cand, int n, u64 t, double* out)
template <class Scorer>
class Sampled : public PolicyBase {
 public:
  Sampled(u32 n_ids, u64 cap, Costs c, u64 seed, u32 k, Scorer sc)
      : PolicyBase(n_ids, cap, c), rng_(seed), K_(k), scorer_(std::move(sc)) {
    RQ_CHECK(k >= 1 && k <= MAX_K, "sample size %u out of range", k);
  }
  void prefetch_entry(u32 id) const {
    if (const u32 s = slot_[id]; s != NIL) __builtin_prefetch(&e_[s]);
  }
  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    Entry& e = e_[s];
    e.gap = static_cast<u32>(t) - e.last;
    e.last = static_cast<u32>(t);
    ++e.hits;
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    const Entry fresh{id, size, static_cast<u32>(t), static_cast<u32>(t), 0, 0};
    const u64 need = fp(size);
    if (used_ + need <= C_) {
      slot_[id] = static_cast<u32>(e_.size());
      e_.push_back(fresh);
      used_ += need;
      return;
    }
    for (;;) {
      const u32 i = choose(t);
      const Entry v = e_[i];
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      led.evicted(t, v.id, v.size);
      if (used_ + need <= C_) {
        e_[i] = fresh;
        slot_[id] = i;
        used_ += need;
        return;
      }
      if (i + 1 != e_.size()) {
        e_[i] = e_.back();
        slot_[e_[i].id] = i;
      }
      e_.pop_back();
    }
  }
  static constexpr u32 MAX_K = 256;

 private:
  u32 choose(u64 t) {
    const u32 n = static_cast<u32>(e_.size());
    u32 slots[MAX_K];
    u32 m = 0;
    if (n <= K_) {
      for (; m < n; ++m) slots[m] = m;
    } else {
      while (m < K_) {
        const u32 j = rng_.draw(n);
        bool dup = false;
        for (u32 q = 0; q < m; ++q) dup |= slots[q] == j;
        if (!dup) slots[m++] = j;
      }
    }
    const Entry* cand[MAX_K];
    cand[0] = nullptr;
    double score[MAX_K + LANES];
    for (u32 q = 0; q < m; ++q) cand[q] = &e_[slots[q]];
    scorer_.score(cand, static_cast<int>(m), t, score);
    const u32 best = first_maximum(score, m);
    if (scorer_.observing) scorer_.observe(cand, static_cast<int>(m), best, t);
    return slots[best];
  }
  std::vector<Entry> e_;
  Rng rng_;
  u32 K_;
  Scorer scorer_;
};

inline void load_features(const Entry* const* c, int n, u64 t, vd* f) {
  alignas(64) double a[N_FEATURES][LANES] = {};
  const u32 now = static_cast<u32>(t);
  for (int i = 0; i < n; ++i) {
    const Entry& e = *c[i];
    a[AGE][i] = double(now - e.last);
    a[RES][i] = double(now - e.ins);
    a[HITS][i] = double(e.hits);
    a[SIZE][i] = double(e.size);
    a[GAP][i] = double(e.hits ? e.gap : now - e.last);
  }
  std::memcpy(f, a, sizeof(a));
}

struct RuleScorer {
  Program prog;
  static constexpr bool observing = false;
  void observe(const Entry* const*, int, u32, u64) {}
  void score(const Entry* const* c, int n, u64 t, double* out) const {
    for (int b = 0; b < n; b += LANES) {
      vd f[N_FEATURES];
      load_features(c + b, std::min(LANES, n - b), t, f);
      const vd s = prog.eval(f);
      std::memcpy(out + b, &s, sizeof(s));
    }
  }
};

class Random : public PolicyBase {
 public:
  Random(u32 n_ids, u64 cap, bool md, u64 seed) : PolicyBase(n_ids, cap, {md ? BASE_BYTES : 0, 0}), rng_(seed) {}
  bool hit(u32 id, u64) { return slot_[id] != NIL; }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    const u64 need = fp(size);
    if (used_ + need <= C_) {
      slot_[id] = static_cast<u32>(e_.size());
      e_.push_back({id, size});
      used_ += need;
      return;
    }
    for (;;) {
      const u32 i = rng_.draw(static_cast<u32>(e_.size()));
      const Req v = e_[i];
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      led.evicted(t, v.id, v.size);
      if (used_ + need <= C_) {
        e_[i] = {id, size};
        slot_[id] = i;
        used_ += need;
        return;
      }
      if (i + 1 != e_.size()) {
        e_[i] = e_.back();
        slot_[e_[i].id] = i;
      }
      e_.pop_back();
    }
  }

 private:
  std::vector<Req> e_;
  Rng rng_;
};

// ---------------------------------------------------------------- offline references
// next_use[t] = request number of the next request for the same key after t, or 0.
// These look into the future. They bound what a score could achieve and are never
// competitors.
struct OracleScorer {
  const u32* next_use;
  bool by_size;
  static constexpr bool observing = false;
  void observe(const Entry* const*, int, u32, u64) {}
  void score(const Entry* const* c, int n, u64 t, double* out) const {
    for (int i = 0; i < n; ++i) {
      const u32 nx = next_use[c[i]->last];
      const double dist = nx ? double(nx) - double(t) : 1e15;
      out[i] = by_size ? dist * double(c[i]->size) : dist;
    }
  }
};

}  // namespace rq
