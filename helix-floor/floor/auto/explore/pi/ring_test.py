"""Ring colors seen by the camera. Edit buffer of the empty scratch preset only, never a save; the edit buffer that was
on is kept in a file and written back. CAM_URL in the environment. Usage: ring_test.py OUT pilot|full"""
import json, os, subprocess, sys, time
H = os.path.expanduser("~/floor-ce"); sys.path[:0] = [H, H + "/hx"]
import unit_check as uc, control_check as cc
import hx_ctl
OUT, PHASE = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
def say(*a): print(f"{time.time() - t0:6.1f}", *a, flush=True)
import numpy as np
LIVE = "/dev/shm/ring_live.ppm"; CAM = None
def cam_start():
    global CAM
    for tr in ("udp", "tcp", "udp"):
        if os.path.exists(LIVE): os.remove(LIVE)
        CAM = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-rtsp_transport", tr, "-i", os.environ["CAM_URL"], "-an", "-vf", "fps=3",
                                "-update", "1", "-atomic_writing", "1", LIVE], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            time.sleep(0.1)
            if os.path.exists(LIVE): say("camera", tr); return
            if CAM.poll() is not None: break
        cam_stop()
    raise RuntimeError("camera: no picture")
def cam_stop():
    if CAM and CAM.poll() is None: CAM.terminate(); CAM.wait()
FR = {}
def shot(name, want):
    time.sleep(2.0)
    if time.time() - os.path.getmtime(LIVE) > 1.0: raise RuntimeError("camera: stream stalled")
    d = open(LIVE, "rb").read(); w, h = map(int, d.split(b"\n", 3)[1].split())
    FR[name] = np.frombuffer(d[-w * h * 3:], np.uint8).reshape(h, w, 3).copy(); WANT[name] = want; say("shot", name)
WANT = {}
def paint(u, base, colors, on=True):
    """base blob with palette index per switch (dict fs -> index or None = auto) and every block on / bypassed."""
    magic, sec = hx_ctl.decode_preset(base)
    for e in walk_layout(sec):
        fs = e["fs"]
        if fs in colors:
            c = colors[fs]; e["entry"][15], e["entry"][16] = c is not None, c or 0
    for d in (0, 1):
        for i in uc.PATH_A:
            b = sec[d][22][i]
            if b.get(19) != 8 and isinstance(b.get(20), dict) and 10 in b[20]: b[20][10] = on[d * 20 + i] if isinstance(on, dict) else on
    u.set_blob(hx_ctl.encode_preset(magic, sec, like=base))
def walk_layout(sec):
    return [{"fs": n + 1, "entry": e} for n, row in enumerate(sec[3][8]) for e in (row or []) if isinstance(e, dict) and 15 in e]
u = uc.Unit(); rig = cc.Rig(u, say); saved = None
with uc.Services(uc.DEFAULT_SERVICES.split(), say=say):
    try:
        c = u.current(); say("current", c["setlist"], c["preset"], c["name"], "edited", c["raw"].get("117"), "snapshot", c["raw"].get("92"))
        ids = (14, 15, 16, 21, 25); before = {i: rig.setting(i) for i in ids}; say("settings", before)
        saved = u.get_blob(); open(f"{OUT}/editbuf_before.bin", "wb").write(saved)
        names = u.preset_names(7); last = names[-1] if isinstance(names, list) else max(names.items())
        if last[1] != "New Preset": raise uc.Fail(f"scratch not empty: {last}")
        rig.origin, rig.mode0 = (c["setlist"], c["preset"]), before[21]; snap0 = c["raw"].get("92")
        u.select(7, 127); c2 = u.current()
        if (c2["setlist"], c2["preset"]) != (7, 127): raise uc.Fail("scratch did not load")
        rig.set_up_switches(); rig.to_mode(cc.STOMP); base = u.get_blob()
        _, sec = hx_ctl.decode_preset(base); lay = sec[3][8]
        say("layout type", type(lay).__name__, "len", len(lay)); say(str(lay)[:700])
        say("entries", [(e["fs"], e["entry"][15], e["entry"][16]) for e in walk_layout(sec)])
        cam_start()
        paint(u, base, {fs: 11 for fs in cc.SWITCHES}, True); shot("off", {fs: 11 for fs in cc.SWITCHES})
        for r in (1, 4, 6, 9):
            for on in (True, False):
                col = {fs: (n + r) % 10 + 1 for n, fs in enumerate(cc.SWITCHES)}
                paint(u, base, col, on); shot(f"r{r}_" + ("on" if on else "byp"), col)
        import random; rnd = random.Random(20261220)
        for t in range(4):
            cols = list(range(1, 11)); rnd.shuffle(cols); col = dict(zip(cc.SWITCHES, cols)); st = {fs: rnd.random() < 0.5 for fs in cc.SWITCHES}
            paint(u, base, col, {cc.SLOTS[fs]: v for fs, v in st.items()}); shot(f"t{t}_mix", {fs: [c, "on" if st[fs] else "byp"] for fs, c in col.items()})
        _, s2 = hx_ctl.decode_preset(u.get_blob()); say("last read back", [(e["fs"], e["entry"][16]) for e in walk_layout(s2)])
    finally:
        cam_stop()
        try:
            if saved and rig.origin:
                say("back on origin", rig.back())
                if u.get_blob() != saved: say("content differs from the preset: writing the edit buffer back"); u.set_blob(saved)
                now = u.get_blob(); c = u.current(); after = {i: rig.setting(i) for i in ids}
                say("edit buffer same", now == saved, "decoded same", hx_ctl.decode_preset(now) == hx_ctl.decode_preset(saved), c["setlist"], c["preset"], c["name"], "edited", c["raw"].get("117"), "snapshot", c["raw"].get("92"), "was", snap0)
                say("settings", after, "same", after == before)
        finally: u.close()

np.savez_compressed(f"{OUT}/frames.npz", **{k: v[:, 180:1330] for k, v in FR.items()})
json.dump(WANT, open(f"{OUT}/want.json", "w")); say("saved", len(FR))
