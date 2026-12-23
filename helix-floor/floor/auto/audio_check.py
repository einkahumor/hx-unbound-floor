"""Audio routing checks through the WING: every source plays its own tone, every output is recorded, and each case
says which sources must arrive where (and that everything else stays silent). Run only the cases a change touches.

  audio_check.py list                         the cases and their groups (audio_cases.py)
  audio_check.py run NAME|GROUP ...           run those cases ("all" = every case)
  audio_check.py probe                        no set-up: one recording with the preset that is on, levels only

  --only WING|HELIX   open one sound card only: play its sources, record its outputs, judge only those (the other
                      card is never opened). HELIX alone: the Floor's USB in -> DSP -> USB out (group usb-loop);
                      WING alone: the analog and S/PDIF I/O, the Floor's USB used for control only (group analog).
  --repeat N          run the selection N times (a rare fault needs many runs)
  --out DIR           where a failed case's recordings go (<case>.npz: one array per output, 48 kHz; default
                      checks/audio-<time>, made at the first failure)
  After each case the kernel log is read for the Floor's USB audio errors ("cannot get freq": the stalls
  seen on BT1 2026-12-23); the count is printed per case and at the end. So are the xruns aplay / arecord report
  (XRUN lines: a gap made on the Pi, not by the Floor). A failed case also gets LOOK lines: a click's time, tones that
  are no source's.

The rig (owner, 2026-12-21; docs: memory audio-rig): the Pi plays through the WING's USB into the Floor's Guitar (1),
Mic (2) and Return 1..4 (5..8) inputs, and straight into the Floor's USB inputs 1..8 (card HELIX). The Floor's XLR,
1/4", Send 1..4 and Phones come back on the WING's USB 1..10; its USB outputs 1..8 on card HELIX. The WING plays pink
noise into Aux all the time. S/PDIF out is looped to S/PDIF in. The Volume knob sits at noon.

Set-up as control_check.py: the empty scratch preset (the last of the last setlist), its edit buffer only, never
saved; global settings a case changes are put back; the preset that was on is loaded again. Refuses to start with
unsaved edits. Inputs and outputs are set with HX Edit's op 42 (Fretwire: {98: slot, 51: input} / {98: slot, 52:
output}); their numbers are HelixControls.json's input_type / output_type lists (INPUTS / OUTPUTS below).
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]

RATE = 48000
LEVEL = 10 ** (-20 / 20)                       # every tone at -20 dBFS
PLAY_S, SETTLE_S, REC_N = 5.0, 1.5, RATE       # play 5 s, record one second from 1.5 s in (1 Hz bins)

# sources: name -> (card, 0-based channel, Hz); primes apart, below 3.5 kHz, no shared harmonics in the first few
SOURCES = {
    "Guitar": ("WING", 0, 311), "Mic": ("WING", 1, 433), "Return 1": ("WING", 4, 613), "Return 2": ("WING", 5, 797),
    "Return 3": ("WING", 6, 1031), "Return 4": ("WING", 7, 1307),
    "USB 1": ("HELIX", 0, 1559), "USB 2": ("HELIX", 1, 1811), "USB 3": ("HELIX", 2, 2083), "USB 4": ("HELIX", 3, 2357),
    "USB 5": ("HELIX", 4, 2621), "USB 6": ("HELIX", 5, 2903), "USB 7": ("HELIX", 6, 3181), "USB 8": ("HELIX", 7, 3457),
}
AUX = "Aux"                                     # the WING's pink noise: seen in the 6..12 kHz band, where no tone is
DEFAULT_PLAY = [s for s in SOURCES if s not in ("USB 1", "USB 2")]   # USB 1/2 goes straight to the outputs (159)
OUTS = {"XLR L": ("WING", 0), "XLR R": ("WING", 1), "1/4 L": ("WING", 2), "1/4 R": ("WING", 3),
        "Send 1": ("WING", 4), "Send 2": ("WING", 5), "Send 3": ("WING", 6), "Send 4": ("WING", 7),
        "Phones L": ("WING", 9), "Phones R": ("WING", 8),      # the rig's phones pair arrives swapped: L on WING USB
        **{f"USB out {n}": ("HELIX", n - 1) for n in range(1, 9)}}   # 10, R on 9 (every stereo case, BT1 2026-12-23)
CARDS = {"WING": (48, "S24_3LE", 3), "HELIX": (8, "S32_LE", 4)}       # channels, ALSA format, bytes a sample

INPUTS = ["None", "Multi", "Guitar", "Aux", "Variax", "Variax Mags", "Mic", "Return 1", "Return 2", "Return 3",
          "Return 4", "Return 1/2", "Return 3/4", "S/PDIF", "USB 3/4", "USB 5/6", "USB 7/8"]
OUTPUTS = ["None", "Multi", "Path 2A", "Path 2B", "Path 2A+B", "1/4", "XLR", "Send 1/2", "Send 3/4", "Digital",
           "USB 1/2", "USB 3/4", "USB 5/6"]
IO_SLOTS = {1: (0, 9), 2: (20, 29)}            # path -> wire slots of its input and output nodes

PRESENT, ABSENT = -60.0, -75.0                 # a tone's level (dBFS): above = there, below = not; between = unclear
STANDS_OUT, BURIED = 20.0, 10.0                # ... and over the noise in the bins round it (dB): a tone is there only
#                                                if it stands out of the noise; pink noise alone puts ~-68 dBFS into a
#                                                low tone's bin (test_audio_check)
AUX_PRESENT, AUX_ABSENT = -80.0, -95.0         # the pink noise's 6..12 kHz band level (dBFS)
HGK = 382                                      # Hard Gate Key (preset id); parameters: Open, Close, Hold, Decay,
KEY_PARAM = 5                                  # Level, Key (index 5), Key Low Cut, Key High Cut, Key Listen
KEYS = ["Self", "Guitar", "Aux", "Mic", "Return 1", "Return 2", "Return 3", "Return 4", "Digital L", "Digital R",
        "USB 1", "USB 2", "USB 3", "USB 4", "USB 5", "USB 6", "USB 7", "USB 8", "Variax", "Variax Mags"]


# ------------------------------------------------------------------------------------------------ signals
def tones(play, seconds=PLAY_S, cards=None):
    """{card: interleaved int array} with every source in `play` on its channel (every card, or those in `cards`)."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    out = {}
    for card, (ch, _, nbytes) in CARDS.items():
        if cards is not None and card not in cards:
            continue
        a = np.zeros((n, ch))
        for s in play:
            c, i, hz = SOURCES[s]
            if c == card:
                a[:, i] = LEVEL * np.sin(2 * np.pi * hz * t)
        ramp = np.minimum(1, np.minimum(np.arange(n), n - 1 - np.arange(n)) / (0.02 * RATE))  # no clicks
        out[card] = a * ramp[:, None]
    return out


