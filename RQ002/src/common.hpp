// Shared types, checks, random numbers and trace loading.
#pragma once
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <utility>
#include <vector>

namespace rq {

using u8 = std::uint8_t;
using u32 = std::uint32_t;
using u64 = std::uint64_t;
using i64 = std::int64_t;

constexpr u32 NIL = 0xFFFFFFFFu;

[[noreturn]] inline void die(const char* file, int line, const char* fmt, ...) {
  std::fprintf(stderr, "rqsim: %s:%d: ", file, line);
  va_list ap;
  va_start(ap, fmt);
  std::vfprintf(stderr, fmt, ap);
  va_end(ap);
  std::fputc('\n', stderr);
  std::exit(2);
}

// Always on, including in optimised builds: a wrong simulator is worse than a slow one.
#define RQ_CHECK(cond, ...)                                  \
  do {                                                       \
    if (__builtin_expect(!(cond), 0)) ::rq::die(__FILE__, __LINE__, __VA_ARGS__); \
  } while (0)

struct Rng {  // splitmix64, see docs/SIMULATOR_SPEC.md section 4
  u64 s;
  explicit Rng(u64 seed) : s(seed) {}
  u64 next() {
    s += 0x9E3779B97F4A7C15ull;
    u64 z = s;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
  }
  u32 draw(u32 n) { return static_cast<u32>(((next() >> 32) * n) >> 32); }
};

// One request. Keys are dense integers assigned in order of first appearance,
// which is a simulator convenience: policies only ever compare them for equality.
struct Req {
  u32 id;
  u32 size;
};

// File layout: 32-byte header, then n records of {u32 id, u32 size}, little endian.
struct TraceHeader {
  char magic[4];  // "RQT1"
  u32 n_ids;
  u64 n_req;
  u64 reserved[2];
};
static_assert(sizeof(TraceHeader) == 32);

class Trace {
 public:
  explicit Trace(const std::string& path) {
    const int fd = ::open(path.c_str(), O_RDONLY);
    RQ_CHECK(fd >= 0, "cannot open %s", path.c_str());
    struct stat st {};
    RQ_CHECK(::fstat(fd, &st) == 0, "cannot stat %s", path.c_str());
    len_ = static_cast<std::size_t>(st.st_size);
    RQ_CHECK(len_ >= sizeof(TraceHeader), "%s is too short", path.c_str());
    void* p = ::mmap(nullptr, len_, PROT_READ, MAP_SHARED, fd, 0);
    RQ_CHECK(p != MAP_FAILED, "cannot map %s", path.c_str());
    ::close(fd);
    base_ = p;
    const auto* h = static_cast<const TraceHeader*>(p);
    RQ_CHECK(std::memcmp(h->magic, "RQT1", 4) == 0, "%s: bad magic", path.c_str());
    RQ_CHECK(len_ == sizeof(TraceHeader) + h->n_req * sizeof(Req), "%s: size mismatch", path.c_str());
    n = h->n_req;
    n_ids = h->n_ids;
    req = reinterpret_cast<const Req*>(h + 1);
  }
  ~Trace() { ::munmap(base_, len_); }
  Trace(const Trace&) = delete;
  Trace& operator=(const Trace&) = delete;

  u64 n = 0;
  u32 n_ids = 0;
  const Req* req = nullptr;

 private:
  void* base_ = nullptr;
  std::size_t len_ = 0;
};

// Byte charges, see docs/MEMORY.md.
struct Costs {
  u32 resident;  // R
  u32 ghost;     // G
};
constexpr u32 FIXED_BYTES = 64;  // F
constexpr u32 BASE_BYTES = 20;   // key 8 + size 4 + hash chain 4 + hash bucket 4

// The harness's own view of the cache. Policies report evictions to it; it never
// trusts a policy's internal byte counts.
class Ledger {
 public:
  Ledger(u32 n_ids, u32 resident_bytes) : in_(n_ids, 0), R_(resident_bytes) {}

  void evicted(u64 t, u32 id, u32 size) {
    RQ_CHECK(in_[id], "evicted key %u is not resident (t=%llu)", id, (unsigned long long)t);
    in_[id] = 0;
    payload_ -= size;
    --objects_;
    ++evictions_;
    hash_ = (hash_ ^ (t * 0x100000001B3ull + id)) * 0x100000001B3ull;
    if (log_) log_->push_back({t, id});
  }
  void admitted(u32 id, u32 size) {
    RQ_CHECK(!in_[id], "key %u admitted twice", id);
    in_[id] = 1;
    payload_ += size;
    ++objects_;
  }
  bool resident(u32 id) const { return in_[id] != 0; }
  void prefetch(u32 id) const { __builtin_prefetch(&in_[id]); }
  u64 resident_bytes() const { return payload_ + R_ * objects_; }
  u64 payload() const { return payload_; }
  u64 objects() const { return objects_; }
  u64 evictions() const { return evictions_; }
  u64 decision_hash() const { return hash_; }
  void set_log(std::vector<std::pair<u64, u32>>* log) { log_ = log; }

 private:
  std::vector<u8> in_;
  u64 R_;
  u64 payload_ = 0;
  u64 objects_ = 0;
  u64 evictions_ = 0;
  u64 hash_ = 0xCBF29CE484222325ull;
  std::vector<std::pair<u64, u32>>* log_ = nullptr;
};

}  // namespace rq
