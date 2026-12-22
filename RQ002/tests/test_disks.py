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
    """requests: (time, address, true length, operation). The published length of a request is that of the first one to its address."""
    first = {}
    log = b"".join(struct.pack("<IQIq", t, a, first.setdefault(a, n), -1) for t, a, n, _ in requests)
    cut = [(t, a * unit // 4096 + base + i, op) for t, a, n, op in requests for i in range(-(-n // 4096))]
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
    assert found == {"requests": 6, "lost": 0, "reads": 3, "blocks": 10, "blocks_read": 6, "other_length": 1, "reads_of_other_length": 1, "addresses": 2, "passed_for_reads": 6,
                     "reads_found": 3, "lost_on_the_way": 0, "ended": True, "blocks_passed": 10, "blocks_read_passed": 6}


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
    assert (found["lost"], found["other_length"], found["reads"]) == (0, 3, 1)


def test_sectors_another_base_and_rounded_times(tmp_path):
    requests = [(100, 9, 4608, W), (100, 18, 10240, R), (101, 38, 4096, W), (103, 46, 512, R)]  # addresses in sectors of 512 bytes
    files(tmp_path, requests, unit=512, base=7_000_000)
    exact = run(tmp_path, unit=512)
    assert exact[0]["blocks"] == 2 + 3 + 1 + 1 and exact[1] == [(0, 10240), (1, 512)]
    late = [(t + (i % 2), a // 8 + 7_000_000 + j, op) for i, (t, a, n, op) in enumerate(requests) for j in range(-(-n // 4096))]
    files(tmp_path, requests, unit=512, blocks=late)
    assert run(tmp_path, unit=512) == exact


def test_a_request_that_only_one_file_has_is_counted_as_lost(tmp_path):
    requests = [(i, 4096 * (i * 7 % 50), 4096, R) for i in range(300)]
    blocks = [(t, a // 4096, op) for t, a, _, op in requests]
    files(tmp_path, requests, blocks=blocks[:100] + blocks[101:])
    found, reads, _, _ = run(tmp_path)
    assert (found["requests"], found["lost"], found["reads"], len(reads)) == (300, 2, 298, 298)  # and the one before it, whose end is unknown
    files(tmp_path, requests, blocks=[(t, a + (i > 5) * i * 1000, op) for i, (t, a, op) in enumerate(blocks)])
    assert "do not hold the same requests" in run(tmp_path, ok=False)


def test_limits(tmp_path):
    requests = [(i, 8192 * (i % 40), 8192, R if i % 4 == 0 else W) for i in range(400)]
    files(tmp_path, requests)
    found, reads, lengths, blocks = run(tmp_path, "--requests", "50", "--most", "120")
    assert (len(reads), len(lengths), len(blocks)) == (30, 50, 50) and found["passed_for_reads"] == 120 and not found["ended"]  # no more than 120 requests are searched for reads
    assert found["requests"] == 50 and found["reads"] == 13 and found["blocks"] == 100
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
    for _ in range(3000):
        t += rng.random() < 0.3
        if requests and rng.random() < 0.3:  # goes on where the last one ended
            a = requests[-1][1] + requests[-1][2] // 4096 * 4096 + (4096 if requests[-1][2] % 4096 else 0)
        else:
            a = 512 * rng.randrange(20000)
        requests.append((t, a, rng.choice([512, 4096, 4096, 8192, 12288, 65536, 700]), rng.choice([R, W])))
    files(tmp_path, requests)
    found, reads, lengths, blocks = run(tmp_path)
    n = [-(-x // 4096) for _, _, x, _ in requests]
    assert found["lost"] == 0 and found["blocks"] == sum(n) and found["reads"] == sum(op == R for *_, op in requests)
    first, wrong = {}, 0
    for (_, a, x, _), k, (_, size) in zip(requests, n, lengths, strict=True):
        wrong += -(-size // 4096) != k
        first.setdefault(a, k)
    assert wrong == 0 and found["other_length"] == sum(first[a] != k for (_, a, _, _), k in zip(requests, n))
    ids = {}
    assert [i for i, _ in reads] == [ids.setdefault(a, len(ids)) for _, a, _, op in requests if op == R]
    ids = {}
    assert [i for i, _ in blocks] == [ids.setdefault(a // 4096 + i, len(ids)) for (_, a, _, _), k in zip(requests, n) for i in range(k)]
