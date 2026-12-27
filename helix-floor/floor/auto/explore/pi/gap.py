"""Does the Floor drop an editor session that is silent for N seconds, and how long is key_block_check --swell silent after a take?"""
import os, sys, time
os.environ["HX_KEYS"] = "pairs"
sys.path[:0] = [".", "hx"]
import unit_check as uc, audio_check as ac, control_check as cc, key_block_check as kb
with uc.Services(uc.DEFAULT_SERVICES.split()):
    u = uc.Unit()
    u.select(0, 0)                      # drops the test edits
    print("on", {k: v for k, v in u.current().items() if k != "raw"}, flush=True)
    for n in (2, 3, 4, 5, 6, 8):
        u.request(24, {118: 159}); time.sleep(n); t = time.time()
        try:
            u.request(24, {118: 159}); print(f"silent {n} s: answers in {time.time() - t:.2f} s", flush=True)
        except Exception as e:
            print(f"silent {n} s: {type(e).__name__} {str(e)[:70]}", flush=True)
            try: u.close()
            except Exception as e2: print("  close:", type(e2).__name__)
            time.sleep(1); u = uc.Unit(); print("  new session:", u.current()["name"], flush=True)
    rig = cc.Rig(u); fl = ac.Floor(rig); last = [0.0]
    def keep(s):
        fl.keep(s); last[0] = time.time()
    ac.REC_N = 10 * ac.RATE
    made = ac.tones; ac.tones = lambda play, seconds=13.0, cards=None: made(play, 13.0, cards)
    for k in range(6):
        t0 = time.time(); first = [None]
        def keep2(s):
            first[0] = first[0] or time.time(); keep(s)
        rec = ac.play_and_record([], keep2); a = time.time(); [kb.swelling(rec[o]) for o in kb.XLR]; b = time.time()
        print(f"take {k}: silent {first[0]-t0:.1f} s before it, {b-last[0]:.1f} s after it (reading {a-last[0]:.1f}, analysis {b-a:.1f})", flush=True)
        del rec
        try: fl.keep(0.1); u.request(24, {118: 159})
        except Exception as e:
            print("  session lost:", type(e).__name__, flush=True); u.close(); u = uc.Unit(); rig = cc.Rig(u); fl = ac.Floor(rig)
    print("on", {k: v for k, v in u.current().items() if k != "raw"}); u.close()
