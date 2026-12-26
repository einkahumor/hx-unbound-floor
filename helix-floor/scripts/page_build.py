#!/usr/bin/env python3
"""page_build.py: build with the real page (floor-web/) in a headless Chromium, as a user would.

usage: page_build.py STOCK.hxf [--set opt=0|1 ...] [--tag TAG] [-o OUT.hxf] [--shot PAGE.png] [--no-build]

--set: the page's boxes by data-opt (splash pedal meter focus names look store full filter live key keymore keyout phones input nam usb), clicked in
the order given; prints the boxes as they stand after the page's own rules, the page's status lines and the file's MD5.
Needs playwright and its chromium (pip install playwright; playwright install chromium-headless-shell). The page fetches
Pyodide from its CDN; the stock file stays in the local browser.
"""
import argparse
import functools
import hashlib
import http.server
import os
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stock")
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--tag", default="")
    ap.add_argument("-o", "--out")
    ap.add_argument("--shot")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--dark", action="store_true")
    ap.add_argument("--width", type=int, default=900)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": a.width, "height": 900}, color_scheme="dark" if a.dark else "light")
        page.on("pageerror", lambda e: print("PAGE ERROR:", e))
        page.on("console", lambda m: m.type == "error" and print("console:", m.text))
        page.goto(f"http://127.0.0.1:{srv.server_port}/floor-web/")
        page.set_input_files("#stock", a.stock)
        page.wait_for_function("document.getElementById('modelStatus').className !== 'status'")
        print("model:", page.inner_text("#modelStatus"))
        for x in a.set:
            o, v = x.split("=")
            page.set_checked(f'[data-opt="{o}"]', v == "1")
        page.fill("#tag", a.tag)
        page.check("#agree")
        print("boxes:", page.evaluate("""() => Array.from(document.querySelectorAll('[data-opt]'))
            .filter(e => e.offsetParent && e.checked).map(e => e.dataset.opt).join(' ')"""))
        print("hidden for this model:", page.evaluate("""() => Array.from(document.querySelectorAll('[data-opt]'))
            .filter(e => !e.offsetParent).map(e => e.dataset.opt).join(' ')"""))
        if a.shot:
            page.screenshot(path=a.shot, full_page=True)
        print("build button:", "off" if page.is_disabled("#buildBtn") else "on", "| recovery:", page.inner_text("#agreeKeys"))
        if not a.no_build and not page.is_disabled("#buildBtn"):
            page.click("#buildBtn")
            page.wait_for_function("/ (ok|bad|warnText)$/.test(document.getElementById('buildStatus').className)", timeout=1_800_000)
            print("status:", page.inner_text("#buildStatus"))
            if page.is_visible("#dlRow"):
                with page.expect_download() as d:
                    page.click("#dlLink")
                path = a.out or d.value.path()
                if a.out:
                    d.value.save_as(a.out)
                data = open(path, "rb").read()
                print("file:", d.value.suggested_filename, len(data), "bytes, MD5", hashlib.md5(data).hexdigest(),
                      "| page says", page.inner_text("#dlMd5"))
            else:
                print("log:", page.text_content("#log")[-1500:])
        b.close()


if __name__ == "__main__":
    main()
