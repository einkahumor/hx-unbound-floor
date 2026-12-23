"""The camera over the Floor (Tapo C310), for what USB can't show: the footswitch ring colours, and the scribble strips.
Opt-in only: no other check runs it (owner 2026-12-21: use the camera only when it's really needed).

  cam_check.py ref [--refs DIR]      record each switch's ring in every state (10 colours on and bypassed, and Off;
                                     21 shots, about 2 minutes); again after the camera moves or the room light changes
  cam_check.py rings [--refs DIR]    the check: a few shots of known colours (the six that are far apart, on, bypassed and
                                     Off), each switch read against its own references
  cam_check.py night --out F.png     one night-mode picture (scribble strips and screen are readable only in night
                                     mode), then back to day mode
  cam_check.py boot --out DIR        power-cycle the Floor through the Shelly 1 and film the boot in night mode: frames
                                     at 2 a second into a new folder, timeline.json beside them; [--seconds 90] after
                                     the power is back, [--shelly 192.168.0.20]. Refuses while a flash or check runs.

The logins (owner 2026-12-23) are in ~/.config/helix-cam.env on the Pi (CAM_ENV overrides; chmod 600; KEY=value lines,
no quotes, read here, never sourced or printed): CAM_HOST, CAM_USER + CAM_PASSWORD (the Tapo camera account, for the
RTSP stream), TAPO_PASSWORD (the TP-Link account, for pytapo as user admin). CAM_URL in the environment still wins over
the file's camera account; without TAPO_PASSWORD, night and boot read the password from stdin. The camera stays in day
mode: the ring colours need it, and `night` and `boot` put it back. Day/night goes through pytapo in its own venv
(CAM_PY, default ~/cam-venv/bin/python); the password goes to the helper on its stdin.

ref and rings work like control_check.py: on the empty scratch preset (the last of the last setlist), 10 Gain blocks on
FS1..5 and FS7..11, Stomp mode; colours (preset key 3 -> 8, entry 16, gated by 15) and on/bypassed are written to the
edit buffer only, never saved; the preset that was on is loaded again. Refuses to start with unsaved edits.

Learned on CE1 2026-12-20 (captures/rings): one reference for all switches does not work (the angle and the cap
differ per switch); per-switch references read 49/50 blind, the miss Light Orange vs Yellow. Closest pairs: Light
Orange / Yellow, Red / Dark Orange, Blue / Violet bypassed: rings uses none of those pairs.
"""
import argparse
import json
import os
import random
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]

NAMES = ["", "White", "Red", "Dark Orange", "Light Orange", "Yellow", "Green", "Turquoise", "Blue", "Violet", "Pink", "Off"]
OFF = 11
SAFE = [1, 2, 5, 6, 8, 10]                     # White, Red, Yellow, Green, Blue, Pink: far apart on this camera
CENTRES = {1: (267, 605), 2: (439, 605), 3: (632, 603), 4: (835, 601), 5: (1040, 599),      # (x, y) in the 1920 x 1080
           7: (269, 811), 8: (441, 819), 9: (634, 821), 10: (837, 821), 11: (1043, 819)}    # frame, refined by `ref`
HALF = 50                                      # a 100 x 100 patch around each ring
_yy, _xx = np.mgrid[-HALF:HALF, -HALF:HALF]
_R = np.hypot(_yy, _xx)
_RB = _R.reshape(HALF, 2, HALF, 2).mean((1, 3))
RING = (_RB > 14) & (_RB < 40)                 # the ring and its glow, in 2 x 2 blocks
LIVE = "/dev/shm/cam_live.ppm"
DEFAULT_REFS = os.path.join(HERE, "checks", "cam-ref")
GREY = 3.0                                     # a frame's colour (mean |pixel - its grey|) below this = night mode


# ------------------------------------------------------------------------------------------------ pictures
def patch(a, c):
    x, y = c
    return a[y - HALF:y + HALF, x - HALF:x + HALF].astype(float)


