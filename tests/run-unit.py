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
    b.close()
httpd.shutdown()

# v35: 단어 300개 모두 → assets/word-art/{키}.webp 실제 파일 존재 · 0바이트 아님 · WebP 헤더
import re
wordart = open(os.path.join(ROOT, "js", "word-art.js"), encoding="utf-8").read()
keys = re.findall(r"'([^']+)'", re.search(r"var WORDS = \[(.*?)\];", wordart, re.S).group(1))
bad_assets = []
for k in keys:
    pth = os.path.join(ROOT, "assets", "word-art", k + ".webp")
    if not os.path.isfile(pth):
        bad_assets.append(k + ":없음")
        continue
    data = open(pth, "rb").read()
    if len(data) < 500 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        bad_assets.append(k + f":{len(data)}B")
print("📚 단어 그림 WebP 자산: %d / %d 존재 · 0바이트 아님" % (len(keys) - len(bad_assets), len(keys)))
if len(keys) != 300 or bad_assets:
    print("  ✗ 자산 검증 실패:", bad_assets[:10])

print("\n--- 최종 ---")
print(f"단위 테스트 {r['total'] - r['failed']} / {r['total']} 통과 · 그림 자산 {len(keys) - len(bad_assets)} / {len(keys)}")
for x in r["results"]:
    if not x["pass"]:
        print("  ✗", x["name"], "|", x["detail"])
if errs:
    print("콘솔 오류:", errs[:5])
sys.exit(0 if r["failed"] == 0 and not bad_assets and len(keys) == 300 and not errs else 1)
