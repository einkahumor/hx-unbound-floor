"""The question a first start of a build with the new screens asks ("Choose your screens"): first_start.py DIR [default|look]
saves the screen, and with a choice turns/presses that knob and saves the screen again."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hx")]
import unit_check as uc  # noqa: E402

d, *choice = sys.argv[1:]
os.makedirs(d, exist_ok=True)
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()
    try:
        uc.save_png(u.frame(), os.path.join(d, "first_start.png"))
        if choice:
            u.events([{"default": "press:knob1", "look": "press:knob6"}[choice[0]]])
            u.settle(3)
            uc.save_png(u.frame(), os.path.join(d, "first_start_after.png"))
    finally:
        u.close()