def feature(a, c):
    """This switch's ring and glow: the mean colour of 2 x 2 blocks in the annulus."""
    p = patch(a, c)
    return p.reshape(HALF, 2, HALF, 2, 3).mean((1, 3))[RING].ravel()


def colour(a):
    a = a.astype(int)
    return float(np.abs(a - a.mean(axis=2, keepdims=True)).mean())


def refine(frames, c):
    """The ring's centre from the shots themselves: the outer edge of what changes between them."""
    s = np.stack([patch(f, c) for f in frames]).std(0).sum(2)
    m = (s > 0.35 * np.percentile(s, 99)) & (_R < 40)
    ys, xs = np.nonzero(m)
    if len(ys) < 50:
        return c
    r = (np.percentile(ys, 99) - np.percentile(ys, 1)) / 2
    dy = (np.percentile(ys, 99) + np.percentile(ys, 1)) / 2 - HALF
    dx = np.percentile(xs, 99) - r - HALF
    return int(round(c[0] + dx)), int(round(c[1] + dy))


def read(a, fs, refs, among=None):
    """-> (colour, state, distance, distance of the next best) against this switch's references (only the colours in
    `among`, if given: the check shows only those, so a near colour it never shows can't be read)."""
    f = feature(a, refs["centres"][fs])
    d = sorted((float(np.sqrt(np.mean((f - v) ** 2))), c, s) for (g, c, s), v in refs["ref"].items()
               if g == fs and (among is None or c in among))
    return d[0][1], d[0][2], d[0][0], d[1][0]


MIN_SEPARATION = 1.4                           # closest pair of references / noise: daylight 1.6..2.5, dark room 0.85


def separation(ref, noise, among):
    """{fs: the distance between this switch's two closest references (colours in `among`) / its noise}."""
    out = {}
    for fs in sorted({k[0] for k in ref}):
        v = [x for k, x in ref.items() if k[0] == fs and k[1] in among]
        d = min(float(np.sqrt(np.mean((a - b) ** 2))) for i, a in enumerate(v) for b in v[i + 1:])
        out[fs] = d / max(noise[fs], 1.0)
    return out


def save_refs(folder, centres, ref, noise):
    os.makedirs(folder, exist_ok=True)
    np.savez_compressed(os.path.join(folder, "refs.npz"), **{f"{fs}_{c}_{s}": v for (fs, c, s), v in ref.items()})
    json.dump({"centres": {str(k): v for k, v in centres.items()}, "noise": {str(k): v for k, v in noise.items()},
               "made": time.strftime("%Y-%m-%d %H:%M")}, open(os.path.join(folder, "refs.json"), "w"), indent=1)


def load_refs(folder):
    meta = json.load(open(os.path.join(folder, "refs.json")))
    z = np.load(os.path.join(folder, "refs.npz"))
    ref = {}
    for k in z.files:
        fs, c, s = k.split("_")
        ref[int(fs), int(c), s] = z[k]
    return {"centres": {int(k): tuple(v) for k, v in meta["centres"].items()},
            "noise": {int(k): v for k, v in meta["noise"].items()}, "ref": ref, "made": meta.get("made")}


def judge(frames, want, refs, among=None):
    """frames {name: frame}, want {name: {fs: (colour, state)}} -> (rows, problems). A reading counts only when its
    best match is clearly the expected one; a far-off best match everywhere means the references are stale."""
    rows, bad, far = [], [], 0
    for name, w in want.items():
        for fs, (c, s) in sorted(w.items()):
            gc, gs, d0, d1 = read(frames[name], fs, refs, among)
            ok = (gc, gs) == (c, s)
            if d0 > 3 * refs["noise"][fs] + 8:
                far += 1
            rows.append((name, fs, f"{NAMES[c]}/{s}", f"{NAMES[gc]}/{gs}", round(d0, 1), round(d1, 1), ok))
            if not ok:
                bad.append(f"{name}: FS{fs} {NAMES[c]}/{s} read as {NAMES[gc]}/{gs}")
    if far > len(rows) // 2:
        bad.insert(0, f"STALE: {far} of {len(rows)} readings are far from every reference (camera moved or room light "
                      "changed): run `cam_check.py ref` again")
    return rows, bad


