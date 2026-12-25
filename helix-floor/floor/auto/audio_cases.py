"""audio_check.py's cases. Each: name, groups, path1 / path2 = (input, output) by HX Edit's names (audio_check.INPUTS /
OUTPUTS; a path left out is None -> None), settings {id: value} for the whole case, and either expect {output:
[sources]} or phases [{name, play, settings, expect, louder}]. An output that a phase doesn't name must be silent,
unless the case lists it in `ignore`. The Floor's USB out 7 / 8 (re-amp: dry Guitar / Mic) are expected by default.

Sources: Guitar, Mic, Return 1..4, USB 1..8 (tones), Aux (the WING's pink noise, always on). Outputs: XLR L/R, 1/4 L/R,
Send 1..4, Phones L/R, USB out 1..8.

Groups for one sound card at a time: usb-loop (HELIX alone), analog (WING alone). Group stock: every case stock
firmware can run (no Hard Gate Key, Headphones Monitor 1..3). analog and stock are made at the end of this file.

Settings used: 156 Volume Knob Controls (1 Multi, 2 1/4"+XLR, 3 1/4", 4 XLR, 5 Digital), 158 Headphones Monitor
(1 Multi, 2 1/4", 3 XLR, 4..7 + Return 3/4, 8..11 + Digital In: docs PHONES_MONITOR.md, PHONES_DIGITAL_PLAN.md),
159 USB In 1/2 Destination (1 Multi, 2 1/4", 3 XLR), 6 Digital Output (0 S/PDIF: the loop needs it), 160 / 161
Re-amp Src USB 7 / 8 (1 Guitar, 2 Aux, 3 Variax, 4 Variax Mags, 5 Mic; stock 1 / 5).
"""
import audio_check as ac

ALL = ac.DEFAULT_PLAY
WING_OUTS = [o for o in ac.OUTS if not o.startswith("USB")]
NOT_XLR = [o for o in ac.OUTS if not o.startswith("XLR")]


def lr(out, left, right=None):
    """{out L: [left], out R: [right or left]} (a mono source plays on both sides)."""
    return {f"{out} L": list(left), f"{out} R": list(right if right is not None else left)}


def mono(out, srcs):
    return lr(out, srcs)


CASES = []

# --- inputs: each path-1 input to XLR (Headphones Monitor Multi: Phones carry XLR too)
for name, src in (("Guitar", ["Guitar"]), ("Mic", ["Mic"]), ("Return 1", ["Return 1"]), ("Return 2", ["Return 2"]),
                  ("Return 3", ["Return 3"]), ("Return 4", ["Return 4"]), ("Aux", ["Aux"])):
    CASES.append({"name": f"in-{name.lower().replace(' ', '')}", "groups": ["inputs"], "path1": (name, "XLR"),
                  "settings": {158: 1}, "expect": {**mono("XLR", src), **mono("Phones", src)}})
for name, l, r in (("Return 1/2", "Return 1", "Return 2"), ("Return 3/4", "Return 3", "Return 4"),
                   ("USB 3/4", "USB 3", "USB 4"), ("USB 5/6", "USB 5", "USB 6"), ("USB 7/8", "USB 7", "USB 8")):
    CASES.append({"name": f"in-{name.lower().replace(' ', '').replace('/', '')}", "groups": ["inputs"],
                  "path1": (name, "XLR"), "settings": {158: 1},
                  "expect": {**lr("XLR", [l], [r]), **lr("Phones", [l], [r])}})

# --- outputs: Guitar on path 1 to each output
CASES += [
    {"name": "out-quarter", "groups": ["outputs"], "path1": ("Guitar", "1/4"), "settings": {158: 1},
     "expect": {**mono("1/4", ["Guitar"]), **mono("Phones", ["Guitar"])}},
    {"name": "out-send12", "groups": ["outputs", "sends"], "path1": ("Guitar", "Send 1/2"),
     "expect": {"Send 1": ["Guitar"], "Send 2": ["Guitar"]}},
    {"name": "out-send34", "groups": ["outputs", "sends"], "path1": ("Guitar", "Send 3/4"),
     "expect": {"Send 3": ["Guitar"], "Send 4": ["Guitar"]}},
    {"name": "out-usb12", "groups": ["outputs", "usb"], "path1": ("Guitar", "USB 1/2"),
     "expect": {"USB out 1": ["Guitar"], "USB out 2": ["Guitar"]}},
    {"name": "out-usb34", "groups": ["outputs", "usb"], "path1": ("Guitar", "USB 3/4"),
     "expect": {"USB out 3": ["Guitar"], "USB out 4": ["Guitar"]}},
    {"name": "out-usb56", "groups": ["outputs", "usb"], "path1": ("Guitar", "USB 5/6"),
     "expect": {"USB out 5": ["Guitar"], "USB out 6": ["Guitar"]}},
    {"name": "out-multi", "groups": ["outputs"], "path1": ("Guitar", "Multi"), "settings": {158: 1},
     "expect": {**mono("XLR", ["Guitar"]), **mono("1/4", ["Guitar"]), **mono("Phones", ["Guitar"]),
                "USB out 1": ["Guitar"], "USB out 2": ["Guitar"]}},
    {"name": "usb12-direct", "groups": ["usb"], "settings": {159: 3, 158: 1}, "play": ["USB 1", "USB 2"],
     "expect": {**lr("XLR", ["USB 1"], ["USB 2"]), **lr("Phones", ["USB 1"], ["USB 2"])}},
]

