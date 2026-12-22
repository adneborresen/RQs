// Extension: caches that rank all residents by an evolved priority, with renewal of
// victims (promotion, counter aging) and memory of evicted objects. Spec: docs/EXTENSION.md.
// Kept apart from policies.hpp, which the main study froze.
#pragma once
#include <functional>
#include <sstream>

#include "simulate.hpp"

namespace rq {

struct Formula {  // reverse Polish notation, evaluated on one object at a time
  enum Feature : u8 { NOW, CLOCK, PREV, HITS, SIZE, GAP, RES, HIT, PAST, AWAY, N };
  static constexpr const char* NAMES[N] = {"now", "clock", "prev", "hits", "size", "gap", "res", "hit", "past", "away"};
  enum Code : u8 { FEAT, CONST, ADD, SUB, MUL, DIV, LT, GT, MIN, MAX, IF };
  struct Op {
    Code code;
    u8 feature;
    double value;
  };
  static constexpr int MAX_NODES = 31;
  std::vector<Op> ops;
  bool uses[N] = {};

  static Formula parse(const std::string& text) {
    static const std::pair<const char*, Code> WORDS[] = {{"+", ADD}, {"-", SUB}, {"*", MUL}, {"/", DIV}, {"<", LT},
                                                         {">", GT},  {"min", MIN}, {"max", MAX}, {"if", IF}};
    Formula p;
    std::istringstream in(text);
    std::string tok;
    int depth = 0;
    while (in >> tok) {
      Op op{CONST, 0, 0.0};
      int pops = 0;
      bool known = false;
      for (u8 f = 0; f < N; ++f)
        if (tok == NAMES[f]) {
          op = {FEAT, f, 0.0};
          p.uses[f] = known = true;
        }
      for (const auto& w : WORDS)
        if (tok == w.first) {
          op.code = w.second;
          pops = w.second == IF ? 3 : 2;
          known = true;
        }
      if (!known) {
        char* end = nullptr;
        op.value = std::strtod(tok.c_str(), &end);
        RQ_CHECK(end && *end == 0 && std::fabs(op.value) <= 1e9, "bad token '%s'", tok.c_str());
      }
      RQ_CHECK(depth >= pops, "stack underflow in '%s'", text.c_str());
      depth += 1 - pops;
      p.ops.push_back(op);
    }
    RQ_CHECK(depth == 1 && p.ops.size() <= MAX_NODES, "bad formula '%s'", text.c_str());
    return p;
  }

  double eval(const double* f) const {
    double st[MAX_NODES + 1];
    int sp = 0;
    for (const Op& op : ops) switch (op.code) {
        case FEAT: st[sp++] = f[op.feature]; break;
        case CONST: st[sp++] = op.value; break;
        case ADD: --sp; st[sp - 1] += st[sp]; break;
        case SUB: --sp; st[sp - 1] -= st[sp]; break;
        case MUL: --sp; st[sp - 1] *= st[sp]; break;
        case DIV: --sp; if (st[sp] != 0.0) st[sp - 1] /= st[sp]; break;
        case LT: --sp; st[sp - 1] = st[sp - 1] < st[sp]; break;
        case GT: --sp; st[sp - 1] = st[sp - 1] > st[sp]; break;
        case MIN: --sp; if (st[sp] < st[sp - 1]) st[sp - 1] = st[sp]; break;
        case MAX: --sp; if (st[sp - 1] < st[sp]) st[sp - 1] = st[sp]; break;
        case IF: sp -= 2; st[sp - 1] = st[sp - 1] > 0.0 ? st[sp] : st[sp + 1]; break;
      }
    return st[0];
  }
};

class Programmed : public PolicyBase {
  using F = Formula;
  static constexpr double MOST = 255;  // a counter can start with, and a ghost can remember, one byte

 public:
  Programmed(u32 n_ids, u64 cap, bool md, F priority, F renew, F start, double ghosts)
      : PolicyBase(n_ids, cap, {0, 0}), priority_(std::move(priority)), renew_(std::move(renew)), start_(std::move(start)),
        gslot_(n_ids, NIL) {
    const auto reads = [&](int f) { return priority_.uses[f] || renew_.uses[f] || start_.uses[f]; };
    remembers_ = ghosts > 0 && (reads(F::PAST) || reads(F::AWAY));
    ratio_ = remembers_ ? ghosts : 0.0;
    const u32 fields = u32(reads(F::HITS) || (remembers_ && reads(F::PAST))) + u32(reads(F::GAP)) + u32(reads(F::RES));
    // base, priority (8), heap position (4) and heap slot (4), then 4 for each stored field
    cost_ = {md ? BASE_BYTES + 16 + 4 * fields : 0, md ? 8u : 0u};
  }
  u64 ghosts() const { return g_.n; }

  struct Rec {
    u32 id, size, hits;
    u64 ins, last;
  };
  // Development-time diagnosis: called with every victim and eight random other residents.
  using Observer = std::function<void(u64 t, const Rec& victim, const Rec* const* others, u32 n)>;
  void set_observer(Observer f) { observer_ = std::move(f); }

  bool hit(u32 id, u64 t) {
    const u32 s = slot_[id];
    if (s == NIL) return false;
    ++e_[s].hits;
    rank(s, t, true, 0, 0);
    e_[s].last = t;
    return true;
  }