# ------------------------------------------------------------------------------------------------ the camera
class Camera:
    """One RTSP stream, the newest frame always in LIVE (3 a second)."""

    def __init__(self, url, say=print):
        self.url, self.say, self.p = url, say, None

    def __enter__(self):
        for tr in ("udp", "tcp", "udp"):                  # the camera refused TCP twice on 2026-12-20; UDP works
            if os.path.exists(LIVE):
                os.remove(LIVE)
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-rtsp_transport", tr, "-i", self.url, "-an",
                                       "-vf", "fps=3", "-update", "1", "-atomic_writing", "1", LIVE],
                                      stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(80):
                time.sleep(0.1)
                if os.path.exists(LIVE):
                    return self
                if self.p.poll() is not None:
                    break
            self.close()
        raise RuntimeError("camera: no picture (CAM_URL right? camera on?)")

    def frame(self, settle=2.0):
        time.sleep(settle)                                # the rings change, then a fresh frame
        if time.time() - os.path.getmtime(LIVE) > 1.5:
            raise RuntimeError("camera: the stream stalled")
        d = open(LIVE, "rb").read()
        w, h = map(int, d.split(b"\n", 3)[1].split())
        return np.frombuffer(d[-w * h * 3:], np.uint8).reshape(h, w, 3).copy()

    def close(self):
        if self.p and self.p.poll() is None:
            self.p.terminate()
            self.p.wait()

    def __exit__(self, *a):
        self.close()


TAPO = r'''
import sys, time
p = sys.stdin.readline().rstrip("\n")
from pytapo import Tapo
t = Tapo(sys.argv[1], "admin", p)
if sys.argv[2] == "get":
    print(t.getDayNightMode())
else:
    t.setDayNightMode(sys.argv[2]); print(t.getDayNightMode())
'''


CAM_ENV = os.path.expanduser(os.environ.get("CAM_ENV", "~/.config/helix-cam.env"))
CAM_HOST = "192.168.0.72"
SHELLY_HOST = "192.168.0.20"                    # the Shelly 1 on the Floor's power cable (by DHCP: it may move)
BUSY = r"flasher/cli\.py|pi_run\.sh|unit_check\.py|control_check\.py|audio_check\.py"   # others that use the unit


def tapo(mode, password, host=CAM_HOST):
    """Day/night through pytapo in its own venv: 'on' = night, 'off' = day, 'get'. The password goes on its stdin."""
    py = os.environ.get("CAM_PY", os.path.expanduser("~/cam-venv/bin/python"))
    r = subprocess.run([py, "-c", TAPO, host, mode], input=password + "\n", capture_output=True, text=True, timeout=30)
    if r.returncode:
        raise RuntimeError("tapo: " + (r.stderr.strip().splitlines() or ["?"])[-1].replace(password, "***")[:200])
    return r.stdout.strip()


def load_env(path=CAM_ENV):
    """The logins file: KEY=value lines, the value everything after the first '=' (no quotes, no shell); {} without it."""
    env = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            line = line.rstrip("\r\n")
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                env[k.strip()] = v
    return env


def cam_settings(env, environ=None):
    """(RTSP url, TP-Link password or None, camera host). CAM_URL in the environment wins; else the file's camera
    account, quoted into the URL (passwords may hold any character)."""
    from urllib.parse import quote
    environ = os.environ if environ is None else environ
    host = env.get("CAM_HOST") or CAM_HOST
    url = environ.get("CAM_URL")
    if not url and env.get("CAM_USER") and env.get("CAM_PASSWORD"):
        url = f"rtsp://{quote(env['CAM_USER'], safe='')}:{quote(env['CAM_PASSWORD'], safe='')}@{host}:554/stream1"
    return url, env.get("TAPO_PASSWORD") or None, host


