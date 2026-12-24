"""Which conditions make the Floor's USB stall, or its playback slip by a channel? Runs only that, many times a minute.
On the Pi, best under watched.sh (records the USB traffic round every find).

  usb_hunt.py stall [--modes loop,both,helix-first,wing-running,helix] [--opens 300] [--block 10] [--no-session]
      Opens the Floor's playback again and again, 1 s each, and times how long it takes until it runs (normally some
      10 ms; a stall takes 5 s). The modes take turns in blocks, so all see the same hour:
        loop          as audio_check.py: the paths are set first, then the WING's playback, the Floor's 20 ms later
        both          the same without setting the paths
        helix-first   the Floor's playback first, the WING's 0.5 s later
        wing-running  the WING plays all the time, only the Floor's playback opens and closes
        helix         the Floor alone, the WING's audio stays closed
      --no-session: without the editor session (no control traffic to the Floor at all); "loop" is not possible then.

  usb_hunt.py slip [--minutes 10] [--with-wing] [--busy | --every MS | --closed]
      Plays steady tones into USB 3..8 without a break and checks every sample that comes back: path 1 USB 3/4 -> USB
      1/2, path 2 USB 5/6 -> USB 3/4. A wrong sample is printed with the USB input it belongs to. --with-wing: the
      WING plays and records too. --busy: the editor session asks for the current preset's name all the time (more USB
      work for the Floor's audio core). --every MS: it asks, then stays silent for MS milliseconds. --closed: the
      editor session is closed once the paths are set (it sends nothing at all) and opened again at the end.
      After a slip some inputs can stay a frame late for good; that is printed too.

  usb_hunt.py control [--requests 3000]
      The stall without any audio: reads the Floor's device descriptor (what every computer does when it is plugged in;
      changes nothing) again and again, in turns with the editor session closed, open but idle, and busy (asking for the
      current preset's name all the time). An unanswered request counts as a stall; it is given up after 0.3 s, and a
      request without data frees the Floor (another read sticks too: first run, 2026-12-24; opening the Floor's audio
      frees it as well). Stops if that fails. No sound card is opened.

  usb_hunt.py clock
      Whose clock does the digital I/O run on? With the rig's cable from S/PDIF out to S/PDIF in: USB 3/4 -> Digital,
      S/PDIF -> USB 5/6, for each Sample Rate (setting 7: 44.1, 48, 88.2, 96 kHz) and once with S/PDIF off (AES). Prints
      the tones' level and pitch after the round trip, what is left when they are taken out (a converter's trace, or
      drop-outs), and the rate of the Floor's own audio clock against the Pi's. A clean tone at 44.1 kHz while the Floor
      stays at 48 kHz means: the input has a sample rate converter and doesn't pull the Floor's clock.

  usb_hunt.py digital [--minutes 10] [--rate 1]
      Clicks on the digital way: USB 3/4 -> Digital, round the rig's cable, S/PDIF -> USB 5/6. Every sample that comes
      back is checked; a click is printed and its second saved. --rate: the digital output's sample rate (setting 7:
      0 = 44.1, 1 = 48, 2 = 88.2, 3 = 96 kHz).

  --tonepush watch|busy   (slip, control) TonePush's command line is the editor instead of our session, which closes once
      the paths are set: does another program's editor session do the same? watch: connected, a keep-alive every 0.7 s;
      busy: it reads all preset names over and over. Neither writes anything. control then takes turns between closed,
      watch and busy. TonePush's messages go to tonepush.txt.

  --digital-out spdif|aes   either hunt with the Floor's Digital Output (setting 6) on S/PDIF (stock; the rig's cable loops
      it back into S/PDIF in) or on AES/EBU, which should leave S/PDIF in without a signal. The level that comes round
      the loop is printed first, so it is seen, not assumed. The setting is put back at the end.

Set-up and put-back as audio_check.py (the empty scratch preset's edit buffer, never saved). SLIP and STALL lines are
what watched.sh waits for.
"""
import argparse
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]

