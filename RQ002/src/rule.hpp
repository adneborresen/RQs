// The rule language: programs in reverse Polish notation, evaluated on eight
// candidates at a time. Parsing, limits and canonical forms live in rq2/dsl.py.
#pragma once
#include <sstream>

#include "common.hpp"

namespace rq {

constexpr int LANES = 8;
typedef double vd __attribute__((vector_size(64)));
typedef i64 vi __attribute__((vector_size(64)));

enum Feature { AGE = 0, RES = 1, HITS = 2, SIZE = 3, GAP = 4, N_FEATURES = 5 };
inline const char* const FEATURE_NAMES[N_FEATURES] = {"age", "res", "hits", "size", "gap"};

struct Program {
  enum Code : u8 { FEAT, CONST, ADD, SUB, MUL, DIV, LT, GT, MIN, MAX, IF };
  struct Op {
    Code code;
    u8 feature;
    double value;
  };
  static constexpr int MAX_NODES = 31;
  static constexpr int MAX_STACK = 32;

  std::vector<Op> ops;
  bool uses[N_FEATURES] = {false, false, false, false, false};

  // Tokens separated by blanks: feature names, numbers, + - * / < > min max if
  static Program parse(const std::string& text, int max_nodes = MAX_NODES) {
    Program p;
    std::istringstream in(text);
    std::string tok;
    int depth = 0, peak = 0;
    while (in >> tok) {
      Op op{CONST, 0, 0.0};
      int pops = 0;
      bool known = false;
      for (int f = 0; f < N_FEATURES; ++f)
        if (tok == FEATURE_NAMES[f]) {
          op.code = FEAT;
          op.feature = static_cast<u8>(f);
          p.uses[f] = true;
          known = true;
        }
      if (!known) {
        static const std::pair<const char*, Code> BIN[] = {{"+", ADD}, {"-", SUB}, {"*", MUL}, {"/", DIV},
                                                           {"<", LT},  {">", GT},  {"min", MIN}, {"max", MAX}};
        for (const auto& b : BIN)
          if (tok == b.first) {
            op.code = b.second;
            pops = 2;
            known = true;
          }
      }
      if (!known && tok == "if") {
        op.code = IF;
        pops = 3;
        known = true;
      }
      if (!known) {
        char* end = nullptr;
        op.value = std::strtod(tok.c_str(), &end);
        RQ_CHECK(end && *end == 0 && std::isfinite(op.value), "bad token '%s'", tok.c_str());
        RQ_CHECK(std::fabs(op.value) <= 1e9, "constant out of range: %s", tok.c_str());
      }
      RQ_CHECK(depth >= pops, "stack underflow in rule '%s'", text.c_str());
      depth += 1 - pops;
      peak = std::max(peak, depth);
      p.ops.push_back(op);
    }
    RQ_CHECK(depth == 1, "rule '%s' leaves %d values", text.c_str(), depth);
    RQ_CHECK(peak <= MAX_STACK, "rule is too deep");
    RQ_CHECK(static_cast<int>(p.ops.size()) <= max_nodes, "rule has %zu nodes, limit %d", p.ops.size(), max_nodes);
    return p;
  }

  // Bytes of per-object history this rule has to store: 4 for each of the last
  // access time (age, gap default), insertion time, hit count and gap.
  u32 state_bytes() const {
    const bool last = uses[AGE] || uses[GAP];
    return 4u * (u32(last) + u32(uses[RES]) + u32(uses[HITS]) + u32(uses[GAP]));
  }

  vd eval(const vd* f) const {
    vd st[MAX_STACK + 1];
    int sp = 0;
    const vd one = splat(1.0), zero = splat(0.0);
    for (const Op& op : ops) {
      switch (op.code) {
        case FEAT: st[sp++] = f[op.feature]; break;
        case CONST: st[sp++] = splat(op.value); break;
        case ADD: --sp; st[sp - 1] = st[sp - 1] + st[sp]; break;
        case SUB: --sp; st[sp - 1] = st[sp - 1] - st[sp]; break;
        case MUL: --sp; st[sp - 1] = st[sp - 1] * st[sp]; break;
        case DIV: --sp; st[sp - 1] = st[sp - 1] / pick(st[sp] == zero, one, st[sp]); break;
        case LT: --sp; st[sp - 1] = pick(st[sp - 1] < st[sp], one, zero); break;
        case GT: --sp; st[sp - 1] = pick(st[sp - 1] > st[sp], one, zero); break;
        case MIN: --sp; st[sp - 1] = pick(st[sp] < st[sp - 1], st[sp], st[sp - 1]); break;
        case MAX: --sp; st[sp - 1] = pick(st[sp - 1] < st[sp], st[sp], st[sp - 1]); break;
        case IF: sp -= 2; st[sp - 1] = pick(st[sp - 1] > zero, st[sp], st[sp + 1]); break;
      }
    }
    return st[0];
  }

  static vd splat(double x) { return vd{x, x, x, x, x, x, x, x}; }
  static vd pick(vi mask, vd a, vd b) { return (vd)(((vi)a & mask) | ((vi)b & ~mask)); }
};

}  // namespace rq