def shelly(host, turn=None, timeout=5):
    """The Shelly 1's relay (Gen1 HTTP API, no login): read it, or switch it ('on' / 'off'). True = on."""
    import urllib.request
    with urllib.request.urlopen(f"http://{host}/relay/0" + (f"?turn={turn}" if turn else ""), timeout=timeout) as r:
        return bool(json.load(r)["ison"])


def busy():
    """The command lines of anything else that talks to the unit (a flash, a check); [] when it is free."""
    r = subprocess.run(["pgrep", "-af", BUSY], capture_output=True, text=True)
    return [line for line in r.stdout.splitlines() if line.split()[0] != str(os.getpid())]


def boot(out, password, url, host=CAM_HOST, plug=SHELLY_HOST, seconds=90, say=print):
    """Power-cycle the Floor through the Shelly and film it in night mode (the boot screen and the strips): frames at
    2 a second into OUT (f0001.jpg ...), timeline.json beside them. The Shelly turns itself back on 10 s after off
    (its auto-on); if it hasn't after 20 s, this turns it on. Always ends with the power on and the camera in day mode."""
    others = busy()
    if others:
        raise RuntimeError("something else is using the unit: " + "; ".join(others)[:200])
    if not shelly(plug):
        raise RuntimeError(f"the Shelly at {plug} is off already (the Floor has no power): not touched")
    os.makedirs(out, exist_ok=True)
    if any(f.endswith(".jpg") for f in os.listdir(out)):
        raise RuntimeError(f"{out} has frames already: give a new folder")
    first = os.path.join(out, "f0001.jpg")
    t = {"start": time.time()}
    before = tapo("get", password, host)
    rec = None
    try:
        tapo("on", password, host)
        time.sleep(3)                                     # grey within ~2 s (2026-12-21)
        for tr in ("udp", "tcp", "udp"):                  # the camera refused TCP twice on 2026-12-20; UDP works
            rec = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-rtsp_transport", tr, "-i", url, "-an",
                                    "-vf", "fps=2", "-q:v", "3", os.path.join(out, "f%04d.jpg")],
                                   stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(80):
                time.sleep(0.1)
                if os.path.exists(first) or rec.poll() is not None:
                    break
            if os.path.exists(first):
                break
            rec.terminate()
            rec.wait()
            rec = None
        if rec is None:
            raise RuntimeError("camera: no picture")
        t["first_frame"] = time.time()
        time.sleep(3)                                     # a few frames of the unit as it was
        t["off"] = time.time()
        if shelly(plug, "off"):
            raise RuntimeError("the Shelly didn't switch off")
        say("power: off (the Shelly's auto-on brings it back after 10 s)")
        while not shelly(plug):
            waited = time.time() - t["off"]
            if waited > 40:
                raise RuntimeError("the Shelly stays off")
            if waited > 20:
                say("power: no auto-on after 20 s: switching on")
                shelly(plug, "on")
            time.sleep(0.5)
        t["on"] = time.time()
        say(f"power: on again after {t['on'] - t['off']:.1f} s; filming the boot for {seconds} s")
        time.sleep(seconds)
    finally:
        try:
            if not shelly(plug):
                shelly(plug, "on")
                say("power: switched back on")
        finally:
            if rec is not None:
                rec.terminate()
                rec.wait()
            t["end"] = time.time()
            now = tapo("off", password, host)
            say(f"camera: was {before}, now {now} (off = day mode)")
            n = len([f for f in os.listdir(out) if f.endswith(".jpg")])
            with open(os.path.join(out, "timeline.json"), "w") as f:
                json.dump({**t, "fps": 2, "frames": n}, f, indent=1)
            say(f"{n} frames in {out}")