# --- digital: the S/PDIF loop (Digital out -> S/PDIF in)
CASES += [
    {"name": "digital-mono", "groups": ["digital"], "settings": {6: 0, 158: 3},
     "path1": ("Guitar", "Digital"), "path2": ("S/PDIF", "XLR"),
     "expect": {**mono("XLR", ["Guitar"]), **mono("Phones", ["Guitar"])}},
    {"name": "digital-lr", "groups": ["digital"], "settings": {6: 0, 158: 3},
     "path1": ("USB 3/4", "Digital"), "path2": ("S/PDIF", "XLR"),
     "expect": {**lr("XLR", ["USB 3"], ["USB 4"]), **lr("Phones", ["USB 3"], ["USB 4"])}},
]

# --- USB loop: the Floor's USB in -> a path -> USB out, both paths, every USB in pair to every USB out pair once.
# Needs only the HELIX card (audio_check.py --only HELIX usb-loop); with both cards it checks the WING side stays
# silent too. Re-amp Src 160 / 161 offer Guitar, Aux, Variax, Variax Mags and Mic only (FLOOR_GLOBALS_SCREEN.md):
# with the WING closed, Aux (its pink noise, not played over USB) is the only source USB out 7 / 8 can carry.
USB_PAIRS = {"USB 1/2": (1, 2), "USB 3/4": (3, 4), "USB 5/6": (5, 6), "USB 7/8": (7, 8)}


def usb_loop(inp, out):
    """{USB out l: [USB l of the input], USB out r: [USB r]} for a USB input pair routed to a USB output pair."""
    (il, ir), (ol, orr) = USB_PAIRS[inp], USB_PAIRS[out]
    return {f"USB out {ol}": [f"USB {il}"], f"USB out {orr}": [f"USB {ir}"]}


for name, p1, p2 in (("loop-a", ("USB 3/4", "USB 1/2"), ("USB 5/6", "USB 3/4")),
                     ("loop-b", ("USB 5/6", "USB 5/6"), ("USB 7/8", "USB 1/2")),
                     ("loop-c", ("USB 7/8", "USB 3/4"), ("USB 3/4", "USB 5/6")),
                     ("loop-d", ("USB 3/4", "USB 3/4"), ("USB 7/8", "USB 5/6")),
                     ("loop-e", ("USB 5/6", "USB 1/2"), None)):
    case = {"name": name, "groups": ["usb-loop", "usb"], "path1": p1, "expect": usb_loop(*p1)}
    if p2:
        case["path2"] = p2
        case["expect"] = {**case["expect"], **usb_loop(*p2)}
    CASES.append(case)
CASES += [
    # Headphones Monitor XLR as in the other digital cases: under Multi the phones carry what goes out Digital (or
    # comes back on S/PDIF in: the loop can't tell; stock 3.80.0, checks/stock-dual1, 2026-12-23)
    {"name": "loop-digital", "groups": ["usb-loop", "usb", "digital"], "settings": {6: 0, 158: 3},
     "path1": ("USB 3/4", "Digital"), "path2": ("S/PDIF", "USB 5/6"), "expect": usb_loop("USB 3/4", "USB 5/6")},
    {"name": "loop-aux", "groups": ["usb-loop", "usb"], "path1": ("Aux", "USB 3/4"),
     "expect": {"USB out 3": ["Aux"], "USB out 4": ["Aux"]}},
    {"name": "loop-reamp-aux", "groups": ["usb-loop", "usb", "reamp"], "settings": {160: 2, 161: 2},
     "expect": {"USB out 7": ["Aux"], "USB out 8": ["Aux"]}},
    # both cards: Mic on USB 7, Guitar on USB 8
    {"name": "reamp-swap", "groups": ["usb", "reamp"], "settings": {160: 5, 161: 1},
     "expect": {"USB out 7": ["Mic"], "USB out 8": ["Guitar"]}},
]

# --- Headphones Monitor: Guitar on XLR, Mic on 1/4", Return 3/4 on no path
for v, phones in ((1, ["Guitar", "Mic"]), (2, ["Mic"]), (3, ["Guitar"])):
    CASES.append({"name": f"phones-{v}", "groups": ["phones"], "settings": {158: v},
                  "path1": ("Guitar", "XLR"), "path2": ("Mic", "1/4"),
                  "expect": {**mono("XLR", ["Guitar"]), **mono("1/4", ["Mic"]), **mono("Phones", phones)}})
