// Reads the two published forms of a disk log side by side: one has every request, the other its operation and its true length.
//
//   disks --lcs FILE --log FILE --unit BYTES [--base B] [--skip K] [--requests N] [--most M]
//         [--reads OUT] [--lengths OUT] [--blocks OUT] [--read-lengths OUT] [--read-blocks OUT] [--all OUT] [--operations OUT] [--places OUT]
//
// --log   the file that the tests used (oracleGeneral): a record per request {u32 time, u64 address, u32 length, i64 next}. An address
//         counts --unit bytes: 512 in the CloudPhysics logs, 1 in all others. There is no operation in it, and in some logs an
//         address always has the length of its first request.
// --lcs   the same log in libCacheSim's LCS format, version 2: 8 KB of header, then a record for every 4 KB block of every read and
//         write {u32 time, u64 block, u32 4096, u8 operation, u24, i64 next}. A request has ceil(length / 4096) blocks, wherever in its
//         first block it starts. The other commands to a disk have none. The first K records are ignored. The blocks count from B; if
//         that is not given, the first request is taken to be the one with the first block.
// `next` is the time of the next access; it is skipped and never stored.
//
// Both files keep the order of the log, so the blocks are dealt out to the requests by aligning two sequences. Of all ways to do this
// the cheapest counts: a request without blocks costs 10, another length than the published one 1, a second between the times of request
// and blocks 1, and a block that no request can have any more 1000.
//
// Written are, each as a trace of its own:
//   --reads    the first N reads among the first M requests, no writes; an address keeps the length of its first read
//   --lengths  the first N requests, reads and writes; address and number of blocks together name the object
//   --blocks   the first N blocks of 4,096 bytes, reads and writes
//   --read-lengths, --read-blocks   the same two without the writes: the reads of --reads, and the first N blocks read
//   --all, --operations   the first N requests as the tests replayed them (every address with the published length of its first request),
//              and next to it a file with one letter for each: r, w, or ? for other commands
//   --places   no trace: for each of the first N reads two u64, its address in bytes and its blocks (scripts/related_disks.py)
// The summary counts what the first N requests are, and how far the search for reads went.
#include <zstd.h>

#include <deque>
#include <functional>
#include <unordered_map>

#include "common.hpp"

using namespace rq;

namespace {

constexpr u32 READ = 12, WRITE = 13, BLOCK = 4096;
constexpr u64 LONGEST = 1 << 16;           // blocks of one request
constexpr u64 NONE = 10, EXTRA = 1000;     // the costs above
constexpr u64 MARGIN = 150;                // a way that costs so much more than the cheapest one is given up
constexpr u64 AHEAD = 12;                  // how many of the next requests may start where this one ends
constexpr std::size_t UNDECIDED = 1 << 13;  // requests; then the first half of them gets its blocks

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
  u64 number, run;  // run: where the row of blocks begins that this one continues, with one time, one operation and no gap in the numbers
  u32 time, op;
};

class Blocks {  // the LCS file; the blocks are counted from 0
 public:
  Blocks(const std::string& path, u64 skip) : z_(path) {
    std::vector<u64> head(1024);
    RQ_CHECK(z_.read(head.data(), 8192) && head[0] == 0x123456789abcdef0ull && head[1] == 2, "%s is not an LCS file of version 2", path.c_str());
    char r[28];
    for (; skip; --skip) RQ_CHECK(z_.read(r, sizeof r), "fewer blocks than --skip");
  }
  const Block* at(u64 i) {  // null behind the end; valid until the next call
    while (i - first_ >= buf_.size())
      if (end_ || !load()) return nullptr;
    return &buf_[i - first_];
  }
  bool in_a_row(u64 i, u64 k) {  // do blocks i to i + k - 1 belong together?
    const Block* b = at(i + k - 1);
    return b && b->run <= i;
  }
  void forget(u64 before) {
    if (before - first_ < (1u << 20)) return;
    buf_.erase(buf_.begin(), buf_.begin() + std::ptrdiff_t(before - first_));
    first_ = before;
  }

