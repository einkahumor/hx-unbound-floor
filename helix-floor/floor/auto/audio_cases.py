"""audio_check.py's cases. Each: name, groups, path1 / path2 = (input, output) by HX Edit's names (audio_check.INPUTS /
OUTPUTS; a path left out is None -> None), settings {id: value} for the whole case, and either expect {output:
[sources]} or phases [{name, play, settings, expect, louder}]. An output that a phase doesn't name must be silent,
unless the case lists it in `ignore`. The Floor's USB out 7 / 8 (re-amp: dry Guitar / Mic) are expected by default.

Sources: Guitar, Mic, Return 1..4, USB 1..8 (tones), Aux (the WING's pink noise, always on). Outputs: XLR L/R, 1/4 L/R,
Send 1..4, Phones L/R, USB out 1..8.

Settings used: 156 Volume Knob Controls (1 Multi, 2 1/4"+XLR, 3 1/4", 4 XLR, 5 Digital), 158 Headphones Monitor
(1 Multi, 2 1/4", 3 XLR, 4..7 + Return 3/4, 8..11 + Digital In: docs PHONES_MONITOR.md, PHONES_DIGITAL_PLAN.md),
159 USB In 1/2 Destination (1 Multi, 2 1/4", 3 XLR), 6 Digital Output (0 S/PDIF: the loop needs it).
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

# --- Hard Gate Key: Aux (pink noise) on path 1 through the gate to XLR; the key opens it, nothing else does
GATE_KEYS = ["Guitar", "Mic", "Return 1", "Return 2", "Return 3", "Return 4", "Digital L", "Digital R",
             "USB 1", "USB 2", "USB 3", "USB 4", "USB 5", "USB 6", "USB 7", "USB 8"]
for key in GATE_KEYS:
    tone = {"Digital L": "USB 3", "Digital R": "USB 4"}.get(key, key)   # Digital: USB 3/4 out Digital on path 2
    others = [s for s in ac.SOURCES if s != tone]
    case = {"name": "gate-" + key.lower().replace(" ", ""), "groups": ["gate"], "path1": ("Aux", "XLR"),
            "gate": (1, key), "ignore": NOT_XLR, "settings": {159: 2},     # USB 1/2 direct to 1/4", not XLR
            "phases": [{"name": "key", "play": [tone], "expect": mono("XLR", ["Aux"])},
                       {"name": "no key", "play": others, "expect": {}}]}
    if key.startswith("Digital"):
        case["path2"], case["settings"] = ("USB 3/4", "Digital"), {159: 2, 6: 0}
    CASES.append(case)
