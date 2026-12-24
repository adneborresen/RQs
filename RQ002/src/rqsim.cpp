// Command line front end. Used through rq2/engine.py.
//
//   rqsim run  <jobs.tsv> <threads>   one line per job, results on stdout
//   rqsim log  <trace> <limit> <budget> <metadata> <seed> <policy> <args>
//   rqsim stats <trace> <limit> <prefix>
//   rqsim diagnose <trace> <limit> <warmup> <budget> <seed> <rpn>
//   rqsim diagnose-program <trace> <limit> <warmup> <budget> <args>
#include <atomic>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <thread>

#include "policysmith.hpp"
#include "pool.hpp"
#include "program.hpp"
#include "relatives.hpp"
#include "simulate.hpp"

using namespace rq;

namespace {

Result run_any(const Trace& tr, const std::string& policy, const std::string& args, bool metadata, u64 budget, u64 seed,
               const RunConfig& cfg) {
  if (policy == "program") return run_program(tr, args, metadata, budget, cfg);
  if (policy == "policysmith") return run_policysmith(tr, args, metadata, budget, cfg);
  if (policy == "pooled") return run_pooled(tr, args, metadata, budget, seed, cfg);
  if (is_relative(policy)) return run_relative(tr, policy, args, metadata, budget, seed, cfg);
  return run_policy(tr, policy, args, metadata, budget, seed, cfg);
}

struct Job {
  std::string id, trace, policy, args;
  u64 limit, warmup, budget, seed;
  bool metadata;
  double timeout;
};

int cmd_run(int argc, char** argv) {
  RQ_CHECK(argc == 4, "usage: rqsim run <jobs.tsv> <threads>");
  std::vector<Job> jobs;
  std::map<std::string, std::unique_ptr<Trace>> traces;
  std::ifstream in(argv[2]);
  RQ_CHECK(in.good(), "cannot read %s", argv[2]);
  std::string line;
  while (std::getline(in, line)) {
    if (line.empty()) continue;
    const auto f = split(line, '\t');
    RQ_CHECK(f.size() == 10, "bad job line (%zu fields): %s", f.size(), line.c_str());
    jobs.push_back({f[0], f[1], f[7], f[8], std::stoull(f[2]), std::stoull(f[3]), std::stoull(f[4]),
                    std::stoull(f[6]), f[5] == "1", std::stod(f[9])});
    if (!traces.count(f[1])) traces[f[1]] = std::make_unique<Trace>(f[1]);
  }
  const int threads = std::max(1, std::atoi(argv[3]));
  std::atomic<std::size_t> next{0};
  std::mutex out;
  auto work = [&] {
    for (std::size_t i; (i = next.fetch_add(1)) < jobs.size();) {
      const Job& j = jobs[i];
      RunConfig cfg;
      cfg.limit = j.limit;
      cfg.warmup = j.warmup;
      cfg.timeout = j.timeout;
      const Result r = run_any(*traces.at(j.trace), j.policy, j.args, j.metadata, j.budget, j.seed, cfg);
      std::lock_guard<std::mutex> g(out);
      std::printf("%s\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%016llx\t%u\t%u\t%.4f\t%d\n", j.id.c_str(),
                  (unsigned long long)r.requests, (unsigned long long)r.misses, (unsigned long long)r.bytes,
                  (unsigned long long)r.missed_bytes, (unsigned long long)r.oversized, (unsigned long long)r.evictions,
                  (unsigned long long)r.peak_used, (unsigned long long)r.peak_objects,
                  (unsigned long long)r.decision_hash, r.resident_cost, r.ghost_cost, r.seconds, int(r.timed_out));
    }
  };
  std::vector<std::thread> pool;
  for (int k = 0; k < threads; ++k) pool.emplace_back(work);
  for (auto& th : pool) th.join();
  return 0;
}

int cmd_log(int argc, char** argv) {
  RQ_CHECK(argc == 9, "usage: rqsim log <trace> <limit> <budget> <metadata> <seed> <policy> <args>");
  Trace tr(argv[2]);
  std::vector<std::pair<u64, u32>> log;
  RunConfig cfg;
  cfg.limit = std::stoull(argv[3]);
  cfg.log = &log;
  const Result r = run_any(tr, argv[7], argv[8], argv[5][0] == '1', std::stoull(argv[4]), std::stoull(argv[6]), cfg);
  std::printf("requests %llu misses %llu bytes %llu missed_bytes %llu\n", (unsigned long long)r.requests,
              (unsigned long long)r.misses, (unsigned long long)r.bytes, (unsigned long long)r.missed_bytes);
  for (const auto& e : log) std::printf("%llu %u\n", (unsigned long long)e.first, e.second);
  return 0;
}

int cmd_stats(int argc, char** argv) {
  RQ_CHECK(argc == 5, "usage: rqsim stats <trace> <limit> <prefix>");
  Trace tr(argv[2]);
  const u64 lim = std::stoull(argv[3]), prefix = std::stoull(argv[4]);
  const u64 n = lim ? std::min(lim, tr.n) : tr.n;
  std::vector<u32> count(tr.n_ids, 0), size(tr.n_ids, 0);
  u64 prefix_bytes = 0, prefix_ids = 0, total_bytes = 0, cold_after = 0, req_bytes = 0;
  for (u64 i = 0; i < n; ++i) {
    const Req q = tr.req[i];
    RQ_CHECK(q.size > 0, "empty object at request %llu", (unsigned long long)i);
    RQ_CHECK(count[q.id] == 0 || size[q.id] == q.size, "key %u changes size", q.id);
    req_bytes += q.size;
    if (count[q.id]++ == 0) {
      size[q.id] = q.size;
      total_bytes += q.size;
      if (i < prefix) {
        prefix_bytes += q.size;
        ++prefix_ids;
      } else {
        ++cold_after;
      }
    }
  }
  std::vector<u32> s;
  u64 ids = 0, once = 0;
  for (u32 k = 0; k < tr.n_ids; ++k)
    if (count[k]) {
      ++ids;
      once += count[k] == 1;
      s.push_back(size[k]);
    }
  std::sort(s.begin(), s.end());
  auto pct = [&](double p) { return s.empty() ? 0u : s[std::min(s.size() - 1, std::size_t(p * double(s.size())))]; };
  std::sort(count.begin(), count.end(), std::greater<u32>());
  u64 top = 0;
  for (u64 k = 0; k < std::max<u64>(1, ids / 100); ++k) top += count[k];
  std::printf(
      "{\"requests\": %llu, \"objects\": %llu, \"object_bytes\": %llu, \"request_bytes\": %llu, "
      "\"prefix_requests\": %llu, \"prefix_objects\": %llu, \"prefix_bytes\": %llu, "
      "\"first_requests_after_prefix\": %llu, \"objects_requested_once\": %llu, \"requests_to_top_1pct\": %llu, "
      "\"size_p10\": %u, \"size_p50\": %u, \"size_p90\": %u, \"size_p99\": %u, \"size_max\": %u}\n",
      (unsigned long long)n, (unsigned long long)ids, (unsigned long long)total_bytes, (unsigned long long)req_bytes,
      (unsigned long long)prefix, (unsigned long long)prefix_ids, (unsigned long long)prefix_bytes,
      (unsigned long long)cold_after, (unsigned long long)once, (unsigned long long)top, pct(.1), pct(.5), pct(.9),
      pct(.99), s.empty() ? 0u : s.back());
  return 0;
}

// Development-time diagnosis: replays a rule and uses the future (which the rule
// itself never sees) to find evictions that a better choice from the same eight
// candidates would have avoided.
struct DiagnosingScorer {
  RuleScorer rule;
  const u32* next_use;
  u64 warmup;
  struct Case {
    u64 t;
    Entry victim, better;
    u32 victim_next;
  };
  struct Tally {
    u64 evictions = 0, returned = 0, avoidable = 0;
    std::vector<Case> cases;
    Rng pick{12345};
  };
  Tally* tally;
  static constexpr bool observing = true;
  void score(const Entry* const* c, int n, u64 t, double* out) const { rule.score(c, n, t, out); }
  // A mistake is avoidable when the victim is requested again and the sample also
  // held an object of at least the same size that is never requested again.
  void observe(const Entry* const* c, int n, u32 best, u64 t) {
    if (t <= warmup) return;
    ++tally->evictions;
    const u32 back = next_use[c[best]->last];
    if (!back) return;
    ++tally->returned;
    for (int i = 0; i < n; ++i)
      if (!next_use[c[i]->last] && c[i]->size >= c[best]->size) {
        ++tally->avoidable;
        const Case k{t, *c[best], *c[i], back};
        constexpr u64 KEEP = 4000;  // reservoir sample
        if (tally->cases.size() < KEEP) {
          tally->cases.push_back(k);
        } else {
          const u64 j = tally->pick.next() % tally->avoidable;
          if (j < KEEP) tally->cases[j] = k;
        }
        return;
      }
  }
};

int cmd_diagnose(int argc, char** argv) {
  RQ_CHECK(argc == 8, "usage: rqsim diagnose <trace> <limit> <warmup> <budget> <seed> <rpn>");
  Trace tr(argv[2]);
  RunConfig cfg;
  cfg.limit = std::stoull(argv[3]);
  cfg.warmup = std::stoull(argv[4]);
  cfg.capacity = std::stoull(argv[5]) - FIXED_BYTES;
  const auto next = next_uses(tr, cfg.limit);
  DiagnosingScorer::Tally tally;
  DiagnosingScorer sc{{Program::parse(argv[7])}, next.data(), cfg.warmup, &tally};
  const Costs cost{BASE_BYTES + sc.rule.prog.state_bytes(), 0};
  Sampled<DiagnosingScorer> p(tr.n_ids, cfg.capacity, cost, std::stoull(argv[6]), 8, sc);
  const Result r = simulate(p, tr, cfg);
  std::printf("{\"requests\": %llu, \"misses\": %llu, \"evictions\": %llu, \"returned\": %llu, \"avoidable\": %llu, \"cases\": [",
              (unsigned long long)r.requests, (unsigned long long)r.misses, (unsigned long long)tally.evictions,
              (unsigned long long)tally.returned, (unsigned long long)tally.avoidable);
  auto feats = [](const Entry& e, u64 t) {
    const u64 age = t - e.last;
    std::printf("[%llu, %llu, %u, %u, %llu]", (unsigned long long)age, (unsigned long long)(t - e.ins), e.hits, e.size,
                (unsigned long long)(e.hits ? e.gap : age));
  };
  for (std::size_t i = 0; i < tally.cases.size(); ++i) {
    const auto& k = tally.cases[i];
    std::printf("%s{\"t\": %llu, \"back_in\": %llu, \"victim\": ", i ? ", " : "", (unsigned long long)k.t,
                (unsigned long long)(k.victim_next - k.t));
    feats(k.victim, k.t);
    std::printf(", \"better\": ");
    feats(k.better, k.t);
    std::printf("}");
  }
  std::printf("]}\n");
  return 0;
}

// The same for the extension. The comparison is with eight random residents that stayed.
int cmd_diagnose_program(int argc, char** argv) {
  RQ_CHECK(argc == 7, "usage: rqsim diagnose-program <trace> <limit> <warmup> <budget> <args>");
  Trace tr(argv[2]);
  RunConfig cfg;
  cfg.limit = std::stoull(argv[3]);
  cfg.warmup = std::stoull(argv[4]);
  const auto next = next_uses(tr, cfg.limit);
  using Rec = Programmed::Rec;
  struct Case {
    u64 t, back;
    Rec victim, better;
  };
  std::vector<Case> cases;
  u64 evictions = 0, returned = 0, avoidable = 0;
  Rng pick{12345};
  const Result r = run_program(tr, argv[6], true, std::stoull(argv[5]), cfg, [&](u64 t, const Rec& v, const Rec* const* o, u32 n) {
    if (t <= cfg.warmup) return;
    ++evictions;
    const u32 back = next[v.last];
    if (!back) return;
    ++returned;
    for (u32 i = 0; i < n; ++i)
      if (!next[o[i]->last] && o[i]->size >= v.size) {
        ++avoidable;
        const Case k{t, back - t, v, *o[i]};
        constexpr u64 KEEP = 4000;
        if (cases.size() < KEEP)
          cases.push_back(k);
        else if (const u64 j = pick.next() % avoidable; j < KEEP)
          cases[j] = k;
        return;
      }
  });
  std::printf("{\"requests\": %llu, \"misses\": %llu, \"evictions\": %llu, \"returned\": %llu, \"avoidable\": %llu, \"cases\": [",
              (unsigned long long)r.requests, (unsigned long long)r.misses, (unsigned long long)evictions,
              (unsigned long long)returned, (unsigned long long)avoidable);
  const auto feats = [](const Rec& e, u64 t) {
    std::printf("[%llu, %llu, %u, %u]", (unsigned long long)(t - e.last), (unsigned long long)(t - e.ins), e.hits, e.size);
  };
  for (std::size_t i = 0; i < cases.size(); ++i) {
    std::printf("%s{\"t\": %llu, \"back_in\": %llu, \"victim\": ", i ? ", " : "", (unsigned long long)cases[i].t,
                (unsigned long long)cases[i].back);
    feats(cases[i].victim, cases[i].t);
    std::printf(", \"better\": ");
    feats(cases[i].better, cases[i].t);
    std::printf("}");
  }
  std::printf("]}\n");
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  const std::string cmd = argc > 1 ? argv[1] : "";
  if (cmd == "run") return cmd_run(argc, argv);
  if (cmd == "log") return cmd_log(argc, argv);
  if (cmd == "stats") return cmd_stats(argc, argv);
  if (cmd == "diagnose") return cmd_diagnose(argc, argv);
  if (cmd == "diagnose-program") return cmd_diagnose_program(argc, argv);
  std::fprintf(stderr, "usage: rqsim run|log|stats|diagnose|diagnose-program ...\n");
  return 2;
}
