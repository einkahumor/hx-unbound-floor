"""Pictures from a `cam_check.py boot` folder: when the screen changes, a contact sheet and the screen at 2x.

  boot_sheet.py DIR [--every 3]     writes DIR/sheet.jpg (a frame every N seconds, labelled with the seconds from
                                    power on) and DIR/screen.jpg (the screen at 2x: the first and the middle frame of
                                    each stretch between screen changes); prints the changes

Runs where the frames are (Pi or Mac); needs numpy and Pillow. Times come from timeline.json (2 frames a second).
First run 2026-12-23 on BT1 (checks/bt1-boot1): screen on at +6.4 s, the splash with "BT1 Version 3.80.0", the home
view at +20.9 s.
"""
import argparse
import json
import os

import numpy as np
from PIL import Image, ImageDraw

SCREEN = (480, 290, 890, 525)       # the Floor's screen in the camera's 1920 x 1080 frame (camera as on 2026-12-23)
CHANGE = 6.0                        # mean grey level step that counts as a screen change


def load(folder):
    t = json.load(open(os.path.join(folder, "timeline.json")))
    frames = sorted(f for f in os.listdir(folder) if f.startswith("f") and f.endswith(".jpg"))
    on = t["on"] - t["first_frame"]
    return frames, (lambda i: (i - 1) / t.get("fps", 2) - on)


def changes(folder, frames, sec):
    """[(frame number, seconds from power on, mean before, mean after)] where the screen's brightness steps."""
    out, prev = [], None
    for i in range(1, len(frames) + 1):
        m = float(np.asarray(Image.open(os.path.join(folder, f"f{i:04d}.jpg")).convert("L").crop(SCREEN)).mean())
        if prev is not None and abs(m - prev) > CHANGE:
            out.append((i, round(sec(i), 1), round(prev, 1), round(m, 1)))
        prev = m
    return out


def grid(folder, picks, sec, size, crop=None, cols=6):
    tiles = []
    for i in picks:
        im = Image.open(os.path.join(folder, f"f{i:04d}.jpg"))
        tiles.append((i, (im.crop(crop) if crop else im).resize(size)))
    w, h = size
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * (h + 22)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (i, im) in enumerate(tiles):
        x, y = (k % cols) * w, (k // cols) * (h + 22)
        sheet.paste(im, (x, y + 22))
        d.text((x + 4, y + 4), f"f{i:04d}  {sec(i):+.1f} s from power on", fill="black")
    return sheet


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--every", type=float, default=3.0, help="seconds between frames on the sheet")
    a = ap.parse_args(argv)
    frames, sec = load(a.dir)
    step = max(1, round(a.every * 2))
    grid(a.dir, list(range(1, len(frames) + 1, step)), sec, (480, 270)).save(os.path.join(a.dir, "sheet.jpg"), quality=80)
    ch = changes(a.dir, frames, sec)
    print("screen changes (frame, s from power on, mean before -> after):")
    for c in ch:
        print(" ", c)
    bounds = [c[0] for c in ch] + [len(frames) + 1]
    picks = []
    for s, e in zip(bounds, bounds[1:]):
        picks += sorted({s, (s + e - 1) // 2})
    w, h = SCREEN[2] - SCREEN[0], SCREEN[3] - SCREEN[1]
    grid(a.dir, picks, sec, (2 * w, 2 * h), crop=SCREEN, cols=2).save(os.path.join(a.dir, "screen.jpg"), quality=90)
    print("wrote", os.path.join(a.dir, "sheet.jpg"), "and", os.path.join(a.dir, "screen.jpg"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
