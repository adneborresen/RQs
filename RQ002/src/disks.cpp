// Reads the two published forms of a disk log side by side: one has every request, the other its operation and its true length.
//
//   disks --lcs FILE --log FILE --unit BYTES [--requests N] [--most M] [--reads OUT] [--lengths OUT] [--blocks OUT]
//
// --log   the file that the tests used (oracleGeneral): a record per request {u32 time, u64 address, u32 length, i64 next}. An address
//         counts --unit bytes: 512 in the CloudPhysics logs, 1 in all others. There is no operation in it, and in some logs an
//         address always has the length of its first request.
// --lcs   the same log in libCacheSim's LCS format, version 2: 8 KB of header, then a record for every 4 KB block of every request
//         {u32 time, u64 block, u32 4096, u8 operation, u24, i64 next}.
// `next` is the time of the next access; it is skipped and never stored. Both files keep the order of the log. The blocks may be counted
// from another base; the first request tells which. A few logs round their times differently, so one second of difference is allowed.
//
// A request has ceil(length / 4096) blocks, wherever in its first block it starts. It is taken to have that many if the next request
// then starts where it should. If not, the published length is an earlier one, and the request has the consecutive blocks up to the
// start of the next request. Where two cuts are possible, the one with which more of the next requests fit wins. A request that fits
// nowhere is "lost", and the reading goes on where the next ones fit. If only one file has a request, the one before it is lost, too,
// because nothing says where it ends.
//
// Written are, each as a trace of its own:
//   --reads    the first N reads among the first M requests, no writes; an address keeps the length of its first read
//   --lengths  the first N requests, reads and writes; address and number of blocks together name the object
//   --blocks   the first N blocks of 4,096 bytes, reads and writes
// The summary counts what the first N requests are, and how far the search for reads went.
#include <zstd.h>

#include <deque>
#include <functional>
#include <unordered_map>

#include "common.hpp"

using namespace rq;

namespace {

constexpr u32 READ = 12, WRITE = 13, BLOCK = 4096;
constexpr std::size_t LONGEST = 1 << 16;   // blocks of one request
constexpr std::size_t FARTHEST = 1 << 20;  // blocks to skip in search of the next request
constexpr int AHEAD = 12;                  // requests to try before one of several cuts is chosen

class Zstd {  // the decompressed bytes of a file
 public:
  explicit Zstd(const std::string& path) : f_(std::fopen(path.c_str(), "rb")), d_(ZSTD_createDStream()), in_(ZSTD_DStreamInSize()), out_(1 << 22) {
    RQ_CHECK(f_, "cannot read %s", path.c_str());
    ZSTD_DCtx_setParameter(d_, ZSTD_d_windowLogMax, 31);
  }
  bool read(void* to, std::size_t n) {  // false at the end of the file
    for (std::size_t got = 0; got < n;) {
      if (at_ == have_ && !fill()) {
        RQ_CHECK(got == 0 && open_ == 0, "the input breaks off");
        return false;
      }
      const std::size_t k = std::min(n - got, have_ - at_);
      std::memcpy(static_cast<char*>(to) + got, out_.data() + at_, k);
      got += k;
      at_ += k;
    }
    return true;
  }