def to_bytes(a, nbytes):
    full = (1 << (8 * nbytes - 1)) - 1
    x = np.round(np.clip(a, -1, 1) * full).astype("<i4")
    if nbytes == 4:
        return x.tobytes()
    b = x.view(np.uint8).reshape(-1, 4)[:, :3]                         # S24_3LE: the low three bytes
    return b.tobytes()


def from_bytes(raw, ch, nbytes):
    b = np.frombuffer(raw, np.uint8)
    n = len(b) // (ch * nbytes)
    b = b[:n * ch * nbytes].reshape(n, ch, nbytes).astype(np.int64)
    x = sum(b[..., k] << (8 * k) for k in range(nbytes))
    top = 1 << (8 * nbytes - 1)
    return np.where(x >= top, x - 2 * top, x) / float(top)


def levels(rec):
    """rec {output: samples} -> {output: {source: dBFS, "Aux": band dBFS}}: each tone's sine level from its 1 Hz bin
    (Hann window), the pink noise as the RMS of the 6..12 kHz band."""
    out = {}
    for name, x in rec.items():
        x = x[:REC_N]
        w = np.hanning(len(x))
        sp = np.fft.rfft(x * w)
        mag = 2 * np.abs(sp) / w.sum()                                  # a sine's amplitude at its bin
        f = np.fft.rfftfreq(len(x), 1 / RATE)
        row = {}
        for s, (_, _, hz) in SOURCES.items():
            k = int(round(hz * len(x) / RATE))
            near = np.r_[mag[k - 40:k - 5], mag[k + 6:k + 41]]
            row[s] = 20 * np.log10(max(mag[k], 1e-12))
            row[s + " floor"] = 20 * np.log10(max(float(np.median(near)), 1e-12))
        band = (f >= 6000) & (f <= 12000)
        p = np.sum(np.abs(sp[band]) ** 2) * 2 / (w ** 2).sum() / len(x)
        row[AUX] = 10 * np.log10(max(p, 1e-24))
        out[name] = row
    return out


