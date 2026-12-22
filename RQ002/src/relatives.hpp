// Published relatives of the evolved programs that the program language cannot express.
// Spec and sources: docs/RELATIVES.md. Kept apart from the files that the studies froze.
#pragma once
#include "simulate.hpp"

namespace rq {

// Evicted keys and what is remembered about them. The lowest rank is dropped first, among equals
// the oldest.
template <class T>
class Ghosts {
 public:
  explicit Ghosts(u32 n_ids) : slot_(n_ids, NIL) {}
  u64 size() const { return n_; }
  void add(u32 id, const T& x, double rank) {
    u32 s;
    if (free_.empty()) {
      s = static_cast<u32>(e_.size());
      e_.push_back({id, x});
    } else {
      s = free_.back();
      free_.pop_back();
      e_[s] = {id, x};
    }
    slot_[id] = s;
    heap_.push(s, {rank, ++seq_});
    ++n_;
  }
  bool take(u32 id, T& x) {  // looks a key up and forgets it
    const u32 s = slot_[id];
    if (s == NIL) return false;
    x = e_[s].x;
    forget(s);
    return true;
  }
  void drop() { forget(heap_.top()); }

 private:
  void forget(u32 s) {
    heap_.remove(s);
    slot_[e_[s].id] = NIL;
    free_.push_back(s);
    --n_;
  }
  struct Rec {
    u32 id;
    T x;
  };
  std::vector<Rec> e_;
  std::vector<u32> free_, slot_;
  IndexedHeap<std::pair<double, u64>> heap_;
  u64 n_ = 0, seq_ = 0;
};

struct GreedyDualParams {
  double alpha, beta, offset, first, half_life, ghosts;
  bool least;  // drop the ghost with the smallest weight instead of the oldest
};

class GreedyDual : public PolicyBase {
 public:
  GreedyDual(u32 n_ids, u64 cap, bool md, GreedyDualParams p)
      : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 20 + (p.half_life > 0 ? 4 : 0) : 0, md ? 8u : 0u}), p_(p), ghosts_(n_ids) {}
  u64 ghosts() const { return ghosts_.size(); }
  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    e_[s].use = {next(e_[s].use, t), t};
    heap_.update(s, {L_ + credit(e_[s]), ++seq_});
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    Rec e{id, size, {p_.first, t}};
    if (Use old; ghosts_.take(id, old)) e.use.weight = next(old, t);
    while (used_ + cost_.ghost * ghosts_.size() + fp(size) > C_) {
      if (heap_.empty()) ghosts_.drop(); else evict(t, led);
    }
    u32 s;
    if (free_.empty()) {
      s = static_cast<u32>(e_.size());
      e_.push_back(e);
    } else {
      s = free_.back();
      free_.pop_back();
      e_[s] = e;
    }
    heap_.push(s, {L_ + credit(e), ++seq_});
    slot_[id] = s;
    used_ += fp(size);
    ++live_;
  }

 private:
  struct Use {
    double weight;
    u64 last;
  };
  struct Rec {
    u32 id, size;
    Use use;
  };
  double next(const Use& u, u64 t) const {  // weight after one more request
    return (p_.half_life > 0 ? u.weight * std::exp2(-double(t - u.last) / p_.half_life) : u.weight) + 1.0;
  }
  double credit(const Rec& e) const {
    return 1.0e6 * std::pow(e.use.weight, p_.alpha) / std::pow(double(e.size) + p_.offset, p_.beta);
  }
  void evict(u64 t, Ledger& led) {
    const u32 s = heap_.top();
    const Rec v = e_[s];
    L_ = heap_.key(s).first;
    heap_.remove(s);
    used_ -= fp(v.size);
    slot_[v.id] = NIL;
    free_.push_back(s);
    --live_;
    led.evicted(t, v.id, v.size);
    if (p_.ghosts > 0) {
      ghosts_.add(v.id, v.use, p_.least ? v.use.weight : 0.0);
      while (double(ghosts_.size()) > p_.ghosts * double(live_)) ghosts_.drop();
    }
  }
  GreedyDualParams p_;
  Ghosts<Use> ghosts_;
  std::vector<Rec> e_;
  std::vector<u32> free_;
  IndexedHeap<std::pair<double, u64>> heap_;  // (priority, order in which priorities were set)
  double L_ = 0.0;
  u64 seq_ = 0, live_ = 0;
};

struct LncrParams {
  u32 K;
  double b, offset;
  u32 samples;
  double ghosts;
};