 private:
  bool load() {
    char r[28];
    if (!z_.read(r, sizeof r)) {
      end_ = true;
      return false;
    }
    Block b;
    u32 size;
    std::memcpy(&b.time, r, 4);
    std::memcpy(&b.number, r + 4, 8);
    std::memcpy(&size, r + 12, 4);
    b.op = u8(r[16]);
    RQ_CHECK(size == BLOCK, "a block of %u bytes", size);
    RQ_CHECK(b.op == READ || b.op == WRITE, "operation %u", b.op);
    const bool goes_on = !buf_.empty() && buf_.back().number + 1 == b.number && buf_.back().time == b.time && buf_.back().op == b.op;
    b.run = goes_on ? buf_.back().run : first_ + buf_.size();
    buf_.push_back(b);
    return true;
  }
  Zstd z_;
  std::vector<Block> buf_;
  u64 first_ = 0;
  bool end_ = false;
};

struct Request {
  u64 address;
  u32 time, length;
};

class Requests {  // the other file
 public:
  explicit Requests(const std::string& path) : z_(path) {}
  const Request* at(u64 i) {  // null behind the end; valid until the next call
    while (i - first_ >= buf_.size()) {
      char b[24];
      if (end_ || !z_.read(b, sizeof b)) {
        end_ = true;
        return nullptr;
      }
      Request r;
      std::memcpy(&r.time, b, 4);
      std::memcpy(&r.address, b + 4, 8);
      std::memcpy(&r.length, b + 12, 4);
      buf_.push_back(r);
    }
    return &buf_[i - first_];
  }
  void forget(u64 before) {
    for (; first_ < before; ++first_) buf_.pop_front();
  }

 private:
  Zstd z_;
  std::deque<Request> buf_;
  u64 first_ = 0;
  bool end_ = false;
};

u64 usual(const Request& x) { return (u64(std::max(x.length, 1u)) + BLOCK - 1) / BLOCK; }  // blocks according to the published length

struct Share {  // what a request gets: `extra` blocks belong to nobody, the next `blocks` to the request
  Request request;
  u64 extra, blocks;
};

class Dealer {  // the alignment, by dynamic programming over the position in the blocks
 public:
  Dealer(Requests& requests, Blocks& blocks, u64 unit, u64 base) : requests_(requests), blocks_(blocks), unit_(unit), base_(base) {}

  bool next(Share& s) {  // the requests one after another, false after the last
    if (ready_.empty()) {
      blocks_.forget(settled_);
      while (from_.size() <= UNDECIDED && requests_.at(done_ + from_.size() - 1)) step();
      if (from_.size() == 1) return false;
      decide();
    }
    s = ready_.front();
    ready_.pop_front();
    return true;
  }
  bool more() { return !ready_.empty() || requests_.at(done_); }

 private:
  struct Guess {
    u64 at, cost;       // the next block to deal out; what this way costs more than the cheapest one
    std::size_t parent;  // the guess before the request
    u64 blocks;         // what the request gets
  };

  u64 start(const Request& x) const { return x.address * unit_ / BLOCK + base_; }

  void step() {  // one more request
    const u64 n = done_ + from_.size() - 1;
    const Request x = *requests_.at(n);
    const std::size_t first = from_.back(), last = guess_.size();
    from_.push_back(last);
    u64 best = ~0ull;
    const auto add = [&](u64 at, u64 cost, std::size_t parent, u64 blocks) {
      best = std::min(best, cost);
      for (std::size_t i = last; i < guess_.size(); ++i)
        if (guess_[i].at == at) {
          if (cost < guess_[i].cost) guess_[i] = {at, cost, parent, blocks};
          return;
        }
      guess_.push_back({at, cost, parent, blocks});
    };
    for (std::size_t p = first; p < last; ++p) {
      u64 at = guess_[p].at, cost = guess_[p].cost;
      const Block* b = blocks_.at(at);
      for (; b && x.time > b->time + 1; b = blocks_.at(++at)) cost += EXTRA;  // no request to come can have this block
      add(at, cost + NONE, p, 0);
      if (!b || b->number != start(x) || b->time > x.time + 1) continue;
      cost += b->time != x.time;
      const auto cut = [&](u64 k) {
        if (k <= LONGEST && blocks_.in_a_row(at, k)) add(at + k, cost + (k != usual(x)), p, k);
      };
      cut(usual(x));
      for (u64 j = 1; j <= AHEAD; ++j)
        if (const Request* y = requests_.at(n + j); y && start(*y) > start(x)) cut(start(*y) - start(x));
      u64 all = 1;  // the whole row
      for (u64 k = LONGEST; k; k /= 2)
        if (all + k <= LONGEST && blocks_.in_a_row(at, all + k)) all += k;
      cut(all);
    }
    std::size_t kept = last;
    for (std::size_t i = last; i < guess_.size(); ++i)
      if (guess_[i].cost <= best + MARGIN) {
        guess_[kept] = guess_[i];
        guess_[kept++].cost -= best;
      }
    guess_.resize(kept);
  }

