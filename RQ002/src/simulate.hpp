// Replays a trace against one policy, checking capacity and membership after
// every request with a ledger that is independent of the policy's own counters.
#pragma once
#include <time.h>

#include <chrono>
#include <memory>
#include <type_traits>

#include "policies.hpp"

namespace rq {

struct Result {
  u64 requests = 0, misses = 0, bytes = 0, missed_bytes = 0;  // after warm-up
  u64 oversized = 0, evictions = 0, peak_used = 0, peak_objects = 0, decision_hash = 0;
  u32 resident_cost = 0, ghost_cost = 0;
  double seconds = 0;  // CPU time
  bool timed_out = false;
};

inline double thread_seconds() {  // CPU time of this thread, so parallel replays do not disturb it
  timespec ts;
  clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts);
  return double(ts.tv_sec) + 1e-9 * double(ts.tv_nsec);
}

struct RunConfig {
  u64 limit = 0;    // 0 = whole trace
  u64 warmup = 0;   // requests excluded from the counters
  u64 capacity = 0; // C = B - F
  double timeout = 0;
  std::vector<std::pair<u64, u32>>* log = nullptr;
};

template <class P>
Result simulate(P& p, const Trace& tr, const RunConfig& cfg) {
  const u64 n = cfg.limit ? std::min(cfg.limit, tr.n) : tr.n;
  RQ_CHECK(n < NIL, "trace too long for 32-bit clocks");
  RQ_CHECK(cfg.warmup < n || n == 0, "warm-up covers the whole trace");
  const Costs cost = p.costs();
  Ledger led(tr.n_ids, cost.resident);
  led.set_log(cfg.log);
  Result r;
  r.resident_cost = cost.resident;
  r.ghost_cost = cost.ghost;
  const auto t0 = std::chrono::steady_clock::now();
  const double cpu0 = thread_seconds();
  for (u64 i = 0; i < n; ++i) {
    if (i + 24 < n) {  // simulator speed only: warm the lookup tables of upcoming requests
      led.prefetch(tr.req[i + 24].id);
      p.prefetch_slot(tr.req[i + 24].id);
      p.prefetch_entry(tr.req[i + 8].id);
    }
    const Req q = tr.req[i];
    const u64 t = i + 1;
    const bool expected = led.resident(q.id);
    const bool hit = p.hit(q.id, t);
    RQ_CHECK(hit == expected, "membership mismatch for key %u at t=%llu", q.id, (unsigned long long)t);
    if (!hit) {
      if (u64(q.size) + cost.resident > cfg.capacity) {
        ++r.oversized;
      } else {
        p.miss(q.id, q.size, t, led);
        led.admitted(q.id, q.size);
        if constexpr (std::is_same_v<P, Gdsf>)
          if (p.insert_first()) p.settle(t, led);
      }
    }
    const u64 used = led.resident_bytes() + cost.ghost * p.ghosts();
    RQ_CHECK(used <= cfg.capacity, "over budget at t=%llu: %llu > %llu", (unsigned long long)t,
             (unsigned long long)used, (unsigned long long)cfg.capacity);
    r.peak_used = std::max(r.peak_used, used);
    r.peak_objects = std::max(r.peak_objects, led.objects());
    if (i >= cfg.warmup) {
      ++r.requests;
      r.bytes += q.size;
      if (!hit) {
        ++r.misses;
        r.missed_bytes += q.size;
      }
    }
    if (cfg.timeout > 0 && (i & 0xFFFFF) == 0xFFFFF) {
      const std::chrono::duration<double> dt = std::chrono::steady_clock::now() - t0;
      if (dt.count() > cfg.timeout) {
        r.timed_out = true;
        break;
      }
    }
  }
  r.seconds = thread_seconds() - cpu0;
  r.evictions = led.evictions();
  r.decision_hash = led.decision_hash();
  return r;
}

