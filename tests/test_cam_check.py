"""cam_check.py's ring reading on synthetic pictures: right colours, a wrong colour, stale references, night mode, the
plan. Offline: no camera, no USB, no pytapo."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "helix-floor", "floor", "auto"))
import cam_check as cm  # noqa: E402

SW = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11]
RGB = {1: (240, 240, 240), 2: (230, 30, 30), 3: (220, 90, 20), 4: (240, 150, 40), 5: (235, 220, 40), 6: (40, 210, 60),
       7: (40, 200, 190), 8: (40, 70, 230), 9: (140, 60, 220), 10: (230, 90, 180), 11: (35, 35, 35)}


def frame(state, seed=0):
    """A 1080 x 1920 picture with a ring per switch: {fs: (colour, 'on' | 'byp' | 'off')}."""
    rnd = np.random.default_rng(seed)
    a = np.full((1080, 1920, 3), 30.0) + rnd.normal(0, 2, (1080, 1920, 3))
    yy, xx = np.mgrid[-cm.HALF:cm.HALF, -cm.HALF:cm.HALF]
    ring = (np.hypot(yy, xx) > 18) & (np.hypot(yy, xx) < 30)
    for fs, (c, s) in state.items():
        x, y = cm.CENTRES[fs]
        k = 1.0 if s == "on" else 0.45 if s == "byp" else 0.0
        a[y - cm.HALF:y + cm.HALF, x - cm.HALF:x + cm.HALF][ring] = 30 + k * (np.array(RGB[c]) - 30)
    return np.clip(a, 0, 255).astype(np.uint8)


def refs():
    ref = {(fs, c, s): cm.feature(frame({fs: (c, s)}, seed=1), cm.CENTRES[fs])
           for fs in SW for c in range(1, 11) for s in ("on", "byp")}
    ref.update({(fs, cm.OFF, "off"): cm.feature(frame({fs: (cm.OFF, "off")}, seed=1), cm.CENTRES[fs]) for fs in SW})
    return {"centres": dict(cm.CENTRES), "noise": {fs: 1.0 for fs in SW}, "ref": ref}


def test_reads_what_is_shown():
    r = refs()
    want = {"mix": {fs: (cm.SAFE[i % 6], "on" if i % 2 else "byp") for i, fs in enumerate(SW)},
            "off": {fs: (cm.OFF, "off") for fs in SW}}
    frames = {k: frame(w, seed=2) for k, w in want.items()}
    rows, bad = cm.judge(frames, want, r, cm.SAFE + [cm.OFF])
    assert bad == [] and len(rows) == 20


def test_a_wrong_colour_fails():
    r = refs()
    want = {"mix": {fs: (2, "on") for fs in SW}}
    shown = {**want["mix"], 4: (8, "on")}                # FS4 shows Blue where Red was asked for
    rows, bad = cm.judge({"mix": frame(shown, seed=3)}, want, r, cm.SAFE + [cm.OFF])
    assert bad == ["mix: FS4 Red/on read as Blue/on"]


def test_bypassed_is_not_on():
    r = refs()
    want = {"m": {fs: (6, "on") for fs in SW}}
    rows, bad = cm.judge({"m": frame({fs: (6, "byp") for fs in SW}, seed=4)}, want, r)
    assert len(bad) == 10 and all("read as Green/byp" in b for b in bad)


def test_stale_references_are_named():
    r = refs()
    want = {"m": {fs: (1, "on") for fs in SW}}
    dark = (frame(want["m"], seed=5) * 0.5).astype(np.uint8)
    rows, bad = cm.judge({"m": dark}, want, r)
    assert bad and bad[0].startswith("STALE")


def test_night_mode_has_no_colour():
    day = frame({fs: (2, "on") for fs in SW}).astype(float)
    day[:540] = (150, 110, 70)                           # the wooden table: day frames measured ~15 on 2026-12-21
    grey = day.mean(axis=2, keepdims=True).repeat(3, 2)  # night frames: 0.00
    assert cm.colour(grey) < cm.GREY < cm.colour(day)


def test_plan_sees_every_switch_on_and_bypassed():
    p = cm.plan_rings(SW, seed=7)
    assert set(p) == {"off", "mix1", "mix2"}
    for fs in SW:
        (c1, on1), (c2, on2) = (p["mix1"][0][fs], p["mix1"][1][fs]), (p["mix2"][0][fs], p["mix2"][1][fs])
        assert {c1, c2} <= set(cm.SAFE) and c1 != c2 and on1 != on2
    assert sum(p["mix1"][1].values()) == len(SW) // 2


def test_refine_finds_a_moved_ring():
    shots = [frame({fs: (c, "on") for fs in SW}) for c in (1, 2, 6, 8, 11)]
    moved = {fs: (x + 4, y - 3) for fs, (x, y) in cm.CENTRES.items()}
    shifted = [np.roll(np.roll(f, 4, axis=1), -3, axis=0) for f in shots]
    for fs in SW:
        x, y = cm.refine(shifted, cm.CENTRES[fs])
        assert abs(x - moved[fs][0]) <= 2 and abs(y - moved[fs][1]) <= 2


def test_refs_that_cannot_be_told_apart_are_refused():
    r = refs()
    assert min(cm.separation(r["ref"], r["noise"], cm.SAFE + [cm.OFF]).values()) > cm.MIN_SEPARATION
    blown = {k: np.full_like(v, 250.0) + (k[1] % 3) for k, v in r["ref"].items()}      # every ring blown out to white
    assert max(cm.separation(blown, {fs: 4.0 for fs in SW}, cm.SAFE + [cm.OFF]).values()) < cm.MIN_SEPARATION


def test_logins_file_and_url(tmp_path):
    p = tmp_path / "helix-cam.env"
    p.write_text("# comment\nCAM_HOST=10.0.0.5\nCAM_USER=cam user\nCAM_PASSWORD=p@ss:w/rd=1#\"x\nTAPO_PASSWORD= sp ace\n"
                 "NO_EQUALS_LINE\n")
    env = cm.load_env(str(p))
    url, pw, host = cm.cam_settings(env, environ={})
    assert host == "10.0.0.5"
    assert url == "rtsp://cam%20user:p%40ss%3Aw%2Frd%3D1%23%22x@10.0.0.5:554/stream1"
    assert pw == " sp ace"                                           # taken as written
    assert cm.cam_settings(env, environ={"CAM_URL": "rtsp://given"})[0] == "rtsp://given"
    assert cm.cam_settings({}, environ={}) == (None, None, cm.CAM_HOST)
    assert cm.load_env(str(tmp_path / "missing.env")) == {}
