"""The trace converter on small hand-made logs."""
import json
import struct
import subprocess

import zstandard

from rq2 import engine, traces


def convert(tmp_path, data: bytes, fmt: str, *extra):
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    out = tmp_path / "t.rqt"
    p = subprocess.run([str(engine.BUILD / "prep"), "--format", fmt, "--out", str(out), *extra],
                       input=zstandard.compress(data), capture_output=True)
    assert p.returncode == 0, p.stderr
    ids, sizes = traces.read(out)
    return list(zip(ids.tolist(), sizes.tolist())), json.loads(p.stdout)


def test_twitter_sizes_are_repaired_from_the_past_then_from_the_fill(tmp_path):
    log = "\n".join([
        "0,a,3,0,1,get,0",     # missed in production; the next line fills it
        "0,a,3,100,1,set,60",
        "1,a,3,100,1,get,0",
        "1,b,4,50,1,set,60",   # written before its first read
        "2,b,4,0,1,get,0",     # expired by then: the latest value seen is used
        "2,c,5,0,1,get,0",     # never has a value: only the key is stored
        "3,x,y,2,7,1,gets,0",  # a comma inside the key
        "3,a,3,400,1,get,0",   # the value has grown; the size stays as pinned
        "4,a,3,0,1,delete,0",
    ]) + "\n"
    reqs, info = convert(tmp_path, log.encode(), "twitter")
    assert reqs == [(0, 103), (0, 103), (1, 54), (2, 5), (3, 9), (0, 103)]
    assert info["reads"] == 6 and info["size_drift_reads"] == 1 and info["keys_without_value"] == 1


def test_metakv_rows_stand_for_repeated_operations(tmp_path):
    log = ("op_time,key,key_size,op,op_count,size,cache_hits,ttl\n"
           "1,7,10,GET,1,0,0,0\n1,7,10,SET,1,90,0,0\n2,7,10,GET,3,90,3,0\n2,8,5,GET_LEASE,1,20,1,0\n3,7,10,DELETE,1,0,0,0\n")
    reqs, info = convert(tmp_path, log.encode(), "metakv")
    assert reqs == [(0, 100)] * 4 + [(1, 25)]
    assert info["ops"] == {"DELETE": 1, "GET": 4, "GET_LEASE": 1, "SET": 1}


def test_binary_records_lose_the_future(tmp_path):
    rec = [(0, 900, 512, 3), (0, 901, 100, -1), (1, 900, 700, -1)]
    data = b"".join(struct.pack("<IQIq", *r) for r in rec) * 5000  # spans several buffers
    reqs, info = convert(tmp_path, data, "oracle", "--reads", "14000")
    assert reqs == ([(0, 512), (1, 100), (0, 512)] * 5000)[:14000]
    assert info["size_drift_reads"] == 4666
    raw = (tmp_path / "t.rqt").read_bytes()
    assert len(raw) == 32 + 8 * 14000  # dense id and size only; no room for a next access
