"""The later key blocks by sound (audio_check.py's rig): does the block answer its key, only its key, and is it the stock block
otherwise?

  HX_KEYS=pairs key_block_check.py swl|hzn|mut|mys|aft ... [--sides]

--sides: only this: one side of USB 3-4 alone on the mono block against the stereo one, at the tones' usual level and 6 dB up
(mono) or down (stereo). The mono block hears the mean of the two sides, so one side alone counts 6 dB less.

Path 1: Aux (pink noise) -> the block -> XLR. For the mono and the stereo model:
  key      Key = Guitar, then USB 3-4 one side at a time, against "no key" (every other source plays).
           Gates (Autoswell, Horizon Gate): the noise comes through with the key, 15 dB down without. Horizon Gate stereo has
           a detector per side: USB 3 opens the left, USB 4 the right only; the mono one hears their mean and opens gradually, so
           one side alone opens it part of the way (6 dB asked; --sides shows why, HZK2 2026-12-25).
           Compressors: the noise goes down by 2 dB or more with the key, not (1 dB) with the other sources.
           Filters: a band moves by 3 dB or more with the key; the other sources move nothing (1.5 dB) against silence.
  twin     Key = Self against the stock block at the same knobs: each band within 2 dB.
--twins: only the filters' comparisons that one second of noise is too short for (noise moves an envelope filter about): Key Self
against stock, and the other sources against silence, five takes of 3 s each, in turn. A band fails if the means differ by more
than 1 dB and by more than 3 standard errors.
--noise found why Mutant and Autofilter Key open less than stock on Aux's noise (EFK2, 2026-12-25): the key's Low Cut runs at
19.9 Hz when it is Off, stock's cut block switches its filters out there. Without the lows ours is stock to 0.1 dB.
--split: tbc only: each band of the key works only that band of the sound, one side only its own with Detector at 0, and the
stock stereo block's left and right have the same low band (Line 6's fault, NAM_3BAND_FIX).
--shaper: tsh only: hits (4 a second) on the sound itself with Key Self, Attack and Sustain at both ends; then hits on the key
against Aux's steady noise: the noise must move with the key's hits, each side by itself in stereo, and not with other sources.
ODT1's stereo block (587) failed on the right: in Line 6's hidden block Attack and Sustain are linked to the left side's gains only.
DFK2 links the right's too, and both sides pass (2026-12-25). Attack -30 takes little off such short hits, mono and stereo alike.
--tempo: ddl, adr, vin, ours and stock's: a press on knob 1 gives Time a note value, and the echo follows the tempo, set and tapped.
--swell: adr and vin only: noise bursts as the sound, Key Self against stock: the same swell (time from 10 to 90 %) at Attack 0.5 and 2 s;
then bursts on USB 3 alone as the key, Aux's steady noise as the sound: nothing comes through without a key, both sides swell up with
each burst, and with Mix at 100 % the repeats go on after it has stopped.
--onset: adr, vin (and swl, for comparison): a steady tone that starts with the USB stream or a second after it, as the key and, with
the path's input on USB 3/4, as the sound itself, ours and stock's. SDK1's delays stayed silent on the first (2026-12-26). So do stock's:
one USB side at -20 dBFS doesn't open them, whenever it starts, at -10 dBFS it does. So adr and vin are checked with tones at -10.
--opens N: adr, vin: how many of N tones at -10 dBFS on one USB side open the swell, as the key, as the sound (Key Self) and stock's.
On ALL5 (2026-12-26) one take in twelve or so stayed silent. Fails if ours stays shut more often than stock's by more than chance.
--moves: the block added, bypassed twice, removed and added again while a steady tone (Guitar) or nothing plays: the loudest
millisecond above 4 kHz, ours and stock's. A click ours makes and stock doesn't (6 dB over it, above -70 dBFS) fails.
The scratch preset's edit buffer only; nothing is saved. Exit: 0 all pass, 1 not, 2 stopped."""
import argparse
import os
import signal
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import audio_check as ac  # noqa: E402
import block_sound_check as bs  # noqa: E402
import unit_check as uc  # noqa: E402
from unit_check import no  # noqa: E402

BLOCKS = {   # name: (kind, Key's index, ((preset id, stock twin's id, stereo), ...)); the twins: stage_sidechain's src_pid
    "hgk": ("gate", 5, ((382, 122, False), (518, 127, True))),
    "swl": ("gate", 6, ((no(415), 361, False), (no(416), 362, True))),
    "hzn": ("gate", 4, ((no(430), 597, False), (no(433), 598, True))),
    "mut": ("filter", 7, ((no(449), 137, False), (no(450), 139, True))),
    "mys": ("filter", 7, ((no(442), 138, False), (no(443), 140, True))),
    "aft": ("filter", 11, ((no(451), 300, False), (no(452), 301, True))),
    "roc": ("comp", 8, ((no(420), 557, False), (no(421), 558, True))),
    "kin": ("comp", 5, ((no(418), 476, False), (no(419), 477, True))),
    "las": ("comp", 6, ((uc.LAS[0], 120, False), (uc.LAS[1], 125, True))),
    "rsq": ("comp", 3, ((no(424), 121, False), (no(425), 126, True))),
    "tbc": ("comp", 12, ((no(426), 367, False), (no(427), 368, True))),
    "opt": ("comp", 4, ((no(428), 651, False), (no(429), 652, True))),
    "ddl": ("comp", 11, ((no(431), 77, False), (no(434), 85, True))),        # the key turns the repeats down: heard alone (KNOBS)
    "tsh": ("shaper", 6, ((586, None, False), (587, None, True))),   # no stock block in a menu: --shaper only
    "adr": ("gate", 11, ((no(455), 345, False), (no(456), 346, True))),       # a swell in front of a delay: Mix 0 %, the dry sound alone (KNOBS)
    "vin": ("gate", 11, ((no(457), 347, False), (no(458), 348, True))),
    "dfk": ("flanger", 13, ((no(453), 304, False), (no(454), 305, True)))}   # the key moves a delay, not a level: --flanger only
KEY_AT = {no(427): 13, no(434): 12, no(456): 13, no(458): 12}  # the stereo blocks with more knobs before Key (Detector, Scale, Spread)
_DUCK = [0.1, 0.0, 60.0, 10300.0, 1.0, 0.0], [0.49, 1.0, 0.05, 0.1]      # Time .. Level; Threshold, Ducking, attack, release
KNOBS = {no(431): _DUCK[0] + _DUCK[1], no(434): _DUCK[0] + [1.0] + _DUCK[1]}     # 100 ms, no feedback, only the repeats


def swell_knobs(pid, time=0.5, feedback=0.0, mix=0.0, attack=0.1):
    """The stock knobs of a swell delay, ours or stock's, with its noise and modulation off."""
    pid = uc.old_no(pid)
    if pid in (456, 346):                      # Time Scale Feedback Noise Size Mix Rate Depth Spread Level Headroom Threshold Attack
        return [time, 1.0, feedback, 0.0, 2, mix, 0.1, 0.0, 0.0, 0.0, 0.0, -60.0, attack]
    head = [time, feedback, 0.0, 2] if pid in (455, 345) else [time, feedback, 7, 7]
    return head + [mix, 0.0, 0.1, 0.0] + [1.0] * (pid in (458, 348)) + [0.0, -60.0, attack]