for v, phones in ((4, ["Guitar", "Mic"]), (5, ["Mic"]), (6, ["Guitar"]), (7, [])):
    CASES.append({"name": f"phones-{v}", "groups": ["phones", "phones-return"], "settings": {158: v},
                  "path1": ("Guitar", "XLR"), "path2": ("Mic", "1/4"),
                  "expect": {**mono("XLR", ["Guitar"]), **mono("1/4", ["Mic"]),
                             **lr("Phones", phones + ["Return 3"], phones + ["Return 4"])}})
# Digital In: Mic goes out Digital and comes back on S/PDIF in; 1/4" carries nothing
for v, phones in ((3, ["Guitar"]), (8, ["Guitar", "Mic"]), (9, ["Mic"]), (10, ["Guitar", "Mic"]), (11, ["Mic"])):
    CASES.append({"name": f"phones-digital-{v}", "groups": ["phones", "phones-digital", "digital"],
                  "settings": {6: 0, 158: v}, "path1": ("Guitar", "XLR"), "path2": ("Mic", "Digital"),
                  "expect": {**mono("XLR", ["Guitar"]), **mono("Phones", phones)}})

# --- Volume Knob Controls (the knob at noon): on 1/4" only the 1/4" drops, on XLR only XLR
CASES.append({"name": "volume-knob", "groups": ["volume"], "path1": ("Guitar", "XLR"), "path2": ("Guitar", "1/4"),
              "settings": {158: 3},
              "phases": [{"name": f"knob={n}", "settings": {156: v},
                          "expect": {**mono("XLR", ["Guitar"]), **mono("1/4", ["Guitar"]), **mono("Phones", ["Guitar"])}}
                         for n, v in (("1/4", 3), ("XLR", 4))],
              "compare": [("knob=1/4", "knob=XLR", "XLR L", "1/4 L", "Guitar", 10.0)]})

# --- the key blocks: Aux (pink noise) on path 1 through the gate to XLR; the key opens it, nothing else does. A stereo key
# (HX_KEYS=pairs) is tried one side at a time: either opens it. Deluxe Comp Key (HX_GATE=435:7 / 436:7) lets Aux through
# all the time and turns it down on the key (Threshold -40 dB, Ratio at its 6:1): against Aux on path 2 to 1/4, at least 6 dB.
NO_CASE = ("Self", "Aux", "Variax", "Variax Mags")          # Aux always plays; the Variax jack has nothing in it
for key in [k for k in ac.KEYS if k not in NO_CASE]:
    first, _, second = key.rpartition(" ")[2].partition("-")
    sides = [f"{key.rpartition(' ')[0]} {n}" for n in (first, second)] if second else [key]
    tones = [{"Digital L": "USB 3", "Digital R": "USB 4"}.get(s, s) for s in sides]    # Digital: USB 3/4 out Digital on path 2
    names = ["left", "right"] if second else ["key"]
    aux = mono("XLR", ["Aux"])
    case = {"name": "gate-" + key.lower().replace(" ", ""), "groups": ["gate"], "path1": ("Aux", "XLR"),
            "gate": (1, key), "ignore": NOT_XLR, "settings": {159: 2},     # USB 1/2 direct to 1/4", not XLR
            "phases": [{"name": n, "play": [t], "expect": aux} for n, t in zip(names, tones)]
            + [{"name": "no key", "play": [s for s in ac.SOURCES if s not in tones], "expect": aux if ac.DUCK else {}}]}
    if ac.DUCK:
        case["path2"] = ("Aux", "1/4")
        case["compare"] = [("no key", n, f"XLR {x}", f"1/4 {x}", "Aux", 6.0) for n in names for x in "LR"]
    if key.startswith("Digital"):
        case["path2"], case["settings"] = ("USB 3/4", "Digital"), {159: 2, 6: 0}
    CASES.append(case)


# --- group analog: the cases the WING alone can run (audio_check.py --only WING analog): no USB input, no USB
# source expected, at least one output on the WING, stock settings only (Headphones Monitor 1..3); their USB outputs
# (out-multi's USB 1/2, re-amp 7/8) go unjudged.
def _analog(c):
    if c.get("settings", {}).get(158, 1) > 3:
        return False
    phases = c.get("phases", [{"expect": c.get("expect", {})}])
    srcs = {s for ph in phases for v in ph["expect"].values() for s in v}
    outs = {o for ph in phases for o in ph["expect"]}
    ins = [c[p][0] for p in ("path1", "path2") if p in c]
    return ("gate" not in c and not any(i.startswith("USB") for i in ins) and not any(s.startswith("USB") for s in srcs)
            and any(ac.OUTS[o][0] == "WING" for o in outs))


def _stock(c):
    """Runs on stock firmware: no Hard Gate Key, Headphones Monitor 1..3 only."""
    phases = c.get("phases", [])
    return "gate" not in c and all(x.get("settings", {}).get(158, 1) <= 3 for x in [c] + phases)


for _c in CASES:
    _c["groups"] = _c.get("groups", []) + [g for g, ok in (("analog", _analog(_c)), ("stock", _stock(_c))) if ok]