 private:
  bool fill() {
    at_ = have_ = 0;
    while (have_ == 0) {
      if (ib_.pos == ib_.size && !more_) {
        ib_ = {in_.data(), std::fread(in_.data(), 1, in_.size(), f_), 0};
        if (ib_.size == 0) return false;
      }
      ZSTD_outBuffer ob{out_.data(), out_.size(), 0};
      open_ = ZSTD_decompressStream(d_, &ob, &ib_);
      RQ_CHECK(!ZSTD_isError(open_), "zstd: %s", ZSTD_getErrorName(open_));
      have_ = ob.pos;
      more_ = ob.pos == ob.size;
    }
    return true;
  }
  std::FILE* f_;
  ZSTD_DStream* d_;
  std::vector<char> in_, out_;
  ZSTD_inBuffer ib_{nullptr, 0, 0};
  std::size_t at_ = 0, have_ = 0, open_ = 0;
  bool more_ = false;
};

struct Block {
  u64 number;
  u32 time, op;
};

class Blocks {  // the LCS file, with a view ahead
 public:
  explicit Blocks(const std::string& path) : z_(path) {
    std::vector<u64> head(1024);
    RQ_CHECK(z_.read(head.data(), 8192) && head[0] == 0x123456789abcdef0ull && head[1] == 2, "%s is not an LCS file of version 2", path.c_str());
  }
  const Block* peek(std::size_t k) {  // the k-th block from here, null behind the end
    while (at_ + k >= buf_.size()) {
      if (end_) return nullptr;
      if (at_ > (1u << 20)) {
        buf_.erase(buf_.begin(), buf_.begin() + std::ptrdiff_t(at_));
        at_ = 0;
      }
      char r[28];
      if (!z_.read(r, sizeof r)) {
        end_ = true;
        continue;
      }
      Block b;
      u32 size;
      std::memcpy(&b.time, r, 4);
      std::memcpy(&b.number, r + 4, 8);
      std::memcpy(&size, r + 12, 4);
      b.op = u8(r[16]);
      RQ_CHECK(size == BLOCK, "a block of %u bytes", size);
      RQ_CHECK(b.op == READ || b.op == WRITE, "operation %u", b.op);
      buf_.push_back(b);
    }
    return &buf_[at_ + k];
  }
  void skip(std::size_t k) { at_ += k; }

 private:
  Zstd z_;
  std::vector<Block> buf_;
  std::size_t at_ = 0;
  bool end_ = false;
};

struct Request {
  u64 address;
  u32 time, length;
};

class Requests {  // the other file, with a view ahead
 public:
  explicit Requests(const std::string& path) : z_(path) {}
  const Request* peek(std::size_t k) {  // the k-th request from here, null behind the end
    while (ahead_.size() <= k && !end_) {
      char b[24];
      if (!z_.read(b, sizeof b)) {
        end_ = true;
        break;
      }
      Request r;
      std::memcpy(&r.time, b, 4);
      std::memcpy(&r.address, b + 4, 8);
      std::memcpy(&r.length, b + 12, 4);
      ahead_.push_back(r);
    }
    return k < ahead_.size() ? &ahead_[k] : nullptr;
  }
  void skip() { ahead_.pop_front(); }

 private:
  Zstd z_;
  std::deque<Request> ahead_;
  bool end_ = false;
};

struct Mix {
  std::size_t operator()(u64 x) const {
    x *= 0x9E3779B97F4A7C15ull;
    return x ^ (x >> 32);
  }
};

struct Reading {  // objects numbered by first appearance, each with the size of its first request
  std::string path;
  std::unordered_map<u64, u32, Mix> known;
  std::vector<u32> size;
  std::vector<Req> reqs;
  void add(u64 name, u32 bytes) {
    const auto [it, fresh] = known.try_emplace(name, u32(size.size()));
    if (fresh) size.push_back(bytes);
    reqs.push_back({it->second, size[it->second]});
  }
  void write() const {
    if (path.empty()) return;
    TraceHeader h{};
    std::memcpy(h.magic, "RQT1", 4);
    h.n_ids = u32(size.size());
    h.n_req = reqs.size();
    std::FILE* f = std::fopen(path.c_str(), "wb");
    RQ_CHECK(f && std::fwrite(&h, sizeof h, 1, f) == 1 && std::fwrite(reqs.data(), sizeof(Req), reqs.size(), f) == reqs.size() && std::fclose(f) == 0,
             "cannot write %s", path.c_str());
  }
};

struct Counts {
  u64 requests = 0, lost = 0, reads = 0, blocks = 0, blocks_read = 0, other_length = 0, reads_of_other_length = 0;
};

}  // namespace