  void miss(u32 id, u32 size, u64 t, Ledger& led) {
    u32 past = 0;
    u64 away = 0;
    if (const u32 g = gslot_[id]; g != NIL) {
      past = gpool_[g].count;
      away = t - gpool_[g].size;  // the ghost's `size` field holds its eviction time
      forget(g);
    }
    while (used_ + cost_.ghost * g_.n + fp(size) > C_) {
      if (heap_.empty())
        forget(g_.tail);
      else
        evict(t, led);
    }
    u32 s;
    if (free_.empty()) {
      s = static_cast<u32>(e_.size());
      e_.push_back({});
    } else {
      s = free_.back();
      free_.pop_back();
    }
    e_[s] = {id, size, 0, t, away ? t - away : 0};  // `last` = 0: no earlier access is known
    heap_.push(s, {clock_, seq_});                  // `prev` of a new object is the clock
    double f[F::N];
    features(f, e_[s], clock_, t, false, past, away);
    e_[s].hits = counter(start_.eval(f), MOST);
    rank(s, t, false, past, away);
    e_[s].last = t;
    slot_[id] = s;
    used_ += fp(size);
    ++live_;
  }

 private:
  void features(double* f, const Rec& e, double prev, u64 t, bool hit, u32 past, u64 away) const {
    f[F::NOW] = double(t);
    f[F::CLOCK] = clock_;
    f[F::PREV] = prev;
    f[F::HITS] = double(e.hits);
    f[F::SIZE] = double(e.size);
    f[F::GAP] = double(t - e.last);
    f[F::RES] = double(t - e.ins);
    f[F::HIT] = double(hit);
    f[F::PAST] = double(past);
    f[F::AWAY] = double(away);
  }
  static u32 counter(double x, double most) {  // rounded down, at least 0; NaN gives 0
    return x > 0 ? static_cast<u32>(std::min(x, most)) : 0;
  }
  void rank(u32 s, u64 t, bool hit, u32 past, u64 away) {
    double f[F::N];
    features(f, e_[s], heap_.key(s).first, t, hit, past, away);
    double p = priority_.eval(f);
    if (std::isnan(p)) p = -std::numeric_limits<double>::infinity();
    // An unchanged priority keeps its place among equals. A renewed object goes behind them.
    if (hit && p == heap_.key(s).first) return;
    heap_.update(s, {p, ++seq_});
  }
  void evict(u64 t, Ledger& led) {
    for (;;) {
      const u32 s = heap_.top();
      Rec& e = e_[s];
      const double p = heap_.key(s).first;
      if (e.hits) {
        double f[F::N];
        features(f, e, p, t, false, 0, 0);
        if (const double c = renew_.eval(f); c >= 0) {
          e.hits = counter(c, double(e.hits) - 1);  // every renewal lowers a counter, so this ends
          rank(s, t, false, 0, 0);
          continue;
        }
      }
      if (std::isfinite(p)) clock_ = p;
      heap_.remove(s);
      if (observer_) {
        const Rec* other[8];
        u32 m = 0;
        for (u32 tries = 0; m < 8 && tries < 64; ++tries) {
          const u32 j = dice_.draw(static_cast<u32>(e_.size()));
          if (j != s && slot_[e_[j].id] == j) other[m++] = &e_[j];
        }
        observer_(t, e, other, m);
      }
      used_ -= fp(e.size);
      slot_[e.id] = NIL;
      led.evicted(t, e.id, e.size);
      --live_;
      if (remembers_) {
        const u32 g = gpool_.make(e.id, static_cast<u32>(t));
        gpool_[g].count = counter(e.hits, MOST);
        g_.push_head(gpool_, g, 0);
        gslot_[e.id] = g;
        while (double(g_.n) > ratio_ * double(live_)) forget(g_.tail);
      }
      free_.push_back(s);
      return;
    }
  }
  void forget(u32 g) {
    gslot_[gpool_[g].id] = NIL;
    g_.unlink(gpool_, g, 0);
    gpool_.release(g);
  }

  F priority_, renew_, start_;
  bool remembers_ = false;
  double ratio_ = 0.0, clock_ = 0.0;
  u64 seq_ = 0, live_ = 0;
  std::vector<Rec> e_;
  std::vector<u32> free_;
  IndexedHeap<std::pair<double, u64>> heap_;  // (priority, order of its last change)
  Observer observer_;
  Rng dice_{12345};
  Pool gpool_;
  List g_;
  std::vector<u32> gslot_;
};

// args: ghosts|priority|renew|start
inline Result run_program(const Trace& tr, const std::string& args, bool metadata, u64 budget, RunConfig cfg,
                          Programmed::Observer observer = nullptr) {
  const u64 fixed = metadata ? FIXED_BYTES : 0;
  RQ_CHECK(budget > fixed, "budget %llu does not cover the header", (unsigned long long)budget);
  cfg.capacity = budget - fixed;
  const auto a = split(args, '|');
  RQ_CHECK(a.size() == 4, "program args: ghosts|priority|renew|start");
  const double ghosts = std::stod(a[0]);
  RQ_CHECK(ghosts >= 0 && ghosts <= 4, "ghosts per resident out of range: %g", ghosts);
  Programmed p(tr.n_ids, cfg.capacity, metadata, Formula::parse(a[1]), Formula::parse(a[2]), Formula::parse(a[3]), ghosts);
  p.set_observer(std::move(observer));
  return simulate(p, tr, cfg);
}

}  // namespace rq
