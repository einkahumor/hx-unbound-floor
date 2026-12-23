"""wing_read.py against a stand-in WING on this computer (UDP): the tree is read whole, and nothing is ever set."""
import os
import socket
import struct
import sys
import threading

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import wing_read as wr  # noqa: E402


def pad(b):
    return b + b"\0" * (4 - len(b) % 4)


TREE = {"/io": ["out", "in"], "/io/out": ["A"], "/io/out/A": ["19", "20"], "/io/out/A/19": ["grp", "in"],
        "/io/out/A/20": ["grp", "in"], "/io/in": ["OSC", "USB"], "/io/in/OSC": ["1", "2"], "/io/in/OSC/1": ["mute", "name"],
        "/io/in/OSC/2": ["mute", "name"], "/io/in/USB": ["1", "2"], "/io/in/USB/1": ["mute", "g"], "/io/in/USB/2": ["mute", "g"]}
LEAVES = {"/io/out/A/19/grp": "OSC", "/io/out/A/19/in": 1, "/io/out/A/20/grp": "OFF", "/io/out/A/20/in": 1,
          "/io/in/OSC/1/mute": 0, "/io/in/OSC/1/name": "PINK", "/io/in/OSC/2/mute": 0, "/io/in/OSC/2/name": "",
          "/io/in/USB/1/mute": 0, "/io/in/USB/1/g": -3.5, "/io/in/USB/2/mute": 1, "/io/in/USB/2/g": 0.0}


@pytest.fixture
def wing(monkeypatch):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    s.settimeout(0.05)
    seen, stop = [], threading.Event()

    def serve():
        while not stop.is_set():
            try:
                d, a = s.recvfrom(4096)
            except socket.timeout:
                continue
            seen.append(d)
            path = d[:d.index(b"\0")].decode()
            if len(seen) % 5 == 0:                       # every fifth one is lost
                continue
            if path in TREE:
                m = pad(path.encode()) + pad(b"," + b"s" * len(TREE[path])) + b"".join(pad(x.encode()) for x in TREE[path])
            elif path in LEAVES:
                v = LEAVES[path]
                m = pad(path.encode()) + (pad(b",s") + pad(v.encode()) if isinstance(v, str) else
                                          pad(b",sfi" if isinstance(v, int) else b",sff") + pad(str(v).encode()) +
                                          struct.pack(">f", 0.5) + struct.pack(">i" if isinstance(v, int) else ">f",
                                                                               v - 1 if path.endswith("/in") else v))
            else:
                continue
            s.sendto(m, a)
    t = threading.Thread(target=serve)
    t.start()
    monkeypatch.setattr(wr, "OSC_PORT", s.getsockname()[1])
    monkeypatch.setattr(wr, "ONE_CHILD", {("out", "A")})
    w = wr.Wing("127.0.0.1")
    w.seen = seen
    yield w
    stop.set()
    t.join()
    w.close()
    s.close()


def test_the_whole_tree_is_read_and_nothing_is_set(wing):
    st = wing.read(["/io"])
    assert st == LEAVES
    assert all(d.endswith(b",\0\0\0") for d in wing.seen)              # no request carries a value
    assert wr.routing(st) == {"A.19": {"source": "OSC.1", "source_settings": {"mute": 0, "name": "PINK"}}}


def test_only_plain_addresses_go_out():
    assert wr.request("/ch/1/fdr") == b"/ch/1/fdr\0\0\0,\0\0\0"
    for bad in ("ch/1", "/ch/1 ,s", "/ch/*", "/ch/1\0,f", "/?", "/#"):
        with pytest.raises(ValueError):
            wr.request(bad)


def test_an_address_that_never_answers_is_none(wing):
    assert wing.read(["/nothing"]) == {"/nothing": None}


def test_changes():
    assert wr.changes({"/a": 1, "/b": 2}, {"/a": 1, "/b": 3, "/c": 4}) == {"/b": [2, 3], "/c": [None, 4]}