KNOBS.update({p: swell_knobs(p) for p in map(no, (455, 456, 457, 458))})
PAIR, LEFT, RIGHT = "USB 3-4", "USB 3", "USB 4"
XLR = ("XLR L", "XLR R")


def moved(a, b):
    """The most any band differs."""
    return max(abs(x - y) for x, y in zip(a[:-1], b[:-1]))


def judge_gate(with_key, without, sides=XLR, least=15):
    """sides: the outputs this key opens; the others stay as closed as without it."""
    bad = []
    for o in XLR:
        up = with_key[o][-1] - without[o][-1]
        if (o in sides) != (up >= least):
            bad.append(f"{o} {up:+.0f} dB with the key, expected {f'{least} or more' if o in sides else 'no change'}")
    return bad


def judge_filter(with_key, without, silence):
    bad = []
    for o in XLR:
        if moved(with_key[o], without[o]) < 3:
            bad.append(f"{o}: the key moves nothing ({moved(with_key[o], without[o]):.1f} dB)")
        if moved(without[o], silence[o]) > 1.5:
            bad.append(f"{o}: other sources move it ({moved(without[o], silence[o]):.1f} dB)")
    return bad


OWN_SIDE = (no(429), no(434))                          # a detector per side with no link, as stock: USB 3 works the left only, USB 4 the right


def judge_comp(with_key, without, silence, sides=XLR):
    """The key turns a band of the noise down by 2 dB or more (3-Band Comp: only the key's own), the other sources nothing (1 dB).
    sides: the outputs this key works on; the others stay (1 dB)."""
    bad = []
    for o in XLR:
        down = max(a - b for a, b in zip(without[o][:-1], with_key[o][:-1]))
        if o not in sides:
            if moved(with_key[o], without[o]) > 1:
                bad.append(f"{o}: the other side's key moves it ({moved(with_key[o], without[o]):.1f} dB)")
        elif down < 2:
            bad.append(f"{o}: {-down:+.1f} dB with the key, expected -2 or less")
        if moved(without[o], silence[o]) > 1:
            bad.append(f"{o}: other sources move it ({moved(without[o], silence[o]):.1f} dB)")
    return bad


def compare(a, b):
    """Two lists of takes (one output's bands()) -> [(difference of the means, standard error)] per band."""
    a, b = np.array(a)[:, :-1], np.array(b)[:, :-1]
    se = np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b))
    return list(zip(a.mean(0) - b.mean(0), se))


def pink(lo, n, level):
    """n samples of pink noise from lo Hz to 18 kHz, always the same, at `level` dBFS RMS."""
    f = np.fft.rfftfreq(n, 1 / ac.RATE)
    s = np.exp(2j * np.pi * np.random.default_rng(1).random(len(f))) * ((f >= lo) & (f <= 18000)) / np.sqrt(np.maximum(f, 1))
    x = np.fft.irfft(s, n)
    return x * 10 ** (level / 20) / np.sqrt(np.mean(x ** 2))


def split(put, fl):
    """3-Band Comp Key's own checks (TBA1) -> (failed, checks)."""
    areas = {"low": (40, 150), "mid": (400, 2500), "high": (6000, 16000)}

    def level(x, lo, hi):
        p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
        f = np.fft.rfftfreq(len(x), 1 / ac.RATE)
        return 10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-30)

    def take(hz=None, tone="Guitar"):
        card, ch, was = ac.SOURCES[tone]
        ac.SOURCES[tone] = (card, ch, hz)
        try:
            return ac.play_and_record([tone] if hz else [], fl.keep)
        finally:
            ac.SOURCES[tone] = (card, ch, was)

    results = []

    def say(name, ok, detail):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)
    ac.REC_N = 3 * ac.RATE
    try:
        for pid in (no(426), no(427)):
            for lox, want in ((200.0, {60: "low", 1000: "mid", 8000: "high"}), (100.0, {250: "mid"}), (500.0, {250: "low"})):
                knobs = [2, 0.035, 0.2, lox, 4000.0]
                areas["low"] = (30, 0.7 * lox)                 # (below the crossover: 100-150 Hz is mid at Lo X 100)
                put(pid, params=knobs, key="Guitar", at=12)
                rest = take()
                for hz, own in want.items():
                    rec = take(hz)
                    down = {b: min(level(rest[o], *r) - level(rec[o], *r) for o in XLR) if b == own else
                            max(abs(level(rest[o], *r) - level(rec[o], *r)) for o in XLR) for b, r in areas.items()}
                    say(f"{pid} tbc, Lo X {lox:.0f} Hz, key {hz} Hz", down[own] >= 4 and all(v <= 1.5 for b, v in down.items() if b != own),
                        ", ".join(f"{b} {-v:+.1f}" for b, v in down.items()) + f" dB (expected: only {own} down)")
        for det in (0, 1):
            full = put(no(427), key=PAIR, at=12)
            print(f"427 reads Detector {full[12]!r}", flush=True)
            full[3:5], full[12] = [200.0, 4000.0], type(full[12])(det)
            put(no(427), params=full, key=PAIR, at=12)
            rest = take()
            for tone, mine in ((LEFT, "XLR L"), (RIGHT, "XLR R")):
                rec = take(1000, tone)
                d = {o: level(rest[o], *areas["mid"]) - level(rec[o], *areas["mid"]) for o in XLR}
                other = d[XLR[1] if mine == XLR[0] else XLR[0]]
                say(f"427 tbc, Detector {det}, {tone} alone", d[mine] >= 4 and (other >= 4 if det else abs(other) <= 1.5),
                    ", ".join(f"{o} {-v:+.1f}" for o, v in d.items()) + f" dB (expected: {'both' if det else mine} down)")
        for pid in (368, no(427)):
            for lox in (200.0, 400.0):
                put(pid, params=[2, 0.035, 0.2, lox, 3000.0, 2.0, 0.0, 3.5, 0.0, -60.0, 0.0, -60.0], key="Self",
                    at=12 if pid == no(427) else None)
                rec = take()
                d = [level(rec["XLR L"], lo, hi) - level(rec["XLR R"], lo, hi) for lo, hi in ((50, 200), (200, 400), (400, 1000))]
                say(f"{pid}, only the low band, Lo X {lox:.0f} Hz, left - right", max(map(abs, d)) <= 0.5,
                    ", ".join(f"{v:+.1f}" for v in d) + " dB (50-200, 200-400, 400-1000 Hz)")
    finally:
        ac.REC_N = ac.RATE
    return results.count(False), len(results)


ON, PERIOD = 3.0, 5.0                          # --swell's bursts, seconds


