"""The trace converter on small hand-made logs, and downloads that go wrong."""
import http.server
import json
import struct
import subprocess
import threading

import pytest
import zstandard

from rq2 import engine, prepare, traces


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
    reqs, info = convert(tmp_path, data, "oracle", "--reads", "14000", "--length-in-key", "1")
    assert reqs == ([(0, 512), (1, 100), (2, 700)] * 5000)[:14000] and info["size_drift_reads"] == 0


def test_the_last_lines_are_kept_and_a_cut_is_noticed(tmp_path):
    """One long frame without a checksum: the decoder may still hold lines when the input has ended."""
    data = b"".join(b"%d,key%d,6,%d,1,get,60\n" % (t, t % 7, 50 + t % 7) for t in range(150_000)).rstrip(b"\n")
    body = zstandard.ZstdCompressor(level=19, write_checksum=False).compress(data)
    subprocess.run(["make", "-s", "-C", str(engine.ROOT), "all", f"BUILD={engine.BUILD}"], check=True)
    call = [str(engine.BUILD / "prep"), "--format", "twitter", "--out", str(tmp_path / "t.rqt")]
    whole = subprocess.run(call, input=body, capture_output=True)
    assert json.loads(whole.stdout)["reads"] == 150_000
    cut = subprocess.run(call, input=body[:-20], capture_output=True)
    assert cut.returncode and b"breaks off inside a compressed frame" in cut.stderr


@pytest.fixture
def store(tmp_path, monkeypatch):
    """A local object store with one Twitter log of 6,000 reads. `store.sent` bytes are sent before the line drops."""
    lines = [f"{t},key{(t * t + t // 7) % 401},6,{40 + t % 401},1,get,60\n" for t in range(6000)]
    body = b"".join(zstandard.compress("".join(lines[i:i + 500]).encode()) for i in range(0, 6000, 500))

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            self.send_response(200)
            for k, v in (("ETag", '"e1"'), ("Last-Modified", "Tue, 01 Dec 2026 00:00:00 GMT"), ("Content-Length", str(len(body)))):
                self.send_header(k, v)
            self.end_headers()

        def do_GET(self):
            self.do_HEAD()
            self.wfile.write(body[:server.sent])

        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.sent = len(body)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    for name, value in (("BUCKET", f"http://127.0.0.1:{server.server_port}/"), ("ROOT", tmp_path), ("TRACES", tmp_path / "traces"),
                        ("MANIFEST", tmp_path / "manifest.json"), ("PINS", tmp_path / "sources.json"), ("MIN_READS", 1000)):
        monkeypatch.setattr(prepare, name, value)
    prepare.pin({"twitter": {"test": [99]}})
    yield server
    server.shutdown()


@pytest.mark.parametrize("wanted, kept", [(10_000, 6000), (3000, 3000)])
def test_a_complete_download_is_kept(store, monkeypatch, wanted, kept):
    monkeypatch.setattr(prepare, "READS", wanted)
    assert prepare.prepare("twitter", 99).startswith(f"twitter-99: {kept}")
    assert json.loads(prepare.MANIFEST.read_text())["twitter-99"]["stats"]["requests"] == kept


def test_a_broken_download_is_refused(store):
    store.sent //= 2
    with pytest.raises(RuntimeError, match=r"br(oke|eaks) off .*after [1-9]\d* lines"):
        prepare.prepare("twitter", 99)
    assert not prepare.MANIFEST.exists() and not list(prepare.TRACES.rglob("*.rqt"))


def test_a_repeated_conversion_must_give_the_same_trace(store):
    prepare.prepare("twitter", 99)
    first = prepare.MANIFEST.read_text()
    prepare.prepare("twitter", 99)
    assert prepare.MANIFEST.read_text() == first
    prepare.MANIFEST.write_text(first.replace('"sha256": "', '"sha256": "0'))
    with pytest.raises(RuntimeError, match="twitter-99: DIFFERENT from data/manifest.json in sha256"):
        prepare.prepare("twitter", 99)


def test_a_file_that_changed_is_refused(store):
    pins = json.loads(prepare.PINS.read_text())
    pins["twitter-99"]["etag"] = "e0"
    prepare.PINS.write_text(json.dumps(pins))
    with pytest.raises(RuntimeError, match="the published file changed"):
        prepare.prepare("twitter", 99)
    with pytest.raises(SystemExit, match="twitter-99"):
        prepare.pin({"twitter": {"test": [99]}})


@pytest.mark.parametrize("split", ["test", "transfer", "sensitivity", "reserve"])
def test_held_out_traffic_waits_for_the_freeze(monkeypatch, split):
    def refuse(study):
        raise SystemExit(f"{study} is not frozen")
    monkeypatch.setattr(prepare.final, "frozen_commits", refuse)
    monkeypatch.setattr(prepare, "prepare", lambda *_: pytest.fail("downloaded too early"))
    monkeypatch.setattr("sys.argv", ["prepare", split])
    with pytest.raises(SystemExit, match="is not frozen"):
        prepare.main()