import audio_check as ac                                  # noqa: E402

RATE = ac.RATE
MODES = ("loop", "both", "helix-first", "wing-running", "helix")
USB = {s: v for s, v in ac.SOURCES.items() if v[0] == "HELIX" and s in ac.DEFAULT_PLAY}      # USB 3..8


def say(*x):
    print(time.strftime("%H:%M:%S"), *x, flush=True)


def aplay(card, src):
    ch, fmt, _ = ac.CARDS[card]
    return subprocess.Popen(["aplay", "-q", "-D", ac.card_dev(card), "-c", str(ch), "-f", fmt, "-r", str(RATE), "-t", "raw"]
                            + ([src] if isinstance(src, str) else []), stderr=subprocess.PIPE,
                            stdin=None if isinstance(src, str) else src)


def running(card):
    return "RUNNING" in ac.read_text(f"/proc/asound/{card}/pcm0p/sub0/status")


def until_running(card, p, limit=12.0):
    """Seconds until the card's playback runs (polled every 2 ms; the Floor's session waits meanwhile)."""
    t0 = time.monotonic()
    while time.monotonic() - t0 < limit:
        if running(card):
            return time.monotonic() - t0
        if p.poll() is not None:
            return None
        time.sleep(.002)
    return limit


def stop(*procs):
    for p in procs:
        if p and p.poll() is None:
            p.terminate()                                 # (SIGTERM: aplay closes the card itself)
    for p in procs:
        if p:
            p.wait(10)


def one_open(mode, files, keep, wing_on):
    """One open and close of the Floor's playback -> seconds until it ran (None: aplay failed)."""
    wing = None
    if mode in ("loop", "both"):
        wing = aplay("WING", files["WING"])
        time.sleep(.02)
    p = aplay("HELIX", files["HELIX"])
    took = until_running("HELIX", p)
    if mode == "helix-first":
        keep(.5)
        wing = aplay("WING", files["WING"])
    try:
        ac.finish(p, keep)
        if wing:
            ac.finish(wing, keep)
    finally:
        stop(p, wing)
    return took if p.returncode == 0 else None


def hunt_stall(a, fl, u):
    modes = [m for m in a.modes.split(",") if not (a.no_session and m == "loop")]
    assert set(modes) <= set(MODES), f"modes: {', '.join(MODES)}"
    d = tempfile.mkdtemp(dir="/dev/shm")
    files, n, stalls, times = {}, dict.fromkeys(modes, 0), dict.fromkeys(modes, 0), {m: [] for m in modes}
    for card, x in ac.tones(ac.DEFAULT_PLAY, seconds=1.0).items():
        files[card] = os.path.join(d, card)
        open(files[card], "wb").write(ac.to_bytes(x, ac.CARDS[card][2]))
    keep = fl.keep if fl else time.sleep
    if fl:
        fl.paths(("USB 3/4", "USB 1/2"), ("USB 5/6", "USB 3/4"))
    try:
        while min(n.values()) < a.opens:
            for m in modes:
                bg = None
                if m == "wing-running":
                    bg = aplay("WING", "/dev/zero")
                    keep(1.0)
                for _ in range(a.block):
                    t0 = time.time()
                    try:
                        if m == "loop":
                            fl.paths(("USB 3/4", "USB 1/2"), ("USB 5/6", "USB 3/4"))
                        took = one_open(m, files, keep, bg)
                    except Exception as e:                # noqa: BLE001 (a stall drops the editor session)
                        if not ac.lost_session(e):
                            raise
                        took = None
                    n[m] += 1
                    k = ac.kernel_since(t0 - 1) if took is None or took > 1 else []
                    if took is None or took > 1:
                        stalls[m] += 1
                        say(f"STALL {m}, open {n[m]}: " + (f"playback ran after {took:.2f} s" if took else
                            "the editor session dropped or aplay failed") + "".join(f"\n    KERNEL {x}" for x in k or []))
                        if u:
                            ac.reopen(u)
                    else:
                        times[m].append(took)
                    keep(.3)
                stop(bg)
                keep(.5)
            say("so far: " + "; ".join(f"{m} {stalls[m]}/{n[m]}" for m in modes))
    finally:
        for f in files.values():
            os.remove(f)
        os.rmdir(d)
    print("| Mode | Opens | Stalls | Usual time to run (ms, median / longest) |\n|---|---|---|---|")
    for m in modes:
        t = np.array(times[m] or [np.nan]) * 1000
        print(f"| {m} | {n[m]} | {stalls[m]} | {np.median(t):.0f} / {t.max():.0f} |")
    return sum(stalls.values())