def swelling(x):
    """Bursts' answer, 1 to 16 kHz, its periods laid over each other -> (top in dBFS, how far it falls between bursts in dB, seconds from
    10 to 90 % of the top, seconds a period within 15 dB of the top)."""
    f = np.fft.rfft(x)
    f[:1000 * len(x) // ac.RATE] = f[16000 * len(x) // ac.RATE:] = 0
    x, hop, n = np.fft.irfft(f, len(x)), ac.RATE // 100, int(PERIOD * 100)
    p = np.mean(x[:len(x) // hop * hop].reshape(-1, hop) ** 2, 1)
    p = p[:len(p) // n * n].reshape(-1, n).mean(0)
    p = np.convolve(np.tile(p, 3), np.ones(5) / 5, "same")[n:2 * n]
    e, top = np.sqrt(p), np.sqrt(np.sort(p)[-n // 5:].mean())
    low = np.tile(e < 0.1 * top, 2)
    runs, k = [], 0
    for i, v in enumerate(low):
        k = k + 1 if v else 0
        runs.append((k, i))
    k, end = max(runs)
    e2 = np.roll(e, -(end % n))                                   # from the end of the longest quiet stretch
    ten = int(np.argmax(e2 >= 0.1 * top))
    rise = (int(np.argmax(e2[ten:] >= 0.9 * top)) / 100) if k else 0.0
    return 20 * np.log10(top + 1e-10), 20 * np.log10((top + 1e-10) / (e.min() + 1e-10)), rise, float(np.mean(e >= top * 10 ** (-15 / 20)) * PERIOD)


def swell(put, fl, tag, at, models):
    """The swell delays' own checks (SDK1) -> (failed, checks)."""
    results, made = [], ac.tones
    noise = pink(200, int(13 * ac.RATE), -23)
    burst = (np.arange(len(noise)) / ac.RATE % PERIOD) < ON

    def bursts(play, seconds=13.0, cards=None):
        out = made(play, 13.0, cards)
        for s in play:
            card, ch, _ = ac.SOURCES[s]
            if card in out:
                out[card][:, ch] = noise * burst
        return out

    def take(play):
        rec = ac.play_and_record(play, fl.keep)
        return {o: swelling(rec[o]) for o in XLR}

    def say(name, ok, got, want):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: " + "; ".join(
            f"{w} " + " / ".join(f"top {x[o][0]:.0f}, falls {x[o][1]:.0f} dB, rise {x[o][2]:.2f} s, up {x[o][3]:.1f} s" for o in XLR)
            for w, x in got) + f" (expected: {want})", flush=True)
    ac.REC_N, ac.tones = 10 * ac.RATE, bursts
    try:
        for pid, twin, stereo in models:
            name = f"{pid} {tag}{' stereo' if stereo else ''}"
            stocks = {}
            for attack in (0.5, 2.0):
                put(pid, params=swell_knobs(pid, attack=attack), key="Self", at=at, source="Guitar")
                a = take(["Guitar"])
                put(twin, params=swell_knobs(twin, attack=attack), source="Guitar")
                b = stocks[attack] = take(["Guitar"])
                ok = all(abs(a[o][2] - b[o][2]) <= 0.1 + 0.1 * b[o][2] and abs(a[o][0] - b[o][0]) <= 1.5 and b[o][2] >= 0.1 for o in XLR)
                say(f"{name}, Attack {attack} s, Key Self against stock's {twin}", ok, (("ours", a), ("stock", b)), "the same")
            up = {}
            for attack, mix in ((0.5, 0.0), (2.0, 0.0), (0.5, 1.0)):
                put(pid, params=swell_knobs(pid, feedback=0.6, mix=mix, attack=attack), key=PAIR, at=at)
                up[attack, mix] = take([LEFT])
            x, y, z = up[0.5, 0.0], up[2.0, 0.0], up[0.5, 1.0]
            say(f"{name}, bursts on {LEFT}, Mix 0 %", all(v[o][1] >= 15 for v in (x, y) for o in XLR) and
                all(abs(v[o][2] - w[o][2]) <= 0.1 + 0.1 * w[o][2] for v, w in ((x, stocks[0.5]), (y, stocks[2.0])) for o in XLR) and abs(x[XLR[0]][0] - x[XLR[1]][0]) <= 2,
                (("Attack 0.5", x), ("Attack 2", y)), "silent between, stock's rise at each Attack, both sides alike")
            say(f"{name}, bursts on {LEFT}, Mix 100 %", all(z[o][3] >= x[o][3] + 0.4 for o in XLR), (("Mix 0", x), ("Mix 100", z)),
                "up longer: the repeats go on")
            put(pid, params=swell_knobs(pid), key=PAIR, at=at)
            quiet = take([s for s in ac.SOURCES if s not in (LEFT, RIGHT)])
            say(f"{name}, bursts on every other source", all(quiet[o][0] <= x[o][0] - 15 for o in XLR), (("no key", quiet),), "silent")
    finally:
        ac.REC_N, ac.tones = ac.RATE, made
    return results.count(False), len(results)


def onset(put, fl, tag, at, models):
    """Does a steady tone open the swell, by when it starts and its pitch -> (cases where ours and stock differ, comparisons)."""
    made, bad, n = ac.tones, 0, 0

    def take(source, lead, hz=None, level=None):
        def late(play, seconds=8.0, cards=None):
            out = made([], 8.0, cards)
            card, ch, own = ac.SOURCES[source]
            if card in out:
                t = np.arange(len(out[card])) / ac.RATE - lead
                on = np.clip(np.minimum(t, 8.0 - lead - t) / 0.02, 0, 1)
                out[card][:, ch] = 10 ** ((-20 if level is None else level) / 20) * np.sin(2 * np.pi * (hz or own) * t) * on
            return out
        ac.tones = late
        try:
            rec = ac.play_and_record([source], fl.keep)
        finally:
            ac.tones = made
        return [bs.bands(rec[o][-ac.RATE:])[-1] for o in XLR]
    ac.REC_N = 4 * ac.RATE
    try:
        for pid, twin, stereo in models:
            knobs, cases = swell_knobs(pid) if tag in ("adr", "vin") else None, []
            for side in (LEFT, RIGHT):
                cases += [(side, lead, None, None) for lead in (0.0, 1.0)]
            cases += [(LEFT, 0.0, 311, None), (LEFT, 0.0, None, -10)]
            got = {}
            for what in ("the key", "Key Self", "stock"):
                if what == "the key":
                    ours = put(pid, params=knobs, key=PAIR, at=at)
                elif what == "Key Self":
                    ours = put(pid, params=knobs, key="Self", at=at, source="USB 3/4")
                else:
                    put(twin, params=ours[:KEY_AT.get(pid, at)], source="USB 3/4")
                for case in cases:
                    got[what, case] = take(*case)
            for case in cases:
                side, lead, hz, level = case
                a, b, c = (got[w, case] for w in ("the key", "Key Self", "stock"))
                same = all((x > -80) == (y > -80) for x, y in zip(b, c))
                n, bad = n + 1, bad + (not same)
                print(f"{'PASS' if same else 'FAIL'}  {pid} {tag}{' stereo' if stereo else ''}, {side} {hz or ac.SOURCES[side][2]} Hz at "
                      f"{-20 if level is None else level} dBFS, {lead:.0f} s after the stream's start: " + "; ".join(
                          f"{w} {x[0]:.0f} / {x[1]:.0f}" for w, x in (("as the key", a), ("as the sound, Key Self", b), ("stock", c)))
                      + " dBFS", flush=True)
    finally:
        ac.REC_N = ac.RATE
    return bad, n


def opens(put, fl, tag, at, models, times):
    """How often a tone on one USB side opens the swell, ours and stock's, in turn -> (failed, comparisons)."""
    failed = n = 0
    ac.REC_N = 2 * ac.RATE
    try:
        for pid, twin, stereo in models:
            knobs, got = swell_knobs(pid), {}
            for part in range(4):                                  # in turn, so that a change over time hits all alike
                for what in ("the key", "Key Self", "stock"):
                    if what == "the key":
                        ours = put(pid, params=knobs, key=PAIR, at=at)
                    elif what == "Key Self":
                        ours = put(pid, params=knobs, key="Self", at=at, source="USB 3/4")
                    else:
                        put(twin, params=ours[:KEY_AT.get(pid, at)], source="USB 3/4")
                    for side in (LEFT, RIGHT):
                        for _ in range(-(-times // 4)):
                            rec = ac.play_and_record([side], fl.keep)
                            got.setdefault((what, side), []).append(max(bs.bands(rec[o][-ac.RATE:])[-1] for o in XLR) > -80)
            for side in (LEFT, RIGHT):
                k = {w: sum(got[w, side]) for w in ("the key", "Key Self", "stock")}
                m = len(got["stock", side])
                shut = [m - k[w] for w in ("the key", "Key Self", "stock")]
                bad = max(shut[:2]) - shut[2] > 2 * (max(shut) + 1) ** 0.5
                failed, n = failed + bad, n + 1
                print(f"{'FAIL' if bad else 'PASS'}  {pid} {tag}{' stereo' if stereo else ''}, {side}: opened "
                      + ", ".join(f"{w} {k[w]}/{m}" for w in k), flush=True)
    finally:
        ac.REC_N = ac.RATE
    return failed, n


def tempo(put, fl, rig, u, models, tag="ddl"):
    """Time with a note value, Ducked Delay Key's (ODT1) or a swell delay's (SDK1) -> (failed, checks). ("Time" is on knob 1 of page 1.)"""
    sync, note = (-3, -2) if tag == "ddl" else (-2, -3)               # their places among the hidden values
    import control_check as cc
    results = []
    ac.REC_N = 3 * ac.RATE
    try:
        for ours, twin, stereo in models:
            for pid in (ours, twin):
                knobs = [0.5, 0.0, 19.9, 20100.0, 0.5, 0.0] + [1.0] * stereo + [1.0, 0.0, 0.05, 0.1] if tag == "ddl" else \
                    swell_knobs(pid, mix=0.5)                         # (its key is the sound itself: another key is silent here)
                was = put(pid, params=knobs, key=PAIR if tag == "ddl" else "Self", at=11) if pid == ours else put(pid, params=knobs)
                name = f"{pid} {tag}{' stereo' if stereo else ''}{' (stock)' if pid == twin else ''}"
                u.select_block(uc.wire_slot(0, 0))
                rig.send("press:knob1")
                fl.keep(0.5)
                now = uc.path_a(u.get_blob(), 0)[0][2]
                ok = [was[sync], now[sync], now[note]] == [False, True, 6]      # (ddl's last one is Trails)
                results.append(ok)
                print(f"{'PASS' if ok else 'FAIL'}  {name}: knob 1 pressed: tempo sync {was[sync]} -> {now[sync]}, note {now[note]} (6 = 1/4)", flush=True)
                for how in ("set", "tapped"):
                    if how == "set":
                        fl.setting(cc.TEMPO_ID, 100.0)
                    else:
                        cc.emulated_tap(rig)
                    bpm = rig.setting(cc.TEMPO_ID)
                    fl.keep(1)
                    rec = ac.play_and_record([], fl.keep)
                    at, far = bs.echo(rec["XLR L"])
                    ok = far >= 8 and abs(at - 60000 / bpm) <= 5
                    results.append(ok)
                    print(f"{'PASS' if ok else 'FAIL'}  {name}: {bpm:.1f} BPM, {how}: echo at {at:.1f} ms ({far:.0f}), "
                          f"a quarter note is {60000 / bpm:.1f} ms", flush=True)
    finally:
        ac.REC_N = ac.RATE
    return results.count(False), len(results)


LFO, ENVELOPE, MANUAL = 0, 1, 2                 # Dynamix Flanger's Ctl Select


def cepstrum(x, smooth=20):
    """The magnitude cepstrum of 150 Hz to 12 kHz: a flanger's delay is a peak at that time."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / ac.RATE)
    p = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2
    k = max(3, int(smooth / f[1]))
    p = np.log(np.convolve(p, np.ones(k) / k, "same") + 1e-20)     # 20 Hz wide: the noise's own ripple goes
    w = (f >= 150) & (f <= 12000)
    s = np.zeros(len(f))
    q = np.log(f[w])                                               # its slope and bow (pink noise, the inputs) taken off
    s[w] = (p[w] - np.polyval(np.polyfit(q, p[w], 4), q)) * np.hanning(w.sum())
    return np.abs(np.fft.irfft(s, n))


def comb(x, lo=0.15, hi=12.0):
    """(ms, how far it stands out, in deviations): the delay a flanger adds to a steady noise, from the mean cepstrum of its seconds."""
    c = np.mean([cepstrum(v) for v in np.split(x[:len(x) // ac.RATE * ac.RATE], len(x) // ac.RATE)] if len(x) >= ac.RATE else [cepstrum(x)], 0)
    a, b = int(lo * ac.RATE / 1000), int(hi * ac.RATE / 1000)
    i = a + int(np.argmax(c[a:b]))
    return 1000 * i / ac.RATE, float(c[i] / np.std(c[b:4 * b]))


def track(x, ms=40, hop=10):
    """comb()'s delay every `hop` ms, over windows of `ms`."""
    n, h = ms * ac.RATE // 1000, hop * ac.RATE // 1000
    return np.array([comb(x[i:i + n])[0] for i in range(0, len(x) - n, h)])


def rate(x, ms=30, hop=5, lo=0.15, hi=12.0):
    """(Hz, how alike the sweeps are, 0 to 1): the shortest time after which the cepstra repeat, 0.1 to 4 s. The delay's track alone
    is no use for this: where the sweep is fast or long, single windows miss it, and the misses gave rates that stock's own block
    did not have either (DFK2, 2026-12-25)."""
    n, h = ms * ac.RATE // 1000, hop * ac.RATE // 1000
    a, b = int(lo * ac.RATE / 1000), int(hi * ac.RATE / 1000)
    c = np.array([cepstrum(x[i:i + n], 40)[a:b] for i in range(0, len(x) - n, h)])
    c = np.array([np.convolve(v, np.hanning(17), "same") for v in c])          # 0.3 ms wide: two sweeps are never sampled alike
    c -= c.mean(0)
    m = 2 * len(c)
    r = np.fft.irfft((np.abs(np.fft.rfft(c, m, axis=0)) ** 2).sum(1), m)[:len(c)] / np.arange(len(c), 0, -1)
    first = int(100 / hop)                                         # lags under 0.1 s: the sweep's own slowness
    r = r[:min(int(4000 / hop), len(c) // 2)] / r[0]
    peaks = [i for i in range(first, len(r) - 1) if r[i] >= r[i - 1] and r[i] > r[i + 1]]
    if not peaks:
        return 0.0, 0.0
    top = max(r[i] for i in peaks)
    i = next(i for i in peaks if r[i] >= 0.75 * top)
    d = (r[i - 1] - r[i + 1]) / (2 * (r[i - 1] - 2 * r[i] + r[i + 1]) or 1)    # between two lags
    return 1000 / hop / (i + d), float(r[i])


CLEAR = 0.06                                   # rate(): less than this is no repeat (noise alone reaches 0.03 in 8 s, 40 tries)


def flanger(put, fl, rig, models):
    """Dynamix Flanger Key's own checks (DFK2) -> (failed, checks). The sound is Aux's steady noise throughout."""
    import control_check as cc
    results = []

    def say(name, ok, detail):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)

    def knobs(ctl, speed=0.2):                                      # Env Lag short, so that a second is enough for it to settle
        return [speed, ctl, 0.66, 0.418, 0.5, -1.0, False, 1.0, 0.01, False, 0.01, 40.0, 0]

    def delays(play, seconds=1):
        ac.REC_N = seconds * ac.RATE
        try:
            rec = ac.play_and_record(play, fl.keep)
        finally:
            ac.REC_N = ac.RATE
        return {o: comb(rec[o]) for o in XLR}

    def sweep(play):
        ac.REC_N = 8 * ac.RATE
        try:
            rec = ac.play_and_record(play, fl.keep)
        finally:
            ac.REC_N = ac.RATE
        tr = track(rec["XLR L"])
        return *rate(rec["XLR L"]), np.percentile(tr, 10), np.percentile(tr, 90)

    def alike(x, y):                                               # the same sweep: both found, the rate, the shortest and longest delay
        return min(x[1], y[1]) >= CLEAR and abs(x[0] - y[0]) <= 0.03 * y[0] and max(abs(x[2] - y[2]), abs(x[3] - y[3])) <= 0.5

    def swept(x):
        return f"{x[0]:.2f} Hz ({x[1]:.2f}), {x[2]:.2f} to {x[3]:.2f} ms"

    def show(d):
        return " / ".join(f"{d[o][0]:.2f} ({d[o][1]:.0f})" for o in XLR)
    others = [s for s in ac.SOURCES if s not in (LEFT, RIGHT, "Aux")]
    made = ac.tones
    ac.tones = lambda play, seconds=None, cards=None: made(play, seconds or (12.0 if ac.REC_N > ac.RATE else ac.PLAY_S), cards)
    try:
        for pid, twin, stereo in models:
            name = f"{pid} dfk{' stereo' if stereo else ''}"
            for word, ctl in (("Envelope", ENVELOPE), ("Manual", MANUAL)):
                put(pid, params=knobs(ctl), key="Self", at=13)
                x = delays([], 6)                                  # (noise alone stands out by 7.6 at most in 6 s, 60 tries)
                put(twin, params=knobs(ctl))
                y = delays([], 6)
                say(f"{name}, {word}, Key Self against stock's {twin}", all(min(x[o][1], y[o][1]) >= 10 and abs(x[o][0] - y[o][0]) <= 0.15 for o in XLR),
                    f"delay {show(x)} ms, stock {show(y)}")
            put(pid, params=knobs(LFO), key="Self", at=13)
            x = sweep([])
            put(twin, params=knobs(LFO))
            y = sweep([])
            say(f"{name}, LFO, Key Self against stock's {twin}", alike(x, y), f"{swept(x)}; stock {swept(y)}")
            put(pid, params=knobs(ENVELOPE), key=PAIR, at=13)
            quiet, rest = delays([]), delays(others)
            say(f"{name}, Envelope, Key {PAIR}, silent, then every other source", all(abs(quiet[o][0] - rest[o][0]) <= 0.1 for o in XLR),
                f"delay {show(quiet)}, then {show(rest)} ms")
            for tone in (LEFT, RIGHT):
                x = delays([tone])
                say(f"{name}, Envelope, Key {PAIR}, {tone}", all(abs(x[o][0] - quiet[o][0]) >= 0.3 for o in XLR),
                    f"delay {show(quiet)} -> {show(x)} ms (both sides move)")
            put(pid, params=knobs(MANUAL), key=PAIR, at=13)
            x, y = delays([]), delays([LEFT, RIGHT])
            say(f"{name}, Manual, Key {PAIR}, silent, then loud", all(abs(x[o][0] - y[o][0]) <= 0.1 for o in XLR), f"delay {show(x)}, then {show(y)} ms")
            put(pid, params=knobs(LFO), key=PAIR, at=13)
            x, y = sweep([]), sweep([LEFT, RIGHT])
            say(f"{name}, LFO, Key {PAIR}, silent, then loud", alike(x, y), f"{swept(x)}, then {swept(y)}")
            for bpm in (60.0, 40.0):                               # tempo sync on, 1/4: ours and stock's (slow, or rate() can't tell)
                fl.setting(cc.TEMPO_ID, bpm)
                got = {}
                for p in (pid, twin):
                    n = 17 if p == pid else 13                     # (Key, cuts and Key Listen are in between on ours)
                    put(p, params=knobs(LFO), **({"key": "Self", "at": 13} if p == pid else {}), more={n: 6, n + 1: True})
                    got[p] = sweep([])
                say(f"{name}, LFO at 1/4, {bpm:.0f} BPM", all(g[1] >= CLEAR and abs(g[0] - bpm / 60) <= 0.03 * bpm / 60 for g in got.values()),
                    f"{swept(got[pid])}; stock {swept(got[twin])} ({bpm / 60:.2f} beats a second)")
    finally:
        ac.REC_N, ac.tones = ac.RATE, made
    return results.count(False), len(results)


HITS = 4                                       # a second


def hits(play, seconds=None, cards=None, made=ac.tones):
    """audio_check.tones(), every tone as drum-like hits: 1 ms up, then falling by 1/e in 40 ms."""
    out = made(play, seconds or ac.PLAY_S, cards)
    for a in out.values():
        t = np.arange(len(a)) % (ac.RATE // HITS) / ac.RATE
        a *= (np.minimum(1, t / 0.001) * np.exp(-t / 0.04))[:, None]
    return out


def folded(x, lo, hi):
    """The level (dB) between lo and hi Hz in steps of 5 ms over one hit's time, the mean of all hits, from its loudest step on."""
    f = np.fft.rfftfreq(len(x), 1 / ac.RATE)
    y = np.fft.irfft(np.fft.rfft(x) * ((f >= lo) & (f < hi)), len(x)) ** 2
    step, per = ac.RATE // 200, 200 // HITS
    y = y[:len(y) // (step * per) * step * per].reshape(-1, per, step).mean((0, 2))
    return 10 * np.log10(np.roll(y, -int(y.argmax())) + 1e-20)


def shaper(put, fl, models):
    """Transient Shaper Key's own checks (ODT1) -> (failed, checks)."""
    results, made = [], ac.tones

    def say(name, ok, detail):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}", flush=True)

    def take(play, lo=1000, hi=16000):
        rec = ac.play_and_record(play, fl.keep)
        return {o: folded(rec[o], lo, hi) for o in XLR}
    ac.REC_N, ac.tones = 3 * ac.RATE, hits
    try:
        for pid, _, stereo in models:
            name = f"{pid} tsh{' stereo' if stereo else ''}"
            got = {}
            for knobs in ((0.0, 0.0), (30.0, 0.0), (-30.0, 0.0), (0.0, 30.0), (0.0, -30.0)):
                put(pid, params=[*knobs, 0.0, 0.5, 1.0, 0.0], key="Self", at=6, source="Guitar")
                got[knobs] = take(["Guitar"], 200, 2000)["XLR L"]
            hit = {k: v[0] for k, v in got.items()}
            tail = {k: v[20:24].mean() for k, v in got.items()}              # 100 to 120 ms after the hit
            say(f"{name}, Key Self, Attack +30 / 0 / -30", hit[30, 0] - hit[-30, 0] >= 6,
                f"the hit at {hit[30, 0]:.1f} / {hit[0, 0]:.1f} / {hit[-30, 0]:.1f} dBFS")
            say(f"{name}, Key Self, Sustain +30 / 0 / -30", tail[0, 30] - tail[0, -30] >= 6,
                f"100 ms later {tail[0, 30]:.1f} / {tail[0, 0]:.1f} / {tail[0, -30]:.1f} dBFS")
            for knobs in ((30.0, 0.0), (-30.0, 0.0)):
                put(pid, params=[*knobs, 0.0, 0.5, 1.0, 0.0], key=PAIR, at=6)
                rest = take([s for s in ac.SOURCES if s not in (LEFT, RIGHT)])
                swing = {o: rest[o].max() - rest[o].min() for o in XLR}
                say(f"{name}, Attack {knobs[0]:+.0f}, Key {PAIR}, hits on every other source", max(swing.values()) <= 2.5,
                    ", ".join(f"{o} {v:.1f}" for o, v in swing.items()) + " dB of swing")
                for tone, mine in ((LEFT, XLR[:1]), (RIGHT, XLR[1:])):
                    x = take([tone])
                    swing = {o: x[o].max() - x[o].min() for o in XLR}
                    ok = all(swing[o] >= 4 if o in mine or not stereo else swing[o] <= 2.5 for o in XLR)
                    say(f"{name}, Attack {knobs[0]:+.0f}, Key {PAIR}, hits on {tone}", ok,
                        ", ".join(f"{o} {v:.1f}" for o, v in swing.items())
                        + f" dB of swing (expected: {'only ' + mine[0] if stereo else 'both'})")
    finally:
        ac.REC_N, ac.tones = ac.RATE, made
    return results.count(False), len(results)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("blocks", nargs="+", choices=list(BLOCKS))
    ap.add_argument("--sides", action="store_true")
    ap.add_argument("--twins", action="store_true")
    ap.add_argument("--tones", action="store_true", help="what a steady tone on Guitar comes out at, by pitch: Key Self, Key Guitar, stock")
    ap.add_argument("--cuts", type=int, metavar="ID", help="Key Self against stock's with stock's Low and High Cut block (this preset id) "
                    "at Off in front: are the key's own cuts, at Off, what differs?")
    ap.add_argument("--level", type=float, default=-20.0, help="the tones' level for --tones, dBFS (a loud one opens the filter fully)")
    ap.add_argument("--noise", action="store_true", help="the same made noise on Guitar, whole and without the lows: Key Self, Key Guitar, "
                    "stock; and Aux dry, left against right")
    ap.add_argument("--loads", type=int, metavar="N", help="does it hang: an empty path, then the block, N times with the stock model, "
                    "then N times with ours (Key = Guitar), at the same pace; no sound")
    ap.add_argument("--cutknobs", action="store_true", help="hgk only: Low Cut 1 kHz keeps a 311 Hz key from opening the gate, High "
                    "Cut 1 kHz a 2 kHz one on either side; at Off both open it; each from a loaded preset, no knob touched")
    ap.add_argument("--split", action="store_true", help="tbc only: the key's three bands, its sides, and the stock block's low band")
    ap.add_argument("--shaper", action="store_true", help="tsh only: hits on the sound and on the key, Attack and Sustain at both ends")
    ap.add_argument("--flanger", action="store_true", help="dfk only: the delay the key moves, by Ctl Select, against stock, and the tempo")
    ap.add_argument("--swell", action="store_true", help="adr, vin only: the swell's speed against stock, its key, and the repeats after it")
    ap.add_argument("--onset", action="store_true", help="adr, vin, swl: a steady tone that starts with the USB stream or later, ours and stock's")
    ap.add_argument("--opens", type=int, metavar="N", help="adr, vin only: how many of N tones open the swell, ours and stock's")
    ap.add_argument("--tempo", action="store_true", help="ddl, adr or vin: Time with a note value follows the tempo, ours and stock's")
    ap.add_argument("--moves", action="store_true", help="clicks when the block is added, bypassed and removed, against stock")
    a = ap.parse_args(argv)
    if a.split and a.blocks != ["tbc"]:
        ap.error("--split: tbc only")
    if a.shaper != (a.blocks == ["tsh"]):
        ap.error("--shaper: tsh, alone, and tsh only so")
    if a.flanger != (a.blocks == ["dfk"]):
        ap.error("--flanger: dfk, alone, and dfk only so")
    if (a.tempo or a.swell) and not set(a.blocks) <= {"adr", "vin"} | ({"ddl"} if a.tempo else set()):
        ap.error("--tempo: ddl, adr, vin only; --swell: adr, vin only")
    if a.opens and not set(a.blocks) <= {"adr", "vin"}:
        ap.error("--opens: adr, vin only")
    if a.onset and not set(a.blocks) <= {"adr", "vin", "swl"}:
        ap.error("--onset: adr, vin, swl only")
    if a.cutknobs and a.blocks != ["hgk"]:
        ap.error("--cutknobs: hgk only")
    if PAIR not in ac.KEYS:
        ap.error("set HX_KEYS=pairs: these blocks have the 14-item Key list")
    import control_check as cc
    import hx_ctl
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(2))        # (stopped by `timeout`: still put everything back)
    failed = n = 0
    with uc.Services(uc.DEFAULT_SERVICES.split()):
        u = uc.Unit()
        rig = cc.Rig(u)
        fl = ac.Floor(rig)

        def put(pid, params=None, key=None, at=None, source="Aux", first=None, more=None):
            """The block alone on path 1, its knobs as given, Key = key (parameter `at`). -> its knobs as they read back."""
            fl.keep(0.05)                                      # (says so if the session has been left alone too long)
            fl.paths((source, "XLR"), ("None", "None"))
            at = KEY_AT.get(pid, at) if at is not None else at
            params = params or KNOBS.get(pid)
            u.add_block(uc.wire_slot(0, 0), pid)
            if first:                                          # another block in front of it (slot 1; ours goes to 2)
                u.add_block(uc.wire_slot(0, 1), pid)
                u.add_block(uc.wire_slot(0, 0), first)
            slot = 1 if first else 0
            blob = u.get_blob()
            magic, sec = hx_ctl.decode_preset(blob)
            p = sec[0][22][uc.PATH_A[slot]][20][11][4]
            for k, v in enumerate(params or []):
                p[k] = v
            for k, v in (more or {}).items():                  # values by their place, the hidden ones too
                p[k] = v
            if at is not None:
                p[at] = ac.KEYS.index(key)
            u.set_blob(hx_ctl.encode_preset(magic, sec, like=blob))
            fl.keep(0.5)
            got = uc.path_a(u.get_blob(), 0)[slot]
            if got[0] != pid or (at is not None and got[2][at] != ac.KEYS.index(key)):
                raise uc.Fail(f"block {pid}: reads {got}")
            return got[2]

        def moves(pid, play):
            """The loudest millisecond above 4 kHz (dBFS) on XLR while the block comes, is bypassed twice, goes and comes."""
            fl.paths(("Guitar", "XLR"), ("None", "None"))
            did = []

            def wait(seconds):
                if seconds != 0.3 or did:                      # (play_and_record's 0.3 s wait: the recording has just started)
                    return fl.keep(seconds)
                did.append(1)
                u.add_block(uc.wire_slot(0, 0), pid)
                u.select_block(uc.wire_slot(0, 0))
                for _ in range(2):
                    rig.send("press:bypass")
                    fl.keep(0.3)
                rig.clear()
                fl.keep(0.3)
                u.add_block(uc.wire_slot(0, 0), pid)
            rec = ac.play_and_record(play, wait)
            if uc.path_a(u.get_blob(), 0).get(0, (None,))[0] != pid:
                raise uc.Fail(f"block {pid} is not there after the moves")
            ms, best = ac.RATE // 1000, -200.0
            for o in XLR:
                f = np.fft.rfft(rec[o])
                f[:4000 * len(rec[o]) // ac.RATE] = 0
                x = np.fft.irfft(f, len(rec[o]))[ms * 20: -ms * 20]       # (without the edges of the whole-take transform)
                best = max(best, 20 * np.log10(np.abs(x).max() + 1e-10))
            return best

        def heard(play):
            rec = ac.play_and_record(play, fl.keep)
            return {o: bs.bands(rec[o]) for o in XLR}

        def say(name, bad, *phases):
            nonlocal failed, n
            n, failed = n + 1, failed + bool(bad)
            print(f"{'FAIL' if bad else 'PASS'}  {name}: " + "; ".join(
                f"{w} " + " / ".join(" ".join(f"{v:.0f}" for v in x[o]) for o in XLR) for w, x in phases), flush=True)
            for b in bad:
                print("    PROBLEM", b, flush=True)
        try:
            rig.start()
            fl.setting(159, 2)                                 # USB 1/2 direct to 1/4", not XLR
            usual = ac.LEVEL
            for tag in a.blocks:
                kind, at, models = BLOCKS[tag]
                # the swell delays, stock's too, stay shut for a steady tone at -20 dBFS on one USB side (--onset, SDK1 2026-12-26)
                ac.LEVEL = 10 ** (-10 / 20) if tag in ("adr", "vin") else usual
                if a.cuts:
                    ac.REC_N = 3 * ac.RATE
                    pid, twin, _ = models[0]
                    takes = {"ours": [], "stock": [], "cuts + stock": []}
                    for _ in range(5):
                        ours = put(pid, key="Self", at=at)
                        takes["ours"].append(heard([])["XLR L"])
                        put(twin, params=ours[:at])
                        takes["stock"].append(heard([])["XLR L"])
                        put(twin, params=ours[:at], first=a.cuts)
                        takes["cuts + stock"].append(heard([])["XLR L"])
                    for x, y in (("ours", "stock"), ("ours", "cuts + stock"), ("cuts + stock", "stock")):
                        print(f"{pid} {tag}, {x} - {y}: " + ", ".join(f"{m:+.1f} +- {e:.1f}" for m, e in compare(takes[x], takes[y]))
                              + " dB", flush=True)
                    continue
                if a.loads:
                    import time
                    pid, twin, _ = models[0]
                    ours = put(pid, key="Guitar", at=at, source="Guitar")
                    for name in ("stock", "ours"):
                        slow = 0.0
                        for k in range(a.loads):
                            t = time.monotonic()
                            if name == "stock":
                                put(twin, params=ours[:at], source="Guitar")
                            else:
                                put(pid, key="Guitar", at=at, source="Guitar")
                            fl.paths(("Guitar", "XLR"), ("None", "None"))
                            slow = max(slow, time.monotonic() - t)
                            if k % 10 == 9:
                                print(f"{time.strftime('%H:%M:%S')} {tag} {name}: {k + 1} loads, the slowest {slow:.1f} s", flush=True)
                    continue
                if a.split:
                    failed, n = split(put, fl)
                    continue
                if a.tempo:
                    f, k = tempo(put, fl, rig, u, models, tag)
                    failed, n = failed + f, n + k
                    continue
                if a.opens:
                    f, k = opens(put, fl, tag, at, models, a.opens)
                    failed, n = failed + f, n + k
                    continue
                if a.onset:
                    f, k = onset(put, fl, tag, at, models)
                    failed, n = failed + f, n + k
                    continue
                if a.swell:
                    f, k = swell(put, fl, tag, at, models)
                    failed, n = failed + f, n + k
                    continue
                if a.shaper:
                    failed, n = shaper(put, fl, models)
                    continue
                if a.flanger:
                    failed, n = flanger(put, fl, rig, models)
                    continue
                if a.moves:
                    ac.REC_N = 4 * ac.RATE
                    for pid, twin, stereo in models:
                        for play in ([], ["Guitar"]):
                            top = {}
                            for model in (twin, pid, twin, pid):
                                top.setdefault(model, []).append(moves(model, play))
                            ours, stock = max(top[pid]), max(top[twin])
                            bad = ours > -70 and ours > stock + 6
                            n, failed = n + 1, failed + bad
                            print(f"{'FAIL' if bad else 'PASS'}  {pid} {tag}{' stereo' if stereo else ''}, moves, "
                                  f"{'a tone' if play else 'no sound'}: loudest ms above 4 kHz, ours "
                                  + ", ".join(f"{v:.0f}" for v in top[pid]) + ", stock " + ", ".join(f"{v:.0f}" for v in top[twin])
                                  + " dBFS", flush=True)
                    continue
                if a.cutknobs:
                    for pid, twin, stereo in models:
                        knobs = put(pid, key="Guitar", at=at)[:8]
                        for key, tone, k, off in (("Guitar", "Guitar", 6, 19.9), (PAIR, LEFT, 7, 20100.0), (PAIR, RIGHT, 7, 20100.0)):
                            got = {}
                            for cut in (off, 1000.0, off):
                                # Open at -29 dB: one side alone on the mono gate comes at -26, through the cut at -39 (stereo -20, -33)
                                put(pid, params=[-29.0, -35.0, *knobs[2:k], cut, *knobs[k + 1:]], key=key, at=at)
                                got.setdefault(cut, []).append(heard([tone]))
                            up = [x["XLR L"][-1] - got[1000.0][0]["XLR L"][-1] for x in got[off]]
                            n, bad = n + 1, min(up) < 15
                            failed += bad
                            print(f"{'FAIL' if bad else 'PASS'}  {pid} hgk{' stereo' if stereo else ''}, Key {key}, {tone}, "
                                  f"{('Low', 'High')[k - 6]} Cut Off / 1 kHz / Off: the gate is {up[0]:.0f} and {up[1]:.0f} dB more open at Off", flush=True)
                    continue
                if a.noise:
                    ac.REC_N = 3 * ac.RATE
                    fl.paths(("Aux", "XLR"), ("None", "None"))
                    r = ac.play_and_record([], fl.keep)
                    x, y = r["XLR L"], r["XLR R"]
                    print(f"Aux dry: left {10 * np.log10(np.mean(x ** 2)):.1f}, right {10 * np.log10(np.mean(y ** 2)):.1f} dBFS RMS, "
                          f"peak {20 * np.log10(np.abs(x).max()):.1f}, correlation {np.corrcoef(x, y)[0, 1]:.3f}, DC {np.mean(x):.1e}; "
                          "bands " + " ".join(f"{v:.0f}" for v in bs.bands(x)), flush=True)
                    pid, twin, _ = models[0]
                    made, (_, ch, _) = ac.tones, ac.SOURCES["Guitar"]
                    try:
                        for lo in (5, 100):
                            def tones(play, seconds=ac.PLAY_S, cards=None):
                                out = made(play, seconds, cards)
                                if "WING" in out:
                                    out["WING"][:, ch] = pink(lo, len(out["WING"]), a.level)
                                return out
                            ac.tones, takes = tones, {k: [] for k in ("Self", "Guitar", "stock")}
                            for _ in range(3):
                                for name in takes:
                                    if name == "stock":
                                        put(twin, params=ours[:at], source="Guitar")
                                    else:
                                        ours = put(pid, key=name, at=at, source="Guitar")
                                    takes[name].append(heard(["Guitar"])["XLR L"])
                            for x, y in (("Self", "stock"), ("Guitar", "stock")):
                                print(f"{pid} {tag}, noise from {lo} Hz on Guitar, {x} - {y}: "
                                      + ", ".join(f"{m:+.1f} +- {e:.1f}" for m, e in compare(takes[x], takes[y])) + " dB", flush=True)
                    finally:
                        ac.tones = made
                    continue
                if a.tones:
                    card, ch, usual = ac.SOURCES["Guitar"]
                    ac.LEVEL = 10 ** (a.level / 20)
                    pid, twin, _ = models[0]
                    pitches, out = (100, 311, 1000, 3000, 6000, 10000, 15000), {}
                    try:
                        for name in ("Self", "Guitar", "stock"):
                            if name == "stock":
                                put(twin, params=ours[:at], source="Guitar")
                            else:
                                ours = put(pid, key=name, at=at, source="Guitar")
                            for hz in pitches:
                                ac.SOURCES["Guitar"] = (card, ch, hz)
                                x = ac.play_and_record(["Guitar"], fl.keep)["XLR L"]
                                k = np.arange(len(x)) / ac.RATE
                                out[name, hz] = 20 * np.log10(2 * abs(np.mean(x * np.hanning(len(x)) * 2 * np.exp(-2j * np.pi * hz * k))) + 1e-9)
                    finally:
                        ac.SOURCES["Guitar"] = (card, ch, usual)
                    for hz in pitches:
                        print(f"{pid} {tag} {hz} Hz: " + ", ".join(f"{m} {out[m, hz]:.2f}" for m in ("Self", "Guitar", "stock")) + " dBFS", flush=True)
                    continue
                if a.twins:
                    ac.REC_N = 3 * ac.RATE
                    for pid, twin, stereo in models:
                        takes = {k: [] for k in ("ours", "stock", "other sources", "silence")}
                        for _ in range(5):
                            ours = put(pid, key="Self", at=at)
                            takes["ours"].append(heard([])["XLR L"])
                            put(twin, params=ours[:at])
                            takes["stock"].append(heard([])["XLR L"])
                        put(pid, key="Guitar", at=at)
                        for _ in range(5):
                            takes["other sources"].append(heard([x for x in ac.SOURCES if x != "Guitar"])["XLR L"])
                            takes["silence"].append(heard([])["XLR L"])
                        for x, y in (("ours", "stock"), ("other sources", "silence")):
                            d = compare(takes[x], takes[y])
                            bad = any(abs(m) > 1 and abs(m) > 3 * e for m, e in d)
                            n, failed = n + 1, failed + bad
                            print(f"{'FAIL' if bad else 'PASS'}  {pid} {tag}{' stereo' if stereo else ''}, {x} - {y}: "
                                  + ", ".join(f"{m:+.1f} +- {e:.1f}" for m, e in d) + " dB", flush=True)
                    continue
                if a.sides:
                    usual, got = ac.LEVEL, {}
                    try:
                        for pid, _, stereo in models:
                            for by in (1.0, 0.5 if stereo else 2.0):
                                ac.LEVEL = usual * by
                                for tone, o in ((LEFT, XLR[0]), (RIGHT, XLR[1])):
                                    put(pid, key=PAIR, at=at)      # fresh each time: LA Studio Comp lets go slowly (KCA1)
                                    fl.keep(3)
                                    got[stereo, by, tone] = heard([tone])[o][-1]
                    finally:
                        ac.LEVEL = usual
                    for tone in (LEFT, RIGHT):
                        for by, half in ((1.0, 0.5), (2.0, 1.0)):
                            m, st = got[False, by, tone], got[True, half, tone]
                            n, bad = n + 1, abs(m - st) > 1.5
                            failed += bad
                            print(f"{'FAIL' if bad else 'PASS'}  {tag} {tone}: mono with the key at {20 * np.log10(by):+.0f} dB "
                                  f"{m:.1f}, stereo at {20 * np.log10(half):+.0f} dB {st:.1f} dBFS", flush=True)
                    continue
                for pid, twin, stereo in models:
                    for key, sides in (("Guitar", {"Guitar": XLR}), (PAIR, {LEFT: XLR, RIGHT: XLR})):
                        if pid in (no(433), *OWN_SIDE) and key == PAIR:
                            sides = {LEFT: XLR[:1], RIGHT: XLR[1:]}
                        put(pid, key=key, at=at)
                        without = heard([s for s in ac.SOURCES if s not in sides and s != "Aux"])
                        silence = heard([]) if kind != "gate" else None
                        for tone, outs in sides.items():
                            x = heard([tone])
                            bad = judge_gate(x, without, outs, 6 if pid == no(430) and key == PAIR else 15) if kind == "gate" else \
                                judge_filter(x, without, silence) if kind == "filter" else judge_comp(x, without, silence, outs)
                            say(f"{pid} {tag}{' stereo' if stereo else ''}, Key {key}, {tone}", bad, ("key", x), ("no key", without))
                    ours = put(pid, key="Self", at=at)
                    x = heard([])
                    put(twin, params=ours[:at])
                    y = heard([])
                    worst = max(moved(x[o], y[o]) for o in XLR)
                    say(f"{pid} {tag}{' stereo' if stereo else ''}, Key Self against stock's {twin}",
                        [f"a band is {worst:.1f} dB off"] if worst > 2 else [], ("ours", x), ("stock", y))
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
    print(f"{n - failed}/{n} PASS (levels in dBFS: {', '.join(f'{a}-{b}' for a, b in bs.BANDS)} Hz, all; XLR L / R)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