def night(out, password, url, host=CAM_HOST, say=print):
    """One night picture, then day mode again (always)."""
    before = tapo("get", password, host)
    try:
        tapo("on", password, host)
        time.sleep(3)                                     # grey within ~2 s (2026-12-21)
        for tr in ("udp", "tcp", "udp"):
            r = subprocess.run(["ffmpeg", "-loglevel", "error", "-rtsp_transport", tr, "-i", url, "-frames:v", "1", "-y",
                                out], capture_output=True, timeout=30)
            if r.returncode == 0:
                break
        else:
            raise RuntimeError("camera: no picture")
    finally:
        now = tapo("off", password, host)
        say(f"camera: was {before}, now {now} (off = day mode)")
    say("night picture:", out)


# ------------------------------------------------------------------------------------------------ the unit
def layout(sec):
    """The footswitch rows' colour entries: [(fs, entry)]."""
    return [(n + 1, e) for n, row in enumerate(sec[3][8]) for e in (row or []) if isinstance(e, dict) and 15 in e]


def paint(u, base, colours, on):
    """base with palette index per switch, and every block on or bypassed (bool, or {fs: bool})."""
    import control_check as cc
    import hx_ctl
    import unit_check as uc
    magic, sec = hx_ctl.decode_preset(base)
    for fs, e in layout(sec):
        if fs in colours:
            e[15], e[16] = True, colours[fs]
    slot_on = {cc.SLOTS[fs]: v for fs, v in on.items()} if isinstance(on, dict) else None
    for d in (0, 1):
        for i in uc.PATH_A:
            b = sec[d][22][i]
            if b.get(19) != 8 and isinstance(b.get(20), dict) and 10 in b[20]:
                b[20][10] = slot_on.get(d * 20 + i, True) if slot_on is not None else on
    u.set_blob(hx_ctl.encode_preset(magic, sec, like=base))


def on_scratch(url, shots, say=print):
    """Run shots(cam, show) on the scratch preset's ten switches; show(colours, on) paints. Always back as before."""
    import control_check as cc
    import unit_check as uc
    with uc.Services(uc.DEFAULT_SERVICES.split(), say=say):
        u = uc.Unit()
        rig = cc.Rig(u, say)
        try:
            rig.start()
            rig.set_up_switches()
            rig.to_mode(cc.STOMP)
            base = u.get_blob()
            with Camera(url, say) as cam:
                frame = cam.frame(0.5)
                if colour(frame) < GREY:
                    raise uc.Fail("the camera is in night mode (no colour): switch it to day mode first")
                return shots(cam, lambda colours, on: paint(u, base, colours, on))
        finally:
            try:
                if rig.origin is not None:                # (start refused: nothing was changed)
                    say("back on the preset and footswitch mode from before" if rig.back() else
                        "NOT back on the preset from before: check")
            finally:
                u.close()


def do_ref(url, folder, say=print):
    import control_check as cc
    sw = cc.SWITCHES

    def shots(cam, show):
        frames, want = [], []
        show({fs: OFF for fs in sw}, True)
        frames.append(cam.frame()); want.append({fs: (OFF, "off") for fs in sw})
        for r in range(10):                               # every colour on every switch, on and bypassed
            col = {fs: (n + r) % 10 + 1 for n, fs in enumerate(sw)}
            for on in (True, False):
                show(col, on)
                frames.append(cam.frame()); want.append({fs: (c, "on" if on else "byp") for fs, c in col.items()})
                say(f"  shot {len(frames)}/22")
        show({fs: OFF for fs in sw}, True)
        frames.append(cam.frame())                        # Off again: how much the same picture varies
        return frames, want

    frames, want = on_scratch(url, shots, say)
    centres = {fs: refine(frames[:-1], CENTRES[fs]) for fs in sw}
    ref = {(fs, c, s): feature(f, centres[fs]) for f, w in zip(frames, want) for fs, (c, s) in w.items()}
    noise = {fs: float(np.sqrt(np.mean((feature(frames[0], centres[fs]) - feature(frames[-1], centres[fs])) ** 2)))
             for fs in sw}
    weak = {fs: round(r, 2) for fs, r in separation(ref, noise, SAFE + [OFF]).items() if r < MIN_SEPARATION}
    if weak:
        raise RuntimeError(f"the camera can't tell the colours apart on {', '.join(f'FS{fs}' for fs in weak)} (closest "
                           f"pair / noise {min(weak.values())}, needs {MIN_SEPARATION}): too dark? (in a dark room the "
                           "lit rings blow out to white, 2026-12-21). Nothing saved.")
    save_refs(folder, centres, ref, noise)
    say(f"references: {len(ref)} ({len(sw)} switches x 21 states) in {folder}; centres moved by up to "
        f"{max(abs(centres[fs][0] - CENTRES[fs][0]) + abs(centres[fs][1] - CENTRES[fs][1]) for fs in sw)} px")
    return 0


