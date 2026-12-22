// Sampled eviction with a memory: the best candidates that were not evicted are compared again next time, as in Redis.
// Args: fresh random residents per eviction | remembered residents | rule in reverse Polish notation. Every score is
// computed anew at each eviction. The remembered positions are charged with 4 bytes each.
#pragma once
#include "simulate.hpp"

namespace rq {

class Pooled : public PolicyBase {
 public:
  Pooled(u32 n_ids, u64 cap, Costs c, u64 seed, u32 fresh, u32 keep, Program prog)
      : PolicyBase(n_ids, cap, c), rng_(seed), K_(fresh), M_(keep), scorer_{std::move(prog)} {
    RQ_CHECK(K_ >= 1 && K_ + M_ <= MAX, "%u + %u candidates are out of range", K_, M_);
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
    const u64 need = fp(size);
    while (used_ + need > C_) {
      const u32 i = choose(t), last = static_cast<u32>(e_.size()) - 1;
      const Entry v = e_[i];
      used_ -= fp(v.size);
      slot_[v.id] = NIL;
      led.evicted(t, v.id, v.size);
      if (used_ + need <= C_) {  // the new object takes the free place, which is not in the pool
        e_[i] = {id, size, static_cast<u32>(t), static_cast<u32>(t), 0, 0};
        slot_[id] = i;
        used_ += need;
        return;
      }
      if (i != last) {
        e_[i] = e_[last];
        slot_[e_[i].id] = i;
        for (u32& s : pool_) s = s == last ? i : s;
      }
      e_.pop_back();
    }
    slot_[id] = static_cast<u32>(e_.size());
    e_.push_back({id, size, static_cast<u32>(t), static_cast<u32>(t), 0, 0});
    used_ += need;
  }
  static constexpr u32 MAX = 256;

 private:
  u32 choose(u64 t) {
    const u32 n = static_cast<u32>(e_.size());
    std::vector<u32> c;  // positions: first the remembered ones, best first, then the fresh ones as drawn
    if (n <= K_ + M_) {
      for (u32 s = 0; s < n; ++s) c.push_back(s);
    } else {
      c = pool_;
      for (const std::size_t all = c.size() + K_; c.size() < all;)
        if (const u32 j = rng_.draw(n); std::find(c.begin(), c.end(), j) == c.end()) c.push_back(j);
    }
    const Entry* cand[MAX];
    double score[MAX + LANES];
    for (std::size_t q = 0; q < c.size(); ++q) cand[q] = &e_[c[q]];
    scorer_.score(cand, static_cast<int>(c.size()), t, score);
    std::vector<u32> order(c.size());
    for (u32 q = 0; q < order.size(); ++q) {
      order[q] = q;
      if (std::isnan(score[q])) score[q] = -std::numeric_limits<double>::infinity();
    }
    std::stable_sort(order.begin(), order.end(), [&](u32 a, u32 b) { return score[a] > score[b]; });
    pool_.clear();
    for (u32 q = 1; q < order.size() && q <= M_; ++q) pool_.push_back(c[order[q]]);
    return c[order[0]];
  }
  std::vector<Entry> e_;
  std::vector<u32> pool_;
  Rng rng_;
  u32 K_, M_;
  RuleScorer scorer_;
};

inline Result run_pooled(const Trace& tr, const std::string& args, bool metadata, u64 budget, u64 seed, RunConfig cfg) {
  const auto a = split(args, '|');
  RQ_CHECK(a.size() == 3, "pooled args: fresh|remembered|rule");
  const u32 keep = u32(std::stoul(a[1]));
  const Program prog = Program::parse(a[2]);
  const u64 fixed = metadata ? FIXED_BYTES + 4 * keep : 0;
  RQ_CHECK(budget > fixed, "budget %llu does not cover the header", (unsigned long long)budget);
  cfg.capacity = budget - fixed;
  Pooled p(tr.n_ids, cfg.capacity, {metadata ? BASE_BYTES + prog.state_bytes() : 0, 0}, seed, u32(std::stoul(a[0])), keep, prog);
  return simulate(p, tr, cfg);
}

}  // namespace rq