def judge(lv, expect, ignore=()):
    """expect {output: [sources]}: those must be there, every other source (Aux too) must not; an output not named
    must carry nothing. -> problems (empty = pass)."""
    bad = []
    for o, row in lv.items():
        if o in ignore:
            continue
        want = set(expect.get(o, []))
        for s, db in row.items():
            if s.endswith(" floor"):
                continue
            if s == AUX:
                there, sure = db > AUX_ABSENT, db >= AUX_PRESENT
            else:
                over = db - row[s + " floor"]
                there, sure = db > ABSENT and over > BURIED, db >= PRESENT and over >= STANDS_OUT
            if s in want and not sure:
                bad.append(f"{o}: {s} missing ({db:.1f} dBFS)")
            elif s not in want and there:
                bad.append(f"{o}: {s} there ({db:.1f} dBFS), not expected")
    return bad


def louder(lv, rules):
    """rules [(output a, output b, source, at least dB)]: a carries source at least that much louder than b."""
    bad = []
    for a, b, s, db in rules:
        d = lv[a][s] - lv[b][s]
        if d < db:
            bad.append(f"{s}: {a} is {d:+.1f} dB against {b}, expected at least {db:+.1f}")
    return bad


def look(x, want):
    """What else is in one output's second of samples, with the wanted sources' tones taken out -> [text]: the loudest
    millisecond above 4 kHz when it stands 20 dB over the usual one (a click), and up to three steady tones over -80 dBFS
    that are no wanted source's."""
    n = len(x)
    sp = np.fft.rfft(np.asarray(x, float))
    hz = np.fft.rfftfreq(n, 1 / RATE)
    for s in want:
        if s in SOURCES:
            sp[np.abs(hz - SOURCES[s][2]) <= 2] = 0
    out = []
    hi = np.fft.irfft(np.where(hz >= 4000, sp, 0), n)
    ms = RATE // 1000
    top = np.abs(hi[:n // ms * ms]).reshape(-1, ms).max(axis=1)
    at, usual = int(np.argmax(top)), float(np.median(top))
    if top[at] > 10 * max(usual, 1e-9):
        loud = int(np.sum(top > 10 * max(usual, 1e-9)))
        out.append(f"click at {at} ms, peak {20 * np.log10(top[at]):.1f} dBFS above 4 kHz ({loud} ms in all over 20 dB "
                   f"above the usual {20 * np.log10(max(usual, 1e-9)):.1f})")
    lev = 2 * np.abs(sp) / n
    near = np.array([np.median(lev[max(0, i - 40):i + 41]) for i in np.argsort(lev)[::-1][:60]])
    found = []
    for i, floor in zip(np.argsort(lev)[::-1][:60], near):
        if lev[i] > 1e-4 and lev[i] > 10 * floor and hz[i] >= 20 and all(abs(hz[i] - f) > 5 for f, _ in found):
            found.append((hz[i], lev[i]))
    for f, a in found[:3]:
        own = [s for s, (_, _, sf) in SOURCES.items() if abs(sf - f) <= 1]
        out.append(f"tone {f:.0f} Hz, {20 * np.log10(a):.1f} dBFS" + (f" ({own[0]}'s)" if own else ""))
    return out


# ------------------------------------------------------------------------------------------------ the sound cards
def card_dev(card):
    return f"hw:CARD={card},DEV=0"


def finish(p, wait, limit=15.0):
    """Wait for a process through `wait(seconds)` (so a USB session's heartbeat goes on) -> its exit code."""
    end = time.monotonic() + limit
    while p.poll() is None:
        if time.monotonic() > end:
            raise RuntimeError(f"{p.args[0]}: still running after {limit:.0f} s")
        wait(0.2)
    return p.returncode


def on_cards(names, cards, table):
    """The names (sources or outputs) whose card is one of `cards` (None: all)."""
    return [x for x in names if cards is None or table[x][0] in cards]


def xrun_lines(who, err):
    """aplay / arecord's own messages -> the xruns among them, with the program and card in front."""
    return [f"{who}: {x.strip()}" for x in err.splitlines() if "underrun" in x or "overrun" in x or "xrun" in x.lower()]


def play_and_record(play, wait=time.sleep, cards=None, xruns=None):
    """Play every source in `play`, record every output -> {output: samples}; with `cards`, only those cards are
    opened (sources and outputs of the others are left out). With the unit open, `wait` must keep its session alive
    (Floor.keep): the Floor drops a session after ~4 s without a heartbeat, and the play takes 5 s (BT1, 2026-12-23:
    every request after the first play timed out). The xruns aplay / arecord report are added to the list `xruns`."""
    d = tempfile.mkdtemp(dir="/dev/shm" if os.path.isdir("/dev/shm") else None)
    procs = []
    try:
        for card, a in tones(play, cards=cards).items():
            ch, fmt, nb = CARDS[card]
            p = os.path.join(d, f"{card}.play")
            open(p, "wb").write(to_bytes(a, nb))
            procs.append((card, subprocess.Popen(["aplay", "-q", "-D", card_dev(card), "-c", str(ch), "-f", fmt, "-r",
                                                  str(RATE), "-t", "raw", p], stderr=subprocess.PIPE)))
        wait(SETTLE_S)
        recs = []
        for card, (ch, fmt, nb) in CARDS.items():
            if cards is not None and card not in cards:
                continue
            p = os.path.join(d, f"{card}.rec")
            recs.append((card, p, subprocess.Popen(["arecord", "-q", "-D", card_dev(card), "-c", str(ch), "-f", fmt,
                                                    "-r", str(RATE), "-t", "raw", "-s", str(REC_N), p],
                                                   stderr=subprocess.PIPE)))
        got, said = {}, []
        for card, p, r in recs:
            rc, err = finish(r, wait), r.stderr.read().decode(errors="replace")
            said += xrun_lines(f"arecord {card}", err)
            if rc:
                raise RuntimeError(f"arecord {card}: {err.strip()[:200]}")
            ch, _, nb = CARDS[card]
            got[card] = from_bytes(open(p, "rb").read(), ch, nb)
        for card, p in procs:
            rc, err = finish(p, wait), p.stderr.read().decode(errors="replace")
            said += xrun_lines(f"aplay {card}", err)
            if rc:
                raise RuntimeError(f"aplay {card}: {err.strip()[:200]}")
        if xruns is not None:
            xruns += said
        return {o: got[c][:, i] for o, (c, i) in OUTS.items() if c in got}
    finally:
        for _, p in procs:
            if p.poll() is None:
                p.kill()
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        os.rmdir(d)


# ------------------------------------------------------------------------------------------------ the unit
class Floor:
    """The scratch preset, its paths, blocks and the global settings a case changes (put back at the end)."""

    def __init__(self, rig, say=print):
        self.rig, self.u, self.say, self.saved = rig, rig.u, say, {}
        self.recs, self.xruns = {}, []               # the last case's {phase: {output: samples}}; the xruns so far

    def keep(self, seconds):
        """Wait and keep the USB session alive (the stream's sleep polls, and polling sends the heartbeats)."""
        self.u.open().ed.idle(seconds)

    def setting(self, sid, value):
        import functools
        import hx_ctl
        if sid not in self.saved:
            self.saved[sid] = self.rig.setting(sid)
        packb = hx_ctl.msgpack.packb
        hx_ctl.msgpack.packb = functools.partial(packb, use_single_float=True)   # the Floor refuses float64
        try:
            self.rig.req(25, {118: sid, 119: value})
        finally:
            hx_ctl.msgpack.packb = packb
        got = self.rig.setting(sid)
        if got != value and not (isinstance(value, float) and abs(got - value) < 1e-3):
            raise RuntimeError(f"setting {sid}: wrote {value!r}, reads {got!r}")

    def put_back(self):
        for sid, v in self.saved.items():
            self.setting(sid, v)
        self.saved = {}

    def io(self, path, inp, out):
        si, so = IO_SLOTS[path]
        self.rig.req(42, {98: si, 51: INPUTS.index(inp)})
        self.rig.req(42, {98: so, 52: OUTPUTS.index(out)})

    def paths(self, p1, p2):
        self.rig.clear()                                            # every block slot of both paths empty
        self.io(1, *p1)
        self.io(2, *p2)
        time.sleep(0.3)

    def key_gate(self, path, key, open_db=-40.0):
        """Hard Gate Key in the path's first slot, Key = `key`, Open at open_db (the key tones are at -20 dBFS)."""
        import hx_ctl
        import unit_check as uc
        slot = uc.wire_slot(path - 1, 0)
        self.u.add_block(slot, HGK)
        magic, sec = hx_ctl.decode_preset(self.u.get_blob())
        body = sec[path - 1][22][uc.PATH_A[0]][20]
        p = body[11][4]
        p[0], p[KEY_PARAM] = open_db, KEYS.index(key)
        self.u.set_blob(hx_ctl.encode_preset(magic, sec, like=self.u.get_blob()))
        got = uc.path_a(self.u.get_blob(), path - 1)[0]
        if got[0] != HGK or got[2][KEY_PARAM] != KEYS.index(key):
            raise RuntimeError(f"Hard Gate Key on path {path}: reads {got}")


def run_case(fl, case, say=print, cards=None):
    """-> (PASS | FAIL, lines). With `cards`, only their sources play and only their outputs are judged. The recordings
    stay in fl.recs; xruns are added to fl.xruns."""
    fl.recs = {}
    fl.paths(case.get("path1", ("None", "None")), case.get("path2", ("None", "None")))
    for sid, v in case.get("settings", {}).items():
        fl.setting(sid, v)
    if "gate" in case:
        path, key = case["gate"]
        fl.key_gate(path, key)
    lines, bad, seen, looks = [], [], {}, []
    phases = case["phases"] if "phases" in case else [{"play": case.get("play", DEFAULT_PLAY), "expect": case["expect"]}]
    for ph in phases:
        for sid, v in ph.get("settings", {}).items():
            fl.setting(sid, v)
        play = on_cards(ph.get("play", case.get("play", DEFAULT_PLAY)), cards, SOURCES)
        rec = fl.recs[ph.get("name", "")] = play_and_record(play, fl.keep, cards, fl.xruns)
        lv = seen[ph.get("name", "")] = levels(rec)
        expect = {**reamp(play), **ph["expect"]}
        rules = [r for r in ph.get("louder", []) if r[0] in lv and r[1] in lv]
        b = judge(lv, expect, case.get("ignore", ())) + louder(lv, rules)
        name = ph.get("name", "")
        bad += [f"{name}: {x}" if name else x for x in b]
        hurt = [o for o in rec if any(x.startswith(f"{o}: ") for x in b)]
        looks += [f"    LOOK {name + ' ' if name else ''}{o}: {x}" for o in hurt for x in look(rec[o], expect.get(o, []))]
        for o, want in sorted(ph["expect"].items()):
            if o not in lv:
                continue
            lines.append(f"    {name + ' ' if name else ''}{o}: " + ", ".join(f"{s} {lv[o][s]:.1f}" for s in want))
    for pa, pb, oa, ob, src, db in case.get("compare", []):
        if oa not in seen[pa] or ob not in seen[pa]:
            continue
        d = (seen[pa][oa][src] - seen[pa][ob][src]) - (seen[pb][oa][src] - seen[pb][ob][src])
        lines.append(f"    {oa} - {ob} ({src}): {pa} {seen[pa][oa][src] - seen[pa][ob][src]:+.1f} dB, "
                     f"{pb} {seen[pb][oa][src] - seen[pb][ob][src]:+.1f} dB")
        if d < db:
            bad.append(f"{oa} - {ob} moved {d:+.1f} dB from {pb} to {pa}, expected at least {db:+.1f}")
    fl.put_back()
    return ("PASS" if not bad else "FAIL"), lines + [f"    PROBLEM {x}" for x in bad] + looks


def save_recs(recs, out, key):
    """{phase: {output: samples}} -> <out>/<key>[-phase].npz, one float32 array per output -> [paths]."""
    os.makedirs(out, exist_ok=True)
    paths = []
    for ph, rec in recs.items():
        p = os.path.join(out, f"{key}{'-' + ph if ph else ''}.npz".replace(" #", "-r").replace("/", "_").replace(" ", "_"))
        np.savez_compressed(p, **{o: np.asarray(x, np.float32) for o, x in rec.items()})
        paths.append(p)
    return paths


def lost_session(e):
    """The editor session dropped. Seen on BT1 2026-12-23: now and then, opening the HELIX card stalls the Floor's USB
    side for ~5 s (kernel: 'cannot get freq (v2/v3): err -110'), the session misses its heartbeat, and every request
    after that times out."""
    return type(e).__name__ == "ProtocolError"


def reopen(u, wait=time.sleep):
    """Close the dropped session (that may fail: it is dead), let the unit forget it (~4 s), open a new one."""
    try:
        u.close()
    except Exception:                                    # noqa: BLE001
        pass
    wait(5)
    u.open()


def run_one(fl, u, case, wait=time.sleep, cards=None):
    """One case -> (PASS | FAIL | ERROR, lines, tries). A dropped session is reopened and the case run once more."""
    for tries in (1, 2):
        try:
            r, lines = run_case(fl, case, cards=cards)
            return r, lines, tries
        except Exception as e:                           # noqa: BLE001 (one case's error is its result)
            r, lines = "ERROR", [f"    {type(e).__name__}: {e}"]
            retry = tries == 1 and lost_session(e)
            try:
                if retry:
                    reopen(u, wait)
                fl.put_back()
            except Exception as e2:                      # noqa: BLE001
                lines.append(f"    settings NOT put back: {e2}")
                retry = False
            if not retry:
                return r, lines, tries
    return r, lines, tries


KERNEL_ERR = ("cannot get freq", "cannot set freq", "usb_set_interface failed", "reset high-speed USB device")


def kernel_since(t0, run=subprocess.run):
    """Kernel log lines since `t0` (epoch seconds) that name a USB audio fault -> [lines]; None when the log can't be
    read. journalctl, then sudo journalctl (the Pi's user may not read the kernel log)."""
    for cmd in (["journalctl", "-k", "-q", "--no-pager", "-o", "short-iso", f"--since=@{t0:.0f}"],
                ["sudo", "-n", "journalctl", "-k", "-q", "--no-pager", "-o", "short-iso", f"--since=@{t0:.0f}"]):
        try:
            p = run(cmd, capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if p.returncode == 0:
            return [x for x in p.stdout.splitlines() if any(k in x for k in KERNEL_ERR)]
    return None


def reamp(play):
    """The Floor's USB 7/8 always carry the dry Guitar and Mic (Re-amp Src 160 / 161 at their defaults)."""
    return {o: [s] for o, s in (("USB out 7", "Guitar"), ("USB out 8", "Mic")) if s in play}


def select(cases, names):
    if "all" in names:
        return cases
    out = [c for c in cases if c["name"] in names or set(c.get("groups", [])) & set(names)]
    unknown = set(names) - {c["name"] for c in cases} - {g for c in cases for g in c.get("groups", [])}
    if unknown:
        raise SystemExit(f"unknown case or group: {', '.join(sorted(unknown))} (audio_check.py list)")
    return out


def main(argv=None):
    import audio_cases
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list", "run", "probe"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--only", choices=tuple(CARDS), help="open this sound card only")
    ap.add_argument("--repeat", type=int, default=1, help="run the selection this many times")
    ap.add_argument("--out", help="folder for the recordings of failed cases")
    a = ap.parse_args(argv)
    out = a.out or time.strftime("checks/audio-%Y%m%d-%H%M%S")
    cards = (a.only,) if a.only else None
    cases = audio_cases.CASES
    if a.cmd == "list":
        for c in cases:
            print(f"{c['name']:28s} {' '.join(c.get('groups', []))}")
        return 0
    if a.cmd == "probe":
        lv = levels(play_and_record(on_cards(DEFAULT_PLAY, cards, SOURCES), cards=cards))
        for o, row in lv.items():
            there = {s: round(v, 1) for s, v in row.items() if not s.endswith(" floor") and
                     (v > AUX_ABSENT if s == AUX else v > ABSENT and v - row[s + " floor"] > BURIED)}
            print(f"{o:11s} {there}")
        return 0
    todo = select(cases, a.names or ["all"])
    import control_check as cc
    import unit_check as uc
    results, kernel, retried = {}, [], 0
    print(f"cards: {' + '.join(cards or CARDS)}; {len(todo)} cases x {a.repeat}", flush=True)
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = Floor(rig)
        try:
            rig.start()
            for rnd in range(1, a.repeat + 1):
                for c in todo:
                    t0, x0 = time.time(), len(fl.xruns)
                    r, lines, tries = run_one(fl, u, c, cards=cards)
                    key = c["name"] if a.repeat == 1 else f"{c['name']} #{rnd}"
                    results[key] = r
                    retried += tries > 1
                    again = ", second try: the USB session dropped" if tries > 1 else ""
                    k = kernel_since(t0 - 1)
                    kern = "" if not k else f", kernel: {len(k)} USB audio error(s)"
                    print(f"{r:5s} {key} ({time.strftime('%H:%M:%S', time.localtime(t0))}, "
                          f"{time.time() - t0:.0f} s{again}{kern})", flush=True)
                    lines = lines + [f"    XRUN {x}" for x in fl.xruns[x0:]] + [f"    KERNEL {x}" for x in k or []]
                    if r == "FAIL":
                        lines += [f"    SAVED {p}" for p in save_recs(fl.recs, out, key)]
                    print("\n".join(lines), flush=True)
                    kernel += k or []
        except uc.Fail as e:
            print("STOPPED:", e)
            return 2
        finally:
            try:
                fl.put_back()
            finally:
                try:
                    if rig.origin is not None:
                        print("back on the preset from before" if rig.back() else "NOT back on the preset: check")
                finally:
                    u.close()
    n = sum(r == "PASS" for r in results.values())
    print(f"audio: {n}/{len(results)} PASS; sessions dropped {retried}; kernel USB audio errors {len(set(kernel))}; "
          f"xruns {len(fl.xruns)}")
    return 0 if n == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
