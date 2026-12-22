// Turns a public request log into a read-only trace. Reads zstd from stdin.
//
//   curl -s URL | prep --format twitter --reads 5000000 --out cluster12.rqt [--all-ops cluster12.all.rqt]
//
// Formats:
//   twitter  one request per line: timestamp,key,key_size,value_size,client,op,ttl
//   metakv   header line, then named columns; needs key, op, size, key_size. A row with
//            op_count n stands for n operations within the same second and is repeated.
//   oracle   libCacheSim's oracleGeneral records {u32 time, u64 key, u32 size, i64 next}.
//            `next` is the time of the next access. It is skipped here and never stored.
//            With --length-in-key 1, records of one key with different sizes are different objects.
//
// What is kept of a key-value log: get and gets only. Writes and deletes are not
// replayed; they only teach us object sizes. The binary format has no operations, so
// every record is kept. A read that missed in production is logged with an empty
// value, so its size is taken, in this order, from
//   1. the value returned by this very read,
//   2. the latest earlier value seen for the key,
//   3. the next value seen for the key: the write that fills the miss,
//   4. the key alone, if no value ever shows up (a lookup of something absent).
// A real cache knows the size at the same moment, when the missed object is fetched.
// The size is then fixed for the whole trace. "size_drift_reads" in the summary counts
// the reads for which that is not exact.
#include <zstd.h>

#include <unordered_map>

#include "common.hpp"

using namespace rq;

namespace {

struct KeyState {
  u32 read_id = NIL, any_id = NIL;
  u32 key_size = 0, latest = 0, pinned = 0;
};

u64 hash_bytes(const char* p, std::size_t n) {  // FNV-1a with a final mix
  u64 h = 0xCBF29CE484222325ull;
  for (std::size_t i = 0; i < n; ++i) h = (h ^ u8(p[i])) * 0x100000001B3ull;
  h ^= h >> 32;
  h *= 0xD6E8FEB86659FD93ull;
  return h ^ (h >> 32);
}

struct Mix {
  std::size_t operator()(u64 x) const { return x; }
};

struct Record {
  const char* key;
  std::size_t key_len;
  u64 key_size, value_size;
  const char* op;
  std::size_t op_len;
  u64 count = 1;
};

u64 number(const char* a, const char* b) {
  u64 v = 0;
  for (; a < b; ++a) {
    if (*a < '0' || *a > '9') return ~0ull;
    v = v * 10 + u64(*a - '0');
  }
  return v;
}

class Parser {
 public:
  explicit Parser(bool metakv) : metakv_(metakv) {}
  // Returns false for lines that carry no request.
  bool parse(const char* a, const char* b, Record& r) {
    if (metakv_) return parse_named(a, b, r);
    // Fields are taken from the right so that a comma inside a key does no harm.
    const char* cut[6];
    int found = 0;
    for (const char* p = b; p > a && found < 5;)
      if (*--p == ',') cut[found++] = p;
    if (found < 5) return false;
    const char* first = static_cast<const char*>(std::memchr(a, ',', std::size_t(b - a)));
    if (!first || first >= cut[4]) return false;
    r.key = first + 1;
    r.key_len = std::size_t(cut[4] - r.key);
    r.key_size = number(cut[4] + 1, cut[3]);
    r.value_size = number(cut[3] + 1, cut[2]);
    r.op = cut[1] + 1;
    r.op_len = std::size_t(cut[0] - r.op);
    return r.key_size != ~0ull && r.value_size != ~0ull;
  }

