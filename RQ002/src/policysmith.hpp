// The rule printed in the PolicySmith paper ("Heuristic A", listing 1), rebuilt from the paper alone.
// Spec and open points: docs/RELATIVES.md.
#pragma once
#include "simulate.hpp"

namespace rq {

class Tally {  // how many residents have each value (a Fenwick tree); finds the k-th smallest
 public:
  explicit Tally(u64 values) {
    while (top_ < values) top_ *= 2;
    t_.assign(top_ + 1, 0);
  }
  void add(u64 value, i64 change) {
    for (u64 i = value + 1; i <= top_; i += i & -i) t_[i] += static_cast<u32>(change);
  }
  u64 at(u64 k) const {  // counted from 0
    u64 pos = 0;
    for (u64 step = top_; step; step /= 2)
      if (pos + step <= top_ && t_[pos + step] <= k) {
        pos += step;
        k -= t_[pos];
      }
    return pos;
  }

 private:
  u64 top_ = 1;
  std::vector<u32> t_;
};

struct HeuristicParams {
  bool first, born, keep;
  double history;
};

class HeuristicA : public PolicyBase {
 public:
  HeuristicA(const Trace& tr, u64 n, u64 cap, bool md, HeuristicParams p)
      : PolicyBase(tr.n_ids, cap, {md ? BASE_BYTES + 24 + (!p.first && p.born ? 4 : 0) : 0, md ? 8u : 0u}),
        p_(p), where_(tr.n_ids, NIL), counts_(n + 1), lasts_(n + 1), sizes_(distinct(tr, n)) {}
  u64 ghosts() const { return past_.n; }

  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    Rec& e = e_[s];
    counts_.add(e.count, -1);
    counts_.add(++e.count, 1);
    if (p_.first) touch(e, t);
    const u32 h = where_[id];
    heap_.update(s, {score(e, t, h == NIL ? nullptr : &pool_[h]), ++seq_});
    if (!p_.first) touch(e, t);
    return true;
  }

  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    Node old{};
    const bool known = where_[id] != NIL;
    if (known) {
      old = pool_[where_[id]];
      if (!p_.keep) forget(where_[id]);
    }
    while (used_ + cost_.ghost * past_.n + fp(size) > C_) {
      if (heap_.empty()) forget(past_.tail); else evict(t, led);
    }
    const Rec e{id, size, 1, t, t, rank_of(size)};
    u32 s;
    if (free_.empty()) {
      s = static_cast<u32>(e_.size());
      e_.push_back(e);
    } else {
      s = free_.back();
      free_.pop_back();
      e_[s] = e;
    }
    heap_.push(s, {score(e, t, known ? &old : nullptr), ++seq_});
    counts_.add(1, 1);
    lasts_.add(t, 1);
    ranks_.add(e.rank, 1);
    slot_[id] = s;
    used_ += fp(size);
    ++live_;
  }

 private:
  struct Rec {
    u32 id, size;
    u64 count, last, ins;
    u32 rank;  // of its size among all sizes of the trace
  };
  static std::vector<u32> distinct(const Trace& tr, u64 n) {
    std::vector<u32> v(n);
    for (u64 i = 0; i < n; ++i) v[i] = tr.req[i].size;
    std::sort(v.begin(), v.end());
    v.erase(std::unique(v.begin(), v.end()), v.end());
    return v;
  }
  u32 rank_of(u32 size) const { return static_cast<u32>(std::lower_bound(sizes_.begin(), sizes_.end(), size) - sizes_.begin()); }
  void touch(Rec& e, u64 t) {
    lasts_.add(e.last, -1);
    lasts_.add(e.last = t, 1);
  }
  i64 score(const Rec& e, u64 t, const Node* past) const {  // in the history a node's `size` holds the age
    const u64 n = live_, k = 3 * n / 4;
    const i64 A = i64(t - e.last);
    i64 x = 20 * i64(e.count) - A / 300 - i64(e.size) / 500;
    x += past ? 15 * i64(past->count) + i64(past->size) / 150 : -40;
    if (i64(e.last) < (n ? i64(t - lasts_.at(n - 1 - k)) : 0)) x -= 30;
    x += e.size > (n ? sizes_[ranks_.at(k)] : 0) ? -25 : 10;
    x += e.count > (n ? counts_.at(7 * n / 10) : 0) ? 50 : -5;
    if (A < 1000) x += 25;
    if (e.count < 3) x -= 15;
    return x;
  }
  void evict(u64 t, Ledger& led) {
    const u32 s = heap_.top();
    const Rec v = e_[s];
    heap_.remove(s);
    counts_.add(v.count, -1);
    lasts_.add(v.last, -1);
    ranks_.add(v.rank, -1);
    used_ -= fp(v.size);
    slot_[v.id] = NIL;
    free_.push_back(s);
    --live_;
    led.evicted(t, v.id, v.size);
    if (where_[v.id] != NIL) forget(where_[v.id]);
    if (p_.history > 0) {
      const u32 h = pool_.make(v.id, static_cast<u32>(t - (p_.born ? v.ins : v.last)));
      pool_[h].count = static_cast<u32>(v.count);
      past_.push_head(pool_, h, 0);
      where_[v.id] = h;
      while (double(past_.n) > p_.history * double(live_)) forget(past_.tail);
    }
  }
  void forget(u32 h) {
    where_[pool_[h].id] = NIL;
    past_.unlink(pool_, h, 0);
    pool_.release(h);
  }
  HeuristicParams p_;
  Pool pool_;
  List past_;                // the newest entry first
  std::vector<u32> where_;   // key -> entry in the history
  Tally counts_, lasts_;
  std::vector<u32> sizes_;
  Tally ranks_{sizes_.size() + 1};
  std::vector<Rec> e_;
  std::vector<u32> free_;
  IndexedHeap<std::pair<i64, u64>> heap_;  // (score, order in which scores were computed)
  u64 seq_ = 0, live_ = 0;
};

inline Result run_policysmith(const Trace& tr, const std::string& args, bool metadata, u64 budget, RunConfig cfg) {
  const u64 fixed = metadata ? FIXED_BYTES : 0;
  RQ_CHECK(budget > fixed, "budget %llu does not cover the header", (unsigned long long)budget);
  cfg.capacity = budget - fixed;
  const auto a = split(args, '|');
  RQ_CHECK(a.size() == 4, "policysmith args: first|born|keep|history");
  HeuristicA p(tr, cfg.limit ? std::min(cfg.limit, tr.n) : tr.n, cfg.capacity, metadata, {a[0] == "1", a[1] == "1", a[2] == "1", std::stod(a[3])});
  return simulate(p, tr, cfg);
}

}  // namespace rq
