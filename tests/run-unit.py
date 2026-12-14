#!/usr/bin/env python3
"""단위 테스트(tests/index.html)만 빠르게 돌려 보는 도우미 (검증 스크립트 개발용)"""
import functools, http.server, os, socketserver, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


PORT = 8840
handler = functools.partial(Quiet, directory=ROOT)
socketserver.TCPServer.allow_reuse_address = True
httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{PORT}/tests/index.html", wait_until="load")
    pg.wait_for_function("() => window.__testResults", timeout=15000)
    r = pg.evaluate("() => window.__testResults")
    print(f"{r['total'] - r['failed']} / {r['total']} 통과")
    for x in r["results"]:
        if not x["pass"]:
            print("  ✗", x["name"], "|", x["detail"])
    if errs:
        print("콘솔 오류:", errs[:5])
    b.close()
httpd.shutdown()
sys.exit(0 if r["failed"] == 0 else 1)