  void decide() {  // the oldest requests get what the cheapest way gives them, and the ways that disagree are given up
    const bool ended = !requests_.at(done_ + from_.size() - 1);
    const std::size_t steps = from_.size() - 1, last = from_.back(), settled = ended ? steps : steps / 2;
    if (ended)
      for (std::size_t i = last; i < guess_.size(); ++i)
        for (u64 at = guess_[i].at; blocks_.at(at) && guess_[i].cost < 1000 * EXTRA; ++at) guess_[i].cost += EXTRA;
    std::size_t g = last;
    for (std::size_t i = last; i < guess_.size(); ++i)
      if (guess_[i].cost < guess_[g].cost) g = i;
    for (std::size_t i = steps; i > settled; --i) g = guess_[g].parent;
    const std::size_t chosen = g;
    const u64 at = guess_[g].at;
    std::vector<Share> shares(settled);
    for (std::size_t i = settled; i; g = guess_[g].parent, --i) {
      const Guess& c = guess_[g];
      shares[i - 1] = {*requests_.at(done_ + i - 1), c.at - c.blocks - guess_[c.parent].at, c.blocks};
    }
    ready_.insert(ready_.end(), shares.begin(), shares.end());
    if (!ended) {
      std::size_t kept = last;
      for (std::size_t i = last; i < guess_.size(); ++i) {
        std::size_t h = i;
        for (std::size_t j = steps; j > settled; --j) h = guess_[h].parent;
        if (h == chosen) guess_[kept++] = guess_[i];
      }
      guess_.resize(kept);
    }
    const std::size_t gone = from_[settled];
    guess_.erase(guess_.begin(), guess_.begin() + std::ptrdiff_t(gone));
    from_.erase(from_.begin(), from_.begin() + std::ptrdiff_t(settled));
    for (Guess& x : guess_) x.parent -= std::min(x.parent, gone);  // that of the oldest ones is not needed any more
    for (std::size_t& x : from_) x -= gone;
    done_ += settled;
    requests_.forget(done_);
    settled_ = at;
  }

  Requests& requests_;
  Blocks& blocks_;
  u64 unit_, base_, done_ = 0, settled_ = 0;  // requests and blocks that have been decided
  std::vector<Guess> guess_{{0, 0, 0, 0}};  // of all undecided requests, one after another
  std::vector<std::size_t> from_{0};      // where those after the i-th undecided request begin; the first one stands for the state before it
  std::deque<Share> ready_;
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
  u64 requests = 0, other = 0, reads = 0, blocks = 0, blocks_read = 0, other_length = 0, reads_of_other_length = 0;
};

}  // namespace