def steady():
    """One second of the steady tones (whole cycles in it, so it repeats without a seam)."""
    x = np.zeros((RATE, 8))
    for _, i, hz in USB.values():
        x[:, i] = ac.LEVEL * np.sin(2 * np.pi * hz * np.arange(RATE) / RATE)
    return x


def whose(ref, pos, value):
    """The USB inputs that have `value` within 8 frames of the place `pos` in the steady second."""
    return [f"USB {i + 1}{f' frame {d:+d}' if d else ''}" for d in range(-8, 9) for i in range(8)
            if i > 1 and abs(ref[(pos + d) % RATE, i] - value) < 1e-5]


def free(dev, good):
    """After a stall: "remote wake-up off" (a standard request without data; it is off anyway), then a read -> freed?"""
    import usb.core
    for _ in range(3):
        try:
            dev.ctrl_transfer(0x00, 1, 1, 0, None, 1000)
        except usb.core.USBError:                         # (refused is an answer too)
            pass
        try:
            if bytes(dev.ctrl_transfer(0x80, 6, 0x0100, 0, 18, 300)) == good:
                return True
        except usb.core.USBError:
            pass
    return False


TONEPUSH = os.path.expanduser("~/.local/bin/tonepush")


class TonePush:
    """TonePush (github.com/crmne/tonepush, its command line) as the editor in place of our session, which must be closed.
    Reads only: "watch" stays connected and sends a keep-alive every 0.7 s, "busy" reads all preset names over and over."""

    def __init__(self, how, out):
        self.how, self.out = how, open(out, "a")
        self.end, self.runs, self.failed, self.p = threading.Event(), 0, 0, None
        self.th = threading.Thread(target=self.loop, daemon=True)
        self.th.start()

    def loop(self):
        while not self.end.is_set():
            self.p = subprocess.Popen([TONEPUSH, "watch" if self.how == "watch" else "presets"],
                                      stdout=self.out if self.how == "watch" else subprocess.DEVNULL, stderr=self.out)
            rc = self.p.wait()
            if not self.end.is_set():
                self.runs += rc == 0
                self.failed += rc != 0
                if rc:                                    # (the Floor forgets a dropped session after ~4 s)
                    self.end.wait(5)

    def stop(self):
        """-> what it did, for the log."""
        up = self.p is not None and self.p.poll() is None
        self.end.set()
        if up:
            self.p.terminate()
        self.th.join(10)
        self.out.close()
        return (f"TonePush {self.how}: " + (f"{self.runs} reads of all names, " if self.how == "busy" else "") +
                f"{self.failed} failed" + ("" if up or self.how == "busy" else ", NOT running at the end"))