def plan_rings(switches, seed=None):
    """Off on every switch, then two shots of the six safe colours: half the switches on, half bypassed, and the other
    way round in the second shot, each switch in another colour there."""
    rnd = random.Random(seed)
    half = set(rnd.sample(switches, len(switches) // 2))
    first = {fs: rnd.choice(SAFE) for fs in switches}
    second = {fs: rnd.choice([c for c in SAFE if c != first[fs]]) for fs in switches}
    return {"off": ({fs: OFF for fs in switches}, True),
            "mix1": (first, {fs: fs in half for fs in switches}),
            "mix2": (second, {fs: fs not in half for fs in switches})}


def do_rings(url, folder, say=print, seed=None):
    import control_check as cc
    if not os.path.exists(os.path.join(folder, "refs.json")):
        raise RuntimeError(f"no references in {folder}: run `cam_check.py ref` first")
    refs = load_refs(folder)
    say(f"references from {refs['made']}")
    plan = plan_rings(cc.SWITCHES, seed)

    def shots(cam, show):
        frames = {}
        for name, (col, on) in plan.items():
            show(col, on)
            frames[name] = cam.frame()
        return frames

    frames = on_scratch(url, shots, say)
    want = {name: {fs: (c, "off" if c == OFF else "on" if (on if isinstance(on, bool) else on[fs]) else "byp")
                   for fs, c in col.items()} for name, (col, on) in plan.items()}
    rows, bad = judge(frames, want, refs, SAFE + [OFF])
    for name, fs, w, g, d0, d1, ok in rows:
        say(f"  {'ok ' if ok else 'BAD'} {name:5s} FS{fs:<2d} {w:18s} read {g:18s} {d0:6.1f} (next {d1:.1f})")
    for b in bad:
        say("PROBLEM:", b)
    say("rings:", "PASS" if not bad else "FAIL")
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("ref", "rings", "night", "boot"))
    ap.add_argument("--refs", default=DEFAULT_REFS)
    ap.add_argument("--out", help="night: the picture to write; boot: a new folder for the frames")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--seconds", type=int, default=90, help="boot: how long to film after the power is back")
    ap.add_argument("--shelly", default=SHELLY_HOST, help="boot: the Shelly 1's address")
    a = ap.parse_args(argv)
    url, password, host = cam_settings(load_env())
    if not url:
        sys.exit(f"no camera address: CAM_URL, or CAM_USER and CAM_PASSWORD in {CAM_ENV}")

    def mask(s):
        for x in (url, password):
            s = s.replace(x, "***") if x else s
        return s

    import unit_check as uc
    try:
        if a.what in ("night", "boot"):
            if not a.out:
                sys.exit(f"{a.what} needs --out")
            password = password or sys.stdin.readline().rstrip("\n")
            if a.what == "night":
                night(a.out, password, url, host)
            else:
                boot(a.out, password, url, host, a.shelly, a.seconds)
            return 0
        return do_ref(url, a.refs) if a.what == "ref" else do_rings(url, a.refs, seed=a.seed)
    except (uc.Fail, RuntimeError, OSError) as e:
        print("STOPPED:", mask(str(e)))
        return 2


if __name__ == "__main__":
    sys.exit(main())