int main(int argc, char** argv) {
  std::string lcs, published;
  Reading reads, lengths, in_blocks;
  u64 unit = 0, limit = 5'000'000, most = 60'000'000, show = 0;
  for (int i = 1; i + 1 < argc; i += 2) {
    const std::string a = argv[i], v = argv[i + 1];
    if (a == "--lcs") lcs = v;
    else if (a == "--log") published = v;
    else if (a == "--unit") unit = std::stoull(v);
    else if (a == "--requests") limit = std::stoull(v);
    else if (a == "--most") most = std::stoull(v);
    else if (a == "--reads") reads.path = v;
    else if (a == "--lengths") lengths.path = v;
    else if (a == "--blocks") in_blocks.path = v;
    else if (a == "--show-lost") show = std::stoull(v);
    else die(__FILE__, __LINE__, "unknown option %s", a.c_str());
  }
  RQ_CHECK(argc % 2 == 1 && !lcs.empty() && !published.empty() && unit, "--lcs, --log and --unit are required");
  Blocks blocks(lcs);
  Requests log(published);
  RQ_CHECK(log.peek(0) && blocks.peek(0), "an empty log");
  const u64 base = blocks.peek(0)->number - log.peek(0)->address * unit / BLOCK;
  const auto start = [&](const Request* x) { return x->address * unit / BLOCK + base; };
  const auto starts = [&](std::size_t at, const Request* x) {  // can request x start at this block? null stands for the end of the log
    const Block* b = blocks.peek(at);
    return x ? b && b->number == start(x) && b->time - x->time + 1 <= 2 : !b;
  };
  const auto usual = [&](const Request* x) { return (std::size_t(std::max(x->length, 1u)) + BLOCK - 1) / BLOCK; };
  // Lengths, in blocks, that request i can have if it starts at block `at`: the published one, up to the start of the next request, and
  // as far as the numbers of the blocks go on without a gap. After each of them the next request has to start.
  const auto candidates = [&](std::size_t at, std::size_t i, std::size_t out[3]) {
    const Request *x = log.peek(i), *next = log.peek(i + 1);
    const u64 first = start(x);
    const Block head = *blocks.peek(at);
    std::size_t run = 0, n_out = 0;
    const auto reaches = [&](std::size_t k) {
      for (const Block* b; run < k; ++run)
        if (!(b = blocks.peek(at + run)) || b->number != first + run || b->time != head.time || b->op != head.op) return false;
      return true;
    };
    const auto offer = [&](std::size_t k) {
      if (k && reaches(k) && starts(at + k, next) && std::find(out, out + n_out, k) == out + n_out) out[n_out++] = k;
    };
    offer(usual(x));
    if (next && start(next) > first && start(next) - first <= LONGEST) offer(std::size_t(start(next) - first));
    while (run < LONGEST && reaches(run + 1)) {}
    offer(run);
    return n_out;
  };
  // How many of the next `depth` requests can be placed one after the other, if request i starts at block `at`.
  std::function<int(std::size_t, std::size_t, int)> placed = [&](std::size_t at, std::size_t i, int depth) {
    if (!depth || !log.peek(i)) return depth;  // the end of the log is a perfect fit
    if (!starts(at, log.peek(i))) return 0;
    std::size_t c[3];
    const std::size_t n_c = candidates(at, i, c);
    int best = 0;
    for (std::size_t j = 0; j < n_c && best < depth; ++j) best = std::max(best, 1 + placed(at + c[j], i + 1, depth - 1));
    return best;
  };

  Counts all;                                      // of the first `limit` requests
  std::unordered_map<u64, u32, Mix> first_length;  // blocks of the first request to an address
  u64 n = 0, n_reads = 0, lost = 0, passed = 0, read_passed = 0;
  const auto pass = [&](std::size_t k) {  // these blocks are done
    for (std::size_t j = 0; j < k; ++j) {
      const Block* b = blocks.peek(j);
      ++passed;
      read_passed += b->op == READ;
      if (!in_blocks.path.empty() && in_blocks.reqs.size() < limit) in_blocks.add(b->number, BLOCK);
    }
    blocks.skip(k);
  };
  for (; log.peek(0) && (n < limit || (!reads.path.empty() && n_reads < limit && n < most)); log.skip(), ++n) {
    const Request r = *log.peek(0);
    const bool counted = n < limit;
    all.requests += counted;
    std::size_t c[3], k = 0;
    if (starts(0, &r)) {
      const std::size_t n_c = candidates(0, 0, c);
      int best = -1;
      for (std::size_t j = 0; j < n_c; ++j)
        if (const int p = n_c == 1 ? 0 : placed(c[j], 1, AHEAD); p > best) best = p, k = c[j];
    }
    if (!k) {
      ++lost;
      all.lost += counted;
      RQ_CHECK(lost < 100 + n / 100, "the two files do not hold the same requests: %llu of %llu are lost", (unsigned long long)lost, (unsigned long long)(n + 1));
      std::size_t j = 0;
      const auto found = [&] { return starts(j, log.peek(1)) && placed(j, 1, 4) == 4; };
      while (j < FARTHEST && blocks.peek(j) && !found()) ++j;
      if (!found()) j = 0;  // only one file has the next request, too
      if (show) {
        --show;
        std::fprintf(stderr, "lost: request %llu, time %u, block %llu, %u bytes; next block %llu; %zu blocks skipped\n", (unsigned long long)n, r.time, (unsigned long long)start(&r),
                     r.length, (unsigned long long)(blocks.peek(0) ? blocks.peek(0)->number : 0), j);
      }
      pass(j);
      continue;
    }
    const bool as_published = k == usual(&r), read = blocks.peek(0)->op == READ;
    const u32 bytes = as_published ? r.length : u32(k * BLOCK);
    if (counted) {
      const bool other = first_length.try_emplace(r.address, u32(k)).first->second != k;
      all.reads += read;
      all.blocks += k;
      all.blocks_read += read ? k : 0;
      all.other_length += other;
      all.reads_of_other_length += read && other;
      if (!lengths.path.empty()) lengths.add((r.address + 1) * 0xD6E8FEB86659FD93ull + k, bytes);  // two of 5 million collide with probability 1e-6
    }
    if (read && n_reads < limit) {
      ++n_reads;
      if (!reads.path.empty()) reads.add(r.address, bytes);
    }
    pass(k);
  }
  const bool ended = !log.peek(0);
  while (ended && blocks.peek(0)) pass(1);
  RQ_CHECK(ended || in_blocks.path.empty() || in_blocks.reqs.size() == limit, "fewer blocks than requests");
  reads.write();
  lengths.write();
  in_blocks.write();
  std::printf("{\"requests\": %llu, \"lost\": %llu, \"reads\": %llu, \"blocks\": %llu, \"blocks_read\": %llu, \"other_length\": %llu, "
              "\"reads_of_other_length\": %llu, \"addresses\": %zu, \"passed_for_reads\": %llu, \"reads_found\": %llu, \"lost_on_the_way\": %llu, "
              "\"ended\": %s, \"blocks_passed\": %llu, \"blocks_read_passed\": %llu}\n",
              (unsigned long long)all.requests, (unsigned long long)all.lost, (unsigned long long)all.reads, (unsigned long long)all.blocks, (unsigned long long)all.blocks_read,
              (unsigned long long)all.other_length, (unsigned long long)all.reads_of_other_length, first_length.size(), (unsigned long long)n, (unsigned long long)n_reads,
              (unsigned long long)lost, ended ? "true" : "false", (unsigned long long)passed, (unsigned long long)read_passed);
  return 0;
}