def hunt_control(a, uc):
    import usb.core
    dev = usb.core.find(idVendor=0x0E41, idProduct=0x4248)
    good = bytes(dev.ctrl_transfer(0x80, 6, 0x0100, 0, 18, 1000))
    say(f"device descriptor: {good.hex()}")
    left = dict.fromkeys(("closed", "TonePush watch", "TonePush busy") if a.tonepush else ("closed", "idle", "busy"),
                         a.requests)
    tally = {m: [0, 0, 0, []] for m in left}              # requests, stalls, wrong answers, times
    part = max(100, a.requests // 5)
    while any(left.values()):
        for mode in left:
            if not left[mode]:
                continue
            u, tp, end, errors, asked = None, None, threading.Event(), [], [0]
            if mode.startswith("TonePush"):
                tp = TonePush(mode.split()[1], os.path.join(a.out, "tonepush.txt"))
                time.sleep(2)                             # (its start-up isn't what is tested)
            elif mode != "closed":
                u = uc.Unit()
                u.open()

            def talk(u=u, end=end, errors=errors, asked=asked, mode=mode):
                try:
                    while not end.is_set():
                        if mode == "busy":
                            u.current()
                            asked[0] += 1
                        else:
                            u.open().ed.idle(.05)
                except Exception as e:                    # noqa: BLE001
                    errors.append(f"{type(e).__name__}: {e}")
            th = threading.Thread(target=talk, daemon=True)
            if u:
                th.start()
            t = tally[mode]
            for _ in range(min(part, left[mode])):
                t0 = time.perf_counter()
                try:
                    if bytes(dev.ctrl_transfer(0x80, 6, 0x0100, 0, 18, 300)) != good:
                        t[2] += 1
                    t[3].append(time.perf_counter() - t0)
                except usb.core.USBError as e:
                    t[1] += 1
                    if t[1] <= 3:
                        say(f"STALL {mode}, request {t[0] + 1}: {e}")
                    if not free(dev, good):
                        say("the Floor didn't come free: stopped. Open its audio once (aplay, 1 s of silence).")
                        end.set()
                        if tp:
                            say(tp.stop())
                        return
                t[0] += 1
                left[mode] -= 1
                if t[1] >= 100:
                    left[mode] = 0
                    break
            end.set()
            if tp:
                errors.append(tp.stop())
            if u:
                th.join(15)
                try:
                    u.close()
                except Exception as e:                    # noqa: BLE001
                    errors.append(f"close: {type(e).__name__}: {e}")
            say(f"{mode}: {t[1]} stalls in {t[0]}" + (f"; editor asked {asked[0]} times" if mode == "busy" else "")
                + (f"; {errors[0]}" if errors else ""))
            time.sleep(1 if mode == "closed" else 5)      # (the Floor forgets a session after ~4 s)
    print("| Editor session | Requests | Stalls | Wrong answers | Usual time (ms, median / longest) |\n|---|---|---|---|---|")
    for m, (n, st, bad, ts) in tally.items():
        x = np.array(ts or [np.nan]) * 1000
        print(f"| {m} | {n} | {st} | {bad} | {np.median(x):.2f} / {x.max():.2f} |")


def sine_out(x, hz):
    """Take a sine near `hz` out of x -> (its frequency, level dBFS, the rest: RMS dBFS and peak dBFS)."""
    n = np.arange(len(x))
    f = hz
    for _ in range(4):                                    # (the phase's slope between the halves corrects the frequency)
        h = len(x) // 2
        w = np.exp(-2j * np.pi * f * n / RATE)
        a, b = np.sum(x[:h] * w[:h]), np.sum(x[h:2 * h] * w[h:2 * h])
        f += float(np.angle(b * np.conj(a))) / (2 * np.pi * h / RATE)
    m = np.c_[np.sin(2 * np.pi * f * n / RATE), np.cos(2 * np.pi * f * n / RATE), np.ones(len(x))]
    q = np.linalg.lstsq(m, x, rcond=None)[0]
    rest = x - m @ q

    def db(v):
        return 20 * float(np.log10(max(v, 1e-12)))
    return f, db(np.hypot(q[0], q[1])), db(np.sqrt(np.mean(rest ** 2))), db(np.abs(rest).max())


def hw_rate(keep, seconds):
    """The Floor's capture rate by the Pi's clock, from the sound driver's frame counter -> frames a second."""
    t, n, end = [], [], time.monotonic() + seconds
    while time.monotonic() < end:
        a = time.monotonic()
        st = ac.read_text("/proc/asound/HELIX/pcm0c/sub0/status")
        b = time.monotonic()
        p = [x.split(":")[1] for x in st.splitlines() if x.startswith("hw_ptr")]
        if p:
            t.append((a + b) / 2)
            n.append(int(p[0]))
        keep(.05)
    return float(np.polyfit(np.array(t) - t[0], np.array(n) - n[0], 1)[0]) if len(t) > 10 else float("nan")


def check_clock(a, fl):
    rows = []
    for out, rate, name in ((0, 1, "S/PDIF 48 kHz"), (0, 0, "S/PDIF 44.1 kHz"), (0, 2, "S/PDIF 88.2 kHz"),
                            (0, 3, "S/PDIF 96 kHz"), (1, 1, "AES 48 kHz (S/PDIF off)"), (0, 1, "S/PDIF 48 kHz again")):
        fl.setting(6, out)
        fl.setting(7, rate)
        fl.paths(("USB 3/4", "Digital"), ("S/PDIF", "USB 5/6"))
        fl.keep(1.5)
        play = aplay("HELIX", subprocess.PIPE)
        block, end = ac.to_bytes(steady(), 4), threading.Event()

        def feed(play=play, end=end):
            try:
                while not end.is_set():
                    play.stdin.write(block)
            except (BrokenPipeError, ValueError):
                pass
        threading.Thread(target=feed, daemon=True).start()
        fl.keep(2)
        path = f"/dev/shm/clock-{os.getpid()}.raw"
        rec = subprocess.Popen(["arecord", "-q", "-D", ac.card_dev("HELIX"), "-c", "8", "-f", "S32_LE", "-r", str(RATE), "-t",
                                "raw", "-s", str(RATE * 22), path], stderr=subprocess.PIPE)
        fl.keep(1)
        hz = hw_rate(fl.keep, 18)
        ac.finish(rec, fl.keep)
        end.set()
        stop(play)
        x = ac.from_bytes(open(path, "rb").read(), 8, 4)[RATE * 2:]
        os.remove(path)
        res = [sine_out(x[:, o], ac.SOURCES[s][2]) for o, s in ((4, "USB 3"), (5, "USB 4"))]
        say(f"{name}: " + "; ".join(f"USB out {5 + i}: {f:.4f} Hz at {lv:.2f} dBFS, rest {rms:.1f} RMS / {pk:.1f} peak"
                                    for i, (f, lv, rms, pk) in enumerate(res)) + f"; the Floor's clock {hz:.2f} Hz")
        rows.append((name, res, hz))
        np.savez_compressed(os.path.join(a.out, f"clock-{len(rows)}.npz"), rec=x[:RATE * 4, 4:6].astype(np.float32))
    print("| Digital output | Tone 1 back (sent 2083 Hz, -20 dBFS) | Rest without it (RMS / peak, dBFS) | The Floor's clock (by the "
          "Pi's) |\n|---|---|---|---|")
    for name, res, hz in rows:
        f, lv, rms, pk = res[0]
        print(f"| {name} | {f:.4f} Hz, {lv:.2f} dBFS | {rms:.1f} / {pk:.1f} | {hz:.2f} Hz |")


def hunt_digital(a, fl):
    """Every sample that comes back round the S/PDIF cable, for minutes."""
    fl.setting(6, 0)
    fl.setting(7, a.rate)
    fl.paths(("USB 3/4", "Digital"), ("S/PDIF", "USB 5/6"))
    fl.keep(2)
    play = aplay("HELIX", subprocess.PIPE)
    block, end = ac.to_bytes(steady(), 4), threading.Event()

    def feed():
        try:
            while not end.is_set():
                play.stdin.write(block)
        except (BrokenPipeError, ValueError):
            pass
    threading.Thread(target=feed, daemon=True).start()
    fl.keep(2)
    rec = subprocess.Popen(["arecord", "-q", "-D", ac.card_dev("HELIX"), "-c", "8", "-f", "S32_LE", "-r", str(RATE), "-t",
                            "raw"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    q = queue.Queue()

    def read():
        while True:
            b = rec.stdout.read(RATE * 32)
            q.put(b)
            if len(b) < RATE * 32:
                return
    threading.Thread(target=read, daemon=True).start()
    clicks, seconds, prev, t0 = 0, 0, None, time.monotonic()
    try:
        while time.monotonic() - t0 < a.minutes * 60:
            fl.keep(.05)
            try:
                b = q.get_nowait()
            except queue.Empty:
                continue
            if len(b) < RATE * 32:
                raise RuntimeError(f"arecord ended: {rec.stderr.read().decode(errors='replace')[:200]}")
            x = ac.from_bytes(b, 8, 4)
            seconds += 1
            if seconds > 2:
                y = np.concatenate([prev, x])
                e = [np.abs(y[2:, o] - 2 * np.cos(2 * np.pi * hz / RATE) * y[1:-1, o] + y[:-2, o])
                     for o, hz in ((4, 2083), (5, 2357))]
                bad = np.where(np.maximum(*e) > 1e-4)[0]
                if len(bad):
                    clicks += 1
                    say(f"SLIP {clicks} (digital way) in second {seconds}: samples {bad[0]}..{bad[-1]}, {len(bad)} wrong; USB "
                        f"out 5 off by up to {e[0].max():.5f}, USB out 6 by {e[1].max():.5f}")
                    np.savez_compressed(os.path.join(a.out, f"digital-{clicks}.npz"), rec=y.astype(np.float32))
            prev = x[-2:]
            if seconds % 60 == 0:
                say(f"{seconds // 60} min: {clicks} clicks; late by {q.qsize()} s")
    finally:
        end.set()
        stop(rec, play)
    print(f"digital: {clicks} clicks in {seconds - 2} s checked, digital output at "
          f"{('44.1', '48', '88.2', '96')[a.rate]} kHz")


def digital(a, fl):
    """Set the Digital Output as asked and print what comes round the S/PDIF cable (USB 3/4 -> Digital, S/PDIF -> USB 5/6)."""
    if not a.digital_out:
        return
    fl.setting(6, ("spdif", "aes").index(a.digital_out))
    fl.paths(("USB 3/4", "Digital"), ("S/PDIF", "USB 5/6"))
    lv = ac.levels(ac.play_and_record(["USB 3", "USB 4"], fl.keep, ("HELIX",)))
    got = [round(float(lv[f"USB out {o}"][s]), 1) for o, s in ((5, "USB 3"), (6, "USB 4"))]
    say(f"Digital Output {a.digital_out}: round the S/PDIF cable come {got} dBFS "
        f"({'the loop is closed' if min(got) > -60 else 'nothing comes round'})")


ROUTES = {0: 2, 1: 3, 2: 4, 3: 5}                         # slip: USB out (0-based) <- USB in


def wrong(prev, x):
    """The samples of this second that don't continue the tones -> indexes into x (a steady sine is known from its last
    two samples, whatever its phase). prev: the last two samples of the second before, or None."""
    y = x if prev is None else np.concatenate([prev, x])
    bad = np.zeros(len(y), bool)
    for o, i in ROUTES.items():
        w = 2 * np.cos(2 * np.pi * ac.SOURCES[f"USB {i + 1}"][2] / RATE)
        bad[2:] |= np.abs(y[2:, o] - w * y[1:-1, o] + y[:-2, o]) > 1e-4
    return np.where(bad)[0] - (len(y) - len(x))


def place(x, outs=(0, 1)):
    """Where in the steady second x begins, by the first two outputs (a slip makes the last inputs late, these seldom)
    -> (sample, phase error in radians)."""
    k, err = np.arange(RATE), 0
    for o in outs:
        i = ROUTES[o]
        hz = ac.SOURCES[f"USB {i + 1}"][2]
        p = np.angle(np.sum(x[:, o] * np.exp(-2j * np.pi * hz * k / RATE))) + np.pi / 2
        err = err + np.abs(np.angle(np.exp(1j * (2 * np.pi * hz * k / RATE - p))))
    at = int(np.argmin(err))
    return at, float(err[at])


def late(x, pos0):
    """How many frames each of the four outputs is behind the place pos0 (after a slip some stay a frame late)."""
    out = []
    k = np.arange(RATE)
    for o, i in ROUTES.items():
        hz = ac.SOURCES[f"USB {i + 1}"][2]
        p = np.angle(np.sum(x[:, o] * np.exp(-2j * np.pi * hz * k / RATE))) + np.pi / 2
        d = np.angle(np.exp(1j * (2 * np.pi * hz * pos0 / RATE - p))) / (2 * np.pi * hz / RATE)
        out.append(int(round(d)))
    return out


def explain(ref, pos0, x, at):
    """The wrong samples from index `at` on, each with the USB input it belongs to -> [text]."""
    out = []
    for j in range(max(0, at), min(RATE, at + 12)):
        want = {o: ref[(pos0 + j) % RATE, i] for o, i in ROUTES.items()}
        if any(abs(x[j, o] - v) > 1e-5 for o, v in want.items()):
            out.append(f"    sample {j}: " + "; ".join(
                f"out {o + 1} {x[j, o]:+.5f} (USB {ROUTES[o] + 1} is {v:+.5f}) = "
                f"{', '.join(whose(ref, pos0 + j, x[j, o])) or '?'}" for o, v in want.items()))
    return out


def hunt_slip(a, fl):
    fl.paths(("USB 3/4", "USB 1/2"), ("USB 5/6", "USB 3/4"))
    ref = steady()
    block = ac.to_bytes(ref, 4)
    end, wing = threading.Event(), []
    if a.with_wing:
        wing = [aplay("WING", "/dev/zero"),
                subprocess.Popen(["arecord", "-q", "-D", ac.card_dev("WING"), "-c", "48", "-f", "S24_3LE", "-r", str(RATE),
                                  "-t", "raw", "/dev/null"], stderr=subprocess.PIPE)]
        fl.keep(1)
    play = aplay("HELIX", subprocess.PIPE)

    def feed():
        try:
            while not end.is_set():
                play.stdin.write(block)
        except (BrokenPipeError, ValueError):
            pass
    threading.Thread(target=feed, daemon=True).start()
    fl.keep(1.5)
    rec = subprocess.Popen(["arecord", "-q", "-D", ac.card_dev("HELIX"), "-c", "8", "-f", "S32_LE", "-r", str(RATE), "-t",
                            "raw"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    q = queue.Queue()

    def read():
        while True:
            b = rec.stdout.read(RATE * 32)
            q.put(b)
            if len(b) < RATE * 32:
                return
    threading.Thread(target=read, daemon=True).start()
    slips, seconds, start, prev, pos0, behind = 0, 0, 2, None, None, [0, 0, 0, 0]
    keep = fl.keep
    tp = None
    if a.closed or a.tonepush:
        fl.u.close()
        keep = time.sleep
    if a.tonepush:
        tp = TonePush(a.tonepush, os.path.join(a.out, "tonepush.txt"))
        say(f"our editor session closed, TonePush {a.tonepush} started")
    t0 = time.monotonic()
    try:
        while time.monotonic() - t0 < a.minutes * 60:
            if a.busy:
                for _ in range(10):
                    fl.u.current()
            elif a.every:
                for _ in range(10):
                    fl.u.current()
                    time.sleep(a.every / 1000)
            else:
                keep(.05)
            try:
                b = q.get_nowait()
            except queue.Empty:
                continue
            if len(b) < RATE * 32:
                raise RuntimeError(f"arecord ended: {rec.stderr.read().decode(errors='replace')[:200]}")
            x = ac.from_bytes(b, 8, 4)
            seconds += 1
            bad = wrong(prev, x)
            prev = x[-2:]
            if seconds <= start:                              # (the paths settle; the place in the second is found)
                pos0, err = place(x)
                if seconds == start:
                    say(f"levels {[round(20 * float(np.log10(np.abs(x[:, o]).max() + 1e-12)), 2) for o in range(8)]} dBFS; "
                        f"place {pos0}, phase error {err:.1e}")
                    if err > .01 and start < 6:            # (a slip inside this very second blurs the place)
                        say("the place isn't clear (a slip in this second? not counted): once more with the next one")
                        start += 1
                        continue
                    if err > .01:
                        np.savez_compressed(os.path.join(a.out, "start.npz"), rec=x.astype(np.float32))
                        raise RuntimeError("the tones don't come back as sent: check the routing")
                    behind = late(x, pos0)
                    if any(behind):
                        say(f"a slip during the start (not counted): USB 3..6 are behind by {behind} frames")
                continue
            if len(bad):
                slips += 1
                say(f"SLIP {slips} in second {seconds}: samples {bad[0]}..{bad[-1]}")
                print("\n".join(explain(ref, pos0, x, int(bad[0]))), flush=True)
                np.savez_compressed(os.path.join(a.out, f"slip-{slips}.npz"), rec=x.astype(np.float32), pos0=pos0)
            else:
                now = late(x, pos0)
                if now != behind:
                    say("from now on behind by (frames): " + ", ".join(f"USB {i + 1} {n}" for i, n in zip(ROUTES.values(), now)))
                    behind = now
            if seconds % 60 == 0:
                say(f"{seconds // 60} min: {slips} slips; late by {q.qsize()} s")
    finally:
        end.set()
        if tp:
            say(tp.stop())
        stop(rec, play, *wing)
        if a.closed or tp:
            ac.reopen(fl.u)
    print(f"slip: {slips} in {seconds - start} s checked{' with the WING streaming' if a.with_wing else ', the WING closed'}"
          + (", the editor session busy" if a.busy else f", the editor asking every {a.every:g} ms" if a.every else
             f", TonePush {a.tonepush} the only editor" if tp else ", the editor session closed" if a.closed else ""))
    return slips


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("stall", "slip", "control", "clock", "digital"))
    ap.add_argument("--modes", default=",".join(MODES))
    ap.add_argument("--opens", type=int, default=300, help="per mode")
    ap.add_argument("--block", type=int, default=10)
    ap.add_argument("--no-session", action="store_true")
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--with-wing", action="store_true")
    ap.add_argument("--busy", action="store_true")
    ap.add_argument("--every", type=float, default=0, metavar="MS")
    ap.add_argument("--closed", action="store_true")
    ap.add_argument("--tonepush", choices=("watch", "busy"), help="slip, control: TonePush as the editor, not ours")
    ap.add_argument("--requests", type=int, default=3000, help="control: per mode")
    ap.add_argument("--rate", type=int, choices=(0, 1, 2, 3), default=1, help="digital: setting 7")
    ap.add_argument("--digital-out", choices=("spdif", "aes"))
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import control_check as cc
    import unit_check as uc
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        if a.what == "control":
            hunt_control(a, uc)
            return 0
        if a.no_session:
            if a.digital_out:
                sys.exit("--digital-out needs the session")
            if a.what == "slip":
                sys.exit("slip needs the session (it sets the paths)")
            hunt_stall(a, None, None)
            return 0
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)
        try:
            rig.start()
            digital(a, fl)
            if a.what == "stall":
                hunt_stall(a, fl, u)
            elif a.what == "slip":
                hunt_slip(a, fl)
            elif a.what == "digital":
                hunt_digital(a, fl)
            else:
                check_clock(a, fl)
        finally:
            try:
                fl.put_back()
                if rig.origin is not None:
                    print("back on the preset from before" if rig.back() else "NOT back on the preset: check", flush=True)
            finally:
                u.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
