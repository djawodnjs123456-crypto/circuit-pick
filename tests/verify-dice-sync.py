#!/usr/bin/env python3
"""
CIRCUIT PICK v15 · 🎲 주사위 폰↔PC 연동 확인
------------------------------------------------
두 개의 브라우저 창을 '테스트 방(기본 9915)'에 연결해
  · 폰에서 굴리면 PC(TV)도 같은 순간에 같은 숫자로 굴러가는지
  · 폰에서 숫자 범위(1~10)를 바꾸면 PC도 따라 바뀌는지
를 확인합니다. (사용 중인 0000 방은 절대 건드리지 않습니다)

실행: python3 tests/verify-dice-sync.py [방번호] [base-url]
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", os.path.join(WS, ".cache", "pw-browsers"))
_libs = os.path.join(WS, ".cache", "deb", "libs", "usr", "lib", "x86_64-linux-gnu")
if os.path.isdir(_libs):
    os.environ["LD_LIBRARY_PATH"] = _libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

ROOM = sys.argv[1] if len(sys.argv) > 1 else "9915"
BASE = sys.argv[2] if len(sys.argv) > 2 else None
PORT = 8833
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("  ✓ " if cond else "  ✗ ") + name + ("" if cond else f"  << {detail}"))
    return bool(cond)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    httpd = None
    base = BASE
    if not base:
        handler = functools.partial(Quiet, directory=ROOT)
        socketserver.TCPServer.allow_reuse_address = True
        httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{PORT}/"
    print("검증 대상:", base, "· 테스트 방:", ROOM)
    if ROOM == "0000":
        print("0000 방은 쓰지 않습니다.")
        return 2

    with sync_playwright() as p:
        browser = p.chromium.launch()
        pages = []
        for label in ("폰", "PC"):
            ctx = browser.new_context(viewport={"width": 390, "height": 844} if label == "폰" else {"width": 1280, "height": 800})
            page = ctx.new_page()
            page.goto(base, wait_until="load")
            page.wait_for_function("() => window.CircuitPickTest")
            page.click("#syncBtn")
            page.wait_for_timeout(300)
            page.fill("#syncRoom", ROOM)
            page.click("#syncConnect")
            page.wait_for_function("() => CircuitPickTest.state().sync.connected === true", timeout=25000)
            check(f"{label} {ROOM} 방 연결", True)
            if page.is_visible("#syncModal.show"):
                page.click("#syncClose")
                page.wait_for_timeout(250)
            pages.append(page)

        phone, pc = pages
        check("폰↔PC 서로 다른 기기로 인식", phone.evaluate("() => CircuitPickTest.state().sync.senderId") !=
              pc.evaluate("() => CircuitPickTest.state().sync.senderId"))

        # 폰에서 주사위 화면 → 1~10 선택 → 굴리기
        phone.click("#hubCards .hub-card[data-mode='dice']")
        phone.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=8000)
        phone.click("#diceRange .dice-chip[data-max='10']")
        phone.wait_for_timeout(600)

        pc.wait_for_function("() => CircuitPickTest.state().view === 'dice'", timeout=15000)
        check("PC가 주사위 화면으로 따라옴", True)
        st = pc.evaluate("() => CircuitPickTest.state().dice")
        check("PC도 숫자 범위 1~10", st["min"] == 1 and st["max"] == 10, str(st))

        phone.click("#diceRollBtn")
        phone.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=6000)
        pv = phone.evaluate("() => CircuitPickTest.state().dice.value")
        pc.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=6000)
        cv = pc.evaluate("() => CircuitPickTest.state().dice.value")
        check("폰에서 굴린 결과가 PC에도 같은 숫자", pv == cv, f"폰={pv} PC={cv}")

        # PC에서 직접 범위 바꾸기 → 폰에 반영
        pc.click("#diceRange .dice-chip[data-max='12']")
        phone.wait_for_function("() => CircuitPickTest.state().dice.max === 12", timeout=10000)
        check("PC에서 1~12로 바꾸면 폰도 1~12", True)

        # PC에서 굴리기 → 폰 결과
        pc.click("#diceRollBtn")
        pc.wait_for_function("() => CircuitPickTest.state().dice.resultShown", timeout=6000)
        time.sleep(0.2)
        pv2 = pc.evaluate("() => CircuitPickTest.state().dice.value")
        phone.wait_for_function(
            "(v) => CircuitPickTest.state().dice.value === v && CircuitPickTest.state().dice.resultShown", arg=pv2, timeout=8000)
        check("PC에서 굴린 결과가 폰에도 같은 숫자", True)

        for page in pages:
            try:
                page.click("#syncBtn")
                page.wait_for_timeout(200)
                page.click("#syncDisconnect")
            except Exception:
                pass
        browser.close()

    if httpd:
        httpd.shutdown()
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)} / {len(results)} 통과" + ("" if not failed else " (실패)"))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