class Lncr : public PolicyBase {
 public:
  static constexpr u32 MOST = 4, MAX_SAMPLES = 256;
  Lncr(u32 n_ids, u64 cap, bool md, u64 seed, LncrParams p)
      : PolicyBase(n_ids, cap, {md ? BASE_BYTES + 4 * p.K : 0, md ? 4 + 4 * p.K : 0}), p_(p), rng_(seed), ghosts_(n_ids) {
    RQ_CHECK(p.K >= 1 && p.K <= MOST && p.samples >= 1 && p.samples <= MAX_SAMPLES, "bad lncr parameters");
  }
  u64 ghosts() const { return ghosts_.size(); }
  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    add(e_[s].times, t);
    return true;
  }
  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    Rec fresh{id, size, std::pow(double(size) + p_.offset, 1.0 + p_.b), {}};
    ghosts_.take(id, fresh.times);
    add(fresh.times, t);
    u32 hole = NIL;  // slot of the latest victim, not yet refilled
    while (used_ + cost_.ghost * ghosts_.size() + fp(size) > C_) {
      if (hole != NIL) {
        fill(hole);
        hole = NIL;
      }
      if (e_.empty()) {
        ghosts_.drop();
        continue;
      }
      hole = choose(t);
      const Rec v = e_[hole];
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      led.evicted(t, v.id, v.size);
      if (p_.ghosts > 0) {
        ghosts_.add(v.id, v.times, 0.0);
        while (double(ghosts_.size()) > p_.ghosts * double(e_.size() - 1)) ghosts_.drop();
      }
    }
    if (hole == NIL) {
      hole = static_cast<u32>(e_.size());
      e_.push_back(fresh);
    } else {
      e_[hole] = fresh;
    }
    slot_[id] = hole;
    used_ += fp(size);
  }

 private:
  struct Times {
    u32 n = 0, at[MOST] = {};  // the latest first
  };
  struct Rec {
    u32 id, size;
    double weight;  // (size + offset)^(1 + b)
    Times times;
  };
  void add(Times& x, u64 t) const {
    for (u32 i = std::min(x.n, p_.K - 1); i > 0; --i) x.at[i] = x.at[i - 1];
    x.at[0] = static_cast<u32>(t);
    x.n = std::min(x.n + 1, p_.K);
  }
  void fill(u32 hole) {  // the resident in the last slot moves into the hole
    if (hole + 1 != e_.size()) {
      e_[hole] = e_.back();
      slot_[e_[hole].id] = hole;
    }
    e_.pop_back();
  }
  u32 choose(u64 t) {
    const u32 n = static_cast<u32>(e_.size());
    u32 slots[MAX_SAMPLES], m = 0;
    if (n <= p_.samples) {
      for (; m < n; ++m) slots[m] = m;
    } else {
      while (m < p_.samples) {
        const u32 j = rng_.draw(n);
        bool dup = false;
        for (u32 q = 0; q < m; ++q) dup |= slots[q] == j;
        if (!dup) slots[m++] = j;
      }
    }
    u32 best = NIL;
    std::pair<u32, double> least;
    for (u32 q = 0; q < m; ++q) {
      const Rec& e = e_[slots[q]];
      const std::pair<u32, double> x{e.times.n, double(e.times.n) / (double(t - e.times.at[e.times.n - 1]) * e.weight)};
      if (best == NIL || x < least) {
        best = slots[q];
        least = x;
      }
    }
    return best;
  }
  LncrParams p_;
  Rng rng_;
  Ghosts<Times> ghosts_;
  std::vector<Rec> e_;
};

inline bool is_relative(const std::string& policy) { return policy == "greedydual" || policy == "lncr"; }

inline Result run_relative(const Trace& tr, const std::string& policy, const std::string& args, bool metadata, u64 budget,
                           u64 seed, RunConfig cfg) {
  const u64 fixed = metadata ? FIXED_BYTES : 0;
  RQ_CHECK(budget > fixed, "budget %llu does not cover the header", (unsigned long long)budget);
  cfg.capacity = budget - fixed;
  const auto a = split(args, '|');
  if (policy == "greedydual") {
    RQ_CHECK(a.size() == 7 && (a[6] == "oldest" || a[6] == "least"), "greedydual args: alpha|beta|offset|first|half_life|ghosts|oldest or least");
    GreedyDual p(tr.n_ids, cfg.capacity, metadata,
                 {std::stod(a[0]), std::stod(a[1]), std::stod(a[2]), std::stod(a[3]), std::stod(a[4]), std::stod(a[5]), a[6] == "least"});
    return simulate(p, tr, cfg);
  }
  RQ_CHECK(a.size() == 5, "lncr args: K|b|offset|samples|ghosts");
  Lncr p(tr.n_ids, cfg.capacity, metadata, seed,
         {u32(std::stoul(a[0])), std::stod(a[1]), std::stod(a[2]), u32(std::stoul(a[3])), std::stod(a[4])});
  return simulate(p, tr, cfg);
}

}  // namespace rq