int main(int argc, char** argv) {
  std::string lcs, published, operations, letters, places;
  Reading reads, lengths, in_blocks, read_lengths, read_blocks, as_tested;
  std::vector<u64> place;
  u64 unit = 0, base = ~0ull, skip = 0, limit = 5'000'000, most = 60'000'000;
  for (int i = 1; i + 1 < argc; i += 2) {
    const std::string a = argv[i], v = argv[i + 1];
    if (a == "--lcs") lcs = v;
    else if (a == "--log") published = v;
    else if (a == "--unit") unit = std::stoull(v);
    else if (a == "--base") base = std::stoull(v);
    else if (a == "--skip") skip = std::stoull(v);
    else if (a == "--requests") limit = std::stoull(v);
    else if (a == "--most") most = std::stoull(v);
    else if (a == "--reads") reads.path = v;
    else if (a == "--lengths") lengths.path = v;
    else if (a == "--blocks") in_blocks.path = v;
    else if (a == "--read-lengths") read_lengths.path = v;
    else if (a == "--read-blocks") read_blocks.path = v;
    else if (a == "--all") as_tested.path = v;
    else if (a == "--operations") operations = v;
    else if (a == "--places") places = v;
    else die(__FILE__, __LINE__, "unknown option %s", a.c_str());
  }
  RQ_CHECK(argc % 2 == 1 && !lcs.empty() && !published.empty() && unit, "--lcs, --log and --unit are required");
  Blocks blocks(lcs, skip);
  Requests log(published);
  RQ_CHECK(log.at(0) && blocks.at(0), "an empty log");
  if (base == ~0ull) base = blocks.at(0)->number - log.at(0)->address * unit / BLOCK;
  Dealer dealer(log, blocks, unit, base);

  Counts all;                                      // of the first `limit` requests
  std::unordered_map<u64, u32, Mix> first_length;  // blocks of the first request to an address
  u64 n = 0, n_reads = 0, other = 0, extra = 0, passed = 0, read_passed = 0;
  const auto open = [&](const Reading& r) { return !r.path.empty() && r.reqs.size() < limit; };
  const auto pass = [&](u64 k) {  // these blocks are done
    for (; k; --k, ++passed) {
      const Block* b = blocks.at(passed);
      read_passed += b->op == READ;
      if (open(in_blocks)) in_blocks.add(b->number, BLOCK);
      if (b->op == READ && n < most && open(read_blocks)) read_blocks.add(b->number, BLOCK);
    }
  };
  const auto wanted = [&] {
    return n < limit || open(in_blocks) || (n < most && (open(reads) || open(read_lengths) || open(read_blocks) || (!places.empty() && n_reads < limit)));
  };
  const auto name = [](const Request& r, u64 k) { return (r.address + 1) * 0xD6E8FEB86659FD93ull + k; };  // two of 5 million collide with probability 1e-6
  for (Share s; wanted() && dealer.next(s); ++n) {
    const Request& r = s.request;
    const bool counted = n < limit;
    all.requests += counted;
    if (counted && !as_tested.path.empty()) as_tested.add(r.address, r.length);
    extra += s.extra;
    pass(s.extra);
    if (!s.blocks) {
      ++other;
      all.other += counted;
      if (counted) letters += '?';
      continue;
    }
    const bool read = blocks.at(passed)->op == READ;
    const u32 bytes = s.blocks == usual(r) ? r.length : u32(s.blocks * BLOCK);
    if (counted) {
      const bool another = first_length.try_emplace(r.address, u32(s.blocks)).first->second != s.blocks;
      letters += read ? 'r' : 'w';
      all.reads += read;
      all.blocks += s.blocks;
      all.blocks_read += read ? s.blocks : 0;
      all.other_length += another;
      all.reads_of_other_length += read && another;
      if (!lengths.path.empty()) lengths.add(name(r, s.blocks), bytes);
    }
    if (read && n_reads < limit) {
      ++n_reads;
      if (!reads.path.empty()) reads.add(r.address, bytes);
      if (!read_lengths.path.empty()) read_lengths.add(name(r, s.blocks), bytes);
      if (!places.empty()) place.insert(place.end(), {r.address * unit, s.blocks});
    }
    pass(s.blocks);
  }
  const bool ended = !dealer.more();
  for (; ended && blocks.at(passed); ++extra) pass(1);
  RQ_CHECK(extra <= passed / 1000, "the two files do not hold the same requests: %llu of %llu blocks belong to none", (unsigned long long)extra, (unsigned long long)passed);
  for (const Reading* r : {&reads, &lengths, &in_blocks, &read_lengths, &read_blocks, &as_tested}) r->write();
  const auto write = [](const std::string& path, const void* data, std::size_t bytes) {
    if (path.empty()) return;
    std::FILE* f = std::fopen(path.c_str(), "wb");
    RQ_CHECK(f && std::fwrite(data, 1, bytes, f) == bytes && std::fclose(f) == 0, "cannot write %s", path.c_str());
  };
  write(operations, letters.data(), letters.size());
  write(places, place.data(), 8 * place.size());
  const std::pair<const char*, u64> found[] = {
      {"requests", all.requests}, {"other_commands", all.other}, {"reads", all.reads}, {"blocks", all.blocks}, {"blocks_read", all.blocks_read}, {"other_length", all.other_length},
      {"reads_of_other_length", all.reads_of_other_length}, {"addresses", first_length.size()}, {"passed_for_reads", n}, {"reads_found", n_reads}, {"other_commands_on_the_way", other},
      {"extra_blocks", extra}, {"blocks_passed", passed}, {"blocks_read_passed", read_passed}};
  std::printf("{");
  for (const auto& [name, count] : found) std::printf("\"%s\": %llu, ", name, (unsigned long long)count);
  std::printf("\"ended\": %s}\n", ended ? "true" : "false");
  return 0;
}