 private:
  bool parse_named(const char* a, const char* b, Record& r) {
    std::vector<std::pair<const char*, const char*>> f;
    for (const char* s = a;;) {
      const char* e = static_cast<const char*>(std::memchr(s, ',', std::size_t(b - s)));
      f.push_back({s, e ? e : b});
      if (!e) break;
      s = e + 1;
    }
    if (col_key_ < 0) {
      for (int i = 0; i < int(f.size()); ++i) {
        const std::string name(f[std::size_t(i)].first, f[std::size_t(i)].second);
        if (name == "key") col_key_ = i;
        if (name == "op") col_op_ = i;
        if (name == "size") col_size_ = i;
        if (name == "key_size") col_ks_ = i;
        if (name == "op_count") col_count_ = i;
      }
      RQ_CHECK(col_key_ >= 0 && col_op_ >= 0 && col_size_ >= 0 && col_ks_ >= 0, "header lacks a needed column");
      return false;
    }
    const std::size_t need = std::size_t(std::max(std::max(col_key_, col_op_), std::max(col_size_, col_ks_)));
    if (f.size() <= need) return false;
    r.key = f[std::size_t(col_key_)].first;
    r.key_len = std::size_t(f[std::size_t(col_key_)].second - r.key);
    r.key_size = number(f[std::size_t(col_ks_)].first, f[std::size_t(col_ks_)].second);
    r.value_size = number(f[std::size_t(col_size_)].first, f[std::size_t(col_size_)].second);
    r.op = f[std::size_t(col_op_)].first;
    r.op_len = std::size_t(f[std::size_t(col_op_)].second - r.op);
    r.count = 1;
    if (col_count_ >= 0 && f.size() > std::size_t(col_count_))
      r.count = number(f[std::size_t(col_count_)].first, f[std::size_t(col_count_)].second);
    if (r.count == ~0ull || r.count == 0) return false;
    return r.key_size != ~0ull && r.value_size != ~0ull;
  }
  bool metakv_;
  int col_key_ = -1, col_op_ = -1, col_size_ = -1, col_ks_ = -1, col_count_ = -1;
};

void write_trace(const std::string& path, std::vector<Req>& reqs, u32 n_ids) {
  TraceHeader h{};
  std::memcpy(h.magic, "RQT1", 4);
  h.n_ids = n_ids;
  h.n_req = reqs.size();
  std::FILE* f = std::fopen(path.c_str(), "wb");
  RQ_CHECK(f, "cannot write %s", path.c_str());
  RQ_CHECK(std::fwrite(&h, sizeof h, 1, f) == 1, "write failed");
  RQ_CHECK(reqs.empty() || std::fwrite(reqs.data(), sizeof(Req), reqs.size(), f) == reqs.size(), "write failed");
  RQ_CHECK(std::fclose(f) == 0, "write failed");
}

}  // namespace

