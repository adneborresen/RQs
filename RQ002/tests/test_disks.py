"""The converter that lays the two published forms of a disk log side by side, on small hand-made logs and on random ones."""
import json
import random
import struct
import subprocess

import pytest
import zstandard

from rq2 import engine, traces

R, W = 12, 13  # operations in the LCS files


def files(tmp_path, requests, unit=1, base=0, published=None, blocks=None):
    """requests: (time, address, true length, operation; None for other commands). The published length of a request is that of the first one to its address."""
    first = {}
    log = b"".join(struct.pack("<IQIq", t, a, first.setdefault(a, n), -1) for t, a, n, _ in requests)
    cut = [(t, a * unit // 4096 + base + i, op) for t, a, n, op in requests if op for i in range(-(-n // 4096))]
    lcs = struct.pack("<QQ", 0x123456789ABCDEF0, 2).ljust(8192, b"\0") + b"".join(struct.pack("<IQIB3xq", t, b, 4096, op, -1) for t, b, op in (blocks or cut))
    (tmp_path / "log").write_bytes(zstandard.compress(published if published is not None else log))
    (tmp_path / "lcs").write_bytes(zstandard.compress(lcs))


def run(tmp_path, *extra, unit=1, ok=True):
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    out = ("reads", "lengths", "blocks")
    p = subprocess.run([str(engine.BUILD / "disks"), "--lcs", str(tmp_path / "lcs"), "--log", str(tmp_path / "log"), "--unit", str(unit),
                        *(x for r in out for x in (f"--{r}", str(tmp_path / r))), *extra], capture_output=True, text=True)
    if not ok:
        assert p.returncode == 2
        return p.stderr
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout), *(list(zip(*(x.tolist() for x in traces.read(tmp_path / r)))) for r in out)


def test_reads_lengths_and_blocks_of_a_small_log(tmp_path):
    files(tmp_path, [(5, 8192, 6000, R),    # blocks 2 and 3
                     (5, 40960, 512, W),
                     (6, 8192, 12288, R),   # the same address, now three blocks, and published with 6,000 bytes
                     (6, 40960, 512, R),
                     (7, 40960, 512, W),
                     (9, 8192, 6000, W)])
    found, reads, lengths, blocks = run(tmp_path)
    assert reads == [(0, 6000), (0, 6000), (1, 512)]                                            # no writes, one object per address, length of its first read
    assert lengths == [(0, 6000), (1, 512), (2, 12288), (1, 512), (1, 512), (0, 6000)]
    assert blocks == [(i, 4096) for i in (0, 1, 2, 0, 1, 3, 2, 2, 0, 1)]
    assert found == {"requests": 6, "other_commands": 0, "reads": 3, "blocks": 10, "blocks_read": 6, "other_length": 1, "reads_of_other_length": 1, "addresses": 2, "passed_for_reads": 6,
                     "reads_found": 3, "other_commands_on_the_way": 0, "extra_blocks": 0, "blocks_passed": 10, "blocks_read_passed": 6, "ended": True}


def without_writes(tmp_path, *extra):
    """The other two readings of the reads: address and number of blocks as the name, and the blocks read."""
    run(tmp_path, "--read-lengths", str(tmp_path / "read-lengths"), "--read-blocks", str(tmp_path / "read-blocks"), *extra)
    return [list(zip(*(x.tolist() for x in traces.read(tmp_path / r)))) for r in ("read-lengths", "read-blocks")]


def test_reads_with_their_lengths_and_in_blocks(tmp_path):
    files(tmp_path, [(1, 0, 4096, W), (2, 0, 20000, R), (3, 0, 4096, R), (4, 81920, 100, R), (5, 4096, 8192, W), (6, 4096, 8192, R), (7, 0, 4096, R)])
    lengths, blocks = without_writes(tmp_path)
    assert lengths == [(0, 20480), (1, 4096), (2, 100), (3, 8192), (1, 4096)]
    assert blocks == [(i, 4096) for i in (0, 1, 2, 3, 4, 0, 5, 1, 2, 0)]


def test_a_first_read_with_another_length_than_the_write_before_it(tmp_path):
    files(tmp_path, [(1, 0, 4096, W), (2, 0, 20000, R), (3, 0, 4096, R), (4, 81920, 100, R)])
    _, reads, lengths, _ = run(tmp_path)
    assert reads == [(0, 20480), (0, 20480), (1, 100)]  # the true length is known in whole blocks only
    assert lengths == [(0, 4096), (1, 20480), (0, 4096), (2, 100)]


def test_neighbours_and_overlaps_are_cut_where_the_next_requests_fit(tmp_path):
    k = 4096
    files(tmp_path, [(1, 10 * k, 2 * k, W), (1, 50 * k, k, W),
                     (2, 10 * k, 4 * k, W), (2, 14 * k, k, W),  # longer than published, and the next one starts right behind
                     (2, 10 * k, 4 * k, W), (2, 12 * k, 3 * k, W),  # the next one starts inside, where the published length would end
                     (2, 50 * k, 3 * k, W), (2, 51 * k, k, R)])
    found, _, lengths, _ = run(tmp_path)
    assert [size // k for _, size in lengths] == [2, 1, 4, 1, 4, 3, 3, 1]
    assert (found["other_commands"], found["other_length"], found["reads"]) == (0, 3, 1)


def test_a_row_of_blocks_is_not_cut_where_only_the_next_few_requests_would_fit(tmp_path):
    k = 4096  # from the log of machine 66; the first request has 15 blocks, but cut after three of them the next three requests find blocks, too
    files(tmp_path, [(1, 772 * k, 16 * k, R), (1, 775 * k, 512, W), (1, 775 * k, 512, W), (1, 775 * k, 512, W), (1, 294 * k, 3 * k, W),
                     (2, 772 * k, 15 * k, R), (2, 775 * k, 512, W), (2, 775 * k, 512, W), (2, 775 * k, 512, W), (2, 294 * k, 3 * k, W)])
    found, reads, lengths, _ = run(tmp_path)
    assert [-(-size // k) for _, size in lengths] == [16, 1, 1, 1, 3, 15, 1, 1, 1, 3] and found["reads"] == 2 and len(reads) == 2


def test_sectors_another_base_and_rounded_times(tmp_path):
    requests = [(100, 9, 4608, W), (100, 18, 10240, R), (101, 38, 4096, W), (103, 46, 512, R)]  # addresses in sectors of 512 bytes
    files(tmp_path, requests, unit=512, base=7_000_000)
    exact = run(tmp_path, unit=512)
    assert exact[0]["blocks"] == 2 + 3 + 1 + 1 and exact[1] == [(0, 10240), (1, 512)]
    late = [(t + (i % 2), a // 8 + 7_000_000 + j, op) for i, (t, a, n, op) in enumerate(requests) for j in range(-(-n // 4096))]
    files(tmp_path, requests, unit=512, blocks=late)
    assert run(tmp_path, unit=512) == exact


def test_a_request_without_blocks_is_another_command(tmp_path):
    requests = [(i, 4096 * (i * 7 % 50), 4096, R) for i in range(300)]
    blocks = [(t, a // 4096, op) for t, a, _, op in requests]
    files(tmp_path, requests, blocks=blocks[:100] + blocks[101:])
    found, reads, _, _ = run(tmp_path, "--operations", str(tmp_path / "operations"))
    assert (found["requests"], found["other_commands"], found["reads"], len(reads)) == (300, 1, 299, 299)
    assert (tmp_path / "operations").read_text() == "r" * 100 + "?" + "r" * 199
    files(tmp_path, requests, blocks=[(t, a + (i > 5) * i * 1000, op) for i, (t, a, op) in enumerate(blocks)])
    assert "do not hold the same requests" in run(tmp_path, ok=False)


def test_commands_before_the_first_block_and_blocks_of_a_later_time(tmp_path):
    polls = [(20 * i, 0, 255, None) for i in range(12_000)]  # more than are looked at together
    requests = polls + [(20 * i + 3, 512 * i, 8192, R if i % 3 else W) for i in range(11_990, 12_100)]
    requests.sort(key=lambda r: r[0])
    files(tmp_path, requests, base=0)
    found, reads, *_ = run(tmp_path, "--base", "0")
    assert (found["requests"], found["other_commands"], found["reads"], found["extra_blocks"]) == (12_110, 12_000, 73, 0) and len(reads) == 73
    lcs = zstandard.decompress((tmp_path / "lcs").read_bytes())
    later = b"".join(struct.pack("<IQIB3xq", 500_000 + i, i, 4096, R, -1) for i in range(1000))
    (tmp_path / "lcs").write_bytes(zstandard.compress(lcs[:8192] + later + lcs[8192:]))
    assert "do not hold the same requests" in run(tmp_path, "--base", "0", ok=False)
    assert run(tmp_path, "--base", "0", "--skip", "1000")[:2] == (found, reads)


def test_the_time_tells_which_of_two_requests_to_an_address_has_the_blocks(tmp_path):
    requests = [(i, 0, 512, None if i % 5 else R) for i in range(200)] + [(200, 40960, 4096, W)]
    files(tmp_path, requests)
    found, *_ = run(tmp_path, "--base", "0", "--operations", str(tmp_path / "operations"))
    assert (tmp_path / "operations").read_text() == "r????" * 40 + "w" and found["extra_blocks"] == 0


def test_the_log_as_it_was_replayed_with_its_operations(tmp_path):
    requests = [(1, 0, 4096, W), (2, 0, 20000, R), (3, 81920, 100, R), (4, 0, 4096, W), (5, 409600, 512, R), (6, 81920, 100, W), (7, 0, 4096, R)]
    blocks = [(t, a // 4096 + i, op) for t, a, n, op in requests for i in range(-(-n // 4096))]
    files(tmp_path, requests, blocks=[b for b in blocks if b[0] != 5])
    _, reads, *_ = run(tmp_path, "--all", str(tmp_path / "all"), "--operations", str(tmp_path / "operations"))
    assert list(zip(*(x.tolist() for x in traces.read(tmp_path / "all")))) == [(0, 4096), (0, 4096), (1, 100), (0, 4096), (2, 512), (1, 100), (0, 4096)]  # published lengths, nothing left out
    assert (tmp_path / "operations").read_text() == "wrrw?wr" and reads == [(0, 20480), (1, 100), (0, 20480)]


def test_the_places_of_the_reads(tmp_path):
    files(tmp_path, [(1, 8, 4096, W), (2, 24, 10240, R), (3, 800, 512, R), (4, 24, 4096, R), (5, 8, 4096, R)], unit=512)
    where = tmp_path / "places"
    whole = run(tmp_path, "--places", str(where), unit=512)
    assert list(struct.iter_unpack("<QQ", where.read_bytes())) == [(12288, 3), (409600, 1), (12288, 1), (4096, 1)]
    assert whole == run(tmp_path, unit=512)
    files(tmp_path, [(i, 8192 * (i % 40), 8192, R if i % 4 == 0 else W) for i in range(400)])
    only = ["--lcs", str(tmp_path / "lcs"), "--log", str(tmp_path / "log"), "--unit", "1", "--places", str(where)]
    for limits, reads, passed in ((("--requests", "50"), 50, 197), (("--requests", "50", "--most", "120"), 30, 120)):
        found = json.loads(subprocess.run([str(engine.BUILD / "disks"), *only, *limits], capture_output=True, text=True, check=True).stdout)
        assert (where.stat().st_size, found["reads_found"], found["passed_for_reads"]) == (16 * reads, reads, passed)


def test_limits(tmp_path):
    requests = [(i, 8192 * (i % 40), 8192, R if i % 4 == 0 else W) for i in range(400)]
    files(tmp_path, requests)
    found, reads, lengths, blocks = run(tmp_path, "--requests", "50", "--most", "120")
    assert (len(reads), len(lengths), len(blocks)) == (30, 50, 50) and found["passed_for_reads"] == 120 and not found["ended"]  # no more than 120 requests are searched for reads
    assert found["requests"] == 50 and found["reads"] == 13 and found["blocks"] == 100
    assert [len(x) for x in without_writes(tmp_path, "--requests", "50", "--most", "120")] == [30, 50]
    assert [len(x) for x in without_writes(tmp_path, "--requests", "50", "--most", "81")] == [21, 42]  # the same limit holds for blocks
    found, reads, *_ = run(tmp_path, "--requests", "50")
    assert len(reads) == 50 and found["passed_for_reads"] == 197  # the 50th read is request 196, counted from 0


def test_a_broken_download_is_noticed(tmp_path):
    files(tmp_path, [(i, 4096 * (i % 30), 4096, R) for i in range(5000)])
    for name in ("log", "lcs"):
        whole = (tmp_path / name).read_bytes()
        (tmp_path / name).write_bytes(whole[:len(whole) * 2 // 3])
        assert "breaks off" in run(tmp_path, ok=False)
        (tmp_path / name).write_bytes(whole)


@pytest.mark.parametrize("seed", range(6))
def test_random_logs_come_back_as_they_were(tmp_path, seed):
    rng, t, requests = random.Random(seed), 0, []
    for _ in range(12_000):  # more than are looked at together
        t += rng.random() < 0.3
        if rng.random() < 0.02 * (seed % 3):
            requests += [(t, 0, rng.choice([192, 512]), None)] * rng.choice([1, 1, 2, 30])  # other commands, all to the first block
        if requests and rng.random() < 0.3:  # goes on where the last one ended
            a = requests[-1][1] + requests[-1][2] // 4096 * 4096 + (4096 if requests[-1][2] % 4096 else 0)
        else:
            a = 512 * rng.randrange(8, 20000)
        requests.append((t, a, rng.choice([512, 4096, 4096, 8192, 12288, 65536, 700]), rng.choice([R, W])))
    files(tmp_path, requests)
    found, reads, lengths, blocks = run(tmp_path, "--base", "0", "--operations", str(tmp_path / "operations"))
    assert (tmp_path / "operations").read_text() == "".join({R: "r", W: "w", None: "?"}[op] for *_, op in requests)
    requests = [r for r in requests if r[3]]
    n = [-(-x // 4096) for _, _, x, _ in requests]
    assert found["extra_blocks"] == 0 and found["blocks"] == sum(n) and found["reads"] == sum(op == R for *_, op in requests)
    first, wrong = {}, 0
    for (_, a, _, _), k, (_, size) in zip(requests, n, lengths, strict=True):
        wrong += first.setdefault((a, k), size) != size or -(-size // 4096) != k
    first = {}
    assert wrong == 0 and found["other_length"] == sum(first.setdefault(a, k) != k for (_, a, _, _), k in zip(requests, n))
    ids = {}
    assert [i for i, _ in reads] == [ids.setdefault(a, len(ids)) for _, a, _, op in requests if op == R]
    ids = {}
    assert [i for i, _ in blocks] == [ids.setdefault(a // 4096 + i, len(ids)) for (_, a, _, _), k in zip(requests, n) for i in range(k)]
    read_lengths, read_blocks = without_writes(tmp_path, "--base", "0")
    only = [(a, k) for (_, a, _, op), k in zip(requests, n) if op == R]
    ids = {}
    assert [i for i, _ in read_lengths] == [ids.setdefault(x, len(ids)) for x in only]
    ids = {}
    assert [i for i, _ in read_blocks] == [ids.setdefault(a // 4096 + i, len(ids)) for a, k in only for i in range(k)]