inline std::vector<u32> next_uses(const Trace& tr, u64 limit) {  // offline references only
  const u64 n = limit ? std::min(limit, tr.n) : tr.n;
  std::vector<u32> next(n + 1, 0), seen(tr.n_ids, 0);
  for (u64 t = n; t >= 1; --t) {
    const u32 id = tr.req[t - 1].id;
    next[t] = seen[id];
    seen[id] = static_cast<u32>(t);
  }
  return next;
}

inline std::vector<std::string> split(const std::string& s, char sep) {
  std::vector<std::string> out;
  std::string cur;
  for (char c : s)
    if (c == sep) {
      out.push_back(cur);
      cur.clear();
    } else {
      cur += c;
    }
  out.push_back(cur);
  return out;
}

// policy: name; args: policy specific, see rq2/engine.py
inline Result run_policy(const Trace& tr, const std::string& policy, const std::string& args, bool metadata, u64 budget,
                         u64 seed, RunConfig cfg) {
  const u64 fixed = metadata ? FIXED_BYTES : 0;
  RQ_CHECK(budget > fixed, "budget %llu does not cover the header", (unsigned long long)budget);
  cfg.capacity = budget - fixed;
  const u64 C = cfg.capacity;
  const u32 ids = tr.n_ids;
  const bool md = metadata;
  if (policy == "fifo") { Fifo p(ids, C, md); return simulate(p, tr, cfg); }
  if (policy == "lru") { Lru p(ids, C, md); return simulate(p, tr, cfg); }
  if (policy == "lfu") { Lfu p(ids, C, md); return simulate(p, tr, cfg); }
  if (policy == "random") { Random p(ids, C, md, seed); return simulate(p, tr, cfg); }
  if (policy == "clock") { Clock p(ids, C, md); return simulate(p, tr, cfg); }
  if (policy == "sieve") { Sieve p(ids, C, md); return simulate(p, tr, cfg); }
  if (policy == "gdsf") {
    Gdsf p(ids, C, md, args == "footprint", args == "insert_first");
    RQ_CHECK(args.empty() || args == "footprint" || args == "insert_first", "bad gdsf args '%s'", args.c_str());
    return simulate(p, tr, cfg);
  }
  if (policy == "s3fifo") {
    S3Params sp;
    if (!args.empty()) {
      const auto a = split(args, ',');
      RQ_CHECK(a.size() == 4, "s3fifo args: small,ghost,threshold,paper");
      sp.small = std::stod(a[0]);
      sp.ghost = std::stod(a[1]);
      sp.threshold = static_cast<u32>(std::stoul(a[2]));
      sp.paper = a[3] == "1";
    }
    S3Fifo p(ids, C, md, sp);
    return simulate(p, tr, cfg);
  }
  if (policy == "arc") {
    const bool lcs = args == "libcachesim";
    RQ_CHECK(args.empty() || lcs || args == "unscaled", "bad arc args '%s'", args.c_str());
    Arc p(ids, C, md, ArcParams{args.empty(), !lcs});
    return simulate(p, tr, cfg);
  }
  if (policy == "rule") {  // args: K|rpn
    const auto a = split(args, '|');
    RQ_CHECK(a.size() == 2, "rule args: K|rpn");
    RuleScorer sc{Program::parse(a[1])};
    const Costs c{md ? BASE_BYTES + sc.prog.state_bytes() : 0, 0};
    Sampled<RuleScorer> p(ids, C, c, seed, static_cast<u32>(std::stoul(a[0])), sc);
    return simulate(p, tr, cfg);
  }
  if (policy == "oracle") {  // args: K|dist or K|size, offline reference
    const auto a = split(args, '|');
    RQ_CHECK(a.size() == 2 && (a[1] == "dist" || a[1] == "size"), "oracle args: K|dist or K|size");
    const auto next = next_uses(tr, cfg.limit);
    OracleScorer sc{next.data(), a[1] == "size"};
    Sampled<OracleScorer> p(ids, C, {md ? BASE_BYTES : 0, 0}, seed, static_cast<u32>(std::stoul(a[0])), sc);
    return simulate(p, tr, cfg);
  }
  die(__FILE__, __LINE__, "unknown policy '%s'", policy.c_str());
}

}  // namespace rq