int main(int argc, char** argv) {
  std::string format = "twitter", out, out_all;
  u64 max_reads = 5'000'000, max_lines = ~0ull;
  bool length_in_key = false;
  for (int i = 1; i + 1 < argc; i += 2) {
    const std::string a = argv[i];
    if (a == "--format") format = argv[i + 1];
    else if (a == "--reads") max_reads = std::stoull(argv[i + 1]);
    else if (a == "--max-lines") max_lines = std::stoull(argv[i + 1]);
    else if (a == "--out") out = argv[i + 1];
    else if (a == "--all-ops") out_all = argv[i + 1];
    else if (a == "--length-in-key") length_in_key = std::stoi(argv[i + 1]) != 0;
    else die(__FILE__, __LINE__, "unknown option %s", a.c_str());
  }
  RQ_CHECK(!out.empty(), "--out is required");
  RQ_CHECK(format == "twitter" || format == "metakv" || format == "oracle", "unknown format");
  Parser parser(format == "metakv");

  std::unordered_map<u64, KeyState, Mix> keys;
  keys.reserve(4'000'000);
  std::vector<Req> reads, all;
  std::vector<u32> logged;  // size logged by each read, 0 if it missed in production
  reads.reserve(max_reads);
  u32 n_read_ids = 0, n_any_ids = 0;
  u64 lines = 0, skipped = 0, prod_miss = 0;
  std::unordered_map<std::string, u64> ops;

  // One operation. `with_value` is key plus value, or 0 when no value was logged.
  auto take = [&](u64 hash, u32 key_size, u32 with_value, bool read) {
    KeyState& k = keys[hash];
    k.key_size = key_size;
    if (with_value && k.read_id != NIL && !k.pinned) k.pinned = with_value;  // rule 3
    if (read) {
      if (k.read_id == NIL) {
        k.read_id = n_read_ids++;
        k.pinned = with_value ? with_value : k.latest;  // rules 1 and 2; 0 = still unknown
      }
      prod_miss += with_value == 0;
      reads.push_back({k.read_id, 0});
      logged.push_back(with_value);
    }
    if (with_value) k.latest = with_value;
    if (!out_all.empty()) {
      if (k.any_id == NIL) k.any_id = n_any_ids++;
      all.push_back({k.any_id, 0});
    }
  };
  auto text_line = [&](const char* a, const char* b) {
    Record r;
    if (b > a && b[-1] == '\r') --b;
    if (!parser.parse(a, b, r)) {
      ++skipped;
      return;
    }
    ++lines;
    const std::string op(r.op, r.op_len);
    ops[op] += r.count;
    const bool read = op == "get" || op == "gets" || op == "GET" || op == "GET_LEASE";
    const u32 with_value = r.value_size ? u32(std::min<u64>(r.key_size + r.value_size, 0xFFFFFFFFull)) : 0;
    const u64 hash = hash_bytes(r.key, r.key_len);
    for (u64 i = 0; i < (read ? r.count : 1) && reads.size() < max_reads; ++i)
      take(hash, u32(std::max<u64>(1, r.key_size)), with_value, read);
  };
  constexpr std::size_t RECORD = 24;
  auto binary_record = [&](const char* a) {
    u64 key;
    u32 size;
    std::memcpy(&key, a + 4, 8);
    std::memcpy(&size, a + 12, 4);
    ++lines;
    ++ops["record"];
    key *= 0x9E3779B97F4A7C15ull;  // a bijection, so keys never collide
    key ^= key >> 32;
    if (length_in_key) key = (key + size) * 0xD6E8FEB86659FD93ull, key ^= key >> 32;  // here two of 5 million could, with probability 1e-6
    take(key, 1, size, true);
  };

  ZSTD_DStream* ds = ZSTD_createDStream();
  ZSTD_DCtx_setParameter(ds, ZSTD_d_windowLogMax, 31);
  std::vector<char> in(ZSTD_DStreamInSize()), buf(ZSTD_DStreamOutSize());
  std::string carry;
  bool done = false, more = false;  // more: the decoder may hold output that did not fit
  std::size_t open = 0;             // 0 when everything up to the end of a frame has been decoded
  for (std::size_t got; !done && (got = std::fread(in.data(), 1, in.size(), stdin)) > 0;) {
    ZSTD_inBuffer ib{in.data(), got, 0};
    while (!done && (ib.pos < ib.size || (more && open))) {
      ZSTD_outBuffer ob{buf.data(), buf.size(), 0};
      open = ZSTD_decompressStream(ds, &ob, &ib);
      RQ_CHECK(!ZSTD_isError(open), "zstd: %s", ZSTD_getErrorName(open));
      more = ob.pos == ob.size;
      const char *p = buf.data(), *e = p + ob.pos;
      const auto enough = [&] { return reads.size() >= max_reads || lines >= max_lines; };
      while (p < e && !done) {
        // The next unit is a line of text or a fixed-size record; it may span buffers.
        const char* stop;
        if (format == "oracle") {
          const std::size_t need = RECORD - carry.size();
          stop = std::size_t(e - p) >= need ? p + need : nullptr;
        } else {
          stop = static_cast<const char*>(std::memchr(p, '\n', std::size_t(e - p)));
        }
        if (!stop) {
          carry.append(p, e);
          break;
        }
        const char *a = p, *b = stop;
        if (!carry.empty()) {
          carry.append(p, stop);
          a = carry.data();
          b = a + carry.size();
        }
        if (format == "oracle") {
          binary_record(a);
          p = stop;
        } else {
          text_line(a, b);
          p = stop + 1;
        }
        carry.clear();
        done = enough();
      }
    }
  }
  ZSTD_freeDStream(ds);
  RQ_CHECK(done || open == 0, "the input breaks off inside a compressed frame after %llu lines", (unsigned long long)lines);
  if (!done && !carry.empty() && format != "oracle") text_line(carry.data(), carry.data() + carry.size());  // no newline at the end

  std::vector<u32> size_read(n_read_ids, 0), size_any(n_any_ids, 0);
  u64 unresolved = 0;
  std::vector<u8> absent(n_read_ids, 0);
  for (const auto& kv : keys) {
    const KeyState& k = kv.second;
    if (k.read_id != NIL) {
      size_read[k.read_id] = k.pinned ? k.pinned : k.key_size;
      if (!k.pinned) {
        ++unresolved;
        absent[k.read_id] = 1;
      }
    }
    if (k.any_id != NIL) size_any[k.any_id] = k.pinned ? k.pinned : (k.latest ? k.latest : k.key_size);
  }
  u64 drift = 0, absent_reads = 0;
  for (std::size_t i = 0; i < reads.size(); ++i) {
    reads[i].size = size_read[reads[i].id];
    drift += logged[i] && logged[i] != reads[i].size;
    absent_reads += absent[reads[i].id];
  }
  write_trace(out, reads, n_read_ids);
  if (!out_all.empty()) {
    for (auto& r : all) r.size = size_any[r.id];
    write_trace(out_all, all, n_any_ids);
  }
  std::printf("{\"lines\": %llu, \"skipped_lines\": %llu, \"reads\": %zu, \"keys\": %u, \"production_miss_reads\": %llu, "
              "\"keys_without_value\": %llu, \"reads_of_keys_without_value\": %llu, \"size_drift_reads\": %llu, \"ops\": {",
              (unsigned long long)lines, (unsigned long long)skipped, reads.size(), n_read_ids,
              (unsigned long long)prod_miss, (unsigned long long)unresolved, (unsigned long long)absent_reads,
              (unsigned long long)drift);
  std::vector<std::pair<std::string, u64>> sorted(ops.begin(), ops.end());
  std::sort(sorted.begin(), sorted.end());
  for (std::size_t i = 0; i < sorted.size(); ++i)
    std::printf("%s\"%s\": %llu", i ? ", " : "", sorted[i].first.c_str(), (unsigned long long)sorted[i].second);
  std::printf("}}\n");
  return 0;
}
